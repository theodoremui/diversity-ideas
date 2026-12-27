"""Compare candidate decision rules for T1a on the same simulated worlds (pre-freeze design work, task 5).

Every rule here is judged only on simulated worlds built from the held-out campuses' pre-2022 series
(see simulate_decision.py for how a world is built). No outcome after 2022 at any held-out campus is read,
and Cornell's post-2022 result is not used. For each rule the script reports, per scenario, the share of
runs that claim a decline: in worlds with a planted decline this is power, in the others it is the rate of
false declines. A rule is only worth adopting if it keeps false declines rare in the null, crisis,
news-shock and bending-trend worlds.

Rules (all also need the centred placebo gate to pass and the required-sign variants, as in the plan):
  current      campus-level t-test (3 campuses, 2 df) + trend-robust interval at M excludes zero +
               breakdown value above M, with M the raw largest pre-2022 change in slope.
  M_corrected  the same, with M set from the pre-2022 curvature left after removing sampling noise.
  headline     campus-level t-test + the straight-line interval (M = 0) excludes zero; the breakdown value
               is reported as the headline sensitivity but is not a pass condition.
  placebo_t    a test against the campus's own placebo distribution: the pooled centred real contrast
               divided by the standard deviation of the pooled centred placebo contrasts (7 dates from
               spring 2014), compared with a t critical value; persistence within a campus enters through
               the placebo spread. Plus the straight-line interval.
  fixed_campus the mean of the three campus contrasts with a standard error from each campus's own placebo
               spread (inference about these three campuses, not a wider population of campuses), plus the
               straight-line interval.

Usage:
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/simulate_rules.py [runs] [B] [--within-topic] [--distinct] [--five] [--M-corrected X]
Output: data/derived/09_collapse_wild/heldout/simulation_rules_v8[_within_topic].json (aggregates only).
"""
import json
import sys
import time
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts' / '09_collapse_wild'))

import numpy as np
import pandas as pd
from scipy import stats

from src.collapse_wild import field_study_designs as D
from src.collapse_wild.archive_corpus import DERIVED
from src.collapse_wild.writer_cohorts import COVERED_FROM
import m_heldout
import simulate_decision as S

HELD = list(m_heldout.HELD)
ALPHA = 0.025


def campus_parts(campus, B, spec):
    """As simulate_decision.campus_parts, with event-study options (for example within_topic)."""
    p = D.add_keys(m_heldout.load(campus), first={campus: COVERED_FROM[campus]})
    es = D.calendar_event_study(p, **spec)
    draws = D.week_bootstrap(p, B=B, **spec)
    sems = [s for s in es.index if s not in D.REMOTE and pd.notna(es[s])]
    x = np.array([D.semester_index(s) for s in sems], float)
    slope, icept = np.polyfit(x, es[sems].to_numpy(), 1)
    resid = es - (icept + slope * np.array([D.semester_index(s) for s in es.index], float))
    pre20 = [s for s in D.calendar_grid(es.index[0], '2019F') if pd.notna(resid.get(s, np.nan))]
    blocks = [resid[pre20[k:k + S.BLOCK]].to_numpy() for k in range(len(pre20) - S.BLOCK + 1)]
    return dict(slope=float(slope), icept=float(icept), blocks=blocks, dev=draws - draws.mean(0), pre20=pre20,
                resid_sd=float(resid[pre20].std()), M_raw=D.smoothness_M(es))


def adoption_scenarios(unit):
    """Planted adoption of each realistic mode at 10 and 30 percent of opinion columns (proposal 5.4, item 8).

    The effect on the opinion-minus-news gap is log(1 - s + s * r), with r the mode's ratio of rewrite to
    original grounding in Qwen3 4B (rewrites/mode_summary_v8.csv), in every post-release semester."""
    path = DERIVED / 'rewrites' / 'mode_summary_v8.csv'
    if not path.exists():
        return {}
    summ = pd.read_csv(path)
    col = 'distinct_ratio' if unit == 'distinct' and 'distinct_ratio' in summ else 'ratio'
    summ = summ[(summ.model == '4b') & summ['mode'].isin(['draft_notes_only', 'draft_record', 'draft_record_outside',
                                                            'partial', 'polish_light', 'polish', 'polish_persuasive',
                                                            'polish_concise'])]
    out = {}
    for _, r in summ.iterrows():
        for share in (0.1, 0.3):
            eff = float(np.log(1 - share + share * r[col]))
            out[f"adopt_{r['mode']}_{int(share * 100)}"] = dict(effect={s: eff for s in S.POST}, true_decline=eff < 0)
    return out


def scenarios(unit='sentences'):
    sc = S.scenario_effects()
    sc.update(adoption_scenarios(unit))
    # A trend that starts bending at the release with no AI effect: the gap's slope falls by 0.05 per
    # semester from spring 2023 (cumulative -0.05, -0.15, -0.30, ...). Rules that drop the trend condition
    # are exposed here.
    bend, acc, slope = {}, 0.0, 0.0
    for s in S.POST:
        slope -= 0.05
        acc += slope
        bend[s] = acc
    sc['trend_bend'] = dict(effect=bend, true_decline=False)
    return sc


