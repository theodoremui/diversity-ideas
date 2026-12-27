"""Offline tests for the version 8 grounding pieces (no archive data needed)."""
import numpy as np
import pandas as pd
import pytest

from src.collapse_wild.local_grounding import (Grounding, consensus_list, opinion_tier, quote_spans, remove_spans,
                                         story_half)
from src.collapse_wild.topic_reweighting import MASK, masked_input, news_topic_weights


def test_quote_removed_whole_paragraph():
    p = 'He said \u201cwe met at Day Hall. Then we left,\u201d and walked on. \u201cIt continues'
    spans = quote_spans(p)
    assert len(spans) == 2 and spans[1][1] == len(p)
    assert remove_spans(p, 0, len(p), spans) == 'He said and walked on.'
    # a sentence inside the paragraph loses only its quoted part
    a = p.index('Then')
    assert remove_spans(p, a, p.index('and walked'), spans) == ''


def test_single_quotes_are_not_quotes():
    p = "Jane Doe '25 said the plan was 'fine' at the meeting."
    assert quote_spans(p) == []


def test_opinion_tiers():
    assert opinion_tier('column', 'Why the library matters', ['Jane Doe'], '/article/2019/x') == 'column'
    assert opinion_tier('column', 'Our view', ['The Daily Texan Editorial Board'], '') == 'editorial'
    assert opinion_tier('opinion', 'Letter to the editor: on parking', ['Jane Doe'], '') == 'letter'
    assert opinion_tier('column', 'A modest proposal', ['Jane Doe'], '/opinion/satire/x') == 'satire'


def toy_grounding(n_stories=None):
    """Three years of news in stories of two articles each; one name per story plus a shared name."""
    rows, sents, names, story_of = [], [], [], {}
    k = 0
    for y in (2015, 2016, 2017):
        for s in range(12):
            sid = f'{(y * 100 + s):08x}' + 'a' * 12
            for j in range(2):
                aid = f'{(y * 100 + s):08x}{j:02x}' + 'b' * 10
                story_of[aid] = sid
                rows.append(dict(article_id=aid, desk='news', year=y, date=pd.Timestamp(f'{y}-03-01') + pd.Timedelta(days=s)))
                nm = {f'story name {y} {s}', 'day hall'}
                if s % 3 == 0:
                    nm.add('willard straight')
                names.append(nm)
                sents.append(['The office at Day Hall met.'])
                k += 1
    df = pd.DataFrame(rows)
    ref = {y: ['nothing local here'] * 40 for y in (2015, 2016, 2017)}
    return Grounding('cornell', df, sents, names, story_of, ref, (2015, 2017), n_stories=n_stories)


def test_lists_count_stories_not_articles():
    G = toy_grounding()
    G.n = G.thinnest([2016])
    L, m, pool = G.build_list(2016, 0, 0)
    # each story-specific name sits in one story (two articles): below the three-story floor
    assert not any(n.startswith('story name') for n in L)
    assert 'day hall' in L
    assert m == G.n and m <= pool


def test_story_half_is_stable():
    assert story_half('0000000a' + 'x' * 12) == 0
    assert story_half('0000000b' + 'x' * 12) == 1


def test_tiered_refuses_missing_labels():
    G = toy_grounding()
    G.n = G.thinnest([2016])
    lists, _ = G.build_all([2016], draws=2)
    with pytest.raises(RuntimeError):
        G.tiered(lists)
    G.tiers = {'day hall': 'campus', 'willard straight': 'town'}
    G.tiers.update({n: 'national' for L in lists.values() for n in L if n not in G.tiers})
    assert all(L <= {'day hall', 'willard straight'} for L in G.tiered(lists).values())


def test_consensus_list():
    lists = {(2016, 0, 0): frozenset({'a', 'b'}), (2016, 1, 0): frozenset({'a'}), (2016, 0, 1): frozenset({'a', 'c'}),
             (2016, 1, 1): frozenset({'a', 'b'})}
    assert consensus_list(lists, 2016) == ['a', 'b']


def test_masking_names():
    out = masked_input('Day Hall plans', ['The Student Assembly voted at Day Hall on Monday.'],
                       {'Student Assembly'}, {'day hall'})
    assert 'day' not in out.split() and 'assembly' not in out.split() and out.count(MASK) == 3


def test_news_reweighting_matches_opinion_mix():
    rng = np.random.default_rng(0)
    op = pd.DataFrame(dict(campus='c', desk='opinion', semester='2018S', date=pd.Timestamp('2018-03-01'),
                           topic=rng.choice([0, 1], size=400, p=[0.5, 0.5])))
    news = pd.DataFrame(dict(campus='c', desk='news', semester='2024S', date=pd.Timestamp('2024-03-01'),
                             topic=rng.choice([0, 1], size=400, p=[0.9, 0.1])))
    panel = pd.concat([op, news], ignore_index=True)
    w = news_topic_weights(panel)
    n = panel.desk == 'news'
    share1 = (w[n] * (panel.topic[n] == 1)).sum() / w[n].sum()
    assert abs(share1 - (op.topic == 1).mean()) < 1e-9
    assert (w[~n] == 1).all()
