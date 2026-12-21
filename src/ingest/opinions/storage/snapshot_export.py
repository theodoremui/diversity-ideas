"""Publish an immutable, versioned, reproducible Parquet snapshot from live SQLite."""

import fcntl
import json
import shutil
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from .. import FIRST, LAST, PACKAGE, PROJECT, VERSION
from ..baseline.baseline_dates import ARTICLE_MATCHES
from ..quality.integrity_checks import (
    AUDIT_SEED,
    NEAR_THRESHOLD,
    audit_article,
    audit_key,
    baseline_lengths,
    check_frontier,
    compare_length,
    duplicate_index,
    integrity,
)
from ..quality.coverage_reports import write_reports
from ..config.newspaper_sites import CONFIG, CONFIG_HASH, SITES, active_desk
from .progress_store import Store, checksum, digest, space, stamp, unpack

S = pa.string()
I = pa.int64()
L = pa.list_(pa.string())
B = pa.bool_()
ARTICLE = pa.schema(
    [
        ("article_id", S),
        ("institution", S),
        ("college", S),
        ("newspaper", S),
        ("original_url", S),
        ("canonical_url", S),
        ("final_url", S),
        ("title", S),
        ("publisher_title", S),
        ("subtitle", S),
        ("body", S),
        ("paragraphs", L),
        ("publisher_notes", L),
        ("word_count", I),
        ("byline", S),
        ("authors", L),
        ("author_type", S),
        ("section", S),
        ("subsection", S),
        ("section_labels", L),
        ("genre", S),
        ("published", S),
        ("year", pa.int16()),
        ("month", pa.int8()),
        ("day", pa.int8()),
        ("date_precision", S),
        ("date_source", S),
        ("modified", S),
        ("date_evidence", S),
        ("retrieved_at", S),
        ("source_archive", S),
        ("extraction_method", S),
        ("content_hash", S),
        ("source_hash", S),
        ("source_matches", B),
        ("extraction_status", S),
        ("review_flags", L),
        ("duplicate_group", S),
        ("ocr_status", S),
        ("rights_notice", S),
    ]
)
DUPLICATE = pa.schema(
    [
        ("article_id", S),
        ("other_id", S),
        ("relationship", S),
        ("similarity", pa.float64()),
        ("duplicate_group", S),
        ("alias_url", S),
    ]
)
AUDIT = pa.schema(
    [
        ("institution", S),
        ("year", I),
        ("article_id", S),
        ("source", S),
        ("sampled", B),
        ("review_flags", L),
        ("source_hash", S),
        ("paragraphs", I),
        ("body_characters", I),
        ("legacy_characters", I),
        ("source_matches", B),
        ("date_source", S),
        ("outcome", S),
    ]
)
URL_QUERY = """SELECT school AS institution,url,original,alias,kind,section,series,page,status,reason,
    attempts,next_at,code AS http_status,final_url,canonical AS canonical_url,redirects,article_id,
    fingerprint,lastmod AS source_lastmod,etag,modified AS last_modified,discovered,retrieved FROM urls"""
TABLES = {
    "urls": URL_QUERY + " ORDER BY school,url",
    "failures": URL_QUERY
    + " WHERE status='failed' OR (status='accepted' AND reason!='') ORDER BY school,url",
    "pending": URL_QUERY + " WHERE status IN ('queued','working') ORDER BY school,url",
    # Every article URL that is not yet captured, with its listing headline
    # where the desk records one, its listing date and the reason.
    "unfetched": """SELECT u.school AS institution,u.url,u.status,u.reason,
       u.code AS http_status,u.section,u.attempts,u.discovered,u.retrieved,
       (SELECT min(published) FROM listing_dates d WHERE d.school=u.school AND d.url=u.url)
         AS listing_date,
       (SELECT detail FROM notes n WHERE n.school=u.school AND n.url=u.url
         AND n.category='listing title') AS listing_title
       FROM urls u WHERE u.kind='article' AND u.status IN ('failed','queued','working')
       ORDER BY u.school,u.url""",
    "discoveries": "SELECT * FROM discoveries ORDER BY school,parent,url,section,original",
    "listing_dates": "SELECT * FROM listing_dates ORDER BY school,url,parent",
    "events": "SELECT * FROM events ORDER BY timestamp,school,url,rowid",
    "pilot": "SELECT * FROM pilots ORDER BY school,period",
    "notes": "SELECT * FROM notes ORDER BY school,category,url",
    "months": "SELECT school,month AS period,source,checked FROM months ORDER BY school,month",
    "legacy": f"""WITH links AS ({ARTICLE_MATCHES})
       SELECT l.*,d.permalink_date,d.header_date,d.header_section,
       d.supported_date,d.date_precision,d.date_source,d.date_comparison,
       links.article_id
       FROM legacy l LEFT JOIN legacy_dates d USING(file,ordinal)
       LEFT JOIN links USING(school,alias) ORDER BY l.file,l.ordinal""",
}
TYPES = {
    **dict.fromkeys(
        (
            "page",
            "attempts",
            "http_status",
            "code",
            "ordinal",
            "year",
            "month",
            "day",
            "chars",
        ),
        I,
    ),
    "next_at": pa.float64(),
    "retry_at": pa.float64(),
}


