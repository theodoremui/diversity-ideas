import asyncio
import hashlib
from types import SimpleNamespace
from unittest.mock import patch

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from test_extract import article

from src.ingest.opinions.collect.crawl_queue import problem, process_page, run, run_site
from src.ingest.opinions.collect.listing_discovery import crimson_issues, listing, sitemap, wordpress
from src.ingest.opinions.parsing.article_extraction import ParseError
from src.ingest.opinions.collect.publisher_client import (
    Client,
    FetchError,
    Page,
    backoff,
    retry_seconds,
    rules,
)
from src.ingest.opinions.baseline.parquet_inventory import inventory, object_path
from src.ingest.opinions.config.newspaper_sites import SITES
from src.ingest.opinions.storage.progress_store import FLOOR, GIB, StoragePause, Store, space


@pytest.fixture
def store(tmp_path):
    with Store(tmp_path / "archive") as db:
        yield db


def test_davis_migrated_path_preserves_original_and_meaningful_escapes():
    site = SITES["ucdavis"]
    before = "/2011/01/07/letter-%E2%80%9Cwhere%e2%80%99s-the-library%E2%80%9D/"
    now = "/2011/1/7/letter-wheres-the-library"
    assert site.alias(site.url(before)) == now
    assert site.alias("/2011/1/7/letter-“where’s-the-library”") == now
    assert site.alias(now + "%e2%80%8e/") == now
    assert site.alias(now + "%20space") == now + "%20space"
    assert site.alias(now + "%2Fmore") == now + "%2Fmore"
    assert site.url(before) == site.base + before
    assert SITES["ucsantacruz"].alias(before) == before.rstrip("/")


class FakeClient(Client):
    def __init__(self, store, responses):
        self.now = 10_000
        self.calls = []
        self.responses = iter(responses)
        self.in_flight = 0
        super().__init__(store, clock=lambda: self.now, sleep=self.advance)

    async def advance(self, delta):
        self.now += delta

    async def request(self, url, headers):
        self.in_flight += 1
        assert self.in_flight == 1
        self.calls.append((url, self.now, headers))
        await asyncio.sleep(0)
        self.in_flight -= 1
        value = next(self.responses)
        if isinstance(value, BaseException):
            raise value
        if isinstance(value, Page):
            return value
        return Page(url, *value)


def test_robots_get_per_domain_budget_and_retry(store):
    site = SITES["swarthmore"]
    url = site.url(site.pilot[0])
    policy = (200, b"User-agent: *\nCrawl-delay: 8\nDisallow: /blocked\n", {})
    ok = (200, b"ok", {})
    client = FakeClient(store, [policy, ok, ok, (302, b"", {"location": "/blocked"})])

    async def go():
        await asyncio.gather(client.get(site, url), client.get(site, url))
        with pytest.raises(FetchError, match="robots disallow"):
            await client.get(site, url)

    asyncio.run(go())
    assert [t for _, t, _ in client.calls] == [10000, 10008, 10016, 10024]
    assert not any("/blocked" in u for u, _, _ in client.calls)
    assert backoff(3) > backoff(2) > backoff(1)
    assert retry_seconds("Wed, 21 Oct 2015 07:28:00 GMT", 1445412400) == 80
    assert rules("User-agent: *\nRequest-rate: 3/60")[1] >= 20


@pytest.mark.parametrize(
    ("title", "filename", "expected"),
    [
        ("A campus story", "panel.png", "failed"),
        ("A campus story", "campus-comic-7.png", "excluded"),
        ("Example Cartoon: Summer", "panel.png", "excluded"),
    ],
)
def test_aggie_image_only_records_robots_gap_without_fetching_media(
    store, title, filename, expected
):
    site = SITES["ucdavis"]
    target = site.url("/2019/4/3/garden")
    image = site.url("/api/media/file/" + filename)
    html = f"""<meta property="og:image" content="{image}">
      <article><h1>{title}</h1><figure><img src="{image}"></figure>
      <div class="flex flex-col gap-4"><p class="overflow-wrap-anywhere">By Alex Lee</p></div></article>"""
    with store.change():
        store.enqueue(site, target, priority=10)
    client = FakeClient(
        store,
        [
            (200, b"User-agent: *\nDisallow: /api/media/", {}),
            (200, html.encode(), {}),
        ],
    )
    asyncio.run(run_site(store, client, site, limit=1))
    row = store.lookup(site.key, target)
    assert row["status"] == expected
    assert ("robots" if expected == "failed" else "cartoon") in row["reason"]
    assert [call[0] for call in client.calls] == [site.base + "/robots.txt", target]


def test_server_retry_instructions_persist(store):
    site = SITES["ucsd"]
    url = article("ucsd").url
    with store.change():
        store.enqueue(site, url)
    c = FakeClient(
        store,
        [(404, b"", {}), (429, b"try later", {"retry-after": "120"}), article("ucsd")],
    )
    asyncio.run(run_site(store, c, site, limit=2))
    assert c.calls[2][1] - c.calls[1][1] >= 120
    assert store.lookup(site.key, url)["status"] == "accepted"
    assert store.lookup(site.key, url)["attempts"] == 2


def test_terms_redirect_and_robots_denial(store):
    client = FakeClient(store, [(403, b"No access", {})])
    for key in ["princeton", "brown", "stanford", "harvard"]:
        with pytest.raises(FetchError):
            asyncio.run(client.get(SITES[key], SITES[key].base))
    site = SITES["yale"]
    with pytest.raises(FetchError, match="robots unavailable"):
        asyncio.run(client.get(site, site.base))
    assert len(client.calls) == 1
    site = SITES["ucsd"]
    client = FakeClient(
        store, [(404, b"", {}), (301, b"", {"location": "https://external.test/abc"})]
    )
    with pytest.raises(FetchError, match="off-site"):
        asyncio.run(client.get(site, site.base))
    assert len(client.calls) == 2


def test_publisher_error_redirect_observes_retry_budget(store):
    site = SITES["cornell"]
    page = article(site.key)
    with store.change():
        store.enqueue(site, page.url)
    transient = (
        302,
        b"Temporary error",
        {"location": "/error/500", "retry-after": "75"},
    )
    client = FakeClient(store, [(404, b"", {}), transient, page])
    asyncio.run(run_site(store, client, site, limit=2))
    assert [call[0] for call in client.calls] == [
        site.base + "/robots.txt",
        page.url,
        page.url,
    ]
    assert client.calls[2][1] - client.calls[1][1] >= 75
    assert store.lookup(site.key, page.url)["status"] == "accepted"
    assert store.db.execute("SELECT code,error FROM events").fetchone()[:] == (
        500,
        "publisher error redirect 500",
    )


def test_interrupted_download_recovers_on_next_writer(tmp_path):
    archive = tmp_path / "out"
    site = SITES["ucsd"]
    page = article("ucsd")
    with Store(archive) as store:
        with store.change():
            store.enqueue(site, page.url)
        with pytest.raises(RuntimeError, match="writer"), Store(archive):
            pass
        client = FakeClient(store, [(404, b"", {}), asyncio.CancelledError()])
        with pytest.raises(asyncio.CancelledError):
            asyncio.run(run_site(store, client, site, limit=1))
        assert store.lookup(site.key, page.url)["status"] == "working"
        last = client.calls[-1][1]
    with Store(archive) as store:
        assert store.lookup(site.key, page.url)["status"] == "queued"
        client = FakeClient(store, [page])
        asyncio.run(run_site(store, client, site, limit=1))
        assert client.calls[0][1] - last >= 6
        assert store.lookup(site.key, page.url)["status"] == "accepted"
        with store.change():
            store.enqueue(site, page.url)
        assert store.lookup(site.key, page.url)["status"] == "accepted"
        with store.change():
            store.enqueue(site, page.url, lastmod="2099-01-01")
        assert store.lookup(site.key, page.url)["status"] == "queued"


def test_listing_pagination_and_exclusion(store):
    site = SITES["cornell"]
    path = "/section/opinion"
    content = b"""<div id="main-content"><article><h3 class="headline"><a href="/article/2021/10/one">First</a></h3></article>
      <div class="fixed-sidebar"><article><h3 class="headline"><a href="/article/2021/10/news">News</a></h3></article></div></div>
      <nav><a href="/section/opinion?page=2&amp;per_page=20">Next</a></nav>"""
    url = site.url(path)
    page = Page(url, 200, content, {})
    result = listing(site, page, path, 1, "Opinion")
    assert len(result.links) == 1
    assert result.next_url.endswith("?page=2&per_page=20")
    with store.change():
        store.enqueue(site, url, kind="listing", series=path)
    process_page(store, site, store.lookup(site.key, url), page, 2010, 2026)
    page = Page(result.next_url, 200, content.replace(b"page=2", b"page=3"), {})
    with pytest.raises(ParseError, match="repeated"):
        process_page(store, site, store.lookup(site.key, page.url), page, 2010, 2026)
    for data in (b"<div>Page disabled</div>", content.replace(b"page=2", b"page=1")):
        with pytest.raises(ParseError):
            listing(site, Page(url, 200, data, {}), path, 1, "Opinion")


