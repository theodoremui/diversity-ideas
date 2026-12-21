"""Recover the missing Emerald layout from dated public Wayback captures.

The archive and publisher have independent robots policies. Only the reviewed
opinion indexes and dated article paths from this migration are eligible.
"""

import json
import re
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from ..papers import emerald_credits as emerald
from . import wayback_cdx_index as cdx
from ..parsing.article_extraction import (
    PRINTED_NAME,
    Excluded,
    ParseError,
    build_record,
    clean,
    individual_authors,
    merge_sections,
    paragraphs_from,
    separate_notices,
    source_check,
    text,
)
from ..collect.publisher_client import FetchError, Page
from ..config.newspaper_sites import Site, year_month_day
from ..storage.progress_store import LINK_NOFOLLOW, digest

PREFIX = "https://web.archive.org/web/"
INDEX = "web_index"
LETTERS = "Letters to the Editor"
PAPER = r"https?://(?:www\.)?dailyemerald\.com"
CAPTURE = re.compile(re.escape(PREFIX) + r"(\d{14})/(" + PAPER + r"(/[^?#\s]*))")
SUBJECT = re.compile(
    r"^(?:letters?(?: to (?:the )?editor)?|guest (?:viewpoint|opinion|column)|"
    r"editorial|open letter|opinion|op-ed)\s*[:|–-]",
    re.IGNORECASE,
)
ARTICLE = re.compile(r"/201[0-4]/\d{2}/\d{2}/[a-zA-Z0-9_-]+/?")
DESKS = {
    "letters-to-the-editor": LETTERS,
    "column": "Column",
    "editorial": "Editorial",
    "shallot": "Shallot",
    "top-10-opinion": "Top 10",
    "this-day-in-university-history-opinion": "This Day in University History",
}
LIST = re.compile(
    r"/section/opinion/(?:(?P<desk>" + "|".join(DESKS) + r")/)?(?:page/\d+/)?"
)
GENERIC = {
    "Emerald",
    "Daily Emerald",
    "Daily Emerald Archives",
    "Emerald Staff",
    "Emerald Media",
    "Emerald Submissions",
    "Letters to the Editor",
    "Freelance",
}
GUEST_CREDIT = re.compile(
    rf"^(?:Editor['’]s [Nn]ote: )?This guest viewpoint (?:is|was) authored by "
    rf"(?:(freshman|sophomore|junior|senior) )?({PRINTED_NAME}), "
)
STUDENT_COMMENTARY = re.compile(
    rf"This guest commentary was submitted by University of Oregon "
    rf"(?:[\w-]+ )?student ({PRINTED_NAME})\."
)


def unpack_url(url):
    match = CAPTURE.fullmatch(url)
    if not match or not (ARTICLE.fullmatch(match[3]) or LIST.fullmatch(match[3])):
        raise ParseError("unexpected archived publisher or path")
    try:
        when = datetime.strptime(match[1], "%Y%m%d%H%M%S").replace(tzinfo=UTC)
    except ValueError as exc:
        raise ParseError("invalid capture timestamp") from exc
    if ARTICLE.fullmatch(match[3]) and len(year_month_day(match[2])) != 10:
        raise ParseError("invalid article permalink date")
    return when, match[2], match[3]


@dataclass(frozen=True)
class ReplaySite(Site):
    target: str = ""

    def url(self, href, parent=""):
        url = super().url(href, parent)
        if url == self.base + "/robots.txt":
            return url
        if self.target in cdx.REQUESTS:
            return url if url == self.target else ""
        try:
            _, original, _ = unpack_url(url)
        except ParseError:
            return ""
        # A closer snapshot may change the timestamp but not the publisher
        # host, scheme, permalink or section.
        return url if original.rstrip("/") == self.target.rstrip("/") else ""


def host(site, capture):
    if (
        site.key != "uoregon"
        or site.domain != "dailyemerald.com"
        or site.access != "full"
        or site.personal
    ):
        raise ParseError("web recovery unavailable for this publisher")
    original = capture if capture in cdx.REQUESTS else unpack_url(capture)[1]
    return ReplaySite(
        **{**vars(site), "domain": "web.archive.org", "delay": max(6, site.delay)},
        target=original,
    )


def is_capture(row):
    return row["kind"] in (INDEX, cdx.KIND) or (row["series"] or "").startswith(PREFIX)


def queue_catalog(store, site, year):
    url = cdx.request(year)
    store.enqueue(
        host(site, url),
        url,
        kind=cdx.KIND,
        series=url,
        priority=4,
        parent="config",
        section="Opinion",
    )


def catalog(store, site, row, page, retrieved):
    url = row["series"]
    if row["url"] != url:
        raise ParseError("mismatched capture catalog")
    count, entries = cdx.entries(page, url)
    links = []
    for clock, original in entries:
        capture = PREFIX + clock + "/" + original
        match = CAPTURE.fullmatch(capture)
        if match and LIST.fullmatch(match[3]):
            links.append(capture)
    if not links:
        raise ParseError("no supported opinion indexes in capture catalog")
    for capture in links:
        queue(store, site, capture, parent=url)
    store.note(
        site.key,
        "capture index",
        url,
        f"Public CDX index, {count} entries. SHA-256 {digest(page.body)}. Retrieved {retrieved}",
    )
    store.db.execute(
        "UPDATE urls SET status='done',reason=?,fingerprint=? WHERE id=?",
        (
            f"{len(links)} distinct indexes / {count} captures",
            digest(page.body),
            row["id"],
        ),
    )
    return "done"


