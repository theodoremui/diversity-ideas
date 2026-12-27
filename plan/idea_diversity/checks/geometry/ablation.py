"""Frozen background axes. No focal labels for fitting. Run after wording.py."""
import numpy as np
from wording import background,axis
from test_geometry import load,draw,MODELS,unit,DRAWS,SEED,contrasts,wins
from choice import triples

def fit(bg):
    texts,e,cues=bg
    axes={}
    for m,v in e.items():
        rng=np.random.default_rng(SEED+377)
        u=v.reshape(-1,v.shape[-1])
        d=v[:,0]-v[:,1]
        cov=(cues[:,0]-cues[:,1]).T@d
        p=axis(d)
        pc=np.linalg.eigh((u-u.mean(0)).T@(u-u.mean(0)))[1][:,-1]
        w=[p,pc,*unit(cov),axis((v[::2]-v[1::2]).reshape(-1,v.shape[-1]))]
        for rep in range(99):
            z=u[rng.permutation(len(u))]
            w.append(axis(z[::2]-z[1::2]))
        axes[m]=np.stack(w)
        print(m,'absolute cosine with pair axis: ordinary PC, valence, length, negation',np.abs(axes[m][1:5]@p).round(3))
    return axes

def run(name,inputs,bg,axes):
    data,x,z,topics,need=inputs
    texts,e,cues=bg
    rng=np.random.default_rng(SEED)
    a,b,c,side=triples(need)
    # All axes fixed over draws. The other encoder assigns the paraphrases and orients the questions.
    proj={m:x[m]@axes[m].T for m in MODELS}
    signs={m:np.where((e[m][:,0]-e[m][:,1])@axes[m].T>=0.,1.,-1.) for m in MODELS}
    shifts={m:x[m]@((e[m][:,0]-e[m][:,1]).T@signs[next(o for o in MODELS if o!=m)]/2) for m in MODELS}
    acc={}
    by_topic={m:0 for m in MODELS}
    for rep in range(DRAWS):
        ix,tr,M=draw(rng,topics,need)
        rng.choice([-1,1],len(topics))
        for m in MODELS:
            o=next(i for i in MODELS if i!=m)
            full=contrasts(x[m][ix].mean(2))
            q=(full**2).sum(2,keepdims=True)
            part=contrasts(proj[m][ix].mean(2))**2
            basis=np.linalg.qr(axes[m][2:5].T)[0]
            joint=((full@basis)**2).sum(-1,keepdims=True)
            def score(v):
                good=np.isclose(v,v.max(1,keepdims=True),atol=1e-12,rtol=1e-10)
                return (good[:,0]/good.sum(1))
            by_topic[m]+=score(np.concatenate([q,part[:,:,:6],q-part[:,:,:1]],axis=2))*100/DRAWS
            flat=ix.reshape(len(topics),-1)
            v=x[m][flat]
            margin=np.einsum('tjd,tjd->tj',v[:,a]+e[m].sum((0,1))/2,v[:,b]-v[:,c])
            orient=np.sign(M@proj[o][tr])[:,None,:]*side[None,:,None]
            shift=(shifts[m][flat[:,b]]-shifts[m][flat[:,c]])*orient
            gap=(np.sign(margin[:,:,None]+shift)-np.sign(margin[:,:,None]-shift)).mean((0,1))/2
            for key,val in [('full',score(q)),('VADER',score(contrasts(z[ix].mean(2)[:,:,:1])**2)),('joint',score(joint)),('remove3',score(q-joint)),('alone',score(part)),('without',score(q-part)),('gap',gap[None,:])]:
                acc[m,key]=acc.get((m,key),0)+val.mean(0)*100/DRAWS
    for m in MODELS:
        print(name,m,'quartet accuracy and cross-encoder selection gap (axes from other model for gap)')
        for k in ['full','VADER','joint','remove3','alone','without','gap']:
            v=acc[m,k]
            if len(v)==1: print(k,v.round(2))
            else: print(k,'paraphrase ordinary valence length negation cross-side',v[:6].round(2),'shuffled [2.5,50,97.5]',np.percentile(v[6:],[2.5,50,97.5]).round(2))
        y=by_topic[m]
        boot=np.random.default_rng(SEED+7).choice(len(y),(10000,len(y)))
        for j,label in [(0,'full'),(3,'valence'),(6,'cross-side')]:
            delta=(y[:,1]-y[:,j])
            print('pair axis minus',label, 'bootstrap',np.percentile(delta[boot].mean(1),[2.5,97.5]).round(2))
if __name__=='__main__':
    sets={name:load(name) for name in ['ArgKP','PERSPECTRUM']}
    bg=background([t for data in sets.values() for t in data[0].argument])
    axes=fit(bg)
    for n,data in sets.items():run(n,data,bg,axes)
