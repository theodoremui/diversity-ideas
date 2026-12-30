import asyncio
import csv
import gzip
import json

import pyarrow.parquet as pq
import pytest
from bs4 import BeautifulSoup

from test_extract import article
from src.ingest.opinions.collect.crawler import card_dates, listing, run, run_site, save_page, sitemap, wordpress
from src.ingest.opinions.collect.publisher_client import Page, FetchError
from src.ingest.opinions.config.newspaper_sites import SITES, load_sites, year_month_day
from src.ingest.opinions.storage.export import export
from src.ingest.opinions.storage.progress_store import Store


def test_listing_keeps_pagination_and_ignores_sidebar():
    site = SITES['cornell']
    url = site.base + '/section/opinion?page=1'
    body = b'''<html><nav class="pagination"><a rel="next" href="/section/opinion?page=2">Next</a></nav>
      <div id="main-content"><article><h3 class="headline"><a href="/article/2018/04/garden">Garden</a></h3></article></div>
      <aside><article><h3 class="headline"><a href="/article/2018/04/sidebar">Sidebar</a></h3></article></aside></html>'''
    links, pages = listing(site, Page(url, 200, body, {}),
                              {'series': '/section/opinion', 'section': 'Opinion', 'page': 1})
    assert [item[0] for item in links] == [site.base + '/article/2018/04/garden']
    assert pages == [(2, site.base + '/section/opinion?page=2')]


def test_numbered_pagination_without_pagination_class():
    site = SITES['cornell']
    url = site.base + '/section/opinion?page=1'
    body = b'''<div id="main-content"><article><h3 class="headline"><a href="/article/2018/04/garden">Garden</a></h3></article></div>
      <div class="nav-links"><a class="page-numbers" href="/section/opinion?page=2">2</a></div>'''
    _, pages = listing(site, Page(url, 200, body, {}),
                          {'series': '/section/opinion', 'section': 'Opinion', 'page': 1})
    assert pages == [(2, site.base + '/section/opinion?page=2')]


def test_listing_dates_only_use_the_article_card():
    site = SITES['cornell']
    body = b'''<div id="main-content"><article><h3 class="headline"><a href="/article/2018/04/garden">Garden</a></h3>
       <span class="dateline">Apr 17, 2018</span></article></div>'''
    page = Page(site.base + '/section/opinion', 200, body, {})
    assert card_dates(site, page) == {site.base + '/article/2018/04/garden': '2018-04-17'}
    shared = BeautifulSoup(page.body, 'lxml')
    assert card_dates(site, page, soup=shared) == card_dates(site, page)


def test_wordpress_discovery_and_sitemap():
    site = SITES['ucsd']
    category = next(iter(site.api_categories))
    url = site.base + '/2018/04/17/opinion-garden/'
    response = Page(site.base, 200, json.dumps([{'link': url, 'categories': [category]}]).encode(),
                    {'x-wp-totalpages': '2'})
    links, next_url, dates = wordpress(site, response, {'page': 1})
    assert links[0][0] == url and 'page=2' in next_url
    xml = f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{url}</loc></url></urlset>'
    links, _ = sitemap(site, Page(site.base, 200, xml.encode(), {}))
    assert links == [(url, 'Archive search', 'article')]


def test_sitemap_includes_unmarked_urls_and_generic_nested_indexes():
    site = SITES['utaustin']
    url = site.base + '/2018/04/17/student-garden/'
    nested = site.base + '/sitemap-2018.xml.gz'
    index = f'<sitemapindex><sitemap><loc>{nested}</loc></sitemap></sitemapindex>'
    links, _ = sitemap(site, Page(site.base + '/sitemap.xml', 200, index.encode(), {}))
    assert links == [(nested, site.section, 'sitemap')]
    xml = f'<urlset><url><loc>{url}</loc></url></urlset>'
    links, _ = sitemap(site, Page(nested, 200, gzip.compress(xml.encode()), {}))
    assert links == [(url, 'Archive search', 'article')]


