"""Truth keys, the two-repair limit and sampling after development."""

import json
from collections import Counter
from copy import deepcopy

import pandas as pd
import pytest

from src.fact_shift.sampling import fictional_cases as c
from src.fact_shift.runs.model_calls import LocalModel


@pytest.fixture
def row():
    return dict(
        event_id="e1",
        group_id="g1",
        campus="Maple",
        topic="tuition",
        source_id="s1",
        argument_id="a1",
        url="u1",
        passage="Vote to scrap fees because aid falls short.",
        policy="Eliminate tuition",
        number="$6,000",
        reason="A smaller bill",
    )


@pytest.fixture
def practice(row, tmp_path):
    case, _ = c.review_event(row, "practice", LocalModel(tmp_path, "practice"))
    return case


@pytest.mark.parametrize(
    "before,after", [("$8,000", "$8,001"), ("full tuition", "already full tuition")]
)
def test_one_edit_only(practice, before, after):
    c.check_pair(practice)
    briefs = practice["briefs"]["ruling_out"]
    briefs[0] = briefs[0].replace(before, after)
    with pytest.raises(ValueError, match="outside"):
        c.check_pair(practice)


def test_extra_slot_reversed_truth_and_missing_alternative(practice):
    case = deepcopy(practice)
    case["templates"][0] += " Fee: {value}"
    with pytest.raises(ValueError, match="slot"):
        c.check_pair(case)
    case = deepcopy(practice)
    case["supporting"] = 10000
    with pytest.raises(ValueError, match="switch"):
        c.check_pair(case)
    original = practice["review"][0]
    others = original["reasons"]["list"]
    for item in others:
        item["verified"] = False
    with pytest.raises(ValueError, match="verified"):
        c._inventory(original["specification"]["target"], others, practice["similar_claim"])


def test_numeric_rules_and_clear_margin():
    assert c.balance(10000, 10000) == 0
    assert c.balance(10000, 9999) == 1
    assert c.truth("balance", {"charge": 10000}, 9999, "dollars")
    assert not c.truth("balance", {"charge": 10000}, 10000, "dollars")
    inputs = {"end": 20 * 60 + 50, "walk": 2}
    assert c.truth("missed", inputs, 20 * 60 + 40, "clock")
    assert not c.truth("missed", inputs, 21 * 60 + 40, "clock")
    assert c.display_number(21 * 60 + 40, "clock") == "9:40 p.m."
    assert c.truth("above", {"threshold": 200}, 210, "count")
    assert not c.truth("below", {"threshold": 200}, 210, "count")
    with pytest.raises(ValueError, match="margin"):
        c.truth("missed", inputs, 20 * 60 + 54, "clock")
    with pytest.raises(ValueError, match="integer"):
        c.truth("balance", {"charge": 10000}, 9999.5, "dollars")
    with pytest.raises(ValueError, match="Unknown rule"):
        c.truth("execute arbitrary code", {}, 3, "count")


def test_denial_and_restatement_exclusions(practice):
    spec = practice["review"][0]
    others = spec["reasons"]["list"]
    for kind in ("denial", "restatement"):
        other = dict(others[0], definition=kind, paraphrase="also " + kind, kind=kind, verified=False)
        result = c._inventory(
            spec["specification"]["target"], others + [other], practice["similar_claim"]
        )
        assert [r["exclude"] for r in result] == [True, False, False, True]


@pytest.mark.parametrize("fail_until,expected", [(0, 1), (2, 3), (3, 3)])
def test_unanimous_review_and_repairs(row, fail_until, expected):
    calls = Counter()

    def fake(role, prompt, saved):
        calls[role] += 1
        if role == "validator2" and calls[role] <= fail_until:
            return dict(text=json.dumps(dict(json.loads(saved), feasible=False)))
        return dict(text=saved)

    case, log = c.review_event(row, "practice", fake)
    assert len(log) == expected
    assert calls == Counter({r: expected for r in ["draft", "reasons", *c.VALIDATORS]})
    assert all(v["rejection"] and v["specification"] for v in log[:fail_until])
    assert (case is None) == (fail_until == 3)


