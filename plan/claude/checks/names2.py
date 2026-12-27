"""Q after review: longest-match names only, a dose test (record, then record plus outside passages), and a split by notes length over draft length.
Predictions fixed first: copying from a full prompt means larger losses where the notes nearly fill the draft, and more imports with more passages."""
import json,sys,numpy as np,pandas as pd
sys.path.insert(0,'.')
from src.collapse_wild.local_grounding import candidate_hits
D='data/derived/09_collapse_wild/'; R=D+'rewrites/'; M=['draft_notes_only','draft_record','draft_record_outside']
S=pd.read_parquet(R+'sample.parquet').set_index('article_id'); S=S[S.campus.isin(['dartmouth','upenn','utaustin'])]; P=json.load(open(R+'draft_passages.json'))['columns']
U={c:set().union(*map(set,json.load(open(D+f"lists/{c}_to2021_consensus_primary.json")).values())) for c in S.campus.unique()}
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
        ts=[c.kept_paragraphs[i][s:e] for i,s,e,_ in X[a,M[0]]['notes']]; n=H(ts+[P[a]['query']],U[c.campus]); r,o=(H([p['text'] for p in P[a][k]],U[c.campus]) for k in ('record','outside'))
        A,B,C=(H([X[a,k]['text']],U[c.campus]) for k in M); N=n-r-o; Rr=r-n
        rows.append((m,a,len(N),*(len(q&N) for q in (A,B,C)),*(len(q&Rr) for q in (A,B,C)),sum(len(t.split()) for t in ts)/max(1,len(X[a,M[0]]['text'].split()))))
d=pd.DataFrame(rows,columns='m a N nA nB nC rA rB rC fill'.split()); rng=np.random.default_rng(20261225)
def line(x,tag):
    v=x[['N','nA','nB','nC','rA','rB','rC']].values.astype(float); f=lambda s,k:np.array([(s[2]-s[1])/s[0],(s[3]-s[1])/s[0],(s[5]-s[4])/k,(s[6]-s[4])/k]); b=[f(v[rng.integers(len(v),size=len(v))].sum(0),len(v)) for _ in range(1500)]
    print(' ',tag,len(x),'columns',int(v[:,0].sum()),'names |',' | '.join(f'{t} {e:+.3f} [{l:+.3f},{h:+.3f}]' for t,e,l,h in zip(['own names kept, record','own kept, record+outside','imports per draft, record','imports, record+outside'],f(v.sum(0),len(v)),*np.percentile(b,[2.5,97.5],axis=0))))
for m,x in d.groupby('m'):
    print(m,'median notes/draft length',round(x.fill.median(),2)); line(x,'all'); line(x[x.fill<=x.fill.median()],'short notes'); line(x[x.fill>x.fill.median()],'long notes')
v=d.groupby('a')[['N','nA','nB','nC','rA','rB','rC']].sum(); print('all models together'); line(v,'column totals over three models')
