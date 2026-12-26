import sys,numpy as np,pandas as pd
sys.path[:0]=['scripts/09_collapse_wild','.']
from verifier_eval import add_scores,labelled
from src.collapse_wild.novelty import decide
a=add_scores(labelled()); a['flag']=a.apply(lambda r: decide(r,0.145,0.30,'same_quantity') is not None,axis=1); a['new']=a.label=='new'
rng=np.random.default_rng(20261225)
def J(x,n=4000):
    p,q=x.flag[x.new].values,~x.flag[~x.new].values
    bp=rng.beta(p.sum()+.5,(~p).sum()+.5,n); bq=rng.beta(q.sum()+.5,(~q).sum()+.5,n)   # Jeffreys draws; the cells are too small for a bootstrap
    return p.mean(),q.mean(),p.mean()+q.mean()-1,np.percentile(bp+bq-1,[2.5,97.5]).round(2),bp+bq-1
for n,x in [('follow-ups',a[a.stratum=='boundary']),('general, both desks',a[a.stratum!='boundary']),('general opinion',a[a.stratum=='general_opinion']),('general news',a[a.stratum=='general_news'])]:
    r,s,j,ci,d=J(x); print(f"{n}: n {len(x)} new {x.new.mean():.3f} recall {r:.3f} specificity {s:.3f} J {j:.3f} {ci}")
