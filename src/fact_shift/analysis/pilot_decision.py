"""Turn development measurements and a researcher's criteria into a dated decision."""

import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from src.fact_shift.analysis.checkpoint_counts import load_rows
from src.fact_shift.runs.model_calls import save_json
from src.fact_shift.sampling.request_schedule import check_timing
from src.fact_shift.analysis.design_simulation import error_inputs, pilot_simulation, profiles

TEMPLATE = Path(__file__).parents[1] / "fixtures" / "pilot_criteria.json"


def throughput(run):
    """Measure serial call time on this hardware. It excludes loads, queues and retries."""
    requests = []
    for name, factor in (
        ("drafts", 32),
        ("judgments", 32),
        ("expanded_judgments", 32),
        ("templates_judgments", 8),
        ("insertions_judgments", 8),
    ):
        path = run / (name + ".parquet")
        if name == "insertions_judgments" and not path.exists():
            seconds, tokens, calls = 0.0, 0, 0
        else:
            tab = pd.read_parquet(path)
            if "input_tokens" not in tab:
                raise ValueError("Missing input token counts")
            check_timing(tab, live=True)
            seconds, tokens, calls = tab.seconds.sum(), tab.output_tokens.sum(), len(tab)
        requests.append(
            dict(
                task=name,
                calls=calls,
                seconds=seconds,
                output_tokens=tokens,
                output_tokens_per_second=tokens / seconds if seconds else np.nan,
                study_calls=calls * factor,
                study_serial_hours=seconds * factor / 3600,
            )
        )
    timing = pd.DataFrame(requests).set_index("task")
    # Even a pilot cell with no clean prose may supply 16 insertion pairs in study.
    # Use the full template budget and at least the mean time for editorial judgments.
    cap = timing.at["templates_judgments", "study_calls"]
    readers = timing.drop(index="drafts")
    per_call = (readers.seconds / readers.calls).max()
    timing.at["insertions_judgments", "study_calls"] = cap
    timing.at["insertions_judgments", "study_serial_hours"] = per_call * cap / 3600
    return timing.reset_index()


def screening_yield(run):
    """Count unused groups using metadata only. Never read their passages for the pilot."""
    manifest = pd.read_parquet(run / "source_manifest.parquet", columns=["status"])
    events = pd.read_parquet(
        run / "events.parquet", columns=["status", "partition", "group_id", "order"]
    )
    selected = events[events.partition == "pilot"]
    pool = events[(events.status == "eligible") & (events.partition == "sealed")]
    fresh = pool[~pool.group_id.isin(selected.group_id)].group_id.nunique()
    return dict(
        sources=len(manifest),
        eligible_sources=int(manifest.status.eq("eligible").sum()),
        eligible_events=int((events.order >= 0).sum()),
        development_groups=selected.group_id.nunique(),
        accepted_events=int(selected.status.eq("accept").sum()),
        fresh_groups=fresh,
    )


def calibration_limits(run, errors):
    """Use the worst template and insertion error rates across conditions, including switched claims."""
    templates = errors[(errors.judge == "panel") & (errors.method == "templates")]
    by = ["family", "chat_format", "stage", "brief", "reason_type"]
    counts = templates.groupby(by)[["misses", "positives", "false_alarms", "negatives"]].sum()
    examples = pd.read_parquet(run / "calibration_examples.parquet")
    switched = examples[
        (examples.method == "templates")
        & ~examples.actual
        & (examples.reason_type == "target")
        & (examples.challenge == "switched_claim")
    ]
    rates = dict(
        miss=(counts.misses / counts.positives).max(skipna=False),
        alarm=(counts.false_alarms / counts.negatives).max(skipna=False),
        switched=switched.groupby(by).panel.mean().max(),
    )
    inserted = errors[(errors.judge == "panel") & (errors.method == "insertions")]
    pairs = inserted.groupby(by)[["misses", "positives", "false_alarms", "negatives"]].sum()
    # Absence of eligible prose is an unknown error rate, never evidence of perfect labels.
    pairs = pairs.reindex(counts.index)
    rates.update(
        insertion_miss=(pairs.misses / pairs.positives).max(skipna=False),
        insertion_alarm=(pairs.false_alarms / pairs.negatives).max(skipna=False),
    )
    return {k: float(v) if np.isfinite(v) else None for k, v in rates.items()}