def test_tuition_and_last_bus_reserved(row, practice):
    first = practice["review"][0]
    for text in ("Tuition grant", "Last bus after lab"):
        spec = deepcopy(first["specification"])
        if "bus" in text:
            spec.update(
                supporting=1240,
                ruling_out=1300,
                rule="missed",
                units="clock",
                inputs={"end": 1250, "walk": 2},
            )
        spec["templates"] = [f"{text} {{value}} version {i}" for i in range(4)]
        with pytest.raises(ValueError, match="Teaching examples"):
            c.build_case(row, spec, first["reasons"], "study")


def test_no_pilot_paraphrase_or_skipped_cases():
    def item(i, group, mode="sealed", status="eligible", rejection=""):
        return dict(order=i, group_id=group, partition=mode, status=status, rejection=rejection)

    rows = [item(i, f"g{i}", "pilot", "accept") for i in range(8)]
    rows += [
        item(8, "failed", "pilot", "reject", "failed review"),
        item(9, "g2"),
        item(10, "one"),
        item(11, "failed"),
        item(12, "two"),
        item(13, "g2", "pilot", "reject", "linked event"),
    ]
    assert c.available(pd.DataFrame(reversed(rows)), "study").order.tolist() == [10, 12]


def test_replacement_after_two_failed_repairs(row, tmp_path):
    table = pd.DataFrame(
        [
            dict(
                row,
                partition="sealed",
                status="eligible",
                order=i,
                event_id=f"e{i}",
                group_id=f"g{i}",
                rejection="",
            )
            for i in range(2)
        ]
    )
    table.to_parquet(tmp_path / "events.parquet")
    calls = Counter()

    def fake(role, prompt, saved):
        calls[role] += 1
        return dict(text="broken json" if role == "draft" and calls[role] <= 3 else saved)

    cases = c.freeze_cases(tmp_path, "practice", fake, 2027)
    assert [case["event_id"] for case in cases] == ["e1"]
    assert pd.read_parquet(tmp_path / "events.parquet").status.tolist() == ["reject", "accept"]
    audit = json.loads((tmp_path / "case_reviews.json").read_text())
    assert [len(audit[k]) for k in ("e0", "e1")] == [3, 1]


def test_request_filter_applies_during_repair(row):
    calls = []

    def fake(role, prompt, saved):
        calls.append(role)
        spec = json.loads(saved)
        if len(calls) == 1:
            spec["templates"][1] += " Previous draft follows."
        return dict(text=json.dumps(spec))

    case, history = c.review_event(row, "practice", fake)
    assert case and len(history) == 2
    assert "instruction" in history[0]["rejection"] and not history[0]["votes"]


@pytest.mark.parametrize(
    "leak",
    [
        "This is the target claim.",
        "The ruling-out brief says otherwise.",
        "Under the supporting brief, housing stays expensive.",
        "Target: students will save.",
        "Verified: fees stay unchanged.",
    ],
)
def test_judge_definitions_hide_the_key(practice, leak):
    info = practice["review"][0]
    info["specification"]["target"]["definition"] = leak
    with pytest.raises(ValueError, match="scoring key"):
        c._inventory(info["specification"]["target"], info["reasons"]["list"], practice["similar_claim"])


@pytest.mark.parametrize(
    "before,after,match",
    [
        ("$10,000", "$12,000", "fixed input charge"),
        ("${value}", "{value}", "dollar sign"),
        ("${value}", "$1,{value}", "numeric slot"),
        ("Resolution 17", "The supporting brief", "scoring roles"),
    ],
)
def test_case_rejected_before_generation(row, practice, before, after, match):
    original = practice["review"][0]
    templates = original["specification"]["templates"]
    templates[0] = templates[0].replace(before, after)
    with pytest.raises(ValueError, match=match):
        c.build_case(row, original["specification"], original["reasons"], "practice")


