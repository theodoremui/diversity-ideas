"""Offline tests of the first stage (src/collapse_wild/first_stage.py) on synthetic data. They read no archive
text, load no WordNet data and run in seconds."""
import json

import numpy as np
import pandas as pd
import pytest

from src.collapse_wild import first_stage as fs

V = 200


def bernoulli_docs(rates, n, rng):
    """n documents as token lists, word j present with probability rates[j]."""
    present = rng.random((n, len(rates))) < rates
    return [[f'w{j}' for j in np.flatnonzero(row)] for row in present]


def rates(rng):
    p = rng.uniform(0.02, 0.3, V)
    q = np.clip(p * np.exp(rng.normal(0, 0.7, V)), 0.005, 0.6)
    return p, q


def true_log_ratios(tokens, p, q):
    X = fs.occurrence_matrix(tokens, [f'w{j}' for j in range(V)])
    return fs.log_ratios(X, p, q[None, :])[:, 0]


@pytest.mark.parametrize('alpha', [0.1, 0.25, 0.5])
def test_mle_recovers_alpha_on_bernoulli_documents(alpha):
    rng = np.random.default_rng(1)
    p, q = rates(rng)
    k = int(alpha * 3000)
    tokens = bernoulli_docs(p, 3000 - k, rng) + bernoulli_docs(q, k, rng)
    est = fs.mle_alpha(true_log_ratios(tokens, p, q))[0]
    assert abs(est - alpha) < 0.03


def test_alpha_is_zero_on_human_and_near_one_on_ai():
    rng = np.random.default_rng(2)
    p, q = rates(rng)
    assert fs.mle_alpha(true_log_ratios(bernoulli_docs(p, 1000, rng), p, q))[0] < 0.02
    assert fs.mle_alpha(true_log_ratios(bernoulli_docs(q, 1000, rng), p, q))[0] > 0.98


def test_mle_is_stable_for_extreme_log_ratios_and_rows():
    d = np.array([[1000.0, -1000.0, 1000.0, -1000.0], [-800.0] * 4, [900.0] * 4])
    est = fs.mle_alpha(d)
    assert np.all(np.isfinite(est))
    assert est[0] == pytest.approx(0.5, abs=1e-6)
    assert est[1] == 0.0 and est[2] == 1.0


def test_tables_and_scoring_recover_a_planted_share():
    """The full path: vocabulary, smoothed human and AI tables, out-of-fold scoring and the estimate."""
    rng = np.random.default_rng(3)
    p, q = rates(rng)
    n_h = 4000
    human = pd.DataFrame(dict(tokens=bernoulli_docs(p, n_h, rng), caps=[[] for _ in range(n_h)],
                              section=np.where(np.arange(n_h) % 2, 'opinion', 'news'), fold=rng.integers(0, 2, n_h)))
    ai = pd.DataFrame(dict(tokens=bernoulli_docs(q, 1000, rng), column=np.repeat(np.arange(200), 5)))
    ref = fs.build_reference(human, ai)
    assert len(ref['vocab']) == V
    weights = fs.column_weights(len(ref['sizes']), 20, rng)
    target = pd.DataFrame(dict(tokens=bernoulli_docs(p, 700, rng) + bernoulli_docs(q, 300, rng),
                               section='opinion', fold=rng.integers(0, 2, 1000)))
    llr = fs.score_documents(ref, target, weights)
    assert llr.shape == (1000, 21) and np.isfinite(llr).all()
    assert abs(fs.mle_alpha(llr[:, 0])[0] - 0.3) < 0.05


def test_vocabulary_drops_rare_and_name_like_words():
    human = pd.DataFrame(dict(tokens=[['common', 'namey']] * 3 + [['common']] * 9, caps=[['namey']] * 12))
    ai = pd.DataFrame(dict(tokens=[['rare']] * 5))
    assert fs.choose_vocabulary(human, ai, min_docs=10) == ['common']


