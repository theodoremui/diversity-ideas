"""Pilot gates and restartable work queues, one worker per newspaper."""

import asyncio
import json
from collections import Counter
from dataclasses import asdict

from .. import FIRST, LAST, PILOT_VERSION
from . import snworks_search as dated
from ..papers import guardian_introductions as guardian
from ..papers import guardian_print_sections as print_sections
from ..papers import sun_archive as sun
from ..archives import wayback_recovery as wayback
from .listing_discovery import (
    CARD_DATES,
    MIGRATED_PHRASES,
    PENN_LONG_SECTIONS,
    aggie_edition,
    archive_queries,
    archive_query_url,
    confirm_category_total,
    discover,
    editorial_index_url,
    letter_index_url,
    migrated_index_url,
    penn_clock,
    penn_columns,
    penn_date_url,
    penn_newsletter,
    penn_opinion_edition,
    penn_search_date,
    texan_opinions,
)
from ..parsing.article_extraction import (
    Excluded,
    ImageOnly,
    ParseError,
    extract,
    merge_sections,
    publication,
)
from .publisher_client import AGENT, ROBOTS_TTL, Client, FetchError, backoff, rules
from .quiet_month_checks import (
    check_categories,
    check_month,
    check_news_category,
    invalidate_stale_checks,
    month_url,
    seed_month_checks,
)
from ..config.newspaper_sites import SITES, api_url, today, year_month_day, years
from ..storage.progress_store import MAX_PAGE, Store, digest, space, stamp
from .supplement_sources import KINDS as SUPPLEMENT_KINDS
from .supplement_sources import enqueue_supplement, save_supplement
from .wordpress_api import (
    DATE_BATCH,
    enqueue_map_dates,
    members,
    prepare_batch,
    save_batch,
    save_map_dates,
)

PERIODS = ("early", "middle", "recent")
TRIES = 4
LISTING_TITLE = "listing title"


def pilot_version(site):
    fields = asdict(site)
    if not fields["editorial_index"]:
        # Preserve earlier pilot evidence for papers with unchanged settings.
        del fields["editorial_index"]
    if not fields["archive_search"]:
        del fields["archive_search"]
    if not fields["archive_months"]:
        del fields["archive_months"]
    # Opinion pilots predate desks. Keep their evidence valid.
    if fields["desk"] == "opinion":
        del fields["desk"]
    if not fields["excluded"]:
        del fields["excluded"]
    return PILOT_VERSION + "-" + digest(json.dumps(fields, sort_keys=True))[:16]


def prepare_pilot(store, site, retry=False):
    with store.change() as db:
        for idx, period in enumerate(PERIODS):
            if site.access != "full":
                db.execute(
                    "INSERT OR REPLACE INTO pilots VALUES(?,?,?,?,?,?,?)",
                    (
                        site.key,
                        period,
                        site.terms,
                        site.access,
                        site.reason,
                        stamp(),
                        pilot_version(site),
                    ),
                )
                store.note(site.key, "terms", site.terms, site.reason)
                continue
            url = site.url(site.pilot[idx])
            store.enqueue(site, url, parent="pilot", priority=-1)
            row = store.lookup(site.key, url)
            if retry and row["status"] in {"excluded", "failed"}:
                db.execute(
                    "UPDATE urls SET status='queued',attempts=0,reason='' WHERE id=?",
                    (row["id"],),
                )
            db.execute(
                "INSERT OR REPLACE INTO pilots VALUES(?,?,?,?,?,?,?)",
                (site.key, period, url, "pending", "", stamp(), pilot_version(site)),
            )


def evaluate_pilot(store, site):
    if site.access != "full":
        return site.access
    with store.change() as db:
        for period, url in zip(PERIODS, site.pilot):
            r = store.lookup(site.key, site.url(url))
            a = store.article(r["article_id"]) if r else None
            result = "failed"
            detail = r["reason"] if r else "missing sample"
            if a:
                year = int(a["published"][:4])
                correct = {
                    "early": year <= 2016,
                    "middle": 2016 <= year <= 2021,
                    "recent": year >= 2022,
                }
                plausible = a["word_count"] >= 40 and not set(a["review_flags"]) & {
                    "source_mismatch",
                    "encoding",
                    "possibly_truncated",
                }
                result = (
                    "passed"
                    if correct[period] and plausible and a["source_matches"]
                    else "review"
                )
                detail = f"{a['published']} {a['genre']} {a['word_count']} words, {len(a['paragraphs'])} paragraphs"
            db.execute(
                "UPDATE pilots SET result=?,detail=?,checked=? WHERE school=? AND period=?",
                (result, detail, stamp(), site.key, period),
            )
    return gate(store, site)


