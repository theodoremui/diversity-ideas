"""Known-change test: does a corpus diversity score notice when ideas disappear?

Public data only (IBM ArgKP, 41 debate questions, each argument labelled with a side and a key point).
An idea is one question, one side and one reason. A made-up corpus holds 216 arguments on 18 questions,
both sides, two reasons a side: 72 ideas, 3 arguments each. Half of the ideas are then removed in three
ways, always keeping 216 arguments and 36 ideas:

    questions   9 of the 18 questions go
    sides       one side of every question goes
    reasons     one reason on every side goes

Two more changes: `collapse`, where every question keeps one side and one reason (18 ideas), and `agenda`,
where all 72 ideas stay but 4 of the 18 questions get half of the arguments.

The 21 measures of EmbDivBench (arXiv 2610.24888) still have to be run with their own code.

    uv run --frozen --group collapse-wild python plan/idea_diversity/checks/known_change.py
"""
import sys, zlib
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'data/derived/idea_diversity'
HUB = Path('/Volumes/TheodoreMui/hf_cache/hub')
ENCODERS = {'MiniLM': 'sentence-transformers/all-MiniLM-L6-v2', 'MPNet': 'sentence-transformers/all-mpnet-base-v2'}
SEED, WORLDS = 20261226, 400


def load():
    d = pd.read_csv(ROOT / 'data/external/argkp_2020/ArgKP_combined.csv')
    m = d[d.label == 1]
    k = m.groupby('argument').key_point.nunique()
    m = m[m.argument.isin(k[k == 1].index)].drop_duplicates('argument').reset_index(drop=True)
    return m[['topic', 'stance', 'key_point', 'argument']]


def snapshot(name):
    root = next(p for p in HUB.iterdir() if p.name.endswith(name.replace('/', '--')))
    return str(next((root / 'snapshots').iterdir()))


def encode(texts, name, tag):
    path = OUT / f'argkp_{tag}.npy'
    if path.exists():
        return np.load(path)
    import torch
    from sentence_transformers import SentenceTransformer
    torch.set_num_threads(4)
    e = SentenceTransformer(snapshot(name), device='cpu').encode(list(texts), batch_size=64, normalize_embeddings=True)
    np.save(path, e)
    return e


def mpd(e):
    n = len(e); s = e.sum(0)
    return 1 - (s @ s - n) / (n * (n - 1))


def vendi(e):
    lam = np.linalg.eigvalsh(e @ e.T / len(e)); lam = lam[lam > 1e-12]
    return float(np.exp(-(lam * np.log(lam)).sum()))


def cluster_entropy(e, k=20, seed=0):
    from sklearn.cluster import KMeans
    c = np.bincount(KMeans(k, n_init=1, random_state=seed).fit_predict(e), minlength=k) / len(e); c = c[c > 0]
    return float(np.exp(-(c * np.log(c)).sum()))


def distinct_bigrams(texts):
    seen, n = set(), 0
    for t in texts:
        w = t.lower().split(); b = list(zip(w, w[1:])); seen.update(b); n += len(b)
    return len(seen) / n


def compression(texts):
    s = '\n'.join(texts).encode()
    return len(zlib.compress(s, 9)) / len(s)


