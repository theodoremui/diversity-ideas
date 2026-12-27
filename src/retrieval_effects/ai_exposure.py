"""The first stage (plan Section 5.3): the share of AI-modified text by campus, section and period.

Method (Liang et al. 2024, "Monitoring AI-Modified Content at Scale", ICML). Each document is reduced to
the set of vocabulary words it contains. A human reference corpus gives, for each word, the share of human
documents that contain it (P), and an AI reference corpus gives the same share for AI text (Q). A target
set of documents is modelled as a mixture in which each document is human with probability 1 - alpha and
AI with probability alpha. Under each source the words occur independently, so the likelihood of a
document is a product of Bernoulli terms over the whole vocabulary, for absent words as well as present
ones. The one mixing weight alpha is fitted by maximum likelihood. Nothing is trained: P and Q are
frequency tables and alpha is one number per target set.

Choices fixed for the first freeze:

* Documents. A document is the first 150 words of the writer's own text (the cleaned paragraphs with
  quoted speech removed). Shorter pieces are left out of the word model but kept for the markers. Liang et
  al. mostly score sentences and report that whole documents give similar results (their Appendix D.8).
  This study's unit of AI use is the piece, so it scores pieces, and the fixed window keeps the chance that
  a word occurs from depending on length, which differs between sections, campuses and periods. The window
  is the longest of 150, 200, 250 and 300 words that keeps at least 90 percent of the 2016 to 2019 news
  pieces at every paper campus, a rule on lengths alone (UT Austin keeps 89 percent at 200 words and 98
  percent at 150).
* Vocabulary. Adjectives, which Liang et al. found more stable than adverbs, verbs, nouns or all words.
  No tagger is loaded: a word counts as an adjective if WordNet gives adjectives most of its tagged uses
  (or most of its senses, for words without tagged uses), so a word is counted wherever it occurs, not
  only where it is used as an adjective. Only lowercase occurrences count, so names, capitalized words and
  words that open a sentence never enter. Stop words, words under three letters, the one-word names of the
  campuses, towns, states and papers, and words that the human reference writes capitalized in
  mid-sentence in more documents than in lowercase are removed. A word must occur in at least 10 reference
  documents, human and AI together.
* Human reference P. Opinion columns (the scored tier) and campus-beat news from spring 2016 to fall
  2021, pooled across the four paper campuses, with one table for each section. These are the years of the
  Study 2 columns whose rewrites form Q, so that P and Q differ in who wrote the text and not in what the
  years were about, as in Liang et al., whose human and AI reviews are of the same papers. When P covered
  only 2016 to 2019, words tied to 2020 and 2021 (the pandemic, remote classes) were present in Q but not
  in P and were read as AI: at Cornell the remote years, before any chatbot, showed an opinion-minus-news
  rise of 0.058, which fell to 0.004 once the years matched. The baseline of the contrast is still 2016 to
  2019. The campuses are pooled because the smaller papers hold only a few hundred columns a year, too few
  for the rates of rare adjectives, and because the contrast is taken within each campus, so a campus's
  own level drops out. The sections are kept apart because Liang et al. take the human reference from the
  same kind of writing as the target, and opinion and news are different kinds. The reference is split
  into two folds by a hash of the article ID, and every document is scored with the tables of the other
  fold, so no piece helps estimate its own reference. The reference is read from loads that end in 2021,
  so it does not change when later text is read, and it leaves out the Study 2 columns, whose rewrites
  form Q; those columns are left out of the target cells too.
* AI reference Q. The Qwen3 4B rewrites of the Study 2 columns in the six column modes (AI_MODES); the
  helper modes are not columns. Gemma rewrites are added as a check by naming their file in AI_FILES.
* Smoothing. A rate is (documents with the word + 100 x prior) / (documents + 100), where the prior is the
  word's rate in all human reference text of the same fold. A word missing from the small AI corpus by
  chance is then not taken as near-certain evidence of human writing. The weight of 100 was set before the
  planted check; a weight of 10 cut the slope for content rewrites from about 0.9 to 0.57.
* Periods. `pre` is spring 2016 to fall 2019, `less` spring 2023 to spring 2024 and `more` spring 2025 on.
  Fall 2022 is left out because the release came at its end. 2020 and 2021 (`remote`), spring 2022 and
  fall 2024 are reported, but they are not the baseline and are not tested.
* Contrast and inference. For each campus and period, alpha of opinion in the period minus alpha of
  opinion before, minus the same change for news. Its bootstrap standard error resamples documents within
  each cell and the Study 2 columns behind Q, and its one-sided 95 percent lower bound is the estimate minus
  1.645 standard errors. The decision uses the campus-level test across the held-out campuses, one-sided
  at 0.05 (experiments, Section 6.3, through `designs.campus_test`). News's own change is reported beside
  it, and the remote years and spring 2022 serve as pre-release placebos.
* What it cannot see. On planted mixtures the estimate recovers content-generating rewrites with a slope
  near 0.9 but is almost blind to polish (slope about 0.06), because polish keeps the writer's own words.
  The first stage therefore measures content-generating use, not editing.

Supporting markers, by section and period: long dashes per 1,000 writer words, with spaced en dashes and
double hyphens as a typography check; AI-typical words per 1,000 words, from the notebook's fixed list; and
the excess-vocabulary share of Kobak et al. (2025), the share of pieces with at least one such word in their
window minus its level before the release, which is a lower bound on the share of pieces a model processed.
Kobak et al. find the excess words in the data and project each word from the two years before; here the
list is fixed in advance, because finding words would read held-out text from after the release, and the
baseline is the same pre period as alpha's, because 2020 and 2021 are remote years.

Guard: before the frozen run, nothing here reads or scores text from a campus other than Cornell dated on
or after the release (2022-11-30). `guard` and `campus_documents` refuse unless the environment variable
CW_FROZEN_RUN=1 is set by the frozen run.
"""
import collections
import functools
import hashlib
import json
import os
import re

