"""Separate, unverified historical text for papers with missing pages.

Only use the exact Parquet objects recorded by inventory. Never mark an online
URL successful or use the old scraped day as publication evidence.
"""

import re
from collections import Counter

import pyarrow.parquet as pq

from .. import LEGACY, PROJECT
from ..parsing.article_extraction import (
    NON_TEXT,
    Excluded,
    ParseError,
    aggie_byline,
    build_record,
    check_written_format,
    clean,
    migrated_heading,
    parsed_date,
    separate_notices,
)
from ..baseline.parquet_inventory import lfs_files
from ..config.newspaper_sites import SITES, year_month_day
from ..storage.progress_store import digest, pack, space

SUPPORTED = ("yale", "ucsb", "ucsantacruz", "swarthmore", "ucdavis")
RECOVERY_REVISION = {"ucsb": "v3", "yale": "v3"}
ROLE = re.compile(
    r"(?:& )?(?:Staff|Guest|Contributing) (?:Columnist|Reporter|Photographer|Producer|Writer)s?"
    r"(?: & (?:Staff|Guest|Contributing) (?:Columnist|Reporter|Writer)s?)?",
    re.IGNORECASE,
)
ARTWORK_ONLY = "archived cartoon credits without prose"


def aggie_text(raw):
    """Recover complete UTF-8 sequences misread as Latin-1, before stripping spaces."""

    def restore(match):
        try:
            fixed = match[0].encode("latin-1").decode("utf-8")
        except UnicodeDecodeError:
            return match[0]
        return fixed if fixed.isprintable() or fixed in {"\xa0", "\ufeff"} else match[0]

    return re.sub(
        r"[\xc2-\xdf][\x80-\xbf]|[\xe0-\xef][\x80-\xbf]{2}|[\xf0-\xf4][\x80-\xbf]{3}",
        restore,
        raw,
    )


