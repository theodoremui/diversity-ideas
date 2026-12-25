"""Offline tests for the novelty building blocks (no archive data or models needed)."""
import numpy as np
import pandas as pd

from src.collapse_wild.novelty import (MASK, SentenceStore, changed_number, changed_quantity, content_trigrams, decide,
                                       mask_sentence, numbers_in, quantities_in, statement_features)


def test_numbers_normalized():
    assert ('days', 14.0) in numbers_in('The wait was two weeks.')
    assert ('days', 14.0) in numbers_in('The wait was 14 days.')
    assert ('pct', 12.0) in numbers_in('Fees rose 12 percent') and ('pct', 12.0) in numbers_in('Fees rose 12%')
    assert ('year', 2019.0) in numbers_in('In 2019 the office moved.')


def test_changed_number():
    assert changed_number('The wait was 23 days this December.', ['The wait was 10 days.'])
    assert not changed_number('The wait was two weeks.', ['Students waited 14 days.'])
    assert not changed_number('The office is slow.', ['The wait was 10 days.'])


def test_quantities_carry_units():
    assert ('n', 'students', 1200.0) in quantities_in('Enrollment rose to 1,200 students in 2019.')
    assert ('year', 'year', 2019.0) in quantities_in('Enrollment rose to 1,200 students in 2019.')
    assert ('days', 'days', 14.0) in quantities_in('The wait was two weeks.')
    assert ('n', 'grant', 5e6) in quantities_in('The 5 million grant ended.')


def test_changed_quantity_needs_the_same_quantity():
    assert changed_quantity('The wait was 23 days.', ['The wait was 10 days.'])
    assert changed_quantity('The board has 17 members.', ['The board has 15 members.'])
    assert changed_quantity('In 2020 the office moved.', ['The office moved in 2018.'])
    assert not changed_quantity('The wait was two weeks.', ['Students waited 14 days.'])
    assert not changed_quantity('The board added 3 seats to its 15 members.', ['The board has 15 members.'])
    assert not changed_quantity('The lab hired 40 staff.', ['The hall holds 300 students.'])
    assert not changed_quantity('The lab hired 40 staff.', [])
    # the Dec 21 rule counts any number the record lacks
    assert changed_number('The lab hired 40 staff.', ['The hall holds 300 students.'])


def test_decide_number_rule_switch():
    f = dict(record_n=5, early=False, excess=0.5, trigram_share=0.5, changed_number=True, changed_quantity=False)
    assert decide(f, 0.1, 0.2) == 'number'
    assert decide(f, 0.1, 0.2, number_rule='same_quantity') is None
    assert decide(dict(f, changed_quantity=True), 0.1, 0.2, number_rule='same_quantity') == 'number'


def test_masking_and_trigrams():
    m = mask_sentence('Cornell Health said the Student Assembly backed longer hours.', {'Cornell Health'},
                      {'student assembly'})
    assert m.split()[0] == MASK and 'assembly' not in m
    assert 'backed longer hours' in content_trigrams(m)


class FakeEncoder:
    """Bag-of-words vectors, normalized: identical texts have similarity 1."""
    def __init__(self):
        self.vocab = {}

    def __call__(self, texts):
        rows = []
        for t in texts:
            v = np.zeros(200)
            for w in t.split():
                v[self.vocab.setdefault(w, len(self.vocab)) % 200] += 1
            rows.append(v / max(np.linalg.norm(v), 1e-9))
        return np.stack(rows)


def store(campus, rows):
    df = pd.DataFrame(rows, columns=['article_id', 'desk', 'date', 'writer', 'text'])
    df['date'] = pd.to_datetime(df.date)
    return SentenceStore(campus, df, [[t] for t in df.text], {'day hall', 'willard straight'}, [set()] * len(df))


def test_record_window_and_routes():
    s = store('cornell', [('a1', 'news', '2018-01-10', None, 'The office at Day Hall extended hours to midnight.'),
                          ('a2', 'news', '2015-01-10', None, 'Day Hall opened a new office.'),
                          ('a3', 'news', '2019-06-01', None, 'Willard Straight hosted a forum.')])
    assert len(s.record('day hall', '2019-01-01')) == 1          # a2 is older than 24 months
    assert len(s.record('day hall', '2018-01-10')) == 0          # same day is not in the record
    assert s.early_mention('willard straight', '2019-05-01')
    assert not s.early_mention('day hall', '2019-05-01')
    enc = FakeEncoder()
    f = statement_features('Day Hall extended hours to midnight.', set(), 'day hall', '2019-01-01', s, enc,
                           None, {}, {})
    assert f['record_n'] == 1 and f['sim_record'] > 0.5 and np.isnan(f['excess'])
    assert decide(f, 0.1, 0.5) is None
    g = statement_features('Willard Straight will close in May.', set(), 'willard straight', '2019-05-01', s, enc,
                           None, {}, {})
    assert decide(g, 0.1, 0.5) == 'early'


def test_placebo_from_other_campus():
    s = store('cornell', [('a1', 'news', '2018-01-10', None, 'Day Hall extended hours to midnight.')])
    p = store('dartmouth', [('b1', 'news', '2018-02-10', None, 'Day Hall extended hours to noon today.'),
                            ('b2', 'news', '2010-02-10', None, 'Willard Straight closed.')])
    types = {'day hall': ('FAC', 'campus'), 'willard straight': ('FAC', 'campus')}
    f = statement_features('Day Hall extended hours to midnight again.', set(), 'day hall', '2019-01-01', s,
                           FakeEncoder(), p, types, types, seed_key='x')
    assert f['sim_placebo'] == f['sim_placebo'] and f['excess'] == f['sim_record'] - f['sim_placebo']


def test_heldout_guard():
    import pytest
    with pytest.raises(RuntimeError):
        store('upenn', [('a', 'news', '2023-01-10', None, 'Day Hall.')])


def test_trigram_index_gives_the_same_share():
    rows = [('a1', 'news', '2018-01-10', None, 'The office at Day Hall extended library hours until midnight.'),
            ('a2', 'news', '2018-03-10', None, 'Day Hall said the library hours change starts in fall.'),
            ('a3', 'opinion', '2018-04-10', None, 'Willard Straight hosted a forum about library hours.')]
    s = store('cornell', rows)
    statement = mask_sentence('Day Hall extended library hours until midnight last week.', set(), s.names)
    rec = s.record('day hall', '2019-01-01')
    direct = s.trigram_share(statement, rec)
    s.build_trigram_index()
    assert s.trigram_share(statement, rec) == direct and 0 < direct < 1