import numpy as np
import pandas as pd
from scipy import sparse

from .archive_corpus import DERIVED, semester_index, semester_of
from .study_settings import COLUMN_GENRES, DEVELOPMENT_CAMPUS, PAPER_CAMPUSES, RELEASE_DATE

FIRST_STAGE = dict(
    window_words=150,          # words of writer text per document (the 90 percent rule; see the docstring)
    reference_periods=('pre', 'remote'),   # human reference years, 2016 to 2021, the years of the Study 2 columns
    min_reference_docs=10,     # a vocabulary word occurs in at least this many reference documents
    smoothing_docs=100,        # weight of the prior in every rate, in documents
    bootstrap=500,             # replicates for the campus contrasts
    level=0.05,                # one-sided level of the first-stage test
    first_date='2016-01-01',
)
SECTIONS = ('opinion', 'news')
AI_MODES = ('generate', 'retrieve_record', 'retrieve_outside', 'polish', 'draft', 'generate_named')
POLISH_MODES = ('polish',)
CONTENT_MODES = tuple(m for m in AI_MODES if m not in POLISH_MODES)
AI_FILES = {'qwen3_4b': 'rewrites_4b.jsonl'}      # add Gemma here once its rewrites exist
FAMILIES = {'all': AI_MODES, 'polish': POLISH_MODES, 'content': CONTENT_MODES, 'frontier': ('frontier',)}
PERIODS = ('pre', 'remote', 'spring2022', 'less', 'fall2024', 'more')
TESTED_PERIODS = ('less', 'more')

