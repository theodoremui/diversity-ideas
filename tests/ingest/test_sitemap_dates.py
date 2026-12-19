"""A post map provides discovery leads, never section or publication proof."""

import asyncio
import json
from urllib.parse import parse_qs, urlsplit

import pytest
from test_frontier import FakeClient

from src.ingest.opinions.collect.crawl_queue import process_page, run_site, seed
from src.ingest.opinions.collect.listing_discovery import sitemap
from src.ingest.opinions.parsing.article_extraction import ParseError
from src.ingest.opinions.collect.publisher_client import Page
from src.ingest.opinions.config.newspaper_sites import SITES
from src.ingest.opinions.storage.progress_store import Store
from src.ingest.opinions.collect.wordpress_api import DATE_BATCH

EMERALD = SITES["uoregon"]


@pytest.fixture
def store(tmp_path):
    with Store(tmp_path / "archive") as db:
        yield db


@pytest.mark.parametrize("school", ["ucsd", "utaustin", "uoregon"])
def test_post_map_index(store, school):
    site = SITES[school]
    seed(store, site, 2010, 2026)
    source = site.url(site.sitemap)
    root = store.lookup(school, source)
    assert root["kind"] == "sitemap"
    child = site.url(
        "/post-sitemap2.xml" if school == "uoregon" else "/wp-sitemap-posts-post-2.xml"
    )
    target = site.url("/sitemap_index.xml") if school == "uoregon" else source
    xml = f"""<sitemapindex>
        <sitemap><loc>{child}</loc></sitemap>
        <sitemap><loc>{site.base}/wp-sitemap-posts-staff-1.xml</loc></sitemap>
        <sitemap><loc>https://other.example/post-sitemap.xml</loc></sitemap>
    </sitemapindex>""".encode()
    page = Page(target, 200, xml, {}, (target,) if source != target else ())
    assert process_page(store, site, root, page, 2010, 2026) == "done"
    assert store.lookup(school, source)["final_url"] == target
    assert [
        r[0]
        for r in store.db.execute(
            "select url from urls where kind='sitemap' and status='queued'"
        )
    ] == [child]
    page.headers["x-robots-tag"] = "nofollow"
    with pytest.raises(ParseError, match="nofollow"):
        sitemap(site, page)


@pytest.mark.parametrize(
    "school,slug",
    [
        ("ucsd", "quick-takes-issue"),
        ("utaustin", "firing-line-students"),
        ("utaustin", "30-column-saying-goodbye"),
    ],
)
def test_format_leads_require_article_classification(school, slug):
    site = SITES[school]
    story = site.url("/2016/10/15/" + slug + "/")
    xml = f"""<urlset>
        <url><loc>{story}</loc><lastmod>2025-08-02</lastmod></url>
        <url><loc>{site.base}/2016/10/15/local-news/</loc></url>
    </urlset>""".encode()
    [link] = sitemap(site, Page(site.base, 200, xml, {})).links
    assert link.href == story and not link.published and link.lastmod == "2025-08-02"


def map_candidates(store, n=3):
    site = EMERALD
    parent = site.url("/post-sitemap.xml")
    links = [site.url(f"/{10001 + i}/archives/dear-editor-{i}/") for i in range(n)]
    xml = (
        "<urlset>"
        + "".join(
            f"<url><loc>{url}</loc><lastmod>2000-01-01</lastmod></url>" for url in links
        )
        + "</urlset>"
    )
    page = Page(parent, 200, xml.encode(), {})
    with store.change():
        store.enqueue(site, parent, kind="sitemap")
    row = store.lookup(site.key, parent)
    assert process_page(store, site, row, page, 2010, 2026) == "done"
    return links, row, page


def batches(store):
    return store.db.execute(
        "select * from urls where kind=? order by id", (DATE_BATCH,)
    ).fetchall()


def test_check_dates_by_identity_without_skipping_missing_items(store):
    site = EMERALD
    links, row, page = map_candidates(store)
    [batch] = batches(store)
    assert parse_qs(urlsplit(batch["url"]).query) == {
        "_fields": ["id,link,date"],
        "per_page": ["100"],
        "include": ["10001,10002,10003"],
    }
    posts = [
        {"id": 10002, "link": links[1], "date": "2013-05-05T08:30:00"},
        {"id": 10001, "link": links[0], "date": "1969-11-22T13:01:00"},
    ]
    result = Page(batch["url"], 200, json.dumps(posts).encode(), {})
    assert process_page(store, site, batch, result, 2010, 2026) == "done"

    def statuses():
        return [store.lookup(site.key, url)["status"] for url in links]

    assert statuses() == ["excluded", "queued", "queued"]
    assert store.lookup(site.key, links[0])["reason"] == "outside requested range"
    assert dict(store.db.execute("select url,published from listing_dates")) == {
        links[0]: "1969-11-22",
        links[1]: "2013-05-05",
    }
    process_page(store, site, row, page, 2010, 2026, since="2026-10-01")
    assert statuses() == ["excluded", "queued", "queued"]
    assert len(batches(store)) == 1


@pytest.mark.parametrize(
    "bad",
    [
        {"id": 10002},
        {"date": "1901-02-29T10:45:00"},
        {"link": "https://other.example/"},
        {"date": 1902},
    ],
)
def test_mismatched_map_metadata_keeps_html_queue(store, bad):
    links, _, _ = map_candidates(store, 1)
    [batch] = batches(store)
    posts = [{"id": 10001, "link": links[0], "date": "1911-05-11T01:02:03", **bad}]
    with pytest.raises(ParseError, match="do not match"):
        process_page(
            store,
            EMERALD,
            batch,
            Page(batch["url"], 200, json.dumps(posts).encode(), {}),
            2010,
            2026,
        )
    assert store.lookup(EMERALD.key, links[0])["status"] == "queued"
    assert store.db.execute("select count(*) from listing_dates").fetchone()[0] == 0


def test_date_batches_obey_members_robots_and_size(store):
    links, _, _ = map_candidates(store, 102)
    assert [
        len(parse_qs(urlsplit(row["url"]).query)["include"][0].split(","))
        for row in batches(store)
    ] == [100, 2]
    client = FakeClient(
        store, [(200, b"User-agent: *\nDisallow: /10002/archives/", {})]
    )
    asyncio.run(run_site(store, client, EMERALD, limit=1))
    assert len(client.calls) == 1
    assert batches(store)[0]["status"] == "failed"
    assert all(store.lookup(EMERALD.key, url)["status"] == "queued" for url in links)
