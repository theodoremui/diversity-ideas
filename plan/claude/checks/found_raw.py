"""Does the found-versus-constructed gap come from subtracting the placebo? Raw similarity beside excess, and records of at most 200 sentences."""
import sys,numpy as np,pandas as pd
sys.path[:0]=['scripts/09_collapse_wild','.']
from verifier_eval import add_scores,labelled
from sklearn.metrics import roc_auc_score as auc
a=add_scores(labelled()); P=pd.read_parquet('data/derived/09_collapse_wild/novelty/features_paraphrases_mpnet.parquet'); rng=np.random.default_rng(20261225); f=a.stratum=='boundary'
print('paraphrases',len(P),'columns',[x for x in P.columns if 'sim' in x or x in('record_n','excess')]); print('records over 200:',int((a.record_n>200).sum()),'of',len(a),'; general',int(((a.record_n>200)&~f).sum()),'of',int((~f).sum()))
for col in ('sim_record','excess'):
    for tag,x in (('all sizes',a),('records of 200 or fewer',a[a.record_n<=200])):
        N=x[x.label=='new'][col].values; fu,ge=(x[(x.label=='stated')&(m.loc[x.index])][col].values for m in (f,~f)); pa=P[col].dropna().values
        s=lambda n,o:auc(np.r_[np.zeros(len(n)),np.ones(len(o))],np.r_[n,o]); b=[]
        for _ in range(1500):
            q=lambda v:v[rng.integers(len(v),size=len(v))]; n=q(N); u,v,w=s(n,q(fu)),s(n,q(ge)),s(n,q(pa)); b.append((u,v,w,u-v,w-u,w-v))
        u,v,w=s(N,fu),s(N,ge),s(N,pa); print(col,tag,f'new {len(N)}, follow-up {len(fu)}, general {len(ge)}'); [print(f'   {t} {e:.3f} {c.round(2)}') for t,e,c in zip(['follow-up','general','paraphrase','follow-up minus general','paraphrase minus follow-up','paraphrase minus general'],(u,v,w,u-v,w-u,w-v),np.percentile(b,[2.5,97.5],axis=0).T)]
