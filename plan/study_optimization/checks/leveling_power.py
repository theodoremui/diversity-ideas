"""Can 150 core + 60 other columns confirm the leveling, and is it just what adding names to everything would do? CPU, under a minute. Run after masking.py."""
import numpy as np, pandas as pd
R = 'data/derived/09_collapse_wild/rewrites/'; z = pd.read_parquet(R + 'rewrite_scores_v8.parquet'); q = pd.read_parquet('plan/study_optimization/local/columns.parquet'); q = q[q.campus != 'cornell']
O = z[z['mode'] == 'original'].set_index('article_id'); ids = list(q.a.unique()); ms = ('4b', '8b', 'gemma'); r = np.random.default_rng(2)
D = {c: np.stack([(1000 * x.qd / x.words).reindex(ids).to_numpy() for x in (z[(z.model_key == m) & (z['mode'] == v)].set_index('article_id') for m in ms)]) for c, v in dict(A='draft_notes_only', C='draft_record_outside').items()}
H = (1000 * O.qd / O.words).reindex(ids).to_numpy(); own = q[q.m == '4b'].set_index('a').own.reindex(ids).to_numpy()
def gini(x, w):                                                          # weighted, last axis
    o = np.argsort(x, axis=-1); x = np.take_along_axis(x, o, -1); w = np.take_along_axis(np.broadcast_to(w, x.shape), o, -1); w = w / w.sum(-1, keepdims=True); c = np.cumsum(w, -1)
    return 1 - (w * x * (2 * (1 - c) + w)).sum(-1) / (w * x).sum(-1)
one = np.ones(len(ids)); add = D['C'].mean() - D['A'].mean()
print('Gini: A %.3f, C %.3f, and A if every draft simply gained the same %.2f names per 1,000 words %.3f' % (gini(D['A'], one).mean(), gini(D['C'], one).mean(), add, gini(D['A'] + add, one).mean()))
b = r.integers(len(ids), size=(3000, len(ids))); cap = lambda s: '(%.2f to %.2f)' % tuple(np.percentile(s, [2.5, 97.5]))
def slope(y, i): h = H[i] - H[i].mean(-1, keepdims=True); return (h * (y[:, i] - y[:, i].mean(-1, keepdims=True))).sum(-1) / (h * h).sum(-1)
all_ = np.arange(len(ids))[None]; print('names per 1,000 words in the draft gained for each 1 in the human column (1 = differences between columns fully kept): A %.2f, C %.2f, C minus A %.2f %s' % (slope(D['A'], all_).mean(), slope(D['C'], all_).mean(), slope(D['C'], all_).mean() - slope(D['A'], all_).mean(), cap((slope(D['C'], b) - slope(D['A'], b)).mean(0))))
hi = np.flatnonzero(own >= 2); lo = np.flatnonzero(own < 2); W = len(hi) / len(ids)
for a, c in ((150, 60), (150, 90), (120, 60)):
    i = np.concatenate([hi[r.integers(len(hi), size=(3000, a))], lo[r.integers(len(lo), size=(3000, c))]], 1); w = np.r_[np.full(a, W / a), np.full(c, (1 - W) / c)]
    g = (gini(D['C'][:, i], w) - gini(D['A'][:, i], w)).mean(0); print(f'{a}+{c}: leveling (C minus A) {g.mean():.3f}, SE {g.std():.3f}; chance of an interval below zero if as saved {np.mean(g + 1.96 * g.std() < 0):.0%}, if half as large {np.mean(g - g.mean() / 2 + 1.96 * g.std() < 0):.0%}; hours, three arms {(a + c) * 9 * 34.5 / 3600:.1f}')
