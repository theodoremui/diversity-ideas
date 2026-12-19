"""Migration checks for Guardian ledes, using synthetic publisher records."""

import json
from dataclasses import replace

import pytest
from test_extract import CONTENT, END, START, article
from test_supplements import submit

from src.ingest.opinions.papers import guardian_introductions as guardian
from src.ingest.opinions.quality.integrity_checks import check_frontier, integrity
from src.ingest.opinions.parsing.article_extraction import ParseError, guardian_letter_authors
from src.ingest.opinions.collect.publisher_client import Page
from src.ingest.opinions.config.newspaper_sites import SITES
from src.ingest.opinions.storage.progress_store import Store, digest

SITE = SITES["ucsd"]
LEAD = "I planted a row of flowers outside the student center last year."
DECK = "A newly funded campus garden has broad support."


def main_page(content=CONTENT):
    p = article(
        "ucsd",
        author="",
        contents=content,
        date_tag='<meta property="article:published_time" content="2012-04-17T12:00:00-07:00">'
        '<meta property="article:modified_time" content="2012-04-17T13:00:00-07:00">',
    )
    p.url = p.url.replace("2018", "2012")
    return p


def post(content=LEAD, **changes):
    return {
        "id": 40,
        "link": main_page().url,
        "date": "2012-04-17T12:00:00",
        "modified_gmt": "2012-04-17T20:00:00",
        "categories": [8],
        "excerpt": {"rendered": f"<p>{content}</p>", "protected": False},
        **changes,
    }


def index(posts, number=1, pages=1, total=None):
    return Page(
        guardian.url(SITE, number),
        200,
        json.dumps(posts).encode(),
        {
            "x-wp-total": str(len(posts) if total is None else total),
            "x-wp-totalpages": str(pages),
        },
    )


def test_supplement_after_restart_and_idempotence(tmp_path):
    main = main_page()
    with Store(tmp_path) as s:
        guardian.seed(s, SITE, 2010, 2026)
        assert not s.lookup(SITE.key, guardian.url(SITE, 1))
        assert submit(s, SITE, main) == "accepted"
        guardian.seed(s, SITE, 2010, 2026)
    with Store(tmp_path) as s:
        p = index([post("<span>I</span>" + LEAD[1:])])
        assert submit(s, SITE, p) == "done"
        row = s.lookup(SITE.key, main.url)
        a = s.article(row["article_id"])
        assert a["source_archive"] == p.url and a["source_hash"] == digest(main.body)
        assert a["paragraphs"] == [LEAD, START, END] and a["source_matches"]
        assert "publisher_excerpt_lead" in a["review_flags"]
        assert a["extraction_status"] == "review"
        assert (
            digest(p.body)
            in s.db.execute(
                "SELECT detail FROM notes WHERE category='introductory text'"
            ).fetchone()[0]
        )
        guardian.seed(s, SITE, 2010, 2026)
        assert s.lookup(SITE.key, p.url)["status"] == "done"
        assert submit(s, SITE, p) == "done" and s.article(row["article_id"]) == a
        integrity(a)
        check_frontier(s)


@pytest.mark.parametrize(
    "snippet,content,mode",
    [
        (DECK, CONTENT, "deck"),
        (LEAD, CONTENT, "lead"),
        (
            "The editor wondered what our students would choose",
            "<p>when the vote was held on Tuesday.</p>" + CONTENT,
            "split",
        ),
        ("BY ALEX RIVERA</p><p>A.S. Campuswide Senator</p><p>" + LEAD, CONTENT, "lead"),
        ("A short question for the whole campus?</p><p>" + DECK, CONTENT, "lead"),
    ],
)
def test_placement_and_guest_credits(tmp_path, snippet, content, mode):
    with Store(tmp_path) as s:
        main = main_page(content)
        submit(s, SITE, main)
        guardian.seed(s, SITE, 2010, 2013)
        submit(s, SITE, index([post(snippet, modified_gmt="2012-04-17T13:00:00")]))
        a = s.article(s.lookup(SITE.key, main.url)["article_id"])
        integrity(a)
        assert "publisher_excerpt_" + mode in a["review_flags"]
        assert a["paragraphs"][-2:] == [START, END]
        if mode == "deck":
            assert a["subtitle"] == snippet and snippet not in a["body"]
        if mode == "split":
            assert a["paragraphs"][0] == snippet + " when the vote was held on Tuesday."
        if snippet.startswith("BY"):
            assert a["authors"] == ["ALEX RIVERA"]
            assert a["paragraphs"][0] == LEAD


