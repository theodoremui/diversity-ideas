"""Fill the notebook response cache across the GPUs of one Slurm allocation."""

import argparse
import json
import multiprocessing
import os
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from src.fact_shift.labeling import assertion_calibration as calibration
from src.fact_shift.runs import cluster_runner as cluster
from src.fact_shift.labeling import claim_expansion as expansion
from src.fact_shift.runs import model_calls as models
from src.fact_shift.runs import preflight_checks as preflight
from src.fact_shift.sampling import request_schedule as requests
from src.fact_shift.runs import run_provenance as runtime
from src.fact_shift.labeling import reader_votes as votes


@dataclass(frozen=True)
class Call:
    role: str
    prompt: str
    seed: int
    request_id: str | None = None
    chat_format: str = "native"

    def invoke(self, model):
        return model(
            self.role, self.prompt, seed=self.seed,
            request_id=self.request_id, chat_format=self.chat_format,
        )


def draft_calls(plan):
    for row in plan.sort_values("order").itertuples():
        yield Call(row.checkpoint, row.prompt, row.seed, row.attempt_id, row.chat_format)


def panel_calls(uid, text, inventory, seed, *, expanded=False):
    chunked = expanded and len(inventory) > 16
    width = 16 if chunked else len(inventory)
    if chunked:
        inventory = sorted(inventory, key=lambda r: models.digest(f"{seed}/{uid}/{r['reason_id']}"))
    for offset in range(0, len(inventory), width):
        prompt, _ = votes.judge_request(
            text, inventory[offset : offset + width], uid, seed, presence_only=chunked
        )
        for judge in votes.JUDGES:
            yield Call(judge, prompt, seed)


def judge_calls(documents, cases, seed, *, expanded=False):
    reasons = {case["event_id"]: case["reasons"] for case in cases}
    for doc in documents.itertuples(index=False):
        yield from panel_calls(
            doc.attempt_id, doc.text, reasons[doc.event_id], seed, expanded=expanded
        )


def calibration_calls(plan, ballots, documents, cases, mode, seed):
    checks = calibration.insertion_checks(plan, cases, documents, ballots, seed)
    selected = checks[checks.selected].groupby(calibration.CELL)
    cells = plan[calibration.CELL].drop_duplicates().sort_values(calibration.CELL)
    by_event = {case["event_id"]: case for case in cases}
    for group in cells.to_dict("records"):
        case = by_event[group["event_id"]]
        examples = calibration.template_pairs(case, mode)
        for index, example in enumerate(examples):
            uid = models.digest(f"templates/{group}/{index}")
            yield from panel_calls(uid, example["text"], case["reasons"], seed)
        key = tuple(group[column] for column in calibration.CELL)
        if key in selected.groups:
            examples = calibration._insertions(case, selected.get_group(key))
            for index, example in enumerate(examples):
                uid = models.digest(f"insertions/{group}/{index}")
                yield from panel_calls(uid, example["text"], case["reasons"], seed)


def grouping_calls(cases, pool, seed):
    for case in cases:
        event = case["event_id"]
        previous = {
            models.digest(f"{seed}/listed/{reason['reason_id']}")[:12]: reason["definition"]
            for reason in case["reasons"]
        }
        for block in expansion._chunks(pool.get(event, {})):
            previous.update(block)
            for against in expansion._chunks(previous):
                # Use the same serialization as group_claims for an identical cache key.
                prompt = expansion.GROUP + json.dumps(
                    {"compare": block, "against": against}, ensure_ascii=False
                )
                for judge in votes.JUDGES:
                    yield Call(judge, prompt, seed)


def split_calls(calls, workers):
    """Co-locate requests for each checkpoint and split large groups across cards."""
    groups = defaultdict(list)
    for call in dict.fromkeys(calls):
        groups[models.ROLES.get(call.role, call.role)].append(call)
    ordered = [call for group in groups.values() for call in group]
    count = min(workers, len(ordered))
    size, extra = divmod(len(ordered), count) if count else (0, 0)
    start = 0
    for index in range(count):
        end = start + size + (index < extra)
        yield ordered[start:end]
        start = end


