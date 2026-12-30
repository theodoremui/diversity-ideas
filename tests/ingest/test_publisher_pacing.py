import asyncio

import pytest

from src.ingest.opinions.collect.publisher_client import Client, FetchError, Page
from src.ingest.opinions.config.newspaper_sites import SITES
from src.ingest.opinions.storage.progress_store import Store


def clock_and_client(store, latency, retry_after=''):
    now = [100.0]
    starts = []

    async def sleep(seconds):
        now[0] += seconds

    client = Client(store, clock=lambda: now[0], sleep=sleep)

    async def request(url, headers):
        starts.append(now[0])
        now[0] += latency
        return Page(url, 200, b'ok', {'retry-after': retry_after})

    client.request = request
    return now, starts, client


def test_response_time_counts_toward_request_interval(tmp_path):
    with Store(tmp_path / 'corpus') as store:
        now, starts, client = clock_and_client(store, latency=4)
        site = SITES['cornell']
        async def fetch_twice():
            await client.paced(site, site.base, {})
            await client.paced(site, site.base, {})
        asyncio.run(fetch_twice())
        assert starts == [100.0, 110.0]
        assert now[0] == 114.0
        assert store.db.execute('SELECT next_at FROM budgets WHERE domain=?', (site.domain,)).fetchone()[0] == 120.0


def test_slow_response_does_not_add_a_second_delay(tmp_path):
    with Store(tmp_path / 'corpus') as store:
        _, starts, client = clock_and_client(store, latency=15)
        site = SITES['cornell']
        async def fetch_twice():
            await client.paced(site, site.base, {})
            await client.paced(site, site.base, {})
        asyncio.run(fetch_twice())
        assert starts == [100.0, 115.0]


def test_retry_after_is_measured_from_response(tmp_path):
    with Store(tmp_path / 'corpus') as store:
        _, starts, client = clock_and_client(store, latency=4, retry_after='20')
        site = SITES['cornell']
        async def fetch_twice():
            await client.paced(site, site.base, {})
            await client.paced(site, site.base, {})
        asyncio.run(fetch_twice())
        assert starts == [100.0, 124.0]


def test_failed_request_keeps_the_persisted_delay(tmp_path):
    with Store(tmp_path / 'corpus') as store:
        now, _, client = clock_and_client(store, latency=0)
        site = SITES['cornell']
        async def fail(url, headers):
            now[0] += 4
            raise FetchError('connection failed', retry=True)
        client.request = fail
        with pytest.raises(FetchError):
            asyncio.run(client.paced(site, site.base, {}))
        assert store.db.execute('SELECT next_at FROM budgets WHERE domain=?', (site.domain,)).fetchone()[0] == 110.0


def test_news_and_opinion_databases_share_publisher_pace(tmp_path):
    site = SITES['cornell']
    now = [100.0]
    starts = []
    async def sleep(seconds):
        now[0] += seconds
        await asyncio.sleep(0)
    async def request(url, headers):
        starts.append(now[0])
        await asyncio.sleep(0)
        return Page(url, 200, b'ok', {})
    with Store(tmp_path / 'news') as news, Store(tmp_path / 'opinion') as opinion:
        first = Client(news, clock=lambda: now[0], sleep=sleep)
        second = Client(opinion, clock=lambda: now[0], sleep=sleep)
        first.request = second.request = request
        async def fetch():
            await asyncio.gather(first.paced(site, site.base, {}), second.paced(site, site.base, {}))
        asyncio.run(fetch())
    assert starts[1] - starts[0] >= site.delay


def test_robots_delay_is_shared_between_databases(tmp_path):
    site = SITES['cornell']
    now = [100.0]
    starts = []
    async def sleep(seconds):
        now[0] += seconds
    async def request(url, headers):
        starts.append(now[0])
        return Page(url, 200, b'User-agent: *\nCrawl-delay: 30\n', {})
    with Store(tmp_path / 'news') as news, Store(tmp_path / 'opinion') as opinion:
        first = Client(news, clock=lambda: now[0], sleep=sleep)
        second = Client(opinion, clock=lambda: now[0], sleep=sleep)
        first.request = second.request = request
        async def fetch():
            await first.paced(site, site.base + '/robots.txt', {})
            await second.paced(site, site.base + '/article/2018/04/a', {})
        asyncio.run(fetch())
    assert starts == [100, 130]


@pytest.mark.parametrize("first_failure", [True, False])
def test_robots_recovers_before_fetching_article(tmp_path, first_failure):
    site = SITES["cornell"]
    url = site.base + "/article/2018/04/example"
    with Store(tmp_path / "corpus") as store:
        now, _, client = clock_and_client(store, latency=0)
        calls = []

        async def request(target, headers):
            calls.append((target, now[0]))
            if len(calls) == 1:
                if first_failure:
                    raise FetchError("temporary connection error", retry=True)
                return Page(target, 503, b"temporarily unavailable", {"retry-after": "20"})
            if target.endswith("/robots.txt"):
                return Page(target, 200, b"User-agent: *\n", {})
            return Page(target, 200, b"article", {})

        client.request = request
        assert asyncio.run(client.get(site, url)).body == b"article"
        assert [target for target, _ in calls] == [site.base + "/robots.txt"] * 2 + [url]
        assert calls[1][1] - calls[0][1] == (15 if first_failure else 20)


def test_persistent_robots_failure_never_fetches_article(tmp_path):
    site = SITES["cornell"]
    with Store(tmp_path / "corpus") as store:
        now, _, client = clock_and_client(store, latency=0)
        calls = []

        async def request(url, headers):
            calls.append((url, now[0]))
            return Page(url, 503, b"temporarily unavailable", {})

        client.request = request
        with pytest.raises(FetchError, match="robots HTTP 503") as caught:
            asyncio.run(client.get(site, site.base + "/article/2018/04/example"))
        assert caught.value.stop
        assert calls == [(site.base + "/robots.txt", t) for t in (100, 115, 145, 205)]
