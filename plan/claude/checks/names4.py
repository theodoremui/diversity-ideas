"""Robustness of the five-passage loss of the writer's own names: a loose match (any distinctive word of the name still in the draft),
leaving out the most influential columns, one vote per column, and a permutation of the A and C labels. Aggregates only."""
import json,re,sys,numpy as np,pandas as pd
sys.path[:0]=['.','plan/claude/checks']
from src.collapse_wild.local_grounding import candidate_hits
D='data/derived/09_collapse_wild/'; R=D+'rewrites/'; M=['draft_notes_only','draft_record','draft_record_outside']
S=pd.read_parquet(R+'sample.parquet').set_index('article_id'); S=S[S.campus.isin(['cornell','dartmouth','upenn','utaustin'])]; P=json.load(open(R+'draft_passages.json'))['columns']
U={c:set().union(*map(set,json.load(open(D+f"lists/{c}_to{2026 if c=='cornell' else 2021}_consensus_primary.json")).values())) for c in S.campus.unique()}
GEN=set('the of and for a in at hall center centre college school university department office building house student students club program council society cornell dartmouth penn pennsylvania texas ut austin campus street avenue committee association institute library'.split())
def H(ts,n):
    o=set()
    for h in (candidate_hits(ts,n) if ts else []): h=set(h); o|={e for e in h if not any(e!=f and e.lower() in f.lower() for f in h)}
    return o
rows=[]
for m in ['4b','gemma','8b']:
    X={}
    for l in open(R+f'rewrites_{m}.jsonl'):
        r=json.loads(l)
        if r['mode'] in M and r['article_id'] in S.index: X[r['article_id'],r['mode']]=r
    for a,c in S.iterrows():
        if any((a,k) not in X for k in M): continue
        ts=[c.kept_paragraphs[i][s:e] for i,s,e,_ in X[a,M[0]]['notes']]; ps=[p['text'] for k in ('record','outside') for p in P[a][k]]; pt=set(re.findall(r'\w+',' '.join(ps).lower())); n=H(ts+[P[a]['query']],U[c.campus])-H(ps,U[c.campus])
        T=[X[a,k]['text'] for k in M]; hs=[set().union(*map(set,candidate_hits([t],U[c.campus]))) for t in T]; w=[set(re.findall(r'\w+',t.lower())) for t in T]
        for e in n:
            key=[t for t in re.findall(r'\w+',e.lower()) if t not in GEN and t not in pt and len(t)>2]
            rows.append((m,c.campus,a,e in hs[0],e in hs[1],e in hs[2],*( (any(t in q for t in key) if key else np.nan) for q in w)))
d=pd.DataFrame(rows,columns='m campus a A B C lA lB lC'.split()); rng=np.random.default_rng(20261225)
def ci(x,p,q):
    g=x.dropna(subset=[p,q]).astype({p:float,q:float}).assign(d=lambda t:t[q]-t[p]).groupby('a').d.agg(['sum','size']).values; e=g[:,0].sum()/g[:,1].sum(); b=[(lambda s:s[0]/s[1])(g[rng.integers(len(g),size=len(g))].sum(0)) for _ in range(2000)]
    s=np.array([(g[:,0]*rng.choice([-1,1],len(g))).sum()/g[:,1].sum() for _ in range(10000)]); return f"{e:+.3f} [{np.percentile(b,2.5):+.3f},{np.percentile(b,97.5):+.3f}] p {np.mean(np.abs(s)>=abs(e)-1e-12):.4f} names {int(g[:,1].sum())}",g
for tag,x in (('held-out',d[d.campus!='cornell']),('cornell',d[d.campus=='cornell']),('all four',d)):
    for m,y in [('all models',x),*x.groupby('m')]:
        s,g=ci(y,'A','C'); l,_=ci(y,'lA','lC'); print(tag,m,'| exact',s,'| loose',l)
        if m=='all models':
            o=np.sort(g[:,0]); print('    columns losing / gaining / same',(g[:,0]<0).sum(),(g[:,0]>0).sum(),(g[:,0]==0).sum(),'| without the 5 largest losses',round(o[5:].sum()/g[np.argsort(g[:,0])[5:],1].sum(),3),'| mean per column',round((g[:,0]/g[:,1]).mean(),3))
