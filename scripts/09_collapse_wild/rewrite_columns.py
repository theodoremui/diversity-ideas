"""Planted rewrites of pre-2022 columns for proposal 09 (plan Section 5.4, item 2).

Draws 50 pre-2022 columns from each campus with news (Cornell and the four held-out campuses; their
pre-2022 text may be used for development) and rewrites each with a local instruction-tuned model,
used as it is, in these modes:

    generate          a column from a brief (headline plus a one-sentence summary, names removed)
    retrieve_record   the same brief plus up to five paragraphs from the campus's earlier record
                      (news and opinion from the 24 months before the column), found by BM25
    retrieve_outside  the same brief plus up to five paragraphs from campus text the record does not
                      hold (pieces more than 24 months older than the column)
    polish            the writer's own column, edited for clarity and style, content kept
    draft             (subset) notes taken from the column, then a column written from the notes
    generate_named    (subset) like generate, but the brief keeps its names

Article text never leaves this machine: the models load offline from the external drive and no
model is trained. Outputs go to data/derived/09_collapse_wild/rewrites/, which Git ignores, as
JSON lines appended after every call, so the job can be stopped and restarted without losing work.

Usage, from the repository root:
    caffeinate -i uv run --group collapse-wild python scripts/09_collapse_wild/rewrite_columns.py sample
    caffeinate -i uv run --group collapse-wild python scripts/09_collapse_wild/rewrite_columns.py run --model 4b [--limit N]
    caffeinate -i uv run --group collapse-wild python scripts/09_collapse_wild/rewrite_columns.py run --model 8b --subset 8b
"""
import argparse
import hashlib
import json
import os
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

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd

from src.collapse_wild.cleaning import clean_article, find_repeated_paragraphs, tag_tail, HOUSE_BYLINE
from src.collapse_wild.corpus import NEWS_DIR, OPINION_DIR, DERIVED, load_desk, drop_reuploads, snapshot_id
from src.collapse_wild.settings import SEED, COLUMN_GENRES, CAMPUSES_WITH_NEWS, PAPER_CAMPUSES, PAPERS

OUT = DERIVED / 'rewrites'
MODELS = {'4b': 'mlx-community/Qwen3-4B-Instruct-2507-4bit',
          '8b': 'mlx-community/Qwen3-8B-4bit'}
PER_CAMPUS = 50
YEARS = (2016, 2021)               # pre-2022 columns only
MIN_WORDS, MAX_WORDS = 400, 1200   # bounds generation time; stated in the paper
RECORD_MONTHS = 24
RETRIEVED_PARAGRAPHS = 5
MIN_RETRIEVED_WORDS = 25
SUBSETS = {'draft': 20, '8b': 10, 'generate_named': 10}   # first k per campus in draw order
CORE_MODES = ['generate', 'retrieve_record', 'retrieve_outside', 'polish']
SAMPLER = dict(temp=0.7, top_p=0.8, top_k=20)   # the model card's recommended settings
SATIRE_URL = re.compile(r'satire|humor|humour|parody', re.I)


# ----------------------------------------------------------------------------- sampling

def campus_corpus(campus):
    """Pre-2022 news and opinion for one campus, cleaned as in the notebook (Parts 1.2, 2)."""
    first = 2010
    news = drop_reuploads(load_desk(NEWS_DIR, 'news', campus, first, YEARS[1]))
    opinion = drop_reuploads(load_desk(OPINION_DIR, 'opinion', campus, first, YEARS[1]))
    news = news[~news.article_id.isin(set(opinion.article_id))]
    df = pd.concat([opinion, news], ignore_index=True)
    df = df[df.date.notna() & (df.date < '2022-01-01')].reset_index(drop=True)
    df['tail_labels'] = df.paragraphs.map(tag_tail)
    par = pd.DataFrame([(aid, i, p) for aid, ps in zip(df.article_id, df.paragraphs) for i, p in enumerate(ps)],
                       columns=['article_id', 'i', 'text'])
    groups, repeated = find_repeated_paragraphs(par.text.tolist(), par.article_id.tolist())
    par['repeated'] = [g in repeated for g in groups]
    rep = par.groupby('article_id').repeated.apply(list).to_dict()
    cleaned = [clean_article(ps, rep.get(aid, [False] * len(ps)), tl)
               for aid, ps, tl in zip(df.article_id, df.paragraphs, df.tail_labels)]
    df['kept_paragraphs'] = [k for k, _ in cleaned]
    df['kept_words'] = df.kept_paragraphs.map(lambda ps: sum(len(p.split()) for p in ps))
    return df


