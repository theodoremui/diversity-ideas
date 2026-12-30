"""Publication dates and structured article metadata."""

import json
import re
from datetime import date, datetime, timedelta

from .. import FIRST, LAST
from ..config.newspaper_sites import Site, today
from .common import Excluded, ParseError, clean

MONTHS = [
    "january",
    "february",
    "march",
    "april",
    "may",
    "june",
    "july",
    "august",
    "september",
    "october",
    "november",
    "december",
]
MONTH_NUM = {name[:3]: i for i, name in enumerate(MONTHS, 1)}
WRITTEN = re.compile(
    r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(?:(\d{1,2})(?:st|nd|rd|th)?[,]?\s+)?(\d{4})\b",
    re.IGNORECASE,
)
ISO = re.compile(r"^(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?(?:[Tt ].*)?$")
NUMERIC = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4}|\d{2})\b")
def parsed_date(value, site):
    value = clean(value)
    if not value:
        return ""
    try:
        if m := ISO.fullmatch(value):
            year, month, day = m.groups()
            if not month:
                return year
            if not day:
                return f"{year}-{month}" if 1 <= int(month) <= 12 else ""
            if "T" in value.upper():
                dt = datetime.fromisoformat(value)
                if dt.tzinfo:
                    dt = dt.astimezone(site.zone)
                return dt.date().isoformat()
            return date.fromisoformat(value[:10]).isoformat()
        if m := WRITTEN.search(value):
            month, day, year = m.groups()
            prefix = f"{year}-{MONTH_NUM[month.lower()]:02}"
            return (
                date.fromisoformat(f"{prefix}-{int(day):02}").isoformat()
                if day
                else prefix
            )
        if m := NUMERIC.search(value):
            month, day, year = m.groups()
            return date(
                int(year) + (2000 if len(year) == 2 else 0), int(month), int(day)
            ).isoformat()
    except (ValueError, OverflowError):
        return ""
    return ""


def local_clock_fields(site, evidence):
    """Identify a local clock duplicated with a UTC label in a secondary tag.

    Require exact second-level agreement after converting the primary timestamp
    and a corroborating visible date or dated permalink. Retain both raw values.
    """
    if site.key not in {"ucr", "ucsb"}:
        return []
    try:
        instant = datetime.fromisoformat(evidence.get("datePublished", ""))
    except (TypeError, ValueError):
        return []
    if not instant.tzinfo:
        return []
    local = instant.astimezone(site.zone)
    if local.date().isoformat() not in (
        parsed_date(evidence.get("dateline"), site),
        evidence.get("url"),
    ):
        return []
    result = []
    for key in ("time", "published_time"):
        try:
            raw = datetime.fromisoformat(evidence.get(key, ""))
        except (TypeError, ValueError):
            continue
        if (
            raw.utcoffset() == timedelta(0)
            and raw.replace(tzinfo=None) == local.replace(tzinfo=None)
            and raw.astimezone(site.zone).date() != local.date()
        ):
            result.append(key)
    return result


PUBLICATION_FIELDS = (
    "dateline",
    "issue",
    "datePublished",
    "published_time",
    "time",
    "meta_date",
    "listing",
    "url",
)


def publication(site: Site, evidence, flags):
    """Apply the same precedence before and after JSON serialization."""
    candidates = []
    redundant = local_clock_fields(site, evidence)
    if redundant:
        evidence["local_clock_fields"] = redundant
    for key in PUBLICATION_FIELDS:
        if key not in evidence or key in redundant:
            continue
        value = parsed_date(evidence[key], site)
        if value:
            candidates.append((key, value))
    if not candidates:
        raise ParseError("no publication date")
    source, chosen = candidates[0]
    for key, other in candidates[1:]:
        if other.startswith(chosen) and len(other) > len(chosen):
            source, chosen = key, other
        elif not chosen.startswith(other):
            flags.append("conflicting_dates")
    if len(chosen) < 10:
        flags.append("uncertain_date")
    if source == "url":
        flags.append("url_date")
    # An older Emerald import sets both machine-readable fields to the
    # same UTC hour throughout the year. The clock alone cannot establish
    # a correction. Keep the publisher's day pending contemporary evidence.
    if (
        site.key == "uoregon"
        and re.fullmatch(
            r"201[0-8]-\d\d-\d\dT22:00:00(?:\+00:00|Z)",
            str(evidence.get("datePublished", "")),
        )
        and evidence["datePublished"] == evidence.get("published_time")
    ):
        flags.append("fixed_import_time")
    if not FIRST <= int(chosen[:4]) <= LAST or chosen > today().isoformat():
        raise Excluded(
            "future publication"
            if chosen > today().isoformat()
            else "outside archive period"
        )
    return chosen, source


def structured(soup):
    for script in soup.select('script[type="application/ld+json"]'):
        try:
            value = json.loads(script.string or "")
        except (ValueError, TypeError, RecursionError):
            continue
        graph = value if isinstance(value, list) else [value]
        for node in graph:
            if not isinstance(node, dict):
                continue
            children = node.get("@graph")
            for item in [node, *(children if isinstance(children, list) else [])]:
                if isinstance(item, dict) and re.search(
                    r"Article|BlogPosting|OpinionNewsArticle",
                    str(item.get("@type", "")),
                    re.IGNORECASE,
                ):
                    return item
    return {}


