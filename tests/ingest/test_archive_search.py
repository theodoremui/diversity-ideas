"""Opinion labels lost in migrations. Synthetic local pages only."""

import json
from dataclasses import replace

import pytest
from test_extract import CONTENT, article

from src.ingest.opinions.collect.crawl_queue import process_page, seed
from src.ingest.opinions.collect.listing_discovery import archive_query, archive_query_url
from src.ingest.opinions.parsing.article_extraction import Excluded, ParseError, extract
from src.ingest.opinions.collect.publisher_client import Page
from src.ingest.opinions.config.newspaper_sites import SITES
from src.ingest.opinions.storage.progress_store import Store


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


def test_guardian_quick_takes_credits_stay_with_each_response():
    body = (
        "<div>"
        + CONTENT
        + "<p>–— Ali Lane, Staff Writer</p>"
        + CONTENT
        + "<p>— KIM FINCH C<span>opy</span> Editor</p>"
        + CONTENT
        + "<p>Mo Lee Contributing Writer</p>"
        + CONTENT
        + "<p>— Arlo Cole Staff</p><p>Writer Next headline</p>"
        + CONTENT
        + "<p>— Mel Young</p></div>"
    )
    a = recover(
        sample("ucsd", body, title="Quick Takes: Gardens", author="Guardian Staff")
    )
    assert a["byline"] == "Guardian Staff"
    assert a["authors"] == ["Ali Lane", "KIM FINCH", "Mo Lee", "Arlo Cole", "Mel Young"]
    assert a["section"] == "News" and a["subsection"] == "Quick Takes"
    assert "— KIM FINCH Copy Editor" in a["paragraphs"]
    assert "signed_opinion_roundtable" in a["review_flags"]
    with pytest.raises(Excluded):
        recover(
            sample("ucsd", CONTENT + "<p>— Ali Lane</p>", title="Quick Takes: Gardens")
        )
    with pytest.raises(Excluded):
        recover(sample("ucsd", body, section="Sports", title="Quick Takes: Gardens"))


@pytest.mark.parametrize(
    "credit,name,role",
    [
        ("Kim Finch, a fourth-year student at the university", "Kim Finch", "student"),
        ("third-year Mo Lee, a candidate for president", "Mo Lee", "student"),
        ("Raj Rao, a Ph.D. candidate at the university", "Raj Rao", "student"),
        ("Tara Ortiz, a former lecturer", "Tara Ortiz", "guest"),
        ("members of a student organization", None, "guest"),
    ],
)
def test_guardian_guest_submission_uses_only_explicit_credit(credit, name, role):
    note = f"Editor’s note: This piece is a guest submission from {credit}."
    a = recover(sample("ucsd", f"<p>{note}</p>" + CONTENT, "Uncategorized"))
    assert a["publisher_notes"] == [note] and note not in a["body"]
    assert a["section"] == "Uncategorized" and a["genre"] == "guest_essay"
    assert a["authors"] == ([name] if name else [])
    assert not a["byline"] and a["author_type"] == role


def test_guardian_guest_keeps_named_byline_and_open_letter():
    note = "This article is a guest submission from an organization."
    a = recover(
        sample(
            "ucsd",
            f"<p>{note}</p>" + CONTENT,
            "Opinion",
            "Open Letter to the Council",
            "Alex Jones",
        )
    )
    assert a["genre"] == "open_letter" and a["author_type"] == "guest"
    assert a["authors"] == ["Alex Jones"]
    with pytest.raises(Excluded):
        recover(sample("ucsd", "<p>We discussed a guest submission.</p>" + CONTENT))


def test_guardian_signed_letters_without_a_salutation():
    bio = "<p>—Lee Smith</p><p>Alumnus ‘08</p>"
    with pytest.raises(Excluded):
        recover(sample("ucsd", CONTENT + bio))
    a = recover(
        sample("ucsd", "<p>In the editorial you state otherwise.</p>" + CONTENT + bio)
    )
    assert a["genre"] == "letter" and a["authors"] == ["Lee Smith"]
    assert a["author_type"] == "unknown"
    a = recover(
        sample(
            "ucsd",
            CONTENT + "<p>– Tara Gale Muir College, senior</p>",
            title="Letter to Editor: Garden access",
            author="Guardian Staff",
        )
    )
    assert a["genre"] == "letter" and a["authors"] == ["Tara Gale"]
    assert a["author_type"] == "student" and a["byline"] == "Guardian Staff"


