"""Compute a claim-aware baseline for the same held-out arguments on local CPU."""
import os
import numpy as np
from encode_transfer import CACHE, assets, read_json


def examples():
    split = read_json('dataset_split')
    pool = {p['pId']: p for p in read_json('perspective_pool')}
    rows = []
    for c in read_json('perspectrum_with_answers'):
        cid = c['cId']
        if split[str(cid)] != 'test':
            continue
        groups = c['perspectives']
        if min(sum(g['stance_label_3'] == y for g in groups) for y in ('SUPPORT', 'UNDERMINE')) < 2:
            continue
        for g in groups:
            ids = g['pids']
            pid = next((i for i in ids if pool[i]['source'] != 'paraphrase'), ids[0])
            alt = next((i for i in reversed(ids) if i != pid), pid)
            rows.append((cid, c['text'], g['stance_label_3'], pid, alt))
    return rows, pool


if __name__ == '__main__':
    os.environ['HF_HUB_OFFLINE'] = '1'
    import torch
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
    torch.set_num_threads(4)
    name = assets.snapshot('cross-encoder/nli-deberta-v3-base')
    tok = AutoTokenizer.from_pretrained(name, local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(name, local_files_only=True).eval()
    rows, pool = examples()
    pairs = {(cid,p): (pool[p]['text'],claim) for cid,claim,_,a,b in rows for p in (a,b)}
    keys = sorted(pairs, key=lambda key: sum(map(len,pairs[key])))
    print(len(rows),len(keys),model.config.label2id)
    margins = []
    with torch.inference_mode():
        for i in range(0,len(keys),24):
            args, claims = zip(*(pairs[k] for k in keys[i:i+24]))
            inputs = tok(list(args),list(claims),padding=True,truncation=True,max_length=512,return_tensors='pt')
            logits = model(**inputs).logits
            labels = model.config.label2id
            margins.extend((logits[:,labels['entailment']]-logits[:,labels['contradiction']]).tolist())
            if i % 240 == 0: print(len(margins))
    np.savez(CACHE / 'nli.npz',keys=keys,margins=margins)
    print('done',len(margins))