@pytest.mark.parametrize(
    "entry",
    [
        post(START),
        post(START + " " + END),
        post("An image.</p><p>" + START),
        post(LEAD + " […]"),
        post(LEAD + "..."),
        post(LEAD + "<img src='/g.png'>"),
        post(LEAD + "<script>stop()</script>"),
        post(modified_gmt="2014-01-01T02:00:00"),
        post(date="2012-04-17T12:00:30"),
        post(link=SITE.url("/2012/04/17/other/")),
    ],
)
def test_skip_truncation_overlap_or_wrong_revision(tmp_path, entry):
    with Store(tmp_path) as s:
        main = main_page()
        submit(s, SITE, main)
        guardian.seed(s, SITE, 2010, 2026)
        assert submit(s, SITE, index([entry])) == "done"
        a = s.article(s.lookup(SITE.key, main.url)["article_id"])
        assert not a["subtitle"] and a["paragraphs"] == [START, END]
        assert (
            a["source_archive"] == SITE.base
            and s.db.execute("SELECT count(*) FROM articles").fetchone()[0] == 1
        )


def test_index_rejects_restrictions_unrelated_data_and_changed_pagination(tmp_path):
    with pytest.raises(ValueError):
        guardian.url(replace(SITE, access="metadata"), 1)
    with Store(tmp_path) as s:
        submit(s, SITE, main_page())
        guardian.seed(s, SITE, 2010, 2026)
        for p in (
            index([]),
            index([post()], total=50),
            index([post(), post()]),
            index([post(categories=[17])]),
            index([post(link="https://elsewhere.invalid/")]),
            index([post(date="2012-04-18T12:00:00")]),
            index([post(excerpt={"protected": True, "rendered": LEAD})]),
            index([post(excerpt=None)]),
            replace(index([post()]), headers={"x-robots-tag": "noarchive"}),
            replace(index([post()]), headers={"x-robots-tag": "nofollow"}),
        ):
            with pytest.raises(ParseError):
                submit(s, SITE, p)
        assert s.lookup(SITE.key, guardian.url(SITE, 1))["status"] == "queued"


def test_index_has_bounded_paging_and_rejects_repetition(tmp_path, monkeypatch):
    monkeypatch.setattr(guardian, "PAGE_SIZE", 1)
    with Store(tmp_path) as s:
        submit(s, SITE, main_page())
        guardian.seed(s, SITE, 2010, 2026)
        assert submit(s, SITE, index([post()], pages=2, total=2)) == "done"
        assert s.lookup(SITE.key, guardian.url(SITE, 2))["status"] == "queued"
        with pytest.raises(ParseError, match="repeated"):
            submit(s, SITE, index([post()], number=2, pages=2, total=2))
        other = post(id=41, link=SITE.url("/2012/04/17/other/"))
        assert submit(s, SITE, index([other], number=2, pages=2, total=2)) == "done"
        assert not s.lookup(SITE.key, guardian.url(SITE, 3))
        check_frontier(s)


def unclassified(store, main, entry):
    with store.change():
        store.enqueue(SITE, main.url, section="Archive search", priority=14)
        guardian.seed_openings(store, SITE, 2010)
    source = guardian.url(SITE, 1, guardian.UNCATEGORIZED)
    page = replace(index([entry]), url=source)
    assert submit(store, SITE, page) == "done"
    return page


def test_migrated_letter_needs_both_the_intro_and_signed_html(tmp_path):
    main = main_page(CONTENT + "<p>— Mo Lee</p><p>Junior, Garden College</p>")
    main.body = main.body.replace(
        b"Editorial: Support the garden", b"Funding for gardens"
    )
    opening = "Dear Editor, " + LEAD
    with Store(tmp_path) as s:
        page = unclassified(s, main, post(opening, categories=[1]))
        assert not s.lookup("ucsd", main.url)["article_id"]
    with Store(tmp_path) as s:
        assert submit(s, SITE, main) == "accepted"
        a = s.article(s.lookup("ucsd", main.url)["article_id"])
        assert a["section"] == "Uncategorized" and a["genre"] == "letter"
        assert a["authors"] == ["Mo Lee"] and a["author_type"] == "student"
        assert a["paragraphs"][:3] == [opening, START, END]
        assert a["source_archive"] == page.url and a["source_hash"] == digest(main.body)
        assert "publisher_excerpt_lead" in a["review_flags"]
        detail = s.db.execute(
            "SELECT detail FROM notes WHERE category=?", (guardian.LETTER,)
        ).fetchone()[0]
        assert json.loads(detail)["sha256"] == digest(page.body)
        integrity(a)
        check_frontier(s)


