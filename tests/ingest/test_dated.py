"""Search across a gap in two SNworks archives without labeling unrelated articles."""

import json

import pytest
from test_sun import WORDS, story

from src.ingest.opinions.collect import snworks_search as dated
from src.ingest.opinions.papers import sun_archive as sun
from src.ingest.opinions.quality.integrity_checks import integrity
from src.ingest.opinions.collect.crawl_queue import process_page, seed
from src.ingest.opinions.collect.listing_discovery import dated_archive
from src.ingest.opinions.parsing.article_extraction import Excluded, ParseError, extract
from src.ingest.opinions.collect.publisher_client import Page
from src.ingest.opinions.config.newspaper_sites import SITES
from src.ingest.opinions.storage.progress_store import Store


@pytest.mark.parametrize(
    "school,year,total",
    [
        ("dartmouth", 2013, 10),
        ("upenn", 2010, 12),
        ("upenn", 2011, 9),
        ("upenn", 2026, 0),
        ("brown", 2010, 0),
        ("harvard", 2010, 0),
    ],
)
def test_explicit_windows_only(tmp_path, school, year, total):
    with Store(tmp_path) as s:
        seed(s, SITES[school], year, year)
        windows = s.db.execute(
            "SELECT url,series FROM urls WHERE kind='dated_search'"
        ).fetchall()
        assert len(windows) == total
        for url, month in windows:
            assert url == dated.search_url(SITES[school], month, 1)
            assert url.endswith("page=1&per_page=60")
            assert ("ts_month=" in url) == (school == "dartmouth")


def results(school, title, body, clock):
    site = SITES[school]
    start, end = (
        ("20130401", "20130501")
        if school == "dartmouth"
        else ("2010-01-01", "2010-02-01")
    )
    month = "2013-04" if school == "dartmouth" else "2010-01"
    article_url = site.url(f"/article/{month.replace('-', '/')}/design")
    markup = f"""<div class="search-results"><p class="copy">1 item found for your search</p>
    <article><h4><a href="{article_url}">{title}</a></h4>
      <div class="smaller"><em>({clock})</em></div>
      <p>{body}</p>
    </article>
    <div class="pagination"><span class="active">1</span>
      <a href="/search?type=article&order=date&direction=desc&begin={start}&end={end}&page=1&per_page=60">Last »</a>
    </div></div>"""
    return Page(dated.search_url(site, month), 200, markup.encode(), {})


def test_day_bounds_paging_and_desk_leads():
    site = SITES["dartmouth"]
    month = "2013-04"
    page = results(site.key, "Campus event", "Spring race at noon.", "04/03/13 10:15am")
    [link] = dated_archive(site, page, month, 1).links
    assert link.exclusion == sun.NO_EVIDENCE
    page.body = page.body.replace(b"Campus event", b"Brown: Where to next?")
    [link] = dated_archive(site, page, month, 1).links
    assert not link.exclusion and not link.published and not link.search_clock
    with pytest.raises(ParseError, match="cap"):
        dated_archive(
            site,
            Page(page.url, 200, page.body.replace(b"1 item", b"1000 items"), {}),
            month,
            1,
        )
    with pytest.raises(ParseError, match="date scope"):
        dated_archive(
            site,
            Page(
                page.url, 200, page.body.replace(b"end=20130501", b"end=20130502"), {}
            ),
            month,
            1,
        )
    with pytest.raises(ParseError, match="misdated"):
        dated_archive(
            site,
            Page(page.url, 200, page.body.replace(b"04/03/13", b"05/01/13"), {}),
            month,
            1,
        )


def dartmouth(title, author, opening="", tags=("",)):
    site = SITES["dartmouth"]
    page = story(title, opening + WORDS, tags, site.key, author)
    page.url = site.url("/article/2013/04/design")
    page.body = page.body.replace(b"2012-02-23", b"2013-04-30")
    return extract(site, page, label=sun.SEARCH_LABEL, origin="sitemap")


@pytest.mark.parametrize(
    "title,author,opening,kind,flag",
    [
        (
            "Verbum Ultimum: Heading",
            "The Dartmouth Editorial Board",
            "",
            "editorial",
            "signed_by_editorial_board",
        ),
        ("Lee: A campus plan", "Alex Lee", "", "column", "signed_column"),
        (
            "Vox Clamantis: A response",
            "Alex Chen",
            "To the Editor: ",
            "letter",
            "letter_salutation_and_headline",
        ),
    ],
)
def test_migrated_homepage_formats(title, author, opening, kind, flag):
    a = dartmouth(title, author, opening)
    assert a["section"] == "homepage" and a["genre"] == kind
    assert flag in a["review_flags"] and sun.SEARCH_LABEL not in a["section_labels"]


