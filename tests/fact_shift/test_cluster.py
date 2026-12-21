"""Rehearse HAIC packaging, scheduler inputs, partial downloads and cache-only handoffs."""

import hashlib
import json
import os
import subprocess
import sys
import tarfile
from pathlib import Path
from types import SimpleNamespace

import nbformat
import pytest

from scripts.experiment_1 import package, parallel
from src.fact_shift.runs import cluster_runner as cluster
from src.fact_shift.runs import model_calls as models
from src.fact_shift.runs import preflight_checks as preflight
from src.fact_shift.runs import run_provenance as runtime
from src.fact_shift.sampling import article_screening as sources

ROOT = Path(__file__).resolve().parents[2]


def record_worker(run, mode, gpu, progress, calls):
    progress.write_text(json.dumps(dict(gpu=gpu, seeds=[call.seed for call in calls])))
    return len(calls)


def test_parallel_stage_spawns_disjoint_workers(tmp_path, monkeypatch):
    monkeypatch.setattr(parallel, "fill_worker", record_worker)
    monkeypatch.setenv("E1_LOGS", str(tmp_path))
    monkeypatch.setenv("SLURM_JOB_ID", "123")
    calls = [parallel.Call("qwen", "A synthetic request", seed) for seed in range(5)]
    parallel.fill_stage(tmp_path, "pilot", ["2", "5"], "drafts", calls + calls[:1])
    outputs = sorted(tmp_path.glob("calls-123-drafts-*.jsonl"))
    assert [json.loads(path.read_text()) for path in outputs] == [
        dict(gpu="2", seeds=[0, 1, 2]), dict(gpu="5", seeds=[3, 4])
    ]


def test_bundle_includes_only_expected_material(tmp_path):
    path = package.package(False, tmp_path)
    assert not path.stat().st_mode & 0o077
    assert (tmp_path / (path.name + ".sha256")).read_text().split()[0] == hashlib.sha256(
        path.read_bytes()
    ).hexdigest()
    with tarfile.open(path) as archive:
        assert all(item.mtime >= 347155200 for item in archive.getmembers())  # 1981 or later
        names = set(archive.getnames())
        record = json.load(archive.extractfile("experiment_1_source.json"))
        assert not record["includes_articles"]
        assert names == set(record["sha256"]) | {"experiment_1_source.json"}
        assert not any(n.startswith(("data/", ".env", ".git/")) for n in names)
        assert "scripts/experiment_1/parallel.py" in names
        books = [n for n in names if n.endswith(".ipynb")]
        assert len(books) == 8
        for name in books:
            book = json.load(archive.extractfile(name))
            assert not any(c.get("outputs") for c in book["cells"])
        for name in ("env.sh", "submit.sh", "setup.sh", "job.sh", "parallel.sh"):
            script = archive.getmember("scripts/experiment_1/" + name)
            assert script.mode == 0o700
            subprocess.run(["bash", "-n"], input=archive.extractfile(script).read(), check=True)
    extras = set(package.members(True)) - set(package.members(False))
    assert extras == {sources.LEGACY / f"{name}.parquet" for name in sources.NAMES} and len(extras) == 9


def test_reject_pointer_and_strip_private_notebook_outputs(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    file = Path("demo.parquet")
    file.write_text("version https://git-lfs.github.com/spec/v1")
    with pytest.raises(ValueError, match="LFS"):
        package.content(file)
    notebook = Path("demo.ipynb")
    cell = dict(cell_type="code", outputs=["private"], execution_count=1, metadata={"key": "private"})
    notebook.write_text(json.dumps(dict(cells=[cell], metadata={"raw": "private"})))
    assert b"private" not in package.content(notebook)


def test_preflight_requires_complete_weight_index(tmp_path, monkeypatch):
    assert models.REVISIONS.keys() == preflight.WEIGHT_BYTES.keys()
    assert sum(preflight.WEIGHT_BYTES.values()) == 259_265_745_880
    name = models.READERS["gemma"]
    folder = tmp_path / models.REVISIONS[name]
    folder.mkdir()
    for filename in ("config.json", "generation_config.json"):
        (folder / filename).write_text("{}")
    monkeypatch.setitem(preflight.WEIGHT_BYTES, name, 5)
    file = folder / "model-001.safetensors"
    index = folder / "model.safetensors.index.json"
    models.save_json(index, {"weight_map": {"a": file.name, "b": file.name}})
    with pytest.raises(FileNotFoundError):
        preflight.check_snapshot(name, folder)
    file.write_bytes(b"half")
    with pytest.raises(ValueError, match="weight bytes"):
        preflight.check_snapshot(name, folder)
    file.write_bytes(b"whole")
    assert preflight.check_snapshot(name, folder) == 5
    with pytest.raises(ValueError, match="revision"):
        preflight.check_snapshot(models.READERS["mistral"], folder)
    models.save_json(index, {"weight_map": {"a": "../extra.safetensors"}})
    with pytest.raises(ValueError, match="index"):
        preflight.check_snapshot(name, folder)


def test_missing_cuda_stops_before_loading_models(monkeypatch):
    cuda = SimpleNamespace(is_available=lambda: False)
    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(cuda=cuda))
    monkeypatch.setattr(preflight, "cached_models", lambda: pytest.fail("Touched a model"))
    with pytest.raises(RuntimeError, match="CUDA"):
        preflight.smoke()


