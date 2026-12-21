"""Follow publisher pagination. Only links in a section's story list are evidence."""

import json
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from html import unescape
from urllib.parse import parse_qs, urlencode, urlsplit

from bs4 import BeautifulSoup
from defusedxml import ElementTree
from defusedxml.common import DefusedXmlException

from . import snworks_search as dated
from ..papers import sun_archive as sun
from ..parsing.article_extraction import LETTER_HEADING, Excluded, ParseError, parsed_date, text
from .publisher_client import Page
from ..config.newspaper_sites import Site, api_url, year_month_day
from ..storage.progress_store import LINK_NOFOLLOW, digest

PENN_LONG_SECTIONS = {
    "/section/columns",
    "/section/opinion-columns",
    "/section/guest-columns",
    "/section/staff-editorials",
}


@dataclass(frozen=True)
class Link:
    href: str
    section: str
    lastmod: str = ""
    kind: str = "article"
    published: str = ""
    exclusion: str = ""
    search_clock: str = ""
    headline_hash: str = ""
    # The headline as the listing shows it. Only the news desk stores it.
    title: str = ""


@dataclass
class Listing:
    links: list[Link] = field(default_factory=list)
    next_url: str = ""
    next_exclusion: str = ""
    terminal: str = ""
    inspected: int = 0
    expected: int | None = None
    next_page: int | None = None
    category_url: str = ""

    def fingerprint(self, site, page):
        return digest(
            "\n".join(sorted({site.url(link.href, page.url) for link in self.links}))
        )


def page_number(url, series):
    part = urlsplit(url)
    if part.path.rstrip("/") == series.rstrip("/"):
        value = parse_qs(part.query).get("page", ["1"])[0]
        return int(value) if value.isdecimal() else None
    m = re.fullmatch(re.escape(series.rstrip("/")) + r"/(?:page/)?(\d+)/?", part.path)
    return int(m[1]) if m else None


def nofollow(node):
    return any(word.casefold() == "nofollow" for word in node.get("rel", []))


CARD_DATES = {
    "uoregon": ".catlist-date .time-wrapper",
    "cornell": "span.dateline",
    "dartmouth": "span.dateline",
    "upenn": ".combo-line > span",
}


def card_date(site, node):
    """Only a single absolute date on this story's own card is evidence."""
    if site.key not in CARD_DATES or not (card := node.find_parent("article")):
        return ""
    dates = {
        date
        for el in card.select(CARD_DATES[site.key])
        if el.find_parent("article") is card
        and len(date := parsed_date(text(el), site)) == 10
    }
    return dates.pop() if len(dates) == 1 else ""


def penn_date_url(site, record):
    """Look up a relative dateline using the publisher's own headline."""
    if site.key != "upenn" or site.access != "full":
        raise ValueError("unexpected publisher dateline lookup")
    params = {"a": 1, "ty": "article", "o": "date", "s": f'"{record["title"]}"'}
    return site.url("/search?" + urlencode(params))


def penn_search_date(site, record, page):
    """The DP's search clock is UTC. Never use a creation date on its own."""
    if page.url != penn_date_url(site, record):
        raise ParseError("dateline search redirected")
    soup = BeautifulSoup(page.body, "lxml", from_encoding="utf-8")
    if page.forbids("nofollow", soup):
        raise ParseError("publisher nofollow directive")
    links = [
        a
        for a in soup.select("div.search-results > article > h4 > a[href]")
        if site.url(a["href"], page.url) == record["canonical_url"]
    ]
    if len(links) != 1 or text(links[0]) != record["title"] or nofollow(links[0]):
        raise ParseError("dateline search has no unique matching headline")
    raw = text(links[0].find_parent("article").select_one(":scope > .smaller > em"))
    return penn_clock(site, record, raw), raw


def penn_clock(site, record, raw):
    """Check the exact UTC display minute against the independent article clock."""
    evidence = json.loads(record["date_evidence"])
    try:
        clock = datetime.strptime(raw, "(%m/%d/%y %I:%M%p)").replace(tzinfo=UTC)
        created = datetime.fromisoformat(evidence["dateCreated"])
    except (TypeError, KeyError, ValueError) as exc:
        raise ParseError("unrecognized dateline clocks") from exc
    local_day = clock.astimezone(site.zone).date().isoformat()
    if (
        not created.tzinfo
        or clock != created.astimezone(UTC).replace(second=0, microsecond=0)
        or clock.date().isoformat() != local_day
        or not local_day.startswith(evidence.get("url") or "missing")
    ):
        raise ParseError("inconsistent dateline clocks")
    return local_day


