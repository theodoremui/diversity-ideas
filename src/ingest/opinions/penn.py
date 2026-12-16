"""Evidence from The Daily Pennsylvanian's signed opinion features."""

import re


def faculty_list(lines, name_pattern):
    """A faculty letter prints a name followed by one or more job titles."""
    names = []
    needs_role = False
    for line in lines:
        if re.search(r"\bProfessor\b", line):
            if not names:
                return []
            needs_role = False
        elif re.match(r"(?:Co-)?Director, ", line):
            if needs_role or not names:
                return []
        elif not needs_role and re.fullmatch(
            rf"(?:{name_pattern}(?:, (?:Jr|Sr)\.)?|[A-Z][\w'-]+ \([A-Z][\w'-]+\) [A-Z][\w'-]+)",
            line,
        ):
            names.append(line)
            needs_role = True
        else:
            return []
    if needs_role or len(names) < 2 or len(set(names)) != len(names):
        return []
    return names


def printed_signatures(heading, paragraphs, name_pattern):
    """Require a fully transcribed signature block and match any advertised count."""
    if heading == "Guest Statement":
        for i, line in enumerate(paragraphs[1:], 1):
            if re.match(
                r"Signatories as of [A-Z][a-z]+ \d{1,2}, \d{4} follow in alphabetical order\. "
                r"Wharton faculty\b",
                line,
            ):
                return faculty_list(paragraphs[i + 1 :], name_pattern)
    if match := re.fullmatch(
        r"Guest Column by (\d{1,3}) Penn Law faculty members", heading
    ):
        n = int(match[1])
        if (
            n < 2
            or len(paragraphs) < n + 3
            or paragraphs[-n - 2] != "Sincerely,"
            or not paragraphs[-n - 1].startswith("Penn Law faculty listed ")
        ):
            return []
        names = []
        for line in paragraphs[-n:]:
            label, _, role = line.partition(", ")
            name = re.sub(r" \([^()]{4,90}\)$", "", label)
            if not re.search(
                r"\b(?:Professor|Lecturer|Fellow)\b", role
            ) or not re.fullmatch(
                rf"(?:{name_pattern}|[A-Z][\w'-]+ de[A-Z][\w'-]+)", name
            ):
                return []
            names.append(name)
        return names if len(set(names)) == n else []
    if match := re.fullmatch(
        r"Letter to the Editor by (\d{1,3}) (Academic Advisors in the College)", heading
    ):
        n = int(match[1])
        if (
            n >= 2
            and len(paragraphs) >= n + 2
            and paragraphs[-n - 1] == match[2]
            and len(set(paragraphs[-n:])) == n
            and all(re.fullmatch(name_pattern, p) for p in paragraphs[-n:])
        ):
            return paragraphs[-n:]
    if heading == "Your Voice" and (
        match := re.fullmatch(
            rf"({name_pattern}) (?:19|20)\d\d College graduate", paragraphs[-1]
        )
    ):
        return [match[1]]
    return []


def credit_only(title, paragraphs, names, labels):
    """Earlier panels use plain text, bold or spans for the same artist credit."""
    if len(paragraphs) != 1 or len(paragraphs[0].split()) > 32:
        return False
    name, bar, _ = title.partition(" | ")
    if not bar or not 2 <= len(name.split()) <= 5:
        return False
    if names:
        if [n.casefold() for n in names] != [name.casefold()]:
            return False
    elif "opart" not in labels:
        return False
    return bool(
        re.fullmatch(
            re.escape(name.upper())
            + r" is an? (?:College|Engineering|Wharton|Nursing) "
            r"(?:freshman|sophomore|junior|senior) from "
            r"[\w’' -]{2,60}(?:, (?:[\w’' -]+|(?:[A-Z]\.){1,3}[A-Z]))?"
            r"(?:\.?, studying [\w ]{2,60})?\."
            r"(?: (?:His|Her|Their) email(?: address)?(?: is|:)? [\w.+'-]+@\s*[\w.-]+\.\w+\.?)?",
            paragraphs[0],
            re.IGNORECASE,
        )
    )


def video_intro(title, paragraphs, links):
    """A video description can be followed by a list of other episodes or columns."""
    if not paragraphs or sum(len(p.split()) for p in paragraphs) > 80:
        return False
    first, *rest = paragraphs
    if re.match(r"^Locust Talk with .+ \(Episode \d+\)", title):
        return (
            first.startswith("Columnist ")
            and "takes to Locust Walk" in first
            and ("video series" in first or "Locust Talk" in first)
            and (
                not rest
                or (
                    len(rest) == 1
                    and re.fullmatch(
                        r"Catch up on (?:her|his|their) last episode\.", rest[0]
                    )
                    and "last episode" in links
                )
            )
        )
    return (
        title.startswith("20 Questions with ")
        and first.startswith("Check out some of ")
        and first.endswith("columns so far:")
        and bool(rest)
        and all(p in links for p in rest)
    )
