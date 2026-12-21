"""Source dates for old rows. The recorded day can never validate itself."""

import csv
from datetime import date

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from src.ingest.opinions.baseline.baseline_dates import evidence, header
from src.ingest.opinions.storage.snapshot_export import TABLES
from src.ingest.opinions.baseline.parquet_inventory import inventory
from src.ingest.opinions.storage.progress_store import Store, checksum


@pytest.mark.parametrize(
    ("key", "lines", "expected", "section"),
    [
        (
            "dartmouth",
            [
                "Title",
                "Opinion",
                "Title",
                "By",
                "A. Baker",
                "Published February 9, 2018",
                "Updated March 14, 2018",
            ],
            "2018-02-09",
            "Opinion",
        ),
        (
            "dartmouth",
            ["Title", "Opinion", "Title", "By", "A. Baker", "Updated March 14, 2018"],
            None,
            "Opinion",
        ),
        (
            "princeton",
            ["Title", "OPINION", "Title", "A. Baker", "March 1, 2018 | 7:28pm EST"],
            "2018-03-01",
            "OPINION",
        ),
        (
            "princeton",
            ["Title", "CARTOON", "Title", "A. Baker", "March 1, 2018 | 7:28pm EST"],
            "2018-03-01",
            "CARTOON",
        ),
        (
            "princeton",
            [
                "Title",
                "OPINION",
                "Title",
                "March 1, 2018 | 7:28pm EST",
                "March 2, 2018 | 2:56pm EST",
            ],
            None,
            "OPINION",
        ),
        (
            "princeton",
            [
                "Title",
                "OPINION",
                "Title",
                "A. Baker",
                "Updated March 1, 2018 | 7:28pm EST",
            ],
            None,
            "OPINION",
        ),
        (
            "princeton",
            [
                "Title",
                "OPINION",
                "Another title",
                "A. Baker",
                "March 1, 2018 | 7:28pm EST",
            ],
            None,
            None,
        ),
        (
            "upenn",
            ["Title", "Title", "By Alex Bird", "and Kim Bird", "02/29/20 11:59pm"],
            "2020-02-29",
            None,
        ),
        ("upenn", ["Title", "Title", "By Alex Bird", "02/29/18 11:59pm"], None, None),
        ("upenn", ["Title", "Title", "Column", "02/20/18 11:59pm"], None, None),
        (
            "upenn",
            ["Title", "Title", "By Alex Bird"] + ["Other"] * 18 + ["02/20/18 11:59pm"],
            None,
            None,
        ),
    ],
)
def test_only_specific_datelines_count(key, lines, expected, section):
    assert header(key, "\n\n ".join(lines)) == (expected, section)


def test_support_requires_calendar_agreement_and_article_address():
    row = {
        "school": "harvard",
        "year": 2018,
        "month": 4,
        "day": 1,
        "url": "https://www.thecrimson.com/article/2018/4/23/garden/",
    }
    day = evidence(row)
    assert day[3:] == ("2018-04-23", "day", "permalink", "different_day")
    assert row["day"] == 1
    assert evidence({**row, "year": 2023})[3:] == (
        None,
        "unknown",
        None,
        "year_conflict",
    )
    assert evidence({**row, "month": 3})[3:] == (
        "2018",
        "year",
        "recorded_year",
        "month_conflict",
    )
    assert evidence(row, "2018-04-02")[3:] == (
        "2018-04",
        "month",
        "permalink",
        "day_conflict",
    )
    for link in [
        row["url"].replace("/article/", "/image/"),
        "https://elsewhere.invalid/2018/04/23/title/",
    ]:
        assert evidence({**row, "url": link})[-1] == "non_article_url"
    sun = {
        **row,
        "school": "cornell",
        "url": "https://cornellsun.com/2018/04/23/title/",
    }
    assert evidence(sun)[3:] == day[3:]


