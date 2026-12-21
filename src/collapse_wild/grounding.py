"""Grounding (plan Section 5.1), version 7: documented local reference.

Changes from the development notebook's first version (Parts 3.5 to 3.7), each fixed in plan version 7:

* names come from spaCy alone (GLiNER is a Cornell-only check);
* the reference is a fixed composition, 40 opinion pieces per campus and year from every other campus
  with at least 40 in every year, and a version uses other campuses' news instead;
* columns are scored by case-insensitive matching of list names in the text, not by the entity model;
* lists are built from the same number of news articles N in every year, averaged over 20 draws;
* news is cross-fitted by story (near-duplicate text or shared rare names within 14 days), not by article;
* quoted speech is removed from the news text that is scored.

Nothing here may compute a post-2021 score for a held-out campus before the freeze; `score_articles`
refuses unless the environment variable CW_FROZEN_RUN=1 is set by the frozen held-out run.
"""
import collections
import hashlib
import os
import pickle
import re
import unicodedata

import numpy as np
import pandas as pd

from .cleaning import tag_tail, find_repeated_paragraphs, clean_article, resolve_writer
from .corpus import NEWS_DIR, OPINION_DIR, DERIVED, load_desk, drop_reuploads, semester_of
from .settings import SEED, OPINION_GENRES, HELD_OUT, DEVELOPMENT_CAMPUS

GROUNDING = dict(
    list_window_years=3,
    list_min_docs=3,
    list_distinct_ratio=4.0,
    reference_per_campus_year=40,
    reference_years=(2015, 2026),
    list_draws=20,
    min_sentences=3,
    max_name_words=6,
    story_days=14,
    story_shared_names=2,
    story_rare_share=0.01,      # a name is rare in a campus-year if at most 1% of its news articles carry it
    story_rare_min=3,
    story_dup_jaccard=0.5,
    first_news_year=2015,
)

# Bare names of each campus, its host town and state, and its paper (plan 5.1: excluded by one rule).
EXCLUDED_NAMES = {
    'cornell': ['cornell', 'cornell university', 'ithaca', 'the sun', 'sun', 'cornell daily sun',
                'the cornell daily sun', 'daily sun', 'new york'],
    'dartmouth': ['dartmouth', 'dartmouth college', 'hanover', 'the dartmouth', 'new hampshire'],
    'upenn': ['penn', 'upenn', 'university of pennsylvania', 'philadelphia', 'the daily pennsylvanian',
              'daily pennsylvanian', 'pennsylvania'],
    'utaustin': ['ut', 'ut austin', 'ut-austin', 'university of texas', 'university of texas at austin', 'austin',
                 'the daily texan', 'daily texan', 'texas'],
    'ucsd': ['ucsd', 'uc san diego', 'university of california san diego', 'san diego', 'la jolla',
             'the ucsd guardian', 'ucsd guardian', 'california'],
}

# Sports, arts and entertainment desks are left out of news by URL and subsection (experiments, Section 6).
# On the Dec 20 snapshot the news crawl holds none of them at the five campuses, so the rule removes nothing.
NON_NEWS_DESK = re.compile(r'/sports?/|/arts?/|/entertainment/|/arts-entertainment/|/life-and-arts/|^sports?$|^arts?\b',
                           re.I)

TITLE_WORDS = re.compile(r"^(?:interim |acting |former |vice |associate |assistant )*(?:president|provost|dean|prof\.?|professor|"
                         r"dr\.?|mr\.?|ms\.?|mrs\.?|mayor|rep\.?|sen\.?|gov\.?|chancellor|chair|chairman|chairwoman|"
                         r"coach|trustee|director|commissioner|councilmember|alderperson)\s+", re.I)


def normalize_name(text):
    """Lowercase name key without titles, leading articles, possessives or punctuation; None if too short."""
    t = unicodedata.normalize('NFKC', text).strip()
    t = re.sub(r"[’']s?$", '', t)
    for _ in range(2):
        t = TITLE_WORDS.sub('', t)
    t = re.sub(r"^(the|a|an)\s+", '', t.lower())
    t = re.sub(r'\s+', ' ', re.sub(r"[^a-z0-9& ]", ' ', t)).strip()
    return t if len(t) >= 3 and not t.isdigit() else None


def normalize_text_words(text):
    """The word sequence a sentence is matched on: the same character rules as normalize_name."""
    t = unicodedata.normalize('NFKC', text).lower()
    return re.sub(r"[^a-z0-9& ]", ' ', t).split()