# AI-typical words, copied from the Cornell notebook (Part 5.3) and score_rewrites.py; change all copies together.
AI_WORDS = ['delve', 'delves', 'delved', 'delving', 'intricate', 'intricacies', 'underscore', 'underscores', 'underscored',
            'underscoring', 'showcase', 'showcases', 'showcased', 'showcasing', 'pivotal', 'realm', 'meticulous',
            'meticulously', 'commendable', 'tapestry', 'multifaceted', 'notably', 'testament', 'foster', 'fosters',
            'fostering', 'nuanced', 'seamless', 'seamlessly', 'vibrant', 'embark', 'embarking', 'resonate', 'resonates',
            'invaluable', 'unwavering', 'garner', 'garnered', 'bolster', 'bolstered', 'navigate', 'navigating',
            'landscape', 'crucial', 'comprehensive', 'enhance', 'enhancing', 'profound']
AI_WORD_RE = re.compile(r'\b(' + '|'.join(AI_WORDS) + r')\b', re.I)
LONG_DASH = '\u2014'
SPACED_EN_DASH = ' \u2013 '
QUOTE = re.compile(r'\u201c[^\u201d]{1,1500}\u201d|"[^"]{1,1500}"')
WORD = re.compile(r'[A-Za-z]+')
MID_SENTENCE = re.compile(r'[a-z,;]$')    # a capitalized word is mid-sentence if the word before it ends like this
MAX_WINDOW = 400                          # positions are stored for the first 400 words, so windows up to 400 work


# ----------------------------------------------------------------------------- periods and the guard

def period_of(date):
    """The first-stage period of a date; None before 2016 and in fall 2022."""
    sem = semester_of(date)
    i = semester_index(sem)
    if i < semester_index('2016S') or sem == '2022F':
        return None
    if i <= semester_index('2019F'):
        return 'pre'
    if i <= semester_index('2021F'):
        return 'remote'
    if sem == '2022S':
        return 'spring2022'
    if i <= semester_index('2024S'):
        return 'less'
    return 'fall2024' if sem == '2024F' else 'more'


def frozen_run():
    """True only inside the frozen held-out run, which sets CW_FROZEN_RUN=1."""
    return os.environ.get('CW_FROZEN_RUN') == '1'


def guard(campus, dates):
    """Refuse an estimate on another campus's text dated on or after the release, before the frozen run."""
    if campus == DEVELOPMENT_CAMPUS or frozen_run():
        return
    if (pd.to_datetime(pd.Series(list(dates))) >= pd.Timestamp(RELEASE_DATE)).any():
        raise RuntimeError(f'{campus} is held out: no first-stage estimate on text from {RELEASE_DATE} on '
                           'before the frozen run (CW_FROZEN_RUN=1)')


# ----------------------------------------------------------------------------- words of one document

def writer_text(paragraphs):
    """The writer's own words: quoted speech removed paragraph by paragraph, then the paragraphs joined."""
    return ' '.join(' '.join(QUOTE.sub(' ', p).split()) for p in paragraphs).strip()


@functools.lru_cache(maxsize=None)
def _stopwords():
    from nltk.corpus import stopwords
    return frozenset(stopwords.words('english'))


@functools.lru_cache(maxsize=None)
def _campus_words():
    from .local_grounding import EXCLUDED_NAMES
    return frozenset(n for names in EXCLUDED_NAMES.values() for n in names if ' ' not in n)


@functools.lru_cache(maxsize=None)
def is_adjective(word):
    """True if WordNet gives adjectives most of the word's tagged uses, or most of its senses if it has none."""
    from nltk.corpus import wordnet as wn
    uses, senses = collections.Counter(), collections.Counter()
    for pos in 'nvar':
        base = wn.morphy(word, pos)
        for lemma in (wn.lemmas(base, pos) if base else []):
            uses[pos] += lemma.count()
            senses[pos] += 1
    if sum(uses.values()):
        return uses['a'] / sum(uses.values()) > 0.5
    return bool(senses) and senses['a'] / sum(senses.values()) > 0.5


@functools.lru_cache(maxsize=None)
def is_candidate(word):
    """A lowercase word that may enter the vocabulary: three letters or more, mainly an adjective, and not
    a stop word or the one-word name of a campus, town, state or paper."""
    return len(word) >= 3 and word not in _stopwords() and word not in _campus_words() and is_adjective(word)


