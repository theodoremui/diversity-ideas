"""Build (and cache) one campus's cleaned corpus, sentences, stories and grounding object.

`last_year` bounds what is read: 2021 for held-out campuses before the freeze. The cache file holds
derived text features and stays under data/derived/, which Git ignores.
"""
import pickle
import time

from .corpus import DERIVED
from .grounding import Grounding, article_sentences, load_campus, load_spacy_cache, reference_texts, story_clusters
from .settings import HELD_OUT

CACHE = DERIVED / 'cache'


def campus_parts(campus, last_year, ref_source='opinion', refresh=False):
    if campus in HELD_OUT and last_year > 2021:
        import os
        assert os.environ.get('CW_FROZEN_RUN') == '1', f'{campus} is held out: read only to 2021 before the freeze'
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f'{campus}_to{last_year}.pkl'
    if path.exists() and not refresh:
        parts = pickle.load(open(path, 'rb'))
    else:
        t0 = time.time()
        df = load_campus(campus, 2015, last_year)
        cache = load_spacy_cache(campus)
        sents, names = article_sentences(df, cache)
        del cache
        news = df[df.desk == 'news']
        story_of = story_clusters(news, {a: names[i] for i, a in zip(news.index, news.article_id)})
        df['n_sent'] = [len(s) for s in sents]
        parts = dict(df=df, sents=sents, names=names, story_of=story_of, seconds=round(time.time() - t0))
        pickle.dump(parts, open(path, 'wb'))
    if ('ref', ref_source) not in parts:
        parts[('ref', ref_source)] = reference_texts(campus, ref_source)
        pickle.dump(parts, open(path, 'wb'))
    return parts


def campus_grounding(campus, last_year, n_per_half=None, ref_source='opinion'):
    parts = campus_parts(campus, last_year, ref_source)
    ref, used = parts[('ref', ref_source)]
    G = Grounding(campus, parts['df'], parts['sents'], parts['names'], parts['story_of'], ref, (2015, last_year),
                  n_per_half=n_per_half)
    return G, parts