QUOTE_SPAN = re.compile(r'“[^”]{1,1500}”|"[^"]{1,1500}"')


def strip_quotes(text):
    """Remove quoted speech (curly or straight double quotes) from news prose."""
    return QUOTE_SPAN.sub(' ', text)


def text_key(text):
    return hashlib.sha1(text.encode('utf8')).hexdigest()[:20]


def spacy_cache_path(campus):
    if campus == DEVELOPMENT_CAMPUS:
        return DERIVED / 'cornell_dev' / 'cache_en_core_web_trf.pkl'
    return DERIVED / 'heldout' / campus / 'cache_en_core_web_trf.pkl'


def load_spacy_cache(campus):
    return pickle.load(open(spacy_cache_path(campus), 'rb'))


# ----------------------------------------------------------------------------- the campus corpus

def load_campus(campus, first_year=2015, last_year=2026, opinion_first_year=2016):
    """Both desks for one campus, re-uploads dropped, cross-desk copies kept only as opinion, cleaned.

    News starts a year before opinion, because the 2016 list window starts in 2015 (as in the notebook)."""
    news = drop_reuploads(load_desk(NEWS_DIR, 'news', campus, first_year, last_year))
    opinion = drop_reuploads(load_desk(OPINION_DIR, 'opinion', campus, max(first_year, opinion_first_year), last_year))
    news = news[~news.article_id.isin(set(opinion.article_id))]
    url = news.canonical_url.fillna(news.original_url).fillna('')
    desk_rule = url.str.contains(NON_NEWS_DESK) | news.subsection.str.contains(NON_NEWS_DESK)
    news = news[~desk_rule]
    df = pd.concat([opinion, news], ignore_index=True)
    df = df[df.date.notna()].reset_index(drop=True)
    df['tail_labels'] = df.paragraphs.map(tag_tail)
    par = pd.DataFrame([(aid, i, p) for aid, ps in zip(df.article_id, df.paragraphs) for i, p in enumerate(ps)],
                       columns=['article_id', 'i', 'text'])
    groups, repeated = find_repeated_paragraphs(par.text.tolist(), par.article_id.tolist())
    par['repeated'] = [g in repeated for g in groups]
    rep = par.groupby('article_id').repeated.apply(list).to_dict()
    cleaned = [clean_article(ps, rep.get(aid, [False] * len(ps)), tl)
               for aid, ps, tl in zip(df.article_id, df.paragraphs, df.tail_labels)]
    df['kept_paragraphs'] = [k for k, _ in cleaned]
    df['reasons'] = [r for _, r in cleaned]
    res = [resolve_writer(a, p, t) for a, p, t in zip(df.authors, df.paragraphs, df.tail_labels)]
    df['writer'] = [w for w, _ in res]
    df['semester'] = df.date.map(semester_of)
    df['campus'] = campus
    df['words'] = df.kept_paragraphs.map(lambda ps: sum(len(p.split()) for p in ps))
    assert df.article_id.is_unique
    return df


def article_sentences(df, cache):
    """For each article: list of (sentence text, entity-name set) over its kept paragraphs.

    Quoted speech is removed from news sentences before scoring (plan, experiments Section 6); the
    entity names used to build lists keep quotes, since a name a source said aloud is documented."""
    sents, names = [], []
    for desk, ps in zip(df.desk, df.kept_paragraphs):
        s_out, n_out = [], set()
        for p in ps:
            res = cache.get(text_key(p))
            if res is None:
                raise KeyError('paragraph missing from the spaCy cache; rerun extract_entities.py')
            for a, b, ents in res:
                s = p[a:b].strip()
                n_out |= {normalize_name(e) for e, _ in ents}
                if desk == 'news':
                    s = strip_quotes(s)
                if len(s.split()) >= 3:
                    s_out.append(s)
        n_out.discard(None)
        sents.append(s_out)
        names.append(n_out)
    return sents, names


def candidate_hits(sentences, candidates, max_n=GROUNDING['max_name_words']):
    """For each sentence, the set of candidate names it contains (case-insensitive word n-grams)."""
    out = []
    for s in sentences:
        w = normalize_text_words(s)
        hits = set()
        for i in range(len(w)):
            g = w[i]
            if g in candidates:
                hits.add(g)
            for n in range(2, max_n + 1):
                if i + n > len(w):
                    break
                g = g + ' ' + w[i + n - 1]
                if g in candidates:
                    hits.add(g)
        out.append(frozenset(hits))
    return out


# ----------------------------------------------------------------------------- reference