@pytest.mark.parametrize(
    ("heading", "names", "other"),
    [
        (
            "UCSD Guardian Editorial Board Members",
            ["Kai Hall – Managing Editor", "Jo Lane and Kim Grey – News Editors"],
            "Additional Signees",
        ),
        (
            "The UCSD Guardian Editorial Board:",
            [
                "Kai Hall, Editor in Chief",
                "Jo Lane, News Editor",
                "Kim Grey, Features Editor",
            ],
            "In concurrence,",
        ),
    ],
)
def test_guardian_board_roster_ends_before_other_supporters(heading, names, other):
    body = CONTENT + "".join(
        f"<p>{p}</p>" for p in [heading, *names, other, "Mo Cole, Sports Editor"]
    )
    a = recover(
        sample(
            "ucsd",
            body,
            "Opinion",
            "Editorial Board Statement on the garden",
            "Guardian Staff",
        )
    )
    assert a["authors"] == ["Kai Hall", "Jo Lane", "Kim Grey"]
    assert a["author_type"] == "editorial_board" and a["byline"] == "Guardian Staff"
    assert a["genre"] == "editorial" and "Mo Cole, Sports Editor" in a["body"]


@pytest.mark.parametrize(
    "title",
    [
        "2011-12 A.S. Council Endorsements",
        "The Guardian’s 2018 A.S. Election Endorsements",
    ],
)
def test_guardian_endorsements_retain_the_original_desk(title):
    statement = "<p>The Guardian editorial board interviewed each candidate.</p>"
    a = recover(
        sample("ucsd", statement + CONTENT, "Features", title, "Guardian Staff")
    )
    assert (a["section"], a["genre"], a["author_type"]) == (
        "Features",
        "editorial",
        "editorial_board",
    )
    with pytest.raises(Excluded):
        recover(sample("ucsd", CONTENT, "Features", title))
    with pytest.raises(Excluded):
        recover(
            sample(
                "ucsd",
                statement + CONTENT,
                "News",
                "Student groups release endorsements",
            )
        )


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
    from src.ingest.opinions.collect.listing_discovery import listing

    site = SITES["ucsd"]
    markup = f'''<head><link rel="{rel}" type="application/json" href="{url}"></head>
    <article><h2><a class="homeheadline" href="/2018/04/17/garden/">Our garden</a></h2></article>'''
    series = "/category/opinion/"
    found = listing(
        site, Page(site.url(series), 200, markup.encode(), {}), series, 1, "Opinion"
    )
    assert not found.category_url and found.terminal == "no pagination evidence"


def test_emerald_sports_columns_need_an_independent_opinion_label_or_signed_letter():
    def piece(body, section="columns-sports", title="Jo: Our next game"):
        return sample("uoregon", body, section, title, "Daily Emerald")

    for origin in ("legacy", "sitemap"):
        with pytest.raises(Excluded, match="sports column"):
            extract(
                SITES["uoregon"], piece(CONTENT), origin=origin, label="Archive search"
            )
    cross = piece(CONTENT)
    cross.body = cross.body.replace(
        b"</head>", b'<meta property="article:section" content="Opinion"></head>'
    )
    a = recover(cross, "uoregon")
    assert {"columns-sports", "Opinion"} <= set(a["section_labels"])
    title = "Letter: On the stadium vote"
    with pytest.raises(Excluded, match="sports column"):
        recover(piece(CONTENT, title=title), "uoregon")
    bio = "(The writer is a former employee of the university.)"
    signed = piece(CONTENT + f"<p>Jamie Cole</p><p>{bio}</p>", title=title)
    b = recover(signed, "uoregon")
    assert b["genre"] == "letter" and b["authors"] == ["Jamie Cole"]
    assert b["byline"] == "Daily Emerald" and b["body"].endswith("Jamie Cole")
    assert bio in b["publisher_notes"] and bio not in b["body"]


