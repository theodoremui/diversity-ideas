"""The scout proposes news blocks from fake publisher pages, with no live requests."""

import asyncio
import difflib
import json
import re
from datetime import date, timedelta
from urllib.parse import parse_qs, urlsplit

import pytest
import yaml

from src.ingest.opinions.__main__ import main
from src.ingest.opinions.collect import news_scout as scout_module
from src.ingest.opinions.collect.news_scout import (
    Pilot,
    Proposal,
    ScoutError,
    Section,
    category_sections,
    compare,
    insert_block,
    menu_sections,
    news_site,
    render,
    scalar,
    scout,
    write_block,
)
from src.ingest.opinions.collect.publisher_client import FetchError, Page
from src.ingest.opinions.config import section_rules as rules
from src.ingest.opinions.config.newspaper_sites import CONFIG, load_sites

OPINION = load_sites("opinion")
NEWS = load_sites("news")
WORDS = (
    "The town council met on Tuesday evening to discuss a proposal for new student "
    "housing near the north end of campus, and several residents spoke during the "
    "public comment period about traffic, parking and the cost of rent in the area. "
)


class FakeClient:
    """Serve pages from a routing function and record every request."""

    def __init__(self, route):
        self.route = route
        self.urls = []

    async def get(self, site, url, *, kind="article", headers=None):
        self.urls.append(url)
        page = self.route(url)
        if page is None:
            raise FetchError("HTTP 404", code=404)
        return page


def html(url, body, headers=None):
    return Page(url, 200, body.encode(), headers or {})


def run(coro):
    return asyncio.run(coro)


# ------------------------------------------------------------ rule table


def cornell_menu():
    """Cornell's live menu as reviewed on December 18, 2026."""
    S = Section
    return [
        S("/section/news", "News"),
        S("/section/city", "City", "/section/news"),
        S("/section/administration", "Administration", "/section/news"),
        S("/section/campus", "Campus", "/section/news"),
        S("/section/elections", "Elections", "/section/news"),
        S("/section/investigations", "Investigations", "/section/news"),
        S("/section/in-data", "In Data", "/section/news"),
        S("/section/cornell-chi-phi-lawsuit", "Cornell Chi Phi Lawsuit", "/section/news"),
        S("/section/opinion", "Opinion"),
        S("/section/news-analysis", "News Analysis", "/section/opinion"),
        S("/section/guest-room", "Guest Room", "/section/opinion"),
        S("/section/science", "Science & Tech"),
        S("/section/weather", "Weather", "/section/science"),
        S("/section/sports", "Sports"),
        S("/section/football", "Football", "/section/sports"),
        S("/section/arts", "Arts & Culture"),
        S("/section/music", "Music", "/section/arts"),
        S("/section/lifestyle", "Lifestyle"),
        S("/section/campus-life", "Campus Life", "/section/lifestyle"),
        S("/section/dining-housing-investigations", "Dining & Housing Investigations", "/section/lifestyle"),
        S("/section/multimedia", "Multimedia"),
        S("/section/about", "About"),
        S("/section/life-at-the-sun", "Life at the Sun", "/section/about"),
    ]


def test_rules_reproduce_the_cornell_block():
    menu = cornell_menu()
    decided = rules.sort_sections(menu, OPINION["cornell"].sections)
    included = {p for p, d in decided.items() if d.action == rules.INCLUDE}
    assert included == set(NEWS["cornell"].sections)
    out = {p for p, d in decided.items() if d.action in {rules.EXCLUDE, "covered"}}
    assert set(NEWS["cornell"].excluded) <= out
    assert not [p for p, d in decided.items() if d.action == rules.REVIEW]
    # A child of a news section still leaves when its own name is out of scope.
    assert decided["/section/weather"].action == rules.EXCLUDE
    # News Analysis sits under Opinion, so the opinion exclusion covers it.
    assert decided["/section/news-analysis"].action == "covered"
    assert decided["/section/dining-housing-investigations"].action == "covered"


