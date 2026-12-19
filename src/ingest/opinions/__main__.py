"""Command line interface for the campus opinion archive."""

import argparse
import asyncio
import json
import shutil
import sqlite3
import sys
from pathlib import Path

from . import DEFAULT_ROOT, FIRST, LAST
from .collect.crawl_queue import gate, run
from .archives.historical_text import SUPPORTED
from .baseline.parquet_inventory import inventory
from .config.newspaper_sites import SITES
from .storage.progress_store import GIB, StoragePause, Store


def status(store, schools):
    print(
        f"{'Paper':<15} {'Accepted':>8} {'Pending':>8} {'Failed':>8} {'Excluded':>8} {'Aliases':>8} {'Listings':>9}   Pilot"
    )
    for key in schools:
        totals = dict(
            store.db.execute(
                "SELECT status,count(*) FROM urls WHERE school=? GROUP BY status",
                (key,),
            )
        )
        print(
            f"{key:<15} {totals.get('accepted', 0):>8,} {totals.get('queued', 0) + totals.get('working', 0):>8,}"
            f" {totals.get('failed', 0):>8,} {totals.get('excluded', 0):>8,} {totals.get('duplicate', 0):>8,}"
            f" {totals.get('done', 0):>9,}   {gate(store, SITES[key])}"
        )
    print(
        f"{shutil.disk_usage(store.root).free / GIB:.1f} GiB free. Last update {store.get('updated', 'none')}."
    )
    for r in store.db.execute(
        "SELECT school,detail FROM notes WHERE category='paused' ORDER BY school"
    ):
        if r[0] in schools:
            print(f"Paused {r[0]} — {r[1]}")


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--root", type=Path, default=DEFAULT_ROOT, help="private archive location"
    )
    commands = cli.add_subparsers(dest="action", required=True)
    inv = commands.add_parser(
        "inventory", help="inventory historical Parquet and stage missing LFS data"
    )
    inv.add_argument(
        "--offline", action="store_true", help="use only available local LFS objects"
    )
    for action, help_text in [
        ("pilot", "test representative articles before collection"),
        ("collect", "discover and fetch historical articles"),
        ("status", "inspect progress and gaps"),
        ("resume", "resume queued work"),
    ]:
        cmd = commands.add_parser(action, help=help_text)
        cmd.add_argument(
            "--school",
            action="append",
            choices=sorted(SITES),
            help="repeat to select several papers",
        )
        if action != "status":
            cmd.add_argument(
                "--retry-failed",
                action="store_true",
                help="retry failed requests subject to current policy",
            )
        if action in {"collect", "resume"}:
            cmd.add_argument(
                "--limit", type=int, help="stop after this many jobs per paper"
            )
        if action == "collect":
            cmd.add_argument("--start", type=int, default=FIRST)
            cmd.add_argument("--end", type=int, default=LAST)
            cmd.add_argument(
                "--incremental",
                action="store_true",
                help="refresh recent listings with overlap",
            )
    clips = commands.add_parser(
        "recover",
        help="import permitted archive clippings or local OCR from a JSON list",
    )
    clips.add_argument("manifest", type=Path)
    captures = commands.add_parser(
        "queue-web", help="queue reviewed Daily Emerald Wayback captures for resume"
    )
    captures.add_argument(
        "urls", type=Path, nargs="?", help="one HTTPS replay URL per line"
    )
    captures.add_argument(
        "--index-year",
        type=int,
        action="append",
        choices=(2012, 2013, 2014),
        help="discover historical opinion indexes in this capture year (repeatable)",
    )
    catalog_cmd = commands.add_parser(
        "catalog", help="index UCSD and UCR issue references from local DPLA metadata"
    )
    catalog_cmd.add_argument("directory", type=Path)
    catalog_cmd.add_argument("--release", metavar="YYYY-MM", required=True)
    historical = commands.add_parser(
        "recover-legacy",
        help="isolate usable historical records during publisher outages",
    )
    historical.add_argument(
        "--school", action="append", choices=SUPPORTED, required=True
    )
    historical.add_argument(
        "--offline", action="store_true", help="use only available local LFS objects"
    )
    empty = commands.add_parser(
        "verify-empty", help="record a verified month with no articles"
    )
    empty.add_argument("school", choices=sorted(SITES))
    empty.add_argument("month")
    empty.add_argument("source", help="archive citation supporting the finding")
    commands.add_parser("validate", help="validate and export a checksummed snapshot")
    verify = commands.add_parser(
        "verify", help="verify a snapshot or backup against its manifest"
    )
    verify.add_argument(
        "snapshot", type=Path, nargs="?", help="defaults to the current local snapshot"
    )
    backup = commands.add_parser(
        "backup", help="copy and verify the validated snapshot on a mounted drive"
    )
    backup.add_argument("mount", type=Path)
    return cli


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.action == "verify":
            from .storage.snapshot_export import verify_snapshot

            folder = args.snapshot or args.root / "current"
            print(f"Verified snapshot {verify_snapshot(folder.expanduser())}")
            return 0
        with Store(
            args.root, read_only=args.action in {"status", "validate", "backup"}
        ) as store:
            if args.action == "inventory":
                inventory(store, fetch=not args.offline)
            elif args.action == "status":
                status(store, args.school or list(SITES))
            elif args.action == "recover":
                from .archives.clipping_recovery import recover

                recover(store, args.manifest)
            elif args.action == "queue-web":
                from .archives.wayback_recovery import queue, queue_catalog

                site = SITES["uoregon"]
                if gate(store, site) != "passed":
                    raise ValueError(
                        "Run a successful Oregon pilot before queuing captures"
                    )
                if not (args.urls or args.index_year):
                    raise ValueError("Supply a capture file or --index-year")
                lines = (
                    args.urls.read_text(encoding="utf-8").splitlines()
                    if args.urls
                    else []
                )
                with store.change():
                    for year in args.index_year or ():
                        queue_catalog(store, site, year)
                    for line in lines:
                        if line.strip():
                            queue(store, site, line.strip())
                print("Run resume --school uoregon to retrieve the queued captures.")
            elif args.action == "catalog":
                from .archives.dpla_catalog import catalog

                for school, n in sorted(
                    catalog(store, args.directory, args.release).items()
                ):
                    print(f"{school:<14} {n:,} library issue records")
            elif args.action == "recover-legacy":
                from .archives.historical_text import recover_historical

                recover_historical(store, args.school, fetch=not args.offline)
            elif args.action == "verify-empty":
                from .archives.clipping_recovery import verify_empty

                verify_empty(store, args.school, args.month, args.source)
            elif args.action == "validate":
                from .storage.snapshot_export import validate

                validate(store)
            elif args.action == "backup":
                from .storage.snapshot_backup import backup

                backup(store, args.mount)
            else:
                default = (
                    json.loads(store.get("schools", "[]"))
                    if args.action == "resume"
                    else []
                )
                schools = list(dict.fromkeys(args.school or default or SITES))
                asyncio.run(
                    run(
                        store,
                        schools,
                        action=args.action,
                        start=getattr(args, "start", FIRST),
                        end=getattr(args, "end", LAST),
                        limit=getattr(args, "limit", None),
                        incremental=getattr(args, "incremental", False),
                        retry=args.retry_failed,
                    )
                )
    except KeyboardInterrupt:
        print(
            "Interrupted. Committed work is safe. Run resume to continue.",
            file=sys.stderr,
        )
        return 130
    except (
        StoragePause,
        RuntimeError,
        EOFError,
        OSError,
        ValueError,
        TypeError,
        sqlite3.Error,
    ) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
