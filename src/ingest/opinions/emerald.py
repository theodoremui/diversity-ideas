"""Printed credits in Daily Emerald letters published under the house account."""

import re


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