def test_rules_reproduce_the_dartmouth_block():
    menu = [
        Section(f"/section/{s}", s.title())
        for s in ("news", "college", "opinion", "sports", "arts", "mirror", "data", "multimedia", "cartoon", "podcast")
    ]
    decided = rules.sort_sections(menu, OPINION["dartmouth"].sections)
    included = {p for p, d in decided.items() if d.action == rules.INCLUDE}
    excluded = {p for p, d in decided.items() if d.action == rules.EXCLUDE}
    assert included == set(NEWS["dartmouth"].sections)
    assert excluded == set(NEWS["dartmouth"].excluded)


@pytest.mark.parametrize(
    "path,label,action",
    [
        ("/section/sports-news", "Sports News", rules.EXCLUDE),
        ("/category/news/campus/", "Campus", rules.INCLUDE),
        ("/section/statements", "Statements", rules.REVIEW),
        ("/category/arts-entertainment/", "Arts & Entertainment", rules.EXCLUDE),
        ("/category/features/", "Features", rules.EXCLUDE),
        ("/category/science-news/", "Science News", rules.INCLUDE),
        ("/category/uncategorized/", "Uncategorized", rules.EXCLUDE),
        ("/category/the-weekender/", "The Weekender", rules.EXCLUDE),
        # Homepage layout tags seen at UCSD and Oregon.
        ("/category/placement/sub-1/", "Row 2 Section 1", rules.EXCLUDE),
        ("/category/placement/headline/", "Row 1 Section 1", rules.EXCLUDE),
        ("/category/featured/", "Featured", rules.EXCLUDE),
        ("/category/latest/", "Latest", rules.EXCLUDE),
        ("/category/promotedposts/", "promotedposts", rules.EXCLUDE),
        ("/category/media/24-to-25-papers/", "2024-25 Newspapers", rules.EXCLUDE),
        # A magazine name beats a news word; a recap is left for review.
        ("/category/ethos-world/", "ethos-world", rules.EXCLUDE),
        ("/category/best-of-campus/", "best-of-campus", rules.EXCLUDE),
        ("/category/yearinreview/", "Year in Review", rules.REVIEW),
        ("/category/world/", "World", rules.INCLUDE),
    ],
)
def test_rules_match_whole_words(path, label, action):
    assert rules.decide(path, label).action == action


def test_opinion_sections_are_always_excluded():
    menu = [Section("/section/statements", "Statements")]
    decided = rules.sort_sections(menu, {"/section/statements": "Statements"})
    assert decided["/section/statements"].reason == "Collected separately by the opinion desk."


# ------------------------------------------------------------ section discovery


def test_menu_keeps_nesting_from_lists_and_dropdowns():
    site = news_site(OPINION["dartmouth"], {"/": "Home"})
    body = """<html><body><nav><ul>
      <li class="dropdown"><a href="/section/news">News</a>
        <div class="dropdown-menu"><a href="/section/city">City</a>
        <a href="https://www.thedartmouth.com/section/campus/">Campus</a></div></li>
      <li><a href="/section/sports">Sports</a>
        <ul><li><a href="/section/football">Football</a></li></ul></li>
      <li><a href="/page/donate">Donate</a></li>
      <li><a href="https://elsewhere.example/section/news">Other site</a></li>
    </ul></nav>
    <footer><a href="/section/news">News</a><a href="/section/data">Data</a></footer>
    </body></html>"""
    found = {s.path: s for s in menu_sections(site, html(site.base + "/", body))}
    assert list(found) == [
        "/section/news",
        "/section/city",
        "/section/campus",
        "/section/sports",
        "/section/football",
        "/section/data",
    ]
    assert found["/section/city"].parent == "/section/news"
    assert found["/section/campus"].parent == "/section/news"
    assert found["/section/football"].parent == "/section/sports"
    assert found["/section/news"].parent == found["/section/data"].parent == ""


