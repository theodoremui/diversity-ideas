"""Small batches of public, previously discovered WordPress articles.

Only enable for a publisher after comparing its HTML and REST representations.
Any omitted, ambiguous, short or abruptly ending item keeps its HTML queue entry.
"""

import json
import re
from collections import Counter
from datetime import datetime
from urllib.parse import urlencode, urlsplit

from bs4 import BeautifulSoup

from ..parsing.article_extraction import (
    NON_TEXT,
    Excluded,
    ParseError,
    build_record,
    check_written_format,
    clean,
    merge_sections,
    paragraphs_from,
    separate_notices,
    source_check,
    text,
)
from ..storage.progress_store import digest


def members(store, site, batch):
    return store.db.execute(
        """
        SELECT u.* FROM urls u JOIN discoveries d ON d.school=u.school AND d.url=u.url
        WHERE u.school=? AND d.parent=? AND u.kind='article' ORDER BY u.id""",
        (site.key, batch["url"]),
    ).fetchall()


DATE_BATCH = "sitemap_dates"


def map_dates_url(site, post_ids):
    if site.key != "uoregon" or site.access != "full" or not 1 <= len(post_ids) <= 100:
        raise ValueError("unexpected date lookup")
    return (
        site.base
        + "/wp-json/wp/v2/posts?"
        + urlencode(
            {
                "include": ",".join(map(str, sorted(post_ids))),
                "per_page": 100,
                "_fields": "id,link,date",
            }
        )
    )


def enqueue_map_dates(store, site, parent):
    """The Emerald sitemap mixes decades of undated numeric permalinks.

    Check the publication dates of new candidates before requesting bodies.
    A sitemap lastmod is not a publication timestamp.
    """
    if site.key != "uoregon" or site.access != "full":
        return
    rows = store.db.execute(
        """SELECT DISTINCT u.url FROM urls u JOIN discoveries d USING(school,url)
           WHERE u.school=? AND d.parent=? AND u.kind='article' AND u.priority=14
           AND u.attempts=0 AND u.status='queued' AND u.article_id IS NULL
           AND NOT EXISTS (
               SELECT 1 FROM discoveries prior JOIN urls batch
                 ON batch.school=prior.school AND batch.url=prior.parent
               WHERE prior.school=u.school AND prior.url=u.url AND batch.kind=?
           )
           ORDER BY u.url""",
        (site.key, parent, DATE_BATCH),
    ).fetchall()
    for i in range(0, len(rows), 100):
        links = [r[0] for r in rows[i : i + 100]]
        post_ids = {
            int(part)
            for link in links
            if re.fullmatch(
                r"[1-9][0-9]{2,18}", part := urlsplit(link).path.split("/")[1]
            )
        }
        if len(post_ids) != len(links):
            continue
        target = map_dates_url(site, post_ids)
        if store.lookup(site.key, target):
            continue
        store.enqueue(
            site, target, kind=DATE_BATCH, priority=12, parent=parent, series=parent
        )
        store.db.executemany(
            "INSERT OR IGNORE INTO discoveries VALUES(?,?,?,?,?,?)",
            [(site.key, target, link, link, "Archive search", "") for link in links],
        )


