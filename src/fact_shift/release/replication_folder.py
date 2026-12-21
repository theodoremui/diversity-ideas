"""Prepare a minimal replication folder without copying article or response text."""

import argparse
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

from src.fact_shift.analysis.checkpoint_counts import rebuild
from src.fact_shift.runs.model_calls import save_json
from src.fact_shift.runs.run_provenance import TUTORIAL, checksum, read_json


def export_tables(run, destination):
    """Use an allowlist. A full run directory stays private pending a rights review."""
    destination.mkdir(parents=True, exist_ok=False)
    cases = []
    for case in read_json(run / "cases.json"):
        reasons = [
            dict(
                reason_id=r["reason_id"],
                target=r["target"],
                exclude=r["exclude"],
                verified=r["verified"],
                definition="withheld",
            )
            for r in case["reasons"]
        ]
        cases.append(dict(event_id=case["event_id"], campus=case["campus"], reasons=reasons))
    save_json(destination / "cases.json", cases)
    columns = {
        "attempts": [
            "attempt_id",
            "event_id",
            "family",
            "stage",
            "chat_format",
            "brief",
            "wording",
            "draw",
            "half",
            "quarter",
        ],
        "drafts": ["attempt_id", "status"],
        "labels": ["attempt_id", "reason_id", "present", "unresolved", "inclusive", "first"],
    }
    for table, fields in columns.items():
        name = table + ".parquet"
        data = pd.read_parquet(run / name, columns=fields)
        data.to_parquet(destination / name, index=False)
    rebuild(destination)
    for name in ("results.parquet", "effects.parquet", "rates.parquet"):
        pd.testing.assert_frame_equal(pd.read_parquet(run / name), pd.read_parquet(destination / name))
    save_json(
        destination / "manifest.json",
        {
            "mode": read_json(run / "run.json")["settings"]["mode"],
            "sha256": {p.name: checksum(p) for p in sorted(destination.iterdir())},
            "scoring_sha256": checksum(Path(__file__).parents[1] / "analysis/checkpoint_counts.py"),
        },
    )


def load_practice(run, lesson):
    """Colab runtimes may be separate. Only restore preceding steps into an empty run."""
    info = read_json(run / "run.json")["settings"]
    if info["mode"] != "practice" or info["seed"] != 2027:
        raise ValueError("The portable examples require default practice settings")
    if lesson not in range(2, 7) or any(p.name != "run.json" for p in run.iterdir()):
        return
    path = TUTORIAL / "practice_inputs.zip"
    with ZipFile(path) as archive:
        for member in archive.namelist():
            stage, name = member.split("/", 1)
            if not 0 <= int(stage) < lesson:
                continue
            if name != "images/events.svg" and Path(name).name != name:
                raise ValueError("Unexpected archive member")
            out = run / name
            out.parent.mkdir(exist_ok=True)
            out.write_bytes(archive.read(member))
    save_json(run / "practice_input.json", dict(sha256=checksum(path), through=lesson - 1))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("destination", type=Path, help="New destination directory")
    args = parser.parse_args()
    export_tables(args.run, args.destination)