def test_category_list_reads_every_page_and_parent():
    site = news_site(OPINION["ucsd"], {"/": "Home"})
    pages = {
        1: [
            {"id": 3, "name": "News", "slug": "news", "parent": 0, "count": 900, "link": f"{site.base}/category/news/"},
            {"id": 9, "name": "Campus &amp; City", "slug": "campus", "parent": 3, "count": 40, "link": f"{site.base}/category/news/campus/"},
        ],
        2: [
            {"id": 12, "name": "Empty", "slug": "empty", "parent": 0, "count": 0, "link": f"{site.base}/category/empty/"},
            {"id": 13, "name": "Elsewhere", "slug": "x", "parent": 0, "count": 5, "link": "https://other.example/category/x/"},
        ],
    }

    def route(url):
        n = int(parse_qs(urlsplit(url).query)["page"][0])
        return html(url, json.dumps(pages[n]), {"x-wp-totalpages": "2"})

    client = FakeClient(route)
    fetch = scout_module.Fetcher(client, site)
    sections = run(category_sections(site, fetch))
    assert [(s.path, s.label, s.parent, s.count, s.id) for s in sections] == [
        ("/category/news/", "News", "", 900, 3),
        ("/category/news/campus/", "Campus & City", "/category/news/", 40, 9),
    ]
    assert fetch.count == 2


# ------------------------------------------------------------ an SNworks paper


START = date(2026, 12, 10)
STORIES = 1000
STEP = timedelta(days=(START - date(2008, 1, 15)).days / STORIES)


def story_date(i):
    return START - STEP * i


def story_path(i):
    d = story_date(i)
    slug = f"daily-debriefing-{i}" if i % 7 == 0 else f"council-story-{i}"
    return f"/article/{d:%Y}/{d:%m}/{slug}"


def snworks_listing(site, n, last):
    cards = []
    for i in range((n - 1) * 20, min(n * 20, STORIES)):
        d = story_date(i)
        cards.append(
            f'<article><h3 class="headline"><a href="{story_path(i)}">Story {i}</a></h3>'
            f'<span class="dateline">{d:%b} {d.day}, {d:%Y}</span></article>'
        )
    pager = ['<a href="/section/news?page=1&per_page=20">First</a>']
    if n > 1:
        pager.append(f'<a href="/section/news?page={n - 1}&per_page=20">Previous</a>')
    if n < last:
        pager.append(f'<a href="/section/news?page={n + 1}&per_page=20">Next</a>')
        pager.append(f'<a href="/section/news?page={last}&per_page=20">Last</a>')
    return f"""<html><body><main id="main-content">{''.join(cards)}</main>
      <div class="pagination">{''.join(pager)}</div></body></html>"""


def snworks_article(site, url):
    i = int(urlsplit(url).path.rsplit("-", 1)[1])
    d = story_date(i)
    paragraphs = "".join(f"<p>{WORDS}Paragraph {k} of story {i}.</p>" for k in range(6))
    if i % 11 == 0:
        paragraphs = "<p>Brief.</p>"
    info = json.dumps({"@type": "NewsArticle", "headline": f"Story {i}", "articleSection": "News"})
    return f"""<html><head><script type="application/ld+json">{info}</script></head><body>
      <article class="full-article"><h1>Story {i}</h1>
      <aside class="author-name"><a href="/staff/jane-roe">Jane Roe</a></aside>
      <span class="can-localize">{d:%b} {d.day}, {d:%Y} 1:09 pm</span>
      <div class="article-content">{paragraphs}</div></article></body></html>"""


def snworks_route(site, last=50):
    menu = """<html><body><nav><ul>
      <li><a href="/section/news">News</a><ul>
        <li><a href="/section/college">College</a></li></ul></li>
      <li><a href="/section/opinion">Opinion</a></li>
      <li><a href="/section/sports">Sports</a></li>
      <li><a href="/section/data">Data</a></li>
      <li><a href="/section/mirror">Mirror</a></li>
      <li><a href="/section/obscure-desk">Obscure Desk</a></li>
    </ul></nav></body></html>"""

    def route(url):
        part = urlsplit(url)
        if part.path == "/":
            return html(url, menu)
        if part.path == "/section/news":
            n = int(parse_qs(part.query).get("page", ["1"])[0])
            return html(url, snworks_listing(site, n, last)) if n <= last else None
        if part.path.startswith("/article/"):
            return html(url, snworks_article(site, url))
        return None

    return route


