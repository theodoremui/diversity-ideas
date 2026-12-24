"""Synthetic, original text only. No network or publisher content in these tests."""

import json

import pytest

from src.ingest.opinions.parsing.article_extraction import (
    Excluded,
    ParseError,
    extract,
    parsed_date,
    publication,
)
from src.ingest.opinions.collect.publisher_client import Page
from src.ingest.opinions.config.newspaper_sites import SITES, year_month_day

START = "Students voted on the garden proposal after a long public hearing."
END = "I hope that our campus can finally grow its own fresh vegetables."
CONTENT = f"""<p>Students voted on the <i>garden</i> proposal after a long public hearing.</p>
    <aside><p>Other articles</p></aside><div class="advertisement"><p>Buy today</p></div>
    <div class="related-stories"><p>Another story</p></div>
    <figure><p>A photograph by someone else</p></figure>
    <p>{END}</p><div class="pp-multiple-authors-wrapper"><p>View all posts</p></div>"""

BODIES = {
    "brown": (
        "article/2018/04/garden",
        '<article class="full-article"><div class="article-content">{}</div></article>',
    ),
    "cornell": (
        "article/2018/04/garden",
        '<article class="full-article"><div class="article-content">{}</div></article>',
    ),
    "dartmouth": (
        "article/2018/04/garden",
        '<article class="full-article"><div class="article-content arx-content">{}</div></article>',
    ),
    "harvard": (
        "article/2018/4/17/garden/",
        '<div id="root"><div class="css-85imjw">{}</div></div>',
    ),
    "princeton": (
        "article/2018/04/garden",
        '<article class="full-article"><div class="article-content">{}</div></article>',
    ),
    "stanford": (
        "2018/04/17/garden/",
        '<article><div class="e-con-inner"><p>Unrelated headline</p></div><div class="elementor-widget-theme-post-content">{}</div></article>',
    ),
    "northwestern": (
        "2018/04/17/opinion/garden/",
        '<div id="sno-story-body-content">{}</div>',
    ),
    "upenn": (
        "article/2018/04/garden",
        '<article class="full-article"><div class="article-content">{}</div></article>',
    ),
    "yale": (
        "blog/2018/04/17/garden/",
        '<div id="article-content"><article><div class="article-header"><p>News</p></div><div class="article-body">{}</div></article></div>',
    ),
    "swarthmore": (
        "2018/04/17/garden/",
        '<article><div class="entry-content single56__content">{}</div></article>',
    ),
    "ucdavis": (
        "2018/4/17/garden",
        '<article><div class="tdb_single_content">{}</div></article>',
    ),
    "ucla": ("2018/04/17/garden/", '<div class="css-5xst8t">{}</div>'),
    "ucr": ("1234/garden/", '<article><div class="td-post-content">{}</div></article>'),
    "ucsantacruz": (
        "2018/04/17/garden/",
        '<div class="post-content post-single-content">{}</div>',
    ),
    "ucsb": ("2018-04-17/garden/", '<article><div class="prose">{}</div></article>'),
    "ucsd": ("2018/04/17/garden/", '<span class="storycontent">{}</span>'),
    "uoregon": ("12345/opinion/garden/", '<div id="sno-story-body-content">{}</div>'),
    "utaustin": (
        "2018/04/17/garden/",
        '<div class="sno-story-body"><div id="sno-story-body-content">{}</div></div>',
    ),
    "uwmadison": (
        "opinion/column/2018/04/17/garden/",
        '<div id="sno-story-body-content">{}</div>',
    ),
}


def article(
    school,
    *,
    contents=CONTENT,
    head="",
    date_tag='<meta property="article:published_time" content="2018-04-17T12:00:00Z">',
    author="Editorial Board",
):
    site = SITES[school]
    path, template = BODIES[school]
    html = f'''<html><head><meta property="og:title" content="Editorial: Support the garden">
        <meta name="author" content="{author}">{date_tag}{head}</head>
        <body><nav><p>Read the news</p></nav>{template.format(contents)}
        <footer>Copyright © 2018 Test publisher. All rights reserved.</footer></body></html>'''
    return Page(site.url("/" + path), 200, html.encode(), {})


@pytest.mark.parametrize("school", sorted(SITES))
def test_all_layouts(school):
    page = article(school)
    out = extract(SITES[school], page)
    assert out["body"] == START + "\n\n" + END
    assert out["published"] == "2018-04-17"
    assert out["paragraphs"] == [START, END]
    assert out["author_type"] == "editorial_board" and out["genre"] == "editorial"
    assert out["canonical_url"] == page.url and out["source_matches"]
    assert out["word_count"] == len(START.split()) + len(END.split())
    if school == "upenn":
        assert "Copyright" in out["rights_notice"]


@pytest.mark.parametrize(
    ("school", "contents"),
    [
        (
            "cornell",
            f"""Students <em>voted</em> on the garden proposal after a long public hearing.
            <div class="row">Nearby story</div><div align="right">Photo credit</div>
            <div><p>We need more space.</p>Consider <a href="/green">this park</a>.
            <br><br>{END}</div><div class="newsletter">Subscribe</div>""",
        ),
        (
            "utaustin",
            f"""<blockquote style="margin:0"><div style="color:black">
            <div style="line-height:20pt">{START}</div>
            <div style="line-height:20pt" class="sidebar">Local advertisements</div>
            <div style="line-height:20pt">We need more space.<p>Consider this park.</p>
            {END}</div></div></blockquote>""",
        ),
        (
            "uoregon",
            f"""<p>{START}</p><div class="entrybody">We need more space.<br><br>
            Consider <span>this park</span>.<br><br>{END}</div>""",
        ),
    ],
)
def test_preserve_prose_between_mixed_blocks(school, contents):
    out = extract(SITES[school], article(school, contents=contents))
    assert out["paragraphs"] == [
        START,
        "We need more space.",
        "Consider this park.",
        END,
    ]
    assert out["source_matches"]
    assert "possible_omission" not in out["review_flags"]


@pytest.mark.parametrize("school", sorted(SITES))
def test_missing_body(school):
    with pytest.raises(ParseError):
        extract(SITES[school], article(school, contents="<p>ADVERTISEMENT</p>"))


def test_emerald_modal_photo_omits_the_other_story_preview():
    modal = """<div class="sfiphotowrap modal-photo"><img src="/pic">
        <div class="photocaption"><p>The museum has a new meeting place …</p></div>
        </div>"""
    a = extract(SITES["uoregon"], article("uoregon", contents=CONTENT + modal))
    assert a["paragraphs"] == [START, END] and a["source_matches"]
    assert "possibly_truncated" not in a["review_flags"]
    with pytest.raises(ParseError, match="missing or truncated"):
        extract(SITES["uoregon"], article("uoregon", contents=modal))


def test_aggie_both_end_credits_and_text_must_match_to_remove_a_draft_copy():
    deck = "More neighbors have asked for plots."
    credit = "By KAI GREEN — kg@example.org"
    body = f"<p>{credit}</p>{CONTENT}<p>Written by: Kai Green — kg@example.org</p>"
    labels = (
        "<p>Slug: 180401_garden_op</p><p>Edits: AB CD</p><p>Notes:</p>"
        "<p>Title: Column</p><p>Headline: Editorial: Support the garden</p>"
        f"<p>Layercake: {deck}</p>"
    )

    def render(second):
        contents = f"<p><strong>{deck}</strong></p>" + body + labels + second
        return extract(
            SITES["ucdavis"], article("ucdavis", contents=contents, author="")
        )

    a = render(body)
    assert a["paragraphs"] == [START, END]
    assert a["publisher_notes"][0].startswith("Slug:")
    assert a["authors"] == ["KAI GREEN"] and a["genre"] == "column"
    assert a["source_matches"] and "repeated_source_block" in a["review_flags"]
    revised = render(body.replace("Students", "Local students"))
    assert "repeated_source_block" not in revised["review_flags"]
    assert "Local students" in revised["body"]


def test_aggie_production_sheet_reveals_older_guest_byline_and_deck():
    prefix = (
        "<p>120714_op_ 1Guest</p><p>Headline: Guest Opinion</p>"
        "<p>Layercake: More students could benefit</p><p>By LEE V. ROSS</p>"
    )
    page = article("ucdavis", contents=prefix + CONTENT, author="")
    page.body = page.body.replace(b"Editorial: Support the garden", b"Guest Opinion")
    a = extract(SITES["ucdavis"], page)
    assert a["paragraphs"] == [START, END]
    assert a["authors"] == ["LEE V. ROSS"] and a["byline"] == "By LEE V. ROSS"
    assert a["subtitle"] == "More students could benefit"
    assert len(a["publisher_notes"]) == 3
    assert "production_labels" in a["review_flags"]


def test_aggie_keep_complete_contact_when_two_copies_are_identical():
    prose = CONTENT + "<p>The last meeting is on Thursday.</p>"
    contents = (
        prose
        + "<p>You can reach</p>"
        + prose
        + "<p>You can reach DANA KING at dk@example.org.</p>"
    )
    a = extract(SITES["ucdavis"], article("ucdavis", contents=contents, author=""))
    assert len(a["paragraphs"]) == 3 and a["body"].count(START) == 1
    assert a["authors"] == ["DANA KING"]
    assert (
        len(a["publisher_notes"]) == 1 and "repeated_source_block" in a["review_flags"]
    )


def test_metadata_and_url_precision():
    site = SITES["cornell"]
    a = extract(
        site,
        article(
            "cornell",
            date_tag='<meta property="article:modified_time" content="2026-01-03">',
        ),
    )
    assert a["published"] == "2018-04" and a["date_precision"] == "month"
    assert a["modified"] == "2026-01-03"
    assert year_month_day("https://foo.com/2019/2/71/o") == ""
    assert year_month_day("https://foo.com/2019/2/1-plan") == "2019-02"
    assert year_month_day("https://foo.com/2019-02-01/o") == "2019-02-01"
    for value, expected in [
        ("2018", "2018"),
        ("Oct. 2019", "2019-10"),
        ("Published Sept. 2, 2018", "2018-09-02"),
        ("2021-03-03T01:01:11+00:00", "2021-03-02"),
        ("02/29/20 4:15pm", "2020-02-29"),
        ("Feb 29, 2019", ""),
    ]:
        assert parsed_date(value, site) == expected
    assert publication(site, {"datePublished": "2021"}, [])[0] == "2021"
    with pytest.raises(ParseError):
        publication(site, {"dateCreated": "2016", "dateModified": "2022"}, [])
    with pytest.raises(Excluded):
        publication(site, {"datePublished": "2009-09-09"}, [])
    with pytest.raises(Excluded):
        publication(site, {"datePublished": "2030-09-09"}, [])


@pytest.mark.parametrize(
    ("school", "path"),
    [
        ("northwestern", "/2018/11/19/opinion/a-campus-column/"),
        ("uwmadison", "/opinion/column/2017/10/18/a-campus-column/"),
    ],
)
def test_midwest_site_dates_and_article_paths(school, path):
    site = SITES[school]
    assert site.is_article(site.url(path))
    assert parsed_date("2021-03-03T06:30:00+00:00", site) == "2021-03-03"


def test_nested_json_displayed_date_and_author():
    data = {
        "@graph": [
            {
                "@type": "NewsArticle",
                "datePublished": "2018-04-16",
                "author": [{"name": "Jamie Lee"}, {"name": "Noor Oak"}],
            }
        ]
    }
    page = article(
        "dartmouth",
        head=f'<script type="application/ld+json">{json.dumps(data)}</script>',
        contents=f'<span class="can-localize">Published April 17, 2018</span><p>{START}<br><br>{END}</p>',
    )
    out = extract(SITES["dartmouth"], page)
    assert (
        out["published"] == "2018-04-17" and "conflicting_dates" in out["review_flags"]
    )
    assert out["authors"] == ["Jamie Lee", "Noor Oak"]
    assert out["paragraphs"] == [START, END]


def test_aggie_signers_need_complete_credits_for_a_single_piece():
    def read(*lines, heading="Letter to the Editor", author=""):
        contents = CONTENT + "".join(f"<p>{line}</p>" for line in lines)
        page = article("ucdavis", contents=contents, author=author)
        page.body = page.body.replace(b"Editorial:", heading.encode() + b":")
        return extract(SITES["ucdavis"], page)

    block = [
        "Ari Test",
        "Entomology graduate student",
        "Jo Lee",
        "Third-year math major",
    ]
    group = read(*block)
    assert not group["byline"] and group["authors"] == ["Ari Test", "Jo Lee"]
    assert group["author_type"] == "student" and group["paragraphs"][-4:] == block
    assert {"author_in_signature", "missing_byline"} <= set(group["review_flags"])
    mixed = read("Ari Test, Professor of History", "Jo Lee, Third-year math major")
    assert mixed["authors"] == group["authors"] and mixed["author_type"] == "unknown"
    assert "mixed_author_roles" in mixed["review_flags"]
    assert read("Ari Test", "UC Davis Class of 1998")["author_type"] == "unknown"
    assert (
        read("Jo Lee is a UC Davis sophomore history major.", heading="Guest Opinion")[
            "author_type"
        ]
        == "student"
    )
    assert (
        read("Jo Lee is a former student assistant.", heading="Guest Opinion")[
            "author_type"
        ]
        != "student"
    )
    assert read(*block, author="Sam Writer")["authors"] == ["Sam Writer"]
    assert not read(*block, heading="Letters to the Editor")["authors"]
    assert not read(*block[:-1])["authors"]
    assert not read("Shields Library Assistant", "UC Davis Class of 1989")["authors"]
    assert not read("Ari Test", "The president should reconsider.")["authors"]
    assert not read("Ari Test", "and 12 others")["authors"]
    assert not read("Ari Test", "Director of Communications", heading="Editorial")[
        "authors"
    ]


