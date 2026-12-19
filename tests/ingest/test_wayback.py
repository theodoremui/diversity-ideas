"""Independent publisher clocks and section labels on permitted web captures."""

import asyncio
import json
from dataclasses import replace

import pytest

from src.ingest.opinions.archives import wayback_recovery as wayback
from src.ingest.opinions.quality.integrity_checks import check_frontier, integrity
from src.ingest.opinions.collect.crawl_queue import process_page, step
from src.ingest.opinions.parsing.article_extraction import Excluded, ParseError
from src.ingest.opinions.collect.publisher_client import Client, FetchError, Page
from src.ingest.opinions.config.newspaper_sites import SITES
from src.ingest.opinions.storage.progress_store import Store

SITE = SITES["uoregon"]
STAMP = "20131212124500"
BASE = wayback.PREFIX + STAMP + "/"
PUBLISHER = "http://dailyemerald.com"
ORIGINAL = PUBLISHER + "/2013/01/24/campus-transit/"
URL = SITE.url(ORIGINAL)
CAP = BASE + ORIGINAL
LIST = BASE + PUBLISHER + "/section/opinion/"
TITLE = "Letter: Keep buses running"


@pytest.fixture
def db(tmp_path):
    with Store(tmp_path / "db") as st:
        yield st
        check_frontier(st)


def document(url, content):
    return Page(
        url,
        200,
        f'<main id="content">{content}</main>'.encode(),
        {"memento-datetime": "Thu, 12 Dec 2013 12:45:00 GMT"},
    )


def index(title=TITLE, heading="Community", rel="", id="post-12"):
    return document(
        LIST,
        f"""
    <header class="archive-header"><h3 class="archive-title">{heading}</h3></header>
    <article id="{id}"><h2 class="entry-title"><a href="{CAP}" rel="{rel}">{title}</a></h2></article>""",
    )


def article(title=TITLE, by="Emerald", day="Thursday, Jan. 24", end="", id="post-12"):
    return document(
        CAP,
        f"""
      <meta property="og:url" content="{CAP}">
      <article id="{id}"><header class="entry-header"><h2 class="entry-title">{title}</h2>
      <div class="author-box">Posted by <a>{by}</a> on {day} at 9:08 pm.</div></header>
      <div class="entry-content"><p>Many of us take the bus home from campus at night.</p>
      <div class="sharedaddy"><p>Copy link</p></div>
      <p>The last run should leave after the library closes.</p>{end}</div></article>
      <aside><p>Related stories</p></aside>""",
    )


def process(db, page):
    url = page.url if "/section/" in page.url else URL
    if not db.lookup(SITE.key, url):
        with db.change():
            wayback.queue(db, SITE, page.url)
    row = db.lookup(SITE.key, url)
    return process_page(db, SITE, row, page, 2010, 2026)


def record(db):
    a = db.article(db.lookup(SITE.key, URL)["article_id"])
    integrity(a)
    return a


def test_original_date_and_credits_survive_separate_capture(db):
    assert process(db, index()) == "done"
    assert (
        process(
            db, article(end="<p>Sincerely,</p><p>Jay Carter &amp; Sam Whitmore</p>")
        )
        == "accepted"
    )
    a = record(db)
    assert a["published"] == "2013-01-24"
    assert json.loads(a["date_evidence"])["capture"].startswith("2013-12-12")
    assert a["byline"] == "Emerald"
    assert a["authors"] == ["Jay Carter", "Sam Whitmore"]
    assert a["source_archive"] == CAP == a["final_url"]
    assert a["original_url"] == ORIGINAL and a["canonical_url"] == URL
    assert a["genre"] == "letter" and a["section"] == "Community"
    assert len(a["paragraphs"]) == 4 and "Copy link" not in a["body"]
    assert "archive_card_match" in a["review_flags"]
    with db.change():
        wayback.queue(db, SITE, CAP.replace(STAMP, "20131212000000"))
    assert db.lookup(SITE.key, URL)["status"] == "accepted"


@pytest.mark.parametrize(
    ("title", "first", "role"),
    [
        ("Our Stance: Keep the bus", "We support the longer route.", "unknown"),
        (
            "ASUO Elections: The Emerald’s endorsement for president",
            "The Emerald endorses the transit advocate.",
            "unknown",
        ),
        (
            "ASUO Elections: The Emerald’s ballot measure recommendations",
            "The Emerald editorial board has met to review the options.",
            "editorial_board",
        ),
    ],
)
def test_mixed_index_requires_institutional_heading_and_position(
    db, title, first, role
):
    page = article(title)
    page.body = page.body.replace(
        b"Many of us take the bus home from campus at night.", first.encode()
    )
    with pytest.raises(Excluded):
        process(db, page)
    process(db, index(title))
    with pytest.raises(Excluded):
        process(db, article(title))
    other = replace(page, body=page.body.replace(b">Emerald</a>", b">Jo Smith</a>"))
    with pytest.raises(Excluded):
        process(db, other)
    assert process(db, page) == "accepted"
    a = record(db)
    assert a["genre"] == "editorial" and a["section"] == "Community"
    assert a["author_type"] == role and "institutional_position" in a["review_flags"]


