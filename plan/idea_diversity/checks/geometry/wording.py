"""Replace background texts only with matched PERSPECTRUM paraphrases."""
import json,re
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from nltk.sentiment import SentimentIntensityAnalyzer
from choice import triples
from test_geometry import assets, load, draw, unit, choose, leading, DRAWS, SEED, MODELS, HERE

def background(exclude):
    def read(stem):
        return json.loads((assets.ROOT/'data/external/perspectrum'/f'{stem}_v1.0.json').read_text())
    cache={m:np.load(assets.ROOT/'data/derived/stance_reflection'/f'{m}.npz') for m in MODELS}
    ids=set.intersection(*(set(v['ids']) for v in cache.values()))
    pool={p['pId']:p for p in read('perspective_pool')}
    split=read('dataset_split')
    used={s.lower().strip() for s in exclude}
    pairs=[]
    for c in sorted(read('perspectrum_with_answers'),key=lambda c:c['cId']):
        if split[str(c['cId'])]!='train':continue
        picked=[]
        seen=set()
        for side in ['SUPPORT','UNDERMINE']:
            for g in c['perspectives']:
                if g['stance_label_3']!=side:continue
                p=[i for i in g['pids'] if i in ids and pool[i]['source']=='paraphrase'][:2]
                ss={pool[i]['text'].lower().strip() for i in p}
                if len(ss)==2 and not (ss & used or ss & seen):
                    picked.append(p)
                    seen.update(ss)
                    break
        if len(picked)==2:
            used.update(seen)
            pairs.extend(picked)
    texts=[pool[i]['text'] for pair in pairs for i in pair]
    print('background questions',len(pairs)//2,'pairs',len(pairs))
    emb={}
    for m,c in cache.items():
        ii=pd.Index(c['ids']).get_indexer(np.ravel(pairs))
        assert (c['texts'][ii]==texts).all()
        emb[m]=unit(c['x'][ii].astype(float)).reshape(len(pairs),2,-1)
    vader=SentimentIntensityAnalyzer()
    z=np.array([[vader.polarity_scores(t)['compound'],len(t.split()),
                 bool(re.search(r"\b(?:no|not|never|cannot|without|none|neither|nor)\b|n't\b",t,re.I))]
                 for t in texts]).reshape(len(pairs),2,-1)
    return texts,emb,z

def axis(d):
    d=unit(d)
    return unit(leading(d@d.T)@d)

def run(name,inputs,bg):
    data,x,z,topics,need=inputs
    texts,e,cues=bg
    rng=np.random.default_rng(SEED)
    extra=np.random.default_rng(SEED+100)
    K=len(cues)
    a,b,c,side=triples(need)
    diff={m:(e[m][:,0]-e[m][:,1])/2 for m in MODELS}
    pc={m:axis(diff[m]) for m in MODELS}
    # Common independent signs on the raw ordering of the pairs over all draws.
    random=extra.choice([-1.,1.],(399,K))
    rnd={m:(random@diff[m])@x[m].T for m in MODELS}
    acc={}
    for rep in range(DRAWS):
        ix,tr,M=draw(rng,topics,need)
        tie=rng.choice([-1,1],len(topics))
        btie=extra.choice([-1,1],K)
        G=M@z[tr]
        F=cues[:,0]-cues[:,1]
        rules={k:(choose(G[:,j],tie),choose(F[:,j],btie)) for j,k in enumerate(['valence','length','negation'])}
        vec=TfidfVectorizer()
        D=(vec.fit_transform(data.argument.iloc[tr]).T@M.T).T
        W=axis(D)
        rules['lexical']=(choose(D@W,tie),choose(np.asarray(vec.transform(texts)@W).reshape(-1,2)@np.array([1,-1]),btie))
        for m in MODELS:
            o=next(k for k in MODELS if k!=m)
            d=M@x[o][tr]
            for rule,w in [('stance',axis(d)),('wording',pc[o])]:
                rules[rule]=(choose(d@w,tie),choose(diff[o]@w,btie))
            flat=ix.reshape(len(topics),-1)
            v=x[m][flat]
            delta=v[:,b]-v[:,c]
            margin=np.einsum('tjd,tjd->tj',v[:,a]+e[m].sum((0,1))/2,delta)
            directions=np.stack([q for t,q in rules.values()])@diff[m]
            orient=np.stack([t for t,q in rules.values()])[:,:,None]*side[None,None,:]
            shift=np.einsum('rd,tjd->rtj',directions,delta)*orient
            if rep==0:
                for k,(t,q) in enumerate(rules.values()):
                    for arm in [1,-1]:
                        align=arm*t[0]*side[0]
                        bgvec=e[m][np.arange(K),(q*align<0).astype(int)]
                        pred=(bgvec.sum(0)+v[0,a[0]])@delta[0,0]
                        assert np.isclose(pred,margin[0,0]+arm*shift[k,0,0],rtol=0,atol=1e-9)
            hi=.5+.5*np.sign(margin+shift)
            lo=.5+.5*np.sign(margin-shift)
            vals=np.stack([hi,lo,hi-lo,np.maximum(hi-lo,0),np.maximum(lo-hi,0)],axis=-1).mean((1,2))
            for k,key in enumerate(rules):
                acc[m,key]=acc.get((m,key),0)+vals[k]*100/DRAWS
            # Fair swap, with focal orientation fixed to the trained stance selector.
            s=rnd[m][:,flat[:,b]]-rnd[m][:,flat[:,c]]
            switch=(np.sign(margin+s)-np.sign(margin-s))*.5
            acc[m,'random']=acc.get((m,'random'),0)+(switch*orient[list(rules).index('stance')]).mean((1,2))*100/DRAWS
    for m in MODELS:
        print(name,m,'higher lower gap forward reverse (percentage points)')
        for k in rules: print(k,acc[m,k].round(3))
        print('random policy central 95%',np.percentile(acc[m,'random'],[2.5,97.5]).round(3))

if __name__=='__main__':
    sets={name:load(name) for name in ['ArgKP','PERSPECTRUM']}
    bg=background([t for data in sets.values() for t in data[0].argument])
    for n,data in sets.items():run(n,data,bg)
