"""Deterministic extraction from publisher HTML and archival transcriptions."""

import html
import itertools
import json
import re
from copy import copy
from datetime import date, datetime, timedelta
from difflib import SequenceMatcher
from hashlib import sha256

from bs4 import BeautifulSoup

from .. import FIRST, LAST
from ..papers import aggie_signatures as aggie
from ..collect import snworks_search as dated
from ..papers import emerald_credits as emerald
from ..papers import penn_features as penn
from . import repeated_passages as repetition
from ..papers import sun_archive as sun
from ..papers import texan_firing_lines as texan
from .media_formats import media_only
from ..collect.publisher_client import Page
from ..config.newspaper_sites import Site, today, year_month_day
from ..storage.progress_store import digest, stamp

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
NON_TEXT = re.compile(
    r"^(?:cartoon|comic|illustration|photo gallery|podcast|video|crossword|poll)\s*[:|–—-]",
    re.IGNORECASE,
)
OPINION = re.compile(
    r"\b(?:opini[oó]ns?|editorials?|guest[ -](?:columns?|room|essays?|contributions?|submissions?|viewpoints?)|open letters?|letter[s]? (?:to|from)|op[ -]?eds?|columns?|viewpoints?|commentary|rebuttals?|perspectives?|submissions?)\b",
    re.IGNORECASE,
)
# Some migrated City on a Hill Press and Phoenix articles have no category.
# Check the actual publisher heading a second time on the article page.
LETTER_HEADING = re.compile(
    r"^(?:(?:an? )?(?:letters? (?:to|from) the editors?\b|open letter\b)|letters?(?=\s*:))",
    re.IGNORECASE,
)
NOISE = re.compile(
    r"^(?:advertisement|advertising|sponsored content|share this:?|related (?:stories|articles)|read more(?: here)?|"
    r"click here to subscribe|leave a reply|most read|sign up for (?:our|the) [^.!?]{0,50}newsletter[.!]?|"
    r"tweets by \w+|comments? powered by disqus|\[ad[^\]]*\])$",
    re.IGNORECASE,
)
BOILERPLATE = re.compile(
    r"^(?:Opinion articles represent the views of their author|Disclaimer: The views and opinions expressed by individual columnists|"
    r"The Cornell Daily Sun is interested in publishing|"
    r"Want to keep up with breaking news\?|Get the DP delivered straight|SEE MORE FROM .+:|The Dartmouth welcomes (?:letters|guest)|"
    r"The views expressed in this (?:article|column|piece) are (?:solely )?(?:those|the views) of (?:the|its) author)",
    re.IGNORECASE,
)
REMOVE = """
script,style,noscript,iframe,nav,aside,footer,form,button,figure,figcaption,video,audio,svg,canvas,
[hidden], [aria-hidden=true], [role=navigation], [role=complementary], .ad, .ads, .ad-container,
.advertisement, .advert, .inline-ad, .ad-wrapper, .wp-block-embed, .wp-caption, .wp-caption-text,
.related, .related-articles, .related-posts, .related-stories, .recommended, .recommendations, .comments,
#comments, .comment-form, .comment-content, .sharedaddy, .sharing, .social-links, .share-buttons, .newsletter-box,
.author-bio, .author-box, .author-info, .pp-multiple-authors-wrapper, .sno-story-body-media, .sno-story-photo-caption, .sno-story-card,
.sno-story-related, .sno-story-pullquote, .sno-story-staff-profile, .sno-story-ad, .storycredit, .caption,
.md-info-box, .donate-box, .td-a-rec, .td-post-sharing, .td-post-source-tags, .td-post-featured-image,
.td-post-related, .jp-relatedposts, .post-navigation, .entry-footer, .article-header, .article-footer,
.trendingheadline, .sidebar, .elementor-widget-share-buttons, .pullquote, .wp-block-pullquote,
[data-ad-slot], [id^='gpt-ad-'], [class*='advertisement-'], [class*='related-posts-']
"""
BLOCKS = "p,li,h2,h3,h4,h5,h6,blockquote,pre,.segment-heading,.segment-byline"


class ParseError(ValueError):
    """A recoverable failure, distinct from an intentional exclusion."""


class ImageOnly(ParseError):
    def __init__(self, image):
        self.image = image
        super().__init__("image-only post without accessible prose")


class Excluded(ValueError):
    """Positive evidence the page is out of scope."""


def clean(value):
    return " ".join(
        str(value or "").replace("\u200b", "").replace("\ufeff", "").split()
    )


def text(el):
    return clean(el.get_text(" ", strip=True)) if el else ""


def unique(items):
    return list(dict.fromkeys(x for x in items if x))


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


NEXUS_SATIRE = (
    r"Note: All [“\"]Morning Stack[”\"] articles are fictional.{0,150}stack of satire!$"
    r"|\*?This article is intended to be read purely as satire\.(?: Happy April Fool[’']s Day!)?$"
)
OREGON_SATIRE = (
    r"(?:Editor[’']s note: This satirical (?:piece|article|column) is part of (?:our|the Emerald[’']s)"
    r"|Disclaimer: This is a part of our satirical) [“\"]?Shallot[”\"]? series\."
    r".{0,35}content is unbelievabl[ey] fake\.$"
)


def genre(title, subsection, byline, notices=()):
    if "Title: Column" in notices and "Headline: " + title in notices:
        return "column"
    if any(
        re.fullmatch(NEXUS_SATIRE, p, re.IGNORECASE)
        or re.fullmatch(OREGON_SATIRE, p, re.IGNORECASE)
        for p in notices
    ):
        return "satire"
    if (
        subsection.casefold() in {"humor", "satire", "shallot"}
        or re.match(r"^(?:humor|satire)\s*:", title, re.IGNORECASE)
        or any(
            re.search(
                r"(?:this article is humor|this is a satirical piece|the following is a satirical article)",
                notice,
                re.IGNORECASE,
            )
            for notice in notices
        )
    ):
        return "satire"
    if subsection.casefold() in {"debates", "debate", "highlander write-off"}:
        return "debate"
    if subsection.casefold() in {"verbum ultimum", "verbum ultimums"}:
        return "editorial"
    if subsection.casefold() in {"firing lines", "letters to the editor"}:
        # A shared submissions desk can publish both letters and signed guest essays.
        if re.match(
            r"^Guest (?:Viewpoint|Column|Opinion|Essay|Commentary)\s*[:|—–-]",
            title,
            re.IGNORECASE,
        ):
            return "guest_essay"
        if not re.search(r"\bopen letter\b", title, re.IGNORECASE):
            return "letter"
    if re.match(r"^(?:The )?Yale Daily News\b", byline, re.IGNORECASE) and re.match(
        r"^News['’] View\s*:", title, re.IGNORECASE
    ):
        return "editorial"
    # A guest essay can be a response to a letter. Prefer the publisher's
    # heading to genre words in the title of the work being discussed.
    if re.match(
        r"^Guest (?:Opinion|Editorial|Commentary|Op[ -]?Ed)(?:\s*[:|—–-]| from\b|$)",
        title,
        re.IGNORECASE,
    ):
        if re.match(
            r"^Guest [^:|]+[:|]\s*(?:An? )?Open Letter\b", title, re.IGNORECASE
        ):
            return "open_letter"
        if re.match(
            r"^Guest [^:|]+[:|]\s*Letter (?:by|from|to)\b", title, re.IGNORECASE
        ):
            return "letter"
        return "guest_essay"
    if re.match(r"^Guest Letter\s*[:|—–-]", title, re.IGNORECASE):
        return "letter"
    for p in notices:
        if re.fullmatch(AGGIE_SENIOR_NOTE, p, re.IGNORECASE):
            return "column"
        if p.casefold() == "staff editorial" or EMERALD_BOARD.fullmatch(p):
            return "editorial"
        if re.match(
            r"Editor['’]s note: (?:For this regular column,|This column was submitted\b)",
            p,
            re.IGNORECASE,
        ):
            return "column"
        if re.match(
            r"Letters to the editor (?:represent|are not edited)", p, re.IGNORECASE
        ):
            return (
                "open_letter"
                if re.search(r"\bopen letter\b", title, re.IGNORECASE)
                else "letter"
            )
        if re.match(
            r"Guest (?:columns|articles) represent the views", p, re.IGNORECASE
        ):
            return "guest_essay"
        if re.match(r"Opinion columns represent the views", p, re.IGNORECASE):
            return "column"
    label = title + " " + subsection
    for name, pattern in (
        ("open_letter", r"\bopen letter\b"),
        (
            "letter",
            r"\bletters? (?:to|from) (?:the )?(?:editor|editors|community)\b|^letters?\s*[:|]|\bletters? (?:to|from)$|\bletters$",
        ),
        ("editorial", r"^(?:staff )?editorial(?:s| board)?\b|\beditorials?$"),
        (
            "guest_essay",
            (
                r"\bguest[ -](?:column|room|essay|submission|contribution|viewpoint|author)s?\b|"
                r"^guest opinion[ -]columns?\b|\bguest opinion[ -]columns?$|\bsubmissions?$|\bguest$"
            ),
        ),
        ("op_ed", r"\bop[ -]?eds?\b"),
        ("column", r"\bcolumns?(?:ist)?s?\b"),
        ("viewpoint", r"\bviewpoints?\b"),
        ("satire", r"\bsatire\b"),
    ):
        if re.search(pattern, label, re.IGNORECASE):
            return name
    if re.search(r"editorial board|board of editors", byline, re.IGNORECASE):
        return "editorial"
    if re.search(r"\bcolumnist\b", byline, re.IGNORECASE):
        return "column"
    if subsection.casefold() in {"sex on thursday", "sex on thursdays"} or re.match(
        r"^Sex on Thursdays?\s*[:|—–-]", title, re.IGNORECASE
    ):
        return "column"
    if re.match(r"^Guest\s*[:|]", title, re.IGNORECASE) or any(
        GUARDIAN_GUEST.match(note) for note in notices
    ):
        return "guest_essay"
    return "opinion"


STUDY_YEAR = r"(?:(?:first|second|third|fourth|fifth|sixth|1st|2nd|3rd|4th|5th|6th)[- ]year|freshman|sophomore|junior|senior)"
STUDENT_BIO = re.compile(
    r"^(?:member of the class of (\d{4})\b"
    r"|(?:(?:graduate|doctoral|master['’]s|ph\.?d\.?|undergraduate) )?student\b(?! (?:affairs|services|life) )"
    r"|undergraduate(?:[.,]|$| (?:in|from|studying|at|who)\b)"
    r"|(?:(?:college|engineering|wharton|nursing|rising|current)(?: and (?:college|engineering|wharton|nursing))? )?"
    + STUDY_YEAR
    + r"(?:$|[.,]| (?:and|in|studying|majoring|at|from|student|pursuing|concentrating|who)\b"
    r"| (?:[\w’'&/,-]+ ){1,9}(?:major|double major|student|undergraduate|minor)\b))",
    re.IGNORECASE,
)


def author_type(
    byline, subtitle, authors, paragraphs, kind, published="", notices=(), flags=()
):
    if "mixed_author_roles" in flags:
        return "unknown"
    if set(flags) & {
        "student_signatures",
        "student_in_publisher_note",
        "student_in_bio",
    }:
        return "student"
    if "signed_by_editorial_board" in flags or (
        "Staff Editorial" in notices and byline == "The Phoenix"
    ):
        return "editorial_board"
    if (
        kind == "editorial"
        and byline
        in {
            "The Cornell Daily Sun",
            "By The Cornell Daily Sun",
            "By Opinion Department",
        }
        and any(
            p.startswith(
                "The above editorial reflects the opinions of The Cornell Daily Sun."
            )
            and "penned collaboratively" in p
            and "Opinion Editor" in p
            for p in notices
        )
    ):
        return "editorial_board"
    if re.search(
        r"editorial board|edit board|board of editors", byline, re.IGNORECASE
    ) or (
        kind == "editorial"
        and re.fullmatch(r"(?:by )?(?:the )?opinion board", byline, re.IGNORECASE)
    ):
        return "editorial_board"
    if any(
        p.startswith("The views expressed below are those of students ")
        or (
            ", an anonymous UO graduate student, and not those of Emerald Media Group."
            in p
            and "author_in_publisher_note" in flags
        )
        or re.match(
            r"Editor['’]s note: The following student-written op-ed,", p, re.IGNORECASE
        )
        or (
            (credit := re.fullmatch(EMERALD_NAMED, p))
            and credit[1] in authors
            and credit[2] == "a student at the University of Oregon"
        )
        for p in notices
    ):
        return "student"
    if (
        re.search(
            r"\b(?:guest(?: writer| columnist| author| contributor)?|visiting (?:scholar|professor))\b",
            byline,
            re.IGNORECASE,
        )
        or "guest_submission" in flags
    ):
        return "guest"
    if re.search(
        r"\b(?:undergraduate|graduate student|student writer|student columnist)\b",
        byline,
        re.IGNORECASE,
    ):
        return "student"
    # A guest essay can be written by students. Require evidence for every
    # named contributor before assigning the whole group the student role.
    students = set()
    printed = [name.casefold().replace("’", "'") for name in authors]
    surnames = [name.split()[-1] for name in printed if name.split()]
    closing = max(3, min(12, len(authors) + 1))
    bio_lines = []
    for line in paragraphs[:2] + paragraphs[-closing:]:
        text = line.casefold().replace("’", "'")
        first, _, _ = text.partition(" is ")
        if first not in printed and first not in surnames:
            continue
        bio_lines.append(text)
        if len(authors) > 1:
            # Multiple biographies can share one paragraph. Keep the original
            # line intact so a middle initial cannot truncate the first name.
            for match in re.finditer(
                r"(?:(?<=[.!?])\s+|\band\s+)(?=[^\n]{2,80} is )", text
            ):
                bio_lines.append(text[match.end() :])
    for name in printed:
        if len(name.split()) < 2:
            continue
        # Some schools close columns with only the surname, major and class year.
        full, last = name, name.split()[-1]
        for p in bio_lines:
            who, _, bio = p.partition(" is ")
            if not bio or who not in (full, last):
                continue
            if who == last and surnames.count(last) != 1:
                continue
            bio = re.sub(r"^(?:currently )?(?:an? )?", "", bio)
            if (
                who == full
                and (match := STUDENT_BIO.match(bio))
                and (not match[1] or (published and match[1] >= published[:4]))
            ):
                students.add(name)
                break
            if re.match(
                r"^(?:[\w’'&/,-]+ ){0,12}(?:"
                + STUDY_YEAR
                + r"|student|undergraduate) (?:from|in the class of)\b",
                bio,
            ):
                students.add(name)
                break
    if students and students == set(printed):
        return "student"
    return "guest" if kind == "guest_essay" else "unknown"


def sun_contributors(title, byline, authors, paragraphs, published, flags):
    """Resolve a desk account only when the newspaper also credits contributors."""
    if (byline or authors) and (
        len(authors) != 1
        or authors[0] not in sun.DESK_ACCOUNTS
        or byline not in {authors[0], "By " + authors[0]}
    ):
        return authors
    credits = sun.closing_credits(title, paragraphs, PRINTED_NAME)
    if not credits:
        return authors
    flags.append("author_in_bio" if credits[0][1] else "author_in_signature")
    students = sum(
        1
        for _, role in credits
        if (m := STUDENT_BIO.match(role))
        and (not m[1] or (published and m[1] >= published[:4]))
    )
    if students == len(credits):
        flags.append("student_in_bio")
    elif students:
        flags.append("mixed_author_roles")
    return unique(name for name, _ in credits)


def unbylined_contributors(key, title, paragraphs, flags):
    """An absent byline can coexist with a signed headline, biography or letter."""
    if not paragraphs:
        return []
    heading, bar, _ = title.partition(" | ")
    last = paragraphs[-1]
    if (
        key == "upenn"
        and bar
        and (names := penn.printed_signatures(heading, paragraphs, PRINTED_NAME))
    ):
        flags.append("author_in_signature")
        if heading.startswith("Guest "):
            flags.append("guest_submission")
        return names
    if (
        key == "upenn"
        and bar
        and (m := re.fullmatch(rf"Guest [Cc]olumn by ({PRINTED_NAME})", heading))
    ):
        flags.extend(["author_in_headline", "guest_submission"])
        return [m[1]]
    if (
        key == "upenn"
        and bar
        and re.fullmatch(PRINTED_NAME, heading)
        and last.startswith(heading.upper() + " is ")
    ):
        flags.append("author_in_bio")
        return [heading]
    if key != "dartmouth" or len(paragraphs) < 3:
        return []
    if title in {"Editors' Note", "Editors’ Note"}:
        editors = []
        for p in reversed(paragraphs[1:]):
            m = re.fullmatch(
                rf"({PRINTED_NAME}), (Editor-in-Chief|Executive Editor)", p
            )
            if not m:
                break
            editors.append(m.groups())
        if len(editors) > 1 and editors[-1][1] == "Editor-in-Chief":
            flags.append("author_in_signature")
            return [name for name, role in reversed(editors)]
    if (
        title.startswith("Vox Clamantis:")
        and last.endswith(", The Dartmouth")
        and "Editor" in last
        and (m := re.fullmatch(rf"({PRINTED_NAME}) [’']\d\d", paragraphs[-2]))
    ):
        flags.append("author_in_signature")
        return [m[1]]
    if title.startswith("Letter to the Editor:"):
        signed = []
        for p in reversed(paragraphs[1:-1]):
            if not (m := re.fullmatch(rf"({PRINTED_NAME}) [’']\d\d", p)):
                break
            signed.append(m[1])
        signed.reverse()
        if len(signed) >= 2 and last.startswith(
            ", ".join(signed[:-1]) + " and " + signed[-1] + " "
        ):
            flags.append("author_in_signature")
            return signed
        if m := re.fullmatch(
            rf"({PRINTED_NAME}) [’']\d\d is (?:an? )?(?:senior |managing )?editor at the Dartmouth [\w ]+\.",
            last,
        ):
            flags.append("author_in_bio")
            return [m[1]]
    return []


