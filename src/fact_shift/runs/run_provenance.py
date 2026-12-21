"""Run identity, provenance and the gate between development and held-out sampling."""

import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import date
from hashlib import file_digest, sha256
from importlib import metadata
from pathlib import Path

from src.fact_shift.runs.model_calls import (
    GREEDY,
    PRECISION,
    REVISIONS,
    ROLES,
    SAMPLING,
    WRITERS,
    LocalModel,
    save_json,
    templates,
)

BASE = Path("data/corpus/experiment_1")
PACKAGE = Path("src/fact_shift")
TUTORIAL = Path("notebooks/fact_shift/experiment_1")
LAUNCHER = Path("scripts/experiment_1")
LAUNCH_FILES = ("package.py", "env.sh", "setup.sh", "submit.sh", "job.sh", "haic.in", "haic.txt")
DEFAULT = BASE / "practice"
PILOT_FILES = [
    "archive_inputs.json",
    "selection.json",
    "events.parquet",
    "source_manifest.parquet",
    "cases.json",
    "pilot_review.json",
    "run.json",
    "freeze.json",
    "attempts.parquet",
]
DESIGN = dict(
    events=64,
    draws=16,
    wordings=4,
    judges=3,
    pilot_events=8,
    assignment="One sampled argument per event in the seeded order. Exclude development groups, "
    "the two teaching examples, failed reviews after two repairs and unverified sources.",
    prompt="Free choice in 03. Use the versioned prompt functions in the attached code.",
    splits="Within each wording use draw // 8 and draw // 4. Keep event groups intact.",
    scoring="Two valid votes. Keep all attempts, unresolved absent. Exclude target family from D.",
    decision="Tulu first. Both lower bounds of two-sided 97.5% paired t intervals must exceed zero. "
    "Report Olmo independently. Bootstrap events together 10000 times.",
)


def checksum(path):
    if Path(path).suffix == ".ipynb":
        # Saving a Jupyter output or execution count leaves the procedure unchanged.
        code = ["".join(c["source"]) for c in read_json(path)["cells"] if c["cell_type"] == "code"]
        return sha256(json.dumps(code).encode()).hexdigest()
    with Path(path).open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def inputs(paths):
    return {str(p): checksum(p) for p in sorted(paths)}


def lock(path, data):
    if path.exists():
        if json.loads(path.read_text()) != data:
            raise ValueError(f"{path.name} conflicts with this run. Use a new run directory.")
    else:
        save_json(path, data)


def versions(live):
    names = ["numpy", "pandas", "scipy", "pyarrow", "matplotlib", "ipykernel"]
    if live:
        names += [
            "torch",
            "accelerate",
            "transformers",
            "tokenizers",
            "huggingface-hub",
            "jinja2",
            "safetensors",
            "sentencepiece",
            "mistral-common",
            "tiktoken",
            "python-dotenv",
        ]
    return {name: metadata.version(name) for name in names}


def code_files():
    files = [*sorted(p for p in PACKAGE.rglob("*.py") if "__pycache__" not in p.parts), *TUTORIAL.glob("0*.ipynb"), Path("pyproject.toml"), Path("uv.lock")]
    # The sparse Colab checkout contains only the shared code and notebooks.
    if LAUNCHER.is_dir():
        files.extend(LAUNCHER / name for name in LAUNCH_FILES)
    return files


def settings_for(mode, seed):
    live = mode != "practice"
    formats, shared = templates() if live else ({}, [])
    resident = int(os.getenv("E1_RESIDENT_MODELS", "1")) if live else 0
    if live and resident < 1:
        raise ValueError("E1_RESIDENT_MODELS must be positive")
    return dict(
        mode=mode,
        seed=seed,
        resident_models=resident,
        draws=4 if mode == "pilot" else 16,
        events={"practice": 1, "pilot": 8, "study": 64}[mode],
        shared=shared,
        models=REVISIONS if live else {},
        roles=ROLES if live else {},
        writers=list(WRITERS.values()) if live else list(WRITERS.values())[:2],
        writer_templates=formats,
        decoding=SAMPLING,
        judges=GREEDY,
        precision=PRECISION if live else "saved responses",
        versions=versions(live),
        python=sys.version.split()[0],
        code=inputs(code_files()),
        fixtures=inputs(p for p in (PACKAGE / "fixtures").rglob("*") if p.is_file()),
    )


def read_json(file):
    return json.loads(Path(file).read_text())


