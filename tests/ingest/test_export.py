import csv

import pyarrow.parquet as pq
import pytest
from test_extract import article

from src.ingest.opinions import FIRST, LAST
from src.ingest.opinions.storage.snapshot_backup import backup, copy_verified
from src.ingest.opinions.quality.integrity_checks import check_frontier, duplicate_index
from src.ingest.opinions.storage.snapshot_export import validate, verify_snapshot
from src.ingest.opinions.parsing.article_extraction import extract
from src.ingest.opinions.config.newspaper_sites import SITES
from src.ingest.opinions.storage.progress_store import Store


def add(store, school, i, body, canonical=None):
    site = SITES[school]
    page = article(school, contents="<p>" + body + "</p>", date_tag="")
    page.url = page.url.replace("garden", f"garden-{i}")
    if canonical:
        page.body = page.body.replace(
            b"<head>", f'<head><link rel="canonical" href="{canonical}">'.encode()
        )
    record = extract(site, page, retrieved="2025-02-03T00:00:00+00:00")
    with store.change():
        store.enqueue(site, page.url)
        store.save_article(record, page.url)
    return record


@pytest.fixture
def populated(tmp_path):
    with Store(tmp_path / "archive") as store:
        original = " ".join(f"seedling{n}" for n in range(140))
        a = add(store, "cornell", 1, original)
        add(store, "cornell", 2, original, a["canonical_url"])
        add(store, "ucsd", 3, original)
        add(store, "ucsd", 4, original.replace("seedling70", "sapling"))
        for i in range(5, 11):
            add(store, "ucsd", i, " ".join(f"garden{i}plot{n}" for n in range(120)))
        with store.change() as db:
            db.execute(
                "INSERT INTO months VALUES('ucsd','2016-06','https://example.test/issue-register','2026')"
            )
        yield store


def test_groups_preserve_other_publications(populated):
    groups, pairs = duplicate_index(populated)
    assert len(groups) == 3 and len(set(groups.values())) == 1
    assert {r["relationship"] for r in pairs} == {
        "near_text",
        "exact_text",
        "canonical_alias",
    }
    assert populated.db.execute("select count(*) from articles").fetchone()[0] == 9


def test_export_repeatable_samples_and_null_days(populated):
    # A migration note on a verified alias is useful evidence in the URL log.
    with populated.change() as db:
        db.execute(
            "UPDATE urls SET reason='verified migration' WHERE status='duplicate'"
        )
    a = validate(populated)
    b = validate(populated)
    assert a == b
    assert a["articles"] == 9
    assert a["audit"]["sampled"] == 4
    root = populated.root
    assert verify_snapshot(root / "current") == a["snapshot_id"]
    assert (root / "metadata/manifest.json").exists()
    path = root / "articles/cornell/2018.parquet"
    r = pq.read_table(path).to_pylist()[0]
    assert r["day"] is None and r["month"] == 4
    assert r["duplicate_group"]
    assert len(pq.read_table(root / "metadata/duplicates.parquet")) == 3
    assert len(pq.read_table(root / "metadata/urls.parquet")) == 10
    assert not len(pq.read_table(root / "metadata/failures.parquet"))
    with (root / "reports/monthly.csv").open() as file:
        months = list(csv.DictReader(file))
    years = LAST - FIRST + 1
    assert len(months) == len(SITES) * years * 12
    assert {m["state"] for m in months} >= {"verified_empty", "incomplete", "observed"}
    assert len((root / "reports/coverage.csv").read_text().splitlines()) == len(SITES) * years + 1
    html = (root / "reports/coverage.html").read_text()
    assert html.count("data-name=") == len(SITES) * years
    assert "seedling70" not in html and "Support the garden" not in html
    before = (root / "current").resolve()
    add(
        populated,
        "cornell",
        99,
        "The garden will need a new tool shed and a deeper irrigation ditch.",
    )
    c = validate(populated)
    assert c["articles"] == 10 and before != (root / "current").resolve()
    assert verify_snapshot(before) == a["snapshot_id"]


def test_backup_removable_volume_and_tampering(populated, tmp_path):
    manifest = validate(populated)
    with pytest.raises(ValueError, match="mounted volume"):
        backup(populated, tmp_path / "not-mounted")
    dest = copy_verified(populated.root / "current", tmp_path)
    assert verify_snapshot(dest) == manifest["snapshot_id"]
    assert copy_verified(populated.root / "current", tmp_path) == dest
    with Store(dest, read_only=True) as s:
        check_frontier(s)
    (dest / "metadata/urls.parquet").write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="checksum"):
        copy_verified(populated.root / "current", tmp_path)