def test_sitemap_api_and_crimson():
    site = SITES["ucsd"]
    xml = b"""<urlset xmlns='http://www.sitemaps.org/schemas/sitemap/0.9'>
        <url><loc>https://ucsdguardian.org/2024/08/05/op-ed-garden/</loc><lastmod>2025-04-01</lastmod></url>
        <url><loc>https://ucsdguardian.org/2024/08/05/news/</loc></url></urlset>"""
    result = sitemap(site, Page(site.base, 200, xml, {}))
    assert len(result.links) == 1 and result.links[0].lastmod == "2025-04-01"
    page = Page(
        site.base,
        200,
        b'[{"categories":[8],"link":"/2021/10/31/lunch/"}]',
        {"x-wp-totalpages": "3"},
    )
    result = wordpress(site, page, 1)
    assert "page=2" in result.next_url and result.links[0].section == "Opinion"
    with pytest.raises(ParseError):
        wordpress(site, Page(site.base, 200, b"[]", {}), 1)
    page = Page(
        "https://www.thecrimson.com/sitemap/2026/",
        200,
        b'[{url:"/article/2026/4/1/one/",section:{name:"Opinion"}},{url:"/article/2026/4/2/two/",section:{name:"News"}}]',
        {},
    )
    assert len(crimson_issues(SITES["harvard"], page).links) == 1


def test_pilot_required(store):
    with pytest.raises(RuntimeError, match="pilot"):
        asyncio.run(run(store, ["dartmouth"], action="collect"))


def test_space_safeguards(tmp_path):
    with patch(
        "src.ingest.opinions.storage.progress_store.shutil.disk_usage",
        return_value=SimpleNamespace(free=FLOOR + 200),
    ):
        with pytest.raises(StoragePause, match="10 GiB"):
            space(tmp_path, 201)
        space(tmp_path, 199)
    with (
        patch(
            "src.ingest.opinions.storage.progress_store.shutil.disk_usage",
            return_value=SimpleNamespace(free=100 * GIB),
        ),
        pytest.raises(StoragePause, match="5 GiB"),
    ):
        space(tmp_path, temporary=5 * GIB + 1)


def test_lfs_staging_checksum_and_idempotence(store, tmp_path):
    data = tmp_path / "data/legacy_2023/opinion"
    data.mkdir(parents=True)
    p = data / "swarthmore-opinions.parquet"
    f = tmp_path / "source"
    pq.write_table(
        pa.Table.from_pylist(
            [
                {
                    "year": 2018,
                    "month": 3,
                    "day": 1,
                    "body": "test",
                    "url": "https://swarthmorephoenix.com/2018/03/02/post/",
                }
            ]
        ),
        f,
    )
    source = f.read_bytes()
    sha = hashlib.sha256(source).hexdigest()
    pointer = f"version https://git-lfs.github.com/spec/v1\noid sha256:{sha}\nsize {len(source)}\n"
    p.write_text(pointer)
    staging = object_path(store.root / "staging/lfs", sha)
    staging.parent.mkdir(exist_ok=True, parents=True)
    staging.write_bytes(b"0" * len(source))
    inventory(store, project=tmp_path, fetch=False)
    assert store.db.execute("select error from sources").fetchone()[0]
    staging.write_bytes(source)
    inventory(store, project=tmp_path, fetch=False)
    inventory(store, project=tmp_path, fetch=False)
    assert not staging.exists()
    assert p.read_text() == pointer
    assert store.db.execute("select count(*) from legacy").fetchone()[0] == 1


def test_metadata_only_api_and_redirects(store):
    from src.ingest.opinions.config.newspaper_sites import api_url

    site = SITES["stanford"]
    url = api_url(site, 1)
    client = FakeClient(
        store,
        [
            (404, b"", {}),
            (200, b"[]", {}),
            (302, b"", {"location": "/wp-json/wp/v2/posts"}),
        ],
    )
    assert asyncio.run(client.get(site, url, kind="api")).body == b"[]"
    for target, kind in [
        (url + "&_fields=content", "api"),
        (url.replace("link", "content"), "api"),
        (site.url("/2025/10/20/individual-story/"), "listing"),
        (site.url("/wp-json/wp/v2/posts/123"), "listing"),
        (url, "article"),
        (url, "api"),  # Redirect drops the field restriction.
    ]:
        with pytest.raises(FetchError, match="permission"):
            asyncio.run(client.get(site, target, kind=kind))
    assert len(client.calls) == 3


def test_api_exception_does_not_lose_other_rows_or_next_page(store):
    import json

    from src.ingest.opinions.config.newspaper_sites import api_url

    site = SITES["ucr"]
    url = api_url(site, 21)
    entries = [
        {"link": "/23/op-ed/", "categories": [4, 14895], "date": "2011-11-02T10:00:00"},
        {"link": "/?p=5", "categories": [4]},
        {"link": "https://external.test/2024/01/01/story", "categories": [4]},
    ]
    page = Page(url, 200, json.dumps(entries).encode(), {"x-wp-totalpages": "22"})
    with store.change():
        store.enqueue(site, url, kind="api", series="wordpress", page=21)
    process_page(store, site, store.lookup(site.key, url), page, 2010, 2026)
    assert store.lookup(site.key, site.url("/23/op-ed/"))["section"] == "Op-Ed"
    assert store.lookup(site.key, site.url("/?p=5"))["status"] == "excluded"
    assert store.lookup(site.key, api_url(site, 22))["status"] == "queued"
    assert (
        store.db.execute("select published from listing_dates").fetchone()[0]
        == "2011-11-02"
    )
    assert (
        store.db.execute("select category from notes").fetchone()[0]
        == "external permalink"
    )
    for entries in [[{}], [{"link": "/?p=5", "categories": [4]}]]:
        with pytest.raises(ParseError):
            wordpress(site, Page(url, 200, json.dumps(entries).encode(), {}), 21)


def test_verify_empty_only_inside_a_closed_archive(store):
    from src.ingest.opinions.collect.quiet_month_checks import (
        candidate_months,
        category_audit_url,
        month_url,
        seed_month_checks,
    )
    from src.ingest.opinions.config.newspaper_sites import api_url

    site = SITES["ucsd"]
    primary = next(iter(site.sections))
    with store.change() as db:
        for kind, url, series in [
            ("api", api_url(site, 1), "wordpress"),
            ("listing", site.url(primary), primary),
        ]:
            store.enqueue(site, url, kind=kind, series=series)
        for date in ["2021-01-17", "2021-03-28"]:
            db.execute(
                "INSERT INTO listing_dates VALUES(?,?,?,?)",
                (
                    site.key,
                    site.url("/" + date.replace("-", "/") + "/garden/"),
                    api_url(site, 1),
                    date,
                ),
            )
    assert not candidate_months(store, site, 2010, 2026)
    with store.change() as db:
        db.execute(
            "UPDATE urls SET status='done',reason=CASE WHEN kind='api' THEN 'last API page' ELSE 'last linked page' END"
        )
    assert candidate_months(store, site, 2010, 2026) == ["2021-02"]
    seed_month_checks(store, site, 2010, 2026)
    target = month_url(site, "2021-02")
    row = store.lookup(site.key, target)
    assert "after=2021-01-31T23" in target and "before=2021-03-01T00" in target
    for body, headers in [
        (b"[]", {}),
        (b"[]", {"x-wp-total": "3"}),
        (b"null", {"x-wp-total": "0"}),
        (b'[{"date":"2021-03-28"}]', {}),
    ]:
        with pytest.raises(ParseError):
            process_page(store, site, row, Page(target, 200, body, headers), 2010, 2026)
        assert not store.db.execute("SELECT * FROM months").fetchone()
    assert (
        process_page(
            store, site, row, Page(target, 200, b"[]", {"x-wp-total": "0"}), 2010, 2026
        )
        == "done"
    )
    assert not store.db.execute("SELECT * FROM months").fetchone()
    audit = category_audit_url(site, "2021-02")
    assert (
        process_page(
            store,
            site,
            store.lookup(site.key, audit),
            Page(
                audit,
                200,
                b'[{"date":"2021-02-10","categories":[41]}]',
                {"x-wp-total": "1"},
            ),
            2010,
            2026,
        )
        == "done"
    )
    assert store.db.execute("SELECT month,source FROM months").fetchone()[:] == (
        "2021-02",
        target,
    )
    assert not candidate_months(store, site, 2010, 2026)


