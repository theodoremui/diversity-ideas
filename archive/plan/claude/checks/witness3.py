"""Diagnostics for the witness test: (1) own-coverage removal against a random colleague's coverage of the same year; (2) event time around first byline.
Usage: witness3.py campus last. Aggregates only."""
import pickle,sys,json,collections,numpy as np,pandas as pd
sys.path[:0]=['.','plan/claude/checks']
from lag import Y,SKIP,D
from src.collapse_wild.grounding import candidate_hits
from src.collapse_wild.pipeline import check_years
c,last=sys.argv[1],int(sys.argv[2]); check_years(c,last); K=range(1,7); rng=np.random.default_rng(20261225)
p=pickle.load(open(D+f'cache/{c}_to{last}_v8.pkl','rb')); d=p['df']; L=json.load(open(D+f'lists/{c}_to{last}_consensus_primary.json')); U=set().union(*map(set,L.values()))
first=d[d.writer.notna()&(d.writer!='')].groupby('writer').year.min(); y0=int(d.year.min()); own=collections.defaultdict(set); hits=[candidate_hits(s,U) for s in p['sents']]
for i,(w,y) in enumerate(zip(d.writer,d.year)):
    if isinstance(w,str) and w: own[w,y]|=set().union(*hits[i]) if len(hits[i]) else set()
byyear=collections.defaultdict(list); [byyear[y].append((len(v),w)) for (w,y),v in own.items()]
for y in byyear: byyear[y].sort()
def colleague(w,z):   # another writer active that year with a similar number of covered names
    b=byyear[z]; j=next(i for i,(n,x) in enumerate(b) if x==w); o=[q for q in range(max(0,j-5),min(len(b),j+6)) if q!=j]; return own[b[rng.choice(o)][1],z]
col={}; rows=[]
for i,(w,y,desk) in enumerate(zip(d.writer,d.year,d.desk)):
    if not isinstance(w,str) or not w or first[w]<=y0 or y<y0+2: continue
    s1=collections.defaultdict(set)
    for s,h in zip(p['sents'][i],hits[i]):
        if not h or SKIP.search(s): continue
        for z in set(map(int,Y.findall(s))):
            s1['loc'].add(y-z); mine=own.get((w,z),set())
            if not set(h)&mine: s1['notown'].add(y-z)
            if (w,z) in own and (w,z) not in col: col[w,z]=colleague(w,z)
            if not set(h)&col.get((w,z),set()): s1['notcolleague'].add(y-z)
    for k in K: rows.append((i,w,y,desk,k,y-k-first[w],*(float(k in s1[t]) for t in ('loc','notown','notcolleague'))))
r=pd.DataFrame(rows,columns='a w y desk k e loc notown notcolleague'.split())
def dm(v,g): 
    v=v-v.groupby(g.a).transform('mean'); return v-v.groupby([g.y,g.desk,g.k]).transform('mean')
def reg(g,cols,out,n=300):
    X=np.column_stack([dm(g[x],g) for x in cols]); yv=dm(g[out],g).values; cw,u=pd.factorize(g.w); q=len(cols)
    XX=np.zeros((len(u),q,q)); np.add.at(XX,cw,X[:,:,None]*X[:,None,:]); Xy=np.zeros((len(u),q)); np.add.at(Xy,cw,X*yv[:,None])
    b=np.linalg.solve(XX.sum(0),Xy.sum(0)); B=np.array([np.linalg.lstsq(XX[i].sum(0),Xy[i].sum(0),rcond=None)[0] for i in (rng.integers(len(u),size=len(u)) for _ in range(n))]); return b,np.percentile(B,[2.5,97.5],axis=0)
g=r[r.k<=4].copy(); g['wit']=(g.e>=0).astype(float); print(c)
for o in ['loc','notown','notcolleague']: b,q=reg(g,['wit'],o); print(f"  {o}: {b[0]:+.4f} [{q[0,0]:+.4f},{q[1,0]:+.4f}]")
g=r.copy(); ev={'e<=-4':g.e<=-4,'e=-3':g.e==-3,'e=0':g.e==0,'e=1':g.e==1,'e>=2':g.e>=2}
for t,v in ev.items(): g[t]=v.astype(float)
b,q=reg(g,list(ev),'loc'); print('  event time (e=-1,-2 set to 0):',' '.join(f"{t} {v:+.3f}[{lo:+.3f},{hi:+.3f}]" for t,v,lo,hi in zip(ev,b,*q)))
