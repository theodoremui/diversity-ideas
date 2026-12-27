"""Draw every hand-label set of proposal 09 with fixed seeds (plan Section 5.4, item 1; task 7).

Each set is drawn once. Its items go to labels/<set>_items.json, which label_tool.py serves; a key
file labels/<set>_key.parquet maps each item ID to its campus, article, date, section, sentence and
stratum (no text); labels/<set>_manifest.json records the seed, the script's hash, the counts by stratum,
the snapshots and a checksum of the items file. A set that already exists is never redrawn unless
--force is given, and a redraw must be logged.

Sets and their draws (the seed of each set is fixed by SEED and the set's name):

    novelty_dev       100 Cornell items, 2018 to 2021: 50 boundary items (one follow-up sentence per news
                      story cluster, about a list entity that the story's first article also names) and
                      50 general local statements (25 opinion, 25 campus-beat news), balanced by year
    b1_pre            100 items from held-out text before 2022 (2016 to 2021): 20 student quotes from
                      news, 40 opinion and 40 news statements, balanced by campus and year
    b1_rewrite        40 items from Qwen3 4B rewrites of held-out columns, balanced by campus and by the
                      realistic modes present when it is drawn (draw it after the realistic run)
    b1_post           100 items from held-out text after the release (2022-11-30), drawn the same way as
                      b1_pre. Inside the frozen run only: it refuses to run unless CW_FROZEN_RUN=1
    claim_survival    20 held-out columns from Study 2's sample with all three drafting conditions in
                      the Qwen3 4B rewrites (7 Dartmouth, 7 Penn, 6 UT Austin), written as a worksheet
    corroboration     60 new statements, each with its closest later news sentence: 20 Cornell before
                      the release, 20 Cornell after, 20 held-out before 2022 (needs task 11's candidates)
    page_text         30 of the 40 Cornell columns already drawn for the page-text rules
    local_reference   120 Cornell sentences: era (before or after the release) by section (opinion or
                      campus-beat news) by whether the sentence names a list entity, 15 in each cell,
                      with the cell sizes kept as weights
    consistency       40 novelty items already drawn (20 from novelty_dev, 20 from b1_pre), shown again
                      under new IDs in a new order

Rules shared by the novelty sets:

* A statement is a scored sentence (opinion as scored, news prose with quotes removed) that names an
  entity on the campus's list for its year (names in at least half of that year's primary lists, from
  lists/<campus>_to<Y>_consensus_primary.json, written by grounding_v8.py panel). At most one item per
  article: articles are drawn at random within each cell, then one qualifying sentence at random.
* A student quote is a news sentence with quoted speech kept, introduced by a speech verb, attributed
  to a student by the paper's convention (a class year at Cornell and Dartmouth, school and year at
  Penn, year and major at UT Austin), not marked as written, whose quoted words name a list entity.
* Each item is shown with the earlier record sentences that any of three routes finds, up to 20 in all:
  the entity match (record sentences that name the same entity, ranked by dense similarity, top 8),
  BM25 over every record sentence in the window (top 6 not already shown) and dense retrieval over the
  same window (top 6 not already shown), filled to 20 by turns from the remaining ranks. The record is
  the campus's news and opinion from the 24 months before the piece's date, quoted speech kept, without
  the piece itself. Dense retrieval uses MiniLM on the unmasked text, while the measure compares masked
  text, so the context does not share the measure's input.
* Text is shown with dashes, quotation marks, years, class years and dates normalized, and with only an
  item ID; items are shuffled across campuses and years.

Text never leaves this machine; this script prints only counts.

Usage, from the repository root:
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/draw_labels.py novelty_dev
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/draw_labels.py checksum FILE
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.collapse_wild.archive_corpus import DERIVED, NEWS_DIR, OPINION_DIR, snapshot_id  # noqa: E402
from src.collapse_wild.local_grounding import GROUNDING, candidate_hits, quote_spans  # noqa: E402
from src.collapse_wild.study_settings import HELD_OUT, PAPER_CAMPUSES, RELEASE_DATE, SEED  # noqa: E402

LABELS = DERIVED / 'labels'
LISTS = DERIVED / 'lists'
CACHE = DERIVED / 'cache'
HELD = [c for c in PAPER_CAMPUSES if c in HELD_OUT]
CONTEXT = dict(entity=8, bm25=6, dense=6, total=20)
REALISTIC = ['draft_notes_only', 'draft_record', 'draft_record_outside', 'partial', 'polish_light', 'polish',
             'polish_persuasive', 'polish_concise']
DRAFTING = ['draft_notes_only', 'draft_record', 'draft_record_outside']

NOVELTY_LABELS = [
    dict(key='1', value='stated', text='Already stated: every claim it makes about the entity is in the shown sentences'),
    dict(key='2', value='new', text='New: it makes at least one claim about the entity that no shown sentence states'),
    dict(key='3', value='unusable', text='Unusable: not a claim about the entity, garbled, or page text')]
NOVELTY_INSTRUCTIONS = (
    'The sentence in the box names the entity given above it. Below it are earlier sentences from the same '
    'campus paper. Mark it <b>already stated</b> if every claim it makes about the entity (an event, a number, '
    'a decision, a description) is already made by one or more of the shown sentences, even in other words. '
    'Mark it <b>new</b> if it makes at least one such claim that none of them makes. Opinions and arguments '
    'are not claims; judge only what the sentence states as fact. A different number or date counts as new. '
    'Do not judge whether the claim is true.')
LOCAL_LABELS = [
    dict(key='1', value='named', text='Names a local person, place, group or event'),
    dict(key='2', value='unnamed', text='Refers to something local without naming it (the center, our dining halls)'),
    dict(key='3', value='none', text='No local reference'),
    dict(key='4', value='page_text', text='Page text the writer did not write (bio, notice, caption, ad)')]
LOCAL_INSTRUCTIONS = (
    'Local means the campus and its town. Mark <b>page text</b> first if the sentence is not part of the '
    "piece's own writing. Otherwise mark <b>named</b> if it names a local person, place, organization, "
    'office, event or policy, <b>unnamed</b> if it refers to one only without a name, and <b>none</b> otherwise.')
CORROBORATION_LABELS = [
    dict(key='1', value='same', text='The news sentence reports the same statement'),
    dict(key='2', value='different', text='It does not report the same statement'),
    dict(key='3', value='unusable', text='Unusable')]
CORROBORATION_INSTRUCTIONS = (
    'The box holds a statement; below it is the closest later news sentence about the same entity. Mark '
    '<b>same</b> only if the news sentence reports the same claim, with the same numbers and dates. Naming '
    'the same entity is not enough. Do not judge whether the claim is true.')


# ----------------------------------------------------------------------------- display and seeds

DASHES = re.compile('[\u2012\u2013\u2014\u2015\u2212]')
QUOTES = str.maketrans({'\u201c': '"', '\u201d': '"', '\u2018': "'", '\u2019': "'", '\u2032': "'",
                        '\u00ab': '"', '\u00bb': '"'})
MONTH = r'(Jan(uary)?|Feb(ruary)?|Mar(ch)?|Apr(il)?|May|June?|July?|Aug(ust)?|Sept?(ember)?|Oct(ober)?|' \
        r'Nov(ember)?|Dec(ember)?)'
DATE = re.compile(r'\b' + MONTH + r'\.? \d{1,2}(st|nd|rd|th)?\b|\b\d{1,2}/\d{1,2}(/\d{2,4})?\b')
YEAR = re.compile(r'\b(19[5-9]\d|20[0-3]\d)\b')
CLASS_YEAR = re.compile(r"'\d{2}\b")


def display(text):
    """Text as the labeller sees it, with the cues that give away an era normalized."""
    t = DASHES.sub('-', text).translate(QUOTES)
    t = DATE.sub('[date]', t)
    t = YEAR.sub('[year]', t)
    return CLASS_YEAR.sub("'[yy]", t)


def rng_for(name, *extra):
    h = int(hashlib.sha1('|'.join([name, *map(str, extra)]).encode()).hexdigest()[:8], 16)
    return np.random.default_rng([SEED, h])


def item_ids(prefix, n, rng):
    """Random four-digit IDs, unique within a set."""
    return [f'{prefix}{k:04d}' for k in rng.choice(np.arange(1000, 10000), size=n, replace=False)]


# ----------------------------------------------------------------------------- student quotes (T6 convention)

SPEECH = re.compile(r'\b(said|says|told|added|explained|noted)\b', re.I)
WRITTEN = re.compile(r'\b(wrote|writes|in an? (e-?mail|statement|text|message|letter|release|post))\b', re.I)
CLASS_MARK = r"['\u2019]\d{2}\b"
GRAD = r'\b(graduate|doctoral|ph\.?\s?d\.?|law|medical|m\.?b\.?a\.?) (student|candidate)\b'
STUDENT_MARK = {
    'cornell': re.compile(CLASS_MARK + '|' + GRAD, re.I),
    'dartmouth': re.compile(CLASS_MARK + '|' + GRAD, re.I),
    'upenn': re.compile(r'\b(college|wharton|engineering|nursing|seas)\s+(freshman|first[- ]year|sophomore|junior|'
                        r'senior|student)\b|\((c|w|e|nu|g\w*|l)\s*' + CLASS_MARK + r'\)|' + GRAD, re.I),
    'utaustin': re.compile(r'\b[a-z]+ (freshman|first[- ]year|sophomore|junior|senior)\b|' + GRAD, re.I),
}
NOT_STUDENT = re.compile(r'\bsenior (vice|associate|assistant|lecturer|fellow|director|advis[eo]r|official|'
                         r'administrator|staff|editor|writer|research|scientist|counsel|dean|class officer|'
                         r'manager|policy|program|instructor)', re.I)


def student_quote_names(campus, sentence, names):
    """List names inside the quoted words of a student's spoken quote, or an empty set."""
    if not SPEECH.search(sentence) or WRITTEN.search(sentence) or NOT_STUDENT.search(sentence):
        return frozenset()
    if not STUDENT_MARK[campus].search(sentence):
        return frozenset()
    spans = quote_spans(sentence)
    if not spans:
        return frozenset()
    quoted = ' '.join(sentence[a:b] for a, b in spans)
    return candidate_hits([quoted], names)[0]


