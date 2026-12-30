"""Classify article genres and exclude non-news pages."""

import re

from ..papers.aggie import AGGIE_SENIOR_NOTE
from ..papers.emerald_credits import EMERALD_BOARD
from ..papers.guardian import GUARDIAN_GUEST
from .common import clean

NEXUS_SATIRE = (
    r"Note: All [“\"]Morning Stack[”\"] articles are fictional.{0,150}stack of satire!$"
    r"|\*?This article is intended to be read purely as satire\.(?: Happy April Fool[’']s Day!)?$"
)
OREGON_SATIRE = (
    r"(?:Editor[’']s note: This satirical (?:piece|article|column) is part of (?:our|the Emerald[’']s)"
    r"|Disclaimer: This is a part of our satirical) [“\"]?Shallot[”\"]? series\."
    r".{0,35}content is unbelievabl[ey] fake\.$"
)


def genre(title, subsection, byline, notices=()):
    if "Title: Column" in notices and "Headline: " + title in notices:
        return "column"
    if any(
        re.fullmatch(NEXUS_SATIRE, p, re.IGNORECASE)
        or re.fullmatch(OREGON_SATIRE, p, re.IGNORECASE)
        for p in notices
    ):
        return "satire"
    if (
        subsection.casefold() in {"humor", "satire", "shallot"}
        or re.match(r"^(?:humor|satire)\s*:", title, re.IGNORECASE)
        or any(
            re.search(
                r"(?:this article is humor|this is a satirical piece|the following is a satirical article)",
                notice,
                re.IGNORECASE,
            )
            for notice in notices
        )
    ):
        return "satire"
    if subsection.casefold() in {"debates", "debate", "highlander write-off"}:
        return "debate"
    if subsection.casefold() in {"verbum ultimum", "verbum ultimums"}:
        return "editorial"
    if subsection.casefold() in {"firing lines", "letters to the editor"}:
        # A shared submissions desk can publish both letters and signed guest essays.
        if re.match(
            r"^Guest (?:Viewpoint|Column|Opinion|Essay|Commentary)\s*[:|—–-]",
            title,
            re.IGNORECASE,
        ):
            return "guest_essay"
        if not re.search(r"\bopen letter\b", title, re.IGNORECASE):
            return "letter"
    if re.match(r"^(?:The )?Yale Daily News\b", byline, re.IGNORECASE) and re.match(
        r"^News['’] View\s*:", title, re.IGNORECASE
    ):
        return "editorial"
    # A guest essay can be a response to a letter. Prefer the publisher's
    # heading to genre words in the title of the work being discussed.
    if re.match(
        r"^Guest (?:Opinion|Editorial|Commentary|Op[ -]?Ed)(?:\s*[:|—–-]| from\b|$)",
        title,
        re.IGNORECASE,
    ):
        if re.match(
            r"^Guest [^:|]+[:|]\s*(?:An? )?Open Letter\b", title, re.IGNORECASE
        ):
            return "open_letter"
        if re.match(
            r"^Guest [^:|]+[:|]\s*Letter (?:by|from|to)\b", title, re.IGNORECASE
        ):
            return "letter"
        return "guest_essay"
    if re.match(r"^Guest Letter\s*[:|—–-]", title, re.IGNORECASE):
        return "letter"
    for p in notices:
        if re.fullmatch(AGGIE_SENIOR_NOTE, p, re.IGNORECASE):
            return "column"
        if p.casefold() == "staff editorial" or EMERALD_BOARD.fullmatch(p):
            return "editorial"
        if re.match(
            r"Editor['’]s note: (?:For this regular column,|This column was submitted\b)",
            p,
            re.IGNORECASE,
        ):
            return "column"
        if re.match(
            r"Letters to the editor (?:represent|are not edited)", p, re.IGNORECASE
        ):
            return (
                "open_letter"
                if re.search(r"\bopen letter\b", title, re.IGNORECASE)
                else "letter"
            )
        if re.match(
            r"Guest (?:columns|articles) represent the views", p, re.IGNORECASE
        ):
            return "guest_essay"
        if re.match(r"Opinion columns represent the views", p, re.IGNORECASE):
            return "column"
    label = title + " " + subsection
    for name, pattern in (
        ("open_letter", r"\bopen letter\b"),
        (
            "letter",
            r"\bletters? (?:to|from) (?:the )?(?:editor|editors|community)\b|^letters?\s*[:|]|\bletters? (?:to|from)$|\bletters$",
        ),
        ("editorial", r"^(?:staff )?editorial(?:s| board)?\b|\beditorials?$"),
        (
            "guest_essay",
            (
                r"\bguest[ -](?:column|room|essay|submission|contribution|viewpoint|author)s?\b|"
                r"^guest opinion[ -]columns?\b|\bguest opinion[ -]columns?$|\bsubmissions?$|\bguest$"
            ),
        ),
        ("op_ed", r"\bop[ -]?eds?\b"),
        ("column", r"\bcolumns?(?:ist)?s?\b"),
        ("viewpoint", r"\bviewpoints?\b"),
        ("satire", r"\bsatire\b"),
    ):
        if re.search(pattern, label, re.IGNORECASE):
            return name
    if re.search(r"editorial board|board of editors", byline, re.IGNORECASE):
        return "editorial"
    if re.search(r"\bcolumnist\b", byline, re.IGNORECASE):
        return "column"
    if subsection.casefold() in {"sex on thursday", "sex on thursdays"} or re.match(
        r"^Sex on Thursdays?\s*[:|—–-]", title, re.IGNORECASE
    ):
        return "column"
    if re.match(r"^Guest\s*[:|]", title, re.IGNORECASE) or any(
        GUARDIAN_GUEST.match(note) for note in notices
    ):
        return "guest_essay"
    return "opinion"