def save_map_dates(store, site, row, page, start, end):
    """Only exclude verified out-of-period IDs. All others still need HTML."""
    batch = members(store, site, row)
    expected = {int(urlsplit(r["url"]).path.split("/")[1]): r for r in batch}
    if (
        site.key != "uoregon"
        or site.access != "full"
        or not 1 <= len(expected) <= 100
        or len(expected) != len(batch)
        or page.url != row["url"]
        or page.url != map_dates_url(site, expected)
        or page.forbids("noarchive")
    ):
        raise ParseError("unrecognized or restricted date lookup")
    try:
        posts = json.loads(page.body)
        if not isinstance(posts, list) or len(posts) > len(expected):
            raise ValueError("unexpected date array")
        dates = {}
        for post in posts:
            pid = post["id"]
            if (
                type(pid) is not int
                or pid not in expected
                or pid in dates
                or post["link"] != expected[pid]["url"]
            ):
                raise ValueError("mismatched post identity")
            dates[pid] = datetime.strptime(post["date"], "%Y-%m-%dT%H:%M:%S").date()
    except (KeyError, TypeError, ValueError) as exc:
        raise ParseError("publisher date records do not match sitemap") from exc
    outside = 0
    for pid, day in dates.items():
        article = expected[pid]
        store.db.execute(
            "INSERT OR REPLACE INTO listing_dates VALUES(?,?,?,?)",
            (site.key, article["url"], page.url, day.isoformat()),
        )
        if not start <= day.year <= end:
            outside += store.db.execute(
                """UPDATE urls SET status='excluded',reason='outside requested range'
                   WHERE id=? AND status='queued' AND priority=14 AND attempts=0 AND article_id IS NULL""",
                (article["id"],),
            ).rowcount
    store.note(
        site.key,
        "sitemap dates",
        page.url,
        f"Checked {len(dates)} of {len(expected)} records. SHA-256 {digest(page.body)}",
    )
    store.db.execute(
        "UPDATE urls SET status='done',reason=? WHERE id=?",
        (f"{len(dates)} publisher dates, {outside} outside requested range", row["id"]),
    )
    return "done"


def prepare_batch(store, site, row):
    """Request only pending, uniquely addressable, independently classified posts."""
    if (
        site.access != "full"
        or not site.rendered_batch
        or row["kind"] != "article"
        or row["attempts"]
        or row["article_id"]
        or row["priority"] not in (10, 11)
    ):
        return row
    if store.db.execute(
        "SELECT 1 FROM urls WHERE school=? AND kind='batch' AND status='failed' LIMIT 1",
        (site.key,),
    ).fetchone():
        return row
    endpoint = site.base + "/wp-json/wp/v2/posts?"
    rows = store.db.execute(
        """
        SELECT u.url,u.section FROM urls u WHERE school=? AND status='queued' AND kind='article'
        AND article_id IS NULL AND attempts=0 AND priority IN (10,11) AND id>=?
        AND EXISTS(SELECT 1 FROM listing_dates d WHERE d.school=u.school AND d.url=u.url)
        AND NOT EXISTS(SELECT 1 FROM discoveries d WHERE d.school=u.school AND d.url=u.url
                       AND d.parent LIKE ?)
        ORDER BY id LIMIT ?""",
        (site.key, row["id"], endpoint + "slug=%", min(site.rendered_batch, 10)),
    ).fetchall()
    if len(rows) < 2 or rows[0]["url"] != row["url"]:
        return row
    slugs = [urlsplit(r["url"]).path.rstrip("/").split("/")[-1] for r in rows]
    if len(set(slugs)) != len(slugs) or not all(
        re.fullmatch(r"[\w-]+", p) for p in slugs
    ):
        return row
    url = endpoint + urlencode(
        {
            "slug": ",".join(slugs),
            "_fields": "id,link,date,modified_gmt,categories,title,content,author,coauthors,_links,_embedded",
            "_embed": "author",
        }
    )
    if len(url) > 1900 or store.lookup(site.key, url):
        return row
    with store.change() as db:
        store.enqueue(site, url, kind="batch", parent="publisher API", priority=9)
        db.executemany(
            "INSERT OR IGNORE INTO discoveries VALUES(?,?,?,?,?,?)",
            [(site.key, url, r["url"], r["url"], r["section"], "") for r in rows],
        )
    return store.lookup(site.key, url)


