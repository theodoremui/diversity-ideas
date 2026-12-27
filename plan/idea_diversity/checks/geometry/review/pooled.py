from measure import *

def differences(v,ix,other):
    # limit peak memory, each row holds four groups per side
    y=v[ix]
    ref=(y[:,3]+y[:,7])/2
    false=(v[other[:,0]]+v[other[:,1]])/2
    def scores(sel):
        a=y[:,sel]
        s=a.sum(1)
        ss=(a*a).sum((1,2))
        raw=(4*ss-(s*s).sum(1))/12
        def inner(c):
            h=a-c[:,None]
            return ((h*h).sum((1,2))-(h.sum(1)**2).sum(1))/12
        pred=np.sign(((a-ref[:,None])*(y[:,3]-y[:,7])[:,None]).sum(-1))
        count=(4-pred.sum(1)**2)/12
        return np.stack([raw,inner(ref),inner(false),count],1)
    base=scores([0,1,4,5])
    return np.stack([base-scores([0,1,2,4]),base-scores([0,4,5,6])],2)

def run(name,data,axes):
    d,x,z,t,n=data
    rng=np.random.default_rng(SEED+25)
    R,T=500,len(t)
    ix=np.stack([draw(t,rng) for _ in range(R)])
    other=np.roll(ix,1,axis=1).reshape(-1,2,4)
    wrong=other[np.arange(R*T),rng.integers(2,size=R*T),:2]
    questions=rng.random((5000,T)).argsort(1)[:,:20]
    reps=rng.integers(R,size=questions.shape)
    boot=rng.integers(T,size=(5000,T))
    print(name,'one issue hit, pooled 20 hit, mean drop x1000, question sensitivity for means x1000. Support then opposition')
    for m in MODELS:
        for label,v in [('full',x[m]),('para',(x[m]@axes[m]['para'])[:,None]),('sent',(x[m]@axes[m]['sent'])[:,None])]:
            val=np.concatenate([differences(v,ix.reshape(-1,8)[i:i+200],wrong[i:i+200]) for i in range(0,R*T,200)]).reshape(R,T,4,2)
            for j,key in enumerate(['spread','midpoint','placebo','nearest']):
                a=val[:,:,j]
                pooled=a[reps,questions].mean(1)
                gap=a.mean(0)*1000
                means=gap[boot].mean(1)
                print(m,label,key,(100*win(a).mean((0,1))).round(1),(100*win(pooled).mean(0)).round(1),gap.mean(0).round(3),np.percentile(means,[2.5,97.5],axis=0).round(3).ravel())
if __name__=='__main__':
    sets=panels()
    axes=directions(sets)
    for name,data in sets.items():run(name,data,axes)
