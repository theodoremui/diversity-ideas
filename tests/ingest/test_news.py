"""The news desk reuses the opinion collector with its own sections and root."""

import asyncio
import json
from dataclasses import asdict, replace

import pyarrow.parquet as pq
import pytest
import yaml

from src.ingest.opinions import NEWS_ROOT, PILOT_VERSION
from src.ingest.opinions.__main__ import check_desk, main
from src.ingest.opinions.collect.crawl_queue import (
    LISTING_TITLE,
    gate,
    pilot_version,
    process_page,
    run_site,
    seed,
)
from src.ingest.opinions.collect.listing_discovery import listing
from src.ingest.opinions.collect.publisher_client import Page
from src.ingest.opinions.config.newspaper_sites import (
    CONFIG,
    SITES,
    active_desk,
    desk_settings,
    load_sites,
    select_desk,
)
from src.ingest.opinions.parsing.article_extraction import (
    Excluded,
    extract,
    merge_sections,
)
from src.ingest.opinions.quality.integrity_checks import check_frontier, integrity
from src.ingest.opinions.storage.progress_store import Store, digest
from src.ingest.opinions.storage.snapshot_export import validate, verify_snapshot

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


@pytest.fixture
def news_desk():
    previous = active_desk()
    select_desk("news")
    yield SITES
    select_desk(previous)


@pytest.fixture
def store(tmp_path):
    with Store(tmp_path / "news") as db:
        yield db


def test_news_desk_lists_only_papers_with_news_sections():
    raw = yaml.safe_load(CONFIG.read_bytes())["papers"]
    assert set(NEWS) == {k for k, v in raw.items() if "news" in v}
    assert {"cornell", "dartmouth"} <= set(NEWS) and "brown" not in NEWS
    assert SITE.desk == "news" and OPINION.desk == "opinion"
    assert SITE.section == "News" and "/section/city" in SITE.sections
    assert not set(SITE.sections) & set(OPINION.sections)
    assert "/section/news-analysis" in SITE.excluded and not OPINION.excluded
    # The same publisher identity, access rules and delay as the opinion run.
    for name in ("domain", "layout", "access", "delay", "body", "listing", "path"):
        assert getattr(SITE, name) == getattr(OPINION, name)
    # Opinion discovery settings never carry over to news.
    assert not SITE.api_categories and not SITE.sitemap and not SITE.archive_months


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


def test_opinion_pilot_fingerprint_ignores_desk_fields():
    fields = asdict(OPINION)
    for name in ("editorial_index", "archive_search", "archive_months"):
        if not fields[name]:
            del fields[name]
    del fields["desk"], fields["excluded"]
    expected = PILOT_VERSION + "-" + digest(json.dumps(fields, sort_keys=True))[:16]
    assert pilot_version(OPINION) == expected
    assert pilot_version(SITE) != pilot_version(OPINION)


def test_news_article_keeps_publisher_labels_and_paragraphs():
    a = extract(SITE, news_page(), label="News")
    integrity(a)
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


def test_news_seed_uses_only_section_listings(store):
    seed(store, SITE, 2016, 2026)
    rows = store.db.execute("SELECT kind,series,priority FROM urls").fetchall()
    assert {r["kind"] for r in rows} == {"listing"}
    assert {r["series"] for r in rows} == set(SITE.sections)
    # The opinion desk adds the Sun's all-desk archive search.
    seed(store, OPINION, 2010, 2012)
    assert store.db.execute(
        "SELECT count(*) FROM urls WHERE kind='sun_archive'"
    ).fetchone()[0]


def test_news_worker_skips_legacy_opinion_recovery(store):
    with store.change() as db:
        db.execute(
            "INSERT INTO legacy VALUES('sun.parquet',0,'cornell',?,?,2017,3,1,900)",
            (OPINION.url("/2017/03/01/column"), "/article/2017/03/column"),
        )

    class Idle:
        def clock(self):
            return 0

    asyncio.run(run_site(store, Idle(), SITE, start=2016, end=2026))
    assert not store.db.execute("SELECT count(*) FROM urls").fetchone()[0]


def test_news_pilot_gate_accepts_a_single_genre(store):
    years = {"early": 2016, "middle": 2017, "recent": 2026}
    with store.change() as db:
        for period, path in zip(years, SITE.pilot):
            url = SITE.url(path)
            store.enqueue(SITE, url, parent="pilot", priority=-1)
            page = news_page(path)
            page.body = page.body.replace(b"Apr 17, 2018", f"Apr 17, {years[period]}".encode())
            store.save_article(extract(SITE, page, label="News"), url)
            db.execute(
                "INSERT INTO pilots VALUES(?,?,?,?,?,?,?)",
                ("cornell", period, url, "passed", "", "", pilot_version(SITE)),
            )
    assert gate(store, SITE) == "passed"
    assert gate(store, OPINION) == "pilot required"