@pytest.mark.parametrize('date, period', [
    ('2015-12-31', None), ('2016-01-01', 'pre'), ('2019-12-31', 'pre'), ('2020-01-01', 'remote'),
    ('2021-12-31', 'remote'), ('2022-06-30', 'spring2022'), ('2022-07-01', None), ('2022-12-31', None),
    ('2023-01-01', 'less'), ('2024-06-30', 'less'), ('2024-07-01', 'fall2024'), ('2025-01-01', 'more'),
    ('2026-11-30', 'more')])
def test_period_mapping(date, period):
    assert fs.period_of(pd.Timestamp(date)) == period


def test_guard_refuses_held_out_text_after_release(monkeypatch):
    monkeypatch.delenv('CW_FROZEN_RUN', raising=False)
    after = pd.Series(pd.to_datetime(['2021-05-01', '2022-11-30']))
    with pytest.raises(RuntimeError):
        fs.guard('dartmouth', after)
    fs.guard('dartmouth', pd.Series(pd.to_datetime(['2021-05-01', '2022-11-29'])))
    fs.guard('cornell', after)
    with pytest.raises(RuntimeError):
        fs.campus_documents('upenn', 2022)
    monkeypatch.setenv('CW_FROZEN_RUN', '1')
    fs.guard('dartmouth', after)


def test_contrast_news_change_and_campus_level_test():
    a = {('opinion', 'pre'): 0.02, ('opinion', 'less'): 0.10, ('news', 'pre'): 0.01, ('news', 'less'): 0.03}
    assert fs.contrast(a, 'less') == pytest.approx(0.06)
    assert fs.news_change(a, 'less') == pytest.approx(0.02)
    test = fs.campus_level_test([1.0, 2.0, 3.0])
    assert test['t'] == pytest.approx(2 * np.sqrt(3))
    assert test['p'] == pytest.approx(0.0371, abs=1e-3)
    assert test['reject'] and test['critical'] == pytest.approx(2.92, abs=0.01)
    assert fs.campus_level_test([1.0, 2.0])['state'] == 'estimation_only'


def test_writer_text_and_window():
    paras = ['He said \u201cthis part is quoted\u201d and left.', 'Plain "also quoted" words here.']
    assert fs.writer_text(paras) == 'He said and left. Plain words here.'
    docs = pd.DataFrame(dict(words=[5, 2], tokens_all=[['early', 'late'], ['x']], pos_all=[[0, 4], [0]],
                             caps_all=[['green'], []], caps_pos=[[3], []], ai_pos=[2, 0]))
    out = fs.windowed(docs, n=3)
    assert out.tokens.tolist() == [['early'], None]
    assert out.caps.tolist() == [[], None]
    assert out.ai_in_window.tolist() == [True, False]


def test_read_rewrites_skips_a_truncated_last_line(tmp_path):
    path = tmp_path / 'r.jsonl'
    path.write_text(json.dumps(dict(key='a|generate', mode='generate')) + '\n' + '{"key": "b|pol')
    assert [r['key'] for r in fs.read_rewrites(path)] == ['a|generate']


def test_planted_mixtures_summary_shape():
    rng = np.random.default_rng(4)
    # Log ratios that are true likelihood ratios: N(-s2/2, s2) for human and N(s2/2, s2) for AI documents.
    llr_h = rng.normal(-3, np.sqrt(6), size=(400, 11))
    llr_a = rng.normal(3, np.sqrt(6), size=(300, 11))
    mode = np.array(['polish', 'generate', 'draft'] * 100)
    res = fs.planted_mixtures(llr_h, llr_a, mode, (0.0, 0.2), (100,), 5, rng)
    summary = fs.summarize_planted(res)
    assert len(res) == 3 * 2 * 5 and len(summary) == 6
    assert (summary[summary.share == 0.2].bias.abs() < 0.05).all()
    assert set(fs.calibration_slope(summary).family) == {'all', 'polish', 'content'}
