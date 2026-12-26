"""Exploratory: does a local judge that reads what the labeller read recover the Cornell development labels?
Prints aggregates only. No test label is opened."""
import json, os, sys, re, time
os.environ['HF_HOME']='/Volumes/TheodoreMui/hf_cache'; os.environ['HF_HUB_OFFLINE']='1'
import numpy as np, pandas as pd
import mlx.core as mx
from mlx_lm import load
D='data/derived/09_collapse_wild/'
mx.set_cache_limit(1<<30)
model,tok=load('mlx-community/Qwen3-8B-4bit')
sys.path.insert(0,'scripts/09_collapse_wild')
from draw_labels import NOVELTY_INSTRUCTIONS as I
I=re.sub('<.*?>','',I)
ids=[tok.encode(x,add_special_tokens=False)[0] for x in 'AB']
def score(item,k,flip):
    ctx='\n'.join(f'{i+1}. {s}' for i,s in enumerate(item['context'][:k]))
    opts=('A. already stated\nB. new' if not flip else 'A. new\nB. already stated')
    m=f"{I}\n\nEntity: {item['note']}\nSentence: {item['target']}\n\nEarlier sentences:\n{ctx}\n\n{opts}\nAnswer with one letter."
    p=tok.apply_chat_template([dict(role='user',content=m)],add_generation_prompt=True,enable_thinking=False,tokenize=True)
    l=model(mx.array([p]))[0,-1]; d=float(l[ids[1]]-l[ids[0]]); mx.clear_cache()
    return d if not flip else -d   # higher = new
rows=[];t=time.time()
for part in ['dev','dev_opinion2']:
    items=json.load(open(D+f'labels/novelty_{part}_items.json'))['items']
    lab=pd.read_csv(D+f'labels/novelty_{part}_labels.csv').groupby('id').last().label
    st=pd.read_parquet(D+f'labels/novelty_{part}_key.parquet').set_index('id').stratum
    for it in items:
        if lab.get(it['id'],'unusable')=='unusable': continue
        a=score(it,20,0); b=score(it,20,1); c=score(it,0,0); d=score(it,0,1)
        rows.append((it['id'],lab[it['id']],st[it['id']],(a+b)/2,(c+d)/2))
r=pd.DataFrame(rows,columns=['id','label','stratum','judge20','judge0'])
r.to_parquet('plan/claude/local/judge.parquet')
print(len(r),round(time.time()-t),'s')