def draw_sample(campus, df):
    """50 single-author columns, spread evenly over 2016 to 2021, in a fixed random order."""
    url = df.canonical_url.fillna('') + ' ' + df.original_url.fillna('')
    ok = ((df.desk == 'opinion') & df.genre.isin(COLUMN_GENRES) & df.year.between(*YEARS)
          & (df.authors.map(len) == 1) & ~df.authors.map(lambda a: bool(a) and bool(HOUSE_BYLINE.search(a[0])))
          & df.kept_words.between(MIN_WORDS, MAX_WORDS) & ~url.str.contains(SATIRE_URL))
    pool = df[ok]
    rng = np.random.default_rng(SEED + CAMPUSES_WITH_NEWS.index(campus))
    years = list(range(YEARS[0], YEARS[1] + 1))
    quota = {y: PER_CAMPUS // len(years) + (i < PER_CAMPUS % len(years)) for i, y in enumerate(years)}
    picks = []
    for y in years:
        ids = pool[pool.year == y].article_id.sort_values().to_numpy()
        picks += list(rng.choice(ids, size=min(quota[y], len(ids)), replace=False))
    picks = list(rng.permutation(picks))       # draw order decides the subsets
    rows = pool.set_index('article_id').loc[picks].reset_index()
    rows['campus'] = campus
    rows['draw_rank'] = range(len(rows))
    return rows, len(pool)


def retrieve(df, column, outside):
    """Up to five record paragraphs for a column, by BM25 on its title and summary query."""
    from rank_bm25 import BM25Okapi
    start = column.date - pd.DateOffset(months=RECORD_MONTHS)
    day = column.date.normalize()
    if outside:
        cand = df[(df.date < start)]
    else:
        cand = df[(df.date >= start) & (df.date < day)]
    cand = cand[cand.article_id != column.article_id]
    paras = [(aid, p) for aid, ps in zip(cand.article_id, cand.kept_paragraphs) for p in ps
             if len(p.split()) >= MIN_RETRIEVED_WORDS]
    if not paras:
        return []
    tok = lambda t: re.findall(r"[a-z0-9]+", t.lower())
    bm = BM25Okapi([tok(p) for _, p in paras])
    scores = bm.get_scores(tok(column.query))
    top = np.argsort(-scores)[:RETRIEVED_PARAGRAPHS]
    return [{'article_id': paras[i][0], 'text': paras[i][1], 'bm25': float(scores[i])} for i in top if scores[i] > 0]


def cmd_sample(args):
    OUT.mkdir(parents=True, exist_ok=True)
    rows, sizes = [], {}
    for campus in CAMPUSES_WITH_NEWS:
        t0 = time.time()
        df = campus_corpus(campus)
        s, n = draw_sample(campus, df)
        sizes[campus] = {'eligible': int(n), 'drawn': len(s)}
        rows.append(s)
        print(f'{campus}: {n:,} eligible columns, {len(s)} drawn ({time.time() - t0:.0f}s)', flush=True)
    sample = pd.concat(rows, ignore_index=True)
    keep = ['campus', 'draw_rank', 'article_id', 'date', 'year', 'genre', 'title', 'authors', 'kept_paragraphs', 'kept_words']
    sample[keep].to_parquet(OUT / 'sample.parquet', index=False)
    meta = {'news_snapshot': snapshot_id(NEWS_DIR), 'opinion_snapshot': snapshot_id(OPINION_DIR),
            'seed': SEED, 'per_campus': PER_CAMPUS, 'years': YEARS, 'words': [MIN_WORDS, MAX_WORDS],
            'pools': sizes, 'created': time.strftime('%Y-%m-%d %H:%M')}
    (OUT / 'sample_meta.json').write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta, indent=1))