def queue(store, site, capture, *, parent="", section="", exclusion=""):
    remote = host(site, capture)
    _, original, path = unpack_url(capture)
    if index := LIST.fullmatch(path):
        store.enqueue(
            remote,
            capture,
            kind=INDEX,
            series=capture,
            priority=5,
            parent=parent,
            section=DESKS.get(index["desk"], "Opinion"),
        )
    else:
        store.enqueue(
            site,
            original,
            parent=parent or capture,
            section=section or "Archive",
            series=capture,
            priority=16,
            exclusion=exclusion,
        )
        if not exclusion:
            # A reviewed category can now include posts originally skipped
            # because they used the preceding template.
            store.db.execute(
                """UPDATE urls SET series=?,status='queued',reason=''
                   WHERE school=? AND url=? AND kind='article' AND priority=16
                     AND status='excluded' AND reason='outside reviewed archive layout'
                     AND attempts=0 AND article_id IS NULL""",
                (capture, site.key, site.url(original)),
            )
        # An explicit catalogue timestamp is more precise than the time
        # embedded in navigation links on a page archived on a different day.
        if not parent:
            store.db.execute(
                """UPDATE urls SET series=? WHERE school=? AND url=? AND status='queued'
                                   AND attempts=0 AND series LIKE ?""",
                (capture, site.key, site.url(original), PREFIX + "%"),
            )


def publisher_redirect(capture, chain):
    """Accept one documented host or protocol change on an identical article path."""
    if not chain or len(chain) > 6 or not all(isinstance(u, str) for u in chain):
        return ""
    if len(set(chain)) != len(chain) or capture in chain:
        return ""
    try:
        _, original, path = unpack_url(capture)
        if not ARTICLE.fullmatch(path):
            return ""
        first = urlsplit(original)
        second = None
        for hop in chain:
            _, target, article = unpack_url(hop)
            if path.rstrip("/") != article.rstrip("/"):
                return ""
            current = urlsplit(target)
            if first.scheme == "https" and current.scheme != "https":
                return ""
            if second:
                if (current.scheme, current.netloc) != second:
                    return ""
            elif (current.scheme, current.netloc) != (first.scheme, first.netloc):
                second = current.scheme, current.netloc
        return target if second else ""
    except ParseError:
        return ""


async def replay_article(client, site, row, remote):
    """The archive may redirect to a www capture. Check that origin before following."""
    capture = row["series"]
    chain = ()
    if row["code"] in {301, 302, 303, 307, 308}:
        chain = tuple(json.loads(row["redirects"] or "[]"))
    variant = publisher_redirect(capture, chain)
    if not variant:
        try:
            return await client.get(remote, capture)
        except FetchError as exc:
            if exc.code not in {301, 302, 303, 307, 308}:
                raise
            chain = exc.redirects
            variant = publisher_redirect(capture, chain)
            if not variant:
                raise
    try:
        delay = await client.policy(site, variant)
        alt = variant[:-1] if variant.endswith("/") else variant + "/"
        delay = max(remote.delay, delay, await client.policy(site, alt))
        page = await client.get(replace(remote, target=variant, delay=delay), chain[-1])
    except FetchError as exc:
        exc.redirects = (*chain, *exc.redirects)
        raise
    return replace(page, redirects=(*chain, *page.redirects))


async def retrieve(client, site, row):
    remote = host(site, row["series"])
    original = remote.target
    if row["kind"] == cdx.KIND:
        if row["url"] != original or original not in cdx.REQUESTS:
            raise ParseError("mismatched capture catalog")
        delay = await client.policy(site, site.base + "/section/opinion/")
        return await client.get(
            replace(remote, delay=max(delay, remote.delay)), original
        )
    if (
        row["kind"] == INDEX
        and (row["series"] != row["url"] or not LIST.fullmatch(urlsplit(original).path))
    ) or (
        row["kind"] != INDEX
        and (
            row["kind"] != "article"
            or site.url(original).rstrip("/") != row["url"].rstrip("/")
            or not ARTICLE.fullmatch(urlsplit(original).path)
        )
    ):
        raise ParseError("capture does not match queued URL")
    delay = await client.policy(site, original)
    if row["kind"] == "article":
        alternate = original[:-1] if original.endswith("/") else original + "/"
        delay = max(delay, await client.policy(site, alternate))
    if delay > remote.delay:
        remote = replace(remote, delay=delay)
    if row["kind"] == "article":
        return await replay_article(client, site, row, remote)
    return await client.get(remote, row["series"])


def document(site, row, page):
    remote = host(site, row["series"])
    when, original, path = unpack_url(page.url)
    direct = remote.target.rstrip("/") == original.rstrip("/") and all(
        remote.url(url) for url in page.redirects
    )
    variant = (
        row["kind"] == "article"
        and page.redirects
        and page.redirects[-1] == page.url
        and publisher_redirect(row["series"], page.redirects) == original
    )
    if page.status != 200 or not (direct or variant):
        raise ParseError("wrong publisher replay")
    try:
        captured = parsedate_to_datetime(page.headers.get("memento-datetime", ""))
    except (TypeError, ValueError, OverflowError) as exc:
        raise ParseError("missing capture timestamp") from exc
    if captured != when:
        raise ParseError("capture clock mismatch")
    soup = BeautifulSoup(page.body, "lxml", from_encoding="utf-8")
    directives = Page(
        original,
        200,
        b"",
        {"x-robots-tag": page.headers.get("x-archive-orig-x-robots-tag", "")},
    )
    if any(p.forbids("noarchive", soup) for p in (page, directives)):
        raise FetchError("archiving prohibited by page directives", code=200)
    if row["kind"] == INDEX and any(
        p.forbids("nofollow", soup) for p in (page, directives)
    ):
        raise FetchError("index marked nofollow", code=200)
    return soup, when, original, path


