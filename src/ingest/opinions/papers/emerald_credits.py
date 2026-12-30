"""Printed credits and signed genres in the Daily Emerald."""

import re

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
EMERALD_BOARD = re.compile(
    r"^(?:The following is the opinion of the Emerald(?:['’]s)? editorial board and not "
    r"(?:the organization|Emerald Media Group) as a whole"
    r"|This editorial reflects the views of the Emerald['’]s editorial board)\. "
    r"The editorial board is(?::| comprised of:| composed of) .{5,600}\.$",
    re.IGNORECASE,
)


def signed_opinion(title, byline, authors, name_pattern):
    """Match the surname rubric in Opinion without guessing a writer."""
    heading, _, subject = title.partition(": ")
    return bool(
        subject
        and byline
        and authors == [byline]
        and re.fullmatch(name_pattern, byline)
        and not re.search(
            r"\b(?:Emerald|Guest|News|Board|Team|Opinion|Staff|Editorial|Media|Desk|Submissions)\b",
            byline,
        )
        and heading.casefold().replace("’", "'")
        == byline.split()[-1].casefold().replace("’", "'")
    )


def student_mailbag(title, paragraphs, name_pattern):
    """A mailbag may bundle several short letters, each ending with a signature."""
    if not title.startswith("Mailbag: ") or len(paragraphs) < 2:
        return []
    names = []
    for i, p in enumerate(paragraphs):
        if "— " not in p:
            continue
        prose, _, credit = p.rpartition("— ")
        match = re.fullmatch(
            rf"({name_pattern}), (?:undergraduate )?student(?: and [a-z ]{{3,32}})?",
            credit,
        )
        if match and not POSITION.search(match[1]):
            preceding = prose.strip() if prose else paragraphs[i - 1] if i else ""
            if (
                not preceding.endswith((".", "!", "?"))
                or len(preceding.split()) < 4
                or re.search(r"— [^—]{2,70}, (?:undergraduate )?student\b", prose)
            ):
                return []
            names.append(match[1])
        elif not prose or len(credit.split()) < 12 and "," in credit:
            return []
        if i == len(paragraphs) - 1 and match and len(set(names)) == len(names):
            return names
    return []


def weekend_column(title, byline, paragraphs):
    """The recurring opening and sign-off also occur in the Opinion index."""
    if not paragraphs or not title.startswith(("Kirk: ", "Over the weekend: ")):
        return False
    if byline == "Emily Kirk":
        return paragraphs[0].startswith("Over the weekend, I ")
    if byline != "Daily Emerald" or not title.startswith("Kirk: "):
        return False
    return bool(
        re.search(
            r"(?:when we find out|we[’']ll see) what happens over the (?:next )?weekend\.$",
            paragraphs[-1],
        )
    )


# A title such as "Student Body President" also looks like a capitalized name.
# Rely on an explicit affiliation and parse the entire closing block.
POSITION = re.compile(
    r"\b(?:president|coordinator|director|member|vice[- ]chair|chair|senator|senate|"
    r"appointee|secretary|intern|staff|representatives?|professor|faculty|alumnus|alumna|"
    r"graduate teaching fellow|resident|co-founder|writer|student|senior|sophomore|"
    r"junior|freshman|undergraduate|candidate|facilitator|dean|GTF|ASUO|University|"
    r"association|executive|coalition|center|league|union|alliance|class of|"
    r"editor|assistant|club sports|commander|dispatcher|academics|prevention program|"
    r"MEChA|MCC|group|committee|campus ministry)\b",
    re.IGNORECASE,
)
STUDENT = re.compile(
    r"(?:UO student|University (?:student|undergraduate|graduate student|junior|senior|sophomore|"
    r"freshman|(?:[\w -]+ )?Masters Candidate|Ph\.D\. candidate(?:, [\w -]+)?))",
    re.IGNORECASE,
)


def letter_signatures(paragraphs, name_pattern):
    """Return no names when a roster is incomplete or attribution is unclear."""
    for index in range(len(paragraphs) - 2, -1, -1):
        p = paragraphs[index]
        if p in {"Sincerely,", "Signed,", "Respectfully,"} or (
            re.search(r"""[.!?]["”’]?$""", p) and len(p.split()) >= 3
        ):
            break
    else:
        return [], []
    closing = paragraphs[index + 1 :]
    signers = []
    roles = []
    inline = None
    name_with_initial = r"[A-Z][\w.’'-]+ [A-Z] [A-Z][\w.’'-]+"
    for line in closing:
        name, _, role = line.replace(" – ", ", ", 1).partition(", ")
        name = name.removesuffix(",")
        if (
            re.fullmatch(name_pattern, name) or re.fullmatch(name_with_initial, name)
        ) and not POSITION.search(name):
            if len(signers) != len(roles):
                return [], []
            if inline is None:
                inline = bool(role)
            elif bool(role) != inline:
                return [], []
            signers.append(name)
            if not role:
                continue
        elif signers and not inline:
            role = line
        else:
            return [], []
        if (
            not POSITION.search(role)
            or len(role) > 130
            or re.search(
                r"[.!?:]$|https?://|\b(?:others|endorsed|signed|and \d+)\b",
                role,
                re.IGNORECASE,
            )
        ):
            return [], []
        if len(roles) < len(signers):
            roles.append(role)
        # Additional positions under the same name supply no new signature.
    if not signers or len(signers) != len(roles):
        return [], []
    flags = ["author_in_signature"]
    students = [bool(STUDENT.fullmatch(role)) for role in roles]
    if all(students):
        flags.append("student_signatures")
    elif any(students):
        flags.append("mixed_author_roles")
    if len(set(signers)) < len(signers):
        flags.append("repeated_signature")
    return list(dict.fromkeys(signers)), flags