def worlds(d, rng):
    """Row numbers for each version of one made-up corpus."""
    cells = d.groupby(['topic', 'stance', 'key_point']).indices
    ok = {}
    for (t, s, k), idx in cells.items():
        if len(idx) >= 12:
            ok.setdefault(t, {}).setdefault(s, []).append(idx)
    topics = [t for t, v in ok.items() if len(v) == 2 and all(len(x) >= 2 for x in v.values())]
    pick = rng.choice(len(topics), min(20, len(topics)), replace=False)
    idea = []
    for i in pick:
        t = topics[i]
        for s in sorted(ok[t]):
            two = rng.choice(len(ok[t][s]), 2, replace=False)
            idea.append([rng.permutation(ok[t][s][j]) for j in two])
    T = len(pick); cell = lambda i, s, r: idea[2 * i + s][r]
    side, reason = rng.integers(0, 2, T), rng.integers(0, 2, (T, 2))
    keep = rng.permutation(T)[:T // 2]
    j = np.concatenate
    v = {
        'full': j([cell(i, s, r)[:3] for i in range(T) for s in (0, 1) for r in (0, 1)]),
        'again': j([cell(i, s, r)[3:6] for i in range(T) for s in (0, 1) for r in (0, 1)]),
        'questions': j([cell(i, s, r)[:6] for i in keep for s in (0, 1) for r in (0, 1)]),
        'sides': j([cell(i, side[i], r)[:6] for i in range(T) for r in (0, 1)]),
        'reasons': j([cell(i, s, reason[i, s])[:6] for i in range(T) for s in (0, 1)]),
        'collapse': j([cell(i, side[i], reason[i, side[i]])[:12] for i in range(T)]),
    }
    big = set(rng.permutation(T)[:T // 4])
    v['agenda'] = j([cell(i, s, r)[:7 if i in big else 2] for i in range(T) for s in (0, 1) for r in (0, 1)])
    return v, T


def main():
    d = load(); rng = np.random.default_rng(SEED)
    E = {n: encode(d.argument, p, n.lower()) for n, p in ENCODERS.items()}
    print(f'{len(d)} arguments, {d.topic.nunique()} questions, {d.groupby(["topic", "stance", "key_point"]).ngroups} ideas')

    print('\nMean cosine distance between two arguments that share ...')
    t, s, k = (pd.factorize(x)[0] for x in (d.topic, d.topic + '|' + d.stance.astype(str), d.topic + '|' + d.stance.astype(str) + '|' + d.key_point))
    for n, e in E.items():
        D = 1 - e @ e.T; iu = np.triu_indices(len(d), 1); x = D[iu]
        st, ss, sk = t[iu[0]] == t[iu[1]], s[iu[0]] == s[iu[1]], k[iu[0]] == k[iu[1]]
        # every question gets the same weight inside each kind of pair
        def lev(mask):
            q = pd.Series(x[mask]).groupby(t[iu[0]][mask]).mean(); return q.mean()
        print(f'  {n:7s} nothing {x[~st].mean():.3f} | question, other side {lev(st & ~ss):.3f} | side, other reason {lev(ss & ~sk):.3f} | reason {lev(sk):.3f}')

    rows = []
    for w in range(WORLDS):
        v, T = worlds(d, rng)
        for name, idx in v.items():
            r = {'world': w, 'version': name, 'n': len(idx)}
            for n, e in E.items():
                x = e[idx]
                r[f'{n} mean distance'] = mpd(x); r[f'{n} Vendi'] = vendi(x)
                if w < 100:
                    r[f'{n} cluster entropy'] = cluster_entropy(x, seed=w)
            tx = d.argument.values[idx]; r['distinct bigrams'] = distinct_bigrams(tx); r['compression'] = compression(tx)
            rows.append(r)
    r = pd.DataFrame(rows); r.to_parquet(OUT / 'known_change.parquet')
    print(f'\n{WORLDS} corpora, {T} questions each. Change in the score, percent of the full corpus (share of corpora where the score falls below the 5th percentile of full corpora)')
    cols = [c for c in r if c not in ('world', 'version', 'n')]
    names = ['again', 'questions', 'sides', 'reasons', 'collapse', 'agenda']
    print(f'{"measure":26s}' + ''.join(f'{x:>17s}' for x in names))
    for c in cols:
        p = r.pivot(index='world', columns='version', values=c).dropna(); lo = p['full'].quantile(.05)
        print(f'{c:26s}' + ''.join(f'{100 * (p[x] / p["full"] - 1).mean():+9.1f} ({100 * (p[x] < lo).mean():3.0f}%)' for x in names))


if __name__ == '__main__':
    main()