def listing(site: Site, page: Page, series: str, index: int, label: str):
    soup = BeautifulSoup(page.body, "lxml", from_encoding="utf-8")
    if page.forbids("nofollow", soup):
        raise ParseError("publisher nofollow directive")
    result = Listing()
    numbers = []
    self_next = explicit_last = False
    first_controls = {}
    for a in soup.select("a[href], link[rel=next][href]"):
        href = site.url(a["href"], page.url)
        if not href:
            continue
        number = page_number(href, series)
        if number is not None:
            numbers.append(number)
            if (
                index == number == 1
                and site.layout == "snworks"
                and (bar := a.find_parent(class_="pagination"))
                and parse_qs(urlsplit(href).query).get("page") == ["1"]
            ):
                first_controls.setdefault((id(bar), href), set()).add(
                    text(a).casefold().strip(" «»‹›")
                )
            if (
                site.layout == "snworks"
                and number == index
                and text(a).casefold().startswith("last")
                and a.find_parent(class_="pagination")
            ):
                explicit_last = True
            if number == index + 1:
                if not result.next_url or not nofollow(a):
                    result.next_url = href
                    result.next_exclusion = LINK_NOFOLLOW if nofollow(a) else ""
            elif number <= index and (
                "next" in a.get("rel", [])
                or "next" in a.get("class", [])
                or text(a).lower().startswith("next")
            ):
                if number != index or not a.find_parent(class_="pagination"):
                    raise ParseError("repeated pagination link")
                self_next = True
    # The publisher sometimes points both Next and Last at the final page.
    # Single-page sections have nowhere to go back. Only treat these as
    # complete if the entire pager explicitly points to page one.
    single_page = any(
        labels == {"first", "previous", "1", "next", "last"}
        for labels in first_controls.values()
    )
    if self_next and not (
        explicit_last
        and max(numbers) == index
        and (single_page or (index > 1 and index - 1 in numbers))
    ):
        raise ParseError("repeated pagination link")
    if site.key == "upenn":
        # Penn's leading article grid has a second column of section stories.
        # It shares a positioning class with the separate news sidebar.
        for grid in soup.select(".row > .fixed-sidebar.col-md-6.order-lg-first"):
            if grid.parent.select_one(":scope > .order-lg-2 article"):
                grid["class"].remove("fixed-sidebar")
    for ignore in soup.select(
        "nav,footer,aside,.fixed-sidebar,.sidebar,.trending-row,.widget,.recommended,.related,.more-like-this"
    ):
        ignore.decompose()
    seen = {}
    for node in soup.select(site.listing):
        href = node["href"]
        url = site.url(href, page.url)
        if not url or not site.is_article(url):
            continue
        blocked = nofollow(node)
        if url in seen and (blocked or not seen[url].exclusion):
            continue
        section = label
        published = card_date(site, node)
        if site.layout == "aggie" and node.parent and node.parent.parent:
            section = (
                text(node.parent.parent.select_one('a[href^="/category/"]')) or label
            )
        if site.layout == "wordpress":
            container = node.find_parent("article")
            if container:
                for category in container.get("class", []):
                    if not category.startswith("category-"):
                        continue
                    section = next(
                        (
                            v
                            for k, v in site.sections.items()
                            if k.rstrip("/").endswith("/" + category[9:])
                        ),
                        section,
                    )
        exclusion = LINK_NOFOLLOW if blocked else ""
        if (
            site.key == "uoregon"
            and label == "Editor's Note"
            and "/ethos/" in urlsplit(url).path
            and not blocked
        ):
            exclusion = "Ethos magazine outside newspaper scope"
        seen[url] = Link(
            href,
            section,
            published=published,
            exclusion=exclusion,
            title=text(node),
        )
    result.links = list(seen.values())
    result.inspected = len(seen)
    if not result.links:
        raise ParseError("empty listing or changed article selectors")
    if (
        site.key == "upenn"
        and series in PENN_LONG_SECTIONS
        and result.next_url
        and parse_qs(urlsplit(page.url).query).get("per_page") == ["60"]
    ):
        params = parse_qs(urlsplit(result.next_url).query)
        if len(result.links) != 60 or params.get("per_page") != ["60"]:
            raise ParseError("Penn section changed page size")
    if result.next_exclusion:
        result.terminal = result.next_exclusion
    elif not result.next_url:
        if numbers and max(numbers) > index:
            raise ParseError("pagination skipped a page")
        if site.layout == "crimson":
            result.terminal = (
                "dynamic tag page; checked annual issue indexes separately"
            )
        elif single_page or (index > 1 and any(n == index - 1 for n in numbers)):
            result.terminal = "last linked page"
        else:
            result.terminal = "no pagination evidence"
            if (
                index == 1
                and site.access == "full"
                and site.layout in {"sno", "wordpress"}
            ):
                # Only follow the category record the publisher links from
                # this section. Some publishers disallow query parameters.
                endpoints = {
                    site.url(l["href"], page.url)
                    for l in soup.select(
                        'link[rel~="alternate"][type="application/json"][href]'
                    )
                    if not nofollow(l)
                }
                if len(endpoints) == 1:
                    url = endpoints.pop()
                    if re.fullmatch(
                        re.escape(site.base) + r"/wp-json/wp/v2/categories/\d+", url
                    ):
                        result.category_url = url
    return result


def confirm_category_total(store, site, row, page):
    """A one-page listing needs independent evidence of its full length."""
    parent = store.lookup(site.key, row["series"])
    try:
        category = json.loads(page.body)
    except (ValueError, TypeError) as exc:
        raise ParseError("unreadable category total") from exc
    if (
        site.access != "full"
        or page.forbids("noarchive")
        or not parent
        or parent["kind"] != "listing"
        or parent["page"] != 1
        or parent["status"] != "done"
        or not parent["reason"].endswith("no pagination evidence")
        or page.url != row["url"]
        or not isinstance(category, dict)
        or type(category.get("id")) is not int
        or page.url != site.base + f"/wp-json/wp/v2/categories/{category['id']}"
        or category.get("taxonomy") != "category"
        or category.get("link") != parent["url"]
        or not isinstance(category.get("name"), str)
        or unescape(category["name"]).casefold() != parent["section"].casefold()
        or type(category.get("count")) is not int
        or category["count"] < 1
    ):
        raise ParseError("category total does not identify the original section")
    links = store.db.execute(
        """SELECT DISTINCT d.url FROM discoveries d JOIN urls u USING(school,url)
           WHERE d.school=? AND d.parent=? AND u.kind='article' ORDER BY d.url""",
        (site.key, parent["final_url"] or parent["url"]),
    ).fetchall()
    if (
        len(links) != category["count"]
        or digest("\n".join(t[0] for t in links)) != parent["fingerprint"]
    ):
        raise ParseError("category total disagrees with the current listing")
    reason = f"publisher category total matches the listing ({len(links)})"
    store.db.execute(
        "UPDATE urls SET reason=replace(reason,'no pagination evidence',?) WHERE id=?",
        (reason, parent["id"]),
    )
    store.db.execute(
        "DELETE FROM notes WHERE school=? AND url=? AND category='pagination' AND detail='no pagination evidence'",
        (site.key, parent["url"]),
    )
    store.note(
        site.key,
        "category count",
        parent["url"],
        f"{reason}. {page.url} SHA-256 {digest(page.body)}",
    )
    store.db.execute(
        "UPDATE urls SET status='done',reason=? WHERE id=?", (reason, row["id"])
    )
    return "done"


