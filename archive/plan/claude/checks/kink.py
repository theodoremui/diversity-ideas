import pandas as pd,numpy as np
r=pd.read_parquet('plan/claude/local/lag_cornell.parquet')
rng=np.random.default_rng(20261225)
for tag,g in [('news',r[r.desk=='news']),('news, no 2026',r[(r.desk=='news')&(r.year<2026)]),('opinion',r[r.desk=='opinion'])]:
    g=g[g.lag.between(1,8)]; arts=g.groupby('a')[['any']].size()
    # article-cluster bootstrap of the local share by lag
    piv=g.assign(v=g['any'].astype(int)).pivot_table(index='a',columns='lag',values='v',aggfunc=['sum','count'],fill_value=0)
    S,N=piv['sum'].values,piv['count'].values
    b=[]
    for _ in range(1000):
        i=rng.integers(len(S),size=len(S)); b.append(S[i].sum(0)/N[i].sum(0))
    b=np.array(b); m=S.sum(0)/N.sum(0)
    step=lambda x:np.log(x[...,4:6].mean(-1)/x[...,1:3].mean(-1))      # lags 5-6 against 2-3
    early=lambda x:np.log(x[...,2]/x[...,1]); turn=lambda x:np.log(x[...,4]/x[...,2]) # 2->3 ; 3->5
    print(tag,len(S),m.round(3),*(f"{n} {f(m):.2f} {np.percentile(f(b),[2.5,97.5]).round(2)}" for n,f in [('5-6 v 2-3',step),('2->3',early),('3->5 (turnover)',turn)]))
