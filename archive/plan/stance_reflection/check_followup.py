"""Independent score checks and interaction diagnostics using cached features."""
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from factor_test import inputs
from pilot import OUT, unit, assets
from transfer import training, CACHE, examples, corpus


def check_transfer(enc):
    rows,_ = examples()
    tab = pd.read_csv(OUT / ('transfer_'+enc+'.csv'))
    tab = tab.loc[~tab.alt].set_index('cid')
    pool = np.load(CACHE / (enc+'.npz'))
    assert np.array_equal(pool['ids'],corpus()[0])
    vectors = dict(zip(pool['ids'],unit(pool['x'].astype(float))))
    axis = training(enc)[0]['reflect']
    for c, saved in tab.iterrows():
        ids,side = zip(*[(p,s) for cid,_,s,p,_ in rows if cid==c])
        assert len(set(ids)) == len(ids)
        z,y = np.stack([vectors[k] for k in ids]),np.asarray(side)
        mirrored = z-2*np.outer(z@axis,axis)
        assert np.allclose(z@z.T,mirrored@mirrored.T,rtol=0,atol=1e-12)
        # Recheck with direct matrix products and separate loops over each side.
        for col,mat in [('raw',z@z.T),('reflect',z@mirrored.T)]:
            means = []
            for s in set(y):
                by_query = []
                for i in np.flatnonzero(y==s):
                    other = mat[i,y!=s]
                    same = mat[i,(y==s)&(np.arange(len(y))!=i)]
                    by_query.append(np.mean((1+np.sign(other[:,None]-same))/2))
                means.append(np.mean(by_query))
            assert abs(np.mean(means)-saved[col])<1e-8
    print(enc,'verified',len(tab),'claims',len(rows),'reason slots')
    return axis


def geometry(enc,u):
    train,test = inputs()
    data = np.load(CACHE/f'factor_{enc}.npz')
    assert np.array_equal(data['test'],test.text)
    z = data['x'][len(train):]
    assert np.allclose(np.linalg.norm(z,axis=1),1)
    groups = test.groupby(['policy','frame','reason'])
    # For each option, form the good outcome minus bad outcome contrast.
    order = np.stack([g.index for _,g in groups])
    assert np.all(test.target.values[order]==[1,1,-1,-1])
    assert np.all(test.value.values[order]==[1,-1,1,-1])
    a,b,c,d = z[order].transpose(1,0,2)
    plus,minus = a-b,c-d
    cos = (unit(plus)*unit(minus)).sum(1)
    print(enc,'blocks',len(order),'contrast cosine median',np.median(cos),
          'quartiles',np.quantile(cos,[.25,.75]))
    print('fraction with sign reversal along ArgKP axis',np.mean((plus@u)*(minus@u)<0))
    # Independently reconstruct paired decisions with explicit indexing.
    tr = data['x'][:len(train)]
    t,v,h = Ridge(alpha=1.).fit(tr,train[['target','value','side']]).predict(z).T
    m = np.load(CACHE/'factor_nli.npy')
    methods = dict(shift=z@u,direct=h,value=v,product=t*v,nli=m)
    methods = {enc+'_'+k if k!='nli' else k:s for k,s in methods.items()}
    expected = pd.read_csv(OUT/'factor_test.csv').groupby('aligned')[list(methods)].mean()
    for key,p in methods.items():
        deltas = p[order[:,0]]-p[order[:,1]],p[order[:,2]]-p[order[:,3]]
        # For fixed q, swapping the option reverses which outcome signals opposition.
        diffs = []
        for j,indices in enumerate(order):
            same_block = test.loc[indices[0]]
            q = test[(test.policy==same_block.policy)&(test.frame==same_block.frame)&
                     (test.reason!=same_block.reason)]
            diff = np.stack([p[q.index]*q.side.values*dp[j]*sign for sign,dp in zip((1,-1),deltas)])
            diffs.append(np.where(q.target.values==1,diff,diff[::-1]))
        margins = np.hstack(diffs)
        both = np.all(margins>0,axis=0)
        possible = np.mean(deltas[0]*deltas[1]<0)
        assert both.mean() <= possible+1e-10
        acc = (.5+.5*np.sign(margins)).mean(1)
        assert np.allclose(acc,expected[key].values[::-1])
        print(key,'pair success ceiling %.2f achieved %.2f balanced %.2f' %
              (100*possible,100*both.mean(),100*acc.mean()))


if __name__=='__main__':
    for enc in ['MiniLM','MPNet']:
        geometry(enc,check_transfer(enc.lower()))
