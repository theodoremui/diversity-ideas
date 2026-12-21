"""Command line interface for the campus opinion archive."""

import argparse
import asyncio
import json
import shutil
import sqlite3
import sys
from pathlib import Path

from . import DEFAULT_ROOT, DESKS, FIRST, LAST, NEWS_ROOT
from .collect.crawl_queue import gate, run
from .archives.historical_text import SUPPORTED
from .baseline.parquet_inventory import inventory
from .config.newspaper_sites import SITES, active_desk, load_sites, select_desk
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


# The news desk shares the collector, queue and export with opinion.
NEWS_ACTIONS = {
    "pilot",
    "collect",
    "status",
    "resume",
    "validate",
    "verify",
    "backup",
    "scout",
    "rescope",
}


def desk_option(cli):
    cli.add_argument(
        "--desk",
        choices=DESKS,
        default="opinion",
        help="section to collect; news uses data/corpus/news_2010_2026 by default",
    )


def check_desk(store, desk):
    """Keep news and opinion results in separate roots."""
    marked = store.get("desk")
    if marked is None:
        if desk == "opinion":
            return
        if store.db.execute("SELECT 1 FROM urls LIMIT 1").fetchone():
            raise ValueError(
                f"{store.root} already holds opinion results. Use a separate --root for news."
            )
        if not store.read_only:
            with store.db:
                store.set("desk", desk)
    elif marked != desk:
        raise ValueError(f"{store.root} holds the {marked} desk. Pass --desk {marked}.")


def fast_rate(text):
    rate = float(text)
    if not 0 < rate <= 2:
        raise argparse.ArgumentTypeError("rate must be above 0 and at most 2")
    return rate


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--root",
        type=Path,
        default=None,
        help="private archive location (defaults to the desk's own root)",
    )
    desk_option(cli)
    cli.add_argument(
        "--fast",
        action="store_true",
        help="ignore robots.txt crawl delays and pace by --rate instead",
    )
    cli.add_argument(
        "--rate",
        type=fast_rate,
        default=1.0,
        help="requests per second per publisher with --fast (default 1, at most 2)",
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
    rescope_cmd = commands.add_parser(
        "rescope",
        help="exclude saved news articles that the current scope rule rejects (offline)",
    )
    rescope_cmd.add_argument(
        "--school",
        action="append",
        choices=sorted(SITES),
        help="repeat to select several papers (default: every news paper)",
    )
    rescope_cmd.add_argument(
        "--dry-run", action="store_true", help="count the changes without writing"
    )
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
    scout = commands.add_parser(
        "scout",
        help="propose a paper's news sections and pilots from its live site",
    )
    scout.add_argument(
        "--school",
        action="append",
        required=True,
        choices=sorted(load_sites("opinion")),
        help="repeat to scout several papers, one at a time",
    )
    scout.add_argument(
        "--write",
        action="store_true",
        help="add each finished block to newspapers.yaml",
    )
    return cli


def main(argv=None):
    # Choose the desk first so that --school lists only its papers.
    early = argparse.ArgumentParser(add_help=False)
    desk_option(early)
    desk = early.parse_known_args(argv)[0].desk
    if desk != active_desk():
        select_desk(desk)
    args = parser().parse_args(argv)
    if args.fast:
        from .collect import publisher_client

        publisher_client.FAST = 1 / args.rate
    if args.root is None:
        args.root = NEWS_ROOT if desk == "news" else DEFAULT_ROOT
    if desk != "opinion" and args.action not in NEWS_ACTIONS:
        print(f"{args.action} applies to the opinion desk only.", file=sys.stderr)
        return 2
    if args.action == "scout":
        if desk != "news":
            print("scout proposes news blocks. Pass --desk news.", file=sys.stderr)
            return 2
        from .collect.news_scout import run_scout

        # The scout keeps its robots and pacing records in a throwaway store
        # in the system's temporary folder, never in the archive.
        return 1 if asyncio.run(run_scout(args.school, write=args.write)) else 0
    try:
        if args.action == "verify":
            from .storage.snapshot_export import verify_snapshot

            folder = args.snapshot or args.root / "current"
            print(f"Verified snapshot {verify_snapshot(folder.expanduser())}")
            return 0
        # A crawl for named papers locks only those papers, so collectors for
        # different papers can share one archive folder.
        scoped = args.action in {"pilot", "collect", "resume", "rescope"} and getattr(
            args, "school", None
        )
        with Store(
            args.root,
            read_only=args.action in {"status", "validate", "backup"},
            schools=args.school if scoped else None,
        ) as store:
            check_desk(store, desk)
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
            elif args.action == "rescope":
                if desk != "news":
                    raise ValueError("rescope applies to the news desk. Pass --desk news.")
                from .collect.news_rescope import rescope

                changes = rescope(
                    store, args.school or list(SITES), dry_run=args.dry_run
                )
                verb = "would exclude" if args.dry_run else "excluded"
                for school, counts in changes.items():
                    total = sum(counts.values())
                    detail = "; ".join(f"{n} {r}" for r, n in sorted(counts.items()))
                    print(f"{school:<14} {verb} {total}" + (f" ({detail})" if detail else ""))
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
