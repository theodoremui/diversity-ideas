"""Library reference ingestion is offline and cannot close article gaps."""

import gzip
import json

import pytest

from src.ingest.opinions.__main__ import main
from src.ingest.opinions.archives.dpla_catalog import CATEGORY, catalog
from src.ingest.opinions.quality.coverage_reports import coverage_tables, render_html
from src.ingest.opinions.storage.progress_store import Store, digest


def record(key="ucsd", day="November, 4, 2019", sort="2019-10-31", **updates):
    if key == "ucsd":
        provider = "UC San Diego, Special Collections and Archives"
        title = "UCSD Guardian"
        url = "https://library.ucsd.edu/dc/object/bb12345678"
    else:
        provider = "UC Riverside, Library, Special Collections and University Archives"
        title = "University of California, Riverside Highlander student newspaper"
        url = "https://calisphere.org/item/11111111-2222-3333-4444-555555555555"
    origin = {"url_item": url}
    if sort:
        origin["sort_date_start"] = sort + "T00:00:00Z"
    data = {
        "sourceResource": {
            "collection": [{"title": title}],
            "date": [{"displayDate": day}],
            "description": "Keep this private",
        },
        "id": ("1" if key == "ucsd" else "2") * 32,
        "isShownAt": url,
        "dataProvider": {"name": provider},
        "originalRecord": {"stringValue": json.dumps(origin)},
    }
    data.update(updates)
    return json.dumps({"_source": data}).encode()


def write(folder, *lines):
    folder.mkdir(exist_ok=True)
    (folder / "part-00001.gz").write_bytes(gzip.compress(b"\n".join(lines) + b"\n"))


def test_offline_catalog_preserves_both_dates_and_never_verifies_articles(tmp_path):
    release, root = tmp_path / "parts", tmp_path / "db"
    write(
        release,
        record(),
        record(),
        record(key="ucr", day="2010 January 5", sort=""),
        record(day="January 8, 2009"),
        record(day="January 4, 2027"),
        record(dataProvider={"name": "Unrelated university"}),
        record(sourceResource={"title": ["UCSD Guardian"]}),
    )
    args = ["--root", str(root), "catalog", str(release), "--release", "2026-12"]
    assert main(args) == 0
    with Store(root) as store:
        for table in ("articles", "urls", "months", "robots", "legacy"):
            assert store.db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0
        rows = store.db.execute(
            "SELECT school,detail FROM notes WHERE category=?", (CATEGORY,)
        ).fetchall()
        assert len(rows) == 2
        notes = {k: json.loads(v) for k, v in rows}
        a = notes["ucsd"]
        assert a["catalog_date"] == "2019-11-04"
        assert a["sort_date_start"] == "2019-10-31" and a["date_conflict"]
        assert a["record_sha256"] == digest(record())
        assert a["source"].endswith("/2026/12/cdl.jsonl/part-00001.gz")
        assert "Keep this private" not in str(notes)
        assert not notes["ucr"]["date_conflict"]
        assert "sort_date_start" not in notes["ucr"]
        store.set("validated", "repeat")
        assert catalog(store, release, "2026-12") == {"ucsd": 1, "ucr": 1}
        assert store.get("validated") == "repeat"
        with store.change() as db:
            db.executemany(
                "INSERT INTO months VALUES(?, ?, ?, ?)",
                [
                    (
                        "ucsd",
                        "2019-11",
                        "https://paper.example/wp-json/wp/v2/posts?categories=1",
                        "2026-12-16",
                    ),
                    (
                        "ucsd",
                        "2019-10",
                        "https://paper.example/wp-json/wp/v2/posts?categories=1",
                        "2026-12-16",
                    ),
                    (
                        "ucr",
                        "2010-01",
                        "Manual check of all print and web sections",
                        "2026-12-16",
                    ),
                ],
            )
        annual, monthly, quality, limits = coverage_tables(store, {}, "2026-12-16")
        item = next(
            r for r in monthly if r["month"] == "2019-11" and r["institution"] == "ucsd"
        )
        assert item["library_issue_records"] == item["library_date_conflicts"] == 1
        assert not item["articles"] and item["state"] == "incomplete"
        assert item["print_review_pending"] and not item["empty_evidence"]
        by_month = {(m["institution"], m["month"]): m for m in monthly}
        assert by_month["ucsd", "2019-10"]["state"] == "verified_empty"
        assert by_month["ucr", "2010-01"]["state"] == "verified_empty"
        assert (
            next(r for r in annual if r["institution"] == "yale")[
                "library_issue_records"
            ]
            is None
        )
        html = render_html(annual, monthly, quality, limits, "2026-12-16", 0)
        assert "Library catalog" in html
        assert "Print checks remain open for Nov" in html
        for private in ("library.ucsd.edu", "bb12345678", a["record_sha256"]):
            assert private not in html


@pytest.mark.parametrize(
    "bad",
    [
        record(day="February 30, 2019"),
        record(day="2019 November"),
        record(day="2019"),
        record(day="2019 November 6"),
        record(isShownAt="https://unrelated.example/"),
        record(isShownAt="https://library.ucsd.edu/dc/object/bb88888888"),
        record(originalRecord={"stringValue": "not metadata"}),
    ],
)
def test_bad_or_conflicting_issue_rolls_back_the_entire_import(tmp_path, bad):
    path = tmp_path / "parts"
    write(path, record(), bad)
    with Store(tmp_path / "db") as store:
        with pytest.raises(ValueError):
            catalog(store, path, "2026-12")
        assert not store.db.execute("SELECT * FROM notes").fetchall()


def test_catalog_rejects_nonissues_and_bad_release(tmp_path):
    write(tmp_path, record(dataProvider={"name": "Other library"}))
    with Store(tmp_path / "db") as store:
        with pytest.raises(ValueError, match="No matching"):
            catalog(store, tmp_path, "2026-12")
        with pytest.raises(ValueError, match="release"):
            catalog(store, tmp_path, "2026-13")


def test_only_later_releases_can_revise_an_issue(tmp_path):
    write(tmp_path, record())
    with Store(tmp_path / "db") as store:
        catalog(store, tmp_path, "2026-11")
        write(tmp_path, record(day="2019 November 6"))
        for release in ("2026-11", "2026-10"):
            with pytest.raises(ValueError, match="older"):
                catalog(store, tmp_path, release)
        catalog(store, tmp_path, "2026-12")
        [row] = store.db.execute("SELECT detail FROM notes").fetchall()
        assert json.loads(row[0])["catalog_date"] == "2019-11-06"
