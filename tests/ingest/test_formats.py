"""Media introductions are not written columns. Use synthetic text throughout."""

import pytest
from test_extract import CONTENT, article

from src.ingest.opinions.parsing.article_extraction import Excluded, ParseError, extract
from src.ingest.opinions.parsing.media_formats import media_only
from src.ingest.opinions.config.newspaper_sites import SITES


@pytest.mark.parametrize(
    ("key", "headline", "teaser", "evidence", "reason"),
    [
        (
            "upenn",
            "Apply to be an Opinion Columnist!",
            "<p>Redirecting …</p>",
            "<script>document.location = 'https://docs.google.com/forms/example'</script>",
            "application redirect",
        ),
        (
            "utaustin",
            "Campus life in four pictures",
            "<p>An overview.</p>",
            '<div class="sno-story-wrap"><img class="feature-image" src="/wp-content/uploads/panel.png"></div>',
            "picture panel",
        ),
    ],
)
def test_non_articles_require_an_identifiable_form_or_image(
    key, headline, teaser, evidence, reason
):
    def read(body):
        page = article(key, contents=body)
        page.body = page.body.replace(
            b"Editorial: Support the garden", headline.encode()
        )
        return extract(SITES[key], page)

    with pytest.raises(Excluded, match=reason):
        read(teaser + evidence)
    with pytest.raises(ParseError, match="missing"):
        read(teaser)
    assert "Students voted" in read(teaser + evidence + CONTENT)["body"]


@pytest.mark.parametrize(
    "key,medium,labels,title,paragraphs",
    [
        (
            "ucdavis",
            "illustration",
            ["Humor"],
            "Kim Smith Cartoon",
            ["A flower in a pot"],
        ),
        (
            "ucdavis",
            "illustration",
            ["Humor"],
            "Community Day",
            ["On the quad (click comic to enlarge)"],
        ),
        (
            "ucdavis",
            "illustration",
            ["Humor"],
            "Welcome bingo",
            ["Today here is a BINGO card for you to print one out."],
        ),
        (
            "ucdavis",
            "",
            [],
            "The rose",
            [
                "Disclaimer: The views and opinions expressed by individual cartoonists do not reflect The California Aggie."
            ],
        ),
        (
            "ucsd",
            "",
            [],
            "Annual issue",
            ["[issuu width=222 documentId=ab321-0000 unit=px]"],
        ),
        ("ucsd", "", [], "Exhibit", ["{gallery}345:456:111:1:9{/gallery}"]),
        (
            "dartmouth",
            "poll",
            [],
            "Students' one-word responses",
            [
                "When asked in a recent poll by The Dartmouth to describe campus in one word, people said green."
            ],
        ),
        (
            "dartmouth",
            "",
            ["cartoon"],
            "Doodles",
            [
                "Correction appended (July 1): This cartoon was mistakenly attributed to an editor."
            ],
        ),
        (
            "swarthmore",
            "",
            [],
            "Questions",
            [
                "Video by Student, Interview/Editing by Editor",
                "Click on a question to show the video response.",
                "How do you choose a class?",
            ],
        ),
        (
            "swarthmore",
            "",
            [],
            "Our interview",
            [
                "https://vimeo.com/234",
                "“We have room for more plants.”",
                "Our host sits down with a gardener.",
            ],
        ),
        (
            "swarthmore",
            "",
            [],
            "Weekly update",
            [
                "http://vimeo.com/444",
                "They consider the proposals for the garden.",
                "Video: Jo Doe",
            ],
        ),
        (
            "uoregon",
            "",
            [],
            "Today's drawing",
            ["Illustrator Anne Doe pokes fun at the campus bridge."],
        ),
        (
            "uoregon",
            "audio",
            ["podcasts"],
            "Debate",
            ["The hosts discuss our cafeteria."],
        ),
        (
            "uoregon",
            "audio",
            [],
            "The garden podcast",
            [
                "A gardening program.",
                "From the Emerald Podcast Network.",
                "A student produced and edited this podcast.",
            ],
        ),
        (
            "uoregon",
            "video",
            ["Video"],
            "Interviews",
            ["Our opinion columnist talks to a gardener. Credits @producer @host"],
        ),
        (
            "cornell",
            "",
            [],
            "Show",
            [
                "Listen to the podcast.",
                "Click here to read the column.",
                "http://www.youtube.com/watch?v=a",
                "http://www.youtube.com/watch?v=b",
            ],
        ),
        (
            "cornell",
            "video",
            ["Video"],
            "Debate",
            [
                "A debate in a conversation with our editor.",
                "Filmed by One",
                "Edited by Two",
                "Produced by Three",
            ],
        ),
        (
            "cornell",
            "video",
            ["Video", "podcast"],
            "Interview",
            [
                "We sat down with a leader.",
                "The Sun is committed to providing diverse perspectives.",
            ],
        ),
        (
            "utaustin",
            "video",
            ["Video"],
            "Film",
            [
                "We asked students about the garden.",
                "Produced by Jamie",
                "Cover Photo by Alex",
            ],
        ),
    ],
)
def test_recognized_formats_keep_transcripts_and_substantial_prose(
    key, medium, labels, title, paragraphs
):
    assert media_only(key, title, labels, medium, paragraphs, [])
    for more in [
        ["Transcript:", "Host: Why now?", "Guest: Spring is here."],
        ["A thoughtful statement about the university. " * 60],
    ]:
        assert not media_only(key, title, labels, medium, [*paragraphs, *more], [])


