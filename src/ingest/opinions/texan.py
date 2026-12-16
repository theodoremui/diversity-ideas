"""Signature conventions on The Daily Texan's Firing Lines pages."""

import re


def grouped(title, ps, name):
    """Require a plausible signature at the end of every letter on the page."""
    if re.fullmatch(r"[A-Z][\w ]+ Years Later: (?:18|19)\d\d Firing Lines", title):
        # A reprint has an introduction and titled letters with salutations.
        # A separate address follows each signature and never supplies a name.
        starts = [
            i - 1
            for i, p in enumerate(ps)
            if i and re.fullmatch(r"To the Editor[:,]", p, re.IGNORECASE)
        ]
        ends = [j - 2 for j in starts[1:] + [len(ps)]]
        if len(starts) >= 2 and all(
            j - i >= 3 and re.fullmatch(name, ps[j]) and re.search(r"\d", ps[j + 1])
            for i, j in zip(starts, ends, strict=True)
        ):
            return [ps[j] for j in ends]
    if not ps[0].isupper():
        return []
    starts = [i for i, p in enumerate(ps) if p.isupper() and len(p.split()) <= 15]
    result = []
    if len(starts) < 2 or starts[0] != 0:
        return []
    for start, end in zip(starts, starts[1:] + [len(ps)], strict=True):
        credit = re.fullmatch(
            rf"({name})(?:, [\w' -]+ (?:student|freshman|sophomore|junior|senior))?",
            ps[end - 1],
        )
        if end - start < 3 or not credit or len(ps[end - 2].split()) < 8:
            return []
        result.append(credit[1])
    return result


STUDENT = re.compile(
    r"^(?:an? )?(?:[\w’'&/-]+,? ){0,12}(?:student|freshman|sophomore|junior|senior|PhD candidate)"
    r"(?=$| from |,| in response to | in [A-Z])",
    re.IGNORECASE,
)


def letter_names(title, section, ps, name_pattern, flags):
    if len(ps) < 2:
        return []
    if section == "Firing Lines":
        if re.search(r" Years Later: (?:18|19)\d\d Firing Lines$", title):
            flags.append("possible_syndication")
        if signed := grouped(title, ps, name_pattern):
            flags.append("author_in_signature")
            return list(dict.fromkeys(signed))
        signers = []
        unresolved = False
        for i, p in enumerate(ps[1:], 1):
            if not re.match(r"^[—–]", p):
                continue
            credit = p[1:].strip()
            if m := re.fullmatch(
                rf"Submitted by [a-z ,&-]+ (freshman|sophomore|junior|senior) ({name_pattern})",
                credit,
            ):
                signers.append((m[2], True))
                continue
            who, _, role = credit.partition(", ")
            who = who.removeprefix("UT alumnus ")
            if (
                not re.fullmatch(name_pattern, who)
                or re.search(
                    r"\b(?:Online|Reader|Department|Board|Association|Anonymous|Office)\b",
                    who,
                )
                or (not role and i < len(ps) - 2)
            ):
                unresolved = True
                continue
            if not role and i == len(ps) - 2:
                role = ps[-1]
            signers.append((who, bool(STUDENT.match(role))))
        if signers:
            flags.append("author_in_signature")
            if unresolved:
                flags.append("partial_signature_list")
            elif all(student for _, student in signers):
                flags.append("student_signatures")
            elif any(student for _, student in signers):
                flags.append("mixed_author_roles")
            return list(dict.fromkeys(who for who, _ in signers))
        if re.fullmatch(name_pattern, ps[-2]) and ps[-1] == "Former UT staff member":
            flags.append("author_in_signature")
            return [ps[-2]]
        if m := re.fullmatch(rf"({name_pattern}), Austin, TX", ps[-1]):
            flags.append("author_in_signature")
            return [m[1]]
    if (
        (
            section == "Firing Lines"
            or re.match(r"^Letter to the editor\b", title, re.IGNORECASE)
        )
        and (m := re.fullmatch(rf"({name_pattern}) is (?:a|an) (.{{4,180}})\.", ps[-1]))
        and (
            STUDENT.match(m[2])
            or re.match(
                r"(?:senior research fellow in the|alumnus of the University of Texas)\b",
                m[2],
            )
        )
    ):
        flags.append("author_in_bio")
        return [m[1]]
    return []
