"""Score the planted rewrites (task 5): what each mode does to grounding and to the AI-style markers,
and the smallest effect of interest for grounding.

Each rewrite is split into sentences by the same spaCy model as the archive (cached), cleaned of page
text by the same rules, and scored against the same campus-year local lists as its original column
(pre-2022 lists; held-out campuses read only to 2021). Outputs go to data/derived/09_collapse_wild/rewrites/.

Usage, from the repository root:
    uv run --group collapse-wild python scripts/09_collapse_wild/score_rewrites.py --n-per-half 550
"""
import argparse
import json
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

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd

from src.collapse_wild.cleaning import tag_tail
from src.collapse_wild.corpus import DERIVED
from src.collapse_wild.grounding import GROUNDING, candidate_hits, text_key
from src.collapse_wild.pipeline import campus_grounding

RW = DERIVED / 'rewrites'
AI_WORDS = ['delve', 'delves', 'delved', 'delving', 'intricate', 'intricacies', 'underscore', 'underscores', 'underscored',
            'underscoring', 'showcase', 'showcases', 'showcased', 'showcasing', 'pivotal', 'realm', 'meticulous',
            'meticulously', 'commendable', 'tapestry', 'multifaceted', 'notably', 'testament', 'foster', 'fosters',
            'fostering', 'nuanced', 'seamless', 'seamlessly', 'vibrant', 'embark', 'embarking', 'resonate', 'resonates',
            'invaluable', 'unwavering', 'garner', 'garnered', 'bolster', 'bolstered', 'navigate', 'navigating',
            'landscape', 'crucial', 'comprehensive', 'enhance', 'enhancing', 'profound']
AI_WORD_RE = re.compile(r'\b(' + '|'.join(AI_WORDS) + r')\b', re.I)
LONG_DASH = '\u2014'
CONTENT_MODES = ['generate', 'draft', 'retrieve_record']
MEMORIZED_8GRAM_SHARE = 0.05     # generate-mode rewrites sharing more of their 8-word sequences are dropped
ADOPTION = 0.10                  # the smallest effect of interest: the drop at 10 percent of columns


def markers(text):
    n = max(len(text.split()), 1)
    return 1000 * len(AI_WORD_RE.findall(text)) / n, 1000 * text.count(LONG_DASH) / n


def eight_grams(text):
    w = re.sub(r"[^a-z0-9 ]", ' ', text.lower()).split()
    return {' '.join(w[i:i + 8]) for i in range(len(w) - 7)}


def split_paragraphs(text):
    ps = [re.sub(r'\s+', ' ', p).strip() for p in re.split(r'\n\s*\n|\n', text)]
    ps = [p for p in ps if p and not re.match(r'^(#+|\*\*|title:|headline:)', p, re.I)]
    return ps


def sentence_cache(texts):
    """spaCy en_core_web_trf sentences and entities for rewrite paragraphs, cached like the archive."""
    path = RW / 'cache_en_core_web_trf.pkl'
    cache = pickle.load(open(path, 'rb')) if path.exists() else {}
    todo = sorted({t for t in texts if text_key(t) not in cache}, key=len)
    if todo:
        import spacy
        spacy.prefer_gpu()
        nlp = spacy.load('en_core_web_trf', disable=['lemmatizer'])
        labels = {'PERSON', 'ORG', 'FAC', 'GPE', 'LOC', 'EVENT'}
        for t, doc in zip(todo, nlp.pipe(todo, batch_size=32)):
            cache[text_key(t)] = [(s.start_char, s.end_char, [(e.text, e.label_) for e in s.ents if e.label_ in labels])
                                  for s in doc.sents]
        pickle.dump(cache, open(path, 'wb'))
    return cache


def sentences_of(paragraphs, cache):
    out = []
    labels = tag_tail(paragraphs)
    for p, lab in zip(paragraphs, labels):
        if lab:
            continue
        for a, b, _ in cache[text_key(p)]:
            s = p[a:b].strip()
            if len(s.split()) >= 3:
                out.append(s)
    return out