def test_aggie_contributors_in_contacts_and_biographies():
    site = SITES["ucdavis"]

    def read(line):
        page = article("ucdavis", contents=CONTENT + f"<p>{line}</p>", author="")
        page.body = page.body.replace(b"Editorial:", b"Humor:")
        return extract(site, page)

    contact = "You can reach LUIS PÉREZ at writer@example.org or on campus."
    out = read(contact)
    assert out["authors"] == ["LUIS PÉREZ"] and not out["byline"]
    assert out["genre"] == "satire" and out["publisher_notes"] == [contact]
    assert out["paragraphs"] == [START, END]
    assert "author_in_publisher_note" in out["review_flags"]
    credits = [contact, "Graphic by Jamie Test", "Photo by Taylor Example"]
    out = read("</p><p>".join(credits))
    assert out["paragraphs"] == [START, END] and out["publisher_notes"] == credits
    assert out["authors"] == ["LUIS PÉREZ"]
    bio = "JANE DOE is a fourth-year music major."
    out = read(bio)
    assert out["authors"] == ["JANE DOE"] and out["author_type"] == "student"
    assert out["paragraphs"][-1] == bio and "author_in_bio" in out["review_flags"]
    service = "You can contact the help desk at example@example.org."
    out = read(service)
    assert not out["authors"] and out["paragraphs"][-1] == service
    for line, names in (
        ("Send your thoughts to ANNA EXAMPLE at anna@example.org.", ["ANNA EXAMPLE"]),
        ("How is LIN JORDAN doing? Find out at ljordan@example.org.", ["LIN JORDAN"]),
        (
            "Jo Jon Jona JONAH DOE can be reached at editor@example.org. Keep writing!",
            ["JONAH DOE"],
        ),
        ("For more details, contact the editors at info@example.org.", []),
        ("Contact the team about ANNA EXAMPLE and LISA DOE at news@example.org.", []),
        ("“Contact WREN LEE at wlee@example.org,” the dean said.", []),
        ("Contact HELP DESK at helpdesk@example.org.", []),
        ("JANE DOE will visit the garden today.", []),
    ):
        item = read(line)
        assert item["authors"] == names and not item["byline"]
        assert item["paragraphs"][-1] == line
        assert ("author_in_bio" in item["review_flags"]) == bool(names)


def aggie_legacy_page(contents, headline="Support the garden"):
    page = article("ucdavis", contents=contents, author="")
    page.body = page.body.replace(b"Editorial: Support the garden", headline.encode())
    page.body = page.body.replace(b"<p>", b"<p class=overflow-wrap-anywhere>")
    return page


def test_aggie_missing_category_requires_matching_issue_evidence():
    site = SITES["ucdavis"]
    notice = (
        "This column is a part of our 2018 Senior Issue. "
        "The rest of the issue can be found here."
    )
    bio = (
        "Sam Lee served as the arts editor. Sam joined The California Aggie last year."
    )
    html = CONTENT + f"<p>{bio}</p><p>{notice}</p><p></p>"
    out = extract(site, aggie_legacy_page(html), origin="legacy")
    assert out["subsection"] == "Senior Issue" and out["genre"] == "column"
    assert out["publisher_notes"] == [notice] and out["paragraphs"] == [START, END, bio]
    assert out["authors"] == ["Sam Lee"] and not out["byline"]
    assert {"senior_issue_notice", "author_in_bio"} <= set(out["review_flags"])
    for changed in (html.replace("2018", "2017"), html.replace(notice, "")):
        with pytest.raises(ParseError, match="classification unverified"):
            extract(site, aggie_legacy_page(changed), origin="legacy")
    out = extract(
        site, aggie_legacy_page(CONTENT, "Column: Support the garden"), origin="legacy"
    )
    assert out["genre"] == "column" and "classified_by_headline" in out["review_flags"]


def test_aggie_missing_category_distinguishes_satire_from_cartoon():
    site = SITES["ucdavis"]
    notice = "Disclaimer: (This article is humor and/or satire.)"
    out = extract(
        site, aggie_legacy_page(CONTENT + f"<p>{notice}</p>"), origin="legacy"
    )
    assert out["genre"] == "satire" and out["publisher_notes"] == [notice]
    assert "satire_notice" in out["review_flags"]
    cartoon = notice.replace("article", "cartoon")
    credit = "<p>By SAM LEE — sam@example.org</p>"
    with pytest.raises(Excluded, match="cartoon credits"):
        extract(site, aggie_legacy_page(credit + f"<p>{cartoon}</p>"), origin="legacy")
    with pytest.raises(ParseError, match="classification unverified"):
        extract(site, aggie_legacy_page(CONTENT + f"<p>{cartoon}</p>"), origin="legacy")


def test_aggie_series_keeps_each_signed_contribution_in_order():
    html = (
        "<p>Sam Smith, Editor-in-Chief</p><p>By Robin Lee</p>"
        + CONTENT
        + "<p>Robin Lee, Opinion Editor</p><p>By Sam Smith</p>"
        + CONTENT
    )
    result = extract(SITES["ucdavis"], article("ucdavis", contents=html, author=""))
    assert result["authors"] == ["Robin Lee", "Sam Smith"] and not result["byline"]
    assert result["paragraphs"][1] == "By Robin Lee"
    assert result["paragraphs"][5] == "By Sam Smith"


@pytest.mark.parametrize(
    ("credit", "name"),
    [
        ("By ROBIN LEE", "ROBIN LEE"),
        ("Written By : The Editorial board", "The Editorial board"),
    ],
)
def test_bare_aggie_credit(credit, name):
    page = article("ucdavis", contents=f"<p>{credit}</p>" + CONTENT, author="")
    result = extract(SITES["ucdavis"], page)
    assert result["byline"] == credit and result["authors"] == [name]
    assert result["paragraphs"] == [START, END]


def test_aggie_multiple_blocks():
    page = article("ucdavis")
    page.body = page.body.replace(
        BODIES["ucdavis"][1].format(CONTENT).encode(),
        f"""<article><div class="flex flex-col gap-4"><p class="overflow-wrap-anywhere"><strong>A garden</strong></p></div>
            <div class="flex flex-col gap-4"><p class="overflow-wrap-anywhere">By Test Writer — writer@example.test</p>
            {CONTENT}</div></article>""".encode(),
    )
    out = extract(SITES["ucdavis"], page)
    assert out["subtitle"] == "A garden" and out["authors"] == ["Test Writer"]
    assert out["body"].endswith(END)


def test_byline_not_dateline_and_no_assumption_of_student():
    page = article("ucsd", author="")
    page.body = page.body.replace(
        b"<nav>",
        b'<div class="sno-story-byline"><span class="time-wrapper">Apr 17, 2018</span></div><nav>',
    )
    result = extract(SITES["ucsd"], page)
    assert not result["byline"] and result["author_type"] == "unknown"
    assert "missing_byline" in result["review_flags"]
    assert (
        extract(SITES["swarthmore"], article("swarthmore", author="Alex Doe"))[
            "author_type"
        ]
        == "unknown"
    )


def test_unavailable_and_redirects():
    site = SITES["stanford"]
    with pytest.raises(ParseError, match="noarchive"):
        extract(
            site, article("stanford", head='<meta name="robots" content="noarchive">')
        )
    page = article(
        "stanford", head='<link rel="canonical" href="https://unrelated.test/example/">'
    )
    out = extract(site, page)
    assert (
        out["canonical_url"] == page.url and "invalid_canonical" in out["review_flags"]
    )
    assert not site.url("//elsewhere.example/story")


def test_aggie_duplicate_credits_and_clean_names():
    html = f"<p>By K. Smith— ksmith@example.test</p><p>{START}</p><p>{END}</p><p>Written by: K. Smith –– ksmith@example.test</p>"
    record = extract(SITES["ucdavis"], article("ucdavis", contents=html))
    assert record["paragraphs"] == [START, END]
    assert record["authors"] == ["K. Smith"]
    assert record["byline"].startswith("By K. Smith")


def test_related_categories_do_not_identify_current_story():
    page = article("swarthmore", author="Robin")
    page.body = (
        page.body.replace(b"<article>", b'<article class="post category-opinions">')
        .replace(
            b"</article>",
            b'</article><article class="post category-sports category-editorials"></article>',
        )
        .replace(b"Editorial: ", b"")
    )
    record = extract(SITES["swarthmore"], page)
    assert "sports" not in record["section_labels"]
    assert record["genre"] == "opinion"


def test_explicit_bio_and_generic_author():
    from src.ingest.opinions.parsing.article_extraction import author_type, named_guest

    assert (
        author_type(
            "A. Li, Columnist",
            None,
            ["A. Li"],
            ["Li is a chemistry junior from Dallas."],
            "column",
        )
        == "student"
    )
    assert (
        author_type(
            "A. Li, Columnist",
            None,
            ["A. Li"],
            ["Miller is a chemistry junior from Dallas."],
            "column",
        )
        == "unknown"
    )
    assert named_guest(
        "By Guest Author", ["Robin Smith graduated from Ithaca in 2020."]
    ) == ["Robin Smith"]
    assert (
        named_guest("By Guest Author", ["This semester is an interesting one."]) == []
    )


def test_more_specific_section_received_after_acceptance():
    from src.ingest.opinions.parsing.article_extraction import merge_sections

    page = article("utaustin", author="Robin")
    page.body = page.body.replace(b"Editorial: ", b"")
    a = extract(SITES["utaustin"], page)
    merge_sections(SITES["utaustin"], a, ["Columns", "Sports", "Columns"])
    assert a["genre"] == "column"
    assert a["section_labels"].count("Columns") == 1
    assert "Sports" not in a["section_labels"]


def test_cartoon_without_prose_is_not_a_failed_story():
    page = article(
        "uoregon",
        contents='<figure><img src="/panel.png"></figure>',
        author="Robin, Opinion Cartoonist",
    )
    with pytest.raises(Excluded, match="cartoon without prose"):
        extract(SITES["uoregon"], page)
    with pytest.raises(ParseError, match="missing"):
        extract(
            SITES["uoregon"],
            article(
                "uoregon",
                contents='<figure><img src="/picture.png"></figure>',
                author="Robin",
            ),
        )
    page = article(
        "cornell",
        contents='<figure><iframe src="https://example.test/chart"></iframe></figure>',
    )
    page.body = page.body.replace(b"Editorial: Support the garden", b"DATA | Chart")
    with pytest.raises(Excluded, match="interactive feature"):
        extract(SITES["cornell"], page)


def test_dartmouth_cartoon_tag_and_embedded_figure_are_checked_before_pruning():
    site = SITES["dartmouth"]
    tag = '<meta property="article:section" content="Cartoon">'
    art = '<p><figure><img src="/panel.png"><figcaption>Lee Smith</figcaption></figure></p>'
    note = "<p>This cartoon is featured in the 2019 Garden Party special issue.</p>"
    with pytest.raises(Excluded, match="tagged cartoon"):
        extract(site, article(site.key, contents=art, head=tag))
    with pytest.raises(Excluded, match="tagged cartoon"):
        extract(
            site,
            article(
                site.key,
                contents=art,
                head=tag.replace("Cartoon", "cartoon-of-the-day"),
            ),
        )
    with pytest.raises(Excluded, match="special issue cartoon"):
        extract(site, article(site.key, contents=art + note, head=tag))
    with pytest.raises(ParseError, match="missing"):
        extract(site, article(site.key, contents=art))
    with pytest.raises(ParseError, match="missing"):
        extract(site, article(site.key, contents="", head=tag))
    out = extract(site, article(site.key, contents=art + CONTENT, head=tag))
    assert out["paragraphs"] == [START, END]
    assert extract(site, article(site.key, contents=art + note + CONTENT, head=tag))[
        "paragraphs"
    ][-2:] == [START, END]


def test_texan_slideshow_body_keeps_section_headings():
    page = article("utaustin")
    content = f'<div class="sno-story-wrap"><div class="segment-content-area-inner"><div class="segment-heading">Section one</div><div class="segment-body"><p>{START}</p></div></div><div class="segment-content-area-inner"><div class="segment-heading">Section two</div><div class="segment-body"><p>{END}</p></div></div></div>'
    page.body = page.body.replace(
        BODIES["utaustin"][1].format(CONTENT).encode(), content.encode()
    )
    a = extract(SITES["utaustin"], page)
    assert (
        a["paragraphs"] == ["Section one", START, "Section two", END]
        and a["source_matches"]
    )


def test_source_match_respects_order_and_repetitions():
    from src.ingest.opinions.parsing.article_extraction import source_check

    assert source_check("beforegardenoneaftergardentwo", ["garden one", "garden two"])
    assert not source_check("onetwo", ["two", "one"])
    assert not source_check("onetwo", ["one", "one"])


def test_secondary_utc_label_requires_exact_local_corroboration():
    site = SITES["ucr"]
    evidence = {
        "dateline": "April 2, 2024",
        "datePublished": "2024-04-02T13:59:33+00:00",
        "published_time": "2024-04-02T13:59:33+00:00",
        "time": "2024-04-02T06:59:33+00:00",
    }
    flags = []
    assert publication(site, evidence, flags) == ("2024-04-02", "dateline")
    assert flags == []
    assert evidence["time"].endswith("+00:00") and evidence["local_clock_fields"] == [
        "time"
    ]
    mismatch = {k: v for k, v in evidence.items() if k != "local_clock_fields"}
    mismatch["time"] = "2024-04-02T06:59:34+00:00"
    flags = []
    assert publication(site, mismatch, flags) == ("2024-04-02", "dateline")
    assert flags == ["conflicting_dates"]
    flags = []
    publication(
        site,
        {"datePublished": evidence["datePublished"], "time": evidence["time"]},
        flags,
    )
    assert flags == ["conflicting_dates"]


def test_migrated_letter_requires_explicit_publisher_heading():
    site = SITES["ucsantacruz"]
    page = article(
        site.key,
        contents=CONTENT
        + "<p>~~~~~~</p><p>We are eager to hear your opinions, please write.</p>",
        author="Staff",
    )
    with pytest.raises(ParseError, match="classification unverified"):
        extract(site, page, origin="sitemap")
    page.body = page.body.replace(
        b"Editorial: Support the garden", b"Letter to the Editors 10/20/12"
    )
    result = extract(site, page, origin="sitemap")
    assert result["genre"] == "letter"
    assert result["paragraphs"] == [START, END]
    assert result["subsection"] == "Letter to the Editors"
    assert "classified_by_headline" in result["review_flags"]
    page.body = page.body.replace(
        b"<head>", b'<head><meta property="article:section" content="News">'
    )
    with pytest.raises(Excluded, match="outside opinion"):
        extract(site, page, origin="sitemap")