# ----------------------------------------------------------------------------- campus data and the record

def campus_lists(campus, last_year):
    path = LISTS / f'{campus}_to{last_year}_consensus_primary.json'
    if not path.exists():
        raise SystemExit(f'{path} is missing: run grounding_v8.py panel {campus} --last-year {last_year} first')
    return {int(y): frozenset(v) for y, v in json.loads(path.read_text()).items()}


class Record:
    """One campus's record sentences sorted by day, with a BM25 index and dense embeddings over all of them."""

    def __init__(self, campus, last_year, p, rec_sents, names):
        from src.collapse_wild import entity_novelty as NV
        self.campus = campus
        self.store = NV.SentenceStore(campus, p['df'], rec_sents, names, p['ents'])
        s = self.store.s
        self.order = np.argsort(s.day.to_numpy(), kind='stable')
        self.sdays = s.day.to_numpy()[self.order]
        self.text = s.text.to_numpy()[self.order]
        self.article = s.article_id.to_numpy()[self.order]
        self.pos_of = np.empty(len(self.order), dtype=np.int64)
        self.pos_of[self.order] = np.arange(len(self.order))
        from sklearn.feature_extraction.text import CountVectorizer
        self.vec = CountVectorizer(lowercase=True, token_pattern=r'(?u)\b\w\w+\b', stop_words=sorted(NV.STOPWORDS),
                                   dtype=np.int32)
        self.X = self.vec.fit_transform(self.text).tocsr()
        self.dl = np.asarray(self.X.sum(1)).ravel().astype(float)
        self.emb = self._embeddings(last_year)
        self.encoder = None

    def _embeddings(self, last_year):
        path = CACHE / f'record_emb_minilm_{self.campus}_to{last_year}.npy'
        if path.exists():
            e = np.load(path)
            if len(e) == len(self.text):
                return e
        from src.collapse_wild.entity_novelty import Encoder
        enc = Encoder('minilm')
        t0 = time.time()
        e = enc.model.encode(list(self.text), batch_size=128, normalize_embeddings=True,
                             show_progress_bar=False).astype(np.float16)
        np.save(path, e)
        print(f'  {self.campus}: embedded {len(e):,} record sentences in {time.time() - t0:.0f} s', flush=True)
        return e

    def query_vec(self, text):
        if self.encoder is None:
            from src.collapse_wild.entity_novelty import Encoder
            self.encoder = Encoder('minilm')
        return self.encoder([text])[0].astype(np.float32)

    def window(self, date):
        lo, hi = self.store.window(date)
        return int(np.searchsorted(self.sdays, lo, 'left')), int(np.searchsorted(self.sdays, hi, 'left'))

    def bm25(self, text, a, b, k1=1.5, bb=0.75):
        q = [self.vec.vocabulary_[w] for w in set(self.vec.build_analyzer()(text)) if w in self.vec.vocabulary_]
        if not q or b <= a:
            return np.zeros(b - a)
        sub = self.X[a:b][:, q].toarray().astype(float)
        n = b - a
        df_ = (sub > 0).sum(0)
        idf = np.log((n - df_ + 0.5) / (df_ + 0.5) + 1.0)
        dl = self.dl[a:b]
        denom = sub + k1 * (1 - bb + bb * dl[:, None] / max(dl.mean(), 1.0))
        return (sub * (k1 + 1) / denom * idf).sum(1)

    def context(self, text, name, date, exclude_article):
        """Up to 20 earlier record sentences from the three routes, in the order they are shown."""
        a, b = self.window(date)
        keep = self.article[a:b] != exclude_article
        qv = self.query_vec(text)
        dense = self.emb[a:b].astype(np.float32) @ qv
        dense[~keep] = -np.inf
        bm = self.bm25(text, a, b)
        bm[~keep] = -np.inf
        ent = self.store.record(name, date, exclude_article=exclude_article)
        ent_pos = self.pos_of[ent] - a
        ent_rank = ent_pos[np.argsort(-dense[ent_pos], kind='stable')] if len(ent_pos) else ent_pos
        bm_rank = [i for i in np.argsort(-bm, kind='stable') if bm[i] > 0]
        dn_rank = [i for i in np.argsort(-dense, kind='stable')[:200] if np.isfinite(dense[i])]
        chosen, seen = [], set()

        def take(ranked, k):
            got = 0
            for i in ranked:
                if got >= k or len(chosen) >= CONTEXT['total']:
                    break
                t = self.text[a + i]
                if t in seen:
                    continue
                seen.add(t)
                chosen.append(int(a + i))
                got += 1
        take(list(ent_rank), CONTEXT['entity'])
        take(bm_rank, CONTEXT['bm25'])
        take(dn_rank, CONTEXT['dense'])
        routes = [list(ent_rank), bm_rank, dn_rank]
        while len(chosen) < CONTEXT['total'] and any(routes):
            for r in routes:
                if len(chosen) >= CONTEXT['total']:
                    break
                before = len(chosen)
                while r and len(chosen) == before:
                    i = r.pop(0)
                    if self.text[a + i] not in seen:
                        seen.add(self.text[a + i])
                        chosen.append(int(a + i))
        return [self.text[i] for i in chosen], len(ent)


