"""Same balanced start. Compare both majority directions with all replacements."""
from measure import *
import itertools
def comparisons():
    A=[];B=[];C=[]
    for i in itertools.combinations(range(3),2):
        for j in itertools.combinations(range(3,6),2):
            for a in i:
                for b in j:
                    A.append(i+j)
                    B.append((0,1,2,b))
                    C.append((a,3,4,5))
    return [np.array([int(i in subset and j in subset) for subset in rows for i,j in itertools.combinations(range(6),2)]).reshape(-1,15).T/6 for rows in [A,B,C]]
def run():
    sets=panels(3)
    axes=directions(sets)
    A,B,C=comparisons()
    i,j=np.triu_indices(6,1)
    for name,(data,x,z,t,n) in sets.items():
        rng=np.random.default_rng(SEED+34)
        R=300
        old=np.array([min(map(len,s))>=4 for s in t.values()])
        ix=np.array([[[rng.choice(side[k]) for side in s for k in rng.permutation(len(side))[:3]] for s in t.values()] for _ in range(R)]).reshape(-1,6)
        for m in MODELS:
            print(name,m,len(t),'questions,',sum(~old),'additional. Support/oppose hit, gap, question bootstrap, original/additional gaps, mean drops x1000')
            for label,v in {'full':x[m],'vader':z[:,:1],'length':z[:,1:2],'negation':z[:,2:],**{k:(x[m]@w)[:,None] for k,w in axes[m].items()}}.items():
                D=np.vstack([distances(v[idx])[:,i,j] for idx in np.array_split(ix,50)])
                G=np.stack([D@(A-B),D@(A-C)],axis=2)
                y=win(G).mean(1).reshape(R,len(t),2).mean(0)*100
                delta=y[:,0]-y[:,1]
                b=np.random.default_rng(SEED).choice(delta,(5000,len(t))).mean(1)
                print(label,y.mean(0).round(2),round(delta.mean(),2),np.percentile(b,[2.5,97.5]).round(2),np.round([delta[old].mean(),delta[~old].mean()],2),(1000*G.mean((0,1))).round(4))
if __name__=='__main__':run()
