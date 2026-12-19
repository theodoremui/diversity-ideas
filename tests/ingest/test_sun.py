"""Synthetic cases for Cornell's dated search and lost section tags."""

import json

import pytest

from src.ingest.opinions.papers import sun_archive as sun
from src.ingest.opinions.quality.integrity_checks import integrity
from src.ingest.opinions.collect.crawl_queue import process_page, seed
from src.ingest.opinions.collect.listing_discovery import sun_archive
from src.ingest.opinions.parsing.article_extraction import Excluded, ParseError, extract
from src.ingest.opinions.collect.publisher_client import Page
from src.ingest.opinions.config.newspaper_sites import SITES
from src.ingest.opinions.storage.progress_store import LINK_NOFOLLOW, Store

SITE = SITES["cornell"]
MONTH = "2012-02"
WORDS = (
    "There are good reasons to change the campus plan. I hope we will discuss "
    "the benefits of better lighting before the vote."
)


def story(
    title, body, tags=("Uncategorized",), key="cornell", author="The Cornell Daily Sun"
):
    site = SITES[key]
    info = json.dumps(
        {
            "@type": "NewsArticle",
            "headline": title,
            "articleSection": "homepage",
            "author": {"name": author},
            "keywords": tags,
            "datePublished": "2012-02-23",
        }
    )
    markup = f"""<script type="application/ld+json">{info}</script>
        <article class="full-article"><h1>{title}</h1>
          <div class="article-content"><p>{body}</p>
            <div class="row"><p>Guest Room appears alternate Thursdays this semester.</p></div>
          </div></article>"""
    return Page(site.url("/article/2012/02/design"), 200, markup.encode(), {})


def sun_story(title, body, tags=("Uncategorized",)):
    return extract(
        SITE, story(title, body, tags), label=sun.SEARCH_LABEL, origin="sitemap"
    )


def credited_page(title, closing, author="Opinion Department"):
    page = story(
        title, WORDS + "</p><p>" + "</p><p>".join(closing), ("Opinion",), author=author
    )
    return extract(SITE, page, label="Opinion", origin="listing")


def test_cornell_desk_account_byline_stays_with_an_explicit_bio():
    bio = "Jamie Kim ’13 (they/them) is a junior in the College of Arts and Sciences."
    a = credited_page("KIM | Our next step", [bio])
    assert "Opinion Department" in a["byline"] and a["authors"] == ["Jamie Kim"]
    assert a["author_type"] == "student" and "author_in_bio" in a["review_flags"]
    assert a["paragraphs"][-1] == bio and a["source_matches"]
    integrity(a)


def test_cornell_guest_format_does_not_erase_the_contributors_role():
    close = "Sam Reed is a freshman in the College of Agriculture. Comments can be sent to the opinion desk."
    a = credited_page("GUEST ROOM | Campus plans", [close], "Guest Author")
    assert a["genre"] == "guest_essay" and a["author_type"] == "student"
    assert a["authors"] == ["Sam Reed"]
    b = credited_page(
        "GUEST ROOM | Campus plans", ["Anne Park is a professor in the college.", close]
    )
    assert b["authors"] == ["Anne Park", "Sam Reed"]
    assert b["author_type"] == "unknown" and "mixed_author_roles" in b["review_flags"]


def test_cornell_letter_keeps_signed_class_years_without_guessing_enrollment():
    notes = ["Chris Lee ’10", "Mae Santos ‘15"]
    a = credited_page("Letter to the Editor: Lighting", notes)
    assert a["authors"] == ["Chris Lee", "Mae Santos"]
    assert a["author_type"] == "unknown" and "author_in_signature" in a["review_flags"]
    assert a["paragraphs"][-2:] == notes