def wordpress(site, page, index):
    try:
        entries = json.loads(page.body)
        total = int(page.headers.get("x-wp-totalpages", "0"))
    except (ValueError, TypeError, UnicodeError) as exc:
        raise ParseError("invalid WordPress response") from exc
    if not isinstance(entries, list) or not entries:
        raise ParseError("unexpected empty API page")
    result = Listing(inspected=len(entries))
    for row in entries:
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("link"), str)
            or not row["link"]
            or not isinstance(row.get("categories"), list)
            or not all(isinstance(c, int) for c in row["categories"])
        ):
            raise ParseError("changed WordPress link schema")
        sections = [
            site.api_categories[k]
            for k in row.get("categories", [])
            if k in site.api_categories
        ]
        if not sections:
            raise ParseError("missing opinion category in API")
        modified = row.get("modified_gmt") or ""
        if not isinstance(modified, str):
            raise ParseError("changed WordPress date schema")
        link = row["link"]
        result.links.append(
            Link(
                link,
                sections[-1],
                modified + "Z" if modified else "",
                published=parsed_date(row.get("date"), site),
                exclusion=""
                if site.is_article(link)
                else "unrecognized WordPress permalink",
            )
        )
    if all(link.exclusion for link in result.links):
        raise ParseError("changed WordPress link schema")
    if total > index or (not total and len(entries) == 100):
        result.next_url = api_url(site, index + 1)
    else:
        result.terminal = "last API page" if total else "API total unavailable"
    return result


def archive_queries(site):
    """Metadata-only searches for articles filed outside the opinion section."""
    if site.access != "full" or not site.archive_search:
        return {}
    queries = {
        f"{field}/{phrase}": {"search": f'"{phrase}"', "search_columns[]": field}
        for field, phrases in site.archive_search.items()
        for phrase in phrases
    }
    if site.key == "ucsd":
        # In these issues even roundtables with signed opinion editors are
        # filed under News. The migration left titles without a section prefix.
        queries["2010 migration"] = {"before": "2010-09-01T00:00:00"}
        # The later migration also left full issues under the default category.
        # Identical publication clocks make date-based pagination unreliable.
        queries["uncategorized"] = {"categories": 1, "orderby": "id", "order": "desc"}
    if site.key == "uoregon":
        # The old archives and Uncategorized tags can be the only remaining
        # categories, even on explicit editorial board statements.
        # Many migrated posts have identical timestamps. The date-sorted
        # archive repeated 38 results at page boundaries during the pilot.
        queries["archives"] = {"categories": 53, "orderby": "id", "order": "desc"}
        queries["uncategorized"] = {"categories": 1}
        queries["opinion categories"] = {
            "categories": ",".join(map(str, site.api_categories)),
            "orderby": "id",
            "order": "desc",
        }
    return queries


def archive_query_url(site, series, index=1):
    params = archive_queries(site).get(series)
    if not params or index < 1:
        raise ValueError("unsupported archive search")
    params.update(
        {
            "per_page": 100,
            "page": index,
            "_fields": "link,date,categories,modified_gmt"
            + (",title" if isinstance(params.get("categories"), int) else ""),
            "after": "2009-12-31T23:59:59",
        }
    )
    params.setdefault("before", "2027-01-01T00:00:00")
    return f"{site.base}/wp-json/wp/v2/posts?{urlencode(params)}"


def emerald_search_exclusion(row, category, url, sections):
    """Inspect every unclassified post and labeled leads filed under other desks."""
    if "/ethos/" in urlsplit(url).path:
        return "Ethos magazine outside newspaper scope"
    if "/promotedposts/" in urlsplit(url).path:
        return "promotional post outside newspaper opinion"
    if not category:
        return ""
    if isinstance(category, str):
        if not sections:
            raise ParseError("post missing requested opinion category")
        return ""
    title = row.get("title")
    if (
        category not in row["categories"]
        or not isinstance(title, dict)
        or not isinstance(title.get("rendered"), str)
    ):
        raise ParseError("archive category or heading changed")
    if sections or not set(row["categories"]) - {1, 53}:
        return ""
    heading = unescape(title["rendered"]).strip()
    if not heading or re.search(
        r"^(?:opinion|commentary|editorial|guest (?:viewpoint|commentary|column|opinion)|"
        r"op[- ]?ed|our stance|letters? (?:from|to) the editors?|mailbag|blrbs)\b"
        r"|\bopen letter\b",
        heading,
        re.IGNORECASE,
    ):
        return ""
    return sun.NO_EVIDENCE


