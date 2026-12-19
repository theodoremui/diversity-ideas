"""Cross-check the Guardian's migrated introductions against dated HTML articles.

Before summer 2013 the newspaper sometimes keeps the opening text only in a
public WordPress excerpt. Newer excerpts are typically truncated summaries.
Require a dated HTML article, the same revision and independent genre evidence.
"""

import json
import re
from datetime import UTC, datetime
from urllib.parse import urlencode

from bs4 import BeautifulSoup

from ..parsing.article_extraction import (
    GUARDIAN_GREETING,
    ParseError,
    build_record,
    clean,
    extract,
    guardian_letter_authors,
    paragraphs_from,
    source_check,
)
from ..config.newspaper_sites import year_month_day
from ..storage.progress_store import digest

KIND = "guardian_intros"
UNCATEGORIZED = "guardian_uncategorized_intros"
CUTOFF = "2013-07-01"
PAGE_SIZE = 100
LETTER = "Guardian letter opening"


def url(site, index, series=KIND):
    if site.key != "ucsd" or site.access != "full" or index < 1:
        raise ValueError("Guardian introductory text requires full access")
    params = {
        "categories": ",".join(map(str, site.api_categories)),
        "after": "2009-12-31T23:59:59",
        "before": "2015-01-01T00:00:00",
        "per_page": PAGE_SIZE,
    }
    if series == UNCATEGORIZED:
        params.update(
            categories=1, before=CUTOFF + "T00:00:00", orderby="id", order="desc"
        )
    elif series != KIND:
        raise ValueError("unknown Guardian introductory text index")
    params.update(page=index, _fields="id,link,date,excerpt,modified_gmt,categories")
    return site.base + "/wp-json/wp/v2/posts?" + urlencode(params)


def seed_openings(store, site, start):
    """Inspect the default category after discovery and before article downloads."""
    if site.key == "ucsd" and site.access == "full" and start <= 2013:
        store.enqueue(
            site,
            url(site, 1, UNCATEGORIZED),
            kind=KIND,
            series=UNCATEGORIZED,
            parent="supplement",
            priority=3,
        )


def seed(store, site, start, end):
    if site.key != "ucsd" or site.access != "full" or start > 2013 or end < 2010:
        return
    # Check after the regular queue, including late additions from month audits.
    latest = store.db.execute(
        """SELECT max(u.retrieved) FROM articles a JOIN urls u
           ON a.school=u.school AND a.url=u.url
           WHERE u.school=? AND a.published<? AND u.status='accepted'
           AND a.year BETWEEN ? AND ?""",
        (site.key, CUTOFF, start, end),
    ).fetchone()[0]
    if not latest:
        return
    # Check the default category only when its discovery results overlap
    # independently accepted, dated opinion articles.
    migrated = store.db.execute(
        """SELECT max(u.retrieved) FROM articles a JOIN urls u
           ON u.school=a.school AND u.url=a.url
           JOIN discoveries d ON d.school=u.school AND d.url=u.url
           JOIN urls p ON p.school=d.school AND p.url=d.parent
           WHERE u.school=? AND a.published<? AND u.status='accepted'
           AND a.year BETWEEN ? AND ? AND p.kind='archive_query'
           AND p.series='uncategorized'""",
        (site.key, CUTOFF, start, end),
    ).fetchone()[0]
    for series, since in ((KIND, latest), (UNCATEGORIZED, migrated)):
        if not since:
            continue
        first = url(site, 1, series)
        old = store.lookup(site.key, first)
        if old and (old["status"] != "done" or (old["retrieved"] or "") >= since):
            continue
        with store.change():
            store.enqueue(
                site,
                first,
                kind=KIND,
                series=series,
                parent="supplement",
                priority=19,
                refresh=True,
            )