@pytest.mark.parametrize(
    ("heading", "kind"),
    [("Letter to the Editor", "letter"), ("Editorial", "editorial")],
)
def test_phoenix_headline_only_when_no_other_section(heading, kind):
    site = SITES["swarthmore"]
    notice = (
        "Letters to the editor reflect the views of their writers and NOT those "
        "of the Phoenix staff or Editorial Board. The Phoenix does not edit "
        "letter submissions for content or factual accuracy."
    )
    page = article("swarthmore", contents=CONTENT + f"<p>{notice}</p>", author="A. Lee")
    page.body = page.body.replace(b"Editorial:", heading.encode() + b":").replace(
        b"<article>", b'<article class="post category-uncategorized">'
    )
    result = extract(site, page, origin="sitemap")
    assert result["genre"] == kind and result["subsection"] == heading
    assert result["publisher_notes"] == [notice]
    assert result["paragraphs"] == [START, END]
    assert "classified_by_headline" in result["review_flags"]
    page.body = page.body.replace(b"category-uncategorized", b"category-news")
    with pytest.raises(Excluded, match="outside opinion"):
        extract(site, page, origin="sitemap")


def test_migrated_phoenix_op_ed_needs_permalink_and_archival_note():
    site = SITES["swarthmore"]
    page = article("swarthmore", author="A. Lee")
    page.body = page.body.replace(b"Editorial: ", b"")
    original = page.url
    page.url = original.replace("garden/", "garden-op-ed/")
    with pytest.raises(ParseError, match="classification unverified"):
        extract(site, page, origin="sitemap")
    page.body = page.body.replace(
        CONTENT.encode(),
        b"<p>Editor's note: This article was initially published in The Daily Gazette, a newspaper. More about the DG.</p>"
        + CONTENT.encode(),
        1,
    )
    result = extract(site, page, origin="sitemap")
    assert result["genre"] == "op_ed" and result["source_matches"]
    assert "archive_note_and_permalink" in result["review_flags"]
    page.url = original
    with pytest.raises(ParseError, match="classification unverified"):
        extract(site, page, origin="sitemap")


def test_phoenix_admin_account_needs_additional_editorial_evidence():
    site = SITES["swarthmore"]
    page = article(site.key, author="The Editorial Board")
    page.body = page.body.replace(b"Editorial: ", b"")
    with pytest.raises(ParseError, match="classification unverified"):
        extract(site, page, origin="sitemap")
    page.body = page.body.replace(
        b"<head>",
        b'<head><script type="application/ld+json">'
        b'{"@type":"Article","keywords":["staff editorial"]}</script>',
    )
    out = extract(site, page, origin="sitemap")
    assert out["genre"] == "editorial" and "board_byline_and_tag" in out["review_flags"]
    page.body = page.body.replace(b"The Editorial Board", b"Robin Lee")
    with pytest.raises(ParseError, match="classification unverified"):
        extract(site, page, origin="sitemap")


@pytest.mark.parametrize("label", ["Other Stories", "Elections"])
def test_board_editorials_preserve_original_section(label):
    site = SITES["ucsantacruz"]
    page = article(
        site.key,
        author="The Editorial Board",
        head=f'<meta property="article:section" content="{label}">',
    )
    page.body = page.body.replace(b"Editorial: ", b"")
    result = extract(site, page, origin="sitemap")
    assert result["section"] == label
    assert (
        result["subsection"] == "Editorials"
        and result["author_type"] == "editorial_board"
    )
    page.body = page.body.replace(label.encode(), b"Campus News")
    with pytest.raises(Excluded, match="outside opinion"):
        extract(site, page, origin="sitemap")


def test_migrated_campus_letter_preserves_byline_and_signed_student_names():
    site = SITES["swarthmore"]
    contents = "<p>We are writing to explain our campus garden proposal.</p>" + CONTENT
    page = article(
        site.key,
        author="The Editorial Board",
        contents=contents + "<p>Sam Smith ‘19<br>Alex Lee, ’21</p>",
    )
    page.body = page.body.replace(b"Editorial:", b"Letter to the student body:")
    page.url = page.url.replace("/garden/", "/letter-to-the-campus/")
    out = extract(site, page, origin="sitemap")
    assert out["authors"] == ["Sam Smith", "Alex Lee"]
    assert out["author_type"] == "student" and out["genre"] == "open_letter"
    assert out["byline"] == "The Editorial Board"
    assert "student_signatures" in out["review_flags"]
    page.body = page.body.replace(b"19<br>", b"15<br>")
    assert (
        "student_signatures"
        not in extract(site, page, origin="sitemap")["review_flags"]
    )


def test_only_repair_reversible_runs_in_verified_gazette_reprints():
    site = SITES["swarthmore"]
    note = (
        "<p>Editor's note: This article was initially published in The Daily "
        "Gazette, an earlier publication. Learn more about the DG.</p>"
    )
    raw = "The cafÃ© has Â½ of its usual seats. TheyÃ¢€™ll reopen soon. A château."
    correct = "The café has ½ of its usual seats. They’ll reopen soon. A château."
    content = f"<p>{raw}</p><p>{END}</p>"
    page = article("swarthmore", contents=note + content)
    result = extract(site, page)
    assert result["paragraphs"] == [correct, END] and result["source_matches"]
    assert "repaired_encoding" in result["review_flags"]
    assert "encoding" not in result["review_flags"]
    ordinary = extract(site, article("swarthmore", contents=content))
    assert ordinary["paragraphs"][0] == raw
    damaged = extract(
        site, article("swarthmore", contents=note + content.replace("Â½", "Â "))
    )
    assert "encoding" in damaged["review_flags"]
    assert "Â " in damaged["body"]


def test_uncategorized_correction_is_not_the_original_editorial():
    page = article("ucsantacruz")
    page.body = page.body.replace(b"Editorial:", b"Correction: Editorial Opinion,")
    with pytest.raises(Excluded, match="correction notice"):
        extract(SITES["ucsantacruz"], page, origin="sitemap")


def test_quoted_responses_in_santa_cruz_opinion_feature_only():
    site = SITES["ucsantacruz"]
    page = article(
        site.key,
        author="Staff",
        contents=(
            '<figure class="wp-caption"><figcaption class="wp-caption-text">“'
            + START
            + "”</figcaption></figure>"
            '<figure class="wp-caption"><figcaption>Photo by Staff</figcaption></figure>'
            '<p><figure class="wp-caption"><figcaption>“'
            + END
            + "”</figcaption></figure></p>"
        ),
    )
    with pytest.raises(ParseError, match="missing or truncated body"):
        extract(site, page)
    page.body = page.body.replace(
        b"Editorial: Support the garden", b"Public Discourse 10.15.15"
    )
    page.body = page.body.replace(
        b"<body>", b'<body><article class="post category-op-ed"></article>'
    )
    out = extract(site, page)
    assert out["paragraphs"] == [f"“{START}”", f"“{END}”"]
    assert out["source_matches"] and out["genre"] == "opinion"


def test_cartoon_disclaimer_and_video_credits_are_not_articles():
    caption = "<p>Drawn by: Test Staff</p><p>Disclaimer: (This cartoon is humor and features fictional places.)</p>"
    with pytest.raises(Excluded, match="cartoon credits"):
        extract(SITES["ucdavis"], article("ucdavis", contents=caption))
    out = extract(SITES["ucdavis"], article("ucdavis", contents=CONTENT + caption))
    assert out["paragraphs"][:2] == [START, END]
    trailer = "<p>Today's interview will be about the garden.</p><p>Hosted by Test</p><p>Filmed by Test</p>"
    head = '<meta property="article:section" content="Video">'
    with pytest.raises(Excluded, match="without transcript"):
        extract(SITES["cornell"], article("cornell", head=head, contents=trailer))
    out = extract(
        SITES["cornell"], article("cornell", head=head, contents=CONTENT + trailer)
    )
    assert out["paragraphs"][:2] == [START, END]


@pytest.mark.parametrize(
    ("key", "notice"),
    [
        (
            "cornell",
            "The Sun is interested in publishing a broad selection of opinions.",
        ),
        ("ucr", "*This is a satirical piece and is not intended to be factual."),
        ("ucsd", "Art by Example Artist"),
        (
            "uoregon",
            "Editor’s note: The Daily Emerald welcomes guest viewpoints or letters to the editor.",
        ),
        (
            "swarthmore",
            "The opinions expressed in this article are solely the author’s and do not reflect the paper.",
        ),
    ],
)
def test_publication_notes_separate_from_article_text(key, notice):
    out = extract(SITES[key], article(key, contents=CONTENT + f"<p>{notice}</p>"))
    assert out["paragraphs"] == [START, END]
    assert out["publisher_notes"] == [notice]
    assert out["source_matches"]
    if key == "ucr":
        assert out["genre"] == "satire"


def test_editorial_credit_and_partial_emphasis_are_not_subtitles():
    out = extract(
        SITES["ucdavis"],
        article(
            "ucdavis",
            author="",
            contents="<p><strong>By THE EDITORIAL BOARD</strong></p>" + CONTENT,
        ),
    )
    assert out["paragraphs"] == [START, END] and out["subtitle"] is None
    assert (
        out["authors"] == ["THE EDITORIAL BOARD"]
        and out["author_type"] == "editorial_board"
    )
    out = extract(
        SITES["ucdavis"],
        article(
            "ucdavis",
            author="",
            contents="<p><strong>Students</strong> voted for a new garden.</p>"
            + CONTENT,
        ),
    )
    assert out["subtitle"] is None
    assert out["paragraphs"][0] == "Students voted for a new garden."


def test_publication_precedence_survives_sorted_json_and_ignores_page_numbers():
    site = SITES["cornell"]
    evidence = {
        "url": "2022-05",
        "dateline": "May 14, 2022",
        "published_time": "2022-05-13T21:30:00-04:00",
        "datePublished": "2022-05-15",
    }
    for ordered in (
        evidence,
        dict(reversed(evidence.items())),
        json.loads(json.dumps(evidence, sort_keys=True)),
    ):
        flags = []
        assert publication(site, ordered, flags) == ("2022-05-14", "dateline")
        assert "conflicting_dates" in flags
    with pytest.raises(ParseError):
        publication(site, {"issue_page": "2018", "dateModified": "2024-07-21"}, [])


def test_migrated_letter_mixes_paragraphs_with_unstyled_blocks():
    page = article(
        "ucsantacruz",
        author="Staff",
        contents=(
            f"<p>Dear Editor,</p><div>{START}</div><div><br></div><div>{END}</div>"
            '<div class="related"><p>See also other news.</p></div>'
        ),
    )
    page.body = page.body.replace(
        b"Editorial: Support the garden", b"Letter to the Editor"
    )
    result = extract(SITES["ucsantacruz"], page, origin="sitemap")
    assert result["paragraphs"] == ["Dear Editor,", START, END]
    assert result["source_matches"]


@pytest.mark.parametrize(
    ("category", "expected"),
    [
        ("Mind, Body &amp;amp; Soul, Opinion, Sample Author", "Mind, Body & Soul"),
        ("Opinion, Editor", None),
        ("Opinion, Opinion Editor", None),
        ("Science Opinion, Staff", "Science Opinion"),
        ("sign of the times", "Sign of the Times"),
    ],
)
def test_santa_barbara_preserves_exact_category_names(category, expected):
    site = SITES["ucsb"]
    page = article(
        site.key, head=f'<meta property="article:section" content="{category}">'
    )
    record = extract(site, page, origin="legacy")
    assert record["subsection"] == expected
    assert all(c in site.sections.values() for c in record["section_labels"])


def test_santa_barbara_distinguishes_prose_print_notes_and_withdrawal():
    site = SITES["ucsb"]
    first = "A version of this article appeared in the Thursday issue of the newspaper."
    last = "Views expressed on the Opinion page do not necessarily reflect the board."
    credits = f"<p>{first}</p><p>{last}</p>"
    record = extract(site, article(site.key, contents=CONTENT + credits))
    assert record["paragraphs"] == [START, END] and record["publisher_notes"] == [
        first,
        last,
    ]
    with pytest.raises(ParseError, match="missing or truncated"):
        extract(site, article(site.key, contents=credits))
    with pytest.raises(Excluded, match="withdrawal"):
        extract(
            site,
            article(
                site.key,
                contents="<p>Editor’s note: This story was removed last week by the editor.</p>",
            ),
        )
    with pytest.raises(Excluded, match="outside opinion"):
        extract(
            site,
            article(
                site.key,
                head='<meta property="article:section" content="Sports, Opinion Editor">',
            ),
            origin="sitemap",
        )


def test_nexus_mixed_bilingual_blocks_and_empty_list_paragraphs():
    page = article(
        "ucsb",
        contents=f"""
        <div>{START}</div><h2>About the garden</h2>
        <ol><li><span>More space for vegetables.<p></p></span></li>
            <li><span>More space for trees.</span></li></ol>
        <div class="">Más espacio para las plantas.</div><p>{END}</p>""",
    )
    result = extract(SITES["ucsb"], page)
    assert result["paragraphs"] == [
        START,
        "About the garden",
        "More space for vegetables.",
        "More space for trees.",
        "Más espacio para las plantas.",
        END,
    ]
    assert result["source_matches"]
    page = article("ucsb", contents='<div data-opinionstage-embed-url="/poll"></div>')
    with pytest.raises(Excluded, match="interactive feature"):
        extract(SITES["ucsb"], page)


def test_city_letter_without_descriptive_title_requires_salutation_and_permalink():
    site = SITES["ucsantacruz"]
    page = article(site.key, contents="<p>Dear Editor,</p>" + CONTENT, author="Staff")
    page.body = page.body.replace(
        b"Editorial: Support the garden", b"The cost of seeds"
    )
    with pytest.raises(ParseError, match="classification unverified"):
        extract(site, page, origin="sitemap")
    page.url = site.url("/2018/04/17/letters-to-the-editor-25/")
    a = extract(site, page, origin="sitemap")
    assert (
        a["genre"] == "letter"
        and "letter_salutation_and_permalink" in a["review_flags"]
    )
    page.body = page.body.replace(b"Dear Editor,", b"Dear Students,")
    with pytest.raises(ParseError, match="classification unverified"):
        extract(site, page, origin="sitemap")


def test_untagged_early_self_description_requires_the_publishers_own_words():
    site = SITES["ucsantacruz"]
    page = article(
        site.key,
        contents="<p>Editor's note: This editorial originally ran in print.</p>"
        + CONTENT,
        author="Staff",
    )
    page.body = page.body.replace(
        b"Editorial: Support the garden", b"A garden for the future"
    )
    with pytest.raises(ParseError, match="classification unverified"):
        extract(site, page, origin="sitemap")
    page.url = site.url("/2012/04/17/garden/")
    page.body = page.body.replace(b"2018-04-17", b"2012-04-17")
    a = extract(site, page, origin="sitemap")
    assert (
        a["genre"] == "editorial"
        and "classified_by_self_description" in a["review_flags"]
    )
    page.body = page.body.replace(
        b"Editor's note: This editorial originally ran in print.",
        b"I am writing this column to you.",
    )
    assert extract(site, page, origin="sitemap")["genre"] == "column"
    page.body = page.body.replace(
        b"I am writing this column to you.",
        b"Another paper published this column first.",
    )
    with pytest.raises(ParseError, match="classification unverified"):
        extract(site, page, origin="sitemap")