@pytest.mark.parametrize(
    "title,tail",
    [
        (
            "KIM | Our next step",
            "Lynn Lin is a senior at the college. She can be reached at the office.",
        ),
        ("Guest Room | Our next step", "Lynn Lin is correct about the latest news."),
        (
            "Guest Room | Our next step",
            "The Market is a student-run nonprofit. The team can be reached at the shop.",
        ),
        (
            "Guest Room | Our next step",
            "Campus Café is a student-run nonprofit. It can be reached at the shop.",
        ),
        ("KIM | The next step", "Comments can be sent to jamie_kim@example.org."),
        ("Letter to the Editor: Help", "Graduate Student ’12"),
    ],
)
def test_cornell_bio_requires_a_name_and_independent_context(title, tail):
    a = credited_page(title, [tail])
    assert a["authors"] == ["Opinion Department"] and a["author_type"] != "student"


def test_cornell_named_byline_takes_precedence_and_alumni_are_not_students():
    note = "Jamie Kim ’07 is a former student at the University."
    assert credited_page("KIM | A welcome", [note], "Sam Jackson")["authors"] == [
        "Sam Jackson"
    ]
    a = credited_page("KIM | A welcome", [note])
    assert a["authors"] == ["Jamie Kim"] and a["author_type"] == "unknown"


@pytest.mark.parametrize("credit", ["", "\n \n Original Author: Alex Example"])
def test_salutation_and_migration_credit_do_not_make_a_letter(credit):
    with pytest.raises(ParseError, match="letter salutation without article text"):
        sun_story("Letter to the Editor: A proposal", "To the Editor:" + credit)


@pytest.mark.parametrize(
    ("title", "opening", "genre"),
    [
        ("Editorial: Paths", "", "editorial"),
        ("Guest Room | Parking", "", "guest_essay"),
        ("Letter to the Editor: A new path", "", "letter"),
        ("An open letter to the administration", "", "open_letter"),
        ("Another idea", "To the Editor:\n\n", "letter"),
        ("Op-Ed: Keep the park", "", "op_ed"),
    ],
)
def test_archive_article_needs_its_own_evidence(title, opening, genre):
    a = sun_story(title, opening + WORDS)
    assert a["section"] == "Uncategorized" and a["genre"] == genre
    assert a["section_labels"][0] == "Uncategorized"
    assert sun.SEARCH_LABEL not in a["section_labels"]
    assert a["source_matches"] and a["body"].endswith(WORDS)
    assert a["extraction_status"] == "review"


@pytest.mark.parametrize(
    ("title", "opening", "kind"),
    [
        ("The Sun Endorses…", "FOR GOVERNOR: Jo Lee", "editorial"),
        (
            "Our first issue",
            "Today we editors of the newly elected 130th Editorial Board thank you.",
            "editorial",
        ),
        (
            "KVETCH! A long week",
            "We, the Sun columnists, have one more complaint.",
            "opinion",
        ),
        ("SEX ON THURSDAY: Campus Life", "", "column"),
        (
            "REED: A new era",
            "When I became an opinion columnist, I made a promise.",
            "column",
        ),
    ],
)
def test_named_cornell_series_and_masthead_positions(title, opening, kind):
    a = sun_story(title, opening + "</p><p>" + WORDS)
    assert (
        a["source_matches"] and a["genre"] == kind and a["section"] == "Uncategorized"
    )
    if "newly elected" in opening:
        assert a["author_type"] == "editorial_board"


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        (
            "This is a special edition column syndicated to college newspapers nationwide.",
            "column",
        ),
        (
            "Feedback may be sent to opinion@cornellsun.com. Garden Paths appears once this semester.",
            "column",
        ),
        (
            "You can email me at public-editor@cornellsun.com with your thoughts.",
            "opinion",
        ),
        ("I decided to write a guest column for this issue.", "guest_essay"),
        ("This is my 25th and final column as The Sun’s public editor.", "column"),
    ],
)
def test_sun_explicit_column_evidence_preserves_the_migration_credit(text, kind):
    a = sun_story(
        "Garden paths", text + " " + WORDS + "</p><p>Original Author: Jo Reed"
    )
    assert a["genre"] == kind and a["authors"] == ["Jo Reed"]
    assert ("possible_syndication" in a["review_flags"]) == ("syndicated" in text)


@pytest.mark.parametrize("suffix", ["", "</p><p>The next heading"])
def test_sun_column_introduction_alone_is_incomplete(suffix):
    lead = "We, the Sun columnists and editors, get to KVETCH!"
    with pytest.raises(ParseError, match="without entries"):
        sun_story("KVETCH: Friday", lead + suffix)
    assert sun_story("KVETCH: Friday", lead + suffix + " " + WORDS)["body"].endswith(
        WORDS
    )