def document_features(paragraphs, max_words=MAX_WINDOW):
    """What the first stage keeps of one piece: its marker counts, and among its first `max_words` words each
    candidate word with the position where it first occurs, lowercase (`tokens_all`, `pos_all`) and
    capitalized in mid-sentence (`caps_all`, `caps_pos`), and the position of the first AI-typical word
    (`ai_pos`, -1 if none). Storing positions lets `windowed` apply any window up to `max_words`. No text is
    kept."""
    text = writer_text(paragraphs)
    words = text.split()
    lower, caps, ai_pos, prev = {}, {}, -1, ''
    for i, token in enumerate(words[:max_words]):
        for w in WORD.findall(token):
            if w.islower():
                if w not in lower and is_candidate(w):
                    lower[w] = i
            elif w[1:].islower() and MID_SENTENCE.search(prev) and w.lower() not in caps and is_candidate(w.lower()):
                caps[w.lower()] = i
        if ai_pos < 0 and AI_WORD_RE.search(token):
            ai_pos = i
        prev = token
    return dict(words=len(words), long_dashes=text.count(LONG_DASH), en_dashes=text.count(SPACED_EN_DASH),
                double_hyphens=text.count('--'), ai_words=len(AI_WORD_RE.findall(text)), ai_pos=ai_pos,
                tokens_all=list(lower), pos_all=list(lower.values()), caps_all=list(caps), caps_pos=list(caps.values()))


def windowed(docs, n=None):
    """The features of each piece's first n words (default FIRST_STAGE['window_words']): `tokens` and `caps`
    (None for pieces with fewer words) and `ai_in_window`, whether an AI-typical word occurs in them."""
    n = n or FIRST_STAGE['window_words']
    keep = (docs.words >= n).to_numpy()

    def cut(words, pos):
        return [[w for w, i in zip(ws, ps) if i < n] if k else None for ws, ps, k in zip(words, pos, keep)]
    return docs.assign(tokens=cut(docs.tokens_all, docs.pos_all), caps=cut(docs.caps_all, docs.caps_pos),
                       ai_in_window=keep & (docs.ai_pos >= 0).to_numpy() & (docs.ai_pos < n).to_numpy())


def fold_of(key):
    """A fixed 0/1 split of documents, from the hash of their ID."""
    return int(hashlib.sha1(str(key).encode('utf8')).hexdigest()[:8], 16) % 2


# ----------------------------------------------------------------------------- the documents

def sections(df):
    """'opinion' for the scored column tier, 'news' for campus-beat news, None for everything else."""
    column = df.tier.eq('column') if 'tier' in df else df.genre.isin(COLUMN_GENRES)
    beat = df.beat if 'beat' in df else True
    return np.where((df.desk == 'opinion') & column, 'opinion', np.where((df.desk == 'news') & beat, 'news', None))


def campus_documents(campus, last_year, study_ids=()):
    """One campus's first-stage documents from 2016 on, one row per piece with features and no text.

    Loads end in 2021 for every campus but Cornell before the frozen run."""
    if campus != DEVELOPMENT_CAMPUS and last_year >= 2022 and not frozen_run():
        raise RuntimeError(f'{campus} is held out: read only to 2021 before the frozen run (CW_FROZEN_RUN=1)')
    from .local_grounding import load_campus
    df = load_campus(campus, 2015, last_year)
    df = df.assign(section=sections(df))
    df = df[df.section.notna() & (df.date >= FIRST_STAGE['first_date'])]
    feats = pd.DataFrame([document_features(ps) for ps in df.kept_paragraphs], index=df.index)
    out = pd.concat([df[['article_id', 'campus', 'section', 'date', 'semester']], feats], axis=1)
    out['period'] = out.date.map(period_of)
    out['fold'] = out.article_id.map(fold_of)
    out['study2'] = out.article_id.isin(set(study_ids))
    return out.reset_index(drop=True)