def gate(store, site):
    rows = store.db.execute(
        """SELECT p.result,p.detail,a.genre FROM pilots p
        LEFT JOIN urls u ON p.school=u.school AND p.url=u.url
        LEFT JOIN articles a ON a.id=u.article_id WHERE p.school=? AND p.version=?""",
        (site.key, pilot_version(site)),
    ).fetchall()
    if len(rows) != 3:
        return "pilot required"
    if site.access != "full":
        return site.access
    gaps = [r["detail"] or r["result"] for r in rows if r["result"] != "passed"]
    if gaps:
        return "pilot gap: " + ", ".join(sorted(set(gaps)))
    # Every news article has the genre news. Opinion needs two formats.
    if site.desk == "opinion" and len({r["genre"] for r in rows if r["genre"]}) < 2:
        return "pilot needs a second genre"
    return "passed"


def seed(store, site, start, end, incremental=False):
    # Searches, indexes and supplements below find opinion pieces in
    # uncategorized archives. A news desk uses only its section listings.
    opinion = site.desk == "opinion"
    with store.change():
        if site.access == "inventory":
            return
        if opinion:
            guardian.seed_openings(store, site, start)
        for idx, (path, section) in enumerate(site.sections.items()):
            first = path
            if site.key == "upenn" and path in PENN_LONG_SECTIONS:
                # A larger publisher page covers three smaller grids. Start
                # at one so a resumed queue cannot skip a partial group.
                first += "?page=1&per_page=60"
                if not incremental:
                    store.db.execute(
                        """UPDATE urls SET status='excluded',reason='superseded listing page size'
                           WHERE school=? AND kind='listing' AND series=?
                           AND status='queued' AND attempts=0 AND instr(url,'per_page=20')>0""",
                        (site.key, path),
                    )
            store.enqueue(
                site,
                site.url(first),
                kind="listing",
                series=path,
                section=section,
                priority=0 if idx == 0 else 2,
                parent="config",
                refresh=incremental,
            )
        if site.api_categories:
            invalidate_stale_checks(store, site)
            store.db.execute(
                """UPDATE urls SET status='excluded',reason='superseded category query'
                   WHERE school=? AND kind='api' AND page=1 AND status='queued'
                   AND attempts=0 AND url!=?""",
                (site.key, api_url(site, 1)),
            )
            store.enqueue(
                site,
                api_url(site, 1),
                kind="api",
                series="wordpress/" + digest(api_url(site, 1))[:12],
                parent="config",
                priority=0 if site.key in {"ucr", "ucsb"} else 1,
                refresh=incremental,
            )
        if site.archive_search and site.access == "full":
            for query in archive_queries(site):
                if query == "2010 migration" and not start <= 2010 <= end:
                    continue
                store.enqueue(
                    site,
                    archive_query_url(site, query),
                    kind="archive_query",
                    series=query,
                    parent="config",
                    priority=2,
                    refresh=incremental and query != "2010 migration",
                )
        if site.editorial_index and site.access == "full":
            indexes = ["editorial_index"]
            if site.key == "swarthmore":
                indexes.append("editorial_signature")
            for kind in indexes:
                store.enqueue(
                    site,
                    editorial_index_url(site, 1, kind),
                    kind=kind,
                    series=kind,
                    parent="config",
                    priority=2,
                    refresh=incremental,
                )
        if opinion and site.key == "ucsantacruz" and site.access == "full":
            for phrase in MIGRATED_PHRASES:
                store.enqueue(
                    site,
                    migrated_index_url(site, phrase),
                    kind="migrated",
                    series=phrase,
                    parent="config",
                    priority=2,
                )
            store.enqueue(
                site,
                letter_index_url(site, 1),
                kind="letters",
                series="letter-index",
                parent="config",
                priority=2,
                refresh=incremental,
            )
        if opinion and site.key in dated.KINDS and site.access == "full":
            for year in years(start, end):
                for month in dated.periods(site, year):
                    store.enqueue(
                        site,
                        dated.search_url(
                            site, month, size=20 if site.key == "cornell" else 60
                        ),
                        kind=dated.KINDS[site.key],
                        series=month,
                        parent="config",
                        priority=1,
                        section=sun.SEARCH_LABEL,
                    )
        if site.sitemap:
            store.enqueue(
                site,
                site.url(site.sitemap),
                kind="sitemap",
                series=site.sitemap,
                priority=3,
                parent="config",
                refresh=incremental,
            )
        if site.layout == "crimson":
            for year in years(start, end):
                store.enqueue(
                    site,
                    site.url(f"/sitemap/{year}/"),
                    kind="issues",
                    series="annual",
                    page=year,
                    priority=1,
                    parent="config",
                    refresh=incremental,
                )