def validate_criteria(criteria):
    if set(criteria) != set(json.loads(TEMPLATE.read_text())):
        raise ValueError("Use the pilot_criteria.json fields")
    for k in (
        "min_delta_f",
        "min_convergence",
        "max_margin_f",
        "max_margin_c",
        "min_joint_detection",
        "max_null_detection",
        "max_panel_error",
        "available_serial_hours",
        "additional_serial_hours",
    ):
        v = criteria[k]
        if type(v) not in (int, float) or not np.isfinite(v) or v < 0:
            raise ValueError(f"Specify a finite nonnegative number for {k}")
        if not k.endswith("hours") and v > 1:
            raise ValueError(f"Use proportions for {k}")
        if k in ("min_delta_f", "min_convergence", "available_serial_hours") and v == 0:
            raise ValueError(f"{k} must be positive")
    for k in ("reviewed_prompts_and_votes", "definitions_settled", "shared_format_validated"):
        if type(criteria[k]) is not bool:
            raise ValueError(f"Record true or false for {k}")
    if criteria["decision"] not in ("proceed", "revise"):
        raise ValueError("Record the researcher's decision, proceed or revise")
    if not isinstance(criteria["rationale"], str) or not criteria["rationale"].strip():
        raise ValueError("Explain the proposed decision")


def decision(criteria, screening, errors, projected, simulation, shared):
    """A positive decision requires both the researcher's review and all recorded limits."""
    validate_criteria(criteria)
    reasons = []
    if not criteria["reviewed_prompts_and_votes"] or not criteria["definitions_settled"]:
        reasons.append("Review the rendered prompts, label definitions and raw votes")
    if shared and not criteria["shared_format_validated"]:
        reasons.append("Validate the shared chat format")
    if screening["accepted_events"] != 8 or screening["fresh_groups"] < 64:
        reasons.append("Insufficient independent events")
    if any(x is None or x > criteria["max_panel_error"] for x in errors.values()):
        reasons.append("Panel errors exceed the limit or lack calibration")
    if not np.isfinite(projected) or projected <= 0:
        reasons.append("Missing throughput measurements")
    elif projected + criteria["additional_serial_hours"] > criteria["available_serial_hours"]:
        reasons.append("Projected serial time exceeds the available hours")
    table = simulation[simulation.drafts == 64].set_index("scenario")
    planned, null = table.loc["planned"], table.loc["no change"]
    if not planned.feasible:
        reasons.append("Pilot rates leave insufficient room for the proposed change")
    elif (
        planned.both < criteria["min_joint_detection"]
        or planned.margin_f > criteria["max_margin_f"]
        or planned.margin_c > criteria["max_margin_c"]
    ):
        reasons.append("Insufficient simulated detection or precision at 64 drafts")
    if null.both > criteria["max_null_detection"]:
        reasons.append("Too many joint detections in the no-change simulation")
    if criteria["decision"] == "revise":
        reasons.append("Researcher requested revision")
    return dict(
        date=date.today().isoformat(),
        decision="revise" if reasons else "proceed",
        reasons=reasons,
        criteria=criteria,
        screening=screening,
        max_errors=errors,
        projected_serial_hours=float(projected),
    )


def pilot_review(run, settings, criteria_path=None):
    """Estimate ranges first. Never approve on the basis of illustrative thresholds."""
    if settings["mode"] != "pilot":
        raise ValueError("Only development runs can supply pilot estimates")
    path = run / "pilot_review.json"
    if not criteria_path and path.exists():
        raise ValueError("Use the original E1_DECISION_FILE for this frozen pilot")
    if not (run / "pilot_criteria.json").exists():
        (run / "pilot_criteria.json").write_bytes(TEMPLATE.read_bytes())
    rows = load_rows(run)
    errors = pd.read_parquet(run / "calibration_errors.parquet")
    timing = throughput(run)
    screening = screening_yield(run)
    limits = calibration_limits(run, errors)
    profile = profiles(rows)
    rates = error_inputs(errors)
    criteria = None
    if criteria_path:
        criteria = json.loads(Path(criteria_path).read_text())
        validate_criteria(criteria)
        if path.exists() and json.loads(path.read_text())["criteria"] != criteria:
            raise ValueError("These criteria conflict with the frozen pilot")
    # Without a decision file use the middle row of v2 only to illustrate the design.
    df, c = (
        (criteria["min_delta_f"], criteria["min_convergence"])
        if criteria
        else (0.05, (0.20**2 - 0.15**2) / 2)
    )
    simulation = pilot_simulation(profile, rates, settings["seed"], df, c)
    for name, table in (
        ("throughput", timing),
        ("pilot_profiles", profile),
        ("pilot_errors", rates),
        ("pilot_simulation", simulation),
    ):
        table.to_parquet(run / f"{name}.parquet", index=False)
    save_json(run / "pilot_diagnostics.json", dict(screening=screening, max_errors=limits))
    if not criteria:
        return None
    review = decision(
        criteria, screening, limits, timing.study_serial_hours.sum(), simulation, settings["shared"]
    )
    path = run / "pilot_review.json"
    if path.exists():
        existing = json.loads(path.read_text())
        review["date"] = existing["date"]
        if existing != review:
            raise ValueError("This pilot decision is frozen. Use fresh development groups to revise it.")
    save_json(path, review)
    return review
