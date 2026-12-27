"""Tests for study Q on invented text only. No archive data, model or GPU is used.
Run from the repository root: uv run --frozen --group collapse-wild python -m pytest plan/study_optimization/test_study_q.py -q"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import study_q as Q  # noqa: E402

LISTED = {'maple hall', 'river cafe', 'chess club', 'oak library', 'north oak library', 'dean brown'}


# ---------------------------------------------------------------------------------- names and passages

def test_names_and_own_names():
    assert Q.names_in("Maple Hall's roof leaked by the North Oak Library.", LISTED) == \
        {'maple hall', 'oak library', 'north oak library'}
    long = ' '.join(f'word{k}' for k in range(Q.LONGEST))
    assert Q.names_in(f'The {long} met.', {long}) == {long}
    assert Q.names_in('A maple stood in the hall.', LISTED) == set()
    assert Q.maximal({'oak library', 'north oak library', 'maple hall'}) == ['maple hall', 'north oak library']
    notes = '- Maple Hall is cold.\n- The River Cafe closed.'
    assert Q.own_names(notes, 'Save the Chess Club', ['The river cafe opened.'], LISTED) == ['chess club', 'maple hall']
    assert Q.own_kept('We met at MAPLE HALL.', ['maple hall', 'chess club']) == 1


def corpus():
    """Invented articles: some on parking, some on music and food, recent and old, news and opinion."""
    rows = []
    for i in range(60):
        old, desk = i % 3 == 0, 'news' if i % 2 else 'opinion'
        date = pd.Timestamp('2014-03-01' if old else '2018-03-01') + pd.Timedelta(days=i)
        subject = ('parking permit prices rose again for drivers who need a garage space near class' if i % 5 == 0 else
                   'the orchestra played a long concert and served soup with warm bread to every guest')
        name = ['Maple Hall', 'the Chess Club', 'Dean Brown', 'a visitor'][i % 4]
        rows.append(dict(article_id=f'a{i}', date=date, desk=desk,
                         kept_paragraphs=[f'On evening number {i} {subject} beside {name} while snow fell over the quiet '
                                          f'square and a few people talked about item {i}.']))
    return pd.DataFrame(rows)


def test_unrelated_passages_match_and_stay_off_the_subject():
    index = Q.RC.ParagraphIndex(corpus())
    names_of = [Q.names_in(t, LISTED) for t in index.text]
    col = pd.Series(dict(article_id='new', date=pd.Timestamp('2019-03-01'), kept_paragraphs=['Parking is dear.']))
    p = Q.RC.column_passages(index, col, 'Parking permit prices')
    related = [dict(x, names=sorted(Q.names_in(x['text'], LISTED))) for x in p['record'] + p['outside']]
    assert len(related) == 5 and all('parking' in x['text'] for x in related)
    pick = lambda own, seed=1: Q.unrelated(index, names_of, col, 'Parking permit prices', 'Garage space is short.', related,  # noqa: E731
                                           own, np.random.default_rng(seed))
    d = pick(['dean brown'])
    assert d == pick(['dean brown']) and len({x['article_id'] for x in d}) == 5
    for c, x in zip(related, d):
        assert 'parking' not in x['text'] and 'dean brown' not in x['names']
        assert (x['desk'], x['source']) == (c['desk'], c['source'])
        assert abs(len(x['names']) - len(c['names'])) <= x['match'][0]
        assert (pd.Timestamp(x['date']) < pd.Timestamp('2017-03-01')) == (x['source'] == 'outside')
    assert Q.unrelated(index, names_of, col, 'Orchestra concert soup bread snow parking', '', related, [], np.random.default_rng(1)) is None


def test_quotas_fill_the_total():
    assert sum(Q.quotas(75, range(6)).values()) == 75 and max(Q.quotas(75, range(6)).values()) == 13


def test_core_is_filled_first_with_one_column_per_writer(monkeypatch):
    rows = [dict(article_id=f'c{i}', year=2016 + i % 6, authors=[f'Writer Number{"abcdefghijkl"[i % 12]}'], title='A title',
                 kept_paragraphs=['Maple Hall and the Chess Club.' if i % 2 else 'Nothing local.'], kept_words=500) for i in range(48)]
    df = pd.DataFrame(rows)
    monkeypatch.setattr(Q, 'N', {'core': 5, 'other': 9})
    monkeypatch.setattr(Q, 'eligible', lambda d, used: d)
    monkeypatch.setattr(Q.RC, 'build_notes', lambda ps, names: [[0, 0, len(ps[0]), 'name']])
    five = [dict(article_id='p', text='No name here.', source='record', desk='news')]
    monkeypatch.setattr(Q.RC, 'column_passages', lambda i, c, t: dict(record=five * 3, outside=five * 2))
    monkeypatch.setattr(Q, 'unrelated', lambda *a: five * 5)
    got, _ = Q.screen('cornell', df, set(), LISTED, {}, None, None)
    writers = [df.set_index('article_id').authors[c['article_id']][0] for c in got]
    assert len(set(writers)) == len(got) and [c['group'] for c in got[:5]] == ['core'] * 5
    assert all((len(c['own']) >= 2) == (c['group'] == 'core') for c in got) and {c['group'] for c in got[5:]} == {'other'}


# ------------------------------------------------------------------------------------- prompts and order

def columns(n_core=10, n_other=2):
    out = []
    for campus in Q.CAMPUSES:
        for g, n in (('core', n_core), ('other', n_other)):
            for i in range(n):
                p = lambda s: [dict(text=f'{s} passage {k}.') for k in range(5)]  # noqa: E731
                out.append(dict(article_id=f'{campus}-{g}-{i}', campus=campus, group=g, year=2018, title='A title', words=700,
                                notes='- Maple Hall is cold.', own=['maple hall', 'chess club'], C=p('related'),
                                D=p('unrelated') if g == 'core' else None))
    return Q.assign_blocks(out)


def test_prompts_differ_only_in_the_passages():
    c = columns()[0]
    a, cc, d = (Q.prompt_for(c, x)[0] for x in 'ACD')
    assert 'passage' not in a and cc.replace('related passage', 'unrelated passage') == d
    intro = 'These passages are from earlier articles in the paper. Use them where they are useful.'
    assert intro in cc and intro in d and 'search on the topic' not in cc
    assert cc.replace(Q.SOURCES.format(passages=Q.RC.passage_block(c['C'])), '') == a


def test_every_block_is_balanced():
    cols = columns()
    core = Q.plan(cols, 'core')
    assert len(core) == 20 * 9 and len(set(Q.key_of(*x) for x in core)) == 180
    for b in (0, 1):
        x = [(m, c['campus'], a) for m, c, a in core if c['block'] == b]
        assert len(x) == 90 and all(x.count(k) == 5 for k in set(x)) and len(set(x)) == 18
    assert [c['block'] for _, c, _ in core] == sorted(c['block'] for _, c, _ in core)
    assert {a for _, _, a in Q.plan(cols, 'other')} == {'A', 'C'} and len(Q.plan(cols, 'other')) == 4 * 6


# ----------------------------------------------------------------------------- stopping and restarting

class Fake:
    calls = []

    def __init__(self, model):
        self.model = model

    def __call__(self, prompt, budget, seed):
        Fake.calls.append((self.model, seed))
        return f'draft {seed}', 1.0, 10, 100


def quiet(_):
    pass


def test_stop_and_restart_loses_and_repeats_nothing(tmp_path):
    cols, path, Fake.calls = columns(), tmp_path / 'd.jsonl', []
    asked = iter([None] * 25 + ['asked'])
    assert not Q.draft(cols, 'core', Fake, lambda: next(asked), path, quiet)
    assert len(Q.load_drafts(path)) == 25
    with open(path, 'a') as f:                                  # a crash in the middle of a write
        f.write('{"key": "cut off')
    assert Q.draft(cols, 'core', Fake, lambda: None, path, quiet)
    done = Q.load_drafts(path)
    assert len(Fake.calls) == 180 == len(done) and not Q.missing_core(cols, done)
    whole = tmp_path / 'whole.jsonl'
    Q.draft(cols, 'core', Fake, lambda: None, whole, quiet)
    assert {k: r['text'] for k, r in Q.load_drafts(whole).items()} == {k: r['text'] for k, r in done.items()}


def test_each_draft_is_on_disk_before_the_next_starts(tmp_path):
    path, seen = tmp_path / 'd.jsonl', []

    def stop():
        seen.append(len(Q.load_drafts(path)))
        return None if len(seen) < 5 else 'enough'
    Q.draft(columns(), 'core', Fake, stop, path, quiet)
    assert seen == [0, 1, 2, 3, 4]


def test_damage_before_the_last_line_is_not_hidden(tmp_path):
    path = tmp_path / 'd.jsonl'
    path.write_text('{"key": "a"}\nbroken\n{"key": "b"}\n')
    with pytest.raises(RuntimeError):
        Q.load_drafts(path)
    assert path.read_text().count('\n') == 3


def test_no_score_before_the_core_is_complete(tmp_path, monkeypatch, capsys):
    cols = columns()
    monkeypatch.setattr(Q, 'load_columns', lambda: cols)
    monkeypatch.setattr(Q, 'running', lambda: False)
    monkeypatch.setattr(Q, 'DRAFTS', tmp_path / 'd.jsonl')
    left = iter([None] * 179 + ['stop'])
    Q.draft(cols, 'core', Fake, lambda: next(left), log=quiet)
    monkeypatch.setattr(Q, 'score_table', lambda *a: pytest.fail('scored too early'))
    with pytest.raises(SystemExit) as e:
        Q.cmd_score(None)
    assert '1 core drafts are missing' in str(e.value)
    Q.cmd_status(None)
    assert 'core: 179 of 180' in capsys.readouterr().out


# ----------------------------------------------------------------------------------------- the GPU and lock

def test_gpu_users_sees_other_python_jobs_only(monkeypatch):
    monkeypatch.setattr(Q.os, 'getpid', lambda: 11)
    io = '"IOUserClientCreator" = "pid 11, python3.12"\n"IOUserClientCreator" = "pid 22, python3.12"\n' \
         '"IOUserClientCreator" = "pid 33, Google Chrome He"\n'
    assert Q.gpu_users(io, '  11 python me\n  22 python frozen_run.py run\n') == {22: 'python frozen_run.py run'}


def test_run_refuses_when_not_ready(monkeypatch):
    monkeypatch.setattr(Q, 'lock_problems', lambda: [])
    monkeypatch.setattr(Q, 'on_battery', lambda: False)
    monkeypatch.setattr(Q, 'draft', lambda *a, **k: pytest.fail('drafted'))
    args = type('A', (), dict(until=None, others=False))
    for tag, gpu, text in ((['not in tag'], {}, 'not in tag'), ([], {5: 'frozen_run.py'}, 'process 5 holds the GPU')):
        monkeypatch.setattr(Q, 'tag_problems', lambda: tag)
        monkeypatch.setattr(Q, 'gpu_users', lambda: gpu)
        with pytest.raises(SystemExit) as e:
            Q.cmd_run(args)
        assert text in str(e.value)


def test_lock_notices_a_changed_rule(tmp_path, monkeypatch):
    for f in Q.LOCKED_FILES:
        (tmp_path / f).write_text('x')
    (tmp_path / 'c.jsonl').write_text('{}')
    monkeypatch.setattr(Q, 'HERE', tmp_path)
    monkeypatch.setattr(Q, 'COLUMNS', tmp_path / 'c.jsonl')
    monkeypatch.setattr(Q, 'LOCK', tmp_path / 'lock.json')
    Q.LOCK.write_text(json.dumps(dict(files={f: Q.digest(tmp_path / f) for f in Q.LOCKED_FILES},
                                      columns_sha256=Q.digest(Q.COLUMNS), borrowed_sha256=Q.borrowed())))
    assert Q.lock_problems() == []
    (tmp_path / 'study_q_rules.md').write_text('y')
    assert Q.lock_problems() == ['study_q_rules.md changed since the lock']


# --------------------------------------------------------------------------------------------- the tests

def planted(own_a=.8, own_c=.7, own_d=.8, c_over_a=1.0, n=150, noise=.05, seed=0):
    r = np.random.default_rng(seed)
    T, f = np.zeros((n, 3, len(Q.FIELDS))), Q.F
    T[..., f['own']] = 4
    for a, k in zip('ACD', (own_a, own_c, own_d)):
        T[..., f['o' + a]] = 4 * k + r.normal(0, noise, (n, 3))
        T[..., f['w' + a]] = 700
        T[..., f['q' + a]] = (8 * (c_over_a if a == 'C' else 1)) * (1 + r.normal(0, noise, (n, 3)))
    T[..., f['qO']], T[..., f['wO']] = 9 + r.normal(0, 1, (n, 1)), 700
    return T, np.repeat(['utaustin', 'cornell'], n // 2)


def decide(**k):
    T, campus = planted(**k)
    return Q.verdict(Q.estimates(T, campus, n=400))


def test_main_test_needs_both_parts():
    assert decide()['main']
    assert decide(own_c=.8, own_d=.8)['main'] is False
    r = decide(c_over_a=.93)
    assert r['own_names_fall'] and not r['count_holds'] and not r['main'] and r['cause'] == 'not read'
    assert decide(c_over_a=.97)['main']


def test_cause_test_has_three_answers():
    assert decide()['cause'] == 'related articles cost more'
    assert decide(own_d=.7)['cause'] == 'any added text does this'
    assert decide(own_d=.7, noise=2.5)['cause'] in ('open', 'not read')
    e = {'own C-A': (-7, -9, -9, -5, -5), 'count C/A': (1, .97, .97, 1.1, 1.1), 'own D-A': (-5, -7, -7, -3, -3)}
    assert Q.verdict(dict(e, **{'own C-D': (-1, -3, -2.6, .6, 1)}))['cause'] == 'any added text does this'
    assert Q.verdict(dict(e, **{'own C-D': (-1, -3, -2.6, .6, -.1)}))['cause'] == 'related articles cost more'
    assert Q.verdict(dict(e, **{'own C-D': (-2, -5, -4.5, .5, 1)}))['cause'] == 'open'
    flat = {'own C-D': (0, -2, -1.6, 1.6, 2), 'own D-A': (-2, -5, -4, .1, .4)}
    assert Q.verdict(dict(e, **flat))['cause'] == 'open'


def test_statistics_by_hand():
    T = np.zeros((1, 1, len(Q.FIELDS)))
    T[0, 0] = [10, 8, 7, 6, 10, 1000, 12, 1000, 5, 500, 20, 2000]
    s = {k: float(v[0]) for k, v in Q.statistics(T.sum(0)).items()}
    assert s['own C-A'] == pytest.approx(-10) and s['own C-D'] == pytest.approx(10) and s['own D-A'] == pytest.approx(-20)
    assert s['count C/A'] == pytest.approx(1.2) and s['count C/human'] == pytest.approx(1.2) and s['count D/A'] == pytest.approx(1)


def test_slope_is_one_for_copies():
    T, _ = planted(noise=0)
    for a in 'ACD':
        T[..., Q.F['q' + a]] = T[..., Q.F['qO']]
    assert Q.slope(T) == pytest.approx({'A': 1, 'C': 1, 'D': 1})