def legacy_recovery(store, site, start, end, blocked=""):
    """Try unmatched URLs only after independent discovery and migration matching."""
    # The legacy extracts hold opinion articles only.
    records = [] if site.desk != "opinion" else store.db.execute(
        """SELECT l.file,l.url,l.alias FROM legacy l WHERE l.school=?
        AND year BETWEEN ? AND ? AND NOT EXISTS
        (SELECT 1 FROM urls u WHERE u.school=l.school AND u.alias=l.alias AND
          (u.status IN ('accepted','duplicate') OR u.url=l.url))
        GROUP BY l.file,l.url ORDER BY l.year DESC,l.month DESC,l.url""",
        (site.key, start, end),
    ).fetchall()
    with store.change() as db:
        for item in records:
            href = item["url"]
            if not site.url(href):
                store.note(
                    site.key, "invalid historical URL", href, "outside publisher domain"
                )
                continue
            # The Sun moved from dated WordPress URLs to SNworks paths. Query
            # the public migrated path and retain the original in discoveries.
            target = (
                site.url(item["alias"])
                if site.key in {"cornell", "ucdavis"}
                else site.url(href)
            )
            exclusion = (
                "" if site.is_article(target) else "historical URL is not an article"
            )
            store.enqueue(
                site,
                target,
                parent="legacy:" + item["file"],
                priority=18,
                exclusion=exclusion,
            )
            if target != href:
                db.execute(
                    "INSERT OR IGNORE INTO discoveries VALUES(?,?,?,?,?,?)",
                    (
                        site.key,
                        "legacy:" + item["file"],
                        target,
                        href,
                        site.section,
                        "",
                    ),
                )
        if blocked:
            db.execute(
                """UPDATE urls SET status=CASE WHEN article_id IS NULL THEN 'failed' ELSE 'accepted' END,reason=? WHERE school=?
                        AND status='queued'""",
                (blocked, site.key),
            )


def supply_card_date(store, site, a, url):
    """Fill an incomplete SNworks date from an exact, independently dated link."""
    if (
        site.layout != "snworks"
        or site.key not in CARD_DATES
        or (a["date_precision"] == "day" and a["date_source"] != "listing")
    ):
        return False
    rows = store.db.execute(
        """SELECT published,parent FROM listing_dates
           WHERE school=? AND url=? AND length(published)=10 ORDER BY parent""",
        (site.key, url),
    ).fetchall()
    evidence = json.loads(a["date_evidence"])
    evidence.pop("search_clock", None)
    evidence.pop("headline_hash", None)
    if not rows and site.key == "upenn" and a["canonical_url"] == url:
        clock = store.db.execute(
            "SELECT detail FROM notes WHERE school=? AND category='search card' AND url=?",
            (site.key, url),
        ).fetchone()
        if clock:
            card = json.loads(clock[0])
            if card["headline_hash"] == digest(a["title"]):
                try:
                    day = penn_clock(site, a, card["clock"])
                except ParseError:
                    pass
                else:
                    rows = [(day, card["parent"])]
                    evidence.update(
                        search_clock=card["clock"], headline_hash=card["headline_hash"]
                    )
    if not rows:
        return False
    evidence.pop("listing", None)
    evidence.pop("listing_source", None)
    flags = [
        f
        for f in a["review_flags"]
        if f not in {"uncertain_date", "url_date", "conflicting_listing_dates"}
    ]
    when, parent = rows[0]
    if (
        len({row[0] for row in rows}) == 1
        and when.startswith(evidence.get("url", ""))
        and when <= today().isoformat()
    ):
        evidence.update(listing=when, listing_source=parent)
    else:
        flags.append("conflicting_listing_dates")
    published, source = publication(site, evidence, flags)
    changes = {
        "date_evidence": json.dumps(evidence, sort_keys=True, ensure_ascii=False),
        "published": published,
        "date_source": source,
        "date_precision": {4: "year", 7: "month", 10: "day"}[len(published)],
        "review_flags": sorted(set(flags)),
        "extraction_status": "review" if flags else "verified",
    }
    changed = any(a[k] != v for k, v in changes.items())
    a.update(changes)
    return changed


def search_article_count(db, school, series):
    """Count search cards across pages, including excluded stories but no pagers."""
    return db.execute(
        """SELECT count(DISTINCT d.url) FROM urls u
           JOIN discoveries d ON d.school=u.school AND d.parent=u.url
           JOIN urls a ON a.school=d.school AND a.url=d.url AND a.kind='article'
           WHERE (u.kind='archive_query' OR d.section=?) AND u.school=?
           AND u.kind IN ('sun_archive','dated_search','archive_query') AND u.series=?""",
        (sun.SEARCH_LABEL, school, series),
    ).fetchone()[0]