def listing(store, site, row, page, soup, path):
    desk = LIST.fullmatch(path)["desk"]
    valid = {DESKS[desk]} if desk else {"Community", "Opinion"}
    legacy = soup.select_one("#content > h1.page-title")
    if legacy:
        heading = text(legacy.select_one("span"))
        if text(legacy) != "Category Archives: " + heading:
            raise ParseError("unexpected archived category label")
        cards = soup.select("#content > div.post")
    else:
        heading = text(soup.select_one("#content .archive-header .archive-title"))
        cards = soup.select("#content article")
    if heading not in valid:
        raise ParseError("unexpected archived Emerald section")
    if not cards:
        raise ParseError("empty archived opinion index")
    links = {}
    for article in cards:
        subjects = []
        if legacy:
            categories = {
                c.removeprefix("category-")
                for c in article.get("class", [])
                if c.startswith("category-")
            }
            if "opinion" not in categories or (desk and desk not in categories):
                raise ParseError("archived card outside requested category")
            subjects = [v for k, v in DESKS.items() if k in categories]
        link = article.select_one(".entry-title a[href]")
        if (
            not link
            or not text(link)
            or not re.fullmatch(r"post-\d+", article.get("id", ""))
        ):
            raise ParseError("incomplete archived article card")
        href = link["href"]
        match = CAPTURE.fullmatch(href)
        if not match:
            raise ParseError("archived card has no publisher permalink")
        title = text(link)
        original = match[2]
        url = site.url(original)
        if url in links:
            raise ParseError("repeated archived article card")
        excluded = ""
        if not ARTICLE.fullmatch(match[3]):
            excluded = "outside reviewed archive layout"
        elif "nofollow" in link.get("rel", []):
            excluded = LINK_NOFOLLOW
        elif re.match(
            r"^(?:video|photos?|gallery|podcast|cartoon)\s*:", title, re.IGNORECASE
        ):
            excluded = "nonwritten format in archive index"
        links[url] = {
            "headline": digest(title),
            "post": article["id"],
            "excluded": excluded,
            "subjects": subjects,
        }
        if not ARTICLE.fullmatch(match[3]):
            store.enqueue(
                site,
                original,
                parent=page.url,
                section=heading,
                priority=16,
                exclusion=excluded,
            )
        else:
            queue(
                store, site, href, parent=page.url, section=heading, exclusion=excluded
            )
    store.note(
        site.key,
        "archive index",
        page.url,
        json.dumps(
            {"heading": heading, "hash": digest(page.body), "entries": links},
            sort_keys=True,
        ),
    )
    store.db.execute(
        "UPDATE urls SET status='done',reason=?,fingerprint=? WHERE id=?",
        (f"{len(links)} archive cards", digest(json.dumps(sorted(links))), row["id"]),
    )
    return "done"


def matched_labels(store, site, row, article, title):
    # The publisher's 'Community' heading is also used for general stories.
    # Confirm the same post and title on the index and on the single page.
    found = []
    for (raw,) in store.db.execute(
        """
        SELECT n.detail FROM discoveries d JOIN notes n
        ON n.url=d.parent AND n.school=d.school AND n.category='archive index'
        WHERE d.school=? AND d.url=?""",
        (site.key, row["url"]),
    ):
        index = json.loads(raw)
        card = index["entries"].get(row["url"])
        if (
            card
            and not card["excluded"]
            and card["post"] == article.get("id")
            and card["headline"] == digest(title)
        ):
            found.extend([index["heading"], *card.get("subjects", [])])
    return [h for h in (*DESKS.values(), "Opinion", "Community") if h in found]


def matched_section(store, site, row, article, title):
    return next(iter(matched_labels(store, site, row, article, title)), "")


def original_day(box, original, when):
    day = year_month_day(original)
    if len(day) != 10:
        raise ParseError("missing publication permalink")
    issued = date.fromisoformat(day)
    displayed = box if isinstance(box, str) else text(box)
    match = re.search(
        r"\bon (Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday), "
        r"([A-Z][a-z]{2,8})\.? (\d\d?)(?:, (\d{4}))? at \d{1,2}:\d\d [ap]m\.?$",
        displayed,
    )
    full = f"{issued:%B} {issued.day}, {issued.year}"
    printed = re.fullmatch(
        rf"(?:(?:By .{{1,160}} )?Published |{PRINTED_NAME} — ){full}", displayed
    )
    abbreviated = (
        match
        and issued.strftime("%A") == match[1]
        and issued.strftime("%B").startswith(match[2])
        and issued.day == int(match[3])
        and (not match[4] or str(issued.year) == match[4])
    )
    if when.date() < issued or not (printed or abbreviated):
        raise ParseError("archived dateline disagrees with permalink or capture")
    return {
        "url": day,
        "dateline": day,
        "archive_dateline": displayed,
        "capture": when.isoformat(),
    }