def load_campus_data(campus, last_year, need_record=True):
    from src.collapse_wild.campus_pipeline import parts, record_sentences
    p = parts(campus, last_year)
    lists = campus_lists(campus, last_year)
    rec = record_sentences(campus, last_year, p)
    allnames = frozenset().union(*lists.values())
    R = Record(campus, last_year, p, rec, allnames) if need_record else None
    return p, lists, rec, R


def scored(df, years, desk):
    """Rows that enter the panel for one section: study years, three sentences, the column tier or
    campus-beat news."""
    m = df.year.isin(years) & (df.n_sent >= GROUNDING['min_sentences'])
    m &= (df.tier == 'column') if desk == 'opinion' else ((df.tier == 'news') & df.beat)
    return df.index[m].to_numpy()


def draw_statements(campus, p, rec, lists, rows, n, rng, kind, used_articles):
    """n items from the given rows, at most one per article: (row, j, name, text)."""
    df = p['df']
    out = []
    for i in rng.permutation(rows):
        if len(out) >= n:
            break
        aid = df.article_id.iat[i]
        if aid in used_articles:
            continue
        names = lists.get(int(df.year.iat[i]), frozenset())
        if kind == 'quote':
            ss = rec[i]
            hits = [student_quote_names(campus, s, names) for s in ss]
        else:
            ss = p['sents'][i]
            hits = candidate_hits(ss, names)
        ok = [j for j, h in enumerate(hits) if h]
        if not ok:
            continue
        j = int(rng.choice(ok))
        name = sorted(hits[j], key=lambda x: (-len(x.split()), x))[0]
        out.append((int(i), j, name, ss[j]))
        used_articles.add(aid)
    if len(out) < n:
        print(f'  {campus} {kind}: only {len(out)} of {n} found', flush=True)
    return out