def test_show_feature_with_a_written_recommendation_and_board_statement():
    notes = [
        "This week's selection from the student radio station WSRN.",
        "You can also download the mp3.",
    ]
    assert media_only(
        "swarthmore", "Premiere", [], "", ["The new show premieres this week."], notes
    )
    assert not media_only(
        "swarthmore",
        "Premiere",
        [],
        "",
        [
            "The show premieres this week.",
            "We recommend listening because it gives students a new voice.",
        ],
        notes,
    )
    assert not media_only(
        "swarthmore",
        "Videos: A new space",
        ["Opinion"],
        "video",
        [
            "Our editorial board supports building a student center.",
            "Jo Hill",
            "Lee Smith",
        ],
        [],
    )


def test_podcast_player_requires_evidence_of_an_introduction():
    embed = '<iframe src="https://w.soundcloud.com/player/?url=example"></iframe>'
    intro = "<p>Two editors discuss the newest housing survey.</p>"
    tag = '<meta property="article:section" content="podcasts">'
    site = SITES["uoregon"]
    with pytest.raises(Excluded, match="podcast introduction"):
        extract(site, article(site.key, contents=embed + intro, head=tag))
    assert extract(site, article(site.key, contents=intro, head=tag))["word_count"] > 5
    assert (
        len(
            extract(
                site, article(site.key, contents=embed + intro + CONTENT, head=tag)
            )["paragraphs"]
        )
        == 3
    )


def test_old_cartoon_attachment_with_publisher_prefix():
    link = (
        '<a rel="attachment wp-att-24" href="/2011/07/10/story/ode-cartoon-rain/"></a>'
    )
    with pytest.raises(Excluded, match="cartoon"):
        extract(SITES["uoregon"], article("uoregon", contents=link))
    assert (
        len(
            extract(SITES["uoregon"], article("uoregon", contents=link + CONTENT))[
                "paragraphs"
            ]
        )
        == 2
    )


