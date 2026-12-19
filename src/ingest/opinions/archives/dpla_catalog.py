"""Import issue references from the CDL feed in a DPLA bulk release.

An issue record is a lead for archival research. It cannot supply article
text, a publication day, a successful visit or evidence for an empty month.
"""

import gzip
import json
import re
from collections import Counter
from datetime import date, datetime
from pathlib import Path

from .. import FIRST, LAST
from ..storage.progress_store import MAX_PAGE, digest, space

CATEGORY = "library issue"
COLLECTIONS = {
    "UCSD Guardian": (
        "ucsd",
        "UC San Diego, Special Collections and Archives",
        r"https://library\.ucsd\.edu/dc/object/[a-z0-9]+",
    ),
    "University of California, Riverside Highlander student newspaper": (
        "ucr",
        "UC Riverside, Library, Special Collections and University Archives",
        r"https://calisphere\.org/item/[a-f0-9-]{36}",
    ),
}
RELEASES = "https://dpla-provider-export.s3.amazonaws.com"


def display_day(value):
    # The UCSD feed sometimes includes a comma after the month.
    for fmt in ("%B %d %Y", "%Y %B %d"):
        try:
            return datetime.strptime(value.replace(",", ""), fmt).date()
        except ValueError:
            pass
    raise ValueError(f"Unrecognized library display date {value!r}")


def issue_reference(line, source):
    """Recognize an exact collection and provider, ignoring incidental mentions."""
    item = json.loads(line)["_source"]
    info = item["sourceResource"]
    for group in info.get("collection") or ():
        name = group.get("title") if isinstance(group, dict) else None
        if name not in COLLECTIONS:
            continue
        school, provider, pattern = COLLECTIONS[name]
        if item["dataProvider"].get("name") != provider:
            continue
        [reference] = info["date"]
        raw = reference["displayDate"]
        if not any(FIRST <= int(y) <= LAST for y in re.findall(r"\b\d{4}\b", raw)):
            continue
        day = display_day(raw).isoformat()
        url = item["isShownAt"]
        identifier = item["id"]
        if not re.fullmatch(pattern, url) or not re.fullmatch(
            "[0-9a-f]{32}", identifier
        ):
            raise ValueError("Unexpected library issue identity")
        original = json.loads(item["originalRecord"]["stringValue"])
        if original.get("url_item") != url:
            raise ValueError("Conflicting library issue links")
        sorting = {}
        for key in ("sort_date_start", "sort_date_end"):
            if original.get(key):
                sorting[key] = date.fromisoformat(original[key][:10]).isoformat()
        detail = {
            "collection": name,
            "dpla_id": identifier,
            "display_date": raw,
            "catalog_date": day,
            "date_conflict": any(value != day for value in sorting.values()),
            **sorting,
            "source": source,
            "record_sha256": digest(line.rstrip(b"\r\n")),
        }
        return school, url, detail


def catalog(store, directory: Path, release: str):
    """Import a local release or lossless row subset atomically, with no network."""
    if not re.fullmatch(r"20\d\d-(?:0[1-9]|1[0-2])", release):
        raise ValueError("Specify the DPLA release as YYYY-MM")
    prefix = f"{RELEASES}/{release.replace('-', '/')}/cdl.jsonl/"
    previous = {}
    identifiers = {}
    for school, url, row in store.db.execute(
        "SELECT school,url,detail FROM notes WHERE category=?", (CATEGORY,)
    ):
        previous[school, url] = json.loads(row)
        identifiers[previous[school, url]["dpla_id"]] = school, url
    references = {}
    for part in sorted(directory.glob("part-*.gz")):
        if not re.fullmatch(r"part-\d+\.gz", part.name):
            raise ValueError("Unexpected DPLA part filename")
        with gzip.open(part, "rb") as stream:
            while line := stream.readline(MAX_PAGE + 1):
                if len(line) > MAX_PAGE:
                    raise ValueError("Oversized DPLA record")
                if b"Highlander" not in line and b"UCSD Guardian" not in line:
                    continue
                try:
                    ref = issue_reference(line, prefix + part.name)
                except (KeyError, TypeError, ValueError, AttributeError) as exc:
                    raise ValueError(
                        f"Inconsistent DPLA metadata in {part.name}"
                    ) from exc
                if not ref:
                    continue
                school, url, detail = ref
                key = school, url
                identifier = detail["dpla_id"]
                detail["release"] = release
                old = previous.get(key)
                if (
                    old
                    and old != detail
                    and (old["dpla_id"] != identifier or old["release"] >= release)
                ):
                    raise ValueError("Inconsistent or older library record")
                if (
                    references.setdefault(key, detail) != detail
                    or identifiers.setdefault(identifier, key) != key
                ):
                    raise ValueError("Conflicting records in library catalog")
    if not references:
        raise ValueError("No matching Guardian or Highlander issue records")
    changes = [
        (k, url, json.dumps(v, sort_keys=True))
        for (k, url), v in references.items()
        if previous.get((k, url)) != v
    ]
    if changes:
        space(store.root, needed=sum(len(v) + len(u) for _, u, v in changes) * 4)
        with store.change():
            for school, url, detail in changes:
                store.note(school, CATEGORY, url, detail)
    return Counter(k for k, _ in references)


def issue_counts(db):
    counts, conflicts = Counter(), Counter()
    for school, detail in db.execute(
        "SELECT school,detail FROM notes WHERE category=?", (CATEGORY,)
    ):
        ref = json.loads(detail)
        day = date.fromisoformat(ref["catalog_date"])
        key = school, day.year, day.month
        counts[key] += 1
        conflicts[key] += int(ref["date_conflict"])
    return counts, conflicts