def from_legacy(site, row, filename, ordinal):
    if site.access != "full" or site.key not in SUPPORTED:
        raise ValueError("Historical text recovery is unavailable for this publication")
    raw = row["body"] or ""
    if re.search(r"<(?:script|iframe|object|embed)\b", raw, re.IGNORECASE):
        raise ParseError("unparsed historical embed")
    content = aggie_text(raw) if site.key == "ucdavis" else raw
    lines = [t for line in content.splitlines() if (t := clean(line))]
    url = site.url(row["url"])
    when = year_month_day(url)
    if len(when) != 10 or not site.is_article(url) or int(when[:4]) != row["year"]:
        raise ParseError("unconfirmed historical date or URL")
    if len(lines) < 2:
        raise ParseError("missing historical text")
    byline, subtitle, authors, evidence, notes = "", "", [], {}, []
    flags = ["legacy_only"]
    if site.key == "yale":
        # Yale's old plain-text layout repeats the heading, then optionally
        # supplies a deck. Require a dated header and a known sidebar boundary.
        pos = next(
            (
                i
                for i in (3, 4)
                if len(lines) > i and parsed_date(lines[i], site) == when
            ),
            None,
        )
        if (
            not pos
            or lines[0] != lines[1]
            or lines[-2] != "Most Read"
            or not lines[-1].startswith("Tweets by ")
        ):
            raise ParseError("unrecognized Yale header or footer")
        title = lines[0]
        subtitle = lines[2] if pos == 4 else ""
        byline = lines[pos - 1]
        authors = re.split(r"\s+(?:and|&)\s+", byline)
        evidence["dateline"] = lines[pos]
        body = lines[pos + 1 : -2]
        if body and ROLE.fullmatch(body[0]):
            byline += ", " + body.pop(0)
        if body and body[-1].casefold() == lines[pos - 1].casefold():
            body.pop()
        if (
            len(body) > 2
            and body[-2].casefold() == lines[pos - 1].casefold()
            and body[-1].casefold().startswith(body[-2].casefold() + " ")
        ):
            # The exported bio widget repeats the full credit as its header.
            body.pop(-2)
        body, notes = separate_notices(site, body)
    elif site.key == "ucdavis":
        title = clean(aggie_text(row["title"] or ""))
        if not title or lines[0] != title:
            raise ParseError("unrecognized Aggie header")
        if content != raw:
            flags.append("repaired_encoding")
        body = lines[1:]
        byline, authors = aggie_byline(body, "", [])
        if (
            re.match(r"^Cartoon\s*:", title, re.IGNORECASE)
            and byline
            and len(body) == 1
            and re.fullmatch(
                r"(?:[A-ZÀ-Þ.’' -]+ / AGGIE|Disclaimer: The views and opinions expressed "
                r"by individual cartoonists .{0,200}The California Aggie\.)",
                body[0],
            )
        ):
            raise Excluded(ARTWORK_ONLY)
        # A handful of legacy records actually belong to news or sports.
        # Require an explicit opinion heading or a signed letter with a deck.
        if (
            byline
            and body
            and re.fullmatch(
                r"A letter to (?:our|the) (?:UC )?Davis community",
                body[0],
                re.IGNORECASE,
            )
        ):
            subtitle = body.pop(0)
            flags.append("letter_in_deck")
        elif not migrated_heading(site, title, []):
            raise ParseError("unconfirmed historical opinion heading")
        body, notes = separate_notices(site, body)
    elif site.key == "swarthmore":
        title = clean(row["title"])
        if not title or lines[0] != title or lines[-1] != "Share this:FacebookX":
            raise ParseError("unrecognized Phoenix header or footer")
        body, notes = separate_notices(site, lines[1:-1])
    elif site.key == "ucsantacruz":
        # The archived export repeats the printed title, then flattens the
        # entire body into one line. Do not invent the lost paragraph breaks.
        title = clean(row["title"])
        if not title or title != lines[0] or len(lines) != 2:
            raise ParseError("unrecognized City on a Hill Press header")
        body = lines[1:]
    else:
        title = clean(row["title"])
        if not title or title != re.sub(r"\s*\|\s*(?:The )?Daily Nexus$", "", lines[0]):
            raise ParseError("unrecognized Daily Nexus header")
        body = [
            p for p in lines[1:] if not p.startswith("Views expressed on the Opinion")
        ]
        if len(body) == 1 and re.fullmatch(
            r"A version of this article appeared in .{1,160}Views expressed on the "
            r"opinion page do not necessarily reflect.{1,180}",
            body[0],
            re.IGNORECASE,
        ):
            raise ParseError("only print credit and disclaimer")
    check_written_format(site, [site.section], body)
    # The dated Yale reflections include short personal responses. Distinguish
    # these from a link or credit by requiring a sentence and a signed role.
    signed_reflection = (
        site.key == "yale"
        and title in {f"9/11 Reflection: {byline}", f"9/11 Reflections: {byline}"}
        and len(body) == 2
        and len(body[0].split()) >= 10
        and body[0].endswith((".", "!", "?"))
        and not body[0].casefold().startswith(("click here", "read more"))
        and body[1].startswith(byline + " ")
        and re.search(
            r"\b(?:Professor|Lecturer|Student|Dean)\b", body[1][len(byline) :]
        )
    )
    if NON_TEXT.match(title) or (
        len(" ".join(body).split()) < 40 and not signed_reflection
    ):
        raise ParseError("insufficient historical prose")
    evidence["url"] = when
    if len(body) == 1 and site.key != "yale":
        flags.append("lost_paragraph_boundaries")
    record = build_record(
        site,
        original=row["url"],
        canonical=url,
        final=None,
        title=title,
        subtitle=subtitle,
        byline=byline,
        authors=authors,
        paragraphs=body,
        section=site.section,
        subsection="",
        labels=[site.section],
        evidence=evidence,
        flags=flags,
        method="historical_parquet",
        archive=f"data/{filename}#row={ordinal}",
        retrieved=None,
        source_hash=digest(raw),
        source_matches=True,
        publisher_notes=notes,
    )
    if "letter_in_deck" in flags:
        record["genre"] = "letter"
    record["extraction_status"] = "historical_only"
    return record


