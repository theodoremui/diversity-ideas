"""Keep NLI fixed and replace the claim. Post hoc diagnostic, no fitting."""
import os
import numpy as np
import pandas as pd
from transfer import components, report
from nli_transfer import examples
from encode_transfer import CACHE, assets
from pilot import OUT, SEED

def score(y,m):
    S = -np.outer(m,m)
    return np.mean([np.mean([np.mean(.5+.5*np.sign(S[i,y!=side,None]-S[i,(y==side)&(np.arange(len(y))!=i)]))
                    for i in np.flatnonzero(y==side)]) for side in np.unique(y)])

def main():
    os.environ['HF_HUB_OFFLINE']='1'
    import torch
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
    torch.set_num_threads(4)
    path = assets.snapshot('cross-encoder/nli-deberta-v3-base')
    tok = AutoTokenizer.from_pretrained(path,local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(path,local_files_only=True).eval()
    labels = model.config.label2id
    rows,pool = examples()
    graph = components(rows,pool)
    titles = {cid:title for cid,title,*_ in rows}
    rng = np.random.default_rng(SEED)
    ids = sorted(titles)
    while True:
        swap = dict(zip(ids,rng.permutation(ids)))
        if all(graph[k]!=graph[v] for k,v in swap.items()): break
    data = np.load(CACHE/'nli.npz')
    known = dict(zip(map(tuple,data['keys']),data['margins']))
    table = pd.DataFrame(rows,columns=['cid','title','side','pid','alt'])
    table['correct'] = [known[c,p] for c,_,_,p,_ in rows]
    for mode,hyp in [('shuffled',[titles[swap[c]] for c in table.cid]),
                     ('generic',['We should adopt this policy.']*len(rows))]:
        args = [pool[i]['text'] for i in table.pid]
        margins = np.empty(len(rows))
        order = sorted(range(len(rows)),key=lambda i:len(args[i])+len(hyp[i]))
        with torch.inference_mode():
            for j in range(0,len(order),24):
                idx = order[j:j+24]
                x = tok([args[i] for i in idx],[hyp[i] for i in idx],padding=True,truncation=True,max_length=512,return_tensors='pt')
                z = model(**x).logits
                margins[idx] = (z[:,labels['entailment']]-z[:,labels['contradiction']]).numpy()
        table[mode] = margins
        print(mode,'complete',len(rows))
    result = pd.DataFrame([dict(cid=c,component=graph[c],swap=swap[c],**{k:score(g.side.values,g[k].values) for k in ['correct','shuffled','generic']}) for c,g in table.groupby('cid')])
    old = pd.read_csv(OUT/'transfer_mpnet.csv')
    assert np.allclose(result.correct,old[~old.alt].set_index('cid').loc[result.cid,'nli'])
    result.to_csv(OUT/'claim_control.csv',index=False)
    report(result,'correct shuffled generic correct-shuffled correct-generic'.split())

if __name__=='__main__':
    main()
