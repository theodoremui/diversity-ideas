import itertools,json
import numpy as np
from test_geometry import assets,MODELS,load,unit,contrasts
from wording import background,axis
from nltk.sentiment import SentimentIntensityAnalyzer

def run(bg,collect=False):
    out={}
    texts,e,cues=bg
    def read(stem):
        return json.loads((assets.ROOT/'data/external/perspectrum'/f'{stem}_v1.0.json').read_text())
    cache={m:np.load(assets.ROOT/'data/derived/stance_reflection'/f'{m}.npz') for m in MODELS}
    ids=set.intersection(*(set(v['ids']) for v in cache.values()))
    pool={p['pId']:p for p in read('perspective_pool')}
    split=read('dataset_split')
    used={s.lower().strip() for s in texts}
    vader=SentimentIntensityAnalyzer()
    for panel in ['test','dev']:
        quartets=[]
        for c in sorted(read('perspectrum_with_answers'),key=lambda c:c['cId']):
            if split[str(c['cId'])]!=panel:continue
            picked=[]
            seen=set()
            for side in ['SUPPORT','UNDERMINE']:
                eligible=[]
                for g in c['perspectives']:
                    if g['stance_label_3']!=side:continue
                    p=[i for i in g['pids'] if i in ids and pool[i]['source']=='paraphrase'][:2]
                    ss={pool[i]['text'].lower().strip() for i in p}
                    if len(ss)==2 and not (ss & used or ss & seen):
                        eligible.append(p)
                        seen.update(ss)
                        if len(eligible)==2:break
                picked.extend(eligible)
            if len(picked)==4:
                used.update(seen)
                quartets.append(picked)
        ix=np.array([list(itertools.product(*q)) for q in quartets])
        if not collect: print(panel,len(ix),'questions. mean / always / changed correctness (%), ties fractional')
        for m,v in e.items():
            C=cache[m]
            import pandas as pd
            idx=pd.Index(C['ids']).get_indexer(ix.ravel())
            assert (C['texts'][idx]==[pool[i]['text'] for i in ix.ravel()]).all()
            x=unit(C['x'][idx].astype(float)).reshape(-1,4,v.shape[-1])
            if collect:
                out[panel,m]=x.reshape(len(ix),16,4,-1)[:,[0,15]].transpose(0,2,1,3)
                continue
            d=v[:,0]-v[:,1]
            p=axis(d)
            w=unit((cues[:,0,0]-cues[:,1,0])@d)
            swapped=axis((v[::2]-v[1::2]).reshape(-1,v.shape[-1]))
            def report(key,y):
                q=(contrasts(y)**2).sum(2)
                good=np.isclose(q,q.max(1,keepdims=True),atol=1e-12,rtol=1e-10)
                z=(good[:,0]/good.sum(1)).reshape(len(ix),16)
                print(m,key,np.round(np.array([z.mean(),z.min(1).mean(),(np.ptp(z,axis=1)>0).mean()])*100,2))
            report('full',x)
            report('paraphrase',(x@p)[...,None])
            report('without',x-(x@p)[...,None]*p)
            report('valence',(x@w)[...,None])
            report('cross-side',(x@swapped)[...,None])
            report('VADER',np.array([vader.polarity_scores(t)['compound'] for t in C['texts'][idx]]).reshape(-1,4,1))
    return out

if __name__=='__main__':
    run(background([t for name in ['ArgKP','PERSPECTRUM'] for t in load(name)[0].argument]))