def test_api_date_recovers_undated_article_and_older_years(tmp_path):
    site = SITES['ucr']
    page = article('ucr', date_tag='')
    category = next(iter(site.api_categories))
    response = Page(site.base + '/wp-json/wp/v2/posts', 200,
                    json.dumps([{'link': page.url, 'categories': [category], 'date': '2018-04-17T12:00:00'}]).encode(), {})
    with Store(tmp_path / 'corpus', schools=['ucr']) as store:
        with store.change():
            store.enqueue(site, response.url, kind='api', series='api')
        save_page(store, site, store.lookup(site.key, response.url), response, 1700, 2026)
        save_page(store, site, store.lookup(site.key, page.url), page, 1700, 2026)
        saved = store.article(store.lookup(site.key, page.url)['article_id'])
        assert saved['published'] == '2018-04-17' and saved['date_source'] == 'listing'
    assert year_month_day(site.base + '/1899/04/17/garden/') == '1899-04-17'
    old = article('cornell', date_tag='<meta property="article:published_time" content="1899-04-17">')
    from src.ingest.opinions.parsing.article_extraction import extract
    assert extract(SITES['cornell'], old)['published'] == '1899-04-17'


def test_news_archive_requires_a_news_label():
    from test_news import news_page
    from src.ingest.opinions.parsing.article_extraction import Excluded, extract
    import pytest
    site = load_sites('news')['cornell']
    assert extract(site, news_page(section='City'), label='Archive search', origin='sitemap')['genre'] == 'news'
    with pytest.raises(Excluded, match='no news evidence'):
        extract(site, news_page(section='Arts', keywords=('arts',)), label='Archive search', origin='sitemap')


def test_late_listing_updates_existing_section_without_refetch(tmp_path):
    site = SITES['cornell']
    page = article('cornell')
    section_url = site.base + '/section/guest-room'
    html = b'<div id="main-content"><article><h3 class="headline"><a href="/article/2018/04/garden">Garden</a></h3></article></div>'
    with Store(tmp_path / 'corpus', schools=['cornell']) as store:
        with store.change():
            store.enqueue(site, page.url, section='Opinion')
            store.enqueue(site, section_url, kind='listing', section='Guest Room', series=section_url)
        save_page(store, site, store.lookup(site.key, page.url), page, 1700, 2026)
        save_page(store, site, store.lookup(site.key, section_url), Page(section_url, 200, html, {}), 1700, 2026)
        saved = store.article(store.lookup(site.key, page.url)['article_id'])
        assert 'Guest Room' in saved['section_labels'] and saved['subsection'] == 'Guest Room'


def test_conflicting_listing_dates_are_flagged(tmp_path):
    site = SITES['cornell']
    page = article('cornell', date_tag='')
    with Store(tmp_path / 'corpus', schools=['cornell']) as store:
        with store.change() as db:
            store.enqueue(site, page.url, section='Opinion')
            db.executemany('INSERT INTO listing_dates VALUES(?,?,?,?)', [
                (site.key, page.url, site.base + '/section/opinion', '2018-04-17'),
                (site.key, page.url, site.base + '/section/guest-room', '2018-05-03'),
            ])
        save_page(store, site, store.lookup(site.key, page.url), page, 1700, 2026)
        saved = store.article(store.lookup(site.key, page.url)['article_id'])
        assert saved['published'] == '2018-04' and 'conflicting_dates' in saved['review_flags']


def test_permanent_article_failures_do_not_pause_queue(tmp_path):
    site = SITES['cornell']
    class OfflineClient:
        clock = staticmethod(lambda: 1)
        async def get(self, site, url, **kwargs):
            raise FetchError('not found', code=404)
    with Store(tmp_path / 'corpus', schools=['cornell']) as store:
        with store.change():
            for number in range(9):
                store.enqueue(site, f'/article/2018/04/example-{number}')
        asyncio.run(run_site(store, OfflineClient(), site, 1700, 2026))
        assert dict(store.db.execute('SELECT status,count(*) FROM urls GROUP BY status')) == {'failed': 9}


def test_listing_reconsiders_an_archive_result_previously_excluded(tmp_path):
    site = SITES['cornell']
    url = site.base + '/article/2018/04/garden'
    with Store(tmp_path / 'corpus', schools=['cornell']) as store:
        with store.change() as db:
            store.enqueue(site, url, section='Archive search')
            db.execute("UPDATE urls SET status='excluded',reason='no opinion evidence' WHERE url=?", (url,))
            store.enqueue(site, url, section='Guest Room')
        row = store.lookup(site.key, url)
        assert row['status'] == 'queued' and row['section'] == 'Guest Room'


