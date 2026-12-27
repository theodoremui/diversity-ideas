"""Encode public PERSPECTRUM texts offline, verifying alignment to the pilot."""
import json
import os
from pathlib import Path
import numpy as np
from pilot import assets

DATA = assets.ROOT / 'data/external/perspectrum'
CACHE = assets.ROOT / 'data/derived/stance_reflection'


def read_json(name):
    return json.loads((DATA / (name + '_v1.0.json')).read_text())


def corpus():
    claims = read_json('perspectrum_with_answers')
    pool = {p['pId']: p['text'] for p in read_json('perspective_pool')}
    keys = sorted({p for c in claims for g in c['perspectives'] for p in g['pids']})
    return keys, [pool[k] for k in keys]


if __name__ == '__main__':
    os.environ['HF_HUB_OFFLINE'] = '1'
    import torch
    from sentence_transformers import SentenceTransformer
    torch.set_num_threads(4)
    CACHE.mkdir(parents=True, exist_ok=True)
    keys, texts = corpus()
    train = assets.load()
    print('encoding',len(keys),'referenced perspective IDs')
    for enc, model in assets.ENCODERS.items():
        name = enc.lower()
        dest = CACHE / f'{name}.npz'
        if dest.exists():
            continue
        path = assets.snapshot(model)
        e = SentenceTransformer(path, device='cpu', local_files_only=True)
        idx = np.linspace(0, len(train)-1, 64, dtype=int)
        a = e.encode(train.argument.iloc[idx].tolist(), normalize_embeddings=True)
        sim = (a * np.load(assets.OUT / f'argkp_{name}.npy')[idx]).sum(1)
        print(enc, Path(path).name, 'min anchor cosine',sim.min())
        assert sim.min() > 0.999
        chunks = []
        for i in range(0, len(keys), 1000):
            chunks.append(e.encode(texts[i:i+1000],batch_size=64,normalize_embeddings=True))
            print(enc, i+len(chunks[-1]))
        np.savez(dest, ids=keys, texts=texts, x=np.vstack(chunks), revision=Path(path).name)
        del e