def rendered_article(site, item, row, listed, page, retrieved):
    """A REST object has to supply all of the evidence required of HTML."""
    url = row["url"]
    if (
        item["link"] != url
        or not site.is_article(url)
        or item["content"]["protected"] is not False
    ):
        raise ParseError("restricted or mismatched API post")
    if not listed or item["date"][:10] != listed:
        raise ParseError("API date changed")
    categories = item["categories"]
    known = site.api_categories
    if (
        not set(categories).intersection(site.api_categories)
        or not set(categories) <= known.keys()
    ):
        raise ParseError("check printed category")
    labels = [known[i] for i in categories]
    authors = item["_embedded"]["author"]
    if len(authors) != 1 or len(item.get("coauthors") or []) > 1:
        raise ParseError("check printed byline")
    name = clean(authors[0]["name"])
    if (
        not name
        or authors[0].get("id") != item["author"]
        or name.lower() in {"admin", "administrator"}
    ):
        raise ParseError("check printed byline")
    title = text(
        BeautifulSoup("<h1>" + item["title"]["rendered"] + "</h1>", "html.parser")
    )
    if NON_TEXT.match(title):
        raise ParseError("check article format")
    body = BeautifulSoup(item["content"]["rendered"], "lxml")
    visible = "".join(clean(body.get_text()).split())
    paragraphs = paragraphs_from([body], site, title)
    if len(body.get_text().split()) > 40 + 1.15 * sum(
        len(p.split()) for p in paragraphs
    ):
        raise ParseError("check incomplete rendered paragraphs")
    check_written_format(site, labels, paragraphs)
    source_matches = source_check(visible, paragraphs)
    paragraphs, notes = separate_notices(site, paragraphs)
    evidence = {"datePublished": item["date"], "listing": listed}
    if item.get("modified_gmt"):
        evidence["dateModified"] = item["modified_gmt"] + "Z"
    section = "Opinión" if "Opinión" in labels else site.section
    a = build_record(
        site,
        original=url,
        canonical=url,
        final=page.url,
        title=title,
        subtitle="",
        byline=name,
        authors=[name],
        paragraphs=paragraphs,
        section=section,
        subsection=next(
            (label for label in labels if label not in {section, site.section}), ""
        ),
        labels=labels,
        evidence=evidence,
        flags=[],
        method="wordpress:content.rendered",
        archive=page.url,
        retrieved=retrieved,
        source_hash=digest(json.dumps(item, ensure_ascii=False, sort_keys=True)),
        source_matches=source_matches,
        publisher_notes=notes,
    )
    if a["review_flags"]:
        raise ParseError("check printed article")
    merge_sections(site, a, [row["section"]])
    return a


def save_batch(store, site, row, page, retrieved):
    if (
        not site.rendered_batch
        or site.access != "full"
        or page.url != row["url"]
        or page.forbids("noarchive")
    ):
        raise ParseError("unavailable rendered API collection")
    try:
        data = json.loads(page.body)
    except (ValueError, TypeError) as exc:
        raise ParseError("invalid rendered API response") from exc
    pending = {r["url"]: r for r in members(store, site, row)}
    if (
        not isinstance(data, list)
        or not data
        or any(
            not isinstance(x, dict)
            or not isinstance(x.get("link"), str)
            or x["link"] not in pending
            for x in data
        )
    ):
        raise ParseError("unrecognized rendered API response")
    saved = 0
    fallback = Counter()
    for item in data:
        url = item["link"]
        previous = pending.pop(url, None)
        if not previous or previous["article_id"] or previous["status"] != "queued":
            continue
        listed = store.db.execute(
            "SELECT min(published) FROM listing_dates WHERE school=? AND url=?",
            (site.key, url),
        ).fetchone()[0]
        try:
            a = rendered_article(site, item, previous, listed, page, retrieved)
        except (Excluded, ParseError) as exc:
            fallback[str(exc)] += 1
            continue
        except (KeyError, TypeError, AttributeError, IndexError):
            fallback["incomplete metadata"] += 1
            continue
        store.db.execute(
            """UPDATE urls SET code=200,final_url=?,retrieved=?,attempts=attempts+1
                          WHERE id=?""",
            (page.url, retrieved, previous["id"]),
        )
        store.save_article(a, url)
        saved += 1
    store.db.execute(
        "UPDATE urls SET status='done',reason=? WHERE id=?",
        (f"{saved} verified of {len(data)} returned posts", row["id"]),
    )
    if fallback:
        store.note(
            site.key,
            "HTML fallback",
            row["url"],
            ", ".join(f"{n} {name}" for name, n in sorted(fallback.items())),
        )
    return "done"