def test_robots_advertised_sitemaps_enter_the_queue(tmp_path):
    site = SITES['cornell']
    sitemap_url = site.base + '/all-pages.xml'
    listing_url = site.base + '/section/opinion'
    html = b'<div id="main-content"><article><h3 class="headline"><a href="/article/2018/04/garden">Garden</a></h3></article></div>'
    class OfflineClient:
        clock = staticmethod(lambda: 1)
        async def get(self, site, url, **kwargs):
            return Page(url, 200, html, {})
    with Store(tmp_path / 'corpus', schools=['cornell']) as store:
        with store.change() as db:
            store.enqueue(site, listing_url, kind='listing', section='Opinion', series=listing_url)
            db.execute('INSERT INTO robots VALUES(?,?,?,?,?)', (site.domain, 1, 200, f'Sitemap: {sitemap_url}', ''))
        asyncio.run(run_site(store, OfflineClient(), site, 1700, 2026, limit=1))
        assert store.lookup(site.key, sitemap_url)['kind'] == 'sitemap'


def test_collect_reopens_completed_pages_even_when_first_page_is_unchanged(tmp_path, monkeypatch):
    class NoRequests:
        def __init__(self, store): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *args): return False
    monkeypatch.setattr('src.ingest.opinions.collect.crawler.Client', NoRequests)
    site = SITES['cornell']
    first = site.base + '/section/opinion?page=1'
    second = site.base + '/section/opinion?page=2'
    html = b'''<nav class="pagination"><a rel="next" href="/section/opinion?page=2">Next</a></nav>
      <div id="main-content"><article><h3 class="headline"><a href="/article/2018/04/new-story">New</a></h3></article></div>'''
    with Store(tmp_path / 'corpus', schools=['cornell']) as store:
        with store.change() as db:
            store.enqueue(site, first, kind='listing', section='Opinion', series='/section/opinion')
            store.enqueue(site, second, kind='listing', section='Opinion', series='/section/opinion', page=2)
            db.execute("UPDATE urls SET status='done' WHERE url=?", (second,))
        asyncio.run(run(store, ['cornell'], start=2010, end=2026, limit=0))
        save_page(store, site, store.lookup(site.key, first), Page(first, 200, html, {}), 2010, 2026)
        assert store.lookup(site.key, second)['status'] == 'queued'


def test_wider_range_reopens_previous_listings(tmp_path, monkeypatch):
    class NoRequests:
        def __init__(self, store):
            pass
        async def __aenter__(self):
            return self
        async def __aexit__(self, *args):
            return False
    monkeypatch.setattr('src.ingest.opinions.collect.crawler.Client', NoRequests)
    site = SITES['cornell']
    with Store(tmp_path / 'corpus', schools=['cornell']) as store:
        with store.change() as db:
            store.set('range:cornell', json.dumps([2016, 2026]))
            store.enqueue(site, '/section/opinion?page=4', kind='listing', section='Opinion', series='/section/opinion', page=4)
            db.execute("UPDATE urls SET status='done' WHERE page=4")
        asyncio.run(run(store, ['cornell'], start=2010, end=2026, limit=0))
        assert store.lookup('cornell', site.base + '/section/opinion?page=4')['status'] == 'queued'
        assert json.loads(store.get('range:cornell')) == [2010, 2026]


def test_saves_existing_article_and_writes_campus_parquet(tmp_path):
    site = SITES['cornell']
    page = article('cornell')
    with Store(tmp_path / 'corpus', schools=['cornell']) as store:
        with store.change():
            store.enqueue(site, page.url, section='Opinion')
        assert save_page(store, site, store.lookup(site.key, page.url), page, 2010, 2026) == 'accepted'
        existing = store.article(store.lookup(site.key, page.url)['article_id'])
        assert len(existing['paragraphs']) == 2
        # A failed or interrupted later request must not erase collected text.
        with store.change() as db:
            db.execute("UPDATE urls SET status='queued' WHERE school=? AND url=?", (site.key, page.url))
        class BrokenClient:
            clock = staticmethod(lambda: 1)
            async def get(self, *args, **kwargs):
                raise FetchError('not found', code=404)
        asyncio.run(run_site(store, BrokenClient(), site, 2010, 2026, limit=1))
        assert store.article(existing['article_id'])['body'] == existing['body']
        assert store.lookup(site.key, page.url)['status'] == 'accepted'
    with Store(tmp_path / 'corpus', read_only=True) as store:
        export(store)
    root = tmp_path / 'corpus'
    saved = pq.read_table(root / 'parquet/cornell.parquet').to_pylist()
    assert saved[0]['body'] == existing['body']
    assert saved[0]['paragraphs'] == existing['paragraphs']
    with (root / 'parquet/cornell.monthly.csv').open() as f:
        row = next(r for r in csv.DictReader(f) if r['institution'] == 'cornell' and r['month'] == '2018-04')
    assert row['articles'] == '1'


