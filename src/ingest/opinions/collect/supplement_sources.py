"""Complete a paginated post or an embedded letter using a matching publisher source.

The primary URL stays unresolved until the supplemental job verifies the complete
text. Both jobs use the normal persisted queue, robots checks and request budget.
"""

import json
import re
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from ..parsing.article_extraction import (
    ParseError,
    build_record,
    clean,
    paragraphs_from,
    source_check,
    text,
)
from ..archives.clipping_recovery import tool
from ..storage.progress_store import digest, pack, space, unpack

KINDS = {"complete_post", "document_list", "letter_pdf"}


def enqueue_supplement(store, site, row, page, article):
    guide = site.key == "ucr" and b"td-smart-list-dropdown-wrap" in page.body
    embedded = (
        site.key == "ucsd"
        and b"wp-block-pdfemb-pdf-embedder-viewer" in page.body
        and article["word_count"] < 100
    )
    if not (guide or embedded):
        return False
    soup = BeautifulSoup(page.body, "lxml", from_encoding="utf-8")
    menu = soup.select_one("article .td-post-content .td-smart-list-container select")
    viewer = soup.select_one(
        "#sno-story-body-content .wp-block-pdfemb-pdf-embedder-viewer"
    )
    if (guide and not menu) or (embedded and not viewer):
        return False
    if site.access != "full" or page.forbids("nofollow", soup):
        raise ParseError("publisher nofollow directive")
    endpoints = {
        target
        for link in soup.select('link[rel~="alternate"][href]')
        if "nofollow" not in link.get("rel", [])
        and (target := site.url(link["href"], page.url))
        and re.fullmatch(r"/wp-json/wp/v2/posts/\d+", urlsplit(target).path)
        and not urlsplit(target).query
    }
    if len(endpoints) != 1:
        raise ParseError("incomplete post without a unique publisher endpoint")
    endpoint = endpoints.pop()
    post_id = int(endpoint.rsplit("/", 1)[1])
    context = {"article": article, "post_id": post_id}
    if guide:
        options = menu.select("option[value]")
        headings = [text(o).partition(" - ")[2] for o in options]
        urls = [site.url(o["value"], page.url) for o in options]
        if (
            not 2 <= len(options) <= 100
            or not all(headings)
            or urls
            != [page.url] + [f"{page.url}{n}/" for n in range(2, len(options) + 1)]
            or not urlsplit(page.url).path.startswith(f"/{post_id}/")
        ):
            raise ParseError("unrecognized multipart publisher menu")
        context.update(headings=headings, parts=urls[1:])
        target = endpoint + "?_fields=id,link,content,date,modified_gmt,categories"
        kind = "complete_post"
    else:
        if (
            not article["paragraphs"][0]
            .lower()
            .startswith("this letter to the editor by ")
        ):
            raise ParseError("embedded document requires review")
        target = (
            site.base + f"/wp-json/wp/v2/media?parent={post_id}"
            "&mime_type=application/pdf&_fields=id,source_url,date,media_type,mime_type"
        )
        kind = "document_list"
    store.enqueue(
        site,
        target,
        kind=kind,
        series=row["url"],
        parent=page.url,
        priority=9,
        refresh=True,
    )
    db = store.db
    db.execute(
        "INSERT OR REPLACE INTO incomplete_articles VALUES(?,?,?)",
        (site.key, row["url"], pack(context)),
    )
    db.execute(
        """UPDATE urls SET status=CASE WHEN article_id IS NULL THEN 'failed' ELSE 'accepted' END,
               reason='incomplete article awaiting publisher supplement' WHERE id=?""",
        (row["id"],),
    )
    return True


def json_payload(page):
    try:
        return json.loads(page.body)
    except (ValueError, TypeError) as exc:
        raise ParseError("invalid supplemental response") from exc


def attached_pdf(site, page, article):
    data = json_payload(page)
    if (
        page.forbids("nofollow")
        or page.headers.get("x-wp-total") != "1"
        or not isinstance(data, list)
        or len(data) != 1
        or not isinstance(data[0], dict)
        or data[0].get("mime_type") != "application/pdf"
        or not isinstance(data[0].get("source_url"), str)
        or str(data[0].get("date", ""))[:10] != article["published"]
    ):
        raise ParseError("no unique dated letter attachment")
    url = site.url(data[0]["source_url"])
    if not url or not re.fullmatch(
        r"/wp-content/uploads/\d{4}/\d{2}/[^/]+\.pdf", urlsplit(url).path, re.IGNORECASE
    ):
        raise ParseError("unrecognized publisher attachment URL")
    return url


