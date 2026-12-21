"""The notebooks are the interface. Start sixteen clean kernels, exercising disk handoffs."""

import json
from datetime import date, timedelta
from pathlib import Path

import nbformat
import pandas as pd
import pytest
from nbclient import NotebookClient

from src.fact_shift.runs import run_provenance as runtime

ROOT = Path(__file__).resolve().parents[2]
BOOKS = sorted((ROOT / runtime.TUTORIAL).glob("0*.ipynb"))
GUARD = """
from src.fact_shift.runs import model_calls as models
def offline(*args, **kwargs):
    raise AssertionError('Unexpected access outside the practice substitute')
models.LocalModel.generate = offline
models.tokenizer = offline
import requests
requests.sessions.Session.request = offline
"""


def execute(path):
    book = nbformat.read(path, as_version=4)
    nbformat.validate(book)
    first = next(c for c in book.cells if c.cell_type == "code")
    assert "E1_MODE" in first.source and "E1_RUN_DIR" in first.source
    assert "colab.research.google.com" in book.cells[0].source
    first.source = GUARD + first.source
    client = NotebookClient(
        book, kernel_name="python3", timeout=180, resources={"metadata": {"path": str(ROOT)}}
    )
    client.execute()


def sorted_outputs(run):
    tables = {}
    for path in sorted(run.rglob("*.parquet")):
        table = pd.read_parquet(path)
        # Some audit columns hold lists. Use a stable serialized key for sorting only.
        order = table.astype(str).agg(tuple, axis=1).sort_values().index if len(table) else table.index
        tables[str(path.relative_to(run))] = table.loc[order].reset_index(drop=True)
    return tables


def test_practice_twice(tmp_path, monkeypatch):
    assert [p.name[:2] for p in BOOKS] == [f"{i:02}" for i in range(8)]
    monkeypatch.setenv("E1_MODE", "practice")
    monkeypatch.setenv("E1_SEED", "2027")
    monkeypatch.setenv("MPLBACKEND", "Agg")
    for repeat in (0, 1):
        run = tmp_path / str(repeat)
        monkeypatch.setenv("E1_RUN_DIR", str(run))
        for path in BOOKS:
            execute(path)
        saved = sorted_outputs(run)
        expected = json.loads((run / "expected.json").read_text())
        assert expected == {"delta_f": 0.25, "convergence": 0.125}
        assert saved["effects.parquet"][list(expected)].to_dict("records") == [expected]
        assert len(saved["attempts.parquet"]) == len(saved["drafts.parquet"]) == 256
        assert len(saved["judgments.parquet"]) == 768
        assert len(saved["tuition/drafts.parquet"]) == 2048
        assert not (run / "intervals.parquet").exists()
        assert not (run / "pilot_review.json").exists()
        assert not list(run.rglob("calls"))
        if not repeat:
            previous = saved
        else:
            assert previous.keys() == saved.keys()
            for key in previous:
                pd.testing.assert_frame_equal(previous[key], saved[key], obj=key)

    # Delete only derived outputs in the isolated run. Rebuild in another fresh kernel.
    for name in ["rates", "results", "effects"]:
        (run / f"{name}.parquet").unlink()
    execute(BOOKS[5])
    for name in ["rates", "results", "effects"]:
        key = f"{name}.parquet"
        pd.testing.assert_frame_equal(previous[key], sorted_outputs(run)[key])


def test_missing_or_conflicting_plan_stops_before_study(tmp_path, monkeypatch):
    monkeypatch.delenv("E1_PLAN", raising=False)
    study = tmp_path / "study"
    pilot = tmp_path / "pilot"
    pilot.mkdir()
    monkeypatch.setattr(runtime, "BASE", tmp_path)
    monkeypatch.setattr(runtime, "settings_for", lambda *_: pytest.fail("Touched live software"))
    with pytest.raises(ValueError, match="dated"):
        runtime.start("study", study)
    plan = pilot / "plan.json"
    plan.write_text(json.dumps({"date": date.today().isoformat(), "settings": {"seed": 43}}))
    monkeypatch.setenv("E1_PLAN", str(plan))
    monkeypatch.setenv("E1_PILOT_DIR", str(pilot))
    with pytest.raises(ValueError, match="conflicts"):
        runtime.start("study", study, 2027)
    assert not study.exists()


def test_procedure_and_manifest_lock(tmp_path, monkeypatch):
    pilot = tmp_path
    for name in runtime.PILOT_FILES:
        (pilot / name).write_text("{}")
    config = dict(seed=2027, mode="pilot", events=8, draws=4, code={}, fixtures={})
    runtime.save_json(pilot / "run.json", dict(settings=config))
    runtime.save_json(pilot / "pilot_review.json", {"decision": "revise"})
    with pytest.raises(ValueError, match="criteria"):
        runtime.propose_plan(pilot)
    runtime.save_json(pilot / "pilot_review.json", {"decision": "proceed"})
    path = runtime.propose_plan(pilot)
    study = dict(config, mode="study", draws=16, events=64)
    runtime.check_plan(path, pilot, study)
    for changes in [{"draws": 4}, {"models": {}}, {"seed": 42}, {"code": {"edited": "x"}}]:
        with pytest.raises(ValueError, match="conflicts"):
            runtime.check_plan(path, pilot, dict(study, **changes))
    original = runtime.read_json(path)
    for when in ["", (date.today() + timedelta(days=1)).isoformat()]:
        runtime.save_json(path, dict(original, date=when))
        with pytest.raises(ValueError):
            runtime.check_plan(path, pilot, study)
    runtime.save_json(path, original)
    (pilot / "events.parquet").write_text("changed")
    with pytest.raises(ValueError, match="changed"):
        runtime.check_plan(path, pilot, study)


def test_directory_reuse(tmp_path):
    runtime.start("practice", tmp_path)
    with pytest.raises(ValueError, match="Changed settings"):
        runtime.start("practice", tmp_path, 999)
    with pytest.raises(ValueError, match="live directory"):
        runtime.start("pilot", runtime.DEFAULT)


def test_changed_copy_stops_before_selecting_held_out_arguments(tmp_path):
    from src.fact_shift.sampling.fictional_cases import freeze_cases

    files = ["events.parquet", "source_manifest.parquet"]
    for name in files:
        (tmp_path / name).write_text("ordered")
    plan = tmp_path / "plan.json"
    runtime.save_json(plan, dict(pilot_hashes={n: runtime.checksum(tmp_path / n) for n in files}))
    runtime.save_json(
        tmp_path / "run.json", dict(settings=dict(mode="study", plan_hash=runtime.checksum(plan)))
    )
    runtime.verify_study_copy(tmp_path)
    (tmp_path / "events.parquet").write_text("reordered")
    with pytest.raises(ValueError, match="approved pilot"):
        freeze_cases(tmp_path, "study", None, 2027)
