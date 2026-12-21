"""Propose a paper's news desk settings by reading a few pages of its site.

The scout starts from the paper's opinion settings in newspapers.yaml, finds
its sections (from the site menu, or from the WordPress category list),
sorts them with config/section_rules.py, measures the main news index, and
finds three pilot articles that pass the same checks as the real pilot.

Every request goes through the collector's client, so robots.txt, pacing and
block detection apply. Its bookkeeping lives in a throwaway store, never in
the corpus folder. Article text is parsed in memory to check the pilots and
then dropped.
"""

import json
import re
import tempfile
from dataclasses import dataclass, field, replace
from datetime import date
from html import unescape
from pathlib import Path
from urllib.parse import urlencode, urlsplit

import yaml
from bs4 import BeautifulSoup

from ..config import section_rules as rules
from ..config.newspaper_sites import CONFIG, Site, load_sites, today, year_month_day
from ..parsing.article_extraction import Excluded, ParseError, extract, text
from .listing_discovery import listing, page_number
from .publisher_client import FetchError

# The real pilot gate (crawl_queue.evaluate_pilot) wants early <= 2016,
# middle 2016 to 2021 and recent >= 2022. Each window names a target year.
WINDOWS = (
    ("early", 2010, 2016, 2012),
    ("middle", 2017, 2021, 2019),
    ("recent", 2022, 9999, None),
)
BAD_FLAGS = {"source_mismatch", "encoding", "possibly_truncated"}
MIN_WORDS = 40
GOOD_WORDS = 150
TRIES = 4
# Routine items make poor pilots: they parse oddly or carry no byline.
ROUTINE = re.compile(
    r"(?:^|-)(?:daily-debriefing|debriefing|blotter|police-log|crime-log|safety-log"
    r"|corrections?|in-brief|briefs?|roundup|round-up|this-week|week-in-review"
    r"|photos?|gallery|slideshow|video|podcast|live-updates?|liveblog|crossword"
    r"|obituar\w*|in-memoriam)(?:-|$)"
)
# Unmatched WordPress categories smaller than this are listed in one comment,
# not one review line each.
REVIEW_MIN_POSTS = 25
WORDPRESS = {"wordpress", "sno", "aggie"}
MENU_AREAS = "nav, header, footer, [class*=menu], [id*=menu], [class*=nav], [id*=nav]"


class ScoutError(Exception):
    pass


@dataclass
class Section:
    path: str
    label: str
    parent: str = ""
    count: int | None = None
    id: int | None = None


@dataclass
class Pilot:
    period: str
    low: int
    high: int
    path: str = ""
    published: str = ""
    words: int = 0
    tried: list = field(default_factory=list)


@dataclass
class Proposal:
    key: str
    name: str
    layout: str
    source: str = ""
    sections: list = field(default_factory=list)
    decisions: dict = field(default_factory=dict)
    main: str = ""
    pages: int | None = None
    per_page: int | None = None
    oldest: str = ""
    estimate: dict = field(default_factory=dict)
    pilots: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    requests: int = 0

    @property
    def included(self):
        return [s for s in self.ordered() if self.decisions[s.path].action == rules.INCLUDE]

    @property
    def excluded(self):
        return [s for s in self.sections if self.decisions[s.path].action == rules.EXCLUDE]

    @property
    def review(self):
        return [s for s in self.sections if self.decisions[s.path].action == rules.REVIEW]

    def label_main(self):
        return next((s.label for s in self.sections if s.path == self.main), "News")

    def ordered(self):
        main = [s for s in self.sections if s.path == self.main]
        return main + [s for s in self.sections if s.path != self.main]

    @property
    def ready(self):
        return bool(self.included) and all(p.path for p in self.pilots) and len(self.pilots) == 3


class Fetcher:
    """Count requests and pass them to the collector's client."""

    def __init__(self, client, site):
        self.client = client
        self.site = site
        self.count = 0

    async def __call__(self, url, kind="listing"):
        self.count += 1
        return await self.client.get(self.site, url, kind=kind)