def test_editor_named_in_emerald_headline_requires_collective_newsroom_credit():
    title = "Letter from Editor-in-Chief Jamie Cole"

    def piece(lead):
        return sample(
            "uoregon", f"<p>{lead}</p>" + CONTENT, "archives", title, "Daily Emerald"
        )

    with pytest.raises(Excluded):
        recover(piece("A notice appeared in the Emerald yesterday."), "uoregon")
    a = recover(piece("At the Emerald, we welcome our incoming readers."), "uoregon")
    assert a["genre"] == "letter" and a["byline"] == "Daily Emerald"
    assert a["authors"] == ["Jamie Cole"] and "author_in_headline" in a["review_flags"]


def test_emerald_named_series_requires_a_reference_to_the_next_installment():
    def piece(ending):
        return sample(
            "uoregon",
            CONTENT + f"<p>{ending}</p>",
            "archives",
            "Take a Minute: The plan",
            "Daily Emerald",
        )

    with pytest.raises(Excluded):
        recover(piece("Take a minute to check the plans."), "uoregon")
    a = recover(piece("Send suggestions for the next Take a Minute."), "uoregon")
    assert a["genre"] == "column" and "archived_opinion_series" in a["review_flags"]


def test_emerald_archive_series_need_their_distinctive_structure():
    def read(title, body, byline="Daily Emerald", section="archives"):
        return recover(sample("uoregon", body, section, title, byline), "uoregon")

    thumbs = "This Week in Thumbs: Spring"
    panels = "<p>Thumbs up</p>" + CONTENT + "<p>THUMBS DOWN</p>" + CONTENT
    assert read(thumbs, panels)["genre"] == "column"
    with pytest.raises(Excluded):
        read(thumbs, "<p>Thumbs up</p>" + CONTENT)
    with pytest.raises(Excluded):
        read(thumbs, panels, section="Sports")
    title = "Kirk: Spring planting"
    lead = "<p>Over the weekend, I started a garden.</p>" + CONTENT
    assert read(title, lead, "Emily Kirk")["genre"] == "column"
    with pytest.raises(Excluded):
        read(title, lead, "Someone Else")
    with pytest.raises(Excluded):
        read(title, lead)
    closing = (
        CONTENT + "<p>We can decide when we find out what happens over the weekend.</p>"
    )
    a = read(title, closing)
    assert a["section"] == "archives" and a["authors"] == ["Daily Emerald"]
    assert "archived_opinion_series" in a["review_flags"]
    with pytest.raises(Excluded):
        read("Other: Spring planting", closing)


def test_emerald_opinion_deck_needs_a_matching_author_and_divider():
    def piece(heading, separator, writer="Jo Example", desk="Uncategorized"):
        return sample(
            "uoregon",
            f"<p>{heading}</p><p>{separator}</p>" + CONTENT,
            desk,
            "Example: The campus garden",
            writer,
        )

    deck = "Opinion: We need a garden."
    row = recover(piece(deck, "———-"), "uoregon")
    assert row["section"] == "Uncategorized" and row["subsection"] == "Opinion"
    assert row["subtitle"] == deck and "opinion_in_deck" in row["review_flags"]
    assert len(row["paragraphs"]) == 2
    for page in (
        piece("Opinion pieces come from many sources.", "———-"),
        piece(deck, "another line"),
        piece(deck, "———-", "Jo Someone"),
        piece(deck, "———-", desk="Sports"),
    ):
        with pytest.raises(Excluded):
            recover(page, "uoregon")


def test_emerald_standalone_letter_label_requires_a_matching_url_and_prose():
    page = sample("uoregon", CONTENT * 6, "archives", "Letter:", "Daily Emerald")
    with pytest.raises(Excluded):
        recover(page, "uoregon")
    url = SITES["uoregon"].url("/12345/archives/letter-2/")
    a = recover(replace(page, url=url), "uoregon")
    assert a["genre"] == "letter" and a["section"] == "archives"
    stub = sample("uoregon", CONTENT, "archives", "Letter:", "Daily Emerald")
    with pytest.raises(Excluded):
        recover(replace(stub, url=url), "uoregon")


