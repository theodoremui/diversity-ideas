import csv
import hashlib

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from src.ingest.opinions.storage.snapshot_export import validate
from src.ingest.opinions.archives.historical_text import aggie_text, from_legacy, recover_historical
from src.ingest.opinions.baseline.parquet_inventory import inventory
from src.ingest.opinions.config.newspaper_sites import SITES
from src.ingest.opinions.storage.progress_store import Store

PROSE = "Our campus garden is worth looking after. " * 11


def original(key):
    site = SITES[key]
    content = (
        f"New seeds\nNew seeds\nA smaller plot\nRobin Smith\n9:15 am, Feb 23, 2019\nGuest Columnist\n{PROSE}\nROBIN SMITH\nMost Read\nTweets by yaledailynews"
        if key == "yale"
        else f"New seeds | Daily Nexus\n{PROSE}\nViews expressed on the Opinion page are those of their authors."
    )
    url = "/blog/2019/02/23/garden/" if key == "yale" else "/2019-02-23/garden/"
    if key == "swarthmore":
        url = "/2019/02/23/garden/"
        content = f"New seeds\n{PROSE}\nShare this:FacebookX"
    if key == "ucdavis":
        url = "/2019/02/23/garden/"
        content = f"Column: New seeds\n{PROSE}"
    return {
        "title": "Column: New seeds" if key == "ucdavis" else "New seeds",
        "body": content,
        "year": 2019,
        "month": 2,
        "day": 1,
        "url": site.url(url),
    }


@pytest.mark.parametrize("key", ["yale", "ucsb", "swarthmore", "ucdavis"])
def test_historical_data_always_separate(tmp_path, key):
    data = tmp_path / "data/legacy_2023/opinion"
    data.mkdir(parents=True)
    path = data / (
        f"{key}-opinions.parquet"
        if key in {"swarthmore", "ucdavis"}
        else f"{key}-opinion.parquet"
    )
    row = original(key)
    pq.write_table(pa.Table.from_pylist([row]), path)
    signature = hashlib.sha256(path.read_bytes()).hexdigest()
    with Store(tmp_path / "archive") as store:
        inventory(store, project=tmp_path, fetch=False)
        for _ in range(2):
            recover_historical(store, [key], project=tmp_path, fetch=False)
        assert hashlib.sha256(path.read_bytes()).hexdigest() == signature
        assert not store.db.execute("SELECT 1 FROM articles").fetchone()
        snapshot = validate(store)
        assert snapshot["articles"] == 0 and snapshot["historical_only"] == 1
        record = pq.read_table(
            store.root / f"historical/{key}/2019.parquet"
        ).to_pylist()[0]
        assert record["body"] == PROSE.strip()
        assert record["day"] == 23 and record["retrieved_at"] is None
        assert record["extraction_status"] == "historical_only"
        if key == "yale":
            assert (
                record["authors"] == ["Robin Smith"]
                and record["author_type"] == "guest"
            )
            assert record["subtitle"] == "A smaller plot"
        assert "garden" not in (store.root / "reports/coverage.html").read_text()
        with (store.root / "reports/coverage.csv").open() as f:
            r = next(
                x
                for x in csv.DictReader(f)
                if x["institution"] == key and x["year"] == "2019"
            )
            assert r["historical_only"] == "1" and r["articles"] == "0"
        # Confirmed non-articles and matching accepted versions both suppress
        # fallback rows. A failed fetch alone is not an exclusion.
        with store.change() as db:
            store.enqueue(SITES[key], row["url"])
            db.execute("UPDATE urls SET status='excluded' WHERE url=?", (row["url"],))
            assert not db.execute("SELECT 1 FROM legacy_only").fetchone()
            db.execute("UPDATE urls SET status='failed' WHERE url=?", (row["url"],))
            assert db.execute("SELECT 1 FROM legacy_only").fetchone()
            db.execute(
                "UPDATE urls SET article_id='accepted' WHERE url=?", (row["url"],)
            )
        assert not store.db.execute("SELECT 1 FROM legacy_only").fetchone()


def test_aggie_legacy_requires_matching_headline_and_opinion_evidence():
    site = SITES["ucdavis"]
    title = "New seeds"
    deck = "A letter to our Davis community"
    damaged = "—".encode().decode("latin1")
    byline = f"By Jordan Lee {damaged} jordan@example.org"
    row = original(site.key) | {
        "title": title,
        "body": f"{title}\n{deck}\n{byline}\n{PROSE}",
    }
    a = from_legacy(site, row, "archive", 1)
    assert a["genre"] == "letter" and a["subtitle"] == deck
    assert a["authors"] == ["Jordan Lee"] and a["body"] == PROSE.strip()
    assert "repaired_encoding" in a["review_flags"] and "—" in a["byline"]
    assert a["source_hash"] == hashlib.sha256(row["body"].encode()).hexdigest()
    assert aggie_text(f"Åsa {damaged}\xa0François") == "Åsa —\xa0François"
    for change in (
        {"title": "Other"},
        {"body": row["body"].replace(deck, "")},
        {"body": row["body"].replace(byline, "")},
    ):
        with pytest.raises(ValueError, match="header|opinion heading"):
            from_legacy(site, row | change, "archive", 1)


