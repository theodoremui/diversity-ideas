"""Collect and export the local newspaper articles."""

import argparse
import asyncio
import sqlite3
import sys
from pathlib import Path

from . import DEFAULT_ROOT, FIRST, LAST, NEWS_ROOT
from .collect.crawler import run
from .config.newspaper_sites import SITES, active_desk, select_desk
from .storage.progress_store import StoragePause, Store


def parser(school=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--desk', choices=('opinion', 'news'), default='opinion')
    cli.add_argument('--root', type=Path, help='local database folder')
    commands = cli.add_subparsers(dest='action', required=True)
    for action in ('collect', 'resume', 'status'):
        command = commands.add_parser(action)
        if school is None:
            command.add_argument('--school', action='append', choices=sorted(SITES),
                                 help='repeat to select several newspapers')
        if action != 'status':
            command.add_argument('--retry-failed', action='store_true')
            command.add_argument('--limit', type=int, help='maximum queued attempts per newspaper')
        if action == 'collect':
            command.add_argument('--start', type=int, default=FIRST)
            command.add_argument('--end', type=int, default=LAST)
            command.add_argument('--incremental', action='store_true', help='revisit section listings (the default)')
            command.add_argument('--url-file', type=Path,
                                 help='also discover article URLs from a local file, one URL per line')
    if school is None:
        commands.add_parser('export', help='refresh local Parquet files for analysis')
    return cli


def status(store, schools):
    print(f"{'Paper':<15} {'Articles':>9} {'Pending':>9} {'Failed':>9}")
    for school in schools:
        count = store.db.execute('SELECT count(*) FROM articles WHERE school=?', (school,)).fetchone()[0]
        urls = dict(store.db.execute('SELECT status,count(*) FROM urls WHERE school=? GROUP BY status', (school,)))
        print(f"{school:<15} {count:>9,} {urls.get('queued', 0) + urls.get('working', 0):>9,} {urls.get('failed', 0):>9,}")
        for note in store.db.execute(
            "SELECT category,url,detail FROM notes WHERE school=? AND category IN ('paused','discovery gap') "
            "ORDER BY category,url", (school,)
        ):
            print(f'  {note["category"].capitalize()}: {note["detail"]} ({note["url"]})')


def main(argv=None, *, school=None):
    early = argparse.ArgumentParser(add_help=False)
    early.add_argument('--desk', choices=('opinion', 'news'), default='opinion')
    desk = early.parse_known_args(argv)[0].desk
    if desk != active_desk():
        select_desk(desk)
    command = parser(school)
    argv = sys.argv[1:] if argv is None else argv
    args = command.parse_args(argv or (['collect'] if school else []))
    if school is not None and school not in SITES:
        command.error(f'{school} has no configured {desk} desk')
    if getattr(args, 'limit', None) is not None and args.limit < 1:
        command.error('--limit must be positive')
    root = args.root or (NEWS_ROOT if desk == 'news' else DEFAULT_ROOT)
    schools = [school] if school is not None else list(dict.fromkeys(getattr(args, 'school', None) or SITES))
    try:
        with Store(root, read_only=args.action in {'status', 'export'},
                   schools=schools if args.action in {'collect', 'resume'} else None) as store:
            marked = store.get('desk')
            if marked and marked != desk:
                raise ValueError(f'This database contains {marked}, not {desk}')
            if not marked:
                if desk == 'news' and store.db.execute('SELECT 1 FROM urls LIMIT 1').fetchone():
                    raise ValueError('This database already contains opinion articles')
                if args.action in {'collect', 'resume'}:
                    with store.change():
                        store.set('desk', desk)
            if args.action == 'status':
                status(store, schools)
            elif args.action == 'export':
                from .storage.export import export
                export(store)
            else:
                start = getattr(args, 'start', FIRST)
                end = getattr(args, 'end', LAST)
                if not FIRST <= start <= end <= LAST:
                    raise ValueError(f'Years must be between {FIRST} and {LAST}')
                url_file = getattr(args, 'url_file', None)
                if url_file:
                    if len(schools) != 1:
                        command.error('--url-file requires exactly one college')
                    site = SITES[schools[0]]
                    if site.access == 'full':
                        lines = [line.strip() for line in url_file.read_text().splitlines()
                                 if line.strip() and not line.lstrip().startswith('#')]
                        urls = [site.url(line) for line in lines]
                        if not urls or not all(site.is_article(url) for url in urls):
                            command.error('--url-file must contain same-publisher article URLs')
                        with store.change():
                            for url in dict.fromkeys(urls):
                                store.enqueue(site, url, section='Archive search', priority=20)
                from .storage.export import export
                try:
                    results = asyncio.run(run(store, schools, start=start, end=end,
                                              resume=args.action == 'resume', retry=args.retry_failed,
                                              limit=args.limit))
                finally:
                    export(store, schools)
                return int(any(result in {'paused', 'incomplete'} for result in results.values()))
    except KeyboardInterrupt:
        print('Stopped. Saved articles and queued requests are preserved.', file=sys.stderr)
        return 130
    except (StoragePause, RuntimeError, OSError, ValueError, sqlite3.Error) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
