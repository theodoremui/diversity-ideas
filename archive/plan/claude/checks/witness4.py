"""Is the arrival-year jump autobiographical? Same within-article test by desk, and without first-person sentences. Usage: witness4.py campus last"""
import pickle,sys,json,re,numpy as np,pandas as pd
sys.path[:0]=['.','plan/claude/checks']
from lag import Y,SKIP,D
from src.collapse_wild.grounding import candidate_hits
from src.collapse_wild.pipeline import check_years
c,last=sys.argv[1],int(sys.argv[2]); check_years(c,last); rng=np.random.default_rng(20261225); I=re.compile(r"\b(?:I|my|me|we|our|us)\b",re.I)
p=pickle.load(open(D+f'cache/{c}_to{last}_v8.pkl','rb')); d=p['df']; L=json.load(open(D+f'lists/{c}_to{last}_consensus_primary.json')); U=set().union(*map(set,L.values()))
first=d[d.writer.notna()&(d.writer!='')].groupby('writer').year.min(); y0=int(d.year.min()); rows=[]
for i,(w,y,desk) in enumerate(zip(d.writer,d.year,d.desk)):
    if not isinstance(w,str) or not w or first[w]<=y0 or y<y0+2: continue
    A,B=set(),set(); ss=[s for s in p['sents'][i] if Y.search(s) and not SKIP.search(s)]
    for s,h in zip(ss,candidate_hits(ss,U) if ss else []):
        if h:
            q={y-int(z) for z in Y.findall(s)}; A|=q; B|=set() if I.search(s) else q
    for k in (1,2,3,4): rows.append((i,w,y,desk,k,float(y-k>=first[w]),float(k in A),float(k in B)))
r=pd.DataFrame(rows,columns='a w y desk k wit loc nofp'.split())
def go(g,o):
    dm=lambda v:(lambda u:u-u.groupby([g.y,g.desk,g.k]).transform('mean'))(v-v.groupby(g.a).transform('mean'))
    f,e=dm(g.wit),dm(g[o]); cw,u=pd.factorize(g.w); n,m=np.bincount(cw,e*f),np.bincount(cw,f*f); b=[n[i].sum()/m[i].sum() for i in (rng.integers(len(u),size=len(u)) for _ in range(400))]
    return f"{n.sum()/m.sum():+.4f} [{np.percentile(b,2.5):+.4f},{np.percentile(b,97.5):+.4f}] ({len(u)} writers)"
print(c,'| news',go(r[r.desk=='news'],'loc'),'| opinion',go(r[r.desk=='opinion'],'loc'),'| no first person',go(r,'nofp'))