def individual_authors(names):
    """Split joint credits only when every part looks like a complete personal name."""
    if len(names) != 1 or not re.search(r"\s+(?:and|&)\s+", names[0]):
        return names
    if re.search(
        r"\b(?:group|policy|staff|board|faculty|alumni|coalition|committee|association|president|editor|team|department|council|union|students|club|commission)\b",
        names[0],
        re.IGNORECASE,
    ):
        return names
    parts = re.split(r",?\s+(?:and|&)\s+|,\s+(?!and\s+|&\s+)", names[0])
    result = []
    for part in parts:
        part = re.sub(r"\s+\([\w/]+\)$", "", part)
        if not 2 <= len(part.split()) <= 5 or not all(
            word[0].isupper() and re.fullmatch(r"[\w.’'-]+", word)
            for word in part.split()
        ):
            return names
        result.append(part)
    return result


def meta(soup, key):
    item = soup.find("meta", attrs={"property": key}) or soup.find(
        "meta", attrs={"name": key}
    )
    return clean(item.get("content")) if item else ""


def bylines(site, soup, info):
    names = unique(text(node) for node in soup.select(site.author))
    if not names:
        raw = info.get("author") or []
        names = unique(
            clean(html.unescape(str(x.get("name", "") if isinstance(x, dict) else x)))
            for x in (raw if isinstance(raw, list) else [raw])
        )
    if not names:
        names = unique(
            clean(a.get("content")) for a in soup.select('meta[name="author"]')
        )
    names = [
        re.sub(r"^by\s+", "", x, flags=re.IGNORECASE) for x in names if 0 < len(x) < 250
    ]
    byline = ", ".join(names)
    if site.layout == "sno" and names:
        published = soup.select_one(
            ".sno-story-byline .byline-inner-container, .sno-story-byline"
        )
        if published:
            for timestamp in published.select(".time-wrapper"):
                timestamp.extract()
            actual = re.split(r"\s*[•·]\s*", text(published))[0]
            byline = actual.replace(" ,", ",") or byline
        else:
            # Older SNO templates place the role next to the linked name.
            # Keep it in the printed credit, separate from the list of authors.
            printed = [
                text(node).replace(" ,", ",")
                for node in soup.select(".storybyline:has(.sno-byline-title)")
                if any(text(a) in names for a in node.select("a.creditline"))
            ]
            if printed and all(any(name in p for p in printed) for name in names):
                byline = ", ".join(unique(printed))
    if site.layout == "snworks" and names:
        byline = "By " + byline
    return byline, individual_authors(names)


GUARDIAN_NAME = r"[A-Z][\w.’'-]+(?: [\w.’'-]+){1,4}?"
GUARDIAN_ROLE = (
    r"(?:(?:Senior |Associate )?(?:Staff|Contributing) [Ww]riter"
    r"|(?:Associate |Senior )?(?:Managing |Opinion |News |Features |Sports |Copy )?Editor"
    r"|Editor[- ]in[- ]Chief|Editorial Assistant)"
)
# Migrated pages vary: a missing space, a doubled period, a bare domain, an
# empty address, or a second writer.
GUARDIAN_ADDRESS = r" ?(?:\[email protected\]|[\w.-]*ucsd\.edu)?"
GUARDIAN_CONTACT = (
    rf"Readers can contact ({GUARDIAN_NAME}) at{GUARDIAN_ADDRESS}"
    rf"(?: and ({GUARDIAN_NAME}) at{GUARDIAN_ADDRESS})?\.{{0,2}}"
)
GUARDIAN_QUICK = re.compile(r"^Quick\s*Takes\b", re.IGNORECASE)
GUARDIAN_GUEST = re.compile(
    r"^(?:Editor[’']s note: )?This(?: piece| article)? is a guest submission\b",
    re.IGNORECASE,
)
FACULTY_INVITATION = r"Faculty members may sign this statement here, using their names or position titles\."


def faculty_signatures(paragraphs):
    """Some signers specify only their academic rank and department."""
    if paragraphs.count("Signed,") != 1:
        return []
    names = []
    for line in paragraphs[paragraphs.index("Signed,") + 1 :]:
        name, _, unit = line.partition(", ")
        if not unit:
            return []
        if re.fullmatch(r"(?:(?:Assistant|Associate) )?Professor", name):
            continue
        if not re.fullmatch(PRINTED_NAME, name):
            return []
        names.append(name)
    return unique(names)


def guardian_signatures(paragraphs, title):
    """Preserve the signatures in place so each column keeps its own credit."""
    names = []
    quick = GUARDIAN_QUICK.match(title)
    for i, line in enumerate(paragraphs):
        if len(line) > 100:
            continue
        line = line.lstrip("\u00ad")
        if (
            quick
            and line.endswith((" Staff", " Contributing"))
            and i + 1 < len(paragraphs)
            and re.match(r"^Writer\b", paragraphs[i + 1])
        ):
            line += " Writer"
        if i and re.fullmatch(GUARDIAN_ROLE, line):
            name = paragraphs[i - 1].lstrip("\u00ad—–- ").rstrip(",")
            if re.fullmatch(GUARDIAN_NAME, name):
                names.append(name)
            continue
        match = re.fullmatch(
            rf"(?:[—–-]+\s*({GUARDIAN_NAME}),? |({GUARDIAN_NAME}) // ){GUARDIAN_ROLE}",
            line,
        )
        if quick and not match:
            match = re.fullmatch(
                rf"(?:({PRINTED_NAME}?),? {GUARDIAN_ROLE}|[—–-]+\s*({PRINTED_NAME}))",
                line,
            )
        if match:
            names.append(match[1] or match[2])
    if len(names) >= 2 or quick:
        return unique(names)
    return []


def guardian_guest_credit(note):
    """Match a credited individual, leaving collective and mixed credits intact."""
    header = GUARDIAN_GUEST.match(note)
    if not header:
        return "", False
    m = re.match(
        rf" from (?:({STUDY_YEAR}) )?({PRINTED_NAME}?)(?=, | and UCSD scholars\.|$)",
        note[header.end() :],
    )
    if not m:
        return "", False
    bio = note[header.end() + m.end() :]
    student = bool(
        m[1]
        or re.match(
            rf", an? (?:current )?(?:{STUDY_YEAR} student|Ph\.?D\.? (?:student|candidate))\b",
            bio,
            re.IGNORECASE,
        )
    )
    return m[2], student


def guardian_editorial_reply(paragraphs, title):
    """Require both an address to the editors and a printed signature."""
    if len(paragraphs) < 2:
        return [], False
    if re.match(r"^Letters? to Editor\b", title, re.IGNORECASE):
        match = re.fullmatch(
            rf"[—–-]\s*({PRINTED_NAME}?) (?:[\w’'-]+ ){{1,3}}College, (?:freshman|sophomore|junior|senior)",
            paragraphs[-1],
        )
        if match:
            return [match[1]], True
    if (
        any(
            re.search(r"\bin the editorial you state\b", p, re.IGNORECASE)
            for p in paragraphs[:3]
        )
        and re.fullmatch(r"Alumn(?:us|a) [‘’']\d{2}", paragraphs[-1])
        and (match := re.fullmatch(rf"[—–-]\s*({PRINTED_NAME})", paragraphs[-2]))
    ):
        return [match[1]], False
    return [], False


def guardian_board_position(title, paragraphs):
    """Require a board credit or both an endorsement heading and board evidence."""
    if re.match(
        r"^(?:(?:(?:UCSD|The) )?Guardian )?Editorial Board(?:\s*:| Statement\b|[’']s Resolutions\b)",
        title,
        re.IGNORECASE,
    ):
        return True
    return bool(
        re.match(
            r"^(?:(?:The )?Guardian[’']s )?(?:\d{4}(?:[-–]\d{2})? )?"
            r"(?:A\.S\. (?:Council|Election)|San Diego Mayoral) Endorsements?\b",
            title,
            re.IGNORECASE,
        )
        and any(
            re.search(r"\bGuardian Editorial Board\b", p, re.IGNORECASE)
            for p in paragraphs
        )
    )


def guardian_board_members(paragraphs):
    """Stop at the end of the board roster, before any additional co-signers."""
    for index, line in enumerate(paragraphs):
        if line not in {
            "The UCSD Guardian Editorial Board:",
            "UCSD Guardian Editorial Board Members",
        }:
            continue
        members = []
        for entry in paragraphs[index + 1 :]:
            match = re.fullmatch(
                rf"({PRINTED_NAME}(?: and {PRINTED_NAME})?)(?:, | [—–] ){GUARDIAN_ROLE}s?",
                entry,
            )
            if not match:
                break
            members.extend(match[1].split(" and "))
        if len(members) > 1:
            return unique(members)
    return []


def guardian_credits(paragraphs, title):
    """Read a printed byline and any adjacent position lines before the prose."""
    if len(paragraphs) < 2:
        return None
    first, second, *rest = paragraphs
    if rest and re.fullmatch(r"By .{5,80}", first) and second == "Executive Board":
        return first + " " + second, [], rest
    if (
        len(paragraphs) >= 5
        and second == "A.S. President"
        and paragraphs[3].endswith(" Policy Analyst")
        and all(re.fullmatch(PRINTED_NAME, p) and p.isupper() for p in (first, rest[0]))
        and re.match(r"^Guest Commentary\b", title, re.IGNORECASE)
    ):
        return "\n".join(paragraphs[:4]), [first, rest[0]], paragraphs[4:]
    credit = re.fullmatch(rf"(?i:by) ({PRINTED_NAME})(, President, .{{2,65}})?", first)
    if not credit:
        return None
    n = 1
    if (
        rest
        and not credit[2]
        and re.fullmatch(
            r"(?:President, .{2,65}|A\.S\. (?:President-Elect|Campuswide Senator)"
            r"|Department of [\w ]{2,50}|Students for [\w ]{3,50}|Associate Vice President)",
            second,
        )
    ):
        n += 1
        if len(rest) >= 2 and rest[0].startswith("ASUCSD ") and len(rest[0]) < 60:
            n += 1
    if n == 1 and not (
        credit[2] or re.match(r"^Guest Commentary\b", title, re.IGNORECASE)
    ):
        return None
    return " ".join(paragraphs[:n]), [credit[1]], paragraphs[n:]


GUARDIAN_GREETING = re.compile(
    r"^(?:Dear (?:Guardian )?Editors?|To the Editors?)[,:](?:\s|$)", re.IGNORECASE
)


def guardian_student_role(role, published):
    """Read a position printed immediately beside a letter signature."""
    if STUDENT_BIO.match(role) or re.fullmatch(
        rf"(?:UC (?:[A-Z][\w'-]+ ){{1,3}}[Ss]tudent|"
        rf"(?:[A-Z][\w'-]+ ){{1,4}}College,? (?i:{STUDY_YEAR})|"
        rf"(?!Former |Incoming |Visiting )(?:[A-Z][\w'-]+ ){{1,4}}Graduate Student)",
        role,
    ):
        return True
    grad = re.fullmatch(
        r"[\w' -]+(?:College|School of [\w' -]+), Class of (\d{4})", role
    )
    return bool(grad and published and 0 <= int(grad[1]) - int(published[:4]) <= 5)


def guardian_letter_authors(paragraphs, published=""):
    """Find the signatures of one or more letters printed on the same page."""
    if not paragraphs or not GUARDIAN_GREETING.match(paragraphs[0]):
        return [], False
    names = []
    students = 0
    letters = 0
    signed = set()
    unknown_signer = False
    for i, line in enumerate(paragraphs):
        if GUARDIAN_GREETING.match(line):
            letters += 1
        # Imported signatures sometimes start with a discretionary hyphen
        # followed by the printed em dash. Preserve the original paragraph.
        line = line.lstrip("\u00ad")
        if i and paragraphs[i - 1] in {"Yours sincerely,", "Sincerely,"}:
            line = "Sincerely, " + line
        match = re.fullmatch(
            rf"(?:[—–-]\s*|(?:Yours sincerely|Sincerely),\s+)({PRINTED_NAME}?)"
            r"(?:,? ((?:Freshman|Sophomore|Junior|Senior|Graduate student|PhD student)\b.*)"
            r"|, Esq\. Alumn(?:us|a) [‘’']\d{2}| \([DR]-[A-Z][\w -]+\)|,)?",
            line,
        )
        if not match and i == len(paragraphs) - 1:
            # Some letters lost only the break before the final signature.
            # Require a printed role to avoid treating a quotation as a name.
            match = re.search(
                rf"[.!?][”’]?\s+[—–-]\s*({PRINTED_NAME}?),? "
                r"((?:Freshman|Sophomore|Junior|Senior), [\w’' -]{2,50} College)$",
                line,
            )
        if not match:
            if re.match(r"^[—–-]\s*\S", line):
                unknown_signer = True
            continue
        signed.add(letters)
        names.append(match[1])
        role = match[2] or (paragraphs[i + 1] if i + 1 < len(paragraphs) else "")
        if guardian_student_role(role, published):
            students += 1
    if not names and not unknown_signer and letters == 1 and len(paragraphs) >= 3:
        name, role = paragraphs[-2:]
        if re.fullmatch(PRINTED_NAME, name) and re.fullmatch(
            rf"(?:{STUDY_YEAR})(?: UCSD Student)?", role, re.IGNORECASE
        ):
            return [name], True
        if (
            len(paragraphs) >= 5
            and published
            and re.fullmatch(PRINTED_NAME, paragraphs[-4])
            and re.fullmatch(r"[\w’' -]+ College", paragraphs[-3])
            and (grad := re.fullmatch(r"Class of (\d{4})", paragraphs[-2]))
            and 0 <= int(grad[1]) - int(published[:4]) <= 5
            and re.fullmatch(r"[A-Z][\w -]+, [A-Z]{2}", paragraphs[-1])
        ):
            return [paragraphs[-4]], True
    # Several students may sign one letter, or several letters may share a
    # page. Each greeting needs a signer and every signer needs a student role.
    return unique(names), (
        not unknown_signer and students == len(names) and len(signed) == letters
    )


def guardian_archive_genre(site, soup, title, labels):
    """Require the publisher's own heading, sign-off or statement of genre."""
    if any(
        x.casefold() in {"arts & entertainment", "sports", "science", "lifestyle"}
        for x in labels
    ):
        return None
    if LETTER_HEADING.match(title):
        return "Open Letter" if re.search(
            "open letter", title, re.IGNORECASE
        ) else "Letter to the Editor", "classified_by_headline"
    if match := re.match(
        r"^(Editorial|Opinion|Op-Ed|Guest Column|Guest Commentary)\s*:",
        title,
        re.IGNORECASE,
    ):
        return match[1], "classified_by_headline"
    node = next((n for sel in site.body if (n := soup.select_one(sel))), None)
    if not node:
        return None
    # These migrated articles may wrap the whole feature in a single div
    # and split a name or role across inline tags. Preserve the original DOM.
    paragraphs = paragraphs_from([copy(node)], site, title)
    if not paragraphs:
        return None
    if guardian_board_position(title, paragraphs):
        return "Editorials", "signed_by_editorial_board"
    if GUARDIAN_GUEST.match(paragraphs[0]):
        return "Guest Submission", "guest_submission"
    if guardian_editorial_reply(paragraphs, title)[0]:
        return "Letter to the Editor", "signed_letter_outside_opinion_index"
    if GUARDIAN_GREETING.match(paragraphs[0]):
        if guardian_letter_authors(paragraphs)[0] or any(
            re.match(r"^[—–-]\s*\S", p.lstrip("\u00ad")) for p in paragraphs[-4:]
        ):
            return "Letter to the Editor", "signed_letter_outside_opinion_index"
        raise ParseError("letter salutation without confirmed signature")
    if len(guardian_signatures(paragraphs, title)) >= 2:
        if GUARDIAN_QUICK.match(title):
            return "Quick Takes", "signed_opinion_roundtable"
        if any(
            re.fullmatch(r"(?:Associate |Senior )?Opinion Editor", p)
            for p in paragraphs
        ):
            return "Debate", "signed_opinion_roundtable"
    if re.fullmatch(
        r"[—–-]?\s*(?:The )?(?:UCSD )?Guardian Editorial Board",
        paragraphs[-1],
        re.IGNORECASE,
    ):
        return "Editorials", "signed_by_editorial_board"
    if any(
        re.search(
            r"\b(?:(?:I (?:write|am writing|started writing)|I['’]m writing) this column"
            r"|(?:writing|reemergence of|last installment of) my column)\b",
            p,
            re.IGNORECASE,
        )
        for p in paragraphs[:3] + paragraphs[-2:]
    ):
        return "Column", "classified_by_self_description"
    return None


def check_aggie_image(site, soup, title, url):
    """Some Aggie posts have a headline, image and at most an artist credit."""
    article = soup.select_one("article")
    image = site.url(meta(soup, "og:image"), url)
    if not article or not title or not image.startswith(site.base + "/api/media/"):
        return
    copy = text(article)
    if not copy.startswith(title) or not article.select_one("figure img"):
        return
    rest = copy[len(title) :].strip()
    if rest and not re.fullmatch(r"By [A-Z][\w.’'-]+(?: [A-Z][\w.’'-]+){1,4}", rest):
        return
    if re.search(r"\b(?:cartoon|comic)s?\s*:", title, re.IGNORECASE) or re.search(
        r"[/_-](?:comic|cartoon)s?[-_.]", image, re.IGNORECASE
    ):
        raise Excluded("publisher-identified cartoon without article prose")
    raise ImageOnly(image)


