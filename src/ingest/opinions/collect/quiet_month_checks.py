"""Verify quiet months inside independently enumerated publisher archives."""

import json
from datetime import date, datetime, timedelta
from urllib.parse import urlencode

from ..parsing.article_extraction import ParseError
from ..config.newspaper_sites import api_url, today, year_month_day

# Require an all-post category check after a migration or when the independent
# enumeration comes from the post sitemaps instead of a section listing.
CATEGORY_AUDIT = {"ucsantacruz", "swarthmore", "ucr", "ucsd", "uoregon"}
NEWS_CONFIRMED = "publisher category 1 is News"


def month_url(site, month, page=1):
    return api_url(site, page) + "&" + month_range(month)


def invalidate_stale_checks(store, site):
    """An empty result for the old set of categories cannot certify a wider search."""
    for month, source in store.db.execute(
        "SELECT month,source FROM months WHERE school=? AND source LIKE ?",
        (site.key, site.base + "/wp-json/wp/v2/posts?%"),
    ).fetchall():
        if source != month_url(site, month):
            store.db.execute(
                "DELETE FROM months WHERE school=? AND month=?", (site.key, month)
            )


def month_range(month):
    first = datetime.fromisoformat(month + "-01")
    following = (first + timedelta(days=32)).replace(day=1)
    return urlencode(
        {
            "after": (first - timedelta(seconds=1)).isoformat(),
            "before": following.isoformat(),
        }
    )


def category_audit_url(site, month, page=1):
    """Check for migrated posts with no category, without requesting their text."""
    params = urlencode({"per_page": 100, "page": page, "_fields": "date,categories"})
    return f"{site.base}/wp-json/wp/v2/posts?{params}&{month_range(month)}"


def news_category_url(site):
    if site.key != "ucr" or site.access != "full":
        raise ValueError("unexpected category identity check")
    return site.url("/wp-json/wp/v2/categories/1?_fields=id,name,slug,parent,link")


def check_news_category(store, site, row, page):
    """The Highlander uses ID 1 for News. Verify this before relying on it."""
    try:
        category = json.loads(page.body)
    except (ValueError, TypeError) as exc:
        raise ParseError("invalid category identity response") from exc
    if (
        site.key != "ucr"
        or page.url != news_category_url(site)
        or category
        != {
            "id": 1,
            "name": "News",
            "slug": "news",
            "parent": 0,
            "link": site.url("/category/news/"),
        }
        or type(category["id"]) is not int
        or type(category["parent"]) is not int
    ):
        raise ParseError("unverified News category")
    store.db.execute(
        "UPDATE urls SET status='done',reason=? WHERE id=?", (NEWS_CONFIRMED, row["id"])
    )
    return "done"


def sitemap_evidence(db, site, listings):
    """Riverside's HTML index can return 500 while the public indexes work.

    Require the whole sitemap tree and dated links for every category API
    result. An access restriction or an unfinished fetch cannot qualify.
    """
    if (
        site.key != "ucr"
        or not site.sitemap
        or not listings
        or not all(
            r["status"] == "failed" and r["reason"] == "HTTP 500" for r in listings
        )
    ):
        return False
    pages = db.execute(
        """SELECT url,status,reason FROM urls WHERE school=? AND kind='sitemap'""",
        (site.key,),
    ).fetchall()
    if (
        len(pages) < 2
        or site.url(site.sitemap) not in {r["url"] for r in pages}
        or not all(
            r["status"] == "done" and r["reason"].endswith("sitemap processed")
            for r in pages
        )
    ):
        return False
    entries, dated = db.execute(
        """SELECT count(*),count(CASE WHEN length(l.published)>=7 THEN 1 END)
        FROM urls i
        JOIN discoveries d ON d.school=i.school AND d.parent=i.url
        JOIN urls u ON u.school=i.school AND u.url=d.url
        LEFT JOIN listing_dates l ON l.school=i.school AND l.parent=i.url AND l.url=u.url
        WHERE i.school=? AND i.kind='api' AND u.kind='article'""",
        (site.key,),
    ).fetchone()
    return entries > 0 and entries == dated


def candidate_months(store, site, start, end):
    """Silence outside the date span, or an incomplete enumeration, proves nothing."""
    if site.access != "full" or not site.api_categories:
        return []
    db = store.db
    if db.execute(
        """SELECT 1 FROM urls WHERE school=? AND kind='archive_query'
           AND status!='done' LIMIT 1""",
        (site.key,),
    ).fetchone():
        return []
    pages = db.execute(
        """SELECT kind,series,status,reason FROM urls WHERE school=?
                 AND (kind='api' OR (kind='listing' AND series=?)) AND status!='excluded'""",
        (site.key, next(iter(site.sections))),
    ).fetchall()
    api = [p for p in pages if p["kind"] == "api"]
    listings = [p for p in pages if p["kind"] == "listing"]
    if not all(r["status"] == "done" for r in api) or not any(
        r["reason"].endswith(("last API page", "past requested start")) for r in api
    ):
        return []
    closed = all(r["status"] == "done" for r in listings) and any(
        r["reason"].endswith(("last linked page", "past requested start"))
        for r in listings
    )
    if not closed and not sitemap_evidence(db, site, listings):
        return []
    dates = {
        r[0]: r[1][:7]
        for r in db.execute(
            "SELECT url,published FROM listing_dates WHERE school=?", (site.key,)
        )
        if len(r[1]) >= 7
    }
    if len(dates) < 2:
        return []
    low, high = min(dates.values()), max(dates.values())
    evidence = set(dates.values())
    for table in ("articles", "legacy"):
        for year, month in db.execute(
            f"SELECT DISTINCT year,month FROM {table} WHERE school=?", (site.key,)
        ):
            for m in [month] if month else range(1, 13):
                evidence.add(f"{year}-{m:02}")
    for (url,) in db.execute(
        "SELECT url FROM urls WHERE school=? AND kind='article' AND status!='excluded'",
        (site.key,),
    ):
        when = dates.get(url) or year_month_day(url)[:7]
        if not when:
            return []
        evidence.add(when)
    evidence.update(
        r[0] for r in db.execute("SELECT month FROM months WHERE school=?", (site.key,))
    )
    return [
        month
        for year in range(start, end + 1)
        for n in range(1, 13)
        if low
        < (month := date(year, n, 1).isoformat()[:7])
        < min(high, today().isoformat()[:7])
        and month >= site.month_checks_from
        and month not in evidence
    ]


