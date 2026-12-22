"""M for grounding from pooled held-out text before 2022 (task 4 of 09_analysis_tasks.md).

The plan sets M, the largest change in slope between adjacent pre-release semesters, from the pooled
event study on the held-out campuses (Dartmouth, Penn and UT Austin). Before the run the code may read
held-out text only to 2021, so the panels end in fall 2021 and the committed reference semester (fall
2022) is not in the grid. The fit therefore leaves out fall 2021 instead. This changes only a constant
shift of every semester effect, and second differences and jumps between semesters do not depend on that
shift, so M and the largest jump are the same as under the committed reference.

The script reads the version 8 panels written by grounding_v8.py (scores, dates and covariates; titles and
bylines are dropped on loading), computes no outcome after 2021 and prints only aggregates.

Usage, from the repository root:
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/m_heldout.py [B]
B is the number of week-bootstrap draws used for the spread of M (default 99).

Output: data/derived/09_collapse_wild/heldout/m_grounding_v8.json (Git ignores it).
"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd

from src.collapse_wild import designs as D
from src.collapse_wild.corpus import DERIVED
from src.collapse_wild.writers import COVERED_FROM

HELD = ('dartmouth', 'upenn', 'utaustin')
TEXT_COLUMNS = ['title', 'writer', 'authors']
OUT = DERIVED / 'heldout' / 'm_grounding_v8.json'


def load(campus):
    p = pd.read_parquet(DERIVED / 'grounding_v8' / f'{campus}_to2021_panel.parquet')
    p = p.drop(columns=[c for c in TEXT_COLUMNS if c in p])
    assert p.date.max() < pd.Timestamp('2022-01-01'), 'held-out text after 2021 must not be read'
    return p


def summary(es):
    d2 = D.second_differences(es)
    return dict(M=D.smoothness_M(es), largest_jump=D.largest_pre_jump(es),
                semester_of_M=str(d2.abs().idxmax()) if len(d2) else None, n_second_differences=len(d2),
                effects={s: (None if pd.isna(v) else round(float(v), 4)) for s, v in es.items()})


def main():
    B = int(next((a for a in sys.argv[1:] if not a.startswith('--')), 99))
    D.REFERENCE = '2021F'   # see the docstring: M does not depend on the reference semester
    t0 = time.time()
    first = {c: COVERED_FROM[c] for c in HELD}
    panels = {c: D.add_keys(load(c), first=first) for c in HELD}
    res = dict(reference_used='2021F', first_semester=first, B=B, per_campus={}, rows={})
    for c, p in panels.items():
        res['rows'][c] = dict(news=int((p.desk != 'opinion').sum()), opinion=int((p.desk == 'opinion').sum()))
        res['per_campus'][c] = summary(D.calendar_event_study(p))
    pooled = pd.concat(panels.values(), ignore_index=True)
    es = D.calendar_event_study(pooled)
    res['pooled'] = summary(es)
    draws = D.week_bootstrap(pooled, B=B)
    Ms = np.array([D.smoothness_M(pd.Series(r, index=es.index)) for r in np.asarray(draws)])
    res['pooled_bootstrap_M'] = dict(median=float(np.nanmedian(Ms)), p05=float(np.nanpercentile(Ms, 5)),
                                     p95=float(np.nanpercentile(Ms, 95)))
    ms = [res['per_campus'][c]['M'] for c in HELD]
    res['campus_spread_M'] = dict(min=min(ms), max=max(ms))
    res['seconds'] = round(time.time() - t0)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k not in ('per_campus', 'pooled')}, indent=1))
    for c in HELD:
        r = res['per_campus'][c]
        print(c, 'M', round(r['M'], 3), 'at', r['semester_of_M'], 'largest jump', round(r['largest_jump'], 3))
    print('pooled M', round(res['pooled']['M'], 3), 'at', res['pooled']['semester_of_M'],
          'largest jump', round(res['pooled']['largest_jump'], 3))


if __name__ == '__main__':
    main()
