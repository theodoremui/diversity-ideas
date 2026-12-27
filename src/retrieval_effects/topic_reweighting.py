"""Topics with names masked, and the reweighting of news to opinion's pre-2022 topic mix (plan Section 5.1).

Each piece is described by the title and the first 200 words of the writer's own text, with every name
masked: the names the entity model found in the piece and any phrase matching, case-insensitively, a
candidate name from the campus's news. The masked text is embedded with all-MiniLM-L6-v2, used as it is,
and assigned to one of 20 clusters whose centres are fit by k-means on the campus's pre-2022 pieces only.
Nothing is trained: the centres are averages of pretrained embeddings.

The news side of Design 1 is then reweighted within each campus so that its topic mix in every semester
matches opinion's pre-2022 mix. Reweighting the comparison series is safe, because AI use in opinion cannot
change it, and it keeps a semester in which news turned to crisis coverage from moving the comparison by
itself.

Held-out text after 2021 is embedded only in the frozen run (environment variable CW_FROZEN_RUN=1).
"""
import os
from pathlib import Path

import numpy as np
import pandas as pd

from .archive_corpus import DERIVED
from .local_grounding import GROUNDING, normalize_text_words, text_key
from .study_settings import HELD_OUT, SEED

TOPICS = dict(model='sentence-transformers/all-MiniLM-L6-v2', words=200, k=20, fit_before='2022-01-01', batch=64)
MASK = 'someone'   # a plain word, so the embedding sees an ordinary sentence


def masked_input(title, kept_paragraphs, entity_strings, candidates, n_words=TOPICS['words'],
                 max_n=GROUNDING['max_name_words']):
    """Title plus the first n_words of the writer's text, lowercased, with every name replaced by one word.

    A run of words is masked if it matches an entity string the model found in the piece or a candidate
    name from the campus's news; the longest match wins, and a masked run becomes a single word."""
    words = normalize_text_words(f"{title or ''}. {' '.join(' '.join(kept_paragraphs).split()[:n_words])}")
    ents = {' '.join(normalize_text_words(e)) for e in entity_strings}
    ents.discard('')
    out, i = [], 0
    while i < len(words):
        for n in range(min(max_n, len(words) - i), 0, -1):
            g = ' '.join(words[i:i + n])
            if g in ents or g in candidates:
                if not out or out[-1] != MASK:
                    out.append(MASK)
                i += n
                break
        else:
            out.append(words[i])
            i += 1
    return ' '.join(out)


def entity_strings(kept_paragraphs, cache):
    """Every entity string the spaCy cache holds for an article's kept paragraphs."""
    out = set()
    for p in kept_paragraphs:
        for _, _, ents in cache.get(text_key(p), ()):
            out |= {e for e, _ in ents}
    return out


def embedder():
    """The sentence encoder, loaded offline on the CPU (the GPU is kept for the generation jobs)."""
    if Path('/Volumes/TheodoreMui/hf_cache').exists():
        os.environ['HF_HOME'] = '/Volumes/TheodoreMui/hf_cache'
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['TRANSFORMERS_OFFLINE'] = '1'
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(TOPICS['model'], device='cpu')


def embed_campus(campus, df, cache, candidates, refresh=False):
    """Unit-length embeddings of every piece in df, cached by article ID under data/derived/."""
    if campus in HELD_OUT and os.environ.get('CW_FROZEN_RUN') != '1' and (df.date >= '2022-01-01').any():
        raise RuntimeError(f'{campus} is held out: no post-2021 embeddings before the frozen run')
    path = DERIVED / 'cache' / f'embeddings_{campus}.npz'
    have = {}
    if path.exists() and not refresh:
        z = np.load(path, allow_pickle=True)
        have = dict(zip(z['article_id'], z['emb']))
    todo = df[~df.article_id.isin(have)]
    if len(todo):
        texts = [masked_input(t, ps, entity_strings(ps, cache), candidates)
                 for t, ps in zip(todo.title, todo.kept_paragraphs)]
        emb = embedder().encode(texts, batch_size=TOPICS['batch'], normalize_embeddings=True, show_progress_bar=False)
        have.update(zip(todo.article_id, emb))
        ids = np.array(list(have))
        np.savez(path, article_id=ids, emb=np.stack([have[a] for a in ids]))
    return np.stack([have[a] for a in df.article_id])


def fit_topics(emb, dates, k=TOPICS['k']):
    """k-means centres from pieces dated before 2022 only."""
    from sklearn.cluster import KMeans
    fit = np.asarray(dates < pd.Timestamp(TOPICS['fit_before']))
    return KMeans(n_clusters=k, random_state=SEED, n_init=10).fit(emb[fit])


def news_topic_weights(panel, before=TOPICS['fit_before']):
    """Weights that give each campus's news, in every semester, opinion's pre-2022 topic mix.

    For a news piece in topic k and semester s at campus c the weight is the share of topic k among c's
    opinion pieces dated before 2022, divided by its share among c's news in s, then scaled so the news
    weights average 1 in each campus-semester. Opinion pieces get weight 1. News in a topic that opinion
    never covered before 2022 gets weight 0."""
    w = pd.Series(1.0, index=panel.index)
    for c, g in panel.groupby('campus'):
        op = g[(g.desk == 'opinion') & (g.date < pd.Timestamp(before))]
        target = op.topic.value_counts(normalize=True)
        news = g[g.desk == 'news']
        for s, gs in news.groupby('semester'):
            have = gs.topic.value_counts(normalize=True)
            raw = gs.topic.map(lambda k: target.get(k, 0.0) / have[k])
            w.loc[gs.index] = raw / raw.mean() if raw.mean() > 0 else 0.0
    return w