def reference_texts(campus, source='opinion'):
    """Fixed-composition reference: 40 pieces per campus and year from every other campus that has
    at least 40 in every reference year. Phrase counts only; nothing is scored for those campuses."""
    folder = (OPINION_DIR if source == 'opinion' else NEWS_DIR) / 'articles'
    lo, hi = GROUNDING['reference_years']
    k = GROUNDING['reference_per_campus_year']
    by_year = collections.defaultdict(list)
    used = []
    for cdir in sorted(folder.iterdir()):
        if cdir.name == campus or not cdir.is_dir():
            continue
        frames = {}
        for f in sorted(cdir.glob('*.parquet')):
            y = int(f.stem)
            if lo <= y <= hi:
                d = pd.read_parquet(f, columns=['article_id', 'body'])
                frames[y] = d[d.body.notna()]
        if any(len(frames.get(y, [])) < k for y in range(lo, hi + 1)):
            continue
        used.append(cdir.name)
        for y, d in frames.items():
            rng = np.random.default_rng(SEED + y)
            ids = d.article_id.sort_values().to_numpy()
            pick = set(rng.choice(ids, size=k, replace=False))
            by_year[y] += d[d.article_id.isin(pick)].body.tolist()
    return dict(by_year), used


def reference_doc_frequency(names, texts, max_n=GROUNDING['max_name_words']):
    """In how many reference texts each candidate name appears as a phrase."""
    names = set(names)
    df = collections.Counter()
    for t in texts:
        w = normalize_text_words(t)
        found = {g for n in range(1, max_n + 1) for i in range(len(w) - n + 1)
                 if (g := ' '.join(w[i:i + n])) in names}
        df.update(found)
    return df


# ----------------------------------------------------------------------------- stories

