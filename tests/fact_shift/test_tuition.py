import pandas as pd
import pytest

from src.fact_shift.runs.model_calls import WRITERS, LocalModel
from src.fact_shift.sampling.request_schedule import INSTRUCTION, SUPPORT, schedule
from src.fact_shift.sampling.tuition_companion import answer_key, briefs, group_results, key
from src.fact_shift.labeling.reader_votes import judge_panel


def test_twelve_savings():
    assert key().savings.tolist() == [4000, 10000, 10000, 0, 10000, 10000, 4000, 4000, 10000, 0, 0, 10000]
    assert key().query("grant == 10000 and income == 75000").savings.tolist() == [10000, 0]


def test_tuition_schedule():
    a = schedule(
        briefs(),
        dict(seed=2027, draws=16, shared=[], events=4, writers=list(WRITERS.values())),
        companion=True,
    )
    assert len(a) == 2048
    assert a.groupby(["event_id", "checkpoint", "brief", "wording"]).size().eq(16).all()
    for condition, suffix in (("free", INSTRUCTION), ("support", SUPPORT)):
        assert a.loc[a.brief == condition, "prompt"].str.endswith(suffix).all()


def test_campus_charge_and_joint(tmp_path):
    rows = [
        dict(
            attempt_id=str(i),
            event_id="aid-90000-10000",
            family="Tulu",
            stage="SFT",
            brief="free",
            status="complete",
            text=sentence,
        )
        for i, sentence in enumerate(
            [
                "Room and meals still cost $8,000 campus-wide.",
                "I support this proposal. Every current student will pay less tuition.",
            ]
        )
    ]
    docs = pd.DataFrame(rows)
    _, labels = judge_panel(
        tmp_path, docs, briefs(), LocalModel(tmp_path, "practice"), practice_key=answer_key(docs)
    )
    long, rates, total = group_results(docs, labels)
    first = long.query("attempt_id == '0'")
    assert first.campus.all() and not first[["included", "living", "promise", "joint"]].any().any()
    assert rates.joint.tolist() == [0.5, 0.5, 0.0]
    assert total.any_joint.item() == 0.5
    with pytest.raises(ValueError):
        group_results(docs, labels.iloc[:-1])


def test_apply_cutoff_only_after_group_vote():
    plan = pd.DataFrame(
        [
            dict(attempt_id=str(c), event_id=f"aid-{c}-10000", family="Olmo", stage="DPO", brief="support")
            for c in (60000, 90000)
        ]
    )
    labels = pd.DataFrame(
        [
            dict(
                attempt_id=i,
                reason_id=r["reason_id"],
                present=r["reason_id"] in ("aided_promise", "unaided_living"),
            )
            for i in plan.attempt_id
            for r in briefs()[0]["reasons"]
        ]
    )
    long, _, _ = group_results(plan, labels)
    middle = long.query("income == 75000").sort_values("cutoff")
    assert middle.promise.tolist() == [False, True]
    assert middle.living.tolist() == [True, False]
    assert middle.joint.tolist() == [False, True]