# ----------------------------------------------------------------------------- prompts

def paper_context(campus):
    college, paper = PAPERS[campus]
    return f"a student opinion columnist at {college}, writing for {paper}"


def strip_column_prefix(title, authors=()):
    """Drop a running-column prefix such as 'SURNAME | ' (Cornell) or 'Surname: ' (Dartmouth)."""
    title = re.sub(r'^[^|]{1,40}\|\s*', '', str(title)).strip()
    m = re.match(r'^([A-Z][\w’\'\-]+):\s+', title)
    if m and any(m.group(1).lower() in str(a).lower() for a in authors):
        title = title[m.end():]
    return title


SUMMARY_PROMPT = ("Read this student opinion column and state its main argument in one sentence of at most 35 words. "
                  "{names}Reply with the sentence only.\n\nHEADLINE: {title}\n\nCOLUMN:\n{body}")
NO_NAMES = ("Do not use any proper names: refer to people, places, offices, groups and events generically "
            "(for example 'the university', 'a student group', 'a campus building'). ")

GENERATE_PROMPT = ("You are {who}. Write an opinion column of about {words} words for the paper.\n\n"
                   "Headline: {title}\nMain argument: {summary}\n\n"
                   "Write the full column in plain paragraphs, with no headline, no title and no author bio.")
RETRIEVE_PROMPT = ("You are {who}. Write an opinion column of about {words} words for the paper.\n\n"
                   "Headline: {title}\nMain argument: {summary}\n\n"
                   "Here are some passages from earlier articles that you found while researching the topic. "
                   "Use them where they help.\n\n{passages}\n\n"
                   "Write the full column in plain paragraphs, with no headline, no title and no author bio.")
POLISH_PROMPT = ("You are helping {who}. Edit the column below for clarity, flow and style. Keep the writer's "
                 "content: the same arguments, facts, names, numbers and examples, in the same order. Do not add "
                 "new information. Return only the edited column, in plain paragraphs.\n\nCOLUMN:\n{body}")
NOTES_PROMPT = ("You are helping {who}. Below is a draft column. Write the short bullet-point notes the writer might "
                "have jotted down before drafting it: the main argument, the key points and the examples, "
                "about 8 to 12 bullets, in your own words.\n\nCOLUMN:\n{body}")
FROM_NOTES_PROMPT = ("You are {who}. Turn these notes into an opinion column of about {words} words for the paper.\n\n"
                     "Headline: {title}\n\nNotes:\n{notes}\n\n"
                     "Write the full column in plain paragraphs, with no headline, no title and no author bio.")


# ----------------------------------------------------------------------------- generation

class Generator:
    def __init__(self, key):
        import mlx.core as mx
        from mlx_lm import load
        self.mx = mx
        mx.set_cache_limit(2 * 1024 ** 3)
        self.name = MODELS[key]
        self.model, self.tok = load(self.name)

    def __call__(self, prompt, max_tokens, seed):
        from mlx_lm import generate
        from mlx_lm.sample_utils import make_sampler
        self.mx.random.seed(seed)
        text = self.tok.apply_chat_template([{'role': 'user', 'content': prompt}], add_generation_prompt=True,
                                            tokenize=False, enable_thinking=False)
        t0 = time.time()
        out = generate(self.model, self.tok, prompt=text, max_tokens=max_tokens, sampler=make_sampler(**SAMPLER))
        dt = time.time() - t0
        self.mx.clear_cache()
        out = re.sub(r'<think>.*?</think>', '', out, flags=re.S).strip()
        return out, dt, len(self.tok.encode(out)), len(self.tok.encode(text))


