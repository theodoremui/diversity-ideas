"""Offline tests of the version 8 decision code (designs.py and reading_rule.py), on synthetic data only."""
import warnings

import numpy as np
import pandas as pd
import pytest

from src.collapse_wild import field_study_designs as D
from src.collapse_wild import claim_decisions as R
from src.collapse_wild.archive_corpus import semester_index, semester_of


# ----------------------------------------------------------------------------- synthetic inputs

def _event_series(first='2014S', last='2026F', slope=0.05, effect=0.0, remote=(1.5, -2.0, 0.7), kink=None):
    """Semester effects with a straight calendar trend, a planted less-search effect and wild remote values."""
    grid = D.calendar_grid(first, last)
    ref = semester_index(D.REFERENCE)
    vals = {}
    for s in grid:
        t = semester_index(s) - ref
        vals[s] = slope * t + (effect if s in D.LESS_SEARCH else 0.0)
        if kink is not None and t < kink[0]:
            vals[s] += kink[1] * (t - kink[0]) ** 2
    for s, v in zip(D.REMOTE, remote):
        if s in vals:
            vals[s] = v
    es = pd.Series(vals)
    return es - es[list(D.NORMALIZATION)].mean()


def _draws(es, sd=1e-3, B=300, seed=1):
    """Bootstrap-like draws around es with small independent noise."""
    rng = np.random.default_rng(seed)
    return pd.DataFrame(es.to_numpy() + rng.normal(0, sd, (B, len(es))), columns=es.index)


def _sim_panel(campuses=('a', 'b'), first='2018-01-01', last='2023-12-31', per_cell=3, seed=0):
    """A small piece-level panel: two sections, campus-month shocks, a crisis covariate, Poisson counts."""
    rng = np.random.default_rng(seed)
    rows = []
    for c in campuses:
        crisis = {}
        for month in pd.date_range(first, last, freq='MS'):
            shock = rng.normal(0, 0.1)
            for desk in ('opinion', 'news'):
                for _ in range(per_cell):
                    date = month + pd.Timedelta(days=int(rng.integers(0, 28)))
                    sem = semester_of(date)
                    cr = crisis.setdefault(sem, rng.uniform(0.1, 0.4))
                    n = int(rng.integers(10, 40))
                    rate = (0.08 if desk == 'opinion' else 0.2) * np.exp(shock - 0.5 * cr * (desk == 'opinion'))
                    rows.append(dict(campus=c, desk=desk, date=date, ym=date.strftime('%Y-%m'), semester=sem,
                                     n_sent=n, words=n * 22, q=float(rng.poisson(n * rate)), crisis=cr,
                                     flash=False, topic=float(rng.integers(0, 3))))
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- campus-level test and Holm

def test_im_critical_values():
    for G, want in [(3, 4.30), (4, 3.18), (5, 2.78), (6, 2.57)]:
        assert round(D.im_critical_value(G, 0.025), 2) == want
    for G, want in [(3, 6.21), (4, 4.18), (5, 3.50)]:
        assert round(D.im_critical_value(G, 0.0125), 2) == want
    for G, want in [(3, 2.92), (4, 2.35), (5, 2.13)]:
        assert round(D.im_critical_value(G, 0.05), 2) == want


def test_campus_test():
    assert D.campus_test({'a': -0.5, 'b': -0.6})['state'] == 'estimation_only'
    r = D.campus_test({'a': -0.30, 'b': -0.35, 'c': -0.40})
    assert r['df'] == 2 and r['reject'] and r['t'] < -r['critical']
    assert abs(r['t'] - (-0.35 / (0.05 / np.sqrt(3)))) < 1e-9
    assert not D.campus_test({'a': -0.30, 'b': -0.35, 'c': -0.40}, direction='rise')['reject']
    assert not D.campus_test({'a': -0.30, 'b': 0.35, 'c': -0.40})['reject']