def archive_query(site, page, series, index):
    if page.url != archive_query_url(site, series, index):
        raise ParseError("archive search redirected")
    try:
        rows = json.loads(page.body)
        total = int(page.headers.get("x-wp-total", ""))
        pages = int(page.headers.get("x-wp-totalpages", ""))
    except (ValueError, TypeError) as exc:
        raise ParseError("invalid archive search results") from exc
    offset = (index - 1) * 100
    if (
        not isinstance(rows, list)
        or not rows
        or total > 5000
        or pages != (total + 99) // 100
        or len(rows) != min(total - offset, 100)
    ):
        raise ParseError("empty or incomplete archive search")
    result = Listing(inspected=len(rows))
    params = archive_queries(site)[series]
    category = params.get("categories")
    if category:
        result.expected = total
    preceding_id = None
    seen = set()
    for row in rows:
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("link"), str)
            or not site.is_article(row["link"])
            or not isinstance(row.get("date"), str)
            or not isinstance(row.get("modified_gmt"), str)
            or not isinstance(row.get("categories"), list)
            or not all(type(x) is int and x > 0 for x in row["categories"])
        ):
            raise ParseError("changed archive search schema")
        url = site.url(row["link"])
        if site.key == "uoregon" and params.get("orderby") == "id":
            prefix = urlsplit(url).path.split("/")[1]
            if not re.fullmatch("[1-9][0-9]{2,18}", prefix):
                raise ParseError("unrecognized archive post ID")
            post_id = int(prefix)
            if preceding_id is not None and post_id >= preceding_id:
                raise ParseError("archive post IDs are not descending")
            preceding_id = post_id
        date = parsed_date(row["date"], site)
        until = "2010-09-01" if series == "2010 migration" else "2027-01-01"
        if (
            url in seen
            or len(date) != 10
            or not "2010-01-01" <= date < until
            or (site.key != "uoregon" and date != year_month_day(url))
        ):
            raise ParseError("inconsistent archive search results")
        seen.add(url)
        categories = row["categories"]
        if site.key == "ucsd" and category and category not in categories:
            raise ParseError("wrong Guardian archive category")
        sections = [
            site.api_categories[c] for c in categories if c in site.api_categories
        ]
        # Even an exact phrase match may be a news story quoting an editorial.
        # Keep the link for reconciliation, and require the actual page to qualify.
        result.links.append(
            Link(
                row["link"],
                sections[-1] if sections else "Archive search",
                row["modified_gmt"] + "Z" if row["modified_gmt"] else "",
                published=date if site.key == "uoregon" else "",
                exclusion=emerald_search_exclusion(row, category, url, sections)
                if site.key == "uoregon"
                else "",
            )
        )
    if pages > index:
        result.next_url = archive_query_url(site, series, index + 1)
    else:
        result.terminal = "archive search complete"
    return result


def editorial_index_url(site, index, kind):
    """Targeted WordPress metadata for migrated posts outside Opinion."""
    if site.access != "full" or not site.editorial_index:
        raise ValueError("no editorial index for this publisher")
    params = {}
    if site.key == "swarthmore":
        params["categories"] = 1
    elif site.key == "ucsantacruz":
        params["author"] = site.editorial_index["author"]
    else:
        raise ValueError("unsupported editorial index")
    if kind == "editorial_signature" and site.key == "swarthmore" and index == 1:
        # This is a small closed response. A larger response must be reviewed.
        params.update(
            {"search": '"editorial board"', "search_columns[]": "post_content"}
        )
        fields = "link,title,date,categories,modified_gmt"
    elif kind == "editorial_index":
        fields = "link,author,tags,title,date,categories,modified_gmt"
    else:
        raise ValueError("unsupported editorial search")
    params["per_page"] = 100
    if kind == "editorial_index":
        params["page"] = index
    params.update({"after": "2009-12-31T23:59:59", "_fields": fields})
    return site.base + "/wp-json/wp/v2/posts?" + urlencode(params)


def editorial_candidate(site, row, kind):
    categories = set(row["categories"])
    config = site.editorial_index
    if site.key == "ucsantacruz":
        return row["author"] == config["author"] and categories.issubset(
            config["categories"]
        )
    if categories != {1}:
        return False
    title = unescape(row["title"]["rendered"]).strip()
    if kind == "editorial_signature":
        return not re.search(r"\bmission statement\b", title, re.IGNORECASE)
    # A matching tag or account only proposes candidates. Each page still
    # has to qualify independently under the sitemap classification rules.
    return (
        bool(set(row["tags"]).intersection(config["tags"]))
        or bool(LETTER_HEADING.match(title))
        or bool(
            re.search(
                r"\bletter (?:to the (?:student body|campus|college community))\b",
                title,
                re.IGNORECASE,
            )
        )
        or "-letter-from-" in urlsplit(row["link"]).path
        or (
            row["author"] == config["author"]
            and bool(
                re.match(
                    r"^(?:call(?:ing)? (?:for|on)|we (?:urge|call|believe|support|demand|stand)|commentary on)\b",
                    title,
                    re.IGNORECASE,
                )
            )
        )
    )


def editorial_index(site, page, index, kind):
    if page.url != editorial_index_url(site, index, kind):
        raise ParseError("editorial index redirected")
    try:
        rows = json.loads(page.body)
        total = int(page.headers.get("x-wp-total", ""))
    except (ValueError, TypeError) as exc:
        raise ParseError("invalid editorial index") from exc
    remaining = total - (index - 1) * 100
    if (
        not isinstance(rows, list)
        or not rows
        or len(rows) != min(100, remaining)
        or (kind == "editorial_signature" and total > 100)
    ):
        raise ParseError("incomplete editorial index")
    result = Listing(inspected=len(rows))
    for row in rows:
        if not (
            isinstance(row, dict)
            and isinstance(row.get("link"), str)
            and site.is_article(row["link"])
            and isinstance(row.get("categories"), list)
            and all(isinstance(c, int) for c in row["categories"])
            and isinstance(row.get("title"), dict)
            and isinstance(row["title"].get("rendered"), str)
            and isinstance(row.get("modified_gmt"), str)
            and (
                kind == "editorial_signature"
                or (
                    isinstance(row.get("author"), int)
                    and isinstance(row.get("tags"), list)
                    and all(isinstance(t, int) for t in row["tags"])
                )
            )
        ):
            raise ParseError("changed editorial index schema")
        if editorial_candidate(site, row, kind):
            result.links.append(
                Link(row["link"], site.section, row["modified_gmt"] + "Z")
            )
    if remaining > 100:
        result.next_url = editorial_index_url(site, index + 1, kind)
    else:
        result.terminal = "editorial index checked"
    return result