def test_listing_titles_reach_the_unfetched_table(store, news_desk, tmp_path):
    path = "/section/news"
    content = b"""<div id="main-content">
      <article><h3 class="headline"><a href="/article/2018/04/council-expands-bus-route">Council expands bus route</a></h3>
        <span class="dateline">Apr 17, 2018</span></article>
      <article><h3 class="headline"><a href="/article/2018/04/missing-story">Board weighs tuition</a></h3>
        <span class="dateline">Apr 16, 2018</span></article></div>"""
    check_desk(store, "news")
    url = SITE.url(path)
    page = Page(url, 200, content, {})
    assert [link.title for link in listing(SITE, page, path, 1, "News").links] == [
        "Council expands bus route",
        "Board weighs tuition",
    ]
    with store.change():
        store.enqueue(SITE, url, kind="listing", series=path, section="News")
    assert process_page(store, SITE, store.lookup("cornell", url), page, 2016, 2026) == "done"
    story = SITE.url("/article/2018/04/council-expands-bus-route")
    row = store.lookup("cornell", story)
    assert process_page(store, SITE, row, news_page(), 2016, 2026) == "accepted"
    missing = SITE.url("/article/2018/04/missing-story")
    with store.change() as db:
        db.execute(
            "UPDATE urls SET status='failed',reason='HTTP 404',code=404 WHERE url=?",
            (missing,),
        )
    titles = dict(
        store.db.execute(
            "SELECT url,detail FROM notes WHERE category=?", (LISTING_TITLE,)
        ).fetchall()
    )
    assert titles[missing] == "Board weighs tuition"
    manifest = validate(store)
    assert manifest["desk"] == "news" and manifest["institutions"] == list(NEWS)
    assert manifest["articles"] == 1
    current = store.root / "current"
    verify_snapshot(current)
    unfetched = pq.read_table(current / "metadata/unfetched.parquet").to_pylist()
    assert [
        (r["url"], r["listing_title"], r["listing_date"], r["reason"]) for r in unfetched
    ] == [(missing, "Board weighs tuition", "2018-04-16", "HTTP 404")]
    rules = (current / "reports/extraction_methods.csv").read_text().splitlines()
    assert rules[1] == "cornell,2018,html:article.full-article .article-content,1,1.0"
    report = (current / "reports/coverage.html").read_text()
    assert "Campus news archive" in report and f"across {len(NEWS)} newspapers" in report
    articles = pq.read_table(current / "articles/cornell/2018.parquet").to_pylist()
    assert articles[0]["genre"] == "news" and articles[0]["section"] == "News"


def test_opinion_listings_do_not_store_titles(store):
    path = "/section/opinion"
    content = b"""<div id="main-content"><article><h3 class="headline">
      <a href="/article/2021/10/one">First</a></h3></article></div>"""
    url = OPINION.url(path)
    with store.change():
        store.enqueue(OPINION, url, kind="listing", series=path)
    process_page(
        store, OPINION, store.lookup("cornell", url), Page(url, 200, content, {}), 2010, 2026
    )
    assert not store.db.execute(
        "SELECT count(*) FROM notes WHERE category=?", (LISTING_TITLE,)
    ).fetchone()[0]


def test_desk_marker_keeps_archives_apart(tmp_path):
    with Store(tmp_path / "opinion") as store:
        with store.change():
            store.enqueue(OPINION, OPINION.url("/article/2021/10/one"))
        check_desk(store, "opinion")
        with pytest.raises(ValueError, match="already holds opinion"):
            check_desk(store, "news")
        assert store.get("desk") is None
    with Store(tmp_path / "news") as store:
        check_desk(store, "news")
        assert store.get("desk") == "news"
        check_desk(store, "news")
        with pytest.raises(ValueError, match="holds the news desk"):
            check_desk(store, "opinion")


def test_cli_selects_the_news_desk_and_its_root(tmp_path, capsys):
    root = tmp_path / "news"
    try:
        assert main(["--desk", "news", "--root", str(root), "inventory"]) == 2
        assert "opinion desk only" in capsys.readouterr().err
        with pytest.raises(SystemExit):
            main(["--desk", "news", "--root", str(root), "pilot", "--school", "brown"])
        assert active_desk() == "news" and set(SITES) == set(NEWS)
        with Store(root) as store:
            check_desk(store, "news")
        assert main(["--root", str(root), "status"]) == 1
        assert "Pass --desk news" in capsys.readouterr().err
        assert main(["--desk", "news", "--root", str(root), "status"]) == 0
        assert "cornell" in capsys.readouterr().out
    finally:
        select_desk("opinion")
    assert NEWS_ROOT.name == "news_2010_2026" and SITES == load_sites("opinion")