def test_changed_categories_require_new_evidence_for_empty_months(store):
    from dataclasses import replace

    from src.ingest.opinions.collect.crawl_queue import seed
    from src.ingest.opinions.collect.quiet_month_checks import category_audit_url, month_url

    site = SITES["ucsd"]
    month = "2016-07"
    old = replace(site, api_categories={9000: "Old"})
    audit = category_audit_url(site, month)
    with store.change() as db:
        for m, source in [
            (month, month_url(old, month)),
            ("2016-08", month_url(site, "2016-08")),
            ("2016-09", "publisher calendar"),
        ]:
            db.execute(
                "INSERT INTO months VALUES(?,?,?,?)", (site.key, m, source, "then")
            )
        store.enqueue(site, audit, kind="category_audit", series=month)
        db.execute("UPDATE urls SET status='done'")
    seed(store, site, 2010, 2026)
    assert {r[0] for r in store.db.execute("SELECT month FROM months")} == {
        "2016-08",
        "2016-09",
    }
    primary = month_url(site, month)
    with store.change():
        store.enqueue(site, primary, kind="month", series=month)
    process_page(
        store,
        site,
        store.lookup(site.key, primary),
        Page(primary, 200, b"[]", {"x-wp-total": "0"}),
        2010,
        2026,
    )
    assert store.lookup(site.key, audit)["status"] == "queued"


@pytest.mark.parametrize(
    "confirmed,categories,verified",
    [(False, [1], False), (True, [1], True), (True, [], False)],
)
def test_riverside_uses_verified_taxonomy_for_month_checks(
    store, confirmed, categories, verified
):
    import json

    from src.ingest.opinions.collect.quiet_month_checks import (
        category_audit_url,
        month_url,
        news_category_url,
    )

    site = SITES["ucr"]
    identity = news_category_url(site)
    month = "2016-06"
    primary, audit = month_url(site, month), category_audit_url(site, month)
    with store.change():
        store.enqueue(site, identity, kind="category_identity")
        store.enqueue(site, primary, kind="month", series=month)
    category = {
        "id": 1,
        "slug": "news",
        "name": "News",
        "link": site.url("/category/news/"),
        "parent": 0,
    }
    term = store.lookup(site.key, identity)
    for wrong in [
        {"slug": "uncategorized"},
        {"name": "Other Stories"},
        {"link": site.base},
        {"id": True},
    ]:
        with pytest.raises(ParseError, match="unverified News"):
            process_page(
                store,
                site,
                term,
                Page(identity, 200, json.dumps(category | wrong).encode(), {}),
                2010,
                2026,
            )
    if confirmed:
        process_page(
            store,
            site,
            term,
            Page(identity, 200, json.dumps(category).encode(), {}),
            2010,
            2026,
        )
    process_page(
        store,
        site,
        store.lookup(site.key, primary),
        Page(primary, 200, b"[]", {"x-wp-total": "0"}),
        2010,
        2026,
    )
    response = json.dumps([{"date": "2016-06-21", "categories": categories}]).encode()
    process_page(
        store,
        site,
        store.lookup(site.key, audit),
        Page(audit, 200, response, {"x-wp-total": "1"}),
        2010,
        2026,
    )
    assert bool(store.db.execute("SELECT * FROM months").fetchone()) == verified


def test_month_found_posts_fill_gap(store):
    from src.ingest.opinions.collect.quiet_month_checks import month_url

    site = SITES["ucsd"]
    url = month_url(site, "2022-03")
    with store.change():
        store.enqueue(site, url, kind="month", series="2022-03")
    page = Page(
        url,
        200,
        b'[{"date":"2022-03-26","link":"/2022/03/26/garden/","categories":[8]}]',
        {"x-wp-total": "1"},
    )
    assert (
        process_page(store, site, store.lookup(site.key, url), page, 2010, 2026)
        == "done"
    )
    assert store.lookup(site.key, site.url("/2022/03/26/garden/"))["status"] == "queued"
    assert not store.db.execute("SELECT * FROM months").fetchone()


def test_penn_mixed_issue_discovers_only_its_opinion_group(store):
    site = SITES["upenn"]
    url = site.url("/article/2025/08/back-to-school-issue")
    final = site.url("/special-edition/back-to-school")
    html = b"""
        <div class="container-max"><h3 class="section-title">News</h3>
          <a href="/article/2025/08/news">A</a></div>
        <div class="container-max"><h3 class="section-title"><a href="">Opinion</a></h3>
          <a href="/article/2025/08/opinion">B</a>
          <a href="/article/2025/08/opinion">B again</a>
          <a href="/article/2025/08/other" rel="nofollow">No</a>
          <a href="https://example.org/article/2025/08/off-site">No</a></div>
        <a href="/article/2025/08/navigation">Nav</a>"""
    with store.change():
        store.enqueue(site, url, section="Opinion")
    page = Page(final, 200, html, {}, (final,))
    row = store.lookup(site.key, url)
    with pytest.raises(ParseError, match="nofollow"):
        process_page(
            store,
            site,
            row,
            Page(final, 200, html, {"x-robots-tag": "nofollow"}),
            2010,
            2026,
        )
    assert process_page(store, site, row, page, 2010, 2026) == "excluded"
    queued = store.db.execute(
        "SELECT url,section FROM urls WHERE status='queued'"
    ).fetchall()
    assert [tuple(r) for r in queued] == [
        (site.url("/article/2025/08/opinion"), "Opinion")
    ]


def test_penn_offsite_newsletter_keeps_its_redirect_and_limitations(store):
    site = SITES["upenn"]
    target = "https://us2.campaign-archive.com/?u=" + "a" * 25 + "&id=" + "b" * 10
    for slug, link, expected in (
        ("daily-penn-voices-of-penn-sept-19", target, "excluded"),
        (
            "daily-penn-voices-of-penn-sept-22",
            target.replace("us2.", "other."),
            "failed",
        ),
        ("a-new-column", target, "failed"),
    ):
        url = site.url("/article/2025/09/" + slug)
        with store.change():
            store.enqueue(site, url, section="Opinion")
        failure = FetchError(
            "off-site or looping redirect", code=302, redirects=(link,)
        )
        assert (
            problem(store, site, store.lookup(site.key, url), failure, 123) == expected
        )
        assert store.lookup(site.key, url)["final_url"] == link
        assert not store.lookup(site.key, link)
    assert (
        store.db.execute(
            "select count(*) from notes where category='archive gap'"
        ).fetchone()[0]
        == 1
    )


def test_penn_special_edition_becomes_discovery_only(store):
    site = SITES["upenn"]
    url = site.url("/article/2024/05/senior-columns")
    final = site.url("/special-edition/2024-senior-columns")
    html = b"""<h3 class="section-title">Senior Columns</h3><div class="text-content">
    <article><a href="/article/2024/05/senior-column-a">A</a></article>
    <article><a href="/article/2024/05/senior-column-b">B</a></article></div>
    <aside><a href="/article/2024/05/unrelated">C</a></aside>"""
    with store.change():
        store.enqueue(site, url)
    result = process_page(
        store,
        site,
        store.lookup(site.key, url),
        Page(final, 200, html, {}, (final,)),
        2010,
        2026,
    )
    assert result == "excluded"
    assert store.lookup(site.key, url)["final_url"] == final
    assert (
        store.db.execute(
            "SELECT count(*) FROM urls WHERE section='Columns' AND status='queued'"
        ).fetchone()[0]
        == 2
    )
    assert not store.db.execute("SELECT 1 FROM articles").fetchone()


def test_wordpress_batches_skip_verified_and_fall_back_to_html(store):
    import json

    from src.ingest.opinions.config.newspaper_sites import api_url
    from src.ingest.opinions.collect.wordpress_api import prepare_batch

    site = SITES["ucsb"]
    urls = [site.url(f"/2022-07-03/seeds-{x}/") for x in range(6)]
    with store.change() as db:
        for url in urls:
            store.enqueue(site, url, priority=11)
            db.execute(
                "INSERT INTO listing_dates VALUES(?,?,?,?)",
                (site.key, url, api_url(site, 1), "2022-07-03"),
            )
        db.execute(
            "UPDATE urls SET status='accepted',article_id='existing' WHERE url=?",
            (urls[5],),
        )
    row = prepare_batch(store, site, store.lookup(site.key, urls[0]))
    assert row["kind"] == "batch" and "seeds-5" not in row["url"]
    article = {
        "title": {"rendered": "Gardens &amp; trees"},
        "content": {
            "protected": False,
            "rendered": "<p>"
            + "The team is busy planting seeds. " * 15
            + "</p><p>The trees will take longer.</p>",
        },
        "date": "2022-07-03T12:15:00",
        "modified_gmt": "2022-07-10T18:25:30",
        "author": 4,
        "_embedded": {"author": [{"id": 4, "name": "Jamie Smith"}]},
        "categories": [1604, 37972],
    }
    rows = [{**article, "link": url} for url in urls[:4]]
    rows[1]["content"] = {"protected": True}
    rows[2]["coauthors"] = [42, 53]
    rows[3]["categories"] = [999999]
    page = Page(row["url"], 200, json.dumps(rows).encode(), {})
    with store.change() as db:
        db.execute("UPDATE urls SET status='working' WHERE id=?", (row["id"],))
    assert process_page(store, site, row, page, 2010, 2026) == "done"
    a = store.article(store.lookup(site.key, urls[0])["article_id"])
    assert a["title"] == "Gardens & trees" and a["byline"] == "Jamie Smith"
    assert a["genre"] == "editorial" and a["source_matches"]
    assert a["published"] == "2022-07-03" and a["modified"] == "2022-07-10"
    for url in urls[1:5]:
        r = store.lookup(site.key, url)
        assert (
            r["status"] == "queued"
            and prepare_batch(store, site, r)["kind"] == "article"
        )
    assert store.lookup(site.key, urls[5])["article_id"] == "existing"