def main(args):
    sample = pd.read_parquet(RW / 'sample.parquet')
    recs = []
    for model in ('4b', '8b'):
        path = RW / f'rewrites_{model}.jsonl'
        if path.exists():
            recs += [dict(json.loads(l), model_key=model) for l in path.read_text().splitlines()]
    rw = pd.DataFrame(recs)
    rw = rw[~rw['mode'].isin(['summary', 'summary_named', 'draft_notes'])]
    rw['paragraphs'] = rw.text.map(split_paragraphs)
    cache = sentence_cache([p for ps in rw.paragraphs for p in ps])
    rows = []
    for campus, sub in sample.groupby('campus'):
        G, parts = campus_grounding(campus, 2021, n_per_half=args.n_per_half)
        years = sorted(set(sub.year))
        lists, _ = G.build_all(years)
        df = parts['df']
        pos = {a: i for i, a in enumerate(df.article_id)}
        idx = np.array([pos[a] for a in sub.article_id])
        q_orig = G.score(idx, lists)
        orig = sub.assign(q=q_orig, n_sent=df.n_sent.to_numpy()[idx])
        for _, o in orig.iterrows():
            text = '\n\n'.join(o.kept_paragraphs)
            aw, ld = markers(text)
            rows.append(dict(campus=campus, article_id=o.article_id, year=o.year, draw_rank=o.draw_rank, mode='original',
                             model_key='human', q=o.q, n_sent=o.n_sent, words=len(text.split()), ai_words=aw, dashes=ld,
                             overlap8=np.nan))
        r_sub = rw[rw.campus == campus]
        for _, r in r_sub.iterrows():
            o = orig[orig.article_id == r.article_id].iloc[0]
            sents = sentences_of(r.paragraphs, cache)
            hits = candidate_hits(sents, G.candidates)
            vals = []
            for h in (0, 1):
                for d in range(GROUNDING['list_draws']):
                    L = lists[(o.year, h, d)]
                    vals.append(sum(1 for s in hits if s and not s.isdisjoint(L)))
            text = '\n\n'.join(r.paragraphs)
            aw, ld = markers(text)
            g8, o8 = eight_grams(text), eight_grams('\n\n'.join(o.kept_paragraphs))
            rows.append(dict(campus=campus, article_id=r.article_id, year=o.year, draw_rank=o.draw_rank, mode=r['mode'],
                             model_key=r.model_key, q=float(np.mean(vals)), n_sent=len(sents), words=len(text.split()),
                             ai_words=aw, dashes=ld, overlap8=len(g8 & o8) / max(1, len(g8))))
        print(f'{campus}: {len(r_sub)} rewrites scored', flush=True)
    out = pd.DataFrame(rows)
    out['share'] = out.q / out.n_sent.clip(lower=1)
    out.to_parquet(RW / 'rewrite_scores.parquet', index=False)

    # per-mode summary, paired with the originals
    base = out[out['mode'] == 'original'].set_index('article_id')
    summ = []
    for (model, mode), g in out[out['mode'] != 'original'].groupby(['model_key', 'mode']):
        g = g.copy()
        if mode in ('generate', 'generate_named'):
            g = g[g.overlap8 <= MEMORIZED_8GRAM_SHARE]
        b = base.loc[g.article_id]
        ratio = g.share.mean() / b.share.mean()
        rng = np.random.default_rng(1)
        boots = []
        for _ in range(999):
            k = rng.integers(0, len(g), len(g))
            boots.append(g.share.to_numpy()[k].mean() / b.share.to_numpy()[k].mean())
        summ.append(dict(model=model, mode=mode, columns=len(g), orig_share=round(b.share.mean(), 4),
                         rewrite_share=round(g.share.mean(), 4), ratio=round(ratio, 3),
                         ratio_lo=round(np.quantile(boots, 0.025), 3), ratio_hi=round(np.quantile(boots, 0.975), 3),
                         linear_change=round(g.share.mean() - b.share.mean(), 4),
                         count_ratio=round(g.q.mean() / b.q.mean(), 3),
                         words_ratio=round(g.words.mean() / b.words.mean(), 3),
                         ai_words=round(g.ai_words.mean(), 2), ai_words_orig=round(b.ai_words.mean(), 2),
                         dashes=round(g.dashes.mean(), 2), dashes_orig=round(b.dashes.mean(), 2),
                         dropped_memorized=int((out[(out.model_key == model) & (out['mode'] == mode)].overlap8 > MEMORIZED_8GRAM_SHARE).sum())))
    summ = pd.DataFrame(summ)
    print(summ.to_string(), flush=True)
    s4 = summ[(summ.model == '4b') & summ['mode'].isin(CONTENT_MODES) & (summ.ratio < 1)]
    if len(s4):
        least = s4.loc[s4.ratio.idxmax()]
        sesoi_log = float(-np.log(1 - ADOPTION + ADOPTION * least.ratio))
        sesoi_lin = float(-ADOPTION * least.linear_change)
        res = dict(least_destructive_mode=least['mode'], ratio=float(least.ratio), sesoi_log=round(sesoi_log, 4),
                   sesoi_linear=round(sesoi_lin, 5), adoption=ADOPTION)
    else:
        res = dict(note='no content-generating mode lowers grounding; T1a has no smallest effect and is gated')
    print(json.dumps(res), flush=True)
    summ.to_csv(RW / 'mode_summary.csv', index=False)
    (RW / 'sesoi_grounding.json').write_text(json.dumps(dict(res, n_per_half=args.n_per_half,
                                                             created=time.strftime('%Y-%m-%d %H:%M')), indent=1))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--n-per-half', type=int, required=True)
    main(ap.parse_args())