def plan_data(pilot):
    original = read_json(pilot / "run.json")["settings"]
    if original["mode"] != "pilot" or original["events"] != 8 or original["draws"] != 4:
        raise ValueError("Expected the completed development configuration")
    settings = dict(original, mode="study", events=DESIGN["events"], draws=DESIGN["draws"])
    review = read_json(pilot / "pilot_review.json")
    if review["decision"] != "proceed":
        raise ValueError("Development did not clear the pilot criteria")
    return dict(
        design=DESIGN,
        settings=settings,
        review=review,
        pilot_hashes={name: checksum(pilot / name) for name in PILOT_FILES},
    )


def propose_plan(run):
    """Package exact tested source and procedure alongside the dated decision."""
    plan = dict(date=date.today().isoformat(), **plan_data(run))
    study = plan["settings"]
    path = run / "plan.json"
    if path.exists():
        plan["date"] = read_json(path)["date"]
    lock(path, plan)
    lock(run / "plan_hash.json", {"sha256": checksum(path)})
    import zipfile

    with zipfile.ZipFile(
        run / "procedure.zip", "w", zipfile.ZIP_DEFLATED, strict_timestamps=False
    ) as archive:
        for image in sorted((TUTORIAL / "images").glob("*.svg")):
            archive.write(image)
        for guide in (TUTORIAL / "HAIC.md", TUTORIAL / "README.md", Path("README.md")):
            if guide.is_file():
                archive.write(guide)
        for name, expected in {**study["code"], **study["fixtures"]}.items():
            if checksum(name) != expected:
                raise ValueError("Procedure changed during development")
            if name.endswith(".ipynb"):
                # Archive only source cells. Local outputs can contain restricted material.
                notebook = read_json(name)
                for cell in notebook["cells"]:
                    cell["metadata"] = {}
                    cell.pop("attachments", None)
                    if cell["cell_type"] == "code":
                        cell.update(outputs=[], execution_count=None)
                notebook["metadata"] = {}
                archive.writestr(name, json.dumps(notebook))
            else:
                archive.write(name)
    return path


def check_plan(plan_path, pilot, settings):
    """Compare *all* study settings before reading a held-out row."""
    plan = read_json(plan_path)
    try:
        dated = date.fromisoformat(plan.pop("date"))
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("Missing valid plan date") from exc
    if dated > date.today() or plan.get("settings") != settings or plan.get("design") != DESIGN:
        raise ValueError("Study configuration conflicts with the dated plan")
    if (
        plan != plan_data(pilot)
        or checksum(plan_path) != checksum(pilot / "plan.json")
        or read_json(pilot / "plan_hash.json")["sha256"] != checksum(plan_path)
    ):
        raise ValueError("Pilot manifest or plan changed")


def hardware_info(live):
    hardware = dict(system=platform.platform(), processor=platform.machine())
    if live:
        import torch

        hardware.update(
            cuda=torch.version.cuda,
            devices=[str(torch.cuda.get_device_properties(i)) for i in range(torch.cuda.device_count())],
        )
    return hardware