# Publisher labels that put a page on the opinion desk even when a news
# listing links to it. Cornell's plural "Columns" category is opinion, while
# the UCSD Guardian's singular "Column" marks weekly news briefs and meeting
# recaps, so only the plural counts. Keyword tags such as "op-ed" also appear
# on news stories about op-eds and are not used.
NEWS_OPINION_LABELS = {"opinion", "opinions", "columns"}
NEWS_LETTER_SUBSECTIONS = {"letter to the editor", "letters to the editor"}


# Short news posts that carry media or a pointer instead of writing. A title
# such as "Photos:" or "LIVE COVERAGE:" only counts on a short page, because
# photo essays with long captions and real live blogs use the same titles.
NEWS_MEDIA_TITLE = re.compile(
    r"^(?:image|slideshow|gallery|photos?|watch|video(?: recap)?|live coverage)\s*[:|–—-]",
    re.IGNORECASE,
)
NEWS_REDIRECT_STUB = re.compile(
    r"^(?:You should be redirected\b|Redirecting to main article\b)", re.IGNORECASE
)
NEWS_MEDIA = re.compile(
    r"https?://\S+|\[(?:embed|gallery|contact-form|video)[^\]]*\]"
    r"|\bon Vimeo\b|\bGallery • \d+ Photos\b",
    re.IGNORECASE,
)
NEWS_SHORT_WORDS = 40
NEWS_SHORT_TITLED_WORDS = 100


def news_scope_exclusion(record):
    """Return why a news-desk record is out of scope, or "" if it is in scope.

    The same rule runs when a page is extracted and when saved records are
    rescoped, so a rescoped archive matches a fresh crawl.
    """
    body = " ".join(record.get("paragraphs") or ())
    words = len(body.split())
    if NEWS_REDIRECT_STUB.match(body):
        return "redirect stub without article text"
    if NEWS_MEDIA_TITLE.match(record.get("title") or "") and words < NEWS_SHORT_TITLED_WORDS:
        return "media post without article text"
    if NEWS_MEDIA.search(body) and len(NEWS_MEDIA.sub(" ", body).split()) < NEWS_SHORT_WORDS:
        return "media post without article text"
    labels = {clean(x).casefold() for x in record.get("section_labels") or ()}
    if labels & NEWS_OPINION_LABELS:
        return "publisher opinion label on news desk"
    if (record.get("subsection") or "").casefold() in NEWS_LETTER_SUBSECTIONS:
        return "signed letter to the editor on news desk"
    return ""


def record_genre(site, title, subsection, byline, notices=()):
    """News articles share one genre. Opinion formats come from the page."""
    if site.desk == "news":
        return "news"
    return genre(title, subsection, byline, notices)


SALUTATION = re.compile(r"^(?:To the|Dear) Editors?[,:]", re.IGNORECASE)

def untagged_dartmouth(title, byline, first):
    """Recognize the formats surrounding Dartmouth's 2013 migration gap."""
    if re.match(r"^Verbum Ultimum\s*:", title, re.IGNORECASE) and re.search(
        r"\bEditorial Board\b", byline, re.IGNORECASE
    ):
        return "Verbum Ultimums", "signed_by_editorial_board"
    if re.match(r"^Vox Clamantis\s*:", title, re.IGNORECASE) and SALUTATION.search(
        first
    ):
        return "Letters to the Editor", "letter_salutation_and_headline"
    if re.match(
        r"^(?:Letters? to the Editors?\b|(?:An? )?Open Letter\b)", title, re.IGNORECASE
    ):
        return "Letters to the Editor", "classified_by_headline"
    # Surname: Title is also used for sports and feature series. Require an
    # exact signed surname, a single name and an otherwise unclassified page.
    prefix, colon, rest = title.partition(":")
    if colon and rest.strip() and re.fullmatch(r"[A-ZÀ-ÖØ-Þ][\w’'-]{1,34}", prefix):
        credit = re.sub(r"^By\s+", "", byline, flags=re.IGNORECASE)
        if re.fullmatch(
            r"(?:[\w.’'-]+\s+){1,4}" + re.escape(prefix), credit
        ) and not re.search(r"\b(?:and|with)\b", credit, re.IGNORECASE):
            return "Columns", "signed_column"
    return None