def test_batch_checks_member_robots_before_get(store):
    site = SITES["ucsb"]
    with store.change() as db:
        for part in ("garden", "trees"):
            url = site.url(f"/2021-02-15/{part}/")
            store.enqueue(site, url, priority=11)
            db.execute(
                "INSERT INTO listing_dates VALUES(?,?,?,?)",
                (site.key, url, "index", "2021-02-15"),
            )
    client = FakeClient(
        store, [(200, b"User-agent: *\nDisallow: /2021-02-15/trees/", {})]
    )
    asyncio.run(run_site(store, client, site, limit=1))
    assert len(client.calls) == 1
    assert (
        store.db.execute("select status from urls where kind='batch'").fetchone()[0]
        == "failed"
    )
    assert store.db.execute("select count(*) from articles").fetchone()[0] == 0


def test_timestamp_comparisons_and_conditional_refresh(store):
    from src.ingest.opinions.storage.progress_store import modified_since

    assert not modified_since("2024-03-15T10:15:00+05:00", "2024-03-15T05:20:00Z")
    assert not modified_since("invalid", "2024-03-15")
    assert modified_since("2024-03-15T05:20:00-01:00", "2024-03-15T05:30:00Z")
    site = SITES["ucsd"]
    page = article("ucsd")
    page.headers = {
        "etag": '"garden"',
        "last-modified": "Tue, 17 Apr 2018 15:00:00 GMT",
    }
    with store.change():
        store.enqueue(site, page.url)
    process_page(
        store,
        site,
        store.lookup(site.key, page.url),
        page,
        2010,
        2026,
        retrieved="2025-01-04T12:00:00Z",
    )
    before = store.lookup(site.key, page.url)["article_id"]
    with store.change():
        store.enqueue(site, page.url, lastmod="2025-01-04T11:00:00Z")
    assert store.lookup(site.key, page.url)["status"] == "accepted"
    with store.change():
        store.enqueue(site, page.url, lastmod="2025-01-04T13:00:00Z")
    client = FakeClient(store, [(404, b"", {}), (304, b"", {})])
    asyncio.run(run_site(store, client, site, limit=1))
    assert client.calls[-1][2] == {
        "If-None-Match": '"garden"',
        "If-Modified-Since": page.headers["last-modified"],
    }
    final = store.lookup(site.key, page.url)
    assert final["status"] == "accepted" and final["article_id"] == before


def test_santa_cruz_letter_search_is_evidence_only_for_discovery(store):
    import json

    from src.ingest.opinions.collect.crawl_queue import seed
    from src.ingest.opinions.collect.listing_discovery import letter_index_url

    site = SITES["ucsantacruz"]
    seed(store, site, 2010, 2026)
    index = letter_index_url(site, 1)
    row = store.lookup(site.key, index)
    assert "post_title" in index and "content" not in index
    assert row["kind"] == "letters"
    first = site.url("/2010/03/31/gardens-at-school/")
    other = site.url("/2010/03/31/exhibit/")
    data = [
        {
            "title": {"rendered": title},
            "link": url,
            "modified_gmt": "2013-05-10T00:15:33",
        }
        for title, url in [
            ("Letters to the Editor", first),
            ("Rare letters on display", other),
        ]
    ]
    page = Page(index, 200, json.dumps(data).encode(), {"x-wp-totalpages": "2"})
    process_page(store, site, row, page, 2010, 2026)
    assert store.lookup(site.key, first)["priority"] == 14
    assert not store.lookup(site.key, other)
    assert store.lookup(site.key, letter_index_url(site, 2))["kind"] == "letters"
    assert not store.db.execute("SELECT 1 FROM listing_dates").fetchone()
    with pytest.raises(ValueError):
        letter_index_url(SITES["stanford"], 1)
    with pytest.raises(ParseError, match="incomplete letter index"):
        process_page(store, site, row, Page(index, 200, b"[]", {}), 2010, 2026)


@pytest.mark.parametrize("school", ["swarthmore", "ucsantacruz"])
@pytest.mark.parametrize(
    ("categories", "verified"), [([4], True), ([], False), ([1], False)]
)
def test_incomplete_category_migration_never_proves_absence(
    store, categories, verified, school
):
    import json

    from src.ingest.opinions.collect.quiet_month_checks import category_audit_url, month_url

    site = SITES[school]
    month = "2014-09"
    empty = month_url(site, month)
    prior = month_url(site, "2012-12")
    with store.change():
        store.enqueue(site, empty, kind="month", series=month)
        store.enqueue(site, prior, kind="month", series="2012-12")
    if school == "ucsantacruz":
        with pytest.raises(ParseError, match="archive incomplete"):
            process_page(
                store,
                site,
                store.lookup(site.key, prior),
                Page(prior, 200, b"[]", {"x-wp-total": "0"}),
                2010,
                2026,
            )
    process_page(
        store,
        site,
        store.lookup(site.key, empty),
        Page(empty, 200, b"[]", {"x-wp-total": "0"}),
        2010,
        2026,
    )
    assert not store.db.execute("SELECT * FROM months").fetchone()
    second = category_audit_url(site, month)
    details = store.lookup(site.key, second)
    assert details["kind"] == "category_audit" and "content" not in second
    with pytest.raises(ParseError, match="incomplete monthly"):
        process_page(
            store,
            site,
            details,
            Page(second, 200, b"[]", {"x-wp-total": "6"}),
            2010,
            2026,
        )
    data = json.dumps(
        [{"date": "2014-09-19T08:00:01", "categories": categories}]
    ).encode()
    process_page(
        store, site, details, Page(second, 200, data, {"x-wp-total": "1"}), 2010, 2026
    )
    assert bool(store.db.execute("SELECT * FROM months").fetchone()) == verified


@pytest.mark.parametrize(
    ("key", "kind"),
    [
        ("swarthmore", "editorial_index"),
        ("swarthmore", "editorial_signature"),
        ("ucsantacruz", "editorial_index"),
    ],
)
def test_migrated_board_indexes_only_nominate_candidates(store, key, kind):
    import json

    from src.ingest.opinions.collect.listing_discovery import editorial_index_url

    site = SITES[key]
    url = editorial_index_url(site, 1, kind)
    first = site.url("/2021/02/01/spring-budget/")
    other = site.url("/2021/02/01/football/")
    with store.change():
        store.enqueue(site, url, kind=kind, series=kind)
    row = store.lookup(key, url)
    post = {
        "title": {"rendered": "A responsible budget"},
        "link": first,
        "tags": [175],
        "author": site.editorial_index["author"],
        "categories": [1],
        "modified_gmt": "2021-02-01T21:00:00",
    }
    rows = [post, post | {"link": other, "categories": [1, 33]}]
    content = json.dumps(rows).encode()

    def apply(total):
        page = Page(url, 200, content, {"x-wp-total": str(total)})
        return process_page(store, site, row, page, 2010, 2026)

    with pytest.raises(ParseError, match="incomplete"):
        apply(3)
    assert apply(2) == "done"
    candidate = store.lookup(key, first)
    assert candidate["status"] == "queued" and candidate["priority"] == 14
    assert not store.lookup(key, other)
    assert not store.db.execute("SELECT 1 FROM listing_dates").fetchone()
    with pytest.raises(ValueError):
        editorial_index_url(SITES["stanford"], 1, kind)


def test_sitemap_uses_primary_location_despite_nested_media_urls():
    site = SITES["ucsb"]
    original = site.url("/2013-01-30/letters-from-the-editors/")
    other = site.url("/2013-02-06/garden/")
    doc = f"""<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"
        xmlns:image="http://www.google.com/schemas/sitemap-image/1.1"
        xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">
        <url><loc>{original}</loc><lastmod>2020-05-11</lastmod>
        <image:image><image:loc>https://example.test/photo.jpg</image:loc></image:image></url>
        <url><loc>{other}</loc><news:news><news:keywords>Opinion</news:keywords></news:news>
        <image:loc>https://example.test/second.jpg</image:loc></url>
        </urlset>"""
    result = sitemap(site, Page(site.url("/post-sitemap.xml"), 200, doc.encode(), {}))
    assert result.inspected == 2
    assert [i.href for i in result.links] == [original, other]
    assert result.links[0].lastmod == "2020-05-11"