@pytest.mark.parametrize(
    ("statement", "account", "classification"),
    [
        (
            "We at City on a Hill Press stand with the student gardeners.",
            "City on a Hill Press",
            "editorial",
        ),
        (
            "City on a Hill Press urges a vote in favor.",
            "City on a Hill Press",
            "editorial",
        ),
        (
            "We at CHP ask, when did plants become dangerous?",
            "City on a Hill Press",
            "editorial",
        ),
        (
            "We at City on a Hill Press stand with the student gardeners.",
            "Jordan Test",
            "",
        ),
        (
            "“City on a Hill Press supports us,” a student said.",
            "City on a Hill Press",
            "",
        ),
        (
            "<blockquote><p>City on a Hill Press urges action.</p></blockquote>",
            "City on a Hill Press",
            "",
        ),
        ("We believe the garden is useful.", "City on a Hill Press", ""),
        (
            "We at City on a Hill Press will be in the garden.",
            "City on a Hill Press",
            "",
        ),
    ],
)
def test_early_santa_cruz_requires_a_named_institutional_position(
    statement, account, classification
):
    site = SITES["ucsantacruz"]
    page = article(
        site.key, contents=CONTENT * 3 + f"<p>{statement}</p>", author=account
    )
    page.url = site.url("/2012/04/17/garden/")
    page.body = page.body.replace(b"2018-04-17", b"2012-04-17").replace(
        b"Editorial: Support the garden", b"A garden for everyone"
    )
    if not classification:
        with pytest.raises(ParseError, match="classification unverified"):
            extract(site, page, origin="sitemap")
        return
    a = extract(site, page, origin="sitemap")
    assert a["genre"] == classification and a["author_type"] == "unknown"
    assert "classified_by_self_description" in a["review_flags"]
    page.url = site.url("/2018/04/17/garden/")
    page.body = page.body.replace(b"2012-04-17", b"2018-04-17")
    with pytest.raises(ParseError, match="classification unverified"):
        extract(site, page, origin="sitemap")


@pytest.mark.parametrize("target", ["ROBOTS", "diversityideasresearch"])
def test_publisher_directives_combine_across_tags(target):
    page = article(
        "ucr",
        head=f'<meta name="robots" content="index"><meta name="{target}" content="index, NoArchive">',
    )
    with pytest.raises(ParseError, match="noarchive"):
        extract(SITES["ucr"], page)
    assert not article("ucr").forbids("noarchive")


@pytest.mark.parametrize(
    "caption",
    [
        "<p>Drawn by: A. Artist — artist@example.org</p>",
        "<p>artist@example.org</p><p>(This cartoon is humor and/or satire.)</p>",
        "<p>Title: Cartoon</p><p>Headline: The garden</p><p>artist@example.org Disclaimer: (This cartoon is humor and/or satire.)</p>",
    ],
)
def test_davis_standalone_art_credits_require_absence_of_prose(caption):
    site = SITES["ucdavis"]
    with pytest.raises(Excluded, match="without prose"):
        extract(site, article(site.key, contents=caption))
    out = extract(site, article(site.key, contents=CONTENT + caption))
    assert out["paragraphs"][:2] == [START, END]


@pytest.mark.parametrize(
    ("key", "notice", "expected"),
    [
        (
            "swarthmore",
            "Editor’s note: This article was initially published in The Daily Gazette, our former paper. Learn more about the DG.",
            "opinion",
        ),
        (
            "ucdavis",
            "(This article is humor and/or satire. Events are fictional.)",
            "satire",
        ),
        (
            "utaustin",
            "Editor’s note: This column was submitted to the Texan by a member of the UT community.",
            "column",
        ),
        (
            "utaustin",
            "Editor’s note: This column was submitted by members of the UT community.",
            "column",
        ),
        (
            "utaustin",
            "Editor’s note: This article first appeared as part of the November 29, 2021 flipbook.",
            "opinion",
        ),
        (
            "ucdavis",
            "To submit a letter to the editor, please email letters@example.org",
            "opinion",
        ),
        (
            "dartmouth",
            "Guest articles represent the views of their author(s), which are not necessarily those of The Dartmouth.",
            "guest_essay",
        ),
        (
            "dartmouth",
            "Opinion columns represent the views of their author(s), which are not necessarily those of The Dartmouth.",
            "column",
        ),
        ("ucr", "Letters to the Editor are not edited by The Highlander.", "letter"),
        ("ucsd", "Graphic courtesy of Example A. Artist.", "opinion"),
        (
            "upenn",
            "Editorials represent the majority view of members of The Daily Pennsylvanian Editorial Board. Contact letters@thedp.com.",
            "opinion",
        ),
        (
            "ucsb",
            "This article appeared on page 8 of the spring print edition of the Nexus.",
            "opinion",
        ),
    ],
)
def test_publisher_notices_supply_genre_or_republication_evidence(
    key, notice, expected
):
    page = article(key, author="Sam Test", contents=CONTENT + f"<p>{notice}</p>")
    page.body = page.body.replace(b"Editorial: Support", b"Support")
    a = extract(SITES[key], page)
    assert a["paragraphs"] == [START, END]
    assert a["publisher_notes"] == [notice]
    assert a["genre"] == expected
    if key == "swarthmore":
        assert "possible_syndication" in a["review_flags"]


@pytest.mark.parametrize(
    ("key", "notice"),
    [
        ("cornell", "Share this: EmailShare on Tumblr"),
        ("cornell", "Click Here to Read the Previous Part"),
        (
            "cornell",
            "Curious about Cornelliana? Submit your questions to ask@cornellsun.com.",
        ),
        ("swarthmore", "Please support student journalism."),
        ("swarthmore", "Artwork by Alex Test"),
        ("ucdavis", "Graphic by Alex Test"),
        ("ucsb", "Submit your questions to online@dailynexus.com!"),
        (
            "dartmouth",
            "Submissions may be sent to both opinion@thedartmouth.com and editor@thedartmouth.com. Submissions will receive a response within three business days.",
        ),
        (
            "upenn",
            "Have opinions of your own you would like to share? Submit a guest column.",
        ),
        (
            "uoregon",
            "Think you found something worthy of Take a Minute? Hit me up on Twitter!",
        ),
    ],
)
def test_template_prompts_and_image_credits_are_notes(key, notice):
    page = article(key, contents=CONTENT + f"<p>{notice}</p>")
    row = extract(SITES[key], page)
    assert row["paragraphs"] == [START, END]
    assert notice in row["publisher_notes"]
    assert "possible_boilerplate" not in row["review_flags"]


def test_credit_does_not_turn_a_withdrawal_notice_into_an_article():
    notice = (
        "<p>On March 4, The California Aggie published a Guest Opinion entitled "
        "“The garden vote.” The vote was misreported and the article has been removed.</p>"
        "<p>Graphic by Alex Test</p>"
    )
    with pytest.raises(Excluded, match="withdrawal"):
        extract(SITES["ucdavis"], article("ucdavis", contents=notice))
    actual = "<p>Graphic by Alex Test shows why we need additional funding.</p>"
    row = extract(SITES["ucdavis"], article("ucdavis", contents=actual + notice))
    assert "shows why" in row["body"] and len(row["paragraphs"]) == 2
    assert row["publisher_notes"] == ["Graphic by Alex Test"]


def test_emerald_author_in_notice_is_not_a_printed_byline():
    site = SITES["uoregon"]
    for notice, expected, role in (
        (
            "This letter reflects the opinions of its writer, Jordan A. Example, and not of The Emerald as an organization.",
            ["Jordan A. Example"],
            "unknown",
        ),
        (
            "The views expressed below are those of students Sam Example and Kim Test, and do not necessarily reflect those of the Daily Emerald.",
            ["Sam Example", "Kim Test"],
            "student",
        ),
    ):
        page = article(site.key, author="", contents=f"<p>{notice}</p>" + CONTENT)
        a = extract(site, page)
        assert not a["byline"]
        assert a["authors"] == expected and a["author_type"] == role
        assert "author_in_publisher_note" in a["review_flags"]
        assert a["paragraphs"] == [START, END]
        assert a["publisher_notes"] == [notice]


def test_emerald_deck_needs_a_divider_and_generic_credit_can_be_resolved():
    site = SITES["uoregon"]
    subtitle = "Opinion: The library should have a garden."
    notice = (
        "Editor’s note: This piece reflects the views of the authors, "
        "Jordan Example and Ali Test, and not those of Emerald Media Group. "
        "Send your columns or submissions about our content or campus issues to editor@example.org."
    )
    page = article(
        site.key,
        author="Emerald Submissions",
        contents=f"<p>{subtitle}</p><p>———-</p>{CONTENT}<p>———</p><p>{notice}</p>",
    )
    item = extract(site, page)
    assert item["subtitle"] == subtitle
    assert item["paragraphs"] == [START, END] and item["source_matches"]
    assert item["byline"] == "Emerald Submissions"
    assert item["authors"] == ["Jordan Example", "Ali Test"]
    assert item["publisher_notes"] == [notice]
    assert "author_in_publisher_note" in item["review_flags"]
    page.body = page.body.replace("<p>———-</p>".encode(), b"")
    item = extract(site, page)
    assert not item["subtitle"]
    assert item["paragraphs"] == [subtitle, START, END]


def test_emerald_statement_continues_in_line_separated_div():
    site = SITES["uoregon"]
    notice = (
        "This piece reflects the views of Dorian Example, a student at the University of Oregon, "
        "and not those of Emerald Media Group. The Emerald has lightly edited this piece "
        "for grammar, clarity and style. Send letters, op-eds or pieces about campus issues "
        "or our reporting to editor@example.org."
    )
    page = article(
        site.key,
        author="Dorian Example",
        contents=f'<p>{notice}</p><p class="gmail_attr">{START}</p>'
        '<div style="font-size: 10px"><a href="/music">Audio player credit</a></div>'
        f'<div dir="ltr">{END}<br>Thank you for your support.</div>'
        '<div id="ad">Sponsored material</div>',
    )
    page.body = page.body.replace(b"Editorial: Support", b"Support")
    item = extract(site, page)
    assert item["paragraphs"] == [START, END, "Thank you for your support."]
    assert item["publisher_notes"] == [notice] and item["author_type"] == "student"
    assert item["source_matches"]
    page.body = page.body.replace(
        b'content="Dorian Example"', b'content="Another Group"'
    )
    assert extract(site, page)["author_type"] == "unknown"


def test_emerald_guide_content_keeps_the_order_of_line_separated_entries():
    site = SITES["uoregon"]

    def box(items):
        return f"""<div class="vw-infobox"><div class="vw-infobox-inner">
        <div class="vw-infobox-content">{items}</div></div></div>"""

    page = article(
        site.key,
        contents=f"<p>{START}</p>"
        + box("Community garden<br>East gate<br>Campus library")
        + f"<p>{END}</p>"
        + box("<strong>Seaside</strong><br>Take the bus.")
        + box('<a href="/another">Other stories</a>'),
    )
    a = extract(site, page)
    assert a["paragraphs"] == [
        START,
        "Community garden",
        "East gate",
        "Campus library",
        END,
        "Seaside",
        "Take the bus.",
    ]
    assert a["source_matches"] and "possible_omission" not in a["review_flags"]


def test_emerald_shortcodes_keep_guest_statement_and_exclude_related_links():
    site = SITES["uoregon"]
    notice = (
        "This piece reflects the views of the authors, "
        "Ali Example, June Test and Robin Doe, and not those of Emerald Media Group."
    )
    intro = f"""<div class="vw-row-shortcode">
      <div class="vw-column-shortcode"><em>{notice}</em><br>Students <a href="/meeting">voted</a> for the garden.</div>
      <div class="vw-column-shortcode"><div class="vw-infobox">
        <h3 class="vw-infobox-title">Read more about gardening</h3>
        <div class="vw-infobox-content"><ul><li><a href="/related">Related news</a></li></ul></div>
      </div></div></div>"""
    page = article(site.key, author="Guest", contents=intro + CONTENT)
    a = extract(site, page)
    assert (
        a["paragraphs"] == ["Students voted for the garden.", START, END]
        and a["source_matches"]
    )
    assert a["byline"] == "Guest" and a["publisher_notes"] == [notice]
    assert a["authors"] == ["Ali Example", "June Test", "Robin Doe"]
    assert "author_in_publisher_note" in a["review_flags"]
    page.body = page.body.replace(b'content="Guest"', b'content="Other Writer"')
    assert extract(site, page)["authors"] == ["Other Writer"]


def test_emerald_house_account_letters_preserve_signature_order_and_roles():
    site = SITES["uoregon"]

    def read(block, *, author="Daily Emerald", heading="Letter"):
        sig = "".join(f"<p>{line}</p>" for line in block)
        page = article(site.key, contents=CONTENT + sig, author=author)
        page.body = page.body.replace(b"Editorial:", heading.encode() + b":")
        return extract(site, page)

    block = ["Ari Test", "University student", "Alex Example", "University senior"]
    out = read(block)
    assert out["byline"] == "Daily Emerald"
    assert out["authors"] == ["Ari Test", "Alex Example"]
    assert (
        out["author_type"] == "student" and "author_in_signature" in out["review_flags"]
    )
    assert out["paragraphs"] == [START, END, *block]
    inline = read(["Ari Test, UO student", "Alex Example – University professor"])
    assert inline["authors"] == out["authors"] and inline["author_type"] == "unknown"
    assert "mixed_author_roles" in inline["review_flags"]
    repeat = read(["Ari Test", "ASUO senator", "Ari Test", "Club Sports coordinator"])
    assert (
        repeat["authors"] == ["Ari Test"]
        and "repeated_signature" in repeat["review_flags"]
    )
    assert read(block, author="Sam Writer")["authors"] == ["Sam Writer"]
    assert read(block, heading="Column")["authors"] == ["Daily Emerald"]
    for bad in (
        ["Endorsed by:", *block],
        block[:-1],
        [*block, "and 6 others"],
        ["Student Body President", "University student"],
        ["Alex Example", "We spoke to a University professor."],
        ["Alex Example, University student", "Ari Test"],
        ["Signed,", "Alex Example"],
    ):
        assert read(bad)["authors"] == ["Daily Emerald"]