def test_first_of_month_inventory_retains_all_raw_days_and_tracks_file_revisions(
    tmp_path,
):
    source = tmp_path / "data/legacy_2023/opinion/princeton-opinion.parquet"
    source.parent.mkdir(parents=True)
    base = {
        "year": 2018,
        "month": 3,
        "day": 1,
        "url": "https://www.dailyprincetonian.com/article/2018/03/garden",
        "body": "Title\nOPINION\nTitle\nI attended the meeting.",
    }

    def rewrite(days):
        rows = [{**base, "year": 2008}]
        for i in days:
            body = (
                base["body"]
                if not i
                else "Title\nOPINION\nTitle\nAlex Bird\nMarch "
                + str(i)
                + ", 2018 | 8:30am EST\nMore text"
            )
            rows.append({**base, "body": body, "url": base["url"] + str(i)})
        pq.write_table(pa.Table.from_pylist(rows), source)

    rewrite([1, 7, None])
    digest = checksum(source)
    with Store(tmp_path / "archive") as store:
        inventory(store, project=tmp_path, fetch=False)
        changes = store.db.total_changes
        inventory(store, project=tmp_path, fetch=False)
        assert store.db.total_changes == changes and checksum(source) == digest
        original = list(store.db.execute(TABLES["legacy"]))
        assert [r["ordinal"] for r in original] == [2, 3, 4]
        assert [r["day"] for r in original] == [1, 1, 1]
        assert [r["date_comparison"] for r in original] == [
            "matches",
            "different_day",
            "unconfirmed",
        ]
        assert [r["supported_date"] for r in original] == [
            "2018-03-01",
            "2018-03-07",
            "2018-03",
        ]
        summary = store.root / "reports/inventory_dates.csv"
        row = next(csv.DictReader(summary.read_text().splitlines()))
        assert row["checked"] == "3" and row["supported_days"] == "2"
        assert (
            row["confirmed_first"]
            == row["different_day"]
            == row["unresolved_first"]
            == "1"
        )
        assert "Alex" not in summary.read_text() and "garden" not in summary.read_text()
        rewrite([15])
        inventory(store, project=tmp_path, fetch=False)
        new = list(store.db.execute(TABLES["legacy"]))
        assert len(new) == 1 and date.fromisoformat(new[0]["supported_date"]).day == 15
        assert store.db.execute("SELECT count(*) FROM legacy_dates").fetchone()[0] == 1


def test_publisher_day_comparison_needs_unique_identity_and_both_components(tmp_path):
    from src.ingest.opinions.baseline.baseline_dates import source_dates
    from src.ingest.opinions.config.newspaper_sites import SITES

    site = SITES["ucsd"]
    with Store(tmp_path / "db") as s, s.change() as db:
        # The same URL can have multiple links to one canonical article.
        for i, (published, recorded, reference) in enumerate(
            [
                ("2017-03-01", 1, "2017-03-01"),
                ("2017-03-06", 1, "2017-03-07"),
                ("2017-03", 1, "2017-03"),
                ("2017-03-14", 12, None),
                (None, 1, None),
                ("2017-03-20", 1, None),
            ]
        ):
            url = site.url(f"/2017/03/01/story-{i}/")
            alias = site.alias(url)
            db.execute(
                "INSERT INTO legacy VALUES(?,?,?,?,?,2017,3,?,70)",
                ("paper", i, site.key, url, alias, recorded),
            )
            if reference:
                db.execute(
                    "INSERT INTO legacy_dates(file,ordinal,supported_date) VALUES('paper',?,?)",
                    (i, reference),
                )
            if not published:
                continue
            db.execute(
                "INSERT INTO articles(id,school,published,url,data) VALUES(?,?,?,?,x'')",
                (str(i), site.key, published, url),
            )
            s.enqueue(site, url)
            db.execute("UPDATE urls SET article_id=? WHERE url=?", (str(i), url))
            if i in (0, 5):
                second = url + "secondary"
                s.enqueue(site, second)
                db.execute(
                    "UPDATE urls SET article_id=?,alias=? WHERE url=?",
                    ("0", alias, second),
                )
        row = dict(source_dates(db).fetchone())
        assert row == {
            "institution": "ucsd",
            "legacy_rows": 6,
            "matched_rows": 4,
            "ambiguous_rows": 1,
            "unmatched_rows": 1,
            "publisher_days": 3,
            "recorded_first": 5,
            "confirmed_first": 1,
            "changed_first": 1,
            "unresolved_first": 3,
            "other_date_changes": 1,
            "compared_evidence": 2,
            "different_evidence": 1,
            "publisher_one_day_earlier": 1,
        }
        rows = list(db.execute(TABLES["legacy"]))
        assert rows[0]["article_id"] == "0" and rows[-1]["article_id"] is None
        assert rows[1]["day"] == 1 and rows[1]["supported_date"] == "2017-03-07"