def test_holm_fixed_family():
    h = D.holm({'T2': 0.01, 'T5': 0.015, 'T6': None, 'T7': 0.5})
    assert h['T2']['reject'] and h['T5']['reject'] and not h['T7']['reject'] and not h['T6']['reject']
    assert h['T6']['p'] == 1.0 and h['T2']['threshold'] == 0.0125
    assert not D.holm({'T2': 0.013})['T2']['reject']          # 0.013 is not below 0.05 / 4
    assert not D.holm({'T2': 0.001, 'T5': 0.03})['T5']['reject']  # second step needs p < 0.05 / 3


# ----------------------------------------------------------------------------- trend-robust interval

def test_worst_case_bias_matches_lp():
    rng = np.random.default_rng(3)
    T = 14
    t = np.arange(T)
    basis = np.column_stack([np.ones(T), t])
    for _ in range(5):
        c = rng.normal(size=T)
        c -= basis @ np.linalg.lstsq(basis, c, rcond=None)[0]   # cancel constants and straight lines
        assert abs(D.worst_case_bias(c) - D._sd_bias_lp(c, T, 5)) < 1e-7
    assert D.worst_case_bias(np.r_[1.0, -1.0, np.zeros(T - 2)]) == np.inf   # does not cancel a line


def test_rr_recovers_planted_effect_under_linear_trend():
    es = _event_series(effect=-0.2)
    dr = _draws(es)
    for M in (0.0, 0.02, 0.1):
        r = D.campus_rr(es, dr, M)
        assert abs(r['centre'] + 0.2) < 1e-9          # any line-cancelling weights recover the effect
        assert not set(r['weights']) & set(D.REMOTE)   # remote effects get no weight
    # the wild remote values do not matter
    es2 = _event_series(effect=-0.2, remote=(-5.0, 4.0, 9.0))
    assert abs(D.campus_rr(es2, _draws(es2), 0.02)['centre'] - D.campus_rr(es, dr, 0.02)['centre']) < 1e-9


def test_rr_bias_on_calendar_grid_with_remote_semesters():
    es = _event_series(effect=-0.2)
    dr = _draws(es, sd=1e-4)
    M = 0.05
    r = D.campus_rr(es, dr, M)
    # With noise near zero the weights minimize the worst-case bias. No line-cancelling estimator can do
    # better than M * (1 + 3 + 6) / 3: the trend may bend after fall 2022 while staying straight before it.
    assert abs(r['bias'] - M * 10 / 3) < 1e-3 * M
    # the reported bias equals the linear program over the calendar grid, remote semesters included
    grid = D.calendar_grid(min(r['weights'], key=semester_index), D.LESS_SEARCH[-1])
    assert set(D.REMOTE) <= set(grid)
    c = np.zeros(len(grid))
    for s, v in r['weights'].items():
        c[grid.index(s)] += v
    for s in D.LESS_SEARCH:
        c[grid.index(s)] += 1 / 3
    c[grid.index(D.REFERENCE)] -= 1 + sum(r['weights'].values())
    assert abs(r['bias'] - M * D._sd_bias_lp(c, len(grid), grid.index(D.REFERENCE))) < 1e-6
    assert abs(r['upper'] - (r['centre'] + r['bias'] + r['z'] * r['se'])) < 1e-12


def test_combined_interval_and_breakdown():
    effects = {'a': -0.30, 'b': -0.35, 'c': -0.40}
    inputs = {k: (_event_series(effect=e, slope=s), None) for (k, e), s in zip(effects.items(), (0.03, 0.05, 0.07))}
    inputs = {k: (es, _draws(es, sd=1e-4, seed=i)) for i, (k, (es, _)) in enumerate(inputs.items())}
    M = 0.01
    ci = D.robust_interval(inputs, M)
    se = 0.05 / np.sqrt(3)
    assert ci['decision_possible'] and abs(ci['centre'] + 0.35) < 1e-9 and abs(ci['se'] - se) < 1e-9
    assert abs(ci['upper'] - (-0.35 + D.im_critical_value(3) * se + M * 10 / 3)) < 1e-4
    bd = D.breakdown_value(inputs)
    assert abs(bd - (0.35 - D.im_critical_value(3) * se) * 0.3) < 1e-3
    # a larger decline survives a larger M, and an interval that includes zero at M = 0 breaks at 0
    bigger = {k: (es - 0.2 * es.index.isin(D.LESS_SEARCH), dr - 0.2 * dr.columns.isin(D.LESS_SEARCH))
              for k, (es, dr) in inputs.items()}
    assert D.breakdown_value(bigger) > bd
    mixed = {k: (_event_series(effect=e), _draws(_event_series(effect=e))) for k, e in zip('abc', (-0.3, 0.2, 0.1))}
    assert D.breakdown_value(mixed) == 0.0