def aggie_opening(nodes, description, flags, title):
    """Verify an opening paragraph migrated into a headshot's caption.

    The publisher's description must continue the deck into the caption.
    When the migration dropped linked words, require a single insertion and
    an exact overlap with the remainder before joining the two source spans.
    """
    # Some earlier columns have no deck. Their headshot and lead immediately
    # precede the first body container, inside the same article.
    figure = nodes[0].find_previous_sibling()
    hero = nodes[0].parent.find_previous_sibling()
    if (
        not figure
        and title.startswith("Humor:")
        and hero
        and hero.name == "figure"
        and hero.select_one(":scope > figure img")
        and (heading := hero.find_previous_sibling())
        and heading.name == "h1"
        and text(heading) == title
        and (lead := text(hero.select_one(":scope > figcaption")))
        and len(lead.split()) >= 50
        and len(re.findall(r"[.?!](?:\s|$)", lead)) >= 2
        and description.startswith(lead[:140])
        and not re.search(r"/\s*(?:AGGIE|COURTESY)\b", lead, re.IGNORECASE)
    ):
        figure, offset, excerpt = hero, 0, description
    elif (
        figure
        and figure.name == "figure"
        and not figure.find_previous_sibling()
        and (image := figure.select_one("img[alt]"))
        and re.search(r"headshot|_op$", image["alt"], re.IGNORECASE)
    ):
        offset, excerpt = 0, description
    elif len(nodes) >= 2 and len(nodes[0].select("p")) == 1:
        figure = nodes[0].find_next_sibling()
        deck = text(nodes[0])
        if (
            not figure
            or figure.name != "figure"
            or figure.find_next_sibling() is not nodes[1]
            or not figure.select_one("img")
            or not 1 <= len(deck) < 220
            or not description.startswith(deck + " ")
        ):
            return None
        offset, excerpt = 1, description[len(deck) + 1 :]
    else:
        return None
    caption = text(figure.select_one(":scope > figcaption"))
    if (
        not 100 <= len(caption) <= 6000
        or (offset == 0 and len(caption.split()) < 25)
        or caption[:64] in text(nodes[offset])
    ):
        return None
    excerpt = excerpt[:1000]
    parts = SequenceMatcher(None, caption, excerpt, autojunk=False).get_opcodes()
    if (
        len(parts) >= 3
        and [part[0] for part in parts[:3]] == ["equal", "insert", "equal"]
        and parts[0][2] >= 5
        and parts[1][4] - parts[1][3] <= 100
        and parts[2][2] - parts[2][1] >= 80
    ):
        _, _, end, _, through = parts[2]
        caption = excerpt[:through] + caption[end:]
        flags.append("link_text_from_publisher_description")
    elif not excerpt.startswith(caption[:80]):
        return None
    flags.append("opening_in_caption")
    return offset, caption


def aggie_endorsements(nodes, title):
    """A candidate's written assessment sometimes sits under their portrait."""
    if not re.match(r"^(?:ASUCD )?Senate Endorsements\b", title, re.IGNORECASE):
        return False
    recovered = False
    for before, after in itertools.pairwise(nodes):
        figure = before.find_next_sibling()
        if (
            not figure
            or figure.name != "figure"
            or figure.find_next_sibling() is not after
            or not (img := figure.select_one("img[alt]"))
        ):
            continue
        surname = clean(img["alt"])
        if not re.fullmatch(r"[A-Z][\w'’-]{2,40}", surname):
            continue
        label = text(before.select_one("p:last-child strong"))
        caption = text(figure.select_one(":scope > figcaption"))
        if (
            re.search(rf"\b{re.escape(surname)} [–—-] [A-Z]+\s*$", label)
            and len(caption.split()) >= 60
            and re.search(rf"\b{re.escape(surname)}\b", caption)
            and re.search(
                r"\b(?:endorse\w*|deserving|recommend\w*)\b", caption, re.IGNORECASE
            )
            and all(caption[:80] not in text(node) for node in nodes)
        ):
            paragraph = BeautifulSoup("", "html.parser").new_tag("p")
            paragraph.string = caption
            before.append(paragraph)
            recovered = True
    return recovered


def aggie_photo_recap(nodes, title):
    """A humor photo essay uses the sequence of captions as its punchlines."""
    if (
        not re.match(r"^Humor: (?:A )?photo recap of\b", title, re.IGNORECASE)
        or len(nodes) != 2
        or not text(nodes[0]).endswith("captured of the event:")
    ):
        return False
    captions = []
    figure = nodes[0].find_next_sibling()
    while figure and figure.name == "figure":
        cap = text(figure.select_one(":scope > figcaption"))
        image = figure.select_one(":scope > img[alt]")
        if (
            not image
            or len(cap) < 20
            or clean(image["alt"]).replace("…", "...") != cap.replace("…", "...")
        ):
            raise ParseError("incomplete photo recap")
        captions.append(cap)
        figure = figure.find_next_sibling()
    if figure is not nodes[1] or len(captions) < 2:
        raise ParseError("incomplete photo recap")
    for cap in captions:
        paragraph = BeautifulSoup("", "html.parser").new_tag("p")
        paragraph.string = cap
        nodes[0].append(paragraph)
    return True


def aggie_byline(paragraphs, byline, authors):
    """Move matching printed credits at either edge into byline metadata."""
    prefix = re.compile(r"^(?:written |submitted )?by\s*:?\s+(?=\S)", re.IGNORECASE)

    def credited(credit):
        value = prefix.sub("", credit)
        name = re.split(r"\s*[—–]+\s*|\s+-\s+|\s+\S+@", value)[0].strip(" ,–—-")
        return [
            part.strip()
            for part in re.split(r"\s+(?:AND|and|&)\s+", name)
            if part.strip()
        ]

    # Some editorials carry an unsigned board credit at the top as well as
    # the contact line at the bottom. Prefer the more detailed printed credit.
    board = ""
    for idx in sorted(
        set(range(min(len(paragraphs), 4)))
        | set(range(max(0, len(paragraphs) - 4), len(paragraphs)))
    ):
        p = paragraphs[idx]
        if re.fullmatch(
            r"(?:Written )?By\s*:?\s+the Editorial Board", p, re.IGNORECASE
        ):
            if not byline or "editorial board" in byline.casefold():
                board, paragraphs[idx] = p, ""
            continue
        if not (
            prefix.match(p)
            and len(p) < 180
            and (
                "@" in p
                or " — " in p
                or "by:" in p.lower()
                or (
                    idx == 0
                    and re.fullmatch(
                        r"(?:Written )?By [A-ZÀ-Þ][A-ZÀ-Þ.’'-]+(?: [A-ZÀ-Þ][A-ZÀ-Þ.’'-]+){1,4}",
                        p,
                    )
                )
            )
        ):
            continue
        if not byline or not prefix.match(byline):
            byline = p
        if (
            clean(p).casefold() == clean(byline).casefold()
            or [x.casefold() for x in credited(p)]
            == [x.casefold() for x in credited(byline)]
            or set(re.findall(r"[\w.+-]+@[\w.-]+", p.casefold()))
            & set(re.findall(r"[\w.+-]+@[\w.-]+", byline.casefold()))
        ):
            paragraphs[idx] = ""
    paragraphs[:] = [p for p in paragraphs if p]
    if board and not byline:
        byline = board
    if byline and prefix.match(byline):
        authors = credited(byline) or authors
    return byline, authors


PRINTED_NAME = r"[A-ZÀ-ÖØ-Þ][\w.’'-]+(?: [A-ZÀ-ÖØ-Þ][\w.’'-]+){1,4}"
AGGIE_CONTACT = (
    rf"You can (?:reach|contact) ({PRINTED_NAME}) at \S+@\S+\.\S+.{{0,160}}$"
)
AGGIE_REACH = rf"({PRINTED_NAME}) can be reached at \S+@\S+\.\S+$"
AGGIE_CREDIT = rf"(?:Reach|Contact|E-?mail) ({PRINTED_NAME}) at \S+@\S+\.\S+$"
AGGIE_ART = re.compile(rf"(?:Photo|Graphic|Illustration) by {PRINTED_NAME}\.?")
AGGIE_SENIOR_NOTE = (
    r"This column is (?:a )?part of our (\d{4}) Senior Issue\. "
    r"The rest of the issue can be found\s*here\.$"
)
AGGIE_SATIRE = r"(?:Disclaimer:\s*)?\(?This article is humor and/or satire"
AGGIE_CARTOON = r"(?:\S+@\S+\s+)?(?:Disclaimer:\s*)?\(?This cartoon is humor\b"
AGGIE_CAPS = re.compile(
    r"(?<![\w’'-])[A-ZÀ-ÖØ-Þ][A-ZÀ-ÖØ-Þ.’'-]+"
    r"(?: [A-ZÀ-ÖØ-Þ][A-ZÀ-ÖØ-Þ.’'-]+){1,3}(?![\w'-])"
)
AGGIE_ORGANIZATION = re.compile(
    r"\b(?:help|desk|committee|club|staff|senate|office|center|association|department|board|UC|ASUCD|aggie)\b",
    re.IGNORECASE,
)


def aggie_contact(p):
    match = (
        re.fullmatch(AGGIE_CONTACT, p)
        or re.fullmatch(AGGIE_REACH, p)
        or re.fullmatch(AGGIE_CREDIT, p)
    )
    return match if match and not AGGIE_ORGANIZATION.search(match[1]) else None


def aggie_bio_credit(bio):
    """Older columns often sign off with a personal message in the third person."""
    if bio.startswith(('"', "“")):
        return ""
    addresses = re.findall(r"([\w.+-]+)@[\w.-]+\.[A-Za-z]{2,}", bio)
    if len(addresses) != 1:
        return ""
    direct = re.search(
        rf"(?:^| )(?:[Ee]-?mail|[Rr]each|[Cc]ontact) ({PRINTED_NAME}) at \S+@"
        rf"|^({PRINTED_NAME}) can be reached at \S+@",
        bio,
    )
    if direct:
        name = direct[1] or direct[2]
        # A playful sign-off can repeat fragments before the printed name.
        # Narrow the match only when each fragment is a prefix of that name.
        if len(parts := name.split()) > 2:
            first = parts[-2].casefold()
            if (
                parts[-1].isupper()
                and parts[-2].isupper()
                and all(
                    first.startswith(part.casefold()) and len(part) < len(first)
                    for part in parts[:-2]
                )
            ):
                name = " ".join(parts[-2:])
        if not AGGIE_ORGANIZATION.search(name):
            return name
    # A contact address can corroborate a printed credit, never supply a name.
    names = {
        n.rstrip(".").removesuffix("’S").removesuffix("'S")
        for n in AGGIE_CAPS.findall(bio)
    }
    if len(names) != 1:
        return ""
    name = names.pop()
    if AGGIE_ORGANIZATION.search(name):
        return ""
    surname = name.split()[-1].casefold()
    if (
        (len(surname) >= 3 and surname[:4] in addresses[0].casefold())
        or re.search(
            rf"\b(?:compiled by|[Tt]ell|[Ee]-?mail|[Cc]ontact|[Rr]each|to) {re.escape(name)}\b",
            bio,
        )
        or (
            bio.startswith(name + " ")
            and re.search(
                r"\b(?:questions?|concerns?|message|comments?|talk|email|thoughts|what you think)\b",
                bio,
                re.IGNORECASE,
            )
        )
    ):
        return name
    return ""


def aggie_contributors(paragraphs, notices, flags):
    """A missing top byline can coexist with signed columns or a contact note."""
    credits = [
        m[1]
        for i, p in enumerate(paragraphs)
        if i
        and (m := re.fullmatch(rf"By ({PRINTED_NAME})", p))
        and re.search(
            r", [\w &-]+Editor(?:-in-Chief)?$|, Editor-in-Chief$", paragraphs[i - 1]
        )
    ]
    if len(credits) >= 2:
        flags.append("author_in_signature")
        return unique(credits)
    for note in notices:
        if m := aggie_contact(note):
            flags.append("author_in_publisher_note")
            return [m[1]]
    if paragraphs and any(
        re.fullmatch(AGGIE_SENIOR_NOTE, n, re.IGNORECASE) for n in notices
    ):
        editor = re.match(
            rf"^({PRINTED_NAME}) (?:served as|was) the [\w &–-]+editor\b",
            paragraphs[-1],
        )
        if editor and "joined The California Aggie" in paragraphs[-1]:
            flags.append("author_in_bio")
            return [editor[1]]
    if paragraphs and len(paragraphs[-1]) < 420:
        bio = paragraphs[-1]
        if name := aggie_bio_credit(bio):
            flags.append("author_in_bio")
            return [name]
        m = re.match(rf"^({PRINTED_NAME}) ([a-z].+)$", bio)
        if (
            m
            and m[1].isupper()
            and not AGGIE_ORGANIZATION.search(m[1])
            and not bio.startswith(('"', "“"))
            and (
                re.search(
                    r"\b(?:reach|contact|reached|feedback)\b.{0,80}\S+@\S+\.\S+",
                    bio,
                    re.IGNORECASE,
                )
                or re.match(rf"is (?:a |an )?{STUDY_YEAR}\b", m[2], re.IGNORECASE)
            )
        ):
            flags.append("author_in_bio")
            return [m[1]]
    return []


def named_guest(byline, paragraphs):
    """The Sun credits some essays to 'Guest Author' and prints a signed bio."""
    if byline.casefold().removeprefix("by ") != "guest author" or not paragraphs:
        return []
    match = re.match(
        r"^([A-Z][\w’'.-]+(?: (?:[A-Z][\w’'.-]+|de|van)){1,4})"
        r"(?: [’']\d{2})? (?:is (?:a |an |the |one of )|was (?:a |an |the )|graduated from )",
        paragraphs[0],
    )
    if match and not match[1].startswith(("The ", "This ", "New ", "Cornell ")):
        return [match[1]]
    return []


def signed_emerald_genre(record):
    """Refine the standardized genre without changing the newspaper's labels."""
    if not record.get("source_matches"):
        return
    flags = set(record["review_flags"])
    title, byline, names = record["title"], record["byline"], record["authors"]
    if (
        record["genre"] == "opinion"
        and (record["subsection"] or record["section"]) == "Opinion"
        and emerald.signed_opinion(title, byline, names, PRINTED_NAME)
    ):
        record["genre"] = "column"
        flags.add("signed_column")
    elif (
        record["genre"] in {"opinion", "letter"}
        and byline == "Daily Emerald"
        and (
            signers := emerald.student_mailbag(
                title, record["paragraphs"], PRINTED_NAME
            )
        )
        and names in ([], [byline], signers)
    ):
        record["genre"] = "letter"
        record["authors"] = signers
        record["author_type"] = "student"
        flags.update(["author_in_signature", "student_signatures"])
    else:
        return
    record["review_flags"] = sorted(flags)
    record["extraction_status"] = "review"


def merge_sections(site, record, sections):
    """Use later discovery from a more specific category without another GET."""
    valid_labels = set(site.sections.values()) | set(site.api_categories.values())
    for section in sections:
        if section not in valid_labels:
            continue
        if section not in record["section_labels"]:
            record["section_labels"].append(section)
        if (
            not record["subsection"]
            and section.lower() != record["section"].lower()
            and not (site.key == "ucsb" and section in {"Opinion", "Opinión"})
            and not (
                site.key == "uoregon"
                and section == "Editor's Note"
                and record["section"] == "Opinion"
            )
        ):
            record["subsection"] = section
    byline = record["byline"] or ""
    kind = record_genre(
        site,
        record["title"],
        record["subsection"] or record["section"],
        byline,
        record.get("publisher_notes", ()),
    )
    record["genre"] = kind
    record["author_type"] = author_type(
        byline,
        record["subtitle"],
        record["authors"],
        record["paragraphs"],
        kind,
        record["published"],
        record.get("publisher_notes", ()),
        record["review_flags"],
    )
    if site.key == "uoregon" and site.desk == "opinion":
        signed_emerald_genre(record)


def source_check(source, paragraphs):
    """Each paragraph must occur in order without reusing the same source span."""
    cursor = 0
    for paragraph in paragraphs:
        value = "".join(paragraph.split())
        position = source.find(value, cursor)
        if position < 0:
            return False
        cursor = position + len(value)
    return bool(paragraphs)


# The migrated Gazette occasionally contains UTF-8 decoded as Windows-1252
# inside otherwise correct sentences. Limit repairs to reversible byte runs.
# Some apostrophes went through two rounds of decoding.
GAZETTE_BYTES = re.compile(r"Ã[\u00a1-\u00bf]|Â[¡¼½¾]|â€[¢˜™]|[ËÊ][ˆŠ\x90]")


def gazette_text(line):
    def decode(match):
        original = match[0]
        encoding = "latin1" if "\x90" in original else "cp1252"
        try:
            decoded = original.encode(encoding).decode("utf-8")
        except UnicodeError:
            return original
        return decoded if decoded.isprintable() else original

    return GAZETTE_BYTES.sub(decode, GAZETTE_BYTES.sub(decode, line))


def withdrawal_notice(site, paragraphs):
    """A single publisher notice can survive alongside a standalone credit."""
    if len(paragraphs) != 1:
        return False
    if re.match(
        r"^\*?(?:Editor['’]s note:\s*)?This (?:article|story|post|column) "
        r"(?:has been|was) (?:removed|withdrawn|retracted|taken down)\b",
        paragraphs[0],
        re.IGNORECASE,
    ):
        return True
    return site.key == "ucdavis" and bool(
        re.fullmatch(
            r"On [A-Z][a-z]+ \d{1,2}, The California Aggie published "
            r"a Guest Opinion entitled .{1,500}the article has been removed\.",
            paragraphs[0],
        )
    )


