"""Tests for study Q's follow-ups on invented text only. No archive data, model or GPU is used.
Run from the repository root: uv run --frozen --group collapse-wild python -m pytest plan/study_optimization/test_study_q_followups.py -q"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import study_q as Q  # noqa: E402
import study_q_followups as F  # noqa: E402
from test_study_q import Fake, columns, planted, quiet  # noqa: E402


def same_words(pairs):
    """A stand-in for the language model: does the first text hold every word of the second?"""
    return np.array([float(set(Q.tokens(h)) <= set(Q.tokens(p))) for p, h in pairs])


HALL = 'The boiler in Maple Hall broke twice this winter.'
BUS = 'The late bus now stops running at ten.'
SOUP = 'The dining room raised soup prices by a dollar.'


def test_statements_are_the_long_note_sentences():
    assert F.statements(f'- {HALL}\n- Too short.\n- {BUS}') == [HALL, BUS]


def test_found_reads_single_sentences_and_runs_of_three():
    text = f'Good morning. {HALL} It was cold. The late bus was missed. It now stops running. That is at ten.'
    got = F.found([(text, [HALL, BUS, SOUP]), ('', [HALL]), (text, [])], same_words)
    assert [list(x) for x in got] == [[True, True, False], [False], []]


def test_statement_table_counts_only_the_writers_statements():
    c = dict(article_id='x', campus='cornell', notes=f'- {HALL}\n- {BUS}\n- {SOUP}', own=['maple hall'],
             C=[dict(text=SOUP)], D=[dict(text='Nothing here to see.')])
    d = dict(c, article_id='y')
    texts = {(m, i, a): t for m in Q.MODELS for i in 'xy' for a, t in dict(A=f'{HALL} {BUS}', C=f'{BUS}', D=f'{HALL} {SOUP}').items()}
    T = F.statement_table([c, d], texts, same_words)
    assert T[0, 0].tolist() == [[2, 2, 1, 1, 2], [1, 1, 1, 0, 1]]
    e = F.statement_estimates(np.repeat(T, 20, 0), np.repeat(['a', 'b'], 20), n=50)
    assert e['all statements']['C-A'][0] == pytest.approx(-50) and e['statements without own names']['C-A'][0] == 0
    assert e['all statements']['C-D'][0] == 0


def test_statement_verdicts():
    e = lambda every, plain, wrong=2: {'all statements': {'C-A': (-1, -2, every), 'found in another column': (wrong, 0, 0)},  # noqa: E731
                                       'statements without own names': {'C-A': (-1, -2, plain)}}
    assert F.statement_verdict(e(-.1, -.1)) == 'whole statements are lost, not only names'
    assert F.statement_verdict(e(-.1, .1)) == 'statements are lost, not shown apart from names'
    assert F.statement_verdict(e(0, -.1)) == 'no clear loss of whole statements'
    assert F.statement_verdict(e(-.1, -.1, 6)).startswith('not used')


def test_keep_prompt_adds_one_sentence_to_c():
    c = columns()[0]
    text, budget = F.keep_prompt(c)
    base = Q.prompt_for(c, 'C')
    assert text.replace(F.KEEP, '') == base[0] and text.count(F.KEEP) == 1 and budget == base[1]


def test_keep_drafts_restart_and_leave_q_as_it_was(tmp_path):
    cols, path, before = [c for c in columns() if c['group'] == 'core'], tmp_path / 'k.jsonl', (Q.ARMS, Q.prompt_for)
    prompts = []

    class Watch(Fake):
        def __call__(self, prompt, budget, seed):
            prompts.append(prompt)
            return super().__call__(prompt, budget, seed)
    left = iter([None] * 7 + ['asked'])
    assert not F.keep_draft(cols, Watch, lambda: next(left), path, quiet)
    assert (Q.ARMS, Q.prompt_for) == before and len(F.missing_keep(cols, Q.load_drafts(path))) == 53
    assert F.keep_draft(cols, Watch, lambda: None, path, quiet)
    done = Q.load_drafts(path)
    assert not F.missing_keep(cols, done) and len(prompts) == len(done) == 60
    assert all(F.KEEP in p for p in prompts) and {r['arm'] for r in done.values()} == {'K'}


def test_keep_estimates_read_k_from_the_d_fields():
    T, campus = planted(own_a=.8, own_c=.7, own_d=.79)
    e = F.keep_estimates(T, campus, n=200)
    assert e['own K-C'][0] == pytest.approx(9, abs=1) and e['own K-C'][1] < e['own K-C'][0] < e['own K-C'][2]
    assert e['own K-A'][0] == pytest.approx(-1, abs=1) and F.keep_verdict(e) == 'the instruction closes the loss'
    for own_d, want in ((.74, 'the instruction helps but does not close the loss'), (.70, 'no clear help from the instruction')):
        T, campus = planted(own_a=.8, own_c=.7, own_d=own_d, seed=4)
        assert F.keep_verdict(F.keep_estimates(T, campus, n=200)) == want
    T, campus = planted(own_a=.7, own_c=.7, own_d=.8, seed=3)
    assert F.keep_verdict(F.keep_estimates(T, campus, n=200)).startswith('not read')


def test_stress_versions():
    T, campus = planted()
    cut = np.arange(150) < 10
    out = F.stress(T, campus, cut, T[..., [Q.F[k] for k in ('own', 'oA', 'oC', 'oD')]], n=50)
    assert out['as in the rules']['own C-A'][0] == pytest.approx(-10, abs=1)
    assert out['every column equal']['own C-A'] == pytest.approx(out['as in the rules']['own C-A'], abs=.01)
    assert out['without headline names']['own C-A'] == out['as in the rules']['own C-A']
    assert {'only 4b', 'without 8b', 'only cornell', 'without 10 columns with a cut-off draft'} <= set(out)


def test_headline_names_are_left_out():
    c = dict(article_id='x', own=['maple hall', 'river cafe'], title='Fix Maple Hall')
    texts = {(m, 'x', a): 'Maple Hall and the River Cafe.' if a == 'A' else 'Maple Hall.' for m in Q.MODELS for a in 'ACD'}
    assert F.without_headline([c], texts)[0, 0].tolist() == [1, 1, 0, 0]


def test_names_from_passages_leave_out_the_notes():
    c = dict(article_id='x', notes='- Maple Hall is cold.', title='Heat', C=[dict(names=['maple hall', 'river cafe', 'chess club'])])
    texts = {(m, 'x', 'C'): 'Maple Hall and the River Cafe.' for m in Q.MODELS}
    assert F.borrowed_names([c], texts, 'C') == 1


def test_nothing_is_read_from_an_unfinished_core(monkeypatch):
    monkeypatch.setattr(Q, 'load_columns', columns)
    monkeypatch.setattr(Q, 'load_drafts', lambda *a: {})
    monkeypatch.setattr(Q, 'running', lambda: False)
    for cmd in (F.cmd_statements, F.cmd_stress, F.cmd_keep, F.cmd_keep_score, F.cmd_keep_statements):
        with pytest.raises(SystemExit) as e:
            cmd(None)
        assert 'core drafts are missing' in str(e.value)
    monkeypatch.setattr(Q, 'running', lambda: True)
    with pytest.raises(SystemExit) as e:
        F.cmd_statements(None)
    assert 'still running' in str(e.value)