def read_rewrites(path):
    """The records of one rewrite file, skipping a last line the running job has not finished writing."""
    rows = []
    with open(path) as f:
        for line in f:
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def ai_documents(sources=('qwen3_4b',), modes=AI_MODES, campuses=PAPER_CAMPUSES):
    """Column-mode rewrites of the Study 2 columns, with the same features as the archive documents.

    `column` (the original's article ID) is the unit that the bootstrap of Q resamples."""
    recs = {}
    for name in sources:
        for r in read_rewrites(DERIVED / 'rewrites' / AI_FILES[name]):
            if r.get('mode') in modes and r.get('campus') in campuses and r.get('text'):
                feats = document_features([p for p in r['text'].splitlines() if p.strip()])
                recs[(name, r['key'])] = dict(key=r['key'], source=name, column=r['article_id'], campus=r['campus'],
                                              draw_rank=int(r['draw_rank']), mode=r['mode'], fold=fold_of(r['key']),
                                              **feats)
    return pd.DataFrame(list(recs.values()))


def frontier_documents(path):
    """Columns of the frontier anchor (exploratory; none exist yet), with mode 'frontier' so that the planted
    check can plant them as their own family. Each record needs a `key` and a `text`."""
    rows = [dict(key=r['key'], source='frontier', column=r['key'], campus=r.get('campus'), draw_rank=-1,
                 mode='frontier', fold=fold_of(r['key']),
                 **document_features([p for p in r['text'].splitlines() if p.strip()]))
            for r in read_rewrites(path) if r.get('text')]
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- vocabulary and tables

def choose_vocabulary(human, ai, min_docs=None):
    """The vocabulary: candidate words in at least `min_docs` reference documents (human and AI; default
    FIRST_STAGE['min_reference_docs']), less the words that the human reference writes capitalized in
    mid-sentence in more documents than in lowercase."""
    min_docs = min_docs or FIRST_STAGE['min_reference_docs']
    lower_h = collections.Counter(w for ts in human.tokens for w in ts)
    lower_all = lower_h + collections.Counter(w for ts in ai.tokens for w in ts)
    caps = collections.Counter(w for cs in human.caps for w in cs)
    return sorted(w for w, n in lower_all.items() if n >= min_docs and caps[w] <= lower_h[w])


def occurrence_matrix(token_lists, vocab):
    """Documents by vocabulary words, 1 where the word occurs in the document's window."""
    col = {w: j for j, w in enumerate(vocab)}
    rows, cols = [], []
    for i, tokens in enumerate(token_lists):
        js = [col[w] for w in tokens if w in col]
        rows += [i] * len(js)
        cols += js
    return sparse.csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(token_lists), len(vocab)))


def word_rates(doc_freq, n_docs, prior, strength=None):
    """Share of documents that contain each word, pulled toward `prior` with the weight of `strength` documents
    (default FIRST_STAGE['smoothing_docs'])."""
    strength = FIRST_STAGE['smoothing_docs'] if strength is None else strength
    return (doc_freq + strength * prior) / (n_docs + strength)


def human_tables(X, section, fold):
    """P for each fold and section, and each fold's prior: the word's rate over all its human reference text."""
    p, prior = {}, {}
    for f in (0, 1):
        in_fold = fold == f
        prior[f] = (X[in_fold].sum(0).A1 + 0.5) / (in_fold.sum() + 1)
        for s in SECTIONS:
            m = in_fold & (section == s)
            p[f, s] = word_rates(X[m].sum(0).A1, m.sum(), prior[f])
    return p, prior


def column_counts(X, column):
    """For each Study 2 column: how many of its rewrites contain each word, and how many rewrites it has."""
    codes, _ = pd.factorize(np.asarray(column))
    G = sparse.csr_matrix((np.ones(len(codes)), (codes, np.arange(len(codes)))), shape=(codes.max() + 1, len(codes)))
    return (G @ X).toarray(), np.asarray(G.sum(1)).ravel()