def test_scout_proposes_an_snworks_block():
    site = OPINION["dartmouth"]
    client = FakeClient(snworks_route(site))
    proposal = run(scout(site, client))
    assert proposal.source == "site menu"
    assert proposal.main == "/section/news"
    assert [s.path for s in proposal.included] == ["/section/news", "/section/college", "/section/data"]
    assert [s.path for s in proposal.review] == ["/section/obscure-desk"]
    assert proposal.pages == 50 and proposal.oldest.startswith("2008")
    windows = {p.period: p for p in proposal.pilots}
    assert 2010 <= int(windows["early"].published[:4]) <= 2016
    assert 2017 <= int(windows["middle"].published[:4]) <= 2021
    assert int(windows["recent"].published[:4]) >= 2022
    for pilot in proposal.pilots:
        assert "debriefing" not in pilot.path and pilot.words >= 150
    assert proposal.ready
    # Jumping by estimated dates keeps the request count small.
    assert proposal.requests == len(client.urls) <= 25
    assert 0 < proposal.estimate["2016-2026"] < 1000 * 1.1


def test_render_is_valid_yaml_under_the_paper():
    site = OPINION["dartmouth"]
    proposal = run(scout(site, FakeClient(snworks_route(site))))
    block = render(proposal, date(2026, 12, 19))
    data = yaml.safe_load("paper:\n" + block)["paper"]["news"]
    assert list(data["sections"]) == ["/section/news", "/section/college", "/section/data"]
    assert data["excluded"]["/section/sports"] == "Sports desk is out of scope."
    assert len(data["pilot"]) == 3
    assert "# /section/obscure-desk: Obscure Desk" in block
    assert "December 19, 2026" in block


def test_compare_with_a_configured_block():
    site = OPINION["dartmouth"]
    proposal = run(scout(site, FakeClient(snworks_route(site))))
    report = compare(proposal, NEWS["dartmouth"])
    assert "News sections in both: 3 of 3" in report
    assert "Missing" not in report and "Extra" not in report


def test_scout_reports_missing_early_years():
    """An index that starts in 2021 cannot supply early or middle pilots."""
    site = OPINION["dartmouth"]
    route = snworks_route(site, last=4)
    proposal = run(scout(site, FakeClient(route)))
    missing = [p.period for p in proposal.pilots if not p.path]
    assert missing == ["early", "middle"]
    assert not proposal.ready
    assert "PILOT NEEDED: no early story" in render(proposal)


def test_scout_refuses_papers_without_full_access():
    with pytest.raises(ScoutError, match="inventory"):
        run(scout(OPINION["brown"], FakeClient(lambda url: None)))


# ------------------------------------------------------------ a WordPress paper


def sno_article(url, when):
    paragraphs = "".join(f"<p>{WORDS}Paragraph {k}.</p>" for k in range(6))
    return f"""<html><body><div class="sno-story-wrap">
      <h1 class="sno-story-headline">Council story</h1>
      <div class="sno-story-byline"><span class="byline-name">Jane Roe</span></div>
      <div class="sno-story-date"><span class="time-wrapper">{when:%B} {when.day}, {when:%Y}</span></div>
      <div id="sno-story-body-content">{paragraphs}</div></div></body></html>"""


