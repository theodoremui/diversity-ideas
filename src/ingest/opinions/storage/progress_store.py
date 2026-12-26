"""Local, transactional frontier. A single writer owns the network budget."""

import fcntl
import hashlib
import json
import shutil
import sqlite3
import time
import zlib
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from .. import FIRST, LAST
from ..papers import sun_archive as sun
from ..config.newspaper_sites import Site, today, year_month_day

GIB = 1024**3
FLOOR = 10 * GIB
TEMP_CAP = 5 * GIB
MAX_PAGE = 12 * 1024**2
LINK_NOFOLLOW = "publisher marked this link nofollow"

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sources (
 file TEXT PRIMARY KEY, school TEXT, sha256 TEXT, bytes INTEGER, source TEXT,
 rows INTEGER, in_range INTEGER, first_days INTEGER, median_chars REAL, error TEXT);
CREATE TABLE IF NOT EXISTS legacy (
 file TEXT, ordinal INTEGER, school TEXT, url TEXT, alias TEXT, year INTEGER, month INTEGER,
 day INTEGER, chars INTEGER, PRIMARY KEY(file,ordinal));
CREATE INDEX IF NOT EXISTS legacy_alias ON legacy(school,alias);
CREATE TABLE IF NOT EXISTS legacy_dates (
 file TEXT, ordinal INTEGER, permalink_date TEXT, header_date TEXT, header_section TEXT,
 supported_date TEXT, date_precision TEXT, date_source TEXT, date_comparison TEXT,
 PRIMARY KEY(file,ordinal));
CREATE TABLE IF NOT EXISTS urls (
 id INTEGER PRIMARY KEY, school TEXT NOT NULL, url TEXT NOT NULL, original TEXT NOT NULL,
 alias TEXT NOT NULL, kind TEXT NOT NULL, section TEXT, series TEXT, page INTEGER DEFAULT 1,
 status TEXT NOT NULL, reason TEXT DEFAULT '', priority INTEGER DEFAULT 0,
 attempts INTEGER DEFAULT 0, next_at REAL DEFAULT 0, code INTEGER, final_url TEXT,
 canonical TEXT, redirects TEXT DEFAULT '[]', article_id TEXT, fingerprint TEXT,
 lastmod TEXT, etag TEXT, modified TEXT, discovered TEXT NOT NULL, retrieved TEXT,
 UNIQUE(school,url));
CREATE INDEX IF NOT EXISTS queue ON urls(school,status,priority,id);
CREATE INDEX IF NOT EXISTS fingerprint ON urls(school,series,fingerprint);
CREATE INDEX IF NOT EXISTS aliases ON urls(school,alias);
CREATE INDEX IF NOT EXISTS url_articles ON urls(article_id);
CREATE TABLE IF NOT EXISTS discoveries (
 school TEXT, parent TEXT, url TEXT, original TEXT, section TEXT, lastmod TEXT,
 PRIMARY KEY(school,parent,url,section,original));
CREATE INDEX IF NOT EXISTS discovered_url ON discoveries(school,url);
CREATE TABLE IF NOT EXISTS listing_dates (
 school TEXT, url TEXT, parent TEXT, published TEXT NOT NULL, PRIMARY KEY(school,url,parent));
CREATE TABLE IF NOT EXISTS articles (
 id TEXT PRIMARY KEY, school TEXT NOT NULL, url TEXT NOT NULL, canonical TEXT,
 year INTEGER, month INTEGER, published TEXT, genre TEXT, words INTEGER, hash TEXT, data BLOB NOT NULL,
 UNIQUE(school,canonical));
CREATE INDEX IF NOT EXISTS year_school ON articles(school,year);
CREATE TABLE IF NOT EXISTS incomplete_articles (
 school TEXT, url TEXT, data BLOB NOT NULL, PRIMARY KEY(school,url));
CREATE TABLE IF NOT EXISTS historical (
 file TEXT,ordinal INTEGER,sha256 TEXT,school TEXT,url TEXT,alias TEXT,year INTEGER,month INTEGER,
 data BLOB NOT NULL, PRIMARY KEY(file,ordinal), UNIQUE(school,url));