def test_corrupt_record_prevents_publishing(populated):
    with populated.change() as db:
        db.execute("UPDATE articles SET hash='bad' WHERE school='ucsd'")
    with pytest.raises(ValueError, match="Inconsistent article"):
        validate(populated)
    assert not (populated.root / "current").exists()


def test_updated_canonical_repoints_other_aliases(populated):
    original = populated.db.execute(
        "SELECT id,url FROM articles WHERE school='cornell'"
    ).fetchone()
    record = populated.article(original["id"])
    from src.ingest.opinions.storage.progress_store import digest

    canonical = SITES["cornell"].url("/article/2018/04/revised")
    record["canonical_url"] = canonical
    record["article_id"] = digest("cornell\0" + canonical)
    with populated.change():
        populated.save_article(record, original["url"])
    check_frontier(populated)
    assert populated.article(original["id"]) is None
    assert (
        populated.db.execute(
            "SELECT count(*) FROM urls WHERE article_id=?", (record["article_id"],)
        ).fetchone()[0]
        == 2
    )


def test_reports_keep_page_evidence_private(populated):
    with populated.change():
        for ch in ("a", "b"):
            url = f"https://example.test/search?item={ch}"
            populated.note(
                "cornell",
                "archive gap",
                url,
                f"Only a greeting survived. Body SHA-256 {ch * 64}. Search {url}",
            )
        populated.note(
            "cornell",
            "archive",
            "",
            "Contact editor@example.test or visit HTTPS://example.test/page.",
        )
        populated.enqueue(
            SITES["cornell"], "https://www.cornellsun.com/article/test-failure"
        )
        populated.db.execute(
            "UPDATE urls SET status='failed',reason=? WHERE status='queued'",
            ("Failure at https://example.test/article " + "c" * 64,),
        )
    validate(populated)
    for name in ("limitations.csv", "coverage.html"):
        contents = (populated.root / "reports" / name).read_text()
        assert contents.count("Only a greeting survived.") == 1
        assert "example.test" not in contents
        assert all(ch * 64 not in contents for ch in "abc")
    assert (
        "Failure at [link] [digest]"
        in (populated.root / "reports/limitations.csv").read_text()
    )
    assert (
        populated.db.execute(
            "SELECT count(*) FROM notes WHERE detail like '%SHA-256%'"
        ).fetchone()[0]
        == 2
    )