def test_two_campuses_are_estimation_only():
    inputs = {k: (_event_series(effect=e), _draws(_event_series(effect=e))) for k, e in zip('ab', (-0.3, -0.4))}
    ci = D.robust_interval(inputs, 0.01)
    assert not ci['decision_possible'] and 'bootstrap' in ci['basis']


def test_smoothness_M_and_largest_jump():
    es = _event_series(slope=0.05, kink=(-8, 0.01))   # curvature 0.02 per semester before 2018S
    es['2022S'] += 5.0                                 # after fall 2021: must not enter M
    assert abs(D.smoothness_M(es) - 0.02) < 1e-12
    # second differences never use remote semesters or anything after fall 2021
    used = D.second_differences(es).index
    assert max(used, key=semester_index) == '2019S' and not set(used) & set(D.REMOTE)
    assert abs(D.largest_pre_jump(_event_series(slope=0.05)) - 0.05) < 1e-12


# ----------------------------------------------------------------------------- placebo gate

def test_placebo_dates():
    assert D.placebo_dates('2014S') == ['2015F', '2016S', '2016F', '2017S', '2017F', '2018S', '2018F']
    assert D.placebo_dates('2016S') == ['2017F', '2018S', '2018F']
    assert D.placebo_dates('2018S') == []


def test_centring_removes_linear_trend():
    a = _event_series(first='2014S', slope=0.08, effect=-0.1)
    b = _event_series(first='2016S', slope=-0.03, effect=-0.1)
    gate = D.centred_placebo_gate({'a': a, 'b': b})
    assert abs(gate['real_centred'] + 0.1) < 1e-12
    assert all(abs(v) < 1e-12 for v in gate['placebo_centred'].values())
    assert len(gate['per_campus']['a']['placebo']) == 7 and len(gate['per_campus']['b']['placebo']) == 3
    # uncentred, the steep trend at campus a would have made almost any estimate pass
    assert abs(gate['per_campus']['a']['real'] - (3 * 0.08 - 0.1)) < 1e-12
    assert gate['decline'] and not gate['rise']
    # a campus whose series starts in 2018 has no placebo date and stays out of the gate
    late = _event_series(first='2018S', effect=-0.1)
    assert D.centred_placebo_gate({'late': late})['decline'] is None


# ----------------------------------------------------------------------------- fitting

def test_fast_fit_matches_statsmodels():
    panel = D.add_keys(_sim_panel())
    for scale in ('poisson', 'linear'):
        es = D.calendar_event_study(panel, scale)
        p = panel.copy()
        terms = []
        for s in es.index:
            if s != D.REFERENCE:
                p[f'es_{s}'] = ((p.semester == s) & (p.opinion == 1)).astype(int)
                terms.append(f'es_{s}')
        w = D.campus_weights(p)
        with warnings.catch_warnings(), D._single_thread():
            warnings.simplefilter('ignore')
            beta_c = D.crisis_slope(p, scale, w)
            b, _, _ = D.fit(p, terms, scale, weights=w, crisis_beta=beta_c)
        assert abs(es.attrs['crisis_beta'] - beta_c) < 1e-6
        ref = es - es[D.REFERENCE]
        assert max(abs(ref[t[3:]] - b[t]) for t in terms) < 1e-6