CREATE TABLE IF NOT EXISTS budgets (domain TEXT PRIMARY KEY, next_at REAL, delay REAL);
CREATE TABLE IF NOT EXISTS robots (
 host TEXT PRIMARY KEY, checked REAL, status INTEGER, text TEXT, error TEXT);
CREATE TABLE IF NOT EXISTS pilots (
 school TEXT, period TEXT, url TEXT, result TEXT, detail TEXT, checked TEXT, version TEXT,
 PRIMARY KEY(school,period));
CREATE TABLE IF NOT EXISTS notes (
 school TEXT, category TEXT, url TEXT, detail TEXT, checked TEXT,
 PRIMARY KEY (school,category,url));
CREATE TABLE IF NOT EXISTS months (
 school TEXT, month TEXT, source TEXT NOT NULL, checked TEXT, PRIMARY KEY(school,month));
CREATE TABLE IF NOT EXISTS events (
 school TEXT, url TEXT, timestamp TEXT, code INTEGER, error TEXT, retry_at REAL);
"""

# A historical extract can include the introduction to a video or illustration.
# A current decision to exclude that URL also excludes its historical copy.
HISTORICAL_VIEW = """
BEGIN;
DROP VIEW IF EXISTS legacy_only;
CREATE VIEW legacy_only AS
 SELECT h.* FROM historical h JOIN sources s ON s.file=h.file AND s.sha256=h.sha256
 WHERE s.error='' AND NOT EXISTS (
   SELECT 1 FROM urls u WHERE u.school=h.school AND u.alias=h.alias
     AND (u.article_id IS NOT NULL OR u.status='excluded'));
