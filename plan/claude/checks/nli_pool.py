"""Pools the three nli.py outputs: share of note statements still supported by the draft, one value per column. Aggregates only."""
import numpy as np,pandas as pd
rng=np.random.default_rng(20261225); T=[]
for m in ('8b','4b','gemma'):
    d=pd.read_parquet(f'plan/claude/local/nli_{m}.parquet'); T.append(d.assign(**{c:(d[c]>.5).astype(float) for c in 'ABC'}).groupby('a')[['A','B','C']].mean())
P=sum(T)/len(T); print('pooled over three models',len(P),'columns',P.mean().round(3).to_dict())
for t,z in (('B-A',(P.B-P.A).values),('C-A',(P.C-P.A).values)): print('  ',t,f'{z.mean():+.3f}',np.percentile([z[rng.integers(len(z),size=len(z))].mean() for _ in range(4000)],[2.5,97.5]).round(3))
