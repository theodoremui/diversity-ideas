"""Offline tests for pilot.py on invented columns. No downloaded model, no article text, under a minute.

    uv run --frozen --group dev --group collapse-wild python -m pytest plan/crowding_out/test_pilot.py -q -p no:cacheprovider
"""
import argparse
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pilot as P  # noqa: E402

N_COLS, N_ST = 60, 15
ARGS = argparse.Namespace(models=P.MODELS, arms=P.ARMS)


def invented():
    """Columns whose statements are strings of unique tokens, so a draft's content can be read exactly."""
    cols = []
    for i in range(N_COLS):
        st = [f'Fact c{i}s{k} ' + ' '.join(f'w{i}x{k}x{j}' for j in range(6)) + '.' for k in range(N_ST)]
        half = P.split_groups([8] * N_ST, f'c{i}')
        col = pd.Series(dict(campus='cornell', kept_words=700, title=f'Column {i}', authors=['A B']))
        cols.append(dict(id=f'c{i}', col=col, statements=st, half=half, words=470, full=' '.join(st),
                         notes_text='\n'.join('- ' + s for s, g in zip(st, half) if g)))
    P.set_donors(cols)
    return cols


def marks(text):
    return re.findall(r'c\d+s\d+', text)


def judge(text, statements):
    return [float(marks(s)[0] in marks(text)) for s in statements]


def drafter(crowd, topic=0.):
    """Keeps a note with chance 0.5; 0.8 if a passage repeats it; 0.5 + topic if passages are about this column;
    and 0.5 + topic + crowd if they repeat only other notes."""
    class Fake:
        def __init__(self, m):
            pass

        def __call__(self, prompt, cap, seed):
            rng = np.random.default_rng(seed)
            notes, rest = prompt.split("The writer's notes:\n")[1].split('A search on the topic')
            shown, mine = set(marks(rest)), marks(notes)
            same = any(x.split('s')[0] == mine[0].split('s')[0] for x in shown)
            p = .5 + topic * same + crowd * bool(shown & set(mine))
            kept = [m for m in mine if rng.random() < (.8 if m in shown else p)]
            return ' '.join(f'{m}.' for m in kept) or 'Nothing.', 1.0, 1, 1
    return Fake


@pytest.fixture
def ready(tmp_path, monkeypatch, capsys):
    """Everything up to drafting, with a scorer and an author who agree unless told otherwise."""
    def go(scorer=judge, author=None):
        monkeypatch.setattr(P, 'OUT', tmp_path)
        cols = invented()
        half_kept = lambda c: ' '.join(f'{marks(s)[0]}.' for k, s in enumerate(c['statements']) if k % 2)
        monkeypatch.setattr(P, 'saved_drafts', lambda m, cs: {(c['id'], a): t for c in cs for a, t in
                                                              (('a', half_kept(c)), ('polish', c['full'] + ' m'))})
        P.cmd_restate(cols, ARGS, make=lambda: lambda prompt, seed: 'News: ' + prompt.split('Sentence: ')[1])
        P.cmd_calibrate(cols, ARGS, make=lambda: scorer)
        P.cmd_label(cols, ARGS, ask=author or (lambda q: 'y' if int(marks(q)[0].split('s')[1]) % 2 else 'n'))
        capsys.readouterr()
        return cols
    return go


def finish(cols, capsys, crowd, topic=0.):
    P.cmd_draft(cols, ARGS, make=drafter(crowd, topic))
    P.cmd_score(cols, ARGS, make=lambda: judge)
    capsys.readouterr()
    P.cmd_analyze(cols, ARGS)
    return capsys.readouterr().out


def estimate(label, text):
    return tuple(map(float, re.search(label + r'.*?([+-][\d.]+) \(([+-][\d.]+) to ([+-][\d.]+)\)', text).groups()))


def test_groups_are_balanced_and_repeatable():
    for n in (6, 7, 8, 15):
        words = np.random.default_rng(n).integers(6, 40, n)
        g = P.split_groups(words, 'x')
        assert g == P.split_groups(words, 'x') and set(g) == {0, 1, 2}
        assert max(map(g.count, range(3))) - min(map(g.count, range(3))) <= 1
        assert all(set(g[i:i + 3]) == {0, 1, 2} for i in range(0, n - 2, 3))


def test_held_back_statements_never_reach_the_notes_and_the_control_repeats_no_note():
    cols = invented()
    r = {f'{c["id"]}|{k}': dict(text=s) for c in cols for k, s in enumerate(c['statements'])}
    for i, c in enumerate(cols):
        by = {h: {f'{c["id"]}s{k}' for k in range(N_ST) if c['half'][k] == h} for h in range(3)}
        got = {a: set(marks(' '.join(P.passages(cols, i, a, r)))) for a in P.ARMS}
        assert set(marks(c['notes_text'])) == by[1] | by[2]
        assert got['r'] == by[0] and got['s1'] == by[1] and got['s2'] == by[2]
        assert not any(x.startswith(f'{c["id"]}s') for x in got['d'])
        size = {a: sum(len(p.split()) for p in P.passages(cols, i, a, r)) for a in P.ARMS}
        assert max(size.values()) - min(size.values()) <= 8


def test_planted_crowding_is_recovered(ready, capsys):
    text = finish(ready(), capsys, -.12)
    est, lo, hi = estimate('CROWDING OUT', text)
    assert lo < -12 < hi < 0 and 'GO: run the full study' in text