def process_page(store, site, row, page, start, end, *, since="", retrieved=None):
    retrieved = retrieved or stamp()
    with store.change() as db:
        db.execute(
            """UPDATE urls SET code=?,final_url=?,redirects=?,retrieved=?,
            etag=coalesce(?,etag),modified=coalesce(?,modified),next_at=0 WHERE id=?""",
            (
                page.status,
                page.url,
                json.dumps(page.redirects),
                retrieved,
                page.headers.get("etag"),
                page.headers.get("last-modified"),
                row["id"],
            ),
        )
        if page.status == 304:
            if not row["article_id"]:
                raise ParseError("304 without previous article")
            db.execute(
                "UPDATE urls SET status='accepted',reason='' WHERE id=?", (row["id"],)
            )
            return "accepted"
        if wayback.is_capture(row):
            return wayback.save(store, site, row, page, retrieved)
        if row["kind"] == "batch":
            return save_batch(store, site, row, page, retrieved)
        if row["kind"] == DATE_BATCH:
            return save_map_dates(store, site, row, page, start, end)
        if row["kind"] == guardian.KIND:
            return guardian.save(store, site, row, page, retrieved)
        if row["kind"] in SUPPLEMENT_KINDS:
            return save_supplement(store, site, row, page, retrieved)
        if row["kind"] == "dateline":
            original = store.lookup(site.key, row["series"])
            if site.key != "upenn" or not original or original["status"] != "accepted":
                raise ParseError("dateline target is unavailable")
            record = store.article(original["article_id"])
            day, raw = penn_search_date(site, record, page)
            db.execute(
                "INSERT OR REPLACE INTO listing_dates VALUES(?,?,?,?)",
                (site.key, original["url"], page.url, day),
            )
            if supply_card_date(store, site, record, original["url"]):
                store.save_article(record, original["url"])
            store.note(
                site.key,
                "search dateline",
                page.url,
                f"{raw} UTC. SHA-256 {digest(page.body)}",
            )
            db.execute(
                "UPDATE urls SET status='done',reason='matched dated search result' WHERE id=?",
                (row["id"],),
            )
            return "done"
        if row["kind"] == "article":
            opinion = site.desk == "opinion"
            edition = opinion and aggie_edition(site, page)
            mixed = opinion and penn_opinion_edition(site, page)
            columns = opinion and (
                mixed or penn_columns(site, page) or texan_opinions(site, page)
            )
            if edition or columns:
                if row["article_id"]:
                    raise ParseError("article now redirects to a column index")
                label = (
                    "Columns"
                    if site.key == "upenn"
                    and not mixed
                    and not site.is_article(page.url)
                    else site.section
                )
                if edition:
                    store.enqueue(
                        site, edition, kind="senior_issue", parent=page.url, priority=3
                    )
                for href in columns or ():
                    store.enqueue(
                        site, href, section=label, parent=page.url, priority=10
                    )
                db.execute(
                    "UPDATE urls SET status='excluded',reason='special edition index',canonical=? WHERE id=?",
                    (page.url, row["id"]),
                )
                return "excluded"
            origin = {18: "legacy", 14: "sitemap"}.get(row["priority"], "listing")
            caption_review = None
            if site.key == "uoregon":
                caption_review = db.execute(
                    """SELECT detail FROM notes WHERE school=? AND category='caption review'
                       AND url=?""",
                    (site.key, row["url"]),
                ).fetchone()
            a = (
                (opinion and guardian.letter(store, site, row, page, retrieved))
                or (
                    opinion
                    and print_sections.from_print(store, site, row, page, retrieved)
                )
                or extract(
                    site,
                    page,
                    original=row["url"],
                    label=row["section"],
                    origin=origin,
                    retrieved=retrieved,
                    reviewed_caption_hash=caption_review[0] if caption_review else "",
                )
            )
            supply_card_date(store, site, a, row["url"])
            if row["priority"] >= 0 and not start <= int(a["published"][:4]) <= end:
                raise Excluded("outside requested range")
            labels = db.execute(
                "SELECT DISTINCT section FROM discoveries WHERE school=? AND url=? ORDER BY section",
                (site.key, row["url"]),
            )
            merge_sections(site, a, (r[0] for r in labels))
            if opinion and enqueue_supplement(store, site, row, page, a):
                return "done"
            status = store.save_article(a, row["url"])
            if (
                site.key == "upenn"
                and status == "accepted"
                and a["date_precision"] == "month"
            ):
                dates = json.loads(a["date_evidence"])
                if dates.get("dateCreated") and dates.get("dateline", "").endswith(
                    " ago"
                ):
                    store.enqueue(
                        site,
                        penn_date_url(site, a),
                        kind="dateline",
                        series=row["url"],
                        parent=row["url"],
                        priority=4,
                    )
            return status
        if row["kind"] == "month" and check_month(store, site, row, page, retrieved):
            return "done"
        if row["kind"] == "category_identity":
            return check_news_category(store, site, row, page)
        if row["kind"] == "category_count":
            return confirm_category_total(store, site, row, page)
        if row["kind"] == "category_audit":
            return check_categories(store, site, row, page, retrieved)
        result = discover(site, page, row, start)
        if row["kind"] == "month" and result.next_url:
            result.next_url = month_url(site, row["series"], row["page"] + 1)
        fp = result.fingerprint(site, page)
        if (
            result.links
            and db.execute(
                """SELECT 1 FROM urls WHERE school=? AND series=? AND fingerprint=?
             AND id!=? AND status='done' LIMIT 1""",
                (site.key, row["series"], fp, row["id"]),
            ).fetchone()
        ):
            raise ParseError("repeated listing contents")
        if (
            since
            and result.next_url
            and row["kind"] not in dated.KINDS.values()
            and not (row["kind"] == "archive_query" and result.expected is not None)
        ):
            dates = [
                link.published or year_month_day(link.href) for link in result.links
            ]
            if dates and all(d and d[:7] < since[:7] for d in dates):
                result.next_url = ""
                result.terminal = "incremental overlap reached"
        for link in result.links:
            when = link.published or year_month_day(link.href)
            if (
                not when
                and site.key == "uoregon"
                and row["kind"] == "sitemap"
                and link.kind == "article"
            ):
                # A later sitemap scan must not reopen known historical posts
                # solely because this layout omits dates from its URLs.
                known = db.execute(
                    "SELECT DISTINCT published FROM listing_dates WHERE school=? AND url=?",
                    (site.key, link.href),
                ).fetchall()
                if len(known) == 1:
                    when = known[0][0]
            outside = when and not start <= int(when[:4]) <= end
            if link.exclusion and not site.url(link.href, page.url):
                store.note(site.key, "external permalink", link.href, link.exclusion)
                continue
            priority = {
                "listing": 10,
                "api": 11,
                "month": 11,
                "sitemap": 14,
                "letters": 14,
                "migrated": 14,
                "sun_archive": 14,
                "dated_search": 14,
                "archive_query": 14,
                "editorial_index": 14,
                "editorial_signature": 14,
            }.get(row["kind"], 10)
            if link.kind == "sitemap":
                priority = 3
            store.enqueue(
                site,
                link.href,
                parent=page.url,
                kind=link.kind,
                section=link.section,
                series=row["series"] if link.kind == "sitemap" else "",
                priority=priority,
                lastmod=link.lastmod,
                exclusion="outside requested range" if outside else link.exclusion,
                refresh=bool(since) and link.kind == "sitemap",
            )
            if link.search_clock:
                store.note(
                    site.key,
                    "search card",
                    site.url(link.href, page.url),
                    json.dumps(
                        {
                            "clock": link.search_clock,
                            "headline_hash": link.headline_hash,
                            "parent": page.url,
                        },
                        sort_keys=True,
                    ),
                )
            if link.title and link.kind == "article" and site.desk != "opinion":
                # The missing-article test compares the listed headlines of
                # captured and unfetched articles. Keep the latest listing.
                store.note(
                    site.key, LISTING_TITLE, site.url(link.href, page.url), link.title
                )
            if link.published:
                db.execute(
                    "INSERT OR REPLACE INTO listing_dates VALUES (?,?,?,?)",
                    (site.key, site.url(link.href, page.url), page.url, link.published),
                )
            check_date = (
                site.layout == "snworks"
                and site.key in CARD_DATES
                and (link.published or link.search_clock)
                and not link.exclusion
            )
            if (
                site.access == "full"
                and row["kind"] in {"listing", "api", "dated_search"}
                and (link.section != site.section or check_date)
            ):
                prior = store.lookup(site.key, site.url(link.href, page.url))
                if prior and prior["status"] == "accepted":
                    a = store.article(prior["article_id"])
                    changed = check_date and supply_card_date(
                        store, site, a, prior["url"]
                    )
                    if (
                        row["kind"] != "dated_search"
                        and link.section != site.section
                        and (
                            link.section not in a["section_labels"]
                            or (not a["subsection"] and link.section != a["section"])
                        )
                    ):
                        merge_sections(site, a, [link.section])
                        changed = True
                    if changed:
                        store.save_article(a, prior["url"])
        if row["kind"] == "sitemap":
            enqueue_map_dates(store, site, page.url)
        if result.next_url:
            if not site.url(result.next_url) or result.next_url in (
                row["url"],
                page.url,
            ):
                raise ParseError("invalid or looping next page")
            store.enqueue(
                site,
                result.next_url,
                parent=page.url,
                kind=row["kind"],
                section=row["section"],
                series=row["series"],
                page=result.next_page or row["page"] + 1,
                priority=row["priority"],
                exclusion=result.next_exclusion,
                refresh=bool(since),
            )
        if result.terminal == "no pagination evidence" or result.next_exclusion:
            store.note(site.key, "pagination", row["url"], result.terminal)
        if (
            result.category_url
            and row["kind"] == "listing"
            and result.terminal == "no pagination evidence"
        ):
            store.enqueue(
                site,
                result.category_url,
                kind="category_count",
                series=row["url"],
                parent=row["url"],
                section=row["section"],
                priority=3,
                refresh=True,
            )
        if result.expected is not None and not result.next_url:
            distinct = search_article_count(db, site.key, row["series"])
            if distinct != result.expected:
                result.terminal += (
                    f" Found {distinct} distinct archive article addresses."
                )
                store.note(site.key, "pagination", row["url"], result.terminal)
            else:
                db.execute(
                    "DELETE FROM notes WHERE school=? AND category='pagination' AND url=? AND detail LIKE 'Archive total %'",
                    (site.key, row["url"]),
                )
        candidates = sum(link.exclusion != sun.NO_EVIDENCE for link in result.links)
        db.execute(
            "UPDATE urls SET status='done',reason=?,fingerprint=? WHERE id=?",
            (
                f"{candidates} candidates / {result.inspected} entries. "
                + result.terminal,
                fp,
                row["id"],
            ),
        )
        return "done"