def wordpress_route(site):
    categories = [
        {"id": 3, "name": "News", "parent": 0, "count": 5000, "link": f"{site.base}/category/news/"},
        {"id": 4, "name": "Campus", "parent": 3, "count": 800, "link": f"{site.base}/category/news/campus/"},
        {"id": 5, "name": "Sports", "parent": 0, "count": 3000, "link": f"{site.base}/category/sports/"},
        {"id": 6, "name": "Football", "parent": 5, "count": 900, "link": f"{site.base}/category/sports/football/"},
        {"id": 8, "name": "Opinion", "parent": 0, "count": 2000, "link": f"{site.base}/category/opinion/"},
        {"id": 9, "name": "Quirky", "parent": 0, "count": 4, "link": f"{site.base}/category/quirky/"},
    ]
    articles = {}

    def route(url):
        part = urlsplit(url)
        query = {k: v[0] for k, v in parse_qs(part.query).items()}
        if part.path == "/wp-json/wp/v2/categories":
            return html(url, json.dumps(categories), {"x-wp-totalpages": "1"})
        if part.path == "/wp-json/wp/v2/posts":
            if query.get("_fields") == "id":
                return html(url, "[]", {"x-wp-total": "1200"})
            if query.get("order") == "asc":
                rows = [("2009-02-03", "first-story")]
            else:
                year = int(query["after"][:4])
                rows = [(f"{year}-03-0{k}", f"story-{year}-{k}") for k in range(1, 4)]
            out = []
            for when, slug in rows:
                d = date.fromisoformat(when)
                link = f"{site.base}/{d:%Y}/{d:%m}/{d:%d}/{slug}/"
                articles[urlsplit(link).path] = d
                out.append({"link": link, "date": when + "T10:00:00"})
            return html(url, json.dumps(out))
        if part.path in articles:
            return html(url, sno_article(url, articles[part.path]))
        return None

    return route


def test_scout_uses_the_wordpress_category_list_and_post_search():
    site = OPINION["ucsd"]
    client = FakeClient(wordpress_route(site))
    proposal = run(scout(site, client))
    assert proposal.source == "category list"
    assert [s.path for s in proposal.included] == ["/category/news/", "/category/news/campus/"]
    decided = {s.path: proposal.decisions[s.path].action for s in proposal.sections}
    assert decided["/category/sports/football/"] == "covered"
    assert proposal.oldest == "2009-02"
    assert proposal.estimate == {"2016-2026": 1320, "2010-2015": 1320}
    assert [p.published[:4] for p in proposal.pilots] == ["2012", "2019", str(date.today().year)]
    assert proposal.ready
    block = render(proposal)
    assert "Category IDs for a later API route: {3: News, 4: Campus}" in block
    assert "Small categories left out: Quirky (4)" in block
    assert "/category/sports/: Sports desk is out of scope. Covers 1 subsection." in block


def test_scout_falls_back_to_the_menu_when_the_api_is_blocked():
    site = OPINION["ucsd"]
    calls = []

    def route(url):
        calls.append(url)
        if "/wp-json/" in url:
            return None
        if urlsplit(url).path == "/":
            return html(url, '<nav><a href="/category/news/">News</a></nav>')
        return None

    proposal = run(scout(site, FakeClient(route)))
    assert proposal.source == "site menu"
    assert proposal.main == "/category/news/"
    assert any("Category list unavailable" in n for n in proposal.notes)


# ------------------------------------------------------------ writing


def ready_proposal():
    proposal = Proposal("swarthmore", "The Phoenix", "wordpress", source="category list")
    proposal.sections = [Section("/category/news/", "News", count=3000, id=3)]
    proposal.decisions = rules.sort_sections(proposal.sections, OPINION["swarthmore"].sections)
    proposal.main = "/category/news/"
    proposal.pilots = [
        Pilot("early", 2010, 2016, "/2012/03/01/council-story/", "2012-03-01", 400),
        Pilot("middle", 2017, 2021, "/2019/03/01/council-story/", "2019-03-01", 400),
        Pilot("recent", 2022, 9999, "/2025/03/01/council-story/", "2025-03-01", 400),
    ]
    return proposal


def config_without_swarthmore_news():
    original = CONFIG.read_text(encoding="utf-8")
    result, count = re.subn(
        r"(?ms)(^  swarthmore:\n.*?)(^    news:\n.*?)(?=^  \S.*?:\n|\Z)",
        r"\1",
        original,
    )
    assert count == 1
    return result


