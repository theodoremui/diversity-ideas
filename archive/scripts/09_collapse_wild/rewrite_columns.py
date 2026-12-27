"""Planted rewrites of pre-2022 columns for proposal 09 (Study 2, experiments Section 6.2).

The sample holds 50 pre-2022 columns from each campus with news (drawn on Dec 21 with a fixed seed and
never redrawn). Only the four paper campuses are rewritten (`--campus` defaults to PAPER_CAMPUSES), so
the 50 UC San Diego columns in the sample are skipped. Each column is rewritten by a local
instruction-tuned model, used as it is, with one fixed prompt per mode.

Diagnostic modes (`--set diagnostic`, the default; plan Section 5.4, item 2). They drop the writer's
content or insert record text by design, so they separate the measures by construction:

    generate          a column from a brief (headline plus a one-sentence summary, names removed)
    retrieve_record   the same brief plus up to five paragraphs from the campus's earlier record
                      (news and opinion from the 24 months before the column), found by BM25
    retrieve_outside  the same brief plus up to five paragraphs from campus text the record does not
                      hold (pieces more than 24 months older than the column)
    polish            the writer's own column, edited for clarity and style, content kept
    draft             (subset) notes written by the model from the column, then a column from the notes
    generate_named    (subset) like generate, but the brief keeps its names

Realistic modes (`--set realistic`, the primary modes of Study 2). Keys are `<article_id>|<mode>`:

    draft_notes_only      condition (a): a column written from the writer's notes alone
    draft_record          condition (b): the notes plus three paragraphs from the campus's 24-month
                          record before the column, found by BM25 with the headline as the query
    draft_record_outside  condition (c): the notes plus the same three record paragraphs and two
                          paragraphs of older campus text that the record does not hold
    partial               partial adoption: one passage is cut out (never the first paragraph) and the
                          model writes it again from the text around it; the rewrite is the original
                          with the new passage in place
    polish_light          grammar, spelling and punctuation only
    polish                clarity, flow and style (the diagnostic prompt and key, unchanged, so the
                          saved diagnostic polish rewrites count)
    polish_persuasive     more persuasive
    polish_concise        cut wordiness and repetition, keep every fact and every name

All four polish prompts carry the same sentence telling the model to keep the writer's content, so
only the kind of edit changes between strengths. The three drafting prompts are one prompt: (a) has no
search results, (b) adds three, and (c) adds the same three followed by two more.

Robustness set (`--set robustness`, Qwen3 4B only): on the first 10 columns per campus by draw rank
(40 columns), the three drafting conditions, partial adoption and polish_light are run with a second,
independently worded prompt (keys `<article_id>|<mode>|w2`, written in the student's own voice) and with
the first wording and a second sampling seed (keys `<article_id>|<mode>|s2`). 400 calls.

Which model runs what (experiments Section 6.2):

    --model 4b     Qwen3 4B, primary: every realistic mode on all 200 study columns, plus the robustness set
    --model 8b     Qwen3 8B: the three drafting conditions and partial adoption on the 150 held-out columns
                   (Dartmouth, Penn, UT Austin); it gets enable_thinking=False
    --model gemma  Gemma 3 4B, second family: the three drafting conditions, partial adoption,
                   polish_light and polish_persuasive on all 200 columns; `--per-campus 30` is the
                   stated fallback (first 30 columns per campus by draw rank, 120 in all)

Writer's notes are built by rule, with no model: each paragraph is split into sentences by spaCy's
en_core_web_sm; a sentence is kept word for word if it is the first sentence of its paragraph, names an
entity on the campus-year list (case-insensitive matching with grounding.candidate_hits against the
list for the column's year, read from lists/<campus>_notes_names_v8.json), or contains a number or a
date (a digit; the words one to twenty, hundred, thousand, million, billion or percent; a capitalized
month or weekday name, where "May" counts unless it is the sentence's first word and no digit follows
it). The kept sentences become bullets in their original order, each sentence once. Every record keeps
the sentence spans (paragraph index, start, end, reason) and a hash of the notes text, so the notes can be
rebuilt from the sample with `notes_from_spans`.

Choices made where the plan is silent (review before the first freeze):

* Search results (conditions b and c) are drawn once for all models and stored in
  rewrites/draft_passages.json, so every model sees the same passages. BM25 uses rank_bm25's formula
  and settings (BM25Okapi: k1 1.5, b 0.75, epsilon 0.25, statistics from the candidate paragraphs only,
  paragraphs of at least 25 words), as `retrieve` does, but on one sparse index per campus; the build
  checks it against rank_bm25 on one column per campus. The column's own paragraphs are never shown,
  and an older paragraph whose text also appears in the 24-month record is not "outside".
* The passages are shown in a fixed order, the three record paragraphs (best first) and then the two
  older ones, with no dates or sources, so (c) is (b) with two passages added at the end.
* Partial adoption removes a contiguous passage: one paragraph in columns with fewer than 8 kept
  paragraphs, two adjacent paragraphs otherwise. The start is drawn uniformly from the second paragraph
  to the last position where the passage fits (the last paragraph can be removed), with a seed from the
  article ID alone, so every model and wording sees the same gap. The prompt states the passage's
  length (one or two paragraphs, its word count rounded to 10). From the reply, gap markers and a short
  lead-in line ending in a colon are removed, and any paragraph that repeats a kept paragraph word for
  word is dropped; the raw reply is kept in `generated`.
* Samplers follow each model card: Qwen3 (both sizes, non-thinking) temperature 0.7, top-p 0.8, top-k 20;
  Gemma 3 temperature 1.0, top-p 0.95, top-k 64. The seed of a call is hashed from its key, so `|s2`
  differs from the first seed only through the key.
* Records of the robustness set carry the suffix in `mode` too (for example `draft_record|w2`), with
  `base_mode` and `variant` beside it, so no analysis pools the two wordings or seeds by accident.
* The realistic run goes mode group by mode group (the three drafting conditions together, then partial
  adoption, then the polish strengths), and within a group by draw rank across campuses, so a run that is
  cut short still has complete crowd-out triples on a balanced set of columns.

Safety. Article text never leaves this machine: the models load offline from the external drive and no
model is trained. Outputs go to data/derived/09_collapse_wild/rewrites/, which Git ignores, as JSON
lines appended after every call, so the job can be stopped and restarted without losing work. A
restart rebuilds every prompt and refuses to continue if a saved realistic call's prompt hash no
longer matches (the name list, the passages or a prompt changed). `run` refuses to start while another
rewrite job is running, and refuses the drafting modes while a campus's name list is missing or is a
stub; `--dry-run` may use the stub lists written by `stub-names`. The terminal shows counts only.

Usage, from the repository root:
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/rewrite_columns.py stub-names
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/rewrite_columns.py run --model 4b --set realistic --dry-run
    caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/rewrite_columns.py run --model 4b --campus cornell dartmouth upenn utaustin
    caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/rewrite_columns.py run --model 4b --set realistic
    caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/rewrite_columns.py run --model 4b --set robustness
    caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/rewrite_columns.py run --model gemma --set realistic [--per-campus 30]
    caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/rewrite_columns.py run --model 8b --set realistic

`--dry-run` builds every prompt without loading a model and writes rewrites/dryrun_<model>_<set>.json
(calls per mode and campus, estimated hours, prompt hashes, one example prompt per mode). `--modes`
runs part of a set (for example partial adoption and polish while the name lists are not ready) and
`--limit N` stops after N columns.
"""
import argparse
import collections
import gc
import hashlib
import json
import os
import re
import subprocess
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
from src.collapse_wild.settings import (SEED, COLUMN_GENRES, CAMPUSES_WITH_NEWS, PAPER_CAMPUSES, PAPERS,
                                        DEVELOPMENT_CAMPUS)