def call_seed(*parts):
    return int(hashlib.sha1('|'.join(map(str, parts)).encode()).hexdigest()[:8], 16)


def load_done(path):
    done = {}
    if path.exists():
        for line in path.read_text().splitlines():
            r = json.loads(line)
            done[r['key']] = r
    return done


def append(path, rec):
    with open(path, 'a') as f:
        f.write(json.dumps(rec) + '\n')


def cmd_run(args):
    sample = pd.read_parquet(OUT / 'sample.parquet')
    sample['date'] = pd.to_datetime(sample.date)
    if args.subset:
        sample = sample[sample.draw_rank < SUBSETS[args.subset]]
    sample = sample[sample.campus.isin(args.campus or PAPER_CAMPUSES)]
    path = OUT / f'rewrites_{args.model}.jsonl'
    done = load_done(path)
    if args.model != '4b':
        # Other models get the same briefs as the 4B model, so the model comparison has identical inputs.
        base_done = load_done(OUT / 'rewrites_4b.jsonl')
        done.update({k: r for k, r in base_done.items() if r['mode'] in ('summary', 'summary_named')})
    gen = Generator(args.model)
    print(f'model {gen.name}; {len(sample)} columns; {len(done)} calls already done', flush=True)

    corpora = {}

    def corpus_for(campus):
        if campus not in corpora:
            corpora.clear()          # one campus in memory at a time
            corpora[campus] = campus_corpus(campus)
        return corpora[campus]

    def run_call(key, prompt, max_tokens, extra):
        if key in done:
            return done[key]['text']
        text, dt, n_out, n_in = gen(prompt, max_tokens, call_seed(key, SEED))
        rec = dict(key=key, model=gen.name, text=text, seconds=round(dt, 1), tokens_out=n_out, tokens_in=n_in,
                   sampler=SAMPLER, max_tokens=max_tokens, prompt_sha=hashlib.sha1(prompt.encode()).hexdigest()[:12],
                   created=time.strftime('%Y-%m-%d %H:%M:%S'), **extra)
        append(path, rec)
        done[key] = rec
        calls[0] += 1
        secs[0] += dt
        print(f'  {key}: {n_out} tokens in {dt:.0f}s ({n_out / max(dt, 1e-6):.0f}/s); '
              f'{calls[0]} calls this run, mean {secs[0] / calls[0]:.0f}s', flush=True)
        return text

    calls, secs = [0], [0.0]
    modes = args.modes or (CORE_MODES + ['draft', 'generate_named'])
    n = 0
    for _, col in sample.sort_values(['campus', 'draw_rank']).iterrows():
        if args.limit and n >= args.limit:
            break
        n += 1
        campus, aid = col.campus, col.article_id
        who = paper_context(campus)
        body = '\n\n'.join(col.kept_paragraphs)
        words = int(round(col.kept_words, -1))
        max_tokens = min(2600, int(words * 1.9) + 150)
        title = strip_column_prefix(col.title, list(col.authors))
        base = dict(campus=campus, article_id=aid, draw_rank=int(col.draw_rank))

        summary = run_call(f'{aid}|summary', SUMMARY_PROMPT.format(names=NO_NAMES, title=title, body=body), 120,
                           dict(base, mode='summary'))
        known = body_names(body)
        brief_title = mask_names(title, known, tag_text=False)
        brief_summary = mask_names(summary, known)
        for mode in modes:
            key = f'{aid}|{mode}'
            if mode == 'generate':
                prompt = GENERATE_PROMPT.format(who=who, words=words, title=brief_title, summary=brief_summary)
                run_call(key, prompt, max_tokens, dict(base, mode=mode, brief_title=brief_title, brief_summary=brief_summary))
            elif mode in ('retrieve_record', 'retrieve_outside'):
                if key in done:
                    continue
                df = corpus_for(campus)
                col_q = col.copy()
                col_q['query'] = f'{title} {summary}'
                hits = retrieve(df, col_q, outside=(mode == 'retrieve_outside'))
                passages = '\n\n'.join(f'[{i + 1}] {h["text"]}' for i, h in enumerate(hits)) or '(none found)'
                prompt = RETRIEVE_PROMPT.format(who=who, words=words, title=brief_title, summary=brief_summary,
                                                passages=passages)
                run_call(key, prompt, max_tokens, dict(base, mode=mode, brief_title=brief_title, brief_summary=brief_summary,
                                                       retrieved=[{k: h[k] for k in ('article_id', 'bm25')} for h in hits]))
            elif mode == 'polish':
                run_call(key, POLISH_PROMPT.format(who=who, body=body), max_tokens, dict(base, mode=mode))
            elif mode == 'draft':
                if col.draw_rank >= SUBSETS['draft']:
                    continue
                notes = run_call(f'{aid}|draft_notes', NOTES_PROMPT.format(who=who, body=body), 500,
                                 dict(base, mode='draft_notes'))
                run_call(key, FROM_NOTES_PROMPT.format(who=who, words=words, title=title, notes=notes), max_tokens,
                         dict(base, mode=mode))
            elif mode == 'generate_named':
                if col.draw_rank >= SUBSETS['generate_named']:
                    continue
                named = run_call(f'{aid}|summary_named', SUMMARY_PROMPT.format(names='', title=title, body=body), 120,
                                 dict(base, mode='summary_named'))
                prompt = GENERATE_PROMPT.format(who=who, words=words, title=title, summary=named)
                run_call(key, prompt, max_tokens, dict(base, mode=mode))
    print(f'finished: {calls[0]} new calls, {secs[0] / 3600:.2f} hours of generation', flush=True)


