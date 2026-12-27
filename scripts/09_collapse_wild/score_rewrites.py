"""Score the rewrites with grounding version 8: what each mode does to grounding and to the AI-style
markers, the rewording suite behind the unit rule, and an interim smallest effect of interest.

Each rewrite is split into sentences by the same spaCy model as the archive (cached), cleaned of page
text by the same rules, and scored against the same campus-year primary lists (campus and town tiers,
by stories) as its original column. Cornell's lists use its news to 2026; held-out campuses are read only
to 2021. The rewording suite (src/collapse_wild/perturb.py) is applied to the original columns, and the
unit rule compares its shifts with those of the content-generating modes in hand. The smallest effect of
interest that counts is fixed at the second freeze from the realistic modes; the value written here from
the diagnostic modes is interim. Outputs go to data/derived/09_collapse_wild/rewrites/.

Usage, from the repository root (the spaCy step uses the GPU, so run it when no other GPU job runs, or set
CW_SPACY_CPU=1 to keep it on the CPU):
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/score_rewrites.py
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

from src.collapse_wild import rewording_checks as PT
from src.collapse_wild.article_cleaning import tag_tail
from src.collapse_wild.archive_corpus import DERIVED
from src.collapse_wild.local_grounding import GROUNDING, candidate_hits, text_key
from src.collapse_wild.campus_pipeline import groundings, parts
from src.collapse_wild.study_settings import HELD_OUT, PAPER_CAMPUSES

RW = DERIVED / 'rewrites'
AI_WORDS = ['delve', 'delves', 'delved', 'delving', 'intricate', 'intricacies', 'underscore', 'underscores', 'underscored',
            'underscoring', 'showcase', 'showcases', 'showcased', 'showcasing', 'pivotal', 'realm', 'meticulous',
            'meticulously', 'commendable', 'tapestry', 'multifaceted', 'notably', 'testament', 'foster', 'fosters',
            'fostering', 'nuanced', 'seamless', 'seamlessly', 'vibrant', 'embark', 'embarking', 'resonate', 'resonates',
            'invaluable', 'unwavering', 'garner', 'garnered', 'bolster', 'bolstered', 'navigate', 'navigating',
            'landscape', 'crucial', 'comprehensive', 'enhance', 'enhancing', 'profound']
AI_WORD_RE = re.compile(r'\b(' + '|'.join(AI_WORDS) + r')\b', re.I)
LONG_DASH = '\u2014'
CONTENT_MODES = ['generate', 'draft', 'retrieve_record', 'draft_notes_only', 'draft_record', 'draft_record_outside',
                 'partial']
HELPER_MODES = ['summary', 'summary_named', 'draft_notes']
SESOI_MODES = ['draft_notes_only', 'draft_record', 'partial']
POLISH_GRADED = ['polish_light', 'polish', 'polish_persuasive', 'polish_concise']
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
        if os.environ.get('CW_SPACY_CPU') != '1':   # CW_SPACY_CPU=1 keeps spaCy on the CPU while a GPU job runs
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


def list_share(sents, hits, lists, year, draws=GROUNDING['list_draws']):
    """Mean qualifying-sentence count over both halves and all draws of a year's lists (as for opinion)."""
    vals = [sum(1 for h in hits if h and not h.isdisjoint(lists[(year, half, d)])) for half in (0, 1) for d in range(draws)]
    return float(np.mean(vals))


def list_distinct(hits, lists, year, draws=GROUNDING['list_draws']):
    """Mean number of distinct list names over both halves and all draws (the unit-rule unit)."""
    names = set().union(*[h for h in hits if h]) if any(hits) else set()
    return float(np.mean([len(names & lists[(year, half, d)]) for half in (0, 1) for d in range(draws)]))