def balanced(total, keys):
    """Split a total as evenly as possible over keys, the remainder to the first keys."""
    base, extra = divmod(total, len(keys))
    return {k: base + (1 if i < extra else 0) for i, k in enumerate(keys)}


# ----------------------------------------------------------------------------- writing a set

def script_sha():
    return hashlib.sha1(Path(__file__).read_bytes()).hexdigest()[:12]


def write_set(name, items, key_rows, labels, instructions, force=False, extra=None):
    LABELS.mkdir(parents=True, exist_ok=True)
    path = LABELS / f'{name}_items.json'
    if path.exists() and not force:
        raise SystemExit(f'{path} exists; a set is drawn once (use --force only for a logged redraw)')
    order = rng_for(name, 'order').permutation(len(items))
    items = [items[k] for k in order]
    key_rows = [key_rows[k] for k in order]
    path.write_text(json.dumps(dict(set=name, instructions=instructions, labels=labels, items=items)))
    pd.DataFrame(key_rows).to_parquet(LABELS / f'{name}_key.parquet', index=False)
    kdf = pd.DataFrame(key_rows)
    manifest = dict(set=name, seed=SEED, script_sha=script_sha(), created=time.strftime('%Y-%m-%d %H:%M:%S'),
                    n_items=len(items), items_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                    news_snapshot=snapshot_id(NEWS_DIR), opinion_snapshot=snapshot_id(OPINION_DIR),
                    by_stratum=kdf.groupby(['campus', 'stratum']).size().rename('n').reset_index()
                    .to_dict('records') if len(kdf) else [], **(extra or {}))
    (LABELS / f'{name}_manifest.json').write_text(json.dumps(manifest, indent=1, default=str))
    print(json.dumps({k: v for k, v in manifest.items() if k != 'by_stratum'}, default=str), flush=True)
    print(kdf.groupby(['campus', 'stratum']).size().to_string(), flush=True)


