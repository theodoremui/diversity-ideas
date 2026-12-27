"""Run from repo root with .venv/bin/python plan/stance_reflection/pilot.py."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from nltk.sentiment import SentimentIntensityAnalyzer
from sklearn.linear_model import LogisticRegression

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parent / "idea_diversity" / "checks"))
import known_change as assets

SEED = 20261227


def unit(a):
    return a / np.linalg.norm(a, axis=-1, keepdims=True)


def direction(D, mu):
    D = unit(D - np.outer(D @ mu, mu))
    return np.linalg.svd(D, full_matrices=False)[2][0]


def auc(scores, ally, other):
    # Exact Mann-Whitney statistic with half credit on ties
    a = np.sort(scores[ally])
    b = scores[other]
    return (a.searchsorted(b).mean() + a.searchsorted(b, side="right").mean()) / (2 * len(a))


def evaluate(x, y, t, k, v, train, test, enc, fold):
    tr = np.isin(t, train)
    groups = [np.flatnonzero(t == m) for m in train]
    mu = unit(x[tr].mean(0))
    diff = np.array([x[g[y[g] == 1]].mean(0) - x[g[y[g] == -1]].mean(0) for g in groups])
    u = direction(diff, mu)
    residual = np.vstack([x[g] - x[g].mean(0) for g in groups])
    val = np.concatenate([v[g] - v[g].mean() for g in groups])
    sentiment = unit(val @ residual)
    pc = np.linalg.eigh(residual.T @ residual)[1][:, -1]
    # Supervised baseline trained on different-key-point pairs from other issues.
    def features(z, valence, a, b):
        return np.column_stack([np.abs(z[a] - z[b]), np.einsum("ij,ij->i", z[a], z[b]),
                                np.abs(valence[a] - valence[b]), valence[a] * valence[b]])
    rng = np.random.default_rng(SEED + fold)
    pairs = []
    for g in groups:
        a, b = np.triu_indices(len(g), 1)
        sel = np.flatnonzero(k[g[a]] != k[g[b]])
        pairs.append(g[np.column_stack((a, b))[rng.choice(sel, min(1500, len(sel)), replace=False)]])
    a, b = np.vstack(pairs).T
    model = LogisticRegression(C=1, max_iter=500).fit(features(x, v, a, b), y[a] != y[b])
    ix = np.flatnonzero(np.isin(t, test))
    z, lab, topic, key, valence = (f[ix] for f in (x, y, t, k, v))
    raw = z @ z.T
    r = z - 2 * np.outer(z @ u, u)
    err = abs(raw - r @ r.T).max()
    assert err < 1e-12
    print(enc, fold, 'queries', len(ix), 'max Gram error', err, 'abs alignment with sentiment, PC', abs(u @ sentiment), abs(u @ pc))
    hits = {}
    for name, vec in [('raw', None), ('reflect', u), ('sentiment', sentiment), ('pc', pc)]:
        score = raw.copy() if vec is None else raw - 2 * np.outer(z @ vec, z @ vec)
        np.fill_diagonal(score, -np.inf)
        top = np.argpartition(score, -5, axis=1)[:, -5:]
        match = topic[top] == topic[:, None]
        hits[name] = (match.mean(1), (match & (lab[top] != lab[:, None])).mean(1))
    # Preserve argument clusters, randomize which reason clusters sit together.
    cells = [np.unique(k[g], return_inverse=True) for g in groups]
    signs = [np.array([y[g[c == j][0]] for j in range(len(keys))]) for g, (keys, c) in zip(groups, cells)]
    nulls = []
    for _ in range(100):
        delta = []
        for g, (_, c), s in zip(groups, cells, signs):
            pos = rng.permutation(s)[c] == 1
            delta.append(x[g[pos]].mean(0) - x[g[~pos]].mean(0))
        nulls.append(direction(np.stack(delta), mu))
    rows = []
    for m in test:
        g = np.flatnonzero(topic == m)
        zz, l, kk, vv = z[g], lab[g], key[g], valence[g]
        base = raw[np.ix_(g, g)]
        a, b = np.triu_indices(len(g), 1)
        pred = np.zeros_like(base)
        pred[a, b] = model.decision_function(features(zz, vv, a, b))
        shift = -2 * np.outer(zz @ u, zz @ u)
        scores = dict(raw=base, reflect=base + shift, erase=base + shift/2,
                      sentiment=base - 2 * np.outer(zz @ sentiment, zz @ sentiment),
                      pc=base - 2 * np.outer(zz @ pc, zz @ pc),
                      change=shift, vader=-np.outer(vv, vv), supervised=pred + pred.T)
        projections = zz @ np.stack(nulls).T
        for side in [-1, 1]:
            q = np.flatnonzero(l == side)
            row = dict(encoder=enc, fold=fold, topic=m, side=side, n=len(q))
            for name, (rel, opp) in hits.items():
                row[name+'_topic5'] = rel[g[q]].mean()
                row[name+'_opp5'] = opp[g[q]].mean()
            mask = [(i, (l == side) & (kk != kk[i]), l != side) for i in q if np.any((l == side) & (kk != kk[i]))]
            row['eligible'] = len(mask)
            if mask:
                for name, S in scores.items():
                    row[name] = np.mean([auc(S[i], ally, other) for i, ally, other in mask])
                # Vectorize the 100 placebo rankings for each query.
                null_auc = []
                for i, ally, other in mask:
                    S = base[i, :, None] - 2 * projections[i] * projections
                    ranks = S[ally | other].argsort(0).argsort(0)
                    null_auc.append((ranks[other[ally | other]].mean(0) - (other.sum()-1)/2) / ally.sum())
                row.update({f'null{j}': a for j, a in enumerate(np.mean(null_auc, axis=0))})
            rows.append(row)
    return rows


def main():
    d = assets.load()
    assert d.groupby('key_point').stance.nunique().max() == 1
    assert d.groupby('key_point').topic.nunique().max() == 1
    vdr = SentimentIntensityAnalyzer()
    v = np.array([vdr.polarity_scores(s)['compound'] for s in d.argument])
    halves = np.array_split(np.random.default_rng(SEED).permutation(sorted(d.topic.unique())), 2)
    for enc in ['mpnet', 'minilm']:
        x = np.load(assets.OUT / f'argkp_{enc}.npy').astype(float)
        assert len(x) == len(d) and np.allclose(np.linalg.norm(x, axis=1), 1)
        rows = []
        for fold in range(2):
            rows.extend(evaluate(unit(x), d.stance.values, d.topic.values, pd.factorize(d.key_point)[0],
                                 v, halves[1-fold], halves[fold], enc, fold))
        r = pd.DataFrame(rows)
        print('eligible', r.eligible.sum())
        means = r.groupby('topic').mean(numeric_only=True)
        # Require both sides for the conditional pair comparison.
        a = means.loc[r.groupby('topic').eligible.min() > 0].copy()
        null = a.filter(regex='^null').mean()
        print('complete topics',len(a),'shuffle mean, 95th quantile',null.mean(),null.quantile(.95))
        a['shuffle'] = a.filter(regex='^null').mean(axis=1)
        r.to_csv(OUT / (enc+'.csv'), index=False, float_format='%.9g')
        for metric in ['raw','erase','reflect','pc','sentiment','shuffle','change','vader','supervised',
                       'reflect-raw','reflect-sentiment','reflect-pc','change-supervised',
                       'raw_topic5','reflect_topic5','reflect_topic5-raw_topic5','raw_opp5','reflect_opp5','reflect_opp5-raw_opp5']:
            tab = means if metric.endswith('5') else a
            first, _, second = metric.partition('-')
            z = 100*(tab[first] - (tab[second] if second else 0))
            ci = np.quantile(np.random.default_rng(SEED).choice(z.values,(10000,len(z))).mean(1),[.025,.975])
            print(f'{metric:30} {z.mean():6.2f} [{ci[0]:6.2f}, {ci[1]:6.2f}]  folds',z.groupby(tab.fold).mean().round(2).tolist())


if __name__ == '__main__':
    main()
