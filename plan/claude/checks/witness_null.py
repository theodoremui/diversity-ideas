"""Null check for the witness test: shuffle each article's whole reference pattern across articles of the same year and desk, then re-estimate.
The mean should be near zero, and the spread shows what the design can resolve. Usage: witness_null.py campus last. Aggregates only."""
import pickle,sys,json,numpy as np,pandas as pd
sys.path[:0]=['.','plan/claude/checks']
from lag import Y,SKIP,D
from src.collapse_wild.grounding import candidate_hits
from src.collapse_wild.pipeline import check_years
c,last=sys.argv[1],int(sys.argv[2]); check_years(c,last); rng=np.random.default_rng(20261225)
p=pickle.load(open(D+f'cache/{c}_to{last}_v8.pkl','rb')); d=p['df']; L=json.load(open(D+f'lists/{c}_to{last}_consensus_primary.json')); U=set().union(*map(set,L.values()))
first=d[d.writer.notna()&(d.writer!='')].groupby('writer').year.min(); y0=int(d.year.min()); rows=[]
for i,(w,y,desk) in enumerate(zip(d.writer,d.year,d.desk)):
    if not isinstance(w,str) or not w or first[w]<=y0 or y<y0+2: continue
    A=set(); ss=[s for s in p['sents'][i] if Y.search(s) and not SKIP.search(s)]
    for s,h in zip(ss,candidate_hits(ss,U) if ss else []):
        if h: A|={y-int(z) for z in Y.findall(s)}
    rows.append((w,y,desk,y-first[w],*(float(k in A) for k in (1,2,3,4))))
r=pd.DataFrame(rows,columns='w y desk t k1 k2 k3 k4'.split()); O=r[['k1','k2','k3','k4']].values; W=np.column_stack([(r.t>=k).astype(float) for k in (1,2,3,4)])
g=r.groupby(['y','desk']).ngroup().values; G=g.max()+1
def dm(M):
    M=M-M.mean(1,keepdims=True); m=np.zeros((G,4)); np.add.at(m,g,M); return M-(m/np.bincount(g)[:,None])[g]
F=dm(W); est=lambda O:(F*dm(O)).sum()/(F*F).sum(); real=est(O); cells=[np.flatnonzero(g==j) for j in range(G)]; null=[]
for _ in range(400):
    i=np.arange(len(O)); 
    for q in cells: i[q]=rng.permutation(q)
    null.append(est(O[i]))
null=np.array(null); print(c,'articles',len(r),f'real {real:+.4f} null mean {null.mean():+.4f} sd {null.std():.4f} share of shuffles as large {np.mean(null>=real):.4f}','tenure in years, share of articles',r.t.clip(upper=5).value_counts(normalize=True).sort_index().round(2).to_dict())
