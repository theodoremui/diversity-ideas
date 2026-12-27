"""Do writers mention a past year more if they were already publishing then? Same publication year, desk and lag; placebo = years before both groups. Aggregates only.
Usage: witness.py campus last"""
import pickle,sys,json,re,collections,numpy as np,pandas as pd
sys.path[:0]=['.','plan/claude/checks']
from lag import Y,SKIP,D
from src.collapse_wild.grounding import candidate_hits
from src.collapse_wild.pipeline import check_years
c,last=sys.argv[1],int(sys.argv[2]); check_years(c,last)
p=pickle.load(open(D+f'cache/{c}_to{last}_v8.pkl','rb')); d=p['df']; L=json.load(open(D+f'lists/{c}_to{last}_consensus_primary.json')); U=set().union(*map(set,L.values()))
first=d[d.writer.notna()&(d.writer!='')].groupby('writer').year.min(); y0=int(d.year.min()); rows=[]
for i,(w,y,desk) in enumerate(zip(d.writer,d.year,d.desk)):
    if not isinstance(w,str) or w=='' or first[w]<=y0: continue        # start year unknown for the first archive year
    ref={True:set(),False:set()}; ss=p['sents'][i]
    for s,h in zip(ss,candidate_hits(ss,U)):
        if SKIP.search(s): continue
        for z in map(int,Y.findall(s)): ref[bool(h)].add(y-z)
    for k in (1,2,3): rows.append((w,y,desk,k,first[w]<=y-k,k in ref[True],k in ref[False],any(5<=q<=12 for q in ref[True]),any(5<=q<=12 for q in ref[False]),d.words.iat[i]))
r=pd.DataFrame(rows,columns='w y desk k wit loc oth ploc poth words'.split()); r=r[(r.y>=y0+2)]
rng=np.random.default_rng(1)
def est(x,col):
    g=x.groupby(['y','desk','k']); e=x[col]-g[col].transform('mean'); f=x.wit-g.wit.transform('mean'); lw=np.log(x.words.clip(50)); lw=lw-lw.groupby([x.y,x.desk,x.k]).transform('mean')
    b=(f*lw).sum()/(lw*lw).sum(); f2=f-b*lw; cw,u=pd.factorize(x.w); n,m=np.bincount(cw,e*f2),np.bincount(cw,f2*f2); q=[n[i].sum()/m[i].sum() for i in (rng.integers(len(u),size=len(u)) for _ in range(500))]
    return n.sum()/m.sum(),np.array(q)
print(c,'articles x lag',len(r),'witness share',round(r.wit.mean(),2),'base rates',r[['loc','oth','ploc','poth']].mean().round(4).to_dict())
a,A=est(r,'loc'); o,O=est(r,'oth'); q,Q=est(r,'ploc'); 
for t,v,B in [('local past year, witness',a,A),('other past year, witness',o,O),('local years 5-12 back (placebo)',q,Q),('witness minus placebo',a-q,A-Q)]: print(f"  {t}: {v:+.4f} [{np.percentile(B,2.5):+.4f},{np.percentile(B,97.5):+.4f}]")