def test_emerald_guest_signatures_must_be_complete():
    site = SITES["uoregon"]
    sig = (
        "<p>Signed,</p><p>Jordan Example, Garden Club</p><p>Ari Test, Seed Exchange</p>"
    )
    page = article(site.key, author="Guest", contents=CONTENT + sig)
    item = extract(site, page)
    assert (
        item["authors"] == ["Jordan Example", "Ari Test"] and item["byline"] == "Guest"
    )
    assert item["paragraphs"][-1] == "Ari Test, Seed Exchange"
    assert "author_in_signature" in item["review_flags"]
    page.body = page.body.replace(
        b"Jordan Example, Garden Club", b"A meeting was held."
    )
    assert "author_in_signature" not in extract(site, page)["review_flags"]
    page = article(
        site.key, author="Guest", contents="<p>By Jordan Example</p>" + CONTENT
    )
    a = extract(site, page)
    assert a["authors"] == ["Jordan Example"] and a["paragraphs"] == [START, END]
    assert a["byline"] == "Guest" and a["publisher_notes"] == ["By Jordan Example"]


def test_staff_editorial_label_retains_organizational_credit():
    site = SITES["swarthmore"]
    page = article(
        site.key, author="The Phoenix", contents="<p>Staff Editorial</p>" + CONTENT
    )
    page.body = page.body.replace(b"Editorial: Support", b"Support")
    item = extract(site, page)
    assert item["publisher_notes"] == ["Staff Editorial"]
    assert item["byline"] == "The Phoenix" and item["author_type"] == "editorial_board"
    assert item["genre"] == "editorial" and item["paragraphs"] == [START, END]


def test_past_class_membership_is_not_current_enrollment():
    from src.ingest.opinions.parsing.article_extraction import author_type

    for text, role in (
        ("Lin Test is a member of the Class of 2014.", "unknown"),
        ("Lin Test was a senior when it opened.", "unknown"),
        ("Lin Test is a member of the Class of 2024.", "student"),
    ):
        assert (
            author_type("Lin Test", None, ["Lin Test"], [text], "opinion", "2021-10")
            == role
        )


@pytest.mark.parametrize(
    ("bio", "role"),
    [
        ("Lin Test is a third-year political science major.", "student"),
        ("Lin Test is a Wharton sophomore studying philosophy.", "student"),
        ("Lin Test is a first-year and a member of the garden club.", "student"),
        ("Test is a government, history and economics junior from Austin.", "student"),
        ("Lin Test is a PhD student in physics.", "student"),
        ("Lin Test is a senior adviser to the mayor.", "unknown"),
        ("Lin Test is a third-year professor of economics.", "unknown"),
        ("Lin Test is a student affairs director.", "unknown"),
        ("A colleague of Lin Test is a junior at our college.", "unknown"),
        ("Lin Test is a member of the class of 1970.", "unknown"),
    ],
)
def test_author_status_requires_attributable_academic_evidence(bio, role):
    from src.ingest.opinions.parsing.article_extraction import author_type

    assert (
        author_type("Lin Test", None, ["Lin Test"], [bio], "column", "2018-05-08")
        == role
    )


@pytest.mark.parametrize(
    ("credit", "names"),
    [
        ("Chris White and Sam Brown", ["Chris White", "Sam Brown"]),
        (
            "Max Chen, Robin A. Test, and Lee West-Jones",
            ["Max Chen", "Robin A. Test", "Lee West-Jones"],
        ),
        ("Ali Nelson & Max Chen (they/them)", ["Ali Nelson", "Max Chen"]),
        (
            "Campus Science Policy and Diplomacy Group",
            ["Campus Science Policy and Diplomacy Group"],
        ),
        ("Robin White and Alumni", ["Robin White and Alumni"]),
    ],
)
def test_joint_byline_text_survives_individual_name_parsing(credit, names):
    page = article("swarthmore", author=credit)
    record = extract(SITES["swarthmore"], page)
    assert record["byline"] == credit
    assert record["authors"] == names


def test_nested_lists_preserve_parent_prose_in_reading_order():
    contents = f"""<p>{START}</p><ol><li><strong>Our first point</strong>
        <ol><li>Second <i>point</i><ol><li>Third point</li></ol></li></ol>
        A related thought.</li><li><p>Next item.</p></li></ol><p>{END}</p>"""
    out = extract(SITES["swarthmore"], article("swarthmore", contents=contents))
    assert out["paragraphs"] == [
        START,
        "Our first point",
        "Second point",
        "Third point",
        "A related thought.",
        "Next item.",
        END,
    ]
    assert out["source_matches"]


@pytest.mark.parametrize(
    ("site", "html"),
    [
        ("ucr", '<p><img src="/media/OPS.Comic-2.jpg"></p>'),
        ("utaustin", '<p><img src="/media/Editorial-Cartoon-400x300.jpeg"></p>'),
        (
            "swarthmore",
            '<figure><img src="placeholder.svg" data-src="/issue/color-cartoon-400.jpg" title="color cartoon"></figure>',
        ),
        ("ucsd", '<p><img src="/media/2014-01-01-Editorial-Cartoon-2.jpg"></p>'),
        ("dartmouth", '<img alt="Garden cartoon" src="image.jpg">'),
        ("ucsd", '<iframe src="https://www.youtube.com/embed/12345"></iframe>'),
        (
            "ucsd",
            '<div class="sno-story-wrap"><img class="feature-image" src="/media/Ed-Cartoon-Artist.jpg"></div>',
        ),
        (
            "uoregon",
            '<div class="sno-story-wrap"><div class="sno-story-photo-caption">Editorial cartoon by Artist</div></div>',
        ),
    ],
)
def test_positive_media_evidence_without_prose_only(site, html):
    with pytest.raises(Excluded):
        extract(SITES[site], article(site, contents=html))
    assert extract(SITES[site], article(site, contents=html + CONTENT))[
        "paragraphs"
    ] == [START, END]


def test_only_signed_emerald_commentary_can_replace_an_empty_body():
    capsule = (
        '<div class="sno-story-wrap"><div class="sno-story-photo-caption"><p>'
        + ("Our argument about the campus garden. " * 20)
        + "(A. Author/Emerald)</p></div></div>"
    )
    page = article(
        "uoregon",
        head='<meta property="article:section" content="columns">',
        author="A. Author",
        contents=capsule,
    )
    out = extract(SITES["uoregon"], page)
    assert "signed_commentary_in_caption" in out["review_flags"]
    assert out["source_matches"] and out["word_count"] > 100
    page.body = page.body.replace(b"(A. Author/Emerald)", b"(Someone Else/Emerald)")
    with pytest.raises(ParseError):
        extract(SITES["uoregon"], page)


def test_shorter_signed_column_requires_matching_credit_label_and_sentences():
    prose = "Make room for the campus garden this spring. " * 10
    page = article(
        "uoregon",
        head='<meta property="article:section" content="columns">',
        author="A. Author",
        contents=(
            '<div class="sno-story-wrap"><div class="sno-story-photo-caption"><p>'
            + prose
            + "(A. Author/Emerald)</p></div></div>"
        ),
    )
    page.body = page.body.replace(b"Editorial: ", b"")
    out = extract(SITES["uoregon"], page)
    assert out["source_matches"] and 60 <= out["word_count"] < 100
    for body in (
        page.body.replace(b"columns", b"opinion"),
        page.body.replace(b"(A. Author/", b"(Other Writer/"),
        page.body.replace(
            prose.encode(), b"Here is the garden. " * 11 + b"Here we are."
        ),
        page.body.replace(b"spring.", b"spring"),
        page.body.replace(prose.encode(), b"One short caption."),
    ):
        with pytest.raises(ParseError):
            extract(SITES["uoregon"], Page(page.url, 200, body, {}))


def test_hidden_highlander_wrapper_requires_matching_publisher_evidence():
    prose = ("Our campus garden has grown in recent years. " * 15).strip()
    data = json.dumps({"@type": "Article", "wordCount": len(prose.split())})
    page = article(
        "ucr",
        head=f'<meta property="og:description" content="{prose[:90]}"><script type="application/ld+json">{data}</script>',
        contents=f'<div aria-hidden="true"><div class="aSG"><p>{prose}</p></div></div>',
    )
    out = extract(SITES["ucr"], page)
    assert "matched_publisher_description_and_count" in out["review_flags"]
    assert out["body"] == prose and out["source_matches"]
    for wrong in (
        page.body.replace(b"wordCount", b"other"),
        page.body.replace(b"og:description", b"og:image"),
        page.body.replace(b"aria-hidden", b"hidden"),
    ):
        with pytest.raises(ParseError, match="missing or truncated"):
            extract(SITES["ucr"], Page(page.url, 200, wrong, {}))


@pytest.mark.parametrize("space", [" ", ""])
def test_attached_dartmouth_disclaimer_preserves_bio_and_supplies_genre(space):
    bio = "Sam Test is a member of the Class of 2016."
    notice = (
        "Guest columns represent the views of their author(s), "
        "which are not necessarily those of The Dartmouth."
    )
    page = article(
        "dartmouth",
        author="Sam Test",
        contents=CONTENT + f"<p>{bio}{space}{notice}</p>",
    )
    page.body = page.body.replace(b"Editorial: Support", b"Support")
    a = extract(SITES["dartmouth"], page)
    assert a["genre"] == "guest_essay"
    assert a["paragraphs"] == [START, END, bio]
    assert a["publisher_notes"] == [notice] and a["source_matches"]
    page.body = page.body.replace(b"The Dartmouth.", b"a publication.")
    assert extract(SITES["dartmouth"], page)["publisher_notes"] == []


@pytest.mark.parametrize(
    ("title", "intro"),
    [
        ("Swat 7: Campus news", "The garden vote, all in just about 7 minutes."),
        ("Campus news [Video]", "The staff made the video. Take a look:"),
    ],
)
def test_swarthmore_video_introduction_requires_embed_and_no_transcript(title, intro):
    embed = '<iframe src="//www.youtube.com/embed/example"></iframe>'
    brief = "<p>" + intro + "</p>"

    def video_page(html):
        page = article("swarthmore", contents=html)
        page.body = page.body.replace(b"Editorial: Support the garden", title.encode())
        return page

    with pytest.raises(Excluded, match="embedded video"):
        extract(SITES["swarthmore"], video_page(brief + embed))
    assert extract(SITES["swarthmore"], video_page(brief))["paragraphs"] == [intro]
    assert (
        END
        in extract(SITES["swarthmore"], video_page(brief + embed + CONTENT))[
            "paragraphs"
        ]
    )


def test_republication_note_is_not_a_swarthmore_video_transcript():
    notice = (
        "<p>Editor’s note: This article was initially published in The Daily Gazette, "
        "the former student paper. Read more about the DG.</p>"
    )
    embed = '<iframe src="http://player.vimeo.com/video/12345"></iframe>'
    site = SITES["swarthmore"]
    with pytest.raises(Excluded, match="embedded video"):
        extract(site, article(site.key, contents=notice + embed))
    out = extract(site, article(site.key, contents=notice + embed + CONTENT))
    assert out["paragraphs"] == [START, END] and len(out["publisher_notes"]) == 1
    with pytest.raises(ParseError, match="missing or truncated"):
        extract(
            site,
            article(
                site.key,
                contents=notice + embed.replace("vimeo.com", "vimeo.com.example"),
            ),
        )


def test_emerald_editorial_cartoon_title_needs_illustration_and_no_prose():
    key = "uoregon"
    image = '<div class="sno-story-wrap"><img class="feature-image" src="a.png"></div>'

    def parse(html):
        page = article(key, contents=html)
        page.body = page.body.replace(b"Editorial:", b"Editorial Cartoon:")
        return extract(SITES[key], page)

    with pytest.raises(Excluded, match="cartoon"):
        parse(image)
    with pytest.raises(ParseError):
        parse("<p></p>")
    assert parse(image + CONTENT)["paragraphs"] == [START, END]


def test_printed_role_and_standalone_illustration_on_legacy_sno():
    key = "utaustin"
    header = """<span class="storybyline">
    <a class="creditline" href="/staff_name/a-test/">A Test</a><span class="sno-byline-title">, Editorial Cartoonist</span></span>"""
    page = article(key, contents='<p><img src="/artwork.jpeg"></p>')

    def legacy(p):
        p.body = p.body.replace(b"<body>", b"<body>" + header.encode())
        return p

    with pytest.raises(Excluded, match="credited cartoon"):
        extract(SITES[key], legacy(page))
    out = extract(
        SITES[key],
        legacy(article(key, contents=CONTENT + '<p><img src="/art.jpeg"></p>')),
    )
    assert out["byline"] == "A Test, Editorial Cartoonist"
    assert out["authors"] == ["A Test"] and out["paragraphs"] == [START, END]
    page.body = page.body.replace(b"Editorial Cartoonist", b"Guest Columnist")
    with pytest.raises(ParseError, match="missing or truncated"):
        extract(SITES[key], page)


def test_swarthmore_mixed_blocks_keep_inline_text_in_source_order():
    html = (
        "<div>Opening <b>words</b> before the first paragraph."
        f"<p>{START}</p><div>Another <a href='/'>idea</a>.</div>"
        f"<p>{END}</p>Our final thoughts.</div><div class='sharedaddy'>Share this</div>"
    )
    result = extract(SITES["swarthmore"], article("swarthmore", contents=html))
    assert result["paragraphs"] == [
        "Opening words before the first paragraph.",
        START,
        "Another idea.",
        END,
        "Our final thoughts.",
    ]
    assert (
        result["source_matches"] and "possible_omission" not in result["review_flags"]
    )


@pytest.mark.parametrize("nested", [True, False])
def test_diary_retains_caption_sequence_only_under_day_headings(nested):
    def entry(day, text):
        caption = (
            f"<figure><img src='photo.jpg'><figcaption>{text}</figcaption></figure>"
        )
        if nested:
            return f"<center><b>{day}</b><br>{caption}</center>"
        return f"<center>{day}</center><br>{caption}"

    contents = (
        "<p>Reflections from the garden on our first fall planting.</p>"
        + entry("Day #4", START)
        + entry("The 5th of November", END)
        + "<figure><figcaption>Site image</figcaption></figure>"
    )
    page = article("swarthmore", contents=contents)
    ordinary = extract(SITES["swarthmore"], page)
    assert len(ordinary["paragraphs"]) == 1
    page.body = page.body.replace(b"Editorial:", b"Diary:")
    out = extract(SITES["swarthmore"], page)
    assert out["paragraphs"][1:] == ["Day #4", START, "The 5th of November", END]
    assert out["source_matches"] and "diary_in_captions" in out["review_flags"]
    page.body = page.body.replace(END.encode(), b"")
    with pytest.raises(ParseError, match="incomplete photo diary"):
        extract(SITES["swarthmore"], page)


