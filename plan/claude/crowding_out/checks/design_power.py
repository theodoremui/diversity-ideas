"""What can the redesigned pilot detect? Plays the design out on real saved drafts instead of assuming a noise model. CPU, under a minute.
Three drafts of one column stand in for: draft with group 1 restated, draft with group 2 restated, control. Their true differences are
removed (each contrast is centred), so what is left is the noise the pilot would face. Needs plan/claude/local/crowd_noise.parquet (noise.py)."""
from common import *
from itertools import permutations
d = pd.read_parquet('plan/claude/local/crowd_noise.parquet'); M = ['draft_notes_only', 'draft_record', 'draft_record_outside']
r = np.random.default_rng(7)
def tables(y, k):
    """Per column and model: cost = mean over 2k facts (each from the draft that restates the other group) minus the control draft."""
    w = d.pivot_table(index=['a', 'm', 'k'], columns='mode', values=y)[M].dropna(); w = w - w.groupby('m').transform('mean'); out = []
    for (a, m), g in w.groupby(level=['a', 'm']):
        if len(g) < 12: continue
        v = g.to_numpy(); i = np.random.default_rng(abs(int(__import__("hashlib").md5(a.encode()).hexdigest()[:8], 16))).permutation(len(v))[:2 * k]; x, z = v[i[::2]], v[i[1::2]]
        p = [(x[:, b].sum() + z[:, c].sum() - x[:, t].sum() - z[:, t].sum()) / len(i) for t, b, c in ((0, 1, 2), (1, 0, 2), (2, 0, 1))]
        out.append((a, m, *p))
    t = pd.DataFrame(out, columns=['a', 'm', 'p0', 'p1', 'p2']); return t[t.groupby('a').m.transform('size') == 3]
def draws(t, n, B=6000):
    """B pilots of n columns; three models each; returns B x 3 model estimates in points, centred on zero."""
    q = [t.pivot(index='a', columns='m', values=p).to_numpy() for p in ('p0', 'p1', 'p2')]; e = []
    for z in q:
        z = z - z.mean(0); e.append(100 * z[r.integers(len(z), size=(B // 3, n))].mean(1))
    return np.concatenate(e)
def report(e, label, go_at=-1.5, floor=-3.0):
    s = e.mean(1).std(); print(f'\n{label}: SE {s:.2f} points, 80% power at {2.8 * s:.1f}')
    for t in (0, -1, -2, -3, -4, -5):
        x = e + t; m = x.mean(1); go = (m + 1.645 * s < 0) & (m <= go_at) & ((x < 0).sum(1) >= 2); stop = ~go & (m - 1.645 * s > floor)
        print(f'   true change {t:+d}: GO {go.mean():4.0%}  STOP {stop.mean():4.0%}  undecided {(~go & ~stop).mean():4.0%}')
for y, name in (('share', 'word score'), ('half', 'yes/no statement score')):
    t = tables(y, 6); print(f'== {name}: {t.a.nunique()} columns with three models', end='')
    for n in (48, 72, 96): report(draws(t, n), f'{n} columns, {n * 4 * 3} drafts, about {n * 4 * 3 * 36 / 3600:.1f} h')