def complete_post(site, page, context):
    """Require all the menu headings in order and the entire first section."""
    a = context["article"]
    data = json_payload(page)
    if (
        not isinstance(data, dict)
        or data.get("id") != context["post_id"]
        or data.get("link") != a["canonical_url"]
        or str(data.get("date", ""))[:10] != a["published"]
        or not isinstance(data.get("categories"), list)
        or not all(isinstance(c, int) for c in data["categories"])
        or not set(data["categories"]).intersection(site.api_categories)
        or not isinstance(data.get("content"), dict)
        or data["content"].get("protected") is not False
        or not isinstance(data["content"].get("rendered"), str)
    ):
        raise ParseError("publisher post does not match multipart article")
    soup = BeautifulSoup(data["content"]["rendered"], "lxml")
    if (
        not soup.body
        or page.forbids("noarchive", soup)
        or [text(h) for h in soup.select("h3") if text(h)] != context["headings"]
    ):
        raise ParseError("multipart headings or access changed")
    visible = soup.body.get_text()
    paragraphs = paragraphs_from([soup.body], site)
    n = len(a["paragraphs"])
    if (
        paragraphs[:n] != a["paragraphs"]
        or len(paragraphs) <= n
        or not all(h in paragraphs for h in context["headings"])
    ):
        raise ParseError("incomplete multipart article")
    return paragraphs, visible


def letter_text(store, page, a):
    """Extract a single published letter. Match its title and signed names to the introduction."""
    if not page.body.startswith(b"%PDF-"):
        raise ParseError("letter attachment is not a PDF")
    space(store.root, temporary=len(page.body) + 8 * 1024**2)
    staging = store.root / "staging"
    staging.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=staging, prefix="letter-") as folder:
        path = Path(folder) / "letter.pdf"
        path.write_bytes(page.body)
        try:
            raw = tool(
                "pdftotext", "-f", "1", "-l", "10", "-layout", "-nopgbrk", path, "-"
            )
        except RuntimeError as exc:
            raise ParseError("Poppler needed to verify publisher letter") from exc
    parts = [
        p.strip()
        for p in re.split(r"\n[ \t]*\n+|\n(?=[ \t]*(?:•|o) )", raw)
        if p.strip()
    ]
    heading = re.sub(r"^Submission:\s*", "", a["title"], flags=re.IGNORECASE)
    if (
        len(parts) < 6
        or clean(parts[0]) != heading
        or "\ufffd" in raw
        or len(raw.split()) < 100
        or parts[-3].casefold() != "sincerely,"
    ):
        raise ParseError("unverified letter heading or closing")
    authors = [p.splitlines()[0].strip() for p in parts[-2:]]
    if not all(
        2 <= len(name.split()) <= 6 and name in a["paragraphs"][0] for name in authors
    ):
        raise ParseError("letter signatures disagree with the publisher introduction")
    a["authors"] = authors
    a["publisher_notes"] = [*a["paragraphs"], *a.get("publisher_notes", [])]
    a["subsection"] = "Letter to the Editor"
    a["section_labels"] = list(dict.fromkeys([*a["section_labels"], a["subsection"]]))
    return [clean(p) for p in parts[1:]], raw


def save_supplement(store, site, row, page, retrieved):
    db = store.db
    key = (site.key, row["series"])
    saved = db.execute(
        "SELECT data FROM incomplete_articles WHERE school=? AND url=?", key
    ).fetchone()
    if not saved or page.url != row["url"] or page.forbids("noarchive"):
        raise ParseError("missing, redirected or restricted supplement")
    context = unpack(saved[0])
    a = context["article"]
    if row["kind"] == "document_list":
        href = attached_pdf(site, page, a)
        store.enqueue(
            site,
            href,
            kind="letter_pdf",
            series=row["series"],
            parent=page.url,
            priority=9,
            refresh=True,
        )
    else:
        if row["kind"] == "complete_post":
            paragraphs, visible = complete_post(site, page, context)
            method = "wordpress:multipart"
            for part in context["parts"]:
                store.enqueue(
                    site,
                    part,
                    kind="part",
                    parent=a["final_url"],
                    exclusion="included in complete publisher post",
                )
        else:
            paragraphs, visible = letter_text(store, page, a)
            method = "pdf_text:publisher_letter"
        if not source_check("".join(clean(visible).split()), paragraphs):
            raise ParseError("supplement paragraphs failed source comparison")
        result = build_record(
            site,
            original=a["original_url"],
            canonical=a["canonical_url"],
            final=a["final_url"],
            title=a["title"],
            subtitle=a["subtitle"],
            byline=a["byline"] or "",
            authors=a["authors"],
            paragraphs=paragraphs,
            section=a["section"],
            subsection=a["subsection"] or "",
            labels=a["section_labels"],
            evidence=json.loads(a["date_evidence"]),
            flags=["publisher_supplement"],
            method=method,
            archive=page.url,
            retrieved=retrieved,
            source_hash=digest(page.body),
            source_matches=True,
            rights=a["rights_notice"],
            publisher_notes=a.get("publisher_notes", []),
        )
        store.save_article(result, row["series"])
        store.note(
            site.key,
            "supplement source",
            row["series"],
            f"Article header SHA-256 {a['source_hash']}. Complete text from {page.url}",
        )
        db.execute("DELETE FROM incomplete_articles WHERE school=? AND url=?", key)
    db.execute(
        "UPDATE urls SET status='done',reason='matched publisher supplement' WHERE id=?",
        (row["id"],),
    )
    return "done"
