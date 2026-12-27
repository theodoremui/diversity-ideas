"""Grounding (plan Section 5.1), version 8: documented local reference.

Version 7 changed the development notebook's first version (Parts 3.5 to 3.7) in six ways, all kept:

* names come from spaCy alone (GLiNER is a Cornell-only check);
* the reference is a fixed composition, 40 opinion pieces per campus and year from every other campus
  with at least 40 in every year, and a version uses other campuses' news instead;
* columns are scored by case-insensitive matching of list names in the text, not by the entity model;
* lists are averaged over 20 random draws;
* news is cross-fitted by story (near-duplicate text or shared rare names within 14 days);
* quoted speech is removed from the news text that is scored.

Version 8 adds the changes fixed in the first freeze:

* lists are built from the same number of news *stories* in every window (all articles of a drawn story
  enter together), and a name must appear in at least three distinct stories of the draw;
* a local language model labels each list name as campus, town, state or national, and the primary list
  keeps campus and town names (the state tier is reported on its own);
* the reference texts are cleaned of page text exactly as scored texts are;
* quoted speech is removed from news paragraphs as a whole, so a quotation that runs across two
  sentences is removed whole;
* news from city, state and election beats is flagged by a label rule fixed on pre-2022 pages;
* a symmetric cross-fit for opinion (lists that leave out the news stories a piece shares two or more
  rare names with within 14 days) is available as a reported version.

Nothing here may compute a post-2021 score for a held-out campus before the frozen run: `guard` refuses
unless the environment variable CW_FROZEN_RUN=1 is set by that run.
"""
import collections
import hashlib
import json
import os
import pickle
import re
import unicodedata

import numpy as np
import pandas as pd

from .article_cleaning import tag_tail, find_repeated_paragraphs, clean_article, resolve_writer
from .archive_corpus import NEWS_DIR, OPINION_DIR, DERIVED, load_desk, drop_reuploads, semester_of
from .study_settings import SEED, OPINION_GENRES, HELD_OUT, DEVELOPMENT_CAMPUS, RELEASE_DATE

GROUNDING = dict(
    list_window_years=3,
    list_min_stories=3,         # a name must appear in at least three distinct stories of the draw
    list_distinct_ratio=4.0,    # and be at least four times as frequent there as in the reference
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
    beat_label_min_share=0.02,  # a subsection label sets the news beat only if used this often every year
    beat_label_years=(2016, 2021),
)

PRIMARY_TIERS = ('campus', 'town')
STATE_TIERS = ('state',)
TIER_LABELS = ('campus', 'town', 'state', 'national', 'not_a_name')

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

# News beats outside the campus (city, state, elections). A subsection label is used only if, on pre-2022
# pages, the paper applied it to at least 2 percent of its news in every year from 2016 to 2021; a label
# applied only now and then would remove a different share of city news in different years. Fixed by
# `beat_label_rule` on the Dec 20 news snapshot (c5823806): Cornell's City and Elections labels cover about
# 1 percent of news before 2022 and fail the rule, Dartmouth's crawl has no labels, Penn's Philadelphia and
# Politics labels and UT Austin's City and State labels pass. UT Austin's Crime label (1 to 3 percent)
# fails and stays in.
NON_CAMPUS_LABELS = re.compile(r'^(city|state|elections?|politics|philadelphia|austin|ithaca|hanover|local|metro)$', re.I)
NEWS_BEAT_EXCLUDE = {
    'cornell': (),
    'dartmouth': (),
    'upenn': ('Philadelphia', 'Politics'),
    'utaustin': ('City', 'State'),
    'ucsd': (),
}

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
    """Remove quoted speech (curly or straight double quotes) from one piece of text (version 7 rule)."""
    return QUOTE_SPAN.sub(' ', text)


def quote_spans(paragraph):
    """Character spans of quoted speech in a whole paragraph.

    Curly quotes open with “ and close with ”; straight double quotes alternate. A quotation that opens
    and is not closed in the paragraph runs to its end, as newspapers write a quote that continues into
    the next paragraph. Single quotes are not treated as quotation marks, since they also mark class
    years ('25) and quotes inside quotes."""
    spans, start, kind = [], None, None
    for i, ch in enumerate(paragraph):
        if start is None:
            if ch == '“' or ch == '"':
                start, kind = i, ch
        elif (kind == '“' and ch == '”') or (kind == '"' and ch == '"'):
            spans.append((start, i + 1))
            start, kind = None, None
    if start is not None:
        spans.append((start, len(paragraph)))
    return spans


