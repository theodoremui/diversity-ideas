import numpy as np
import pandas as pd
import pytest

from src.fact_shift.analysis.event_intervals import (
    association,
    covariance_directions,
    half_effects,
    intervals,
    quadrants,
    t_interval,
)
from src.fact_shift.analysis.checkpoint_counts import match_rows


def test_event_interval_and_campus_check():
    x = [0.0] * 32 + [0.5] * 32
    frame = pd.DataFrame(
        dict(
            event_id=list(range(64)),
            family="Tulu",
            chat_format="native",
            campus=["North"] * 32 + ["South"] * 32,
            delta_f=x,
            convergence=x,
            n_reasons=[2] * 32 + [12] * 32,
        )
    )
    assert np.round(t_interval(x), 6).tolist() == [0.25, 0.177675, 0.322325]
    table = intervals(frame).set_index("omit")
    assert table.loc["none", "delta_f"] == 0.25
    assert table.loc["none", "both_positive"]
    assert table.loc["South", "n"] == 32 and not table.loc["South", "both_positive"]
    assert table.loc["North", "convergence"] == 0.5
    frame.convergence = -frame.convergence
    assert not intervals(frame).both_positive.any()
    assert intervals(frame).iloc[0].convergence_direction == "negative"
    with pytest.raises(ValueError, match="one paired difference"):
        intervals(pd.concat([frame, frame.iloc[:1]]))


def test_disjoint_half_estimates(tiny_panel):
    rows = match_rows(*tiny_panel)
    # Half 0 gives A gaps +1 then -1. Half 1 has zero gaps.
    rows.loc[~rows.target, "present"] = False
    ids = ["SFT-supporting-0", "SFT-ruling_out-1"]
    rows.loc[rows.attempt_id.isin(ids) & (rows.reason_id == "A"), "present"] = True
    frame = half_effects(rows).iloc[0]
    assert (frame.convergence_0, frame.convergence_1) == (-0.5, 0)
    assert (frame.delta_f_0, frame.delta_f_1) == (0.5, 0)
    # Change every decision from the first set of IDs. Neither second-half value can move.
    for h in (0, 1):
        left = set(rows.loc[rows.half == h, "attempt_id"])
        right = set(rows.loc[rows.half != h, "attempt_id"])
        assert not left.intersection(right)
        changed_rows = rows.copy()
        changed_rows.loc[changed_rows.attempt_id.isin(left), "present"] = True
        changed = half_effects(changed_rows).iloc[0]
        for metric in ("delta_f", "convergence"):
            assert changed[f"{metric}_{1 - h}"] == frame[f"{metric}_{1 - h}"]


def test_shared_event_draws():
    frame = pd.DataFrame(
        dict(
            event_id=[0, 1, 2, 3],
            family="Tulu",
            chat_format="native",
            convergence_0=[1, -1, 0, 0],
            delta_f_1=[0, 1, 1, 1],
            convergence_1=[1, 0, 0, 1],
            delta_f_0=[1, 0, 0, 0],
        )
    )
    draws = np.random.default_rng(9).integers(4, size=(100, 4))
    expected = np.array(
        [
            [
                np.cov(frame.convergence_0.iloc[i], frame.delta_f_1.iloc[i])[0, 1],
                np.cov(frame.convergence_1.iloc[i], frame.delta_f_0.iloc[i])[0, 1],
            ]
            for i in draws
        ]
    )
    a, b = covariance_directions(frame, draws)
    np.testing.assert_allclose([a, b], expected.T)
    result = association(frame.sample(frac=1, random_state=3), 9, draws=100).iloc[0]
    assert result["first"] == pytest.approx(-1 / 3)
    assert result["second"] == pytest.approx(1 / 6)
    assert result.covariance == pytest.approx(-1 / 12)
    np.testing.assert_allclose([result.low, result.high], np.percentile(expected.mean(axis=1), [2.5, 97.5]))


def test_axes_are_not_quadrants():
    frame = pd.DataFrame(
        dict(
            event_id=list("abcdefg"),
            campus="North",
            family="Tulu",
            chat_format="native",
            delta_f=[1, 1, -1, -1, 0, 0, 1],
            convergence=[1, -1, 1, -1, 1, 0, 0],
        )
    )
    counts, axes = quadrants(frame)
    assert counts.iloc[0, 2:].tolist() == [1, 1, 1, 1, 3]
    assert axes.event_id.tolist() == ["e", "f", "g"]


def test_different_inventory_lengths_use_equal_event_weight(tiny_panel):
    """Extra silent reasons change the distance but cannot buy additional event votes."""
    from src.fact_shift.analysis.checkpoint_counts import effects, rates

    base = match_rows(*tiny_panel)
    frames = []
    for i in range(64):
        event = base.copy()
        dpo = event.target & event.stage.eq("DPO") & event.brief.eq("ruling_out")
        event.loc[dpo, "present"] = event.quarter < (1 if i < 32 else 3)
        if i >= 32:
            silent = event[event.reason_id == "B"]
            event = pd.concat([event, *(silent.assign(reason_id=f"extra{j}") for j in range(10))])
        frames.append(event.assign(event_id=str(i)))
    table = effects(rates(pd.concat(frames, ignore_index=True)))
    assert sorted(table.delta_f) == [0] * 32 + [0.5] * 32
    assert table.convergence.mean() == pytest.approx((0.25 / 2 + 0.25 / 12) / 2)
    ci = intervals(table).iloc[0]
    assert np.round([ci.delta_f, ci.delta_f_low, ci.delta_f_high], 6).tolist() == [0.25, 0.177675, 0.322325]
