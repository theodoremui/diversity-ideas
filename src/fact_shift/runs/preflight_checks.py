"""Check the private archive and exact model snapshots before spending GPU hours."""

import os
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from src.fact_shift.runs import model_calls as models
from src.fact_shift.runs import run_provenance as runtime
from src.fact_shift.sampling import article_screening as sources

# Total bytes in model*.safetensors at each exact revision in models.REVISIONS.
# This excludes duplicate PyTorch .bin files and Mistral's alternate packaging.
WEIGHT_BYTES = {
    models.WRITERS["Tulu", "SFT"]: 16_060_687_448,
    models.WRITERS["Tulu", "DPO"]: 16_060_687_448,
    models.WRITERS["Olmo", "SFT"]: 14_596_063_712,
    models.WRITERS["Olmo", "DPO"]: 14_596_063_712,
    models.READERS["qwen"]: 65_524_328_560,
    models.READERS["mistral"]: 48_022_800_560,
    models.READERS["gemma"]: 54_864_980_440,
    models.ROLES["draft"]: 29_540_134_000,
}
FILES = [
    "*.json",
    "*.jinja",
    "*.model",
    "merges.txt",
    "model*.safetensors",
    "LICENSE*",
    "NOTICE*",
    "notice.txt",
    "README.md",
]
PROBE = "Respond with the single word ready."


def archive():
    """No event selection, model, GPU, publication edits or live run directory."""
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        frame = sources.date_frame(sources.read_articles(), tmp)
        raw = runtime.read_json(tmp / "raw_counts.json")
    dates = sources.publication_dates(pd.DataFrame())
    records = sources.clean_articles(frame, dates)
    november = [r for r in records if r["stored"].startswith("2022-11")]
    return dict(
        **raw,
        november=len(november),
        november_verified=sum(bool(r["published"]) for r in november),
        november_30_urls=sum("/2022/11/30/" in r["url"] for r in november),
        exclusions=pd.Series([r["rejection"] for r in records if r["rejection"]])
        .value_counts()
        .to_dict(),
        awaiting_screen=sum(not r["rejection"] for r in records),
    )


def shard_files(folder):
    index = runtime.read_json(folder / "model.safetensors.index.json")
    names = set(index["weight_map"].values())
    if not names or any(Path(s).name != s or not s.endswith(".safetensors") for s in names):
        raise ValueError("Invalid weight index")
    return [folder / name for name in sorted(names)]


def check_snapshot(name, folder):
    """The Hub can return a partially cached directory in offline mode."""
    if folder.name != models.REVISIONS[name]:
        raise ValueError(f"Wrong cached revision for {name}")
    paths = shard_files(folder)
    size = sum(p.stat().st_size for p in paths)
    if size != WEIGHT_BYTES[name]:
        raise ValueError(
            f"{name} has {size} weight bytes, expected {WEIGHT_BYTES[name]}. Check the cache."
        )
    for filename in ("config.json", "generation_config.json"):
        runtime.read_json(folder / filename)
    return size


def fetch():
    """The only cluster command that needs Hub networking. No articles leave the host."""
    from huggingface_hub import constants, hf_hub_download, snapshot_download

    if constants.HF_HUB_OFFLINE:
        raise ValueError("For this command only, set HF_HUB_OFFLINE=0")
    cache = Path(constants.HF_HUB_CACHE)
    cache.mkdir(parents=True, exist_ok=True)
    # Check gated access before starting any large transfer.
    gemma = models.READERS["gemma"]
    order = [gemma, *[name for name in models.REVISIONS if name != gemma]]
    needed = 0
    for name in order:
        index = hf_hub_download(name, "model.safetensors.index.json", revision=models.REVISIONS[name])
        cached = sum(p.stat().st_size for p in shard_files(Path(index).parent) if p.is_file())
        needed += max(0, WEIGHT_BYTES[name] - cached)
    if shutil.disk_usage(cache).free < needed:
        raise OSError(f"Need about {needed / 1e9:.1f} GB more model storage in {cache}")
    print(f"Fetching approximately {needed / 1e9:.1f} GB into {cache}", flush=True)
    for name in order:
        folder = snapshot_download(
            name, revision=models.REVISIONS[name], allow_patterns=FILES, max_workers=2
        )
        size = check_snapshot(name, Path(folder))
        print(f"Checked {name}, {size:,} bytes", flush=True)


def cached_models():
    """Check all eight tokenizers, instruction wrappers and weight shards without a download."""
    from huggingface_hub import snapshot_download

    inventory = {}
    for name, revision in models.REVISIONS.items():
        folder = Path(snapshot_download(name, revision=revision, local_files_only=True))
        size = check_snapshot(name, folder)
        text, ids = models.render(name, PROBE)
        if text.count(PROBE) != 1 or not ids:
            raise ValueError(f"Invalid single user message for {name}")
        inventory[name] = dict(revision=revision, weight_bytes=size, probe_tokens=len(ids))
    return inventory


def check_gpu():
    import torch

    if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():
        raise RuntimeError("A CUDA allocation with bfloat16 support is required for the HAIC launcher.")
    devices = []
    for index in range(torch.cuda.device_count()):
        props = torch.cuda.get_device_properties(index)
        # A CUDA build can import but lack kernels for the allocated GPU architecture.
        x = torch.ones((8, 8), device=f"cuda:{index}", dtype=torch.bfloat16)
        if (x @ x)[0, 0].item() != 8:
            raise RuntimeError("CUDA bfloat16 matrix check failed")
        devices.append(dict(name=props.name, bytes=props.total_memory))
    return dict(torch=torch.__version__, cuda=torch.version.cuda, devices=devices)


def smoke():
    """Load one checkpoint at a time on the allocated GPU. Never create a research response."""
    import gc

    import torch

    hardware = check_gpu()
    inventory = cached_models()
    with TemporaryDirectory() as folder:
        backend = models.LocalModel(Path(folder), "pilot")
        for name, stats in inventory.items():
            print(f"Testing {name}", flush=True)
            backend.loaded.clear()
            gc.collect()
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()
            reply = backend.generate(name, PROBE, 2027, "native")
            if not reply["text"].strip() or reply["precision"] != "torch.bfloat16":
                raise ValueError(f"Empty reply or wrong precision for {name}")
            if any(p.device.type != "cuda" for p in backend.loaded[name].parameters()):
                raise RuntimeError(f"{name} did not fit on the allocated GPUs")
            stats.update(
                output_tokens=reply["output_tokens"],
                stop=reply["stop_reason"],
                seconds=reply["seconds"],
                peak_memory_bytes=torch.cuda.max_memory_allocated(),
            )
    return dict(job=os.getenv("SLURM_JOB_ID"), hardware=hardware, checkpoints=inventory)