def test_guardian_collective_byline_keeps_only_named_faculty_in_author_list():
    credit = "Faculty members may sign this statement here, using their names or position titles."
    html = CONTENT + (
        "<p>Signed,</p><div>P. J. Smith, Linguistics</div>"
        "<div>Assistant Professor, History</div><div>Professor, Arts</div>"
        f"<div>Jordan Lee, Education</div><p>{credit}</p>"
    )

    def read(content, byline="UCSD Faculty"):
        return extract(SITES["ucsd"], article("ucsd", contents=content, author=byline))

    a = read(html)
    assert (
        a["authors"] == ["P. J. Smith", "Jordan Lee"] and a["byline"] == "UCSD Faculty"
    )
    assert (
        a["publisher_notes"] == [credit] and "author_in_signature" in a["review_flags"]
    )
    assert "Assistant Professor, History" in a["paragraphs"] and a["source_matches"]
    assert read(html, "An Editor")["authors"] == ["An Editor"]
    assert read(html.replace("Signed,", "From,"))["authors"] == ["UCSD Faculty"]
    assert read(html.replace(credit, ""))["authors"] == ["UCSD Faculty"]
    assert read(html.replace("Professor, Arts", "A regular sentence."))["authors"] == [
        "UCSD Faculty"
    ]


def test_guardian_letter_signature_and_submissions_policy_are_separate():
    notice = (
        "The Guardian welcomes letters from its readers. All letters must be signed."
    )
    page = article(
        "ucsd",
        author="",
        contents=(
            f"<p>Dear Editor,</p><p>{START}</p>"
            "<address>—<strong>Robin Test</strong><br>Campus gardener</address>"
            f"<address>▶ {notice}</address>"
        ),
    )
    out = extract(SITES["ucsd"], page)
    assert out["authors"] == ["Robin Test"] and not out["byline"]
    assert out["paragraphs"][-2:] == ["—Robin Test", "Campus gardener"]
    assert out["publisher_notes"] == ["▶ " + notice] and out["source_matches"]
    assert "author_in_signature" in out["review_flags"]


def test_guardian_keeps_mixed_inline_runs_drop_caps_and_contributors():
    html = (
        "<p>First view</p><div><span>T<span>he garden is growing."
        f"<p>{START}</p><p>— Sam Doe</p><p>Staff Writer</p>"
        "<div><div><i>Second view</i><p></p><span>I<span> disagree."
        f"<p>{END}</p><p>— Alex Lee Senior Staff Writer</p></span></span>"
        "</div></div></span></span></div>"
    )
    out = extract(SITES["ucsd"], article("ucsd", contents=html, author=""))
    assert out["source_matches"]
    assert out["paragraphs"] == [
        "First view",
        "The garden is growing.",
        START,
        "— Sam Doe",
        "Staff Writer",
        "Second view",
        "I disagree.",
        END,
        "— Alex Lee Senior Staff Writer",
    ]
    assert out["authors"] == ["Sam Doe", "Alex Lee"] and not out["byline"]
    assert "author_in_signature" in out["review_flags"]


def test_guardian_credit_and_contact_are_separate_from_prose():
    site = SITES["ucsd"]
    credit = "By Alex Lee • Staff Writer"
    notice = "Readers can contact Alex Lee at [email protected]."
    html = CONTENT + f"<p>{notice}</p>"
    for headline in ("", f"<p>{credit}</p>"):
        out = extract(site, article("ucsd", contents=headline + html, author=""))
        assert out["byline"] == (credit if headline else None)
        assert out["authors"] == ["Alex Lee"]
        assert out["paragraphs"] == [START, END]
        assert out["publisher_notes"] == [notice]
    ordinary = extract(
        site,
        article(
            "ucsd",
            contents="<p>By planting more trees, we can help.</p>" + CONTENT,
            author="",
        ),
    )
    assert not ordinary["authors"] and ordinary["body"].startswith("By planting")


def test_guardian_contact_variants_from_migrated_pages():
    site = SITES["ucsd"]
    cases = {
        "Readers can contact Alex Lee at[email protected].": ["Alex Lee"],
        "Readers can contact Alex Lee at [email protected]..": ["Alex Lee"],
        "Readers can contact Alex Lee-Ford at ucsd.edu.": ["Alex Lee-Ford"],
        "Readers can contact Alex Lee at": ["Alex Lee"],
        "Readers can contact Alex Lee at [email protected] and Sam Doe at [email protected].": [
            "Alex Lee",
            "Sam Doe",
        ],
    }
    for notice, names in cases.items():
        out = extract(site, article("ucsd", contents=CONTENT + f"<p>{notice}</p>", author=""))
        assert out["authors"] == names, notice
        assert out["paragraphs"] == [START, END] and out["publisher_notes"] == [notice]
    # An ordinary sentence that starts the same way stays in the article.
    loose = "Readers can contact the council at its office for more details."
    out = extract(site, article("ucsd", contents=CONTENT + f"<p>{loose}</p>", author=""))
    assert not out["authors"] and out["paragraphs"][-1] == loose


def test_only_unique_standalone_riverside_argument_headings_survive():
    quote = "Can we really say we support the garden if we refuse to help?"

    def pull(line, cite=""):
        return f'<figure class="wp-block-pullquote"><blockquote><h2>{line}</h2>{cite}</blockquote></figure>'

    html = (
        f"<p>{START}</p>"
        + pull(START)
        + pull(quote)
        + pull(
            "A distinct quotation attributed to a guest at the event.",
            "<cite>Sam Doe</cite>",
        )
        + f"<p>{END}</p>"
    )
    out = extract(SITES["ucr"], article("ucr", contents=html))
    assert out["source_matches"] and out["paragraphs"] == [START, quote, END]
    assert "unique_pullquote" in out["review_flags"]


def test_santa_cruz_keeps_attributed_dialogue_and_omits_contact_blocks():
    lines = [
        "Sam Lee: What can we plant?",
        "Robin Doe: More trees.",
        "— Garden, act two",
    ]

    def read(lines):
        middle = "".join(f"<address>{line}</address>" for line in lines)
        html = f"<p>{START}</p>{middle}<p>{END}</p>"
        return extract(SITES["ucsantacruz"], article("ucsantacruz", contents=html))

    a = read(lines)
    assert a["paragraphs"] == [START, *lines, END] and a["source_matches"]
    assert "dialogue_in_address_tags" in a["review_flags"]
    assert read(lines[:-1])["paragraphs"] == [START, END]
    assert read([lines[0], lines[0], lines[-1]])["paragraphs"] == [START, END]
    assert read(["Garden club", "150 Main Road", "— Board"])["paragraphs"] == [
        START,
        END,
    ]


def test_cornell_retains_only_standalone_quoted_prose_in_order():
    line = "The number of open plots has fallen by half in just one year."
    next_line = "Why should we have to wait even longer?"

    def quote(inside, attrs=""):
        return f'<figure class="wp-block-pullquote" {attrs}><blockquote><p>{inside}</p></blockquote></figure>'

    html = (
        f"<p>{START}</p>"
        + quote(START.upper())
        + quote(f"<em>{line}</em><br>{next_line}")
        + quote(
            "This is a separate invisible hidden paragraph with several different words.",
            "hidden",
        )
        + f"<p>{END}</p>"
    )
    out = extract(SITES["cornell"], article("cornell", contents=html))
    assert out["paragraphs"] == [START, line, next_line, END] and out["source_matches"]
    assert "unique_pullquote" in out["review_flags"]


def test_emerald_migrated_draft_mixes_paragraphs_with_pasted_text():
    html = (
        f'<p>{START}</p><div class="gmail_default">New <em>seeds</em>.</div>'
        '<div class="gmail_default"><span>More beds.</span></div>'
        '<div class="gmail_default"><div class="gmail_quote"><p>Reply</p></div></div>'
        '<div class="gmail_signature"><p>Mail signature</p></div>'
        f"<p>{END}</p>"
    )
    out = extract(SITES["uoregon"], article("uoregon", contents=html))
    assert out["paragraphs"] == [START, "New seeds.", "More beds.", END]
    assert out["source_matches"]


def test_emerald_migrated_letter_continues_in_a_wordpress_body():
    html = (
        f'<p>{START}</p><div class="entry-content">New <em>seeds</em>.<br>'
        "More beds.<br><p>A paragraph.</p>School news.<br>"
        f'{END}<br><a>[email protected]</a></div><div class="recommendations"><div class="entry-content">Omit this.</div></div>'
    )
    out = extract(SITES["uoregon"], article("uoregon", contents=html))
    assert out["paragraphs"] == [
        START,
        "New seeds.",
        "More beds.",
        "A paragraph.",
        "School news.",
        END,
    ]
    assert out["publisher_notes"] == ["[email protected]"]
    assert out["source_matches"] and "possible_omission" not in out["review_flags"]


def test_migrated_swarthmore_heading_is_part_of_the_body():
    html = (
        f'<p>{START}</p><h1 class="wp-block-heading">Opening remarks</h1><p>{END}</p>'
    )
    out = extract(SITES["swarthmore"], article("swarthmore", contents=html))
    assert out["source_matches"] and out["paragraphs"] == [
        START,
        "Opening remarks",
        END,
    ]


def test_cornell_multimedia_requires_video_credits_and_no_article():
    intro = "<p>A short introduction to our campus interview.</p><p>Filmed by A Test</p><p>Edited by Someone Else</p>"
    head = (
        '<meta property="article:section" content="Opinion">'
        '<meta property="article:section" content="Multimedia">'
    )
    site = SITES["cornell"]
    with pytest.raises(Excluded, match="video introduction"):
        extract(site, article(site.key, head=head, contents=intro))
    assert (
        END
        in extract(site, article(site.key, head=head, contents=intro + CONTENT))[
            "paragraphs"
        ]
    )
    assert extract(site, article(site.key, contents=intro))["paragraphs"][0].startswith(
        "A short"
    )


@pytest.mark.parametrize("linked", [True, False])
def test_aggie_opening_must_match_deck_and_publisher_description(linked):
    site = SITES["ucdavis"]
    prefix = "Students reported "
    tail = "a shortage of shade in the busiest areas. " + START + " " + END
    extra = "to the campus committee " if linked else ""
    lead = prefix + extra + tail
    deck = "The campus garden grows."
    raw = f"""<html><head><meta property="og:description" content="{deck} {lead[:160]}"></head>
    <body><article><h1>Support the garden</h1>
    <div class="flex flex-col gap-4"><p class="overflow-wrap-anywhere"><strong>{deck}</strong></p></div>
    <figure><img src="headshot.jpg"><figcaption>{prefix}{tail}</figcaption></figure>
    <div class="flex flex-col gap-4"><p class="overflow-wrap-anywhere">{END}</p></div>
    </article></body></html>"""

    def parse(source):
        return extract(
            site, Page(site.url("/2018/04/17/garden"), 200, source.encode(), {})
        )

    out = parse(raw)
    assert out["subtitle"] == deck and out["paragraphs"] == [lead, END]
    assert out["source_matches"] and "opening_in_caption" in out["review_flags"]
    assert ("link_text_from_publisher_description" in out["review_flags"]) == linked
    for invalid in (
        raw.replace("og:description", "other"),
        raw.replace(deck, "Wrong deck", 1),
        raw.replace("Students reported", "Other text", 1),
        raw.replace("</figure>", "</figure><aside></aside>"),
    ):
        assert "opening_in_caption" not in parse(invalid)["review_flags"]


def test_aggie_opening_headshot_without_a_deck_needs_independent_description():
    site = SITES["ucdavis"]
    lead = START + " The council should add more seats to this committee. " + END
    html = f"""<html><head><meta property="og:description" content="{lead}"></head>
    <body><article><h1>Garden club</h1><div>
    <figure><img alt="gardener_op"><figcaption>{lead}</figcaption></figure>
    <div class="flex flex-col gap-4"><p class="overflow-wrap-anywhere">{END}</p></div>
    </div></article></body></html>"""

    def parse(source):
        return extract(
            site, Page(site.url("/2014/02/19/garden"), 200, source.encode(), {})
        )

    out = parse(html)
    assert out["paragraphs"] == [lead, END] and out["source_matches"]
    assert "opening_in_caption" in out["review_flags"]
    for invalid in (
        html.replace("gardener_op", "garden photo"),
        html.replace("og:description", "other"),
        html.replace("<figure>", "<aside>Other stories</aside><figure>"),
        html.replace(END + "</p>", lead + "</p>"),
    ):
        assert "opening_in_caption" not in parse(invalid)["review_flags"]


def test_aggie_humor_feature_image_can_hold_the_opening():
    site = SITES["ucdavis"]
    lead = f"{START} {END} {START} {END} {START}"
    raw = f"""<html><head><meta property="og:description" content="{lead[:205]}"></head>
    <body><article><h1>Humor: Late vegetables</h1>
    <figure><figure><img src="garden.jpg"></figure><figcaption>{lead}</figcaption></figure>
    <div><div class="flex flex-col gap-4"><p class="overflow-wrap-anywhere">{END}</p></div></div>
    </article></body></html>"""

    def parse(source):
        return extract(
            site, Page(site.url("/2016/04/27/garden"), 200, source.encode(), {})
        )

    out = parse(raw)
    assert out["paragraphs"] == [lead, END] and out["source_matches"]
    assert "opening_in_caption" in out["review_flags"]
    for invalid in (
        raw.replace("Humor:", "Guest Column:"),
        raw.replace("og:description", "other"),
        raw.replace("</figcaption>", " (CAM / AGGIE)</figcaption>"),
    ):
        assert parse(invalid)["paragraphs"] == [END]