def test_write_inserts_the_block_and_keeps_the_rest(tmp_path):
    config = tmp_path / "newspapers.yaml"
    original = config_without_swarthmore_news()
    config.write_text(original, encoding="utf-8")
    write_block(ready_proposal(), config=config)
    updated = config.read_text(encoding="utf-8")
    sites = load_sites("news", config=config)
    assert sites["swarthmore"].sections == {"/category/news/": "News"}
    assert sites["swarthmore"].pilot[0] == "/2012/03/01/council-story/"
    # Every original line survives, in order, and only the block is new.
    ops = difflib.SequenceMatcher(None, original.splitlines(), updated.splitlines(), autojunk=False)
    changes = [op for op in ops.get_opcodes() if op[0] != "equal"]
    assert [op[0] for op in changes] == ["insert"]
    _, _, _, j1, j2 = changes[0]
    assert updated.splitlines()[j1:j2] == render(ready_proposal()).splitlines()
    assert yaml.safe_load(updated)["papers"]["swarthmore"]["api_categories"][28] == "Opinion"
    assert set(sites) == set(NEWS) | {"swarthmore"}


def test_write_refuses_unfinished_or_duplicate_blocks(tmp_path):
    config = tmp_path / "newspapers.yaml"
    config.write_text(CONFIG.read_text(encoding="utf-8"), encoding="utf-8")
    unfinished = ready_proposal()
    unfinished.pilots[0].path = ""
    with pytest.raises(ScoutError, match="three pilots"):
        write_block(unfinished, config=config)
    with pytest.raises(ScoutError, match="already has a news block"):
        insert_block(config.read_text(encoding="utf-8"), "dartmouth", "    news: {}\n")
    assert config.read_text(encoding="utf-8") == CONFIG.read_text(encoding="utf-8")


def test_write_leaves_the_file_alone_when_the_block_does_not_load(tmp_path):
    config = tmp_path / "newspapers.yaml"
    original = config_without_swarthmore_news()
    config.write_text(original, encoding="utf-8")
    proposal = ready_proposal()
    proposal.pilots[0].path = "/not-an-article-path"
    with pytest.raises(ScoutError, match="does not load"):
        write_block(proposal, config=config)
    assert config.read_text(encoding="utf-8") == original


@pytest.mark.parametrize(
    "value", ["News", "R'Perspectives", "Science & Tech", "News: Campus", "#1 Story", "Yes", "2019", "- dash"]
)
def test_scalars_round_trip(value):
    assert yaml.safe_load(f"key: {scalar(value)}")["key"] == value


# ------------------------------------------------------------ command line


def test_cli_runs_the_scout_only_on_the_news_desk(monkeypatch, capsys):
    seen = {}

    async def fake(keys, *, write=False, root=None, out=print):
        seen.update(keys=keys, write=write)
        return 0

    monkeypatch.setattr(scout_module, "run_scout", fake)
    assert main(["--desk", "news", "scout", "--school", "ucsd", "--school", "ucr", "--write"]) == 0
    assert seen == {"keys": ["ucsd", "ucr"], "write": True}
    assert main(["scout", "--school", "ucsd"]) == 2
    assert "Pass --desk news" in capsys.readouterr().err


def test_pilot_search_skips_routine_and_short_stories():
    site = news_site(OPINION["dartmouth"], {"/section/news": "News"})
    client = FakeClient(snworks_route(site))
    fetch = scout_module.Fetcher(client, site)
    proposal = Proposal("dartmouth", "The Dartmouth", "snworks")
    base = site.base
    # Story 763 is a daily debriefing and 759 is a one-word brief.
    early = [base + story_path(i) for i in (763, 759, 761)]
    run(scout_module.choose_pilots(proposal, site, fetch, {"early": early}, "News"))
    pilot = proposal.pilots[0]
    assert pilot.path == story_path(761)
    assert pilot.tried == [(story_path(759), "missing or truncated body")]
    # The debriefing was moved to the back of the queue and never fetched.
    assert base + story_path(763) not in client.urls
    assert [p.period for p in proposal.pilots if not p.path] == ["middle", "recent"]