def test_named_guest_in_archived_editor_note(db):
    title = "Late buses matter"
    note = "Editor’s Note: This guest viewpoint is authored by freshman Jay Yu, a commuter."
    process(db, index(title))
    with pytest.raises(Excluded):
        process(db, article(title, end="<p>Send a guest viewpoint to the Emerald.</p>"))
    assert process(db, article(title, end=f"<p>{note}</p>")) == "accepted"
    a = record(db)
    assert a["authors"] == ["Jay Yu"] and a["author_type"] == "student"
    assert a["byline"] == "Emerald" and a["genre"] == "guest_essay"
    assert a["publisher_notes"] == [note] and note not in a["body"]


def test_editorial_board_credit_on_matched_community_page(db):
    title = "Vote for more buses"
    process(db, index(title))
    assert process(db, article(title, "Editorial Board")) == "accepted"
    a = record(db)
    assert a["genre"] == "editorial" and a["author_type"] == "editorial_board"


def test_explicit_guest_label_and_printed_credit(db):
    process(
        db,
        article(
            "Guest Viewpoint: Later buses",
            end="<p>This guest viewpoint is authored by Dana Garcia, campus volunteer.</p>",
        ),
    )
    a = record(db)
    assert a["genre"] == "guest_essay" and a["authors"] == ["Dana Garcia"]
    assert a["publisher_notes"] and "authored by" not in a["body"]


def test_column_requires_matching_publisher_card_and_signature(db):
    title = "Carter: A different bus schedule"
    process(db, index(title))
    process(db, article(title, "Jay Carter"))
    assert record(db)["genre"] == "column"


@pytest.mark.parametrize(
    "changes", [{"id": "post-123"}, {"title": "Other story"}, {"by": "Jay Garza"}]
)
def test_community_heading_alone_is_insufficient(db, changes):
    title = "Carter: A different bus schedule"
    process(db, index(title))
    with pytest.raises(Excluded):
        process(db, article(**{"title": title, "by": "Jay Carter", **changes}))


def test_index_and_article_may_not_ignore_opt_outs(db):
    page = index()
    page.headers["x-archive-orig-x-robots-tag"] = "nofollow"
    with pytest.raises(FetchError):
        process(db, page)
    assert not db.lookup(SITE.key, URL)
    process(db, index(rel="nofollow"))
    assert db.lookup(SITE.key, URL)["status"] == "excluded"
    page = article()
    page.body = b'<meta name="robots" content="noarchive">' + page.body
    with pytest.raises(FetchError):
        process(db, page)


@pytest.mark.parametrize(
    "value",
    ["Friday, Jan. 24", "Thursday, Jan. 23", "Thursday, Jan. 24, 2012", "Bad date"],
)
def test_require_dateline_and_permalink_agreement(db, value):
    with pytest.raises(ParseError, match="dateline"):
        process(db, article(day=value))


def test_older_signed_column_uses_canonical_link_without_open_graph(db):
    title = "Chen: Evening buses"
    process(db, index(title))
    p = article(title, by="Jo Chen")
    graph = f'<meta property="og:url" content="{CAP}">'.encode()
    link = f'<link rel="canonical" href="{CAP}">'.encode()
    for header in [
        b"",
        link + link,
        graph + graph.replace(b"transit", b"roads"),
        link + graph.replace(b"transit", b"roads"),
        link.replace(b"transit", b"roads"),
    ]:
        with pytest.raises(ParseError, match="canonical"):
            process(db, replace(p, body=p.body.replace(graph, header)))
    assert process(db, replace(p, body=p.body.replace(graph, link))) == "accepted"
    a = record(db)
    assert a["genre"] == "column" and a["published"] == "2013-01-24"
    assert a["authors"] == ["Jo Chen"] and "archive_card_match" in a["review_flags"]


def test_canonical_clock_host_and_section_are_checked(db):
    p = article()
    with pytest.raises(ParseError, match="clock"):
        process(
            db,
            replace(p, headers={"memento-datetime": "Fri, 13 Dec 2013 12:45:00 GMT"}),
        )
    with pytest.raises(ParseError, match="canonical"):
        process(db, replace(p, body=p.body.replace(b"transit", b"other")))
    with pytest.raises(ParseError, match="wrong publisher"):
        process(db, replace(p, redirects=("https://example.edu/other",)))
    with pytest.raises(ParseError, match="section"):
        process(db, index(heading="Arts"))


@pytest.mark.parametrize(
    "capture",
    [
        CAP.replace("dailyemerald.com", "other.org"),
        CAP + "?preview=1",
        CAP.replace("01/24", "02/30"),
        CAP.replace(STAMP, "20131312124500"),
        BASE + PUBLISHER + "/private/",
        BASE + PUBLISHER + "/section/news/",
    ],
)
def test_restrict_original_targets(capture):
    with pytest.raises(ParseError):
        wayback.host(SITE, capture)
    assert not wayback.host(SITE, CAP).url(capture)


def test_no_other_paper_or_access_override(db):
    for site in (
        SITES["princeton"],
        replace(SITE, access="inventory"),
        replace(SITE, personal=True),
    ):
        with pytest.raises(ParseError):
            wayback.queue(db, site, CAP)
    assert not wayback.host(SITE, CAP).url(CAP.replace("campus-transit", "unrelated"))