def test_emerald_migrated_editor_letter_and_two_signers():
    page = sample(
        "uoregon",
        "<p>We at the Emerald are writing to explain the new approach.</p>"
        + CONTENT
        + "<p>Sam Wong, Editor in Chief</p><p>Jamie Cole, Print Managing Editor</p>"
        "<p>Follow Jamie on Twitter: @j_test</p>",
        "archives",
        "Letter from the editor: Our approach",
        "Jamie Cole",
    )
    a = recover(page, "uoregon")
    assert a["genre"] == "letter" and a["section"] == "archives"
    assert a["authors"] == ["Sam Wong", "Jamie Cole"] and a["byline"] == "Jamie Cole"
    assert {"author_in_signature", "editor_letter_and_newsroom_reference"} <= set(
        a["review_flags"]
    )
    assert a["publisher_notes"][-1] == "Follow Jamie on Twitter: @j_test"
    assert "Twitter" not in a["body"] and a["source_matches"]


@pytest.mark.parametrize(
    "section,title,author,body",
    [
        ("promotedposts", "Opinion: Sponsored story", "Jo Chan", CONTENT),
        (
            "Ethos",
            "Letter from the editor: Why",
            "Jo Chan",
            "<p>We write for the Emerald.</p>" + CONTENT,
        ),
        ("archives", "Letter from the editor: Why", "Jo Chan", CONTENT),
        ("News", "Opinion: What others think", "Jo Chan", CONTENT),
        (
            "archives",
            "Chan: An open letter to spring",
            "Jo Chan",
            "<p>Dear Spring,</p>" + CONTENT,
        ),
        (
            "Uncategorized",
            "Opinion",
            "",
            "<p>The main goal of the Opinion Desk is variety. Responsibilities: Write weekly.</p>",
        ),
    ],
)
def test_archive_search_skips_unrelated_emerald_pages(section, title, author, body):
    with pytest.raises(Excluded):
        recover(sample("uoregon", body, section, title, author), "uoregon")


def test_signed_open_letter_and_printed_opinion_survive_lost_categories():
    body = "<p>Dear Spring,</p>" + CONTENT + "<p>Sincerely, Jo</p>"
    letter = sample(
        "uoregon", body, "archives", "Chan: An open letter to spring", "Jo Chan"
    )
    a = recover(letter, "uoregon")
    assert a["genre"] == "open_letter" and "signed_open_letter" in a["review_flags"]
    opinion = sample(
        "uoregon", CONTENT, "Uncategorized", "Opinion: Our garden", "Jo Chan"
    )
    a = recover(opinion, "uoregon")
    assert a["section"] == "Uncategorized" and a["subsection"] == "Opinion"
    assert a["genre"] == "opinion" and "classified_by_headline" in a["review_flags"]


def test_emerald_archive_metadata_on_numeric_paths():
    site = SITES["uoregon"]
    series = "post_title/Letter from the editor"
    url = archive_query_url(site, series)
    rows = [
        {
            "link": site.url(f"/12345/{section}/editor/"),
            "date": "2019-01-02T00:00:00",
            "modified_gmt": "2021-01-02T00:00:00",
            "categories": [53],
        }
        for section in ("archives", "ethos")
    ]
    headers = {"x-wp-total": "2", "x-wp-totalpages": "1"}
    page = Page(url, 200, json.dumps(rows).encode(), headers)
    a, b = archive_query(site, page, series, 1).links
    assert (
        a.published == "2019-01-02" and a.lastmod.startswith("2021") and not a.exclusion
    )
    assert "Ethos" in b.exclusion
    page.body = page.body.replace(b"2019-", b"2009-")
    with pytest.raises(ParseError, match="inconsistent"):
        archive_query(site, page, series, 1)


