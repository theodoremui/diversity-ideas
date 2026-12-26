"""Whole note statements: are those close to a passage better kept than those only the writer has? Uses saved NLI scores; rebuilds the same note sample.
Run from the repository root (needs plan/claude/local/nli_*.parquet):
    uv run --frozen --group collapse-wild python plan/crowding_out/checks/statement_split.py
"""
import json,re,numpy as np,pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
R='data/derived/09_collapse_wild/rewrites/';S=pd.read_parquet(R+'sample.parquet').set_index('article_id');S=S[S.campus.isin(['dartmouth','upenn','utaustin'])];P=json.load(open(R+'draft_passages.json'))['columns']
Z=[]
for m in('4b','8b','gemma'):
    N={}
    for l in open(R+f'rewrites_{m}.jsonl'):
        r=json.loads(l)
        if r['mode']=='draft_notes_only' and r['article_id'] in S.index:N[r['article_id']]=r['notes']
    rng=np.random.default_rng(20261225);rows=[]
    for a in S.index:
        notes=[S.kept_paragraphs[a][i][s:e] for i,s,e,_ in N[a]];notes=[n for n in notes if len(n.split())>=6];notes=[notes[k] for k in sorted(rng.choice(len(notes),min(6,len(notes)),replace=False))]
        ps=[p['text'] for k in('record','outside') for p in P[a][k]];sents=[s for p in ps for s in re.split(r'(?<=[.!?])\s+',p) if len(s.split())>3]
        v=TfidfVectorizer(stop_words='english',sublinear_tf=True).fit(notes+sents);s=(v.transform(notes)@v.transform(sents).T).toarray().max(1) if sents else np.zeros(len(notes))
        rows+=[(a,k,x) for k,x in enumerate(s)]
    Z.append(pd.read_parquet(f'plan/claude/local/nli_{m}.parquet').merge(pd.DataFrame(rows,columns=['a','k','sim']),on=['a','k'],validate='1:1').assign(m=m))
d=pd.concat(Z);assert len(d)==2700
for c in 'ABC':d[c]=(d[c]>.5).astype(float)
d['d']=100*(d.C-d.A);d['g']=pd.qcut(d.sim.rank(method='first'),3,labels=['far','mid','near']);rng=np.random.default_rng(5);pos=d.reset_index(drop=True).groupby('a').indices;d=d.reset_index(drop=True);ids=list(pos)
def ci(f,B=3000):return np.percentile([f(d.iloc[np.concatenate([pos[i] for i in rng.choice(ids,len(ids))])]) for _ in range(B)],[2.5,97.5]).round(1)
for g in('far','mid','near'):f=lambda x:x[x.g==g].d.mean();print(g,'median sim %.2f'%d[d.g==g].sim.median(),'kept A %.2f'%d[d.g==g].A.mean(),'C-A',round(f(d),1),ci(f,1500))
f=lambda x:x[x.g=='near'].d.mean()-x[x.g=='far'].d.mean();print('near minus far',round(f(d),1),ci(f,1500));print(d.groupby(['m','g'],observed=True).d.mean().unstack().round(1))
