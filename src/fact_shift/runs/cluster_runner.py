"""Run the tutorial cells in fresh kernels on a compute node. See HAIC.md."""

import argparse
import fcntl
import json
import os
import shutil
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

from src.fact_shift.runs import model_calls as models
from src.fact_shift.runs import preflight_checks as preflight
from src.fact_shift.runs import run_provenance as runtime
from src.fact_shift.sampling import article_screening as sources

LESSONS = [f"{i:02}" for i in range(8)]
ACTIONS = ["data", "fetch", "smoke", "screen", "preview", "decide", "verify", *LESSONS]


@contextmanager
def exclusive(run, *, shard=None):
    """Parallel pre-screening writes only the call cache. All notebook jobs are serial."""
    run.parent.mkdir(exist_ok=True, parents=True)
    with (run.parent / f".{run.name}.lock").open("a") as main:
        try:
            fcntl.flock(main, (fcntl.LOCK_SH if shard else fcntl.LOCK_EX) | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError(f"Another job is using {run}") from exc
        if shard is None:
            yield
        else:
            index, count = shard
            runtime.lock(run / "screen_layout.json", {"shards": count})
            with (run / f".screen-{index}.lock").open("a") as worker:
                try:
                    fcntl.flock(worker, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError as exc:
                    raise RuntimeError(f"Screen shard {index} is already running") from exc
                yield


def array_slice(env):
    """Use a contiguous zero-based Slurm array so that the slices cover the full frame."""
    index = int(env.get("SLURM_ARRAY_TASK_ID", "0"))
    count = int(env.get("SLURM_ARRAY_TASK_COUNT", "1"))
    if (
        int(env.get("SLURM_ARRAY_TASK_MIN", "0")) != 0
        or int(env.get("SLURM_ARRAY_TASK_MAX", count - 1)) != count - 1
        or not 0 <= index < count
    ):
        raise ValueError("Use the whole array 0 through N-1. Resume by resubmitting the same array.")
    return index, count


def screen_shard(model, shard):
    """Only populate the standard response cache. Notebook 01 owns the actual event draw."""
    with tempfile.TemporaryDirectory() as folder:
        frame = sources.date_frame(sources.read_articles(), Path(folder))
    records, _ = sources.prepare_screen(frame)
    index, count = shard
    subset = records[index::count]
    eligible = sum(not row["rejection"] for row in subset)
    print(f"Screening shard {index} of 0–{count - 1}, {eligible:,} articles", flush=True)
    candidates = sources.screen(subset, model)
    return dict(shard=index, shards=count, eligible=eligible, candidates=len(candidates))


@contextmanager
def kernel():
    """Prevent a stale user kernelspec from silently selecting a different environment."""
    with tempfile.TemporaryDirectory() as directory:
        spec = Path(directory) / "kernels" / "e1-batch"
        spec.mkdir(parents=True)
        models.save_json(
            spec / "kernel.json",
            dict(
                argv=[sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
                display_name="Experiment 1 batch",
                language="python",
            ),
        )
        earlier = os.environ.get("JUPYTER_PATH")
        os.environ["JUPYTER_PATH"] = os.pathsep.join(filter(None, (directory, earlier)))
        try:
            yield spec.name
        finally:
            if earlier is None:
                os.environ.pop("JUPYTER_PATH", None)
            else:
                os.environ["JUPYTER_PATH"] = earlier


def execute(action, run):
    """Save a private executed copy, never overwrite the tutorial or print article text."""
    import nbformat
    from nbclient import NotebookClient
    from nbclient.exceptions import CellExecutionError

    lesson = {"preview": "03", "decide": "06"}.get(action, action)
    (path,) = runtime.TUTORIAL.glob(lesson + "_*.ipynb")
    book = nbformat.read(path, as_version=4)
    nbformat.validate(book)
    if action == "preview":
        # Stop immediately before the writer batch, using the notebook's own setup and schedule.
        (stop,) = [
            i
            for i, cell in enumerate(book.cells)
            if cell.cell_type == "code" and "drafts = write_batch(" in cell.source
        ]
        book.cells = book.cells[:stop]
    if action == "decide":
        if not os.getenv("E1_DECISION_FILE") or not (run / "pilot_diagnostics.json").is_file():
            raise ValueError("Complete 06 and set E1_DECISION_FILE before deciding.")
    print(f"Running {path.name} ({action}) in {sys.executable}", flush=True)
    with kernel() as name:
        client = NotebookClient(
            book,
            kernel_name=name,
            timeout=None,
            allow_errors=False,
            resources={"metadata": {"path": str(Path.cwd())}},
        )
        try:
            client.execute()
        except CellExecutionError as exc:
            if lesson == "01" and exc.ename == "ReviewPending":
                print(f"REVIEW PENDING. {exc.evalue}", file=sys.stderr)
                return 3
            raise
    dest = run / ("tuition/notebooks" if lesson == "07" else "notebooks")
    dest.mkdir(parents=True, exist_ok=True)
    images = runtime.TUTORIAL / "images"
    if images.exists():
        # Relative Markdown links should also work after copying executed notebooks off HAIC.
        (dest / "images").mkdir(exist_ok=True)
        for graphic in images.glob("*.svg"):
            shutil.copyfile(graphic, dest / "images" / graphic.name)
        for guide in ("README.md", "HAIC.md"):
            shutil.copyfile(runtime.TUTORIAL / guide, dest / guide)
    copy = dest / (f"{action}.ipynb" if action != lesson else path.name)
    nbformat.write(book, copy)
    print(f"Saved {copy}")
    return 0


def run_action(action):
    from dotenv import load_dotenv

    if not (runtime.PACKAGE / "runs/run_provenance.py").is_file():
        raise ValueError("Run at the repository root")
    mode = os.environ.get("E1_MODE", "practice")
    run = Path(os.environ.get("E1_RUN_DIR", str(runtime.DEFAULT))).resolve()
    seed = int(os.environ.get("E1_SEED", "2027"))
    if mode not in ("practice", "pilot", "study"):
        raise ValueError("Unknown E1_MODE")
    if action in {"data", "fetch", "smoke", "screen", "decide"} and mode != "pilot":
        raise ValueError(f"{action} requires E1_MODE=pilot")
    if (action == "00" and mode != "practice") or (action == "07" and mode == "pilot"):
        raise ValueError(f"{action} does not run during {mode}")
    if "SLURM_ARRAY_TASK_ID" in os.environ and action != "screen":
        raise ValueError("Only the optional screen step supports Slurm arrays")
    if mode != "practice":
        load_dotenv(Path(".env"))
        if runtime.BASE.resolve() not in run.parents or (
            run == runtime.DEFAULT.resolve() or runtime.DEFAULT.resolve() in run.parents
        ):
            raise ValueError("Choose a separate live directory under data/corpus/experiment_1")
        if action != "fetch":
            os.environ["HF_HUB_OFFLINE"] = "1"
    if action == "data":
        print(json.dumps(preflight.archive(), indent=2))
        return 0
    if action == "fetch":
        preflight.fetch()
        return 0

    shard = array_slice(os.environ) if action == "screen" else None
    if shard and not (run / "smoke.json").exists():
        raise ValueError("Complete smoke once for this run before starting screen workers.")
    with exclusive(run, shard=shard):
        if action == "smoke":
            outcome = preflight.smoke()
            runtime.start(mode, run, seed)
            models.save_json(run / "smoke.json", outcome)
            print(f"Checked {len(outcome['checkpoints'])} checkpoints. See {run / 'smoke.json'}")
        elif action == "screen":
            preflight.check_gpu()
            _, _, model = runtime.start(mode, run, seed)
            result = screen_shard(model, shard)
            models.save_json(run / f"screen-{shard[0]}.json", result)
            print(result)
        elif action == "verify":
            from src.fact_shift.release.run_audit import verify

            print(json.dumps(verify(run, mode), indent=2))
        else:
            if mode != "practice":
                if action in {"preview", "05", "decide"} or (action == "01" and mode == "study"):
                    os.environ["E1_CACHE_ONLY"] = "1"
                elif os.environ.get("E1_CACHE_ONLY") != "1":
                    print(preflight.check_gpu(), flush=True)
            return execute(action, run)
    return 0


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=ACTIONS)
    sys.exit(run_action(parser.parse_args().step))