def test_guardian_uncategorized_index_checks_dates_desk_and_total():
    site = SITES["ucsd"]
    series = "uncategorized"
    url = archive_query_url(site, series)
    assert "categories=1&orderby=id&order=desc" in url
    post = {
        "link": site.url("/2012/03/07/one-post/"),
        "categories": [1],
        "date": "2012-03-07T14:00:00",
        "modified_gmt": "2020-09-01T13:00:00",
    }

    def parse(row):
        page = Page(
            url,
            200,
            json.dumps([row]).encode(),
            {"x-wp-total": "1", "x-wp-totalpages": "1"},
        )
        return archive_query(site, page, series, 1)

    result = parse(post)
    assert result.expected == 1 and result.links[0].section == "Archive search"
    assert parse(post | {"categories": [8, 1]}).links[0].section == "Opinion"
    with pytest.raises(ParseError, match="wrong Guardian"):
        parse(post | {"categories": [8]})
    with pytest.raises(ParseError, match="inconsistent"):
        parse(post | {"date": "2012-02-07T14:00:00"})


def test_emerald_catchall_index_includes_only_unassigned_or_labeled_leads(tmp_path):
    site = SITES["uoregon"]
    series = "archives"
    url = archive_query_url(site, series)

    def row(uid, section, categories, title):
        return {
            "link": site.url(f"/{uid}/{section}/the-garden/"),
            "categories": categories,
            "title": {"rendered": title},
            "date": "2011-09-13T20:00:00",
            "modified_gmt": "2018-09-21T14:31:01",
        }

    rows = [
        row(51910, "archives", [53], "The garden"),
        row(51909, "news", [53, 7], "The garden"),
        row(51908, "features", [53, 7], "Letter from the editor: The garden"),
        row(51907, "opinion", [53, 23], "The garden"),
    ]
    headers = {"x-wp-total": "4", "x-wp-totalpages": "1"}
    page = Page(url, 200, json.dumps(rows).encode(), headers)
    with Store(tmp_path) as s:
        seed(s, site, 2010, 2026)
        assert (
            process_page(s, site, s.lookup(site.key, url), page, 2010, 2026) == "done"
        )
        assert [s.lookup(site.key, r["link"])["status"] for r in rows] == [
            "queued",
            "excluded",
            "queued",
            "queued",
        ]
        assert s.lookup(site.key, rows[3]["link"])["section"] == "Opinion"
        assert not s.db.execute(
            "SELECT 1 FROM notes WHERE category='pagination'"
        ).fetchone()
    assert "orderby=id&order=desc" in url
    with pytest.raises(ParseError, match="descending"):
        archive_query(
            site, Page(url, 200, json.dumps(rows[::-1]).encode(), headers), series, 1
        )
    rows[0]["categories"] = [1]
    with pytest.raises(ParseError, match="category"):
        archive_query(
            site, Page(url, 200, json.dumps(rows).encode(), headers), series, 1
        )


def test_emerald_byline_and_board_statement_are_distinct():
    notice = "The following is the opinion of the Emerald editorial board and not the organization as a whole. The editorial board is: Jo Lee, opinion editor, Alex Wong, managing editor."
    page = sample(
        "uoregon",
        "<p><em>" + notice + "</em><br>" + CONTENT.removeprefix("<p>"),
        "Uncategorized",
        "A new path",
        "Jo Lee",
    )
    a = recover(page, "uoregon")
    assert a["author_type"] == "editorial_board" and a["genre"] == "editorial"
    assert a["byline"] == "Jo Lee" and a["authors"] == ["Jo Lee"]
    assert "editorial board" not in a["body"] and notice in a["publisher_notes"]
    with pytest.raises(Excluded):
        recover(
            sample("uoregon", CONTENT, "Uncategorized", "A new path", "Jo Lee"),
            "uoregon",
        )


