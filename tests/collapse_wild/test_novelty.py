"""Offline tests for the novelty building blocks (no archive data or models needed)."""
import numpy as np
import pandas as pd
import pytest

from src.collapse_wild.entity_novelty import (MASK, LaterNews, SentenceStore, b1_arm, changed_number, changed_quantity, content_trigrams, decide,
                                       decide_sentence, distinct_statements, mask_sentence, numbers_in, piece_counts,
                                       placebo_ids, precision_lower, quantities_in, required_numbers,
                                       statement_features)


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


# ----------------------------------------------------------------------------- rules added Dec 25

def day(s):
    return int(np.datetime64(s, 'D').astype(np.int64))


def test_window_edges():
    assert SentenceStore.window('2019-05-01') == (day('2017-05-01'), day('2019-05-01'))
    assert SentenceStore.window('2020-02-29') == (day('2018-02-28'), day('2020-02-29'))
    assert SentenceStore.window('2019-05-01 23:30') == SentenceStore.window('2019-05-01')
    s = store('cornell', [('a', 'news', '2017-05-01', None, 'Day Hall opened.'),
                          ('b', 'news', '2017-04-30', None, 'Day Hall closed.'),
                          ('c', 'opinion', '2019-04-30', 'x y', 'Day Hall moved.'),
                          ('d', 'news', '2019-05-01', None, 'Day Hall flooded.')])
    ids = s.record('day hall', '2019-05-01')
    assert sorted(s.s.article_id.iloc[ids]) == ['a', 'c']       # first day in, day before in, same day out
    for bad in (None, pd.NaT):
        with pytest.raises(ValueError):
            SentenceStore.window(bad)


def test_placebo_pool_widens_by_type_then_to_every_name():
    p = store('dartmouth', [('b1', 'news', '2018-02-10', None, 'Day Hall closed.'),
                            ('b2', 'news', '2018-02-11', None, 'Willard Straight closed.')])
    types = {'day hall': ('FAC', 'campus'), 'willard straight': ('ORG', 'town')}

    def names(wanted):
        ids = placebo_ids(p, '2019-01-01', wanted, 5, types, 'k')
        return sorted(p.s.article_id.iloc[ids])
    assert names(('FAC', 'campus')) == ['b1']
    assert names(('ORG', 'campus')) == ['b2']                   # same type, other tier
    assert names(('PERSON', 'campus')) == ['b1', 'b2']          # no such type at all
    assert len(placebo_ids(p, '2012-01-01', ('FAC', 'campus'), 5, types, 'k')) == 0


def feat(excess=0.5, tri=0.5, n=5, early=False, qty=False):
    return dict(record_n=n, early=early, excess=excess, trigram_share=tri, changed_number=qty, changed_quantity=qty)


def test_two_entity_rule():
    new, old = feat(excess=0.0, tri=0.0), feat()
    assert decide_sentence([new], 0.145, 0.3) == dict(new=True, route='dissimilar', score=0.0, n_names=1)
    r = decide_sentence([new, old], 0.145, 0.3)
    assert not r['new'] and r['route'] is None and r['score'] == -0.5
    r = decide_sentence([new, feat(qty=True)], 0.145, 0.3)
    assert r['new'] and r['route'] == 'number'
    r = decide_sentence([feat(n=0, early=True, excess=np.nan), new], 0.145, 0.3)
    assert r['route'] == 'dissimilar' and r['score'] == 0.0
    assert decide_sentence([feat(n=0, excess=np.nan)], 0.145, 0.3)['score'] == 3.0
    r = decide_sentence([feat(excess=np.nan, tri=0.0)], 0.145, 0.3)
    assert not r['new'] and r['score'] == -3.0
    with pytest.raises(ValueError):
        decide_sentence([], 0.145, 0.3)


def sent(text, vec, names=('day hall',), new=True, route='dissimilar', experience=False):
    v = np.array(vec, float)
    return dict(text=text, vec=v / np.linalg.norm(v), names=set(names), new=new, route=route, experience=experience)


def test_distinct_statements():
    a, b = sent('Day Hall closed.', [1, 0]), sent('They shut Day Hall.', [1, 0.1])
    assert len(distinct_statements([a, b])) == 1
    assert len(distinct_statements([a, sent('Day Hall hired staff.', [0, 1])])) == 2
    assert len(distinct_statements([a, sent('Willard closed.', [1, 0], names=('willard straight',))])) == 2
    assert len(distinct_statements([sent('Day Hall waits were 10 days.', [1, 0]),
                                    sent('Day Hall waits were 23 days.', [1, 0])])) == 2


def test_piece_counts():
    ss = [sent('Day Hall closed.', [1, 0, 0]), sent('They shut Day Hall.', [1, 0.1, 0]),
          sent('Day Hall has 9 rooms.', [0, 1, 0], route='number'),
          sent('Day Hall is old.', [0, 0, 1], new=False, route=None),
          sent('I visited Day Hall.', [0, 0, 1], experience=True)]
    c = piece_counts(ss, n_sentences=20, words=400)
    assert (c['grounded'], c['experience'], c['eligible']) == (5, 1, 4)
    assert (c['n_new_sentences'], c['n_new'], c['n_new_no_changed_number']) == (3, 2, 1)
    assert (c['route_dissimilar'], c['route_number'], c['words'], c['sentences']) == (1, 1, 400, 20)
    empty = piece_counts([], 20, 400)
    assert empty['n_new'] == empty['eligible'] == 0


