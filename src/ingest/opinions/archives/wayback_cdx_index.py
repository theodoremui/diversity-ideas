"""Read bounded Wayback CDX results for the Emerald's historical opinion desk."""

import json
import re
from datetime import datetime
from urllib.parse import urlencode

from ..parsing.article_extraction import ParseError
from ..collect.publisher_client import FetchError

KIND = "web_catalog"
FIELDS = ["timestamp", "original", "mimetype", "statuscode", "digest"]
LIMIT = 1800
YEARS = (2012, 2013, 2014)
ROOT = "https://web.archive.org/cdx/search/cdx?"


def request(year):
    if year not in YEARS:
        raise ValueError("unreviewed archive index year")
    return ROOT + urlencode(
        [
            ("url", "dailyemerald.com/section/opinion*"),
            ("from", year),
            ("to", year),
            ("filter", "statuscode:200"),
            ("filter", "mimetype:text/html"),
            ("output", "json"),
            ("fl", ",".join(FIELDS)),
            ("limit", LIMIT),
        ]
    )


REQUESTS = {request(year): year for year in YEARS}


def entries(page, url):
    """Validate every row before returning section links to the scheduler."""
    if url not in REQUESTS or page.status != 200 or page.url != url or page.redirects:
        raise ParseError("unexpected capture catalog response")
    if page.forbids("noarchive") or page.forbids("nofollow"):
        raise FetchError("capture catalog directives prohibit discovery", code=200)
    try:
        data = json.loads(page.body)
    except (ValueError, RecursionError) as exc:
        raise ParseError("invalid capture catalog JSON") from exc
    if not isinstance(data, list) or len(data) < 2 or data[0] != FIELDS:
        raise ParseError("empty or unexpected capture catalog")
    if len(data) - 1 >= LIMIT:
        raise ParseError("capture catalog may be truncated")
    captures = {}
    for row in data[1:]:
        if (
            not isinstance(row, list)
            or len(row) != len(FIELDS)
            or not all(isinstance(value, str) for value in row)
        ):
            raise ParseError("invalid capture catalog record")
        clock, original, mime, code, checksum = row
        if (
            not re.fullmatch(r"\d{14}", clock)
            or int(clock[:4]) != REQUESTS[url]
            or mime != "text/html"
            or code != "200"
            or not re.fullmatch("[A-Z2-7]{32}", checksum)
        ):
            raise ParseError("invalid capture catalog fields")
        try:
            datetime.strptime(clock, "%Y%m%d%H%M%S")
        except ValueError as exc:
            raise ParseError("invalid capture catalog clock") from exc
        original = re.sub(
            r"^(http://(?:www\.)?dailyemerald\.com):80/", r"\1/", original
        )
        if not re.fullmatch(
            r"https?://(?:www\.)?dailyemerald\.com/section/opinion[^\s\\]*", original
        ):
            raise ParseError("foreign URL in capture catalog")
        key = original, checksum
        captures[key] = min(captures.get(key, clock), clock)
    return len(data) - 1, sorted((ts, url) for (url, _), ts in captures.items())
