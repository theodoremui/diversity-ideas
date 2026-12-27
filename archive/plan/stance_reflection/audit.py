"""Recompute exposure by direct matrix multiplication and separate displaced reasons."""
import numpy as np
import pandas as pd

from pilot import OUT, SEED, assets, direction, unit

d = assets.load()
t, y, k = d.topic.values, d.stance.values, d.key_point.values
halves = np.array_split(np.random.default_rng(SEED).permutation(sorted(set(t))), 2)
for enc in ('mpnet', 'minilm'):
    x = unit(np.load(assets.OUT / f'argkp_{enc}.npy').astype(float))
    saved = pd.read_csv(OUT / f'{enc}.csv').set_index(['topic', 'side'])
    rows = []
    for fold, test in enumerate(halves):
        train = halves[1-fold]
        mu = unit(x[np.isin(t, train)].mean(0))
        contrasts = np.stack([x[(t == m) & (y == 1)].mean(0) - x[(t == m) & (y == -1)].mean(0) for m in train])
        u = direction(contrasts, mu)
        idx = np.flatnonzero(np.isin(t, test))
        z = x[idx]
        reflected = z - 2 * np.outer(z @ u, u)
        assert np.allclose(z, reflected - 2 * np.outer(reflected @ u, u), atol=1e-12, rtol=0)
        results = {}
        for name, corpus in [('raw', z), ('reflect', reflected)]:
            scores = z @ corpus.T
            np.fill_diagonal(scores, -np.inf)
            for suffix in ('','_exclude'):
                if suffix:
                    scores[k[idx,None] == k[idx]] = -np.inf
                top = idx[np.argpartition(-scores, 4, axis=1)[:, :5]]
                same_topic = t[top] == t[idx,None]
                same_side = y[top] == y[idx,None]
                repeat = k[top] == k[idx,None]
                results[name+'_topic5'+suffix] = same_topic.mean(1)
                results[name+'_opp5'+suffix] = (same_topic & ~same_side).mean(1)
                results[name+'_repeat'+suffix] = repeat.mean(1)
                results[name+'_other_reason'+suffix] = (same_topic & same_side & ~repeat).mean(1)
        rows.append(pd.DataFrame(dict(topic=t[idx],side=y[idx],**results)))
    check = pd.concat(rows).groupby(['topic','side']).mean()
    shared = check.columns.intersection(saved.columns)
    assert np.allclose(check[shared], saved.loc[check.index,shared], atol=1e-8, rtol=0)
    a = check.join(saved[['sentiment_opp5','pc_opp5']]).groupby(level=0).mean()
    a['delta_exclude'] = a.reflect_opp5_exclude - a.raw_opp5_exclude
    a['vs_sentiment'] = a.reflect_opp5 - a.sentiment_opp5
    a['vs_pc'] = a.reflect_opp5 - a.pc_opp5
    boot = np.random.default_rng(SEED).choice(len(a), (10000,len(a)))
    print(enc, 'verified',len(a),'topics,',len(d),'queries')
    for col in a:
        v = a[col].values * 100
        lo, hi = np.quantile(v[boot].mean(axis=1), [.025,.975])
        print(f'{col:30} {v.mean():6.2f} [{lo:6.2f}, {hi:6.2f}]')