def test_legacy_phrase_discovery_is_not_a_section_classification(store):
    import json

    from src.ingest.opinions.collect.crawl_queue import seed
    from src.ingest.opinions.collect.listing_discovery import migrated_index_url

    site = SITES["ucsantacruz"]
    seed(store, site, 2010, 2026)
    url = migrated_index_url(site, "this column")
    target = site.url("/2012/11/03/garden/")
    row = store.lookup(site.key, url)
    data = json.dumps(
        [
            {
                "link": target,
                "date": "2012-11-03T12:30:17",
                "modified_gmt": "2012-11-03T18:00:00",
                "categories": [],
            }
        ]
    ).encode()
    with pytest.raises(ParseError):
        process_page(
            store, site, row, Page(url, 200, data, {"x-wp-total": "2"}), 2010, 2026
        )
    process_page(
        store, site, row, Page(url, 200, data, {"x-wp-total": "1"}), 2010, 2026
    )
    assert store.lookup(site.key, target)["priority"] == 14
    with pytest.raises(ValueError):
        migrated_index_url(SITES["princeton"], "this column")


@pytest.mark.parametrize(
    "html",
    [
        b"<title>Verifying connection</title>",
        b'<html><script type="application/json" id="anubis_challenge"></script></html>',
        b"<title>Access Denied</title>",
    ],
)
def test_challenge_stops_before_requesting_more_pages(store, html):
    site = SITES["ucsd"]
    c = FakeClient(store, [(404, html, {})])
    with pytest.raises(FetchError, match="robots access challenge") as exc:
        asyncio.run(c.get(site, site.base))
    assert exc.value.stop and not exc.value.retry
    with pytest.raises(FetchError, match="robots access challenge"):
        asyncio.run(c.get(site, site.base))
    assert len(c.calls) == 1


def test_discovery_respects_all_applicable_robots_tags(store):
    site = SITES["cornell"]
    url = site.url("/section/opinion")
    html = b"""<meta name="robots" content="index,follow">
    <meta name="DIVERSITYIDEASRESEARCH" content="NOFOLLOW">
    <article><h3 class="headline"><a href="/article/2021/10/test">Column</a></h3></article>"""
    with pytest.raises(ParseError, match="nofollow"):
        listing(site, Page(url, 200, html, {}), "/section/opinion", 1, "Opinion")
    with pytest.raises(ParseError, match="nofollow"):
        crimson_issues(SITES["harvard"], Page(url, 200, html, {}))


def test_nofollow_is_recorded_and_requires_an_independent_link(store):
    site = SITES["cornell"]
    url = site.url("/section/opinion")
    page = Page(
        url,
        200,
        b"""<article>
        <h3 class="headline"><a rel="ugc NOFOLLOW" href="/article/2021/10/hold">A</a></h3>
        <h3 class="headline"><a rel="nofollow" href="/article/2021/10/ok">B</a></h3>
        <h3 class="headline"><a href="/article/2021/10/ok">B</a></h3>
        </article><a rel="next nofollow" href="/section/opinion?page=2">Next</a>""",
        {},
    )
    with store.change():
        store.enqueue(site, url, kind="listing", series="/section/opinion")
    process_page(store, site, store.lookup(site.key, url), page, 2010, 2026)
    held = site.url("/article/2021/10/hold")
    for address in (held, url + "?page=2"):
        row = store.lookup(site.key, address)
        assert row["status"] == "excluded" and "nofollow" in row["reason"]
    assert store.lookup(site.key, site.url("/article/2021/10/ok"))["status"] == "queued"
    with store.change():
        store.enqueue(site, held, parent="independent", priority=14)
    row = store.lookup(site.key, held)
    assert row["status"] == "queued" and row["priority"] == 14


def test_utaustin_mixed_directory_follows_only_the_opinion_panel(store):
    site = SITES["utaustin"]
    url = site.url("/2025/08/20/guide/")
    sections = "".join(
        f'<div class="segment-overlay"><div class="segment-heading">{section}</div>'
        '<div class="segment-body"><div class="sno-collection">'
        f'<a href="/2025/08/19/{section.lower()}/">Item</a></div></div></div>'
        for section in ["Sports", "Opinion", "News"]
    )
    page = Page(
        url,
        200,
        f'<main><div class="sno-format-slideshow">{sections}</div></main>'.encode(),
        {},
    )
    with store.change():
        store.enqueue(site, url)
    assert (
        process_page(store, site, store.lookup(site.key, url), page, 2010, 2026)
        == "excluded"
    )
    assert [
        r[0] for r in store.db.execute("select url from urls where status='queued'")
    ] == [site.url("/2025/08/19/opinion/")]


def test_emerald_dated_story_cards_stop_before_the_historical_range():
    from src.ingest.opinions.collect.listing_discovery import discover

    site = SITES["uoregon"]
    path = "/category/opinion/"
    row = {"kind": "listing", "series": path, "section": "Opinion", "page": 2}
    content = b"""<article><h2><a class="homeheadline" href="/1234/opinion/test/">Story</a></h2>
    <span class="catlist-date"><span class="time-wrapper">December 2, 2009</span></span></article>
    <span class="time-wrapper">December 20, 2026</span>
    <a href="/category/opinion/page/3/">Next</a>"""
    page = Page(site.url(path + "page/2/"), 200, content, {})
    result = discover(site, page, row, 2010)
    assert result.links[0].published == "2009-12-02"
    assert not result.next_url and result.terminal == "past requested start"
    page.body = content.replace(b"catlist-date", b"not-a-date")
    result = discover(site, page, row, 2010)
    assert not result.links[0].published and result.next_url.endswith("/page/3/")


@pytest.mark.parametrize("key", ["cornell", "upenn", "dartmouth"])
@pytest.mark.parametrize("first", [True, False])
def test_story_card_supplies_missing_day_regardless_of_crawl_order(store, key, first):
    import json

    from src.ingest.opinions.quality.integrity_checks import integrity

    site = SITES[key]
    page = article(key, date_tag="")
    path = "/section/opinion"
    url = site.url(path)
    card = (
        '<span class="dateline">Tuesday, April 17, 2018</span>'
        if key in {"cornell", "dartmouth"}
        else '<div class="combo-line"><span>April 17, 2018</span></div>'
    )
    html = f'<article><h3 class="headline"><a href="{page.url}">Item</a></h3>{card}</article>'
    with store.change():
        store.enqueue(site, url, kind="listing", series=path)
        store.enqueue(site, page.url)

    def visit(response):
        return process_page(
            store, site, store.lookup(key, response.url), response, 2010, 2026
        )

    def current():
        return store.article(store.lookup(key, page.url)["article_id"])

    if first:
        assert visit(page) == "accepted"
        assert current()["published"] == "2018-04"
    assert visit(Page(url, 200, html.encode(), {})) == "done"
    if not first:
        assert visit(page) == "accepted"
    a = current()
    assert a["published"] == "2018-04-17" and a["date_source"] == "listing"
    assert "uncertain_date" not in a["review_flags"]
    assert json.loads(a["date_evidence"])["listing_source"] == url
    integrity(a)

    other = site.url("/section/columns")
    with store.change():
        store.enqueue(site, other, kind="listing", series="/section/columns")
    visit(Page(other, 200, html.replace("17,", "18,").encode(), {}))
    a = current()
    assert a["published"] == "2018-04" and a["date_source"] == "url"
    assert {"uncertain_date", "conflicting_listing_dates"} <= set(a["review_flags"])
    integrity(a)


def test_listing_card_never_borrows_a_neighbor_or_relative_date():
    site = SITES["cornell"]
    path = "/section/opinion"
    html = b"""<article><h3 class="headline"><a href="/article/2018/04/garden">A</a></h3>
    <span class="dateline">1 day ago</span>
    <article><span class="dateline">April 18, 2018</span></article></article>
    <article><h3 class="headline"><a href="/article/2018/04/park">B</a></h3>
    <span class="dateline">April 17, 2018</span><span class="dateline">April 20, 2018</span></article>"""
    result = listing(site, Page(site.url(path), 200, html, {}), path, 1, "Opinion")
    assert [item.published for item in result.links] == ["", ""]