def fill_worker(run, mode, gpu, progress, calls):
    os.environ["CUDA_VISIBLE_DEVICES"] = gpu
    os.environ["E1_PROGRESS_FILE"] = str(progress)
    hardware = preflight.check_gpu()
    if len(hardware["devices"]) != 1:
        raise RuntimeError("Expected one visible GPU per inference worker")
    model = models.LocalModel(run, mode)
    for call in calls:
        call.invoke(model)
    return sum(count["calls"] for count in model.progress.values())


@contextmanager
def cache_only():
    previous = os.environ.get("E1_CACHE_ONLY")
    os.environ["E1_CACHE_ONLY"] = "1"
    try:
        yield
    finally:
        if previous is None:
            os.environ.pop("E1_CACHE_ONLY")
        else:
            os.environ["E1_CACHE_ONLY"] = previous


def fill_stage(run, mode, devices, name, calls):
    shards = list(split_calls(calls, len(devices)))
    if not shards:
        return
    started = time.monotonic()
    count = sum(map(len, shards))
    print(f"{name}: {count:,} unique requests on {len(shards)} GPUs", flush=True)
    with ProcessPoolExecutor(
        max_workers=len(shards), mp_context=multiprocessing.get_context("spawn"), max_tasks_per_child=1,
    ) as pool:
        tasks = [
            pool.submit(
                fill_worker, run, mode, gpu,
                Path(os.environ["E1_LOGS"]) / f"calls-{os.environ['SLURM_JOB_ID']}-{name}-{index}.jsonl",
                shard,
            )
            for index, (gpu, shard) in enumerate(zip(devices, shards))
        ]
        generated = sum(task.result() for task in tasks)
    print(
        f"{name}: {generated:,} new responses, {count - generated:,} cached, "
        f"{time.monotonic() - started:.1f} seconds elapsed",
        flush=True,
    )


def run_parallel(*, primary_only):
    mode = os.environ["E1_MODE"]
    run = Path(os.environ["E1_RUN_DIR"]).resolve()
    seed = int(os.environ["E1_SEED"])
    job = os.environ["SLURM_JOB_ID"]
    devices = os.environ.get("CUDA_VISIBLE_DEVICES", "").split(",")
    if "" in devices or len(set(devices)) != len(devices):
        raise RuntimeError("Expected Slurm to expose the allocated GPUs in CUDA_VISIBLE_DEVICES")
    if mode not in ("pilot", "study") or os.environ.get("E1_CACHE_ONLY") == "1":
        raise ValueError("Use the parallel launcher for live pilot or study inference")

    with cluster.exclusive(run):
        runtime.require_frozen(run, mode)
        run, settings, model = runtime.start(mode, run, seed)
        if settings["resident_models"] != 1:
            raise ValueError("Use a run recorded with E1_RESIDENT_MODELS=1 for one model per worker")
        models.save_json(
            run / "jobs" / f"{job}-parallel.json",
            dict(job=job, gpu_count=len(devices), primary_only=primary_only, code=runtime.inputs(
                [Path(__file__), Path(__file__).with_suffix(".sh")]
            )),
        )

        cases = runtime.read_json(run / "cases.json")
        plan = requests.schedule(cases, settings)
        requests.save_schedule(run, plan)
        models.save_json(run / "preview.json", requests.preview(plan, mode))
        fill_stage(run, mode, devices, "drafts", draft_calls(plan))
        with cache_only():
            cluster.execute("03", run)

        documents = votes.documents_from(run)
        fill_stage(run, mode, devices, "judgments", judge_calls(documents, cases, seed))
        with cache_only():
            ballots, _ = votes.editorial_panel(run, cases, mode, model, seed)
            cluster.execute("05", run)
        print(f"Primary tables are ready in {run / 'results.parquet'}", flush=True)
        if primary_only:
            return

        fill_stage(
            run, mode, devices, "calibration",
            calibration_calls(plan, ballots, documents, cases, mode, seed),
        )
        with cache_only():
            cluster.execute("04", run)

        pool = expansion._pool(run, seed)
        fill_stage(run, mode, devices, "grouping", grouping_calls(cases, pool, seed))
        with cache_only():
            expanded, _, _ = expansion.group_claims(cases, pool, model, seed)
        fill_stage(run, mode, devices, "rescoring", judge_calls(documents, expanded, seed, expanded=True))
        with cache_only():
            cluster.execute("06", run)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--primary-only", action="store_true",
        help="Finish after notebook 05; rerun without this flag to complete calibration and 06.",
    )
    run_parallel(primary_only=parser.parse_args().primary_only)
