"""Named-entity extraction for the held-out campuses of proposal 09.

This step is allowed before the freeze because it produces no outcome: it only caches,
for every paragraph, the sentences and the spaCy entities in them. No local-name list
and no local-specificity score is computed here.

It reproduces the Cornell development notebook exactly (same model, same labels, same
paragraph normalization, same cache key and format), so the frozen code can read these
caches unchanged.

Usage, from the repository root, one campus at a time:
    caffeinate -i uv run python scripts/09_collapse_wild/extract_entities.py dartmouth upenn utaustin

Caches go to data/derived/09_collapse_wild/heldout/<campus>/, which Git ignores.
Article text never leaves the machine; models load offline.
"""
import hashlib
import os
import pickle
import re
import sys
import time
from pathlib import Path

if Path('/Volumes/TheodoreMui/hf_cache').exists():
    os.environ['HF_HOME'] = '/Volumes/TheodoreMui/hf_cache'
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'
os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'

import pandas as pd
import spacy

ROOT = Path(__file__).resolve().parents[2]
DESKS = {'news': ROOT / 'data/corpus/news_2010_2026/current',
         'opinion': ROOT / 'data/corpus/opinions_2010_2026/current'}
OUT = ROOT / 'data/derived/09_collapse_wild/heldout'
MODEL = 'en_core_web_trf'
LABELS = {'PERSON', 'ORG', 'FAC', 'GPE', 'LOC', 'EVENT'}
FIRST_YEAR = 2013   # held-out campuses start in spring 2014 (settings.STUDY_START), and the 2014 list window starts in 2013
HELD_OUT = {'dartmouth', 'upenn', 'utaustin', 'ucsd'}


def text_key(text):
    return hashlib.sha1(text.encode('utf8')).hexdigest()[:20]


def load_cache(path):
    return pickle.load(open(path, 'rb')) if path.exists() else {}


def save_cache(cache, path):
    tmp = path.with_suffix('.tmp')
    pickle.dump(cache, open(tmp, 'wb'))
    tmp.replace(path)


def paragraphs(campus):
    """Every normalized paragraph of a campus's news and opinion from FIRST_YEAR on."""
    out = []
    for desk, folder in DESKS.items():
        for f in sorted((folder / 'articles' / campus).glob('*.parquet')):
            if int(f.stem) < FIRST_YEAR:
                continue
            for ps in pd.read_parquet(f, columns=['paragraphs']).paragraphs:
                for p in (ps if ps is not None else []):
                    p = re.sub(r'\s+', ' ', str(p)).strip()
                    if p:
                        out.append(p)
    return out


def snapshot(folder):
    return Path(os.readlink(folder)).name[:8] if folder.is_symlink() else folder.name[:8]


def run(campus, nlp, limit=None):
    assert campus in HELD_OUT, f'{campus} is not a held-out campus'
    folder = OUT / campus
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f'cache_{MODEL}.pkl'
    cache = load_cache(path)
    texts = paragraphs(campus)
    todo = sorted({t for t in texts if text_key(t) not in cache}, key=len)
    if limit:
        todo = todo[:limit]
    print(f'{campus}: {len(texts):,} paragraphs, {len(todo):,} to extract '
          f'(news {snapshot(DESKS["news"])}, opinion {snapshot(DESKS["opinion"])})', flush=True)
    t0 = time.time()
    for n, (t, doc) in enumerate(zip(todo, nlp.pipe(todo, batch_size=64)), 1):
        cache[text_key(t)] = [(s.start_char, s.end_char,
                               [(e.text, e.label_) for e in s.ents if e.label_ in LABELS])
                              for s in doc.sents]
        if n % 20000 == 0:
            save_cache(cache, path)
            rate = n / (time.time() - t0)
            print(f'  {campus}: {n:,}/{len(todo):,}, {rate:.0f}/s, '
                  f'about {(len(todo) - n) / rate / 60:.0f} min left', flush=True)
    save_cache(cache, path)
    print(f'{campus}: done, {len(cache):,} paragraphs cached in {time.time() - t0:.0f}s', flush=True)


if __name__ == '__main__':
    args = sys.argv[1:]
    limit = None
    if args and args[0].startswith('--limit='):
        limit = int(args.pop(0).split('=')[1])
    spacy.prefer_gpu()
    nlp = spacy.load(MODEL, disable=['lemmatizer'])
    for campus in args:
        run(campus, nlp, limit)