def test_aggie_senior_issue_routes_introduction_to_individual_essays(store):
    site = SITES["ucdavis"]
    intro = site.url("/2020/6/9/senior-issue-2020")
    edition = site.url("/senior-issue-2020/")
    html = b"""<article><h1>Senior Issue 2020</h1>
    <a href="/senior-issue-2020/">Read Senior Issue 2020</a></article>"""
    with store.change():
        store.enqueue(site, intro)
    row = store.lookup(site.key, intro)
    with pytest.raises(ParseError, match="nofollow"):
        process_page(
            store,
            site,
            row,
            Page(intro, 200, html.replace(b"<a ", b'<a rel="nofollow" '), {}),
            2010,
            2026,
        )
    assert (
        process_page(store, site, row, Page(intro, 200, html, {}), 2010, 2026)
        == "excluded"
    )
    issue = store.lookup(site.key, edition)
    assert issue["kind"] == "senior_issue"
    index = b"""<main><h1>The California Aggie: Senior Issue 2020</h1>
    <h2><a href="/2020/06/09/one/">One</a></h2>
    <h2><a href="/2020/06/09/two/" rel="nofollow">Two</a></h2>
    <h2><a href="/2022/06/09/unrelated/">Other</a></h2>
    </main><footer><h2><a href="/2020/06/09/three/">Footer</a></h2></footer>"""
    with pytest.raises(ParseError, match="unrecognized"):
        process_page(
            store, site, issue, Page(edition, 200, b"<main></main>", {}), 2010, 2026
        )
    result = process_page(store, site, issue, Page(edition, 200, index, {}), 2010, 2026)
    assert result == "done"
    assert store.lookup(site.key, site.url("/2020/06/09/one/"))["status"] == "queued"
    assert store.lookup(site.key, site.url("/2020/06/09/two/"))["status"] == "excluded"
    assert not store.lookup(site.key, site.url("/2022/06/09/unrelated/"))
    assert not store.lookup(site.key, site.url("/2020/06/09/three/"))


def test_public_senior_index_corroborates_old_edition_link(store):
    site = SITES["ucdavis"]
    public = site.url("/2020/6/9/one")
    legacy = site.url("/2020/06/09/one/?preview=true")
    with store.change():
        store.enqueue(site, public, section="Senior Columns 2020", priority=10)
        store.enqueue(site, legacy, section="Senior Issue", priority=10)
    assert not store.lookup(site.key, legacy)
    assert store.lookup(site.key, public)["status"] == "queued"
    assert store.db.execute(
        "SELECT 1 FROM discoveries WHERE url=? AND original=? AND section='Senior Issue'",
        (public, legacy),
    ).fetchone()


def test_caption_review_covers_only_the_reviewed_text_and_credited_writer(store):
    from src.ingest.opinions.storage.progress_store import digest

    site = SITES["uoregon"]
    caption = (
        "Give this garden more room. Our neighbors need the shade. (A. Author/Emerald)"
    )
    page = article(
        site.key,
        head='<meta property="article:section" content="columns">',
        author="A. Author",
        contents=f'<div class="sno-story-wrap"><div class="sno-story-photo-caption">{caption}</div></div>',
    )
    with store.change():
        store.enqueue(site, page.url)
    row = store.lookup(site.key, page.url)
    with pytest.raises(ParseError):
        process_page(store, site, row, page, 2010, 2026)
    with store.change():
        store.note(site.key, "caption review", page.url, digest(caption))
    for changed in (
        page.body.replace(b"shade", b"light"),
        page.body.replace(b'content="A. Author"', b'content="Someone Else"'),
        page.body.replace(b"columns", b"other"),
    ):
        with pytest.raises(ParseError):
            process_page(store, site, row, Page(page.url, 200, changed, {}), 2010, 2026)
    assert process_page(store, site, row, page, 2010, 2026) == "accepted"
    a = store.article(store.lookup(site.key, page.url)["article_id"])
    assert a["source_matches"] and a["body"] == caption
    assert {"reviewed_caption", "signed_commentary_in_caption"} <= set(
        a["review_flags"]
    )


def test_penn_reaction_grid_is_not_a_separate_article(store):
    from src.ingest.opinions.collect.listing_discovery import penn_columns
    from src.ingest.opinions.parsing.article_extraction import Excluded

    site = SITES["upenn"]
    url = site.url("/article/2021/03/new-garden")
    html = b"""<article class="full-article"><h1>Reactions from DP Opinion: The garden</h1>
      <div class="article-content"><p>The Opinion department will be updating this page with commentary.</p>
      <div class="embed"><div class="wrapper"><a href="/article/2021/03/pro">Pro</a></div>
      <div class="wrapper"><a href="/article/2021/03/con">Con</a></div></div></div></article>"""
    with store.change():
        store.enqueue(site, url)
    row = store.lookup(site.key, url)
    page = Page(url, 200, html, {"x-robots-tag": "nofollow"})
    with pytest.raises(Excluded, match="nofollow"):
        process_page(store, site, row, page, 2010, 2026)
    assert not store.lookup(site.key, site.url("/article/2021/03/pro"))
    page.headers.clear()
    assert process_page(store, site, row, page, 2010, 2026) == "excluded"
    assert (
        store.lookup(site.key, site.url("/article/2021/03/pro"))["section"] == "Opinion"
    )
    page.body = html.replace(b"</p>", b"</p><p>An additional essay.</p>")
    assert not penn_columns(site, page)
    page.body = html.replace(b"Reactions from DP Opinion:", b"Perspectives on").replace(
        b"The Opinion department will be updating this page with commentary.",
        b"Students asked The Daily Pennsylvanian to publish several guest columns. "
        b"We will be updating this page with new commentary and perspectives.",
    )
    assert len(penn_columns(site, page)) == 2


def test_penn_dated_landing_page_requires_only_an_intro_and_grid_labels():
    from src.ingest.opinions.collect.listing_discovery import penn_columns
    from src.ingest.opinions.parsing.article_extraction import Excluded

    site = SITES["upenn"]
    url = site.url("/article/2021/05/roundup")
    html = b"""<article class="full-article"><h1>Campus conversations</h1>
      <div class="article-content"><p>Readers contacted The Daily Pennsylvanian to share their thoughts and perspectives.</p>
      <p>This landing page will include new Opinion staff and guest columns.</p>
      <p>From May 1 to May 3:</p><div class="embed"><div class="wrapper">
      <a href="/article/2021/05/essay">Essay</a><a href="/article/2021/05/reply">Reply</a>
      </div></div><p></p><div class="sm-info-box"><p></p></div></div></article>"""
    page = Page(url, 200, html, {"x-robots-tag": "nofollow"})
    with pytest.raises(Excluded, match="nofollow"):
        penn_columns(site, page)
    page.headers.clear()
    assert penn_columns(site, page) == [
        site.url("/article/2021/05/essay"),
        site.url("/article/2021/05/reply"),
    ]
    for revised in (
        html.replace(b"From May 1 to May 3:", b"A separate argument goes here."),
        html.replace(b"<p></p>", b"<p>Further analysis from a reader.</p>"),
        html.replace(b"landing page", b"essay"),
    ):
        assert not penn_columns(site, Page(url, 200, revised, {}))


def test_penn_topic_page_requires_an_explicit_column_index():
    from src.ingest.opinions.collect.listing_discovery import penn_columns

    site = SITES["upenn"]
    url = site.url("/special-edition/garden")
    html = b"""<h3 class="section-title">Reflections</h3>
    <div class="text-content"><article><p>This landing page will include new Opinion staff and guest columns.</p></article>
    <article><a href="/article/2024/05/first">Column</a></article>
    <article><a href="/article/2024/05/hidden" rel="nofollow">Hidden</a></article></div>
    <aside><article><a href="/article/2024/05/other">News</a></article></aside>"""
    assert penn_columns(site, Page(url, 200, html, {})) == [
        site.url("/article/2024/05/first")
    ]
    assert not penn_columns(
        site,
        Page(
            url, 200, html.replace(b"Opinion staff and guest columns", b"coverage"), {}
        ),
    )
    with pytest.raises(ParseError, match="nofollow"):
        penn_columns(site, Page(url, 200, html, {"x-robots-tag": "nofollow"}))


def test_penn_includes_both_leading_columns_and_excludes_the_sidebar():
    site = SITES["upenn"]
    series = "/section/opinion"
    html = b"""<div class="row">
       <div class="order-lg-2">
         <article><h2 class="headline"><a href="/article/2022/03/first">First</a></h2></article></div>
       <div class="fixed-sidebar col-md-6 order-lg-first">
         <article><h2 class="headline"><a href="/article/2022/03/second">Second</a></h2></article>
         <article><h2 class="headline"><a href="/article/2022/03/third">Third</a></h2></article></div>
       <div class="fixed-sidebar">
         <article><h2 class="headline"><a href="/article/2022/03/news">News</a></h2></article></div>
    </div>"""
    page = Page(site.url(series), 200, html, {})
    result = listing(site, page, series, 1, "Opinion")
    assert [entry.href.rsplit("/", 1)[1] for entry in result.links] == [
        "first",
        "second",
        "third",
    ]
    page.body = html.replace(b"order-lg-2", b"other")
    assert len(listing(site, page, series, 1, "Opinion").links) == 1


