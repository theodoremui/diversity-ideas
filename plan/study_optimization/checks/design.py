"""How should new columns be allocated? Two groups: columns whose notes hold an own name, and columns whose notes hold none. Resamples the saved
held-out columns with the B draft standing in for the unrelated-passage arm. CPU, under a minute. Run after masking.py. Totals only."""
import numpy as np, pandas as pd
R = 'data/derived/09_collapse_wild/rewrites/'; z = pd.read_parquet(R + 'rewrite_scores_v8.parquet'); q = pd.read_parquet('plan/study_optimization/local/columns.parquet'); q = q[q.campus != 'cornell']
O = z[z['mode'] == 'original'].set_index('article_id'); ids = list(q.a.unique()); T = []
for m in ('4b', '8b', 'gemma'):
    t = pd.DataFrame({'qO': O.qd.reindex(ids), 'wO': O.words.reindex(ids)})
    for c, v in dict(A='draft_notes_only', B='draft_record', C='draft_record_outside').items():
        x = z[(z.model_key == m) & (z['mode'] == v)].set_index('article_id'); t['q' + c], t['w' + c] = x.qd.reindex(ids), x.words.reindex(ids)
    T.append(t.join(q[q.m == m].set_index('a')[['own', 'oA', 'oB', 'oC']]).to_numpy(float))
T = np.stack(T, 1); has = T[:, 0, 8] > 0; W1 = has.mean(); r = np.random.default_rng(8)
print('columns with an own name: %.0f%%' % (100 * W1))
def sim(n1, n0, B=4000):
    a = T[has][r.integers(has.sum(), size=(B, n1))].mean(1) * W1; b = T[~has][r.integers((~has).sum(), size=(B, n0))].mean(1) * (1 - W1) if n0 else 0; s = a + b
    f = lambda i, j, k, l: ((s[..., i] / s[..., j]) / (s[..., k] / s[..., l])).mean(1)
    own = lambda i, j: 100 * ((s[..., i] - s[..., j]) / s[..., 8]).mean(1)
    return dict(own_CA=own(11, 9), own_CD=own(11, 10), CA=f(6, 7, 2, 3), CO=f(6, 7, 0, 1), CD=f(6, 7, 4, 5))
print('SEs. own: points. count ratios: percent.   Hours: three models, 34 s a draft')
for n1, n0 in ((190, 110), (150, 50), (180, 60), (200, 40), (220, 60), (240, 0)):
    v = sim(n1, n0); print(f'{n1:3d} with + {n0:3d} without: own C-A {v["own_CA"].std():.2f}, own C-D {v["own_CD"].std():.2f} (detects {2.8 * v["own_CD"].std():.1f}); count C/A {100 * v["CA"].std():.1f}%, C/human {100 * v["CO"].std():.1f}%; '
          f'chance C-human 90% interval sits inside 10% if truly equal {np.mean(np.abs(v["CO"] - v["CO"].mean()) < .10 - 1.645 * v["CO"].std()):.0%}; 3 arms {(n1 + n0) * 9 * 34 / 3600:.1f} h, 4 arms {(n1 + n0) * 12 * 34 / 3600:.1f} h')
v = sim(180, 60); 
for d in (0, -2, -3, -4): e = v['own_CD'] - v['own_CD'].mean() + d; s = v['own_CD'].std(); print('true C-D', d, ': C below D %.0f%%, equal within 4 points %.0f%%, unclear %.0f%%' % (100 * np.mean(e + 1.96 * s < 0), 100 * np.mean((e + 1.96 * s >= 0) & (np.abs(e) + 1.645 * s < 4)), 100 * np.mean((e + 1.96 * s >= 0) & (np.abs(e) + 1.645 * s >= 4))))
