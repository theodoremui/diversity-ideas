"""Shared loading for the pilot-strength checks. Saved pre-2022 drafts only; callers print totals only."""
import collections, glob, json, os, re, sys, unicodedata
from pathlib import Path
os.environ.setdefault('HF_HOME', '/Volumes/TheodoreMui/hf_cache')
os.environ['HF_HUB_OFFLINE'] = os.environ['TRANSFORMERS_OFFLINE'] = '1'
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[4]
os.chdir(ROOT)
D = 'data/derived/09_collapse_wild/'
R = D + 'rewrites/'
CAMPUSES = ['cornell', 'dartmouth', 'upenn', 'utaustin']
STOP = set('''the a an and or but of to in on at for with by from as is are was were be been has have had it its this that these those
he she they we you i his her their our your not no do does did so if than then there what which who when how all more most some any can will
would should could just about into over out up also only them such very because while where being other many much even make made like through
after before during between both each same own every still here must might well good people student students university college campus'''.split())
toks = lambda t: re.findall(r'[a-z0-9]+', unicodedata.normalize('NFKD', t.replace('’', "'")).encode('ascii', 'ignore').decode().lower().replace("'s", ''))
sents = lambda t: [s for s in re.split(r'(?<=[.!?])["”’\')]*\s+', t.strip()) if s] or ['']

def sample(campuses=CAMPUSES):
    s = pd.read_parquet(R + 'sample.parquet')
    s = s[s.campus.isin(campuses)].set_index('article_id')
    assert s.year.max() <= 2021
    return s

def drafts(models=('4b', '8b', 'gemma')):
    """{(model, article, mode key): text} and {article: note spans}. Repeat drafts keep their suffix, for example draft_record|s2."""
    s, out, notes = sample(), {}, {}
    for m in models:
        for line in open(R + f'rewrites_{m}.jsonl'):
            r = json.loads(line)
            if r['article_id'] in s.index:
                out[m, r['article_id'], r['mode']] = r['text']
                if r['mode'] == 'draft_notes_only':
                    notes[r['article_id']] = r['notes']
    return s, out, notes

def statements(col, spans, least=6):
    st = [re.sub(r'\s+', ' ', col.kept_paragraphs[p][a:b]).strip() for p, a, b, _ in spans]
    return [x for x in st if len(x.split()) >= least]

def stem(w):
    for suf in ('ingly', 'edly', 'ments', 'ment', 'ings', 'ing', 'ies', 'ied', 'ers', 'ed', 'es', 'ly', 's', 'er', 'e', 'y'):
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[:-len(suf)]
    return w

def boot(x, f, n=3000, seed=20261225):
    """x: one row per column. f maps resampled row indices to a statistic."""
    r = np.random.default_rng(seed); i = r.integers(len(x), size=(n, len(x)))
    return np.array([f(x[j]) for j in i])