def test_penn_single_page_requires_all_controls_to_agree():
    site = SITES["upenn"]
    series = "/section/letters-to-the-editor"
    url = site.url(series)
    controls = "".join(
        f'<li><a href="{series}?page=1&amp;per_page=20">{label}</a></li>'
        for label in ["« First", "‹ Previous", "1", "Next ›", "Last »"]
    )
    html = (
        '<article><h3 class="headline"><a href="/article/2011/03/mail">Letter</a></h3></article>'
        f'<ul class="pagination">{controls}</ul>'
    ).encode()
    result = listing(site, Page(url, 200, html, {}), series, 1, "Letters to the Editor")
    assert len(result.links) == 1 and not result.next_url
    assert result.terminal == "last linked page"
    for invalid in (
        html.replace(b"First", b"Start"),
        html.replace(b"Previous", b"Go back"),
        html.replace(b"Last", b"End"),
        html.replace(b">1</a>", b">2</a>"),
        html.replace(b"page=1", b"page=2", 1),
        html.replace(b"page=1", b"page=1&amp;other=v", 1),
    ):
        with pytest.raises(ParseError, match="repeated pagination"):
            listing(
                site, Page(url, 200, invalid, {}), series, 1, "Letters to the Editor"
            )


def test_snworks_terminal_next_requires_explicit_last_and_preceding_page(store):
    site = SITES["cornell"]
    series = "/section/opinion"
    url = site.url(series + "?page=3&per_page=20")
    html = b"""<article><h3 class="headline"><a href="/article/2014/03/late">New</a></h3></article>
    <ul class="pagination">
    <li><a href="/section/opinion?page=2&amp;per_page=20">Previous</a></li>
    <li><a href="/section/opinion?page=3&amp;per_page=20">Next</a></li>
    <li><a href="/section/opinion?page=3&amp;per_page=20">Last</a></li></ul>"""
    with store.change():
        store.enqueue(site, url, kind="listing", series=series, page=3)
    row = store.lookup(site.key, url)
    assert (
        process_page(store, site, row, Page(url, 200, html, {}), 2010, 2026) == "done"
    )
    assert (
        store.lookup(site.key, site.url("/article/2014/03/late"))["status"] == "queued"
    )
    assert store.lookup(site.key, url)["reason"].endswith("last linked page")
    for invalid in (
        html.replace(b"Last", b"3"),
        html.replace(b"page=2", b"page=1"),
        html.replace(
            b"</ul>", b'<li><a href="/section/opinion?page=4">4</a></li></ul>'
        ),
    ):
        with pytest.raises(ParseError, match="repeated pagination"):
            listing(site, Page(url, 200, invalid, {}), series, 3, "Opinion")


def test_oregon_letter_and_op_ed_indexes_are_independent_from_opinion():
    site = SITES["uoregon"]
    assert (
        site.sections["/category/letters-to-the-editor/"]
        == site.api_categories[105]
        == "Letters to the Editor"
    )
    assert site.sections["/category/op-ed/"] == site.api_categories[137] == "Op-Ed"
    path = "/category/editors-note/"
    markup = """<article><h2><a class="homeheadline" href="/123/ethos/spring/">Spring</a></h2></article>
    <article><h2><a class="homeheadline" href="/124/editors-note/update/">Update</a></h2></article>"""
    result = listing(
        site,
        Page(site.url(path), 200, markup.encode(), {}),
        path,
        1,
        site.sections[path],
    )
    assert len(result.links) == 2
    assert result.links[0].exclusion == "Ethos magazine outside newspaper scope"
    assert not result.links[1].exclusion


def test_existing_untitled_subsection_enriched_by_reader_letters_index(store):
    site = SITES["utaustin"]
    path = "/category/opinion/firing-lines/"
    page = article("utaustin", author="Jo Lee")
    page.body = page.body.replace(
        b"Editorial: Support the garden", b"One more question"
    ).replace(
        b"<body>",
        b'<body><div class="sno-story-wrap"><a rel="category tag">Firing Lines</a></div>',
    )
    with store.change():
        store.enqueue(site, page.url, priority=10)
        store.enqueue(
            site, site.url(path), kind="listing", series=path, section="Firing Lines"
        )
    assert (
        process_page(store, site, store.lookup(site.key, page.url), page, 2010, 2026)
        == "accepted"
    )
    row = store.lookup(site.key, page.url)
    before = store.article(row["article_id"])
    assert "Firing Lines" in before["section_labels"]
    markup = f'<article><h2><a class="homeheadline" href="{page.url}">One more question</a></h2></article>'
    index = Page(site.url(path), 200, markup.encode(), {})
    assert (
        process_page(store, site, store.lookup(site.key, index.url), index, 2010, 2026)
        == "done"
    )
    after = store.article(row["article_id"])
    assert after["subsection"] == "Firing Lines" and after["genre"] == "letter"
    assert before["content_hash"] == after["content_hash"]
    assert before["retrieved_at"] == after["retrieved_at"]


def test_riverside_zero_with_unavailable_listing_requires_two_complete_indexes(store):
    from src.ingest.opinions.collect.quiet_month_checks import (
        candidate_months,
        category_audit_url,
        month_url,
        seed_month_checks,
    )
    from src.ingest.opinions.config.newspaper_sites import api_url

    site = SITES["ucr"]
    path = next(iter(site.sections))
    index = api_url(site, 1)
    root = site.url(site.sitemap)
    child = site.url("/post-sitemap.xml")
    with store.change() as db:
        store.enqueue(site, site.url(path), kind="listing", series=path)
        store.enqueue(site, index, kind="api", series="wordpress")
        store.enqueue(site, root, kind="sitemap")
        store.enqueue(site, child, kind="sitemap", parent=root)
        for n, d in enumerate(["2011-12-09", "2012-02-11", "2012-04-17"]):
            url = site.url(f"/900{n}/another-article/")
            store.enqueue(site, url, parent=index, priority=11)
            db.execute(
                "INSERT INTO listing_dates VALUES(?,?,?,?)", (site.key, url, index, d)
            )
        db.execute(
            "UPDATE urls SET status='done',reason='last API page' WHERE kind='api'"
        )
        db.execute(
            "UPDATE urls SET status='failed',reason='HTTP 500' WHERE kind='listing'"
        )
        db.execute(
            "UPDATE urls SET status='done',reason='sitemap processed' WHERE url=?",
            (root,),
        )
    assert not candidate_months(store, site, 2010, 2026)
    with store.change() as db:
        db.execute(
            "UPDATE urls SET status='done',reason='sitemap processed' WHERE url=?",
            (child,),
        )
        db.execute("UPDATE urls SET reason='robots disallow' WHERE kind='listing'")
    assert not candidate_months(store, site, 2010, 2026)
    with store.change() as db:
        db.execute("UPDATE urls SET reason='HTTP 500' WHERE kind='listing'")
        db.execute("UPDATE listing_dates SET published='' WHERE published='2012-02-11'")
    assert not candidate_months(store, site, 2010, 2026)
    with store.change() as db:
        db.execute("UPDATE listing_dates SET published='2012-02-11' WHERE published=''")
    assert candidate_months(store, site, 2010, 2026) == ["2012-01", "2012-03"]
    seed_month_checks(store, site, 2010, 2026)
    month = "2012-03"
    for i, url in enumerate([month_url(site, month), category_audit_url(site, month)]):
        page = Page(url, 200, b"[]", {"x-wp-total": "0"})
        row = store.lookup(site.key, url)
        assert row and process_page(store, site, row, page, 2010, 2026) == "done"
        assert store.db.execute("SELECT count(*) FROM months").fetchone()[0] == i


@pytest.mark.parametrize(
    ("title", "opening", "closing", "tag"),
    [
        (
            "Back to School 2023: DP Opinion perspectives on lighting",
            "Columnists at The Daily Pennsylvanian debate the new library lights.",
            "Read their perspectives below:",
            "h3",
        ),
        (
            "The Graduation Issue 2023: Columns from our senior editors",
            "Our staff have written senior columns on their experience.",
            "Senior columns cover university life. Join us in reading through their columns here:",
            "p",
        ),
    ],
)
def test_penn_two_block_grids_require_matching_title_and_no_extra_prose(
    title, opening, closing, tag
):
    from src.ingest.opinions.collect.listing_discovery import penn_columns
    from src.ingest.opinions.parsing.article_extraction import Excluded

    site = SITES["upenn"]
    markup = f"""<article class="full-article"><h1>{title}</h1>
    <div class="article-content"><p>{opening}</p><{tag}>{closing}</{tag}>
    <div class="embed"><div class="wrapper"><a href="/article/2023/05/left">Left</a></div>
    <div class="wrapper"><a href="/article/2023/05/right">Right</a></div></div></div></article>"""
    page = Page(site.url("/article/2023/05/group"), 200, markup.encode(), {})
    assert len(penn_columns(site, page)) == 2
    page.headers["x-robots-tag"] = "nofollow"
    with pytest.raises(Excluded, match="nofollow"):
        penn_columns(site, page)
    for change in [
        markup.replace(title, "Another article"),
        markup.replace("</p>", "</p><p>Discussion follows.</p>", 1),
    ]:
        page.body = change.encode()
        assert not penn_columns(site, page)