@pytest.mark.parametrize("block", ["publisher", "archive", ""])
def test_replay_observes_both_robots_and_uses_one_budget(db, block):
    with db.change():
        wayback.queue(db, SITE, CAP)
    req = []
    elapsed = [1000000]

    async def delay(n):
        elapsed[0] += n

    async def request(url, headers):
        req.append(url)
        if url.endswith("/robots.txt"):
            who = "archive" if "web.archive.org" in url else "publisher"
            return Page(
                url,
                200,
                (
                    "User-agent: *\n"
                    + ("Disallow: /" if block == who else "Crawl-delay: 8")
                ).encode(),
                {},
            )
        assert url == CAP
        return article()

    client = Client(db, clock=lambda: elapsed[0], sleep=delay)
    client.request = request
    row = db.lookup(SITE.key, URL)
    outcome, _ = asyncio.run(step(db, client, SITE, row, 2010, 2026))
    assert req[0] == SITE.base + "/robots.txt"
    if block:
        assert outcome == "failed" and CAP not in req
    else:
        assert outcome == "accepted"
        assert req == [
            SITE.base + "/robots.txt",
            "https://web.archive.org/robots.txt",
            CAP,
        ]
        assert elapsed[0] >= 1000008
        assert record(db)["published"] == "2013-01-24"


@pytest.mark.parametrize("overlap", [True, False])
@pytest.mark.parametrize(
    ("headline", "writer"),
    [
        (TITLE, "Emerald"),
        ("Lee: Staying late", "Jo Lee"),
        ("Editorial: Evening buses", "Editorial Board"),
    ],
)
@pytest.mark.parametrize("changed_slug", [False, True])
def test_migrated_records_require_matching_text(
    db, overlap, headline, writer, changed_slug
):
    from src.ingest.opinions.parsing.article_extraction import build_record
    from src.ingest.opinions.storage.progress_store import digest, stamp

    current = SITE.base + "/777/opinion/campus-transit/"
    if changed_slug:
        current = current.replace("campus-transit", "late-buses")
    paragraphs = [
        "Many of us take the bus home from campus at night.",
        "The last run should leave after the library closes.",
    ]
    end = ""
    if changed_slug:
        closing = (
            "Many students live across town and cannot reach their apartments after "
            "the library shuts its doors. The city already runs evening service on "
            "weekends and could extend the trial to the rest of the week."
        )
        end = f"<p>{closing}</p>"
        paragraphs.append(closing if overlap else closing.replace("Many", "Three"))
    elif not overlap:
        paragraphs[1] = (
            "The new route goes to a different town and skips most of our city."
        )
    a = build_record(
        SITE,
        original=current,
        canonical=current,
        final=current,
        title=headline,
        subtitle=None,
        byline="Daily Emerald",
        authors=[],
        paragraphs=paragraphs,
        section="Opinion",
        subsection="",
        labels=["Opinion"],
        evidence={
            "dateline": "January 23, 2013",
            "datePublished": "2013-01-23T22:00:00+00:00",
        },
        flags=[],
        method="html:sno",
        archive=SITE.base,
        retrieved=stamp(),
        source_hash=digest("publisher"),
        source_matches=True,
    )
    with db.change():
        db.enqueue(SITE, current)
        db.save_article(a, current)
    process(db, index(headline))
    outcome = process(db, article(headline, writer, end=end))
    after = record(db)
    if overlap:
        assert outcome == "duplicate"
        assert after["canonical_url"] == current and after["published"] == "2013-01-24"
        data = json.loads(after["date_evidence"])
        if changed_slug:
            assert "changed_archive_slug" in after["review_flags"]
            tampered = dict(data, archived_words_hash="0" * 64)
            with pytest.raises(ValueError, match="word sequence"):
                integrity({**after, "date_evidence": json.dumps(tampered)})
        assert data["migrated_day"] == "2013-01-23"
        assert (
            data["migrated_dateline"] == "January 23, 2013"
            and data["archived_source"] == CAP
        )
        assert "conflicting_dates" in after["review_flags"]
        assert after["byline"] == "Daily Emerald"
        if writer != "Emerald":
            assert after["authors"] == [writer]
            assert after["genre"] == ("column" if writer == "Jo Lee" else "editorial")
            assert "author_in_archived_byline" in after["review_flags"]
            with pytest.raises(ValueError, match="contributor"):
                integrity({**after, "authors": ["Other Writer"]})
        else:
            assert not after["authors"]
        data["archive_dateline"] = "Thursday, Jan. 23"
        with pytest.raises(ValueError):
            integrity({**after, "date_evidence": json.dumps(data)})
    else:
        assert outcome == "accepted"
        assert db.article(a["article_id"])["published"] == "2013-01-23"
        assert after["canonical_url"] == URL


@pytest.mark.parametrize("account", ["Emerald Submissions", "Letters to the Editor"])
def test_credited_students_in_earlier_mailbag_letters(db, account):
    title = "Mailbag: Commuting"
    letters = BASE + PUBLISHER + "/section/opinion/letters-to-the-editor/"
    process(db, replace(index(title, "Letters to the Editor"), url=letters))
    end = """<p>We hope that buses can stay. <em>— Jo Lee, student</em></p>
        <p><strong>A second view</strong></p>
        <p>Include evening trains as well. <em>— Pat Wu, undergraduate student</em></p>"""
    process(db, article(title, account, end=end))
    a = record(db)
    assert a["authors"] == ["Jo Lee", "Pat Wu"] and a["author_type"] == "student"
    assert a["byline"] == account