def test_aggie_humor_recap_checks_every_caption_and_moves_the_contact_line():
    site = SITES["ucdavis"]
    intro = "Here are the photos I captured of the event:"
    note = "Jordan Test can be reached at jtest@example.org."
    raw = f"""<html><body><article><h1>Humor: A photo recap of garden day</h1>
    <div class="flex flex-col gap-4"><p class="overflow-wrap-anywhere">{intro}</p></div>
    <figure><img alt="{START}"><figcaption>{START}</figcaption></figure>
    <figure><img alt="{END}"><figcaption>{END}</figcaption></figure>
    <div class="flex flex-col gap-4"><p class="overflow-wrap-anywhere">{note}</p></div>
    </article></body></html>"""

    def parse(source):
        return extract(
            site, Page(site.url("/2016/04/29/garden"), 200, source.encode(), {})
        )

    a = parse(raw)
    assert a["paragraphs"] == [intro, START, END]
    assert a["source_matches"] and "humor_in_captions" in a["review_flags"]
    assert not a["byline"] and a["authors"] == ["Jordan Test"]
    assert a["publisher_notes"] == [note]
    assert parse(raw.replace("Humor:", "Gallery"))["paragraphs"] == [intro]
    with pytest.raises(ParseError, match="incomplete photo recap"):
        parse(raw.replace(f'alt="{END}"', 'alt=""'))


def test_aggie_candidate_assessment_requires_matching_heading_photo_and_prose():
    site = SITES["ucdavis"]
    caption = "We endorse Smith for senate. " + " ".join([START, END] * 3)
    header = "Avery Smith – GARDEN"
    html = f"""<html><body><article><h1>Senate Endorsements</h1><div>
    <div class="flex flex-col gap-4">
    <p class="overflow-wrap-anywhere">Written By ALEX TEST</p>
    <p class="overflow-wrap-anywhere"><strong>{header}</strong></p></div>
    <figure><img alt="Smith"><figcaption>{caption}</figcaption></figure>
    <div class="flex flex-col gap-4"><p class="overflow-wrap-anywhere">{END}</p></div>
    </div></article></body></html>"""

    def parse(source):
        return extract(
            site, Page(site.url("/2016/02/10/senate"), 200, source.encode(), {})
        )

    out = parse(html)
    assert out["paragraphs"] == [header, caption, END] and out["source_matches"]
    assert out["byline"] == "Written By ALEX TEST" and out["authors"] == ["ALEX TEST"]
    assert "endorsement_in_caption" in out["review_flags"]
    for invalid in (
        html.replace("Endorsements", "Election"),
        html.replace('alt="Smith"', 'alt="Jones"'),
        html.replace(header, "Other candidates"),
        html.replace(caption, "A photo of Smith at a meeting."),
        html.replace("endorse Smith", "photographed Smith"),
    ):
        assert "endorsement_in_caption" not in parse(invalid)["review_flags"]


@pytest.mark.parametrize("key", ["swarthmore", "ucr"])
def test_inline_wrapper_containing_block_does_not_hide_sibling_prose(key):
    mixed = (
        f"<div><em>{START}</em><strong><p>Our garden</p></strong><em>{END}</em></div>"
    )
    result = extract(SITES[key], article(key, contents=mixed))
    assert result["paragraphs"] == [START, "Our garden", END]
    assert result["source_matches"]


def test_texan_preserves_standalone_farewell_section():
    page = article("utaustin", author="Jo Lee")
    page.body = page.body.replace(
        b"Editorial: Support the garden", b"A last walk on campus"
    ).replace(
        b"<body>",
        b'<body><div class="sno-story-wrap"><a rel="category tag">30 Column</a></div>',
    )
    a = extract(SITES["utaustin"], page, label="30 Column")
    assert a["section"] == "30 Column" and not a["subsection"]
    assert a["genre"] == "column" and "standalone_farewell_column" in a["review_flags"]
    page.body = page.body.replace(b"30 Column", b"Sports")
    with pytest.raises(ParseError, match="farewell"):
        extract(SITES["utaustin"], page, label="30 Column")


def test_emerald_editor_category_includes_another_magazine():
    page = article("uoregon", author="Jo Lee, Daily Emerald Editor-in-Chief")
    a = extract(SITES["uoregon"], page, label="Editor's Note")
    assert (
        a["section"] == "Editor's Note"
        and "standalone_editor_note" in a["review_flags"]
    )
    page = article("uoregon", author="Ethos")
    with pytest.raises(Excluded, match="magazine"):
        extract(SITES["uoregon"], page, label="Editor's Note")
    with pytest.raises(Excluded, match="unverified"):
        extract(
            SITES["uoregon"], article("uoregon", author="Jo Lee"), label="Editor's Note"
        )


def test_texan_link_placeholder_is_an_unresolved_gap():
    page = article(
        "utaustin",
        contents="<p>Link&nbsp;</p>",
        head='<meta property="og:description" content="Link">',
    )
    with pytest.raises(ParseError, match="publisher placeholder"):
        extract(SITES["utaustin"], page)
    page.body = page.body.replace(b"Link&nbsp;", b'<a href="/article">Link</a>')
    with pytest.raises(ParseError, match="missing or truncated body"):
        extract(SITES["utaustin"], page)
    link = '<p><a href="http://imgur.com/example"></a></p>'
    with pytest.raises(ParseError, match="unresolved attachment"):
        extract(SITES["utaustin"], article("utaustin", contents=link))
    story = extract(SITES["utaustin"], article("utaustin", contents=link + CONTENT))
    assert story["paragraphs"] == [START, END]


@pytest.mark.parametrize(
    ("label", "title", "expected"),
    [
        ("Firing Lines", "Reconsider the fees", "letter"),
        ("Firing Lines", "An open letter to the faculty", "open_letter"),
        ("Letters to the Editor", "Guest Viewpoint: A way forward", "guest_essay"),
        ("Letters to the Editor", "Increase access to the library", "letter"),
        (
            "Opinion",
            "Guest Opinion: Response to a letter to the community",
            "guest_essay",
        ),
        ("Opinion", "Guest Editorial: Letter by concerned students", "letter"),
        ("Editorials", "Guest Commentary", "guest_essay"),
        ("Opinion", "Guest Opinion: An open letter to the senate", "open_letter"),
        ("Opinion", "Guest Letter: Library fees", "letter"),
        ("Opinion", "Guest: The case for more books", "guest_essay"),
        ("Columns", "Guide to submitting guest opinion columns", "column"),
        ("Guest Opinion Columns", "Support the garden", "guest_essay"),
        ("Humor", "Guest Opinion: The moon is made of cheese", "satire"),
    ],
)
def test_submissions_keep_more_specific_byline_genres(label, title, expected):
    from src.ingest.opinions.parsing.article_extraction import genre

    assert genre(title, label, "Jo Lee") == expected


def test_guest_essay_keeps_a_printed_student_role():
    from src.ingest.opinions.parsing.article_extraction import author_type

    assert author_type("Jo Lee", "", ["Jo Lee"], [START], "guest_essay") == "guest"
    assert (
        author_type(
            "Jo Lee", "", ["Jo Lee"], [START, "Jo Lee is a senior."], "guest_essay"
        )
        == "student"
    )

    group = ["Jo Lee", "Kai Lee"]
    byline = " and ".join(group)
    bio = [START, "Jo Lee is a senior."]
    assert author_type(byline, "", group, bio, "guest_essay") == "guest"
    assert author_type(byline, "", group, bio, "opinion") == "unknown"
    bio.append("Kai Lee is a sophomore.")
    assert author_type(byline, "", group, bio, "guest_essay") == "student"
    shared = [START, "Jo Lee is a third-year math major and Kai Lee is a sophomore."]
    assert author_type(byline, "", group, shared, "opinion") == "student"
    assert (
        author_type(byline, "", group, [START, " ".join(bio[1:])], "guest_essay")
        == "student"
    )
    assert (
        author_type(
            "A. Lin and Bo O'Neil",
            "",
            ["A. Lin", "Bo O'Neil"],
            [
                START,
                "Lin is a math junior from Austin. O’Neil is a biology senior from Dallas.",
            ],
            "column",
        )
        == "student"
    )
    assert (
        author_type(
            byline, "", group, [START, "Lee is a junior from Davis."], "opinion"
        )
        == "unknown"
    )


def test_migrated_comic_needs_a_named_attachment_and_no_article():
    link = '<a href="/2010/03/15/garden/comic-19/" rel="attachment wp-att-4444"></a>'
    site = SITES["uoregon"]
    with pytest.raises(Excluded, match="cartoon"):
        extract(site, article("uoregon", contents=f"<p>{link}</p>"))
    for other, reason in [
        (link.replace("comic-19", "image-19"), "unresolved attachment"),
        (link.replace("attachment", "link"), "body"),
    ]:
        with pytest.raises(ParseError, match=reason):
            extract(site, article("uoregon", contents=f"<p>{other}</p>"))
    a = extract(site, article("uoregon", contents=link + CONTENT))
    assert a["paragraphs"] == [START, END]


def test_penn_sketchbook_requires_multiple_labeled_panels_without_an_article():
    panel = '<figure><img alt="From a Sketchy Sketchbook | Garden" src="/garden.png"></figure>'
    site = SITES["upenn"]
    with pytest.raises(Excluded, match="cartoon"):
        extract(site, article(site.key, contents=panel * 2))
    with pytest.raises(ParseError):
        extract(site, article(site.key, contents=panel))
    out = extract(site, article(site.key, contents=panel * 2 + CONTENT))
    assert out["paragraphs"] == [START, END]


def test_penn_opinion_art_preserves_prose_distinct_from_an_illustration_deck():
    site = SITES["upenn"]
    header = '<meta property="article:section" content="opart">'
    image = (
        '<article class="full-article"><figure><img src="/art.png"></figure></article>'
    )
    credit = "<p><em><strong>JO LEE</strong></em> <em>is a College senior from Grove City.</em></p>"
    deck = "In this week’s opart, the artist sketches a new crossing."

    def render(body, title="Jo Lee | On the path", description=deck, author="Jo Lee"):
        page = article(
            "upenn",
            contents=body,
            author=author,
            head=header + f'<meta property="og:description" content="{description}">',
        )
        page.body = page.body.replace(
            b"Editorial: Support the garden", title.encode()
        ).replace(b"<body>", ("<body>" + image).encode())
        return extract(site, page)

    for content in ["", credit, "<p>" + deck + "</p>" + credit]:
        with pytest.raises(Excluded, match="cartoon"):
            render(content)
    with pytest.raises(Excluded, match="cartoon"):
        render(
            "<p>" + START + "</p>" + credit,
            title="Cartoon by Jo Lee",
            description=START,
        )
    for a in [
        render("<p>" + START + "</p>" + credit),
        render(CONTENT + credit),
        render("<p>" + deck + "</p>" + credit, author="Pat Wong"),
    ]:
        assert a["paragraphs"][-1].startswith("JO LEE is")
        assert len(a["paragraphs"]) >= 2


@pytest.mark.parametrize("tag", ["b", "span", "strong"])
def test_penn_plain_artist_credits_need_a_matching_name_and_picture(tag):
    image = '<figure><img src="/panel.png"></figure>'
    bio = (
        f"<p><{tag}>JO LEE</{tag}> is a College junior from Grove, N.J., "
        "studying Fine Arts. Her email address is jo@example.org</p>"
    )

    def render(content, author="Jo Lee", label="opart"):
        page = article(
            "upenn",
            contents=content,
            author=author,
            head=f'<meta property="article:section" content="{label}">',
        )
        page.body = page.body.replace(
            b"Editorial: Support the garden", b"Jo Lee | June"
        )
        return extract(SITES["upenn"], page)

    for author, label in [("Jo Lee", "opinion"), ("", "opart")]:
        with pytest.raises(Excluded, match="contributor credit"):
            render(image + bio, author, label)
    for record in [
        render(bio),
        render(image + bio, "Pat Wong"),
        render(image + bio, "", "opinion"),
        render(image + bio + CONTENT),
        render(image + bio.replace("</p>", ". A better park is possible.</p>")),
    ]:
        assert "JO LEE" in record["body"]


def test_penn_inline_art_with_only_an_artist_description():
    image = '<p><img src="/illustration.jpg"></p>'
    description = "Jo Lee is a College Freshman from Grove, N.J. Her email address jo@example.org."

    def render(contents, author="Jo Lee", desc=description):
        page = article(
            "upenn",
            contents=contents,
            author=author,
            head=f'<meta property="og:description" content="{desc}">',
        )
        page.body = page.body.replace(
            b"Editorial: Support the garden", b"Jo Lee | A fork in the path"
        )
        return extract(SITES["upenn"], page)

    for contents in [image, image + f"<p>{description}</p>"]:
        with pytest.raises(Excluded, match="contributor credit"):
            render(contents)
    with pytest.raises(ParseError):
        render(image, author="Kim Brown")
    with pytest.raises(ParseError):
        render(image, desc="An incomplete article was here.")
    assert render(image + CONTENT)["paragraphs"] == [START, END]


def test_penn_video_needs_episode_summary_or_only_related_links():
    player = '<div class="embed"><iframe src="https://www.youtube.com/embed/test"></iframe></div>'
    title = "Locust Talk with Jo Lee (Episode 3)"
    blurb = "<p>Columnist Jo Lee takes to Locust Walk for a weekly video series.</p>"
    next_link = '<p>Catch up on her <a href="/old">last episode</a>.</p>'
    other_title = "20 Questions with Jo Lee"
    links = "<p>Check out some of Jo’s columns so far:</p><p><a href='/old'>New schedules</a></p>"

    def render(content, heading=title):
        page = article("upenn", contents=content)
        page.body = page.body.replace(
            b"Editorial: Support the garden", heading.encode()
        )
        return extract(SITES["upenn"], page)

    for html, heading in [
        (blurb, title),
        (blurb + next_link, title),
        (links, other_title),
    ]:
        with pytest.raises(Excluded, match="video introduction"):
            render(player + html, heading)
        assert render(html, heading)["paragraphs"]
        assert render(player + html + CONTENT, heading)["paragraphs"][-1] == END
    assert (
        render(
            player + links.replace("<a href='/old'>", "<em>").replace("</a>", "</em>"),
            other_title,
        )["paragraphs"][-1]
        == "New schedules"
    )