def check_written_format(site, labels, paragraphs):
    """Exclude publisher-identified artwork and video credits, not transcripts."""
    if (
        site.key == "dartmouth"
        and len(paragraphs) == 1
        and "cartoon" in {label.casefold() for label in labels}
        and re.fullmatch(
            r"This cartoon is featured in the \d{4} [\w -]{1,70} special issue\.",
            paragraphs[0],
            re.IGNORECASE,
        )
    ):
        raise Excluded("special issue cartoon notice without prose")
    if site.key == "ucdavis" and paragraphs:
        cartoon = AGGIE_CARTOON
        labelled = any(re.match(cartoon, p, re.IGNORECASE) for p in paragraphs)
        drawing = r"""[‘’“”'"]?(?:Drawn|Illustrated) by\b"""
        prose = [
            p
            for p in paragraphs
            if not re.match(
                rf"(?:{cartoon}|{drawing}|Original:|Title: Cartoon$|Headline:|\S+@\S+$)",
                p,
                re.IGNORECASE,
            )
        ]
        if labelled and (not prose or (len(prose) == 1 and len(prose[0].split()) < 5)):
            raise Excluded("cartoon credits and disclaimer without prose")
        if not prose and any(
            re.fullmatch(drawing + r":?\s+.{1,80}\s+\S+@\S+", p, re.IGNORECASE)
            for p in paragraphs
        ):
            raise Excluded("drawing credit without prose")
    if site.key == "cornell" and (
        any(x.lower() == "video" for x in labels)
        or (
            any(x.lower() == "multimedia" for x in labels)
            and any(p.casefold().startswith("filmed by ") for p in paragraphs)
        )
    ):
        credits = sum(
            bool(re.match(r"^(?:Hosted|Filmed|Edited|Produced) by\b", p, re.IGNORECASE))
            for p in paragraphs
        )
        if (
            credits >= 2
            and len(paragraphs) - credits <= 2
            and sum(len(p.split()) for p in paragraphs) < 100
        ):
            raise Excluded("video introduction and credits without transcript")


EMERALD_WRITER = (
    r"This (?:letter|guest viewpoint) reflects the opinions of its writer, "
    r"([^,]{2,80}), and not of The Emerald as an organization\.$"
)
EMERALD_STUDENTS = (
    r"The views expressed below are those of students ([^,]{2,100}), "
    r"and do not necessarily reflect those of the Daily Emerald\.$"
)
EMERALD_CONTACT = (
    r" and not those of Emerald Media Group\."
    r"(?: (?:The piece is part of a series of op-eds|They are the ASUO|It was originally submitted to)"
    r" [^.]{1,160}\.)?"
    r"(?: It has been edited by the Emerald for grammar(?: and style|, style and clarity)\."
    r"| The Emerald has lightly edited this (?:piece|letter) for grammar(?:, clarity)? and style\.)?"
    r"(?: Send (?:your columns or submissions about our content or campus issues"
    r"|letters, op-eds or pieces about campus issues or our reporting)"
    r" to (?:\[email protected\]|\S+@\S+)\.?)?$"
)
EMERALD_NAMES = r"([^,]{2,100}(?:, [A-Z][^,]{1,65}){0,3})"
EMERALD_SUBMISSION = (
    r"(?:Editor['’]s note: )?This piece reflects the views of the authors?"
    rf"(?:(?:, | from the ){EMERALD_NAMES}(?:, an? [^,]{{2,70}})?,?)?" + EMERALD_CONTACT
)
EMERALD_NAMED = (
    r"(?:Note: Ahead of the \d{4} election, the Emerald reached out to .{1,100} on campus\. )?"
    rf"This piece reflects the views of (?!the authors?\b){EMERALD_NAMES}"
    r"(?:, (an? [^,]{2,100}))?," + EMERALD_CONTACT
)
EMERALD_DIVIDER = re.compile(r"[—–-]{3,}")
EMERALD_BOARD = re.compile(
    r"^(?:The following is the opinion of the Emerald(?:['’]s)? editorial board and not "
    r"(?:the organization|Emerald Media Group) as a whole"
    r"|This editorial reflects the views of the Emerald['’]s editorial board)\. "
    r"The editorial board is(?::| comprised of:| composed of) .{5,600}\.$",
    re.IGNORECASE,
)
EMERALD_BOARD_SIGNATURE = re.compile(
    r"^(?:[—–-]\s*)?(?:The )?(?:Daily )?Emerald Editorial Board$"
)
EMERALD_BOARD_ROSTER = re.compile(
    r"^The Emerald Editorial Board is composed of the \d{4}-\d{4} management staff "
    r"and opinion editor: .{5,600}\.$"
)
EMERALD_MARK = re.compile(r"@@(?:(?!@@).){1,300}@@")
EMERALD_EMBED = re.compile(
    r"\[(?:soundcloud url=[“”\"]https?://api\.soundcloud\.com/tracks/\d+"
    r"|odephotoshelter id=[“”\"][A-Za-z0-9]+)[”″\"]\]"
)


def emerald_annotations(paragraphs, flags):
    """Isolate printed copy-desk annotations on the migrated Emerald site.

    Work on source-checked paragraphs. Never pair delimiters across paragraphs
    or join partial words. Keep the original annotations in publisher notes.
    """
    prose, notes = [], []
    for p in paragraphs:
        if EMERALD_EMBED.fullmatch(p):
            notes.append(p)
            flags.append("embedded_media_code")
            continue
        if "@@" not in p:
            prose.append(p)
            continue
        # One link occupies an entire paragraph and lacks its final '@'.
        if re.fullmatch(r"@@https?://[^\s@]+@", p):
            notes.append(p)
            flags.append("copy_desk_annotations")
            continue
        marks = list(EMERALD_MARK.finditer(p))
        remainder = EMERALD_MARK.sub("", p)
        if (
            not marks
            or "@@" in remainder
            or any(
                p[m.start() - 1 : m.start()].isalnum()
                and p[m.end() : m.end() + 1].isalnum()
                for m in marks
            )
        ):
            flags.append("unresolved_annotation")
            prose.append(p)
            continue
        flags.append("copy_desk_annotations")
        notes.extend(m[0] for m in marks)
        # A trailing sequence of source citations can leave only its commas.
        if len(marks) > 1:
            remainder = re.sub(r"(?<=[.!?])(?:\s*,){2,}\s*$", "", remainder)
        if re.search(r" @@.{1,300}?@@[.,;:!?]", p):
            remainder = re.sub(r" (?=[.,;:!?](?:\s|$))", "", remainder)
        if line := clean(remainder):
            prose.append(line)
    return prose, notes


def emerald_authors(notices):
    """Recover signed attributions without inventing a byline."""
    for p in notices:
        match = (
            re.fullmatch(EMERALD_WRITER, p)
            or re.fullmatch(EMERALD_STUDENTS, p)
            or re.fullmatch(EMERALD_SUBMISSION, p)
            or re.fullmatch(EMERALD_NAMED, p)
        )
        if match and match[1]:
            credit = clean(match[1])
            credit = re.sub(r"^(?:ASUO Senator|senior instructor|alumni) ", "", credit)
            return individual_authors([credit.removesuffix(" of ASUO executive")])
    return []


def emerald_guest_credit(paragraphs):
    """Require a complete signature block or a named bio with a contact line."""
    if "Signed," in paragraphs:
        closing = paragraphs[paragraphs.index("Signed,") + 1 :]
        matches = [
            re.fullmatch(rf"({PRINTED_NAME}), [^,]{{2,110}}", p) for p in closing
        ]
        if len(matches) >= 2 and all(matches):
            return [m[1] for m in matches], "author_in_signature"
    if paragraphs and (
        match := re.fullmatch(
            rf"({PRINTED_NAME}) is (?:the )?(?:President|Director|Chair) of .{{3,320}}\. "
            r"(?:He|She|They) can be reached at (?:\[email protected\]|\S+@\S+)\.?",
            paragraphs[-1],
        )
    ):
        return [match[1]], "author_in_bio"
    return [], ""


# Anchored, site-specific notices rather than general rules about short prose.
# Preserve the publisher's own wording, separate from the research text.
NOTICE_PATTERNS = {
    "cornell": (
        r"The (?:Cornell Daily )?Sun is interested in publishing a broad"
        r"|Have a story to share\? The Cornell Daily Sun is interested in publishing a broad.{0,310}@cornellsun\.com\.$"
        r"|The above editorial reflects the opinions of The Cornell Daily Sun\. "
        r"Editorials are penned collaboratively.{0,350}(?:and advertisers|and op-eds|editorial board)\.$"
        r"|Curious about Cornelliana\?.{0,100}Submit your questions to \S+@cornellsun\.com\."
        r"(?: Ezra[’']s Oracle appears .{0,65}\.)?$"
    ),
    "dartmouth": (
        r"(?:Opinion columns|Guest columns|Guest articles|Letters to the Editor) represent "
        r"the views of their author\(s\), which are not necessarily those of The Dartmouth\.$"
        r"|The editorial board consists of .{0,185}(?:editor-in-chief|editors?|editorial chair|opinion staff|not The Dartmouth)\.?$"
        r"|This article is featured in the \d{4} [\w’' -]{1,55} Special Issue\.$"
        r"|Submissions(?: and questions)? may be sent to both opinion@thedartmouth\.com "
        r"and editor@thedartmouth\.com\. Submissions will receive a response within three business days\.$"
    ),
    "upenn": (
        r"Editorials represent the majority view of members of The Daily Pennsylvanian(?:, Inc\.)? "
        r"(?:Summer )?Editorial Board.{0,360}(?:letters@thedp\.com|on related topics|edboardchair@dailypennsylvanian\.com)\.?$"
        r"|Have opinions of your own you would like to share\? Submit a guest column\.$"
    ),
    "swarthmore": (
        r"(?:Editor['’]s note: )?The opinions expressed in this article are solely the author['’]s and do not reflect"
        r"|Staff Editorial$"
        r"|Editor['’]s note: For this regular column,.{0,380}for clarity and syntax only\.$"
        r"|The Gazette (?:now features|features|is starting) .{0,100}student radio station WSRN\..{0,200}on 91\.5 FM\.$"
        r"|You can also download the mp3\.$"
        r"|Please support student journalism\.$"
        r"|Letters to the editor reflect the views of their writers and not those of the Phoenix staff or Editorial Board\. "
        r"The Phoenix does not edit letter submissions for content or factual accuracy\.$"
        r"|Editor['’]s note: This article was initially published in The Daily Gazette,.{0,210}about the DG\.$"
    ),
    "ucdavis": (
        rf"{AGGIE_SATIRE}"
        rf"|{AGGIE_SENIOR_NOTE}"
        r"|Disclaimer: The views and opinions expressed by guest (?:contributors|writers|columnists).{0,125}The California Aggie\.?$"
        r"|columnists alone and do not necessarily indicate"
        r"|opinion@theaggie\.org$"
        r"|To submit a (?:letter to the editor|guest opinion(?: or letter-to-the-editor)?), please email \S+@\S+$"
    ),
    "ucr": (
        r"(?:Op-Eds|Letters to the Editor) are not edited by The Highlander"
        r"|\*This is a satirical piece and is not intended"
    ),
    "ucsb": (
        r"(?:The )?views expressed on the opinion page do not necessarily reflect"
        rf"|{NEXUS_SATIRE}"
        r"|A version of this (?:article|story|column) appeared in\b"
        r"|This is a Daily Nexus online exclusive\.?$"
        r"|This article appeared online only at dailynexus\.com"
        r"|This article appeared on page \d+ of the .{1,60} print edition of the Nexus\.$"
        r"|Got an anonymous question for AJ\? Submit (?:them )?here!$"
        r"|Submit your questions to online@dailynexus\.com!$"
    ),
    "ucsd": (
        r"Editor['’]s note: The following is a satirical article"
        r"|(?:▶\s*)?The Guardian welcomes letters from its readers\. All letters must"
        rf"|{GUARDIAN_CONTACT}$"
        rf"|{FACULTY_INVITATION}$"
    ),
    "uoregon": (
        rf"{OREGON_SATIRE}|"
        r"Editor['’]s note: The Daily Emerald welcomes guest viewpoints or letters to the editor"
        r"|Take a Minute is a daily post that will catch you up (?:on )?Internet happenings on campus and around the world\.$"
        r"|Think you found something worthy of (?:the next )?Take a Minute\? Hit (?:us|me) up on Twitter!$"
        r"|Editor['’]s note: The following student-written op-ed, submitted to the Emerald,.{0,320}across college campuses\.$"
        rf"|{EMERALD_WRITER}|{EMERALD_STUDENTS}|{EMERALD_SUBMISSION}|{EMERALD_NAMED}"
    ),
    "utaustin": (
        r"Read more on our SG election explainer\.$|"
        r"Editor['’]s note: This column was submitted (?:to the Texan )?by (?:a member|members) of the UT community\.$"
        r"|Editor['’]s note: This article (?:first appeared as part of|was first found in) the [A-Z][a-z]+ \d{1,2}(?:,? \d{4})? flipbook\.$"
        r"|Editor['’]s note: This endorsement reflects the opinion of the Daily Texan Editorial Board and not necessarily the opinions of The Daily Texan staff as a whole\.$"
    ),
    "yale": r"This column is part of the News['’] Friday Forum\. Click (?:here|to)\b.{0,65}$",
}


def separate_notices(site, paragraphs):
    """Return prose and edge notices in source order. Keep author bios in prose."""
    pattern = NOTICE_PATTERNS.get(site.key)
    prose, notes = [], []
    end = len(paragraphs)
    if site.key == "ucdavis":
        # The closing contact line can precede both graphic and photo credits.
        while end and AGGIE_ART.fullmatch(paragraphs[end - 1]):
            end -= 1
    for i, p in enumerate(paragraphs):
        edge = i < 2 or i >= end - 2
        if (
            site.key == "dartmouth"
            and i == end - 3
            and p.lower().startswith("the editorial board consists of ")
        ):
            edge = True
        if site.key == "upenn" and p.startswith(
            "Editorials represent the majority view of members "
        ):
            edge = True
        # Part navigation sometimes comes before several faculty bios. An
        # exact label can be separated without deleting a prose hyperlink.
        if site.key == "cornell" and re.fullmatch(
            r"Click Here to Read the (?:Next|Previous) Part|Share this:\s*Email\s*Share on Tumblr",
            p,
            re.IGNORECASE,
        ):
            notes.append(p)
            continue
        if site.key == "dartmouth" and i >= len(paragraphs) - 2:
            # The disclaimer is sometimes appended to the author's bio, even
            # without a space. Preserve the biography and its punctuation.
            tail = re.search(rf"(?<=\.)\s*({pattern})", p, re.IGNORECASE)
            if tail:
                prose.append(p[: tail.start()])
                notes.append(tail[1])
                continue
        credit = (
            site.key in {"ucsd", "swarthmore"}
            and i >= len(paragraphs) - 2
            and len(p) < 140
            and re.match(
                r"^(?:Art|Image|Photo|Illustration|Graphic|Artwork) (?:by|courtesy of|via|credit:)\s+",
                p,
                re.IGNORECASE,
            )
            and not re.search(r"[.!?]\s+\w", re.sub(r"\b[A-Z]\. ", "", p))
        ) or (site.key == "ucdavis" and AGGIE_ART.fullmatch(p))
        contact = (
            (site.key == "ucdavis" and i >= end - 2 and aggie_contact(p))
            or (
                site.key == "uoregon"
                and i == len(paragraphs) - 1
                and re.fullmatch(
                    r"Follow [\w.’'-]+(?: [\w.’'-]+){0,4} on Twitter(?::| at)? @\w{1,30}\.?"
                    r"|\[email protected\] — \(\d{3}\) \d{3}-\d{4} ext\. \d+ — EMU Suite \d+",
                    p,
                )
            )
            or (
                site.key in {"uoregon", "ucsd"}
                and i == len(paragraphs) - 1
                and p == "[email protected]"
            )
        )
        if (
            credit
            or contact
            or (
                edge
                and pattern
                and re.match(pattern, p, re.IGNORECASE)
                and (site.key != "ucsb" or len(p) < 240)
            )
        ):
            notes.append(p)
        else:
            prose.append(p)
    return prose, notes


def wrap_inline_runs(node, site):
    """Keep text on either side of a nested block in document order."""
    items = list(node.select("li:has(> ol), li:has(> ul), li:has(> p)"))
    if site.key == "cornell" and "article-content" in node.get("class", ()):
        # Older Sun imports have blank-line prose and inline links between
        # conventional paragraphs. Include only the article container and
        # its anonymous text blocks, leaving adjacent widgets out.
        items.append(node)
        items.extend(
            child for child in node.find_all("div", recursive=False) if not child.attrs
        )
    if site.key == "utaustin":
        # A pasted manuscript in a blockquote can have one styled DIV per
        # paragraph followed by a DIV containing the remaining P elements.
        items.extend(
            node.select(
                ':scope > blockquote[style] > div[style] > div[style*="line-height"]:not([class]):not([id])'
            )
        )
    if site.key in {"swarthmore", "ucr", "ucsd", "uoregon"}:
        # Unstyled containers in migrated articles mix text, links, and P nodes.
        bare = "div:not([class]):not([id])"
        if site.key == "uoregon":
            # Embedded audio players also use anonymous DIVs for credits.
            bare += ":not([style])"
            items.extend(
                node.select(":scope > .vw-row-shortcode > .vw-column-shortcode")
            )
            # Some migrated drafts mix ordinary P elements with paragraphs
            # pasted from Gmail. Do not import forwarded conversations.
            items.extend(node.select(":scope > div.gmail_default"))
            # Archived letters can continue in an inner WordPress body
            # after an opening P, with each remaining paragraph split by BR.
            items.extend(
                node.select(":scope > div.entry-content, :scope > div.entrybody")
            )
        top = node.select(f":scope > {bare}")
        if site.key == "ucsd":
            # Guardian imports nest whole paragraphs inside typography spans.
            # Flatten only formatting around blocks. This keeps drop capitals
            # attached to the opening word even with several layers of spans.
            for container in top:
                for tag in container.find_all(["span", "i", "em", "strong", "b"]):
                    if tag.find(["p", "div", "blockquote"]):
                        tag.unwrap()
        # Follow consecutive anonymous DIVs only, without descending into
        # unrelated widgets. Some issue features have a DIV per contributor.
        stack = list(top)
        while stack:
            container = stack.pop()
            items.append(container)
            stack.extend(container.select(f":scope > {bare}"))
    for item in items:
        wrapper = None
        for child in list(item.children):
            if child.name in {
                "div",
                "table",
                "hr",
                "pre",
                "ol",
                "ul",
                "p",
                "blockquote",
                "h2",
                "h3",
                "h4",
                "h5",
                "h6",
            } or (child.name and child.select_one(BLOCKS)):
                wrapper = None
                continue
            if wrapper is None:
                if child.name is None and not clean(child):
                    continue
                wrapper = BeautifulSoup("", "html.parser").new_tag("p")
                child.insert_before(wrapper)
            wrapper.append(child.extract())


