"""Exploratory held-out compositional test. No test-time labels enter model scores."""
import os
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
import crossover
from pilot import OUT, assets, unit
from transfer import training
from encode_transfer import CACHE

# New subjects, syntactic frames and consequences. Two frames use a proposed
# measure and two use an existing measure. Positive target means policy in force.
HELD_POLICIES = ['a regional rail pass','a local recycling ordinance',
                 'a tourism levy','a library membership charge',
                 'a workplace training requirement','a clean fuel standard',
                 'a commercial rent cap','a downtown traffic restriction',
                 'a water conservation mandate','a citywide delivery curfew',
                 'a tax credit for small businesses','a municipal composting scheme']
HELD_FRAMES = [
    ('When {} is enacted, it will ', 'When {} is defeated, it will '),
    ('Voting for {} will ', 'Voting against {} will '),
    ('Keeping {} in place will ', 'Repealing {} will '),
    ('If we retain {}, the result will be to ', 'If we scrap {}, the result will be to ')]
HELD_OUTCOMES = [('boost local trade','hurt local trade'),
                 ('prevent delays','cause delays'),
                 ('lower accident rates','raise accident rates'),
                 ('strengthen public trust','weaken public trust'),
                 ('cut unnecessary waste','generate unnecessary waste'),
                 ('protect vulnerable residents','endanger vulnerable residents')]


def inputs():
    train = crossover.generate()
    test = crossover.generate(HELD_POLICIES,HELD_FRAMES,HELD_OUTCOMES)
    assert not set(train.text)&set(test.text)
    return train,test


def nli_baseline(test):
    import torch
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
    path = assets.snapshot('cross-encoder/nli-deberta-v3-base')
    model = AutoModelForSequenceClassification.from_pretrained(path,local_files_only=True).eval()
    tok = AutoTokenizer.from_pretrained(path,local_files_only=True)
    labels = model.config.label2id
    margins = []
    with torch.inference_mode():
        for i in range(0,len(test),24):
            batch = test.iloc[i:i+24]
            hypotheses = ['We should '+('adopt ' if f<2 else 'keep ')+p+'.'
                          for f,p in zip(batch.frame,batch.policy)]
            x = tok(batch.text.tolist(),hypotheses,padding=True,return_tensors='pt')
            logits = model(**x).logits
            margins.extend((logits[:,labels['entailment']]-logits[:,labels['contradiction']]).tolist())
    return np.array(margins)


def run():
    os.environ['HF_HUB_OFFLINE']='1'
    import torch
    from sentence_transformers import SentenceTransformer
    torch.set_num_threads(4)
    train,test = inputs()
    print('synthetic train/test sizes',len(train),len(test))
    metrics = {}
    for enc,model in assets.ENCODERS.items():
        e = SentenceTransformer(assets.snapshot(model), device='cpu',local_files_only=True)
        z = unit(e.encode(train.text.tolist()+test.text.tolist(),batch_size=64).astype(float))
        del e
        tr,te = z[:len(train)],z[len(train):]
        np.savez(CACHE/f'factor_{enc}.npz',x=z,train=train.text.tolist(),test=test.text.tolist())
        # One joint fit equivalent to three separate ridge models. No hyperparameter selection.
        tgt,val,direct = Ridge(alpha=1.).fit(tr,train[['target','value','side']]).predict(te).T
        print(enc,'individual binary accuracies',dict(zip(['target','value','direct','product'],
           [round(float((np.sign(x)==y).mean()),4) for x,y in
            [(tgt,test.target),(val,test.value),(direct,test.side),(tgt*val,test.side)]])))
        u = training(enc.lower())[0]['reflect']
        for name,p in [('shift',te@u),('direct',direct),('value',val),('product',tgt*val)]:
            metrics[enc+'_'+name] = -np.outer(p,p)
    m = nli_baseline(test)
    np.save(CACHE/'factor_nli.npy',m)
    metrics['nli'] = -np.outer(m,m)
    r = crossover.evaluate(test,metrics)
    r.groupby(['policy','frame','aligned'])[list(metrics)].mean().to_csv(OUT/'factor_test.csv')


if __name__=='__main__':
    run()