@pytest.mark.parametrize(
    "credit",
    [
        "JORDAN LEE / AGGIE",
        "Disclaimer: The views and opinions expressed by individual cartoonists belong to them, and may differ from those of The California Aggie.",
    ],
)
def test_aggie_credit_only_cartoon_preserves_http_evidence(tmp_path, credit):
    data = tmp_path / "data/legacy_2023/opinion"
    data.mkdir(parents=True)
    site = SITES["ucdavis"]
    title = "Cartoon: New seeds"
    row = original(site.key) | {
        "title": title,
        "body": f"{title}\n{credit}\nBy: Jordan Lee — jordan@example.org",
    }
    pq.write_table(pa.Table.from_pylist([row]), data / "ucdavis-opinions.parquet")
    with Store(tmp_path / "archive") as s:
        inventory(s, project=tmp_path, fetch=False)
        u = site.url(site.alias(row["url"]))
        with s.change() as db:
            s.enqueue(site, u, priority=18)
            db.execute("UPDATE urls SET status='failed',code=404,reason='HTTP 404'")
        recover_historical(s, [site.key], project=tmp_path, fetch=False)
        saved = s.lookup(site.key, u)
        assert saved["code"] == 404 and saved["status"] == "excluded"
        assert "cartoon" in saved["reason"]
        assert not s.db.execute("SELECT 1 FROM historical").fetchone()


def test_historical_phoenix_requires_both_title_and_footer():
    row = original("swarthmore")
    for change in [
        {"title": "Wrong title"},
        {"body": row["body"].split("Share this")[0]},
    ]:
        with pytest.raises(ValueError, match="header or footer"):
            from_legacy(SITES["swarthmore"], row | change, "archive", 1)


def test_yale_brief_reflection_requires_signed_response():
    row = original("yale")
    title = "9/11 Reflection: Robin Smith"
    prose = "I still remember how we gathered together in the courtyard."
    row["title"] = title
    row["body"] = (
        f"{title}\n{title}\nRobin Smith\n9:15 am, Feb 23, 2019\n{prose}\n"
        "Robin Smith Professor of Art\nMost Read\nTweets by yaledailynews"
    )
    a = from_legacy(SITES["yale"], row, "archive", 1)
    assert a["paragraphs"][0] == prose
    assert {"short", "legacy_only"}.issubset(a["review_flags"])
    for before, after in [
        ("Robin Smith Professor", "Another Author Professor"),
        ("Professor", "Photograph"),
        ("I still", "Click here to see how I still"),
    ]:
        with pytest.raises(ValueError, match="insufficient historical prose"):
            from_legacy(
                SITES["yale"],
                row | {"body": row["body"].replace(before, after)},
                "archive",
                1,
            )


def test_historical_rejects_unverified_dates_and_permissions():
    row = original("yale")
    row["body"] = row["body"].replace("Feb 23", "Feb 01")
    with pytest.raises(ValueError, match="header"):
        from_legacy(SITES["yale"], row, "archive", 2)
    with pytest.raises(ValueError, match="unavailable"):
        from_legacy(SITES["stanford"], row, "archive", 2)


def test_historical_requires_unchanged_source(tmp_path):
    data = tmp_path / "data/legacy_2023/opinion"
    data.mkdir(parents=True)
    path = data / "yale-opinion.parquet"
    row = original("yale")
    pq.write_table(pa.Table.from_pylist([row]), path)
    with Store(tmp_path / "archive") as store:
        inventory(store, project=tmp_path, fetch=False)
        path.write_bytes(b"modified")
        with pytest.raises(ValueError, match="source unavailable"):
            recover_historical(store, ["yale"], project=tmp_path, fetch=False)


def test_santa_cruz_flattened_baseline_preserves_uncertainty():
    site = SITES["ucsantacruz"]
    row = {
        "title": "New seeds",
        "body": "New seeds\n" + PROSE,
        "year": 2019,
        "url": site.url("/2019/02/23/garden/"),
    }
    result = from_legacy(site, row, "archive", 3)
    assert result["extraction_status"] == "historical_only"
    assert result["paragraphs"] == [PROSE.strip()]
    assert "lost_paragraph_boundaries" in result["review_flags"]
    row["title"] = "Other title"
    with pytest.raises(ValueError, match="header"):
        from_legacy(site, row, "archive", 4)


def test_historical_print_notices_alone_are_not_an_article():
    row = original("ucsb")
    row["body"] = (
        "New seeds | Daily Nexus\nA version of this article appeared in the Friday print edition. "
        "Views expressed on the Opinion page do not necessarily reflect the views of the board."
    )
    with pytest.raises(ValueError, match="only print credit and disclaimer"):
        from_legacy(SITES["ucsb"], row, "archive", 5)


def test_yale_historical_bio_and_series_navigation():
    row = original("yale")
    row["body"] = row["body"].replace(
        "ROBIN SMITH\n",
        "This column is part of the News’ Friday Forum. Click here to comment.\n"
        "ROBIN SMITH\nRobin Smith is a junior studying mathematics.\n",
    )
    out = from_legacy(SITES["yale"], row, "archive", 6)
    assert out["paragraphs"] == [
        PROSE.strip(),
        "Robin Smith is a junior studying mathematics.",
    ]
    assert len(out["publisher_notes"]) == 1
    assert "Friday Forum" in out["publisher_notes"][0]


def test_yale_institutional_news_view_is_editorial():
    row = original("yale")
    row["body"] = (
        row["body"]
        .replace("New seeds", "NEWS’ VIEW: New seeds")
        .replace("Robin Smith", "The Yale Daily News")
        .replace("Guest Columnist\n", "")
    )
    out = from_legacy(SITES["yale"], row, "archive", 7)
    assert out["genre"] == "editorial"
    assert out["author_type"] == "unknown"