@pytest.mark.parametrize(
    ("key", "notice", "kind", "by", "role"),
    [
        (
            "uoregon",
            "Editor’s note: This satirical article is part of the Emerald’s “Shallot” series. As such, the content is unbelievably fake.",
            "satire",
            "Daily Emerald",
            "unknown",
        ),
        (
            "uoregon",
            "Disclaimer: This is a part of our satirical Shallot series. All content is unbelievably fake.",
            "satire",
            "Daily Emerald",
            "unknown",
        ),
        (
            "ucsb",
            "*This article is intended to be read purely as satire.",
            "satire",
            "Jo Chen",
            "unknown",
        ),
        (
            "ucsb",
            "Note: All “Morning Stack” articles are fictional. Enjoy today's stack of satire!",
            "satire",
            "Jo Chen",
            "unknown",
        ),
        (
            "upenn",
            "Editorials represent the majority view of members of The Daily Pennsylvanian, Inc. Editorial Board. Editors have no reporting role on related topics.",
            "editorial",
            "Editorial Board",
            "editorial_board",
        ),
        (
            "cornell",
            "The above editorial reflects the opinions of The Cornell Daily Sun. Editorials are penned collaboratively by the Editor and Opinion Editor, independent of coverage and advertisers.",
            "editorial",
            "Opinion Department",
            "editorial_board",
        ),
        (
            "dartmouth",
            "The editorial board consists of the opinion editors and the editor-in-chief.",
            "editorial",
            "Editorial Board",
            "editorial_board",
        ),
        (
            "ucdavis",
            "Disclaimer: The views and opinions expressed by guest writers do not reflect the views of The California Aggie.",
            "editorial",
            "Jo Chen",
            "unknown",
        ),
    ],
)
def test_preserve_printed_notices_outside_prose(key, notice, kind, by, role):
    def render(suffix):
        return extract(
            SITES[key],
            article(key, contents=CONTENT + f"<p>{notice}{suffix}</p>", author=by),
        )

    a = render("")
    assert a["paragraphs"] == [START, END]
    assert a["publisher_notes"] == [notice]
    assert a["genre"] == kind and a["author_type"] == role
    assert notice in render(" The community can still do better.")["body"]


def test_cornell_signed_letter_continues_outside_paragraph_tags():
    def line(credit):
        return (
            f'<div dir="auto" style="text-align: right"><strong>{credit}</strong></div>'
        )

    def render(last):
        page = article(
            "cornell",
            contents=CONTENT + line("Jun Lee ’19") + line(last),
            author="Opinion Department",
        )
        page.body = page.body.replace(
            b"Editorial: Support the garden", b"LETTER TO THE EDITOR: Garden"
        )
        return extract(SITES["cornell"], page)

    a = render("Parker Kim ’20")
    assert a["source_matches"] and "aligned_signatures" in a["review_flags"]
    assert a["authors"] == ["Jun Lee", "Parker Kim"]
    assert a["byline"].endswith("Opinion Department")
    assert render("Sign up for news")["paragraphs"] == [START, END]


def test_cornell_only_restore_single_cell_bio_matching_published_author():
    bio = "Jun Lee is a freshman in the College. Jun can be reached at jun@example.org."

    def render(extra="", author="Jun Lee"):
        table = f'<figure class="wp-block-table"><table><tr><td><em>{bio}</em></td>{extra}</tr></table></figure>'
        return extract(
            SITES["cornell"],
            article("cornell", contents=CONTENT + table, author=author),
        )

    a = render()
    assert a["paragraphs"] == [START, END, bio]
    assert a["source_matches"] and "bio_in_table" in a["review_flags"]
    assert render("<td>Other</td>")["paragraphs"] == [START, END]
    assert render(author="Jay Lee")["paragraphs"] == [START, END]


def test_cornell_distinct_links_on_each_word_keep_word_boundaries():
    def render(paths):
        phrase = "".join(
            f'<a href="/{path}">{word}</a>'
            for path, word in zip(paths, ["we", "can", "do", "better"], strict=True)
        )
        return extract(
            SITES["cornell"],
            article("cornell", contents=CONTENT + f"<p>Surely {phrase}.</p>"),
        )

    a = render("1234")
    assert a["paragraphs"][-1] == "Surely we can do better."
    assert a["source_matches"] and "separated_link_words" in a["review_flags"]
    assert "separated_link_words" not in render("1111")["review_flags"]


def signed_page(key, title, closing, author=""):
    signature = "".join(f"<p>{line}</p>" for line in closing)
    page = article(key, author=author, contents=CONTENT + signature)
    page.body = page.body.replace(b"Editorial: Support the garden", title.encode())
    return extract(SITES[key], page)


@pytest.mark.parametrize(
    ("key", "title", "closing", "authors"),
    [
        ("upenn", "Guest Column by Lee Grant | A campus garden", [], ["Lee Grant"]),
        (
            "upenn",
            "Your Voice | Letter to the Editor",
            ["Dana King 2007 College graduate"],
            ["Dana King"],
        ),
        (
            "upenn",
            "Dana King | Our gardens",
            ["DANA KING is a College senior from Lane."],
            ["Dana King"],
        ),
        (
            "cornell",
            "GUEST ROOM | Our gardens",
            ["Dana King is a local volunteer. She can be reached at dk@example.org."],
            ["Dana King"],
        ),
        (
            "dartmouth",
            "Editors' Note",
            ["Lee Grant, Editor-in-Chief", "Kai Bell, Executive Editor"],
            ["Lee Grant", "Kai Bell"],
        ),
        (
            "dartmouth",
            "Vox Clamantis: Campus life",
            ["Lee Grant ’12", "Former Evening Managing Editor, The Dartmouth"],
            ["Lee Grant"],
        ),
        (
            "dartmouth",
            "Letter to the Editor: The garden",
            ["Ann Lee ’26 is a senior editor at the Dartmouth Garden Journal."],
            ["Ann Lee"],
        ),
        (
            "dartmouth",
            "Letter to the Editor: The garden",
            [
                "Lee Grant ’17",
                "Kai Bell ’18",
                "Lee Grant and Kai Bell tended the garden.",
            ],
            ["Lee Grant", "Kai Bell"],
        ),
    ],
)
def test_signed_features_without_a_printed_byline(key, title, closing, authors):
    a = signed_page(key, title, closing)
    assert a["authors"] == authors
    assert not a["byline"] and "missing_byline" in a["review_flags"]
    assert a["paragraphs"] == [START, END, *closing]
    assert signed_page(key, title, closing, "Other Author")["authors"] == [
        "Other Author"
    ]


@pytest.mark.parametrize(
    ("title", "closing", "authors"),
    [
        (
            "Letter to the Editor by 2 Academic Advisors in the College | Our gardens",
            ["Academic Advisors in the College", "Lee Grant", "Kai Bell"],
            ["Lee Grant", "Kai Bell"],
        ),
        (
            "Guest Column by 2 Penn Law faculty members | Open letter to our community",
            [
                "Sincerely,",
                "Penn Law faculty listed in order:",
                "Anne deRosa, Professor of Law",
                "Lin Wu (Civic Fund), Senior Fellow",
            ],
            ["Anne deRosa", "Lin Wu"],
        ),
        (
            "Guest Statement | An open letter to our community",
            [
                "Signatories as of May 2, 2017 follow in alphabetical order. Wharton faculty may join.",
                "Sam (Jo) Park",
                "Assistant Professor of Marketing",
                "Director, Retail Center",
                "Lee Wu, Jr.",
                "Professor of Urban Studies",
            ],
            ["Sam (Jo) Park", "Lee Wu, Jr."],
        ),
    ],
)
def test_penn_signatures_require_the_entire_group(title, closing, authors):
    a = signed_page("upenn", title, closing)
    assert a["authors"] == authors
    assert "author_in_signature" in a["review_flags"]
    assert a["author_type"] == ("guest" if title.startswith("Guest") else "unknown")
    for incomplete in (closing[:-1], closing + ["Read more here."]):
        assert not signed_page("upenn", title, incomplete)["authors"]


def test_unconfirmed_credits_leave_author_unknown():
    assert not signed_page("upenn", "Jo Lee | Our gardens", ["KAI BELL is a teacher."])[
        "authors"
    ]
    assert not signed_page(
        "dartmouth",
        "Letter to the Editor: Our gardens",
        ["Jo Lee ’19", "Kai Bell ’21", "John Lee and Kai Bell planted trees."],
    )["authors"]


def test_missing_dartmouth_cartoon_needs_a_matching_signed_headline():
    def page(credit, content):
        source = {
            "@type": "NewsArticle",
            "articleSection": "Opinion",
            "keywords": ["Opinion", "cartoon"],
            "author": [credit],
        }
        p = article(
            "dartmouth",
            author=credit,
            contents=content,
            head=f'<script type="application/ld+json">{json.dumps(source)}</script>',
        )
        p.body = p.body.replace(b"Editorial: Support the garden", b"Brown: The garden")
        return p

    site = SITES["dartmouth"]
    with pytest.raises(Excluded, match="tagged cartoon"):
        extract(site, page("Jamie Brown", ""))
    with pytest.raises(ParseError, match="missing"):
        extract(site, page("Jamie Fox", ""))
    assert extract(site, page("Jamie Brown", CONTENT))["paragraphs"] == [START, END]


def test_emerald_missing_attachment_with_only_a_caption():
    link = '<a rel="attachment wp-att-50" href="/?attachment_id=50"></a>'
    caption = "This is what the student garden might look like next season."
    with pytest.raises(ParseError, match="only an introduction"):
        extract(
            SITES["uoregon"], article("uoregon", contents=f"<p>{link}{caption}</p>")
        )
    assert (
        extract(
            SITES["uoregon"],
            article("uoregon", contents=f"<p>{link}{caption}</p>" + CONTENT),
        )["paragraphs"][-1]
        == END
    )


def test_redirect_only_penn_articles_honor_embedded_nofollow():
    js = '<script>window.location.href = "https://www.thedp.com/blog/test";</script>'
    head = '<meta name="robots" content="noindex, nofollow">'
    with pytest.raises(ParseError, match="publisher nofollow directive"):
        extract(SITES["upenn"], article("upenn", head=head, contents=js))
    real = extract(SITES["upenn"], article("upenn", head=head, contents=CONTENT + js))
    assert START in real["body"] and "window.location" not in real["body"]


@pytest.mark.parametrize(
    ("end", "names", "role"),
    [
        (["—Sam Lee, physics senior"], ["Sam Lee"], "student"),
        (["— Lee Park", "Physics, math and history junior"], ["Lee Park"], "student"),
        (
            ["— UT alumnus Kai Bell, in response to an earlier report."],
            ["Kai Bell"],
            "unknown",
        ),
        (
            ["Rosa West is a senior research fellow in the School of Music."],
            ["Rosa West"],
            "unknown",
        ),
        (["— Submitted by physics and math junior Jo Chen"], ["Jo Chen"], "student"),
        (["— Online commenter GardenFan"], [], "unknown"),
    ],
)
def test_texan_letters_identify_printed_writers_only(end, names, role):
    site = SITES["utaustin"]
    page = article(
        "utaustin",
        author="",
        head='<meta property="article:section" content="firing-lines">',
        contents=CONTENT + "".join(f"<p>{p}</p>" for p in end),
    )
    page.body = page.body.replace(
        b"Editorial: Support the garden", b"Letter to the Editor: Campus garden"
    )
    a = extract(site, page, label="Firing Lines")
    assert a["authors"] == names
    assert a["author_type"] == role
    assert a["byline"] is None and "missing_byline" in a["review_flags"]


def test_identify_texan_group_signatures_without_counting_usernames():
    from src.ingest.opinions.parsing.article_extraction import PRINTED_NAME
    from src.ingest.opinions.papers.texan_firing_lines import letter_names

    def names(paragraphs, flags, title="The campus paths"):
        return letter_names(title, "Firing Lines", paragraphs, PRINTED_NAME, flags)

    group = [
        "CAMPUS PATHS",
        START,
        "Lee Wu",
        "PARK ACCESS",
        END,
        "Pat Hill, history junior",
    ]
    flags = []
    assert names(group, flags) == ["Lee Wu", "Pat Hill"]
    assert "author_in_signature" in flags
    assert names(group[:-1], []) == []
    partial = [START, "—Sam Lee, history junior", END, "— Online commenter RedBird"]
    flags = []
    assert names(partial, flags) == ["Sam Lee"]
    assert "partial_signature_list" in flags and "student_signatures" not in flags

    older = [
        "We revisit two letters.",
        "New paths",
        "To the Editor:",
        START,
        "Ada Lee",
        "Box 100",
        "More gardens",
        "To the Editor:",
        END,
        "Mia Park",
        "Box 101",
    ]
    flags = []
    assert names(older, flags, "Fifty Years Later: 1966 Firing Lines") == [
        "Ada Lee",
        "Mia Park",
    ]
    assert "possible_syndication" in flags


def test_emerald_byline_genre_preserves_section_and_later_specific_desk():
    from src.ingest.opinions.parsing.article_extraction import merge_sections

    a = signed_page("uoregon", "O’Neill: A campus garden", [], "Pat O'Neill")
    assert a["genre"] == "column" and "signed_column" in a["review_flags"]
    assert a["section"] == "Opinion" and a["subsection"] is None
    merge_sections(SITES["uoregon"], a, [])
    assert a["genre"] == "column"
    merge_sections(SITES["uoregon"], a, ["Letters to the Editor"])
    assert a["genre"] == "letter"
    assert a["byline"] == "Pat O'Neill" and a["section"] == "Opinion"
    assert (
        signed_page("uoregon", "Lee: A garden", [], "Pat Chang")["genre"] == "opinion"
    )
    assert (
        signed_page("uoregon", "Lee: An open letter", [], "Pat Lee")["genre"]
        == "open_letter"
    )
    assert (
        signed_page("uoregon", "Emerald: A garden", [], "Daily Emerald")["genre"]
        == "opinion"
    )


def test_emerald_student_signatures_in_a_migrated_mailbag():
    lines = [
        "The neighborhood could use a garden. — Kim Lee, student",
        "Another view",
        "I would prefer a sheltered bus stop.",
        "— Jo Clark, undergraduate student",
    ]
    a = signed_page("uoregon", "Mailbag: Our neighborhood", lines, "Daily Emerald")
    assert a["byline"] == "Daily Emerald"
    assert a["authors"] == ["Kim Lee", "Jo Clark"] and a["author_type"] == "student"
    assert a["paragraphs"][-4:] == lines and a["genre"] == "letter"
    for credited in [
        lines + ["And one more thing."],
        ["— Dana Moe, resident", *lines],
        [*lines[:3], "— Jo Clark"],
    ]:
        partial = signed_page(
            "uoregon", "Mailbag: Our neighborhood", credited, "Daily Emerald"
        )
        assert "student_signatures" not in partial["review_flags"]
    named = signed_page("uoregon", "Mailbag: Our neighborhood", lines, "Other Writer")
    assert named["authors"] == ["Other Writer"]
