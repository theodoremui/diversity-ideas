"""Publisher configuration, scope and URL identity."""

import re
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit
from zoneinfo import ZoneInfo

import yaml

from .. import DESKS

CONFIG = Path(__file__).with_name("newspapers.yaml")
DEFAULT_PATH = r"^/\d{4}/\d{1,2}/\d{1,2}/[^/]+/?$"
ISSUE_DATE = re.compile(
    r"/(\d{4})[/-](\d{1,2})(?:[/-](\d{1,2})(?=/|$))?(?=/|$)"
)


def today() -> date:
    return datetime.now(ZoneInfo("America/Los_Angeles")).date()


def year_month_day(url: str) -> str:
    """Return the components the publication encoded in its path, no invented day."""
    m = ISSUE_DATE.search(urlsplit(url).path)
    if not m:
        return ""
    year, month, day = m.groups()
    try:
        value = date(int(year), int(month), int(day or 1))
    except ValueError:
        return ""
    return value.isoformat() if day else value.isoformat()[:7]


@dataclass(frozen=True)
class Site:
    key: str
    name: str
    college: str
    domain: str
    layout: str
    sections: dict[str, str]
    listing: str
    body: list[str]
    title: str
    author: str
    date: str
    api_categories: dict[int, str] = field(default_factory=dict)
    path: str = DEFAULT_PATH
    sitemap: str = ""
    access: str = "full"
    reason: str = ""
    terms: str = ""
    personal: bool = False
    month_checks_from: str = ""
    delay: float = 3
    # The opinion desk is the default. A news desk keeps its own sections,
    # pilot articles and the paths it deliberately leaves out, with reasons.
    desk: str = "opinion"
    excluded: dict[str, str] = field(default_factory=dict)

    @property
    def base(self):
        return f"https://{self.domain}"

    @property
    def section(self):
        return next(iter(self.sections.values()))

    @property
    def zone(self):
        return ZoneInfo(
            "America/"
            + (
                "New_York"
                if self.key
                in {
                    "brown",
                    "cornell",
                    "dartmouth",
                    "harvard",
                    "princeton",
                    "swarthmore",
                    "upenn",
                    "yale",
                }
                else "Chicago"
                if self.key in {"northwestern", "utaustin", "uwmadison"}
                else "Los_Angeles"
            )
        )

    def url(self, href: str, parent: str = "") -> str:
        """Reject off-site navigation, including redirects. Keep meaningful queries."""
        if not href or "\\" in href or any(ord(c) < 32 for c in href):
            return ""
        try:
            p = urlsplit(urljoin(parent or self.base, href.strip()))
            if (
                p.scheme not in {"http", "https"}
                or p.username is not None
                or p.port is not None
                or (p.hostname or "").removeprefix("www.")
                != self.domain.removeprefix("www.")
            ):
                return ""
            query = [
                (k, v)
                for k, v in parse_qsl(p.query, keep_blank_values=True)
                if not k.lower().startswith(("utm_", "fbclid", "gclid"))
            ]
            return urlunsplit(
                ("https", p.hostname, p.path or "/", urlencode(query), "")
            )
        except ValueError:
            return ""

    def is_article(self, url: str) -> bool:
        return bool(self.url(url) and re.fullmatch(self.path, urlsplit(url).path))



# A news desk starts with its own sections.
OPINION_ONLY = (
    "sections",
    "api_categories",
    "month_checks_from",
)
NEWS_FIELDS = {"sections", "excluded"}


def desk_settings(key, props, desk):
    """Return a paper's settings for one desk, or None if it has no such desk."""
    props = dict(props)
    news = props.pop("news", None)
    if desk == "opinion":
        return props
    if not news:
        return None
    if not isinstance(news, dict) or set(news) - NEWS_FIELDS:
        raise ValueError(f"Invalid news settings for {key}")
    sections = news.get("sections")
    excluded = news.get("excluded") or {}
    if (
        not isinstance(sections, dict)
        or not sections
        or not isinstance(excluded, dict)
        or set(sections) & set(excluded)
        or not all(isinstance(v, str) and v for v in excluded.values())
    ):
        raise ValueError(f"Invalid news sections for {key}")
    for name in OPINION_ONLY:
        props.pop(name, None)
    props.update(news, desk="news")
    return props


def load_sites(desk: str = "opinion", config: Path = CONFIG) -> dict[str, Site]:
    """Load one desk's configured newspapers."""
    if desk not in DESKS:
        raise ValueError(f"Unknown desk {desk}")
    data = yaml.safe_load(config.read_bytes())
    sites = {}
    for key, paper in data["papers"].items():
        props = desk_settings(key, paper, desk)
        if props is None:
            continue
        attrs = {**data["layouts"][props["layout"]], **props}
        site = Site(key=key, **attrs)
        if site.access not in {"inventory", "metadata", "full"}:
            raise ValueError(f"Invalid access for {key}")
        if site.month_checks_from:
            date.fromisoformat(site.month_checks_from + "-01")
        sites[key] = site
    return sites


def api_url(site, index):
    """WordPress discovery requests never ask for headlines, excerpts or bodies."""
    params = {
        "per_page": 100, "page": index, "orderby": "date", "order": "desc",
        "_fields": "link,date,modified_gmt,categories",
    }
    if site.api_categories:
        params["categories"] = ",".join(map(str, site.api_categories))
    return (
        site.base
        + "/wp-json/wp/v2/posts?"
        + urlencode(params)
    )


SITES = load_sites()
ACTIVE = ["opinion"]


def select_desk(desk: str) -> dict[str, Site]:
    """Swap the shared site table in place so every module sees one desk."""
    sites = load_sites(desk)
    SITES.clear()
    SITES.update(sites)
    ACTIVE[0] = desk
    return SITES


def active_desk() -> str:
    return ACTIVE[0]
