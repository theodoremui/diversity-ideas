"""Development check of the version 8 decision code on Cornell (task 1 of 09_analysis_tasks.md).

Cornell is the development campus, so its post-2022 scores may be used. Every number here is a
development result that tests the code and chose methods; none of it is evidence for the paper's claims.
The script reads only the Cornell version 7 panel (scores, dates and covariates; titles and bylines are
dropped on loading) and writes aggregates. It loads no model and reads no held-out campus.

What it runs, on the primary Poisson scale unless stated:
 1. The calendar event study on both scales (the Poisson scale decides, the linear scale sets wording).
 2. The week bootstrap on both scales (seeded), with its runtime.
 3. The real three-against-three contrast (less search against fall 2021 to fall 2022) and its
    bootstrap standard error.
 4. M (unshrunk) and the largest pre-release jump, from Cornell alone.
 5. Cornell's trend-robust interval at several M values, including its own raw M. With one campus the
    within-campus bootstrap stands in for the spread across campuses; the plan never decides on one
    campus, so these limits are development only.
 6. The breakdown value on Cornell alone, for a decline and for a rise.
 7. The centred placebo contrasts (three placebo dates, since Cornell's series starts in 2016).
 8. The relative-magnitudes version (reported only).
 9. Variants: no exposure, word count as exposure, within topic, news-based reference, without
    flashpoint pieces, without high-crisis semesters, and the wording table.
10. A synthetic three-campus example. Cornell's panel is split into three pseudo-campuses by ISO week
    (week number mod 3), so that the whole combine path runs end to end: per-campus event studies and
    bootstraps, the campus-level test, the combined trend-robust interval at the pooled M, the
    breakdown value, the centred placebo gate, the state of T1a and the claim table. The pseudo-campuses
    share Cornell's trends and are not independent samples, so these numbers check the code only.

Usage, from the repository root:
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/decision_cornell.py [B] [B_synthetic]
B defaults to 199 Cornell draws per scale and B_synthetic to 49 draws per pseudo-campus.

Output: data/derived/09_collapse_wild/cornell_dev/decision_v8.json (Git ignores it).
"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd

from src.collapse_wild import field_study_designs as D
from src.collapse_wild import claim_decisions as R
from src.collapse_wild.archive_corpus import DERIVED

OUT = DERIVED / 'cornell_dev'
NAME = 'decision_v8_panel_v8.json' if '--v8' in sys.argv else 'decision_v8.json'
PANEL = 'v8' if '--v8' in sys.argv else 'v7'   # --v8 reads the version 8 grounding panel
TEXT_COLUMNS = ['title', 'writer', 'authors']   # never loaded into the analysis, never printed
M_VALUES = (0.0, 0.05, 0.1, 0.2)


def rounded(x, k=4):
    """Round numbers inside nested dicts and lists for the JSON file."""
    if isinstance(x, dict):
        return {str(a): rounded(b, k) for a, b in x.items()}
    if isinstance(x, (list, tuple)):
        return [rounded(v, k) for v in x]
    if isinstance(x, (float, np.floating)):
        return None if not np.isfinite(x) else round(float(x), k)
    if isinstance(x, (np.integer, np.bool_)):
        return x.item()
    return x


def load_panel():
    """The Cornell version 7 panel with keys added; text columns are dropped before anything else."""
    src = DERIVED / 'grounding_v8' / 'cornell_to2026_panel.parquet' if PANEL == 'v8' else OUT / 'panel_v7.parquet'
    panel = pd.read_parquet(src)
    panel = panel.drop(columns=[c for c in TEXT_COLUMNS if c in panel])
    return D.add_keys(panel)


def contrast_with_se(es, draws):
    """The real contrast and its week-bootstrap standard error."""
    return dict(estimate=D.real_contrast(es), se=float(draws.apply(D.real_contrast, axis=1).std(ddof=1)))


def variant_contrasts(panel):
    """The real contrast under each variant the hard conditions and the wording table use."""
    out = {}
    out['no_exposure'] = D.real_contrast(D.calendar_event_study(panel, exposure=None))
    out['words_exposure'] = D.real_contrast(D.calendar_event_study(panel, exposure='words'))
    out['within_topic'] = D.real_contrast(D.calendar_event_study(panel, within_topic=True))
    out['news_reference'] = D.real_contrast(D.calendar_event_study(panel, outcome='q_newsref'))
    out['no_flashpoint'] = D.real_contrast(D.calendar_event_study(panel[~panel.flash.astype(bool)]))
    calm, survivors = D.drop_high_crisis(panel)
    out['no_high_crisis'] = D.real_contrast(D.calendar_event_study(calm))
    out['article_weights'] = D.real_contrast(D.calendar_event_study(panel, equal=False))
    return out, survivors


def cornell_alone(panel, B):
    """Steps 1 to 9 on Cornell alone."""
    res, timing = {}, {}
    es, draws = {}, {}
    for scale in ('poisson', 'linear'):
        es[scale] = D.calendar_event_study(panel, scale)
        t0 = time.time()
        draws[scale] = D.week_bootstrap(panel, scale, B=B)
        timing[f'week_bootstrap_{scale}_seconds'] = round(time.time() - t0, 1)
        res[f'event_study_{scale}'] = dict(es[scale])
        res[f'event_study_{scale}_bootstrap_se'] = dict(draws[scale].std(ddof=1))
        res[f'crisis_beta_{scale}'] = es[scale].attrs['crisis_beta']
        res[f'contrast_{scale}'] = contrast_with_se(es[scale], draws[scale])
        print(f'{scale}: contrast {res[f"contrast_{scale}"]}, bootstrap {timing[f"week_bootstrap_{scale}_seconds"]}s',
              flush=True)
    es_p, dr_p = es['poisson'], draws['poisson']
    M_raw, J = D.smoothness_M(es_p), D.largest_pre_jump(es_p)
    res['M_raw_cornell'], res['largest_pre_jump_cornell'] = M_raw, J
    res['second_differences'] = dict(D.second_differences(es_p))
    inputs = {'cornell': (es_p, dr_p)}
    res['rr_by_M'] = {}
    for M in M_VALUES + (M_raw / 2, M_raw):
        ci = D.robust_interval(inputs, M)
        r = ci['per_campus']['cornell']
        res['rr_by_M'][f'{M:.4f}'] = dict(centre=r['centre'], bias=r['bias'], se=r['se'], upper=r['upper'],
                                          lower=r['lower'], converged=r['converged'], weights=r['weights'])
    t0 = time.time()
    res['breakdown_decline'] = D.breakdown_value(inputs, 'decline')
    res['breakdown_rise'] = D.breakdown_value(inputs, 'rise')
    timing['breakdown_seconds'] = round(time.time() - t0, 1)
    gate = D.centred_placebo_gate({'cornell': es_p})
    res['placebo'] = dict(real_centred=gate['real_centred'], placebo_centred=gate['placebo_centred'],
                          real_uncentred=gate['per_campus']['cornell']['real'],
                          placebo_uncentred=gate['per_campus']['cornell']['placebo'],
                          passes_decline=gate['decline'], passes_rise=gate['rise'])
    rm = D.relative_magnitude_interval(inputs, J)
    res['relative_magnitudes'] = {k: rm[k] for k in ('centre', 'bias', 'se', 'upper', 'lower', 'J', 'basis')}
    variants, survivors = variant_contrasts(panel)
    res['variants'], res['less_search_semesters_without_high_crisis'] = variants, survivors
    res['high_crisis_semesters'] = D.high_crisis_semesters(panel)
    primary = res['contrast_poisson']['estimate']
    words = dict(linear=res['contrast_linear']['estimate'], words_exposure=variants['words_exposure'],
                 within_topic=variants['within_topic'], article_weights=variants['article_weights'])
    res['wording'] = [dict(key=w['key'], agrees=w['agrees'], phrase=w['phrase']) for w in R.wording(primary, words)]
    return res, timing


def pseudo_campuses(panel):
    """Cornell's panel split into three pseudo-campuses by ISO week number mod 3 (code check only)."""
    week = panel.date.dt.isocalendar().week.to_numpy()
    p = panel.copy()
    p['campus'] = ['cornell_w%d' % (w % 3) for w in week]
    return D.add_keys(p.drop(columns=['opinion', 'cym', 'cdesk', 'ay', 'cluster', 'period']))