def one_world(parts, effect, rng, B, M_values):
    inputs = {c: S.simulate_campus(parts[c], effect, rng, B) for c in HELD}
    est = {c: D.real_contrast(es) for c, (es, _) in inputs.items()}
    mean = float(np.mean(list(est.values())))
    test = D.campus_test(est, 'decline', ALPHA)
    gate = D.centred_placebo_gate({c: es for c, (es, _) in inputs.items()}, start={c: S.FIRST for c in HELD})
    variants_ok = mean < 0 and float(np.mean([est[c] for c in HELD if c != 'dartmouth'])) < 0
    common = bool(gate['decline']) and variants_ok
    ci0 = D.robust_interval(inputs, 0.0)
    straight = ci0['upper'] < 0
    out = {}
    for name, M in M_values.items():
        ci = D.robust_interval(inputs, M)
        excl = ci['upper'] < 0
        bd_ok = excl and D.breakdown_value(inputs, 'decline') > M if M > 0 else excl
        out[name] = bool(test['reject'] and excl and bd_ok and common)
    out['headline'] = bool(test['reject'] and straight and common)
    # placebo-based tests
    plac = np.array(list(gate['placebo_centred'].values()))
    sd = plac.std(ddof=1)
    k = len(plac)
    t_p = gate['real_centred'] / sd if sd > 0 else 0.0
    out['placebo_t'] = bool(t_p < -stats.t.ppf(1 - ALPHA, k - 1) and straight and common)
    se_c = []
    for c in HELD:
        pc = np.array(list(gate['per_campus'][c]['placebo_centred'].values()))
        se_c.append(pc.std(ddof=1))
    se_fixed = float(np.sqrt(np.sum(np.square(se_c))) / len(HELD))
    real_fixed = float(np.mean([gate['per_campus'][c]['real_centred'] for c in HELD]))
    out['fixed_campus'] = bool(real_fixed / se_fixed < -stats.t.ppf(1 - ALPHA, k - 1) and straight and common)
    out['fixed_only'] = bool(real_fixed / se_fixed < -stats.t.ppf(1 - ALPHA, k - 1) and common)
    out['placebo_only'] = bool(t_p < -stats.t.ppf(1 - ALPHA, k - 1) and common)
    # Longer target: every post-release semester (2023S to 2026F) against the normalization semesters.
    est_long = {c: D.real_contrast(es, target=S.POST) for c, (es, _) in inputs.items()}
    test_long = D.campus_test(est_long, 'decline', ALPHA)
    ci0_long = D.robust_interval(inputs, 0.0, target=S.POST)
    out['IM_long_straight'] = bool(test_long['reject'] and ci0_long['upper'] < 0 and common)
    out['_campus_test_only'] = bool(test['reject'])
    out['_straight_only'] = bool(straight)
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    runs = int(args[0]) if args else 100
    B = int(args[1]) if len(args) > 1 else 99
    within = '--within-topic' in sys.argv
    unit = 'distinct' if '--distinct' in sys.argv else 'sentences'
    spec = dict(within_topic=True) if within else {}
    if unit == 'distinct':                 # the unit the perturbation-triggered rule switches to
        spec.update(outcome='q_distinct', exposure='words')
    M_corr = float(sys.argv[sys.argv.index('--M-corrected') + 1]) if '--M-corrected' in sys.argv else None
    warnings.filterwarnings('ignore')
    t0 = time.time()
    D.REFERENCE = '2021F'
    parts = {c: campus_parts(c, B, spec) for c in HELD}
    if '--five' in sys.argv:          # stand-ins for UC Davis and Oregon: copies of Penn's and UT Austin's noise
        parts['extra1'], parts['extra2'] = parts['upenn'], parts['utaustin']
        HELD[:] = list(HELD) + ['extra1', 'extra2']
    pooled = pd.concat([D.add_keys(m_heldout.load(c), first={c: COVERED_FROM[c]}) for c in m_heldout.HELD], ignore_index=True)
    M_raw = D.smoothness_M(D.calendar_event_study(pooled, **spec))
    D.REFERENCE = '2022F'
    M_values = {'current': M_raw}
    if M_corr is not None:
        M_values['M_corrected'] = M_corr
    sc = scenarios(unit)
    rng = np.random.default_rng(D.SEED + 7)
    res = dict(runs=runs, B=B, within_topic=within, unit=unit, M_values=M_values,
               residual_sd={c: parts[c]['resid_sd'] for c in HELD}, scenarios={})
    for k, v in sc.items():
        t1 = time.time()
        worlds = [one_world(parts, v['effect'], rng, B, M_values) for _ in range(runs)]
        rates = {r: float(np.mean([w[r] for w in worlds])) for r in worlds[0]}
        res['scenarios'][k] = dict(true_decline=v['true_decline'], decline_rate=rates, seconds=round(time.time() - t1))
        print(f"{k:22s} {'power' if v['true_decline'] else 'FALSE'} " +
              ' '.join(f'{r}={x:.2f}' for r, x in rates.items()), flush=True)
    res['seconds'] = round(time.time() - t0)
    out = DERIVED / 'heldout' / f"simulation_rules_v8{'_within_topic' if within else ''}{'_distinct' if unit == 'distinct' else ''}{'_five' if '--five' in sys.argv else ''}.json"
    out.write_text(json.dumps(res, indent=1))
    print(f'wrote {out} ({res["seconds"]}s)')


if __name__ == '__main__':
    main()