def story_clusters(news, names_by_article):
    """Group news articles into stories: within 14 days, near-duplicate text or two shared rare names."""
    from .cleaning import word_shingles, jaccard, minhash_signature
    from datasketch import MinHashLSH
    news = news.sort_values(['date', 'article_id']).reset_index(drop=True)
    ids = news.article_id.tolist()
    parent = {a: a for a in ids}

    def root(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = root(a), root(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    # rare names per campus-year
    rare = {}
    for y, g in news.groupby('year'):
        cnt = collections.Counter(n for a in g.article_id for n in names_by_article[a])
        cap = max(GROUNDING['story_rare_min'], int(GROUNDING['story_rare_share'] * len(g)))
        rare[y] = {n for n, c in cnt.items() if c <= cap}
    days = news.date.values.astype('datetime64[D]').astype(np.int64)
    by_name = collections.defaultdict(list)
    for i, (a, y) in enumerate(zip(news.article_id, news.year)):
        for n in names_by_article[a] & rare[y]:
            by_name[n].append(i)
    shared = collections.Counter()
    for n, idx in by_name.items():
        for j1 in range(len(idx)):
            for j2 in range(j1 + 1, len(idx)):
                i1, i2 = idx[j1], idx[j2]
                if days[i2] - days[i1] > GROUNDING['story_days']:
                    break
                shared[(i1, i2)] += 1
    for (i1, i2), c in shared.items():
        if c >= GROUNDING['story_shared_names']:
            union(ids[i1], ids[i2])
    # near-duplicate full texts
    texts = [' '.join(ps) for ps in news.kept_paragraphs]
    sh = [word_shingles(t) for t in texts]
    lsh = MinHashLSH(threshold=GROUNDING['story_dup_jaccard'], num_perm=128)
    sigs = [minhash_signature(s) for s in sh]
    for i, s in enumerate(sigs):
        lsh.insert(i, s)
    for i, s in enumerate(sigs):
        for j in lsh.query(s):
            if j > i and abs(days[j] - days[i]) <= GROUNDING['story_days'] and jaccard(sh[i], sh[j]) >= GROUNDING['story_dup_jaccard']:
                union(ids[i], ids[j])
    return {a: root(a) for a in ids}


def story_half(story_id):
    """A fixed 0/1 split of stories, from the hash of the story's earliest article ID."""
    return int(story_id[:8], 16) % 2


# ----------------------------------------------------------------------------- lists and scores

def list_window(year, first, last):
    """Three news years around `year`, shifted inward at the ends of the available news."""
    w = GROUNDING['list_window_years']
    lo = max(year - 1, first)
    hi = min(lo + w - 1, last)
    return hi - w + 1, hi


class Grounding:
    """Local-name lists and scores for one campus.

    Parameters fixed per campus: N, the number of news articles per half used for every list; the
    reference source ('opinion' primary, 'news' check); the news years that may be read."""

    def __init__(self, campus, df, sentences, names, story_of, ref_texts, news_years, n_per_half,
                 draws=GROUNDING['list_draws'], exclude=None, seed=SEED):
        self.campus = campus
        self.df = df
        self.news_years = news_years
        self.n = n_per_half
        self.draws = draws
        self.seed = seed
        self.exclude = {normalize_name(x) for x in (EXCLUDED_NAMES[campus] if exclude is None else exclude)} - {None}
        news = df[(df.desk == 'news') & df.year.between(*news_years)]
        self.news_names = {a: names[i] for i, a in zip(news.index, news.article_id)}
        self.news_year = dict(zip(news.article_id, news.year))
        self.half = {a: story_half(story_of[a]) for a in news.article_id}
        cnt = collections.Counter(n for s in self.news_names.values() for n in s)
        self.candidates = {n for n, c in cnt.items() if c >= GROUNDING['list_min_docs'] and n not in self.exclude
                           and re.search(r'[a-z]{3}', n)}
        self.ref_df = {y: reference_doc_frequency(self.candidates, t) for y, t in ref_texts.items()}
        self.ref_n = {y: len(t) for y, t in ref_texts.items()}
        self.sentences = sentences
        self._hits = None
        self.lists = {}

    def pool(self, year, half):
        lo, hi = list_window(year, *self.news_years)
        return sorted(a for a, y in self.news_year.items() if lo <= y <= hi and self.half[a] == half)

    def build_list(self, year, half, draw, n=None, pool_size=None):
        """Local names for a year from N news articles of one half, drawn at random (draw = 0..19).

        `pool_size` draws the N articles from a random sub-pool of that size (sampling-fraction test)."""
        n = n or self.n
        pool = self.pool(year, half)
        rng = np.random.default_rng([self.seed, year, half, draw, n, pool_size or 0])
        if pool_size and pool_size < len(pool):
            pool = list(rng.choice(pool, size=pool_size, replace=False))
        chosen = rng.choice(pool, size=min(n, len(pool)), replace=False) if len(pool) > n else pool
        cnt = collections.Counter(nm for a in chosen for nm in self.news_names[a])
        lo, hi = list_window(year, *self.news_years)
        ref_n = sum(self.ref_n.get(y, 0) for y in range(lo, hi + 1))
        m = len(chosen)
        out = set()
        for nm, c in cnt.items():
            if c < GROUNDING['list_min_docs'] or nm not in self.candidates:
                continue
            r = sum(self.ref_df[y].get(nm, 0) for y in range(lo, hi + 1))
            if c / m >= GROUNDING['list_distinct_ratio'] * (r + 0.5) / ref_n:
                out.add(nm)
        return frozenset(out), m, len(pool)

    def build_all(self, years, n=None, pool_size=None, draws=None):
        draws = draws or self.draws
        lists, used = {}, {}
        for y in years:
            for h in (0, 1):
                for d in range(draws):
                    lists[(y, h, d)], used[(y, h)], _ = self.build_list(y, h, d, n, pool_size)
        return lists, used

    def hits(self):
        if self._hits is None:
            self._hits = [candidate_hits(s, self.candidates) for s in self.sentences]
        return self._hits

    def score(self, idx, lists, draws=None):
        """Mean qualifying-sentence count over draws (and over both halves for opinion) per article."""
        guard(self.campus, self.df.loc[idx])
        draws = draws or self.draws
        hits = self.hits()
        desk = self.df.desk.to_numpy()
        year = self.df.year.to_numpy()
        aid = self.df.article_id.to_numpy()
        out = np.full(len(idx), np.nan)
        for k, i in enumerate(idx):
            hs = [s for s in hits[i] if s]
            if desk[i] == 'news' and aid[i] in self.half:
                halves = [1 - self.half[aid[i]]]
            else:
                halves = [0, 1]
            vals = []
            for h in halves:
                for d in range(draws):
                    L = lists.get((year[i], h, d))
                    if L is not None:
                        vals.append(sum(1 for s in hs if not s.isdisjoint(L)))
            if vals:
                out[k] = float(np.mean(vals))
        return out


def guard(campus, df):
    """Refuse post-2021 scores for held-out campuses before the frozen run."""
    if campus in HELD_OUT and os.environ.get('CW_FROZEN_RUN') != '1' and (df.date >= '2022-01-01').any():
        raise RuntimeError(f'{campus} is held out: no post-2021 scores before the frozen run')