def synthetic_campuses(panel, B):
    """Step 10: the full combine path on three pseudo-campuses."""
    t0 = time.time()
    p3 = pseudo_campuses(panel)
    campuses = sorted(set(p3.campus))
    inputs = {c: (D.calendar_event_study(p3[p3.campus == c]),
                  D.week_bootstrap(p3[p3.campus == c], B=B)) for c in campuses}
    pooled = D.calendar_event_study(p3)
    M = D.smoothness_M(pooled)
    estimates = {c: D.real_contrast(es) for c, (es, _) in inputs.items()}
    test = {d: D.campus_test(estimates, d, 0.025) for d in R.DIRECTIONS}
    ci = D.robust_interval(inputs, M)
    ci0 = D.robust_interval(inputs, 0.0)          # rule A: the straight-line limit decides
    ci90 = D.robust_interval(inputs, M, alpha=0.05)
    bd = {d: D.breakdown_value(inputs, d) for d in R.DIRECTIONS}
    gate = D.centred_placebo_gate({c: es for c, (es, _) in inputs.items()})
    var = {}
    for c in campuses:
        v, survivors = variant_contrasts(p3[p3.campus == c])
        var[c] = v
    mean_var = {k: float(np.mean([var[c][k] for c in campuses])) for k in var[campuses[0]]}
    mean_var['no_dartmouth'] = float(np.mean(list(estimates.values())))   # no Dartmouth in this pool
    _, survivors = D.drop_high_crisis(p3)
    estimate = float(np.mean(list(estimates.values())))
    ev = R.Evidence(test='T1a', estimate=estimate, outcome='grounding',
                    rejects={d: test[d]['reject'] for d in R.DIRECTIONS},
                    straight={'decline': ci0['upper'], 'rise': ci0['lower']},
                    robust={'decline': ci['upper'], 'rise': ci['lower']}, breakdown=bd, M=M,
                    placebo={d: gate[d] for d in R.DIRECTIONS}, variants=mean_var, crisis_survivors=survivors,
                    interval90=(test['decline']['mean'] - D.im_critical_value(3, 0.05) * test['decline']['se'],
                                test['decline']['mean'] + D.im_critical_value(3, 0.05) * test['decline']['se']),
                    robust90=(ci90['lower'], ci90['upper']))
    state = R.test_state(ev)
    states = dict(first_stage='rise', T1a=state['state'], T1b='neither', T2='not_read', T5='neither', T6='neither')
    out = dict(campuses=campuses, rows=dict(p3.campus.value_counts()), M_pooled=M,
               pooled_contrast=D.real_contrast(pooled), campus_estimates=estimates,
               campus_test={d: {k: test[d][k] for k in ('t', 'df', 'p', 'critical', 'reject')} for d in test},
               robust_interval_at_M={k: ci[k] for k in ('centre', 'se', 'critical', 'bias', 'upper', 'lower', 'basis')},
               robust_interval_90_at_M={k: ci90[k] for k in ('lower', 'upper')},
               per_campus_rr={c: {k: r[k] for k in ('centre', 'bias', 'se', 'converged')}
                              for c, r in ci['per_campus'].items()},
               breakdown=bd, placebo=dict(real_centred=gate['real_centred'], placebo_centred=gate['placebo_centred'],
                                          passes_decline=gate['decline'], passes_rise=gate['rise']),
               variants=mean_var, less_search_survivors=survivors, T1a_state=state,
               claim=R.claim(states), seconds=round(time.time() - t0, 1),
               note='Pseudo-campuses split from Cornell by ISO week; they share trends, so this checks code only. '
                    'The first stage and the other tests are placeholders.')
    print(f'synthetic: estimates {rounded(estimates)}, M {M:.3f}, state {state["state"]}, '
          f'claim row {out["claim"]["row"]} ({out["seconds"]}s)', flush=True)
    return out


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    B = int(args[0]) if args else 199
    B_syn = int(args[1]) if len(args) > 1 else 49
    t_start = time.time()
    panel = load_panel()
    res, timing = cornell_alone(panel, B)
    res['synthetic_three_campuses'] = synthetic_campuses(panel, B_syn)
    timing['total_seconds'] = round(time.time() - t_start, 1)
    res['timing'] = timing
    res['settings'] = dict(B=B, B_synthetic=B_syn, seed=D.SEED, rows=len(panel), primary_scale=D.PRIMARY_SCALE,
                           normalization=list(D.NORMALIZATION), target=list(D.LESS_SEARCH))
    (OUT / NAME).write_text(json.dumps(rounded(res), indent=1))
    print(json.dumps(rounded({k: res[k] for k in ('contrast_poisson', 'contrast_linear', 'M_raw_cornell',
                                                  'largest_pre_jump_cornell', 'breakdown_decline',
                                                  'breakdown_rise', 'placebo', 'timing')})), flush=True)
    print(f'wrote {OUT / NAME}')