def read_page(site, row, page):
    index = row["page"]
    series = row["series"]
    migrated = series == UNCATEGORIZED
    if (
        site.key != "ucsd"
        or site.access != "full"
        or series not in {KIND, UNCATEGORIZED}
        or page.url != row["url"]
        or page.url != url(site, index, series)
        or page.forbids("noarchive")
        or page.forbids("nofollow")
    ):
        raise ParseError("restricted or mismatched introductory text index")
    try:
        posts = json.loads(page.body)
        total = int(page.headers["x-wp-total"])
        pages = int(page.headers["x-wp-totalpages"])
    except (TypeError, ValueError, KeyError) as exc:
        raise ParseError("invalid introductory text index") from exc
    if (
        not 1 <= index <= pages <= 100
        or not (pages - 1) * PAGE_SIZE < total <= pages * PAGE_SIZE
        or not isinstance(posts, list)
        or len(posts) != min(PAGE_SIZE, total - (index - 1) * PAGE_SIZE)
    ):
        raise ParseError("inconsistent introductory text pagination")
    ids = set()
    links = set()
    previous_id = None
    for post in posts:
        try:
            stamp = post["date"]
            day = datetime.fromisoformat(stamp).date().isoformat()
            link = post["link"]
            categories = post["categories"]
            snippet = post["excerpt"]
            if not (
                type(post["id"]) is int
                and post["id"] > 0
                and post["id"] not in ids
                and (not migrated or previous_id is None or post["id"] < previous_id)
                and isinstance(link, str)
                and link not in links
                and site.url(link) == link
                and site.is_article(link)
                and "2010" <= day < (CUTOFF if migrated else "2015")
                and year_month_day(link) == day
                and isinstance(categories, list)
                and all(type(t) is int for t in categories)
                and (
                    1 in categories
                    if migrated
                    else set(categories).intersection(site.api_categories)
                )
                and snippet["protected"] is False
                and isinstance(snippet["rendered"], str)
            ):
                raise ValueError("unexpected post")
        except (KeyError, TypeError, ValueError) as exc:
            raise ParseError("unverified introductory text entry") from exc
        ids.add(post["id"])
        previous_id = post["id"]
        links.add(link)
    return posts, pages, digest("\n".join(sorted(links)))


def key(text):
    return "".join(c for c in text.casefold() if c.isalnum())


def parts(site, page, html, article=None):
    soup = BeautifulSoup(html, "lxml")
    if (
        not soup.body
        or page.forbids("noarchive", soup)
        or soup.select_one(
            "script, img, figure, iframe, form, video, audio, object, [hidden]"
        )
    ):
        return []
    visible = clean(soup.body.get_text())
    paragraphs = paragraphs_from([soup.body], site)
    if (
        not 1 <= len(paragraphs) <= 8
        or not 30 <= len(visible) <= 1500
        or re.search(
            r"(?:\.\.\.|…)\]?$|(?:^|\s)(?:read more|continue reading)\b|\[caption\b|\ufffd",
            visible,
            re.IGNORECASE,
        )
        or (article and key(visible) == key(article["title"]))
        or not source_check("".join(visible.split()), paragraphs)
    ):
        return []
    if not article:
        return paragraphs
    return [] if repeated(visible, paragraphs, article) else paragraphs


def repeated(visible, paragraphs, article):
    # Full duplicate posts, photo credits and excerpts copied from inside a
    # story all occur here. Avoid matching only a common short name or phrase.
    body = key(article["body"])
    excerpt = key(visible)
    return (
        len(excerpt) < 22
        or excerpt in body
        or body[:50] in excerpt
        or excerpt[:48] in body
        or any(len(key(p)) >= 32 and key(p) in body for p in paragraphs)
    )


def placement(article, paragraphs):
    """Separate debate prompts and standalone decks from narrative openings."""
    first = article["paragraphs"][0]
    last = paragraphs[-1]
    if len(paragraphs) > 1 or GUARDIAN_GREETING.match(paragraphs[0]):
        return "lead"
    if first[0].islower() and last.split()[-1].isalpha() and last.split()[-1].islower():
        return "split"
    if (
        re.match(
            r"(?:Quick\s*Takes\b|Talking Points:|On the Record:)",
            article["title"],
            re.IGNORECASE,
        )
        or (
            len(first) <= 115
            and not re.search(r"[.!?”’:]$", first)
            and sum(word[0].isupper() for word in first.split())
            > len(first.split()) / 2
        )
        or not re.search(r'[.!?”’:)"]$', last)
    ):
        return "deck"
    if (
        re.match(
            r"^(?:one,|no,|yes,|the (?:short )?answer\b|as a result\b|for one thing\b|"
            r"this\b|that\b|these\b|those\b|but\b|so\b|and\b|instead\b|of course\b|"
            r"in fact\b|however\b|then\b|unfortunately\b|in other words\b|yet\b)",
            first,
            re.IGNORECASE,
        )
        or re.search(r"\b(?:I|my|me|myself)\b", last)
        or len(last.split()) >= 45
        or re.search(r"[.!?][”’]?\s+[A-Z“]", last)
    ):
        return "lead"
    return "deck"


