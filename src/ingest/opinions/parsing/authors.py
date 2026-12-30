"""Extract author names and roles from article credits."""

import html
import re

from ..papers import penn_features as penn, sun
from ..papers.emerald_credits import EMERALD_NAMED
from .common import clean, text, unique
from .common import PRINTED_NAME, STUDENT_BIO, STUDY_YEAR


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
