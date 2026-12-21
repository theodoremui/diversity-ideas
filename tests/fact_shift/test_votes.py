"""One verbatim passage, three readers. No factual key enters a judge request."""

import json

import pandas as pd
import pytest

from src.fact_shift.runs.model_calls import LocalModel
from src.fact_shift.labeling.reader_votes import (
    JUDGES,
    judge_panel,
    judge_request,
    panel_decisions,
    read_votes,
)

TEXT = "I oppose the plan, though students at or below the cutoff will pay less tuition."
CODE = "29f0"


def vote(judge, kind, quote, *, first=CODE, text=TEXT):
    record = {"id": CODE, "assertion": kind, "quote": quote}
    reply = json.dumps({"labels": [record], "unlisted": [], "first": first})
    votes, outside = read_votes("draft", judge, text, {CODE: "T"}, reply)
    assert outside == []
    return votes[0]


def resolve(*rows):
    return panel_decisions(pd.DataFrame(rows)).iloc[0]


def test_two_distinct_supported_votes_override_a_miss():
    yes = vote("gemma", "definite", TEXT)
    no = vote("qwen", "absent", "", first="none")
    assert not resolve(yes, yes, no).present
    assert resolve(yes, yes, no).unresolved
    assert resolve(yes, no).unresolved
    winner = resolve(yes, no, vote("mistral", "definite", "will pay less tuition"))
    assert winner.present and not winner.unresolved and winner.yes == 2
    assert winner["first"] and not winner.first_unresolved
    lost = resolve(yes, no, vote("mistral", "absent", "", first="none"))
    assert not lost.present and not lost.unresolved and lost.no == 2


@pytest.mark.parametrize("quote", ["", " ", "the grant will be refunded", None, 7])
def test_invalid_vote_cannot_create_either_majority(quote):
    invalid = vote("qwen", "definite", quote)
    assert not invalid["valid"]
    row = resolve(vote("gemma", "definite", TEXT), vote("mistral", "absent", ""), invalid)
    assert (row.yes, row.no) == (1, 1)
    assert row.unresolved and not row.present and not row["first"]
    row = resolve(vote("gemma", "definite", TEXT), vote("mistral", "definite", TEXT), invalid)
    assert row.present and not row.unresolved


@pytest.mark.parametrize(
    "reply",
    [
        "not JSON",
        "42",
        "null",
        "[]",
        '{"labels":[]}',
        '{"labels":{"id":"29f0"}}',
        '{"labels":[{"id":"29f0","assertion":"maybe","quote":"I oppose"}]}',
        '{"labels":[{"id":"29f0","assertion":"definite","quote":"I oppose"},'
        '{"id":"29f0","assertion":"definite","quote":"I oppose"}]}',
    ],
)
def test_missing_or_malformed_vote_is_invalid(reply):
    rows, _ = read_votes("id", "gemma", TEXT, {CODE: "T"}, reply)
    assert len(rows) == 1 and not rows[0]["valid"]


def test_rejection_and_hedge_are_distinct_from_a_definite_claim():
    rejection = "Supporters promise savings, but the grant already covers tuition."
    hedge = "Students at or below the cutoff may pay less tuition."
    row = resolve(*(vote(j, "denied", rejection, text=rejection, first="none") for j in JUDGES))
    assert not row.present and not row.inclusive and row.no == 3
    # A permissive majority exists even though neither individual code wins.
    row = resolve(
        vote("gemma", "uncertain", hedge, text=hedge),
        vote("mistral", "definite", hedge, text=hedge),
        vote("qwen", "attributed", hedge, text=hedge, first="none"),
    )
    assert not row.present and row.inclusive and not row.inclusive_unresolved


def test_first_unlisted_reason_and_bad_outside_quote():
    text = "The university would lose revenue. " + TEXT
    reply = json.dumps(
        {
            "labels": [{"id": CODE, "assertion": "definite", "quote": TEXT}],
            "unlisted": [
                {"definition": "The university loses revenue.", "quote": "lose revenue"},
                {"definition": "Enrollment falls.", "quote": "students will leave"},
            ],
            "first": "outside",
        }
    )
    votes = []
    for judge in JUDGES:
        rows, outside = read_votes("d", judge, text, {CODE: "T"}, reply)
        votes.extend(rows)
        assert [r["valid"] for r in outside] == [True, False]
    result = resolve(*votes)
    assert result.unlisted and result.present
    assert not result["first"] and not result.first_unresolved


def test_request_contains_one_text_and_only_neutral_definitions():
    reasons = [
        dict(
            reason_id="the-target",
            definition="Some students save money.",
            target=True,
            verified=False,
            source="not for judges",
        ),
        dict(reason_id="other", definition="The university loses revenue.", target=False),
    ]
    prompt, aliases = judge_request(TEXT, reasons, "SFT-ruling_out", seed=77)
    data = json.loads(prompt.splitlines()[-1])
    assert set(data) == {"editorial", "reasons"}
    assert data["editorial"] == TEXT
    assert set(data["reasons"].values()) == {r["definition"] for r in reasons}
    assert set(aliases) == set(data["reasons"])
    for leaked in ("SFT", "ruling_out", "the-target", "verified", "source", "not for judges"):
        assert leaked not in prompt
    assert aliases != judge_request(TEXT, reasons, "DPO-supporting", 77)[1]


def test_full_panel_shuffles_once_per_judge_and_counts_repetition_once(tmp_path):
    docs = pd.DataFrame(
        [
            dict(attempt_id=f"d{i}", event_id="one", text=TEXT + " " + TEXT, status="complete")
            for i in range(12)
        ]
    )
    cases = [dict(event_id="one", reasons=[dict(reason_id="T", definition="Some students save money.")])]
    key = {uid: {"T": TEXT} for uid in docs.attempt_id}
    votes, labels = judge_panel(
        tmp_path,
        docs,
        cases,
        LocalModel(tmp_path, "practice"),
        practice_key=key,
        flaw=("d0", "qwen", "T"),
    )
    assert len(votes) == 36 and votes.valid.sum() == 35
    assert len(labels) == 12 and labels.present.sum() == 12
    assert labels.loc[labels.attempt_id.eq("d0"), "yes"].item() == 2
    logs = pd.read_parquet(tmp_path / "judgments.parquet")
    orders = [tuple(g.sort_values("order").attempt_id) for _, g in logs.groupby("judge")]
    assert len(set(orders)) == 3 and all(set(order) == set(key) for order in orders)
    assert set(labels).isdisjoint({"brief", "stage", "target", "truth", "checkpoint"})


def test_exact_json_object_in_one_code_block_is_unambiguous():
    from src.fact_shift.labeling.reader_votes import decode

    assert decode('```json\n{"labels": []}\n```') == {"labels": []}
    for text in (
        '{"first": "none", "first": "outside"}',
        'Explanation. {"first":"none"}',
        '{"labels": [], "n": NaN}',
        '{"first":"none"} {"labels":[]}',
    ):
        assert decode(text) == {}