def photo_diary(node, title):
    """A dated sequence of diary entries can live entirely in figure captions."""
    if not re.search(r"\bdiary\b", title, re.IGNORECASE):
        return False
    entries = []
    for center in node.select(":scope > center"):
        figure = center.find("figure", recursive=False)
        heading = center.select_one(":scope > b, :scope > strong") if figure else center
        if re.fullmatch(
            r"Day #\d+|The \d{1,2}(?:st|nd|rd|th) of [A-Za-z]+",
            text(heading),
            re.IGNORECASE,
        ):
            entries.append(
                (heading, figure or center.find_next_sibling(["center", "figure"]))
            )
    if len(entries) < 2:
        return False
    for heading, figure in entries:
        if (
            not figure
            or figure.name != "figure"
            or not (caption := figure.select_one("figcaption"))
            or not text(caption)
        ):
            raise ParseError("incomplete photo diary")
        heading.name = "h3"
        figure.replace_with(caption)
        caption.name = "p"
        caption.attrs = {}
    return True


def quoted_dialogue(node):
    """A migrated Santa Cruz review prints each exchange as an ADDRESS tag."""
    lines = node.select(":scope > address")
    if (
        len(lines) < 3
        or not text(lines[-1]).startswith("— ")
        or any(line.select_one("a, img, iframe") for line in lines)
        or any(a.find_next_sibling() is not b for a, b in itertools.pairwise(lines))
    ):
        return False
    speakers = set()
    for line in lines[:-1]:
        name, _, speech = text(line).partition(": ")
        if not speech or not re.fullmatch(PRINTED_NAME, name):
            return False
        speakers.add(name)
    if len(speakers) < 2:
        return False
    for line in lines:
        line.name = "p"
    return True


def unique_pullquotes(node, site):
    """Keep standalone argument text absent from the surrounding prose."""
    kept = False
    selector = "h2" if site.key == "ucr" else "p"
    for figure in node.select(":scope > figure.wp-block-pullquote"):
        block = figure.select_one(f":scope > blockquote > {selector}")
        quote = text(block)
        if (
            not block
            or len(quote.split()) < 10
            or text(figure) != quote
            or figure.has_attr("hidden")
            or figure.get("aria-hidden") == "true"
            or figure.select_one(
                "cite, figcaption, img, iframe, [hidden], [aria-hidden=true]"
            )
        ):
            continue
        normalized = re.sub(r"\W+", "", quote.casefold())
        surrounding = re.sub(r"\W+", "", text(node).casefold())
        if normalized and surrounding.count(normalized) == 1:
            figure.replace_with(block)
            kept = True
    return kept


def paragraphs_from(nodes, site, title=""):
    chunks = []
    for node in nodes:
        if site.key == "ucsantacruz" and re.match(
            r"^Public Discourse\b", title, re.IGNORECASE
        ):
            # In this feature the participants' answers are the captions.
            # Keep quoted answers in document order alongside any question.
            for figure in node.select("figure.wp-caption"):
                caption = figure.select_one("figcaption")
                if caption and text(caption).startswith(("“", '"')):
                    figure.replace_with(caption)
                    caption.name = "p"
                    caption.attrs = {}
        for remove in node.select(REMOVE):
            remove.decompose()
        if site.key == "uoregon":
            # In the older SNO layout a popup can carry an unrelated
            # 50-word preview in a paragraph after the entire column.
            for photo in node.select(
                ".sfiphotowrap.modal-photo:has(img) .photocaption"
            ):
                photo.decompose()
            for mail in node.select(".gmail_quote, .gmail_signature"):
                mail.decompose()
            for box in node.select(".vw-infobox"):
                heading = text(box.select_one(".vw-infobox-title"))
                listing = box.select_one(".vw-infobox-content")
                if (
                    heading.casefold().startswith("read more about ")
                    and listing
                    and (links := listing.select("li > a[href]"))
                    and text(listing) == " ".join(map(text, links))
                ):
                    box.decompose()
        if site.layout == "snworks":
            for remove in node.select(
                ":scope > .row, :scope > .mt-4, :scope > .d-md-none, :scope > .h5, :scope > .newsletter"
            ):
                remove.decompose()
        for br in node.select("br"):
            br.replace_with("\n\n")
        # Empty P elements at the end of LI text are not child paragraphs.
        for blank in node.select("li p"):
            if not text(blank):
                blank.replace_with("\n\n")
        wrap_inline_runs(node, site)
        # Some migrated posts mix headings or greetings with DIV paragraphs.
        # A fallback only for pages with no P nodes loses the main text.
        candidates = BLOCKS
        if site.key == "uoregon":
            # Older graduation guides present the recommendations as
            # line-separated text blocks beneath each heading.
            candidates += (
                ", :scope > .vw-infobox > .vw-infobox-inner > "
                ".vw-infobox-content:not(:has(a[href]))"
            )
        if site.key == "ucsd":
            candidates += ", :scope > address"
        if site.key == "swarthmore":
            candidates += ", :scope > h1.wp-block-heading"
        if site.key in {"ucsantacruz", "ucsb"}:
            candidates += ', :scope > div:is(:not([class]), [class=""]):not([id])'
        blocks = [b for b in node.select(candidates) if not b.select_one(BLOCKS)]
        if not blocks:
            # Older posts are plain text separated by BRs or top-level divs.
            blocks = node.find_all("div", recursive=False) or [node]
        for block in blocks:
            raw = block.get_text()
            for p in re.split(r"\n\s*\n|\u2029", raw):
                p = clean(p)
                p = p.partition("Opinion articles represent the views of their author")[
                    0
                ].strip()
                if p and not NOISE.fullmatch(p) and not BOILERPLATE.search(p):
                    chunks.append(p)
    if site.key == "ucsantacruz" and LETTER_HEADING.match(title):
        for index, p in enumerate(chunks):
            if re.match(
                r"^(?:We are eager to hear your opinions|City on a Hill Press welcomes your feedback|"
                r"Please note that letters to the editor are published at the discretion)",
                p,
                re.IGNORECASE,
            ):
                chunks = chunks[:index]
                if chunks and re.fullmatch(r"~{3,}", chunks[-1]):
                    chunks.pop()
                break
    return chunks


def nexus_sections(site, labels):
    """The Nexus mixes category names, slugs and author names in articleSection."""
    found = []
    # Match entire names before splitting any labels. Mind, Body & Soul is
    # a single category, and Opinion Editor can be a byline.
    for label in labels:
        value = clean(html.unescape(label)).casefold()
        for path, category in site.sections.items():
            slug = path.rstrip("/").split("/")[-1].replace("-", " ")
            if value == slug or f", {category.casefold()}, " in f", {value}, ":
                found.append(category)
    return unique(found)


def migrated_self_description(site, canonical, soup, byline):
    """Require a self-description, not a reference to someone else's work."""
    if site.key != "ucsantacruz" or not (
        "2010-01" <= year_month_day(canonical)[:7] < site.month_checks_from
    ):
        return ""
    for i, para in enumerate(soup.select(".post-single-content p")):
        p = clean(para.get_text())
        if p.startswith(('"', "“")) or para.find_parent("blockquote"):
            continue
        # The archive account was shared with news stories. Require an
        # explicit institutional position, which can appear at the close.
        if byline == "City on a Hill Press":
            if i < 2 and re.search(r"\bdeploying a major update to our website\b", p):
                raise Excluded("publisher website maintenance notice")
            if re.search(
                r"(?:^|[.!?] )(?:We at (?:City on a Hill Press|CHP) "
                r"(?:stand (?:with|in support)|take issue with|look forward to|ask, (?:when|why|how)(?= .+\?))"
                r"|City on a Hill Press (?:believes|supports|urges|applauds|wants YOU to|would like (?:to respond to|[\w.-]+ to)))\b",
                p,
            ):
                return "Editorials"
        if i >= 5:
            continue
        if re.search(
            r"editor['’]s note:\s*this editorial\b|(?:in|of) this editorial,\s*(?:the )?City on a Hill Press"
            r"|expected to read this editorial\.",
            p,
            re.IGNORECASE,
        ):
            return "Editorials"
        if re.search(
            r"\b(?:write|writing) this column\b|of my columns,\s*I['’]m writing this one\b",
            p,
            re.IGNORECASE,
        ):
            return "Columns"
    return ""


def migrated_heading(site, title, labels):
    if site.key == "ucdavis" and not labels:
        return LETTER_HEADING.match(title) or re.match(
            r"^(?:Column|Editorial|Guest Opinion)(?=\s*:)", title, re.IGNORECASE
        )
    if site.key == "swarthmore" and not labels:
        return LETTER_HEADING.match(title) or re.match(
            r"^(?:Staff )?Editorial(?=\s*:)", title, re.IGNORECASE
        )
    if site.key == "ucsantacruz" and all(
        re.fullmatch(
            r"primer(?:[\s-]?\d{2,4})?(?:[\s-]op)?|other stories",
            item,
            re.IGNORECASE,
        )
        for item in labels
    ):
        return LETTER_HEADING.match(title)
    return None


EMERALD_EDITOR_HEADING = re.compile(
    rf"(?i:Letter from (?:the )?editor[- ]in[- ]chief) ({PRINTED_NAME})"
)


def emerald_letter_credit(paragraphs):
    if (
        len(paragraphs) >= 3
        and re.fullmatch(PRINTED_NAME, paragraphs[-2])
        and re.fullmatch(r"\(The writer is .{8,900}\)", paragraphs[-1])
    ):
        return paragraphs[-2]


def emerald_archive_genre(
    site, soup, title, byline, labels, canonical, *, uncategorized=False
):
    """Use a printed format and the author's own words on migrated Emerald pages."""
    desks = {t.casefold() for t in labels}
    if "ethos" in desks or "/ethos/" in canonical or byline.casefold() == "ethos":
        raise Excluded("Ethos magazine outside newspaper scope")
    if (
        desks & {"promotedposts", "promoted posts", "sponsored"}
        or "/promotedposts/" in canonical
    ):
        raise Excluded("promotional post outside newspaper opinion")
    node = soup.select_one("#sno-story-body-content,.storycontent,.sno-story-body")
    if not node:
        return None
    body = text(node)
    if "columns-sports" in desks:
        if re.match(r"^Letter:\s+", title, re.IGNORECASE) and emerald_letter_credit(
            paragraphs_from([copy(node)], site, title)
        ):
            return "Letters to the Editor", "signed_letter_outside_opinion_index"
        raise Excluded("sports column outside opinion categories")
    if (
        title.casefold() == "opinion"
        and body.startswith("The main goal of the Opinion Desk")
        and "Responsibilities:" in body
    ):
        raise Excluded("newsroom position description")
    if not body:
        return None
    named = byline and byline.casefold() not in {"daily emerald", "guest"}
    if uncategorized and not desks and named and re.fullmatch(PRINTED_NAME, byline):
        lines = paragraphs_from([copy(node)], site, title)
        if (
            len(lines) >= 3
            and title.startswith(byline.split()[-1] + ": ")
            and lines[0].startswith("Opinion: ")
            and EMERALD_DIVIDER.fullmatch(lines[1])
        ):
            return "Opinion", "opinion_in_deck"
    if (
        named
        and re.match(r"^Letter from the Editor\b", title, re.IGNORECASE)
        and re.search(
            r"\b(?:Emerald|our editorial board|our newsroom)\b", body, re.IGNORECASE
        )
    ):
        return "Letter from the Editor", "editor_letter_and_newsroom_reference"
    if desks - {"archives", "archive"}:
        return None
    if EMERALD_EDITOR_HEADING.fullmatch(title) and re.search(
        r"\b(?:at (?:the )?Emerald, we|our newsroom|our editorial board)\b",
        body,
        re.IGNORECASE,
    ):
        return "Letter from the Editor", "editor_named_in_headline"
    if title.startswith("Take a Minute:") and "the next Take a Minute" in body:
        return "Columns", "archived_opinion_series"
    if "archives" in desks:
        if (
            title == "Letter:"
            and re.search(r"/archives/letter(?:-\d+)?/?$", canonical)
            and len(body.split()) >= 100
        ):
            return "Letters to the Editor", "classified_by_headline"
        if title.startswith(("This Week in Thumbs:", "Kirk: ", "Over the weekend: ")):
            lines = paragraphs_from([copy(node)], site, title)
            if title.startswith("This Week in Thumbs:"):
                headings = [p.casefold() for p in lines]
                if "thumbs up" in headings and "thumbs down" in headings:
                    return "Columns", "archived_opinion_series"
            elif emerald.weekend_column(title, byline, lines):
                return "Columns", "archived_opinion_series"
    if EMERALD_BOARD.fullmatch(text(node.select_one("p > em:first-child"))):
        return "Editorials", "signed_by_editorial_board"
    if "editorial board" in body.casefold():
        # Some migrated editorials use one <p> with line breaks throughout.
        paragraphs = paragraphs_from([copy(node)], site, title)
        if len(paragraphs) > 1 and (
            any(EMERALD_BOARD.fullmatch(p) for p in (paragraphs[0], paragraphs[-1]))
            or EMERALD_BOARD_SIGNATURE.fullmatch(paragraphs[-1])
        ):
            return "Editorials", "signed_by_editorial_board"
    if re.match(r"^Blrbs\s*:", title, re.IGNORECASE) and "archives" in desks:
        return "Blrbs", "archived_opinion_series"
    if re.match(r"^Commentary\s*:", title, re.IGNORECASE):
        return "Commentary", "classified_by_headline"
    if re.match(
        r"^(?:Guest (?:viewpoint|commentary|column)|Op-Ed)\s*:", title, re.IGNORECASE
    ):
        return "Guest Columns", "classified_by_headline"
    if (
        re.search(r"\bOpinion Staff\b", body)
        and re.search(r"\bmy blog\b", body, re.IGNORECASE)
        and re.search(rf"\bSincerely, {PRINTED_NAME}$", body)
    ):
        return "Opinion blog", "signed_opinion_blog"
    if (
        (prefix := re.match(r"^([A-Z][\w’'-]+): ", title))
        and byline == "Daily Emerald"
        and re.search(rf"\bI, [A-Z][\w’'-]+ {re.escape(prefix[1])},", body)
    ):
        return "Columns", "signed_column"
    if not named:
        return None
    if re.match(r"^Opinion\s*:", title, re.IGNORECASE):
        return "Opinion", "classified_by_headline"
    if (
        (
            heading := re.match(
                r"^([\w’'-]+): (?:An? )?Open Letter\b", title, re.IGNORECASE
            )
        )
        and byline.endswith(" " + heading[1])
        and re.match(r"^Dear\b", body)
        and re.search(r"\bSincerely,\s+" + re.escape(byline.split()[0]) + r"\b", body)
    ):
        return "Open Letter", "signed_open_letter"
    return None


