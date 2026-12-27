"""The frozen field-test decision for grounding (T1a), and its dry run on permitted pre-release text.

This is the code the single held-out run calls for grounding, frozen at the first freeze (Dec 23). It reads
the version 8 panels that grounding_v8.py writes, fits the calendar event study per campus in the primary
unit (distinct documented entities with word count as exposure, designs.PRIMARY_SPEC), and applies rule A:
the campus-level t-test on the three campus contrasts, the straight-line (M = 0) trend-robust limit, the
centred placebo gate and the required-sign variants. The interval at the registered M, the 90 percent
intervals and the breakdown value are reported beside the state. Novelty (T1b), the first stage, T2 and the
secondary tests join at the second freeze.

Subcommands:

    dry-run   The first-freeze dry run. Held-out panels are read only up to 2021, as the guard requires,
              and the calendar is moved back five years so that every step that needs post-release
              semesters runs on real pre-release text: the pseudo-release is spring 2018, the pseudo
              period of less search is spring 2018 to spring 2019, the normalization semesters are fall
              2016 to fall 2017, M uses semesters to fall 2016, the crisis slope is fitted on 2014 to 2016
              and the placebo dates end in fall 2017. Pieces from July 2019 on are left out. Nothing in
              the pseudo-world is evidence about generative AI; the dry run checks that the frozen code
              runs end to end on the held-out campuses, and its log goes into the freeze record.
    run       The held-out run. It refuses to start unless CW_FROZEN_RUN=1, which only the single frozen
              run sets, and reads the panels to 2026 (built by grounding_v8.py under the same setting).
              The pause for the post-release B1 labels is added at the second freeze.

Usage, from the repository root:
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/frozen_run.py dry-run [B]
B defaults to 199 week-bootstrap draws per campus.

Output: data/derived/09_collapse_wild/frozen/<command>_grounding.json and a run log beside it (aggregates
only). No text, title or byline is loaded into the analysis or printed.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd

from src.collapse_wild import field_study_designs as D
from src.collapse_wild import claim_decisions as R
from src.collapse_wild.archive_corpus import DERIVED, NEWS_DIR, OPINION_DIR, snapshot_id
from src.collapse_wild.writer_cohorts import COVERED_FROM

HELD = ('dartmouth', 'upenn', 'utaustin')          # the paper's held-out campuses (settings.PAPER_CAMPUSES)
TEXT_COLUMNS = ['title', 'writer', 'authors']      # never loaded into the analysis
OUT = DERIVED / 'frozen'
PANELS = DERIVED / 'grounding_v8'
# Registered at the first freeze: grounding's M in the primary unit (m_heldout.py --unit distinct, Dec 22).
M_REGISTERED = 0.874
M_FILE = DERIVED / 'heldout' / 'm_grounding_v8_distinct.json'
# The smallest effect of interest is fixed at the second freeze from both local models; until then the
# interim value from the Qwen3 rewrites is used, and power for no effect comes from the second-freeze simulation.
SESOI_FILE = DERIVED / 'rewrites' / 'sesoi_grounding_v8.json'
PINNED = dict(opinion='b0fdb7a496654cf8b490f8a0258e16851c7a5ce2595824b2e3ace59682b01b4c',
              news='c5823806ccbf722864b6775e23992340f69d66e94fb0e23fdcb6f3f73d18ee11')

# The dry run's calendar: every period constant moved back ten semesters (five years).
PSEUDO = dict(LESS_SEARCH=('2018S', '2018F', '2019S'), NORMALIZATION=('2016F', '2017S', '2017F'),
              REFERENCE='2017F', LAST_PRE='2017F', LAST_FOR_M='2016F', SLOPE_YEARS=('2014-01-01', '2017-01-01'))
PSEUDO_STRINGS = {'2022F': '2017F', '2021F': '2016F', '2023S': '2018S', '2019F': '2017F'}
PSEUDO_END = pd.Timestamp('2019-07-01')


@contextmanager
def pseudo_calendar():
    """Move designs.py's period constants and the defaults that hold them back five years, then restore.

    Default arguments are bound when a function is defined, so the defaults that equal a period constant
    are replaced too (for example campus_rr's reference and centred_placebo_gate's real date)."""
    saved_consts = {k: getattr(D, k) for k in PSEUDO}
    old = {id(getattr(D, k)): PSEUDO[k] for k in PSEUDO if not isinstance(getattr(D, k), str)}
    saved_defaults = {}
    for name in dir(D):
        f = getattr(D, name)
        if callable(f) and getattr(f, '__module__', None) == D.__name__ and getattr(f, '__defaults__', None):
            new = tuple(old.get(id(v), PSEUDO_STRINGS.get(v, v) if isinstance(v, str) else v)
                        for v in f.__defaults__)
            if new != f.__defaults__:
                saved_defaults[name] = f.__defaults__
                f.__defaults__ = new
    for k, v in PSEUDO.items():
        setattr(D, k, v)
    try:
        yield sorted(saved_defaults)
    finally:
        for k, v in saved_consts.items():
            setattr(D, k, v)
        for name, d in saved_defaults.items():
            getattr(D, name).__defaults__ = d


def load_panel(campus, last_year):
    p = pd.read_parquet(PANELS / f'{campus}_to{last_year}_panel.parquet')
    p = p.drop(columns=[c for c in TEXT_COLUMNS if c in p])
    if last_year <= 2021:
        assert p.date.max() < pd.Timestamp('2022-01-01'), 'held-out text after 2021 must not be read'
    return p


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def campus_fit(p, B, spec):
    es = D.calendar_event_study(p, **spec)
    draws = D.week_bootstrap(p, B=B, **spec)
    return es, draws


def variant_contrast(p, spec, B=None):
    return D.real_contrast(D.calendar_event_study(p, **spec))


def decide(panels, B, log):
    """T1a's state under rule A from one panel per held-out campus (already through add_keys)."""
    spec = D.PRIMARY_SPEC
    inputs, est = {}, {}
    for c, p in panels.items():
        t0 = time.time()
        inputs[c] = campus_fit(p, B, spec)
        est[c] = D.real_contrast(inputs[c][0])
        log(f'{c}: contrast {est[c]:.4f}, event study and {B} draws in {time.time() - t0:.0f}s')
    test = {d: D.campus_test(est, d, 0.025) for d in R.DIRECTIONS}
    start = {c: COVERED_FROM[c] for c in panels}
    gate = D.centred_placebo_gate({c: es for c, (es, _) in inputs.items()}, start=start)
    mean = float(np.mean(list(est.values())))
    ci0 = D.robust_interval(inputs, 0.0)
    ciM = D.robust_interval(inputs, M_REGISTERED)
    ci90 = D.robust_interval(inputs, M_REGISTERED, alpha=0.05)
    t0 = time.time()
    bd = {d: D.breakdown_value(inputs, d) for d in R.DIRECTIONS}
    log(f'breakdown values {bd} in {time.time() - t0:.0f}s')
    # required-sign variants (reading_rule.SIGN_VARIANTS['T1a'] and OUTCOME_VARIANTS['grounding'])
    variants = {}
    variants['no_exposure'] = float(np.mean([variant_contrast(p, dict(spec, exposure=None)) for p in panels.values()]))
    variants['no_flashpoint'] = float(np.mean([variant_contrast(p[~p.flash.astype(bool)], spec)
                                               for p in panels.values()]))
    pooled = pd.concat(panels.values())
    dropped, survivors = D.drop_high_crisis(pooled)
    variants['no_high_crisis'] = float(np.mean([variant_contrast(dropped[dropped.campus == c], spec)
                                                for c in panels]))
    variants['no_dartmouth'] = float(np.mean([est[c] for c in panels if c != 'dartmouth']))
    if all('q_newsref_distinct' in p for p in panels.values()):
        variants['news_reference'] = float(np.mean([variant_contrast(p, D.NEWSREF_SPEC) for p in panels.values()]))
    else:
        variants['news_reference'] = None
        log('panels lack q_newsref_distinct: rebuild them with grounding_v8.py panel')
    # wording table (reported only)
    words = dict(linear=float(np.mean([D.real_contrast(D.calendar_event_study(p, 'linear', **spec))
                                       for p in panels.values()])),
                 sentence_unit=float(np.mean([variant_contrast(p, D.SENTENCE_SPEC) for p in panels.values()])),
                 article_weights=float(np.mean([variant_contrast(p, dict(spec, equal=False))
                                                for p in panels.values()])))
    sesoi_file = json.loads(SESOI_FILE.read_text()) if SESOI_FILE.exists() else {}
    sesoi = (sesoi_file.get('distinct_per_word') or {}).get('sesoi_log')
    crit90 = D.im_critical_value(len(est), 0.05)
    se = test['decline']['se']
    ev = R.Evidence(test='T1a', estimate=mean, outcome='grounding',
                    rejects={d: test[d]['reject'] for d in R.DIRECTIONS},
                    straight={'decline': ci0['upper'], 'rise': ci0['lower']},
                    robust={'decline': ciM['upper'], 'rise': ciM['lower']}, breakdown=bd, M=M_REGISTERED,
                    placebo={d: gate[d] for d in R.DIRECTIONS}, variants=variants, crisis_survivors=survivors,
                    power=None, sesoi=sesoi,
                    interval90=(mean - crit90 * se, mean + crit90 * se) if se is not None else None,
                    robust90=(ci90['lower'], ci90['upper']))
    state = R.test_state(ev)
    claim = R.claim({'first_stage': 'not_read', 'T1a': state['state'], 'T1b': 'not_read', 'T2': 'not_read',
                     'T5': 'not_read', 'T6': 'not_read'})
    return dict(unit=spec, campus_contrasts=est, mean=mean,
                campus_test={d: {k: test[d][k] for k in ('se', 't', 'df', 'p', 'reject')} for d in R.DIRECTIONS},
                straight_M0={k: ci0[k] for k in ('centre', 'lower', 'upper', 'bias', 'se')},
                at_registered_M={k: ciM[k] for k in ('centre', 'lower', 'upper', 'bias', 'se', 'M')},
                interval90_at_M=(ci90['lower'], ci90['upper']), breakdown=bd,
                placebo=dict(decline=gate['decline'], rise=gate['rise'], real_centred=gate['real_centred'],
                             placebo_centred=gate['placebo_centred']),
                variants=variants, crisis_survivors=survivors, wording_variants=words, sesoi=sesoi,
                sesoi_interim=sesoi_file.get('interim'), state=state, claim_with_only_T1a=claim,
                per_campus_M={c: D.smoothness_M(es) for c, (es, _) in inputs.items()})


