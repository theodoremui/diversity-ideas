"""Collectors for different papers can share one archive folder."""

import asyncio
import json
import threading
from unittest.mock import patch

import pytest

from src.ingest.opinions.collect import crawl_queue
from src.ingest.opinions.collect.crawl_queue import run
from src.ingest.opinions.config.newspaper_sites import SITES
from src.ingest.opinions.storage.progress_store import Store


def test_writers_for_different_papers_share_a_folder(tmp_path):
    with Store(tmp_path, schools=["ucsd"]), Store(tmp_path, schools=["ucr"]):
        with pytest.raises(RuntimeError, match="already running for ucsd"):
            with Store(tmp_path, schools=["upenn", "ucsd"]):
                pass
        # A whole-archive writer must wait for every paper writer.
        with pytest.raises(RuntimeError, match="Another archive writer"):
            with Store(tmp_path):
                pass
        # Reading stays open during a crawl.
        with Store(tmp_path, read_only=True):
            pass
    # A failed attempt releases the locks it took, so upenn is free.
    with Store(tmp_path, schools=["upenn"]):
        pass


def test_whole_archive_writer_blocks_paper_writers(tmp_path):
    with Store(tmp_path):
        with pytest.raises(RuntimeError, match="whole-archive"):
            with Store(tmp_path, schools=["ucsd"]):
                pass
    with Store(tmp_path, schools=["ucsd"]):
        pass


def test_crash_cleanup_touches_only_the_writers_papers(tmp_path):
    with Store(tmp_path) as store:
        with store.change():
            store.enqueue(SITES["ucsd"], "https://ucsdguardian.org/2020/01/01/a/")
            store.enqueue(SITES["ucr"], "https://highlandernews.org/1/b/")
            store.db.execute("UPDATE urls SET status='working'")
    with Store(tmp_path, schools=["ucr"]) as store:
        rows = dict(store.db.execute("SELECT school, status FROM urls").fetchall())
    assert rows == {"ucsd": "working", "ucr": "queued"}
    with Store(tmp_path) as store:
        rows = dict(store.db.execute("SELECT school, status FROM urls").fetchall())
    assert rows == {"ucsd": "queued", "ucr": "queued"}


def test_paper_writers_take_turns_on_the_database(tmp_path):
    errors = []

    def write(key, site):
        try:
            with Store(tmp_path, schools=[key]) as store:
                for n in range(150):
                    with store.change():
                        store.enqueue(site, f"{site.base}/2020/01/01/story-{n}/")
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)

    with Store(tmp_path):
        pass
    threads = [
        threading.Thread(target=write, args=(key, SITES[key]))
        for key in ("ucsd", "ucr", "utaustin")
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert errors == []
    with Store(tmp_path, read_only=True) as store:
        counts = dict(
            store.db.execute("SELECT school, count(*) FROM urls GROUP BY 1").fetchall()
        )
    assert counts == {"ucsd": 150, "ucr": 150, "utaustin": 150}


class NoClient:
    def __init__(self, store):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *unused):
        return False


def test_each_paper_keeps_its_own_year_range(tmp_path):
    seeded = []

    async def no_crawl(*args, **kwargs):
        return None

    def record(store, site, start, end, incremental=False):
        seeded.append((site.key, start, end, incremental))

    with (
        patch.object(crawl_queue, "gate", return_value="passed"),
        patch.object(crawl_queue, "seed", record),
        patch.object(crawl_queue, "run_site", no_crawl),
        patch.object(crawl_queue, "Client", NoClient),
        Store(tmp_path) as store,
    ):
        asyncio.run(run(store, ["ucsd"], action="collect", start=2016, end=2026))
        # Another paper's wider run in the same folder must not hide
        # ucsd's own move from 2016 to 2010.
        asyncio.run(run(store, ["ucr"], action="collect", start=2010, end=2026))
        asyncio.run(run(store, ["ucsd"], action="collect", start=2010, end=2026))
        ranges = {key: json.loads(store.get(f"range:{key}")) for key in ("ucsd", "ucr")}
    assert seeded == [
        ("ucsd", 2016, 2026, False),
        ("ucr", 2010, 2026, False),
        ("ucsd", 2010, 2026, True),
    ]
    assert ranges == {"ucsd": [2010, 2026, "2010-01-01"], "ucr": [2010, 2026, ""]}


def test_old_archives_fall_back_to_the_folder_range(tmp_path):
    seeded = []

    async def no_crawl(*args, **kwargs):
        return None

    with (
        patch.object(crawl_queue, "gate", return_value="passed"),
        patch.object(
            crawl_queue, "seed", lambda s, site, a, b, inc=False: seeded.append(inc)
        ),
        patch.object(crawl_queue, "run_site", no_crawl),
        patch.object(crawl_queue, "Client", NoClient),
        Store(tmp_path) as store,
    ):
        with store.change():
            store.set("start", 2016)
            store.set("end", 2026)
        asyncio.run(run(store, ["dartmouth"], action="collect", start=2010, end=2026))
    assert seeded == [True]
