from college import *
from measure import distances,win

def stats(a):
    n=len(a)
    i,j=np.triu_indices(n,1)
    d=distances(np.vstack([a[:,0],a[:,1]]))
    s=d[:n,n:]
    hit=win(s-np.diag(s)[:,None])[~np.eye(n,dtype=bool)].mean()
    return [100*hit,d[i,j].mean(),d[n+i,n+j].mean()]

def main():
    import torch
    torch.set_num_threads(3)
    from sentence_transformers import SentenceTransformer
    folder=next((Path.home()/'.cache/huggingface/hub/models--sentence-transformers--all-MiniLM-L6-v2/snapshots').glob('*/1_Pooling')).parent
    enc=SentenceTransformer(str(folder),local_files_only=True,device='cpu')
    axes=directions(panels())['minilm']
    for school in ['cornell','dartmouth','upenn','utaustin']:
        rec=campus(interior=True) if school=='cornell' else campus(school,2016,2021,12,True)
        years=np.array([r[0] for r in rec])
        texts=[s for r in rec for s in r[1:]]
        assert max(len(x) for x in enc.tokenizer(texts,truncation=False)['input_ids'])<=enc.max_seq_length
        print(school,len(rec))
        v=unit(enc.encode(texts,batch_size=24,show_progress_bar=False).astype(float)).reshape(len(rec),4,-1)
        for key,w in dict(full=None,para=axes['para'],sent=axes['sent']).items():
            a=v if w is None else (v@w)[...,None]
            for j in [0,2]:
                m=np.array([stats(a[years==yr,j:j+2]) for yr in sorted(set(years))])
                rng=np.random.default_rng(SEED)
                boot=m[rng.integers(len(m),size=(5000,len(m)))].mean(1)
                print(key,['edges','interior'][j//2],'hit',round(m[:,0].mean(),2),np.percentile(boot[:,0],[2.5,97.5]).round(2))
                if school=='cornell':
                    def resample(block):return block[rng.integers(5,size=(5000,5))].mean(1)[:,1:]
                    dif=resample(m[-5:])-resample(m[:5])
                    print('late - early',np.round(m[-5:,1:].mean(0)-m[:5,1:].mean(0),6),'year sensitivity',np.percentile(dif,[2.5,97.5],axis=0).round(6))
if __name__=='__main__':main()