def letter_index_url(site, index):
    """Supplement the incomplete category index with title-only metadata."""
    if site.key != "ucsantacruz" or site.access != "full":
        raise ValueError("no letter index for this publisher")
    return (
        site.base
        + "/wp-json/wp/v2/posts?"
        + urlencode(
            {
                "search": "letter",
                "search_columns[]": "post_title",
                "per_page": 100,
                "page": index,
                "after": "2009-12-31T23:59:59",
                "_fields": "link,title,modified_gmt",
            }
        )
    )


def letters(site, page, index):
    if page.url != letter_index_url(site, index):
        raise ParseError("letter index redirected")
    try:
        rows = json.loads(page.body)
        total = int(page.headers.get("x-wp-totalpages", "0"))
    except (ValueError, TypeError) as exc:
        raise ParseError("invalid letter index") from exc
    if not isinstance(rows, list) or not rows or total < index:
        raise ParseError("empty or incomplete letter index")
    result = Listing(inspected=len(rows))
    for row in rows:
        if not (
            isinstance(row, dict)
            and isinstance(row.get("title"), dict)
            and isinstance(row["title"].get("rendered"), str)
            and isinstance(row.get("link"), str)
            and site.is_article(row["link"])
            and isinstance(row.get("modified_gmt"), str)
        ):
            raise ParseError("changed letter index schema")
        if LETTER_HEADING.match(unescape(row["title"]["rendered"]).strip()):
            # Do not extend the coverage of category-based month checks.
            result.links.append(
                Link(row["link"], site.section, row["modified_gmt"] + "Z")
            )
    if total > index:
        result.next_url = letter_index_url(site, index + 1)
    else:
        result.terminal = "last letter index page"
    return result


MIGRATED_PHRASES = (
    "This editorial",
    "this column",
    "my column",
    "we at City on a Hill Press",
    "we at CHP",
    "City on a Hill Press believes",
    "City on a Hill Press supports",
    "City on a Hill Press urges",
    "City on a Hill Press wants",
    "City on a Hill Press would like",
    "City on a Hill Press applauds",
)


def migrated_index_url(site, phrase):
    if (
        site.key != "ucsantacruz"
        or site.access != "full"
        or phrase not in MIGRATED_PHRASES
    ):
        raise ValueError("unsupported archive discovery query")
    return (
        site.base
        + "/wp-json/wp/v2/posts?"
        + urlencode(
            {
                "search": f'"{phrase}"',
                "search_columns[]": "post_content",
                "after": "2009-12-31T23:59:59",
                "before": f"{site.month_checks_from}-01T00:00:00",
                "per_page": 100,
                "_fields": "link,date,categories,modified_gmt",
            }
        )
    )


def migrated_index(site, page, phrase):
    """Small closed historical indexes. The hit itself is never sufficient evidence."""
    if page.url != migrated_index_url(site, phrase):
        raise ParseError("migrated post index redirected")
    try:
        rows = json.loads(page.body)
        total = int(page.headers.get("x-wp-total", ""))
    except (ValueError, TypeError) as exc:
        raise ParseError("invalid migrated post index") from exc
    if not isinstance(rows, list) or not rows or total != len(rows):
        raise ParseError("empty or incomplete migrated post index")
    result = Listing(inspected=total, terminal="migrated post index checked")
    for row in rows:
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("link"), str)
            or not site.is_article(row["link"])
            or not isinstance(row.get("modified_gmt"), str)
            or not "2010-01" <= year_month_day(row["link"])[:7] < site.month_checks_from
        ):
            raise ParseError("changed migrated post index schema")
        result.links.append(Link(row["link"], site.section, row["modified_gmt"] + "Z"))
    return result


def sitemap(site, page):
    if page.forbids("nofollow"):
        raise ParseError("publisher nofollow directive")
    try:
        root = ElementTree.fromstring(page.body)
    except (ElementTree.ParseError, DefusedXmlException, ValueError) as exc:
        raise ParseError("invalid XML sitemap") from exc
    result = Listing(terminal="sitemap processed")
    is_index = root.tag.split("}")[-1] == "sitemapindex"
    if not is_index and root.tag.split("}")[-1] != "urlset":
        raise ParseError("unknown sitemap format")
    namespace = root.tag.rpartition("}")[0]
    for entry in root:
        # Only a direct, sitemap-namespace loc identifies the entry. Nested
        # image:loc and video:loc are media URLs, sometimes on other hosts.
        fields = {}
        for e in entry:
            prefix, _, key = e.tag.rpartition("}")
            if prefix == namespace and e.text and e.text.strip():
                fields[key] = e.text.strip()
        for e in entry.iter():
            key = e.tag.split("}")[-1]
            if key in {"keywords", "genres"} and e.text:
                fields[key] = e.text.strip()
        url = site.url(fields.get("loc", ""))
        if not url:
            continue
        result.inspected += 1
        if is_index:
            if site.key in {"ucsd", "utaustin", "uoregon"}:
                if re.fullmatch(
                    r"/(?:wp-sitemap-posts-post-\d+|post-sitemap\d*)\.xml",
                    urlsplit(url).path,
                ):
                    result.links.append(Link(url, site.section, kind="sitemap"))
                continue
            if re.search(
                r"(?:post|opinion|article|news)[-\w]*\.xml$",
                urlsplit(url).path,
                re.IGNORECASE,
            ):
                result.links.append(Link(url, site.section, kind="sitemap"))
        elif site.is_article(url):
            # Site-wide sitemaps are not opinion listings. Slugs are candidates
            # only. Require positive section evidence when extracting them.
            signal = " ".join(
                [
                    urlsplit(url).path,
                    fields.get("keywords", ""),
                    fields.get("genres", ""),
                ]
            )
            additional_format = site.key in {
                "ucsd",
                "utaustin",
                "uoregon",
            } and re.search(
                r"(?:^|/)(?:viewpoints?|letters?-to-(?:our-|the-)?editors?|"
                r"dear-editors?|guest-commentary|quick-takes|firing-lines?|30-column)(?:[-/]|$)",
                urlsplit(url).path,
                re.IGNORECASE,
            )
            if additional_format or re.search(
                r"(?:^|[/ ,_-])(?:opinions?|editorials?|op-eds?|guest-columns?|open-letters?|letters?-(?:to|from)-the-editors?)(?:$|[/ ,_-])",
                signal,
                re.IGNORECASE,
            ):
                label = (
                    "Archive search"
                    if site.key in {"ucsd", "uoregon", "utaustin"}
                    else site.section
                )
                result.links.append(Link(url, label, fields.get("lastmod", "")))
    if not result.inspected or (is_index and not result.links):
        raise ParseError("sitemap contains no recognized entries")
    return result


