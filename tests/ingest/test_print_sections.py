"""Only independently matched web articles may use an issue's printed section."""

import json
from dataclasses import replace

import pytest
from test_extract import article

from src.ingest.opinions.archives.dpla_catalog import CATEGORY
from src.ingest.opinions.quality.integrity_checks import duplicate_index, integrity
from src.ingest.opinions.collect.crawl_queue import process_page
from src.ingest.opinions.parsing.article_extraction import Excluded, ParseError
from src.ingest.opinions.papers.guardian_print_sections import (
    CONTINUATION,
    LATER_WEB_DATE,
    PLACEMENT,
    PROOF,
    TITLE_ONLY,
    from_print,
    match_page,
    tokens,
)
from src.ingest.opinions.config.newspaper_sites import SITES
from src.ingest.opinions.storage.progress_store import Store, digest

SITE = SITES["ucsd"]
ISSUE = "https://library.ucsd.edu/dc/object/bb12345678"
TITLE = "A practical plan for our campus garden"
TEXT = (
    "The garden might make a tangible difference next year. "
    "We have heard from faculty about the basic needs and from students about "
    "the need for a community space close to the library. Our group is ready "
    "to begin planting after the spring break."
)
DATE = "2018-04-17"
CHECKED = "2026-12-16T06:00:00+00:00"


def web_page(desk):
    data = json.dumps(
        {"@type": "NewsArticle", "articleSection": desk, "headline": TITLE}
    )
    page = article(
        "ucsd",
        author="",
        head=f'<script type="application/ld+json">{data}</script>',
        contents=f"<p>{TEXT}</p>",
    )
    page.body = page.body.replace(b"Editorial: Support the garden", TITLE.encode())
    return page


def result(body=TEXT, large=True, heading=TITLE):
    return match_page(
        issue=ISSUE,
        document=ISSUE + "/_1.pdf",
        document_sha256=digest("file"),
        checked=CHECKED,
        day=DATE,
        page=4,
        heading="opinion",
        top_fraction=0.05,
        type_size=52,
        words=tokens(heading + " " + TEXT + " Other material"),
        large_words=tokens(TITLE) if large else [],
        title=TITLE,
        body=body,
    )


def stage(store, page, *, conflict=False, issue_date=DATE):
    with store.change():
        store.enqueue(SITE, page.url, section="Archive search", priority=14)
        store.note(
            "ucsd",
            CATEGORY,
            ISSUE,
            json.dumps({"catalog_date": issue_date, "date_conflict": conflict}),
        )
    return store.lookup("ucsd", page.url)


@pytest.mark.parametrize(("desk", "body"), [("Uncategorized", TEXT), ("Lifestyle", "")])
def test_matching_article_keeps_original_desk_and_web_content(tmp_path, desk, body):
    page = web_page(desk)
    with Store(tmp_path) as store:
        row = stage(store, page)
        with pytest.raises(Excluded):
            process_page(store, SITE, row, page, 2010, 2026)
        with store.change():
            a = from_print(store, SITE, row, page, CHECKED, placement=result(body))
        assert a["section"] == desk and a["section_labels"] == [desk, "Opinion"]
        assert a["subsection"] == "Opinion" and a["genre"] == "opinion"
        assert a["body"] == TEXT and a["source_hash"] == digest(page.body)
        assert PROOF in a["review_flags"]
        assert (TITLE_ONLY in a["review_flags"]) == (not body)
        integrity(a)
        saved = store.db.execute(
            "SELECT detail FROM notes WHERE category=?", (PLACEMENT,)
        ).fetchone()[0]
        assert (
            TITLE not in saved and TEXT not in saved and "Other material" not in saved
        )
    with Store(tmp_path) as store:
        row = store.lookup("ucsd", page.url)
        assert (
            process_page(store, SITE, row, page, 2010, 2026, retrieved=CHECKED)
            == "accepted"
        )
        duplicate_index(store)
        with store.change() as db:
            db.execute("DELETE FROM notes WHERE category=?", (PLACEMENT,))
        with pytest.raises(ValueError, match="Missing print placement"):
            duplicate_index(store)


