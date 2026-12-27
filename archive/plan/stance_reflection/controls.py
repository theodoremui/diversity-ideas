"""Exploratory tests of polarity shortcuts and sensitivity to the two-fold split."""
import re

import numpy as np
import pandas as pd

from pilot import OUT, SEED, SentimentIntensityAnalyzer, assets, auc, direction, unit


def check(enc, x, d, v, cues):
    y, k, t = d.stance.values, d.key_point.values, d.topic.values
    groups = [np.flatnonzero(t == m) for m in sorted(set(t))]
    contrasts = np.stack([x[g[y[g] == 1]].mean(0) - x[g[y[g] == -1]].mean(0) for g in groups])
    # Exclude the test topic from both the signal and nuisance directions.
    rows = []
    halves = np.array_split(np.random.default_rng(SEED).permutation(len(groups)), 2)
    for method in ('original', 'leave_one_out'):
        for j, g in enumerate(groups):
            if min(len(set(k[g[y[g] == s]])) for s in [-1, 1]) < 2:
                continue
            train = np.delete(np.arange(len(groups)), j) if method == 'leave_one_out' else halves[int(j in halves[0])]
            mu = unit(x[np.concatenate([groups[i] for i in train])].mean(0))
            u = direction(contrasts[train], mu)
            residual = np.vstack([x[groups[i]] - x[groups[i]].mean(0) for i in train])
            controls = np.vstack([cues[groups[i]] - cues[groups[i]].mean(0) for i in train])
            basis = np.linalg.qr(residual.T @ controls, mode='reduced')[0]
            senti = basis[:, 0]
            stripped = unit(u - basis @ (basis.T @ u))
            z = x[g]
            base = z @ z.T
            def delta(a):
                return -2 * np.outer(z @ a, z @ a)
            scores = dict(raw=base, mirror=base+delta(u), stripped=base+delta(stripped),
                          change=delta(u), valenceChange=delta(senti), strippedChange=delta(stripped),
                          reversed=-base, vader=-np.outer(v[g], v[g]))
            # Both candidates and query must share VADER polarity band and explicit negation status.
            polarity = np.digitize(v[g], [-.05,.05])
            for i, idx in enumerate(g):
                ally = (y[g] == y[idx]) & (k[g] != k[idx])
                other = y[g] != y[idx]
                matched = (polarity == polarity[i]) & (cues[g, 1] == cues[idx, 1])
                for restrict, include in [(False, np.ones(len(g), bool)), (True, matched)]:
                    if (ally & include).any() and (other & include).any():
                        row = dict(method=method, topic=t[idx], side=y[idx], restricted=restrict)
                        for name, score in scores.items():
                            row[name] = auc(score[i], ally & include, other & include)
                        rows.append(row)
    results = pd.DataFrame(rows)
    for (method, restrict), sub in results.groupby(['method', 'restricted']):
        side = sub.groupby(['topic','side']).mean(numeric_only=True)
        topics = side.groupby(level=0).size()
        tab = side.groupby(level=0).mean().loc[topics == 2].drop(columns='restricted')
        tab['gain'] = tab.mirror - tab.raw
        tab['strippedGain'] = tab.stripped - tab.raw
        tab['changeVsSentiment'] = tab.change - tab.valenceChange
        print(enc, method, 'matched', restrict, 'topics', len(tab), 'queries', sub.topic.isin(tab.index).sum())
        boot = np.random.default_rng(SEED).choice(len(tab), (10000,len(tab)))
        for name in tab:
            values = 100 * tab[name].values
            lo, hi = np.quantile(values[boot].mean(1), [.025,.975])
            print(f'{name:22} {values.mean():6.2f} [{lo:6.2f}, {hi:6.2f}]')


if __name__ == '__main__':
    d = assets.load()
    vader = SentimentIntensityAnalyzer()
    v = np.array([vader.polarity_scores(s)['compound'] for s in d.argument])
    neg = d.argument.str.contains(r"\b(?:no|not|never|cannot|without|none|neither|nor)\b|n't\b", flags=re.I)
    cues = np.column_stack([v, neg, np.log1p(d.argument.str.split().str.len())])
    for enc in ['mpnet','minilm']:
        x = unit(np.load(assets.OUT / f'argkp_{enc}.npy').astype(float))
        check(enc, x, d, v, cues)
