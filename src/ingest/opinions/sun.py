"""Evidence preserved in The Cornell Daily Sun's uncategorized archive."""

import html
import re
from datetime import date, timedelta
from urllib.parse import urlencode

# The active opinion index resumes during September 2015.
LAST_MONTH = "2015-09"
NO_EVIDENCE = "no opinion evidence in archive search"
SEARCH_LABEL = "Archive search"
ARCHIVE_ACCOUNT = "By The Cornell Daily Sun"

FORMATS = (
    (
        "Letters to the Editor",
        r"^(?:(?:an? )?(?:letters? (?:to|from) the editors?\b|open letter\b)|letters?(?=\s*[:|]))",
    ),
    ("Editorials", r"^(?:(?:The )?Sun |Staff )?Editorial(?:s| Board)?\s*[:|—–-]"),
    ("Guest Room", r"^(?:Guest Room|Guest Column|Guest Opinion)\s*[:|—–-]"),
    ("Op-Ed", r"^Op[ -]?Ed\s*[:|—–-]"),
    ("Opinion", r"^Opinion\s*[:|—–-]"),
    ("Columns", r"^(?:Column|Sex on Thursdays?)\s*[:|—–-]"),
)
# These notices describe a regular column's publication schedule. A passing
# reference to a columnist or to opinion in a news report is insufficient.
SCHEDULE = re.compile(
    r"\b(?:appears?|runs?) (?:on )?(?:(?:(?:alternate|alternating|every(?: other)?) )?"
    r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)s?|"
    r"periodically|monthly|weekly|biweekly|every other week)"
    r"(?: (?:this|during the|throughout the) (?:semester|term|year))?[.!]?(?:\s|$)",
    re.IGNORECASE,
)
OTHER_DESK = re.compile(
    r"\b(?:sports|arts|science|dining|food|entertainment) (?:column(?:ist)?s?|blogger)\b"
    r"|\b(?:arts|sports|dining|daze)(?:-editor)?@cornellsun\.com\b",
    re.IGNORECASE,
)
COLUMN_HEAD = re.compile(r"^([A-ZÀ-ÖØ-Þ][A-ZÀ-ÖØ-Þ’'\-]{1,32})\s*\|")
CREDIT = re.compile(
    r"^(?:By|BY) ([A-ZÀ-ÖØ-Þ][A-ZÀ-ÖØ-Þ.\-’']+(?:(?:,? (?:and|&))? [A-ZÀ-ÖØ-Þ][A-ZÀ-ÖØ-Þ.\-’']+){0,10})$"
)
ORIGINAL = re.compile(r"^Original Author:\s*([^:]{2,120})$")
BOARD = re.compile(
    r"^(?:The )?(?:(?:Cornell Daily )?Sun )?Editorial Board$", re.IGNORECASE
)
HEADLINE_TAG = re.compile(r"</?(?:strong|em|s|i|b)>", re.IGNORECASE)
HEADLINE_ENTITY = re.compile(
    r"&(?:amp|nbsp|quot|[rl][sd]quo|[nm]dash|#(?:[0-9]{1,6}|x[0-9a-f]{1,6}));",
    re.IGNORECASE,
)


def headline_text(title):
    """Render one layer of escaped copy-desk formatting, preserving all words."""
    tags = []
    for match in HEADLINE_TAG.finditer(title):
        tag = match[0].lower()
        if tag.startswith("</"):
            if not tags or tags.pop() != tag[2:-1]:
                return title
        else:
            tags.append(tag[1:-1])
    if tags:
        return title
    plain = HEADLINE_TAG.sub("", title)
    plain = HEADLINE_ENTITY.sub(lambda m: html.unescape(m[0]), plain)
    return " ".join(plain.split()) or title


def search_periods(year):
    if 2010 <= year <= 2014:
        return [f"{year}-{number:02}" for number in range(1, 13)]
    if year == 2015:
        # The first eight months have very few indexed articles. A grouped
        # search supplies an explicit total where individual months go blank.
        return ["2015-01", LAST_MONTH]
    return []


def search_range(month):
    if month == "2015-01":
        return "2015-01-01", "2015-09-01"
    first = date.fromisoformat(month + "-01")
    following = (first + timedelta(days=32)).replace(day=1)
    return first.isoformat(), following.isoformat()


def search_url(site, month, page=1, *, size=20):
    if page < 1 or size not in (20, 60):
        raise ValueError("unexpected Sun archive page or size")
    first, following = search_range(month)
    params = {
        "a": 1,
        "s": "",
        "ti": "",
        "ts": first,
        "te": following,
        "au": "",
        "tg": "",
        "ty": "article",
        "o": "date",
        "dir": "desc",
    }
    if page > 1 or size != 20:
        params.update(page=page, per_page=size)
    return site.url("/search?" + urlencode(params))