@pytest.mark.parametrize(
    "change",
    [
        {"heading": "news"},
        {"top_fraction": 0.23},
        {"type_size": 6},
        {"page": 0},
        {"document": ISSUE + "/unrelated.pdf"},
        {"day": "2018-04-18"},
        {"matching_shingles": 3},
        {"title_sha256": digest("Different story")},
        {"issue": ISSUE + "1"},
        {"web_shingles": 60, "matching_shingles": 40},
    ],
)
def test_rejects_mismatched_page_title_or_prose(tmp_path, change):
    page = web_page("Uncategorized")
    with Store(tmp_path) as store:
        row = stage(store, page)
        with pytest.raises(ParseError), store.change():
            from_print(
                store, SITE, row, page, CHECKED, placement=replace(result(), **change)
            )
        assert from_print(store, SITE, row, page, CHECKED) is None


def test_shorter_three_word_heading_needs_matching_display_type(tmp_path):
    page = web_page("Uncategorized")
    title = "Community Garden Project"
    page.body = page.body.replace(TITLE.encode(), title.encode())
    proof = replace(result(""), title_sha256=digest("".join(tokens(title))))
    with Store(tmp_path) as store:
        row = stage(store, page)
        with pytest.raises(ParseError, match="weak"), store.change():
            from_print(
                store,
                SITE,
                row,
                page,
                CHECKED,
                placement=replace(proof, prominent_title=False),
            )
        with store.change():
            a = from_print(store, SITE, row, page, CHECKED, placement=proof)
        assert a["title"] == title and TITLE_ONLY in a["review_flags"]


def test_print_jump_needs_an_opinion_opening_and_a_substantial_later_match(tmp_path):
    text = " ".join(f"word{i}" for i in range(160))
    words = tokens(text)
    proof = match_page(
        issue=ISSUE,
        document=ISSUE + "/_1.pdf",
        document_sha256=digest("file"),
        checked=CHECKED,
        day=DATE,
        page=4,
        heading="opinion",
        top_fraction=0.03,
        type_size=52,
        words=tokens(TITLE) + words[:52],
        large_words=tokens(TITLE),
        title=TITLE,
        body=text,
        continuation_page=10,
        continuation_words=words[52:],
    )
    assert proof.matching_shingles == 46 and proof.continuation_shingles == 102
    page = web_page("Uncategorized")
    page.body = page.body.replace(TEXT.encode(), text.encode())
    with Store(tmp_path) as store:
        row = stage(store, page)
        for change in (
            {"prominent_title": False},
            {"continuation_page": 4},
            {"continuation_shingles": 50},
            {"matching_shingles": 10},
            {"continuation_shingles": 155},
        ):
            with pytest.raises(ParseError, match="weak"), store.change():
                from_print(
                    store, SITE, row, page, CHECKED, placement=replace(proof, **change)
                )
        with store.change():
            a = from_print(store, SITE, row, page, CHECKED, placement=proof)
        assert a["body"] == text and CONTINUATION in a["review_flags"]
        assert (
            process_page(store, SITE, row, page, 2010, 2026, retrieved=CHECKED)
            == "accepted"
        )
        duplicate_index(store)


def test_earlier_print_issue_never_replaces_the_publication_date(tmp_path):
    web = web_page("Uncategorized")
    text = " ".join(f"term{i}" for i in range(155))
    web.body = web.body.replace(TEXT.encode(), text.encode())
    issue_day = "2018-04-16"
    proof = match_page(
        issue=ISSUE,
        document=ISSUE + "/_1.pdf",
        document_sha256=digest("file"),
        checked=CHECKED,
        day=issue_day,
        web_day=DATE,
        page=4,
        heading="opinion",
        top_fraction=0.05,
        type_size=52,
        words=tokens(TITLE + " " + text),
        large_words=tokens(TITLE),
        title=TITLE,
        body=text,
    )
    with Store(tmp_path) as store:
        row = stage(store, web, issue_date=issue_day)
        for change in (
            {"web_day": ""},
            {"web_day": "2018-04-18"},
            {"prominent_title": False},
            {"matching_shingles": 110},
            {"web_shingles": 0, "matching_shingles": 0},
        ):
            with pytest.raises(ParseError), store.change():
                from_print(
                    store, SITE, row, web, CHECKED, placement=replace(proof, **change)
                )
        with store.change():
            a = from_print(store, SITE, row, web, CHECKED, placement=proof)
        assert a["published"] == DATE and LATER_WEB_DATE in a["review_flags"]
        assert (
            process_page(store, SITE, row, web, 2010, 2026, retrieved=CHECKED)
            == "accepted"
        )
        duplicate_index(store)


