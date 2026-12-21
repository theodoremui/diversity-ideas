"""Independent calendar evidence for the original inventory.

The recorded fields can contain placeholder days. Keep them intact, including
on a conflict. None of this evidence supplies dates to the live collection.
"""

import re
from datetime import datetime
from pathlib import Path

import pyarrow.parquet as pq

from .. import LEGACY
from ..config.newspaper_sites import SITES, year_month_day
from ..storage.progress_store import checksum

LONG_DAY = r"([A-Z][a-z]+ \d{1,2}, 20\d\d)"
CLOCK = r"(?:1[012]|[1-9]):[0-5]\d(?:am|pm)"
HEADERS = {
    "dartmouth": re.compile(rf"Published {LONG_DAY}"),
    "princeton": re.compile(rf"{LONG_DAY} \| {CLOCK} E[DS]T"),
    "upenn": re.compile(rf"(\d{{1,2}}/\d{{1,2}}/\d\d) {CLOCK}"),
}

# Several historical aliases may reach the same article. An alias that
# reaches different articles cannot establish which one supplied the date.
ARTICLE_MATCHES = """
    SELECT school,alias,count(DISTINCT article_id) AS identities,
           CASE WHEN count(DISTINCT article_id)=1 THEN min(article_id) END AS article_id
    FROM urls WHERE article_id IS NOT NULL GROUP BY school,alias
"""


def source_dates(db):
    """Compare records to a separate publication clock without revising the inventory."""
    return db.execute(f"""
        WITH links AS ({ARTICLE_MATCHES}),
        compared AS (
            SELECT l.school, l.day, m.identities, d.supported_date,
                   CASE WHEN l.month AND l.day
                        THEN printf('%04d-%02d-%02d',l.year,l.month,l.day) END AS recorded,
                   CASE WHEN length(a.published)=10 THEN a.published END AS published
            FROM legacy l
            LEFT JOIN legacy_dates d USING(file,ordinal)
            LEFT JOIN links m USING(school,alias)
            LEFT JOIN articles a ON a.id=m.article_id AND a.school=l.school
        )
        SELECT school AS institution,count(*) AS legacy_rows,
            count(*) FILTER (WHERE identities=1) AS matched_rows,
            count(*) FILTER (WHERE identities>1) AS ambiguous_rows,
            count(*) FILTER (WHERE identities IS NULL) AS unmatched_rows,
            count(published) AS publisher_days,
            count(*) FILTER (WHERE day=1) AS recorded_first,
            count(*) FILTER (WHERE day=1 AND recorded=published) AS confirmed_first,
            count(*) FILTER (WHERE day=1 AND recorded!=published) AS changed_first,
            count(*) FILTER (WHERE day=1 AND (recorded IS NULL OR published IS NULL)) AS unresolved_first,
            count(*) FILTER (WHERE recorded<>published AND day<>1) AS other_date_changes,
            count(*) FILTER (WHERE length(supported_date)=10 AND published IS NOT NULL) AS compared_evidence,
            count(*) FILTER (WHERE length(supported_date)=10 AND supported_date<>published) AS different_evidence,
            count(*) FILTER (WHERE length(supported_date)=10 AND date(supported_date,'-1 day')=published) AS publisher_one_day_earlier
        FROM compared GROUP BY school ORDER BY school
    """)


def header(key, body):
    """Accept one printed timestamp in a recognizable local header only."""
    lines = [" ".join(p.split()) for p in body[:4096].splitlines() if p.strip()][:15]
    if len(lines) < 3:
        return None, None
    if key == "upenn":
        if lines[0] != lines[1]:
            return None, None
        start, section = 2, None
    else:
        sections = (
            {"Opinion", "Opinion | Mirror"}
            if key == "dartmouth"
            else {"OPINION", "NEWS", "CARTOON", "THE PROSPECT"}
        )
        if lines[0] != lines[2] or lines[1] not in sections:
            return None, None
        start, section = 3, lines[1]
    candidates = []
    for i in range(start, len(lines)):
        m = HEADERS[key].fullmatch(lines[i])
        if not m:
            continue
        if key == "upenn" and not any(p.startswith("By ") for p in lines[2:i]):
            continue
        if key == "dartmouth" and "By" not in lines[3:i]:
            continue
        try:
            candidates.append(
                datetime.strptime(m[1], "%m/%d/%y" if key == "upenn" else "%B %d, %Y")
                .date()
                .isoformat()
            )
        except ValueError:
            return None, section
    return candidates[0] if len(candidates) == 1 else None, section


def evidence(row, dateline=None, section=None):
    site = SITES[row["school"]]
    url = site.url(row["url"])
    period = str(row["year"])
    if row["month"]:
        period += f"-{row['month']:02d}"
    path = year_month_day(url) or None
    recorded = row["day"]
    sources = [v for v in (period, path, dateline) if v]
    if not url or not (
        site.is_article(url) or site.is_article(site.url(site.alias(url)))
    ):
        return path, dateline, section, None, "unknown", None, "non_article_url"
    if len({v[:4] for v in sources}) > 1:
        return path, dateline, section, None, "unknown", None, "year_conflict"
    if len({v[:7] for v in sources if len(v) >= 7}) > 1:
        return (
            path,
            dateline,
            section,
            period[:4],
            "year",
            "recorded_year",
            "month_conflict",
        )
    days = {v for v in sources if len(v) == 10}
    if len(days) == 1:
        supported = days.pop()
        source = "printed_header" if dateline else "permalink"
        comparison = (
            "matches"
            if int(supported[-2:]) == recorded
            else "different_day"
            if recorded
            else "missing_day"
        )
        return path, dateline, section, supported, "day", source, comparison
    supported = max(sources, key=len)[:7]
    precision = "month" if len(supported) == 7 else "year"
    source = "permalink" if path else "recorded_" + precision
    return (
        path,
        dateline,
        section,
        supported,
        precision,
        source,
        "day_conflict" if days else "unconfirmed",
    )


def headers(project, source):
    if source["school"] not in HEADERS:
        return {}
    path = Path(project) / LEGACY / source["file"]
    if not path.is_file() or checksum(path) != source["sha256"]:
        raise ValueError("Inventory source changed before calendar check")
    samples = {}
    ordinal = 0
    for batch in pq.ParquetFile(path).iter_batches(512, columns=["body"]):
        for body in batch.column(0).to_pylist():
            ordinal += 1
            samples[ordinal] = header(source["school"], body or "")
    return samples


def index_dates(store, project):
    """Backfill old inventories without fetching already inventoried LFS files."""
    for source in store.db.execute(
        "SELECT * FROM sources WHERE error='' AND in_range>0"
    ).fetchall():
        file = source["file"]
        key = "inventory_dates_v1:" + file
        if store.get(key) == source["sha256"]:
            continue
        known = headers(project, source)

        dates = [
            (file, row["ordinal"], *evidence(row, *known.get(row["ordinal"], ())))
            for row in store.db.execute(
                "SELECT * FROM legacy WHERE file=? ORDER BY ordinal", (file,)
            )
        ]
        if len(dates) != source["in_range"]:
            raise ValueError("Calendar evidence does not match inventory row count")
        with store.change() as db:
            db.execute("DELETE FROM legacy_dates WHERE file=?", (file,))
            db.executemany("INSERT INTO legacy_dates VALUES(?,?,?,?,?,?,?,?,?)", dates)
            store.set(key, source["sha256"])
