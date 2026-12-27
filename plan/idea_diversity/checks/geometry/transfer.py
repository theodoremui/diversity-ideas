"""Check cross-encoder prediction of harmful alignment subsets."""
import numpy as np
from test_geometry import load,unit,MODELS,SEED,draw,DRAWS
from wording import background,axis
from variants import run
from fit import metrics

def main():
    sets={name:load(name) for name in ['ArgKP','PERSPECTRUM']}
    bg=background([t for data in sets.values() for t in data[0].argument])
    variants=run(bg,collect=True)
    _,emb,cues=bg
    draws={}
    for name,(_,x,_,topics,need) in sets.items():
        rng=np.random.default_rng(SEED)
        ix=[]
        for _ in range(DRAWS):
            ix.append(draw(rng,topics,need)[0])
            rng.choice([-1,1],len(topics))
        # Index into block Gram matrices for all draws.
        blocks=[]
        for j,t in enumerate(topics):
            ids,inv=np.unique(np.array(ix)[:,j],return_inverse=True)
            blocks.append((ids,inv.reshape(DRAWS,4,need)))
        draws[name]=blocks
    for m in MODELS:
        o=next(a for a in MODELS if a!=m)
        v=emb[o]
        d=v[:,0]-v[:,1]
        z=cues[:,0]-cues[:,1]
        tgt=unit(emb[m][:,0]-emb[m][:,1])
        scores={'axis':(unit(d)@axis(d))**2,'distance':np.linalg.norm(d,axis=1),
                'valence':abs(z[:,0]),'length':abs(z[:,1]),'negation':abs(z[:,2]),
                'embedded':(unit(d)@unit(z[:,0]@d))**2,
                'opposite':(unit(d)@axis((v[::2]-v[1::2]).reshape(-1,d.shape[-1])))**2}
        rng=np.random.default_rng(SEED+13)
        tie=rng.choice([False,True],len(v)//2)
        def evaluate(mask):
            b=tgt[mask]
            # Woodbury form of the same regularized adapter.
            H=np.linalg.solve(np.eye(len(b))+b@b.T,b)
            def adapt(x):
                return unit(x-(x@b.T)@H)
            vals=[]
            for name,(_,x,_,topics,need) in sets.items():
                y=adapt(x[m])
                parts=[]
                for ids,ii in draws[name]:
                    K=y[ids]@y[ids].T
                    g=K[ii[:,:,None,:,None],ii[:,None,:,None,:]].mean((3,4))
                    s=np.stack([g[:,0,i]+g[:,j,k] for i,j,k in [(1,2,3),(2,1,3),(3,1,2)]],1)
                    best=np.isclose(s,s.max(1,keepdims=True),rtol=1e-10,atol=1e-12)
                    parts.append((best[:,0]/best.sum(1)).mean())
                vals.append(np.mean(parts))
            vals.append(metrics(adapt(variants['test',m])[None,:])[:,1].mean())
            return np.array(vals)*100
        print(m,'ArgKP, PERSPECTRUM, reason matching (31 test)')
        for k,s in scores.items():
            p=s[::2]-s[1::2]
            first=np.where(p==0,tie,p>0)
            pick=np.column_stack([first,~first]).ravel()
            high,low=evaluate(pick),evaluate(~pick)
            print(k,'higher',high.round(2),'lower',low.round(2),'lower - higher',(low-high).round(2))
        diffs=[]
        for i in range(49):
            first=rng.choice([False,True],len(v)//2)
            pick=np.column_stack([first,~first]).ravel()
            diffs.append(evaluate(~pick)-evaluate(pick))
        print('49 random partitions, absolute difference 95th percentile',np.percentile(np.abs(diffs),95,axis=0).round(2))
if __name__=='__main__': main()