PENN_NEWSLETTER_REASON = "Daily Penn email newsletter, not an article"
PENN_NEWSLETTER_NOTE = (
    "A Daily Penn newsletter redirected to Mailchimp or loaded without article "
    "text. Newsletter-only material remains unverified."
)


def problem(store, site, row, exc, now, page=None):
    network = isinstance(exc, FetchError)
    attempt = row["attempts"] + 1
    retry = network and exc.retry and attempt < TRIES
    code = exc.code if network else page.status if page else None
    redirects = exc.redirects if network else page.redirects if page else ()
    error = str(exc)
    if isinstance(exc, ImageOnly):
        policy = store.db.execute(
            "SELECT * FROM robots WHERE host=?", (site.domain,)
        ).fetchone()
        if (
            policy
            and not policy["error"]
            and policy["status"] == 200
            and 0 <= now - policy["checked"] < ROBOTS_TTL
            and not rules(policy["text"])[0].can_fetch(exc.image, AGENT)
        ):
            error = "image text unavailable under publisher robots directives"
    status = (
        "excluded" if isinstance(exc, Excluded) else "queued" if retry else "failed"
    )
    newsletter = not row["article_id"] and penn_newsletter(site, row, code, redirects)
    if newsletter:
        status = "excluded"
        error = PENN_NEWSLETTER_REASON
    next_at = now + backoff(attempt, exc.wait) if retry else 0
    if row["article_id"] and not retry:
        status = "accepted"  # Preserve the validated version if a refresh fails.
    with store.change() as db:
        db.execute(
            """UPDATE urls SET status=?,reason=?,next_at=?,code=?,redirects=?,final_url=?,retrieved=?
             WHERE id=?""",
            (
                status,
                error,
                next_at,
                code,
                json.dumps(redirects),
                page.url if page else redirects[-1] if redirects else row["url"],
                stamp(now),
                row["id"],
            ),
        )
        db.execute(
            "INSERT INTO events VALUES(?,?,?,?,?,?)",
            (site.key, row["url"], stamp(now), code, error, next_at),
        )
        if network and exc.stop and not retry:
            store.note(site.key, "access", row["url"], error)
        if newsletter:
            store.note(
                site.key,
                "archive gap",
                row["url"],
                PENN_NEWSLETTER_NOTE,
            )
    return status