def main(args):
    sample = pd.read_parquet(RW / 'sample.parquet')
    sample = sample[sample.campus.isin(PAPER_CAMPUSES)]
    recs = []
    for model in ('4b', '8b', 'gemma'):
        path = RW / f'rewrites_{model}.jsonl'
        if path.exists():
            for line in path.read_text().splitlines():
                try:
                    recs.append(dict(json.loads(line), model_key=model))
                except json.JSONDecodeError:
                    pass          # a line still being written
    rw = pd.DataFrame(recs)
    rw = rw[~rw['mode'].isin(HELPER_MODES)]
    rw['paragraphs'] = rw.text.map(split_paragraphs)
    cache = sentence_cache([p for ps in rw.paragraphs for p in ps])
    rows, pert_rows = [], []
    for campus, sub in sample.groupby('campus'):
        last = 2021 if campus in HELD_OUT else 2026
        p = parts(campus, last)
        gs, _, _ = groundings(campus, last, p, sources=('opinion',))
        G = gs['opinion'][0]
        lists = G.tiered(G.build_all(sorted(set(sub.year)))[0])
        name_set = set().union(*lists.values())
        pos = {a: i for i, a in enumerate(p['df'].article_id)}
        orig = {}
        for _, o in sub.iterrows():
            sents = p['sents'][pos[o.article_id]]
            hits = candidate_hits(sents, G.candidates)
            q = list_share(sents, hits, lists, o.year)
            qd = list_distinct(hits, lists, o.year)
            orig[o.article_id] = (o, q, len(sents))
            text = '\n\n'.join(o.kept_paragraphs)
            aw, ld = markers(text)
            rows.append(dict(campus=campus, article_id=o.article_id, year=o.year, draw_rank=o.draw_rank, mode='original',
                             model_key='human', q=q, qd=qd, n_sent=len(sents), words=len(text.split()), ai_words=aw, dashes=ld,
                             overlap8=np.nan))
            # rewording suite on the original's sentences
            in_list = lambda s: sorted(candidate_hits([s], name_set)[0], key=len, reverse=True)[:1]
            variants = {k: f(sents) for k, f in PT.SUITE.items()}
            variants['names'] = PT.repeat_names(sents, in_list)
            for k, vs in variants.items():
                vh = candidate_hits(vs, G.candidates)
                pert_rows.append(dict(campus=campus, article_id=o.article_id, rule=k, q=list_share(vs, vh, lists, o.year),
                                      n_sent=len(vs), q0=q, n0=len(sents)))
        r_sub = rw[rw.campus == campus]
        for _, r in r_sub.iterrows():
            o, q0, n0 = orig[r.article_id]
            sents = sentences_of(r.paragraphs, cache)
            hits = candidate_hits(sents, G.candidates)
            text = '\n\n'.join(r.paragraphs)
            aw, ld = markers(text)
            g8, o8 = eight_grams(text), eight_grams('\n\n'.join(o.kept_paragraphs))
            rows.append(dict(campus=campus, article_id=r.article_id, year=o.year, draw_rank=o.draw_rank, mode=r['mode'],
                             model_key=r.model_key, key=r.key, q=list_share(sents, hits, lists, o.year), qd=list_distinct(hits, lists, o.year), n_sent=len(sents),
                             words=len(text.split()), ai_words=aw, dashes=ld, overlap8=len(g8 & o8) / max(1, len(g8))))
        print(f'{campus}: {len(r_sub)} rewrites scored', flush=True)
    out = pd.DataFrame(rows)
    out['share'] = out.q / out.n_sent.clip(lower=1)
    out.to_parquet(RW / 'rewrite_scores_v8.parquet', index=False)

    # per-mode summary, paired with the originals
    base = out[out['mode'] == 'original'].set_index('article_id')
    summ = []
    for (model, mode), g in out[out['mode'] != 'original'].groupby(['model_key', 'mode']):
        g = g.copy()
        if mode in ('generate', 'generate_named'):
            g = g[g.overlap8 <= MEMORIZED_8GRAM_SHARE]
        if g.empty:
            continue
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
                         distinct_ratio=round((g.qd.mean() / g.words.mean()) / (b.qd.mean() / b.words.mean()), 3),
                         words_ratio=round(g.words.mean() / b.words.mean(), 3),
                         ai_words=round(g.ai_words.mean(), 2), ai_words_orig=round(b.ai_words.mean(), 2),
                         dashes=round(g.dashes.mean(), 2), dashes_orig=round(b.dashes.mean(), 2)))
    summ = pd.DataFrame(summ)
    print(summ.to_string(), flush=True)
    summ.to_csv(RW / 'mode_summary_v8.csv', index=False)

    # unit rule: shift in sentence share under the rewording suite against the content-generating modes
    pr = pd.DataFrame(pert_rows)
    pr['shift'] = pr.q / pr.n_sent.clip(lower=1) - pr.q0 / pr.n0.clip(lower=1)
    pr['shift_count'] = pr.q - pr.q0
    pert = pr.groupby('rule')[['shift', 'shift_count']].mean()
    polish_shift = summ[(summ.model == '4b') & summ['mode'].isin(POLISH_GRADED)].set_index('mode').linear_change
    for m, v in polish_shift.items():          # graded polish is part of the suite (proposal 5.3)
        pert.loc[m, 'shift'] = v
    content = summ[(summ.model == '4b') & summ['mode'].isin(CONTENT_MODES)].set_index('mode').linear_change
    rule = dict(perturbation_shift=pert['shift'].round(5).to_dict(), perturbation_count_shift=pert['shift_count'].round(4).to_dict(),
                content_shift=content.round(5).to_dict(), fraction=PT.UNIT_RULE_FRACTION,
                sentence_share_stays=bool(PT.unit_rule(pert['shift'].to_dict(), content.to_dict())) if len(content) else None,
                content_modes_in_hand=sorted(content.index))
    print(json.dumps(rule), flush=True)
    pr.to_parquet(RW / 'perturbation_scores_v8.parquet', index=False)
    (RW / 'unit_rule_v8.json').write_text(json.dumps(dict(rule, created=time.strftime('%Y-%m-%d %H:%M')), indent=1))

    # Smallest effect (experiments 6.3): the drop at 10 percent adoption of the least destructive of the
    # realistic content-generating modes with a net decline in Qwen3 4B: notes drafting, drafting with
    # record passages, and partial adoption. Given in both units, because the unit rule may switch it.
    res = dict(adoption=ADOPTION, candidate_modes=SESOI_MODES, interim=True)
    s4 = summ[(summ.model == '4b') & summ['mode'].isin(SESOI_MODES)]
    for unit, col in (('sentence_share', 'ratio'), ('distinct_per_word', 'distinct_ratio')):
        neg = s4[s4[col] < 1]
        if len(neg):
            least = neg.loc[neg[col].idxmax()]
            res[unit] = dict(least_destructive_mode=least['mode'], ratio=float(least[col]),
                             sesoi_log=round(float(-np.log(1 - ADOPTION + ADOPTION * least[col])), 4))
        else:
            res[unit] = dict(note='no candidate mode lowers grounding in this unit: the outcome is gated')
    least_share = s4[s4.ratio < 1]
    if len(least_share):
        res['sentence_share']['sesoi_linear'] = round(float(-ADOPTION * least_share.loc[least_share.ratio.idxmax()].linear_change), 5)
    print(json.dumps(res), flush=True)
    (RW / 'sesoi_grounding_v8.json').write_text(json.dumps(dict(res, created=time.strftime('%Y-%m-%d %H:%M')), indent=1))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    main(ap.parse_args())