def test_emerald_late_board_credit_separated_by_line_breaks():
    statement = (
        "This editorial reflects the views of the Emerald’s editorial board. "
        "The editorial board is composed of Managing Editor Jo Lee and News Editor Alex Kim."
    )
    body = f"<p>It is time for students to help the garden grow.<br>We welcome comments.<br>{statement}</p>"
    a = recover(
        sample(
            "uoregon", body, "Uncategorized", "Our Stance: Gardens", "Daily Emerald"
        ),
        "uoregon",
    )
    assert a["section"] == "Uncategorized" and a["genre"] == "editorial"
    assert a["author_type"] == "editorial_board"
    assert (
        a["publisher_notes"] == [statement]
        and a["paragraphs"][-1] == "We welcome comments."
    )
    with pytest.raises(Excluded):
        recover(
            sample(
                "uoregon",
                body.replace("reflects", "does not reflect"),
                "Uncategorized",
                "Our Stance: Gardens",
                "Daily Emerald",
            ),
            "uoregon",
        )


def test_emerald_page_can_have_an_editor_byline_and_a_board_signature():
    roster = "The Emerald Editorial Board is composed of the 2015-2016 management staff and opinion editor: Alex Lee and Dana West."
    a = recover(
        sample(
            "uoregon",
            f"<p>{roster}</p>" + CONTENT + "<p>The Emerald Editorial Board</p>",
            "Opinion",
            "Editorial: Gardens",
            "Alex Lee",
        ),
        "uoregon",
    )
    assert a["byline"] == "Alex Lee" and a["author_type"] == "editorial_board"
    assert (
        a["publisher_notes"] == [roster]
        and a["paragraphs"][-1] == "The Emerald Editorial Board"
    )
    a = recover(
        sample(
            "uoregon",
            CONTENT + "<p>– Daily Emerald Editorial Board</p>",
            "Opinion",
            "An Open Letter to Neighbors",
            "Daily Emerald",
        ),
        "uoregon",
    )
    assert a["genre"] == "open_letter" and a["author_type"] == "editorial_board"
    a = recover(
        sample(
            "uoregon",
            "<p>These views are mine and are independent of the Daily Emerald Editorial Board.</p>"
            + CONTENT,
            "Opinion",
            "Editorial: Gardens",
            "Alex Lee",
        ),
        "uoregon",
    )
    assert a["author_type"] == "unknown"


def test_emerald_verified_position_retains_original_desk():
    credit = "The following is the opinion of the Emerald’s editorial board and not Emerald Media Group as a whole. The editorial board is comprised of: Jo Lane, Alex Green, and Tom Hill."
    a = recover(
        sample(
            "uoregon",
            f"<p>{credit}</p>" + CONTENT,
            "Opinion",
            "Our stance: Gardens",
            "Jo Lane",
        ),
        "uoregon",
    )
    assert a["genre"] == "editorial" and a["section"] == "Opinion"
    assert a["author_type"] == "editorial_board" and a["publisher_notes"] == [credit]


def test_emerald_signed_author_requires_matching_self_reference():
    p = sample(
        "uoregon",
        "<p>So I, Alex Chan, will support the project.</p>" + CONTENT,
        "archives",
        "Chan: A new path",
        "Daily Emerald",
    )
    a = recover(p, "uoregon")
    assert (
        a["authors"] == ["Alex Chan"]
        and a["byline"] == "Daily Emerald"
        and a["genre"] == "column"
    )
    p.body = p.body.replace(b"I, Alex Chan,", b"I, Alex Cole,")
    with pytest.raises(Excluded):
        recover(p, "uoregon")


def test_archived_emerald_blog_requires_signed_opinion_staff_evidence():
    intro = "<p>When I joined the Opinion Staff, I promised to update my blog.</p>"
    p = sample(
        "uoregon",
        intro + CONTENT + "<p>Sincerely,</p><p>Alex Cole</p>",
        "archives",
        "A greeting",
        "Daily Emerald",
    )
    a = recover(p, "uoregon")
    assert "signed_opinion_blog" in a["review_flags"] and a["authors"] == ["Alex Cole"]
    p.body = p.body.replace(b"Opinion Staff", b"Sports Staff")
    with pytest.raises(Excluded):
        recover(p, "uoregon")