def test_b1_arm():
    lab = ['new'] * 6 + ['stated'] * 3 + ['unusable']
    score = [.9, .8, .7, .6, .5, .1, .4, .3, .2, 5.0]
    flag = [1, 1, 1, 1, 1, 0, 1, 0, 0, 1]
    r = b1_arm(lab, score, flag)
    assert (r['drawn'], r['unusable'], r['usable'], r['flagged']) == (10, 1, 9, 6)
    assert r['auroc'] == pytest.approx(15 / 18) and r['precision'] == r['recall'] == pytest.approx(5 / 6)
    assert r['passes']                                          # a small arm needs no lower bound
    assert precision_lower(35, 50) == pytest.approx(0.602, abs=0.003) and precision_lower(0, 9) == 0
    one_class = b1_arm(['new'] * 5, [1, 2, 3, 4, 5], [1] * 5)
    assert one_class['auroc'] is None and not one_class['passes']
    nothing = b1_arm(['new', 'stated'], [1, 0], [0, 0])
    assert nothing['precision'] is None and not nothing['passes']
    # 100 drawn, 10 flagged at precision 0.8: the point values pass and the lower bound does not
    lab = ['new'] * 12 + ['stated'] * 40 + ['unusable'] * 48
    score = [3] * 12 + [4] * 2 + [0] * 38 + [0] * 48
    flag = [1] * 8 + [0] * 4 + [1] * 2 + [0] * 86
    r = b1_arm(lab, score, flag)
    assert r['precision'] == 0.8 and r['recall'] >= 0.5 and r['auroc'] > 0.9
    assert r['precision_lower90'] < 0.6 and not r['passes']
    with pytest.raises(ValueError):
        b1_arm(['new', None], [1, 2], [1, 1])


LATER_ROWS = [('p', 'opinion', '2018-01-10', 'ann lee', 'Day Hall waits reached 23 days.'),
              ('n1', 'news', '2018-06-01', None, 'Waits at Day Hall reached 23 days, records show.'),
              ('n2', 'news', '2018-07-01', None, 'Waits at Day Hall reached 10 days, records show.'),
              ('n3', 'news', '2019-06-01', None, 'Day Hall reopened.')]


def later(rows, writers=None):
    return LaterNews(store('cornell', rows), writers or [set()] * len(rows), '2019-06-01')


def run_later(ln, text='Day Hall waits reached 23 days.', date='2018-01-10', k=99, **piece):
    piece = dict(dict(text=text, names={'day hall'}, writers={'ann lee'}, bylines=['Ann Lee']), **piece)
    return ln.corroborate(text, set(), ['day hall'], date, piece, FakeEncoder(), lambda ps: np.ones(len(ps)), k, 's')


def test_corroboration_needs_the_numbers_and_a_full_window():
    assert run_later(later(LATER_ROWS))['supported']
    r = run_later(later(LATER_ROWS[:1] + LATER_ROWS[2:]))
    assert r['mentioned'] and not r['supported']                # only the 10-day report is left
    assert run_later(later(LATER_ROWS), date='2018-06-02') is None
    assert run_later(later(LATER_ROWS), date='2018-06-01') is not None
    assert required_numbers('One of the halls has 3 rooms.') == {('n', 3.0)}
    ln = later(LATER_ROWS)
    assert len(ln.articles('2018-01-10')) == 2 and ln.thinnest(['2018-01-10', '2018-06-01', '2019-01-01']) == 2
    assert not run_later(ln, k=0)['mentioned']


def test_corroboration_exclusions():
    def why(article, date='2018-06-01', writers=None, **piece):
        rows = [LATER_ROWS[0], ('n', 'news', date, None, article), LATER_ROWS[3]]
        r = run_later(later(rows, writers), **piece)
        assert not r['supported'] or not r['exclusions']
        return dict(r['exclusions'])
    ok = 'Waits at Day Hall reached 23 days.'
    assert why(ok) == {}
    assert why(ok, writers=[{'ann lee'}, {'ann lee'}, set()]) == {'same_author': 1}
    assert why(ok + ' An op-ed raised it.') == {'about_opinion': 1}
    assert why(ok + ' Ann Lee raised it.') == {'about_opinion': 1}
    long = 'waits for a first visit there now reach many weeks'
    assert why('At Day Hall ' + long + '.', text='Day Hall ' + long + '.') == {'shared_words': 1}
    two = {'day hall', 'willard straight'}
    assert why(ok + ' So did Willard Straight.', date='2018-01-24', names=two) == {'same_story': 1}
    assert why(ok + ' So did Willard Straight.', date='2018-01-25', names=two) == {}