def test_penn_date_search_requires_explicit_agreement(store):
    import json

    from src.ingest.opinions.collect.listing_discovery import penn_date_url

    site = SITES["upenn"]
    meta = (
        '<script type="application/ld+json">'
        + json.dumps(
            {"@type": "NewsArticle", "dateCreated": "2018-04-17T00:37:46-04:00"}
        )
        + "</script>"
    )
    page = article("upenn", head=meta, date_tag="")
    page.body = page.body.replace(
        b'<div class="article-content">',
        b'<span class="can-localize">2 days ago</span><div class="article-content">',
    )
    with store.change():
        store.enqueue(site, page.url, kind="article", priority=10)
    assert (
        process_page(store, site, store.lookup(site.key, page.url), page, 2010, 2026)
        == "accepted"
    )
    uid = store.lookup(site.key, page.url)["article_id"]
    a = store.article(uid)
    assert a["published"] == "2018-04" and a["date_precision"] == "month"
    target = penn_date_url(site, a)
    row = store.lookup(site.key, target)
    assert row and row["kind"] == "dateline"
    card = f'<article><h4><a href="{page.url}">{a["title"]}</a></h4><div class="smaller"><em>(04/17/18 4:37am)</em></div></article>'

    def attempt(inside):
        response = Page(
            target, 200, f'<div class="search-results">{inside}</div>'.encode(), {}
        )
        return process_page(store, site, row, response, 2010, 2026)

    for changed in (
        card + card,
        card.replace(page.url, page.url + "-other"),
        card.replace("4:37am", "4:38am"),
        card.replace("04/17", "04/18"),
        card.replace("<a ", "<a rel='nofollow' "),
        card.replace(a["title"], "Another title"),
    ):
        with pytest.raises(ParseError):
            attempt(changed)
        assert store.article(uid) == a
    assert attempt(card) == "done"
    result = store.article(uid)
    assert result["published"] == "2018-04-17" and result["date_source"] == "listing"
    assert json.loads(result["date_evidence"])["listing_source"] == target
    assert (
        result["content_hash"] == a["content_hash"]
        and result["source_hash"] == a["source_hash"]
    )


def test_oregon_sparse_and_untagged_months_stay_open(store):
    from src.ingest.opinions.collect.quiet_month_checks import category_audit_url, month_url

    site = SITES["uoregon"]
    for month in ["2013-10", "2019-06"]:
        first = month_url(site, month)
        with store.change():
            store.enqueue(site, first, kind="month", series=month)
        row = store.lookup(site.key, first)
        page = Page(first, 200, b"[]", {"x-wp-total": "0"})
        if month == "2013-10":
            with pytest.raises(ParseError, match="incomplete"):
                process_page(store, site, row, page, 2010, 2026)
            continue
        assert process_page(store, site, row, page, 2010, 2026) == "done"
        second = category_audit_url(site, month)
        data = b'[{"date":"2019-06-10","categories":[53]}]'
        assert (
            process_page(
                store,
                site,
                store.lookup(site.key, second),
                Page(second, 200, data, {"x-wp-total": "1"}),
                2010,
                2026,
            )
            == "done"
        )
        assert not store.db.execute("SELECT 1 FROM months").fetchone()


@pytest.mark.parametrize("offline", [True, False])
def test_outage_preserves_only_jobs_that_never_reached_the_publisher(tmp_path, offline):
    root = tmp_path / "archive"
    site = SITES["ucsd"]
    page = article("ucsd")
    second = site.url("/2023/02/12/another-essay/")
    stale = site.url("/2020/02/12/older-essay/")
    dns = FetchError("ClientConnectorDNSError", retry=True)
    with Store(root) as store:
        with store.change() as db:
            store.enqueue(site, stale)
            db.execute(
                "UPDATE urls SET status='failed',reason='ClientConnectorDNSError',attempts=4 WHERE url=?",
                (stale,),
            )
            store.enqueue(site, page.url)
            store.enqueue(site, second)
        requests = [dns] * 8 if offline else [(503, b"outage", {})] * 8
        c = FakeClient(store, [(404, b"", {}), *requests])
        asyncio.run(run_site(store, c, site, limit=8))
        assert store.db.execute("select count(*) from events").fetchone()[0] == 8
        assert store.lookup(site.key, stale)["status"] == "failed"
        for url in [page.url, second]:
            row = store.lookup(site.key, url)
            assert row["status"] == ("queued" if offline else "failed")
            if offline:
                assert row["attempts"] == 0
                assert row["next_at"] >= c.now + backoff(4)
    if offline:
        with Store(root) as store:
            client = FakeClient(store, [page])
            client.now = c.now
            asyncio.run(run_site(store, client, site, limit=1))
            assert client.calls[0][1] >= c.now + backoff(4)
            assert store.lookup(site.key, page.url)["status"] == "accepted"
            assert store.lookup(site.key, second)["status"] == "queued"
            assert store.lookup(site.key, stale)["status"] == "failed"


def test_untried_pages_go_before_retries(store):
    # A page that keeps failing must not use up the pause limit before the
    # rest of the queue gets a turn (the Highlander's news index, Dec 2026).
    site = SITES["ucsd"]
    first = f"{site.base}/category/news/"
    later = [f"{site.base}/category/news/sub-{n}/" for n in range(3)]
    with store.change() as db:
        for url in [first, *later]:
            store.enqueue(site, url, kind="listing", priority=0 if url == first else 2)
        db.execute("UPDATE urls SET attempts=1 WHERE url=?", (first,))
    seen = []

    async def fake_step(store, client, site, row, start, end, since=""):
        seen.append(row["url"])
        with store.change() as db:
            db.execute("UPDATE urls SET status='done' WHERE id=?", (row["id"],))
        return "done", None

    client = SimpleNamespace(clock=lambda: 10_000)
    with (
        patch("src.ingest.opinions.collect.crawl_queue.step", fake_step),
        patch("src.ingest.opinions.collect.crawl_queue.prepare_batch", lambda s, site, row: row),
    ):
        asyncio.run(run_site(store, client, site, limit=4))
    assert seen == [*later, first]


def test_penn_daybreak_newsletters_are_excluded_not_failed(store):
    site = SITES["upenn"]
    cases = (
        ("2025/10/daily-penn-daybreak-oct-7-2025", "https://us2.campaign-archive.com/?u=" + "a" * 25 + "&id=" + "b" * 10, "excluded"),
        ("2024/09/daily-penn-daybreak-sept-5", "https://mailchi.mp/thedp/thursday-morning-new-dean", "excluded"),
        ("2024/01/daily-penn-newsletter-jan-29", "https://mailchi.mp/thedp/monday-morning-dining", "excluded"),
        ("2025/09/daily-penn-daybreak-sept-29-2025", "https://us2.admin.mailchimp.com/campaigns/wizard/neapolitan?id=6062231", "excluded"),
        ("2026/03/voices-of-penn-mar-27", "https://us2.campaign-archive.com/?u=" + "c" * 25 + "&id=" + "d" * 10, "excluded"),
        # A story about the newsletter, or a redirect somewhere else, still fails.
        ("2020/05/graduating-during-a-pandemic-penn-daily", "https://mailchi.mp/thedp/x", "failed"),
        ("2024/09/daily-penn-daybreak-sept-6", "https://example.com/elsewhere", "failed"),
    )
    for path, link, expected in cases:
        url = site.url("/article/" + path)
        with store.change():
            store.enqueue(site, url)
        failure = FetchError("off-site or looping redirect", code=302, redirects=(link,))
        assert problem(store, site, store.lookup(site.key, url), failure, 123) == expected, path
    # A newsletter page that loads on the site with no article text.
    url = site.url("/article/2025/09/daily-penn-daybreak-sept-11-2025")
    with store.change():
        store.enqueue(site, url)
    page = Page(url, 200, b"<html></html>", {})
    outcome = problem(
        store, site, store.lookup(site.key, url), ParseError("missing or truncated body"), 123, page
    )
    assert outcome == "excluded"
    assert store.lookup(site.key, url)["reason"] == "Daily Penn email newsletter, not an article"