def news_site(opinion: Site, sections: dict, excluded: dict | None = None) -> Site:
    """A provisional news desk for a paper that has no news block yet."""
    return replace(
        opinion,
        desk="news",
        sections=dict(sections),
        excluded=dict(excluded or {}),
        pilot=(),
        api_categories={},
        editorial_index={},
        archive_search={},
        archive_months={},
        rendered_batch=0,
        sitemap="",
        month_checks_from="",
    )


# ---------------------------------------------------------------- sections


def section_path(site: Site, href: str, parent_url: str = "") -> str:
    url = site.url(href, parent_url)
    if not url or urlsplit(url).query:
        return ""
    path = urlsplit(url).path
    if site.layout == "snworks":
        return path.rstrip("/") if re.fullmatch(r"/section/[\w-]+/?", path) else ""
    if re.fullmatch(r"/category/[\w%-]+(?:/[\w%-]+)*/?", path):
        return path if path.endswith("/") else path + "/"
    return ""


def label_of(anchor, path):
    label = " ".join(text(anchor).split())
    if not label:
        label = rules.slug(path).replace("-", " ").title()
    return label


def menu_sections(site: Site, page) -> list[Section]:
    """Section links from the site's menus, keeping which item sits under which."""
    soup = BeautifulSoup(page.body, "lxml", from_encoding="utf-8")
    areas = soup.select(MENU_AREAS) or [soup]
    anchors, seen_nodes = [], set()
    for area in areas:
        for a in area.find_all("a", href=True):
            if id(a) not in seen_nodes:
                seen_nodes.add(id(a))
                anchors.append(a)

    def path(a):
        return section_path(site, a["href"], page.url)

    def parent_of(a):
        li = a.find_parent("li")
        while li is not None:
            first = next(
                (x for x in li.find_all("a", href=True) if x.find_parent("li") is li and path(x)),
                None,
            )
            if first is not None and first is not a and path(first) != path(a):
                return path(first)
            li = li.find_parent("li")
        return ""

    found = {}
    for a in anchors:
        p = path(a)
        if not p:
            continue
        parent = parent_of(a)
        if p not in found:
            found[p] = Section(p, label_of(a, p), parent)
        elif parent and not found[p].parent:
            found[p].parent = parent
    # Drop parents that point at themselves through a repeated menu.
    for s in found.values():
        if s.parent == s.path or s.parent not in found:
            s.parent = ""
    return list(found.values())


def categories_url(site: Site, page: int) -> str:
    query = urlencode(
        {"per_page": 100, "page": page, "_fields": "id,name,slug,parent,count,link"}
    )
    return f"{site.base}/wp-json/wp/v2/categories?{query}"


async def category_sections(site: Site, fetch) -> list[Section]:
    """Every WordPress category with posts, from the public category list."""
    rows, page, total = [], 1, 1
    while page <= total and page <= 10:
        response = await fetch(categories_url(site, page), kind="api")
        try:
            batch = json.loads(response.body)
        except ValueError as exc:
            raise ScoutError("category list is not JSON") from exc
        if not isinstance(batch, list):
            raise ScoutError("unexpected category list")
        rows.extend(batch)
        total = int(response.headers.get("x-wp-totalpages", "1") or 1)
        page += 1
    by_id = {}
    for row in rows:
        try:
            path = section_path(site, row["link"])
        except (KeyError, TypeError):
            continue
        if path and row.get("count", 0) > 0:
            by_id[row["id"]] = (row, path)
    sections = []
    for row, path in by_id.values():
        parent = by_id.get(row.get("parent"))
        sections.append(
            Section(
                path,
                unescape(str(row.get("name", ""))).strip() or rules.slug(path),
                parent[1] if parent else "",
                int(row.get("count", 0)),
                int(row["id"]),
            )
        )
    sections.sort(key=lambda s: (-(s.count or 0), s.path))
    return sections


def choose_main(sections):
    top = [s for s in sections if not s.parent]
    for s in top:
        if rules.slug(s.path) == "news":
            return s
    counted = [s for s in top if s.count is not None]
    if counted:
        return max(counted, key=lambda s: s.count)
    return top[0] if top else sections[0]


