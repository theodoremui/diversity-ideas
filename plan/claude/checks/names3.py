"""Do five retrieved passages push out the writer's own local names? A = notes only, B = +3 recent passages, C = +2 older ones.
Cornell and the repeat seed/wording were not used in earlier name checks. Longest-match names found in no passage. Aggregates only."""
import json,sys,numpy as np,pandas as pd
sys.path[:0]=['.','plan/claude/checks']
from src.collapse_wild.local_grounding import candidate_hits
D='data/derived/09_collapse_wild/'; R=D+'rewrites/'; M=['draft_notes_only','draft_record','draft_record_outside']
S=pd.read_parquet(R+'sample.parquet').set_index('article_id'); S=S[S.campus.isin(['cornell','dartmouth','upenn','utaustin'])]; P=json.load(open(R+'draft_passages.json'))['columns']
U={c:set().union(*map(set,json.load(open(D+f"lists/{c}_to{2026 if c=='cornell' else 2021}_consensus_primary.json")).values())) for c in S.campus.unique()}
def H(ts,n):
    o=set()
    for h in (candidate_hits(ts,n) if ts else []): h=set(h); o|={e for e in h if not any(e!=f and e.lower() in f.lower() for f in h)}
    return o
def HA(ts,n): return set().union(*map(set,candidate_hits(ts,n))) if ts else set()   # every match, so a longer borrowed form cannot hide the writer's name
rows=[]
for m in ['4b','gemma','8b']:
    X={}
    for l in open(R+f'rewrites_{m}.jsonl'):
        r=json.loads(l); b,_,v=r['mode'].partition('|')
        if b in M and r['article_id'] in S.index: X[r['article_id'],b,v or 'first']=r
    for a,c in S.iterrows():
        for v in ('first','s2','w2'):
            if any((a,k,v) not in X for k in M): continue
            ts=[c.kept_paragraphs[i][s:e] for i,s,e,_ in X[a,M[0],v].get('notes') or X[a,M[0],'first']['notes']]; n=H(ts+[P[a]['query']],U[c.campus]); q=H([p['text'] for k in ('record','outside') for p in P[a][k]],U[c.campus])
            d=[H([X[a,k,v]['text']],U[c.campus]) for k in M]; da=[HA([X[a,k,v]['text']],U[c.campus]) for k in M]; w=[len(X[a,k,v]['text'].split()) for k in M]; rows.append((m,v,c.campus,a,len(n-q),*(len(x&(n-q)) for x in da),*w,*map(len,d)))
d=pd.DataFrame(rows,columns='m v campus a N nA nB nC wA wB wC tA tB tC'.split()); d['part']=np.where(d.v!='first',d.v+' (repeat drafts)',np.where(d.campus=='cornell','cornell (untouched)','held-out')); rng=np.random.default_rng(20261225)
def f(s): return np.array([s[1]/s[0],(s[2]-s[1])/s[0],(s[3]-s[1])/s[0],(s[3]-s[2])/s[0],s[6]/s[4]-1,(s[9]-s[7])/s[7]])
def line(x,tag):
    v=x.groupby('a')[['N','nA','nB','nC','wA','wB','wC','tA','tB','tC']].sum().values.astype(float); b=np.percentile([f(v[rng.integers(len(v),size=len(v))].sum(0)) for _ in range(2000)],[2.5,97.5],axis=0).T; e=f(v.sum(0))
    print(f"{tag}: {len(v)} columns, {int(v[:,0].sum())} own names, kept {e[0]:.2f} | "+' | '.join(f'{t} {y:+.3f} [{l:+.3f},{h:+.3f}]' for t,y,(l,h) in list(zip(['','B-A','C-A','C-B','draft words C/A-1','all local names C/A-1'],e,b))[1:]))
for (q,m),x in d.groupby(['part','m']): line(x,q+' '+m)
for q,x in d.groupby('part'): line(x,'ALL MODELS '+q)
for c,x in d[(d.part=='held-out')].groupby('campus'): line(x,'ALL MODELS '+c)