def signed_names(paragraphs, emphasized):
    """A single credit line can contain a full roster of elected officers."""
    if "Signed," in paragraphs:
        signers = []
        for p in paragraphs[paragraphs.index("Signed,") + 1 :]:
            # The archive occasionally wraps an affiliation onto a new line.
            if (
                signers
                and signers[-1].endswith(", International")
                and re.fullmatch(r"Student (?:Association|Assn\.) Co-Director", p)
            ):
                signers[-1] += " " + p
            else:
                signers.append(p)
        names = []
        for line in signers:
            name, _, role = line.partition(", ")
            if (
                not re.fullmatch(PRINTED_NAME, name)
                or emerald.POSITION.search(name)
                or not role
                or len(role) > 130
                or not (
                    emerald.POSITION.search(role)
                    or re.search(r"\b(?:VP of|PFC At Large)\b", role)
                )
                or re.search(r"[.!?]$|\band \d+\b", role)
            ):
                return []
            names.append(name)
        return names
    # A second layout bolds only the signers' names. Each one must start
    # a separate block followed by one or more printed roles.
    if len(emphasized) >= 2 and all(
        re.fullmatch(PRINTED_NAME, name)
        and not emerald.POSITION.search(name)
        and paragraphs.count(name) == 1
        for name in emphasized
    ):
        positions = [paragraphs.index(name) for name in emphasized]
        if (
            positions == sorted(set(positions))
            and positions[0] > 0
            and paragraphs[positions[0] - 1].endswith((".", "!", "?"))
            and all(
                2 <= j - i <= 6
                and re.search(
                    r"\b(?:Leader|President|Senate|Advocate|Editor|Chair)\b",
                    paragraphs[i + 1],
                )
                and all(
                    len(p.split()) <= 15 and not p.endswith((".", "!", "?"))
                    for p in paragraphs[i + 1 : j]
                )
                for i, j in zip(
                    positions, positions[1:] + [len(paragraphs)], strict=True
                )
            )
        ):
            return list(emphasized)
        # An incomplete roster does not establish a sole author.
        return []
    last = paragraphs[-1]
    if last.startswith("— "):
        office = (
            r"(?:ASUO (?:Senate (?:President|Ombudsperson|Treasurer)|Senator|"
            r"Freshman Representative|President)|OAB Student Vice President)"
        )
        roster = [
            re.fullmatch(rf"{office} ({PRINTED_NAME})", part)
            for part in last[2:].split(", ")
        ]
        if all(roster):
            return [m[1] for m in roster]
    for line in emphasized:
        if not last.endswith(line):
            continue
        if line not in (last, last.removeprefix("— ")) and not (
            line.startswith("— ")
            and last.removesuffix(line).rstrip().endswith((".", "?", "!"))
        ):
            continue
        person = re.fullmatch(
            rf"(?:— )?({PRINTED_NAME})(?:, (?:MD|former Oregon [\w ]+(?:, \d{{4}}-\d{{2}})?))?",
            line,
        )
        if (
            person
            and person[1] not in GENERIC
            and not emerald.POSITION.search(person[1])
        ):
            return [person[1]]
    if len(paragraphs) >= 3:
        name = paragraphs[-2]
        if (
            paragraphs[-3] in {"Thank you for your time,", "Sincerely,"}
            and re.fullmatch(PRINTED_NAME, name)
            and re.fullmatch(r"(?:Head Drum Major|GTF), [\w /-]+", last)
        ):
            return [name]
        officer = re.fullmatch(rf"({PRINTED_NAME}), Former [\w ]+ Senator", name)
        if officer and re.fullmatch(r"[\w ]+ Engineer, [\w ]+", last):
            return [officer[1]]
    return []


def community_format(section, title, byline, paragraphs, flags):
    """A mixed index can contain institutional positions and credited guest essays."""
    if section == "Community" and byline == "Editorial Board" and paragraphs:
        flags.append("signed_by_editorial_board")
        return "Editorials"
    if (
        section != "Community"
        or byline not in {"Emerald", "Daily Emerald"}
        or len(paragraphs) < 2
    ):
        return ""
    if GUEST_CREDIT.match(paragraphs[-1]):
        flags.append("guest_submission")
        return "Guest Viewpoint"
    position = title.startswith("Our Stance: ") and any(
        re.search(r"\b[Ww]e\b", p) for p in paragraphs
    )
    election = re.match(
        r"ASUO Elections: The Emerald['’]s (endorsement for |ballot measure recommendations\b)",
        title,
    )
    board = re.search(r"\b[Tt]he Emerald editorial board has met\b", paragraphs[0])
    if position or (
        election and (board or paragraphs[0].startswith("The Emerald endorses "))
    ):
        flags.append("institutional_position")
        if board:
            flags.append("signed_by_editorial_board")
        return "Editorials"
    return ""


