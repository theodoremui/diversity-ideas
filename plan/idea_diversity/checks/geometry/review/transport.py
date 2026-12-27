from material import *
from pooled import differences
from measure import win

def extra():
    def read(stem):
        return json.loads((ROOT/'data/external/perspectrum'/f'{stem}_v1.0.json').read_text())
    pool={p['pId']:p for p in read('perspective_pool')}
    split=read('dataset_split')
    claims=read('perspectrum_with_answers')
    def norm(i):return ' '.join(pool[i]['text'].lower().split())
    def strs(c):return {norm(i) for g in c['perspectives'] for i in g['pids']}
    used=set().union(*(strs(c) for c in claims if split[str(c['cId'])]=='test'))
    cache={m:np.load(ROOT/'data/derived/stance_reflection'/f'{m}.npz') for m in MODELS}
    avail=set.intersection(*(set(c['ids']) for c in cache.values()))
    t={};ids=[]
    for c in sorted(claims,key=lambda c:c['cId']):
        if split[str(c['cId'])]=='test' or strs(c)&used:continue
        s=[]
        for side in ['SUPPORT','UNDERMINE']:
            a=[]
            for g in c['perspectives']:
                if g['stance_label_3']!=side:continue
                p=next((j for j in g['pids'] if pool[j]['source']!='paraphrase'),g['pids'][0])
                if p in avail:a.append(p)
            s.append(a)
        if min(map(len,s))<4 or len({norm(i) for a in s for i in a})<sum(map(len,s)):continue
        used.update(strs(c))
        t[c['cId']]=[]
        for side in s:
            t[c['cId']].append([np.array([len(ids)+j]) for j in range(len(side))])
            ids.extend(side)
    print('Eligible',len(t),'dev',sum(split[str(i)]=='dev' for i in t))
    for m,c in cache.items():
        k=pd.Index(c['ids']).get_indexer(ids)
        assert (k>=0).all() and (c['texts'][k]==[pool[i]['text'] for i in ids]).all()
        yield m,t,unit(c['x'][k].astype(float))

if __name__=='__main__':
    for m,t,v in extra():
        rng=np.random.default_rng(SEED+25)
        R,T=500,len(t)
        ix=np.stack([draw(t,rng) for _ in range(R)])
        other=np.roll(ix,1,axis=1).reshape(-1,2,4)
        wrong=other[np.arange(R*T),rng.integers(2,size=R*T),:2]
        questions=rng.random((5000,T)).argsort(1)[:,:min(20,T)]
        reps=rng.integers(R,size=questions.shape)
        flip=rng.integers(2,size=questions.shape)
        vals=[]
        for i in range(0,R*T,200):
            idx=ix.reshape(-1,8)[i:i+200]
            y=v[idx]
            center=(y[:,3]+y[:,7])/2
            def cost(j):return ((y[:,j].mean(1)-center)**2).sum(1)
            A=cost([0,1,4,5])
            vals.append(np.concatenate([differences(v,idx,wrong[i:i+200]),np.stack([cost([0,1,2,4])-A,cost([0,4,5,6])-A],1)[:,None,:]],1))
        val=np.vstack(vals).reshape(R,T,5,2)
        print(m,'single, 20 pooled support/opposition, mixed, mean drops x1000')
        for k,key in enumerate(['raw','ref','placebo','nearest','centroid']):
            a=val[reps,questions,k]
            mixed=win(np.take_along_axis(a,flip[:,:,None],2).mean(1)).mean()
            print(key,np.round(100*np.r_[win(val[:,:,k]).mean((0,1)),win(a.mean(1)).mean(0),mixed],1),(val[:,:,k].mean((0,1))*1000).round(3))