def novelty_item(R, df, row, j, name, text, stratum, campus, source='article', date=None, article=None, extra=None):
    date = df.date.iat[row] if date is None else date
    article = df.article_id.iat[row] if article is None else article
    ctx, n_ent = R.context(text, name, date, article)
    item = dict(target=display(text), context=[display(c) for c in ctx], note=f'Entity: {name}')
    key = dict(campus=campus, article_id=article, date=str(pd.Timestamp(date).date()),
               desk=df.desk.iat[row] if row is not None else 'opinion', row=row, j=j, name=name,
               stratum=stratum, source=source, n_context=len(ctx), n_entity_record=int(n_ent), **(extra or {}))
    return item, key


# ----------------------------------------------------------------------------- the sets

def set_novelty_dev(force):
    campus, last, years = 'cornell', 2026, [2018, 2019, 2020, 2021]
    p, lists, rec, R = load_campus_data(campus, last)
    df = p['df']
    rng = rng_for('novelty_dev')
    items, keys, used = [], [], set()
    # boundary: one follow-up sentence per story cluster, about an entity the story's first article names
    news = df[(df.desk == 'news') & df.beat & df.year.isin(years) & (df.n_sent >= GROUNDING['min_sentences'])]
    story = pd.Series(p['story_of']).rename('story')
    allnews = df[df.desk == 'news'].join(story, on='article_id').dropna(subset=['story'])
    first = allnews.sort_values(['date', 'article_id']).groupby('story').head(1).set_index('story')
    news = news.join(story, on='article_id').dropna(subset=['story'])
    news = news[~news.article_id.isin(first.article_id)]
    row_of = dict(zip(df.article_id, df.index))
    by_year = balanced(50, years)
    for y in years:
        cand = news[news.year == y]
        stories_done, got = set(), 0
        for i in rng.permutation(cand.index.to_numpy()):
            if got >= by_year[y]:
                break
            st = cand.story.at[i]
            if st in stories_done:
                continue
            lead_row = row_of[first.article_id.at[st]]
            lead_names = set().union(*candidate_hits(p['sents'][lead_row], lists.get(y, frozenset())))
            hits = candidate_hits(p['sents'][i], lists.get(y, frozenset()))
            ok = [j for j, h in enumerate(hits) if h & lead_names]
            if not ok:
                continue
            j = int(rng.choice(ok))
            name = sorted(hits[j] & lead_names, key=lambda x: (-len(x.split()), x))[0]
            it, k = novelty_item(R, df, int(i), j, name, p['sents'][i][j], 'boundary', campus,
                                 extra=dict(story=str(st)))
            items.append(it), keys.append(k)
            stories_done.add(st), used.add(df.article_id.at[i])
            got += 1
        if got < by_year[y]:
            print(f'  boundary {y}: only {got} of {by_year[y]}', flush=True)
    # general: 25 opinion and 25 news statements, balanced by year
    for desk in ('opinion', 'news'):
        for y, n in balanced(25, years).items():
            for i, j, name, text in draw_statements(campus, p, rec, lists, scored(df, [y], desk), n, rng,
                                                    'statement', used):
                it, k = novelty_item(R, df, i, j, name, text, f'general_{desk}', campus)
                items.append(it), keys.append(k)
    ids = item_ids('D', len(items), rng)
    for it, k, iid in zip(items, keys, ids):
        it['id'] = k['id'] = iid
    write_set('novelty_dev', items, keys, NOVELTY_LABELS, NOVELTY_INSTRUCTIONS, force)


