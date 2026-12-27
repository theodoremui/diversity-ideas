"""Whose names are in the drafts? Listed local names sorted by which input they appear in; survival by condition. Aggregates only."""
import json,sys,re,numpy as np,pandas as pd
sys.path.insert(0,'.')
from src.collapse_wild.local_grounding import candidate_hits
D='data/derived/09_collapse_wild/'; R=D+'rewrites/'; M=['draft_notes_only','draft_record','draft_record_outside']
S=pd.read_parquet(R+'sample.parquet').set_index('article_id'); S=S[S.campus.isin(['cornell','dartmouth','upenn','utaustin'])]
P=json.load(open(R+'draft_passages.json'))['columns']
L={c:json.load(open(D+f"lists/{c}_to{2026 if c=='cornell' else 2021}_consensus_primary.json")) for c in S.campus.unique()}
H=lambda ts,n:set().union(*candidate_hits(ts,n)) if ts else set()
rows=[]
for m in ['4b','gemma','8b']:
    X={}
    for l in open(R+f'rewrites_{m}.jsonl'):
        r=json.loads(l)
        if r['mode'] in M and r['article_id'] in S.index: X[r['article_id'],r['mode']]=r
    for a,c in S.iterrows():
        if (a,M[0]) not in X or (m=='8b' and c.campus=='cornell'): continue
        U=set().union(*map(set,L[c.campus].values()))
        n=H([c.kept_paragraphs[i][s:e] for i,s,e,_ in X[a,M[0]]['notes']]+[P[a]['query']],U); r=H([p['text'] for p in P[a]['record']],U)
        A,B=H([X[a,M[0]]['text']],U),H([X[a,M[1]]['text']],U)
        rows.append((m,c.campus,a,len(n-r),len(r-n),len(n&r),len(A&(n-r)),len(B&(n-r)),len(A&(r-n)),len(B&(r-n)),len(A&n&r),len(B&n&r),len(A-n-r),len(B-n-r)))
d=pd.DataFrame(rows,columns='m campus a N_only R_only both A_N B_N A_R B_R A_both B_both A_none B_none'.split()); rng=np.random.default_rng(20261225)
for m,x in d[d.campus!='cornell'].groupby('m'):
    s=x.iloc[:,3:].sum(); f=lambda s:np.array([s.A_N/s.N_only,s.B_N/s.N_only,(s.B_N-s.A_N)/s.N_only,(s.B_R-s.A_R)/len(x),(s.B_N-s.A_N)/len(x),(s.B_both-s.A_both)/len(x),(s.B_none-s.A_none)/len(x)])
    k=[f(x.iloc[rng.integers(len(x),size=len(x)),3:].sum()) for _ in range(500)]
    print(m,len(x),'exclusive notes names',int(s.N_only),'record-only',int(s.R_only),'both',int(s.both)); 
    for t,v,q in zip(['notes-only-name survival A','same B','difference','names per draft gained: record-only','notes-only','both','neither'],f(s),np.percentile(k,[2.5,97.5],axis=0).T): print(f'   {t}: {v:.3f} {q.round(3)}')
