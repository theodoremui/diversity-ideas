"""Publisher-sourced completions should survive a restart and reject mismatched posts."""

import json
from unittest.mock import patch

import pytest
from test_extract import END, START, article

from src.ingest.opinions.quality.integrity_checks import check_frontier
from src.ingest.opinions.collect.crawl_queue import process_page
from src.ingest.opinions.parsing.article_extraction import ParseError
from src.ingest.opinions.collect.publisher_client import Page
from src.ingest.opinions.config.newspaper_sites import SITES
from src.ingest.opinions.storage.progress_store import Store


def submit(s, site, page):
    row = s.lookup(site.key, page.url)
    if not row:
        with s.change():
            s.enqueue(site, page.url, priority=10)
        row = s.lookup(site.key, page.url)
    return process_page(s, site, row, page, 2010, 2026)


def pending(s, kind):
    return s.db.execute(
        "SELECT url FROM urls WHERE status='queued' AND kind=?", (kind,)
    ).fetchone()[0]


def test_multipart_post_must_match_menu_and_first_section_after_restart(tmp_path):
    site = SITES["ucr"]
    main = article(
        "ucr",
        head='<link rel="alternate" href="/wp-json/wp/v2/posts/1234">',
        contents=f"""<div class="td-smart-list-dropdown-wrap"><div class="td-smart-list-container">
        <select><option value="/1234/garden/">1 - First</option>
        <option value="/1234/garden/2/">2 - Second</option></select></div></div>
        <h3>First</h3><p>{START}</p>""",
    )
    with Store(tmp_path) as s:
        assert submit(s, site, main) == "done"
        assert not s.db.execute("SELECT 1 FROM articles").fetchone()
        assert s.lookup(site.key, main.url)["status"] == "failed"
        check_frontier(s)
    with Store(tmp_path) as s:
        url = pending(s, "complete_post")

        def complete(*, heading="Second", first=START, protected=False):
            data = {
                "id": 1234,
                "link": main.url,
                "date": "2018-04-17T10:00:00",
                "categories": [4],
                "content": {
                    "rendered": f"<h3>First</h3><p>{first}</p><h3>{heading}</h3><p>{END}</p>",
                    "protected": protected,
                },
            }
            return Page(url, 200, json.dumps(data).encode(), {})

        for invalid in (
            complete(heading="News"),
            complete(first="Mismatched"),
            complete(protected=True),
        ):
            with pytest.raises(ParseError):
                submit(s, site, invalid)
        assert submit(s, site, complete()) == "done"
        a = s.article(s.lookup(site.key, main.url)["article_id"])
        assert a["paragraphs"] == ["First", START, "Second", END]
        assert a["source_matches"] and a["source_archive"] == url
        assert s.lookup(site.key, main.url + "2/")["status"] == "excluded"
        assert not s.db.execute("SELECT 1 FROM incomplete_articles").fetchone()
        check_frontier(s)


def test_match_attached_letter_by_id_date_heading_and_signatures(tmp_path):
    site = SITES["ucsd"]
    intro = "This letter to the editor by Robin Lee and Pat Test discusses a garden."
    main = article(
        "ucsd",
        author="Guest Writer",
        head='<link rel="alternate" href="/wp-json/wp/v2/posts/52">',
        contents=f'<p>{intro}</p><p class="wp-block-pdfemb-pdf-embedder-viewer"></p>',
    )
    main.body = main.body.replace(
        b'class="storycontent"', b'id="sno-story-body-content"'
    ).replace(b"Editorial: Support", b"Submission: Support")
    with Store(tmp_path) as s:
        submit(s, site, main)
        index = pending(s, "document_list")
        assert "parent=52" in index
        pdf = site.url("/wp-content/uploads/2018/04/response.pdf")

        def response(date, count):
            data = [{"source_url": pdf, "mime_type": "application/pdf", "date": date}]
            return Page(
                index, 200, json.dumps(data).encode(), {"x-wp-total": str(count)}
            )

        for invalid in (response("2018-04-01", 1), response("2018-04-17", 2)):
            with pytest.raises(ParseError, match="unique dated"):
                submit(s, site, invalid)
        submit(s, site, response("2018-04-17", 1))
        assert pending(s, "letter_pdf") == pdf
        assert not s.db.execute("SELECT 1 FROM articles").fetchone()
        attachment = Page(pdf, 200, b"%PDF-1.5", {})
        body = f"Support the garden\n\n{START * 15}\n\n{END}\n\nSincerely,\n\nRobin Lee\nDean\n\nPat Test\nProfessor"
        for bad in (
            body.replace("garden", "market"),
            body.replace("Pat Test", "Another Person"),
        ):
            with (
                patch("src.ingest.opinions.collect.supplement_sources.tool", return_value=bad),
                pytest.raises(ParseError),
            ):
                submit(s, site, attachment)
        with patch("src.ingest.opinions.collect.supplement_sources.tool", return_value=body):
            submit(s, site, attachment)
        a = s.article(s.lookup(site.key, main.url)["article_id"])
        assert a["genre"] == "letter" and a["source_archive"] == pdf
        assert a["authors"] == ["Robin Lee", "Pat Test"]
        assert a["source_matches"] and intro not in a["body"]
        assert a["publisher_notes"] == [intro]
        assert not list((s.root / "staging").iterdir())
        check_frontier(s)