def test_week_bootstrap_is_seeded():
    panel = D.add_keys(_sim_panel(campuses=('a',), per_cell=2))
    d1 = D.week_bootstrap(panel, B=4, seed=7)
    d2 = D.week_bootstrap(panel, B=4, seed=7)
    assert d1.equals(d2) and list(d1.columns) == list(D.calendar_event_study(panel).index)
    assert np.allclose(d1[list(D.NORMALIZATION)].mean(axis=1), 0)


def test_weights_and_beat_filter():
    panel = D.add_keys(_sim_panel(campuses=('a',), per_cell=2))
    panel['w_topic'] = np.where(panel.desk == 'news', 2.0, 1.0)
    panel['beat'] = True
    base = D.piece_weights(panel, topic=False)
    assert np.allclose(D.piece_weights(panel)[panel.desk == 'news'], 2 * base[panel.desk == 'news'])
    panel.loc[panel.index[:10], 'beat'] = False
    assert len(D.scored_sample(panel)) == len(panel) - 10
    assert len(D.scored_sample(panel, all_subsections=True)) == len(panel)


# ----------------------------------------------------------------------------- test states

def _passing_decline(**changes):
    ev = R.Evidence(test='T1a', estimate=-0.4, outcome='grounding', rejects={'decline': True, 'rise': False},
                    straight={'decline': -0.05, 'rise': -0.8},
                    robust={'decline': 0.3, 'rise': -1.2}, breakdown={'decline': 0.05, 'rise': 0.0}, M=0.7,
                    placebo={'decline': True, 'rise': False},
                    variants={n: -0.3 for n in ('no_exposure', 'no_flashpoint', 'no_high_crisis', 'no_dartmouth',
                                                'news_reference')})
    for k, v in changes.items():
        setattr(ev, k, v)
    return ev


def test_state_decline_and_its_hard_conditions():
    # rule A: the breakdown value and the interval at M are reported, not required
    assert R.test_state(_passing_decline())['state'] == 'decline'
    out = R.test_state(_passing_decline(straight={'decline': 0.02, 'rise': -0.8}))
    assert out['state'] == 'neither'
    assert 'straight-line trend-robust interval does not exclude zero' in out['reasons']['decline']
    out = R.test_state(_passing_decline(placebo={'decline': False, 'rise': False}))
    assert out['state'] == 'neither'
    ev = _passing_decline()
    ev.variants['no_dartmouth'] = 0.1
    assert 'sign not kept: no_dartmouth' in R.test_state(ev)['reasons']['decline']
    ev = _passing_decline()
    del ev.variants['news_reference']
    assert R.test_state(ev)['state'] == 'neither'
    # the high-crisis version is required only if two less-search semesters survive it
    ev = _passing_decline(crisis_survivors=1)
    ev.variants['no_high_crisis'] = 0.2
    assert R.test_state(ev)['state'] == 'decline'
    assert R.test_state(_passing_decline(gates_passed=False))['state'] == 'gated'
    assert R.test_state(_passing_decline(read=False))['state'] == 'not_read'


def test_state_no_effect_and_novelty_rise():
    ev = R.Evidence(test='T1a', estimate=0.01, rejects={'decline': False, 'rise': False}, power=0.85, sesoi=0.1,
                    interval90=(-0.05, 0.06), robust90=(-0.08, 0.09))
    assert R.test_state(ev)['state'] == 'no_effect'
    ev.power = 0.5
    assert R.test_state(ev)['state'] == 'neither'
    nov = dict(corroborated=0.1, worst_case_lower=0.02, own_excluded=0.1, breakeven=0.5)
    rise = R.Evidence(test='T1b', estimate=0.4, outcome='novelty', rejects={'decline': False, 'rise': True},
                      straight={'decline': 0.8, 'rise': 0.05}, breakdown={'decline': 0.0, 'rise': 0.3}, M=0.2,
                      placebo={'decline': False, 'rise': True}, novelty=nov,
                      variants={n: 0.3 for n in R.required_variants(R.Evidence(test='T1b', estimate=0,
                                                                                 outcome='novelty'))})
    assert R.test_state(rise)['state'] == 'rise'
    rise.novelty = dict(nov, breakeven=0.30)
    assert 'breakeven share is not above 0.37' in R.test_state(rise)['reasons']['rise']