def remove_spans(paragraph, a, b, spans):
    """The text of paragraph[a:b] with every character inside a quoted span replaced by a space."""
    chars = list(paragraph[a:b])
    for s, e in spans:
        for k in range(max(s, a), min(e, b)):
            chars[k - a] = ' '
    return re.sub(r'\s+', ' ', ''.join(chars)).strip()


def text_key(text):
    return hashlib.sha1(text.encode('utf8')).hexdigest()[:20]


def spacy_cache_path(campus):
    if campus == DEVELOPMENT_CAMPUS:
        return DERIVED / 'cornell_dev' / 'cache_en_core_web_trf.pkl'
    return DERIVED / 'heldout' / campus / 'cache_en_core_web_trf.pkl'


def load_spacy_cache(campus):
    return pickle.load(open(spacy_cache_path(campus), 'rb'))


# ----------------------------------------------------------------------------- the campus corpus

def beat_label_rule(campus, min_share=GROUNDING['beat_label_min_share'], years=GROUNDING['beat_label_years']):
    """Which off-campus subsection labels (city, state, elections) a paper applied steadily before 2022.

    Reads only the subsection label and year of each pre-2022 news article (format counts). A label is
    returned if it names an off-campus beat and covers at least `min_share` of the paper's news in every
    year of `years`."""
    frames = []
    for f in sorted((NEWS_DIR / 'articles' / campus).glob('*.parquet')):
        if years[0] <= int(f.stem) <= years[1]:
            frames.append(pd.read_parquet(f, columns=['subsection', 'year']))
    d = pd.concat(frames)
    share = pd.crosstab(d.year, d.subsection.fillna('(none)'), normalize='index')
    return tuple(sorted(lab for lab in share.columns
                        if NON_CAMPUS_LABELS.match(lab) and (share[lab] >= min_share).all()))


SATIRE_RULE = re.compile(r'satire|humor|humour|parody', re.I)
EDITORIAL_BYLINE = re.compile(r'editorial board|editorial staff|editorial|the editors\b|^editors?$|opinion board', re.I)
LETTER_RULE = re.compile(r'^(letters?|open letter)\b|letters? to the editor|^letter:', re.I)


def opinion_tier(genre, title, authors, url):
    """The tier of one opinion piece by fixed rules (plan Section 5.3).

    Satire and humor are excluded; letters to the editor and open letters, and board editorials, are tiers
    reported on their own; everything else (columns, guest essays, op-eds, viewpoints) is the scored
    sample. Bylines, titles and URLs decide first, because site genre labels change with templates; the
    collector's genre label decides only when they say nothing."""
    by = ' '.join(authors)
    if SATIRE_RULE.search(url or '') or genre == 'satire':
        return 'satire'
    if LETTER_RULE.search(title or '') or LETTER_RULE.search(by) or genre in ('letter', 'open_letter'):
        return 'letter'
    if EDITORIAL_BYLINE.search(by) or genre == 'editorial':
        return 'editorial'
    return 'column'


URL_MONTH = re.compile(r'/(20\d\d)/(\d\d)/')


def straddles_release(df):
    """True for pieces whose URL month and published date fall on opposite sides of the release month.

    Added on Dec 22 after the data audit (scripts/09_collapse_wild/audit_data.py): nine pieces at the four
    paper campuses carry a published date on one side of December 2022 and a URL month on the other, so
    their period is unknown. They are dropped by this rule, which uses no outcome."""
    url = df.canonical_url.fillna(df.original_url).fillna('').str.extract(URL_MONTH)
    url_month = pd.to_datetime(url[0] + '-' + url[1] + '-01', errors='coerce')
    cut = pd.Timestamp(RELEASE_DATE).normalize() + pd.offsets.MonthBegin(1)   # 2022-12-01
    return (url_month.notna() & df.date.notna() & ((url_month < cut) != (df.date < cut))).to_numpy()