def credits(byline, paragraphs, flags, *, letter=False, emphasized=()):
    names = individual_authors([byline]) if byline and byline not in GENERIC else []
    notes = []
    if (
        not names
        and len(paragraphs) >= 3
        and paragraphs[0] in emphasized
        and (credit := STUDENT_COMMENTARY.fullmatch(paragraphs[0]))
        and not emerald.POSITION.search(credit[1])
    ):
        names = [credit[1]]
        notes.append(paragraphs.pop(0))
        flags.extend(
            [
                "author_in_publisher_note",
                "student_in_publisher_note",
                "guest_submission",
            ]
        )
        if (
            paragraphs[-1] in emphasized
            and paragraphs[-1].startswith("If you have a guest viewpoint ")
            and "email your submission to Emerald Opinion Editor " in paragraphs[-1]
        ):
            notes.append(paragraphs.pop())
    if len(paragraphs) > 1 and (
        GUEST_CREDIT.match(paragraphs[-1])
        or re.match(
            r"^(?:Editor['’]s [Nn]ote:\s*If you would like to submit a letter|"
            r"This guest viewpoint is authored by |Correction: )",
            paragraphs[-1],
            re.IGNORECASE,
        )
    ):
        notes.append(paragraphs.pop())
        person = GUEST_CREDIT.match(notes[-1])
        if person and not names:
            flags.append("author_in_publisher_note")
            names = [person[2]]
            if person[1] or re.match(
                r"ASUO student senator\b", notes[-1][person.end() :], re.IGNORECASE
            ):
                flags.append("student_in_publisher_note")
    if letter and not names and paragraphs and emphasized:
        lines = [t for t in emphasized if t.startswith("— ")]
        students = [
            re.fullmatch(
                rf"— ({PRINTED_NAME}), (?:undergraduate )?student(?: and [a-z ]{{3,32}})?",
                t,
            )
            for t in lines
        ]
        if (
            lines
            and all(students)
            and paragraphs[-1].endswith(lines[-1])
            and all(
                not emerald.POSITION.search(m[1])
                and any(
                    p.endswith(t)
                    and p.removesuffix(t).rstrip().endswith((".", "!", "?"))
                    for p in paragraphs
                )
                for m, t in zip(students, lines, strict=True)
            )
        ):
            names = list(dict.fromkeys(m[1] for m in students))
            flags.extend(["student_signatures", "author_in_signature"])
    if not names and len(paragraphs) > 1:
        names, evidence = emerald.letter_signatures(paragraphs, PRINTED_NAME)
        flags.extend(evidence)
    if not names and len(paragraphs) > 1:
        last = paragraphs[-1]
        signers = individual_authors([last])
        if re.fullmatch(
            r"(?:Respectfully|Sincerely|In solidarity|Toward Justice and in Solidarity|Thanks for your time),",
            paragraphs[-2],
            re.IGNORECASE,
        ) and all(
            re.fullmatch(PRINTED_NAME, n) and not emerald.POSITION.search(n)
            for n in signers
        ):
            names = signers
            flags.append("author_in_signature")
    if letter and len(paragraphs) > 1:
        if not names and (names := signed_names(paragraphs, emphasized)):
            flags.append("author_in_signature")
            if len(names) != len(set(names)):
                flags.append("repeated_signature")
                names = list(dict.fromkeys(names))
        if names == [paragraphs[-2]] and paragraphs[-1] == "Student":
            flags.append("student_signatures")
    return names, notes


def archived_credit(record, dateline):
    """Retain an earlier contributor credit when migration left a house account."""
    if (
        record.get("byline") not in GENERIC
        or (record["authors"] and record["authors"] != [record["byline"]])
        or record["genre"] not in {"editorial", "opinion", "column", "satire"}
    ):
        return ""
    match = (
        re.match(rf"^Posted by ({PRINTED_NAME}) on \w+day,", dateline)
        or re.match(
            rf"^By ({PRINTED_NAME}) Published [A-Z][a-z]+ \d\d?, \d{{4}}$", dateline
        )
        or re.fullmatch(rf"({PRINTED_NAME}) — [A-Z][a-z]+ \d\d?, \d{{4}}", dateline)
    )
    if not match or match[1] in GENERIC:
        return ""
    name = match[1]
    if name == "Editorial Board":
        return name
    if emerald.POSITION.search(name) or re.search(
        r"\b(?:Emerald|Freelance|News|Submissions|Board|Sports|Press|Media|Desk)\b",
        name,
    ):
        return ""
    return name


def submission_bio(title, paragraphs, dateline):
    """Check the contributor's name and role under a shared submission account."""
    heading = re.fullmatch(rf"UO Adjunct Instructor ({PRINTED_NAME}) on .+", title)
    if (
        not heading
        or not dateline.startswith("Posted by Emerald Submissions on ")
        or len(paragraphs) < 4
        or paragraphs[-2] != "***"
        or not any(re.search(r"\bI\b", p) for p in paragraphs[:-2])
    ):
        return ""
    bio = re.match(
        rf"({PRINTED_NAME})(?:, a former [^,]{{3,80}},)? is an adjunct instructor in ",
        paragraphs[-1],
    )
    return heading[1] if bio and bio[1] == heading[1] else ""


def signed_heading(title, byline):
    return (
        ":" in title
        and byline not in GENERIC
        and len(byline.split()) >= 2
        and title.partition(":")[0].casefold().replace("’", "'")
        == byline.split()[-1].casefold().replace("’", "'")
    )


def word_sequence(value):
    return re.findall(r"\w+", value.casefold())


def remove_navigation(body):
    """A 2012 page template puts a list of category links inside the prose."""
    panel = body.select_one(":scope > div.well.well-small.pull-left > ul.nav.nav-list")
    if not panel or text(panel.select_one("li.nav-header")) != "Related":
        return False
    links = panel.select("li.infobox-link a[href]")
    if not links or not all(
        link.get("href", "").startswith(PREFIX) and "tag" in link.get("rel", [])
        for link in links
    ):
        return False
    if "".join(panel.stripped_strings) != "Related" + "".join(
        "".join(a.stripped_strings) for a in links
    ):
        raise ParseError("unrecognized text in archived related links")
    panel.decompose()
    return True