def test_fast_mode_ignores_crawl_delay_but_not_archive_pace(monkeypatch):
    from types import SimpleNamespace

    from src.ingest.opinions.collect import publisher_client as pc

    paper = SimpleNamespace(domain="cornellsun.com", delay=10)
    archive = SimpleNamespace(domain="web.archive.org", delay=6)
    assert pc.pace(paper, 10) == 10
    monkeypatch.setattr(pc, "FAST", pc.FAST_GAP)
    assert pc.pace(paper, 10) == 1.0
    assert pc.pace(archive, 6) == 6


def test_fast_mode_counts_the_gap_from_the_request_start(tmp_path, monkeypatch):
    import asyncio
    from types import SimpleNamespace

    from src.ingest.opinions.collect import publisher_client as pc

    monkeypatch.setattr(pc, "FAST", 0.5)
    monkeypatch.setattr(pc, "space", lambda *a: None)
    now = [100.0]
    store = Store(tmp_path / "fast")
    db = store.__enter__()
    client = pc.Client(db, clock=lambda: now[0])

    async def slow(url, headers):
        now[0] += 0.4  # the page takes 0.4 seconds to arrive
        return pc.Page(url, 200, b"ok", {})

    client.request = slow
    paper = SimpleNamespace(domain="cornellsun.com", delay=10)
    asyncio.run(client.paced(paper, "https://cornellsun.com/x", {}))
    row = db.db.execute("SELECT next_at FROM budgets WHERE domain=?", (paper.domain,)).fetchone()
    store.__exit__(None, None, None)
    assert row["next_at"] == 100.5


def test_rate_option_is_capped_at_two():
    import pytest

    from src.ingest.opinions.__main__ import parser

    args = parser().parse_args("--fast --rate 2 --desk news status".split())
    assert args.fast and args.rate == 2
    with pytest.raises(SystemExit):
        parser().parse_args("--fast --rate 5 status".split())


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


def test_rescope_excludes_saved_opinion_records(store, news_desk, tmp_path, capsys):
    from src.ingest.opinions.collect.news_rescope import rescope
    from src.ingest.opinions.storage.progress_store import unpack

    kept = extract(SITE, news_page(), label="News")
    column = dict(
        kept,
        article_id=digest("cornell\0column"),
        canonical_url=SITE.url("/article/2018/04/column"),
        section_labels=["Opinion", "Elections", "News"],
    )
    alias = SITE.url("/article/2018/04/column-2")
    with store.change():
        for record in (kept, column):
            store.enqueue(SITE, record["canonical_url"])
            store.save_article(record, record["canonical_url"])
        store.enqueue(SITE, alias)
        store.save_article(column, alias)
    assert store.lookup("cornell", alias)["status"] == "duplicate"

    assert rescope(store, ["cornell"], dry_run=True) == {
        "cornell": {"publisher opinion label on news desk": 1}
    }
    assert store.db.execute("SELECT count(*) FROM articles").fetchone()[0] == 2
    rescope(store, ["cornell"])
    rows = store.db.execute("SELECT data FROM articles").fetchall()
    assert [unpack(r[0])["article_id"] for r in rows] == [kept["article_id"]]
    for url in (column["canonical_url"], alias):
        row = store.lookup("cornell", url)
        assert row["status"] == "excluded" and row["article_id"] is None
        assert row["reason"] == "publisher opinion label on news desk"
    assert store.lookup("cornell", kept["canonical_url"])["status"] == "accepted"
    note = store.db.execute(
        "SELECT detail FROM notes WHERE school='cornell' AND category='rescoped'"
    ).fetchone()
    assert note[0] == "publisher opinion label on news desk"
    # The archive still reconciles, and a second pass changes nothing.
    check_frontier(store)
    assert rescope(store, ["cornell"]) == {"cornell": {}}


def test_rescope_reclassifies_failed_penn_newsletters(store, news_desk):
    from src.ingest.opinions.collect.news_rescope import rescope

    site = NEWS["upenn"]
    newsletter = site.url("/article/2024/09/daily-penn-daybreak-sept-5")
    story = site.url("/article/2017/10/housing-guide-2017")
    with store.change() as db:
        for url, code, redirects in (
            (newsletter, 302, ["https://mailchi.mp/thedp/thursday-morning-new-dean"]),
            (story, 200, []),
        ):
            store.enqueue(site, url)
            db.execute(
                "UPDATE urls SET status='failed', reason='missing or truncated body', code=?, redirects=? WHERE url=?",
                (code, json.dumps(redirects), url),
            )
    reason = "Daily Penn email newsletter, not an article"
    assert rescope(store, ["upenn"], dry_run=True) == {"upenn": {reason: 1}}
    assert store.lookup("upenn", newsletter)["status"] == "failed"
    rescope(store, ["upenn"])
    assert store.lookup("upenn", newsletter)["status"] == "excluded"
    assert store.lookup("upenn", newsletter)["reason"] == reason
    # An ordinary page without text stays a documented failure.
    assert store.lookup("upenn", story)["status"] == "failed"
    check_frontier(store)
    assert rescope(store, ["upenn"]) == {"upenn": {}}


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
