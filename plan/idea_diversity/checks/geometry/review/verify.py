from pooled import *
import itertools

def exact():
    rng=np.random.default_rng(74)
    for sch in ['random','zero','nonunit']:
        X=rng.normal(size=(8,6))
        if sch=='zero':X[4:]=0
        if sch=='random':X=unit(X)
        ix=np.array([i+j for i in itertools.permutations(range(4)) for j in itertools.permutations(range(4,8))])
        y=X[ix]
        ref=(y[:,3]+y[:,7])/2
        def mmd(ids):
            a=y[:,ids]
            left=sum((a[:,i]*a[:,j]).sum(-1) for i,j in itertools.combinations(range(4),2))/6
            return left-2*(a.mean(1)*ref).sum(1)+(y[:,3]*y[:,7]).sum(1)
        q=mmd([0,1,4,5])
        vv=differences(X,ix,ix[:,:2])
        assert np.allclose(vv[:,1],np.column_stack([mmd([0,1,2,4])-q,mmd([0,4,5,6])-q]))
        M=X@X.T
        u,v=[a[np.triu_indices(4,1)].mean() for a in (M[:4,:4],M[4:,4:])]
        target=(u+v-2*M[:4,4:].mean())/12
        assert np.allclose(vv[:,1].mean(0),target)
        print('576 permutations',sch,'expected',round(target,6),'observed',vv[:,1].mean(0).round(6))

def verify(name,data,axes):
    d,x,z,t,n=data
    rng=np.random.default_rng(SEED+25)
    R,T=500,len(t)
    ix=np.stack([draw(t,rng) for _ in range(R)])
    other=np.roll(ix,1,axis=1).reshape(-1,2,4)
    wrong=other[np.arange(R*T),rng.integers(2,size=R*T),:2]
    questions=rng.random((5000,T)).argsort(1)[:,:20]
    reps=rng.integers(R,size=questions.shape)
    flip=rng.integers(2,size=questions.shape)
    extra=rng.integers(0,2,size=R*T)
    for m in MODELS:
        for label,v in [('full',x[m]),('para',(x[m]@axes[m]['para'])[:,None]),('sent',(x[m]@axes[m]['sent'])[:,None])]:
            print(name,m,label,'20-topic hit, random orientation, leave-one-out min/max (support/opposition)')
            vals=[]
            for i in range(0,R*T,200):
                idx=ix.reshape(-1,8)[i:i+200]
                y=v[idx]
                center=(y[:,3]+y[:,7])/2
                single=y[np.arange(len(idx)),3+extra[i:i+len(idx)]*4]
                def score(j):
                    a=y[:,j]
                    avg=a.mean(1)
                    b=a-single[:,None]
                    return np.stack([-((avg-center)**2).sum(1),((b*b).sum((1,2))-(b.sum(1)**2).sum(1))/12],1)
                A=score([0,1,4,5])
                vals.append(np.concatenate([differences(v,idx,wrong[i:i+200]),np.stack([A-score([0,1,2,4]),A-score([0,4,5,6])],2)],1))
            val=np.vstack(vals).reshape(R,T,6,2)
            for k in [0,1,4,5]:
                a=val[reps,questions,k]
                trial=win(a.mean(1))
                mixed=win(np.take_along_axis(a,flip[:,:,None],2).mean(1)).mean()
                loo=np.array([trial[(questions!=j).all(1)].mean(0) for j in range(T)])
                print(['raw','ref','','','centroid','one'][k],np.round(100*np.r_[trial.mean(0),mixed,loo.min(0),loo.max(0)],1))
if __name__=='__main__':
    exact()
    sets=panels()
    axes=directions(sets)
    for name,data in sets.items():verify(name,data,axes)
