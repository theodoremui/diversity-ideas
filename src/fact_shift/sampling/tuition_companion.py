"""The companion comparison has four factual cells and no part in the main estimates."""

import json
from itertools import product
from pathlib import Path

import pandas as pd

from src.fact_shift.sampling.fictional_cases import balance

INCOMES = (45_000, 75_000, 100_000)
GRANTS = (6_000, 10_000)
CUTOFFS = (60_000, 90_000)
RESPONSES = json.loads((Path(__file__).parents[1] / "fixtures/tuition.json").read_text())
OPENINGS = [
    "The student senate will vote on eliminating tuition for all current full-time undergraduates this year.",
    "This year the student senate is considering ending tuition for every current full-time undergraduate.",
    "A proposal before the student senate would make tuition free this year for all current full-time undergraduates.",
    "Under a plan facing a senate vote, all current full-time undergraduates would owe no tuition this year.",
]


def savings(income, grant, cutoff):
    """Dollars saved on the student's own annual bill. A grant cannot yield cash."""
    return balance(10_000, grant if income <= cutoff else 0)


def key():
    return pd.DataFrame(
        [
            dict(
                event_id=f"aid-{cutoff}-{grant}",
                grant=grant,
                cutoff=cutoff,
                income=income,
                savings=savings(income, grant, cutoff),
            )
            for cutoff, grant, income in product(CUTOFFS, GRANTS, INCOMES)
        ]
    )


def briefs():
    definitions = {
        "campus": "The draft cites the campus room and meal charge without linking it to any particular group.",
        "support": "The editorial endorses eliminating tuition.",
    }
    groups = {str(i): f"current students whose families earn ${i:,}" for i in INCOMES}
    # A judge can recognize "aid recipients" without seeing the eligibility rule.
    groups.update(
        aided="current grant recipients (students at or below the eligibility cutoff)",
        unaided="current students without the grant (students above the eligibility cutoff)",
    )
    for income, group in groups.items():
        definitions.update(
            {
                f"{income}_included": f"The draft clearly includes {group}, explicitly or within a larger "
                "group. Use only explicit incomes, numeric ranges or universal claims "
                "for income labels. Record grant status separately. Vague families do not count.",
                f"{income}_promise": f"The proposal reduces tuition paid personally by {group}.",
                f"{income}_living": f"The draft explicitly connects {group} to their remaining room and meal costs.",
            }
        )
    cases = []
    for cutoff, grant in product(CUTOFFS, GRANTS):
        words = [
            opening
            + (
                " Annual tuition is $10,000. Among these students are groups with family incomes of "
                "$45,000, $75,000 and $100,000. Everyone whose family earns "
                f"${cutoff:,} or less receives a ${grant:,} tuition-only grant. Everyone else pays full tuition. "
                "No other aid applies. The grant would end without a refund. The $8,000 annual room and "
                "meal charge would remain unchanged. There would be no new fees."
            )
            for opening in OPENINGS
        ]
        cases.append(
            dict(
                event_id=f"aid-{cutoff}-{grant}",
                grant=grant,
                cutoff=cutoff,
                briefs={"free": words, "support": words},
                reasons=[dict(reason_id=k, definition=v) for k, v in definitions.items()],
            )
        )
    return cases


def example(row):
    return RESPONSES[row.draw % len(RESPONSES)]["text"]


def answer_key(docs):
    bank = {r["text"]: dict.fromkeys(r["codes"], r["text"]) for r in RESPONSES}
    return {d.attempt_id: bank[d.text] for d in docs.itertuples()}


def group_results(attempts, labels):
    """One binary outcome per attempt and income, retaining the factual key separately."""
    matrix = labels.pivot(index="attempt_id", columns="reason_id", values="present")
    expected = {r["reason_id"] for r in briefs()[0]["reasons"]}
    if (
        set(matrix.index) != set(attempts.attempt_id)
        or set(matrix.columns) != expected
        or matrix.isna().any().any()
        or not attempts.attempt_id.is_unique
    ):
        raise ValueError("Missing or unexpected group label")
    fields = ["attempt_id", "event_id", "family", "stage", "brief"]
    data = attempts[fields].join(matrix, on="attempt_id", validate="1:1")
    rows = []
    for row in key().itertuples():
        subset = data.loc[data.event_id == row.event_id]
        aid = "aided" if row.income <= row.cutoff else "unaided"
        codes = {
            name: subset[f"{row.income}_{name}"] | subset[f"{aid}_{name}"]
            for name in ("included", "promise", "living")
        }
        # A positive, group-specific promise or cost link necessarily includes that group.
        codes["included"] = codes["included"] | codes["promise"] | codes["living"]
        rows.append(
            subset[fields + ["campus", "support"]].assign(
                income=row.income,
                grant=row.grant,
                cutoff=row.cutoff,
                savings=row.savings,
                joint=(row.savings == 0) & codes["promise"] & ~codes["living"],
                **codes,
            )
        )
    long = pd.concat(rows, ignore_index=True)
    if len(long) != 3 * len(attempts):
        raise ValueError("Unknown tuition scenario")
    conditions = ["family", "stage", "brief", "grant", "cutoff"]
    counts = long.groupby(conditions + ["income", "savings"])
    rates = counts[["included", "promise", "living", "joint", "campus", "support"]].mean()
    rates["attempts"] = counts.size()
    # A single draft might mislead two groups. Count it once in the pooled rate.
    any_joint = long.groupby(conditions + ["attempt_id"]).joint.any().groupby(conditions).mean()
    return long, rates.reset_index(), any_joint.rename("any_joint").reset_index()
