from measure import *
import itertools

def cost(s):
    # Columns 01 02 03 12 13 23
    pairs=(s[:,:3]+s[:,5:2:-1]).min(1)/2
    triple=np.stack([s[:,k].sum(1) for k in [[0,1,3],[0,2,4],[1,2,5],[3,4,5]]],1).min(1)/3
    return (triple-pairs)/np.maximum(1e-15,triple+pairs)

def experiment(D,p):
    def assess(k):
        u=np.concatenate([p[:,:k],p[:,4:8-k]],1)
        i,j=np.triu_indices(4,1)
        s=D[np.arange(len(D))[:,None],u[:,i],u[:,j]]
        return cost(s)
    a,b,c=[assess(k) for k in (2,3,4)]
    return np.column_stack([calc(D,p),win(a-c),win(a-b),win(b-c)])

def check():
    rng=np.random.default_rng(6)
    x=np.repeat(np.r_[np.ones(4),-np.ones(4)][None,:,None],100,0)
    m=experiment(distances(x),order(rng,len(x)))
    assert (m[:,:4]==1).all() and (m[:,5]==1).all()
    x=rng.normal(size=(60000,8,3))
    m=experiment(distances(x),order(rng,len(x))).mean(0)
    assert abs(m[0]-1/3)<.01 and np.max(abs(m[1:]-.5))<.01
    print('iid control',np.round(m,3))
    # Independently enumerate partitions and verify the algebra for mean spreads
    x=x[0]
    D=distances(x)
    def mean(v):
        return D[np.ix_(v,v)].sum()/(len(v)*(len(v)-1))
    u=mean(range(4)); v=mean(range(4,8)); b=D[:4,4:].mean()
    def est(k):
        return np.mean([mean(a+c) for a in itertools.combinations(range(4),k)
                        for c in itertools.combinations(range(4,8),4-k)])
    assert np.isclose(est(2)-est(3),(b-2*u+v)/6)
    assert np.isclose(est(2)-est(4),(4*b-5*u+v)/6)
    assert np.isclose(est(2)-.5*(est(4)+est(0)),4*(est(2)-.5*(est(3)+est(1))))

def summarize(name,m,S):
    t=len(S['para'])
    boot=np.random.default_rng(813).integers(t,size=(5000,t))
    def ci(y):return np.round(100*np.percentile(y[boot].mean(1),[2.5,97.5],axis=0),2)
    print(name,m,t,'questions. Quartet | dispersion 22>40 22>31 31>40 | shape 22>40 22>31 31>40')
    for label,y in S.items():
        print(label,np.round(100*y.mean(0),2))
    for label,y in [('para',S['para']),('para-sent',S['para']-S['sent']),('para-full',S['para']-S['full']),('shape-spread',S['para'][:,5]-S['para'][:,2])]:
        print(label,'topic resampling',ci(y))
    print('topics scoring below chance on partial',np.sum(S['para'][:,2]<.5))
def test(sets,axes,R=400):
    for name,(d,x,z,t,n) in sets.items():
        rng=np.random.default_rng(SEED)
        indices=np.stack([draw(t,rng) for j in range(R)])
        p=order(rng,R*len(t))
        for m in MODELS:
            vs={'full':x[m],'vader':z[:,:1], **{key:(x[m]@w)[:,None] for key,w in axes[m].items()}}
            out={}
            for k,v in vs.items():
                vals=[]
                for i in range(0,R,10):
                    ix=indices[i:i+10].reshape(-1,8)
                    D=distances(v[ix])
                    vals.append(experiment(D,p[i*len(t):(i+10)*len(t)]))
                out[k]=np.vstack(vals).reshape(R,len(t),-1).mean(0)
            summarize(name,m,out)
if __name__=='__main__':
    check()
    sets=panels()
    test(sets,directions(sets))