def test_sun_series_syndication_needs_name_and_printed_schedule():
    ending = " Feedback may be sent to opinion@cornellsun.com. From Barack appears once this semester."
    for name in ("Barack Obama", "Jo Reed"):
        a = sun_story("New plan", WORDS + ending + "</p><p>Original Author: " + name)
        assert ("possible_syndication" in a["review_flags"]) == (name == "Barack Obama")


def test_sun_endorsement_report_and_third_party_reference_do_not_qualify():
    assert sun.evidence("The Sun Endorses…", WORDS) is None
    assert sun.evidence("A club endorses Lee", "FOR GOVERNOR: Jo Lee") is None
    assert (
        sun.evidence(
            "The election", "We interviewed an opinion columnist about a guest column."
        )
        is None
    )
    assert (
        sun.evidence(
            "The election", "Contact us at news@cornellsun.com. Original Author: Jo Lee"
        )
        is None
    )


def test_sun_title_keeps_escaped_original_and_only_renders_balanced_tags():
    page = story("Guest Room | Garden", WORDS)
    page.body = page.body.replace(
        b"<h1>Guest Room | Garden</h1>",
        b"<h1>&lt;strong&gt;Guest Room | Garden &amp;amp; Park&amp;nbsp;&lt;/strong&gt;</h1>",
    )
    a = extract(SITE, page, label=sun.SEARCH_LABEL, origin="sitemap")
    assert (
        a["publisher_title"] == "<strong>Guest Room | Garden &amp; Park&nbsp;</strong>"
    )
    assert a["title"] == "Guest Room | Garden & Park" and a["genre"] == "guest_essay"
    integrity(a)
    with pytest.raises(ValueError, match="publisher headline"):
        integrity({**a, "title": "Some other article"})
    assert sun.headline_text("A <strong>broken title") == "A <strong>broken title"
    assert sun.headline_text("A <s>former</s> title") == "A former title"
    assert sun.headline_text("A <literal> title") == "A <literal> title"
    assert sun.headline_text("Test &amp;amp; case") == "Test &amp; case"


def test_migrated_column_separates_original_credit_from_account_and_prose():
    ending = "Jo Lee is a senior in the College of Engineering. Bright Ideas appears alternate Fridays this semester."
    note = "Original Author: Jo Lee"
    a = sun_story("Why wait?", f"{WORDS}\n \n{ending}\n \n{note}")
    assert a["authors"] == ["Jo Lee"] and a["byline"] == "By The Cornell Daily Sun"
    assert a["publisher_notes"] == [note] and a["paragraphs"] == [WORDS, ending]
    assert a["author_type"] == "student" and "column_schedule" in a["review_flags"]
    assert a["genre"] == "column"
    byline = "By JO LEE"
    b = sun_story(
        "LEE | A walk through campus",
        f"{byline}\n\nIn my column I discuss the vote. {WORDS}",
    )
    assert b["authors"] == ["JO LEE"] and b["publisher_notes"] == [byline]
    assert "signed_column" in b["review_flags"]
    board = sun_story(
        "The better proposal", WORDS + "\n\nOriginal Author: The Sun Editorial Board"
    )
    assert board["author_type"] == "editorial_board"
    assert board["genre"] == "editorial"


def test_credits_must_be_explicit():
    a = sun_story("Letter to the Editor: A lamp", WORDS + "\n\nJo Lee ’13")
    assert a["authors"] == ["Jo Lee"] and a["author_type"] == "unknown"
    assert a["body"].endswith("Jo Lee ’13")
    b = sun_story("Another idea", "To the Editor:\n\n" + WORDS)
    assert b["authors"] == ["The Cornell Daily Sun"]
    assert b["author_type"] == "unknown"