def test_archived_signers_in_separate_role_blocks():
    names = ["Rosa Bell", "Mia West"]
    paragraphs = [
        "Please join us.",
        "Rosa Bell",
        "Council Chair",
        "Former Officer",
        "Mia West",
        "Club President",
    ]
    assert wayback.signed_names(paragraphs, names) == names
    assert wayback.signed_names(paragraphs[:-1], names) == []
    assert wayback.signed_names(paragraphs, names[::-1]) == []
    assert wayback.signed_names([*paragraphs, "This is ordinary prose."], names) == []


def test_earlier_credit_never_overrides_a_known_writer_or_names_a_desk():
    a = {"authors": ["Nina Bell"], "byline": "Daily Emerald", "genre": "opinion"}
    assert not wayback.archived_credit(
        a, "Posted by Jo Lee on Friday, May 3 at 6:30 pm."
    )
    for name in ["News Desk", "Freelance", "Editorial Staff", "Emerald Submissions"]:
        assert not wayback.archived_credit(
            {**a, "authors": []}, f"Posted by {name} on Friday, May 3 at 6:30 pm."
        )


def test_archived_no_follow_link_can_be_reached_on_another_listing(db):
    process(db, index(rel="nofollow"))
    assert db.lookup(SITE.key, URL)["status"] == "excluded"
    process(db, index())
    row = db.lookup(SITE.key, URL)
    assert row["status"] == "queued" and row["series"] == CAP


def test_archive_503_retries_respect_server_wait(db):
    with db.change():
        wayback.queue(db, SITE, CAP)
    now = [1000000.0]

    async def delay(n):
        now[0] += n

    async def request(url, headers):
        if url.endswith("/robots.txt"):
            return Page(url, 404, b"", {})
        return Page(url, 503, b"Temporary outage", {"retry-after": "243"})

    client = Client(db, clock=lambda: now[0], sleep=delay)
    client.request = request
    outcome, _ = asyncio.run(
        step(db, client, SITE, db.lookup(SITE.key, URL), 2010, 2026)
    )
    assert outcome == "queued"
    until = db.db.execute(
        "select next_at from budgets where domain='web.archive.org'"
    ).fetchone()[0]
    assert until >= now[0] + 243
    assert db.lookup(SITE.key, URL)["next_at"] >= now[0] + 243


def test_capture_redirect_accepts_only_the_same_permalink_without_final_slash(db):
    process(db, index())
    remote = wayback.host(SITE, CAP)
    target = CAP.rstrip("/")
    assert remote.url(target) == target
    assert not remote.url(target + "-new")
    row = db.lookup(SITE.key, URL)
    page = replace(article(), url=target, redirects=(target,))
    assert process_page(db, SITE, row, page, 2010, 2026) == "accepted"
    a = record(db)
    assert a["canonical_url"] == URL and a["source_archive"] == target


def test_curly_apostrophe_in_surname_matches_straight_byline_without_rewriting_either(
    db,
):
    title = "O’Connor: A different bus schedule"
    process(db, index(title))
    process(db, article(title, "Jo O'Connor"))
    a = record(db)
    assert (
        a["byline"] == "Jo O'Connor" and a["title"] == title and a["genre"] == "column"
    )


@pytest.mark.parametrize("label", [False, True])
def test_embed_in_mixed_desk_is_not_a_failed_opinion_article_unless_labeled(db, label):
    import re

    title = TITLE if label else "Send us your photographs"
    process(db, index(title))
    p = article(title)
    p.body = re.sub(
        rb'<div class="entry-content">.*?</div></article>',
        b'<div class="entry-content"><p><iframe></iframe></p></div></article>',
        p.body,
        flags=re.DOTALL,
    )
    with pytest.raises(ParseError if label else Excluded):
        process(db, p)


@pytest.mark.parametrize(
    ("closing", "expected"),
    [
        (
            "<p>Thanks for your time,</p><p><strong>Jordan Lloyd</strong></p>",
            ["Jordan Lloyd"],
        ),
        ("<p><em>— Jamie Monroe, MD</em></p>", ["Jamie Monroe"]),
        (
            "<p>— ASUO Senator K.J. Brown, ASUO Senator Tory Gardner</p>",
            ["K.J. Brown", "Tory Gardner"],
        ),
        ("<p>— ASUO Senator K.J. Brown, other representatives</p>", []),
        (
            "<p>Signed,</p><p>Jay Barton, ASUO Chair, International</p><p>Student Assn. Co-Director</p><p>Pat Callas, Program VP of Arts</p>",
            ["Jay Barton", "Pat Callas"],
        ),
        ("<p>Signed,</p><p>Jay Barton, ASUO Chair</p><p>and 20 more</p>", []),
        ("<p>See you next week.</p><p>City Council</p>", []),
    ],
)
def test_archive_letter_signatures_are_distinct_from_house_account(
    db, closing, expected
):
    p = article(end=closing)
    p.body = p.body.replace(b'class="author-box"', b'class="well well-small"')
    process(db, p)
    a = record(db)
    assert a["authors"] == expected and a["byline"] == "Emerald"


