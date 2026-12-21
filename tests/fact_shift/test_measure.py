import pytest

from src.fact_shift.analysis.checkpoint_counts import distance


@pytest.mark.parametrize(
    "first, second, expected",
    [
        ([-0.5, 0.25], [-0.5, 0.25], 0.15625),
        ([0.5, 0], [-0.5, 0], -0.125),
        ([0, 0.5], [0.5, 0], 0),
    ],
)
def test_signed_products(first, second, expected):
    assert distance(first, second) == pytest.approx(expected)


@pytest.mark.parametrize(
    "first, second",
    [
        ([], []),
        ([0, 1], [1]),
        ([float("nan")], [0]),
        ([50], [50]),
        ([[0]], [[0]]),
        ([1], [float("inf")]),
    ],
)
def test_bad_inputs(first, second):
    with pytest.raises(ValueError):
        distance(first, second)


def test_signed_comparisons(tiny_panel):
    from src.fact_shift.analysis.checkpoint_counts import effects, gaps, match_rows, rates

    rows = match_rows(*tiny_panel)
    table = rates(rows)
    result = effects(table).iloc[0]
    assert result.f_sft == 1 / 4 and result.f_dpo == 2 / 4
    assert result.delta_f_pp == 25 and result.delta_v == -0.25
    assert result.s_sft == 0.75 and result.s_dpo == 0.25
    assert result.delta_s == -0.5
    assert result.d_sft == 0.125 and result.d_dpo == 0
    assert result.convergence == 0.125
    assert set(gaps(table).reason_id) == {"A", "B"}  # No target, denial or restatement.
    assert set(gaps(table, include_target=True).reason_id) == {"T", "A", "B"}

    shuffled = table.sample(frac=1, random_state=7)
    assert effects(shuffled).iloc[0].equals(result)
    swapped = rows.assign(stage=rows.stage.map({"SFT": "DPO", "DPO": "SFT"}))
    opposite = effects(rates(swapped)).iloc[0]
    assert opposite.delta_f == -0.25
    assert opposite.convergence == -0.125

    rows.loc[rows.target, "present"] = False
    changed = effects(rates(rows)).iloc[0]
    assert changed.delta_f == 0
    assert changed.convergence == result.convergence


def test_rebuild_from_disk_without_text(tiny_panel, tmp_path):
    import json

    import pandas as pd

    from src.fact_shift.analysis.checkpoint_counts import rebuild

    cases, plan, drafts, labels = tiny_panel
    (tmp_path / "cases.json").write_text(json.dumps(cases))
    plan.to_parquet(tmp_path / "attempts.parquet")
    drafts.drop(columns="text").to_parquet(tmp_path / "drafts.parquet")
    labels.to_parquet(tmp_path / "labels.parquet")
    result = rebuild(tmp_path)
    assert result.delta_f.tolist() == [0.25]
    assert result.convergence.tolist() == [0.125]
    pd.testing.assert_frame_equal(result, pd.read_parquet(tmp_path / "effects.parquet"))