def write_table(path, schema, batches):
    path.parent.mkdir(parents=True, exist_ok=True)
    schema = schema.with_metadata(
        {"archive_version": VERSION, "configuration_sha256": CONFIG_HASH}
    )
    n = 0
    with pq.ParquetWriter(
        path, schema, compression="zstd", compression_level=6
    ) as writer:
        for rows in batches:
            if rows:
                writer.write_table(pa.Table.from_pylist(rows, schema=schema))
                n += len(rows)
        if not n:
            writer.write_table(pa.Table.from_pylist([], schema=schema))
    # Read compressed pages back, rather than trusting a completed write.
    parquet = pq.ParquetFile(path)
    if parquet.metadata.num_rows != n or not parquet.schema_arrow.equals(schema):
        raise ValueError(f"Parquet validation failed for {path}")
    for batch in parquet.iter_batches(1024):
        batch.validate(full=True)
    return n


def query_batches(cursor):
    while records := cursor.fetchmany(2048):
        yield [dict(r) for r in records]


def write_historical(store, root):
    """The fallback is a distinct dataset. Recovered publisher copies supersede it."""
    total = 0
    (root / "historical").mkdir(exist_ok=True)
    for school, year in store.db.execute(
        "SELECT DISTINCT school,year FROM legacy_only ORDER BY school,year"
    ):
        space(root, 64 * 1024**2)
        partition = []
        for row in store.db.execute(
            "SELECT data FROM legacy_only WHERE school=? AND year=? ORDER BY url",
            (school, year),
        ):
            a = unpack(row[0])
            a.setdefault("publisher_notes", [])
            integrity(a)
            if a["extraction_status"] != "historical_only" or a["retrieved_at"]:
                raise ValueError("Historical and current results must remain separate")
            a["year"], a["month"], a["day"] = map(int, a["published"].split("-"))
            partition.append(a)
        total += write_table(
            root / "historical" / school / f"{year}.parquet", ARTICLE, [partition]
        )
    return total


def write_articles(store, root, groups):
    audited = []
    lengths = baseline_lengths(store)
    total = 0
    for school, year in store.db.execute(
        "SELECT DISTINCT school,year FROM articles ORDER BY school,year"
    ):
        space(root, 64 * 1024**2)
        partition = []
        for row in store.db.execute(
            "SELECT data FROM articles WHERE school=? AND year=? ORDER BY published,id",
            (school, year),
        ):
            a = unpack(row[0])
            a.setdefault("publisher_notes", [])
            numbers = [int(x) for x in a["published"].split("-")]
            a["year"], a["month"], a["day"] = (numbers + [None, None])[:3]
            a["duplicate_group"] = groups.get(a["article_id"])
            partition.append(a)
        sampled = {
            a["article_id"]
            for a in sorted(partition, key=lambda r: audit_key(r["article_id"]))[:3]
        }
        for a in partition:
            before = lengths.get(a["article_id"])
            compare_length(a, before)
            record = audit_article(a, a["article_id"] in sampled, before)
            if record:
                audited.append(record)
        total += write_table(
            root / "articles" / school / f"{year}.parquet", ARTICLE, [partition]
        )
    write_table(root / "metadata/audit.parquet", AUDIT, [audited])
    return total, audited


def hashes(folder):
    return {
        p.relative_to(folder).as_posix(): checksum(p)
        for p in sorted(folder.rglob("*"))
        if p.is_file() and p.relative_to(folder).as_posix() != "metadata/manifest.json"
    }


