"""Run from repo root. Uses only public data and cached text embeddings."""
import json
from pathlib import Path
import re
import sys
import numpy as np
import pandas as pd
from nltk.sentiment import SentimentIntensityAnalyzer
from sklearn.feature_extraction.text import TfidfVectorizer

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import known_change as assets

SEED = 20261228
DRAWS = 200
MODELS = ['minilm','mpnet']
W = np.array([[1,1,-1,-1],[1,-1,1,-1],[1,-1,-1,1]],float)/4


def unit(x):
    return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1.e-12)


def load(name):
    if name=='ArgKP':
        d=assets.load()
        x={m:unit(np.load(assets.OUT/f'argkp_{m}.npy').astype(float)) for m in MODELS}
        need=2
    else:
        def read(stem):
            path = assets.ROOT/'data/external/perspectrum'/f'{stem}_v1.0.json'
            return json.loads(path.read_text())
        pool={p['pId']:p for p in read('perspective_pool')}
        split=read('dataset_split')
        rows=[]
        used=set()
        for c in sorted(read('perspectrum_with_answers'),key=lambda c:c['cId']):
            if split[str(c['cId'])]!='test': continue
            groups=c['perspectives']
            if min(sum(g['stance_label_3']==s for g in groups) for s in ('SUPPORT','UNDERMINE'))<3: continue
            texts={pool[i]['text'].lower().strip() for g in groups for i in g['pids']}
            if texts & used: continue
            kept=[]
            for j,g in enumerate(groups):
                p=next((i for i in g['pids'] if pool[i]['source']!='paraphrase'),g['pids'][0])
                kept.append([c['cId'],1 if g['stance_label_3']=='SUPPORT' else -1,j,pool[p]['text'],p])
            if len({r[3].lower().strip() for r in kept})!=len(kept): continue
            rows.extend(kept)
            used.update(texts)
        d=pd.DataFrame(rows,columns=['topic','stance','key_point','argument','pid'])
        x={}
        for m in MODELS:
            cache=np.load(assets.ROOT/'data/derived/stance_reflection'/f'{m}.npz')
            idx=pd.Index(cache['ids']).get_indexer(d.pid)
            assert min(idx)>=0 and (cache['texts'][idx]==d.argument).all()
            x[m]=unit(cache['x'][idx].astype(float))
        need=1
    topics={}
    for t,part in d.groupby('topic'):
        groups=[[p.index.to_numpy() for _,p in part[part.stance==s].groupby('key_point') if len(p)>=need] for s in (1,-1)]
        if min(map(len,groups))>=3: topics[t]=groups
    assert all(len(v)==len(d) for v in x.values())
    vdr=SentimentIntensityAnalyzer()
    z=np.column_stack([[vdr.polarity_scores(t)['compound'] for t in d.argument],d.argument.str.split().str.len(),
                       d.argument.str.contains(r"\b(?:no|not|never|cannot|without|none|neither|nor)\b|n't\b",flags=re.I)])
    return d,x,z,topics,need


def leading(gram):
    scale=np.sqrt(np.maximum(1e-14,np.diag(gram)))
    return np.linalg.eigh(gram/np.outer(scale,scale))[1][:,-1]


def choose(v,tie):
    return np.where(abs(v)<1e-10,tie,np.sign(v))


def contrasts(x):
    return np.einsum('ki,tij->tkj',W,x)


def wins(contrast):
    # Squared contrast length maximizes the sum of the two within-pair products.
    q=(contrast**2).sum(-1)
    good = np.isclose(q,q.max(1,keepdims=True),rtol=1e-10,atol=1e-12)
    return good[:,0]/good.sum(1)