def _heldout_arm(name, years, prefix, force):
    rng = rng_for(name)
    items, keys = [], []
    per_campus = {'quote': balanced(20, HELD), 'opinion': balanced(40, HELD), 'news': balanced(40, HELD)}
    last = max(years)
    for campus in HELD:
        p, lists, rec, R = load_campus_data(campus, last)
        df = p['df']
        used = set()
        for kind, desk in (('quote', 'news'), ('statement', 'opinion'), ('statement', 'news')):
            total = per_campus['quote' if kind == 'quote' else desk][campus]
            for y, n in balanced(total, years).items():
                rows = scored(df, [y], desk)
                for i, j, nm, text in draw_statements(campus, p, rec, lists, rows, n, rng, kind, used):
                    it, k = novelty_item(R, df, i, j, nm, text, 'student_quote' if kind == 'quote' else desk, campus)
                    items.append(it), keys.append(k)
        del p, rec, R
    for it, k, iid in zip(items, keys, item_ids(prefix, len(items), rng)):
        it['id'] = k['id'] = iid
    write_set(name, items, keys, NOVELTY_LABELS, NOVELTY_INSTRUCTIONS, force)


def set_b1_pre(force):
    _heldout_arm('b1_pre', list(range(2016, 2022)), 'P', force)


def set_b1_post(force):
    """Drawn inside the frozen run, after the second freeze, before any aggregate is computed."""
    if os.environ.get('CW_FROZEN_RUN') != '1':
        raise SystemExit('b1_post is drawn only inside the frozen run (CW_FROZEN_RUN=1)')
    first = pd.Timestamp(RELEASE_DATE).year + 1     # 2023: the first full year after the release
    _heldout_arm('b1_post', list(range(first, 2027)), 'Q', force)


def _sentences(text):
    import spacy
    nlp = spacy.blank('en')
    nlp.add_pipe('sentencizer')
    return [s.text.strip() for para in text.split('\n') if para.strip() for s in nlp(para).sents if s.text.strip()]


def set_b1_rewrite(force):
    path = DERIVED / 'rewrites' / 'rewrites_4b.jsonl'
    recs = []
    for line in open(path):
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if r.get('campus') in HELD and r.get('mode') in REALISTIC:
            recs.append(r)
    modes = sorted({r['mode'] for r in recs}, key=REALISTIC.index)
    if not modes:
        raise SystemExit('no realistic Qwen3 4B rewrites of held-out columns yet: draw b1_rewrite after that run')
    rng = rng_for('b1_rewrite')
    sample = pd.read_parquet(DERIVED / 'rewrites' / 'sample.parquet', columns=['article_id', 'date'])
    date_of = dict(zip(sample.article_id, sample.date))
    items, keys = [], []
    for campus, n_c in balanced(40, HELD).items():
        p, lists, rec, R = load_campus_data(campus, 2021)
        df = p['df']
        used = set()
        for mode, n in balanced(n_c, modes).items():
            pool = [r for r in recs if r['campus'] == campus and r['mode'] == mode]
            got = 0
            for k in rng.permutation(len(pool)):
                if got >= n:
                    break
                r = pool[k]
                if r['article_id'] in used or r['article_id'] not in date_of:
                    continue
                date = pd.Timestamp(date_of[r['article_id']])
                names = lists.get(date.year, frozenset())
                ss = _sentences(r['text'])
                hits = candidate_hits(ss, names)
                ok = [j for j, h in enumerate(hits) if h]
                if not ok:
                    continue
                j = int(rng.choice(ok))
                nm = sorted(hits[j], key=lambda x: (-len(x.split()), x))[0]
                ctx, n_ent = R.context(ss[j], nm, date, r['article_id'])
                items.append(dict(target=display(ss[j]), context=[display(c) for c in ctx], note=f'Entity: {nm}'))
                keys.append(dict(campus=campus, article_id=r['article_id'], date=str(date.date()), desk='opinion',
                                 row=None, j=j, name=nm, stratum=mode, source='rewrite_4b', key=r['key'],
                                 n_context=len(ctx), n_entity_record=int(n_ent)))
                used.add(r['article_id'])
                got += 1
            if got < n:
                print(f'  {campus} {mode}: only {got} of {n}', flush=True)
        del p, rec, R
    for it, k, iid in zip(items, keys, item_ids('R', len(items), rng)):
        it['id'] = k['id'] = iid
    write_set('b1_rewrite', items, keys, NOVELTY_LABELS, NOVELTY_INSTRUCTIONS, force, extra=dict(modes=modes))


