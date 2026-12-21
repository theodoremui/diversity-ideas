from itertools import product

import numpy as np
import pandas as pd
import pytest

from src.fact_shift.analysis.checkpoint_counts import match_rows
from src.fact_shift.analysis.pilot_decision import decision, screening_yield
from src.fact_shift.analysis.design_simulation import (
    _pair_counts,
    pilot_simulation,
    profiles,
    v2_simulation,
)


def test_v2_replay():
    table = v2_simulation()
    assert table.both.tolist() == [0.0005, 0.5825, 0.988, 0, 0.95, 1]


def test_opposed_and_shared_mentions():
    p = np.full((2, 16), 0.5)
    rng = np.random.default_rng(123)
    identical = _pair_counts(rng, 8, p, 1)
    opposed = _pair_counts(rng, 8, p, -1)
    assert (identical[..., 0] == identical[..., 1]).all()
    assert (opposed[..., 0] + opposed[..., 1] == 8).all()


def test_pilot_errors_and_capacity(tiny_panel):
    profile = profiles(match_rows(*tiny_panel))
    assert profile.design_d.mean() == 0.125 and profile.f_sft.mean() == 0.25
    # Force a false alarm in every DPO draft, including under the no-change scenario.
    errors = pd.DataFrame(
        [
            dict(stage=s, brief=b, reason_type=r, miss=0.0, alarm=int(s == "DPO" and r == "target"))
            for s, b, r in product(("SFT", "DPO"), ("supporting", "ruling_out"), ("target", "other"))
        ]
    )
    output = pilot_simulation(profile, errors, 99, 0.01, 0.15, runs=16)
    assert output[output.scenario == "no change"].observed_f.mean() == pytest.approx(0.75, abs=0.01)
    assert not output[output.scenario == "planned"].feasible.any()


def test_yield_counts_groups_once_and_excludes_development(tmp_path):
    frame = pd.DataFrame(
        dict(
            status=["accept", "eligible", "eligible", "eligible"],
            partition=["pilot", "sealed", "sealed", "sealed"],
            group_id=["a", "b", "b", "a"],
            order=[0, 1, 2, 3],
        )
    )
    frame.to_parquet(tmp_path / "events.parquet")
    frame.to_parquet(tmp_path / "source_manifest.parquet")
    out = screening_yield(tmp_path)
    assert out["fresh_groups"] == 1 and out["eligible_events"] == 4


def test_pilot_limits_and_explicit_signoff():
    criteria = dict(
        min_delta_f=0.05,
        min_convergence=0.01,
        max_margin_f=0.03,
        max_margin_c=0.005,
        min_joint_detection=0.80,
        max_null_detection=0.01,
        max_panel_error=0.1,
        available_serial_hours=10,
        additional_serial_hours=1,
        reviewed_prompts_and_votes=True,
        definitions_settled=True,
        shared_format_validated=True,
        decision="proceed",
        rationale="Reviewed the pilot together.",
    )
    sim = pd.DataFrame(
        dict(
            scenario=["planned", "no change"],
            drafts=64,
            feasible=True,
            both=[0.9, 0.001],
            margin_f=0.025,
            margin_c=0.004,
        )
    )
    args = [criteria, dict(accepted_events=8, fresh_groups=70), dict(switched=0.05), 8, sim, ["Olmo"]]
    assert decision(*args)["decision"] == "proceed"
    for key, value in [
        ("reviewed_prompts_and_votes", False),
        ("shared_format_validated", False),
        ("max_panel_error", 0.04),
        ("available_serial_hours", 8),
        ("max_margin_c", 0.002),
        ("decision", "revise"),
    ]:
        assert decision({**criteria, key: value}, *args[1:])["decision"] == "revise"
    args[1]["fresh_groups"] = 63
    assert decision(*args)["decision"] == "revise"
    with pytest.raises(ValueError):
        decision({**criteria, "min_joint_detection": 80}, *args[1:])


@pytest.mark.parametrize("some_insertions", [True, False])
def test_throughput_budgets_full_insertion_pairs(tmp_path, some_insertions):
    from src.fact_shift.analysis.pilot_decision import throughput

    for name, calls, seconds in [
        ("drafts", 4, 1),
        ("judgments", 12, 2),
        ("expanded_judgments", 12, 3),
        ("templates_judgments", 96, 2),
        ("insertions_judgments", 6, 4),
    ]:
        if name.startswith("insertions") and not some_insertions:
            continue
        pd.DataFrame(
            dict(seconds=[seconds] * calls, input_tokens=[10] * calls, output_tokens=[4] * calls)
        ).to_parquet(tmp_path / (name + ".parquet"))
    table = throughput(tmp_path).set_index("task")
    assert table.at["drafts", "study_calls"] == 4 * 32
    assert table.at["insertions_judgments", "study_calls"] == 96 * 8
    slowest = 4 if some_insertions else 3
    assert table.at["insertions_judgments", "study_serial_hours"] == 96 * 8 * slowest / 3600


def test_insertions_affect_pilot_limits(tmp_path):
    from src.fact_shift.analysis.pilot_decision import calibration_limits

    frame = pd.DataFrame(
        [
            dict(
                family="Tulu",
                chat_format="native",
                stage="DPO",
                brief="ruling_out",
                reason_type="target",
                method=m,
                judge="panel",
                negatives=16,
                positives=16,
                misses=0,
                false_alarms=int(m == "insertions") * 8,
            )
            for m in ["templates", "insertions"]
        ]
    )
    frame.assign(challenge="switched_claim", actual=False, panel=False).to_parquet(
        tmp_path / "calibration_examples.parquet"
    )
    limits = calibration_limits(tmp_path, frame)
    assert limits["alarm"] == 0
    assert limits["insertion_alarm"] == 0.5