def test_hub_fetch_stops_on_gated_access_before_large_transfers(monkeypatch, tmp_path):
    def download(name, file, revision):
        assert name == models.READERS["gemma"] and revision == models.REVISIONS[name]
        assert file == "model.safetensors.index.json"
        raise PermissionError("restricted model")

    hub = SimpleNamespace(
        constants=SimpleNamespace(HF_HUB_OFFLINE=False, HF_HUB_CACHE=tmp_path),
        hf_hub_download=download,
        snapshot_download=lambda *a, **k: pytest.fail("Started a large transfer"),
    )
    monkeypatch.setitem(sys.modules, "huggingface_hub", hub)
    with pytest.raises(PermissionError, match="restricted model"):
        preflight.fetch()


def test_array_slices_cover_articles_once(monkeypatch):
    seen = []
    monkeypatch.setattr(sources, "read_articles", lambda: "sample")
    monkeypatch.setattr(sources, "date_frame", lambda frame, tmp: frame)
    records = [dict(id=i, rejection="") for i in range(17)]
    monkeypatch.setattr(sources, "prepare_screen", lambda frame: (records, None))

    def screen(subset, model):
        seen.extend(r["id"] for r in subset)
        return []

    monkeypatch.setattr(sources, "screen", screen)
    for i in range(4):
        shard = cluster.array_slice(dict(SLURM_ARRAY_TASK_COUNT="4", SLURM_ARRAY_TASK_ID=str(i)))
        cluster.screen_shard(None, shard)
    assert sorted(seen) == list(range(17))
    with pytest.raises(ValueError, match="whole array"):
        cluster.array_slice(dict(SLURM_ARRAY_TASK_COUNT="3", SLURM_ARRAY_TASK_MIN="1"))
    with pytest.raises(ValueError, match="whole array"):
        cluster.array_slice(dict(SLURM_ARRAY_TASK_COUNT="3", SLURM_ARRAY_TASK_MAX="4"))


