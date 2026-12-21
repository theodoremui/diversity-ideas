"""Identified GET-only publisher client. Redirects and robots share one budget."""

import asyncio
import re
import time
from dataclasses import dataclass
from datetime import UTC
from email.utils import parsedate_to_datetime
from functools import lru_cache
from urllib.parse import urlsplit

import aiohttp
from protego import Protego

from ..config.newspaper_sites import Site
from ..storage.progress_store import MAX_PAGE, Store, space

AGENT = "DiversityIdeasResearch"
USER_AGENT = f"{AGENT}/1.0 (+https://github.com/theodoremui/diversity-ideas; academic opinion archive)"
TRANSIENT = {408, 425, 429, 500, 502, 503, 504, 520, 522, 524}
ROBOTS_TTL = 12 * 3600
# Fast mode (--fast, paced by --rate) uses this gap per publisher and ignores robots.txt
# Crawl-delay and Request-rate. Server Retry-After waits, block detection and
# the slower archive.org pace still apply. Zero keeps the normal pacing.
FAST = 0.0
FAST_GAP = 1.0


def fast(site):
    return bool(FAST) and site.domain != "web.archive.org"


def pace(site, delay):
    if fast(site):
        return FAST
    return max(3, site.delay, delay)


@dataclass
class Page:
    url: str
    status: int
    body: bytes
    headers: dict[str, str]
    redirects: tuple[str, ...] = ()

    def forbids(self, directive, soup=None):
        """Combine repeated headers and all applicable publisher meta tags."""
        values = [self.headers.get("x-robots-tag", "")]
        if soup is not None:
            for tag in soup.find_all("meta"):
                if any(
                    str(tag.get(k, "")).strip().casefold()
                    in {"robots", AGENT.casefold()}
                    for k in ("name", "property")
                ):
                    values.append(str(tag.get("content", "")))
        return bool(
            {"none", directive}.intersection(
                re.findall(r"[\w-]+", " ".join(values).lower())
            )
        )


class FetchError(Exception):
    def __init__(
        self, reason, *, code=None, retry=False, wait=0, stop=False, redirects=()
    ):
        super().__init__(reason)
        self.code, self.retry, self.wait, self.stop = code, retry, wait, stop
        self.redirects = redirects


def retry_seconds(value, now):
    if not value:
        return 0
    if value.strip().isdigit():
        return int(value.strip())
    try:
        target = parsedate_to_datetime(value)
        if target.tzinfo is None:
            target = target.replace(tzinfo=UTC)
        return max(0, target.timestamp() - now)
    except (ValueError, TypeError, OverflowError):
        return 0


def backoff(attempt, server_wait=0):
    return max(server_wait, min(1800, 15 * 2 ** min(7, max(0, attempt - 1))))


@lru_cache(maxsize=48)
def rules(text):
    parser = Protego.parse(text)
    delay = max(3, parser.crawl_delay(AGENT) or 0)
    # Handle multi-digit intervals conservatively even on old Protego releases.
    for n, span, unit in re.findall(
        r"(?im)^\s*request-rate\s*:\s*(\d+)\s*/\s*(\d+)([mhs]?)", text
    ):
        if int(n):
            delay = max(
                delay, int(span) * {"h": 3600, "m": 60}.get(unit.lower(), 1) / int(n)
            )
    return parser, delay


def is_challenge(body):
    snippet = body[:8192].lower()
    return any(
        t in snippet
        for t in (
            b"<title>just a moment...",
            b"vercel security checkpoint",
            b"<title>access denied",
            b"cf-chl-",
            b"<title>attention required!",
            b"<title>verifying connection",
            b"<title>making sure you&#39;re not a bot",
            b'id="anubis_challenge"',
            b"we need to verify that you're not a robot",
        )
    )