@pytest.mark.parametrize(
    "title,author,opening,tags",
    [
        ("TTLG: A campus plan", "Alex Lee", "", ("",)),
        ("Lee: A campus plan", "Alex Lee", "", ("Sports",)),
        ("Lee: A campus plan", "Alex Lee", "mirror@thedartmouth.com ", ("",)),
        ("Lee: A campus plan", "Alex Cole", "", ("",)),
        ("Verbum Ultimum: Heading", "Alex Lee", "", ("",)),
        ("Vox Clamantis: A response", "Alex Lee", "", ("",)),
    ],
)
def test_competing_desks_and_unconfirmed_names(title, author, opening, tags):
    with pytest.raises(Excluded):
        dartmouth(title, author, opening, tags)


def penn_item(title, tags, author):
    page = story(title, WORDS, tags, "upenn", author)
    page.body += b"<footer>Copyright 2010 Test publisher. All rights reserved.</footer>"
    return page


@pytest.mark.parametrize(
    "clock,headline,expected",
    [
        ("01/21/10 11:00am", "Your Voice | Support", "2010-01-21"),
        ("01/21/10 11:00am", "Your Voice | Different title", "2010-01"),
        ("01/21/10 11:01am", "Your Voice | Support", "2010-01"),
        ("01/21/10 12:01am", "Your Voice | Support", "2010-01"),
    ],
)
def test_penn_search_is_not_a_dateline_on_its_own(tmp_path, clock, headline, expected):
    site = SITES["upenn"]
    page = results(site.key, headline, "A letter.", clock)
    created = (
        "2010-01-20T19:01:00-05:00"
        if clock.endswith("12:01am")
        else "2010-01-21T06:00:19-05:00"
    )
    item = penn_item("Your Voice | Support", ("Letters to the Editor",), "Alex Lee")
    item.url = site.url("/article/2010/01/design")
    item.body = item.body.replace(
        b'"datePublished": "2012-02-23"', f'"dateCreated": "{created}"'.encode()
    )
    with Store(tmp_path) as s:
        seed(s, site, 2010, 2010)
        r = s.lookup(site.key, page.url)
        assert process_page(s, site, r, page, 2010, 2026) == "done"
        row = s.lookup(site.key, item.url)
        assert row["priority"] == 14
        assert process_page(s, site, row, item, 2010, 2026) == "accepted"
        a = s.article(s.lookup(site.key, item.url)["article_id"])
        assert a["published"] == expected
        assert ("search_clock" in json.loads(a["date_evidence"])) == (
            len(expected) == 10
        )
        assert sun.SEARCH_LABEL not in a["section_labels"]
        integrity(a)


@pytest.mark.parametrize(
    "title,tags,author,kind,role",
    [
        (
            "An essay | What now?",
            ("Guest Opinion Columns",),
            "Alex Lee",
            "guest_essay",
            "guest",
        ),
        (
            "Editorial | Support",
            ("staff-editorials",),
            "Opinion Board",
            "editorial",
            "editorial_board",
        ),
    ],
)
def test_penn_hidden_categories(title, tags, author, kind, role):
    a = extract(
        SITES["upenn"],
        penn_item(title, tags, author),
        label=sun.SEARCH_LABEL,
        origin="sitemap",
    )
    assert (a["genre"], a["author_type"]) == (kind, role)


@pytest.mark.parametrize(
    "series",
    [
        "/section/opinion-columns",
        "/section/columns",
        "/section/guest-columns",
        "/section/staff-editorials",
    ],
)
def test_penn_large_section_refuses_truncation_or_page_size_reset(tmp_path, series):
    from src.ingest.opinions.collect.listing_discovery import listing

    site = SITES["upenn"]
    root = site.url(f"{series}?page=1&per_page=60")
    with Store(tmp_path) as s:
        previous = site.url(f"{series}?page=2&per_page=20")
        with s.change():
            s.enqueue(site, previous, kind="listing", series=series, page=2)
        seed(s, site, 2010, 2026)
        assert s.lookup(site.key, root)["section"] == site.sections[series]
        assert s.lookup(site.key, previous)["reason"] == "superseded listing page size"
    cards = "".join(
        f'<article><h2 class="headline"><a href="/article/2010/01/c-{n}">A</a></h2></article>'
        for n in range(60)
    )
    next_url = site.url(f"{series}?page=2&per_page=60")
    html = cards + f'<a href="{next_url}">Next</a>'
    page = Page(root, 200, html.encode(), {})
    result = listing(site, page, series, 1, "Opinion Columns")
    assert result.next_url == next_url and len(result.links) == 60
    for bad in [
        html.replace("c-57", "c-56"),
        html.replace("per_page=60", "per_page=20"),
    ]:
        with pytest.raises(ParseError, match="changed page size"):
            listing(
                site, Page(root, 200, bad.encode(), {}), series, 1, "Opinion Columns"
            )