async def step(store, client, site, row, start, end, since=""):
    space(store.root, MAX_PAGE)
    with store.change() as db:
        db.execute(
            "UPDATE urls SET status='working',attempts=attempts+1 WHERE id=?",
            (row["id"],),
        )
    headers = {}
    if row["article_id"]:
        if row["etag"]:
            headers["If-None-Match"] = row["etag"]
        if row["modified"]:
            headers["If-Modified-Since"] = row["modified"]
    page = None
    try:
        if row["kind"] in {"batch", DATE_BATCH}:
            items = members(store, site, row)
            if not items or any(
                item["article_id"] or item["status"] != "queued" for item in items
            ):
                raise Excluded("batch superseded by individual article requests")
            for item in items:
                await client.policy(site, item["url"])
        if wayback.is_capture(row):
            page = await wayback.retrieve(client, site, row)
        else:
            page = await client.get(site, row["url"], kind=row["kind"], headers=headers)
        outcome = process_page(store, site, row, page, start, end, since=since)
        return outcome, ""
    except (FetchError, ParseError, Excluded) as exc:
        outcome = problem(store, site, row, exc, client.clock(), page)
        if isinstance(exc, FetchError):
            if exc.retry and (outcome == "queued" or exc.wait or exc.code == 429):
                client.reserve(site, site.delay, backoff(row["attempts"] + 1, exc.wait))
                if wayback.is_capture(row):
                    archive = wayback.host(site, row["series"])
                    client.reserve(
                        archive, archive.delay, backoff(row["attempts"] + 1, exc.wait)
                    )
            if exc.stop and outcome != "queued":
                return outcome, str(exc)
        return outcome, ""