def test_workers_exclude_notebook_writes_and_duplicate_shards(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    with cluster.exclusive(run, shard=(0, 2)), cluster.exclusive(run, shard=(1, 2)):
        with pytest.raises(RuntimeError, match="already running"), cluster.exclusive(run, shard=(0, 2)):
            pytest.fail("Duplicate worker acquired the lock")
        with pytest.raises(RuntimeError, match="Another job"), cluster.exclusive(run):
            pytest.fail("A notebook overlapped with a worker")
    with cluster.exclusive(run):
        pass
    with pytest.raises(ValueError, match="conflicts"), cluster.exclusive(run, shard=(0, 4)):
        pytest.fail("Switched array sizes")


def test_kernel_and_review_pause_use_private_copy(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(runtime, "TUTORIAL", tmp_path)
    monkeypatch.setenv("JUPYTER_PATH", str(tmp_path))
    cell = nbformat.v4.new_code_cell(
        "class ReviewPending(ValueError): pass\nraise ReviewPending('1 pending')"
    )
    path = tmp_path / "01_review.ipynb"
    nbformat.write(nbformat.v4.new_notebook(cells=[cell]), path)
    original = path.read_bytes()
    assert cluster.execute("01", tmp_path / "run") == 3
    assert "REVIEW PENDING" in capsys.readouterr().err
    assert path.read_bytes() == original
    assert os.environ["JUPYTER_PATH"] == str(tmp_path)


def test_preview_stops_before_inference(tmp_path, monkeypatch):
    monkeypatch.setattr(runtime, "TUTORIAL", tmp_path)
    cells = [
        nbformat.v4.new_code_cell("print('preview')"),
        nbformat.v4.new_code_cell("drafts = write_batch()"),
    ]
    nbformat.write(nbformat.v4.new_notebook(cells=cells), tmp_path / "03_writer.ipynb")
    assert cluster.execute("preview", tmp_path) == 0
    saved = nbformat.read(tmp_path / "notebooks/preview.ipynb", as_version=4)
    assert len(saved.cells) == 1 and saved.cells[0].outputs[0].text.strip() == "preview"


@pytest.mark.parametrize(
    "step,needs_gpu",
    [
        ("01", True),
        ("02", True),
        ("03", True),
        ("screen", True),
        ("fetch", False),
        ("decide", False),
        ("preview", False),
        ("05", False),
    ],
)
def test_submit_forwards_account_resources_and_walltime_without_submitting(tmp_path, step, needs_gpu):
    # Provide an isolated checkout and a stand-in that prints each argument on its own line.
    scripts = tmp_path / "scripts"
    scripts.symlink_to(ROOT / "scripts")
    (tmp_path / runtime.PACKAGE / "runs").mkdir(parents=True)
    (tmp_path / runtime.PACKAGE / "runs/run_provenance.py").touch()
    (tmp_path / "uv.lock").touch()
    standin = tmp_path / "sbatch"
    standin.write_text('#!/bin/bash\nprintf "%s\\n" "$@"\n')
    standin.chmod(0o700)
    env = dict(HOME=str(tmp_path), PATH=f"{tmp_path}:/usr/bin:/bin", E1_ACCOUNT="example")
    cmd = ["bash", "scripts/experiment_1/submit.sh", step, "--time=04:00:00"]
    if step == "02":
        cmd += ["--mem=128G", "--gres=gpu:4"]
    elif step == "screen":
        cmd += ["--array=0-3%2"]
    result = subprocess.run(cmd, cwd=tmp_path, env=env, capture_output=True, text=True, check=True)
    flags = result.stdout.splitlines()
    assert flags[-2:] == ["scripts/experiment_1/job.sh", step]
    assert "--account=example" in flags and "--time=04:00:00" in flags
    assert len([f for f in flags if f.startswith("--mem=")]) == 1
    gpus = [f for f in flags if f.startswith("--gres=")]
    if step == "02":
        assert gpus == ["--gres=gpu:4"] and "--mem=128G" in flags
    else:
        assert gpus == (["--gres=gpu:1"] if needs_gpu else [])
    if step == "screen":
        assert any(flag.endswith("/%x-%A_%a.log") for flag in flags)
    assert (tmp_path / runtime.BASE / "logs").is_dir()


@pytest.mark.parametrize(
    "mode,action",
    [
        ("pilot", "00"),
        ("pilot", "07"),
        ("study", "screen"),
        ("practice", "fetch"),
        ("practice", "smoke"),
    ],
)
def test_invalid_modes_cannot_reach_gpu(monkeypatch, mode, action):
    monkeypatch.setenv("E1_MODE", mode)
    monkeypatch.setattr(preflight, "check_gpu", lambda: pytest.fail("Unexpected model access"))
    with pytest.raises(ValueError):
        cluster.run_action(action)


def test_procedure_includes_linux_pins_and_scripts_without_any_archived_responses(tmp_path):
    import zipfile

    # A reproducible tar can have epoch timestamps that predate the ZIP format.
    old = tmp_path / "epoch.py"
    old.write_text("# old timestamp")
    os.utime(old, (0, 0))
    settings = dict(
        mode="pilot", events=8, draws=4, code=runtime.inputs([*runtime.code_files(), old]), fixtures={}
    )
    for name in runtime.PILOT_FILES:
        (tmp_path / name).write_text("{}")
    models.save_json(tmp_path / "run.json", {"settings": settings})
    models.save_json(tmp_path / "pilot_review.json", {"decision": "proceed"})
    runtime.propose_plan(tmp_path)
    with zipfile.ZipFile(tmp_path / "procedure.zip") as bundle:
        names = set(bundle.namelist())
        assert str(runtime.TUTORIAL / "HAIC.md") in names
        assert {str(runtime.LAUNCHER / name) for name in runtime.LAUNCH_FILES} <= names
        assert not any(name.startswith("data/") for name in names)
        assert not any(name.endswith(".env") for name in names)
        for name in names:
            if name.endswith(".ipynb"):
                assert not any(c.get("outputs") for c in json.loads(bundle.read(name))["cells"])


@pytest.mark.parametrize("target", ["events.parquet", "source_manifest.parquet", "screening.parquet"])
def test_source_files_locked_at_end_of_01(tmp_path, monkeypatch, target):
    monkeypatch.setenv("E1_PUBLICATIONS", str(tmp_path / "publications.csv"))
    for filename in (
        "events.parquet",
        "source_manifest.parquet",
        "screening.parquet",
        "publications.csv",
    ):
        (tmp_path / filename).write_text("test")
    runtime.record_selection(tmp_path, 2027, runtime.publication_hash())
    runtime.verify_selection(tmp_path, seed=2027)
    (tmp_path / target).write_text("truncated")
    with pytest.raises(ValueError, match="changed after 01"):
        runtime.verify_selection(tmp_path, seed=2027)
