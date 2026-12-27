"""Build (and cache) one campus's cleaned corpus, sentences, stories and grounding objects (version 8).

`last_year` bounds what is read: 2021 for held-out campuses before the frozen run, which sets the
environment variable CW_FROZEN_RUN=1. The cache files hold derived text features and stay under
data/derived/, which Git ignores.
"""
import os
import pickle
import time

from . import topics as T
from .archive_corpus import DERIVED
from .local_grounding import (Grounding, article_sentences, load_campus, load_spacy_cache, load_tiers,
                        rare_names_by_year, reference_texts, story_clusters)
from .study_settings import HELD_OUT, NEWS_FIRST_YEAR, STUDY_START

CACHE = DERIVED / 'cache'


def check_years(campus, last_year):
    """Held-out campuses may be read only to 2021 before the frozen run."""
    if campus in HELD_OUT and last_year > 2021 and os.environ.get('CW_FROZEN_RUN') != '1':
        raise RuntimeError(f'{campus} is held out: read only to 2021 before the frozen run')


def parts(campus, last_year, refresh=False):
    """The cleaned corpus, sentences under both quote rules, entity names and news stories, cached.

    News is read from the year before the campus's first study year, because the first list window
    reaches back one year."""
    check_years(campus, last_year)
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f'{campus}_to{last_year}_v8.pkl'
    if path.exists() and not refresh:
        return pickle.load(open(path, 'rb'))
    t0 = time.time()
    df = load_campus(campus, NEWS_FIRST_YEAR[campus], last_year, opinion_first_year=STUDY_START[campus])
    cache = load_spacy_cache(campus)
    sents, names = article_sentences(df, cache)
    op = (df.desk == 'opinion').to_numpy()
    sents_opq, _ = article_sentences(df[op], cache, strip_opinion_quotes=True)
    ents = [T.entity_strings(ps, cache) for ps in df.kept_paragraphs]
    del cache
    news = df[df.desk == 'news']
    names_by = {a: names[i] for i, a in zip(news.index, news.article_id)}
    story_of = story_clusters(news, names_by)
    df['n_sent'] = [len(s) for s in sents]
    out = dict(df=df.drop(columns=['paragraphs']), sents=sents, names=names,
               sents_opq=dict(zip(df.index[op], sents_opq)), ents=ents, story_of=story_of,
               rare=rare_names_by_year(news, names_by), seconds=round(time.time() - t0))
    pickle.dump(out, open(path, 'wb'))
    return out


def record_sentences(campus, last_year, p, refresh=False):
    """Sentences for novelty's record: opinion as scored, news with quoted speech kept (plan Section 5.2:
    a column that restates what a source told the paper adds nothing new). Cached beside the parts."""
    check_years(campus, last_year)
    path = CACHE / f'{campus}_to{last_year}_v8_record.pkl'
    if path.exists() and not refresh:
        return pickle.load(open(path, 'rb'))
    df = p['df']
    news = (df.desk == 'news').to_numpy()
    full, _ = article_sentences(df[news], load_spacy_cache(campus), strip_news_quotes=False)
    by_row = dict(zip(df.index[news], full))
    out = [by_row.get(i, s) for i, s in enumerate(p['sents'])]
    pickle.dump(out, open(path, 'wb'))
    return out


def groundings(campus, last_year, p, sources=('opinion', 'news')):
    """One Grounding per reference source, sharing N, the thinnest half-window in the study years."""
    years = list(range(STUDY_START[campus], last_year + 1))
    tiers = load_tiers(campus)
    out = {}
    for src in sources:
        ref, used = reference_texts(campus, src)
        G = Grounding(campus, p['df'], p['sents'], p['names'], p['story_of'], ref,
                      (NEWS_FIRST_YEAR[campus], last_year), n_stories=None, tiers=tiers)
        out[src] = (G, used)
    n = out[sources[0]][0].thinnest(years)
    for G, _ in out.values():
        G.n = n
    return out, years, n