def column_weights(n_columns, replicates, rng):
    """Row 0 takes every column once (the estimate); rows 1 to B draw columns with replacement (the bootstrap)."""
    draws = rng.multinomial(n_columns, np.full(n_columns, 1 / n_columns), size=replicates)
    return np.vstack([np.ones(n_columns), draws])


def ai_tables(counts, sizes, prior, weights):
    """Q for each row of `weights`, which says how many times each Study 2 column is drawn."""
    return word_rates(weights @ counts, (weights @ sizes)[:, None], prior)


def build_reference(human, ai):
    """Vocabulary, human tables and per-column AI counts from the reference documents."""
    vocab = choose_vocabulary(human, ai)
    Xh = occurrence_matrix(human.tokens.tolist(), vocab)
    p, prior = human_tables(Xh, human.section.to_numpy(), human.fold.to_numpy())
    counts, sizes = column_counts(occurrence_matrix(ai.tokens.tolist(), vocab), ai.column)
    return dict(vocab=vocab, p=p, prior=prior, counts=counts, sizes=sizes, n_human=len(human), n_ai=len(ai))


# ----------------------------------------------------------------------------- likelihoods and the estimate

def log_ratios(X, p, Q):
    """log Q(x) - log P(x) for every document (rows of X) under every AI table (rows of Q)."""
    lp, lq, l1p, l1q = np.log(p), np.log(Q), np.log1p(-p), np.log1p(-Q)
    W = (lq - l1q) - (lp - l1p)
    return np.asarray(X @ W.T) + (l1q - l1p).sum(1)


def score_documents(ref, docs, weights):
    """Log ratios of each document (rows) under each AI table (columns), using the other fold's tables."""
    X = occurrence_matrix(docs.tokens.tolist(), ref['vocab'])
    section, fold = docs.section.to_numpy(), docs.fold.to_numpy()
    out = np.full((len(docs), len(weights)), np.nan)
    for f in (0, 1):
        Q = ai_tables(ref['counts'], ref['sizes'], ref['prior'][1 - f], weights)
        for s in SECTIONS:
            m = (fold == f) & (section == s)
            if m.any():
                out[m] = log_ratios(X[m], ref['p'][1 - f, s], Q)
    return out


def mle_alpha(d, iters=40):
    """Maximum-likelihood mixing weight in [0, 1] for each row of log ratios `d` (documents on the last axis).

    The log-likelihood, the sum of log(1 - a + a exp(d_i)), is concave in a, so its slope falls as a rises.
    The slope is written in a form that cannot overflow and its root is found by bisection; the weight is 0
    or 1 when the slope does not change sign."""
    d = np.atleast_2d(np.asarray(d, float))
    pos = d > 0
    e = np.exp(-np.abs(d))
    num = np.where(pos, 1 - e, e - 1)
    base = np.where(pos, e, 1.0)
    with np.errstate(divide='ignore', invalid='ignore', over='ignore'):
        def slope(a):
            return (num / (base + a[:, None] * num)).sum(1)
        lo, hi = np.zeros(len(d)), np.ones(len(d))
        at_zero, at_one = slope(lo) <= 0, slope(hi) >= 0
        for _ in range(iters):
            mid = (lo + hi) / 2
            up = slope(mid) > 0
            lo, hi = np.where(up, mid, lo), np.where(up, hi, mid)
    return np.where(at_zero, 0.0, np.where(at_one, 1.0, (lo + hi) / 2))


def resample_rows(d, rng, columns):
    """One bootstrap draw of the rows of `d` for each entry of `columns`, read from that column: (len(columns), n)."""
    draw = rng.integers(0, len(d), size=(len(columns), len(d)))
    return d[draw, np.asarray(columns)[:, None]]


# ----------------------------------------------------------------------------- cells, contrasts and the test

def cell_rows(docs, periods=PERIODS):
    """Row positions of the documents in each (section, period) cell."""
    sec, per = docs.section.to_numpy(), docs.period.to_numpy()
    return {(s, t): np.flatnonzero((sec == s) & (per == t)) for s in SECTIONS for t in periods}