def git_state():
    head = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    dirty = subprocess.run(['git', 'status', '--porcelain', '--', 'src', 'scripts', 'tests'], capture_output=True,
                           text=True, cwd=ROOT).stdout.strip()
    return dict(commit=head, uncommitted_code_files=len(dirty.splitlines()) if dirty else 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['dry-run', 'run'])
    ap.add_argument('B', nargs='?', type=int, default=199)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    stem = f"{a.cmd.replace('-', '_')}_grounding"
    log_path = OUT / f'{stem}.log'
    log_file = open(log_path, 'w')

    def log(msg):
        line = f'{time.strftime("%Y-%m-%d %H:%M:%S")} {msg}'
        print(line, flush=True)
        log_file.write(line + '\n')
        log_file.flush()

    t0 = time.time()
    snaps = dict(opinion=snapshot_id(OPINION_DIR), news=snapshot_id(NEWS_DIR))
    log(f'git {git_state()}')
    log(f'snapshots {snaps}; pinned match: {snaps == PINNED}')
    if snaps != PINNED:
        raise SystemExit('the archive snapshots differ from the pinned ones; stop and check before any run')
    m_file = json.loads(M_FILE.read_text())
    log(f"registered M {M_REGISTERED}; recomputed pooled M in the file {m_file['pooled']['M']:.4f}")
    if a.cmd == 'run':
        if os.environ.get('CW_FROZEN_RUN') != '1':
            raise SystemExit('the held-out run starts only with CW_FROZEN_RUN=1, set by the single frozen run')
        last_year, calendar = 2026, None
    else:
        last_year, calendar = 2021, pseudo_calendar
    panels, inputs_hash = {}, {}
    for c in HELD:
        path = PANELS / f'{c}_to{last_year}_panel.parquet'
        inputs_hash[c] = file_hash(path)
        p = load_panel(c, last_year)
        if a.cmd == 'dry-run':
            p = p[p.date < PSEUDO_END]
        panels[c] = p
        log(f'{c}: panel {path.name} sha256 {inputs_hash[c][:16]}, {len(p)} rows '
            f'({int((p.desk == "opinion").sum())} opinion), q_newsref_distinct present: {"q_newsref_distinct" in p}')
    if calendar:
        with calendar() as changed:
            log(f'pseudo-calendar: constants {PSEUDO}; defaults moved in {sorted(changed)}')
            panels = {c: D.add_keys(p, first={c: COVERED_FROM[c]}) for c, p in panels.items()}
            res = decide(panels, a.B, log)
    else:
        panels = {c: D.add_keys(p, first={c: COVERED_FROM[c]}) for c, p in panels.items()}
        res = decide(panels, a.B, log)
    res.update(command=a.cmd, B=a.B, last_year_read=last_year, snapshots=snaps, panel_sha256=inputs_hash,
               git=git_state(), seconds=round(time.time() - t0), created=time.strftime('%Y-%m-%d %H:%M'),
               pseudo_calendar=PSEUDO if calendar else None)
    (OUT / f'{stem}.json').write_text(json.dumps(res, indent=1, default=str))
    log(f"state {res['state']['state']}; reasons {res['state']['reasons']}")
    log(f"claim row {res['claim_with_only_T1a']['row']}; done in {res['seconds']}s")


if __name__ == '__main__':
    main()