def test_emerald_copy_notes_and_source_markers_stay_out_of_prose():
    open_line = "Our campus needs tomatoes @@checked@@. We could plant them here."
    refs = "@@https://example.org/a@@, @@https://example.org/b@@, @@checked@@"
    notes = "@@copy note one@@@@copy note two@@"
    content = (
        f"<p>{open_line}</p><p>Our neighbors agree. {refs}</p>"
        f"<p>{notes}</p><p>@@https://example.org/c@</p>"
        "<p>[soundcloud url=”http://api.soundcloud.com/tracks/123″]</p>"
        "<p>[odephotoshelter id=”G123”]</p>"
    )
    page = article(
        "uoregon",
        contents=content,
        date_tag='<meta property="article:published_time" content="2012-04-17">',
    )
    a = extract(SITES["uoregon"], page)
    assert a["paragraphs"] == [
        "Our campus needs tomatoes. We could plant them here.",
        "Our neighbors agree.",
    ]
    assert a["source_matches"] and "copy_desk_annotations" in a["review_flags"]
    assert "embedded_media_code" in a["review_flags"]
    assert a["publisher_notes"][:4] == ["@@checked@@", *refs.split(", ")]
    assert len(a["publisher_notes"]) == 9


@pytest.mark.parametrize(
    "line",
    [
        "The title @@unclosed at the start.",
        "The garden@@possible@@ers can come at noon.",
        "This note ends here @@",
        "A@@" + ("a" * 301) + "@@ address.",
    ],
)
def test_emerald_unpaired_or_ambiguous_delimiters_preserve_text(line):
    page = article(
        "uoregon",
        contents=f"<p>{line}</p>" + CONTENT,
        date_tag='<meta property="article:published_time" content="2011-04-17">',
    )
    a = extract(SITES["uoregon"], page)
    assert line in a["paragraphs"] and "unresolved_annotation" in a["review_flags"]


@pytest.mark.parametrize("key,year", [("ucsd", 2012), ("uoregon", 2018)])
def test_copy_note_rules_confined_to_the_emerald_migration(key, year):
    page = article(
        key,
        contents="<p>Handle @@example@@ with care.</p>" + CONTENT,
        date_tag=f'<meta property="article:published_time" content="{year}-04-17">',
    )
    a = extract(SITES[key], page)
    assert (
        "@@example@@" in a["body"] and "copy_desk_annotations" not in a["review_flags"]
    )


def test_dartmouth_cartoon_correction_requires_matching_title_and_no_column():
    correction = [
        "Correction Appended (May 3, 2018):",
        (
            'The print version of "The Garden" included an incorrect title and byline. '
            "The online version has been updated to reflect the correct title and cartoonist."
        ),
    ]

    def reason(title, body, label="cartoon-of-the-day"):
        return media_only("dartmouth", title, [label], "", body, [])

    assert (
        reason("The Garden", correction) == "cartoon correction without article prose"
    )
    assert not reason("Other", correction)
    assert not reason("The Garden", correction + ["The mayor should build our garden."])
    assert not reason("The Garden", correction, "Opinion")


def test_emerald_opinion_podcast_needs_a_written_piece_or_transcript():
    site = SITES["uoregon"]
    url = site.url("/12345/multimedia/podcasts-2/garden/")
    assert site.is_article(url)
    assert not site.is_article(url.replace("podcasts-2", "random"))
    summary = (
        "<p>Host Lee Kim sits down with a writer to discuss campus gardens.</p>"
        "<p>Edited by Kim Lee</p><p>Music is Garden Party from Free Music Archive</p>"
    )

    def fetch(body):
        page = article(
            "uoregon",
            contents=body,
            head='<meta property="article:section" content="Podcasts">',
        )
        page.url = url
        page.body = page.body.replace(
            b"Editorial: Support the garden", b"How It's Reported: Garden"
        ).replace(
            b"<body>",
            b'<body><div class="sno-story-wrap"><div class="newembedcontainer"><iframe src="https://open.spotify.com/embed/episode/abc?lang=en"></iframe></div></div>',
        )
        return extract(site, page, label="Opinion")

    with pytest.raises(Excluded, match="podcast introduction"):
        fetch(summary)
    assert "Transcript" in fetch(summary + "<p>Transcript</p>" + CONTENT)["body"]
