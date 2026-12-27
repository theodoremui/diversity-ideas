"""Witness test as a rate ratio, after the validity review. Poisson with article effects and year x desk x lag effects, so a
writer who names more years at every lag cannot create the result. First bylines use every named author from 2010 on.
Fixed before running: scale rival gives a ratio near 1; memory gives a ratio above 1 that survives a tenure x lag term.
Part 2 compares writers within the same entity, year and lag, and drops rows for entities the writer covered in that past year.
Usage: witness_ratio.py campus last [control]. Prints aggregates only."""
import collections,json,pickle,sys,numpy as np,pandas as pd
sys.path[:0]=['.','plan/claude/checks']
from lag import D,SKIP,Y
from src.collapse_wild import corpus
from src.collapse_wild.cleaning import HOUSE_BYLINE,writer_key
from src.collapse_wild.grounding import candidate_hits
from src.collapse_wild.pipeline import check_years
c,last=sys.argv[1],int(sys.argv[2]); check_years(c,last); rng=np.random.default_rng(20261225); K=(1,2,3,4)
p=pickle.load(open(D+f'cache/{c}_to{last}_v8.pkl','rb')); d=p['df']; lists=json.load(open(D+f'lists/{c}_to{last}_consensus_primary.json')); U=set().union(*map(set,lists.values()))
early=[corpus.load_desk(q,desk,c,2010,int(d.year.min())) for q,desk in ((corpus.NEWS_DIR,'news'),(corpus.OPINION_DIR,'opinion'))]
m=pd.concat([x[['desk','year','authors']] for x in early]+[d[['desk','year','authors']]]); m=m[m.year<=last]
start={'cornell':2016,'dartmouth':2010,'upenn':2011,'utaustin':2011}[c]   # first year both desks have a full crawl, from article counts only
first={}
for y,au in zip(m.year,m.authors):
    for a in au:
        if not HOUSE_BYLINE.search(a) and (k:=writer_key(a)): first[k]=min(y,first.get(k,9999))
for w,y in d[d.writer.notna()].groupby('writer').year.min().items(): first[w]=min(y,first.get(w,9999))
def fit(y,i,j,X,w,n=250,tol=1e-6,b=None):   # Poisson, two sets of effects removed in turn
    b=np.zeros(X.shape[1]) if b is None else b.copy(); A,B=i.max()+1,j.max()+1; ce=np.ones(B); yi,yj=np.bincount(i,w*y,A),np.bincount(j,w*y,B); div=lambda u,v:np.divide(u,v,out=np.zeros_like(u),where=v>0)
    for t in range(n):
        eb=np.exp(X@b); al=div(yi,np.bincount(i,w*eb*ce[j],A)); ce=div(yj,np.bincount(j,w*eb*al[i],B)); mu=w*eb*al[i]*ce[j]
        Z=X.copy()
        for _ in range(12):
            for q,Q in ((i,A),(j,B)): Z-=np.column_stack([div(np.bincount(q,mu*z,Q),np.bincount(q,mu,Q)) for z in Z.T])[q]
        step=np.linalg.lstsq((Z*mu[:,None]).T@Z,Z.T@(w*y-mu),rcond=None)[0]; b=b+np.clip(step,-1,1)
        if np.abs(step).max()<tol: break
    return b
def show(tag,r,cols,out,f1,f2,B=80):
    r=r[(r.groupby(f1)[out].transform('sum')>0)&(r.groupby(f2)[out].transform('sum')>0)]
    if r[out].sum()<60: print(' ',tag,'too few mentions',int(r[out].sum())); return
    i,j=(r.groupby(f).ngroup().values for f in (f1,f2)); cw,u=pd.factorize(r.w); y,X=r[out].values.astype(float),r[cols].values.astype(float); b=fit(y,i,j,X,np.ones(len(r)))
    bs=np.array([fit(y,i,j,X,np.bincount(rng.integers(len(u),size=len(u)),minlength=len(u))[cw].astype(float),40,1e-4,b) for _ in range(B)]); q=np.exp(np.percentile(bs,[2.5,97.5],axis=0))
    print(f"  {tag}: "+'; '.join(f"{k} {np.exp(v):.2f} [{lo:.2f},{hi:.2f}]" for k,v,lo,hi in zip(cols,b,*q))+f" | mentions {int(y.sum())}, writers {len(u)}, log sd {bs[:,0].std():.3f}")
