"""Extract usable article text from publisher pages."""

import html
import json
import re
from hashlib import sha256

from bs4 import BeautifulSoup

from ..papers import aggie
from ..papers.aggie import (
    AGGIE_ART, AGGIE_SATIRE, AGGIE_SENIOR_NOTE,
    aggie_byline, aggie_contact, aggie_contributors, aggie_endorsements,
    aggie_opening, aggie_photo_recap, check_aggie_image,
)
from ..papers import emerald_credits as emerald
from ..papers.emerald_content import (
    EMERALD_BOARD_ROSTER, EMERALD_BOARD_SIGNATURE, EMERALD_DIVIDER,
    EMERALD_EDITOR_HEADING, EMERALD_STUDENTS, EMERALD_WRITER,
    emerald_annotations, emerald_authors,
    emerald_guest_credit, emerald_letter_credit,
)
from ..papers.emerald_credits import EMERALD_BOARD, EMERALD_NAMED, EMERALD_SUBMISSION
from ..papers import penn_features as penn
from ..papers.guardian import (
    FACULTY_INVITATION, GUARDIAN_CONTACT, GUARDIAN_GUEST,
    GUARDIAN_NAME, GUARDIAN_QUICK, GUARDIAN_ROLE, faculty_signatures,
    guardian_board_members, guardian_board_position, guardian_credits,
    guardian_editorial_reply, guardian_guest_credit, guardian_letter_authors,
    guardian_signatures,
)
from .common import PRINTED_NAME, STUDENT_BIO
from .authors import (
    author_type, bylines, individual_authors, named_guest, sun_contributors,
    unbylined_contributors,
)
from . import repeated_passages as repetition
from .common import Excluded, ParseError, clean, meta, text, unique
from .metadata import parsed_date, publication, structured
from .classify import check_written_format, classify
from .genres import NEXUS_SATIRE, OREGON_SATIRE, news_scope_exclusion, record_genre
from .paragraphs import (
    paragraphs_from, photo_diary, quoted_dialogue, source_check, unique_pullquotes,
)
from ..papers import sun
from ..papers import texan_firing_lines as texan
from .media_formats import media_evidence, media_only, penn_art_credits, signed_emerald_column
from ..collect.publisher_client import Page
from ..config.newspaper_sites import Site, year_month_day
from ..storage.progress_store import digest, stamp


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


def extract(
    site: Site,
    page: Page,
    *,
    original="",
    label="",
    origin="listing",
    retrieved=None,
    reviewed_caption_hash="",
    listing_date="",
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
            "listing": listing_date,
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