def set_claim_survival(force):
    path = DERIVED / 'rewrites' / 'rewrites_4b.jsonl'
    have = {}
    for line in open(path):
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if r.get('campus') in HELD and r.get('mode') in DRAFTING:
            have.setdefault(r['article_id'], {})[r['mode']] = r
    complete = {a: v for a, v in have.items() if len(v) == len(DRAFTING)}
    sample = pd.read_parquet(DERIVED / 'rewrites' / 'sample.parquet')
    sample = sample[sample.article_id.isin(complete)]
    rng = rng_for('claim_survival')
    chosen = []
    for campus, n in zip(HELD, (7, 7, 6)):
        pool = sample[sample.campus == campus].article_id.to_numpy()
        if len(pool) < n:
            raise SystemExit(f'{campus}: only {len(pool)} columns have all three drafting conditions')
        chosen += [(campus, a) for a in rng.choice(np.sort(pool), size=n, replace=False)]
    rows, ids = [], item_ids('C', len(chosen), rng)
    # The original is the cleaned column the rewrites started from (kept_paragraphs, one per line).
    text_of = {a: '\n'.join(ps) for a, ps in zip(sample.article_id, sample.kept_paragraphs)}
    for (campus, aid), cid in zip(chosen, ids):
        orig = text_of.get(aid)
        if orig is None:
            raise SystemExit(f'{aid}: no kept paragraphs in the sample')
        for k, s in enumerate(_sentences(orig)):
            rows.append(dict(column=cid, side='original', n=k, text=display(s), new_local_claim='',
                             survives_notes_only='', survives_record='', survives_record_outside=''))
        for mode in DRAFTING:
            r = complete[aid][mode]
            for k, s in enumerate(_sentences(r['text'])):
                rows.append(dict(column=cid, side=mode, n=k, text=display(s), added_local_statement='', origin=''))
    LABELS.mkdir(parents=True, exist_ok=True)
    out = LABELS / 'claim_survival_worksheet.csv'
    if out.exists() and not force:
        raise SystemExit(f'{out} exists; a set is drawn once')
    pd.DataFrame(rows).to_csv(out, index=False)
    pd.DataFrame([dict(id=c, campus=cp, article_id=a) for (cp, a), c in zip(chosen, ids)]).to_parquet(
        LABELS / 'claim_survival_key.parquet', index=False)
    (LABELS / 'claim_survival_manifest.json').write_text(json.dumps(dict(
        set='claim_survival', seed=SEED, script_sha=script_sha(), n_columns=len(chosen), n_rows=len(rows),
        sha256=hashlib.sha256(out.read_bytes()).hexdigest(), created=time.strftime('%Y-%m-%d %H:%M:%S'),
        note='The notes and passages each condition saw are in rewrites/draft_passages.json and the notes '
             'spans in each record; show them beside the worksheet when marking origins.'), indent=1))
    print(f'claim_survival: {len(chosen)} columns, {len(rows)} worksheet rows', flush=True)


def set_corroboration(force):
    path = DERIVED / 'novelty' / 'corroboration_candidates.parquet'
    if not path.exists():
        raise SystemExit(f'{path} is missing: it is written by the corroboration step of task 11')
    c = pd.read_parquet(path)       # columns: campus, era, desk, article_id, date, name, statement, later
    rng = rng_for('corroboration')
    strata = [('cornell', 'pre'), ('cornell', 'post'), ('heldout', 'pre')]
    items, keys = [], []
    for grp, era in strata:
        m = (c.era == era) & ((c.campus == 'cornell') if grp == 'cornell' else c.campus.isin(HELD))
        pool = c[m]
        take = pool.iloc[rng.choice(len(pool), size=min(20, len(pool)), replace=False)] if len(pool) else pool
        for _, r in take.iterrows():
            items.append(dict(target=display(r.statement), context=[display(r.later)], note=f'Entity: {r["name"]}'))
            keys.append(dict(campus=r.campus, article_id=r.article_id, date=str(r.date), desk=r.desk, row=None,
                             j=None, name=r['name'], stratum=f'{grp}_{era}', source='corroboration'))
    for it, k, iid in zip(items, keys, item_ids('K', len(items), rng)):
        it['id'] = k['id'] = iid
    write_set('corroboration', items, keys, CORROBORATION_LABELS, CORROBORATION_INSTRUCTIONS, force)


