"""Publisher configuration, scope and URL identity."""

import re
from dataclasses import dataclass, field
from datetime import date, datetime
from hashlib import sha256
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit
from zoneinfo import ZoneInfo

import yaml

from .. import FIRST, LAST

CONFIG = Path(__file__).with_name("newspapers.yaml")
CONFIG_HASH = sha256(CONFIG.read_bytes()).hexdigest()
DEFAULT_PATH = r"^/\d{4}/\d{1,2}/\d{1,2}/[^/]+/?$"
ISSUE_DATE = re.compile(
    r"/((?:19|20)\d{2})[/-](\d{1,2})(?:[/-](\d{1,2})(?=/|$))?(?=/|$)"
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
    pilot: tuple[str, ...] = ()
    api_categories: dict[int, str] = field(default_factory=dict)
    editorial_index: dict = field(default_factory=dict)
    archive_search: dict[str, list[str]] = field(default_factory=dict)
    archive_months: dict[int, list[int]] = field(default_factory=dict)
    rendered_batch: int = 0
    path: str = DEFAULT_PATH
    sitemap: str = ""
    access: str = "full"
    reason: str = ""
    terms: str = ""
    personal: bool = False
    archive: str = ""
    month_checks_from: str = ""
    delay: float = 3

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
                if self.key == "utaustin"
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

    def metadata_allowed(self, target, kind):
        """Restrict even redirects to configured public indexes or a field-limited API."""
        part = urlsplit(target)
        if kind == "api" and self.api_categories:
            index = dict(parse_qsl(part.query)).get("page", "")
            return index.isdecimal() and target == api_url(self, int(index))
        if part.query or self.is_article(target):
            return False
        if kind == "listing":
            return any(
                re.fullmatch(
                    re.escape(path.rstrip("/")) + r"(?:/page/\d+)?/?", part.path
                )
                for path in self.sections
            )
        if kind == "issues":
            return self.layout == "crimson" and bool(
                re.fullmatch(r"/sitemap/\d{4}/?", part.path)
            )
        return kind == "sitemap" and bool(self.sitemap) and part.path == self.sitemap

    def alias(self, url: str) -> str:
        """Match archive migrations for comparison only. Never merge by title."""
        path = urlsplit(url).path.rstrip("/")
        if self.key == "cornell":
            path = re.sub(r"^/(\d{4})/(\d\d)/\d\d/", r"/article/\1/\2/", path)
        elif self.key == "ucdavis":
            path = re.sub(r"^/(\d{4})/0?(\d{1,2})/0?(\d{1,2})/", r"/\1/\2/\3/", path)
            # The Aggie's migrated slugs drop smart quotes and a trailing
            # left-to-right mark. Keep every other escape and the dated path.
            path = re.sub(
                r"[‘’“”]|%e2%80%9[89cd]|(?:\u200e|%e2%80%8e)$",
                "",
                path,
                flags=re.IGNORECASE,
            )
        return path


def load_sites() -> dict[str, Site]:
    data = yaml.safe_load(CONFIG.read_bytes())
    sites = {}
    for key, props in data["papers"].items():
        attrs = {**data["layouts"][props["layout"]], **props}
        attrs["pilot"] = tuple(attrs.get("pilot", []))
        site = Site(key=key, **attrs)
        if site.access not in {"inventory", "metadata", "full"} or (
            site.access == "full" and len(site.pilot) != 3
        ):
            raise ValueError(f"Invalid access or pilot for {key}")
        if not all(site.is_article(site.url(p)) for p in site.pilot):
            raise ValueError(f"Invalid pilot URL for {key}")
        if site.month_checks_from:
            date.fromisoformat(site.month_checks_from + "-01")
        if site.archive_search and (
            site.access != "full"
            or site.key not in {"ucsd", "swarthmore", "uoregon"}
            or not site.api_categories
            or any(
                column not in {"post_title", "post_content"}
                or not isinstance(phrases, list)
                or not all(isinstance(p, str) and p and '"' not in p for p in phrases)
                for column, phrases in site.archive_search.items()
            )
        ):
            raise ValueError(f"Invalid archive search for {key}")
        sites[key] = site
    return sites


def api_url(site, index):
    """WordPress discovery requests never ask for headlines, excerpts or bodies."""
    return (
        site.base
        + "/wp-json/wp/v2/posts?"
        + urlencode(
            {
                "categories": ",".join(map(str, site.api_categories)),
                "per_page": 100,
                "page": index,
                "orderby": "date",
                "order": "desc",
                "_fields": "link,date,modified_gmt,categories",
            }
        )
    )


SITES = load_sites()


def years(start=FIRST, end=LAST):
    if not FIRST <= start <= end <= LAST:
        raise ValueError(f"Years must satisfy {FIRST} <= start <= end <= {LAST}")
    return range(start, end + 1)
