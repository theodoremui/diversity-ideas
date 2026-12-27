"""Decision-procedure simulation for grounding, first part (task 5 of 09_analysis_tasks.md; plan Section 5.4, item 8).

The plan runs the field-test procedure about 100 times in each scenario, with campus-by-semester noise drawn
by block bootstrap from the residual opinion-minus-news series of the pre-2022 years. This script does the
part that needs neither novelty nor the new rewrites: grounding, with effects planted at fixed sizes on the
log scale. The scenarios that plant a realistic mode at 10 and 30 percent, invented content, and the entry
of new writers wait for the rewrites and for writer-level data, and go into the second freeze.

How one simulated world is built, for each held-out campus (Dartmouth, Penn, UT Austin):
 1. The campus's real pre-2022 event study (version 8 panels, spring 2014 to fall 2021, written by
    m_heldout.py's method) is split into a straight line, fitted on the non-remote semesters, and residuals.
 2. A new series on the full grid (spring 2014 to fall 2026) is the same straight line plus residuals drawn
    in blocks of three consecutive pre-2020 semesters, so the noise keeps its serial correlation.
 3. The scenario's effect is added to the post-release semesters.
 4. Week-bootstrap draws for the trend-robust weights are the simulated series plus the campus's real
    bootstrap deviations (post-release semesters borrow the deviations of pre-2020 semesters).
Then the procedure of the plan runs as in decision_cornell.py under rule A (first freeze, Dec 23): the
campus-level test on the three campus contrasts, the straight-line (M = 0) trend-robust limit, the centred
placebo gate and the reading rule for T1a. The interval at M and its 90 percent version enter only the
no-effect state; the breakdown value is reported in the paper but not computed here.

Simplifications, stated so they can be judged:
  * The simulation works on semester effects, not on articles, so the Poisson fit and the crisis slope are
    not refitted in each run. A crisis is planted directly as a shift in the opinion-minus-news gap.
  * The required-sign variants are set to the primary estimate, except "no Dartmouth", which is the mean of
    the other two campuses. This is generous to the rule, so pass rates are upper limits on that count.
  * The smallest effect of interest is not yet known (it comes from the realistic rewrites); a placeholder
    of 0.2 on the log scale is used for the no-effect state, and power is the share of runs that reach the
    decline state when 0.2 is planted.

Usage, from the repository root:
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/simulate_decision.py [runs] [B]
runs defaults to 100 per scenario, B to 99 real bootstrap draws per campus.

Output: data/derived/09_collapse_wild/heldout/simulation_grounding_v8.json (aggregates only).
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

from src.collapse_wild import field_study_designs as D
from src.collapse_wild import claim_decisions as R
from src.collapse_wild.archive_corpus import DERIVED
from src.collapse_wild.writer_cohorts import COVERED_FROM
import m_heldout

HELD = m_heldout.HELD
OUT = DERIVED / 'heldout' / 'simulation_grounding_v8.json'
FIRST, LAST = '2014S', '2026F'
POST = D.calendar_grid('2023S', LAST)
SESOI = 0.2                      # placeholder until the realistic rewrites give the real value
M_VALUES = {'pooled_2014': 0.742, 'pooled_2016': 0.408, 'zero': 0.0}
M_PRIMARY = 'pooled_2014'
BLOCK = 3


def scenario_effects():
    """Effect on the opinion-minus-news gap (log scale) by post-release semester, per scenario.

    true_decline says whether a decline claim for T1a would be correct in that world."""
    sc = {}
    sc['null'] = dict(effect={}, true_decline=False)
    for size in (0.1, 0.2, 0.3, 0.5, 1.0):
        sc[f'decline_{size}'] = dict(effect={s: -size for s in POST}, true_decline=True)
    # A crisis that moves opinion's grounding relative to news in fall 2023 and spring 2024 only.
    sc['crisis_two_semesters'] = dict(effect={'2023F': -0.2, '2024S': -0.2}, true_decline=False)
    # Thinning of what all students know: both sections fall alike, so the gap does not move.
    sc['common_thinning'] = dict(effect={}, true_decline=False)
    # AI use in news as well: opinion falls 0.3 and news 0.15, so the gap falls 0.15.
    sc['ai_in_news_too'] = dict(effect={s: -0.15 for s in POST}, true_decline=True)
    # A shock to news alone from fall 2023, the size of Cornell's fall 2023 jump (log 7.46/4.48 = 0.51).
    sc['news_shock'] = dict(effect={s: -0.51 for s in D.calendar_grid('2023F', LAST)}, true_decline=False)
    return sc


def campus_parts(campus, B):
    """Straight line, residual blocks and bootstrap deviations from the campus's real pre-2022 series."""
    p = D.add_keys(m_heldout.load(campus), first={campus: COVERED_FROM[campus]})
    es = D.calendar_event_study(p)
    draws = D.week_bootstrap(p, B=B)
    sems = [s for s in es.index if s not in D.REMOTE and pd.notna(es[s])]
    x = np.array([D.semester_index(s) for s in sems], float)
    slope, icept = np.polyfit(x, es[sems].to_numpy(), 1)
    resid = es - (icept + slope * np.array([D.semester_index(s) for s in es.index], float))
    pre20 = [s for s in D.calendar_grid(es.index[0], '2019F') if pd.notna(resid.get(s, np.nan))]
    blocks = [resid[pre20[k:k + BLOCK]].to_numpy() for k in range(len(pre20) - BLOCK + 1)]
    dev = draws - draws.mean(0)
    return dict(slope=float(slope), icept=float(icept), blocks=blocks, dev=dev, pre20=pre20,
                resid_sd=float(resid[pre20].std()))


