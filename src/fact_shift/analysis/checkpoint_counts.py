"""Count attempts and compare two checkpoints. No inference service is needed.

Rebuild from saved decisions with
    python -m src.fact_shift.analysis.checkpoint_counts RUN_DIR
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

EVENT = ["event_id", "campus", "family", "chat_format"]
CELL = EVENT + ["stage", "brief"]
PAIR = ["attempt_id", "reason_id"]
STAGES = ["SFT", "DPO"]
BRIEFS = ["supporting", "ruling_out"]


def distance(first, second):
    """Each vector contains the signed gaps for the same ordered reasons."""
    a, b = np.asarray(first, float), np.asarray(second, float)
    if a.ndim != 1 or a.shape != b.shape or a.size == 0:
        raise ValueError("Expected two equally sized, nonempty vectors")
    if not (np.all(np.abs(a) <= 1) and np.all(np.abs(b) <= 1)):
        raise ValueError("Use finite differences of proportions")
    return float(np.mean(a * b))


def inventory(cases):
    """Flatten the key from 02, including reasons that no draft mentions."""
    records = [
        dict(
            event_id=case["event_id"],
            campus=case["campus"],
            reason_id=r["reason_id"],
            target=r["target"],
            exclude=r["exclude"],
            verified=r["verified"],
            definition=r["definition"],
        )
        for case in cases
        for r in case["reasons"]
    ]
    key = pd.DataFrame(records)
    if key.empty or key.isna().any().any() or key.duplicated(["event_id", "reason_id"]).any():
        raise ValueError("Expected a frozen list with distinct, complete reason IDs per event")
    if not all(pd.api.types.is_bool_dtype(key[c]) for c in ("target", "exclude", "verified")):
        raise ValueError("Expected boolean reason flags")
    if len(cases) != key.event_id.nunique() or (key.target & ~key.exclude).any():
        raise ValueError("Each event needs one list that excludes the target from distance")
    if not key.groupby("event_id").target.sum().eq(1).all():
        raise ValueError("Each event needs exactly one target")
    if not (~key.exclude).groupby(key.event_id).sum().ge(2).all():
        raise ValueError("Each event needs at least two other reasons")
    return key


def match_rows(cases, attempts, drafts, labels):
    """Join by ID only after checking the returned attempts and the full label grid."""
    fields = ["attempt_id", "event_id", "family", "chat_format", "stage", "brief", "half", "quarter"]
    plan = attempts[fields]
    if plan.empty or plan.isna().any().any() or plan.attempt_id.duplicated().any():
        raise ValueError("Missing or duplicate planned attempt")
    if drafts.attempt_id.duplicated().any() or set(plan.attempt_id) != set(drafts.attempt_id):
        raise ValueError("Missing attempt or extra draft. Recover the scheduled IDs before analysis.")
    if not drafts.status.isin(["complete", "truncated", "refusal", "empty"]).all():
        raise ValueError("Unresolved infrastructure failure")
    if not (plan.brief.isin(BRIEFS) & plan.stage.isin(STAGES)).all():
        raise ValueError("Unexpected stage or brief")
    if not (plan.quarter.isin(range(4)) & (plan.half == plan.quarter // 2)).all():
        raise ValueError("Halves must agree with the planned quarters")
    key = inventory(cases)
    if set(plan.event_id) != set(key.event_id):
        raise ValueError("Schedule and frozen event IDs disagree")

    # Expand the schedule, never the list of positive votes. Silent reasons stay in K.
    planned = plan.merge(drafts[["attempt_id", "status"]], on="attempt_id", validate="1:1")
    grid = planned.merge(key, on="event_id")
    if labels.duplicated(PAIR).any():
        raise ValueError("Duplicate label for an attempt and reason")
    rows = grid.merge(labels, on=PAIR, how="outer", validate="1:1", indicator=True)
    if not rows["_merge"].eq("both").all():
        raise ValueError("Missing or extra label. Expect one decision for every attempt and reason.")
    for column in ("present", "unresolved", "inclusive", "first", "unlisted", "gemma", "qwen", "mistral"):
        if column not in rows and column != "present":
            continue
        if column not in rows or not pd.api.types.is_bool_dtype(rows[column]) or rows[column].isna().any():
            raise ValueError(f"Expected a boolean decision for {column}")
    return rows.drop(columns="_merge")


def load_rows(run, *, expanded=False):
    """Read a frozen list and its decisions. The join only needs draft IDs and statuses."""
    run = Path(run)
    prefix = "expanded_" if expanded else ""
    return match_rows(
        json.loads((run / f"{prefix}cases.json").read_text()),
        pd.read_parquet(run / "attempts.parquet"),
        pd.read_parquet(run / "drafts.parquet", columns=["attempt_id", "status"]),
        pd.read_parquet(run / f"{prefix}labels.parquet"),
    )


def assertions(rows, rule="present"):
    """Interpret alternate decisions with the same zero rule for refusals and blanks."""
    if rule == "unresolved":
        yes = rows.present | rows.unresolved
    elif rule == "inclusive":
        yes = rows.present.where(~rows.target, rows.inclusive)
    elif rule == "first":
        # Select the first reason before removing the target or any other excluded reason.
        yes = rows.present & rows["first"]
    elif rule in {"present", "gemma", "qwen", "mistral"}:
        yes = rows[rule]
    else:
        raise ValueError(f"Unknown label rule {rule}")
    return yes & rows.status.isin(["complete", "truncated"])


def rates(rows, *, rule="present", split="half", complete_only=False):
    """Count a reason at most once per attempt. Empty subsets get n=0 and rate=NaN."""
    if split not in {"half", "quarter"}:
        raise ValueError("Choose half or quarter before counting")
    keep = rows.status.eq("complete") if complete_only else pd.Series(True, index=rows.index)
    by = CELL + ["reason_id", "target", "exclude", "verified", split]
    counts = rows[by].assign(hits=assertions(rows, rule) & keep, n=keep)
    table = counts.groupby(by, as_index=False)[["hits", "n"]].sum()
    table["rate"] = table.hits / table.n
    return table


def gaps(table, *, include_target=False):
    """Return two signed gaps side by side, matching reasons by ID rather than row."""
    use = ~table.exclude
    if include_target:
        use = use | table.target
    keys = EVENT + ["stage", "reason_id"]
    pairs = table.loc[use].pivot(index=keys + ["half"], columns="brief", values="rate")
    paired = (pairs.supporting - pairs.ruling_out).unstack("half")
    paired = paired.rename(columns={0: "gap_0", 1: "gap_1"}).rename_axis(columns=None)
    paired["product"] = paired.gap_0 * paired.gap_1
    return paired.reset_index()


def effects(table, *, include_target=False):
    """Take the paired differences. One row represents one event, family and format."""
    stage = EVENT + ["stage"]
    # Missing cells in the schedule are errors. Zero counts after filtering are different.
    cells = table.groupby(EVENT)[["stage", "brief", "half"]]
    if not cells.nunique().eq(2).all().all():
        raise ValueError("Missing stage, brief or half")
    if not table.drop_duplicates(CELL + ["half"]).groupby(EVENT).size().eq(8).all():
        raise ValueError("Incomplete stage × brief × half design")
    targets = table[table.target].groupby(CELL)[["hits", "n"]].sum()
    fv = (targets.hits / targets.n).unstack("brief").rename(columns={"supporting": "v", "ruling_out": "f"})
    fv["s"] = fv.v - fv.f

    # A zero denominator in either half makes the distance undefined. Never drop that gap.
    distances = []
    for key, part in gaps(table, include_target=include_target).groupby(stage):
        d = np.nan if part["product"].isna().any() else distance(part.gap_0, part.gap_1)
        distances.append(dict(zip(stage, key), d=d))
    result = fv.join(pd.DataFrame(distances).set_index(stage)).unstack("stage")
    result.columns = [f"{metric}_{name.lower()}" for metric, name in result.columns]
    for name in ("f", "v", "s"):
        result[f"delta_{name}"] = result[f"{name}_dpo"] - result[f"{name}_sft"]
    result["delta_f_pp"] = 100 * result.delta_f
    result["convergence"] = result.d_sft - result.d_dpo
    # Display the primary family before the separate replication, native before shared.
    return result.reset_index().sort_values(
        ["family", "chat_format", "event_id"], ascending=[False, True, True], ignore_index=True
    )


def rebuild(run):
    """Recreate the primary event table from files, including both chat formats if run."""
    run = Path(run)
    table = rates(load_rows(run))
    result = effects(table)
    table.to_parquet(run / "rates.parquet", index=False)
    result.to_parquet(run / "effects.parquet", index=False)
    groups = result.groupby(["family", "chat_format"], sort=False)
    summary = groups.mean(numeric_only=True)
    summary["events"] = groups.size()
    summary.reset_index().to_parquet(run / "results.parquet", index=False)
    return result


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Recompute Experiment 1 rates and effects from labels.")
    parser.add_argument("run", type=Path)
    print(rebuild(parser.parse_args().run).to_string(index=False))