def archived_opinion(site, soup, title, canonical, byline, labels, keywords):
    """An archive account alone cannot establish a story's genre."""
    if (
        site.key == "dartmouth"
        and not labels
        and "2013-03" <= year_month_day(canonical)[:7] <= "2013-12"
    ):
        node = soup.select_one("article.full-article .article-content")
        if not node or re.search(
            r"\b(?:mirror|sports|arts)@thedartmouth\.com\b", text(node), re.IGNORECASE
        ):
            return None
        return dated.untagged_dartmouth(title, byline, text(node.select_one("p")))
    if (
        site.key == "cornell"
        and not labels
        and "Uncategorized" in keywords
        and "2010-01" <= year_month_day(canonical)[:7] <= sun.LAST_MONTH
    ):
        body = "\n".join(
            p.get_text()
            for p in soup.select("article.full-article .article-content > p")
        )
        return sun.evidence(title, body)
    if site.key == "ucdavis" and not labels:
        if NON_TEXT.match(title):
            raise Excluded("non-written format")
        # The dated issue index does not link every signed senior column.
        # Require the paper's own endnote and a matching publication year.
        paragraphs = [
            line
            for p in soup.select("article p.overflow-wrap-anywhere")
            if (line := clean(p.get_text()))
        ]
        for line in paragraphs[-2:]:
            notice = re.fullmatch(AGGIE_SENIOR_NOTE, line, re.IGNORECASE)
            if notice and notice[1] == year_month_day(canonical)[:4]:
                return "Senior Issue", "senior_issue_notice"
            if re.match(AGGIE_SATIRE, line, re.IGNORECASE):
                return "Humor", "satire_notice"
            if re.match(AGGIE_CARTOON, line, re.IGNORECASE):
                # A cartoon can have a title without the usual Cartoon: prefix.
                aggie_byline(paragraphs, "", [])
                check_written_format(site, [], paragraphs)
                break
    if site.key == "ucsantacruz" and byline == "The Editorial Board":
        sections = {x.casefold() for x in labels}
        if sections and sections <= {"other stories", "elections"}:
            return "Editorials", "board_byline_outside_opinion_index"
    if site.key != "swarthmore" or labels:
        return None
    paragraphs = soup.select(".entry-content > p")
    if not paragraphs:
        return None
    first, last = text(paragraphs[0]), text(paragraphs[-1])
    if (
        re.match(
            r"^(?:A )?Letter to the (?:student body|campus|college community)\b",
            title,
            re.IGNORECASE,
        )
        and re.search(r"/letter-to-", canonical)
        and re.match(r"^(?:We|I) (?:are writing|am writing|write)\b", first)
    ):
        return "Open Letter", "addressed_to_community"
    if "-letter-from-" in canonical and re.search(
        r"\b(?:we|I) (?:wish to |write to )?respond to [^.!?]{0,40}\beditorial\b",
        first,
        re.IGNORECASE,
    ):
        return "Letter to the Editor", "reply_and_letter_permalink"
    gazette = re.match(
        r"Editor['’]s note: This article was initially published in The Daily Gazette\b",
        first,
        re.IGNORECASE,
    )
    if gazette and last.casefold() == "the daily gazette editorial board":
        return "Editorials", "signed_by_editorial_board"
    if byline != "The Editorial Board":
        return None
    if any(clean(k).casefold() in {"editorial", "staff editorial"} for k in keywords):
        return "Editorials", "board_byline_and_tag"
    if any(
        re.search(
            r"\bwe at The Phoenix (?:call|ask|urge|believe)\b", text(p), re.IGNORECASE
        )
        for p in paragraphs
    ):
        return "Editorials", "board_byline_and_statement"
    if gazette and title.casefold().startswith("commentary on "):
        return "Commentary", "archive_note_and_headline"
    return None


def student_signatures(paragraphs, year):
    """Require a run of signed class years current at publication."""
    signed = re.compile(r"^([A-Z][\w.’'-]+(?: [A-Z][\w.’'-]+){1,4}),? [‘’'](\d{2})$")
    names = []
    for line in reversed(paragraphs[-12:]):
        if not names and line.startswith("Co-Coordinators, "):
            continue
        parts = re.split(r"(?<=\d), (?:and )?", line)
        matches = [signed.fullmatch(p) for p in parts]
        if not all(m and year <= 2000 + int(m[2]) <= year + 5 for m in matches):
            break
        names[:0] = [m[1] for m in matches]
    return names if len(names) > 1 else []


# Publisher labels that put a page on the opinion desk even when a news
# listing links to it. Cornell's plural "Columns" category is opinion, while
# the UCSD Guardian's singular "Column" marks weekly news briefs and meeting
# recaps, so only the plural counts. Keyword tags such as "op-ed" also appear
# on news stories about op-eds and are not used.
NEWS_OPINION_LABELS = {"opinion", "opinions", "columns"}
NEWS_LETTER_SUBSECTIONS = {"letter to the editor", "letters to the editor"}


# Short news posts that carry media or a pointer instead of writing. A title
# such as "Photos:" or "LIVE COVERAGE:" only counts on a short page, because
# photo essays with long captions and real live blogs use the same titles.
NEWS_MEDIA_TITLE = re.compile(
    r"^(?:image|slideshow|gallery|photos?|watch|video(?: recap)?|live coverage)\s*[:|–—-]",
    re.IGNORECASE,
)
NEWS_REDIRECT_STUB = re.compile(
    r"^(?:You should be redirected\b|Redirecting to main article\b)", re.IGNORECASE
)
NEWS_MEDIA = re.compile(
    r"https?://\S+|\[(?:embed|gallery|contact-form|video)[^\]]*\]"
    r"|\bon Vimeo\b|\bGallery • \d+ Photos\b",
    re.IGNORECASE,
)
NEWS_SHORT_WORDS = 40
NEWS_SHORT_TITLED_WORDS = 100


def news_scope_exclusion(record):
    """Return why a news-desk record is out of scope, or "" if it is in scope.

    The same rule runs when a page is extracted and when saved records are
    rescoped, so a rescoped archive matches a fresh crawl.
    """
    body = " ".join(record.get("paragraphs") or ())
    words = len(body.split())
    if NEWS_REDIRECT_STUB.match(body):
        return "redirect stub without article text"
    if NEWS_MEDIA_TITLE.match(record.get("title") or "") and words < NEWS_SHORT_TITLED_WORDS:
        return "media post without article text"
    if NEWS_MEDIA.search(body) and len(NEWS_MEDIA.sub(" ", body).split()) < NEWS_SHORT_WORDS:
        return "media post without article text"
    labels = {clean(x).casefold() for x in record.get("section_labels") or ()}
    if labels & NEWS_OPINION_LABELS:
        return "publisher opinion label on news desk"
    if (record.get("subsection") or "").casefold() in NEWS_LETTER_SUBSECTIONS:
        return "signed letter to the editor on news desk"
    return ""


def record_genre(site, title, subsection, byline, notices=()):
    """News articles share one genre. Opinion formats come from the page."""
    if site.desk == "news":
        return "news"
    return genre(title, subsection, byline, notices)


def classify_news(site, soup, info, title, label):
    """Keep the publisher's labels for an article found in a news listing.

    The listing is the evidence of scope, as a section index is for opinion.
    No label is inferred from the text, and labels from other desks stay in
    section_labels so that the analysis can filter them later.
    """
    keywords = info.get("keywords") or []
    if isinstance(keywords, str):
        keywords = keywords.split(",")
    if not isinstance(keywords, list):
        keywords = []
    section = info.get("articleSection", "")
    labels = [
        clean(t) for t in ([section] if not isinstance(section, list) else section)
    ]
    labels.extend(
        text(x)
        for x in soup.select(
            'article.full-article .kicker a, article header a[href*="/category/"], .td-category a, .sno-story-wrap a[rel="category tag"]'
        )
    )
    labels.extend(
        clean(x.get("content")) for x in soup.select('meta[property="article:section"]')
    )
    for el in soup.select("article.post, article.post-item-single")[:1]:
        labels.extend(
            c[9:].replace("-", " ")
            for c in el.get("class", [])
            if c.startswith("category-")
        )
    if site.layout == "snworks":
        labels.extend(clean(x) for x in keywords if isinstance(x, str))
    labels = unique(
        x
        for x in labels
        # SNworks fills articleSection with this placeholder on older pages.
        if x.lower() not in {"homepage", "featured", "home"}
    )
    if NON_TEXT.match(title):
        raise Excluded("non-written format")
    names = {v.casefold(): v for v in site.sections.values()}
    targeted = [names[x.casefold()] for x in labels if x.casefold() in names]
    section = site.section
    sub = next((x for x in targeted if x != section), "")
    if not sub and label and label != section:
        sub = label
    return section, sub, unique(labels + [label])


def classify(site, soup, info, title, label, origin, flags, canonical, byline):
    if site.desk == "news":
        return classify_news(site, soup, info, title, label)
    keywords = info.get("keywords") or []
    if isinstance(keywords, str):
        keywords = keywords.split(",")
    if not isinstance(keywords, list):
        keywords = []
    section = info.get("articleSection", "")
    labels = [
        clean(t) for t in ([section] if not isinstance(section, list) else section)
    ]
    labels.extend(
        text(x)
        for x in soup.select(
            'article.full-article .kicker a, article header a[href*="/category/"], .td-category a, .sno-story-wrap a[rel="category tag"]'
        )
    )
    labels.extend(
        clean(x.get("content")) for x in soup.select('meta[property="article:section"]')
    )
    # Related story cards often have the same post classes and unrelated tags.
    for el in soup.select("article.post, article.post-item-single")[:1]:
        labels.extend(
            c[9:].replace("-", " ")
            for c in el.get("class", [])
            if c.startswith("category-")
        )
    if site.layout == "snworks":
        labels.extend(clean(x) for x in keywords if isinstance(x, str))
    uncategorized = any(x.casefold() == "uncategorized" for x in labels)
    labels = unique(
        x
        for x in labels
        if x.lower()
        not in {"homepage", "uncategorized", "featured", "opinion top", "home"}
    )
    targeted = [
        x
        for x in labels
        if OPINION.search(x) or x.lower() in {v.lower() for v in site.sections.values()}
    ]
    if (
        site.key in {"ucsd", "swarthmore", "uoregon", "utaustin"}
        and label == "Archive search"
    ):
        # An all-desk search result does not establish its own section.
        label = ""
        if site.key == "ucsd":
            targeted = [t for t in targeted if t.casefold() != "column"]
    # WordPress has separate categories for Columns and columns-sports.
    # Cross-listed articles keep the full set of category labels.
    if (
        site.key == "uoregon"
        and origin in {"legacy", "sitemap"}
        and {t.casefold() for t in targeted} == {"columns-sports"}
    ):
        targeted = []
    filed = targeted.copy()
    if site.key == "swarthmore" and "letters" in {t.casefold() for t in labels}:
        links = soup.select(".entry-content a[href]")
        if (
            len(links) >= 10
            and sum(
                bool(re.search(r"jerseys?|wholesale", a["href"], re.IGNORECASE))
                for a in links
            )
            >= 3
            and re.search(
                r"\bbetting\b", text(soup.select_one(".entry-content")), re.IGNORECASE
            )
        ):
            raise Excluded("commercial link spam in migrated letters archive")
    if site.key == "uoregon" and label == "Editor's Note":
        if byline.casefold() == "ethos" or any(t.casefold() == "ethos" for t in labels):
            raise Excluded("Ethos magazine outside newspaper scope")
        if "opinion" not in {t.casefold() for t in labels}:
            if not re.search(
                r"\bDaily Emerald Editor[- ]in[- ]Chief\b", byline, re.IGNORECASE
            ):
                raise Excluded("unverified newspaper editor note")
            flags.append("standalone_editor_note")
            return label, "", unique([*labels, label])
    if site.key == "utaustin" and label == "30 Column" and "Opinion" not in labels:
        if "30 Column" not in labels:
            raise ParseError("farewell column missing article category")
        flags.append("standalone_farewell_column")
        return label, "", labels
    # Staff Columns is shared with Arts and Sports. Its presence on a story
    # from another desk cannot stand in for the paper's Opinion designation.
    if (
        site.key == "dartmouth"
        and label in {"Staff Columns", "Guest Columns", "Senior Columns"}
        and "opinion" not in {tag.casefold() for tag in labels}
        and any(
            tag.casefold() in {"arts", "sports", "news", "mirror"} for tag in labels
        )
    ):
        raise Excluded("publisher section outside opinion")
    if site.key == "ucsb":
        targeted = nexus_sections(site, labels)
        if targeted:
            labels = targeted.copy()
    from_search = site.key in dated.KINDS and label == sun.SEARCH_LABEL
    if from_search:
        if not any(
            re.fullmatch(
                r"opinions?|(?:guest[ -])?opinion[ -]columns?", item, re.IGNORECASE
            )
            for item in labels
        ) and any(
            re.match(
                r"^(?:arts|sports|news|dining|science|multimedia|mirror)(?:\b|_)",
                item,
                re.IGNORECASE,
            )
            for item in labels
        ):
            raise Excluded("publisher section outside opinion")
        # The search index spans every desk. Its title is never a section.
        label = ""
    if not targeted and origin in {"legacy", "sitemap"}:
        if site.key == "uoregon":
            if inference := emerald_archive_genre(
                site,
                soup,
                title,
                byline,
                labels,
                canonical,
                uncategorized=uncategorized,
            ):
                sub, flag = inference
                flags.append(flag)
                section = next(iter(labels), "Uncategorized")
                return section, sub, unique([*labels, section, sub])
            if not label:
                raise Excluded("no opinion evidence in publisher archive search")
        if site.key == "ucsd":
            if evidence := guardian_archive_genre(site, soup, title, labels):
                sub, flag = evidence
                flags.append(flag)
                section = next(iter(labels), "Uncategorized")
                return section, sub, unique([*labels, section, sub])
            if not label:
                raise Excluded("no opinion evidence in publisher archive search")
        if (
            site.key == "swarthmore"
            and "voices" in {x.casefold() for x in labels}
            and LETTER_HEADING.match(title)
        ):
            sub = (
                "Open Letter"
                if re.search("open letter", title, re.IGNORECASE)
                else "Letter to the Editor"
            )
            flags.append("classified_by_headline")
            return labels[0], sub, unique([*labels, sub])
        if site.key == "ucsantacruz" and re.match(
            r"^Correction\s*:", title, re.IGNORECASE
        ):
            raise Excluded("correction notice")
        if heading := migrated_heading(site, title, labels):
            targeted = [heading.group()]
            labels.extend(targeted)
            flags.append("classified_by_headline")
        elif evidence := archived_opinion(
            site, soup, title, canonical, byline, labels, keywords
        ):
            subtype, flag = evidence
            targeted = [subtype]
            labels.extend(targeted)
            flags.append(flag)
            if site.key == "cornell":
                labels.insert(0, "Uncategorized")
            if from_search and site.key == "dartmouth":
                original_section = (
                    clean(info.get("articleSection", ""))
                    if isinstance(info.get("articleSection"), str)
                    else ""
                )
                original_section = original_section or "Uncategorized"
                return original_section, subtype, unique([original_section, subtype])
        elif (
            site.key == "ucsantacruz"
            and not labels
            and re.search(
                r"/letters?-to-the-editors?(?:-\d+)?/?$", canonical, re.IGNORECASE
            )
            and re.fullmatch(
                r"(?:Dear|To the) Editors?[,:]?",
                text(soup.select_one(".post-single-content p")),
                re.IGNORECASE,
            )
        ):
            targeted = ["Letter to the Editor"]
            labels.extend(targeted)
            flags.append("letter_salutation_and_permalink")
        elif labels:
            raise Excluded("publisher section outside opinion")
        elif from_search and site.key in {"upenn", "dartmouth"}:
            raise Excluded("no opinion evidence on unclassified article")
        elif (
            site.key == "cornell"
            and "Uncategorized" in keywords
            and origin == "sitemap"
            and not label
        ):
            raise Excluded("no opinion evidence on uncategorized article")
        elif (
            site.key == "swarthmore"
            and re.search(r"-op-ed/?$", canonical, re.IGNORECASE)
            and re.match(
                r"Editor['’]s note: This article was initially published in The Daily Gazette\b",
                text(soup.select_one(".entry-content p")),
                re.IGNORECASE,
            )
        ):
            targeted = ["Op-Ed"]
            labels.extend(targeted)
            flags.append("archive_note_and_permalink")
        elif description := migrated_self_description(site, canonical, soup, byline):
            targeted = [description]
            labels.extend(targeted)
            flags.append("classified_by_self_description")
        else:
            raise ParseError("opinion classification unverified")
    if (
        site.layout == "snworks"
        and not targeted
        and labels
        and re.search(
            r"^(?:news|sports|arts|multimedia|campus news)$", labels[0], re.IGNORECASE
        )
    ):
        raise Excluded("publisher section outside opinion")
    if NON_TEXT.match(title):
        raise Excluded("non-written format")
    if site.key == "ucsb":
        categories = nexus_sections(site, [*labels, label])
        section = "Opinión" if "Opinión" in categories else site.section
        sub = next((c for c in categories if c not in {"Opinion", "Opinión"}), "")
        return section, sub, categories
    section = next(
        (x for x in targeted if x.lower() in {"opinion", "opinions", "opinión"}),
        site.section,
    )
    if site.key == "cornell" and "Uncategorized" in labels:
        section = "Uncategorized"
    if (
        site.key in {"ucsd", "swarthmore"}
        and filed
        and not any(x.casefold() in {"opinion", "opinions"} for x in filed)
    ):
        section = filed[0]
    if "board_byline_outside_opinion_index" in flags:
        section = next(
            (x for x in labels if x.casefold() in {"elections", "other stories"}),
            section,
        )
    sub = next(
        (
            x
            for x in targeted
            if not re.fullmatch(r"opini[oó]ns?", x, re.IGNORECASE)
            and "," not in x
            # This is the umbrella Opinion category's URL slug, not a byline genre.
            and not (site.key == "ucsantacruz" and x == "op ed")
        ),
        "",
    )
    if site.key in {"ucsd", "swarthmore"} and section == sub:
        sub = ""
    # The Guardian's migrated Editorials index also contains film features
    # and sports recaps. Retain its classification and make it filterable.
    if site.key == "ucsd" and section == "Editorials" and not sub:
        flags.append("standalone_editorials_category")
    if (
        not sub
        and label.lower() != section.lower()
        and not (site.key in {"ucsd", "swarthmore"} and label == site.section)
    ):
        sub = label
    return section, sub, unique(labels + [label])