def test_print_recognition_does_not_override_desks_or_stale_copies(tmp_path):
    page = web_page("Lifestyle")
    assert result(heading="A different headline") is None
    with Store(tmp_path) as store:
        row = stage(store, page)
        with pytest.raises(ParseError, match="weak"), store.change():
            from_print(
                store, SITE, row, page, CHECKED, placement=result("", large=False)
            )
        with store.change():
            from_print(store, SITE, row, page, CHECKED, placement=result())
        changed = replace(
            page, body=page.body.replace(b"spring break", b"summer break")
        )
        with pytest.raises(ParseError, match="review after web changes"):
            from_print(store, SITE, row, changed, CHECKED)
        with pytest.raises(ParseError, match="inconsistent"):
            from_print(
                store, SITE, row, web_page("Sports"), CHECKED, placement=result()
            )
        stage(store, page, conflict=True)
        with pytest.raises(ParseError, match="unverified"):
            from_print(store, SITE, row, page, CHECKED)


def test_short_title_uses_a_dominant_prose_match_and_no_assumed_headline(tmp_path):
    from src.ingest.opinions.papers.guardian_print_sections import TEXT_ONLY, validate_placement

    title = "Open Late"
    text = " ".join(f"token{i}" for i in range(360))
    proof = match_page(
        issue=ISSUE,
        document=ISSUE + "/_1.pdf",
        document_sha256=digest("source"),
        checked=CHECKED,
        day=DATE,
        page=4,
        heading="opinion",
        top_fraction=0.05,
        type_size=44,
        words=tokens(text)[:270],
        large_words=[],
        title=title,
        body=text,
        other_page_max=33,
    )
    assert proof.matching_shingles == 264 and proof.web_shingles == 354
    page = web_page("Uncategorized")
    page.body = page.body.replace(TEXT.encode(), text.encode()).replace(
        TITLE.encode(), title.encode()
    )
    with Store(tmp_path) as store:
        row = stage(store, page)
        for ch in (
            {"other_page_max": None},
            {"other_page_max": 88},
            {"matching_shingles": 199},
            {"prominent_title": True},
            {"type_size": 12},
            {"web_day": DATE},
        ):
            with pytest.raises(ParseError), store.change():
                from_print(
                    store, SITE, row, page, CHECKED, placement=replace(proof, **ch)
                )
        with store.change():
            a = from_print(store, SITE, row, page, CHECKED, placement=proof)
        validate_placement(store.db, a)
        assert TEXT_ONLY in a["review_flags"] and a["body"] == text
        a["review_flags"].remove(TEXT_ONLY)
        with pytest.raises(ValueError):
            validate_placement(store.db, a)


def test_split_prose_needs_matching_headers_on_adjacent_pages(tmp_path):
    title = "Our Shared Space"
    text = " ".join(f"token{i}" for i in range(600))
    words = tokens(text)
    proof = match_page(
        issue=ISSUE,
        document=ISSUE + "/_1.pdf",
        document_sha256=digest("source"),
        checked=CHECKED,
        day=DATE,
        page=4,
        heading="opinion",
        top_fraction=0.04,
        type_size=44,
        words=tokens(title) + words[:240],
        large_words=tokens(title),
        title=title,
        body=text,
        continuation_page=5,
        continuation_words=words[320:],
        continuation_header=("opinion", 0.04, 10),
    )
    assert proof.matching_shingles == 234 and proof.continuation_shingles == 274
    page = web_page("Uncategorized")
    page.body = page.body.replace(TEXT.encode(), text.encode()).replace(
        TITLE.encode(), title.encode()
    )
    with Store(tmp_path) as store:
        row = stage(store, page)
        for ch in (
            {"continuation_heading": "news"},
            {"continuation_top": 0.20},
            {"continuation_size": 6},
            {"continuation_page": 8},
            {"prominent_title": False},
            {"continuation_shingles": 192},
            {"matching_shingles": 83},
        ):
            with pytest.raises(ParseError, match="weak"), store.change():
                from_print(
                    store, SITE, row, page, CHECKED, placement=replace(proof, **ch)
                )
        with store.change():
            a = from_print(store, SITE, row, page, CHECKED, placement=proof)
        assert CONTINUATION in a["review_flags"] and a["body"] == text
