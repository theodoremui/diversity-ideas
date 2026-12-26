"""How often would the revised pilot say GO, counting every rule? Replaces the 67% figure in power.txt, which used the size rule only.
Resamples the saved statement scores (150 pre-2022 columns, three models), with 10 tested notes a column. Those scores come from
the old, faulty scorer, so treat the results as rough and redo them once the new scorer has been tested.
Run from the repository root (needs plan/claude/local/nli_*.parquet):
    uv run --frozen --group collapse-wild python plan/crowding_out/checks/power_revised.py
"""
import numpy as np
import pandas as pd

rng, D = np.random.default_rng(1), []
for m in ('4b', '8b', 'gemma'):
    d = pd.read_parquet(f'plan/claude/local/nli_{m}.parquet')
    D.append(d.assign(m=m, **{c: (d[c] > .5).astype(float) for c in 'ABC'}))
w = pd.concat(D).pivot(index=['a', 'k'], columns='m', values=['A', 'B', 'C'])
g = [np.stack([x[c].to_numpy() for c in 'ABC']) for _, x in w.groupby('a')]        # arm, note, model


def draws(n, notes=10, reps=4000):
    """Sampling error, in points, of two changes that share a control arm: (rep, change, model)."""
    out = np.empty((reps, 2, 3))
    for r in range(reps):
        x = np.mean([g[i][:, rng.integers(g[i].shape[1], size=notes)].mean(1) for i in rng.integers(len(g), size=n)], axis=0)
        out[r] = 100 * np.stack([x[1] - x[0], x[2] - x[0]])
    return out - out.mean(0)


for n in (49, 200):
    e = draws(n)
    main, other = e[:, 0], e[:, 1].mean(1)
    s, told = main.mean(1).std(), rng.permutation(other)
    print(f'{n} columns: standard error {s:.2f} points, interval about {1.96 * s:.1f} either side, 80% power at {2.8 * s:.1f}')
    if n == 49:
        for t in (0, -3, -4, -6):
            size = (main.mean(1) + t <= -3) & (((main + t) < 0).sum(1) >= 2) & (other + t < 0)
            print(f'  true loss {-t}: size and sign rules {size.mean():.0%}; all rules, if repeating a note raises its own survival by',
                  ', '.join(f'{x}: {(size & (told + x - 1.96 * s > 0)).mean():.0%}' for x in (4, 6, 8, 12)))
