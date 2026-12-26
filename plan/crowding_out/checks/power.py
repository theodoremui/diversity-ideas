"""What can the pilot and full study resolve? Resamples saved statement scores (held-out, 6 a column): control = arm B, other = arm C.
Same statements are joined across models, so shared difficulty is kept. Statements within a column are drawn with replacement up to 15.
Run from the repository root (needs plan/claude/local/nli_*.parquet):
    uv run --frozen --group collapse-wild python plan/crowding_out/checks/power.py
"""
import numpy as np,pandas as pd
rng=np.random.default_rng(1);D=[]
for m in('4b','8b','gemma'):
    d=pd.read_parquet(f'plan/claude/local/nli_{m}.parquet');D.append(d.assign(x=(d.C>.5).astype(float)-(d.B>.5),m=m)[['a','k','m','x']])
w=pd.concat(D).pivot(index=['a','k'],columns='m',values='x').dropna();g=[v.values-0 for _,v in w.groupby('a')]
print('columns',len(g),'cross-model correlation of change',w.corr().values[np.triu_indices(3,1)].round(2))
for n in(49,200):
    e=[np.mean([g[i][rng.integers(len(g[i]),size=15)].mean() for i in rng.integers(len(g),size=n)]) for _ in range(4000)];se=100*np.std(e)
    print(n,'columns: SE %.2f points, half-width %.1f, 80%% power at %.1f'%(se,1.96*se,2.8*se),'| P(pilot estimate <= -3) if truth is 0,-3,-4,-6:',[round(float(np.mean(rng.normal(t,se,40000)<=-3)),2) for t in(0,-3,-4,-6)])