def remove_legacy_footer(body):
    """Drop a trailing series of topic links and the older sharing widget."""
    share = body.select_one(":scope > div.snap_nopreview.sharing.robots-nocontent")
    if share and text(share.select_one(".sharing_label")) == "Share this:":
        share.decompose()
    last = body.find_all(recursive=False)
    if (
        not last
        or last[-1].name != "p"
        or not text(last[-1]).startswith("Related topics:")
    ):
        return
    topics = last[-1]
    links = topics.select("a[href]")
    if (
        not links
        or not all(
            "tag" in link.get("rel", [])
            and (match := CAPTURE.fullmatch(link["href"]))
            and match[3].startswith("/topics/")
            for link in links
        )
        or "".join(text(topics).split())
        != "Relatedtopics:" + ",".join("".join(text(link).split()) for link in links)
    ):
        raise ParseError("unrecognized archived topic links")
    topics.decompose()


def legacy_header(article):
    """The early template gives a full date and post categories on the story."""
    classes = set(article.get("class", []))
    if not (
        {"post", "type-post", "status-publish", "single", article["id"]} <= classes
        and re.fullmatch(r"post-\d+", article["id"])
    ):
        raise ParseError("unexpected archived post container")
    title = text(article.select_one(":scope > .entry-title"))
    meta = article.select_one(":scope > .entry-meta")
    if not meta or len(meta.select(".timestamp .entry-date")) != 1:
        raise ParseError("missing archived dateline")
    author = text(meta.select_one(".byline .author"))
    day = text(meta.select_one(".timestamp .entry-date"))
    if text(meta) != (f"By {author} " if author else "") + f"Published {day}":
        raise ParseError("ambiguous archived dateline")
    subjects = []
    if "category-opinion" in classes:
        subjects = [v for k, v in DESKS.items() if "category-" + k in classes]
        subjects.append("Opinion")
    return title, meta, author, subjects


def bookmark_header(article, replay):
    """Check the later archives account, dated self-link and embedded footer."""
    classes = article.get("class", [])
    ids = [name for name in classes if re.fullmatch(r"post-\d+", name)]
    desks = article.select(":scope > .vw-post-categories a[rel~=category]")
    opinion_links = [link for link in desks if text(link) == "Opinion"]
    bodies = article.select(":scope > .entry-content")
    if (
        len(ids) != 1
        or article.get("id", ids[0]) != ids[0]
        or "status-publish" not in classes
        or "category-opinions" not in classes
        or len(opinion_links) != 1
        or not (desk := CAPTURE.fullmatch(opinion_links[0].get("href", "")))
        or desk[3] != "/section/opinions/"
        or len(bodies) != 1
    ):
        raise ParseError("unexpected archived opinion template")
    # Both templates use the same WordPress post identifier. In the later
    # template it moved from the id attribute to the class list.
    article["id"] = ids[0]
    nodes = bodies[0].find_all(recursive=False)
    heads = article.select(":scope > h1.entry-title")
    if heads:
        # On pages with a featured image the headline precedes the article.
        # Read the left-hand metadata only. The other side contains counters.
        meta = article.select_one(":scope > .vw-post-meta > .vw-post-meta-left")
        if len(heads) != 1 or not meta or bodies[0].select_one("h1.entry-title"):
            raise ParseError("unexpected archived heading")
        title = text(heads[0])
        leading = []
    elif (
        len(nodes) >= 7
        and nodes[0].name == "h1"
        and "entry-title" in nodes[0].get("class", [])
        and "vw-post-meta" in nodes[1].get("class", [])
    ):
        title = text(nodes[0])
        meta = nodes[1]
        leading = nodes[:2]
    else:
        raise ParseError("unexpected archived heading")
    writer = text(meta.select_one("a.author[rel~=author]"))
    dates = meta.select("a.vw-post-date[rel~=bookmark]")
    printed = text(meta)
    if (
        not re.fullmatch(PRINTED_NAME, writer)
        or len(dates) != 1
        or dates[0].get("href","").rstrip("/") != replay.rstrip("/")
        or printed != writer + " — " + text(dates[0])
    ):
        raise ParseError("unexpected archived bookmark")
    if len(nodes) < 5:
        raise ParseError("missing archived article body")
    heading, prompt, comments, related = nodes[-4:]
    if (
        heading.name != "h3"
        or text(heading) != "Comments"
        or prompt.name != "p"
        or text(prompt) != "Tell us what you think:"
        or "fb-comments" not in comments.get("class", [])
        or "yarpp-related" not in related.get("class", [])
        or not text(related).startswith("Related posts:")
    ):
        raise ParseError("unexpected archived comments boundary")
    for node in [*leading, *nodes[-4:]]:
        node.decompose()
    return title, printed, writer, ["Opinion", *[text(link) for link in desks if text(link) and text(link)!="Opinion"]]