def canonical_json(payload):
    return json.dumps(payload, sort_keys=True, ensure_ascii=False, indent=2) + "\n"


def verify_snapshot(folder: Path):
    manifest = folder / "metadata/manifest.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("checksums"), dict):
        raise TypeError("Invalid snapshot manifest")
    snapshot_id = data.pop("snapshot_id", None)
    if (
        digest(canonical_json(data)) != snapshot_id
        or "progress.sqlite" not in data["checksums"]
    ):
        raise ValueError("Snapshot manifest digest mismatch")
    expected = data["checksums"]
    for name, sha in expected.items():
        path = folder / name
        if (
            path.is_symlink()
            or Path(name).is_absolute()
            or not path.resolve().is_relative_to(folder.resolve())
            or not path.is_file()
            or checksum(path) != sha
        ):
            raise ValueError(f"Snapshot checksum mismatch for {name}")
    return snapshot_id


def publish(root, stage, manifest):
    """Only the 'current' link changes when a complete snapshot is published."""
    location = root / "snapshots" / manifest["snapshot_id"]
    location.parent.mkdir(exist_ok=True)
    if location.exists():
        if verify_snapshot(location) != manifest["snapshot_id"]:
            raise ValueError("Snapshot directory does not match its manifest")
    else:
        stage.rename(location)
    for name in ("articles", "metadata", "historical"):
        dest = root / name
        if dest.is_dir() and not dest.is_symlink() and not any(dest.iterdir()):
            dest.rmdir()
        target = Path("current") / name
        if dest.is_symlink() and dest.readlink() == target:
            continue
        if dest.exists() or dest.is_symlink():
            raise ValueError(f"Refusing to replace unmanaged {dest}")
        dest.symlink_to(target, target_is_directory=True)
    reports = root / "reports"
    reports.mkdir(exist_ok=True)
    for report in (location / "reports").iterdir():
        dest = reports / report.name
        target = Path("../current/reports") / report.name
        if dest.is_symlink() and dest.readlink() == target:
            continue
        if dest.name in {
            "inventory.csv",
            "inventory_monthly.csv",
            "inventory_dates.csv",
        }:
            # Inventory also runs before a first snapshot is available.
            if not dest.exists():
                shutil.copyfile(report, dest)
            continue
        if dest.exists() or dest.is_symlink():
            raise ValueError(f"Refusing to replace unmanaged report {dest}")
        dest.symlink_to(target)
    incoming = root / ".current-next"
    if incoming.is_symlink():
        incoming.unlink()
    incoming.symlink_to(location.relative_to(root), target_is_directory=True)
    incoming.replace(root / "current")
    return location


def publisher_notices(store):
    """Expose known use limits on the backup alongside the private data."""
    notices = {}
    for key, site in SITES.items():
        entry = {"collection_mode": site.access}
        if site.terms:
            entry["terms"] = site.terms
        if site.reason:
            entry["collection_limit"] = site.reason
        if site.personal:
            entry["personal_use_only"] = True
        directives = []
        for row in store.db.execute(
            """SELECT host,checked,text FROM robots WHERE host IN (?,?)
               AND status=200 AND instr(lower(text),'no ai model training on our content')>0
               ORDER BY host""",
            (
                site.domain,
                site.domain.removeprefix("www.")
                if site.domain.startswith("www.")
                else "www." + site.domain,
            ),
        ):
            directives.append(
                {
                    "source": f"https://{row['host']}/robots.txt",
                    "checked": stamp(row["checked"]),
                    "robots_sha256": digest(row["text"]),
                }
            )
        if directives:
            entry["no_ai_model_training"] = directives
        notices[key] = entry
    return notices