def test_matching_post_clocks_do_not_overwrite_the_printed_issue_date(tmp_path):
    main = main_page(CONTENT + "<p>— Mo Lee</p>")
    main.body = main.body.replace(
        b"<body>",
        b'<body><span class="sno-story-date"><span class="time-wrapper">Apr 16, 2012</span></span>',
    )
    with Store(tmp_path) as s:
        unclassified(s, main, post("Dear Editor, " + LEAD, categories=[1]))
        assert submit(s, SITE, main) == "accepted"
        a = s.article(s.lookup("ucsd", main.url)["article_id"])
        assert a["date_source"] == "dateline" and a["published"] == "2012-04-16"
        assert "conflicting_dates" in a["review_flags"]
        assert json.loads(a["date_evidence"])["url"] == "2012-04-17"
        integrity(a)


@pytest.mark.parametrize(
    "ending,student",
    [
        (["We can do this. —Mo Lee Sophomore, Garden College"], True),
        (["Mo Lee", "3rd year UCSD Student"], True),
        (["— Mo Lee", "Sixth College, Class of 2012"], True),
        (["— Mo Lee", "Sixth College, Class of 2009"], False),
        (["— Mo Lee", "UC Berkeley student", "4th year, Linguistics"], True),
        (["— Mo Lee", "Computer Science Graduate Student"], True),
        (["— Mo Lee", "Former Graduate Student"], False),
        (["Mo Lee", "Revelle College", "Class of 2014", "San Diego, CA"], True),
        (["—Mo Lee,", "Alumnus, ‘98"], False),
        (["—Mo Lee, Esq. Alumnus ‘98"], False),
        (["— Mo Lee (D-San Diego)", "Assembly Majority Leader"], False),
    ],
)
def test_printed_correspondent_credits(ending, student):
    assert guardian_letter_authors(["Dear Editor,", LEAD, *ending], "2012-04-17") == (
        ["Mo Lee"],
        student,
    )


def test_joint_letter_requires_a_student_role_for_every_signer():
    letter = ["Dear Editor,", LEAD, "—Mo Lee", "Garden College Senior", "—Kim Patel"]
    names = ["Mo Lee", "Kim Patel"]
    assert guardian_letter_authors([*letter, "Sophomore, Revelle College"]) == (
        names,
        True,
    )
    assert guardian_letter_authors([*letter, "Professor of English"]) == (names, False)
    assert guardian_letter_authors([*letter, "Sophomore", "Dear Editor,", END]) == (
        names,
        False,
    )


def test_do_not_assume_a_quotation_or_alumni_credit_is_a_current_student():
    for ending in [
        ["We can do this. —Mo Lee"],
        ["Mo Lee", "Revelle College", "Class of 2004", "San Diego, CA"],
    ]:
        assert guardian_letter_authors(
            ["Dear Editor,", LEAD, *ending], "2012-04-17"
        ) == ([], False)


@pytest.mark.parametrize("problem", ["clock", "signature", "overlap"])
def test_migrated_letter_uncorroborated_intro_cannot_create_an_article(
    tmp_path, problem
):
    signature = "" if problem == "signature" else "<p>— Mo Lee</p>"
    main = main_page(CONTENT + signature)
    opening = "Dear Editor, " + (START if problem == "overlap" else LEAD)
    entry = post(opening, categories=[1])
    if problem == "clock":
        entry["modified_gmt"] = "2014-01-01T00:00:00"
    with Store(tmp_path) as s:
        unclassified(s, main, entry)
        with pytest.raises(ParseError, match="revision|signature|overlapping"):
            submit(s, SITE, main)
        assert not s.lookup("ucsd", main.url)["article_id"]


def test_uncategorized_intro_index_has_a_strict_boundary_and_order(tmp_path):
    with Store(tmp_path) as s:
        main = main_page()
        with s.change():
            guardian.seed_openings(s, SITE, 2014)
        source = guardian.url(SITE, 1, guardian.UNCATEGORIZED)
        assert not s.lookup("ucsd", source)
        with s.change():
            guardian.seed_openings(s, SITE, 2013)
        entry = post(categories=[1])
        for bad in [
            [post()],
            [
                post(
                    categories=[1],
                    date="2013-07-01T00:00:00",
                    link=SITE.url("/2013/07/01/story/"),
                )
            ],
            [entry, post(id=41, categories=[1], link=SITE.url("/2012/04/17/reply/"))],
        ]:
            with pytest.raises(ParseError, match="unverified"):
                submit(s, SITE, replace(index(bad), url=source))
        page = unclassified(
            s,
            main,
            post(
                "A reporter read the words Dear Editor, followed by a response.",
                categories=[1],
            ),
        )
        assert page.url == source and s.lookup("ucsd", main.url)["priority"] == 14
        assert not s.db.execute(
            "select * from notes where category=?", (guardian.LETTER,)
        ).fetchone()
