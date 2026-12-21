import pytest

from src.fact_shift.analysis.checkpoint_counts import effects, match_rows, rates


def test_one_count_per_attempt(tiny_panel):
    cases, plan, drafts, labels = tiny_panel
    original = effects(rates(match_rows(*tiny_panel))).iloc[0]
    assert original.d_sft == 0.125  # A contributes 0.25 and B contributes 0.
    # Deliberately include stray affirmative labels for a refusal and an empty reply.
    drafts.loc[:3, "text"] = ["Reason T. Reason T.", "No thanks.", "", "Reason T. I also"]
    drafts.loc[:3, "status"] = ["complete", "refusal", "empty", "truncated"]
    rows = match_rows(*tiny_panel)
    table = rates(rows)
    t = table.query("stage == 'SFT' and brief == 'supporting' and target")
    assert (t.hits.sum(), t.n.sum()) == (2, 4)
    event = effects(table).iloc[0]
    assert event.v_sft == 2 / 4
    assert event.d_sft == 0  # The refusal and empty reply also lose their A labels.
    with pytest.raises(ValueError, match="Missing attempt"):
        match_rows(cases, plan, drafts.iloc[:-1], labels)


def test_every_attempt_and_reason_is_required(tiny_panel):
    import pandas as pd

    cases, plan, drafts, labels = tiny_panel
    for bad in (
        labels.iloc[1:],
        pd.concat([labels, labels.iloc[:1]]),
        labels.loc[labels.reason_id != "B"],
        labels.assign(reason_id="foreign"),
    ):
        with pytest.raises(ValueError, match="label"):
            match_rows(cases, plan, drafts, bad)
    labels.loc[0, "attempt_id"] = "calibration"
    with pytest.raises(ValueError, match="extra label"):
        match_rows(*tiny_panel)


def test_subsets_keep_undefined_cells(tiny_panel):
    import numpy as np

    rows = match_rows(*tiny_panel)
    rows.loc[(rows.stage == "DPO") & (rows.brief == "supporting"), "status"] = "truncated"
    result = effects(rates(rows, complete_only=True)).iloc[0]
    assert np.isnan(result.v_dpo)
    assert np.isnan(result.convergence)
    assert result.delta_f == 0.25
    assert result.d_sft == 0.125
    assert effects(rates(rows)).iloc[0].v_dpo == 0.75


def test_target_hedging_and_unresolved(tiny_panel):
    rows = match_rows(*tiny_panel)
    missing = (rows.attempt_id == "SFT-ruling_out-1") & rows.target
    rows.loc[missing, ["inclusive", "unresolved"]] = True
    rows.loc[~rows.target, "inclusive"] = False
    for rule in ("inclusive", "unresolved"):
        result = effects(rates(rows, rule=rule)).iloc[0]
        assert result.f_sft == 0.5 and result.convergence == 0.125
    assert effects(rates(rows)).iloc[0].f_sft == 0.25
