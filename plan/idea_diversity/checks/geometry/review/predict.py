from material import *
from measure import win,distances

def examine(name,data,axes,size):
    d,x,z,t,n=data
    t={k:v for k,v in t.items() if min(map(len,v))>=size}
    rng=np.random.default_rng(SEED+26)
    R=600
    T=len(t)
    ix=np.array([[[rng.choice(side[j]) for side in sides for j in rng.permutation(len(side))[:size]]
                 for sides in t.values()] for _ in range(R)]).reshape(-1,2,size)
    def spread(v):
        return (v[:,:,0]-v[:,:,1])**2
    def orientation(a):
        return np.sign(a[:,0]-a[:,1])
    print(name,T,'questions',size,'groups per side')
    boot=rng.integers(T,size=(5000,T))
    for m in MODELS:
        o=next(c for c in MODELS if c!=m)
        hard={k:orientation(spread((x[o]@w)[ix])) for k,w in axes[o].items()}
        hard.update(vader=orientation(spread(z[ix,0])),support=np.ones(len(ix)))
        vals=(x[m]@axes[m]['para'])[ix[:,:,2:]]
        def pair(a,b):return (a-b)**2
        u,v=spread(vals).T
        b=pair(vals[:,0,:2,None],vals[:,1,None,:2]).mean((1,2))
        drops=np.vstack([(b-2*u+v)/6,(b-2*v+u)/6]).T
        if size==5:
            def mean(v):return distances(v[...,None]).sum((1,2))/12
            A=mean(vals[:,:,:2].reshape(-1,4))
            drops=np.stack([A-mean(np.column_stack([vals[:,i],vals[:,1-i,0]])) for i in (0,1)],1)
        print(m,'selector: directional hit %, hard/easy drops ×1000, hard/easy win %, difference pp [topic resampling]')
        for k,s in hard.items():
            def cond(a):
                avg=a.mean(1)
                shift=s*(a[:,0]-a[:,1])/2
                return np.column_stack([avg+shift,avg-shift])
            hit=win(s*(u-v))
            results=np.column_stack([100*hit,1000*cond(drops),100*cond(win(drops))]).reshape(R,T,5).mean(0)
            gap=results[:,4]-results[:,3]
            print(k,results.mean(0).round(3),round(gap.mean(),2),np.percentile(gap[boot].mean(1),[2.5,97.5]).round(2))
if __name__=='__main__':
    sets=panels()
    axes=directions(sets)
    for name,data in sets.items():
        for size in [4,5]:
            examine(name,data,axes,size)
