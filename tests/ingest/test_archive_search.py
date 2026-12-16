"""Opinion labels lost in migrations. Synthetic local pages only."""

import json
from dataclasses import replace

import pytest
from test_extract import CONTENT, article

from src.ingest.opinions.crawl import process_page, seed
from src.ingest.opinions.discover import archive_query, archive_query_url
from src.ingest.opinions.extract import Excluded, ParseError, extract
from src.ingest.opinions.http import Page
from src.ingest.opinions.sites import SITES
from src.ingest.opinions.store import Store


def sample(key, body, section="News", title="Support our garden", author=""):
    page = article(
        key,
        contents=body,
        author=author,
        head=f'<meta property="article:section" content="{section}">',
    )
    page.body = page.body.replace(b"Editorial: Support the garden", title.encode())
    return page


def recover(page, key="ucsd"):
    return extract(SITES[key], page, origin="sitemap", label="Archive search")


def test_four_guardian_letters_under_one_heading():
    body = "".join(
        f"<p>Dear Editor,</p>{CONTENT}<p>— {name}</p><p>{status}</p>"
        for name, status in [
            ("Kai Brown", "Senior, Garden College"),
            ("Lee Young", "Junior"),
            ("May Allen", "Alumna"),
            ("Kim Hill", "PhD student, history"),
        ]
    )
    a = recover(sample("ucsd", body))
    assert a["section"] == "News" and a["genre"] == "letter"
    assert a["subsection"] == "Letter to the Editor"
    assert a["authors"] == ["Kai Brown", "Lee Young", "May Allen", "Kim Hill"]
    assert a["author_type"] == "unknown"
    assert a["source_matches"] and a["paragraphs"].count("Dear Editor,") == 4
    assert "author_in_signature" in a["review_flags"]
    assert "signed_letter_outside_opinion_index" in a["review_flags"]
    assert (
        "Archive search" not in a["section_labels"]
        and "Opinion" not in a["section_labels"]
    )


@pytest.mark.parametrize(
    "closing",
    [
        "<p>—Lee Smith</p><p>Junior</p>",
        "<p>&shy;—Lee Smith</p><p>Junior</p>",
        "<p>— Lee Smith Junior, Garden College</p>",
        "<p>Yours sincerely,<br>Lee Smith<br>Junior</p>",
    ],
)
def test_guardian_recorded_account_and_letter_writer(closing):
    page = sample(
        "ucsd",
        "<p>Dear Editor,</p>" + CONTENT + closing,
        "Uncategorized",
        author="Guardian Staff",
    )
    a = recover(page)
    assert a["section"] == "Uncategorized" and a["byline"] == "Guardian Staff"
    assert a["authors"] == ["Lee Smith"] and a["author_type"] == "student"


def test_guest_commentary_heading_sets_genre_and_role():
    a = extract(
        SITES["ucsd"],
        sample(
            "ucsd", CONTENT, "Opinion", title="Guest Commentary: Support our garden"
        ),
    )
    assert a["genre"] == "guest_essay" and a["author_type"] == "guest"


def test_search_phrase_or_generic_staff_byline_is_insufficient():
    page = sample(
        "ucsd",
        CONTENT
        + "<p>Students referred to the editor and the Guardian Editorial Board.</p>",
        author="Guardian Staff",
    )
    with pytest.raises(Excluded, match="no opinion evidence"):
        recover(page)
    with pytest.raises(ParseError, match="signature"):
        recover(sample("ucsd", "<p>Dear Editor,</p>" + CONTENT))
    with pytest.raises(Excluded):
        recover(
            sample(
                "ucsd", "<p>Writing my column about food.</p>" + CONTENT, "Lifestyle"
            )
        )
    a = recover(sample("ucsd", "<p>I am writing this column today.</p>" + CONTENT))
    assert a["genre"] == "column" and a["section"] == "News"


def test_signed_roundtable_requires_an_opinion_editor():
    body = (
        CONTENT
        + "<p>— Ali Lane</p><p>Associate Opinion Editor</p>"
        + CONTENT
        + "<p>— Kim Finch</p><p>Staff Writer</p>"
    )
    a = recover(sample("ucsd", body))
    assert a["section"] == "News" and a["genre"] == "debate"
    assert a["authors"] == ["Ali Lane", "Kim Finch"]
    with pytest.raises(Excluded):
        recover(sample("ucsd", body.replace("Opinion Editor", "News Editor")))


