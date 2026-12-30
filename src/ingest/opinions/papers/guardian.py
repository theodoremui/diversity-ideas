"""UC San Diego opinion credits and signatures."""

import re

from ..parsing.common import unique
from ..parsing.common import PRINTED_NAME, STUDENT_BIO, STUDY_YEAR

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