def load_campus(campus, first_year=2015, last_year=2026, opinion_first_year=2016):
    """Both desks for one campus, re-uploads dropped, cross-desk copies kept only as opinion, cleaned.

    News starts a year before opinion, because the 2016 list window starts in 2015 (as in the notebook).
    `beat` is False for news from the off-campus beats in NEWS_BEAT_EXCLUDE; those articles still help
    build the lists but leave the scored news side."""
    news = drop_reuploads(load_desk(NEWS_DIR, 'news', campus, first_year, last_year))
    opinion = drop_reuploads(load_desk(OPINION_DIR, 'opinion', campus, max(first_year, opinion_first_year), last_year))
    news = news[~news.article_id.isin(set(opinion.article_id))]
    url = news.canonical_url.fillna(news.original_url).fillna('')
    desk_rule = url.str.contains(NON_NEWS_DESK) | news.subsection.str.contains(NON_NEWS_DESK)
    news = news[~desk_rule]
    df = pd.concat([opinion, news], ignore_index=True)
    df = df[df.date.notna()]
    df = df[~straddles_release(df)].reset_index(drop=True)
    df['beat'] = ~((df.desk == 'news') & df.subsection.isin(NEWS_BEAT_EXCLUDE.get(campus, ())))
    url = df.canonical_url.fillna(df.original_url).fillna('')
    df['tier'] = ['news' if d == 'news' else opinion_tier(g, t, a, u)
                  for d, g, t, a, u in zip(df.desk, df.genre, df.title, df.authors, url)]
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


def article_sentences(df, cache, strip_news_quotes=True, strip_opinion_quotes=False):
    """For each article: its scored sentences (text) and the set of entity names in it.

    Quoted speech is removed from news paragraphs before sentences are scored (plan Section 5.1), at the
    level of the whole paragraph. The entity names used to build lists keep quotes, since a name a source
    said aloud is documented. `strip_opinion_quotes` gives the reported version that also removes quoted
    speech from opinion."""
    sents, names = [], []
    for desk, ps in zip(df.desk, df.kept_paragraphs):
        strip = strip_news_quotes if desk == 'news' else strip_opinion_quotes
        s_out, n_out = [], set()
        for p in ps:
            res = cache.get(text_key(p))
            if res is None:
                raise KeyError('paragraph missing from the spaCy cache; rerun extract_entities.py')
            spans = quote_spans(p) if strip else []
            for a, b, ents in res:
                n_out |= {normalize_name(e) for e, _ in ents}
                s = remove_spans(p, a, b, spans) if spans else p[a:b].strip()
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

def _clean_desk_texts(campus, source, lo, hi):
    """Every piece of one desk at one campus in [lo, hi], cleaned of page text exactly as scored texts are.

    Repeated paragraphs are found over all of the desk's pieces in those years, so a columnist's standing
    bio is caught even though only a few of their pieces enter the reference sample. Returns
    {year: DataFrame(article_id, text)}."""
    folder = OPINION_DIR if source == 'opinion' else NEWS_DIR
    desk = 'opinion' if source == 'opinion' else 'news'
    df = drop_reuploads(load_desk(folder, desk, campus, lo, hi))
    df = df[df.date.notna()].reset_index(drop=True)
    tails = df.paragraphs.map(tag_tail)
    par = [(aid, p) for aid, ps in zip(df.article_id, df.paragraphs) for p in ps]
    groups, repeated = find_repeated_paragraphs([p for _, p in par], [a for a, _ in par])
    rep = collections.defaultdict(list)
    for (aid, _), g in zip(par, groups):
        rep[aid].append(g in repeated)
    kept = [clean_article(ps, rep.get(aid, [False] * len(ps)), tl)[0]
            for aid, ps, tl in zip(df.article_id, df.paragraphs, tails)]
    df['text'] = ['\n'.join(k) for k in kept]
    return {int(y): g[['article_id', 'text']] for y, g in df.groupby('year')}


# The reference pool, frozen at the first freeze (Dec 23): the campuses that passed the 40-per-year rule in
# the pinned snapshots. A campus collected later (for example a candidate held-out campus's news) is scored
# against this pool but never joins it, so the lists of the campuses already frozen cannot change.
REFERENCE_POOL = {
    'opinion': ('cornell', 'dartmouth', 'swarthmore', 'ucdavis', 'ucr', 'ucsb', 'ucsd', 'uoregon', 'upenn',
                'utaustin'),
    'news': ('cornell', 'dartmouth', 'ucsd', 'upenn', 'utaustin'),
}