def preserve_outage(db, site, recent, now):
    """Keep a run of connection failures resumable, including exhausted URLs."""
    ids = {uid for _, uid in recent}
    slots = ",".join("?" for _ in ids)
    rows = db.execute(
        f"""SELECT * FROM urls WHERE school=? AND id IN ({slots})
        AND code IS NULL AND article_id IS NULL AND status IN ('queued','failed')
        AND reason IN ('ClientConnectorDNSError','ClientConnectorError',
                       'ConnectionTimeoutError','SocketTimeoutError','TimeoutError')""",
        (site.key, *ids),
    ).fetchall()
    if len(rows) != len(ids):
        return False
    # Keep the last delay through a restart. Do not extend this retry to
    # publisher errors, opt-outs, or an unrelated failure from an earlier run.
    until = now + backoff(max(r["attempts"] for r in rows))
    db.execute(
        f"""UPDATE urls SET status='queued',attempts=0,next_at=max(next_at,?)
        WHERE school=? AND id IN ({slots})""",
        (until, site.key, *ids),
    )
    domains = {site.domain}
    if any(wayback.is_capture(r) for r in rows):
        domains.add("web.archive.org")
    db.executemany(
        "UPDATE budgets SET next_at=max(next_at,?) WHERE domain=?",
        [(until, d) for d in domains],
    )
    return True


async def run_site(
    store, client, site, *, start=FIRST, end=LAST, pilot=False, limit=None, since=""
):
    count = 0
    # Legacy recovery, month checks and supplements are opinion-only.
    news = site.desk != "opinion"
    recovered = pilot or news
    checked = pilot or news
    supplemented = pilot or news
    recent = []
    totals = Counter()
    while limit is None or count < limit:
        where = "school=? AND status='queued'" + (" AND priority=-1" if pilot else "")
        row = None
        # Untried pages go before retries, so one page that keeps failing
        # cannot use up the pause limit before the rest get a turn.
        # Interleave the Sun's older articles with its recent section queue
        # so migration errors surface before the whole search has finished.
        if not pilot and site.key == "cornell" and count % 3 == 2:
            row = store.db.execute(
                f"""SELECT * FROM urls WHERE {where} AND priority=14
                    AND next_at<=? ORDER BY attempts>0,id LIMIT 1""",
                (site.key, client.clock()),
            ).fetchone()
        if not pilot and not row and count % (3 if site.key == "cornell" else 4):
            row = store.db.execute(
                f"""SELECT * FROM urls WHERE {where} AND priority IN (10,11)
                  AND next_at<=? ORDER BY attempts>0,priority,id LIMIT 1""",
                (site.key, client.clock()),
            ).fetchone()
        if not row:
            row = store.db.execute(
                f"""SELECT * FROM urls WHERE {where} AND next_at<=?
                    ORDER BY attempts>0,priority,id LIMIT 1""",
                (site.key, client.clock()),
            ).fetchone()
        if not row:
            next_at = store.db.execute(
                f"SELECT min(next_at) FROM urls WHERE {where}", (site.key,)
            ).fetchone()[0]
            if next_at:
                await client.sleep(max(0, next_at - client.clock()))
                continue
            if not recovered:
                legacy_recovery(store, site, start, end)
                recovered = True
                continue
            if not checked:
                seed_month_checks(store, site, start, end)
                checked = True
                continue
            if not supplemented:
                guardian.seed(store, site, start, end)
                supplemented = True
                continue
            break
        if not pilot:
            row = prepare_batch(store, site, row)
        outcome, stop = await step(store, client, site, row, start, end, since)
        count += 1
        totals[outcome] += 1
        recent = (recent + [(outcome, row["id"])])[-8:]
        if count % 100 == 0:
            print(f"{stamp()} {site.key} {count:,} requests {dict(totals)}", flush=True)
        if stop or (
            len(recent) == 8
            and all(result in {"failed", "queued"} for result, _ in recent)
        ):
            with store.change() as db:
                reason = stop or "paused after repeated failures"
                if (
                    not stop
                    and not pilot
                    and preserve_outage(db, site, recent, client.clock())
                ):
                    reason = "connection unavailable, run resume after reconnecting"
                store.note(site.key, "paused", site.base, reason)
                if pilot or stop:
                    db.execute(
                        "UPDATE urls SET status=CASE WHEN article_id IS NULL THEN 'failed' ELSE 'accepted' END,reason=? WHERE "
                        + where,
                        (reason, site.key),
                    )
            break
    if pilot:
        result = evaluate_pilot(store, site)
        print(f"{site.key:<14} {result}", flush=True)
    else:
        print(f"{site.key:<14} {count:,} requests {dict(totals)}", flush=True)
    return totals