def cell_alphas(llr, rows, rng=None):
    """alpha of each cell from the estimate column; with `rng`, also its replicates, documents drawn with
    replacement within the cell and replicate b scored with AI table b."""
    point, reps = {}, {}
    for k, idx in rows.items():
        point[k] = float(mle_alpha(llr[idx, 0])[0]) if len(idx) else np.nan
        if rng is not None:
            B = llr.shape[1] - 1
            reps[k] = mle_alpha(resample_rows(llr[idx], rng, np.arange(1, B + 1))) if len(idx) else np.full(B, np.nan)
    return point, reps


def contrast(a, period):
    """(opinion in the period minus opinion before) minus (news in the period minus news before)."""
    return (a['opinion', period] - a['opinion', 'pre']) - (a['news', period] - a['news', 'pre'])


def news_change(a, period):
    """News in the period minus news before: AI use in news changes what Design 1 estimates."""
    return a['news', period] - a['news', 'pre']


def campus_level_test(estimates):
    """The decision across campuses: the campus-level test of Ibragimov and Mueller (2010) in designs.py,
    one-sided for a rise at 0.05 (experiments, Section 6.3). Fewer than three campuses give estimation only."""
    from .field_study_designs import campus_test
    return campus_test(list(estimates), direction='rise', alpha=FIRST_STAGE['level'])


def campus_first_stage(docs, llr, rng, periods=PERIODS):
    """Cell alphas, contrasts and news's change for one campus, each with its bootstrap standard error and,
    for the contrasts, the one-sided 95 percent lower bound, estimate - 1.645 x SE. The bound is normal
    rather than a percentile of the replicates: resampling Q's columns pulls every replicate down by about
    a quarter, which shifts percentiles but not the spread (planted check, Dec 21)."""
    for campus in docs.campus.unique():
        guard(campus, docs.date[docs.campus == campus])
    rows = cell_rows(docs, periods)
    point, reps = cell_alphas(llr, rows, rng)
    cells = pd.DataFrame([dict(section=s, period=t, docs=len(rows[s, t]), alpha=point[s, t],
                               se=float(np.nanstd(reps[s, t], ddof=1))) for s, t in rows])
    out = []
    for t in periods:
        if t == 'pre':
            continue
        for name, fn in (('contrast', contrast), ('news_change', news_change)):
            r = fn(reps, t)
            est, se = fn(point, t), float(np.nanstd(r, ddof=1))
            out.append(dict(period=t, statistic=name, estimate=est, se=se, lower_95=est - 1.645 * se))
    return cells, pd.DataFrame(out)


# ----------------------------------------------------------------------------- markers

def marker_table(docs, periods=PERIODS):
    """By section and period: long dashes, spaced en dashes, double hyphens and AI-typical words per 1,000
    writer words, and the share of pieces with an AI-typical word in their window."""
    rows = []
    for (s, t), g in docs[docs.period.isin(periods)].groupby(['section', 'period']):
        w = g.words.sum()
        win = g[g.tokens.notna()]
        rows.append(dict(section=s, period=t, docs=len(g), words=int(w),
                         long_dash=1000 * g.long_dashes.sum() / w, en_dash=1000 * g.en_dashes.sum() / w,
                         double_hyphen=1000 * g.double_hyphens.sum() / w, ai_words=1000 * g.ai_words.sum() / w,
                         ai_share=win.ai_in_window.mean() if len(win) else np.nan))
    table = pd.DataFrame(rows)
    pre = table[table.period == 'pre'].set_index('section').ai_share
    table['kobak_excess'] = table.ai_share - table.section.map(pre)
    return table