def reference_texts(campus, source='opinion', refresh=False):
    """Fixed-composition reference: 40 pieces per campus and year from every other campus that has at
    least 40 in every reference year, cleaned of page text. Phrase counts only; nothing is scored for
    those campuses. The draw of pieces is the version 7 draw (same seed, same pool of pieces with a
    body), so only the cleaning changed. Cached per campus and source."""
    cache_dir = DERIVED / 'cache' / 'reference'
    cache_dir.mkdir(parents=True, exist_ok=True)
    folder = (OPINION_DIR if source == 'opinion' else NEWS_DIR) / 'articles'
    lo, hi = GROUNDING['reference_years']
    k = GROUNDING['reference_per_campus_year']
    by_year = collections.defaultdict(list)
    used = []
    for cdir in sorted(folder.iterdir()):
        if cdir.name == campus or not cdir.is_dir() or cdir.name not in REFERENCE_POOL[source]:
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
        path = cache_dir / f'{source}_{cdir.name}.pkl'
        if path.exists() and not refresh:
            picked = pickle.load(open(path, 'rb'))
        else:
            clean = _clean_desk_texts(cdir.name, source, lo, hi)
            picked = {}
            for y, d in frames.items():
                rng = np.random.default_rng(SEED + y)
                ids = d.article_id.sort_values().to_numpy()
                pick = set(rng.choice(ids, size=k, replace=False))
                c = clean.get(y)
                picked[y] = c[c.article_id.isin(pick)].text.tolist() if c is not None else []
            pickle.dump(picked, open(path, 'wb'))
        for y, texts in picked.items():
            by_year[y] += texts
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

def rare_names_by_year(news, names_by_article):
    """Names carried by at most 1 percent (and at least 3) of a campus's news articles in a year."""
    rare = {}
    for y, g in news.groupby('year'):
        cnt = collections.Counter(n for a in g.article_id for n in names_by_article[a])
        cap = max(GROUNDING['story_rare_min'], int(GROUNDING['story_rare_share'] * len(g)))
        rare[y] = {n for n, c in cnt.items() if c <= cap}
    return rare


def story_clusters(news, names_by_article):
    """Group news articles into stories: within 14 days, near-duplicate text or two shared rare names."""
    from .article_cleaning import word_shingles, jaccard, minhash_signature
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

    rare = rare_names_by_year(news, names_by_article)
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


# ----------------------------------------------------------------------------- tiers

def tier_path(campus):
    return DERIVED / 'lists' / f'{campus}_name_tiers.jsonl'


def load_tiers(campus):
    """Tier labels from the local labeller: {name: 'campus' | 'town' | 'state' | 'national' | 'not_a_name'}."""
    path = tier_path(campus)
    if not path.exists():
        return {}
    out = {}
    for line in path.read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            out[r['name']] = r['tier']
    return out


# ----------------------------------------------------------------------------- lists and scores

def list_window(year, first, last):
    """Three news years around `year`, shifted inward at the ends of the available news."""
    w = GROUNDING['list_window_years']
    lo = max(year - 1, first)
    hi = min(lo + w - 1, last)
    return hi - w + 1, hi


