"""Check known claims without sharing any of their answers with a live judge."""

import json

import pandas as pd
import pytest

from src.fact_shift.labeling.assertion_calibration import calibrate, error_table, template_pairs
from src.fact_shift.labeling.claim_expansion import group_claims
from src.fact_shift.runs.model_calls import LocalModel
from src.fact_shift.labeling.reader_votes import judge_panel


@pytest.fixture
def case():
    claims = [
        ("T", "Riders save.", "Travelers pay less."),
        ("A", "Drivers save.", "Motorists pay less."),
        ("B", "Parking still costs money.", "Parking fees remain."),
    ]
    return dict(
        event_id="one",
        similar_id="A",
        reasons=[
            dict(reason_id=k, definition=sentence, paraphrase=other, target=k == "T", exclude=k == "T")
            for k, sentence, other in claims
        ],
    )


def test_template_balance_and_held_out_variants(case):
    dev = list(template_pairs(case, "pilot"))
    study = list(template_pairs(case, "study"))
    assert len(dev) == len(study) == 32
    assert len({r["text"] for r in dev + study}) == 64
    for style in range(4):
        rows = [r for r in study if r["style"] == style]
        assert len(rows) == 8 and sum(r["gold"]["T"] for r in rows) == 4
    negatives = [r for r in study if not r["gold"]["T"]]
    assert sum(r["challenge"] == "denied" for r in negatives) == 4
    assert sum(r["challenge"] == "uncertain" for r in negatives) == 4
    for row in negatives:
        if row["challenge"] == "switched_claim":
            assert row["gold"]["A"]
    for reason in ("A", "B"):
        assert {r["gold"][reason] for r in study} == {True, False}


def test_only_checked_originals_are_used_and_counts_stay_separate(tmp_path, case):
    docs = pd.DataFrame(
        [
            dict(attempt_id="d1", event_id="one", text="Riders save.", status="complete"),
            dict(attempt_id="d2", event_id="one", text="The vote is soon.", status="complete"),
            dict(attempt_id="d3", event_id="one", text="Drivers save.", status="complete"),
        ]
    )
    plan = docs[["attempt_id", "event_id"]].assign(
        family="Tulu",
        stage="SFT",
        checkpoint="writer",
        brief=["supporting", "supporting", "ruling_out"],
        chat_format="native",
    )
    plan.to_parquet(tmp_path / "attempts.parquet", index=False)
    docs.drop(columns="event_id").to_parquet(tmp_path / "drafts.parquet", index=False)
    model = LocalModel(tmp_path, "practice")
    _, before = judge_panel(
        tmp_path,
        docs,
        [case],
        model,
        practice_key={"d1": {"T": "Riders save."}, "d2": {}, "d3": {"A": "Drivers save."}},
    )
    errors = calibrate(tmp_path, [case], "practice", model, 1)
    examples = pd.read_parquet(tmp_path / "calibration_examples.parquet")
    assert set(examples.attempt_id).isdisjoint(plan.attempt_id)
    assert set(examples.original_id.dropna()) == {"d2"}
    pd.testing.assert_frame_equal(before, pd.read_parquet(tmp_path / "labels.parquet"))
    targets = errors.query("judge == 'panel' and reason_type == 'target'")
    assert len(targets) == 4
    assert set(targets.query("method == 'templates'").positives) == {16}
    matched = targets.query("method == 'insertions'").set_index("brief")
    assert matched.loc["supporting", "positives"] == matched.loc["supporting", "negatives"] == 1
    assert matched.loc["ruling_out", "positives"] == 0
    assert pd.isna(matched.loc["ruling_out", "miss_rate"])
    # A known miss and false alarm for only one judge. The other rates stay fixed.
    target = examples.query("method == 'templates' and brief == 'supporting' and reason_type == 'target'")
    missed, false = target[target.actual].index[0], target[~target.actual].index[0]
    examples.loc[[missed, false], "qwen"] = [False, True]
    summary = error_table(examples)
    rows = summary.query("method == 'templates' and brief == 'supporting' and reason_type == 'target'")
    changed = rows.set_index("judge").loc["qwen"]
    assert changed.miss_rate == changed.false_alarm_rate == 1 / 16
    assert changed.agreement == 30 / 32
    assert rows.set_index("judge").loc["panel", "agreement"] == 1


