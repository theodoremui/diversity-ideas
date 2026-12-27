"""A closed-form linear alignment fit, followed by unit normalization."""
import numpy as np
from test_geometry import load,unit,MODELS,SEED,draw,DRAWS,contrasts,wins
from wording import background
from variants import run

def transforms(e,cues):
    V=e.reshape(-1,e.shape[-1])
    d=unit(e[:,0]-e[:,1])
    w=unit((cues[:,0,0]-cues[:,1,0])@(e[:,0]-e[:,1]))
    l,U=np.linalg.eigh(d.T@d)
    gains=1/(1+l)
    result={'identity':np.eye(len(l)),'align':(U*gains)@U.T}
    assert np.allclose(result['align']@(np.eye(len(l))+d.T@d),np.eye(len(l)))
    for k in [1,2]:
        a=gains.copy()
        a[-k]=1.
        result['restore'+str(k)]=(U*a)@U.T
    result['valence']=np.eye(len(l))-(1-gains[-1])*np.outer(w,w)
    rng=np.random.default_rng(SEED+31)
    z=V[rng.permutation(len(V))]
    for key,diff in [('opposite',(e[::2]-e[1::2]).reshape(-1,len(l))),('shuffle',z[::2]-z[1::2])]:
        b=unit(diff)
        Q=np.linalg.eigh(b.T@b)[1]
        result[key]=(Q*gains)@Q.T
    return result

def metrics(y):
    # [draw,topic,4,wording,dimension]
    hit=wins(contrasts(y.mean(-2).reshape(-1,4,y.shape[-1]))).reshape(y.shape[:2]).mean(0)
    if y.shape[-2]==1:return hit[:,None]
    pos=(y*y[...,::-1,:]).sum(-1)
    neg=np.einsum('btqid,btqjd->btqij',y,y[:,:,[1,0,3,2]])
    correct=.5+.5*np.sign(pos[...,None]-neg)
    return np.stack([hit,correct.mean((0,2,3,4)),pos.mean((0,2,3))],axis=-1)

def main():
    sets={name:load(name) for name in ['ArgKP','PERSPECTRUM']}
    bg=background([t for data in sets.values() for t in data[0].argument])
    pairs=run(bg,collect=True)
    for m in MODELS:
        for key,A in transforms(bg[1][m],bg[2]).items():
            for name,(_,x,_,topics,need) in sets.items():
                rng=np.random.default_rng(SEED)
                v=unit(x[m]@A)
                total=0
                for _ in range(DRAWS):
                    ix=draw(rng,topics,need)[0]
                    rng.choice([-1,1],len(topics))
                    total+=metrics(v[ix][None,:])/DRAWS
                print(m,key,name,(total.mean(0)*100).round(3))
            for panel in ['test','dev']:
                y=unit(pairs[panel,m]@A)
                vals=metrics(y[None,:])
                # Stance evaluated on the two-wording mean here.
                print(m,key,panel,(vals.mean(0)*100).round(3))
if __name__=='__main__':main()
