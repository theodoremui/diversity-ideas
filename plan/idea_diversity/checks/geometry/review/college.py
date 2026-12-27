from material import *
import os
os.environ['HF_HUB_OFFLINE']='1'
os.environ['TRANSFORMERS_OFFLINE']='1'
os.environ['TOKENIZERS_PARALLELISM']='false'
def encode(sets):
    rec=campus()
    years=np.array([r[0] for r in rec])
    import torch
    torch.set_num_threads(3)
    from sentence_transformers import SentenceTransformer
    folder=next((Path.home()/'.cache/huggingface/hub/models--sentence-transformers--all-MiniLM-L6-v2/snapshots').glob('*/1_Pooling')).parent
    enc=SentenceTransformer(str(folder),local_files_only=True,device='cpu')
    print('MiniLM snapshot',folder.name,'articles',len(rec))
    def vectors(rows):
        length=max(len(x) for x in enc.tokenizer(rows,truncation=False)['input_ids'])
        print('texts',len(rows),'max tokens',length)
        assert length<=enc.max_seq_length
        return unit(enc.encode(rows,batch_size=24,show_progress_bar=False).astype(float))
    campus_v=vectors([s for r in rec for s in r[1:]]).reshape(len(rec),2,-1)
    rng=np.random.default_rng(SEED+8)
    picks=rng.permutation(len(rec))
    used=0
    outcomes={}
    for name,(d,x,z,t,n) in sets.items():
        idx=draw(t,np.random.default_rng(SEED))
        texts=d.argument.iloc[idx.ravel()].tolist()
        base=vectors(texts).reshape(len(t),8,-1)
        print(name,'min cosine to cache',np.min(np.sum(base*x['minilm'][idx],axis=-1)))
        assert np.min(np.sum(base*x['minilm'][idx],axis=-1))>.999
        ids=picks[used:used+len(t)*4].reshape(len(t),4)
        used+=len(t)*4
        merged=[a+'\n\n'+rec[j][1] for i,a in enumerate(texts) for j in ids[i//8]]
        paired=vectors(merged).reshape(len(t),8,4,-1)
        outcomes[name]=(base,paired,campus_v[ids,0])
    return years,campus_v,outcomes
if __name__=='__main__':
    sets=panels()
    years,v,out=encode(sets)
    from measure import article_summary,stress
    axes=directions(sets)['minilm']
    article_summary(years,v,axes)
    for name,data in out.items():
        stress(name,*data,axes)
