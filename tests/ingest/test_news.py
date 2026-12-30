"""News article extraction and desk configuration."""

import json
import pytest
import yaml
from src.ingest.opinions.collect.publisher_client import Page
from src.ingest.opinions.config.newspaper_sites import CONFIG, desk_settings, load_sites
from src.ingest.opinions.parsing.article_extraction import Excluded, extract, merge_sections

NEWS = load_sites("news")
SITE = NEWS["cornell"]
OPINION = load_sites("opinion")["cornell"]
LEAD = "The Common Council voted on Wednesday to expand the bus route along State Street."
MIDDLE = "Council members said the change would begin in the spring after a public hearing."
CLOSE = "Jane Roe is a staff writer and can be reached at the newsroom address."


def news_page(
    path="/article/2018/04/council-expands-bus-route",
    *,
    section="City",
    keywords=("news", "City", "sports"),
    title="Council expands bus route",
    paragraphs=(LEAD, MIDDLE, CLOSE),
):
    info = json.dumps(
        {
            "@type": "NewsArticle",
            "headline": title,
            "articleSection": section,
            "keywords": list(keywords),
            "datePublished": None,
        }
    )
    blocks = [f"<p>{p}</p>" for p in paragraphs]
    # An inline advertisement sits between paragraphs, as on the live site.
    blocks.insert(1, '<div class="d-block inline-ad"></div>')
    body = "".join(blocks)
    markup = f"""<html><head><script type="application/ld+json">{info}</script></head>
      <body><nav><a href="/section/news">News</a></nav>
      <article class="full-article"><h1>{title}</h1>
        <aside class="author-name"><a href="/staff/jane-roe">Jane Roe</a></aside>
        <span class="can-localize">Apr 17, 2018 1:09 pm</span>
        <div class="article-content">{body}
          <div class="mt-4"><hr><div class="row"><div class="col"><strong>Jane Roe</strong>
            <div class="font-italic"><p>Jane Roe is a member of the class of 2020.</p></div></div></div></div>
          <hr class="my-4"><div class="h5">Read More</div>
          <div class="row"><article><h3 class="headline"><a href="/article/2018/04/other">Other story</a></h3></article></div>
        </div></article></body></html>"""
    return Page(SITE.url(path), 200, markup.encode(), {})




def test_news_desk_lists_only_papers_with_news_sections():
    raw = yaml.safe_load(CONFIG.read_bytes())["papers"]
    assert set(NEWS) == {k for k, v in raw.items() if "news" in v}
    assert {"cornell", "dartmouth", "ucr", "ucdavis", "ucsantacruz", "ucsb"} <= set(NEWS)
    assert NEWS["brown"].access == "inventory"
    assert SITE.desk == "news" and OPINION.desk == "opinion"
    assert SITE.section == "News" and "/section/city" in SITE.sections
    assert not set(SITE.sections) & set(OPINION.sections)
    assert "/section/news-analysis" in SITE.excluded and not OPINION.excluded
    # The same publisher identity, access rules and delay as the opinion run.
    for name in ("domain", "layout", "access", "delay", "body", "listing", "path"):
        assert getattr(SITE, name) == getattr(OPINION, name)
    # Opinion categories do not carry over to the news desk.
    assert not SITE.api_categories


def test_news_settings_are_validated():
    paper = {"layout": "snworks", "news": {"sections": {"/section/news": "News"}}}
    assert desk_settings("x", paper, "opinion") == {"layout": "snworks"}
    assert desk_settings("x", {"layout": "snworks"}, "news") is None
    for news in (
        {"sections": {}},
        {"sections": {"/section/news": "News"}, "delay": 1},
        {
            "sections": {"/section/news": "News"},
            "excluded": {"/section/news": "both"},
        },
        {"sections": {"/section/news": "News"}, "excluded": {"/section/arts": ""}},
    ):
        with pytest.raises(ValueError):
            desk_settings("x", {"layout": "snworks", "news": news}, "news")
    with pytest.raises(ValueError):
        load_sites("sports")


