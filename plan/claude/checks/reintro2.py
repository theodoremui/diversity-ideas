import sys,numpy as np,pandas as pd
c=sys.argv[1]; r=pd.read_parquet(f'plan/claude/local/reintro_{c}.parquet'); rng=np.random.default_rng(20261225)
def fit(m,w=None):
    X=np.column_stack([np.ones(len(m)),np.log(m.gap),m.local,m.intake,m.local&m.intake]).astype(float); y=m.expl.values.astype(float)
    s=np.sqrt(w) if w is not None else np.ones(len(m)); return np.linalg.lstsq(X*s[:,None],y*s,rcond=None)[0]
for tag,m in [('gap 30-150, one crossing only',r[r.gap.between(30,150)&(r.intake!=r.winter)]),('gap 60-130',r[r.gap.between(60,130)&(r.intake!=r.winter)]),('pre-2022',r[(r.date<'2022-01-01')&r.gap.between(30,150)&(r.intake!=r.winter)])]:
    b=fit(m); codes,u=pd.factorize(m.name); k=[]
    for _ in range(500): w=np.bincount(rng.integers(len(u),size=len(u)),minlength=len(u))[codes].astype(float); k.append(fit(m,w))
    q=np.percentile(k,[2.5,97.5],axis=0)
    print(c,tag,len(m),'local intake effect %.4f [%.4f,%.4f]'%(b[3]+b[4],*np.percentile(np.array(k)[:,3]+np.array(k)[:,4],[2.5,97.5])),'local minus national %.4f [%.4f,%.4f]'%(b[4],q[0,4],q[1,4]))
