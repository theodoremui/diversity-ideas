"""Post hoc controls for top-5 exposure. Compute exact expected counts, no Monte Carlo."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT/'plan/idea_diversity/checks'))
import known_change

SEED = 20261227
d = known_change.load()
folds = np.array_split(np.random.default_rng(SEED).permutation(sorted(d.topic.unique())),2)

def unit(x):
    return x/np.linalg.norm(x,axis=-1,keepdims=True)

def evaluate(x,train,test):
    mu = unit(x[d.topic.isin(train)].mean(0))
    diff = np.stack([x[(d.topic==m)&(d.stance==1)].mean(0)-
                     x[(d.topic==m)&(d.stance==-1)].mean(0) for m in train])
    axis = np.linalg.svd(unit(diff-np.outer(diff@mu,mu)),full_matrices=False)[2][0]
    g = d.topic.isin(test)
    z,t,y = x[g],d.topic.values[g],d.stance.values[g]
    raw = z@z.T
    np.fill_diagonal(raw,-np.inf)
    refl = raw-2*np.outer(z@axis,z@axis)
    old = np.argpartition(-raw,4,axis=1)[:,:5]
    new = np.argpartition(-refl,4,axis=1)[:,:5]
    rows = []
    for i,(before,after) in enumerate(zip(old,new)):
        opp = (t==t[i]) & (y!=y[i])
        kept = np.intersect1d(before,after)
        entered = np.setdiff1d(after,before)
        valid = entered[t[entered]==t[i]]
        pool = (t==t[i])
        pool[i] = False
        all_random = opp[pool].mean()
        pool[before] = False
        pool = np.flatnonzero(pool)
        # Hold fixed the exact retained documents and off-topic entrants.
        # Resample the on-topic entrants uniformly, or within original rank bins.
        uniform = opp[kept].sum()+len(valid)*opp[pool].mean()
        order = pool[np.argsort(-raw[i,pool])]
        rank_matched = opp[kept].sum()
        for block in np.split(order,[5,15,35,75]):
            if len(block):
                rank_matched += np.isin(block,valid).sum()*opp[block].mean()
        rows.append([t[i],y[i],opp[before].mean(),opp[after].mean(),all_random,
                     uniform/5,rank_matched/5,len(entered)])
    r = pd.DataFrame(rows,columns='topic side raw reflected all_random uniform rank_matched switched'.split())
    return r.groupby(['topic','side']).mean().groupby(level=0).mean()

for model in ['mpnet','minilm']:
    x = unit(np.load(known_change.OUT/f'argkp_{model}.npy').astype(float))
    a = pd.concat([evaluate(x,folds[1-i],test) for i,test in enumerate(folds)]).sort_index()
    check = pd.read_csv(ROOT/'archive/plan/stance_reflection'/f'{model}.csv').groupby('topic')[['raw_opp5','reflect_opp5']].mean()
    assert np.allclose(check,a[['raw','reflected']],atol=1e-8)
    print(model,'mean replacements',a.switched.mean())
    for col in ['uniform','rank_matched']:
        a['gain_vs_'+col]=a.reflected-a[col]
    b = np.random.default_rng(SEED).integers(0,len(a),(10000,len(a)))
    for col in a.drop(columns='switched'):
        v = a[col].values*100
        print(col,round(v.mean(),3),np.quantile(v[b].mean(1),[.025,.975]).round(2))
    a.to_csv(HERE/f'shuffle_{model}.csv')