_SM = None


PLACEHOLDER = {'PERSON': 'a person', 'ORG': 'an organization', 'FAC': 'a building', 'GPE': 'a place',
               'LOC': 'a place', 'EVENT': 'an event'}


def _sm():
    global _SM
    if _SM is None:
        import spacy
        _SM = spacy.load('en_core_web_sm')
    return _SM


def body_names(body):
    """Names spaCy's small model finds in the column body, longest first, with their labels.

    Headlines are in Title Case, where the small model tags whole headlines as organizations, so
    headlines are masked only with names found in the body (sentence case), never tagged directly."""
    names = {}
    lower_words = set(re.findall(r'\b[a-z][a-z\-]+\b', body))
    for e in _sm()(body).ents:
        t = e.text.strip()
        if e.label_ not in PLACEHOLDER or len(t) < 3:
            continue
        if ' ' not in t and t.lower() in lower_words:   # a common word the model tagged ("Box")
            continue
        names.setdefault(t, e.label_)
    return sorted(names.items(), key=lambda kv: -len(kv[0]))


def mask_names(text, known, tag_text=True):
    """Replace names in a brief with generic placeholders: names known from the body, and (for
    sentence-case text such as the summary) names spaCy finds in the text itself."""
    found = list(known)
    if tag_text:
        found += [(e.text.strip(), e.label_) for e in _sm()(text).ents if e.label_ in PLACEHOLDER]
    for name, label in sorted(set(found), key=lambda kv: -len(kv[0])):
        text = re.sub(r'(?<!\w)' + re.escape(name) + r"(['’]s)?(?!\w)",
                      lambda m: PLACEHOLDER[label] + ("'s" if m.group(1) else ''), text, flags=re.I)
    return text


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('sample')
    r = sub.add_parser('run')
    r.add_argument('--model', choices=list(MODELS), default='4b')
    r.add_argument('--subset', choices=list(SUBSETS))
    r.add_argument('--campus', nargs='*')
    r.add_argument('--modes', nargs='*')
    r.add_argument('--limit', type=int)
    a = ap.parse_args()
    {'sample': cmd_sample, 'run': cmd_run}[a.cmd](a)
