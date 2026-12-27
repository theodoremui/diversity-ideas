"""Can the loss be tested for selectivity (words only the writer has, against words the passages share)? Uses the crowding-out word table
(data/derived/crowding_out/items.pkl, made by plan/study_optimization/checks/word_split.py). CPU, under a minute. Totals only.
B against A is the placebo-like pair for words found only in the two older passages, which B does not show."""
import sys, numpy as np, numpy.core, pandas as pd
for k in ('', '.numeric', '.multiarray'):                          # the table was saved with a newer numpy
    sys.modules.setdefault('numpy._core' + k, sys.modules['numpy.core' + k])
d = pd.read_pickle('data/derived/crowding_out/items.pkl'); h = d[d.campus != 'cornell']; r = np.random.default_rng(6)
print('names in 150 columns: only the writer', len(h[(h.kind == 'name') & (h.g == 'own')]) // 3, '| shared with a passage', len(h[(h.kind == 'name') & (h.g != 'own')]) // 3)
w = h[h.kind == 'word'].copy(); w['s'] = w.g != 'own'; ids = list(w.a.unique()); G = {}
for s in (False, True): G[s] = w[w.s == s].groupby('a')[['A', 'B', 'C']].sum().assign(n=w[w.s == s].groupby('a').size()).reindex(ids).fillna(0).to_numpy(float)
for n in (150, 180, 240):
    i = r.integers(len(ids), size=(4000, n)); f = lambda s, j: 100 * (G[s][i][..., 2].sum(1) - G[s][i][..., j].sum(1)) / G[s][i][..., 3].sum(1)
    b = f(True, 1) - f(False, 1); print(f'{n} columns: SE of the shared-minus-unique gap in C against another arm {b.std():.2f} points, detects {2.8 * b.std():.1f}')
k = lambda s, j, t: 100 * (G[s][:, j].sum() - G[s][:, t].sum()) / G[s][:, 3].sum()
print('share of note words also in the passages %.1f%%' % (100 * w.s.mean()), '| C-A unique %.1f shared %.1f' % (k(False, 2, 0), k(True, 2, 0)))