def crimson_issues(site, page):
    # The public annual HTML index embeds the same issue links displayed by
    # its date picker. Keep only article URLs with an explicit Opinion section.
    source = page.body.decode("utf-8", "replace")
    if page.forbids("nofollow", BeautifulSoup(source, "lxml")):
        raise ParseError("publisher nofollow directive")
    result = Listing(terminal="annual issue index")
    parts = re.split(r'url:"(?=/(?:article|column|flyby|image|gallery)/)', source)
    result.inspected = len(parts) - 1
    for part in parts[1:]:
        href = part.partition('"')[0]
        if site.is_article(href) and re.search(r'section:\{name:"Opinion"\}', part):
            result.links.append(Link(href, "Opinion"))
    if not result.links:
        raise ParseError("annual index missing opinion section")
    return result


def texan_opinions(site, page):
    """Follow the Opinion panel alone in a multi-section slideshow directory."""
    if site.key != "utaustin" or b"sno-format-slideshow" not in page.body:
        return None
    soup = BeautifulSoup(page.body, "lxml", from_encoding="utf-8")
    headings = soup.select(
        "main .sno-format-slideshow .segment-overlay > .segment-heading"
    )
    if not any(text(h) in {"Sports", "News", "Life&Arts"} for h in headings):
        return None
    panels = [h.parent for h in headings if text(h) in {"Opinion", "Opinión"}]
    if not panels:
        return None
    if page.forbids("nofollow", soup):
        raise ParseError("publisher nofollow directive")
    links = list(
        dict.fromkeys(
            site.url(a["href"], page.url)
            for panel in panels
            for a in panel.select(".segment-body .sno-collection a[href]")
            if not nofollow(a) and site.is_article(site.url(a["href"], page.url))
        )
    )
    if not links:
        raise ParseError("special edition has no recognized opinion links")
    return links


def penn_column_intro(para):
    return re.fullmatch(
        r"This landing page\b.{0,460}\binclude (?:new )?Opinion staff and guest columns\.",
        text(para),
        re.IGNORECASE,
    )


def penn_grid_intro(soup, site, paragraphs):
    if len(paragraphs) == 2:
        headline = text(soup.select_one(site.title))
        opening, closing = map(text, paragraphs)
        return (
            re.match(r"Back to School \d{4}: DP Opinion perspectives\b", headline)
            and "Columnists at The Daily Pennsylvanian" in opening
            and closing == "Read their perspectives below:"
        ) or (
            re.match(r"The Graduation Issue \d{4}: Columns from\b", headline)
            and "have written senior columns" in opening
            and closing.startswith("Senior columns cover ")
            and closing.endswith("reading through their columns here:")
        )
    if len(paragraphs) == 1:
        intro = text(paragraphs[0])
        return (
            text(soup.select_one(site.title)).startswith("Reactions from DP Opinion:")
            and re.search(
                r"Opinion department.{0,200}updating this page.{0,90}commentary",
                intro,
                re.IGNORECASE,
            )
        ) or re.search(
            r"The Daily Pennsylvanian to publish several guest columns\b.{0,100}"
            r"updating this page.{0,120}with new commentary and perspectives\.$",
            intro,
            re.IGNORECASE,
        )
    # Some grids group the contributions under a series of date ranges.
    return (
        len(paragraphs) >= 3
        and text(paragraphs[0]).endswith(
            "The Daily Pennsylvanian to share their thoughts and perspectives."
        )
        and penn_column_intro(paragraphs[1])
        and all(
            re.fullmatch(
                r"From [A-Z][a-z]+\.? \d{1,2} to [A-Z][a-z]+\.? \d{1,2}:", text(p)
            )
            for p in paragraphs[2:]
        )
    )


# The Daily Pennsylvanian lists its email newsletters (Daybreak, the earlier
# "newsletter", and Voices of Penn) as dated article URLs that redirect to
# Mailchimp or load without article text.
PENN_NEWSLETTER_PATH = (
    r"/article/\d{4}/\d{2}/(?:daily-penn-(?:daybreak|newsletter|voices-of-penn)"
    r"|voices-of-penn)-[a-z]+-\d{1,2}(?:-\d{4})?/?"
)
PENN_NEWSLETTER_TARGETS = (
    r"https://us2\.campaign-archive\.com/\?u=[a-f0-9]{25}&id=[a-f0-9]{10}",
    r"https://mailchi\.mp/thedp/[a-z0-9-]+",
    r"https://us2\.admin\.mailchimp\.com/campaigns/[\w/-]+\?id=\d+",
)