def migrated_copy(
    store, site, row, title, evidence, paragraphs, page, retrieved, labels=()
):
    """Match a moved article by its heading, publication window and body.

    The migrated feed sometimes shifts displayed dates by one day. Keep both
    sets of evidence. Prefer the contemporary dateline only after verifying
    the weekday, dated permalink and identity of the full text. If migration
    changed the slug, every word must match in order.
    """
    day = date.fromisoformat(evidence["dateline"])
    slug = urlsplit(row["url"]).path.rstrip("/").split("/")[-1]
    matches = []
    for prior in store.db.execute(
        """
            SELECT id,url FROM articles WHERE school=? AND year=? AND
            abs(julianday(published)-julianday(?))<=1""",
        (site.key, day.year, day.isoformat()),
    ):
        if not site.is_article(prior["url"]):
            continue
        other = store.article(prior["id"])
        if (
            title.replace("’","'") != other["title"].replace("’","'")
            or not other["source_matches"]
        ):
            continue

        a, b = word_sequence(other["body"]), word_sequence(" ".join(paragraphs))
        if len(a) < 20 or len(b) < 20:
            continue
        if urlsplit(prior["url"]).path.rstrip("/").split("/")[-1] != slug:
            if len(a) >= 50 and a == b:
                matches.append((prior["url"], other, digest(" ".join(b))))
            continue

        def phrases(seq):
            return set(zip(*(seq[i:] for i in range(5))))

        left, right = phrases(a), phrases(b)
        if len(left & right) >= 0.85 * max(len(left), len(right)):
            matches.append((prior["url"], other, ""))
    if len(matches) != 1:
        return ""
    url, other, sequence_hash = matches[0]
    original = json.loads(other["date_evidence"])
    if original.get("archived_source") and original["archived_source"] != page.url:
        raise ParseError("conflicting archive references on migrated article")
    original.update(
        archived_source=page.url,
        archived_hash=digest(page.body),
        archived_retrieval=retrieved,
        archive_dateline=evidence["archive_dateline"],
        capture=evidence["capture"],
        archived_permalink=evidence["url"],
    )
    flags = set(other["review_flags"]) | {"archive_date_check"}
    if title != other["title"]:
        original["archived_headline"] = title
        flags.add("archived_apostrophe_variant")
    desks = [name for name in labels if name in DESKS.values()]
    if desks:
        original["archived_desks"] = desks
        flags.add("archive_desk_check")
        other["section_labels"] = list(
            dict.fromkeys([*other["section_labels"], *desks])
        )
        if not other["subsection"] and other["genre"] == "opinion":
            other["subsection"] = desks[0]
    if sequence_hash:
        original["archived_words_hash"] = sequence_hash
        flags.add("changed_archive_slug")
    if other["published"] != day.isoformat():
        original["migrated_day"] = other["published"]
        if "dateline" in original:
            original["migrated_dateline"] = original["dateline"]
        original["dateline"] = other["published"] = day.isoformat()
        other["date_source"] = "dateline"
        flags.update(["conflicting_dates", "archived_dateline"])
    if name := archived_credit(other, evidence["archive_dateline"]):
        other["authors"] = [name]
        flags.add("author_in_archived_byline")
        if name == "Editorial Board":
            flags.add("signed_by_editorial_board")
            other["subsection"] = other["subsection"] or "Editorials"
        elif signed_heading(title, name) and other["genre"] == "opinion":
            flags.add("signed_column")
            other["subsection"] = other["subsection"] or "Columns"
    elif (
        other["byline"] in GENERIC
        and (not other["authors"] or other["authors"] == [other["byline"]])
        and (name := submission_bio(title, paragraphs, evidence["archive_dateline"]))
        and name
        == submission_bio(title, other["paragraphs"], evidence["archive_dateline"])
    ):
        other["authors"] = [name]
        flags.update(["author_in_bio", "archived_submission", "guest_submission"])
        other["subsection"] = other["subsection"] or "Guest Viewpoint"
    other["review_flags"] = sorted(flags)
    if flags & {
        "author_in_archived_byline",
        "archived_submission",
        "archive_desk_check",
    }:
        merge_sections(site, other, [])
    other["extraction_status"] = "review"
    other["date_evidence"] = json.dumps(original, sort_keys=True, ensure_ascii=False)
    store.save_article(other, url)
    return store.save_article(other, row["url"])


def check_dates(article, evidence):
    flags = set(article["review_flags"])
    migrated = "archive_date_check" in flags
    recovered = article["extraction_method"] == "html:emerald-archive"
    if not (
        migrated or recovered or "web_archive" in flags or "archived_source" in evidence
    ):
        return
    if (
        article["institution"] != "uoregon"
        or migrated == recovered
        or recovered != ("web_archive" in flags)
    ):
        raise ValueError("inconsistent archive provenance")
    capture = evidence.get("archived_source") if migrated else article["source_archive"]
    when, original, _ = unpack_url(capture or "")
    day = original_day(evidence.get("archive_dateline", ""), original, when)
    if "archived_apostrophe_variant" in flags or "archived_headline" in evidence:
        earlier = evidence.get("archived_headline")
        if (
            not migrated
            or "archived_apostrophe_variant" not in flags
            or not isinstance(earlier,str)
            or earlier == article["title"]
            or earlier.replace("’","'") != article["title"].replace("’","'")
        ):
            raise ValueError("archived headline mismatch")
    if "archive_desk_check" in flags or "archived_desks" in evidence:
        desks = evidence.get("archived_desks")
        if (
            not migrated
            or "archive_desk_check" not in flags
            or not isinstance(desks, list)
            or not desks
            or any(
                d not in DESKS.values() or d not in article["section_labels"]
                for d in desks
            )
        ):
            raise ValueError("archived desk evidence mismatch")
    if "changed_archive_slug" in flags or "archived_words_hash" in evidence:
        sequence = word_sequence(article["body"])
        if (
            not migrated
            or "changed_archive_slug" not in flags
            or len(sequence) < 50
            or digest(" ".join(sequence)) != evidence.get("archived_words_hash")
        ):
            raise ValueError("archived word sequence mismatch")
    if "author_in_archived_byline" in flags:
        name = archived_credit({**article, "authors": []}, day["archive_dateline"])
        if not migrated or not name or article["authors"] != [name]:
            raise ValueError("archived contributor evidence mismatch")
    if "archived_submission" in flags:
        name = submission_bio(
            article["title"], article["paragraphs"], day["archive_dateline"]
        )
        if not migrated or not name or article["authors"] != [name]:
            raise ValueError("archived biography evidence mismatch")
    if (
        day["dateline"] != article["published"]
        or evidence.get("capture") != day["capture"]
        or evidence.get("archived_permalink" if migrated else "url")
        != article["published"]
        or (
            migrated
            and not re.fullmatch("[0-9a-f]{64}", evidence.get("archived_hash", ""))
        )
        or (
            recovered
            and (article["original_url"] != original or article["final_url"] != capture)
        )
    ):
        raise ValueError("archived publication evidence mismatch")