@pytest.mark.parametrize(
    "body",
    [
        "A visiting columnist discussed the editorial. " + WORDS,
        WORDS + "\n\nAn arts columnist appears alternate Fridays this semester.",
        "By JO RYAN\n\nOur editor contacted a columnist. " + WORDS,
        "The editorial board endorsed a change. " + WORDS,
        "Our team appears weekly in the media. " + WORDS,
    ],
)
def test_search_and_sidebar_are_not_section_evidence(body):
    with pytest.raises(Excluded, match="no opinion evidence"):
        sun_story("A columnist visits", body)
    with pytest.raises(Excluded, match="outside opinion"):
        sun_story("LEE | A change", body, ("Arts &amp; Culture", "Columns"))


def test_dartmouth_shared_column_tag_does_not_override_other_desks():
    for tags in (("Sports", "staff-columns"), ("Arts", "staff-columns")):
        with pytest.raises(Excluded, match="outside opinion"):
            extract(
                SITES["dartmouth"],
                story("A recap", WORDS, tags, "dartmouth", "Jo Lee"),
                label="Staff Columns",
            )
    a = extract(
        SITES["dartmouth"],
        story("A recap", WORDS, ("Opinion", "staff-columns"), "dartmouth", "Jo Lee"),
        label="Staff Columns",
    )
    assert a["genre"] == "column"


def card(index, *, heading="Letter to the Editor: A path", body=WORDS, rel=""):
    return f"""<article><h4><a {rel} href="/article/2012/02/design-{index}">{heading}</a></h4>
        <div class="smaller"><em>(02/24/12 12:00am)</em></div>
        <p>{body}</p></article>"""


def search(cards, total, page=1, rel="", size=20):
    last = (total + size - 1) // size
    href = f"/search?type=article&order=date&direction=desc&begin=2012-02-01&end=2012-03-01&per_page={size}&page="
    markup = f"""<div class="search-results"><p class="copy">{total} items found for your search.</p>
     <ul class="pagination"><li class="active"><span>{page}</span></li>
     <li><a {rel} href="{href}{page + 1}">Next ›</a></li><li><a href="{href}{last}">Last »</a></li></ul>
     {cards}</div><aside>{card("sidebar")}</aside>"""
    return Page(sun.search_url(SITE, MONTH, page, size=size), 200, markup.encode(), {})


def test_resume_at_offset_sixty_even_when_the_page_number_changes(tmp_path):
    with Store(tmp_path) as s:
        seed(s, SITE, 2012, 2012)
    for n, size in [(1, 20), (2, 20), (3, 20), (2, 60), (3, 60)]:
        cards = "".join(card(i) for i in range((n - 1) * size, min(n * size, 123)))
        page = search(cards, 123, n, size=size)
        with Store(tmp_path) as s:
            row = s.lookup(SITE.key, page.url)
            assert row["status"] == "queued" and row["page"] == n
            assert process_page(s, SITE, row, page, 2010, 2026) == "done"
    with Store(tmp_path) as s:
        assert not s.db.execute(
            "SELECT 1 FROM notes WHERE category='pagination'"
        ).fetchone()
        assert (
            s.db.execute(
                "SELECT count(*) FROM urls WHERE school=? AND kind='article'",
                (SITE.key,),
            ).fetchone()[0]
            == 123
        )
        assert not s.db.execute(
            "SELECT 1 FROM urls WHERE series=? AND kind='sun_archive' AND status='queued'",
            (MONTH,),
        ).fetchone()


def test_large_search_window_requires_matching_size_and_nofollow():
    cards = "".join(card(i) for i in range(60))
    p = search(cards, 224, 2, rel='rel="nofollow"', size=60)
    listing = sun_archive(SITE, p, MONTH, 2)
    assert listing.next_exclusion == LINK_NOFOLLOW
    assert listing.next_url == sun.search_url(SITE, MONTH, 3, size=60)
    p.body = p.body.replace(b"per_page=60", b"per_page=20")
    with pytest.raises(ParseError, match="changed date scope"):
        sun_archive(SITE, p, MONTH, 2)
    with pytest.raises(ParseError, match="pagination"):
        sun_archive(
            SITE, search("".join(card(i) for i in range(20)), 224, 2, size=60), MONTH, 2
        )