hits=[candidate_hits(s,U) for s in p['sents']]; cov=collections.defaultdict(set)
for w,y,h in zip(d.writer,d.year,hits):
    if isinstance(w,str) and w: cov[w,y]|=set().union(*h) if len(h) else set()
rows,ent=[],[]
for a,(w,y,desk) in enumerate(zip(d.writer,d.year,d.desk)):
    if not isinstance(w,str) or not w or first[w]<=start or y<start+2: continue
    loc,anyy,by=set(),set(),collections.defaultdict(set)
    for s,h in zip(p['sents'][a],hits[a]):
        z=set() if SKIP.search(s) else {y-int(q) for q in Y.findall(s)}; anyy|=z; loc|=z if h else set()
        for e in h: by[e]|=z
    t=y-first[w]
    for k in K:
        rows.append((a,w,y,desk,k,t,float(t>=k),k in loc,k in anyy))
        for e,z in by.items(): ent.append((a,e,w,y,k,t,float(t>=k),k in z,e in cov.get((w,y-k),())))
r=pd.DataFrame(rows,columns='a w y desk k t wit loc any'.split()); r['tk']=r.t*r.k; g=['y','desk','k']; print(c,'clean start',start,'articles',r.a.nunique(),'writers',r.w.nunique())
def additive(o):   # the earlier linear estimate, on the same corrected rows
    dm=lambda v:(lambda u:u-u.groupby([r.y,r.desk,r.k]).transform('mean'))(v-v.groupby(r.a).transform('mean')); x=dm(r.wit); return (dm(o.astype(float))*x).sum()/(x*x).sum()
print(f"  additive estimate with corrected first bylines {additive(r['loc']):+.4f}")
if sys.argv[3:]==['control']:   # planted effects on the real rows: lag curve and tenure mix are real, mentions are invented
    base=r[r.wit==0].groupby('k')['loc'].mean(); base=r.k.map(base).values; scale=np.where(r.t>=1,1.5,1.0)*np.where(r.t>=2,1.33,1.0)
    for tag,rr in (('scale only, no memory',1.0),('scale and memory ratio 1.4',1.4)):
        res=[]
        for _ in range(12):
            r['sim']=(rng.random(len(r))<base*scale*np.where(r.wit>0,rr,1)).astype(float); q=r[(r.groupby('a').sim.transform('sum')>0)&(r.groupby(g).sim.transform('sum')>0)]
            res.append((additive(r.sim),np.exp(fit(q.sim.values,q.groupby('a').ngroup().values,q.groupby(g).ngroup().values,q[['wit']].values.astype(float),np.ones(len(q)),60,1e-4)[0])))
        res=np.array(res); print(f"  control, {tag}: additive {res[:,0].mean():+.4f} (sd {res[:,0].std():.4f}), ratio {np.exp(np.log(res[:,1]).mean()):.2f} (sd {np.log(res[:,1]).std():.2f})")
    sys.exit()
show('local, ratio',r,['wit'],'loc','a',g); show('local, with tenure x lag',r,['wit','tk'],'loc','a',g); show('local, tenure 1 to 3',r[r.t.between(1,3)],['wit'],'loc','a',g); show('any year mention',r,['wit'],'any','a',g)
for desk in ('news','opinion'): show(desk+' only',r[r.desk==desk],['wit'],'loc','a',g)
e=pd.DataFrame(ent,columns='a e w y k t wit loc cov'.split()); show('same entity, year and lag',e,['wit'],'loc',['a','e'],['e','y','k'],40); show('same, not covered by the writer then',e[~e['cov']],['wit'],'loc',['a','e'],['e','y','k'],40)