def evidence(title, body):
    """Return a genre label and the basis for it, independently on each page."""
    title = headline_text(title)
    for label, pattern in FORMATS:
        if re.match(pattern, title, re.IGNORECASE):
            return label, "classified_by_headline"
    lines = [line.strip() for line in body.splitlines() if line.strip()]
    if not lines:
        return None
    if re.match(r"^(?:To the|Dear) Editors?[:,]", lines[0], re.IGNORECASE):
        return "Letters to the Editor", "letter_salutation"
    if (credit := ORIGINAL.fullmatch(lines[-1])) and BOARD.fullmatch(credit[1]):
        return "Editorials", "signed_by_editorial_board"
    if title == "Editorials Through the Decades" and lines[0].startswith(
        "Throughout the last 130 years, The Sun editorial board"
    ):
        return "Editorials", "editorial_retrospective"
    if re.fullmatch(r"The Sun Endorses(?:…|\.{3}|:)?", title) and re.match(
        r"^FOR [A-Z ]+: \S", lines[0]
    ):
        return "Editorials", "masthead_endorsement"
    if re.search(
        r"\bwe editors of the (?:newly elected )?\d{2,3}(?:st|nd|rd|th) Editorial Board\b",
        lines[0],
    ):
        return "Editorials", "signed_by_editorial_board"
    end = " ".join(lines[-3:])[-480:]
    if OTHER_DESK.search(end):
        return None
    if re.match(r"^KVETCH(?:!|:|\s*\|)", title):
        return "Opinion", "archived_opinion_series"
    if credit and re.search(
        r"\b(?:special edition )?column syndicated to college (?:media outlets|newspapers)\b",
        end,
        re.IGNORECASE,
    ):
        return "Columns", "syndicated_column"
    if credit and re.search(
        r"\bFeedback may be sent to opinion@cornellsun\.com\. .{1,70} appears once this semester\.",
        end,
        re.IGNORECASE,
    ):
        return "Columns", "opinion_contact_note"
    if re.search(r"\bGuest Room (?:appears?|runs?)\b", end, re.IGNORECASE):
        return "Guest Room", "column_schedule"
    if SCHEDULE.search(end) and (
        re.search(
            r"\b(?:semester|column|semesterly)\b|@cornell(?:sun)?\.", end, re.IGNORECASE
        )
    ):
        return "Columns", "column_schedule"
    if re.search(
        r"\b(?:public-editor|opinion)@cornellsun\.com\b", end, re.IGNORECASE
    ) and (
        re.search(r"\b(?:can|may) be (?:reached|contacted) at\b", end, re.IGNORECASE)
    ):
        return "Opinion", "opinion_contact_note"
    if credit and re.search(
        r"\bemail(?:ing)? me at public-editor@cornellsun\.com\b", body, re.IGNORECASE
    ):
        return "Opinion", "opinion_contact_note"
    if re.search(
        r"\b(?:I (?:became|am|was) an opinion columnist|"
        r"my \d+(?:st|nd|rd|th) and final column as The Sun[’']s public editor)\b",
        lines[0][:600],
        re.IGNORECASE,
    ):
        return "Columns", "classified_by_self_description"
    if (
        re.match(r"^Sun Opinion\s*[:|—–-]", title)
        and credit
        and re.search(r"\bopinion columnist\b", lines[0], re.IGNORECASE)
    ):
        return "Opinion", "classified_by_headline"
    if credit and re.search(
        r"\bI (?:initially )?(?:decided|was invited) to write (?:this|a) guest column\b",
        body[:900],
        re.IGNORECASE,
    ):
        return "Guest Room", "classified_by_self_description"
    if (
        (heading := COLUMN_HEAD.match(title))
        and (name := CREDIT.match(lines[0]))
        and name[1].endswith(" " + heading[1])
        and re.search(
            r"\b(?:my|this|last|first|previous) column\b|\b(?:as )?an? (?:opinion )?columnist\b",
            body,
            re.IGNORECASE,
        )
    ):
        return "Columns", "signed_column"
    if (
        credit
        and not re.search(
            r"\b(?:sports|daze|fashion|dining|arts (?:section|writer))\b",
            body,
            re.IGNORECASE,
        )
        and re.search(
            r"\b(?:my (?:first |last |final |previous )?column|(?:first|last|final) column of my Cornell career|as (?:an? )?(?:Sun |opinion )?columnist)\b",
            body[:850],
            re.IGNORECASE,
        )
    ):
        return "Columns", "classified_by_self_description"
    return None


def printed_credit(paragraphs):
    """Read literal migration credits without guessing names from a headline."""
    if len(paragraphs) < 2:
        return None
    if printed := ORIGINAL.fullmatch(paragraphs[-1]):
        return -1, printed[1]
    if printed := CREDIT.fullmatch(paragraphs[0]):
        return 0, printed[1]
    return None