def test_phoenix_voices_requires_published_letter_heading():
    for title, valid in [
        ("An Open Letter to Our Community", True),
        ("University replies to open letter", False),
    ]:
        p = sample("swarthmore", CONTENT, "Voices", title, "School Group")
        if valid:
            a = recover(p, "swarthmore")
            assert a["genre"] == "open_letter" and a["section"] == "Voices"
        else:
            with pytest.raises(Excluded):
                recover(p, "swarthmore")


def test_phoenix_letters_reject_commercial_link_spam():
    links = '<a href="https://example.org/wholesale/">sales</a>' * 12
    with pytest.raises(Excluded, match="commercial link spam"):
        recover(
            sample("swarthmore", f"<p>Sports betting {links}</p>" + CONTENT, "Letters"),
            "swarthmore",
        )
    assert (
        recover(sample("swarthmore", CONTENT, "Letters"), "swarthmore")["genre"]
        == "letter"
    )


def test_category_search_wider_than_primary_desk():
    for key, labels in [
        ("ucsd", ["Editorials", "Letters to the Editor", "Community Statements"]),
        ("swarthmore", ["Letters", "Op-Ed"]),
    ]:
        site = SITES[key]
        for label in labels:
            assert (
                label in site.sections.values()
                and label in site.api_categories.values()
            )
            page = sample(key, CONTENT, label)
            a = extract(site, page, label=label)
            assert a["section"] == label and a["source_matches"]
            assert ("standalone_editorials_category" in a["review_flags"]) == (
                key == "ucsd" and label == "Editorials"
            )


def test_guardian_campus_calendar_needs_matching_images_and_no_prose():
    body = '<img src="images/campus_calendar/one.png"><img src="images/campus_calendar/two.png">'
    site = SITES["ucsd"]

    def fetch(html, title="Week of 4/16-4/22"):
        return extract(site, sample("ucsd", html, "Editorials", title))

    with pytest.raises(Excluded, match="calendar"):
        fetch(body)
    with pytest.raises(ParseError, match="missing or truncated"):
        fetch(body, "A public meeting")
    assert fetch(body + CONTENT)["word_count"]


def test_emerald_unresolved_archive_credit_preserves_written_column():
    credit = (
        '<div class="archive-image"><div class="archive-caption">Alex Kim</div></div>'
    )

    def fetch(html):
        p = article(
            "uoregon",
            contents=html,
            head='<meta property="og:description" content="Alex Kim">',
        )
        p.body = p.body.replace(b"Editorial: Support the garden", b"Kim: Garden")
        return extract(SITES["uoregon"], p)

    with pytest.raises(ParseError, match="archive image credit"):
        fetch(credit)
    assert fetch(credit + CONTENT)["paragraphs"][-2:] == fetch(CONTENT)["paragraphs"]


def test_field_limited_archive_search_pagination_and_closed_dates(tmp_path):
    site = SITES["ucsd"]
    query = "2010 migration"
    url = archive_query_url(site, query)
    other = archive_query_url(site, "post_content/Dear Editor")
    assert "_fields=link%2Cdate%2Ccategories%2Cmodified_gmt" in other
    assert "search=%22Dear+Editor%22" in other and "before=2010-09-01" in url
    with pytest.raises(ValueError):
        archive_query_url(replace(site, access="metadata"), query)
    with pytest.raises(ValueError):
        archive_query_url(site, "other")

    def rows(first, count):
        return [
            {
                "link": site.url(f"/2010/02/17/story-{n}/"),
                "date": "2010-02-17T03:00:00",
                "modified_gmt": "2010-02-18T16:00:00",
                "categories": [7],
            }
            for n in range(first, first + count)
        ]

    headers = {"x-wp-total": "101", "x-wp-totalpages": "2"}
    with Store(tmp_path) as store:
        seed(store, site, 2010, 2026)
        first = store.lookup(site.key, url)
        assert first["kind"] == "archive_query"
        assert (
            process_page(
                store,
                site,
                first,
                Page(url, 200, json.dumps(rows(1, 100)).encode(), headers),
                2010,
                2026,
            )
            == "done"
        )
        article_row = store.lookup(site.key, rows(1, 1)[0]["link"])
        assert (
            article_row["priority"] == 14 and article_row["section"] == "Archive search"
        )
        next_url = archive_query_url(site, query, 2)
        next_row = store.lookup(site.key, next_url)
        assert next_row["page"] == 2 and next_row["series"] == query
        assert (
            process_page(
                store,
                site,
                next_row,
                Page(next_url, 200, json.dumps(rows(101, 1)).encode(), headers),
                2010,
                2026,
            )
            == "done"
        )
    for data in [
        [],
        rows(1, 1),
        rows(1, 50) * 2,
        rows(1, 99) + [{}],
        rows(1, 99) + [rows(100, 1)[0] | {"date": "2011-02-17"}],
    ]:
        with pytest.raises(ParseError):
            archive_query(
                site, Page(url, 200, json.dumps(data).encode(), headers), query, 1
            )


