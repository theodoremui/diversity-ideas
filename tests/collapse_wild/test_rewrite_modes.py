"""Offline tests of Study 2's realistic rewrite modes in scripts/09_collapse_wild/rewrite_columns.py.

They use made-up text only and load no language model (spaCy's small model splits sentences)."""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

_PATH = Path(__file__).resolve().parents[2] / 'scripts/09_collapse_wild/rewrite_columns.py'
_spec = importlib.util.spec_from_file_location('rewrite_columns', _PATH)
rc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rc)

PARAGRAPHS = [
    'The library should stay open at night. Students need a quiet place to work.',
    'Last year the hours were cut. Nobody asked us about it.',
    'The Student Assembly voted against the change. Its members were ignored.',
    'I think the provost should listen. The decision can still be reversed.',
    'Study rooms fill up quickly. They are always full.',
]


def _column(paragraphs=PARAGRAPHS, aid='a1', campus='cornell'):
    return pd.Series(dict(campus=campus, article_id=aid, kept_paragraphs=np.array(paragraphs, dtype=object),
                          kept_words=sum(len(p.split()) for p in paragraphs), title='DOE | Keep the library open',
                          authors=np.array(['Jane Doe'], dtype=object), draw_rank=0, year=2019,
                          date=pd.Timestamp('2019-03-04')))


def test_number_and_date_words():
    assert rc.has_date_word('We met on Tuesday.')
    assert rc.has_date_word('It ended in May.')
    assert rc.has_date_word('May 3 was the deadline.')
    assert not rc.has_date_word('May we all agree.')
    assert not rc.has_date_word('We march on.')
    assert rc.NUMBER_WORD.search('One of us left.')
    assert not rc.NUMBER_WORD.search('Someone left.')
    assert rc.DIGIT.search('In 2019 it changed.')


def test_notes_keep_first_named_and_numeric_sentences_in_order():
    notes = rc.build_notes(PARAGRAPHS, {'student assembly'})
    text = rc.notes_from_spans(PARAGRAPHS, notes)
    bullets = text.split('\n')
    assert bullets == ['- The library should stay open at night.',
                       '- Last year the hours were cut.',
                       '- The Student Assembly voted against the change.',
                       '- I think the provost should listen.',
                       '- Study rooms fill up quickly.']
    assert notes[2][3] == 'first+name'
    numeric = rc.build_notes(['We agree. The vote was 12 to 3.', 'We agree.'], set())
    assert [n[3] for n in numeric] == ['first', 'digit']     # the repeated sentence appears once


def test_removed_paragraphs():
    for n_par in range(4, 25):
        for k in range(20):
            col = _column([f'Paragraph {i}.' for i in range(n_par)], aid=f'x{k}')
            removed = rc.removed_paragraphs(col)
            assert removed[0] >= 1 and removed[-1] < n_par
            assert len(removed) == (1 if n_par < rc.PARTIAL_TWO_FROM else 2)
            assert removed == list(range(removed[0], removed[0] + len(removed)))
            assert removed == rc.removed_paragraphs(col)


def test_assemble_partial():
    reply = ('Here is the missing passage:\n[MISSING PASSAGE]\nNew text one.\n\n' + PARAGRAPHS[3].upper()
             + '\n\nNew text two.')
    full, new, info = rc.assemble_partial(PARAGRAPHS, [1, 2], reply)
    assert new == ['New text one.', 'New text two.']
    assert info == {'lead_in_dropped': True, 'echoes_dropped': 1}
    assert full.split('\n\n') == [PARAGRAPHS[0], 'New text one.', 'New text two.'] + PARAGRAPHS[3:]


def test_prompts():
    templates = [v for k, v in vars(rc).items() if k.endswith(('_PROMPT', '_PROMPT_W2', '_SOURCES', '_SOURCES_W2'))]
    assert all('\u2014' not in t for t in templates)
    assert rc.sha(rc.POLISH_PROMPT) == '25c8b747e288'      # the diagnostic polish prompt is never changed
    assert len({rc.template_sha(m, 'w1') for m in rc.POLISH_MODES}) == 4
    col = _column()
    notes = rc.build_notes(PARAGRAPHS, set())
    passages = {'record': [dict(source='record', article_id='r', i=0, desk='news', date='2019-01-01', bm25=1.0,
                                text='Record text.')] * 3,
                'outside': [dict(source='outside', article_id='o', i=0, desk='news', date='2010-01-01', bm25=1.0,
                                 text='Older text.')] * 2}
    calls = {(m, v): rc.build_call(m, v, col, notes=notes, names_sha='x', passages=passages)
             for m in rc.ROBUSTNESS_MODES for v in ('', 'w2', 's2')}
    for (m, v), c in calls.items():
        assert '{' not in c['prompt'] and '}' not in c['prompt']
        assert '\u2014' not in c['prompt']
        assert c['key'] == 'a1|' + m + ('|' + v if v else '')
    for m in rc.ROBUSTNESS_MODES:
        assert calls[(m, 's2')]['prompt'] == calls[(m, '')]['prompt']
        assert calls[(m, 's2')]['seed'] != calls[(m, '')]['seed']
        assert calls[(m, 'w2')]['prompt'] != calls[(m, '')]['prompt']
    a, b, c = (calls[(m, '')]['prompt'] for m in rc.DRAFT_MODES)
    assert 'Record text.' not in a and 'Record text.' in b and 'Older text.' not in b and 'Older text.' in c
    assert c.startswith(b.split('\n\n[3]')[0])
    assert calls[('draft_notes_only', '')]['extra']['passages'] == []
    assert len(calls[('draft_record_outside', '')]['extra']['passages']) == 5
    assert rc.PARTIAL_GAP in calls[('partial', '')]['prompt']


def test_sparse_bm25_matches_rank_bm25():
    rng = np.random.default_rng(0)
    vocab = [f'w{i}' for i in range(60)] + ['the'] * 40
    rows = []
    for a in range(40):
        paras = [' '.join(rng.choice(vocab, size=int(rng.integers(20, 60)))) for _ in range(3)]
        rows.append(dict(article_id=f'a{a}', kept_paragraphs=paras, desk='news',
                         date=pd.Timestamp('2012-01-01') + pd.Timedelta(days=60 * a)))
    df = pd.DataFrame(rows)
    index = rc.ParagraphIndex(df)
    col = pd.Series(dict(article_id='a35', date=pd.Timestamp('2017-10-01')))
    for outside in (False, True):
        for query in ('the w3 w7 w7', 'w59 w1', 'nothing here'):
            ref = rc.retrieve(df, col, outside, k=5, query=query)
            new = index.search(index.window(col, outside), query, 5)
            assert [(h['article_id'], h['text']) for h in ref] == [(index.aid[r], index.text[r]) for r, _ in new]
            assert np.allclose([h['bm25'] for h in ref], [s for _, s in new], rtol=0, atol=1e-9)
