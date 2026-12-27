"""Offline unit tests for src/collapse_wild (no archive data needed)."""
import numpy as np
import pandas as pd

from src.collapse_wild import field_study_designs as D
from src.collapse_wild.article_cleaning import classify_furniture, writer_key
from src.collapse_wild.local_grounding import candidate_hits, normalize_name, strip_quotes
from src.collapse_wild.claim_decisions import claim, enumerate_table


def test_furniture_examples_from_notebook():
    assert classify_furniture("Anuli Ononye is a junior in the College of Arts and Sciences. She can be reached at "
                              "aoo44@cornell.edu. Womansplaining runs every other Wednesday this semester.") == 'bio'
    assert classify_furniture("The above editorial reflects the opinions of The Cornell Daily Sun.") == 'standing_note'
    assert classify_furniture("My roommate is a junior in the hotel school, and she told me the dining halls had "
                              "run out of food.") is None


def test_names_and_matching():
    assert normalize_name('President Kotlikoff') == 'kotlikoff'
    assert normalize_name("the Student Assembly") == 'student assembly'
    assert normalize_name('2019') is None
    assert writer_key("Emma Smith ’23") == 'emma smith'
    hits = candidate_hits(["The student assembly met with Kotlikoff's staff."], {'student assembly', 'kotlikoff'})
    assert hits[0] == {'student assembly', 'kotlikoff'}


def test_quotes_removed_from_news_prose():
    assert 'Day Hall' not in strip_quotes('“We met at Day Hall,” she said.')


def test_periods():
    assert D.period_of('2022F', '2022-12') is None
    assert D.period_of('2020F', '2020-10') == 'remote'
    assert D.period_of('2024S', '2024-03') == 'less'
    assert D.period_of('2024F', '2024-10') == 'transition'
    assert D.period_of('2025S', '2025-02') == 'more'
    assert D.period_of('2022F', '2022-11') == 'pre'


def test_flci_recovers_linear_trend_effect():
    sems = [f'{y}{h}' for y in range(2016, 2020) for h in 'SF'] + ['2021F', '2022S', '2022F', '2023S', '2023F', '2024S']
    ref = sems.index('2022F')
    b = pd.Series({f'es_{s}': 0.02 * (i - ref) + (-0.05 if i > ref else 0) for i, s in enumerate(sems) if s != '2022F'})
    V = pd.DataFrame(np.eye(len(b)) * 1e-8, index=b.index, columns=b.index)
    c, up, lo, info = D.flci_sd(b, V, sems, 0.0)
    assert abs(c + 0.05) < 1e-6
    c, up, lo, info = D.flci_sd(b, V, sems, 0.005)
    assert abs(info['bias'] - 0.005 * 10 / 3) < 1e-4


def test_reading_table_is_complete():
    combos, reached, masked = enumerate_table()
    assert len(combos) == 7500 and all(reached.values()) and sum(reached.values()) == len(combos)
    s = dict(first_stage='rise', T1a='decline', T1b='decline', T2='not_read', T5='neither', T6='neither')
    assert claim(s)['row'] == 5


def test_straddles_release_drops_only_pieces_whose_dates_disagree_across_december_2022():
    import pandas as pd
    from src.collapse_wild.local_grounding import straddles_release
    df = pd.DataFrame(dict(
        canonical_url=['https://x.com/2022/11/a', 'https://x.com/2023/01/b', 'https://x.com/2021/05/c', None, 'https://x.com/news/d'],
        original_url=[None, None, None, 'https://x.com/2023/02/e', None],
        date=pd.to_datetime(['2023-01-03', '2023-01-10', '2021-06-01', '2022-10-01', '2023-05-01'])))
    assert straddles_release(df).tolist() == [True, False, False, True, False]


def test_distinct_score_counts_each_list_name_once():
    import numpy as np
    import pandas as pd
    from src.collapse_wild.local_grounding import Grounding
    G = Grounding.__new__(Grounding)
    G.campus = 'cornell'
    G.df = pd.DataFrame(dict(desk=['opinion'], year=[2019], article_id=['a'], date=pd.to_datetime(['2019-03-01'])))
    G.draws, G.half = 1, {}
    G._hits = [[frozenset({'x'}), frozenset({'x', 'y'}), frozenset(), frozenset({'z'})]]
    lists = {(2019, 0, 0): frozenset({'x', 'y'}), (2019, 1, 0): frozenset({'x'})}
    assert G.score(np.array([0]), lists)[0] == 2.0            # sentences with a list name: 2 and 2
    assert G.score(np.array([0]), lists, distinct=True)[0] == 1.5   # distinct names: 2 and 1
