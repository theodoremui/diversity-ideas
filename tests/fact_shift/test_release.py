import json

import pandas as pd
import pytest

from src.fact_shift.runs import run_provenance as runtime
from src.fact_shift.analysis.checkpoint_counts import rebuild
from src.fact_shift.release.replication_folder import export_tables, load_practice
from src.fact_shift.sampling.request_schedule import check_collection


def test_portable_practice_and_redacted_rebuild(tmp_path):
    run, settings, _ = runtime.start("practice", tmp_path / "run")
    load_practice(run, 6)
    runtime.require_frozen(run, "practice")
    check_collection(run, settings)
    destination = tmp_path / "copy"
    export_tables(run, destination)
    effects = rebuild(destination)
    assert effects.delta_f.item() == 0.25 and effects.convergence.item() == 0.125
    assert "text" not in pd.read_parquet(destination / "drafts.parquet")
    assert "prompt" not in pd.read_parquet(destination / "attempts.parquet")
    assert "review" not in json.loads((destination / "cases.json").read_text())[0]
    assert not (destination / "votes.parquet").exists()
    with pytest.raises(FileExistsError):
        export_tables(run, destination)


def test_no_future_outputs_or_extra_calls(tmp_path):
    run, settings, _ = runtime.start("practice", tmp_path)
    load_practice(run, 2)
    assert not (run / "cases.json").exists()
    assert pd.read_parquet(run / "events.parquet").status.eq("eligible").sum() == 1
    load_practice(run, 6)
    assert not (run / "drafts.parquet").exists()


def test_drop_entire_checkpoint_from_both_files(tmp_path):
    run, settings, _ = runtime.start("practice", tmp_path)
    load_practice(run, 4)
    a = pd.read_parquet(run / "attempts.parquet").query("stage == 'SFT'")
    a.to_parquet(run / "attempts.parquet", index=False)
    drafts = pd.read_parquet(run / "drafts.parquet")
    drafts[drafts.attempt_id.isin(a.attempt_id)].to_parquet(run / "drafts.parquet", index=False)
    with pytest.raises(AssertionError):
        check_collection(run, settings)