def test_unrecognized_queued_work_is_not_fetched(tmp_path):
    site = SITES['cornell']
    with Store(tmp_path / 'corpus', schools=['cornell']) as store:
        with store.change():
            store.enqueue(site, '/article/2018/04/example', kind='old_kind')
        class NoNetwork:
            clock = staticmethod(lambda: 1)
            async def get(self, *args, **kwargs):
                raise AssertionError('old queue item must not be fetched')
        asyncio.run(run_site(store, NoNetwork(), site, 2010, 2026, limit=1))
        row = store.lookup(site.key, site.base + '/article/2018/04/example')
        assert row['status'] == 'failed' and row['reason'] == 'unsupported old queue item'


def test_listing_queues_later_pages_even_if_one_link_is_missing():
    site = SITES['cornell']
    section = site.base + '/section/opinion'
    html = b'''<a href="?page=3">3</a><a href="/section/opinion/letters?page=2">Next</a>
       <article><h3 class="headline"><a href="/article/2018/04/garden">Garden</a></h3></article>'''
    _, pages = listing(site, Page(section, 200, html, {}),
                       {'series': section, 'section': 'Opinion', 'page': 1})
    assert pages == [(3, section + '?page=3')]


def test_late_listing_dates_update_the_stored_article(tmp_path):
    site = SITES['cornell']
    page = article(site.key, date_tag='')
    section = site.base + '/section/guest-room'
    with Store(tmp_path) as store:
        with store.change():
            store.enqueue(site, page.url, section='Opinion')
            store.enqueue(site, section, kind='listing', section='Guest Room', series=section)
        save_page(store, site, store.lookup(site.key, page.url), page, 1700, 2026)
        html = b'''<article><h3 class="headline"><a href="/article/2018/04/garden">Garden</a></h3>
                   <span class="dateline">April 17, 2018</span></article>'''
        save_page(store, site, store.lookup(site.key, section), Page(section, 200, html, {}), 1700, 2026)
        row = store.db.execute('SELECT published, data, id FROM articles').fetchone()
        record = store.article(row['id'])
        assert row['published'] == record['published'] == '2018-04-17'
        assert record['date_precision'] == 'day'
        assert 'uncertain_date' not in record['review_flags']


def test_transient_failures_do_not_stop_later_articles(tmp_path):
    site = SITES['cornell']
    good = article(site.key)

    class OfflineClient:
        now = 0

        def clock(self):
            return self.now

        async def sleep(self, delay):
            self.now += delay

        async def get(self, site, url, **kwargs):
            if url == good.url:
                return good
            raise FetchError('temporary server error', code=503, retry=True)

    with Store(tmp_path) as store:
        with store.change():
            for number in range(9):
                store.enqueue(site, f'/article/2018/04/example-{number}', section='Opinion')
            store.enqueue(site, good.url, section='Opinion')
        assert asyncio.run(run_site(store, OfflineClient(), site, 1700, 2026)) == 'incomplete'
        assert store.lookup(site.key, good.url)['status'] == 'accepted'
        assert store.db.execute("SELECT count(*) FROM urls WHERE status='failed' AND attempts=4").fetchone()[0] == 9


def test_legacy_range_exclusions_are_reconsidered(tmp_path, monkeypatch):
    class OfflineClient:
        def __init__(self, store): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *args): return False

    monkeypatch.setattr('src.ingest.opinions.collect.crawler.Client', OfflineClient)
    site = SITES['cornell']
    url = site.base + '/article/2009/04/garden'
    with Store(tmp_path) as store:
        with store.change():
            store.enqueue(site, url, exclusion='outside requested range')
        assert store.get('range:cornell') is None
        asyncio.run(run(store, [site.key], start=2000, end=2026, limit=0))
        assert store.lookup(site.key, url)['status'] == 'queued'


