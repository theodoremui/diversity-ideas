"""Verify quiet months inside independently enumerated publisher archives."""

import json
from datetime import date, datetime, timedelta
from urllib.parse import urlencode

from .extract import ParseError
from .sites import api_url, today, year_month_day


def month_url(site, month, page=1):
    first = datetime.fromisoformat(month + "-01")
    following = (first + timedelta(days=32)).replace(day=1)
    return (
        api_url(site, page)
        + "&"
        + urlencode(
            {
                "after": (first - timedelta(seconds=1)).isoformat(),
                "before": following.isoformat(),
            }
        )
    )


def candidate_months(store, site, start, end):
    """Silence outside the date span, or an incomplete enumeration, proves nothing."""
    if site.access != "full" or not site.api_categories:
        return []
    db = store.db
    pages = db.execute(
        """SELECT kind,series,status,reason FROM urls WHERE school=?
                 AND (kind='api' OR (kind='listing' AND series=?)) AND status!='excluded'""",
        (site.key, next(iter(site.sections))),
    ).fetchall()
    if not pages or any(row["status"] != "done" for row in pages):
        return []
    for kind, terminals in (
        ("listing", ("last linked page", "past requested start")),
        ("api", ("last API page", "past requested start")),
    ):
        if not any(
            r["kind"] == kind and r["reason"].endswith(terminals) for r in pages
        ):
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
        and month not in evidence
    ]


def seed_month_checks(store, site, start, end):
    months = candidate_months(store, site, start, end)
    if months:
        with store.change():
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
    store.db.execute(
        "INSERT OR REPLACE INTO months VALUES(?,?,?,?)",
        (site.key, month, page.url, retrieved),
    )
    store.db.execute(
        "UPDATE urls SET status='done',reason='publisher confirmed zero posts' WHERE id=?",
        (row["id"],),
    )
    return True