def same_revision(post, evidence):
    """The migrated API sometimes labels the original wall time as GMT.

    Require the original publication clock and either representation of the
    modification clock. Neither field replaces the visible publication day.
    """
    try:
        modified = datetime.fromisoformat(evidence["dateModified"])
        if not modified.tzinfo:
            return False
        published = evidence.get("datePublished") or evidence["published_time"]
        return post["date"] == published[:19] and post["modified_gmt"] in {
            modified.replace(tzinfo=None).isoformat(),
            modified.astimezone(UTC).replace(tzinfo=None).isoformat(),
        }
    except (KeyError, ValueError, TypeError):
        return False


def supplement(site, page, post, article, retrieved):
    a = article
    if (
        not a["source_matches"]
        or not a["extraction_method"].startswith("html:")
        or a["subtitle"]
        or a["source_archive"] != site.base
        or post["date"] >= CUTOFF
        or post["link"] != a["canonical_url"]
        or not same_revision(post, json.loads(a["date_evidence"]))
    ):
        return None
    intro = parts(site, page, post["excerpt"]["rendered"], a)
    if not intro:
        return None
    return combine(site, a, intro, page.url, retrieved)


def combine(site, a, intro, source, retrieved):
    flags = set(a["review_flags"]) - {
        "missing_byline",
        "short",
        "single_paragraph",
        "long",
    }
    byline = a["byline"] or ""
    # Some outlines end with a printed byline already in the story's metadata.
    for author in a["authors"]:
        match = re.search(
            rf"(?:^| )(By {re.escape(author)} • (?:Staff|Contributing) Writer)$",
            intro[-1],
            re.IGNORECASE,
        )
        if match and not byline:
            byline = match[1]
            intro[-1] = intro[-1][: match.start()]
            if not intro[-1]:
                intro.pop()
            flags.add("byline_in_excerpt")
            break
    if not intro:
        return None
    mode = (
        "deck"
        if len(intro) == 1 and "byline_in_excerpt" in flags
        else placement(a, intro)
    )
    flags.add("publisher_excerpt_" + mode)
    body = list(a["paragraphs"])
    subtitle = None
    if mode == "deck":
        subtitle = intro[0]
    elif mode == "split":
        body[0] = intro[0] + " " + body[0]
    else:
        body = intro + body
    return build_record(
        site,
        original=a["original_url"],
        canonical=a["canonical_url"],
        final=a["final_url"],
        title=a["title"],
        subtitle=subtitle,
        byline=byline,
        authors=a["authors"],
        paragraphs=body,
        section=a["section"],
        subsection=a["subsection"] or "",
        labels=a["section_labels"],
        evidence=json.loads(a["date_evidence"]),
        flags=sorted(flags),
        method=a["extraction_method"] + " + wordpress:excerpt." + mode,
        archive=source,
        retrieved=retrieved,
        source_hash=a["source_hash"],
        source_matches=True,
        rights=a["rights_notice"],
        publisher_notes=a.get("publisher_notes") or [],
    )


def remember_letter(store, site, original, post, page, retrieved, snapshot):
    """A missing salutation can hide an otherwise signed letter in the default desk."""
    if post["categories"] != [1] or original["status"] not in {"queued", "excluded"}:
        return
    if (
        original["status"] == "excluded"
        and original["reason"] != "no opinion evidence in publisher archive search"
    ):
        return
    html = post["excerpt"]["rendered"]
    if "editor" not in html.casefold():
        return
    intro = parts(site, page, html)
    if not intro or not GUARDIAN_GREETING.match(intro[0]):
        return
    evidence = {
        "intro": intro,
        "id": post["id"],
        "date": post["date"],
        "modified_gmt": post["modified_gmt"],
        "source": page.url,
        "retrieved": retrieved,
        "sha256": snapshot,
    }
    store.note(site.key, LETTER, post["link"], json.dumps(evidence, sort_keys=True))
    store.db.execute(
        """UPDATE urls SET status='queued',reason='',priority=12,next_at=0
           WHERE id=? AND priority IN (14,18)""",
        (original["id"],),
    )


