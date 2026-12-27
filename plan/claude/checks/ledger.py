"""Token ledger of saved drafts: what share of each draft's words sits inside an n-word run found in the notes,
in the record passages, in the outside passages, or in none. Aggregates only; pre-2022 columns."""
import json,re,sys,numpy as np,pandas as pd
R='data/derived/09_collapse_wild/rewrites/'; MODES=['draft_notes_only','draft_record','draft_record_outside']
S=pd.read_parquet(R+'sample.parquet').set_index('article_id'); S=S[S.campus.isin(['cornell','dartmouth','upenn','utaustin'])]
P=json.load(open(R+'draft_passages.json'))['columns']
W=lambda t:re.findall(r'\w+',t.lower())
def g(ts,n): return {tuple(w[i:i+n]) for w in map(W,ts) for i in range(len(w)-n+1)}
def cover(w,G,n):
    m=np.zeros(len(w),bool)
    for i in range(len(w)-n+1):
        if tuple(w[i:i+n]) in G: m[i:i+n]=True
    return m
rows=[]
for model in ['4b','gemma','8b']:
    D={}
    for line in open(R+f'rewrites_{model}.jsonl'):
        r=json.loads(line)
        if r['mode'] in MODES and r['article_id'] in S.index: D[r['article_id'],r['mode']]=r
    for a,c in S.iterrows():
        if (a,MODES[0]) not in D or (model=='8b' and c.campus=='cornell'): continue
        notes=[c.kept_paragraphs[i][s:e] for i,s,e,_ in D[a,MODES[0]]['notes']]
        for n in (3,4,6):
            Gn,Gr,Go=g(notes,n),g([p['text'] for p in P[a]['record']],n),g([p['text'] for p in P[a]['outside']],n)
            for mode in MODES:
                w=W(D[a,mode]['text']); cn,cr,co=(cover(w,G,n) for G in (Gn,Gr,Go))
                rows.append((model,c.campus,a,n,mode,len(w),cn.mean(),(cr&~cn).mean(),(co&~cn&~cr).mean(),(~cn&~cr&~co).mean()))
r=pd.DataFrame(rows,columns=['model','campus','a','n','mode','words','notes','record','outside','untraced'])
r.to_parquet('plan/claude/local/ledger.parquet')
K=['words','notes','record','outside','untraced']; rng=np.random.default_rng(20261225)
for n in (3,4,6):
    for model,x in r[(r.n==n)&(r.campus!='cornell')].groupby('model'):
        t=x.pivot(index=['campus','a'],columns='mode',values=K)
        print(n,model,len(t)); print(x.groupby('mode')[K].mean().round(3).to_string())
        d=np.column_stack([(t[k][MODES[1]]-t[k][MODES[0]]).values for k in K[1:]]); blocks=t.index.get_level_values(0).values
        b=[d[np.concatenate([rng.choice(np.flatnonzero(blocks==c),(blocks==c).sum()) for c in np.unique(blocks)])].mean(0) for _ in range(2000)]
        print('  record minus notes-only (notes, record, outside, untraced):',d.mean(0).round(3),np.percentile(b,[2.5,97.5],axis=0).T.round(3).tolist())