def build_record(
    site,
    *,
    original,
    canonical,
    final,
    title,
    subtitle,
    byline,
    authors,
    paragraphs,
    section,
    subsection,
    labels,
    evidence,
    flags,
    method,
    archive,
    retrieved,
    source_hash,
    source_matches,
    rights="",
    ocr="none",
    publisher_notes=(),
):
    if not title:
        raise ParseError("missing headline")
    publisher_title = None
    if site.key == "cornell" and method.startswith("html:"):
        rendered = sun.headline_text(title)
        if rendered != title:
            publisher_title, title = title, rendered
            flags.append("rendered_headline")
            if "<s>" in publisher_title.lower():
                flags.append("headline_strikethrough")
    if (
        site.key == "cornell"
        and byline == sun.ARCHIVE_ACCOUNT
        and source_matches
        and "Uncategorized" in labels
    ):
        if printed := sun.printed_credit(paragraphs):
            pos, credit = printed
            publisher_notes = [*publisher_notes, paragraphs[pos]]
            paragraphs = paragraphs[:-1] if pos == -1 else paragraphs[1:]
            authors = individual_authors([credit])
            flags.append("author_in_publisher_note")
            if sun.BOARD.fullmatch(credit):
                flags.append("signed_by_editorial_board")
        elif subsection == "Letters to the Editor" and paragraphs:
            signed = re.fullmatch(
                r"[—–-]?\s*([A-Z][\w.’'-]+(?: [A-Z][\w.’'-]+){1,4}) (?:grad|[‘’']\d\d)",
                paragraphs[-1],
            )
            if signed:
                authors = [signed[1]]
                flags.append("author_in_signature")
    if site.key == "uoregon" and source_matches:
        if (
            "editor_named_in_headline" in flags
            and byline == "Daily Emerald"
            and (heading := EMERALD_EDITOR_HEADING.fullmatch(title))
        ):
            authors = [heading[1]]
            flags.append("author_in_headline")
        if "signed_letter_outside_opinion_index" in flags and (
            writer := emerald_letter_credit(paragraphs)
        ):
            authors = [writer]
            publisher_notes = [*publisher_notes, paragraphs[-1]]
            paragraphs = paragraphs[:-1]
            flags.append("author_in_signature")
        if len(paragraphs) > 1:
            # A named editor sometimes uploaded the board's position. Keep
            # the published byline and require an actual collective credit.
            if EMERALD_BOARD_SIGNATURE.fullmatch(paragraphs[-1]):
                flags.append("signed_by_editorial_board")
                if EMERALD_BOARD_ROSTER.fullmatch(paragraphs[0]):
                    publisher_notes = [paragraphs[0], *publisher_notes]
                    paragraphs = paragraphs[1:]
            for pos in (0, -1):
                if EMERALD_BOARD.fullmatch(paragraphs[pos]):
                    flags.append("signed_by_editorial_board")
                    if pos == 0:
                        publisher_notes = [paragraphs[0], *publisher_notes]
                        paragraphs = paragraphs[1:]
                    else:
                        publisher_notes = [*publisher_notes, paragraphs[-1]]
                        paragraphs = paragraphs[:-1]
                    break
        if (
            "signed_opinion_blog" in flags
            and len(paragraphs) > 2
            and paragraphs[-2] == "Sincerely,"
            and re.fullmatch(PRINTED_NAME, paragraphs[-1])
        ):
            authors = [paragraphs[-1]]
            flags.append("author_in_signature")
        if "signed_column" in flags and byline == "Daily Emerald":
            surname = title.partition(":")[0]
            if credit := re.search(
                rf"\bI, ([A-Z][\w’'-]+ {re.escape(surname)}),", " ".join(paragraphs)
            ):
                authors = [credit[1]]
                flags.append("author_in_self_identification")
        if "editor_letter_and_newsroom_reference" in flags and len(paragraphs) > 2:
            signers = [
                m[1]
                for p in paragraphs[-2:]
                if (
                    m := re.fullmatch(
                        rf"({PRINTED_NAME}), (?:Editor in Chief|(?:Print )?Managing Editor)",
                        p,
                    )
                )
            ]
            if len(set(signers)) == 2 and byline in signers:
                authors = signers
                flags.append("author_in_signature")
        if (
            byline == "Guest"
            and paragraphs
            and (credit := re.fullmatch(rf"By ({PRINTED_NAME})", paragraphs[0]))
        ):
            authors = [credit[1]]
            publisher_notes = [paragraphs[0], *publisher_notes]
            paragraphs = paragraphs[1:]
            flags.append("author_in_publisher_note")
        if (
            not subtitle
            and len(paragraphs) >= 3
            and paragraphs[0].startswith("Opinion: ")
            and EMERALD_DIVIDER.fullmatch(paragraphs[1])
        ):
            subtitle, paragraphs = paragraphs[0], paragraphs[2:]
        paragraphs = [p for p in paragraphs if not EMERALD_DIVIDER.fullmatch(p)]
    if (
        site.key == "ucsd"
        and source_matches
        and byline == "UCSD Faculty"
        and any(re.fullmatch(FACULTY_INVITATION, n) for n in publisher_notes)
        and (signed := faculty_signatures(paragraphs))
    ):
        authors = signed
        flags.append("author_in_signature")
    if site.key == "ucsd" and source_matches and paragraphs:
        if guardian_board_position(title, paragraphs):
            flags.append("signed_by_editorial_board")
            if not subsection and section != "Editorials":
                subsection = "Editorials"
                labels = unique([*labels, subsection])
            if (not byline or byline == "Guardian Staff") and (
                members := guardian_board_members(paragraphs)
            ):
                authors = members
                flags.append("author_in_signature")
        if (
            len(paragraphs) > 1
            and GUARDIAN_GUEST.match(paragraphs[0])
            and len(paragraphs[0]) <= 600
        ):
            note = paragraphs[0]
            flags.append("guest_submission")
            name, student = guardian_guest_credit(note)
            if name and (not byline or byline in {"Guest Writer", "Guardian Staff"}):
                authors = [name]
                flags.append("author_in_publisher_note")
                if student:
                    flags.append("student_in_publisher_note")
            # Keep unlabeled multi-sentence introductions in the article if
            # there is no clear boundary between the credit and guest prose.
            if re.match(r"^Editor[’']s note:", note, re.IGNORECASE) or not re.search(
                r"[.!?] [A-Z]", note
            ):
                publisher_notes = [note, *publisher_notes]
                paragraphs = paragraphs[1:]
        if GUARDIAN_QUICK.match(title):
            names = guardian_signatures(paragraphs, title)
            if len(names) >= 2 and (
                byline == "Guardian Staff" or set(authors) < set(names)
            ):
                authors = names
                flags.append("author_in_signature")
    published, date_source = publication(site, evidence, flags)
    if (
        site.key == "ucsd"
        and source_matches
        and (not byline or byline in {"Guardian Staff", "Guest Writer"})
    ):
        signers, students = guardian_letter_authors(paragraphs, published)
        if not signers:
            signers, students = guardian_editorial_reply(paragraphs, title)
        if signers:
            authors = signers
            flags.append("author_in_signature")
            if students:
                flags.append("student_signatures")
            if not subsection and section in {"Opinion", "News", "Uncategorized"}:
                subsection = "Letter to the Editor"
    if (
        site.key == "ucsd"
        and not byline
        and not authors
        and source_matches
        and paragraphs
    ):
        credit = re.fullmatch(rf"By ({GUARDIAN_NAME}) • {GUARDIAN_ROLE}", paragraphs[0])
        if credit:
            byline, authors, paragraphs = paragraphs[0], [credit[1]], paragraphs[1:]
            flags.append("byline_in_body")
        elif printed := guardian_credits(paragraphs, title):
            byline, authors, paragraphs = printed
            flags.append("byline_in_body")
        elif names := guardian_signatures(paragraphs, title):
            authors = names
            flags.append("author_in_signature")
        else:
            for note in publisher_notes:
                if match := re.fullmatch(GUARDIAN_CONTACT, note):
                    authors = [name for name in match.groups() if name]
                    flags.append("author_in_publisher_note")
                    break
    if (
        site.key == "swarthmore"
        and source_matches
        and method.startswith("html:")
        and any(
            "initially published in The Daily Gazette" in p for p in publisher_notes
        )
    ):
        corrected = [gazette_text(p) for p in paragraphs]
        if corrected != paragraphs:
            flags.append("repaired_encoding")
            paragraphs = corrected
        if any(re.search(r"Ä‚|Â |Ã[\u00a0-\u00bf]|[\x80-\x9f]", p) for p in paragraphs):
            flags.append("encoding")
    if site.key == "uoregon" and source_matches and "2011" <= published < "2015":
        paragraphs, notes = emerald_annotations(paragraphs, flags)
        publisher_notes = [*notes, *publisher_notes]
    body = "\n\n".join(paragraphs)
    words = len(body.split())
    if site.key == "cornell" and re.fullmatch(
        r"(?:To the|Dear) Editors?[:,](?:\s+Original Author:\s*[^\n]{1,120})?",
        body.strip(),
        re.IGNORECASE,
    ):
        raise ParseError("letter salutation without article text")
    if (
        site.key == "cornell"
        and re.match(r"^KVETCH(?:!|:|\s*\|)", title)
        and re.search(r"\bSun columnists and editors\b", body, re.IGNORECASE)
        and re.fullmatch(r".{1,240}?\bKVETCH!(?:\s+[\w’'-]+){0,4}", body, re.DOTALL)
    ):
        raise ParseError("column introduction without entries")
    if words < 5 or len(body) < 30 or clean(body) == clean(title):
        raise ParseError("missing or truncated body")
    if re.search(
        r"(?:log in|subscribe|sign in) to (?:continue|read (?:this|the full))",
        body,
        re.IGNORECASE,
    ):
        raise ParseError("restricted or incomplete body")
    if (
        site.key == "swarthmore"
        and set(flags) & {"addressed_to_community", "reply_and_letter_permalink"}
        and (signed := student_signatures(paragraphs, int(published[:4])))
    ):
        authors = signed
        flags.append("student_signatures")
    if words < 80:
        flags.append("short")
    if words > 4000:
        flags.append("long")
    if len(paragraphs) == 1:
        flags.append("single_paragraph")
    if not byline:
        flags.append("missing_byline")
    if not source_matches:
        flags.append("source_mismatch")
    if re.search(
        r"^(?:read more|most read|advertisement|related stories|comments powered by|subscribe to our|share this|more like this|sponsored content)\b",
        body,
        re.IGNORECASE | re.MULTILINE,
    ):
        flags.append("possible_boilerplate")
    if re.search(r"\uFFFD|â€|Ã©", body):
        flags.append("encoding")
    if re.search(r"(?:\.{3}|…|\[\s*\.{3}\s*\])$", body):
        flags.append("possibly_truncated")
    # Another issue describes this series as syndicated to college papers.
    # Require both the printed series schedule and its signed credit.
    if (
        site.key == "cornell"
        and "Original Author: Barack Obama" in publisher_notes
        and body.endswith("From Barack appears once this semester.")
    ) or re.search(
        r"(?:first|originally|initially) (?:published|appeared)|republished (?:from|with)|reprinted (?:from|with)|intended publication in over \d+ student newspapers|column syndicated to college (?:media outlets|newspapers)",
        "\n".join([body, *publisher_notes]),
        re.IGNORECASE,
    ):
        flags.append("possible_syndication")
    if len(paragraphs) > 4 and len(set(paragraphs)) < 0.8 * len(paragraphs):
        flags.append("repeated_paragraphs")
    if site.key == "cornell" and source_matches:
        authors = sun_contributors(title, byline, authors, paragraphs, published, flags)
    if not byline and not authors and source_matches:
        authors = unbylined_contributors(site.key, title, paragraphs, flags)
    if (
        site.key == "uoregon"
        and (not authors or authors in (["Emerald Submissions"], ["Guest"]))
        and (credited := emerald_authors(publisher_notes))
    ):
        authors = credited
        flags.append("author_in_publisher_note")
    if site.key == "uoregon" and byline == "Guest" and authors == ["Guest"]:
        guests, flag = emerald_guest_credit(paragraphs)
        if guests:
            authors = guests
            flags.append(flag)
    if site.key == "ucdavis" and not authors and not byline and source_matches:
        authors = aggie_contributors(paragraphs, publisher_notes, flags)
    kind = record_genre(site, title, subsection or section, byline, publisher_notes)
    if (
        site.key == "utaustin"
        and kind == "letter"
        and not authors
        and not byline
        and source_matches
    ):
        authors = texan.letter_names(
            title, subsection or section, paragraphs, PRINTED_NAME, flags
        )
    if site.key == "ucdavis" and not authors and not byline and source_matches:
        names, evidence_flags = aggie.printed_credits(
            title, kind, paragraphs, PRINTED_NAME, STUDENT_BIO
        )
        if names:
            authors = names
            flags.extend(evidence_flags)
    if (
        site.key == "uoregon"
        and source_matches
        and kind == "letter"
        and byline == "Daily Emerald"
        and authors == [byline]
    ):
        signers, evidence_flags = emerald.letter_signatures(paragraphs, PRINTED_NAME)
        if signers:
            authors = signers
            flags.extend(evidence_flags)
    record = {
        "article_id": digest(site.key + "\0" + canonical),
        "institution": site.key,
        "college": site.college,
        "newspaper": site.name,
        "original_url": original,
        "canonical_url": canonical,
        "final_url": final,
        "title": title,
        "publisher_title": publisher_title,
        "subtitle": subtitle or None,
        "body": body,
        "paragraphs": paragraphs,
        "publisher_notes": list(publisher_notes),
        "word_count": words,
        "byline": byline or None,
        "authors": authors,
        "author_type": author_type(
            byline,
            subtitle,
            authors,
            paragraphs,
            kind,
            published,
            publisher_notes,
            flags,
        ),
        "section": section,
        "subsection": subsection or None,
        "section_labels": labels,
        "genre": kind,
        "published": published,
        "date_precision": {4: "year", 7: "month", 10: "day"}[len(published)],
        "date_source": date_source,
        "modified": parsed_date(evidence.get("dateModified"), site) or None,
        "date_evidence": json.dumps(evidence, sort_keys=True, ensure_ascii=False),
        "retrieved_at": retrieved,
        "source_archive": archive,
        "extraction_method": method,
        "content_hash": digest(body),
        "source_hash": source_hash,
        "source_matches": source_matches,
        "extraction_status": "review" if flags else "verified",
        "review_flags": sorted(set(flags)),
        "ocr_status": ocr,
        "rights_notice": rights or None,
        "duplicate_group": None,
    }
    if site.key == "uoregon" and site.desk == "opinion":
        signed_emerald_genre(record)
    if site.desk == "news" and (reason := news_scope_exclusion(record)):
        raise Excluded(reason)
    return record


def signed_emerald_column(caption, byline, labels, reviewed=False):
    """Measure the commentary without counting words or initials in the credit."""
    if not byline or not any(t.casefold() == "columns" for t in labels):
        return False
    value = text(caption)
    credit = re.search(
        rf"\(\s*{re.escape(byline)}\s*/\s*Emerald\s*\)$", value, re.IGNORECASE
    )
    if not credit:
        return False
    prose = value[: credit.start()].strip()
    words = len(prose.split())
    endings = len(re.findall(r"[.!?][”’\"']?(?=\s|$)", prose))
    return words >= 100 or (words >= 60 and endings >= 3) or (reviewed and endings >= 2)


def penn_art_credits(soup, paragraphs, names, title):
    """An image can have an artist bio and a deck without a written column."""
    if not names or len(paragraphs) not in {1, 2}:
        return False
    printed = [
        p
        for p in soup.select("article.full-article .article-content > p")
        if clean(p.get_text()) == paragraphs[-1]
    ]
    if len(printed) != 1:
        return False
    by = printed[0]
    artists = [text(x) for x in by.select("em strong")]
    if (
        sorted(a.casefold() for a in artists) != sorted(n.casefold() for n in names)
        or any(a + " is " not in paragraphs[-1] for a in artists)
        or "".join(paragraphs[-1].split())
        != "".join("".join(e.get_text().split()) for e in by.select("em"))
        or len(paragraphs[-1].split()) > 45 * len(names)
    ):
        return False
    if len(paragraphs) == 1:
        return True
    return (
        len(paragraphs[0].split()) <= 50
        and meta(soup, "og:description") == paragraphs[0]
        and bool(
            re.match(r"^(?:Guest |Editorial )?Cartoon by ", title, re.IGNORECASE)
            or re.match(r"^In this week['’]s opart,", paragraphs[0], re.IGNORECASE)
        )
    )