def test_blind_expansion_merges_paraphrases_and_excludes_denial(case):
    pool = {"one": {"a": "Ridership increases.", "b": "More people ride.", "c": "Riders do not save."}}
    calls = []

    def model(judge, prompt, *, seed):
        assert "stage" not in prompt and "target" not in prompt and "SFT" not in prompt
        calls.append(judge)
        data = json.loads(prompt.splitlines()[-1])
        vote = []
        for uid in data["compare"]:
            same = [k for k in data["against"] if uid == "b" and k == "a" and judge != "qwen"]
            opposite = [k for k, v in data["against"].items() if uid == "c" and v == "Riders save."]
            vote.append(dict(id=uid, same=same, opposite=opposite))
        return dict(text=json.dumps({"matches": vote}), seconds=0.0)

    expanded, _, decisions = group_claims([case], pool, model, 7)
    assert set(calls) == {"gemma", "qwen", "mistral"}
    assert [d["action"] for d in decisions] == ["added", "merged", "denial"]
    assert decisions[0]["reason_id"] == decisions[1]["reason_id"]
    assert expanded[0]["reasons"][-1]["exclude"]
    assert len(case["reasons"]) == 3 and len(expanded[0]["reasons"]) == 5


def test_clean_insertion_needs_all_three_real_readers(case):
    from src.fact_shift.labeling.assertion_calibration import insertion_checks

    docs = pd.DataFrame([dict(attempt_id="d", event_id="one", text="A sentence.", status="complete")])
    plan = docs[["attempt_id", "event_id"]].assign(
        family="Tulu", stage="DPO", checkpoint="writer", brief="supporting", chat_format="native"
    )
    votes = pd.DataFrame(
        [
            dict(attempt_id="d", reason_id=r, judge=j, valid=True, assertion="absent")
            for r in ("T", "A")
            for j in ("gemma", "qwen", "mistral")
        ]
    )

    def selected(v):
        return insertion_checks(plan, [case], docs, v, seed=3).selected.item()

    assert selected(votes)
    assert not selected(votes.replace({"mistral": "unknown"}))
    assert not selected(pd.concat([votes, votes.iloc[:1].assign(assertion="definite")]))


def test_inconsistent_merges_are_unresolved(case):
    pool = {
        "one": {
            "a": "Revenue falls.",
            "b": "Revenue shrinks.",
            "c": "Revenue declines.",
            "d": "A contradictory match.",
        }
    }

    def model(judge, prompt, *, seed):
        data = json.loads(prompt.splitlines()[-1])
        records = []
        for uid in data["compare"]:
            same = [
                k
                for k, v in data["against"].items()
                if (uid, k) in [("b", "a"), ("c", "b")] or (uid == "d" and v == "Drivers save.")
            ]
            opposite = [k for k, v in data["against"].items() if uid == "d" and v == "Riders save."]
            records.append(dict(id=uid, same=same, opposite=opposite))
        return dict(text=json.dumps({"matches": records}), seconds=0.0)

    _, _, decisions = group_claims([case], pool, model, 7)
    assert [r["action"] for r in decisions] == ["added", "merged", "unresolved", "unresolved"]


def test_rescore_long_inventory_in_blocks(tmp_path, case):
    docs = pd.DataFrame([dict(attempt_id="x", event_id="one", text="Riders save.", status="complete")])
    case["reasons"].extend(dict(reason_id=f"r{i}", definition=f"Extra reason {i}.") for i in range(40))
    votes, labels = judge_panel(
        tmp_path,
        docs,
        [case],
        LocalModel(tmp_path, "practice"),
        practice_key={"x": {"T": "Riders save."}},
        prefix="expanded_",
    )
    assert len(labels) == 43 and len(votes) == 129
    assert labels[labels.present].reason_id.tolist() == ["T"]
    assert len(pd.read_parquet(tmp_path / "expanded_judgments.parquet")) == 9