def penn_newsletter(site, row, code, redirects):
    """Recognize the publisher's dated newsletter route without following it."""
    if not (
        site.key == "upenn"
        and row["kind"] == "article"
        and re.fullmatch(PENN_NEWSLETTER_PATH, urlsplit(row["url"]).path)
    ):
        return False
    if not redirects:
        # The page loads on the site but holds no article text.
        return code == 200
    return (
        code in {301, 302, 303, 307, 308}
        and len(redirects) == 1
        and any(re.fullmatch(target, redirects[0]) for target in PENN_NEWSLETTER_TARGETS)
    )


def penn_opinion_edition(site, page):
    """A mixed special edition has one group of cards per desk."""
    if site.key != "upenn" or not urlsplit(page.url).path.startswith(
        "/special-edition/"
    ):
        return None
    soup = BeautifulSoup(page.body, "lxml", from_encoding="utf-8")
    blocks = [
        block
        for block in soup.select(".container-max")
        if [text(h).casefold() for h in block.select(".section-title")] == ["opinion"]
    ]
    if not blocks:
        return None
    if page.forbids("nofollow", soup):
        raise ParseError("publisher nofollow directive")
    links = list(
        dict.fromkeys(
            url
            for block in blocks
            for a in block.select("a[href]")
            if not nofollow(a)
            and (url := site.url(a["href"], page.url))
            and site.is_article(url)
        )
    )
    if not links:
        raise ParseError("special edition contains no opinion links")
    return links


def penn_columns(site, page):
    """Some article URLs redirect to a special edition linking individual columns."""
    if site.key != "upenn":
        return None
    edition = urlsplit(page.url).path.startswith("/special-edition/")
    if not edition and not re.search(
        rb"updating this page|this landing page|read their perspectives below|have written senior columns",
        page.body,
        re.IGNORECASE,
    ):
        return None
    soup = BeautifulSoup(page.body, "lxml", from_encoding="utf-8")
    if edition:
        senior = re.search(
            r"\bsenior columns\b",
            text(soup.select_one("h1, .section-title")),
            re.IGNORECASE,
        )
        columns = any(
            penn_column_intro(intro)
            for intro in soup.select(".text-content > article p")
        )
        if not (senior or columns):
            return None
        selector = ".text-content article a[href]"
    else:
        # A few dated posts consist only of an introduction and a grid of
        # columns. Do not count the introduction as an additional opinion.
        node = soup.select_one("article.full-article .article-content")
        if not node:
            return None
        prose = node.select(":scope > p, :scope > h3")
        if not penn_grid_intro(soup, site, [p for p in prose if text(p)]):
            return None
        selector = "article.full-article .article-content > .embed .wrapper a[href]"
        if len(soup.select(selector)) < 2 or any(
            not p.find_parent(class_="newsletter-box")
            for p in node.select("p,blockquote,h2,h3")
            if (p.parent is not node or p.name not in {"p", "h3"}) and text(p)
        ):
            return None
    if page.forbids("nofollow", soup):
        if not edition:
            raise Excluded("column index with publisher nofollow directive")
        raise ParseError("publisher nofollow directive")
    links = list(
        dict.fromkeys(
            site.url(a["href"], page.url)
            for a in soup.select(selector)
            if not nofollow(a) and site.is_article(site.url(a["href"], page.url))
        )
    )
    if not links:
        raise ParseError("column index contains no article links")
    return links


def aggie_edition(site, page):
    """A dated opinion link can be the introduction to an undated issue index."""
    if site.key != "ucdavis" or not (
        match := re.search(r"/senior-issue-(\d{4})/?$", urlsplit(page.url).path)
    ):
        return ""
    year = match[1]
    soup = BeautifulSoup(page.body, "lxml", from_encoding="utf-8")
    if text(soup.select_one(site.title)) != f"Senior Issue {year}":
        return ""
    for a in soup.select("article a[href]"):
        if (
            text(a) == f"Read Senior Issue {year}"
            and (target := site.url(a["href"], page.url))
            and urlsplit(target).path.rstrip("/") == f"/senior-issue-{year}"
        ):
            if nofollow(a) or page.forbids("nofollow", soup):
                raise ParseError("publisher nofollow directive")
            return target
    return ""


def aggie_essays(site, page):
    soup = BeautifulSoup(page.body, "lxml", from_encoding="utf-8")
    if page.forbids("nofollow", soup):
        raise ParseError("publisher nofollow directive")
    year = re.fullmatch(r"/senior-issue-(\d{4})/?", urlsplit(page.url).path)
    if (
        site.key != "ucdavis"
        or not year
        or text(soup.select_one("main h1"))
        != f"The California Aggie: Senior Issue {year[1]}"
    ):
        raise ParseError("unrecognized special edition")
    items = [
        Link(a["href"], "Senior Issue", exclusion=LINK_NOFOLLOW if nofollow(a) else "")
        for a in soup.select("main h2 a[href]")
        if (url := site.url(a["href"], page.url))
        and site.is_article(url)
        and year_month_day(url)[:4] == year[1]
    ]
    if not items:
        raise ParseError("special edition contains no essays")
    return Listing(items, terminal="special edition index", inspected=len(items))


def sun_archive(site, page, month, index):
    """Read the original Cornell queue using the shared dated search parser."""
    if site.key != "cornell":
        raise ParseError("unexpected archive search URL")
    return dated_archive(site, page, month, index)


