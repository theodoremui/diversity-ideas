"""Paired intervention on a maximum-mean-cosine-distance curator."""
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from test_geometry import (DRAWS, SEED, MODELS, HERE, load, draw, choose,
                            leading, unit)


def triples(need):
    # Within each topic, sides are ++-- at the reason level.
    arr = []
    for a in range(4*need):
        for b in range(4*need):
            if b//need != (a//need ^ 1): continue
            for c in range(4*need):
                if (a<2*need)!=(c<2*need):
                    arr.append((a,b,c,1 if a<2*need else -1))
    return np.asarray(arr).T


def evaluate(v,signs,verify=False):
    T,r,n,k=v.shape
    a,b,c,side=triples(n)
    flat=v.reshape(T,r*n,k)
    delta=flat[:,b]-flat[:,c]
    local=np.einsum('tjd,tjd->tj',flat[:,a],delta)
    pos,neg=flat[:,:2*n].sum(1),flat[:,2*n:].sum(1)
    center=(pos+neg)/2
    margin=local+np.einsum('td,tjd->tj',center.sum(0)-center,delta)
    signed=(pos-neg)/2
    directions=signs@signed
    # Background half-difference without the focal question, oriented toward the anchor.
    diff=(np.einsum('pd,tjd->ptj',directions,delta)*signs[:,:,None]-
          np.einsum('td,tjd->tj',signed,delta)[None,:,:])*side[None,None,:]
    if verify:
        # Directly score the two candidate-augmented corpora for a sample of triples.
        for i,j in [(0,0),(T-1,len(a)-1)]:
            for arm in [1,-1]:
                labels=arm*signs[0]*signs[0,i]*side[j]
                bg=np.concatenate([flat[t,:2*n] if labels[t]==1 else flat[t,2*n:]
                                   for t in range(T) if t!=i])
                def objective(y):
                    x=np.vstack([bg,flat[i,a[j]],flat[i,y]])
                    return (1-x@x.T).sum()/len(x)/(len(x)-1)
                actual=(objective(c[j])-objective(b[j]))*(len(bg)+2)*(len(bg)+1)/2
                assert np.isclose(actual,margin[i,j]+arm*diff[0,i,j],atol=1e-9,rtol=0)
    def win(m):
        return .5+.5*np.sign(m)
    high,low=win(margin+diff),win(margin-diff)
    return dict(local=np.broadcast_to(win(local).mean(1),high.shape[:2]),
                help=high.mean(2),harm=low.mean(2),gap=(high-low).mean(2),
                predicted=np.maximum(high-low,0).mean(2),reverse=np.maximum(low-high,0).mean(2))


def main(name):
    data,x,z,topics,need=load(name)
    rng=np.random.default_rng(SEED)
    T=len(topics)
    sums={}
    for rep in range(DRAWS):
        ix,tr,M=draw(rng,topics,need)
        tie=rng.choice([-1,1],T)
        G=M@z[tr]
        signs={k:choose(G[:,j],tie) for j,k in enumerate(['valence','length','negation'])}
        signs['pro']=np.ones(T)
        L=(TfidfVectorizer().fit_transform(data.argument.iloc[tr]).T@M.T).T
        signs['lexical']=choose(leading(L@L.T),tie)
        for m in MODELS:
            train=M@x[m][tr]
            signs[m]=choose(leading(train@train.T),tie)
        for m in MODELS:
            other=next(o for o in MODELS if m!=o)
            rules=[other,'valence','length','negation','pro','lexical']
            v=x[m][ix]
            basis=np.linalg.svd((M@x[m][tr]).T@G,full_matrices=False)[0]
            stripped=unit(v-(v@basis)@basis.T)
            for adjusted,emb in [(False,v),(True,stripped)]:
                names=['adjusted'] if adjusted else rules
                s=signs[other][None,:] if adjusted else np.stack([signs[r] for r in rules])
                res=evaluate(emb,s,verify=rep==0)
                for j,rule in enumerate(names):
                    for key,a in res.items():
                        idx=(m,rule,key)
                        sums[idx]=sums.get(idx,0)+a[j]/DRAWS
    boot=np.random.default_rng(SEED).choice(T,(10000,T))
    records=[]
    for m in MODELS:
        other=next(o for o in MODELS if m!=o)
        print(name,m,'scoring,',T,'questions')
        for rule in [other,'valence','length','negation','pro','lexical','adjusted']:
            v={k:100*sums[m,rule,k] for k in ['local','help','harm','gap','predicted','reverse']}
            diff=100*sums[m,other,'gap']-v['gap']
            def span(a):
                return np.quantile(a[boot].mean(1),[.025,.975]).round(2)
            print(rule, ' '.join(f'{k}={a.mean():.2f}' for k,a in v.items()),
                  'gap sensitivity',span(v['gap']),'geometry minus rule',span(diff))
            records.append(pd.DataFrame(dict(model=m,selector=rule,topic=list(topics),**v)))
    pd.concat(records).to_csv(HERE/f'{name}_choices.csv',index=False)


if __name__=='__main__':
    for dataset in ['ArgKP','PERSPECTRUM']: main(dataset)