async def run(
    store: Store,
    schools,
    *,
    action,
    start=FIRST,
    end=LAST,
    limit=None,
    incremental=False,
    retry=False,
):
    space(store.root, temporary=len(schools) * MAX_PAGE)
    pilot = action == "pilot"
    # Each paper keeps its own year range, so collectors for different papers
    # in one folder cannot overwrite each other's. Archives made before this
    # change fall back to the folder-wide range.
    spans = {}
    for key in schools:
        saved = json.loads(store.get(f"range:{key}", "null") or "null") or [
            int(store.get("start", FIRST)),
            int(store.get("end", LAST)),
            store.get("since", ""),
        ]
        if action == "resume":
            spans[key] = (int(saved[0]), int(saved[1]), saved[2], False)
        else:
            wider = action == "collect" and (
                start < int(saved[0]) or end > int(saved[1])
            )
            since = (
                f"{start}-01-01" if wider else f"{end}-10-01" if incremental else ""
            )
            spans[key] = (start, end, since, wider)
        years(*spans[key][:2])
    if not pilot:
        for key in schools:
            if gate(store, SITES[key]) == "pilot required":
                raise RuntimeError(f"{key} needs a pilot before collection")
        with store.change():
            for key, (first, last, since, _) in spans.items():
                store.set(f"range:{key}", json.dumps([first, last, since]))
            if action == "collect" or not store.get("schools"):
                store.set("schools", json.dumps(schools))
    runnable = []
    for key in schools:
        site = SITES[key]
        start, end, since, wider = spans[key]
        if pilot:
            prepare_pilot(store, site, retry)
            if site.access != "full":
                print(f"{site.key:<14} {site.access} only. {site.reason}")
                continue
        else:
            status = gate(store, site)
            if status not in {"passed", "metadata"}:
                print(f"{key:<14} {status}", flush=True)
                with store.change():
                    store.note(key, "pilot gap", site.base, site.reason or status)
                legacy_recovery(store, site, start, end, site.reason or status)
                continue
            with store.change() as db:
                db.execute(
                    "DELETE FROM notes WHERE school=? AND category IN ('paused','pilot gap')",
                    (key,),
                )
                db.execute(
                    """UPDATE urls SET status='queued',attempts=0,reason='',next_at=0
                    WHERE school=? AND status='failed' AND reason LIKE 'pilot gap:%'""",
                    (key,),
                )
            if action == "collect":
                seed(store, site, start, end, incremental or wider)
            if retry:
                with store.change() as db:
                    db.execute(
                        """UPDATE urls SET status='queued',attempts=0,next_at=0
                        WHERE school=? AND status='failed' AND kind!='article'""",
                        (key,),
                    )
                    if site.access == "full":
                        db.execute(
                            """UPDATE urls SET status='queued',attempts=0,next_at=0
                            WHERE school=? AND (status='failed' OR (status='accepted' AND reason!=''))
                            AND kind='article'""",
                            (key,),
                        )
        runnable.append(site)
    async with Client(store) as client:
        tasks = [
            asyncio.create_task(
                run_site(
                    store,
                    client,
                    site,
                    start=spans[site.key][0],
                    end=spans[site.key][1],
                    pilot=pilot,
                    limit=limit,
                    since=spans[site.key][2],
                )
            )
            for site in runnable
        ]
        try:
            await asyncio.gather(*tasks)
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
    if (
        not pilot
        and set(schools) == set(SITES)
        and all(
            span[:3] == (FIRST, LAST, f"{LAST}-10-01") for span in spans.values()
        )
        and not store.db.execute(
            "SELECT 1 FROM urls WHERE status IN ('queued','working') LIMIT 1"
        ).fetchone()
    ):
        with store.change():
            store.set("incremental_completed", today().isoformat())
