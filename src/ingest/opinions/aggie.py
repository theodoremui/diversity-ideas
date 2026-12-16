"""Signature blocks in California Aggie letters and guest essays."""

import re

NOT_A_PERSON = re.compile(
    r"\b(?:UC|UCD|ASUCD|association|department|library|assistant|committee|board|"
    r"executive|staff|harbor|chapter|assembly|society|member|members|school|college|"
    r"professor|director|directorate|coalition|coordinator|office|editor|"
    r"students?|university|advocates?|intern|chancellor|resident|faculty|officer|"
    r"representative|senator|president|campus|class|team|community|friends|union|"
    r"dean|foundation|commission|chair|organization|project|group|alumni)\b",
    re.IGNORECASE,
)
ROLE = re.compile(
    r"\b(?:chancellor|editor|director|professor|faculty|lecturer|teaching assistant|"
    r"graduate student|staff member|manager|resident|research associate|senator|"
    r"president|representative|assembly majority leader|assistant|columnist|"
    r"coordinator|chair|organizer|alum(?:na|nus|ni)?|major|sophomore|freshman|"
    r"junior|senior|candidate|undergraduate|secretary|lawyer|mayor|councilmember|"
    r"class of [‘’']?\d{2,4}|Ph\.?D\.? student|Department of|Davis, CA|ASUCD)\b",
    re.IGNORECASE,
)
SIGNOFF = re.compile(
    r"(?:Sincerely|In solidarity|Regards|Signed|Respectfully|Thank you),?",
    re.IGNORECASE,
)
ACADEMIC = re.compile(
    r"(?:[A-Za-z &-]+ )?(?:graduate student|Ph\.?D\.? (?:student|candidate))\b"
    r"|(?:first|second|third|fourth|fifth|sixth)[- ]year\b.{0,90}\bmajor\b",
    re.IGNORECASE,
)


def closing_block(paragraphs):
    for i in range(len(paragraphs) - 2, -1, -1):
        p = paragraphs[i]
        if SIGNOFF.fullmatch(p) or (
            len(p.split()) >= 4 and re.search(r"""[.!?]["”’]?$""", p)
        ):
            return paragraphs[i + 1 :]
    return []


def printed_credits(title, kind, paras, name_pattern, student_bio):
    """Accept a byline substitute only for complete, signed contributions."""
    if kind not in {"letter", "open_letter", "guest_essay"} or re.match(
        r"^Letters\b", title, re.IGNORECASE
    ):
        return [], []
    block = closing_block(paras)
    if not block or len(block) > 16:
        return [], []
    # A guest essay may end with a short biography of its author.
    if kind == "guest_essay" and len(block) == 1 and len(block[0]) < 375:
        bio = re.fullmatch(
            rf"(?:Dr\. )?({name_pattern}) is (?:an? |the )?(.+)", block[0]
        )
        if (
            bio
            and not NOT_A_PERSON.search(bio[1])
            and ROLE.search(bio[2][:110])
            and all(bio[1] not in line for line in paras[:-1])
        ):
            flags = ["author_in_bio"]
            if student_role(bio[2], student_bio):
                flags.append("student_in_bio")
            return [bio[1]], flags
    # Require a name followed by an explicit role, on the same line or the next.
    # Do not attribute a compound letter by its final signer.
    out = []
    students = []
    j = 0
    while j < len(block):
        line = block[j].lstrip("-–— ")
        name, _, role = line.partition(", ")
        if not re.fullmatch(name_pattern, name) or NOT_A_PERSON.search(name):
            return [], []
        j += 1
        if not role and j < len(block):
            role = block[j]
            j += 1
        if (
            not role
            or len(role) > 165
            or not ROLE.search(role)
            or re.search(
                r"[@!?]|\.$|\b(?:and \d+ others|signed by|endorsed by|we|I|you)\b",
                role,
                re.IGNORECASE,
            )
        ):
            return [], []
        out.append(name)
        students.append(student_role(role, student_bio))
    if len(set(out)) != len(out):
        return [], []
    flags = ["author_in_signature"]
    if all(students):
        flags.append("student_signatures")
    elif any(students):
        flags.append("mixed_author_roles")
    return out, flags


def student_role(role, bio):
    words = re.sub(r"^(?:UC Davis|UCD) ", "", role, flags=re.IGNORECASE).casefold()
    study = bio.match(words)
    return not words.startswith(
        ("former ", "student assistant", "student staff")
    ) and bool((study and not study[1]) or ACADEMIC.match(words))