def marker_contrasts(docs, rng, replicates=None, periods=TESTED_PERIODS):
    """Opinion minus news, period minus pre, for the long-dash rate and the Kobak excess share, with
    bootstrap standard errors that resample pieces within each cell."""
    replicates = replicates or FIRST_STAGE['bootstrap']
    def stats_of(g, idx):
        w = g.words.to_numpy()[idx].sum(-1)
        dash = 1000 * g.long_dashes.to_numpy()[idx].sum(-1) / w
        has = g.ai_in_window.to_numpy()[idx] & g.tokens.notna().to_numpy()[idx]
        return dash, has.sum(-1) / g.tokens.notna().to_numpy()[idx].sum(-1)
    cells = {}
    for (s, t), g in docs.groupby(['section', 'period']):
        idx = np.vstack([np.arange(len(g)), rng.integers(0, len(g), size=(replicates, len(g)))])
        cells[s, t] = stats_of(g, idx)
    out = []
    for t in periods:
        if ('opinion', t) not in cells or ('news', t) not in cells:
            continue
        for k, name in enumerate(('long_dash', 'kobak_excess')):
            a = {c: v[k] for c, v in cells.items()}
            r = contrast(a, t)
            out.append(dict(period=t, marker=name, estimate=float(r[0]), se=float(np.std(r[1:], ddof=1))))
    return pd.DataFrame(out)


# ----------------------------------------------------------------------------- planted mixtures

def planted_mixtures(llr_human, llr_ai, ai_mode, shares, sizes, n_mix, rng, families=('all', 'polish', 'content')):
    """Estimates on target sets with known AI shares, one row per mixture.

    Each mixture draws round(share x size) AI documents from a family of modes (FAMILIES; with replacement
    only if the family has too few) and the rest from the human pool without replacement. Two bootstrap
    standard errors are kept: `se_full` resamples the target and Q's columns, as the campus estimates do,
    and `se_target` resamples the target alone."""
    pools = {fam: np.flatnonzero(np.isin(ai_mode, FAMILIES[fam])) for fam in families}
    B = llr_human.shape[1] - 1
    rows = []
    for fam in families:
        for n in sizes:
            for share in shares:
                for m in range(n_mix):
                    k = int(round(share * n))
                    a = rng.choice(pools[fam], size=k, replace=k > len(pools[fam]))
                    h = rng.choice(len(llr_human), size=n - k, replace=False)
                    d = np.vstack([llr_human[h], llr_ai[a]])
                    full = mle_alpha(resample_rows(d, rng, np.arange(1, B + 1)))
                    target = mle_alpha(resample_rows(d, rng, np.zeros(B, int)))
                    rows.append(dict(family=fam, size=n, share=share, mixture=m, ai_docs=k,
                                     estimate=float(mle_alpha(d[:, 0])[0]), se_full=float(full.std(ddof=1)),
                                     se_target=float(target.std(ddof=1)), centre_full=float(full.mean())))
    return pd.DataFrame(rows)


def summarize_planted(res):
    """Bias, RMSE and the coverage of 95 percent intervals (estimate plus or minus 1.96 bootstrap standard
    errors) by human pool (if given), mode family, target size and true share."""
    covers = lambda se: (res.estimate - res.share).abs() <= 1.96 * se
    res = res.assign(error=res.estimate - res.share, cover_full=covers(res.se_full), cover_target=covers(res.se_target))
    g = res.groupby([c for c in ('pool', 'family', 'size', 'share') if c in res])
    return g.agg(mixtures=('estimate', 'size'), mean=('estimate', 'mean'), bias=('error', 'mean'),
                 rmse=('error', lambda e: float(np.sqrt(np.mean(e ** 2)))), sd=('estimate', 'std'),
                 se_full=('se_full', 'mean'), cover_full=('cover_full', 'mean'),
                 cover_target=('cover_target', 'mean')).reset_index()


def calibration_slope(summary):
    """Slope of the mean estimate on the true share, by pool, family and size: 1 means a change is recovered fully."""
    keys = [c for c in ('pool', 'family', 'size') if c in summary]
    slope = summary.groupby(keys).apply(lambda g: float(np.polyfit(g.share, g['mean'], 1)[0]), include_groups=False)
    return slope.rename('slope').reset_index()
