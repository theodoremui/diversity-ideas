"""Evidence from The Daily Pennsylvanian's signed opinion features."""

import re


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
            r"(?: (?:His|Her|Their) email(?: address)? is [\w.+'-]+@\s*[\w.-]+\.\w+\.?)?",
            paragraphs[0],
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