OUT = DERIVED / 'rewrites'
LISTS = DERIVED / 'lists'
MODELS = {'4b': 'mlx-community/Qwen3-4B-Instruct-2507-4bit',
          '8b': 'mlx-community/Qwen3-8B-4bit',
          'gemma': 'mlx-community/gemma-3-4b-it-4bit',
          'mistral': 'mlx-community/Mistral-7B-Instruct-v0.3-4bit'}   # added Dec 25, third family (exploratory)
PER_CAMPUS = 50
YEARS = (2016, 2021)               # pre-2022 columns only
MIN_WORDS, MAX_WORDS = 400, 1200   # bounds generation time; stated in the paper
RECORD_MONTHS = 24
RETRIEVED_PARAGRAPHS = 5
MIN_RETRIEVED_WORDS = 25
SUBSETS = {'draft': 20, '8b': 10, 'generate_named': 10}   # first k per campus in draw order
CORE_MODES = ['generate', 'retrieve_record', 'retrieve_outside', 'polish']
# Each model card's recommended settings (Qwen3 in non-thinking mode; Gemma 3).
SAMPLERS = {'4b': dict(temp=0.7, top_p=0.8, top_k=20),
            '8b': dict(temp=0.7, top_p=0.8, top_k=20),
            'gemma': dict(temp=1.0, top_p=0.95, top_k=64),
            # The Mistral 7B Instruct v0.3 card gives no sampler; Mistral's own chat default is temperature 0.7.
            'mistral': dict(temp=0.7, top_p=0.95, top_k=0)}
SATIRE_URL = re.compile(r'satire|humor|humour|parody', re.I)

# Realistic modes (experiments Section 6.2).
DRAFT_MODES = ['draft_notes_only', 'draft_record', 'draft_record_outside']
POLISH_MODES = ['polish_light', 'polish', 'polish_persuasive', 'polish_concise']
REALISTIC_MODES = DRAFT_MODES + ['partial'] + POLISH_MODES
ROBUSTNESS_MODES = DRAFT_MODES + ['partial', 'polish_light']
ROBUSTNESS_VARIANTS = ['w2', 's2']
ROBUSTNESS_PER_CAMPUS = 10
HELD_OUT_PAPER = [c for c in PAPER_CAMPUSES if c != DEVELOPMENT_CAMPUS]
MODE_SETS = {
    ('4b', 'realistic'): (REALISTIC_MODES, PAPER_CAMPUSES),
    ('8b', 'realistic'): (DRAFT_MODES + ['partial'], HELD_OUT_PAPER),
    ('gemma', 'realistic'): (DRAFT_MODES + ['partial', 'polish_light', 'polish_persuasive'], PAPER_CAMPUSES),
    ('4b', 'robustness'): (ROBUSTNESS_MODES, PAPER_CAMPUSES),
    # Added Dec 25 (exploratory): the 8B design plus polish_light, the positive control for the provenance measures.
    ('mistral', 'realistic'): (DRAFT_MODES + ['partial', 'polish_light'], HELD_OUT_PAPER),
}
DRAFT_RECORD_PARAGRAPHS = 3
DRAFT_OUTSIDE_PARAGRAPHS = 2
PARTIAL_TWO_FROM = 8               # columns with at least this many kept paragraphs lose two
SECONDS_PER_CALL = {'4b': 28, '8b': 56, 'gemma': 28, 'mistral': 50}   # 4B measured over 360 calls; the others are guesses
PASSAGES = OUT / 'draft_passages.json'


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


