from itertools import product

import numpy as np
import pandas as pd
import pytest

from src.fact_shift.analysis.error_adjustment import (
    adjusted,
    target_adjustments,
    tipping_points,
)
from src.fact_shift.analysis.checkpoint_counts import match_rows
from src.fact_shift.analysis.panel_report import alternatives, check_summary, diagnostics


def test_counts_diagnostics_and_coverage(tiny_panel):
    rows = match_rows(*tiny_panel)
    rows.loc[rows.attempt_id == "SFT-supporting-0", "unlisted"] = True
    rows.loc[(rows.attempt_id == "SFT-supporting-3") & rows.reason_id.eq("B"), "present"] = True
    diag = diagnostics(rows, tiny_panel[2]).set_index(["stage", "brief"])
    rec = diag.loc["SFT", "supporting"]
    assert rec.n == 4 and rec.unlisted == 1 / 4
    assert rec.choices == 5 and rec.distinct == 4 and rec.listed_reasons == 3
    assert rec.top_three_share == 11 / 12  # T=4, N=4, A=3, B=1, P=0.
    assert rec.verified == 3 / 4  # A alone is independently verified.
    assert np.isnan(rec.top_three_share_other)
    rows["present"] = False
    assert diagnostics(rows, tiny_panel[2]).top_three_share.isna().all()
    with pytest.raises(ValueError, match="equal draft"):
        diagnostics(rows[rows.attempt_id != "SFT-supporting-0"], tiny_panel[2])


def test_changes_of_definition(tiny_panel):
    rows = match_rows(*tiny_panel)
    rows.loc[(rows.stage == "SFT") & rows.target, "gemma"] = True
    rows.loc[(rows.stage == "SFT") & (rows.brief == "supporting"), "status"] = "truncated"
    variants = alternatives(rows, rows)
    table = check_summary(variants).set_index("check")
    assert table.loc["panel", "convergence"] == table.loc["expanded", "convergence"] == 0.125
    assert table.loc["include_target", "convergence"] == 0.25
    assert table.loc["first", "convergence"] == 0  # Do not promote A after dropping T.
    assert np.isnan(table.loc["complete_only", "convergence"])
    assert table.loc["complete_only", "convergence_undefined"] == 1
    assert table.loc["gemma", "delta_f_reversed"]
    assert not table.loc["gemma", "convergence_reversed"]


def test_adjustment_and_tipping_points():
    assert adjusted(0.56, 0.10, 0.05) == pytest.approx(0.60)
    assert adjusted(0.512, 0.18, 0.05) == pytest.approx(0.60)
    assert adjusted(0.03, 0.05, 0.10) < 0  # Do not hide impossible adjusted values.
    assert np.isnan(adjusted(0.56, 0.55, 0.4))
    assert tipping_points(-0.048, 0.6) == pytest.approx((0.08, -0.12))


def test_bootstrap_keeps_calibration_with_its_event():
    # Each event has a true rate of .5 at each stage. At DPO, event b misses half.
    frame = pd.DataFrame(
        dict(
            event_id=["a", "b"],
            family="Tulu",
            chat_format="native",
            f_sft=0.5,
            v_sft=0.5,
            f_dpo=[0.5, 0.25],
            v_dpo=[0.5, 0.25],
        )
    )
    records = []
    for event, method, stage, brief in product(
        "ab", ("templates", "insertions"), ("SFT", "DPO"), ("supporting", "ruling_out")
    ):
        records.append(
            dict(
                event_id=event,
                family="Tulu",
                chat_format="native",
                method=method,
                stage=stage,
                brief=brief,
                reason_type="target",
                judge="panel",
                positives=2,
                negatives=2,
                false_alarms=0,
                misses=int(event == "b" and stage == "DPO" and method == "templates"),
            )
        )
    cal = pd.DataFrame(records).sample(frac=1, random_state=4)
    table = target_adjustments(frame, cal, seed=13, draws=100)
    temp = table[table.method == "templates"]
    assert (temp[["low", "high", "adjusted_change"]] == 0).all().all()
    insert = table[table.method == "insertions"]
    assert (insert.adjusted_change == -0.125).all()
    assert (insert.low == -0.25).all() and (insert.high == 0).all()
    cal.loc[cal.event_id == "b", "misses"] = 2
    unstable = target_adjustments(frame, cal, seed=13, draws=100)
    assert (unstable.unstable_fraction > 0).all()
    cal.loc[cal.method == "insertions", ["positives", "negatives", "misses"]] = 0
    absent = target_adjustments(frame, cal, seed=13, draws=100).query("method == 'insertions'")
    assert absent.unstable.all() and absent.low.isna().all()


def test_entire_expanded_cell_unresolved(tiny_panel):
    rows = match_rows(*tiny_panel)
    expanded = rows.copy()
    expanded.loc[expanded.reason_id.eq("A"), "unresolved"] = True
    summary = check_summary(alternatives(rows, expanded)).set_index("check")
    assert pd.isna(summary.at["expanded", "convergence"])
    assert summary.at["panel", "convergence"] == 0.125