class Client:
    def __init__(self, store: Store, *, clock=time.time, sleep=asyncio.sleep):
        self.store = store
        self.clock = clock
        self.sleep = sleep
        self.locks = {}

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=105, connect=15, sock_read=85),
            cookie_jar=aiohttp.DummyCookieJar(),
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/json,application/xml,text/plain;q=0.9,*/*;q=0.5",
            },
        )
        return self

    async def __aexit__(self, *unused):
        await self.session.close()

    async def request(self, url, headers):
        try:
            async with self.session.get(
                url, headers=headers, allow_redirects=False
            ) as resp:
                data = bytearray()
                async for chunk in resp.content.iter_chunked(65536):
                    if len(data) + len(chunk) > MAX_PAGE:
                        raise FetchError(
                            "response exceeds memory limit", code=resp.status
                        )
                    data.extend(chunk)
                fields = {k.lower(): v for k, v in resp.headers.items()}
                for name in ("x-robots-tag", "x-archive-orig-x-robots-tag"):
                    if name in fields:
                        fields[name] = ", ".join(resp.headers.getall(name))
                return Page(url, resp.status, bytes(data), fields)
        except (aiohttp.ClientError, TimeoutError, OSError) as exc:
            raise FetchError(type(exc).__name__, retry=True) from exc

    def reserve(self, site, delay, wait=0):
        with self.store.db:
            self.store.db.execute(
                """INSERT INTO budgets VALUES (?,?,?)
                ON CONFLICT(domain) DO UPDATE SET next_at=max(next_at,excluded.next_at),delay=excluded.delay""",
                (site.domain, self.clock() + max(delay, wait), delay),
            )

    async def paced(self, site, url, headers, delay=3):
        delay = pace(site, delay)
        budget = self.store.db.execute(
            "SELECT * FROM budgets WHERE domain=?", (site.domain,)
        ).fetchone()
        if budget:
            wait = budget["next_at"] - self.clock()
            if wait > 0:
                await self.sleep(wait)
        space(self.store.root, MAX_PAGE)
        self.reserve(site, delay)  # Covers interruption during a live request.
        server_wait = 0
        try:
            page = await self.request(url, headers)
            server_wait = retry_seconds(page.headers.get("retry-after"), self.clock())
            return page
        finally:
            # Fast mode counts the gap from when the request was sent, so the
            # time spent receiving and saving a page overlaps the wait.
            if not fast(site) or server_wait:
                self.reserve(site, delay, server_wait)

    async def policy(self, site, url):
        host = urlsplit(url).hostname
        row = self.store.db.execute(
            "SELECT * FROM robots WHERE host=?", (host,)
        ).fetchone()
        if row and self.clock() - row["checked"] < ROBOTS_TTL:
            if row["error"]:
                raise FetchError(row["error"], code=row["status"], stop=True)
            raw = row["text"]
        else:
            target = f"https://{host}/robots.txt"
            for _ in range(5):
                response = await self.paced(site, target, {})
                if response.status not in {301, 302, 303, 307, 308}:
                    break
                target = site.url(response.headers.get("location", ""), target)
                if not target or urlsplit(target).path != "/robots.txt":
                    raise FetchError(
                        "robots redirect outside allowed origins", stop=True
                    )
            raw = ""
            error = ""
            if is_challenge(response.body):
                error = "robots access challenge"
            elif response.status in (404, 410):
                pass
            elif response.status in TRANSIENT:
                raise FetchError(
                    f"robots HTTP {response.status}",
                    code=response.status,
                    retry=True,
                    wait=retry_seconds(
                        response.headers.get("retry-after"), self.clock()
                    ),
                    stop=True,
                )
            elif response.status != 200 or b"<html" in response.body[:2048].lower():
                error = f"robots unavailable (HTTP {response.status})"
            else:
                raw = response.body.decode("utf-8-sig", "replace")
            with self.store.db:
                self.store.db.execute(
                    "INSERT OR REPLACE INTO robots VALUES(?,?,?,?,?)",
                    (host, self.clock(), response.status, raw, error),
                )
            if error:
                raise FetchError(error, code=response.status, stop=True)
            self.reserve(site, pace(site, rules(raw)[1]))
        parser, delay = rules(raw)
        if not parser.can_fetch(url, AGENT):
            raise FetchError(
                "robots disallow", stop=not parser.can_fetch(site.base + "/", AGENT)
            )
        return delay

    async def get(self, site: Site, url: str, *, kind="article", headers=None):
        if site.access == "inventory":
            raise FetchError(site.reason, stop=True)
        target = site.url(url)
        if not target:
            raise FetchError("outside publisher domain")
        async with self.locks.setdefault(site.domain, asyncio.Lock()):
            chain = []
            for _ in range(7):
                if site.access == "metadata" and not site.metadata_allowed(
                    target, kind
                ):
                    raise FetchError(site.reason, redirects=tuple(chain))
                try:
                    delay = await self.policy(site, target)
                    page = await self.paced(site, target, headers or {}, delay)
                except FetchError as exc:
                    exc.redirects = tuple(chain)
                    raise
                if page.status in {301, 302, 303, 307, 308}:
                    new = site.url(page.headers.get("location", ""), target)
                    if not new or new in chain or new == target:
                        raise FetchError(
                            "off-site or looping redirect",
                            code=page.status,
                            redirects=tuple(chain + [page.headers.get("location", "")]),
                        )
                    chain.append(new)
                    # SNworks sometimes redirects an unavailable story to an
                    # explicit error path which itself returns a generic 200.
                    error = re.fullmatch(r"/error/(\d{3})/?", urlsplit(new).path)
                    if (
                        site.layout == "snworks"
                        and error
                        and int(error[1]) in TRANSIENT
                    ):
                        raise FetchError(
                            f"publisher error redirect {error[1]}",
                            code=int(error[1]),
                            retry=True,
                            wait=retry_seconds(
                                page.headers.get("retry-after"), self.clock()
                            ),
                            redirects=tuple(chain),
                        )
                    target = new
                    continue
                wait = retry_seconds(page.headers.get("retry-after"), self.clock())
                if is_challenge(page.body):
                    raise FetchError(
                        "access challenge",
                        code=page.status,
                        stop=True,
                        redirects=tuple(chain),
                    )
                if page.status not in {200, 304}:
                    raise FetchError(
                        f"HTTP {page.status}",
                        code=page.status,
                        retry=page.status in TRANSIENT,
                        wait=wait,
                        redirects=tuple(chain),
                    )
                if page.status == 200 and not page.body.strip():
                    raise FetchError(
                        "empty response", code=200, retry=True, redirects=tuple(chain)
                    )
                page.redirects = tuple(chain)
                return page
            raise FetchError("too many redirects", redirects=tuple(chain))