def test_t5_decline_note():
    ev = R.Evidence(test='T5', estimate=-0.3, outcome='novelty', rejects={'decline': True},
                    variants={n: -0.2 for n in R.required_variants(R.Evidence(test='T5', estimate=0,
                                                                                outcome='novelty'))},
                    trimmed_upper=(-0.01, 0.02))
    out = R.test_state(ev)
    assert out['state'] == 'decline' and out['notes'] == ["a change in newcomers' columns"]


def test_wording_table():
    rows = {r['key']: r for r in R.wording(-0.3, {'linear': 0.01, 'within_topic': -0.2,
                                                 'leave_one_out': {'upenn': 0.05, 'utaustin': -0.4}})}
    assert rows['linear']['phrase'] == 'depends on the scale'
    assert rows['within_topic']['agrees']
    assert 'upenn' in rows['leave_one_out']['phrase']
    with pytest.raises(KeyError):
        R.wording(-0.3, {'linaer': 0.1})


# ----------------------------------------------------------------------------- claim table

def test_reading_table_complete_and_examples():
    combos, reached, masked = R.enumerate_table()
    assert len(combos) == 7500 and sum(reached.values()) == 7500 and all(reached.values())
    s = dict(first_stage='rise', T1a='decline', T1b='decline', T2='neither', T5='neither', T6='neither')
    assert R.claim(s)['row'] == 5
    assert R.claim(dict(s, first_stage='no_rise'))['row'] == 1
    assert R.claim(dict(s, T5='rise'))['row'] == 2
    assert R.claim(dict(s, T1a='neither', T2='decline'))['row'] == 6
    assert R.claim(dict(s, T1a='no_effect', T1b='no_effect', T6='no_effect'))['row'] == 9
    out = R.claim(dict(s, T6='decline', T7='decline'), news_first_stage_rises=True)
    assert out['row'] == 5
    assert out['qualifiers'] == ['relative_to_news_only', 't6_separate_finding', 'homogenization']


def test_t2_contrast_between_periods():
    es = _event_series(effect=-0.1, slope=0.04)
    es[D.calendar_grid('2025S', '2026F')] += -0.3          # more search falls 0.2 below less search
    target = D.t2_target('2026F')
    assert abs(sum(target.values())) < 1e-12 and '2024F' not in target
    r = D.campus_rr(es, _draws(es), 0.02, target=target)
    assert abs(r['centre'] + 0.2) < 1e-9 and 0 < r['bias'] < np.inf
    assert abs(D.real_contrast(es, target) - (-0.2 + 0.04 * (np.mean(range(5, 9)) - 2))) < 1e-9


def test_event_study_uses_beat_and_topic_weights():
    panel = D.add_keys(_sim_panel(campuses=('a',), per_cell=2))
    base = D.calendar_event_study(panel)
    assert np.allclose(D.calendar_event_study(panel.assign(w_topic=1.0, beat=True)), base)
    off_beat = (panel.desk == 'news') & (panel.index % 7 == 0)
    flagged = panel.assign(beat=~off_beat)
    assert np.allclose(D.calendar_event_study(flagged), D.calendar_event_study(panel[~off_beat]))
    assert np.allclose(D.calendar_event_study(flagged, all_subsections=True), base)
    tilted = panel.assign(w_topic=np.where(panel.desk == 'news', 1 + (panel.index % 3), 1.0))
    assert not np.allclose(D.calendar_event_study(tilted), base)
    assert np.allclose(D.calendar_event_study(tilted, topic_weights=False), base)


def test_add_keys_start_by_campus():
    raw = _sim_panel()
    keyed = D.add_keys(raw, first={'a': '2019S'})
    assert keyed[keyed.campus == 'a'].semester.map(semester_index).min() == semester_index('2019S')
    assert keyed[keyed.campus == 'b'].semester.map(semester_index).min() == semester_index('2018S')
    assert '2022-12' not in set(keyed.ym)
