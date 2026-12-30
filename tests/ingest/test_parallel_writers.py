"""Collectors for different papers can share one archive folder."""

import threading

import pytest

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
