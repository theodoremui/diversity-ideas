"""Inventory the original Parquets without ever checking out an LFS object."""

import os
import re
import subprocess
from pathlib import Path
from statistics import median

import pyarrow.parquet as pq

from .. import FIRST, LAST, LEGACY, LFS_PATH, PROJECT
from .baseline_dates import index_dates
from ..quality.coverage_reports import inventory_reports
from ..config.newspaper_sites import SITES
from ..storage.progress_store import Store, checksum, space

POINTER = re.compile(
    rb"version https://git-lfs.github.com/spec/v1\s+oid sha256:([0-9a-f]{64})\s+size (\d+)\s*"
)


def pointer(path):
    if path.stat().st_size <= 1024:
        match = POINTER.fullmatch(path.read_bytes())
        if match:
            return match[1].decode(), int(match[2])


def object_path(folder, sha):
    return folder / "objects" / sha[:2] / sha[2:4] / sha


def lfs_files(store, inputs, project, fetch, *, reuse_inventory=True):
    staging = store.root / "staging/lfs"
    resolved = {}
    pending = []
    for path in inputs:
        if not (details := pointer(path)):
            resolved[path] = (path, checksum(path), "local")
            continue
        sha, nbytes = details
        previous = store.db.execute(
            "SELECT sha256,error FROM sources WHERE file=?", (path.name,)
        ).fetchone()
        if reuse_inventory and previous and previous[0] == sha and not previous[1]:
            continue
        for folder, source in [
            (staging, "staged LFS"),
            (project / ".git/lfs", "local LFS"),
        ]:
            obj = object_path(folder, sha)
            if obj.is_file() and obj.stat().st_size == nbytes and checksum(obj) == sha:
                resolved[path] = (obj, sha, source)
                break
        else:
            pending.append((path, sha, nbytes))
    if pending and fetch:
        space(store.root, temporary=2 * sum(n for _, _, n in pending))
        paths = ",".join(str(LFS_PATH / p.name) for p, _, _ in pending)
        try:
            subprocess.run(
                [
                    "git",
                    "-c",
                    f"lfs.storage={staging}",
                    "-c",
                    "lfs.transfer.maxretries=2",
                    "lfs",
                    "fetch",
                    "--include=" + paths,
                    "origin",
                    "HEAD",
                ],
                env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
                cwd=project,
                check=True,
                timeout=240,
                capture_output=True,
            )
        except (OSError, subprocess.SubprocessError):
            # A failed batch may still have staged some good objects.
            pass
    for path, sha, nbytes in pending:
        obj = object_path(staging, sha)
        valid = obj.is_file() and obj.stat().st_size == nbytes and checksum(obj) == sha
        resolved[path] = (obj if valid else None, sha, "staged LFS")
    return resolved


def number(value):
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return None


def read_legacy(path: Path, name: str, site):
    parquet = pq.ParquetFile(path)
    required = {"year", "month", "day", "body", "url"}
    if not required <= set(parquet.schema_arrow.names):
        raise ValueError("unexpected Parquet schema")
    index = 0
    for batch in parquet.iter_batches(512, columns=sorted(required)):
        for item in batch.to_pylist():
            index += 1
            year = number(item["year"])
            if not year or not FIRST <= year <= LAST:
                continue
            month, day = number(item["month"]), number(item["day"])
            url = str(item["url"] or "").strip()
            # Recorded days stay in the comparison table only.
            yield (
                name,
                index,
                site.key,
                url,
                site.alias(url) if site.url(url) else "",
                year,
                month if month and 1 <= month <= 12 else None,
                day,
                len(item["body"] or ""),
            )


def inventory(store: Store, *, project=PROJECT, fetch=True):
    inputs = sorted(
        p for p in (project / LEGACY).glob("*.parquet") if p.stem.split("-")[0] in SITES
    )
    resolved = lfs_files(store, inputs, project, fetch)
    for path, (obj, sha, source) in resolved.items():
        site = SITES[path.name.split("-")[0]]
        previous = store.db.execute(
            "SELECT sha256,error FROM sources WHERE file=?", (path.name,)
        ).fetchone()
        if previous and previous[0] == sha and not previous[1]:
            continue
        space(store.root, 64 * 1024**2)
        error = ""
        try:
            if obj is None:
                raise ValueError(
                    "LFS object unavailable or failed size/SHA-256 verification"
                )
            total = pq.ParquetFile(obj).metadata.num_rows
            rows = list(read_legacy(obj, path.name, site))
        except (ValueError, OSError) as exc:
            rows, total, error = [], 0, str(exc)[:240]
        with store.change() as db:
            db.execute("DELETE FROM legacy WHERE file=?", (path.name,))
            db.execute("DELETE FROM legacy_dates WHERE file=?", (path.name,))
            db.execute(
                "DELETE FROM meta WHERE key=?", ("inventory_dates_v1:" + path.name,)
            )
            db.executemany("INSERT INTO legacy VALUES(?,?,?,?,?,?,?,?,?)", rows)
            db.execute(
                "INSERT OR REPLACE INTO sources VALUES (?,?,?,?,?,?,?,?,?,?)",
                (
                    path.name,
                    site.key,
                    sha,
                    obj.stat().st_size if obj else 0,
                    source,
                    total,
                    len(rows),
                    sum(r[-2] == 1 for r in rows),
                    median(r[-1] for r in rows) if rows else None,
                    error,
                ),
            )
        if not error and source == "staged LFS":
            obj.unlink()  # the verified inventory is durable, the original pointer is untouched

    index_dates(store, project)
    reports = store.root / "reports"
    reports.mkdir(exist_ok=True)
    inventory_reports(store.db, reports)
    rows = list(store.db.execute("SELECT * FROM sources ORDER BY file"))
    for r in rows:
        print(f"{r['file']:<34} {r['in_range']:>6,}  {r['error'] or r['source']}")
    print(
        f"{sum(r['in_range'] for r in rows):,} rows in {FIRST}–{LAST}. "
        f"{sum(r['first_days'] for r in rows):,} recorded first-of-month days."
    )
    missing = SITES.keys() - {r["school"] for r in rows if not r["error"]}
    if missing:
        print("Missing readable baselines for " + ", ".join(sorted(missing)))
