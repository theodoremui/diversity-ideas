"""Audit a completed run using only local tables, independently of the inference backend."""

import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from src.fact_shift.labeling import assertion_calibration as calibration
from src.fact_shift.sampling import fictional_cases as cases
from src.fact_shift.analysis import checkpoint_counts as measure
from src.fact_shift.runs import model_calls as models
from src.fact_shift.release import replication_folder as release
from src.fact_shift.sampling import request_schedule as requests
from src.fact_shift.runs import run_provenance as runtime
from src.fact_shift.labeling import reader_votes as votes


def replay_panel(run, plan, inventory, mode, seed):
    """Feed the saved raw replies back through the same blind prompts, checks and votes."""
    raw = pd.read_parquet(run / "judgments.parquet")
    if (
        len(raw) != 3 * len(plan)
        or set(raw.attempt_id) != set(plan.attempt_id)
        or set(raw.judge) != set(votes.JUDGES)
        or raw.duplicated(["attempt_id", "judge"]).any()
    ):
        raise ValueError("Expected three distinct readings of every draft")
    # Opaque reason IDs depend on the document ID, including each calibration example.
    replies = {}
    for name in ("judgments", "templates_judgments", "insertions_judgments"):
        file = run / f"{name}.parquet"
        if name == "insertions_judgments" and not file.exists():
            continue
        table = raw if name == "judgments" else pd.read_parquet(file)
        requests.check_timing(table, live=mode != "practice")
        for row in table.itertuples():
            key = row.judge, row.prompt_hash
            if key in replies:
                raise ValueError("Duplicate raw judgment")
            replies[key] = row

    def replay(judge, prompt, **kwargs):
        row = replies.pop((judge, models.digest(prompt)), None)
        if row is None:
            raise ValueError("Missing raw judgment for a reconstructed prompt")
        return dict(
            text=row.raw_response,
            input_tokens=row.input_tokens,
            output_tokens=row.output_tokens,
            seconds=row.seconds,
        )

    with TemporaryDirectory(dir=run, prefix=".replay-") as directory:
        copy = Path(directory)
        for filename in ("attempts.parquet", "drafts.parquet"):
            shutil.copyfile(run / filename, copy / filename)
        ballots, panel = votes.editorial_panel(copy, inventory, mode, replay, seed)
        calibration.calibrate(copy, inventory, mode, replay, seed)
        if replies:
            raise ValueError("Unmatched raw judgments after replay")
        for file in sorted(copy.glob("*.parquet")):
            if file.stem not in {"attempts", "drafts"}:
                pd.testing.assert_frame_equal(
                    pd.read_parquet(file),
                    pd.read_parquet(run / file.name),
                    obj=file.name,
                )
    return dict(
        readings=len(raw),
        invalid_votes=int((~ballots.valid).sum()),
        unresolved=int(panel.unresolved.sum()),
        decisions=len(panel),
    )


def check_calibration(run, plan):
    examples = pd.read_parquet(run / "calibration_examples.parquet")
    if not set(examples.attempt_id).isdisjoint(plan.attempt_id):
        raise ValueError("Calibration IDs overlap with editorial drafts")
    known = examples[(examples.method == "templates") & (examples.reason_type == "target")]
    keys = calibration.CELL
    planned = pd.MultiIndex.from_frame(plan[keys].drop_duplicates())
    counts = known.groupby(keys).actual.agg(["size", "sum"]).reindex(planned)
    if (
        not known.attempt_id.is_unique
        or len(known) != 32 * len(planned)
        or not counts["size"].eq(32).all()
        or not counts["sum"].eq(16).all()
    ):
        raise ValueError("Expected 16 positives and 16 negatives in every calibration condition")
    return len(known)


def verify(run, mode):
    """Completion of the file checks is separate from a scientific decision to proceed."""
    settings = runtime.read_json(run / "run.json")["settings"]
    if settings["mode"] != mode:
        raise ValueError("Run mode differs from the selected mode")
    (run / "verification.json").unlink(missing_ok=True)
    runtime.require_frozen(run, mode)
    wanted = {"practice": (1, 256), "pilot": (8, 1024), "study": (64, 32768)}
    events, native = wanted[mode]
    inventory = runtime.read_json(run / "cases.json")
    if len(inventory) != events:
        raise ValueError("Unexpected number of frozen cases")
    for case in inventory:
        cases.check_pair(case)
    manifest = pd.read_parquet(
        run / "events.parquet", columns=["event_id", "partition", "status", "group_id"]
    )
    selected = manifest[(manifest.partition == mode) & (manifest.status == "accept")]
    if (
        len(selected) != events
        or selected.group_id.nunique() != events
        or set(selected.event_id) != {c["event_id"] for c in inventory}
    ):
        raise ValueError("Accepted cases and independent event groups disagree")
    requests.check_collection(run, settings)
    plan = pd.read_parquet(run / "attempts.parquet")
    if plan.chat_format.eq("native").sum() != native:
        raise ValueError("Unexpected native draft count")
    readings = replay_panel(run, plan, inventory, mode, settings["seed"])
    known = check_calibration(run, plan)
    with TemporaryDirectory() as tmp:
        # Rebuild in a fresh folder and compare, leaving the saved measurement files untouched.
        release.export_tables(run, Path(tmp) / "reader")
    measure.load_rows(run, expanded=True)
    if not (run / "report.md").stat().st_size:
        raise ValueError("Missing report from 06")
    status = dict(
        mode=mode,
        events=events,
        native_drafts=native,
        native_readings=3 * native,
        all_formats_drafts=len(plan),
        known_template_documents=known,
        **readings,
        rebuilt_from_labels=True,
    )
    if mode == "pilot":
        diagnostics = runtime.read_json(run / "pilot_diagnostics.json")
        if diagnostics["screening"]["accepted_events"] != events:
            raise ValueError("Review diagnostics do not match the accepted pilot")
        review = run / "pilot_review.json"
        status["pilot_decision"] = (
            runtime.read_json(review)["decision"] if review.exists() else "pending"
        )
        if status["pilot_decision"] == "proceed":
            runtime.check_plan(run / "plan.json", run, runtime.plan_data(run)["settings"])
    # Record the actual versions examined. A later failed verification removes this receipt.
    receipt = dict(
        status,
        sha256={
            p.name: runtime.checksum(p)
            for p in sorted(run.iterdir())
            if p.suffix == ".parquet"
            or p.name
            in {
                "report.md",
                "run.json",
                "pilot_review.json",
                "freeze.json",
                "cases.json",
                "expanded_cases.json",
                "plan.json",
                "selection.json",
            }
        },
    )
    models.save_json(run / "verification.json", receipt)
    return status