def seed_month_checks(store, site, start, end):
    months = candidate_months(store, site, start, end)
    if months:
        with store.change():
            if site.key == "ucr":
                store.enqueue(
                    site,
                    news_category_url(site),
                    kind="category_identity",
                    priority=18,
                    parent="coverage",
                )
            for month in months:
                store.enqueue(
                    site,
                    month_url(site, month),
                    parent="coverage",
                    kind="month",
                    series=month,
                    priority=19,
                )


def check_month(store, site, row, page, retrieved):
    month = row["series"]
    if page.url != month_url(site, month, row["page"]):
        raise ParseError("month query redirected")
    try:
        data = json.loads(page.body)
    except (ValueError, TypeError) as exc:
        raise ParseError("invalid month check response") from exc
    # Require both the server's explicit total and an independently empty
    # result set. A nonempty reply is handled as a potential discovery gap.
    if data != []:
        if not isinstance(data, list) or not data:
            raise ParseError("invalid month check schema")
        if not all(
            isinstance(x, dict) and str(x.get("date", ""))[:7] == month for x in data
        ):
            raise ParseError("month filter not respected")
        return False
    if row["page"] != 1 or page.headers.get("x-wp-total") != "0":
        raise ParseError("empty month query without confirmed total")
    if month < site.month_checks_from:
        raise ParseError("publisher category archive incomplete for this month")
    if site.key in CATEGORY_AUDIT:
        store.enqueue(
            site,
            category_audit_url(site, month),
            kind="category_audit",
            series=month,
            parent=page.url,
            priority=20,
            refresh=True,
        )
    else:
        store.db.execute(
            "INSERT OR REPLACE INTO months VALUES(?,?,?,?)",
            (site.key, month, page.url, retrieved),
        )
    store.db.execute(
        "UPDATE urls SET status='done',reason='publisher confirmed zero posts' WHERE id=?",
        (row["id"],),
    )
    return True


def check_categories(store, site, row, page, retrieved):
    """An empty category is inconclusive when the month has unclassified posts."""
    month, index = row["series"], row["page"]
    primary = store.lookup(site.key, month_url(site, month))
    if (
        site.key not in CATEGORY_AUDIT
        or month < site.month_checks_from
        or not primary
        or primary["status"] != "done"
        or primary["reason"] != "publisher confirmed zero posts"
        or page.url != category_audit_url(site, month, index)
    ):
        raise ParseError("missing or inconsistent month evidence")
    try:
        posts = json.loads(page.body)
        total = int(page.headers.get("x-wp-total", ""))
    except (ValueError, TypeError) as exc:
        raise ParseError("invalid monthly categories response") from exc
    start = (index - 1) * 100
    if (
        not isinstance(posts, list)
        or not 0 <= start <= total
        or len(posts) != min(100, total - start)
        or total > 10000
    ):
        raise ParseError("incomplete monthly categories response")
    category = (
        store.lookup(site.key, news_category_url(site)) if site.key == "ucr" else None
    )
    verified_news = (
        category
        and category["status"] == "done"
        and category["reason"] == NEWS_CONFIRMED
    )
    untagged = 0
    for post in posts:
        if (
            not isinstance(post, dict)
            or str(post.get("date", ""))[:7] != month
            or not isinstance(post.get("categories"), list)
            or not all(type(c) is int and c > 0 for c in post["categories"])
        ):
            raise ParseError("invalid monthly categories schema")
        if set(post["categories"]).intersection(site.api_categories):
            raise ParseError("category indexes disagree")
        # ID 1 usually denotes the catch-all (Other Stories at Santa Cruz).
        categories = set(post["categories"])
        catch_all = {1, 53} if site.key == "uoregon" else {1}
        untagged += not categories or (categories <= catch_all and not verified_news)
    if untagged:
        reason = f"unverified month with {untagged} unclassified posts on page {index}"
    elif start + len(posts) < total:
        reason = "category check continued"
        store.enqueue(
            site,
            category_audit_url(site, month, index + 1),
            kind="category_audit",
            series=month,
            page=index + 1,
            parent=page.url,
            priority=20,
            refresh=True,
        )
    else:
        reason = "no unclassified posts"
        store.db.execute(
            "INSERT OR REPLACE INTO months VALUES(?,?,?,?)",
            (site.key, month, primary["url"], retrieved),
        )
    store.db.execute(
        "UPDATE urls SET status='done',reason=? WHERE id=?", (reason, row["id"])
    )
    return "done"