def test_news_article_keeps_publisher_labels_and_paragraphs():
    a = extract(SITE, news_page(), label="News")
    assert a["genre"] == "news" and a["section"] == "News"
    assert a["subsection"] == "City"
    # Labels from other desks stay so that the analysis can filter them.
    assert a["section_labels"] == ["City", "news", "sports", "News"]
    assert a["paragraphs"] == [LEAD, MIDDLE, CLOSE]
    assert a["byline"] == "By Jane Roe" and a["authors"] == ["Jane Roe"]
    assert a["published"] == "2018-04-17" and a["date_precision"] == "day"
    assert a["extraction_method"] == "html:article.full-article .article-content"
    assert a["publisher_notes"] == [] and a["source_matches"]
    # The same page on the opinion desk gets the shared paragraph rules.
    assert extract(OPINION, news_page(), label="Opinion")["paragraphs"] == a["paragraphs"]


def test_news_subsection_from_listing_and_later_discovery():
    a = extract(SITE, news_page(section="homepage", keywords=("news",)), label="News")
    assert a["subsection"] is None and a["section_labels"] == ["news", "News"]
    merge_sections(SITE, a, ["Campus", "Sports"])
    assert a["subsection"] == "Campus" and a["genre"] == "news"
    assert "Sports" not in a["section_labels"]
    b = extract(SITE, news_page(section="homepage", keywords=()), label="Elections")
    assert b["section"] == "News" and b["subsection"] == "Elections"


def test_news_still_excludes_non_written_formats():
    with pytest.raises(Excluded, match="non-written"):
        extract(SITE, news_page(title="Photo Gallery: Slope Day"), label="News")


def test_news_desk_excludes_publisher_opinion_labels():
    from src.ingest.opinions.parsing.article_extraction import news_scope_exclusion

    # A column cross-listed under a news section carries the Opinion label.
    with pytest.raises(Excluded, match="publisher opinion label"):
        extract(SITE, news_page(section="Opinion", keywords=("Elections",)), label="Elections")
    # Cornell's plural Columns category is opinion.
    with pytest.raises(Excluded, match="publisher opinion label"):
        extract(SITE, news_page(keywords=("Columns", "Elections")), label="Elections")
    # Keyword tags about op-eds appear on news stories and stay in scope.
    a = extract(SITE, news_page(keywords=("news", "op-ed", "editorial", "letters")), label="News")
    assert a["genre"] == "news"
    # The UCSD Guardian's singular Column marks weekly news briefs.
    brief = {"section_labels": ["News in Brief", "Column"], "subsection": "News in Brief"}
    assert news_scope_exclusion(brief) == ""
    letter = {"section_labels": ["News"], "subsection": "Letter to the Editor"}
    assert news_scope_exclusion(letter) == "signed letter to the editor on news desk"
    # The opinion desk keeps its own rules.
    assert extract(OPINION, news_page(section="Opinion"), label="Opinion")["section"] == "Opinion"


def test_news_desk_excludes_short_media_posts_and_redirect_stubs():
    from src.ingest.opinions.parsing.article_extraction import news_scope_exclusion

    def rec(title, *paragraphs):
        return {"title": title, "paragraphs": list(paragraphs), "section_labels": ["News"]}

    media = "media post without article text"
    assert news_scope_exclusion(rec("NEWSFLASH | Applefest", "https://youtu.be/abc", "Sun Multimedia goes to Applefest.")) == media
    assert news_scope_exclusion(rec("Garrett in pictures", '[gallery columns="1" ids="1,2"]')) == media
    assert news_scope_exclusion(rec("Slideshow: Holi 2016", "Photos by the photo staff.")) == media
    assert news_scope_exclusion(rec("Welcome Back", "You should be redirected. If not, click here.")) == (
        "redirect stub without article text"
    )
    # Real writing with the same title words or a link stays in scope.
    long_blog = " ".join(["Thousands marched downtown on Saturday."] * 30)
    assert news_scope_exclusion(rec("LIVE COVERAGE: March downtown", long_blog)) == ""
    brief = "Cornell suspended the Pi Kappa Alpha fraternity on Friday, making it the third suspension this month."
    assert news_scope_exclusion(rec("Cornell Suspends Third Fraternity", brief)) == ""
    linked = " ".join(["The council met on Tuesday to vote on the budget."] * 5) + " https://example.com/agenda"
    assert news_scope_exclusion(rec("Council passes budget", linked)) == ""
    # A real page reaches the same rule during extraction.
    with pytest.raises(Excluded, match="redirect stub"):
        extract(SITE, news_page(paragraphs=("You should be redirected. If not, click here.",)), label="News")