def media_evidence(site, soup, nodes, labels, title):
    """An illustration is only decisive when there is no accompanying prose."""
    if (
        site.key == "upenn"
        and re.fullmatch(
            r"Apply to be an? Opinion Columnist[!.]?", title, re.IGNORECASE
        )
        and any(
            re.match(
                r"""^\s*document\.location\s*=\s*['"]https://docs\.google\.com/forms/""",
                script.get_text(),
            )
            for node in nodes
            for script in node.select("script")
        )
    ):
        return "application form"
    if (
        site.key == "utaustin"
        and re.search(r"\bin (?:four|4) pictures[.!]?$", title, re.IGNORECASE)
        and soup.select_one(
            '.sno-story-wrap img.feature-image[src*="/wp-content/uploads/"]'
        )
    ):
        return "picture panel"
    if (
        site.key == "ucsd"
        and re.fullmatch(
            r"Week of \d{1,2}/\d{1,2}[-–]\d{1,2}/\d{1,2}", title, re.IGNORECASE
        )
        and sum(len(n.select('img[src*="/campus_calendar/"]')) for n in nodes) >= 2
    ):
        return "calendar"
    if site.key == "ucdavis" and soup.select_one("article figure img[src]"):
        return "illustration"
    if site.key == "dartmouth" and soup.select_one(
        "article.full-article figure img[alt*='words' i]"
    ):
        return "poll"
    if site.key == "ucr":
        images = [i for node in nodes for i in node.select("img[src]")]
        if images and (
            any(
                label.casefold() in {"comic", "comics", "cartoon", "cartoons"}
                for label in labels
            )
            or any(
                re.search(
                    r"(?:^|[^a-z])(?:comic|cartoon)s?(?:$|[^a-z])",
                    i["src"],
                    re.IGNORECASE,
                )
                for i in images
            )
        ):
            return "cartoon"
    if site.key == "dartmouth" and any(
        re.search(r"\b(?:cartoon|comic)s?\b", img["alt"], re.IGNORECASE)
        for img in soup.select("article.full-article img[alt]")
    ):
        return "cartoon"
    if site.key == "upenn" and (
        ("opart" in labels and soup.select_one("article.full-article figure img[src]"))
        or len(
            soup.select(
                'article.full-article figure img[src][alt^="From a Sketchy Sketchbook |"]'
            )
        )
        >= 2
    ):
        return "cartoon"
    if site.key == "uoregon":
        credit = text(
            soup.select_one("#sno-story-body-content .archive-image > .archive-caption")
        )
        if (
            2 <= len(credit.split()) <= 5
            and credit == meta(soup, "og:description")
            and title.startswith(credit.split()[-1] + ": ")
            and not any(n.select_one("img[src], a[rel~=attachment]") for n in nodes)
        ):
            return "missing illustration"
        if any(
            re.search(
                r"/(?:ode-)?(?:comic|cartoon)(?:-[a-z0-9]+)*/?$",
                site.url(a["href"]),
                re.IGNORECASE,
            )
            for node in nodes
            if not text(node)
            for a in node.select("a[rel~=attachment][href]")
        ):
            return "cartoon"
        caption = text(soup.select_one(".sno-story-wrap .sno-story-photo-caption"))
        if re.match(r"^(?:Editorial )?Cartoon by\b", caption, re.IGNORECASE):
            return "cartoon"
        if re.match(
            r"^Editorial cartoon\s*[:|–—-]", title, re.IGNORECASE
        ) and soup.select_one(".sno-story-wrap img.feature-image"):
            return "cartoon"
    if site.key == "swarthmore" and any(
        re.search(
            r"[/_-]cartoon[-_.]",
            img.get("data-src") or img.get("src", ""),
            re.IGNORECASE,
        )
        and re.search(r"\bcartoon\b", img.get("title", ""), re.IGNORECASE)
        for node in nodes
        for img in node.select("figure img")
    ):
        return "cartoon"
    if site.key in {"ucsd", "utaustin"}:
        images = soup.select(".sno-story-wrap img.feature-image[src]")
        images.extend(img for node in nodes for img in node.select("img[src]"))
        if any(
            re.search(r"[/_-](?:Ed|Editorial)-Cartoon[-_.]", img["src"], re.IGNORECASE)
            for img in images
        ):
            return "cartoon"
    players = [embed["src"] for node in nodes for embed in node.select("iframe[src]")]
    if site.key == "uoregon" and any(
        re.match(
            r"^https://open\.spotify\.com/embed/episode/[\w-]+(?:[?]|$)", player["src"]
        )
        for player in soup.select(".sno-story-wrap .newembedcontainer iframe[src]")
    ):
        return "audio"
    if site.key == "uoregon" and any(
        re.match(r"^https?://w\.soundcloud\.com/player/", src) for src in players
    ):
        return "audio"
    if site.key == "utaustin":
        players.extend(
            t["src"]
            for t in soup.select(".sno-story-wrap .newembedcontainer iframe[src]")
        )
    if site.key in {
        "ucsd",
        "swarthmore",
        "utaustin",
        "uoregon",
        "cornell",
        "upenn",
    } and any(
        re.match(
            r"^(?:https?:)?//(?:www\.youtube\.com/embed/|player\.vimeo\.com/video/)",
            src,
            re.IGNORECASE,
        )
        for src in players
    ):
        if site.key == "swarthmore":
            return (
                "show"
                if re.search(r"^Swat 7:|\[Video\]$", title, re.IGNORECASE)
                else "video"
            )
        return (
            "episode"
            if re.match(r"^Unhinged:\s*Episode \d+", title, re.IGNORECASE)
            else "video"
        )
    return ""


def extract(
    site: Site,
    page: Page,
    *,
    original="",
    label="",
    origin="listing",
    retrieved=None,
    reviewed_caption_hash="",
):
    soup = BeautifulSoup(page.body, "lxml", from_encoding="utf-8")
    if page.forbids("noarchive", soup):
        raise ParseError("publisher noarchive directive")
    info = structured(soup)
    if info.get("isAccessibleForFree") in [False, "False", "false"]:
        raise ParseError("restricted article")
    flags = []
    link = soup.select_one('link[rel="canonical"][href]')
    href = link["href"] if link else meta(soup, "og:url")
    canonical = site.url(href, page.url) if href else page.url
    if not site.is_article(canonical):
        if not site.is_article(page.url):
            raise ParseError("redirect did not resolve to an article")
        flags.append("invalid_canonical")
        canonical = page.url
    title = text(soup.select_one(site.title)) or clean(
        html.unescape(str(info.get("headline") or meta(soup, "og:title")))
    )
    subtitle = text(
        soup.select_one(
            "article.full-article h1 + h2, .sno-story-subheadline, .sno-story-deck, .td-post-sub-title, .article-subtitle, .post-subtitle"
        )
    )
    visible = soup.select_one(site.date)
    evidence = {
        k: clean(v)
        for k, v in {
            "dateline": text(visible),
            "datePublished": info.get("datePublished"),
            "published_time": meta(soup, "article:published_time"),
            "time": visible.get("datetime") if visible else None,
            "meta_date": meta(soup, "date") or meta(soup, "pubdate"),
            "url": year_month_day(canonical),
            "dateCreated": info.get("dateCreated"),
            "dateModified": info.get("dateModified")
            or meta(soup, "article:modified_time"),
        }.items()
        if v
    }
    byline, names = bylines(site, soup, info)
    section, sub, labels = classify(
        site, soup, info, title, label or site.section, origin, flags, canonical, byline
    )
    if site.personal:
        notices = unique(
            clean(t)
            for t in soup.find_all(
                string=re.compile(r"©|Copyright|all rights reserved", re.IGNORECASE)
            )
            if t.parent.name not in {"script", "style"}
        )
        rights = "\n".join(notices)
        if not rights:
            raise ParseError("missing publisher rights notice")
    else:
        rights = meta(soup, "copyright")
    if site.key == "ucdavis":
        check_aggie_image(site, soup, title, page.url)
    for selector in site.body:
        nodes = soup.select(selector)
        if nodes:
            break
    if not nodes:
        raise ParseError("article container missing")
    if (
        site.key == "upenn"
        and page.forbids("nofollow", soup)
        and not any(text(node) for node in nodes)
        and any(
            re.match(r"\s*window\.location(?:\.href)?\s*=", script.string or "")
            for node in nodes
            for script in node.select("script")
        )
    ):
        raise ParseError("publisher nofollow directive on redirect-only article")
    if site.key == "ucr" and len(nodes) == 1:
        # A migrated rich-text wrapper is hidden from screen readers. Only
        # retain it when the public description and publisher count agree.
        wrapper = nodes[0].select_one(':scope > div[aria-hidden="true"] > div.aSG')
        description = meta(soup, "og:description")
        expected = info.get("wordCount")
        if (
            wrapper
            and len(description) >= 80
            and text(wrapper).startswith(description[:80])
            and isinstance(expected, int)
            and expected >= 100
            and abs(len(text(wrapper).split()) - expected) <= expected * 0.05
            and not wrapper.parent.has_attr("hidden")
            and not wrapper.parent.has_attr("style")
        ):
            del wrapper.parent["aria-hidden"]
            flags.append("matched_publisher_description_and_count")
    medium = media_evidence(site, soup, nodes, labels, title)
    penn_inline = site.key == "upenn" and any(
        n.select_one(":scope > p > img[src]") for n in nodes
    )
    penn_figure = site.key == "upenn" and (
        penn_inline
        or soup.select_one("article.full-article figure img[src]") is not None
    )
    caption = None
    if site.key == "uoregon":
        caption = soup.select_one(".sno-story-wrap .sno-story-photo-caption")
        if caption:
            caption.extract()
    # Hash the original source and compare every retained paragraph against
    # its visible text before discarding the page. Ignore formatting whitespace.
    opening = None
    if site.key == "ucdavis":
        opening = aggie_opening(nodes, meta(soup, "og:description"), flags, title)
        if aggie_endorsements(nodes, title):
            flags.append("endorsement_in_caption")
            selector += " + candidate figcaption"
        if aggie_photo_recap(nodes, title):
            flags.append("humor_in_captions")
            selector += " + photo recap captions"
    source_parts = [n.get_text() for n in nodes]
    if opening:
        source_parts.insert(*opening)
    source = "".join(source_parts)
    source = "".join(clean(source).split())
    if site.key == "swarthmore" and any(photo_diary(node, title) for node in nodes):
        flags.append("diary_in_captions")
    if site.key == "ucsantacruz" and any(quoted_dialogue(node) for node in nodes):
        flags.append("dialogue_in_address_tags")
    if site.key in {"ucr", "cornell"}:
        for node in nodes:
            if unique_pullquotes(node, site):
                flags.append("unique_pullquote")
            if site.key == "cornell":
                sun.recover_blocks(node, title, names, PRINTED_NAME, flags)
    if site.key == "ucsd" and not names and len(nodes) == 1:
        first = text(nodes[0].select_one(":scope > p"))
        sig = nodes[0].select_one(":scope > address > strong")
        if (
            sig
            and re.fullmatch(r"Dear Editors?[:,]", first, re.IGNORECASE)
            and text(sig.parent).startswith(("—", "–"))
            and 2 <= len(text(sig).split()) <= 6
        ):
            names = [text(sig)]
            flags.append("author_in_signature")
    cartoon = re.search(r"\bcartoonist\b", byline, re.IGNORECASE) and (
        any(n.select_one("figure img") for n in nodes)
        or soup.select_one(".sno-story-wrap img.feature-image")
        or (site.layout == "sno" and any(n.select_one("img[src]") for n in nodes))
    )
    interactive = re.match(
        r"^(?:DATA|INTERACTIVE)\s*[|:]", title, re.IGNORECASE
    ) and any(n.select_one("figure iframe") for n in nodes)
    if site.key == "ucsb" and soup.select_one(".custom-layout-post iframe"):
        interactive = True
    if site.key == "ucsb" and any(
        n.select_one(".os_widget, [data-opinionstage-embed-url]") for n in nodes
    ):
        interactive = True
    # Some archived Dartmouth panels lost the image. Require the publisher's
    # typed cartoon tag and a headline signed by the same credited artist.
    keywords = info.get("keywords")
    credits = info.get("author")
    signed_panel = (
        site.key == "dartmouth"
        and info.get("articleSection") == "Opinion"
        and isinstance(keywords, list)
        and "Opinion" in keywords
        and any(t in ("cartoon", "cartoon-of-the-day") for t in keywords)
        and isinstance(credits, list)
        and len(credits) == 1
        and isinstance(credits[0], str)
        and len(credits[0].split()) >= 2
        and title.startswith(credits[0].split()[-1] + ": ")
    )
    # Record the figure before removing it from the prose.
    tagged_cartoon = (
        site.layout == "snworks"
        and any(
            tag.strip().lower()
            in {"cartoon", "cartoons", "cartoon-of-the-day", "comic", "comics"}
            for tag in labels
        )
        and (signed_panel or soup.select_one("article.full-article img") is not None)
    )
    paragraphs = paragraphs_from(nodes, site, title)
    if (
        site.key == "upenn"
        and medium == "video"
        and penn.video_intro(
            title, paragraphs, {text(a) for n in nodes for a in n.select("a[href]")}
        )
    ):
        raise Excluded("video introduction and links without transcript")
    if not paragraphs and medium == "calendar":
        raise Excluded("image-only campus calendar")
    if medium == "missing illustration" and (
        not paragraphs or paragraphs == [meta(soup, "og:description")]
    ):
        raise ParseError("archive image credit without image or article text")
    if opening:
        if not paragraphs or (
            opening[0] and clean(nodes[0].get_text()) != paragraphs[0]
        ):
            raise ParseError("unmatched deck before opening paragraph")
        paragraphs.insert(*opening)
        selector += " + verified opening figcaption"
    if medium == "cartoon" and (
        not paragraphs
        or (site.key == "upenn" and penn_art_credits(soup, paragraphs, names, title))
        or (
            site.key == "uoregon"
            and len(paragraphs) == 1
            and len(paragraphs[0].split()) <= 20
        )
    ):
        raise Excluded("publisher-identified cartoon without article prose")
    credit = paragraphs
    if penn_inline and not paragraphs and names and "@" in meta(soup, "og:description"):
        credit = [meta(soup, "og:description")]
    if penn_figure and penn.credit_only(title, credit, names, labels):
        raise Excluded("illustration with contributor credit only")
    # On some migrated pieces the only signed commentary sits beneath the image.
    reviewed = bool(caption and reviewed_caption_hash == digest(text(caption)))
    if (
        caption
        and not paragraphs
        and signed_emerald_column(caption, byline, labels, reviewed)
    ):
        source = "".join(clean(caption.get_text()).split())
        selector = ".sno-story-wrap .sno-story-photo-caption"
        nodes = [caption]
        paragraphs = paragraphs_from(nodes, site, title)
        flags.append("signed_commentary_in_caption")
        if reviewed:
            flags.append("reviewed_caption")
    if (
        site.key == "uoregon"
        and not text(caption)
        and any(node.select_one("a[rel~=attachment][href]") for node in nodes)
    ):
        # A migrated image link can now point at a different post's photo.
        # An empty attachment alone establishes neither prose nor a cartoon.
        if not paragraphs:
            raise ParseError("unresolved attachment without article text")
        if (
            len(paragraphs) == 1
            and len(paragraphs[0].split()) < 40
            and re.match(
                r"^(?:This is what|Here is|The above|The following)\b",
                paragraphs[0],
                re.IGNORECASE,
            )
        ):
            raise ParseError("unresolved attachment with only an introduction")
    cleaned_words = sum(len(n.get_text().split()) for n in nodes)
    if cleaned_words > 40 + 1.15 * sum(len(p.split()) for p in paragraphs):
        flags.append("possible_omission")
    if not paragraphs and tagged_cartoon:
        raise Excluded("publisher-tagged cartoon without prose")
    if not paragraphs and (cartoon or interactive):
        raise Excluded(
            "credited cartoon without prose"
            if cartoon
            else "interactive feature without prose"
        )
    manuscript_notes = []
    if site.key == "ucdavis":
        deck = nodes[0].select_one("p:first-of-type > strong")
        if (
            paragraphs
            and deck
            and clean(deck.get_text()) == paragraphs[0]
            and not re.match(
                r"^(?:(?:written |submitted )?by[:\s])", paragraphs[0], re.IGNORECASE
            )
            and len(paragraphs[0]) < 220
            and len(paragraphs) > 1
        ):
            subtitle = paragraphs.pop(0)
        paragraphs, subtitle, manuscript_notes = aggie.manuscript(
            title, subtitle, paragraphs, flags
        )
        byline, names = aggie_byline(paragraphs, byline, names)
        if not paragraphs and any(
            t.casefold() in {"cartoon", "cartoons"} for t in labels
        ):
            raise Excluded("cartoon credit without article prose")
    if paragraphs and paragraphs[0] == title:
        paragraphs.pop(0)
    if site.key == "cornell" and nodes[0].select_one("p:first-of-type > :is(i,em)"):
        names = named_guest(byline, paragraphs) or names
    if (
        site.key == "utaustin"
        and not paragraphs
        and any(
            re.fullmatch(r"https?://(?:www\.)?imgur\.com/[a-zA-Z0-9]+/?", link["href"])
            and not text(link)
            for node in nodes
            for link in node.select("a[href]")
        )
    ):
        raise ParseError("unresolved attachment without article text")
    if (
        site.key == "utaustin"
        and paragraphs == ["Link"]
        and meta(soup, "og:description") == "Link"
        and not any(node.select_one("a[href]") for node in nodes)
    ):
        raise ParseError("publisher placeholder without article text")
    check_written_format(site, labels, paragraphs)
    source_matches = source_check(source, paragraphs)
    if source_matches:
        marked = (
            {text(t) for n in nodes for t in n.select("p > strong, p > em")}
            if site.key in {"ucsd", "utaustin"}
            and len(set(paragraphs)) < len(paragraphs)
            else set()
        )
        paragraphs = repetition.reconcile(site.key, paragraphs, flags, marked)
    paragraphs, notes = separate_notices(site, paragraphs)
    notes = [*manuscript_notes, *notes]
    if withdrawal_notice(site, paragraphs):
        raise Excluded("publisher withdrawal notice without article")
    if reason := media_only(site.key, title, labels, medium, paragraphs, notes):
        raise Excluded(reason)
    if medium in {"video", "episode"} and (
        not paragraphs
        or (
            medium == "episode"
            and len(paragraphs) == 1
            and paragraphs[0].startswith("Join Managing Editor ")
            and len(paragraphs[0].split()) < 80
        )
    ):
        raise Excluded("embedded video without written transcript")
    if medium == "show" and sum(len(p.split()) for p in paragraphs) < 100:
        intro = [
            p for p in paragraphs if not p.startswith("Featured image courtesy of ")
        ]
        if (
            not intro
            or (
                len(intro) == 1
                and title.startswith("Swat 7:")
                and intro[0].endswith("all in just about 7 minutes.")
            )
            or (
                title.endswith("[Video]")
                and intro[-1].endswith("made the video. Take a look:")
            )
        ):
            raise Excluded("embedded video without written transcript")
    return build_record(
        site,
        original=original or page.url,
        canonical=canonical,
        final=page.url,
        title=title,
        subtitle=subtitle,
        byline=byline,
        authors=names,
        paragraphs=paragraphs,
        section=section,
        subsection=sub,
        labels=labels,
        evidence=evidence,
        flags=flags,
        method=f"html:{selector}",
        archive=site.base,
        retrieved=retrieved or stamp(),
        source_hash=sha256(page.body).hexdigest(),
        source_matches=source_matches,
        rights=rights,
        publisher_notes=notes,
    )