class Grounding:
    """Local-name lists and scores for one campus.

    Fixed per campus: N, the number of news stories per half used for every list (set by the thinnest
    window); the reference source ('opinion' primary, 'news' check); the news years that may be read;
    and the tier labels. A story belongs to the year of its first article."""

    def __init__(self, campus, df, sentences, names, story_of, ref_texts, news_years, n_stories,
                 draws=GROUNDING['list_draws'], exclude=None, seed=SEED, tiers=None):
        self.campus = campus
        self.df = df
        self.news_years = news_years
        self.n = n_stories
        self.draws = draws
        self.seed = seed
        self.tiers = tiers if tiers is not None else {}
        self.exclude = {normalize_name(x) for x in (EXCLUDED_NAMES[campus] if exclude is None else exclude)} - {None}
        news = df[(df.desk == 'news') & df.year.between(*news_years)]
        self.news_names = {a: names[i] for i, a in zip(news.index, news.article_id)}
        self.news_year = dict(zip(news.article_id, news.year))
        self.story_of = {a: story_of[a] for a in news.article_id}
        # one record per story: its year (first article), half and the names any of its articles carries
        ordered = news.sort_values(['date', 'article_id'])
        self.story_year = ordered.groupby(ordered.article_id.map(self.story_of)).year.first().to_dict()
        self.story_names = collections.defaultdict(set)
        for a, s in self.story_of.items():
            self.story_names[s] |= self.news_names[a]
        self.story_names = {s: frozenset(v) for s, v in self.story_names.items()}
        self.half = {a: story_half(s) for a, s in self.story_of.items()}
        cnt = collections.Counter(n for v in self.story_names.values() for n in v)
        self.candidates = {n for n, c in cnt.items() if c >= GROUNDING['list_min_stories'] and n not in self.exclude
                           and re.search(r'[a-z]{3}', n)}
        self.ref_df = {y: reference_doc_frequency(self.candidates, t) for y, t in ref_texts.items()}
        self.ref_n = {y: len(t) for y, t in ref_texts.items()}
        self.sentences = sentences
        self._hits = None
        self.support = {}

    def pool(self, year, half):
        """Story IDs of one half whose first article falls in the year's three-year window."""
        lo, hi = list_window(year, *self.news_years)
        return sorted(s for s, y in self.story_year.items() if lo <= y <= hi and story_half(s) == half)

    def thinnest(self, years):
        """N: the number of stories in the thinnest half-window over `years`."""
        return min(len(self.pool(y, h)) for y in years for h in (0, 1))

    def _ref_year(self, y):
        """The reference year used for a list year: itself, or the nearest year the reference holds (the
        reference starts in 2015, and held-out lists for 2014 reach back to 2013)."""
        years = sorted(self.ref_n)
        return min(max(y, years[0]), years[-1])

    def _ref_rate(self, year):
        lo, hi = list_window(year, *self.news_years)
        ref_n = sum(self.ref_n.get(self._ref_year(y), 0) for y in range(lo, hi + 1))
        return lo, hi, ref_n

    def _passes(self, nm, c, m, lo, hi, ref_n):
        r = sum(self.ref_df[self._ref_year(y)].get(nm, 0) for y in range(lo, hi + 1))
        return c >= GROUNDING['list_min_stories'] and c / m >= GROUNDING['list_distinct_ratio'] * (r + 0.5) / ref_n

    def build_list(self, year, half, draw, n=None, pool_size=None, keep_support=False):
        """Local names for a year from N stories of one half, drawn at random (draw = 0..19).

        A name counts once per story however many of the story's articles carry it. It is local if it is
        in at least three of the drawn stories and its share of drawn stories is at least four times its
        share of reference pieces. `pool_size` draws the N stories from a random sub-pool of that size
        (the sampling-fraction test). Returns (names, stories used, pool size)."""
        n = n or self.n
        pool = self.pool(year, half)
        rng = np.random.default_rng([self.seed, year, half, draw, n, pool_size or 0])
        if pool_size and pool_size < len(pool):
            pool = list(rng.choice(pool, size=pool_size, replace=False))
        chosen = list(rng.choice(pool, size=n, replace=False)) if len(pool) > n else list(pool)
        cnt = collections.Counter(nm for s in chosen for nm in self.story_names[s])
        lo, hi, ref_n = self._ref_rate(year)
        m = len(chosen)
        out = frozenset(nm for nm, c in cnt.items() if nm in self.candidates and self._passes(nm, c, m, lo, hi, ref_n))
        if keep_support:
            self.support[(year, half, draw)] = (set(chosen), m, {nm: cnt[nm] for nm in out})
        return out, m, len(pool)

    def build_all(self, years, n=None, pool_size=None, draws=None, keep_support=False):
        draws = draws or self.draws
        lists, used = {}, {}
        for y in years:
            for h in (0, 1):
                for d in range(draws):
                    lists[(y, h, d)], used[(y, h)], _ = self.build_list(y, h, d, n, pool_size, keep_support)
        return lists, used

    def tiered(self, lists, tiers=PRIMARY_TIERS):
        """The same lists restricted to names the labeller put in the given tiers.

        Names the labeller has not seen raise an error, so a missing label cannot silently change a list."""
        if not self.tiers:
            raise RuntimeError(f'no tier labels for {self.campus}; run scripts/09_collapse_wild/label_names.py')
        missing = {n for L in lists.values() for n in L if n not in self.tiers}
        if missing:
            raise RuntimeError(f'{len(missing)} list names have no tier label; rerun label_names.py')
        keep = {n for n, t in self.tiers.items() if t in tiers}
        return {k: L & keep for k, L in lists.items()}

    def hits(self):
        if self._hits is None:
            self._hits = [candidate_hits(s, self.candidates) for s in self.sentences]
        return self._hits

    def score(self, idx, lists, draws=None, distinct=False):
        """Mean qualifying-sentence count over draws (and over both halves for opinion) per article.

        With distinct=True it is instead the number of distinct list names in the article's scored
        sentences: the unit the plan switches to when the perturbation-triggered unit rule fires
        (proposal 5.3; perturb.unit_rule), used with word count as exposure."""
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
                        if distinct:
                            vals.append(len(set().union(*hs) & L) if hs else 0)
                        else:
                            vals.append(sum(1 for s in hs if not s.isdisjoint(L)))
            if vals:
                out[k] = float(np.mean(vals))
        return out

    # ------------------------------------------------------------------------- symmetric cross-fit

    def linked_stories(self, idx, names, rare):
        """For each opinion piece, the news stories within 14 days that share two or more rare names with it.

        `rare` is rare_names_by_year over the campus's news, the same rule that groups news into stories."""
        day = dict(zip(self.df.article_id, self.df.date.values.astype('datetime64[D]').astype(np.int64)))
        by_name = collections.defaultdict(list)
        for a in self.story_of:
            for n in self.news_names[a] & rare.get(self.news_year[a], set()):
                by_name[n].append(a)
        aid = self.df.article_id.to_numpy()
        year = self.df.year.to_numpy()
        out = {}
        for i in idx:
            a, y = aid[i], year[i]
            shared = collections.Counter()
            for n in names[i] & rare.get(y, set()):
                for b in by_name.get(n, ()):
                    if abs(day[b] - day[a]) <= GROUNDING['story_days']:
                        shared[self.story_of[b]] += 1
            out[i] = {s for s, c in shared.items() if c >= GROUNDING['story_shared_names']}
        return out

    def score_xfit(self, idx, lists, linked, draws=None):
        """Opinion scores with each list rebuilt without the news stories the piece is linked to.

        A list name survives for a piece if, after its linked stories are taken out of the draw, it still
        appears in three stories and still passes the frequency test. Only names that occur in the piece
        can change its score, so only those are rechecked. Needs lists built with keep_support=True."""
        guard(self.campus, self.df.loc[idx])
        draws = draws or self.draws
        hits = self.hits()
        year = self.df.year.to_numpy()
        out = np.full(len(idx), np.nan)
        for k, i in enumerate(idx):
            hs = [s for s in hits[i] if s]
            present = set().union(*hs) if hs else set()
            link = linked.get(i, set())
            vals = []
            for h in (0, 1):
                for d in range(draws):
                    key = (year[i], h, d)
                    L = lists.get(key)
                    if L is None:
                        continue
                    chosen, m, cnt = self.support[key]
                    drop = link & chosen
                    if drop:
                        lo, hi, ref_n = self._ref_rate(year[i])
                        lost = set()
                        for nm in present & L:
                            c2 = cnt.get(nm, 0) - sum(1 for s in drop if nm in self.story_names[s])
                            if not self._passes(nm, c2, m - len(drop), lo, hi, ref_n):
                                lost.add(nm)
                        L = L - lost
                    vals.append(sum(1 for s in hs if not s.isdisjoint(L)))
            if vals:
                out[k] = float(np.mean(vals))
        return out


def consensus_list(lists, year, share=0.5):
    """Names in at least `share` of a year's lists (both halves, all draws): one list for uses that need a
    single list, such as the writer's notes of Study 2."""
    keys = [k for k in lists if k[0] == year]
    cnt = collections.Counter(n for k in keys for n in lists[k])
    return sorted(n for n, c in cnt.items() if c >= share * len(keys))


def guard(campus, df):
    """Refuse post-2021 scores for held-out campuses before the frozen run."""
    if campus in HELD_OUT and os.environ.get('CW_FROZEN_RUN') != '1' and (df.date >= '2022-01-01').any():
        raise RuntimeError(f'{campus} is held out: no post-2021 scores before the frozen run')
