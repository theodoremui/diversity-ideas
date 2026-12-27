"""How precise would new columns be, and what does screening for columns with own names buy? CPU, under a minute. Run after masking.py."""
import numpy as np, pandas as pd
d = pd.read_parquet('plan/study_optimization/local/names.parquet'); q = pd.read_parquet('plan/study_optimization/local/columns.parquet')
r = np.random.default_rng(4); h = d[d.campus != 'cornell']; Q = q[(q.campus != 'cornell')]
g = Q.groupby('a')[['own', 'oA', 'oB', 'oC']].sum().to_numpy(float); print('columns with 0, 1, 2+ own names:', [(g[:, 0] / 3 == k).sum() for k in (0, 1)], (g[:, 0] / 3 >= 2).sum())
def se(g, n, i, j, B=4000):
    x = g[r.integers(len(g), size=(B, n))].sum(1); return 100 * ((x[..., j] - x[..., i]) / x[..., 0]).std()
print('SE in points for own names kept. 80% power needs 2.8 SE; equality within 4 points needs about 1.36 SE or less for 80%')
for lab, z in (('no screening', g), ('at least 1 own name', g[g[:, 0] >= 3]), ('at least 2', g[g[:, 0] >= 6])):
    for n in (150, 200, 250, 300): print(f'  {lab}, {n} columns: C-A {se(z, n, 1, 3):.2f}, C-B (stands in for C-D) {se(z, n, 2, 3):.2f}, detects {2.8 * se(z, n, 2, 3):.1f}; three arms {n * 9 * 34 / 3600:.0f} h')
print('\nC-A among columns with at least 2 own names', round(100 * (g[g[:, 0] >= 6][:, 3].sum() - g[g[:, 0] >= 6][:, 1].sum()) / g[g[:, 0] >= 6][:, 0].sum(), 1), 'and with exactly 1', round(100 * (g[g[:, 0] == 3][:, 3].sum() - g[g[:, 0] == 3][:, 1].sum()) / g[g[:, 0] == 3][:, 0].sum(), 1))