# An uploader credit on the migrated site is sometimes the only public
# byline. A contributor's own name can still appear in a closing bio.
DESK_ACCOUNTS = {"Opinion Department", "Guest Author", "The Cornell Daily Sun"}
CLASS_SUFFIX = r"(?:grad|[ʼʹ‘’′']\d\d)"
PRONOUNS = r"\((?:he|she|they)/(?:him|her|them)(?:/(?:his|hers|theirs))?\)"
CLOSING_NAME = re.compile(
    rf"^(?:Professor |Dr\. )?(.{{3,80}}?)(?: {CLASS_SUFFIX})?(?: {PRONOUNS})? is (?:currently )?(?:an? )?(.+)$"
)
APPARENT_GROUP = re.compile(
    r"\b(?:Association|Club|Office|Community|Union|Faculty|Group|Coalition|Workers|"
    r"Department|Board|Council|Committee|University|Team|Party|Society|Movement|"
    r"Editorial|President|Professor|The|Student|Students|Assembly|Anonymous|Organization)\b"
)
BIO_CONTACT = re.compile(
    r"\b(?:can|may) be (?:contacted|reached)|\breach (?:him|her|them) at\b|"
    r"\b(?:comments|feedback|questions|responses) (?:can|may|should) be sent|"
    r"\b(?:appears|runs) (?:every|alternate|on|weekly)\b",
    re.IGNORECASE,
)
SERIES_HEADING = re.compile(
    r"(?:Guest Room|Guest Column|Sex on Thursdays?|Student Assembly Viewpoint|"
    r"Trustee Viewpoint|Amplify!|Letters? to the Editor)",
    re.IGNORECASE,
)


def separate_link_words(node):
    """Migrated prose sometimes links each word in a phrase to a different page."""
    changed = False
    for p in node.select(":scope > p:has(a + a + a + a)"):
        run = []
        for child in [*p.children, None]:
            if (
                child
                and child.name == "a"
                and child.get("href")
                and child.string
                and child.string.isalpha()
            ):
                run.append(child)
                continue
            if len(run) >= 4 and len({a["href"] for a in run}) == len(run):
                for link in run[1:]:
                    link.insert_before(" ")
                changed = True
            run = []
    return changed


def recover_blocks(node, title, names, name_pattern, flags):
    if separate_link_words(node):
        flags.append("separated_link_words")
    if re.match(r"^Letter to the Editor\b", title, re.IGNORECASE):
        signed = node.select(':scope > div[dir="auto"][style*="text-align: right"]')
        if len(signed) >= 2 and all(
            (strong := line.select_one(":scope > strong"))
            and strong.get_text(strip=True) == line.get_text(strip=True)
            and re.fullmatch(
                rf"{name_pattern} {CLASS_SUFFIX}", strong.get_text(strip=True)
            )
            for line in signed
        ):
            for line in signed:
                line.name = "p"
            flags.append("aligned_signatures")
    if len(names) != 1 or not re.fullmatch(name_pattern, names[0]):
        return
    for table in node.select(":scope > figure.wp-block-table"):
        cells = table.select("td")
        bio = " ".join(table.get_text().split())
        if (
            len(cells) == 1
            and not table.select_one("img, th, figcaption, iframe")
            and " ".join(cells[0].get_text().split()) == bio
            and len(bio) < 450
            and bio.startswith(names[0] + " is ")
            and BIO_CONTACT.search(bio)
        ):
            table.name = "p"
            table.string = bio
            flags.append("bio_in_table")


def closing_credits(title, paragraphs, name_pattern):
    """Return names and stated roles. Neither an email nor a surname supplies a name."""
    if len(paragraphs) < 2:
        return []
    if re.match(r"^Letters? to the Editor\b", title, re.IGNORECASE):
        signatures = []
        for line in reversed(paragraphs[1:]):
            match = re.fullmatch(rf"[—–-]?\s*({name_pattern}) {CLASS_SUFFIX}", line)
            if not match or APPARENT_GROUP.search(match[1]):
                break
            signatures.append((match[1], ""))
        if signatures:
            return signatures[::-1]
    heading = re.split(r"\s*[|:—–]\s*", title, maxsplit=1)[0].strip()
    results = []
    for line in reversed(paragraphs[1:]):
        if len(line) > 640 or not (match := CLOSING_NAME.fullmatch(line)):
            break
        name, role = match.groups()
        if (
            not re.fullmatch(name_pattern, name)
            or APPARENT_GROUP.search(name)
            or not any(c.islower() for c in name)
            or re.match(
                r"(?i)^(?:student[- ](?:run|led|organized)|organization|nonprofit|"
                r"group|coalition|association|committee|collective|team)\b",
                role,
            )
            or re.search(
                r"(?i)\bthe (?:team|group|organization) can be reached\b", role
            )
        ):
            break
        if (
            not results
            and not BIO_CONTACT.search(line)
            and heading.casefold() != name.split()[-1].casefold()
        ):
            return []
        elif (
            results
            and not BIO_CONTACT.search(line)
            and not re.search(
                r"\b(?:Cornell|professor|student|senior|junior|sophomore|freshman)\b",
                role,
                re.IGNORECASE,
            )
        ):
            break
        results.append((name, role))
    if not results:
        return []
    # A column heading must identify the author, or name a known series.
    # Avoid attributing a tribute or a story about someone to its subject.
    if not SERIES_HEADING.fullmatch(heading) and not any(
        name.casefold().endswith(" " + heading.casefold()) for name, _ in results
    ):
        return []
    return results[::-1]