def test_archive_correction_preserved_separately_from_letter(db):
    process(
        db,
        article(
            end="<p>Sincerely,</p><p>Nandi Banerjee</p><p><strong>Correction:</strong> The meeting starts at six.</p>"
        ),
    )
    a = record(db)
    assert a["publisher_notes"] == ["Correction: The meeting starts at six."]
    assert a["authors"] == ["Nandi Banerjee"] and "Correction:" not in a["body"]


def test_multiple_printed_roles_for_one_signer_keep_both_rows(db):
    p = article(
        end="<p>Signed,</p><p>Joan Gomez, ASUO President</p><p>Jack Moore, Club Secretary</p><p>Joan Gomez, Finance Chair</p>"
    )
    process(db, p)
    a = record(db)
    assert a["authors"] == ["Joan Gomez", "Jack Moore"]
    assert (
        "repeated_signature" in a["review_flags"] and a["body"].count("Joan Gomez") == 2
    )


@pytest.mark.parametrize(
    ("signature", "names"), [("Taylor Roy", ["Taylor Roy"]), ("City Council", [])]
)
def test_standalone_signature_requires_publisher_letter_card(db, signature, names):
    title = "Letter: Winter hours"
    path = LIST + "letters-to-the-editor/"
    p = index(title, heading="Letters to the Editor")
    process(db, replace(p, url=path))
    process(db, article(title, end=f"<p>{signature}</p>"))
    a = record(db)
    assert a["authors"] == names
    assert ("standalone_letter_signature" in a["review_flags"]) == bool(names)


@pytest.mark.parametrize("emphasis", [True, False])
def test_credited_guest_commentary_keeps_a_separate_student_credit(db, emphasis):
    page = article("Guest Viewpoint: Evening service")
    lead = "This guest commentary was submitted by University of Oregon math student Jo Lee."
    call = "If you have a guest viewpoint on transit, email your submission to Emerald Opinion Editor Tom Chen."
    opening = f"<p><em>{lead}</em></p>" if emphasis else f"<p>{lead}</p>"
    page.body = page.body.replace(b"<p>Many", opening.encode() + b"<p>Many").replace(
        b"closes.</p>", f"closes.</p><p><em>{call}</em></p>".encode()
    )
    assert process(db, page) == "accepted"
    a = record(db)
    assert a["byline"] == "Emerald"
    if emphasis:
        assert a["authors"] == ["Jo Lee"] and a["author_type"] == "student"
        assert a["publisher_notes"] == [lead, call]
        assert lead not in a["body"] and call not in a["body"]
    else:
        assert not a["authors"] and lead in a["body"] and call in a["body"]


def test_submission_requires_matching_heading_role_and_signature():
    title = "UO Adjunct Instructor Jo Lee on evening transit"
    paragraphs = [
        "I write about roads.",
        "The service is scarce.",
        "***",
        "Jo Lee is an adjunct instructor in the English department.",
    ]
    credit = "Posted by Emerald Submissions on Friday, May 3 at 6:35 pm."
    assert wayback.submission_bio(title, paragraphs, credit) == "Jo Lee"
    assert not wayback.submission_bio(
        title.replace("Jo Lee", "Jay Lee"), paragraphs, credit
    )
    assert not wayback.submission_bio(
        title, paragraphs, credit.replace("Submissions", "Staff")
    )
    assert not wayback.submission_bio(title, paragraphs[1:], credit)


def test_verified_category_listing_requires_category_and_post(db):
    title = "Extending service"
    page = document(
        LIST + "column/",
        f"""<h1 class="page-title">Category Archives: <span>Column</span></h1>
        <div id="post-12" class="post category-column category-opinion">
        <h2 class="entry-title"><a href="{CAP}">{title}</a></h2></div>""",
    )
    with pytest.raises(ParseError, match="outside requested category"):
        process(
            db,
            replace(
                page, body=page.body.replace(b"category-opinion", b"category-news")
            ),
        )
    assert process(db, page) == "done"
    with pytest.raises(Excluded):
        process(db, article(title, "Kim Lee", id="post-14"))
    assert process(db, article(title, "Kim Lee")) == "accepted"
    a = record(db)
    assert a["section"] == "Column" and a["genre"] == "column"
    assert a["authors"] == ["Kim Lee"]


def test_embedded_navigation_requires_a_complete_related_link_block(db):
    panel = f"""<div class="well well-small pull-left"><ul class="nav nav-list">
    <li class="nav-header">Related</li>
    <li class="infobox-link"><a href="{LIST}" rel="category tag">Opinion</a></li>
    <li class="infobox-link"><a href="{BASE}{PUBLISHER}/tag/bus/" rel="tag">Transit</a></li>
    </ul></div>"""
    p = article(end="<p>Follow Jo Lee on Twitter @example</p>")
    p.body = p.body.replace(b"<p>Many", panel.encode() + b"<p>Many")
    with pytest.raises(ParseError, match="unrecognized text"):
        process(
            db,
            replace(
                p, body=p.body.replace(b"</ul>", b"<li>Actual argument.</li></ul>")
            ),
        )
    assert process(db, p) == "accepted"
    a = record(db)
    assert a["paragraphs"][0].startswith("Many of us")
    assert "Transit" not in a["body"] and "Related" not in a["body"]
    assert a["publisher_notes"] == ["Follow Jo Lee on Twitter @example"]
    assert "archived_navigation_removed" in a["review_flags"]