@pytest.mark.parametrize(
    "lines,authors",
    [
        (["BY CASEY MILLER", "President, The Flower Club"], ["CASEY MILLER"]),
        (["By Alex Zhang, President, Associated Students"], ["Alex Zhang"]),
        (["By Gardeners for Change", "Executive Board"], []),
        (["By Ellen Hill", "Department of History"], ["Ellen Hill"]),
        (
            ["ALEX BROWN", "A.S. President", "YASMIN LYNN", "Garden Policy Analyst"],
            ["ALEX BROWN", "YASMIN LYNN"],
        ),
    ],
)
def test_guardian_printed_guest_credits(lines, authors):
    page = sample(
        "ucsd",
        "".join(f"<p>{p}</p>" for p in lines) + CONTENT,
        "Opinion",
        "Guest Commentary: Support a change",
    )
    a = extract(SITES["ucsd"], page)
    assert a["authors"] == authors and a["source_matches"]
    assert lines[-1] in a["byline"] and len(a["paragraphs"]) == 2
    assert a["author_type"] == "guest" and "byline_in_body" in a["review_flags"]


def test_by_preposition_is_not_a_credit_in_a_column():
    page = sample("ucsd", "<p>By Late Spring</p>" + CONTENT, "Opinion")
    a = extract(SITES["ucsd"], page)
    assert not a["authors"] and a["paragraphs"][0] == "By Late Spring"


def test_single_listing_requires_publisher_count_and_identity(tmp_path):
    site = SITES["ucsd"]
    path = "/category/letters-to-the-editor/"
    index = site.url(path)
    link = site.url("/2018/04/17/garden/")
    endpoint = site.url("/wp-json/wp/v2/categories/8091")
    markup = f'''<head><link rel="alternate" type="application/json" href="{endpoint}"></head>
    <article><h2><a class="homeheadline" href="{link}">Our garden</a></h2></article>'''
    with Store(tmp_path) as s:
        seed(s, site, 2010, 2026)
        assert (
            process_page(
                s,
                site,
                s.lookup(site.key, index),
                Page(index, 200, markup.encode(), {}),
                2010,
                2026,
            )
            == "done"
        )
        job = s.lookup(site.key, endpoint)
        assert job["status"] == "queued" and job["kind"] == "category_count"

        def submit_count(**changes):
            data = {
                "id": 8091,
                "count": 1,
                "link": index,
                "name": "Letters to the Editor",
                "taxonomy": "category",
            }
            data.update(changes)
            return process_page(
                s,
                site,
                job,
                Page(endpoint, 200, json.dumps(data).encode(), {}),
                2010,
                2026,
            )

        for bad in (
            {"count": 2},
            {"count": True},
            {"link": site.base},
            {"name": "Sports"},
            {"id": 12},
            {"taxonomy": "tag"},
        ):
            with pytest.raises(ParseError):
                submit_count(**bad)
        assert s.lookup(site.key, index)["reason"].endswith("no pagination evidence")
        assert submit_count() == "done"
        assert s.lookup(site.key, index)["reason"].endswith("matches the listing (1)")
        assert not s.db.execute(
            "SELECT 1 FROM notes WHERE category='pagination' AND url=?", (index,)
        ).fetchone()
        assert s.lookup(site.key, link)["status"] == "queued"


@pytest.mark.parametrize(
    "rel,url",
    [
        ("alternate nofollow", "/wp-json/wp/v2/categories/8"),
        ("alternate", "/wp-json/wp/v2/posts/8"),
        ("alternate", "https://other.invalid/wp-json/wp/v2/categories/8"),
    ],
)
def test_uncorroborated_category_endpoints_do_not_resolve_pagination(rel, url):
    from src.ingest.opinions.discover import listing

    site = SITES["ucsd"]
    markup = f'''<head><link rel="{rel}" type="application/json" href="{url}"></head>
    <article><h2><a class="homeheadline" href="/2018/04/17/garden/">Our garden</a></h2></article>'''
    series = "/category/opinion/"
    found = listing(
        site, Page(site.url(series), 200, markup.encode(), {}), series, 1, "Opinion"
    )
    assert not found.category_url and found.terminal == "no pagination evidence"
