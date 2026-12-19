"""The dated SNworks search spans all newspaper desks, including migrations."""

import re
from urllib.parse import urlencode

from ..papers import sun_archive as sun

# Retain the original Sun queue kind in interrupted collections.
KINDS = {"cornell": "sun_archive", "upenn": "dated_search", "dartmouth": "dated_search"}
HEADING = re.compile(
    r"^(?:staff editorial|editorial|guest (?:column|opinion|essay|commentary)|"
    r"op[- ]?ed|your voice|letters? (?:to|from) (?:the )?editors?|"
    r"(?:an? )?open letter|opinion|verbum ultimum|vox clamantis)\b",
    re.IGNORECASE,
)
SALUTATION = re.compile(r"^(?:To the|Dear) Editors?[,:]", re.IGNORECASE)


def periods(site, year):
    if site.key == "cornell":
        return sun.search_periods(year)
    return [f"{year}-{m:02d}" for m in site.archive_months.get(year, [])]


def search_url(site, month, page=1, *, size=60):
    if site.key == "cornell":
        return sun.search_url(site, month, page, size=size)
    if (
        site.key not in KINDS
        or site.access != "full"
        or month not in periods(site, int(month[:4]))
        or page < 1
        or size != 60
    ):
        raise ValueError("unexpected dated search window")
    if site.key == "upenn":
        # Penn and Cornell submit the same ISO date fields.
        return sun.search_url(site, month, page, size=size)
    start, end = sun.search_range(month)
    params = {
        "a": 1,
        "s": "",
        "ti": "",
        "ts_month": start[5:7],
        "ts_day": 1,
        "ts_year": start[:4],
        "te_month": end[5:7],
        "te_day": 1,
        "te_year": end[:4],
        "au": "",
        "tg": "",
        "ty": "article",
        "o": "date",
        "page": page,
        "per_page": size,
    }
    return site.url("/search?" + urlencode(params))


def candidate(site, title, body):
    """Use broad leads on the card. Classification is independent on the article."""
    if not body:
        return True
    if site.key == "cornell":
        return bool(sun.evidence(title, body))
    if HEADING.search(title) or SALUTATION.search(body):
        return True
    if site.key == "upenn":
        return "|" in title or bool(
            re.search(
                r"\b(?:this column|my column|guest columnist|letters? to the editor|"
                r"opinion board|appears every (?:other )?\w+day)\b",
                body,
                re.IGNORECASE,
            )
        )
    return ":" in title or bool(
        re.search(
            r"\b(?:guest column|editorial board|my column|this column|opinion columnist)\b",
            body,
            re.IGNORECASE,
        )
    )


def untagged_dartmouth(title, byline, first):
    """Recognize the formats surrounding Dartmouth's 2013 migration gap."""
    if re.match(r"^Verbum Ultimum\s*:", title, re.IGNORECASE) and re.search(
        r"\bEditorial Board\b", byline, re.IGNORECASE
    ):
        return "Verbum Ultimums", "signed_by_editorial_board"
    if re.match(r"^Vox Clamantis\s*:", title, re.IGNORECASE) and SALUTATION.search(
        first
    ):
        return "Letters to the Editor", "letter_salutation_and_headline"
    if re.match(
        r"^(?:Letters? to the Editors?\b|(?:An? )?Open Letter\b)", title, re.IGNORECASE
    ):
        return "Letters to the Editor", "classified_by_headline"
    # Surname: Title is also used for sports and feature series. Require an
    # exact signed surname, a single name and an otherwise unclassified page.
    prefix, colon, rest = title.partition(":")
    if colon and rest.strip() and re.fullmatch(r"[A-ZÀ-ÖØ-Þ][\w’'-]{1,34}", prefix):
        credit = re.sub(r"^By\s+", "", byline, flags=re.IGNORECASE)
        if re.fullmatch(
            r"(?:[\w.’'-]+\s+){1,4}" + re.escape(prefix), credit
        ) and not re.search(r"\b(?:and|with)\b", credit, re.IGNORECASE):
            return "Columns", "signed_column"
    return None