def first_layout(day="April 26, 2012", classes="category-opinion category-column"):
    p = CAP.replace("2013/01/24", "2012/04/26")
    return document(
        p,
        f"""
        <link rel="canonical" href="{p}">
        <div id="post-9" class="post-9 post type-post status-publish single {classes}">
          <h2 class="entry-title">A better bus ride</h2>
          <div class="entry-meta">
            <div class="byline">By <span class="author"><a>Jo Lee</a></span></div>
            <div class="timestamp">Published <span class="entry-date">{day}</span></div>
          </div>
          <div class="entry-content">
            <p>Late buses take students home safely.</p>
            <p>We can afford the additional service.</p>
            <div class="snap_nopreview sharing robots-nocontent"><ul>
              <li class="sharing_label">Share this:</li><li>Share by email</li>
            </ul></div>
            <p>Related topics: <a rel="tag" href="{BASE}{PUBLISHER}/topics/buses/">Buses</a>,
            <a rel="tag" href="{BASE}{PUBLISHER}/topics/town/">Town</a></p>
          </div>
          <div>About Jo Lee</div>
        </div>""",
    )


def test_original_emerald_article_checks_full_day_and_embedded_category(db):
    p = first_layout()
    original = SITE.url(wayback.unpack_url(p.url)[1])
    with db.change():
        wayback.queue(db, SITE, p.url)
    row = db.lookup(SITE.key, original)
    with pytest.raises(ParseError, match="dateline"):
        process_page(db, SITE, row, first_layout("April 25, 2012"), 2010, 2026)
    with pytest.raises(Excluded):
        process_page(db, SITE, row, first_layout(classes="category-news"), 2010, 2026)
    with pytest.raises(ParseError, match="topic links"):
        process_page(
            db,
            SITE,
            row,
            replace(p, body=p.body.replace(b"Town</a>", b"Town</a> actual prose")),
            2010,
            2026,
        )
    assert process_page(db, SITE, row, p, 2010, 2026) == "accepted"
    a = db.article(db.lookup(SITE.key, original)["article_id"])
    integrity(a)
    assert a["authors"] == ["Jo Lee"]
    assert a["published"] == "2012-04-26" and a["genre"] == "column"
    assert a["section_labels"] == ["Column", "Opinion"]
    assert a["paragraphs"] == [
        "Late buses take students home safely.",
        "We can afford the additional service.",
    ]


def test_import_clock_only_marks_the_two_matching_machine_readable_fields():
    from src.ingest.opinions.parsing.article_extraction import publication

    fixed = "2011-10-23T22:00:00+00:00"
    fields = {
        "dateline": "October 23, 2011",
        "published_time": fixed,
        "datePublished": fixed,
    }
    flags = []
    assert publication(SITE, fields, flags) == ("2011-10-23", "dateline")
    assert flags == ["fixed_import_time"]
    for site, other in [
        (SITES["ucsd"], fields),
        (SITE, dict(fields, published_time=fixed.replace("22:", "21:"))),
    ]:
        flags = []
        publication(site, other, flags)
        assert "fixed_import_time" not in flags


def test_credit_in_past_tense_on_newer_guest_letter(db):
    credit = "This guest viewpoint was authored by Jo Lee, coordinator at the city transit commission."
    process(db, article(end=f"<p>{credit}</p>"))
    a = record(db)
    assert a["genre"] == "letter" and a["authors"] == ["Jo Lee"]
    assert a["publisher_notes"] == [credit]


def test_pre_transition_satire_requires_an_identified_category(db):
    page = first_layout(
        day="April 26, 2011", classes="category-opinion category-shallot"
    )
    earlier = replace(
        page,
        url=page.url.replace("/2012/", "/2011/"),
        body=page.body.replace(b"/2012/", b"/2011/"),
    )
    original = wayback.unpack_url(earlier.url)[1]
    with db.change():
        db.enqueue(
            SITE, original, priority=16, exclusion="outside reviewed archive layout"
        )
        wayback.queue(db, SITE, earlier.url)
    row = db.lookup(SITE.key, SITE.url(original))
    assert row["status"] == "queued" and row["series"] == earlier.url
    assert process_page(db, SITE, row, earlier, 2010, 2026) == "accepted"
    a = db.article(db.lookup(SITE.key, SITE.url(original))["article_id"])
    integrity(a)
    assert a["genre"] == "satire" and a["section"] == "Shallot"
    assert a["published"] == "2011-04-26"
    with pytest.raises(ParseError):
        wayback.unpack_url(earlier.url.replace("/2011/", "/2009/"))


def catalog_response(second=None, headers=None):
    from src.ingest.opinions.archives import wayback_cdx_index as cdx

    original = "http://dailyemerald.com:80/section/opinion/"
    data = [cdx.FIELDS, [STAMP, original, "text/html", "200", "B" * 32]]
    if second is not None:
        data.append(second)
    return Page(cdx.request(2013), 200, json.dumps(data).encode(), headers or {})