def set_page_text(force):
    src = LABELS / 'cornell_page_text_40.csv'
    d = pd.read_csv(src, dtype=str, keep_default_na=False)
    rng = rng_for('page_text')
    chosen = sorted(rng.choice(sorted(d['item'].unique()), size=30, replace=False).tolist())
    out = LABELS / 'cornell_page_text_30.csv'
    if out.exists() and not force:
        raise SystemExit(f'{out} exists; a set is drawn once')
    d[d['item'].isin(chosen)].to_csv(out, index=False)
    (LABELS / 'page_text_manifest.json').write_text(json.dumps(dict(
        set='page_text', seed=SEED, script_sha=script_sha(), items=chosen, source=src.name,
        sha256=hashlib.sha256(out.read_bytes()).hexdigest(), created=time.strftime('%Y-%m-%d %H:%M:%S')), indent=1))
    print(f'page_text: 30 of {d["item"].nunique()} columns -> {out.name}', flush=True)


def set_local_reference(force):
    campus, last = 'cornell', 2026
    p, lists, rec, _ = load_campus_data(campus, last, need_record=False)
    df = p['df']
    rng = rng_for('local_reference')
    rel = pd.Timestamp(RELEASE_DATE)
    years = sorted(lists)
    items, keys = [], []
    for era in ('pre', 'post'):
        for desk in ('opinion', 'news'):
            rows = scored(df, years, desk)
            rows = rows[(df.date.to_numpy()[rows] < rel) if era == 'pre' else (df.date.to_numpy()[rows] > rel)]
            # cell sizes, for weights: sentences with and without a list name
            hit_of = {}
            for i in rows:
                hit_of[i] = [bool(h) for h in candidate_hits(p['sents'][i], lists.get(int(df.year.iat[i]), frozenset()))]
            size = {True: sum(sum(v) for v in hit_of.values()), False: sum(len(v) - sum(v) for v in hit_of.values())}
            for hit in (True, False):
                got = 0
                for i in rng.permutation(rows):
                    if got >= 15:
                        break
                    ok = [j for j, h in enumerate(hit_of[i]) if h == hit]
                    if not ok:
                        continue
                    j = int(rng.choice(ok))
                    items.append(dict(target=display(p['sents'][i][j]), context=[], note=''))
                    keys.append(dict(campus=campus, article_id=df.article_id.iat[i], date=str(df.date.iat[i].date()),
                                     desk=desk, row=int(i), j=j, name=None,
                                     stratum=f'{era}_{desk}_{"hit" if hit else "nohit"}', source='article',
                                     cell_size=int(size[hit]), weight=size[hit] / 15))
                    got += 1
    for it, k, iid in zip(items, keys, item_ids('L', len(items), rng)):
        it['id'] = k['id'] = iid
    write_set('local_reference', items, keys, LOCAL_LABELS, LOCAL_INSTRUCTIONS, force)


def set_consistency(force):
    rng = rng_for('consistency')
    items, keys = [], []
    for src, n in (('novelty_dev', 20), ('b1_pre', 20)):
        spec = json.loads((LABELS / f'{src}_items.json').read_text())
        key = pd.read_parquet(LABELS / f'{src}_key.parquet').set_index('id')
        pick = sorted(rng.choice([it['id'] for it in spec['items']], size=n, replace=False).tolist())
        by_id = {it['id']: it for it in spec['items']}
        for iid in pick:
            it = dict(by_id[iid])
            items.append(it)
            k = key.loc[iid].to_dict()
            keys.append(dict(k, original_id=iid, original_set=src, stratum=f'repeat_{src}'))
    ids = item_ids('Z', len(items), rng)
    for it, k, iid in zip(items, keys, ids):
        it['id'] = k['id'] = iid
    write_set('consistency', items, keys, NOVELTY_LABELS, NOVELTY_INSTRUCTIONS, force)


SETS = dict(novelty_dev=set_novelty_dev, b1_pre=set_b1_pre, b1_rewrite=set_b1_rewrite, b1_post=set_b1_post,
            claim_survival=set_claim_survival, corroboration=set_corroboration, page_text=set_page_text,
            local_reference=set_local_reference, consistency=set_consistency)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('set', choices=[*SETS, 'checksum'])
    ap.add_argument('file', nargs='?', help='for checksum: the label file to hash')
    ap.add_argument('--force', action='store_true', help='redraw a set that exists (log the redraw)')
    a = ap.parse_args()
    if a.set == 'checksum':
        print(hashlib.sha256(Path(a.file).read_bytes()).hexdigest(), a.file)
    else:
        SETS[a.set](a.force)
