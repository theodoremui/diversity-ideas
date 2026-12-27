"""Exact Cornell reproduction for the first freeze (plan Section 6.3; CLAUDE.md, code conventions).

At the first freeze `src/collapse_wild/` is the reference implementation. These tests recompute Cornell's
development numbers from the frozen code and the frozen Cornell panel and compare them with the values
committed beside this file (frozen_cornell_expected.json, aggregates only). Every number must agree to
the last digit apart from floating-point rounding (relative 1e-12).

The tests read local derived files under data/, which Git ignores, and are skipped where those files are
missing (for example on a fresh clone). They load no model and need no network. To write the expected
values at the freeze, from the repository root:

    uv run --frozen --group collapse-wild python tests/collapse_wild/test_frozen_cornell.py --write
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.collapse_wild import field_study_designs as D  # noqa: E402
from src.collapse_wild.archive_corpus import DERIVED  # noqa: E402

PANEL = DERIVED / 'grounding_v8' / 'cornell_to2026_panel.parquet'
EXPECTED = Path(__file__).with_name('frozen_cornell_expected.json')
TEXT_COLUMNS = ['title', 'writer', 'authors']
B = 19
REL = 1e-12

pytestmark = pytest.mark.skipif(not PANEL.exists(), reason='the Cornell version 8 panel is not on this machine')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def cornell_numbers():
    """Cornell aggregates from the frozen code: panel totals, event studies, bootstrap, placebo, intervals."""
    raw = pd.read_parquet(PANEL)
    p = raw.drop(columns=[c for c in TEXT_COLUMNS if c in raw])
    out = dict(panel_sha256=sha(PANEL), rows={k: int(v) for k, v in p.desk.value_counts().sort_index().items()})
    for col in ('q', 'q_distinct', 'q_state', 'q_newsref', 'q_newsref_distinct', 'q_xfit', 'q_opquotes',
                'n_sent', 'words'):
        if col in p:
            out[f'sum_{col}'] = float(p[col].astype(float).sum())
    k = D.add_keys(p)
    for name, spec in (('primary', D.PRIMARY_SPEC), ('sentence', D.SENTENCE_SPEC)):
        es = D.calendar_event_study(k, **spec)
        out[f'event_study_{name}'] = {s: (None if pd.isna(v) else float(v)) for s, v in es.items()}
        out[f'contrast_{name}'] = D.real_contrast(es)
        out[f'crisis_beta_{name}'] = float(es.attrs['crisis_beta'])
        out[f'M_{name}'] = float(D.smoothness_M(es))
    es = D.calendar_event_study(k, **D.PRIMARY_SPEC)
    draws = D.week_bootstrap(k, B=B, **D.PRIMARY_SPEC)
    out['bootstrap_contrast_sd'] = float(np.std([D.real_contrast(draws.iloc[i]) for i in range(B)], ddof=1))
    gate = D.centred_placebo_gate({'cornell': es})
    out['placebo_real_centred'] = float(gate['real_centred'])
    out['placebo_centred'] = gate['placebo_centred']
    ci0 = D.robust_interval({'cornell': (es, draws)}, 0.0)
    out['straight_M0'] = {x: float(ci0[x]) for x in ('centre', 'lower', 'upper')}
    return out


def _compare(a, b, path='root'):
    if isinstance(a, dict):
        assert set(a) == set(b), f'{path}: keys differ'
        for key in a:
            _compare(a[key], b[key], f'{path}.{key}')
    elif isinstance(a, float) and isinstance(b, (int, float)):
        assert b == pytest.approx(a, rel=REL, abs=1e-15), f'{path}: {b} != {a}'
    else:
        assert a == b, f'{path}: {b} != {a}'


@pytest.fixture(scope='module')
def numbers():
    return cornell_numbers()


@pytest.mark.skipif(not EXPECTED.exists(), reason='expected values are written at the freeze')
def test_panel_is_the_frozen_one(numbers):
    assert numbers['panel_sha256'] == json.loads(EXPECTED.read_text())['panel_sha256']


@pytest.mark.skipif(not EXPECTED.exists(), reason='expected values are written at the freeze')
def test_cornell_numbers_reproduce_exactly(numbers):
    _compare(json.loads(EXPECTED.read_text()), numbers)


if __name__ == '__main__' and '--write' in sys.argv:
    EXPECTED.write_text(json.dumps(cornell_numbers(), indent=1))
    print(f'wrote {EXPECTED.relative_to(ROOT)}')