def dated_archive(site, page, month, index):
    """Enumerate a dated campus newspaper search across all desks.

    The pager sends begin/end instead of the form's ts/te and loses the
    search. Keep the submitted form and copy only the verified page number.
    The last page still links to an out-of-range Next page.
    """
    if index < 1:
        raise ParseError("invalid archive search page")
    size = 60 if page.url.endswith("&per_page=60") else 20
    if (
        site.key not in dated.KINDS
        or site.access != "full"
        or not re.fullmatch(r"[0-9]{4}-[0-9]{2}", month)
        or month not in dated.periods(site, int(month[:4]))
        or (site.key != "cornell" and size != 60)
        or page.url != dated.search_url(site, month, index, size=size)
    ):
        raise ParseError("unexpected archive search URL")
    soup = BeautifulSoup(page.body, "lxml", from_encoding="utf-8")
    if page.forbids("nofollow", soup):
        raise ParseError("publisher nofollow directive")
    panel = soup.select_one("div.search-results")
    if not panel:
        raise ParseError("missing archive search results")
    count = re.match(
        r"^([\d,]+) items? found for your search\b", text(panel.select_one("p.copy"))
    )
    if not count:
        raise ParseError("archive search lost its result count")
    total = int(count[1].replace(",", ""))
    if total >= 1000:
        raise ParseError("archive search reached the publisher result cap")
    cards = panel.select(":scope > article")
    if not total and not cards and index == 1:
        return Listing(terminal="no indexed results")
    last = (total + size - 1) // size
    active = {text(el) for el in panel.select(".pagination .active")}
    if (
        not 1 <= index <= last
        or active != {str(index)}
        or len(cards) != min(total - (index - 1) * size, size)
    ):
        raise ParseError("inconsistent archive search pagination")
    start, end = sun.search_range(month)
    begin_field, end_field = start, end
    if site.key == "dartmouth":
        begin_field, end_field = start.replace("-", ""), end.replace("-", "")
    result = Listing(inspected=len(cards), expected=total)
    verified = set()
    for a in panel.select(".pagination a[href]"):
        name = text(a).split(" ")[0]
        if name not in {"Last", "Next"} or (name == "Next" and index == last):
            continue
        target = urlsplit(site.url(a["href"], page.url))
        expected = {
            "type": ["article"],
            "order": ["date"],
            "direction": ["desc"],
            "begin": [begin_field],
            "end": [end_field],
            "per_page": [str(size)],
            "page": [str(last if name == "Last" else index + 1)],
        }
        if (
            target.path != "/search"
            or parse_qs(target.query, keep_blank_values=True) != expected
        ):
            raise ParseError("archive search changed date scope or page")
        verified.add(name)
        if name == "Next":
            # Resume older 20-result searches without a skipped or repeated
            # offset. Check the actual page's pager before increasing its size.
            offset = index * size
            width = 60 if offset % 60 == 0 else size
            result.next_page = offset // width + 1
            result.next_url = dated.search_url(
                site, month, result.next_page, size=width
            )
            if nofollow(a):
                result.next_exclusion = LINK_NOFOLLOW
    if "Last" not in verified or (index < last and "Next" not in verified):
        raise ParseError("archive search missing navigation")
    result.terminal = f"Archive total {total}."
    if index == last:
        result.terminal += " Last linked page."
    seen = set()
    for card in cards:
        headline = card.select_one(":scope > h4 > a[href]")
        href = site.url(headline["href"], page.url) if headline else ""
        clock = text(card.select_one(":scope > .smaller > em"))
        when = parsed_date(clock, site)
        if (
            not site.is_article(href)
            or not text(headline)
            or href in seen
            or len(when) != 10
            or not start <= when < end
        ):
            raise ParseError("invalid, repeated or misdated archive result")
        seen.add(href)
        body = "\n".join(p.get_text() for p in card.select(":scope > p")).strip()
        # Some search cards have no excerpt, even for complete typed pieces.
        # In those cases inspect the article itself. Never export listing text.
        reason = ""
        if nofollow(headline):
            reason = LINK_NOFOLLOW
        elif not dated.candidate(site, text(headline), body):
            reason = sun.NO_EVIDENCE
        # Search timestamps can differ from the publication dateline by a day.
        verify_clock = site.key == "upenn" and not reason
        result.links.append(
            Link(
                headline["href"],
                sun.SEARCH_LABEL,
                exclusion=reason,
                search_clock=clock if verify_clock else "",
                headline_hash=digest(text(headline)) if verify_clock else "",
            )
        )
    return result


def discover(site: Site, page: Page, row, start):
    if page.forbids("nofollow"):
        raise ParseError("publisher nofollow directive")
    kind = row["kind"]
    if kind == "sun_archive":
        return sun_archive(site, page, row["series"], row["page"])
    if kind == "dated_search":
        return dated_archive(site, page, row["series"], row["page"])
    if kind == "sitemap":
        return sitemap(site, page)
    if kind == "issues":
        return crimson_issues(site, page)
    if kind == "senior_issue":
        return aggie_essays(site, page)
    if kind == "migrated":
        return migrated_index(site, page, row["series"])
    if kind == "archive_query":
        return archive_query(site, page, row["series"], row["page"])
    if kind in {"editorial_index", "editorial_signature"}:
        return editorial_index(site, page, row["page"], kind)
    if kind == "letters":
        result = letters(site, page, row["page"])
    elif kind in {"api", "month"}:
        result = wordpress(site, page, row["page"])
    else:
        result = listing(site, page, row["series"], row["page"], row["section"])
    dates = [link.published or year_month_day(link.href) for link in result.links]
    if dates and all(d and int(d[:4]) < start for d in dates):
        result.next_url = ""
        result.terminal = "past requested start"
    if row["page"] >= 3000 and result.next_url:
        raise ParseError("pagination exceeds safety limit")
    return result