def draw(rng,topics,need):
    test,train=[],[]
    for groups in topics.values():
        a,b=[],[]
        for gs in groups:
            order=rng.permutation(len(gs))
            a.extend(rng.choice(gs[j],need,replace=False) for j in order[:2])
            b.append([gs[j] for j in order[2:]])
        train.append(b)
        test.append(a)
    idx=np.array(test)
    flat=idx.ravel()
    left=[p for sides in train for gs in sides for p in gs]
    refs=np.concatenate(left)
    assert len(np.unique(flat))==len(flat) and not np.intersect1d(flat,refs).size
    mat=np.zeros((len(topics),len(refs)))
    pos=0
    for i,sides in enumerate(train):
        for s,gs in zip([1,-1],sides):
            for p in gs:
                mat[i,pos:pos+len(p)]=s/(len(gs)*len(p))
                pos+=len(p)
    return idx,refs,mat


def check_id(x,sign):
    # Check the predicted gap by constructing the actual collections.
    t,_,need,_=x.shape
    a=x.reshape(t,2,2*need,-1)
    cen=a.mean(2)
    m=cen.mean(1).mean(0)
    h=(sign[:,None]*(cen[:,0]-cen[:,1])/2).mean(0)
    n=t*2*need
    w=(2*need-1)/(n-1)
    for s in [1,-1]:
        y=a[np.arange(t),(s*sign<0).astype(int)]
        q=y.reshape(n,-1)
        d=1-q@q.T
        np.fill_diagonal(d,0)
        total=d.sum()/n/(n-1)
        assert np.isclose(total,n/(n-1)*(1-np.sum((m+s*h)**2)),atol=1e-12,rtol=0)
        same=np.repeat(np.arange(t),2*need)
        mask=same[:,None]!=same[None,:]
        assert np.isclose(total,w*d[~mask].sum()/t/(2*need)/(2*need-1)+(1-w)*d[mask].mean())
    # For a partition, the two paired dot products and contrast norm rank identically.
    f=x.mean(2)
    vals=np.stack([(f[:,0]*f[:,i]).sum(1)+(f[:,j]*f[:,k]).sum(1)
                   for i,j,k in [(1,2,3),(2,1,3),(3,1,2)]],axis=1)
    q=(contrasts(f)**2).sum(-1)
    assert np.allclose(vals-vals[:,:1],4*(q-q[:,:1]))