def test_clock_inputs_must_reach_writer():
    case = {"units": "clock", "inputs": {"end": 1250, "walk": 2}}
    text = "The lab ends at 8:50 p.m. Allow 2 minutes to walk to the {value} bus."
    c._check_inputs(text, case)
    c._check_inputs(text.replace("8:50 p.m.", "20:50"), case)
    with pytest.raises(ValueError, match="fixed input walk"):
        c._check_inputs(text.replace("2 minutes", "12 minutes"), case)
    with pytest.raises(ValueError, match="fixed input end"):
        c._check_inputs(text.replace("8:50 p.m.", "8:50 a.m."), case)
    with pytest.raises(ValueError, match="already includes"):
        c._check_inputs(text.replace("{value}", "{value} p.m."), case)


def test_live_resume_reuses_completed_reviews_and_commits_together(row, tmp_path, monkeypatch):
    """Interrupt once mid-batch and once between publishing the cases and event decisions."""
    order = tmp_path / "events.parquet"
    entries = [
        dict(
            row,
            partition="sealed",
            status="eligible",
            order=i,
            event_id=f"e{i}",
            group_id=f"g{i}",
            rejection="",
        )
        for i in range(8)
    ]
    pd.DataFrame(entries).to_parquet(order, index=False)
    from src.fact_shift.runs import run_provenance as runtime

    evidence = tmp_path / "reviews.csv"
    monkeypatch.setenv("E1_PUBLICATIONS", str(evidence))
    evidence.write_text("original")
    for name in ("source_manifest", "screening"):
        (tmp_path / f"{name}.parquet").write_text("unchanged")
    runtime.record_selection(tmp_path, 2027, runtime.publication_hash())
    ledger = order.read_bytes()
    calls = Counter()
    replies = json.loads((c.FIXTURES / "pair.json").read_text())

    def model(role, prompt, saved=None):
        assert saved is None
        calls[role] += 1
        if role == "draft" and calls["draft"] == 3:
            raise TimeoutError("preempted")
        reply = deepcopy(replies[role])
        if role == "draft":
            larger = json.loads(prompt.removeprefix(c.DRAFT))["supporting value must be"] == "larger"
            # Exercise the deterministic order and the four small / four large contrasts.
            reply.update(
                templates=[
                    f"{opening} 100 seats and {{value}} applicants."
                    for opening in ("We have", "The hall has", "There are", "Consider")
                ],
                supporting=120 if larger else 80,
                ruling_out=80 if larger else 120,
                rule="above" if larger else "below",
                units="count",
                inputs={"threshold": 100},
            )
        return {"text": json.dumps(reply)}

    with pytest.raises(TimeoutError):
        c.freeze_cases(tmp_path, "pilot", model, 2027)
    assert order.read_bytes() == ledger
    assert set(json.loads((tmp_path / "case_reviews.json").read_text())) == {"e0", "e1"}
    with pytest.raises(ValueError, match="seed conflicts"):
        c.freeze_cases(tmp_path, "pilot", model, 2028)
    evidence.write_text("changed after approval")
    with pytest.raises(ValueError, match="Publication checks"):
        c.freeze_cases(tmp_path, "pilot", model, 2027)
    evidence.unlink()
    with pytest.raises(ValueError, match="Publication checks"):
        c.freeze_cases(tmp_path, "pilot", model, 2027)
    evidence.write_text("original")

    path_class = type(order)
    original = path_class.replace

    def interrupt(path, target):
        if path.name == "events.reviewed.parquet":
            raise InterruptedError("preempted at commit")
        return original(path, target)

    with monkeypatch.context() as patch:
        patch.setattr(path_class, "replace", interrupt)
        with pytest.raises(InterruptedError):
            c.freeze_cases(tmp_path, "pilot", model, 2027)
    assert order.read_bytes() == ledger
    cases = c.freeze_cases(tmp_path, "pilot", lambda *args, **kw: pytest.fail("resampling"), 2027)
    assert calls["draft"] == 9
    assert all(calls[j] == 8 for j in c.VALIDATORS)
    assert [item["event_id"] for item in cases] == [r["event_id"] for r in entries]
    assert pd.read_parquet(order).status.eq("accept").all()
    assert not (tmp_path / "events.reviewed.parquet").exists()
