"""Shared text helpers, patterns and extraction outcomes."""

import re

class ParseError(ValueError):
    """A recoverable failure, distinct from an intentional exclusion."""


class ImageOnly(ParseError):
    def __init__(self, image):
        self.image = image
        super().__init__("image-only post without accessible prose")


class Excluded(ValueError):
    """Positive evidence the page is out of scope."""


def clean(value):
    return " ".join(
        str(value or "").replace("\u200b", "").replace("\ufeff", "").split()
    )


def text(el):
    return clean(el.get_text(" ", strip=True)) if el else ""


def unique(items):
    return list(dict.fromkeys(x for x in items if x))


def meta(soup, key):
    item = soup.find("meta", attrs={"property": key}) or soup.find(
        "meta", attrs={"name": key}
    )
    return clean(item.get("content")) if item else ""


STUDY_YEAR = r"(?:(?:first|second|third|fourth|fifth|sixth|1st|2nd|3rd|4th|5th|6th)[- ]year|freshman|sophomore|junior|senior)"
STUDENT_BIO = re.compile(
    r"^(?:member of the class of (\d{4})\b"
    r"|(?:(?:graduate|doctoral|master['’]s|ph\.?d\.?|undergraduate) )?student\b(?! (?:affairs|services|life) )"
    r"|undergraduate(?:[.,]|$| (?:in|from|studying|at|who)\b)"
    r"|(?:(?:college|engineering|wharton|nursing|rising|current)(?: and (?:college|engineering|wharton|nursing))? )?"
    + STUDY_YEAR
    + r"(?:$|[.,]| (?:and|in|studying|majoring|at|from|student|pursuing|concentrating|who)\b"
    r"| (?:[\w’'&/,-]+ ){1,9}(?:major|double major|student|undergraduate|minor)\b))",
    re.IGNORECASE,
)


PRINTED_NAME = r"[A-ZÀ-ÖØ-Þ][\w.’'-]+(?: [A-ZÀ-ÖØ-Þ][\w.’'-]+){1,4}"


# Some migrated City on a Hill Press and Phoenix articles have no category.
# Check the actual publisher heading a second time on the article page.
LETTER_HEADING = re.compile(
    r"^(?:(?:an? )?(?:letters? (?:to|from) the editors?\b|open letter\b)|letters?(?=\s*:))",
    re.IGNORECASE,
)