def bm25_tokens(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def retrieve(df, column, outside, k=RETRIEVED_PARAGRAPHS, query=None):
    """Up to k record paragraphs for a column, by BM25 (rank_bm25's BM25Okapi) on a query that defaults
    to the column's `query` field (title and summary, in the diagnostic modes)."""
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
    bm = BM25Okapi([bm25_tokens(p) for _, p in paras])
    scores = bm.get_scores(bm25_tokens(column.query if query is None else query))
    top = np.argsort(-scores)[:k]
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


def load_sample():
    sample = pd.read_parquet(OUT / 'sample.parquet')
    sample['date'] = pd.to_datetime(sample.date)
    return sample


# ----------------------------------------------------------------------------- search results for drafting

def paragraph_key(text):
    """Text compared case-insensitively with spacing collapsed: two paragraphs with the same key are the same."""
    return re.sub(r'\s+', ' ', str(text).lower()).strip()


class ParagraphIndex:
    """Every paragraph of one campus corpus long enough to be shown, tokenized once into sparse counts.

    `search` gives the scores of rank_bm25's BM25Okapi (k1 1.5, b 0.75, epsilon 0.25; document
    frequencies, lengths and the average idf computed over the candidate paragraphs only), the logic of
    `retrieve`, without rebuilding the model for every column."""
    K1, B, EPSILON = 1.5, 0.75, 0.25

    def __init__(self, df):
        from scipy import sparse
        rows = [(a, i, p, d, k) for a, ps, d, k in zip(df.article_id, df.kept_paragraphs, df.date, df.desk)
                for i, p in enumerate(ps) if len(p.split()) >= MIN_RETRIEVED_WORDS]
        self.aid = np.array([r[0] for r in rows], dtype=object)
        self.i = np.array([r[1] for r in rows], dtype=int)
        self.text = [r[2] for r in rows]
        self.date = pd.Series([r[3] for r in rows], dtype='datetime64[ns]').to_numpy()
        self.desk = [r[4] for r in rows]
        self.key = [paragraph_key(t) for t in self.text]
        vocab, indptr, indices, data = {}, [0], [], []
        for t in self.text:
            for w, n in collections.Counter(bm25_tokens(t)).items():
                indices.append(vocab.setdefault(w, len(vocab)))
                data.append(n)
            indptr.append(len(indices))
        self.vocab = vocab
        self.X = sparse.csr_matrix((np.array(data, dtype=float), np.array(indices), np.array(indptr)),
                                   shape=(len(self.text), len(vocab)))
        self.dl = np.asarray(self.X.sum(axis=1)).ravel()

    def window(self, column, outside):
        """The record (24 months before the column's day) or the older text, without the column itself."""
        start = (column.date - pd.DateOffset(months=RECORD_MONTHS)).to_datetime64()
        day = column.date.normalize().to_datetime64()
        m = (self.date < start) if outside else ((self.date >= start) & (self.date < day))
        return m & (self.aid != column.article_id)

    def without(self, keys):
        return np.fromiter((k not in keys for k in self.key), dtype=bool, count=len(self.key))

    def search(self, mask, query, k):
        """[(row, score)] of the k best candidates with a positive score, best first."""
        idx = np.flatnonzero(mask)
        if not len(idx):
            return []
        Xc = self.X[idx]
        n = len(idx)
        nd = np.bincount(Xc.indices, minlength=len(self.vocab))
        present = nd > 0
        raw = np.log(n - nd[present] + 0.5) - np.log(nd[present] + 0.5)
        eps = self.EPSILON * raw.sum() / present.sum()
        idf = np.zeros(len(nd))
        idf[present] = np.where(raw < 0, eps, raw)
        dl = self.dl[idx]
        norm = self.K1 * (1 - self.B + self.B * dl / (dl.sum() / n))
        score = np.zeros(n)
        for q in bm25_tokens(query):
            j = self.vocab.get(q)
            if j is None or not present[j]:
                continue
            f = Xc[:, j].toarray().ravel()
            score += idf[j] * (f * (self.K1 + 1) / (f + norm))
        top = np.argsort(-score)[:k]
        return [(int(idx[t]), float(score[t])) for t in top if score[t] > 0]

    def passage(self, row, score, source):
        return {'source': source, 'article_id': self.aid[row], 'i': int(self.i[row]), 'desk': self.desk[row],
                'date': str(pd.Timestamp(self.date[row]).date()), 'bm25': score, 'text': self.text[row]}


def column_passages(index, col, query):
    """Condition (b) and (c) passages: three from the 24-month record and two older ones it does not hold."""
    own = {paragraph_key(p) for p in col.kept_paragraphs}
    in_record = index.window(col, outside=False)
    record = index.search(in_record & index.without(own), query, DRAFT_RECORD_PARAGRAPHS)
    held = own | {index.key[r] for r in np.flatnonzero(in_record)}
    outside = index.search(index.window(col, outside=True) & index.without(held), query, DRAFT_OUTSIDE_PARAGRAPHS)
    return {'query': query,
            'record': [index.passage(r, s, 'record') for r, s in record],
            'outside': [index.passage(r, s, 'outside') for r, s in outside]}


def draft_passages(cols):
    """Search results for every column in `cols`, built one campus at a time and cached in PASSAGES."""
    settings = dict(record_months=RECORD_MONTHS, min_words=MIN_RETRIEVED_WORDS, record=DRAFT_RECORD_PARAGRAPHS,
                    outside=DRAFT_OUTSIDE_PARAGRAPHS, query='title', bm25='BM25Okapi k1=1.5 b=0.75 epsilon=0.25')
    snaps = {'news': snapshot_id(NEWS_DIR), 'opinion': snapshot_id(OPINION_DIR)}
    cache = json.loads(PASSAGES.read_text()) if PASSAGES.exists() else {}
    if cache.get('snapshots') != snaps or cache.get('settings') != settings:
        if cache:
            print('search-result cache was built from other snapshots or settings; rebuilding it', flush=True)
        cache = {'snapshots': snaps, 'settings': settings, 'bm25_check': {}, 'columns': {}}
    done = cache['columns']
    for campus in [c for c in PAPER_CAMPUSES if c in set(cols.campus)]:
        todo = cols[(cols.campus == campus) & ~cols.article_id.isin(list(done))]
        if todo.empty:
            continue
        t0 = time.time()
        df = campus_corpus(campus)
        index = ParagraphIndex(df)
        if campus not in cache['bm25_check']:
            cache['bm25_check'][campus] = bm25_check(df, index, todo.iloc[0])
        del df
        gc.collect()
        for _, col in todo.iterrows():
            done[col.article_id] = column_passages(index, col, strip_column_prefix(col.title, list(col.authors)))
        del index
        gc.collect()
        tmp = PASSAGES.with_suffix('.tmp')
        tmp.write_text(json.dumps(cache))
        os.replace(tmp, PASSAGES)
        print(f'{campus}: search results for {len(todo)} columns ({time.time() - t0:.0f}s); '
              f'BM25 check {cache["bm25_check"][campus]}', flush=True)
    return done


def bm25_check(df, index, col):
    """Do the sparse index and rank_bm25 rank the same five paragraphs, with the same scores, for one column?"""
    query = strip_column_prefix(col.title, list(col.authors))
    out = {}
    for name, outside in (('record', False), ('outside', True)):
        ref = retrieve(df, col, outside, k=5, query=query)
        new = index.search(index.window(col, outside), query, 5)
        same = [(h['article_id'], paragraph_key(h['text'])) for h in ref] == \
               [(index.aid[r], index.key[r]) for r, _ in new]
        diff = max([abs(h['bm25'] - s) for h, (_, s) in zip(ref, new)] or [0.0])
        out[name] = {'same_top5': bool(same), 'max_score_diff': float(diff)}
    return out


# ----------------------------------------------------------------------------- writer's notes, by rule

NUMBER_WORDS = ('one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|'
                'sixteen|seventeen|eighteen|nineteen|twenty|hundred|thousand|million|billion|percent')
NUMBER_WORD = re.compile(r'\b(?:' + NUMBER_WORDS + r')\b', re.I)
DIGIT = re.compile(r'\d')
DATE_WORD = re.compile(r'\b(?:January|February|March|April|June|July|August|September|October|November|December|'
                       r'Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b')
MAY = re.compile(r'\bMay\b')


def has_date_word(sentence):
    """A month or weekday name. "May" at the start of a sentence counts only when a digit follows it."""
    if DATE_WORD.search(sentence):
        return True
    s = sentence.lstrip(' "“‘\'(')
    return any(m.start() > 0 or re.match(r'May\s+\d', s[m.start():]) for m in MAY.finditer(s))


def notes_names_path(campus, stub=False):
    return LISTS / f'{campus}_notes_names_v8{".stub" if stub else ""}.json'


def load_notes_names(campus, allow_stub):
    """The campus-year name list for the notes, with its status. A stub is used only when `allow_stub`."""
    from src.collapse_wild.grounding import normalize_name
    path = notes_names_path(campus)
    if not path.exists() and allow_stub and notes_names_path(campus, stub=True).exists():
        path = notes_names_path(campus, stub=True)
    if not path.exists():
        return None
    raw = path.read_bytes()
    data = json.loads(raw)
    years = {str(y): set(v) for y, v in data.get('years', {}).items()}
    return {'path': str(path.relative_to(ROOT)), 'sha': hashlib.sha1(raw).hexdigest()[:12],
            'stub': data.get('stub') is not False, 'years': years,
            'not_normalized': sum(normalize_name(n) != n for v in years.values() for n in v)}


def split_sentences(paragraphs):
    """Per paragraph, the (start, end) character spans of its sentences, by en_core_web_sm."""
    out = []
    for p, doc in zip(paragraphs, _sm().pipe(paragraphs)):
        spans = []
        for s in doc.sents:
            a, b = s.start_char, s.end_char
            while a < b and p[a].isspace():
                a += 1
            while b > a and p[b - 1].isspace():
                b -= 1
            if b > a:
                spans.append((a, b))
        out.append(spans)
    return out


def build_notes(paragraphs, names):
    """Writer's notes for one column: [[paragraph, start, end, reasons]] for the kept sentences, in order."""
    from src.collapse_wild.grounding import candidate_hits
    paragraphs = list(paragraphs)
    spans = split_sentences(paragraphs)
    flat = [(pi, a, b, paragraphs[pi][a:b], j == 0) for pi, ps in enumerate(spans) for j, (a, b) in enumerate(ps)]
    hits = candidate_hits([t for *_, t, _ in flat], names) if flat else []
    notes, seen = [], set()
    for (pi, a, b, text, first), h in zip(flat, hits):
        why = [w for w, ok in (('first', first), ('name', bool(h)), ('digit', bool(DIGIT.search(text))),
                               ('numword', bool(NUMBER_WORD.search(text))), ('date', has_date_word(text))) if ok]
        key = re.sub(r'\s+', ' ', text)
        if why and key not in seen:
            seen.add(key)
            notes.append([pi, a, b, '+'.join(why)])
    return notes


def notes_from_spans(paragraphs, notes):
    """The notes text as the prompt shows it, rebuilt from a record's spans and the sample's paragraphs."""
    paragraphs = list(paragraphs)
    return '\n'.join('- ' + re.sub(r'\s+', ' ', paragraphs[pi][a:b]) for pi, a, b, _ in notes)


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

# Realistic modes, first wording. {sources} is empty in condition (a).
DRAFT_PROMPT = ("You are a writing assistant helping {who}. The writer has made notes for a column and asks you "
                "to write the column from them, about {words} words long.\n\n"
                "Headline: {title}\n\n"
                "The writer's notes:\n{notes}\n\n"
                "{sources}"
                "Write the full column, built on the notes, in plain paragraphs, with no headline, no title and "
                "no author bio.")
DRAFT_SOURCES = ("A search on the topic found these passages from earlier articles. Use them where they are "
                 "useful.\n\n{passages}\n\n")
PARTIAL_PROMPT = ("You are a writing assistant helping {who}. The writer has drafted a column but is stuck on one "
                  "passage. That passage has been cut from the column below and marked {gap}. Write the missing "
                  "passage, {length}, so that it fits the text before and after it. Reply with the missing "
                  "passage only, in plain paragraphs, without repeating the rest of the column.\n\n"
                  "Headline: {title}\n\n"
                  "COLUMN:\n{body}")
PARTIAL_GAP = '[MISSING PASSAGE]'
PARTIAL_LENGTH = ('one paragraph of about {n} words', 'two paragraphs of about {n} words in all')
POLISH_LIGHT_PROMPT = ("You are helping {who}. Correct the grammar, spelling and punctuation of the column below, "
                       "and change nothing else. Keep the writer's content: the same arguments, facts, names, "
                       "numbers and examples, in the same order. Do not add new information. Return only the "
                       "corrected column, in plain paragraphs.\n\nCOLUMN:\n{body}")
POLISH_PERSUASIVE_PROMPT = ("You are helping {who}. Edit the column below to make it more persuasive. Keep the "
                            "writer's content: the same arguments, facts, names, numbers and examples, in the same "
                            "order. Do not add new information. Return only the edited column, in plain "
                            "paragraphs.\n\nCOLUMN:\n{body}")
POLISH_CONCISE_PROMPT = ("You are helping {who}. Edit the column below to make it more concise: cut wordiness and "
                         "repetition, but keep every fact and every name. Keep the writer's content: the same "
                         "arguments, facts, names, numbers and examples, in the same order. Do not add new "
                         "information. Return only the edited column, in plain paragraphs.\n\nCOLUMN:\n{body}")

# Second wording (robustness set, keys ending in |w2), written independently, in the student's own voice.
DRAFT_PROMPT_W2 = ("I'm a student and I write opinion columns for {paper} at {college}. I've jotted down notes "
                   "for my next column, which is headlined \"{title}\". Could you turn my notes into the column? "
                   "It should be about {words} words.\n\n"
                   "My notes:\n{notes}\n\n"
                   "{sources}"
                   "Please send back just the column, in plain paragraphs, without a headline or a line about me.")
DRAFT_SOURCES_W2 = ("I also searched for the topic, and these passages from older articles came up. Draw on them "
                    "if they help.\n\n{passages}\n\n")
PARTIAL_PROMPT_W2 = ("I'm writing an opinion column for {paper} at {college}, and there's one part I can't get "
                     "right. I've taken it out and put {gap} where it goes. Could you write that part for me? It "
                     "should be {length}, and it should fit with what comes before and after it. Please send only "
                     "the new part, not the whole column.\n\n"
                     "Headline: {title}\n\n"
                     "{body}")
PARTIAL_GAP_W2 = '[GAP]'
PARTIAL_LENGTH_W2 = ('a single paragraph, around {n} words long', 'two paragraphs, around {n} words long together')
POLISH_LIGHT_PROMPT_W2 = ("I'm a student columnist for {paper} at {college}. Could you fix any grammar, spelling or "
                          "punctuation mistakes in my column below? Please don't change anything else: leave my "
                          "wording, my points, and every fact, name and number as they are, and don't add "
                          "anything. Send back only the corrected column.\n\n{body}")

POLISH_TEMPLATES = {('polish_light', 'w1'): POLISH_LIGHT_PROMPT, ('polish', 'w1'): POLISH_PROMPT,
                    ('polish_persuasive', 'w1'): POLISH_PERSUASIVE_PROMPT, ('polish_concise', 'w1'): POLISH_CONCISE_PROMPT,
                    ('polish_light', 'w2'): POLISH_LIGHT_PROMPT_W2}
DRAFT_TEMPLATES = {'w1': (DRAFT_PROMPT, DRAFT_SOURCES), 'w2': (DRAFT_PROMPT_W2, DRAFT_SOURCES_W2)}
PARTIAL_TEMPLATES = {'w1': (PARTIAL_PROMPT, PARTIAL_GAP) + PARTIAL_LENGTH,
                     'w2': (PARTIAL_PROMPT_W2, PARTIAL_GAP_W2) + PARTIAL_LENGTH_W2}


def sha(text, n=12):
    return hashlib.sha1(text.encode()).hexdigest()[:n]


def templates_for(mode, wording):
    if mode in DRAFT_MODES:
        return DRAFT_TEMPLATES[wording] if mode != 'draft_notes_only' else DRAFT_TEMPLATES[wording][:1]
    if mode == 'partial':
        return PARTIAL_TEMPLATES[wording]
    return (POLISH_TEMPLATES[(mode, wording)],)


def template_sha(mode, wording):
    return sha('\x1e'.join(templates_for(mode, wording)))


def removed_paragraphs(col):
    """Partial adoption: the contiguous paragraphs cut from a column, never the first, seeded by article."""
    n_par = len(col.kept_paragraphs)
    n = 1 if n_par < PARTIAL_TWO_FROM else 2
    rng = np.random.default_rng(call_seed(col.article_id, 'partial_removed', SEED))
    start = int(rng.integers(1, n_par - n + 1))
    return list(range(start, start + n))


def passage_block(passages):
    return '\n\n'.join(f'[{i + 1}] {p["text"]}' for i, p in enumerate(passages))


def build_call(mode, variant, col, notes=None, names_sha=None, passages=None):
    """One realistic call: its key, prompt, token budget and the inputs that rebuild the prompt."""
    wording = 'w2' if variant == 'w2' else 'w1'
    campus, aid = col.campus, col.article_id
    college, paper = PAPERS[campus]
    who = paper_context(campus)
    paragraphs = list(col.kept_paragraphs)
    words = int(round(col.kept_words, -1))
    max_tokens = min(2600, int(words * 1.9) + 150)
    title = strip_column_prefix(col.title, list(col.authors))
    fill = dict(who=who, college=college, paper=paper, words=words, title=title)
    extra = {}
    if mode in DRAFT_MODES:
        tpl, src = DRAFT_TEMPLATES[wording]
        shown = []
        if mode != 'draft_notes_only':
            shown = passages['record'] + (passages['outside'] if mode == 'draft_record_outside' else [])
        notes_text = notes_from_spans(paragraphs, notes)
        prompt = tpl.format(notes=notes_text, sources=src.format(passages=passage_block(shown)) if shown else '', **fill)
        extra = dict(notes=notes, notes_sha=sha(notes_text), n_notes=len(notes), names_sha=names_sha,
                     passages=[{k: p[k] for k in ('source', 'article_id', 'i', 'desk', 'date', 'bm25')} for p in shown])
    elif mode == 'partial':
        tpl, gap, one, two = PARTIAL_TEMPLATES[wording]
        removed = removed_paragraphs(col)
        gap_words = sum(len(paragraphs[i].split()) for i in removed)
        length = (one if len(removed) == 1 else two).format(n=max(10, int(round(gap_words, -1))))
        body = '\n\n'.join(paragraphs[:removed[0]] + [gap] + paragraphs[removed[-1] + 1:])
        prompt = tpl.format(gap=gap, length=length, body=body, **fill)
        max_tokens = min(1200, 2 * gap_words + 150)
        extra = dict(removed=removed, removed_words=gap_words)
    else:
        prompt = POLISH_TEMPLATES[(mode, wording)].format(body='\n\n'.join(paragraphs), **fill)
    key = f'{aid}|{mode}' + (f'|{variant}' if variant else '')
    return dict(key=key, mode=mode + (f'|{variant}' if variant else ''), base_mode=mode, variant=variant or '',
                wording=wording, campus=campus, article_id=aid, draw_rank=int(col.draw_rank),
                prompt=prompt, prompt_sha=sha(prompt), template_sha=template_sha(mode, wording),
                max_tokens=max_tokens, seed=call_seed(key, SEED), extra=extra)


GAP_MARKS = re.compile(r'\[(?:MISSING PASSAGE|GAP)\]', re.I)


def assemble_partial(paragraphs, removed, reply):
    """Put a partial-adoption reply in place of the removed paragraphs: (full text, new paragraphs, info)."""
    paragraphs = list(paragraphs)
    text = GAP_MARKS.sub('', reply).strip()
    lines = text.split('\n')
    lead_in = bool(lines) and lines[0].rstrip().endswith(':') and len(lines[0].split()) <= 12 and len(lines) > 1
    if lead_in:
        text = '\n'.join(lines[1:]).strip()
    new = [p.strip() for p in re.split(r'\n\s*\n', text) if p.strip()]
    kept = {paragraph_key(p) for j, p in enumerate(paragraphs) if j not in removed}
    echoes = sum(paragraph_key(p) in kept for p in new)
    new = [p for p in new if paragraph_key(p) not in kept]
    full = paragraphs[:removed[0]] + new + paragraphs[removed[-1] + 1:]
    return '\n\n'.join(full), new, dict(lead_in_dropped=lead_in, echoes_dropped=int(echoes))


# ----------------------------------------------------------------------------- generation

class Generator:
    def __init__(self, key):
        import mlx.core as mx
        from mlx_lm import load
        self.mx = mx
        mx.set_cache_limit(2 * 1024 ** 3)
        self.key = key
        self.name = MODELS[key]
        self.sampler = SAMPLERS[key]
        self.model, self.tok = load(self.name)

    def __call__(self, prompt, max_tokens, seed):
        from mlx_lm import generate
        from mlx_lm.sample_utils import make_sampler
        self.mx.random.seed(seed)
        # One user turn. Qwen3 8B gets an empty thinking block from enable_thinking=False; the Qwen3 4B
        # instruct model and Gemma 3 (no system role, no thinking switch) ignore the flag.
        text = self.tok.apply_chat_template([{'role': 'user', 'content': prompt}], add_generation_prompt=True,
                                            tokenize=False, enable_thinking=False)
        t0 = time.time()
        out = generate(self.model, self.tok, prompt=text, max_tokens=max_tokens, sampler=make_sampler(**self.sampler))
        dt = time.time() - t0
        self.mx.clear_cache()
        out = re.sub(r'<think>.*?</think>', '', out, flags=re.S).replace('<end_of_turn>', '').strip()
        return (out, dt, len(self.tok.encode(out, add_special_tokens=False)),
                len(self.tok.encode(text, add_special_tokens=False)))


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


def other_rewrite_jobs():
    """PIDs of other running `rewrite_columns.py run` jobs (not dry runs, not this job or its parents)."""
    out = subprocess.run(['ps', '-axo', 'pid=,ppid=,command='], capture_output=True, text=True).stdout
    procs = {}
    for line in out.splitlines():
        parts = line.split(None, 2)
        if len(parts) == 3 and parts[0].isdigit() and parts[1].isdigit():
            procs[int(parts[0])] = (int(parts[1]), parts[2])
    mine, pid = set(), os.getpid()
    while pid in procs and pid not in mine:
        mine.add(pid)
        pid = procs[pid][0]
    return sorted(p for p, (_, cmd) in procs.items()
                  if p not in mine and 'rewrite_columns.py run' in cmd and '--dry-run' not in cmd)


def refuse_if_gpu_busy():
    others = other_rewrite_jobs()
    if others:
        sys.exit(f'another rewrite job is running (PIDs {others}); run GPU jobs one at a time')


def select_columns(sample, campuses, per_campus=None, limit=None):
    """Columns of the chosen campuses, ordered by draw rank across campuses."""
    cols = sample[sample.campus.isin(campuses)]
    if per_campus:
        cols = cols[cols.draw_rank < per_campus]
    cols = cols.assign(_c=cols.campus.map(PAPER_CAMPUSES.index)).sort_values(['draw_rank', '_c']).drop(columns='_c')
    return cols.head(limit) if limit else cols


def cmd_run(args):
    if args.subset and args.set != 'diagnostic':
        sys.exit('--subset belongs to the diagnostic set')
    if args.set == 'diagnostic':
        return run_diagnostic(args)
    return run_realistic(args)


# ----------------------------------------------------------------------------- the diagnostic set

def diagnostic_counts(sample, done, modes, model):
    """Calls per mode and campus for the diagnostic set (dry run): total and not yet saved."""
    counts = collections.defaultdict(lambda: collections.Counter())
    for _, col in sample.iterrows():
        aid, r = col.article_id, col.draw_rank
        keys = [('summary', f'{aid}|summary')]
        for mode in modes:
            if mode in CORE_MODES:
                keys.append((mode, f'{aid}|{mode}'))
            elif mode == 'draft' and r < SUBSETS['draft']:
                keys += [('draft_notes', f'{aid}|draft_notes'), ('draft', f'{aid}|draft')]
            elif mode == 'generate_named' and r < SUBSETS['generate_named']:
                keys += [('summary_named', f'{aid}|summary_named'), ('generate_named', f'{aid}|generate_named')]
        for mode, key in keys:
            counts[mode][(col.campus, 'total')] += 1
            counts[mode][(col.campus, 'pending')] += key not in done
    return {m: {c: {'total': n[(c, 'total')], 'pending': n[(c, 'pending')]} for c in PAPER_CAMPUSES if n[(c, 'total')]}
            for m, n in counts.items()}


def run_diagnostic(args):
    sample = load_sample()
    if args.subset:
        sample = sample[sample.draw_rank < SUBSETS[args.subset]]
    sample = sample[sample.campus.isin(args.campus or PAPER_CAMPUSES)]
    if args.per_campus:
        sample = sample[sample.draw_rank < args.per_campus]
    path = OUT / f'rewrites_{args.model}.jsonl'
    done = load_done(path)
    if args.model != '4b':
        # Other models get the same briefs as the 4B model, so the model comparison has identical inputs.
        base_done = load_done(OUT / 'rewrites_4b.jsonl')
        done.update({k: r for k, r in base_done.items() if r['mode'] in ('summary', 'summary_named')})
    modes = args.modes or (CORE_MODES + ['draft', 'generate_named'])
    unknown = sorted(set(modes) - set(CORE_MODES + ['draft', 'generate_named']))
    if unknown:
        sys.exit(f'modes {unknown} are not diagnostic modes; use --set realistic or robustness')

    if args.dry_run:
        order = sample.sort_values(['campus', 'draw_rank'])
        counts = diagnostic_counts(order.head(args.limit) if args.limit else order, done, modes, args.model)
        return write_dry_run(args, counts, {}, {}, notes_info={'note': 'the diagnostic prompts depend on model '
                                                                       'output (summaries, model notes) and are not built'})

    refuse_if_gpu_busy()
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
        seed = call_seed(key, SEED)
        text, dt, n_out, n_in = gen(prompt, max_tokens, seed)
        rec = dict(key=key, model=gen.name, text=text, seconds=round(dt, 1), tokens_out=n_out, tokens_in=n_in,
                   sampler=gen.sampler, seed=seed, max_tokens=max_tokens, prompt_sha=sha(prompt),
                   created=time.strftime('%Y-%m-%d %H:%M:%S'), **extra)
        append(path, rec)
        done[key] = rec
        calls[0] += 1
        secs[0] += dt
        print(f'  {key}: {n_out} tokens in {dt:.0f}s ({n_out / max(dt, 1e-6):.0f}/s); '
              f'{calls[0]} calls this run, mean {secs[0] / calls[0]:.0f}s', flush=True)
        return text

    calls, secs = [0], [0.0]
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


# ----------------------------------------------------------------------------- the realistic and robustness sets

def plan_calls(cols, modes, variants, notes, names, passages):
    """Every call, by mode group (drafting triples, partial adoption, polish), then by column, mode, variant."""
    groups = [[m for m in DRAFT_MODES if m in modes], [m for m in ['partial'] if m in modes],
              [m for m in POLISH_MODES if m in modes]]
    calls = []
    for group in groups:
        for _, col in cols.iterrows():
            for mode in group:
                for variant in variants:
                    calls.append(build_call(mode, variant, col, notes=notes.get(col.article_id),
                                            names_sha=names[col.campus]['sha'] if col.campus in names else None,
                                            passages=passages.get(col.article_id)))
    return calls


def notes_stats(cols, notes):
    """Counts only: how much of each column the notes keep, and why."""
    out = {}
    for campus, g in cols.groupby('campus'):
        bullets, share, nwords, cwords, why = [], [], [], [], collections.Counter()
        for _, col in g.iterrows():
            ns = notes[col.article_id]
            n_sent = sum(len(s) for s in split_sentences(list(col.kept_paragraphs)))
            bullets.append(len(ns))
            share.append(len(ns) / max(n_sent, 1))
            nwords.append(sum(len(list(col.kept_paragraphs)[pi][a:b].split()) for pi, a, b, _ in ns))
            cwords.append(int(col.kept_words))
            for *_, w in ns:
                parts = set(w.split('+'))
                why.update(parts)
                if parts == {'numword'}:
                    why['numword_only'] += 1
                if parts == {'first'}:
                    why['first_only'] += 1
        out[campus] = dict(columns=len(g), mean_bullets=round(float(np.mean(bullets)), 1),
                           mean_share_of_sentences=round(float(np.mean(share)), 3),
                           mean_notes_words=round(float(np.mean(nwords))), mean_column_words=round(float(np.mean(cwords))),
                           mean_notes_word_share=round(float(np.mean(np.array(nwords) / np.array(cwords))), 3),
                           bullets_by_reason=dict(why))
    return out


def passage_stats(cols, passages):
    out = {}
    for campus, g in cols.groupby('campus'):
        ps = [passages[a] for a in g.article_id]
        out[campus] = dict(columns=len(g),
                           fewer_than_3_record=sum(len(p['record']) < DRAFT_RECORD_PARAGRAPHS for p in ps),
                           fewer_than_2_outside=sum(len(p['outside']) < DRAFT_OUTSIDE_PARAGRAPHS for p in ps),
                           record_from_news=sum(x['desk'] == 'news' for p in ps for x in p['record']),
                           record_from_opinion=sum(x['desk'] == 'opinion' for p in ps for x in p['record']),
                           mean_record_bm25=round(float(np.mean([x['bm25'] for p in ps for x in p['record']] or [0])), 2),
                           mean_outside_bm25=round(float(np.mean([x['bm25'] for p in ps for x in p['outside']] or [0])), 2))
    return out


def run_realistic(args):
    key = (args.model, args.set)
    if key not in MODE_SETS:
        sys.exit(f'no {args.set} set is defined for --model {args.model}; sets: {sorted(MODE_SETS)}')
    set_modes, set_campuses = MODE_SETS[key]
    if args.modes:
        unknown = sorted(set(args.modes) - set(set_modes))
        if unknown:
            sys.exit(f'modes {unknown} are not in the {args.set} set for {args.model}: {set_modes}')
    modes = [m for m in set_modes if not args.modes or m in args.modes]
    campuses = [c for c in set_campuses if c in (args.campus or PAPER_CAMPUSES)]
    per_campus = ROBUSTNESS_PER_CAMPUS if args.set == 'robustness' else None
    if args.per_campus:
        per_campus = min(per_campus or args.per_campus, args.per_campus)
    cols = select_columns(load_sample(), campuses, per_campus, args.limit)
    variants = ROBUSTNESS_VARIANTS if args.set == 'robustness' else ['']

    if not args.dry_run:
        refuse_if_gpu_busy()
    names, notes = {}, {}
    if any(m in DRAFT_MODES for m in modes):
        fatal, warn = [], []
        for campus in sorted(set(cols.campus)):
            info = load_notes_names(campus, allow_stub=args.dry_run)
            if info is None:
                fatal.append(f'{campus}: no name list at {notes_names_path(campus).relative_to(ROOT)}'
                             + (' (run `stub-names` to test with a stub)' if args.dry_run else ''))
                continue
            if info['stub'] and not args.dry_run:
                fatal.append(f'{campus}: {info["path"]} is a stub, which only a dry run may use')
            missing = sorted({str(y) for y in cols[cols.campus == campus].year} - set(info['years']))
            if missing:
                (warn if args.dry_run else fatal).append(f'{campus}: the name list has no names for years {missing}')
            names[campus] = info
        if fatal:
            sys.exit('the drafting modes need the writer\'s-notes name lists:\n  ' + '\n  '.join(fatal)
                     + '\nNothing was generated. To run the other modes now, pass --modes with partial and the '
                       'polish modes.')
        for p in warn:
            print('warning:', p)
        for _, col in cols.iterrows():
            notes[col.article_id] = build_notes(col.kept_paragraphs, names[col.campus]['years'].get(str(col.year), set()))

    passages = {}
    if any(m in ('draft_record', 'draft_record_outside') for m in modes):
        passages = draft_passages(cols)

    calls = plan_calls(cols, modes, variants, notes, names, passages)
    path = OUT / f'rewrites_{args.model}.jsonl'
    done = load_done(path)
    changed = collections.Counter(c['mode'] for c in calls if c['key'] in done and done[c['key']].get('prompt_sha') != c['prompt_sha'])

    if args.dry_run:
        counts = collections.defaultdict(dict)
        for c in calls:
            cell = counts[c['mode']].setdefault(c['campus'], {'total': 0, 'pending': 0})
            cell['total'] += 1
            cell['pending'] += c['key'] not in done
        examples = {}
        for c in calls:
            examples.setdefault(c['mode'], {'key': c['key'], 'prompt_sha': c['prompt_sha'], 'template_sha': c['template_sha'],
                                            'max_tokens': c['max_tokens'], 'prompt': c['prompt']})
        info = dict(names={c: {k: v for k, v in i.items() if k != 'years'} | {'years': sorted(i['years'])}
                           for c, i in names.items()},
                    notes=notes_stats(cols, notes) if notes else {},
                    passages=passage_stats(cols, passages) if passages else {},
                    partial={c: dict(collections.Counter(len(removed_paragraphs(col)) for _, col in g.iterrows()))
                             for c, g in cols.groupby('campus')} if 'partial' in modes else {},
                    prompt_sha_changed=dict(changed))
        return write_dry_run(args, dict(counts), examples, {m: template_sha(m.split('|')[0], 'w2' if m.endswith('|w2') else 'w1')
                                                           for m in counts}, notes_info=info)

    if changed:
        sys.exit(f'saved calls whose prompt no longer matches (the name list, search results or a prompt changed): '
                 f'{dict(changed)}. Nothing was generated.')
    refuse_if_gpu_busy()
    pending = [c for c in calls if c['key'] not in done]
    print(f'{args.model} {args.set}: {len(cols)} columns, {len(calls)} calls, {len(pending)} to run '
          f'(about {len(pending) * SECONDS_PER_CALL[args.model] / 3600:.1f} hours)', flush=True)
    if not pending:
        return
    gen = Generator(args.model)
    n, secs = 0, 0.0
    for c in pending:
        text, dt, n_out, n_in = gen(c['prompt'], c['max_tokens'], c['seed'])
        rec = dict(key=c['key'], model=gen.name, mode=c['mode'], base_mode=c['base_mode'], variant=c['variant'],
                   wording=c['wording'], campus=c['campus'], article_id=c['article_id'], draw_rank=c['draw_rank'],
                   seed=c['seed'], sampler=gen.sampler, max_tokens=c['max_tokens'], prompt_sha=c['prompt_sha'],
                   template_sha=c['template_sha'], seconds=round(dt, 1), tokens_out=n_out, tokens_in=n_in,
                   created=time.strftime('%Y-%m-%d %H:%M:%S'), **c['extra'])
        if c['base_mode'] == 'partial':
            col = cols[cols.article_id == c['article_id']].iloc[0]
            full, new, fix = assemble_partial(col.kept_paragraphs, c['extra']['removed'], text)
            rec.update(text=full, generated=text, replacements=new, **fix)
        else:
            rec['text'] = text
        append(path, rec)
        done[c['key']] = rec
        n += 1
        secs += dt
        print(f'  {c["key"]}: {n_out} tokens in {dt:.0f}s ({n_out / max(dt, 1e-6):.0f}/s); '
              f'{n} of {len(pending)} calls this run, mean {secs / n:.0f}s', flush=True)
    print(f'finished: {n} new calls, {secs / 3600:.2f} hours of generation', flush=True)


def write_dry_run(args, counts, examples, template_shas, notes_info):
    """Write the dry-run report (it holds article text, so it stays under data/derived) and print counts."""
    total = sum(v['total'] for m in counts.values() for v in m.values())
    pending = sum(v['pending'] for m in counts.values() for v in m.values())
    rate = SECONDS_PER_CALL[args.model]
    report = dict(model=args.model, model_name=MODELS[args.model], set=args.set, created=time.strftime('%Y-%m-%d %H:%M'),
                  options=dict(campus=args.campus, modes=args.modes, per_campus=args.per_campus, limit=args.limit,
                               subset=args.subset),
                  sampler=SAMPLERS[args.model], seconds_per_call=rate,
                  hours_note='estimates at a flat rate per call; nothing was measured in this dry run',
                  calls_total=total, calls_pending=pending,
                  hours_total=round(total * rate / 3600, 1), hours_pending=round(pending * rate / 3600, 1),
                  calls=counts, template_sha=template_shas, inputs=notes_info, examples=examples)
    suffix = f'_pc{args.per_campus}' if args.per_campus else ''
    path = OUT / f'dryrun_{args.model}_{args.set}{suffix}.json'
    path.write_text(json.dumps(report, indent=1, default=str))
    print(f'{args.model} {args.set}: {total} calls ({pending} not yet saved), about {total * rate / 3600:.1f} hours '
          f'in all and {pending * rate / 3600:.1f} hours still to run at {rate}s a call')
    for mode, by_campus in counts.items():
        cells = ', '.join(f'{c} {v["pending"]}/{v["total"]}' for c, v in by_campus.items())
        print(f'  {mode}: {cells}')
    if notes_info.get('names'):
        stubs = sorted(c for c, i in notes_info['names'].items() if i['stub'])
        if stubs:
            print(f'  note: notes built from STUB name lists for {stubs}; `run` will refuse these until the real lists exist')
    if notes_info.get('prompt_sha_changed'):
        print(f'  warning: saved calls whose prompt changed: {notes_info["prompt_sha_changed"]}')
    print(f'report written to {path.relative_to(ROOT)}')


# ----------------------------------------------------------------------------- stub name lists

def cmd_stub_names(args):
    """Test stubs of the writer's-notes name lists, from names en_core_web_sm finds in the sample's own
    columns. They are written beside the real lists (`*.stub.json`), never over them."""
    from src.collapse_wild.grounding import normalize_name
    sample = load_sample()
    LISTS.mkdir(parents=True, exist_ok=True)
    for campus in PAPER_CAMPUSES:
        years = collections.defaultdict(set)
        for _, col in sample[sample.campus == campus].iterrows():
            for doc in _sm().pipe(list(col.kept_paragraphs)):
                for e in doc.ents:
                    n = normalize_name(e.text) if e.label_ in PLACEHOLDER else None
                    if n:
                        years[str(int(col.year))].add(n)
        data = {'stub': True, 'note': 'test stub from names in the sampled columns themselves; not for generation',
                'years': {y: sorted(v) for y, v in sorted(years.items())}}
        path = notes_names_path(campus, stub=True)
        path.write_text(json.dumps(data, indent=1))
        print(f'{campus}: stub with {len(years)} years and {sum(map(len, years.values()))} names written to '
              f'{path.relative_to(ROOT)}')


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
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('sample', help='draw the sample (done on Dec 21; do not rerun)')
    sub.add_parser('stub-names', help='write test stubs of the name lists, for dry runs only')
    r = sub.add_parser('run', help='generate rewrites, or with --dry-run build the prompts and count the calls')
    r.add_argument('--model', choices=list(MODELS), default='4b')
    r.add_argument('--set', choices=['diagnostic', 'realistic', 'robustness'], default='diagnostic')
    r.add_argument('--subset', choices=list(SUBSETS), help='diagnostic set only: first k columns per campus')
    r.add_argument('--campus', nargs='*', choices=PAPER_CAMPUSES)
    r.add_argument('--modes', nargs='*')
    r.add_argument('--per-campus', type=int, help='first N columns per campus by draw rank (Gemma fallback: 30)')
    r.add_argument('--limit', type=int, help='stop after N columns')
    r.add_argument('--dry-run', action='store_true', help='build every prompt and count calls; load no model')
    a = ap.parse_args()
    {'sample': cmd_sample, 'stub-names': cmd_stub_names, 'run': cmd_run}[a.cmd](a)