def materialize(store, stage):
    check_frontier(store)
    groups, pairs = duplicate_index(store)
    (stage / "articles").mkdir(exist_ok=True)
    total, audited = write_articles(store, stage, groups)
    sampled = sum(r["sampled"] for r in audited)
    reviewed = len(audited)
    fallback = write_historical(store, stage)
    metadata = stage / "metadata"
    write_table(metadata / "duplicates.parquet", DUPLICATE, [pairs])
    table_sizes = {}
    for table, query in TABLES.items():
        cursor = store.db.execute(query)
        schema = pa.schema([(c[0], TYPES.get(c[0], S)) for c in cursor.description])
        table_sizes[table] = write_table(
            metadata / f"{table}.parquet", schema, query_batches(cursor)
        )
    cutoff = write_reports(store, stage / "reports", groups, audited)
    shutil.copyfile(CONFIG, metadata / CONFIG.name)
    counts = dict(
        store.db.execute(
            "SELECT status,count(*) FROM urls GROUP BY status ORDER BY status"
        )
    )
    if sum(counts.values()) != table_sizes["urls"]:
        raise ValueError("URL counts do not reconcile")
    dates = store.db.execute(
        "SELECT min(retrieved),max(retrieved) FROM urls WHERE code IS NOT NULL"
    ).fetchone()
    return {
        "schema_version": VERSION,
        "configuration_sha256": CONFIG_HASH,
        "pipeline_sha256": {
            p.relative_to(PACKAGE).as_posix(): checksum(p)
            for p in sorted(PACKAGE.rglob("*.py"))
            if "__pycache__" not in p.parts
        },
        "uv_lock_sha256": checksum(PROJECT / "uv.lock")
        if (PROJECT / "uv.lock").is_file()
        else None,
        "archive_period": [FIRST, LAST],
        "collection_cutoff": cutoff,
        "created_at": store.get("created"),
        "last_change": store.get("updated"),
        "retrieval_start": dates[0],
        "retrieval_end": dates[1],
        "pyarrow": pa.__version__,
        "coverage": "in progress"
        if table_sizes["pending"]
        else "with gaps"
        if table_sizes["failures"]
        else "review coverage report",
        "incremental_completed": store.get("incremental_completed"),
        "january_2027_refresh_required": store.get("incremental_completed", "")
        < "2027-01-01",
        "articles": total,
        "historical_only": fallback,
        "institutions": list(SITES),
        "publisher_notices": publisher_notices(store),
        "url_counts": counts,
        "tables": {**table_sizes, "duplicates": len(pairs), "audit": reviewed},
        "audit": {
            "seed": AUDIT_SEED,
            "sampled": sampled,
            "additional_review": reviewed - sampled,
            "method": "Lowest three SHA-256 ranks per institution-year plus flagged records. Automated source and integrity checks.",
            "length_comparison": "Flag a loss over 25% and at least 750 characters including the deck and publisher notes, or body growth over 50% and at least 1,000 characters, against the longest matched legacy version.",
        },
        "duplicate_method": f"Canonical aliases, body SHA-256, 24 minimum shingle hashes and 5-word Jaccard >= {NEAR_THRESHOLD}",
        "baseline": [
            dict(r) for r in store.db.execute("SELECT * FROM sources ORDER BY file")
        ],
        "private": True,
        **({"desk": active_desk()} if active_desk() != "opinion" else {}),
    }


def validate(store):
    """Online SQLite backup provides a coherent cut while a long run continues."""
    root = store.root
    space(root, store.path.stat().st_size * 3 + 100 * 1024**2)
    with (
        (root / ".validate.lock").open("a") as lock,
        tempfile.TemporaryDirectory(dir=root, prefix=".export-") as tmp,
    ):
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("An export is already running") from None
        stage = Path(tmp) / "snapshot"
        stage.mkdir()
        path = stage / "progress.sqlite"
        with closing(sqlite3.connect(path)) as db:
            store.db.backup(db)
            if db.execute("PRAGMA journal_mode=DELETE").fetchone()[0] != "delete":
                raise ValueError("Could not freeze progress database")
        # Only the temporary backup can have this stale, empty WAL index.
        Path(str(path) + "-shm").unlink(missing_ok=True)
        with Store(stage, read_only=True) as frozen:
            manifest = materialize(frozen, stage)
        manifest["checksums"] = hashes(stage)
        manifest["snapshot_id"] = digest(canonical_json(manifest))
        (stage / "metadata/manifest.json").write_text(
            canonical_json(manifest), encoding="utf-8"
        )
        verify_snapshot(stage)
        location = publish(root, stage, manifest)
    print(
        f"{manifest['articles']:,} articles, {manifest['tables']['pending']:,} pending URLs, "
        f"{manifest['tables']['failures']:,} documented failures."
    )
    print(f"Validated snapshot ready for backup at {location}")
    return manifest
