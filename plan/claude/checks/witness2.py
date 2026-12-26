"""Within-article witness test. Outcome: article mentions the year k years back (k=1..4) in a sentence with a local name.
Article effects remove seniority, length, beat and style; year x desk x lag effects remove the shared decay curve.
'not own': drops references whose local names all appeared in the writer's own articles dated in that past year. Usage: witness2.py campus last"""
import pickle,sys,json,collections,numpy as np,pandas as pd
sys.path[:0]=['.','plan/claude/checks']
from lag import Y,SKIP,D
from src.collapse_wild.grounding import candidate_hits
from src.collapse_wild.pipeline import check_years
c,last=sys.argv[1],int(sys.argv[2]); check_years(c,last); K=(1,2,3,4)
p=pickle.load(open(D+f'cache/{c}_to{last}_v8.pkl','rb')); d=p['df']; L=json.load(open(D+f'lists/{c}_to{last}_consensus_primary.json')); U=set().union(*map(set,L.values()))
first=d[d.writer.notna()&(d.writer!='')].groupby('writer').year.min(); y0=int(d.year.min()); own=collections.defaultdict(set); hits=[candidate_hits(s,U) for s in p['sents']]
for i,(w,y) in enumerate(zip(d.writer,d.year)):
    if isinstance(w,str) and w: own[w,y].update(*hits[i]) if hits[i] else None
rows=[]
for i,(w,y,desk) in enumerate(zip(d.writer,d.year,d.desk)):
    if not isinstance(w,str) or not w or first[w]<=y0 or y<y0+2: continue
    loc,notown,oth=set(),set(),set()
    for s,h in zip(p['sents'][i],hits[i]):
        if SKIP.search(s): continue
        for z in set(map(int,Y.findall(s))):
            if h: loc.add(y-z); (notown.add(y-z) if not set(h)&own.get((w,z),set()) else None)
            else: oth.add(y-z)
    for k in K: rows.append((i,w,y,desk,k,float(first[w]<=y-k),float(k in loc),float(k in notown),float(k in oth)))
r=pd.DataFrame(rows,columns='a w y desk k wit loc notown oth'.split()); rng=np.random.default_rng(20261225)
def dm(v): v=v-v.groupby(r.a).transform('mean'); return v-v.groupby([r.y,r.desk,r.k]).transform('mean')
f=dm(r.wit); cw,u=pd.factorize(r.w); m=np.bincount(cw,f*f); idx=[rng.integers(len(u),size=len(u)) for _ in range(600)]
print(c,'articles',r.a.nunique(),'writers',len(u),'with witness variation within an article',int((r.groupby('a').wit.nunique()>1).sum()))
for sub in ['loc','notown','oth']:
    n=np.bincount(cw,dm(r[sub])*f); b=[n[i].sum()/m[i].sum() for i in idx]; base=r[r.wit==0][sub].mean(); e=n.sum()/m.sum()
    print(f"  {sub}: {e:+.4f} [{np.percentile(b,2.5):+.4f},{np.percentile(b,97.5):+.4f}] base {base:.4f} relative {e/base:+.0%}")