def letter(store, site, row, page, retrieved):
    """Bind an indexed greeting to a signed continuation from the same revision."""
    if site.key != "ucsd" or row["priority"] != 12:
        return None
    saved = store.db.execute(
        "SELECT detail FROM notes WHERE school=? AND url=? AND category=?",
        (site.key, row["url"], LETTER),
    ).fetchone()
    if not saved:
        return None
    evidence = json.loads(saved[0])
    # The label is provisional. Never save the continuation by itself.
    a = extract(
        site,
        page,
        original=row["url"],
        label="Letters to the Editor",
        retrieved=retrieved,
    )
    if (
        page.url != row["url"]
        or a["canonical_url"] != row["url"]
        or not a["source_matches"]
        # The printed dateline can be the issue day preceding a midnight
        # upload. Compare the two publication clocks and keep both dates.
        or year_month_day(a["canonical_url"]) != evidence["date"][:10]
        or not same_revision(evidence, json.loads(a["date_evidence"]))
        or a["section"] not in {"Opinion", "Uncategorized"}
    ):
        raise ParseError("unverified Guardian letter revision")
    intro = evidence["intro"]
    a.update(
        section="Uncategorized",
        subsection="Letter to the Editor",
        section_labels=["Uncategorized", "Letter to the Editor"],
    )
    a["review_flags"].append("signed_letter_outside_opinion_index")
    if repeated(" ".join(intro), intro, a):
        if not GUARDIAN_GREETING.match(a["paragraphs"][0]):
            raise ParseError("overlapping Guardian letter opening")
        a["review_flags"] = sorted(set(a["review_flags"]))
        a["extraction_status"] = "review"
        combined = a
    else:
        combined = combine(site, a, intro, evidence["source"], retrieved)
    paragraphs = combined["paragraphs"]
    if not guardian_letter_authors(paragraphs, a["published"])[0] and not any(
        re.match(r"^[—–-]\s*\S", p.lstrip("\u00ad")) for p in a["paragraphs"][-4:]
    ):
        raise ParseError("letter salutation without confirmed signature")
    return combined


def save(store, site, row, page, retrieved):
    posts, pages, fp = read_page(site, row, page)
    db = store.db
    if db.execute(
        "SELECT 1 FROM urls WHERE school=? AND kind=? AND series=? AND fingerprint=? AND id!=?",
        (site.key, KIND, row["series"], fp, row["id"]),
    ).fetchone():
        raise ParseError("repeated introductory text index")
    updated = 0
    snapshot = digest(page.body)
    for post in posts:
        original = store.lookup(site.key, post["link"])
        if (
            original
            and original["kind"] == "article"
            and row["series"] == UNCATEGORIZED
        ):
            remember_letter(store, site, original, post, page, retrieved, snapshot)
        if (
            not original
            or original["status"] != "accepted"
            or original["kind"] != "article"
        ):
            continue
        a = store.article(original["article_id"])
        record = supplement(site, page, post, a, retrieved)
        if record:
            store.save_article(record, original["url"])
            store.note(
                site.key,
                "introductory text",
                original["url"],
                f"HTML retrieved {a['retrieved_at']}. Supplement post {post['id']} via {page.url} SHA-256 {snapshot}",
            )
            updated += 1
    if row["page"] < pages:
        index = row["page"] + 1
        store.enqueue(
            site,
            url(site, index, row["series"]),
            kind=KIND,
            series=row["series"],
            page=index,
            priority=row["priority"],
            parent=page.url,
            refresh=True,
        )
    db.execute(
        "UPDATE urls SET status='done',reason=?,fingerprint=? WHERE id=?",
        (
            f"Checked {len(posts)} publisher excerpts, supplemented {updated}",
            fp,
            row["id"],
        ),
    )
    return "done"
