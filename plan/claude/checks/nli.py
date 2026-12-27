"""Is each note sentence still stated in the draft? Local NLI, best of 2 closest three-sentence windows. Usage: nli.py model. Aggregates only."""
import os,sys,json,re,time
os.environ['HF_HOME']='/Volumes/TheodoreMui/hf_cache'; os.environ['HF_HUB_OFFLINE']='1'
import numpy as np,pandas as pd,torch
from sentence_transformers import CrossEncoder
from sklearn.feature_extraction.text import TfidfVectorizer
m=sys.argv[1]; R='data/derived/09_collapse_wild/rewrites/'; M=['draft_notes_only','draft_record','draft_record_outside']
S=pd.read_parquet(R+'sample.parquet').set_index('article_id'); S=S[S.campus.isin(['dartmouth','upenn','utaustin'])]
X={}
for l in open(R+f'rewrites_{m}.jsonl'):
    r=json.loads(l)
    if r['mode'] in M and r['article_id'] in S.index: X[r['article_id'],r['mode']]=r
rng=np.random.default_rng(20261225); pairs=[]; meta=[]; A=list(S.index); wrong=dict(zip(A,np.roll(A,1)))
for a in A:
    notes=[S.kept_paragraphs[a][i][s:e] for i,s,e,_ in X[a,M[0]]['notes']]
    notes=[n for n in notes if len(n.split())>=6]
    notes=[notes[k] for k in sorted(rng.choice(len(notes),min(6,len(notes)),replace=False))]
    for cond,src in [('A',(a,M[0])),('B',(a,M[1])),('C',(a,M[2])),('mismatch',(wrong[a],M[0]))]:
        ss=re.split(r'(?<=[.!?])\s+',X[src]['text'].strip()); win=[' '.join(ss[i:i+3]) for i in range(max(1,len(ss)-2))]
        v=TfidfVectorizer().fit(win+notes); sim=(v.transform(notes)@v.transform(win).T).toarray()
        for k,n in enumerate(notes):
            for w in np.argsort(-sim[k])[:2]: pairs.append((win[w],n)); meta.append((a,S.campus[a],cond,k))
t=time.time(); ce=CrossEncoder('cross-encoder/nli-deberta-v3-base',device='mps' if torch.backends.mps.is_available() else 'cpu',max_length=256)
lab=ce.model.config.id2label; e=[k for k,v in lab.items() if v.lower().startswith('entail')][0]
q=torch.softmax(torch.tensor(ce.predict(pairs,batch_size=32,show_progress_bar=False)),1)[:,e].numpy()
d=pd.DataFrame(meta,columns=['a','campus','cond','k']).assign(p=q).groupby(['campus','a','cond','k']).p.max().unstack('cond').reset_index()
d.to_parquet(f'plan/claude/local/nli_{m}.parquet')
s=d.assign(**{c:d[c]>.5 for c in ['A','B','C','mismatch']}).groupby(['campus','a'])[['A','B','C','mismatch']].mean()
print(m,len(d),'notes',len(s),'columns; stated in draft',s.mean().round(3).to_dict(),round(time.time()-t),'s')
for tag,z in (('B-A',(s.B-s.A).values),('C-A',(s.C-s.A).values),('C-B',(s.C-s.B).values)):
    b=[z[rng.integers(len(z),size=len(z))].mean() for _ in range(2000)]; print('  ',tag,'%+.3f'%z.mean(),np.percentile(b,[2.5,97.5]).round(3))
