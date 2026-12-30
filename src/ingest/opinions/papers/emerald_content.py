"""Daily Emerald article text and classification rules."""

import re
from copy import copy

from . import emerald_credits as emerald
from .emerald_credits import EMERALD_BOARD, EMERALD_NAMED, EMERALD_SUBMISSION
from ..parsing.authors import individual_authors
from ..parsing.common import Excluded, clean, text
from ..parsing.paragraphs import paragraphs_from
from ..parsing.common import PRINTED_NAME


EMERALD_WRITER = (
    r"This (?:letter|guest viewpoint) reflects the opinions of its writer, "
    r"([^,]{2,80}), and not of The Emerald as an organization\.$"
)


EMERALD_STUDENTS = (
    r"The views expressed below are those of students ([^,]{2,100}), "
    r"and do not necessarily reflect those of the Daily Emerald\.$"
)


EMERALD_DIVIDER = re.compile(r"[—–-]{3,}")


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