def test_archive_calendar_not_seeded_for_later_years(tmp_path):
    with Store(tmp_path) as s:
        seed(s, SITE, 2015, 2026)
        windows = list(
            s.db.execute(
                "select series,url from urls where kind='sun_archive' order by series"
            )
        )
        assert [v[0] for v in windows] == ["2015-01", "2015-09"]
        assert "ts=2015-01-01&te=2015-09-01" in windows[0][1]
        seed(s, SITE, 2010, 2026, incremental=True)
        assert (
            s.db.execute(
                "select count(*) from urls where kind='sun_archive'"
            ).fetchone()[0]
            == 62
        )


def test_archive_pagination_preserves_dates_and_respects_last_and_nofollow():
    entries = "".join(card(i) for i in range(20))
    b = sun_archive(SITE, search(entries, 21), MONTH, 1)
    assert b.next_url == sun.search_url(SITE, MONTH, 2)
    assert "ts=2012-02-01&te=2012-03-01" in b.next_url
    assert b.inspected == len(b.links) == 20
    blocked = sun_archive(SITE, search(entries, 21, rel='rel="nofollow"'), MONTH, 1)
    assert blocked.next_exclusion == LINK_NOFOLLOW
    last = sun_archive(SITE, search(card(21), 21, 2), MONTH, 2)
    assert not last.next_url and last.inspected == 1
    assert sun_archive(SITE, search("", 0), MONTH, 1).terminal == "no indexed results"


@pytest.mark.parametrize(
    ("old", "new"),
    [
        (b"items found", b"items returned"),
        (b"2012-03-01", b"2012-04-01"),
        (b"page=2", b"page=4"),
        (b"02/24/12", b"03/01/12"),
        (b"design-10", b"design-11"),
        (b"<span>1", b"<span>2"),
        (b"21 items", b"10 items"),
        (b"<h4>", b"<h3>"),
    ],
)
def test_no_silent_loss_from_changed_search_pages(old, new):
    page = search("".join(card(i) for i in range(20)), 21)
    page.body = page.body.replace(old, new)
    with pytest.raises(ParseError):
        sun_archive(SITE, page, MONTH, 1)


@pytest.mark.parametrize("last,matched", [(21, True), (19, False)])
def test_archive_count_includes_excluded_stories_but_never_the_next_link(
    tmp_path, last, matched
):
    with Store(tmp_path) as s:
        seed(s, SITE, 2012, 2012)
        first = search("".join(card(i, heading="Local news") for i in range(1, 21)), 21)
        second = search(card(last), 21, 2)
        for page in (first, second):
            row = s.lookup(SITE.key, page.url)
            assert process_page(s, SITE, row, page, 2010, 2026) == "done"
        note = s.db.execute(
            "SELECT detail FROM notes WHERE category='pagination' AND url=?",
            (second.url,),
        ).fetchone()
        if matched:
            assert not note
        else:
            assert "20 distinct archive article addresses" in note[0]


def test_search_retains_exclusions_and_rechecks_unclassified_cards(tmp_path):
    page = search(
        card(1)
        + card(2, heading="Lighting project")
        + card(3, heading="Unknown", body="")
        + card(4, rel='rel="nofollow"'),
        4,
    )
    with Store(tmp_path) as s:
        seed(s, SITE, 2012, 2012)
        row = s.lookup(SITE.key, page.url)
        assert process_page(s, SITE, row, page, 2010, 2026) == "done"
        assert s.lookup(SITE.key, page.url)["reason"].startswith(
            "3 candidates / 4 entries"
        )

        def found(i):
            return s.lookup(SITE.key, SITE.url(f"/article/2012/02/design-{i}"))

        assert found(1)["priority"] == 14 and found(1)["status"] == "queued"
        assert found(2)["reason"] == sun.NO_EVIDENCE
        assert found(3)["status"] == "queued"
        assert found(4)["reason"] == LINK_NOFOLLOW
        assert found("sidebar") is None
        assert not s.db.execute("select 1 from listing_dates").fetchone()
        with s.change():
            s.enqueue(
                SITE, found(2)["url"], parent=SITE.url("/section/opinion"), priority=10
            )
        assert found(2)["status"] == "queued" and found(2)["section"] == "Opinion"
