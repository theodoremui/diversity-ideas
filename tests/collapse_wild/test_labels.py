"""Offline tests for the label draws (scripts/09_collapse_wild/draw_labels.py) and the label tool."""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts/09_collapse_wild' / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


DL = load('draw_labels')
LT = load('label_tool')


def test_display_hides_era_cues():
    t = DL.display('On March 3, 2023, the dean \u2014 who arrived in 2019 \u2014 told \u201cus\u201d about the \u201922 class.')
    assert '2023' not in t and '2019' not in t and 'March 3' not in t
    assert '\u2014' not in t and '\u201c' not in t
    assert "'[yy]" in t and '[date]' in t and '[year]' in t


def test_student_quotes_follow_each_paper():
    names = frozenset({'willard straight hall', 'collegetown'})
    s = '\u201cWillard Straight Hall was packed,\u201d said Jane Doe \u201924.'
    assert DL.student_quote_names('cornell', s, names) == {'willard straight hall'}
    # written answers and staff titles are not spoken student quotes
    assert not DL.student_quote_names('cornell', '\u201cWillard Straight Hall was packed,\u201d Doe \u201924 wrote in an email.', names)
    assert not DL.student_quote_names('cornell', '\u201cCollegetown is busy,\u201d said a senior vice president.', names)
    # the name must be inside the quoted words
    assert not DL.student_quote_names('cornell', '\u201cIt was packed,\u201d said Doe \u201924 at Willard Straight Hall.', names)
    assert DL.student_quote_names('upenn', '"Collegetown is busy," said College junior Sam Roe.', names)
    assert DL.student_quote_names('utaustin', '"Collegetown is busy," said Sam Roe, a government junior.', names)
    assert not DL.student_quote_names('utaustin', '"Collegetown is busy," said Sam Roe, a professor.', names)


def test_balanced_split_and_ids():
    assert DL.balanced(20, ['a', 'b', 'c']) == {'a': 7, 'b': 7, 'c': 6}
    ids = DL.item_ids('D', 100, DL.rng_for('x'))
    assert len(set(ids)) == 100 and all(i.startswith('D') and len(i) == 5 for i in ids)
    assert ids == DL.item_ids('D', 100, DL.rng_for('x'))


def test_b1_post_refuses_before_the_run(monkeypatch):
    monkeypatch.delenv('CW_FROZEN_RUN', raising=False)
    with pytest.raises(SystemExit):
        DL.set_b1_post(False)


def test_label_tool_appends_and_undoes(tmp_path):
    spec = dict(set='t', instructions='', labels=DL.NOVELTY_LABELS,
                items=[dict(id='D1001', target='a', context=[]), dict(id='D1002', target='b', context=[])])
    p = tmp_path / 't_items.json'
    p.write_text(json.dumps(spec))
    ls = LT.LabelSet(p)
    it, done = ls.next_item()
    assert it['id'] == 'D1001' and done == 0
    ls.add('D1001', 'new', 'a note')
    it, done = ls.next_item()
    assert it['id'] == 'D1002' and done == 1
    ls.undo()
    assert ls.next_item()[0]['id'] == 'D1001'
    with pytest.raises(AssertionError):
        ls.add('D1001', 'not-a-label', '')