def save(store, site, row, page, retrieved):
    if row["kind"] == cdx.KIND:
        host(site, row["series"])
        return catalog(store, site, row, page, retrieved)
    soup, when, original, path = document(site, row, page)
    if row["kind"] == INDEX:
        return listing(store, site, row, page, soup, path)
    if (
        row["kind"] != "article"
        or site.url(unpack_url(row["series"])[1]).rstrip("/") != row["url"].rstrip("/")
        or not ARTICLE.fullmatch(path)
    ):
        raise ParseError("capture does not match article")
    # Early issues can lack Open Graph fields. The publisher's canonical
    # link still identifies the exact story. All declared versions must agree.
    targets = {original.rstrip("/"), page.url.rstrip("/")}
    canonical = soup.select("link[rel~=canonical]")
    identity = [link.get("href", "") for link in canonical]
    identity.extend(
        clean(tag.get("content"))
        for tag in soup.select('meta[property="og:url"], meta[name="og:url"]')
    )
    if (
        not identity
        or len(canonical) > 1
        or any(value.rstrip("/") not in targets for value in identity)
    ):
        raise ParseError("canonical URL disagrees with capture")
    articles = soup.select(
        '#content article[id^="post-"], #content > div.post[id^="post-"], '
        ".vw-page-content > article.post.type-post"
    )
    if len(articles) != 1:
        raise ParseError("expected one archived article")
    article = articles[0]
    legacy = article.name == "div"
    if legacy:
        title, box, byline, subjects = legacy_header(article)
    elif "vw-page-content" in article.parent.get("class", []):
        title, box, byline, subjects = bookmark_header(article, page.url)
    else:
        title = text(article.select_one(".entry-header .entry-title"))
        box = article.select_one(
            ".entry-header .author-box, .entry-header > .well.well-small"
        )
        byline = text(box.select_one("a")) if box else ""
        subjects = []
    evidence = original_day(box, original, when)
    labels = matched_labels(store, site, row, article, title)
    flags = ["web_archive"]
    if labels:
        flags.append("archive_card_match")
    if subjects:
        flags.append("archive_post_categories")
        labels = list(dict.fromkeys([*subjects, *labels]))
    section = labels[0] if labels else ""
    explicit = SUBJECT.match(title)
    signed = section == "Community" and signed_heading(title, byline)
    body = article.select(".entry-content")
    if len(body) != 1:
        raise ParseError("missing archived article body")
    if legacy:
        remove_legacy_footer(body[0])
    if remove_navigation(body[0]):
        flags.append("archived_navigation_removed")
    source = "".join(clean(body[0].get_text()).split())
    emphasized = [text(e) for e in body[0].select("p > em, p > strong") if text(e)]
    paragraphs = paragraphs_from(body, site, title)
    matched = source_check(source, paragraphs)
    if matched:
        alias = migrated_copy(
            store, site, row, title, evidence, paragraphs, page, retrieved, labels
        )
        if alias:
            return alias
    subtype = community_format(section, title, byline, paragraphs, flags)
    if section not in {"Opinion", *DESKS.values()} and not (
        explicit or signed or subtype
    ):
        raise Excluded("no independent opinion label on archived story")
    if not paragraphs:
        raise ParseError("missing archived article body")
    if not matched:
        raise ParseError("archived paragraph order mismatch")
    if explicit:
        labels.append(explicit[0][:-1].strip())
    if signed:
        flags.append("signed_column")
    paragraphs, notices = separate_notices(site, paragraphs)
    authors, notes = credits(
        byline,
        paragraphs,
        flags,
        letter=section == LETTERS or title.startswith("Letter:"),
        emphasized=emphasized,
    )
    if (
        not authors
        and section == LETTERS
        and byline == "Emerald"
        and title.startswith("Letter:")
        and len(paragraphs) >= 3
        and len(emphasized) < 2
        and paragraphs[-2].endswith((".", "!", "?"))
        and len(paragraphs[-2].split()) >= 4
        and len(paragraphs[-1].split()) == 2
        and re.fullmatch(PRINTED_NAME, paragraphs[-1])
        and not emerald.POSITION.search(paragraphs[-1])
        and not re.search(
            r"\b(?:Council|Board|Sports|Office|Party|Team|Services|Staff|Emerald|Club|Society|Senate|Department|Association|Union|Committee)\b",
            paragraphs[-1],
        )
    ):
        authors = [paragraphs[-1]]
        flags.append("standalone_letter_signature")
    a = build_record(
        site,
        original=original,
        canonical=row["url"],
        final=page.url,
        title=title,
        subtitle=None,
        byline=byline,
        authors=authors,
        paragraphs=paragraphs,
        section=section or labels[0],
        subsection="Columns" if signed else subtype,
        labels=list(dict.fromkeys(labels)),
        evidence=evidence,
        flags=flags,
        method="html:emerald-archive",
        archive=page.url,
        retrieved=retrieved,
        source_hash=digest(page.body),
        source_matches=True,
        publisher_notes=[*notices, *notes],
    )
    return store.save_article(a, row["url"])
