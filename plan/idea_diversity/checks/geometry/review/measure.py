from material import *
def distances(v):
    p=v@np.swapaxes(v,-1,-2)
    a=np.diagonal(p,axis1=-1,axis2=-2)
    return a[...,None,:]+a[...,None]-2*p

def win(v):
    return .5+.5*np.sign(np.where(abs(v)<1e-12,0,v))

def calc(D,orders):
    p=orders
    def spread(k):
        idx=np.concatenate([p[...,:k],p[...,4:8-k+4]],-1)
        i,j=np.triu_indices(4,1)
        return D[np.arange(len(p))[:,None],idx[:,i],idx[:,j]].mean(-1)
    a,b,c=spread(2),spread(3),spread(4)
    def dist(i,j):
        return D[np.arange(len(p)),p[:,i],p[:,j]]
    scores=np.stack([dist(0,1)+dist(4,5),dist(0,4)+dist(1,5),dist(0,5)+dist(1,4)],1)
    ties=(scores-scores.min(1,keepdims=True))<1e-12
    return np.stack([ties[:,0]/ties.sum(1),win(a-c),win(a-b),win(b-c)],-1)

def order(rng,N):
    i=rng.random((N,2,4)).argsort(2)
    side=rng.integers(2,size=(N,1))
    return np.concatenate([i[:,0]+side*4,i[:,1]+(1-side)*4],1)

def article_summary(years,v,axes):
    for key,w in dict(full=None,**axes).items():
        a=v if w is None else (v@w)[...,None]
        stats=[]
        for year in sorted(set(years)):
            t=a[years==year]
            n=len(t)
            m=np.triu_indices(n,1)
            between=[distances(t[:,j])[m].mean() for j in range(2)]
            s=distances(np.concatenate([t[:,0],t[:,1]]))[:n,n:]
            same=np.diag(s)
            hit=win(s-same[:,None])[~np.eye(n,dtype=bool)].mean()
            stats.append([hit,*between])
        stats=np.array(stats)
        print('article',key,'within article closer than same-year other end',round(stats[:,0].mean()*100,2),'early and late squared distance (opening,end)',stats[:5,1:].mean(0),stats[-5:,1:].mean(0))
def stress(name,base,paired,context,axes):
    rng=np.random.default_rng(SEED+13)
    N=400
    t=len(base)
    rows=np.repeat(np.arange(t),N)
    p=order(rng,len(rows))
    shared=rng.integers(4,size=(len(rows),1))
    varied=rng.integers(4,size=(len(rows),8))
    print(name,'quartet balanced>pure balanced>3:1 3:1>pure')
    for key,w in dict(full=None,**axes).items():
        def trans(v):
            return v if w is None else (v@w)[...,None]
        for label,Y,ix in [('bare',base[:,:,None],None),('shared',paired,shared),('varied',paired,varied),('subtract',paired-context[:,None],varied)]:
            Z=trans(Y)
            g=distances(Z.reshape(t,-1,Z.shape[-1]))
            cols=np.arange(8)[None,:]*Z.shape[2]+(np.zeros((len(rows),1),int) if ix is None else ix)
            D=g[rows[:,None,None],cols[:,:,None],cols[:,None,:]]
            z=calc(D,p)
            print(key,label,(100*z.mean(0)).round(2))