def recover_historical(store, schools, *, project=PROJECT, fetch=True):
    for key in dict.fromkeys(schools):
        if key not in SUPPORTED or SITES[key].access != "full":
            raise ValueError(f"Unsupported historical recovery for {key}")
        site = SITES[key]
        suffix = "opinions" if key in {"swarthmore", "ucdavis"} else "opinion"
        filename = f"{key}-{suffix}.parquet"
        path = project / LEGACY / filename
        source = store.db.execute(
            "SELECT * FROM sources WHERE file=? AND error=''", (path.name,)
        ).fetchone()
        if not source:
            raise ValueError(f"Run inventory before historical recovery for {key}")
        prior = store.get(f"historical/{key}")
        revision = RECOVERY_REVISION.get(key, "")
        if (
            prior == source["sha256"]
            and store.get(f"historical_revision/{key}", "") == revision
        ):
            print(f"{key} historical file already processed")
            continue
        files = lfs_files(store, [path], project, fetch, reuse_inventory=False)
        obj, sha, location = files[path]
        if not obj or sha != source["sha256"]:
            raise ValueError(f"Verified historical source unavailable for {key}")
        space(store.root, 4 * obj.stat().st_size + 64 * 1024**2)
        eligible = dict(
            store.db.execute(
                "SELECT ordinal,url FROM legacy WHERE file=?", (path.name,)
            )
        )
        counts = Counter()
        with store.change() as db:
            db.execute("DELETE FROM historical WHERE school=?", (key,))
            ordinal = 0
            for batch in pq.ParquetFile(obj).iter_batches(
                256, columns=["url", "year", "title", "body"]
            ):
                for row in batch.to_pylist():
                    ordinal += 1
                    if ordinal not in eligible:
                        continue
                    if eligible[ordinal] != clean(row["url"]):
                        raise ValueError("Baseline row mismatch")
                    try:
                        a = from_legacy(site, row, path.name, ordinal)
                    except (ParseError, Excluded) as exc:
                        if isinstance(exc, Excluded) and str(exc) == ARTWORK_ONLY:
                            # Preserve the 404, date and source as evidence even
                            # when a verified clipping resolves the scope question.
                            changed = db.execute(
                                """UPDATE urls SET status='excluded',reason=? WHERE school=?
                                AND alias=? AND priority=18 AND kind='article' AND code=404
                                AND status='failed' AND article_id IS NULL""",
                                (ARTWORK_ONLY, key, site.alias(row["url"])),
                            ).rowcount
                            if changed:
                                store.note(
                                    key,
                                    "historical artwork",
                                    row["url"],
                                    f"{path.name} row {ordinal}, SHA-256 {sha}",
                                )
                        counts[str(exc)] += 1
                        continue
                    url = a["canonical_url"]
                    n = db.execute(
                        "INSERT OR IGNORE INTO historical VALUES(?,?,?,?,?,?,?,?,?)",
                        (
                            path.name,
                            ordinal,
                            sha,
                            key,
                            url,
                            site.alias(url),
                            int(a["published"][:4]),
                            int(a["published"][5:7]),
                            pack(a),
                        ),
                    ).rowcount
                    counts["retained" if n else "duplicate URL"] += 1
            store.set(f"historical/{key}", sha)
            store.set(f"historical_revision/{key}", revision)
            store.note(
                key,
                "historical",
                path.name,
                ", ".join(f"{n} {reason}" for reason, n in sorted(counts.items())),
            )
        if location == "staged LFS":
            obj.unlink()
        print(f"{key} historical recovery {dict(counts)}")