def test_aggregate_audit_reconciles_private_rows(populated):
    snapshot = validate(populated)
    root = populated.root
    with (root / "reports/audit.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len(SITES) * (LAST - FIRST + 1)
    assert all(int(r["sampled"]) == min(3, int(r["articles"])) for r in rows)
    assert (
        sum(int(r["review"]) + int(r["passed"]) for r in rows)
        == snapshot["tables"]["audit"]
    )
    assert (
        sum(int(r["additional_review"]) for r in rows)
        == snapshot["audit"]["additional_review"]
    )


def test_stored_date_must_be_reproducible_from_the_evidence(populated):
    from src.ingest.opinions.quality.integrity_checks import integrity

    key = populated.db.execute(
        "SELECT id FROM articles WHERE school='ucsd' LIMIT 1"
    ).fetchone()[0]
    record = populated.article(key)
    record["published"] = "2018-04-30"
    with pytest.raises(ValueError, match="Date evidence"):
        integrity(record)


def test_mispartitioned_records_and_invalid_aliases_fail_validation(populated):
    with populated.change() as db:
        db.execute("UPDATE articles SET year=2017 WHERE school='cornell'")
    with pytest.raises(ValueError, match="Inconsistent article"):
        duplicate_index(populated)
    with populated.change() as db:
        db.execute("UPDATE articles SET year=2018 WHERE school='cornell'")
        db.execute("UPDATE urls SET canonical='wrong' WHERE status='duplicate'")
    with pytest.raises(ValueError, match="Reconciliation failed"):
        check_frontier(populated)


def test_all_heatmap_measurements_match_the_annual_table(populated):
    from bs4 import BeautifulSoup

    validate(populated)
    folder = populated.root / "reports"
    html = BeautifulSoup((folder / "coverage.html").read_bytes(), "html.parser")
    with (folder / "coverage.csv").open() as f:
        rows = list(csv.DictReader(f))
    buttons = html.select("table.map button")
    columns = [
        "articles",
        "new_urls",
        "legacy_rows",
        "missing_legacy_rows",
        "historical_only",
        "unresolved_dated_urls",
    ]
    assert len(html.select("#measures button")) == len(columns)
    assert len(buttons) == len(rows) == len(SITES) * (LAST - FIRST + 1)
    for btn, row in zip(buttons, rows, strict=True):
        assert (
            btn["data-name"] == f"{SITES[row['institution']].college} · {row['year']}"
        )
        assert btn["data-values"].split(",") == [row[key] for key in columns]
    assert not html.select("script[src],img[src],iframe[src]")


def test_migrated_alias_is_neither_missing_nor_new(populated):
    with populated.change() as db:
        url, alias = db.execute(
            "SELECT url,alias FROM urls WHERE school='cornell' AND status='duplicate'"
        ).fetchone()
        db.execute(
            "INSERT INTO legacy VALUES(?,?,?,?,?,?,?,?,?)",
            ("old.parquet", 1, "cornell", url, alias, 2018, 4, 1, 1400),
        )
    validate(populated)
    for name in ("coverage", "monthly"):
        with (populated.root / f"reports/{name}.csv").open() as f:
            rows = [r for r in csv.DictReader(f) if r["institution"] == "cornell"]
        assert sum(int(r["articles"]) for r in rows) == 1
        assert sum(int(r["legacy_rows"]) for r in rows) == 1
        assert all(r["new_urls"] == r["missing_legacy_rows"] == "0" for r in rows)


def test_baseline_discrepancies_reach_private_audit_and_quality_report(populated):
    with populated.change() as db:
        url = db.execute(
            "select url from articles where school='ucsd' order by url limit 1"
        ).fetchone()[0]
        db.execute(
            "INSERT INTO legacy VALUES(?,?,?,?,?,?,?,?,?)",
            ("old.parquet", 1, "ucsd", url, SITES["ucsd"].alias(url), 2018, 4, 1, 8000),
        )
    validate(populated)
    r = populated.root
    private = pq.read_table(r / "articles/ucsd/2018.parquet").to_pylist()
    matched = next(a for a in private if a["original_url"] == url)
    assert "shorter_than_legacy" in matched["review_flags"]
    assert matched["extraction_status"] == "review"
    audit = pq.read_table(r / "metadata/audit.parquet").to_pylist()
    result = next(a for a in audit if a["article_id"] == matched["article_id"])
    assert result["outcome"] == "review"
    assert result["legacy_characters"] == 8000
    assert result["body_characters"] == len(matched["body"])
    with (r / "reports/quality.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert sum(int(x["shorter_than_legacy"]) for x in rows) == 1


def test_length_comparison_accounts_for_subtitle_and_notices():
    from src.ingest.opinions.quality.integrity_checks import compare_length

    a = {
        "body": "a" * 1400,
        "subtitle": "deck",
        "publisher_notes": ["n" * 800],
        "review_flags": [],
    }
    compare_length(a, 2300)
    assert not a["review_flags"]
    a["body"] = "b" * 5000
    compare_length(a, 2300)
    assert a["review_flags"] == ["longer_than_legacy"]


def test_private_manifest_carries_use_notices_without_copying_directives(populated):
    from src.ingest.opinions.storage.progress_store import digest, stamp

    raw = "User-agent: *\nAllow: /\n# Policy: no AI model training on our content, and other restrictions"
    host = SITES["cornell"].domain
    with populated.change() as db:
        db.execute("INSERT INTO robots VALUES(?,?,200,?,'')", (host, 1234567890, raw))
    notice = validate(populated)["publisher_notices"]
    assert notice["cornell"]["no_ai_model_training"] == [
        {
            "source": f"https://{host}/robots.txt",
            "checked": stamp(1234567890),
            "robots_sha256": digest(raw),
        }
    ]
    assert "no_ai_model_training" not in notice["ucsd"]
    assert notice["upenn"]["personal_use_only"] is True
    assert notice["princeton"]["collection_mode"] == "inventory"
    assert notice["stanford"]["collection_mode"] == "metadata"
    assert notice["stanford"]["terms"] == SITES["stanford"].terms