PRAGMA user_version=1;
COMMIT;
"""


class StoragePause(RuntimeError):
    """Stop before a write threatens the free-space reserve or staging cap."""


def stamp(epoch=None):
    return datetime.fromtimestamp(
        time.time() if epoch is None else epoch, UTC
    ).isoformat(timespec="seconds")


def modified_since(value, *known):
    """Compare real instants across offsets and ignore malformed change hints."""

    def utc(raw):
        try:
            when = datetime.fromisoformat(raw)
            return when.astimezone(UTC) if when.tzinfo else when.replace(tzinfo=UTC)
        except (TypeError, ValueError, OverflowError):
            return datetime.min.replace(tzinfo=UTC)

    return utc(value) > max(map(utc, known))


def digest(value: str | bytes) -> str:
    return hashlib.sha256(
        value.encode() if isinstance(value, str) else value
    ).hexdigest()


def checksum(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def size(path: Path) -> int:
    return sum(
        p.stat().st_size for p in path.rglob("*") if p.is_file() and not p.is_symlink()
    )


def space(root: Path, needed: int = 0, *, temporary: int = 0):
    free = shutil.disk_usage(root).free
    if free - needed - temporary < FLOOR:
        raise StoragePause(
            f"Paused safely. {free / GIB:.2f} GiB free on {root}. Free space or attach the backup drive to preserve 10 GiB."
        )
    if temporary and size(root / "staging") + temporary > TEMP_CAP:
        raise StoragePause(
            "Paused safely. Temporary material would exceed 5 GiB. Check the archive staging directory."
        )


def pack(record):
    return zlib.compress(
        json.dumps(record, ensure_ascii=False, sort_keys=True).encode()
    )


def unpack(data):
    return json.loads(zlib.decompress(data))


class Store:
    def __init__(self, root: Path, *, read_only=False, schools=None):
        self.root = root.resolve()
        self.path = self.root / "progress.sqlite"
        self.read_only = read_only
        # A writer for named papers shares the folder with writers for other
        # papers. A writer without names (validate aside) owns the folder.
        self.schools = sorted(set(schools)) if schools else None
        self.locks = []

    def _lock(self, name, mode, message):
        handle = (self.root / name).open("a")
        try:
            fcntl.flock(handle, mode | fcntl.LOCK_NB)
        except BlockingIOError:
            handle.close()
            for held in self.locks:
                held.close()
            self.locks = []
            raise RuntimeError(message) from None
        self.locks.append(handle)

    def __enter__(self):
        if self.read_only:
            self.db = sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True)
        else:
            self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
            space(self.root, 8 * 1024**2)
            if self.schools is None:
                self._lock(
                    ".writer.lock",
                    fcntl.LOCK_EX,
                    "Another archive writer is running. Use status to inspect it.",
                )
            else:
                lock_dir = self.root / ".locks"
                lock_dir.mkdir(exist_ok=True)
                self._lock(
                    ".writer.lock",
                    fcntl.LOCK_SH,
                    "A whole-archive command is running. Use status to inspect it.",
                )
                for key in self.schools:
                    legacy_lock = self.root / f".writer-{key}.lock"
                    # Existing archive roots may still use the original lock.
                    lock_path = (
                        legacy_lock if legacy_lock.exists()
                        else lock_dir / f"writer-{key}.lock"
                    )
                    self._lock(
                        lock_path,
                        fcntl.LOCK_EX,
                        f"Another writer is already running for {key}.",
                    )
            # Writers for different papers take turns on short transactions.
            self.db = sqlite3.connect(self.path, timeout=120)
            self.db.execute("PRAGMA journal_mode=WAL")
            self.db.execute("PRAGMA synchronous=FULL")
            self.db.executescript(SCHEMA)
            if self.db.execute("PRAGMA user_version").fetchone()[0] < 1:
                self.db.executescript(HISTORICAL_VIEW)
            with self.db:
                # Only this writer's papers can hold work left by a crash.
                # Another paper's in-progress rows belong to a live writer.
                reset = (
                    "UPDATE urls SET status='queued',attempts=max(0,attempts-1),"
                    "reason='interrupted' WHERE status='working'"
                )
                if self.schools is None:
                    self.db.execute(reset)
                else:
                    marks = ",".join("?" * len(self.schools))
                    self.db.execute(
                        f"{reset} AND school IN ({marks})", self.schools
                    )
                self.db.execute(
                    "INSERT OR IGNORE INTO meta VALUES('created',?)", (stamp(),)
                )
        self.db.row_factory = sqlite3.Row
        return self

    def __exit__(self, *unused):
        self.db.close()
        for held in self.locks:
            held.close()
        self.locks = []

    def get(self, key, default=None):
        row = self.db.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
        return row[0] if row else default

    def set(self, key, value):
        self.db.execute("INSERT OR REPLACE INTO meta VALUES(?,?)", (key, str(value)))

    @contextmanager
    def change(self):
        # Keep the frontier and all results from a page in one transaction.
        with self.db:
            self.db.execute("DELETE FROM meta WHERE key='validated'")
            self.set("updated", stamp())
            yield self.db

    def note(self, school, category, url, detail):
        self.db.execute(
            "INSERT OR REPLACE INTO notes VALUES(?,?,?,?,?)",
            (school, category, url, detail, stamp()),
        )

    def lookup(self, school, url):
        return self.db.execute(
            "SELECT * FROM urls WHERE school=? AND url=?", (school, url)
        ).fetchone()

    def enqueue(
        self,
        site: Site,
        href: str,
        *,
        parent="",
        kind="article",
        section="",
        series="",
        page=1,
        priority=0,
        lastmod="",
        exclusion="",
        refresh=False,
    ):
        url = site.url(href, parent if parent.startswith("https://") else "")
        if not url:
            return
        if site.key == "ucdavis" and section == "Senior Issue" and not exclusion:
            # The issue index uses zero-padded WordPress paths, including a
            # preview query. Prefer the independently listed public permalink.
            public = site.url(site.alias(url))
            listed = self.lookup(site.key, public)
            if (
                listed
                and listed["kind"] == "article"
                and listed["section"].startswith("Senior Columns ")
            ):
                url = public
        status, reason = "queued", ""
        if exclusion:
            status, reason = "excluded", exclusion
        elif site.access == "inventory" or (
            site.access == "metadata" and kind == "article"
        ):
            status, reason = "failed", site.reason
        elif kind == "article" and (d := year_month_day(url)):
            if not FIRST <= int(d[:4]) <= LAST:
                status, reason = "excluded", "outside archive period"
            elif d > today().isoformat():
                status, reason = "excluded", "future publication"
        section = section or site.section
        self.db.execute(
            """INSERT OR IGNORE INTO discoveries
                    VALUES(?,?,?,?,?,?)""",
            (site.key, parent, url, href, section, lastmod),
        )
        if lastmod:
            self.db.execute(
                "UPDATE discoveries SET lastmod=? WHERE school=? AND url=? AND parent=? AND section=?",
                (lastmod, site.key, url, parent, section),
            )
        prior = self.lookup(site.key, url)
        if prior:
            # A date from a sitemap is a change signal, never a publication date.
            changed = (
                prior["status"] == "accepted"
                and status == "queued"
                and lastmod
                and modified_since(lastmod, prior["lastmod"], prior["retrieved"])
            )
            if (
                prior["status"] == "excluded"
                and prior["reason"]
                in {
                    "future publication",
                    "outside requested range",
                    LINK_NOFOLLOW,
                    sun.NO_EVIDENCE,
                }
                and status != "excluded"
            ):
                changed = True
                if prior["reason"] in {LINK_NOFOLLOW, sun.NO_EVIDENCE}:
                    self.db.execute(
                        "UPDATE urls SET priority=?,section=? WHERE id=?",
                        (priority, section, prior["id"]),
                    )
            if (
                kind == "article"
                and priority in (10, 11)
                and prior["priority"] in (14, 18)
            ):
                self.db.execute(
                    "UPDATE urls SET priority=?,section=? WHERE id=?",
                    (priority, section, prior["id"]),
                )
                if (
                    prior["reason"]
                    in {
                        "publisher section outside opinion",
                        "opinion classification unverified",
                        "no opinion evidence in publisher archive search",
                    }
                    and status == "queued"
                ):
                    changed = True
            if (refresh and kind != "article") or changed:
                self.db.execute(
                    """UPDATE urls SET status=?,reason=?,next_at=0,attempts=0,
                 lastmod=coalesce(nullif(?,''),lastmod),fingerprint=NULL WHERE id=?""",
                    (status, reason, lastmod, prior["id"]),
                )
            return
        self.db.execute(
            """INSERT INTO urls
             (school,url,original,alias,kind,section,series,page,status,reason,priority,lastmod,discovered)
             VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                site.key,
                url,
                href,
                site.alias(url),
                kind,
                section,
                series,
                page,
                status,
                reason,
                priority,
                lastmod,
                stamp(),
            ),
        )

    def save_article(self, record: dict, url: str):
        """Canonical aliases share one article. Text matches across papers remain separate."""
        prior = self.lookup(record["institution"], url)
        if (
            prior
            and prior["article_id"]
            and prior["article_id"] != record["article_id"]
        ):
            # A moved canonical in a conditional refresh supersedes the previous
            # identity. Keep its aliases attached and retain the old URL as evidence.
            changed = self.db.execute(
                "DELETE FROM articles WHERE id=? AND url=?",
                (prior["article_id"], url),
            ).rowcount
            if changed:
                self.note(
                    record["institution"], "previous canonical", url, prior["canonical"]
                )
                self.db.execute(
                    "UPDATE urls SET article_id=?,canonical=? WHERE article_id=?",
                    (
                        record["article_id"],
                        record["canonical_url"],
                        prior["article_id"],
                    ),
                )
        old = self.db.execute(
            "SELECT url,hash FROM articles WHERE id=?", (record["article_id"],)
        ).fetchone()
        status = "accepted"
        if old and old["url"] != url:
            status = "duplicate"
            if old["hash"] != record["content_hash"]:
                self.note(
                    record["institution"],
                    "canonical conflict",
                    url,
                    "Canonical matches but body differs",
                )
        else:
            self.db.execute(
                """INSERT OR REPLACE INTO articles
                VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    record["article_id"],
                    record["institution"],
                    url,
                    record["canonical_url"],
                    int(record["published"][:4]),
                    int(record["published"][5:7])
                    if len(record["published"]) >= 7
                    else None,
                    record["published"],
                    record["genre"],
                    record["word_count"],
                    record["content_hash"],
                    pack(record),
                ),
            )
        self.db.execute(
            """UPDATE urls SET status=?,canonical=?,article_id=?,reason='',next_at=0
            WHERE school=? AND url=?""",
            (
                status,
                record["canonical_url"],
                record["article_id"],
                record["institution"],
                url,
            ),
        )
        return status

    def article(self, article_id):
        row = self.db.execute(
            "SELECT data FROM articles WHERE id=?", (article_id,)
        ).fetchone()
        return unpack(row[0]) if row else None