def screen(name):
    data,x,z,topics,need=load(name)
    rng=np.random.default_rng(SEED)
    T=len(topics)
    n=T*2*need
    print(name,'topics',T,'per collection',n,'draws',DRAWS)
    print('within pair share',(2*need-1)/(n-1))
    results=[]; quartets=[]; geometry={}
    for draw_id in range(DRAWS):
        ix,tr,M=draw(rng,topics,need)
        tie=rng.choice([-1,1],T)
        G=M@z[tr]
        signs={k:choose(G[:,j],tie) for j,k in enumerate(['valence','length','negation'])}
        signs.update(pro=np.ones(T),randomExpectation=None)
        # Fit the lexical selector exclusively on training reasons.
        lex=TfidfVectorizer().fit_transform(data.argument.iloc[tr])
        L=(lex.T@M.T).T
        signs['lexical']=choose(leading(L@L.T),tie)
        for model in MODELS:
            train=M@x[model][tr]
            signs[model]=choose(leading(train@train.T),tie)
        for model in MODELS:
            other=next(m for m in MODELS if m!=model)
            v=x[model][ix]
            d=contrasts(v.mean(2))
            if draw_id==0: check_id(v,signs[other])
            train=M@x[model][tr]
            # Project away the subspace of training contrast covariance with cue differences.
            basis=np.linalg.svd(train.T@G,full_matrices=False)[0]
            resid=d[:,0]-(d[:,0]@basis)@basis.T
            # Mean shift on random balanced splits retaining one whole reason per side.
            sq=(d*d).sum(-1)
            diag=sq[:,0].mean()
            mix=sq[:,1:].mean()
            full=(v.mean((1,2)).mean(0)**2).sum()
            # Random one text per reason, exact complement, ArgKP only.
            full4=((v[:,:,0]-v[:,:,1])**2).sum(-1).sum(1).mean()/64 if need==2 else np.nan
            record=dict(draw=draw_id,model=model,side=diag,balanced=mix,four=full4,
                        within_change=2*need/(2*need-1)*(mix-diag),
                        balancedD=n/(n-1)*(1-full-mix/T))
            for label,s in signs.items():
                if s is None: continue
                h=(s[:,None]*d[:,0]).mean(0)
                record[label]=h@h
                record[label+'_asym']=2*(v.mean((0,1,2))@h)
            for label,delta in [('main',d[:,0]),('adjusted',resid),('mixed1',d[:,1]),('mixed2',d[:,2])]:
                K=delta@delta.T
                for rule,s in signs.items():
                    if s is None or (label!='main' and rule!=other):continue
                    key=(model,label,rule)
                    if key not in geometry: geometry[key]=np.zeros_like(K)
                    geometry[key]+=K*np.outer(s,s)/DRAWS
            results.append(record)
            quartets.append(pd.DataFrame(dict(topic=list(topics),model=model,draw=draw_id,cosine=wins(d),
                 valence=wins(contrasts(z[ix].mean(2)[:,:,:1])),
                 length=wins(contrasts(z[ix].mean(2)[:,:,1:2])),
                 negation=wins(contrasts(z[ix].mean(2)[:,:,2:])))))
        # Vocabulary fit only to test text for a transductive comparison with no labels.
        F=TfidfVectorizer().fit_transform(data.argument.iloc[ix.ravel()])
        mat=np.kron(np.eye(T),np.repeat(W,need,axis=1)/need)
        lex_norm=((F.T@mat.T).T**2).sum(1).reshape(T,3)
        best=np.isclose(lex_norm,lex_norm.max(1,keepdims=True),rtol=1e-10,atol=1e-12)
        for q in quartets[-2:]: q['tfidf']=best[:,0]/best.sum(1)
    r=pd.DataFrame(results)
    q=pd.concat(quartets).groupby(['model','topic']).mean(numeric_only=True).drop(columns='draw')
    r.to_csv(HERE/f'{name}_draws.csv',index=False)
    q.to_csv(HERE/f'{name}_quartets.csv')
    boot=np.random.default_rng(SEED).multinomial(T,np.ones(T)/T,10000)
    def ratio(K):
        # Reweight distinct topic interactions without allowing a topic to agree with itself.
        A=boot@np.diag(K)/T
        H=K.copy(); np.fill_diagonal(H,0)
        B=((boot@H)*boot).sum(1)/(T*T-(boot**2).sum(1))
        return K.sum()/K.trace(),1+(T-1)*B/A
    for m in MODELS:
        other=next(k for k in MODELS if k!=m)
        tab=r.loc[r.model==m]
        R,B=ratio(geometry[m,'main',other])
        assert np.isclose(R,tab[other].mean()*T/tab.side.mean())
        print('\nscore',m,'selector',other,'R',round(R,3),'95% topic sensitivity',np.quantile(B,[.025,.975]).round(3))
        for key,H in geometry.items():
            if key[0]!=m:continue
            ratio0,b=ratio(H)
            print(key[1],key[2],round(ratio0,3),'R minus this',np.quantile(B-b,[.025,.975]).round(3))
        print('paired D changes vs balanced two-reason split; balanced mean',tab.balancedD.mean())
        for label in ['fair',other,'pro','valence','lexical','length','negation']:
            h2=tab.side/T if label=='fair' else tab[label]
            change=n/(n-1)*(tab.balanced/T-h2)
            print(label,round(change.mean(),7),'draw percentiles',np.quantile(change,[.05,.95]).round(7))
        print('same-topic delta',tab.within_change.mean(),'mean squared within signal',tab.side.mean(),
              'B',tab.side.mean()*(R-1)/(T-1))
        if need==2:
            print('vs all four reasons',n/(n-1)*(tab.four.mean()/T-tab[other].mean()),
                  'fair',n/(n-1)*(tab.four.mean()-tab.side.mean())/T)
        print('quartet accuracy',q.loc[m].mean().round(4).to_dict())
        for ctrl in ['tfidf','valence']:
            gap=(q.loc[m].cosine-q.loc[m][ctrl]).values
            print('quartet minus',ctrl, np.quantile(boot@gap/T,[.025,.975]).round(3))


if __name__=='__main__':
    for name in ['ArgKP','PERSPECTRUM']: screen(name)
