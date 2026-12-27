"""How much of the change in a paper's diversity score is topic mix? With bootstrap intervals.

Saved embeddings and plain arithmetic only. Cornell uses every year. Dartmouth, Penn and UT Austin are
read to 2021 only, which the project rules allow. Exploratory; prints totals only.

    mix_check.py cornell | dartmouth | upenn | utaustin
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
import archive_corpus as C  # noqa: E402

GENRES = ['column', 'op_ed', 'opinion', 'guest_essay', 'viewpoint', 'open_letter']
campus = sys.argv[1]
last = 2025 if campus == 'cornell' else 2021
df = C.drop_reuploads(C.load_desk(C.OPINION_DIR, 'opinion', campus, 2010, last))
df = df[(df.date.dt.year <= last) & (df.word_count >= 200) & df.genre.isin(GENRES)].reset_index(drop=True)
if campus == 'cornell':
    q = pd.read_parquet(C.DERIVED / 'cornell_dev/embeddings.parquet').set_index('article_id').embedding
    ids, E = q.index.values, np.vstack(q.values)
else:
    z = np.load(C.DERIVED / f'cache/embeddings_{campus}.npz'); ids, E = z['article_id'], z['emb']
at = pd.Series(range(len(ids)), index=ids); at = at[~at.index.duplicated()]
df = df[df.article_id.isin(at.index)].reset_index(drop=True)
e = E[at.loc[df.article_id]].astype(np.float64); e /= np.linalg.norm(e, axis=1, keepdims=True)
y = df.date.dt.year.values
n = pd.Series(y).value_counts().sort_index(); years = [int(v) for v in n.index if n[v] >= 80]
P = {}
for v in years:
    x = e[y == v]; s = x.sum(0); P[v] = 1 - (s @ s - len(x)) / (len(x) * (len(x) - 1))
print(campus, 'yearly score:', ' '.join(f'{v}:{P[v]:.3f}' for v in years))
half = {'cornell': (range(2016, 2019), range(2023, 2026))}.get(campus, (years[:3], years[-3:]))
A, B = [list(h) for h in half]


def split(t, k, w):
    out = []
    for block in (A, B):
        PP, MM = np.zeros((k, k)), np.zeros((k, k))
        for v in block:
            i = y == v; ww = w[i]; S = np.zeros((k, e.shape[1])); np.add.at(S, t[i], e[i] * ww[:, None])
            m = np.bincount(t[i], ww, k); m2 = np.bincount(t[i], ww ** 2, k); N = np.outer(m, m); G = S @ S.T
            d = np.diag_indices(k); N[d] -= m2; G[d] -= m2
            PP += N / N.sum() / len(block); MM += (N - G) / N.sum() / len(block)
        out.append((PP, np.divide(MM, PP, out=np.full_like(MM, np.nan), where=PP > 1e-12)))
    (p0, m0), (p1, m1) = out; ok = np.isfinite(m0) & np.isfinite(m1)
    p0, p1 = p0 * ok / (p0 * ok).sum(), p1 * ok / (p1 * ok).sum(); m0, m1 = np.nan_to_num(m0), np.nan_to_num(m1)
    return (p1 * m1).sum() - (p0 * m0).sum(), ((p1 - p0) * (m0 + m1) / 2).sum(), ((p0 + p1) / 2 * (m1 - m0)).sum()


rng = np.random.default_rng(3)
for k in (10, 20, 40):
    t = KMeans(k, n_init=4, random_state=1).fit_predict(e); base = split(t, k, np.ones(len(e)))
    boot = np.array([split(t, k, rng.exponential(size=len(e))) for _ in range(200)])  # Bayesian bootstrap of pieces
    lo, hi = np.percentile(boot, [2.5, 97.5], axis=0)
    print(f'  {k} topics, {A[0]}-{A[-1]} to {B[0]}-{B[-1]}: change {base[0]:+.4f} ({lo[0]:+.4f} to {hi[0]:+.4f}) = topic mix {base[1]:+.4f} ({lo[1]:+.4f} to {hi[1]:+.4f}) + same mix {base[2]:+.4f} ({lo[2]:+.4f} to {hi[2]:+.4f})')