# ---------------------------------------------------------------- dates


def year_value(when: str) -> float | None:
    """'2019-11-05' or '2019-11' as a decimal year, for interpolation."""
    m = re.match(r"(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?", when or "")
    if not m:
        return None
    year, month, day = int(m[1]), int(m[2] or 7), int(m[3] or 1)
    return year + (month - 1) / 12 + (day - 1) / 365


def median(values):
    values = sorted(v for v in values if v is not None)
    return values[len(values) // 2] if values else None


# ---------------------------------------------------------------- listing route


def page_url(site: Site, path: str, n: int) -> str:
    if n <= 1:
        return site.url(path)
    if site.layout == "snworks":
        return site.url(f"{path}?page={n}&per_page=20")
    return site.url(path.rstrip("/") + f"/page/{n}/")


class ListingProbe:
    """Read a section index by jumping to estimated pages, newest first."""

    def __init__(self, site: Site, fetch, main: Section):
        self.site, self.fetch, self.main = site, fetch, main
        self.pages = {}  # page number -> [(url, when)]
        self.last = None

    async def read(self, n):
        if n in self.pages:
            return self.pages[n]
        page = await self.fetch(page_url(self.site, self.main.path, n))
        result = listing(self.site, page, self.main.path, n, self.main.label)
        soup = BeautifulSoup(page.body, "lxml", from_encoding="utf-8")
        numbers = [
            page_number(u, self.main.path)
            for a in soup.find_all("a", href=True)
            if (u := self.site.url(a["href"], page.url))
        ]
        numbers = [x for x in numbers if x]
        if numbers:
            self.last = max(self.last or 0, max(numbers))
        links = [
            (self.site.url(link.href, page.url), link.published or year_month_day(link.href))
            for link in result.links
            if not link.exclusion
        ]
        self.pages[n] = links
        return links

    def value(self, n):
        return median(year_value(w) for _, w in self.pages.get(n, ()))

    def known(self):
        return sorted((n, v) for n in self.pages if (v := self.value(n)) is not None)

    def estimate(self, target):
        """The page number where stories from this decimal year should sit."""
        points = self.known()
        newer = [(n, v) for n, v in points if v >= target]
        older = [(n, v) for n, v in points if v < target]
        if newer and older:
            (a, va), (b, vb) = max(newer), min(older)
            if b - a <= 1:
                return None
            guess = a + (va - target) / (va - vb) * (b - a)
            return min(max(round(guess), a + 1), b - 1)
        if newer and not older:
            n, v = max(newer)
            if self.last and n < self.last:
                return self.last
            return n * 4 if n > 1 else 8
        return None

    async def find(self, low, high, target):
        """Return links dated within [low, high], near the target year."""
        goal = target + 0.5
        for _ in range(6):
            hits = self.within(low, high)
            if hits:
                return hits
            n = self.estimate(goal)
            if n is None or n in self.pages:
                break
            try:
                await self.read(n)
            except (FetchError, ParseError):
                # Past the end of the index: shrink the range and try again.
                self.last = n - 1
                if self.last < 2:
                    break
        return self.within(low, high)

    def within(self, low, high):
        out = []
        for n in sorted(self.pages):
            for url, when in self.pages[n]:
                if when and low <= int(when[:4]) <= high:
                    out.append(url)
        return out

    def page_at(self, year):
        points = self.known()
        if not points:
            return None
        target = float(year)
        newer = [(n, v) for n, v in points if v >= target]
        older = [(n, v) for n, v in points if v < target]
        if not older:
            return self.last or max(n for n, _ in points)
        if not newer:
            return 1
        (a, va), (b, vb) = max(newer), min(older)
        return round(a + (va - target) / (va - vb) * (b - a)) if va != vb else a


async def listing_route(proposal, site, fetch, main):
    probe = ListingProbe(site, fetch, main)
    first = await probe.read(1)
    proposal.per_page = len(first)
    if probe.last and probe.last > 1:
        try:
            await probe.read(probe.last)
        except (FetchError, ParseError) as exc:
            proposal.notes.append(f"Could not read the last index page: {exc}")
    proposal.pages = probe.last or 1
    dates = [w for links in probe.pages.values() for _, w in links if w]
    if dates:
        proposal.oldest = min(dates)[:7]
    candidates = {}
    for period, low, high, target in WINDOWS:
        if target is None:
            candidates[period] = probe.within(low, high)
        else:
            candidates[period] = await probe.find(low, high, target)
    per = (proposal.per_page or 20) + 1
    p2016, p2010 = probe.page_at(2016), probe.page_at(2010)
    if p2016:
        proposal.estimate = {
            "2016-2026": p2016 * per,
            "2010-2015": max(0, (p2010 or p2016) - p2016) * per,
        }
    return candidates


# ---------------------------------------------------------------- WordPress route


def posts_url(site: Site, **params) -> str:
    return f"{site.base}/wp-json/wp/v2/posts?{urlencode(params)}"


async def wordpress_route(proposal, site, fetch, main, ids):
    categories = ",".join(str(i) for i in ids)

    async def total(after, before):
        page = await fetch(
            posts_url(site, categories=categories, per_page=1, _fields="id", after=after, before=before),
            kind="api",
        )
        return int(page.headers.get("x-wp-total", "0") or 0)

    async def posts(**params):
        page = await fetch(posts_url(site, categories=main.id, _fields="link,date", **params), kind="api")
        rows = json.loads(page.body)
        if not isinstance(rows, list):
            raise ScoutError("unexpected post list")
        return [(site.url(r["link"]), r["date"][:10]) for r in rows if r.get("link") and r.get("date")]

    oldest = await posts(per_page=1, order="asc", orderby="date")
    proposal.oldest = oldest[0][1][:7] if oldest else ""
    recent = await total("2016-01-01T00:00:00", "2027-01-01T00:00:00")
    early = await total("2010-01-01T00:00:00", "2016-01-01T00:00:00")
    # Listing pages show about ten posts, so allow one listing per ten.
    proposal.estimate = {"2016-2026": round(recent * 1.1), "2010-2015": round(early * 1.1)}
    candidates = {}
    for period, low, high, target in WINDOWS:
        year = target or today().year
        found = await posts(
            per_page=10, after=f"{year}-01-01T00:00:00", before=f"{year + 1}-01-01T00:00:00"
        )
        if not found and target:
            found = await posts(
                per_page=10, after=f"{low}-01-01T00:00:00", before=f"{high + 1}-01-01T00:00:00"
            )
        if not found and not target:
            found = await posts(per_page=10, after=f"{low}-01-01T00:00:00")
        candidates[period] = [u for u, _ in found]
    return candidates


# ---------------------------------------------------------------- pilots


def routine(url: str) -> bool:
    return bool(ROUTINE.search(rules.words(urlsplit(url).path)))


async def check_pilot(site, fetch, url, label, low, high):
    """Parse one candidate in memory and apply the pilot's own checks."""
    page = await fetch(url, kind="article")
    record = extract(site, page, original=url, label=label)
    problems = []
    year = int(record["published"][:4]) if record.get("published") else 0
    if not low <= year <= high:
        problems.append(f"published {record.get('published') or 'unknown'}")
    if record["word_count"] < MIN_WORDS:
        problems.append(f"{record['word_count']} words")
    flags = set(record["review_flags"]) & BAD_FLAGS
    if flags:
        problems.append(", ".join(sorted(flags)))
    if not record["source_matches"]:
        problems.append("source mismatch")
    return record, problems


async def choose_pilots(proposal, site, fetch, candidates, label):
    pilots = []
    for period, low, high, _ in WINDOWS:
        pilot = Pilot(period, low, high)
        urls = [u for u in candidates.get(period, []) if u and site.is_article(u)]
        urls = [u for u in urls if not routine(u)] + [u for u in urls if routine(u)]
        fallback = None
        for url in urls[:TRIES]:
            try:
                record, problems = await check_pilot(site, fetch, url, label, low, high)
            except (FetchError, ParseError, Excluded, ValueError, KeyError) as exc:
                pilot.tried.append((urlsplit(url).path, str(exc) or type(exc).__name__))
                continue
            if problems:
                pilot.tried.append((urlsplit(url).path, "; ".join(problems)))
                continue
            chosen = (urlsplit(url).path, record["published"][:10], record["word_count"])
            if record["word_count"] >= GOOD_WORDS:
                fallback = chosen
                break
            fallback = fallback or chosen
            pilot.tried.append((urlsplit(url).path, f"short ({record['word_count']} words)"))
        if fallback:
            pilot.path, pilot.published, pilot.words = fallback
        elif not urls:
            pilot.tried.append(("", f"no stories from {low} to {min(high, today().year)} in the index"))
        pilots.append(pilot)
    # WINDOWS run oldest first, as the pilot list must.
    proposal.pilots = pilots


# ---------------------------------------------------------------- scout


async def scout(opinion: Site, client) -> Proposal:
    """Propose a news block for one paper."""
    proposal = Proposal(opinion.key, opinion.name, opinion.layout)
    if opinion.access != "full":
        raise ScoutError(f"{opinion.key} allows only {opinion.access} access: {opinion.reason}")
    fetch = Fetcher(client, opinion)
    probe_site = news_site(opinion, {"/": "Home"})
    sections = []
    if opinion.layout in WORDPRESS:
        try:
            sections = await category_sections(probe_site, fetch)
            proposal.source = "category list"
        except (FetchError, ScoutError) as exc:
            proposal.notes.append(f"Category list unavailable ({exc}); read the menu instead.")
    if not sections:
        home = await fetch(opinion.base + "/", kind="page")
        sections = menu_sections(probe_site, home)
        proposal.source = "site menu"
    if not sections:
        raise ScoutError("found no section links")
    proposal.sections = sections
    proposal.decisions = rules.sort_sections(sections, opinion.sections)
    included = [s for s in sections if proposal.decisions[s.path].action == rules.INCLUDE]
    if not included:
        proposal.notes.append("No section matched the news rules. Choose one from the review list.")
        proposal.requests = fetch.count
        return proposal
    main = choose_main(included)
    proposal.main = main.path
    site = news_site(
        opinion,
        {s.path: s.label for s in proposal.included},
        {s.path: proposal.decisions[s.path].reason for s in proposal.excluded},
    )
    candidates = None
    if proposal.source == "category list" and main.id is not None:
        try:
            ids = [s.id for s in proposal.included if s.id is not None]
            candidates = await wordpress_route(proposal, site, fetch, main, ids)
        except (FetchError, ScoutError, ValueError) as exc:
            proposal.notes.append(f"Post search unavailable ({exc}); read the index pages instead.")
    if candidates is None:
        try:
            candidates = await listing_route(proposal, site, fetch, main)
        except (FetchError, ParseError) as exc:
            proposal.notes.append(f"Could not read the {main.label} index: {exc}")
            candidates = {}
    await choose_pilots(proposal, site, fetch, candidates, main.label)
    proposal.requests = fetch.count
    return proposal


# ---------------------------------------------------------------- output


def scalar(value: str) -> str:
    """Write a YAML scalar plainly when that is safe, otherwise quoted."""
    try:
        plain = yaml.safe_load(value) == value
    except yaml.YAMLError:
        plain = False
    if (
        plain
        and value == value.strip()
        and not re.search(r": |\s#|^[-?:,\[\]{}#&*!|>'\"%@`]", value)
    ):
        return value
    return json.dumps(value, ensure_ascii=False)


def covered_counts(proposal):
    counts = {}
    for s in proposal.sections:
        if proposal.decisions[s.path].action == "covered":
            top = s
            seen = set()
            by_path = {x.path: x for x in proposal.sections}
            while top.parent in by_path and top.path not in seen:
                seen.add(top.path)
                top = by_path[top.parent]
            counts[top.path] = counts.get(top.path, 0) + 1
    return counts


def render(proposal: Proposal, stamp: date | None = None) -> str:
    """The news block, indented to sit under the paper in newspapers.yaml."""
    stamp = stamp or today()
    lines = [
        f"    # News desk, proposed by the scout on {stamp:%B} {stamp.day}, {stamp.year} from the",
        f"    # {proposal.source}. Review it before running the pilot.",
    ]
    if proposal.oldest:
        index = f"{proposal.pages:,} pages, " if proposal.pages else ""
        lines.append(f"    # {proposal.label_main()} index: {index}oldest story {proposal.oldest}.")
    if proposal.estimate:
        lines.append(
            f"    # About {proposal.estimate['2016-2026']:,} requests for 2016 to 2026 and"
            f" {proposal.estimate['2010-2015']:,} more for 2010 to 2015."
        )
    ids = {s.id: s.label for s in proposal.included if s.id is not None}
    if ids:
        listed = ", ".join(f"{k}: {scalar(v)}" for k, v in ids.items())
        lines.append(f"    # Category IDs for a later API route: {{{listed}}}")
    lines += ["    news:", "      pilot:"]
    for pilot in proposal.pilots:
        if pilot.path:
            lines.append(f"        - {pilot.path}")
        else:
            lines.append(f"        # PILOT NEEDED: no {pilot.period} story ({pilot.low} to {min(pilot.high, today().year)}) passed.")
    lines.append("      sections:")
    by_path = {s.path: s for s in proposal.sections}
    for s in proposal.included:
        note = ""
        if s.parent and s.parent in by_path and proposal.decisions[s.path].rule == "parent":
            note = f"  # under {by_path[s.parent].label}"
        lines.append(f"        {s.path}: {scalar(s.label)}{note}")
    big = [s for s in proposal.review if s.count is None or s.count >= REVIEW_MIN_POSTS]
    small = [s for s in proposal.review if s not in big]
    if big:
        lines.append("        # REVIEW: no rule matched these. Uncomment to include, or add to")
        lines.append("        # excluded with a reason.")
        for s in big:
            extras = [f"{s.count:,} posts" if s.count is not None else ""]
            extras.append(f"under {by_path[s.parent].label}" if s.parent in by_path else "")
            extras = ", ".join(x for x in extras if x)
            lines.append(f"        # {s.path}: {scalar(s.label)}" + (f"  # {extras}" if extras else ""))
    if small:
        names = ", ".join(f"{s.label} ({s.count})" for s in small)
        lines.append(f"        # Small categories left out: {names}")
    lines.append("      excluded:")
    covered = covered_counts(proposal)
    for s in proposal.excluded:
        reason = proposal.decisions[s.path].reason
        n = covered.get(s.path)
        if n:
            reason += f" Covers {n} subsection{'s' if n > 1 else ''}."
        lines.append(f"        {s.path}: {scalar(reason)}")
    return "\n".join(lines) + "\n"


def summary(proposal: Proposal) -> str:
    out = [
        f"{proposal.name} ({proposal.key}), {proposal.layout} layout, sections from the {proposal.source}.",
        f"  {len(proposal.included)} news, {len(proposal.excluded)} excluded, {len(proposal.review)} to review."
        f" {proposal.requests} requests.",
    ]
    for pilot in proposal.pilots:
        if pilot.path:
            out.append(f"  Pilot {pilot.period}: {pilot.path} ({pilot.published}, {pilot.words} words)")
        else:
            out.append(f"  Pilot {pilot.period}: none found")
        for path, why in pilot.tried:
            out.append(f"    skipped {path or '-'}: {why}")
    out += [f"  Note: {n}" for n in proposal.notes]
    return "\n".join(out)


def compare(proposal: Proposal, existing: Site) -> str:
    """How the proposal differs from a news block that is already configured."""
    have = {p.rstrip("/") for p in existing.sections}
    got = {s.path.rstrip("/") for s in proposal.included}
    out_have = {p.rstrip("/") for p in existing.excluded}
    out_got = {s.path.rstrip("/") for s in proposal.excluded}
    covered = {s.path.rstrip("/") for s in proposal.sections if proposal.decisions[s.path].action == "covered"}
    review = {s.path.rstrip("/") for s in proposal.review}
    lines = [f"Compared with the configured {existing.key} news block:"]
    lines.append(f"  News sections in both: {len(have & got)} of {len(have)}")
    for p in sorted(have - got):
        where = "to review" if p in review else "excluded" if p in out_got else "covered by a parent" if p in covered else "not found"
        lines.append(f"  Missing from the proposal: {p} ({where})")
    for p in sorted(got - have):
        lines.append(f"  Extra in the proposal: {p}")
    wrong = sorted(out_have & got)
    for p in wrong:
        lines.append(f"  Configured as excluded but proposed as news: {p}")
    lines.append(f"  Exclusions in both: {len(out_have & (out_got | covered))} of {len(out_have)}")
    return "\n".join(lines)


# ---------------------------------------------------------------- writing


def insert_block(config_text: str, key: str, block: str) -> str:
    """Add a news block at the end of one paper's settings, keeping comments."""
    lines = config_text.splitlines(keepends=True)
    try:
        start = lines.index(f"  {key}:\n")
    except ValueError:
        raise ScoutError(f"{key} is not in newspapers.yaml") from None
    end = start + 1
    while end < len(lines) and not re.match(r"^(?:  )?\S", lines[end]):
        end += 1
    if any(re.match(r"^    news:\s*$", line) for line in lines[start:end]):
        raise ScoutError(f"{key} already has a news block. Remove it first to replace it.")
    # Comments just above the next paper belong to that paper.
    while end > start + 1 and re.match(r"^\s*(?:#.*)?$", lines[end - 1]) and lines[end - 1].strip():
        end -= 1
    return "".join(lines[:end]) + block + "".join(lines[end:])


def write_block(proposal: Proposal, config: Path = CONFIG) -> None:
    """Insert the block, check the file still loads, and leave it unchanged if not."""
    if not proposal.ready:
        raise ScoutError(
            f"{proposal.key} is not ready to write: it needs at least one news section and three pilots."
        )
    original = config.read_text(encoding="utf-8")
    updated = insert_block(original, proposal.key, render(proposal))
    with tempfile.TemporaryDirectory() as folder:
        draft = Path(folder) / "newspapers.yaml"
        draft.write_text(updated, encoding="utf-8")
        try:
            sites = load_sites("news", config=draft)
        except (ValueError, KeyError, TypeError, yaml.YAMLError) as exc:
            raise ScoutError(f"the proposed block does not load: {exc}") from exc
        if proposal.key not in sites:
            raise ScoutError("the proposed block did not register a news desk")
    config.write_text(updated, encoding="utf-8")


async def run_scout(keys, *, write=False, root: Path | None = None, out=print):
    """Scout each paper in turn. Returns the number of papers that failed."""
    from .publisher_client import Client
    from ..storage.progress_store import Store

    opinion = load_sites("opinion")
    configured = load_sites("news")
    failures = 0
    with tempfile.TemporaryDirectory(prefix="news-scout-", dir=root) as folder:
        with Store(Path(folder)) as store:
            async with Client(store) as client:
                for key in keys:
                    try:
                        proposal = await scout(opinion[key], client)
                    except (FetchError, ScoutError, ParseError) as exc:
                        out(f"{key}: stopped. {exc}\n")
                        failures += 1
                        continue
                    out(summary(proposal))
                    if key in configured:
                        out(compare(proposal, configured[key]))
                    out("\n" + render(proposal))
                    if write:
                        if key in configured:
                            out(f"{key} already has a news block, so nothing was written.\n")
                            continue
                        try:
                            write_block(proposal)
                            out(f"Added the {key} news block to {CONFIG.name}.\n")
                        except ScoutError as exc:
                            out(f"Not written: {exc}\n")
                            failures += 1
    return failures