def start(mode, run, seed=2027, *, companion=False):
    """Call in every kernel. A missing plan fails before any tokenizer or data access."""
    if mode not in ("practice", "pilot", "study"):
        raise ValueError("E1_MODE must be practice, pilot or study")
    run = Path(run).resolve()
    if mode == "study":
        if not os.getenv("E1_PLAN") or not Path(os.environ["E1_PLAN"]).is_file():
            raise ValueError("Study requires a dated E1_PLAN")
        if not os.getenv("E1_PILOT_DIR"):
            raise ValueError("Study requires E1_PILOT_DIR")
        pilot = Path(os.environ["E1_PILOT_DIR"]).resolve()
        plan = Path(os.environ["E1_PLAN"])
        if run == pilot or pilot in run.parents or run in pilot.parents:
            raise ValueError("Separate pilot and study directories required")
        if read_json(plan).get("settings", {}).get("seed") != seed:
            raise ValueError("Seed conflicts with the dated plan")
    if mode != "practice" and (
        BASE.resolve() not in run.parents or run == DEFAULT.resolve() or DEFAULT.resolve() in run.parents
    ):
        raise ValueError("Choose a separate live directory under data/corpus/experiment_1")
    settings = settings_for(mode, seed)
    if mode == "study":
        check_plan(plan, pilot, settings)
        settings.update(pilot_dir=str(pilot), plan_hash=checksum(plan))
    if companion:
        if mode == "pilot":
            raise ValueError("07 runs only in practice or study")
        run = run / "tuition"
        settings.update(companion=True, events=4, draws=16, writers=list(WRITERS.values()))
    info = run / "run.json"
    if run.is_dir() and not info.exists() and any(run.iterdir()):
        raise ValueError("Choose an empty directory or resume a recorded run")
    run.mkdir(parents=True, exist_ok=True)
    if info.exists():
        if read_json(info)["settings"] != settings:
            raise ValueError("Changed settings or code. Choose a new run directory.")
    else:
        # A private transfer to a compute cluster need not include the Git history.
        # File hashes above identify the exact working tree, including uncommitted code.
        transferred = Path("experiment_1_source.json")
        revision = "unavailable"
        if transferred.is_file():
            revision = read_json(transferred)["base_revision"]
        elif shutil.which("git"):
            result = subprocess.run(
                ["git", "rev-parse", "HEAD"], text=True, capture_output=True, check=False
            )
            if result.returncode == 0:
                revision = result.stdout.strip()
        hardware = hardware_info(mode != "practice")
        if mode != "practice":
            save_json(
                run / "dependencies.json",
                {d.name: d.version for d in metadata.distributions() if d.name},
            )
        save_json(info, dict(settings=settings, revision=revision, hardware=hardware))
        if mode == "study":
            (run / "plan.json").write_bytes(plan.read_bytes())
    if mode == "pilot":
        from src.fact_shift.sampling.article_screening import LEGACY, NAMES

        extracts = [LEGACY / f"{x}.parquet" for x in NAMES]
        if os.getenv("E1_PREVIOUS_PILOT"):
            extracts.append(Path(os.environ["E1_PREVIOUS_PILOT"]) / "events.parquet")
        lock(run / "archive_inputs.json", inputs(extracts))
    job = os.getenv("SLURM_JOB_ID", "")
    if mode != "practice" and job.isdecimal():
        # A CPU-only first stage can precede several distinct GPU allocations.
        (run / "jobs").mkdir(exist_ok=True)
        save_json(
            run / "jobs" / f"{job}-{os.getpid()}.json",
            dict(job=job, stage=os.getenv("E1_STEP", "interactive"), hardware=hardware_info(True)),
        )
    return run, settings, LocalModel(run, mode)


def verify_study_copy(run):
    """02 must start at the same cursor 01 copied from the approved pilot."""
    record = read_json(run / "run.json")["settings"]
    plan = run / "plan.json"
    if record["mode"] != "study" or checksum(plan) != record["plan_hash"]:
        raise ValueError("Study plan changed")
    hashes = read_json(plan)["pilot_hashes"]
    for name in ("events.parquet", "source_manifest.parquet"):
        if checksum(run / name) != hashes[name]:
            raise ValueError(f"Study copy of {name} differs from the approved pilot")


def publication_hash():
    from src.fact_shift.sampling.article_screening import publication_path

    path = publication_path()
    return checksum(path) if path.is_file() else None


def selection_inputs(run):
    """Evidence used to screen the articles must remain intact during case review."""
    return dict(
        publications=publication_hash(),
        manifest=checksum(run / "source_manifest.parquet"),
        screening=checksum(run / "screening.parquet"),
    )


def record_selection(run, seed, evidence):
    data = selection_inputs(run)
    if data["publications"] != evidence:
        raise ValueError("Publication checks changed while 01 was screening. Rerun 01.")
    lock(run / "selection.json", dict(inputs=data, seed=seed, order=checksum(run / "events.parquet")))


def verify_selection(run, *, seed=None, check_order=True):
    path = run / "selection.json"
    if not path.is_file():
        raise ValueError("Finish 01 before reviewing pilot cases")
    record = read_json(path)
    if record["inputs"] != selection_inputs(run):
        raise ValueError(
            "Publication checks or source files changed after 01. Restore the reviewed files."
        )
    if seed is not None and record["seed"] != seed:
        raise ValueError("Pilot seed conflicts with 01")
    # 02 replaces the original ordering table with the same rows plus its case decisions.
    if check_order and record["order"] != checksum(run / "events.parquet"):
        raise ValueError("Pilot order changed after 01")


def freeze(run, mode):
    files = [run / name for name in ("cases.json", "events.parquet", "source_manifest.parquet")]
    if mode == "pilot":
        verify_selection(run, check_order=False)
        files.append(run / "selection.json")
    lock(run / "freeze.json", {p.name: checksum(p) for p in files})


def require_frozen(run, mode):
    if not (run / "freeze.json").exists():
        raise ValueError("Complete 02 before generation")
    freeze(run, mode)