@pytest.mark.parametrize("block", ["publisher", "archive", ""])
def test_catalog_and_index_share_the_archive_delay_and_enforce_both_policies(db, block):
    from src.ingest.opinions.archives import wayback_cdx_index as cdx

    with db.change():
        wayback.queue_catalog(db, SITE, 2013)
        wayback.queue_catalog(db, SITE, 2013)
    calls = []
    elapsed = [1000000]

    async def delay(t):
        elapsed[0] += t

    async def request(url, headers):
        calls.append((url, elapsed[0]))
        if url.endswith("/robots.txt"):
            who = "archive" if "web.archive.org" in url else "publisher"
            rule = "Disallow: /" if block == who else "Crawl-delay: 9"
            return Page(url, 200, ("User-agent: *\n" + rule).encode(), {})
        if url == cdx.request(2013):
            return catalog_response(
                [
                    STAMP.replace("124500", "153400"),
                    PUBLISHER + "/section/opinion/",
                    "text/html",
                    "200",
                    "B" * 32,
                ]
            )
        assert url == LIST
        return index()

    client = Client(db, clock=lambda: elapsed[0], sleep=delay)
    client.request = request
    row = db.lookup(SITE.key, cdx.request(2013))
    status, _ = asyncio.run(step(db, client, SITE, row, 2010, 2026))
    if block:
        assert status == "failed" and not db.lookup(SITE.key, LIST)
        assert all(url.endswith("robots.txt") for url, _ in calls)
        return
    assert (
        status == "done"
        and db.lookup(SITE.key, cdx.request(2013))["reason"]
        == "1 distinct indexes / 2 captures"
    )
    assert not db.lookup(SITE.key, URL)
    row = db.lookup(SITE.key, LIST)
    assert asyncio.run(step(db, client, SITE, row, 2010, 2026))[0] == "done"
    assert db.lookup(SITE.key, URL)["status"] == "queued"
    assert calls[-1][1] - calls[-2][1] >= 9
    assert (
        db.db.execute("SELECT COUNT(*) FROM urls WHERE kind='web_index'").fetchone()[0]
        == 1
    )


@pytest.mark.parametrize(
    "corrupt",
    [
        [
            "20131213024622",
            "http://other.example/section/opinion/",
            "text/html",
            "200",
            "C" * 32,
        ],
        [
            "20131213024622",
            "http://dailyemerald.com:80@other.example/section/opinion/",
            "text/html",
            "200",
            "D" * 32,
        ],
        [
            "20130230000000",
            PUBLISHER + "/section/opinion/",
            "text/html",
            "200",
            "C" * 32,
        ],
        [
            "20140228000000",
            PUBLISHER + "/section/opinion/",
            "text/html",
            "200",
            "C" * 32,
        ],
        [
            "20131113024622",
            PUBLISHER + "/section/opinion/",
            "text/html",
            "403",
            "C" * 32,
        ],
        ["20131113024622", PUBLISHER + "/section/opinion/", "text/html", "200"],
    ],
)
def test_invalid_catalog_is_atomic(db, corrupt):
    with db.change():
        wayback.queue_catalog(db, SITE, 2013)
    page = catalog_response(corrupt)
    row = db.lookup(SITE.key, page.url)
    with pytest.raises(ParseError):
        process_page(db, SITE, row, page, 2010, 2026)
    assert not db.lookup(SITE.key, LIST)


def test_catalog_cannot_supply_arbitrary_targets_or_bypass_directives(db):
    from src.ingest.opinions.archives import wayback_cdx_index as cdx

    with pytest.raises(ValueError):
        wayback.queue_catalog(db, SITE, 2015)
    p = catalog_response(headers={"x-robots-tag": "nofollow"})
    remote = wayback.host(SITE, p.url)
    assert not remote.url(p.url.replace("opinion", "news"))
    assert not remote.url(LIST)
    with pytest.raises(FetchError):
        cdx.entries(p, p.url)
    with pytest.raises(ParseError, match="truncated"):
        cdx.entries(
            replace(
                p, headers={}, body=json.dumps([cdx.FIELDS] + [[]] * cdx.LIMIT).encode()
            ),
            p.url,
        )
    with db.change():
        wayback.queue_catalog(db, SITE, 2013)
    other = PUBLISHER + "/section/opinion/partners/"
    page = catalog_response([STAMP, other, "text/html", "200", "A" * 32])
    assert (
        process_page(db, SITE, db.lookup(SITE.key, p.url), page, 2010, 2026) == "done"
    )
    assert not db.lookup(SITE.key, BASE + other)