@pytest.mark.parametrize('school', sorted(SITES))
def test_each_college_command(tmp_path, monkeypatch, school):
    from src.ingest.opinions.__main__ import main

    class OfflineClient:
        def __init__(self, store): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *args): return False

        def clock(self):
            return 1

        async def get(self, site, url, **kwargs):
            assert site.key == school and site.access == 'full'
            return article(school)

    site = SITES[school]
    with Store(tmp_path) as store:
        with store.change():
            store.enqueue(site, article(school).url, section=site.section)
    monkeypatch.setattr('src.ingest.opinions.collect.crawler.Client', OfflineClient)
    assert main(['--root', str(tmp_path), 'resume'], school=school) == 0
    output = tmp_path / 'parquet' / f'{school}.parquet'
    if site.access == 'full':
        table = pq.read_table(output)
        assert table.num_rows == 1
        assert table['institution'].to_pylist() == [school]
    else:
        assert not output.exists()


def test_college_cli_reports_publisher_pause(tmp_path, monkeypatch):
    from src.ingest.opinions.__main__ import main

    class OfflineClient:
        def __init__(self, store): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *args): return False

        def clock(self):
            return 1

        async def get(self, *args, **kwargs):
            raise FetchError('publisher pause', stop=True)

    monkeypatch.setattr('src.ingest.opinions.collect.crawler.Client', OfflineClient)
    assert main(['--root', str(tmp_path), 'collect'], school='cornell') == 1
    with Store(tmp_path, read_only=True) as store:
        note = store.db.execute("SELECT detail FROM notes WHERE category='paused'").fetchone()
        assert note[0] == 'publisher pause'


def test_college_cli_accepts_local_article_inventory(tmp_path, monkeypatch):
    from src.ingest.opinions.__main__ import main

    page = article('cornell')
    inventory = tmp_path / 'urls.txt'
    inventory.write_text(page.url + '\n', encoding='utf-8')

    class OfflineClient:
        def __init__(self, store): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *args): return False

        def clock(self):
            return 1

        async def get(self, site, url, *, kind):
            if kind == 'article':
                assert url == page.url
                return page
            html = b'<article><h3 class="headline"><a href="/article/2018/04/garden">Garden</a></h3></article>'
            return Page(url, 200, html, {})

    monkeypatch.setattr('src.ingest.opinions.collect.crawler.Client', OfflineClient)
    assert main(['--root', str(tmp_path), 'collect', '--url-file', str(inventory)], school='cornell') == 0
    assert pq.read_metadata(tmp_path / 'parquet/cornell.parquet').num_rows == 1


def test_resume_drains_pages_and_articles_without_refetching_completed_urls(tmp_path):
    from collections import Counter
    from dataclasses import replace

    site = SITES['cornell']
    original = article(site.key)
    archive = site.base + '/section/opinion'
    requests = Counter()

    class OfflinePublisher:
        clock = staticmethod(lambda: 1)

        async def get(self, site, url, *, kind):
            requests[url] += 1
            if kind == 'article':
                return replace(original, url=url)
            number = int(url.split('page=')[-1]) if 'page=' in url else 1
            cards = ''.join(f'<article><h3 class="headline"><a href="/article/2018/04/item-{i}">'
                            f'Article {i}</a></h3></article>' for i in range(number * 10, number * 10 + 10))
            next_link = f'<a rel="next" href="?page={number + 1}">Next</a>' if number < 12 else ''
            return Page(url, 200, (cards + next_link).encode(), {})

    root = tmp_path / 'corpus'
    with Store(root) as store:
        with store.change():
            store.enqueue(site, archive, kind='listing', series=archive)
        assert asyncio.run(run_site(store, OfflinePublisher(), site, 1700, 2026, limit=17)) == 'limited'
        assert store.db.execute('SELECT count(*) FROM articles').fetchone()[0] == 5

    with Store(root) as store:
        assert asyncio.run(run_site(store, OfflinePublisher(), site, 1700, 2026)) == 'queue drained'
        assert store.db.execute('SELECT count(*) FROM articles').fetchone()[0] == 120
        assert len(requests) == 132 and max(requests.values()) == 1
        assert asyncio.run(run_site(store, OfflinePublisher(), site, 1700, 2026)) == 'queue drained'
        assert sum(requests.values()) == 132