def simulate_campus(part, effect, rng, B):
    grid = D.calendar_grid(FIRST, LAST)
    n = len(grid)
    noise = np.concatenate([part['blocks'][rng.integers(len(part['blocks']))]
                            for _ in range(n // BLOCK + 1)])[:n]
    t = np.array([D.semester_index(s) for s in grid], float)
    es = pd.Series(part['icept'] + part['slope'] * t + noise, index=grid)
    for s, v in effect.items():
        es[s] += v
    es = es - es[list(D.NORMALIZATION)].mean()
    dev = part['dev']
    cols = {}
    for k, s in enumerate(grid):
        cols[s] = dev[s].to_numpy() if s in dev.columns else dev[part['pre20'][k % len(part['pre20'])]].to_numpy()
    draws = pd.DataFrame(cols)[grid] + es.to_numpy()
    return es, draws


def one_run(parts, effect, rng, B, power=None):
    inputs = {c: simulate_campus(parts[c], effect, rng, B) for c in HELD}
    est = {c: D.real_contrast(es) for c, (es, _) in inputs.items()}
    test = {d: D.campus_test(est, d, 0.025) for d in R.DIRECTIONS}
    gate = D.centred_placebo_gate({c: es for c, (es, _) in inputs.items()}, start={c: FIRST for c in HELD})
    mean = float(np.mean(list(est.values())))
    variants = {k: mean for k in ('no_exposure', 'no_flashpoint', 'no_high_crisis', 'news_reference')}
    variants['no_dartmouth'] = float(np.mean([est[c] for c in HELD if c != 'dartmouth']))
    se = test['decline']['se']
    crit90 = D.im_critical_value(3, 0.05)
    out = dict(estimate=mean, rejects={d: test[d]['reject'] for d in R.DIRECTIONS},
               placebo={d: gate[d] for d in R.DIRECTIONS}, by_M={})
    ci0 = D.robust_interval(inputs, 0.0)          # rule A: the straight-line limit decides a decline
    straight = {'decline': ci0['upper'], 'rise': ci0['lower']}
    for name, M in M_VALUES.items():
        ci = D.robust_interval(inputs, M)
        ci90 = D.robust_interval(inputs, M, alpha=0.05)
        bd = None                                  # reported only under rule A; not computed here
        ev = R.Evidence(test='T1a', estimate=mean, outcome='grounding', rejects=out['rejects'], straight=straight,
                        robust={'decline': ci['upper'], 'rise': ci['lower']}, breakdown=bd, M=M,
                        placebo=out['placebo'], variants=variants, crisis_survivors=3, power=power, sesoi=SESOI,
                        interval90=(mean - crit90 * se, mean + crit90 * se), robust90=(ci90['lower'], ci90['upper']))
        st = R.test_state(ev)
        out['by_M'][name] = dict(state=st['state'], robust_upper=ci['upper'], robust_width=ci['upper'] - ci['lower'],
                                 bias=ci['bias'], excludes_zero_decline=bool(ci['upper'] < 0))
    return out


def summarize(runs, true_decline):
    r = dict(n=len(runs), mean_estimate=float(np.mean([x['estimate'] for x in runs])),
             campus_test_rejects_decline=float(np.mean([x['rejects']['decline'] for x in runs])),
             campus_test_rejects_rise=float(np.mean([x['rejects']['rise'] for x in runs])),
             placebo_passes_decline=float(np.mean([x['placebo']['decline'] for x in runs])), by_M={})
    for name in M_VALUES:
        states = [x['by_M'][name]['state'] for x in runs]
        r['by_M'][name] = dict(
            states={s: states.count(s) / len(runs) for s in R.STATES if states.count(s)},
            false_claim=float(np.mean([s == 'decline' for s in states])) if not true_decline else
            float(np.mean([s in ('rise', 'no_effect') for s in states])),
            interval_excludes_zero=float(np.mean([x['by_M'][name]['excludes_zero_decline'] for x in runs])),
            median_width=float(np.median([x['by_M'][name]['robust_width'] for x in runs])),
            median_bias=float(np.median([x['by_M'][name]['bias'] for x in runs])))
    return r


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    runs = int(args[0]) if args else 100
    B = int(args[1]) if len(args) > 1 else 99
    warnings.filterwarnings('ignore', message='trend-robust weights')
    t0 = time.time()
    D.REFERENCE = '2021F'          # the real pre-2022 fits only (see m_heldout.py)
    parts = {c: campus_parts(c, B) for c in HELD}
    D.REFERENCE = '2022F'          # the simulated series cover the committed reference
    res = dict(runs=runs, B=B, sesoi_placeholder=SESOI, M_values=M_VALUES, block=BLOCK,
               campus_slope={c: parts[c]['slope'] for c in HELD},
               campus_residual_sd={c: parts[c]['resid_sd'] for c in HELD}, scenarios={})
    sc = scenario_effects()
    rng = np.random.default_rng(D.SEED)
    order = ['decline_0.2'] + [k for k in sc if k != 'decline_0.2']
    power = None
    for k in order:
        t1 = time.time()
        out = [one_run(parts, sc[k]['effect'], rng, B, power) for _ in range(runs)]
        res['scenarios'][k] = summarize(out, sc[k]['true_decline'])
        res['scenarios'][k]['seconds'] = round(time.time() - t1)
        if k == 'decline_0.2':
            power = res['scenarios'][k]['by_M'][M_PRIMARY]['states'].get('decline', 0.0)
            res['power_at_sesoi'] = {m: res['scenarios'][k]['by_M'][m]['states'].get('decline', 0.0) for m in M_VALUES}
            # No-effect needs power; the first scenario ran before power was known, so rerun its states.
        s = res['scenarios'][k]
        print(k, 'rejects', round(s['campus_test_rejects_decline'], 2), 'placebo', round(s['placebo_passes_decline'], 2),
              {m: s['by_M'][m]['states'] for m in M_VALUES}, f"{s['seconds']}s", flush=True)
    res['seconds'] = round(time.time() - t0)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1, default=float))
    print('power at the placeholder smallest effect (0.2):', res['power_at_sesoi'])
    print(f'wrote {OUT} ({res["seconds"]}s)')


if __name__ == '__main__':
    main()