@pytest.mark.parametrize("blocked", [True, False])
@pytest.mark.parametrize("remembered", [True, False])
def test_redirect_to_www_permalink_requires_both_publisher_policies(
    db, blocked, remembered
):
    newer = CAP.replace("http://dailyemerald.com", "https://www.dailyemerald.com")
    with db.change():
        wayback.queue(db, SITE, CAP)
        if remembered:
            db.db.execute(
                "update urls set code=302,redirects=? where url=?",
                (json.dumps([newer]), URL),
            )
    elapsed = [1000000]
    calls = []

    async def delay(t):
        elapsed[0] += t

    async def request(url, headers):
        calls.append(url)
        if url.endswith("/robots.txt"):
            deny = blocked and url == "https://www.dailyemerald.com/robots.txt"
            return Page(url, 200, b"User-agent: *\nDisallow: /" if deny else b"", {})
        if url == CAP:
            return Page(url, 302, b"", {"location": newer})
        assert url == newer
        page = article()
        return replace(
            page, url=newer, body=page.body.replace(CAP.encode(), newer.encode())
        )

    client = Client(db, clock=lambda: elapsed[0], sleep=delay)
    client.request = request
    status, _ = asyncio.run(
        step(db, client, SITE, db.lookup(SITE.key, URL), 2010, 2026)
    )
    assert SITE.base + "/robots.txt" in calls
    assert "https://www.dailyemerald.com/robots.txt" in calls
    assert (CAP in calls) != remembered
    assert json.loads(db.lookup(SITE.key, URL)["redirects"]) == [newer]
    if blocked:
        assert status == "failed" and newer not in calls
    else:
        assert status == "accepted" and calls[-1] == newer
        a = record(db)
        assert a["canonical_url"] == URL and a["source_archive"] == newer
        assert a["original_url"].startswith("https://www.dailyemerald.com/")


def test_no_unobserved_or_looping_archive_variants(db):
    www = CAP.replace("http://dailyemerald.com", "https://www.dailyemerald.com")
    process(db, index())
    for hops in [
        [www, CAP],
        [www, www],
        [www, www + "other/"],
        [www.replace("campus-transit", "other")],
        [LIST],
    ]:
        assert not wayback.publisher_redirect(CAP, hops)
    assert not wayback.publisher_redirect(www, [CAP])
    with pytest.raises(ParseError, match="wrong publisher"):
        process(db, replace(article(), url=www))


def test_archive_account_template_verifies_bookmark_and_comments_boundary(db):
    p = document(
        CAP,
        f"""
      <link rel="canonical" href="{CAP}">
      <div class="vw-page-content">
        <article class="post-12 post type-post status-publish category-opinions">
          <div class="vw-post-categories">
            <a href="{BASE}{PUBLISHER}/section/opinions/" rel="category">Opinion</a>
          </div>
          <div class="entry-content">
            <h1 class="entry-title">The cost of a bus pass</h1>
            <div class="vw-post-meta">
              <a class="author" rel="author">Daily Emerald Archives</a> —
              <a class="vw-post-date updated" href="{CAP}" rel="bookmark">January 24, 2013</a>
            </div>
            <p>Students should have access to cheaper fares.</p>
            <h3>Comments on the new proposal</h3>
            <p>Current routes already serve most of the town.</p>
            <h3>Comments</h3><p>Tell us what you think:</p>
            <div class="fb-comments"></div>
            <div class="yarpp-related">Related posts: An unrelated story.</div>
          </div>
        </article>
      </div>""",
    )
    with pytest.raises(ParseError, match="comments boundary"):
        process(
            db,
            replace(
                p, body=p.body.replace(b"Tell us what you think:", b"Do not remove me.")
            ),
        )
    with pytest.raises(ParseError, match="bookmark"):
        process(db, replace(p, body=p.body.replace(b'rel="bookmark"', b'rel="other"')))
    with pytest.raises(ParseError, match="dateline"):
        process(db, replace(p, body=p.body.replace(b"January 24", b"January 25")))
    assert process(db, p) == "accepted"
    a = record(db)
    assert a["published"] == "2013-01-24" and a["section"] == "Opinion"
    assert a["byline"] == "Daily Emerald Archives" and a["authors"] == []
    assert "Comments on the new proposal" in a["body"]
    assert "Tell us what" not in a["body"] and "unrelated" not in a["body"]


def test_featured_image_template_excludes_metadata_counters(db):
    p = document(
        CAP,
        f"""
      <link rel="canonical" href="{CAP}">
      <div class="vw-page-content">
      <article class="post-12 post type-post status-publish category-opinions">
        <div class="vw-post-categories">
          <a href="{BASE}{PUBLISHER}/section/opinions/" rel="category">Opinion</a>
        </div>
        <h1 class="entry-title">Green: The cost of a bus pass</h1>
        <div class="vw-post-meta">
          <div class="vw-post-meta-left">
            <a class="author" rel="author">Jo Green</a> —
            <a class="vw-post-date" href="{CAP}" rel="bookmark">January 24, 2013</a>
          </div><div class="vw-post-meta-right">1203 0 18</div>
        </div><div class="vw-featured-image">Photo credit</div>
        <div class="entry-content">
          <p>Students should have access to cheaper fares on longer routes.</p>
          <h3>Comments</h3><p>Tell us what you think:</p>
          <div class="fb-comments"></div><div class="yarpp-related">Related posts: Other stories.</div>
        </div>
      </article></div>""",
    )
    assert process(db, p) == "accepted"
    a = record(db)
    assert a["authors"] == ["Jo Green"] and a["genre"] == "column"
    assert a["body"] == "Students should have access to cheaper fares on longer routes."
    printed = json.loads(a["date_evidence"])["archive_dateline"]
    assert printed == "Jo Green — January 24, 2013"
    assert (
        wayback.archived_credit(
            {"authors": [], "genre": "opinion", "byline": "Daily Emerald"}, printed
        )
        == "Jo Green"
    )