def test_no_crowding_gives_no_go(ready, capsys):
    text = finish(ready(), capsys, 0.)
    assert 'GO: run' not in text and estimate('repeated notes minus', text)[1] > 0


def test_a_loss_from_topic_alone_is_not_called_crowding_out(ready, capsys):
    text = finish(ready(), capsys, 0., topic=-.15)
    assert estimate('minus unrelated passages', text)[2] < 0          # the old control would have said GO
    lo, hi = estimate('CROWDING OUT', text)[1:]
    assert lo < 0 < hi and 'GO: run' not in text


@pytest.mark.parametrize('scorer', [lambda t, ss: [0.] * len(ss), lambda t, ss: [1.] * len(ss),
                                    lambda t, ss: [p * (int(marks(s)[0].split('s')[1]) % 4 > 0) for p, s in zip(judge(t, ss), ss)]])
def test_a_bad_scorer_stops_the_pilot_before_drafting(ready, scorer):
    cols = ready(scorer)
    with pytest.raises(SystemExit):
        P.cmd_draft(cols, ARGS, make=drafter(0.))
    assert not list(P.OUT.glob('drafts_*'))


def test_disagreeing_or_missing_labels_stop_the_pilot(ready, capsys):
    cols = ready(author=lambda q: 'n' if int(marks(q)[0].split('s')[1]) % 2 else 'y')
    assert not P.check_before(cols)
    (P.OUT / 'labels.jsonl').unlink()
    assert not P.check_before(cols) and '60 statements still to be labelled' in capsys.readouterr().out


def test_changing_the_scorer_or_passages_needs_a_new_test(ready, monkeypatch):
    cols = ready()
    assert P.check_before(cols)
    with monkeypatch.context() as m:
        m.setattr(P, 'JUDGE', P.JUDGE + ' ')
        assert not P.check_before(cols)
    P.RC.append(P.OUT / 'restated.jsonl', dict(key='c0|0', text='changed'))
    assert not P.check_before(cols)


def test_word_for_word_copies_count_without_the_model(tmp_path, monkeypatch):
    monkeypatch.setattr(P, 'OUT', tmp_path)
    never = lambda t, ss: [0.] * len(ss)
    text = 'It\u2019s true: the clinic cut hours to 23 a week. More follows.'
    assert P.stated([(text, ["It's true the clinic cut hours to 23 a week", 'the clinic cut hours to 2'])], never)[0].tolist() == [1., 0.]
    assert P.stated([(text, ['the clinic cut hours'])], never, exact=False)[0].tolist() == [0.]


def test_restart_adds_nothing(ready, capsys):
    cols = ready()
    finish(cols, capsys, 0.)
    files = ('drafts_8b.jsonl', 'judged.jsonl')
    before = [(P.OUT / f).read_text() for f in files]
    P.cmd_draft(cols, ARGS, make=drafter(0.))
    P.cmd_score(cols, ARGS, make=lambda: judge)
    assert [(P.OUT / f).read_text() for f in files] == before


@pytest.mark.parametrize('crowd,crowd_d,told,by,word', [
    (-4, -2, 2, [-5, -4, 1], 'GO'), (-4, 1, 2, [-5, -4, 1], 'UNCLEAR'), (-4, -2, 2, [-9, 1, 1], 'UNCLEAR'),
    (-4, -2, -1, [-4, -4, -4], 'UNCLEAR'), (-1, -2, 2, [-1, -1, -1], 'UNCLEAR'), (1, -2, 2, [1, 1, 1], 'STOP')])
def test_rules(crowd, crowd_d, told, by, word):
    assert P.verdict(crowd, crowd_d, told, by).startswith(word)


def test_keep_instruction_only_where_asked():
    c = invented()[0]
    assert P.KEEP in P.build_prompt(c, ['x'], keep=True)[0] and P.KEEP not in P.build_prompt(c, ['x'])[0]


def test_reading_the_text_once_gives_the_same_answers_as_reading_it_each_time():
    """The real Judge class on a tiny random Qwen3, so the shortcut is tested without any downloaded model."""
    mx = pytest.importorskip('mlx.core')
    qwen3 = pytest.importorskip('mlx_lm.models.qwen3')
    mx.random.seed(0)
    model = qwen3.Model(qwen3.ModelArgs(model_type='qwen3', hidden_size=32, num_hidden_layers=2, intermediate_size=64,
                                        num_attention_heads=4, rms_norm_eps=1e-6, vocab_size=300, num_key_value_heads=2,
                                        max_position_embeddings=4096, rope_theta=1e4, head_dim=8, tie_word_embeddings=True))

    class Tok:
        def encode(self, text, add_special_tokens=False):
            return {'Yes': [260], 'No': [261]}.get(text) or list(text.encode())

        def apply_chat_template(self, messages, **kw):
            return '<user>' + messages[0]['content'] + '<assistant>'

    j = P.Judge(loaded=(model, Tok()))
    statements = ['The clinic cut its hours.', 'Her roommate waited 23 days.', 'The clinic opened.']
    once = j('Some draft text about the clinic.', statements)
    each = []
    for s in statements:
        z = model(mx.array(j.tokens('Some draft text about the clinic.', s))[None])[0, -1]
        each.append(mx.softmax(z[mx.array([260, 261])])[0].item())
    assert np.allclose(once, each, atol=1e-4) and len({round(x, 5) for x in once}) > 1
