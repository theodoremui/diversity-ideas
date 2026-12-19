"""Use print placement to classify a Guardian page with a lost web category.

Keep only match measurements and the issue reference. The newspaper HTML and
its own excerpt supply all article text, authorship and publication evidence.
"""

import json
import re
import unicodedata
from dataclasses import asdict, dataclass
from datetime import date, timedelta

from bs4 import BeautifulSoup

from ..archives.dpla_catalog import CATEGORY
from ..parsing.article_extraction import ParseError, extract, structured
from ..config.newspaper_sites import year_month_day
from ..storage.progress_store import digest

PLACEMENT = "Guardian print placement"
PROOF = "print_opinion_page"
TITLE_ONLY = "print_headline_only"
TEXT_ONLY = "print_text_only"
CONTINUATION = "print_continuation"
LATER_WEB_DATE = "print_precedes_web_date"


def tokens(value):
    text = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return re.findall("[0-9a-z]+", text.lower())


def shingles(words):
    return set(zip(*(words[i:] for i in range(7)), strict=False))


@dataclass(frozen=True)
class Placement:
    issue: str
    document: str
    document_sha256: str
    checked: str
    day: str
    page: int
    heading: str
    top_fraction: float
    type_size: float
    title_sha256: str
    web_shingles: int
    matching_shingles: int
    prominent_title: bool
    continuation_page: int = 0
    continuation_shingles: int = 0
    web_day: str = ""
    other_page_max: int | None = None
    continuation_heading: str = ""
    continuation_top: float = 0
    continuation_size: float = 0

    def verify(self, db, article, desk):
        """A label from print must identify the same piece in the same issue."""
        reference = db.execute(
            "SELECT detail FROM notes WHERE school='ucsd' AND category=? AND url=?",
            (CATEGORY, self.issue),
        ).fetchone()
        if not reference:
            raise ParseError("unknown Guardian issue")
        ref = json.loads(reference[0])
        if (
            ref["catalog_date"] != self.day
            or ref["date_conflict"]
            or not re.fullmatch(
                r"https://library\.ucsd\.edu/dc/object/[a-z0-9]+", self.issue
            )
            or not re.fullmatch(re.escape(self.issue) + r"/_\d+\.pdf", self.document)
            or not re.fullmatch(r"[0-9a-f]{64}", self.document_sha256)
            or self.page < 1
            or self.heading != "opinion"
            or not 0 <= self.top_fraction < 0.10
            or not 11 <= self.type_size <= 180
        ):
            raise ParseError("unverified Guardian Opinion page")
        title = "".join(tokens(article["title"]))
        # Preserve both dates. A next-day web posting requires an
        # independently dated URL and an exceptionally close text match.
        if self.web_day and not (
            self.web_day
            == (date.fromisoformat(self.day) + timedelta(days=1)).isoformat()
            and desk == "Uncategorized"
            and self.prominent_title
            and len(title) >= 20
            and self.type_size >= 30
            and self.matching_shingles >= max(100, 0.90 * self.web_shingles)
        ):
            raise ParseError("weak Guardian evidence for later web date")
        published = self.web_day or self.day
        if (
            article["institution"] != "ucsd"
            or not article["source_matches"]
            or year_month_day(article["canonical_url"]) != published
            or article["published"] != published
            or digest(title) != self.title_sha256
            or desk not in {"Uncategorized", "Lifestyle", "News"}
        ):
            raise ParseError("inconsistent Guardian web and print evidence")
        if self.other_page_max is not None:
            # Very short headlines can also occur within other articles.
            # Require a dominant match to the actual prose across the issue.
            if not (
                0 < len(title) < 12
                and desk == "Uncategorized"
                and not self.web_day
                and not self.prominent_title
                and self.type_size >= 30
                and max(200, self.web_shingles * 0.60)
                <= self.matching_shingles
                <= self.web_shingles
                and 0 <= self.other_page_max < self.matching_shingles / 3
            ):
                raise ParseError("weak Guardian prose-only evidence")
        elif len(title) < 12:
            raise ParseError("short Guardian headline needs an issue-wide text check")
        if self.continuation_heading or self.continuation_size or self.continuation_top:
            # A split across two adjacent Opinion pages can leave neither
            # page with a majority. Require substantial independent overlap
            # on both and a running section heading on the second page.
            if not (
                desk == "Uncategorized"
                and not self.web_day
                and self.prominent_title
                and self.type_size >= 30
                and len(tokens(article["title"])) >= 3
                and self.continuation_page == self.page + 1
                and self.continuation_heading == self.heading
                and 0 <= self.continuation_top < 0.1
                and 8 <= self.continuation_size <= 180
                and max(100, self.web_shingles / 3)
                <= min(self.matching_shingles, self.continuation_shingles)
                and max(self.matching_shingles, self.continuation_shingles)
                < self.web_shingles * 0.5
            ):
                raise ParseError("weak Guardian facing-page evidence")
        elif self.continuation_page or self.continuation_shingles:
            # A jump can end in a different desk's pages. Only the opening
            # can establish the section. Require a majority match on the
            # later page by itself, without adding possibly overlapping hits.
            if not (
                desk == "Uncategorized"
                and self.prominent_title
                and self.type_size >= 30
                and len(title) >= 20
                and self.continuation_page > self.page
                and max(30, self.web_shingles * 0.20)
                <= self.matching_shingles
                < self.web_shingles * 0.5
                and self.web_shingles * 0.5
                <= self.continuation_shingles
                <= self.web_shingles
            ):
                raise ParseError("weak Guardian print continuation match")
        elif self.web_shingles:
            if not max(
                30, self.web_shingles * 0.5
            ) <= self.matching_shingles <= self.web_shingles or (
                desk != "Uncategorized" and not self.prominent_title
            ):
                raise ParseError("weak Guardian print text match")
        elif (
            self.matching_shingles
            or len(title) < (20 if self.prominent_title else 24)
            or len(tokens(article["title"])) < (3 if self.prominent_title else 4)
            or self.type_size < 30
            or (desk != "Uncategorized" and not self.prominent_title)
        ):
            raise ParseError("weak Guardian print headline match")


def match_page(
    *,
    issue,
    document,
    document_sha256,
    checked,
    day,
    page,
    heading,
    top_fraction,
    type_size,
    words,
    large_words,
    title,
    body="",
    continuation_page=0,
    continuation_words=(),
    web_day="",
    other_page_max=None,
    continuation_header=("", 0, 0),
):
    """Compare a heading and seven-word sequences in memory, without storing a scan.

    The caller checks that the normalized headline occurs on just this page.
    A title-only match is possible if the HTML is still in the retrieval queue.
    """
    key = "".join(tokens(title))
    if not key or (other_page_max is None and key not in "".join(words)):
        return None
    spans = shingles(tokens(body))
    return Placement(
        issue,
        document,
        document_sha256,
        checked,
        day,
        page,
        heading,
        top_fraction,
        type_size,
        digest(key),
        len(spans),
        len(spans & shingles(words)) if spans else 0,
        key in "".join(large_words),
        continuation_page,
        len(spans & shingles(continuation_words)) if continuation_words else 0,
        web_day,
        other_page_max,
        *continuation_header,
    )


def from_print(store, site, row, page, retrieved, *, placement=None):
    """Register a comparison or replay it on the same newspaper article."""
    if site.key != "ucsd" or row["section"] != "Archive search":
        return None
    existing = store.db.execute(
        "SELECT detail FROM notes WHERE school=? AND category=? AND url=?",
        (site.key, PLACEMENT, row["url"]),
    ).fetchone()
    if placement is None and not existing:
        return None
    # The label is provisional. Validate the web identity before allowing
    # the print evidence to affect the record.
    a = extract(site, page, original=row["url"], label="Opinion", retrieved=retrieved)
    desk = structured(BeautifulSoup(page.body, "lxml", from_encoding="utf-8")).get(
        "articleSection"
    )
    if (
        a["canonical_url"] != row["url"]
        or page.url != row["url"]
        or a["source_hash"] != digest(page.body)
        or not isinstance(desk, str)
    ):
        raise ParseError("Guardian print comparison requires the original web page")
    if placement is None:
        note = json.loads(existing[0])
        placement = Placement(**note["placement"])
        if a["content_hash"] != note["web_content_hash"] or desk != note["desk"]:
            raise ParseError("Guardian print comparison needs review after web changes")
    placement.verify(store.db, a, desk)
    if (
        placement.web_shingles
        and len(shingles(tokens(a["body"]))) != placement.web_shingles
    ):
        raise ParseError("Guardian print comparison used a different web revision")
    evidence = {
        "desk": desk,
        "web_content_hash": a["content_hash"],
        "web_source_hash": a["source_hash"],
        "placement": asdict(placement),
    }
    store.note(site.key, PLACEMENT, row["url"], json.dumps(evidence, sort_keys=True))
    flags = set(a["review_flags"]) | {PROOF}
    if not placement.web_shingles:
        flags.add(TITLE_ONLY)
    if placement.other_page_max is not None:
        flags.add(TEXT_ONLY)
    if placement.continuation_page:
        flags.add(CONTINUATION)
    if placement.web_day:
        flags.add(LATER_WEB_DATE)
    a.update(
        section=desk,
        subsection="Opinion",
        section_labels=[desk, "Opinion"],
        review_flags=sorted(flags),
        extraction_status="review",
    )
    return a


def validate_placement(db, article):
    if PROOF not in article["review_flags"]:
        return
    saved = db.execute(
        "SELECT detail FROM notes WHERE school=? AND category=? AND url=?",
        (article["institution"], PLACEMENT, article["original_url"]),
    ).fetchone()
    if not saved:
        raise ValueError("Missing print placement evidence")
    note = json.loads(saved[0])
    proof = Placement(**note["placement"])
    proof.verify(db, article, note["desk"])
    if (
        article["section"] != note["desk"]
        or article["subsection"] != "Opinion"
        or article["source_hash"] != note["web_source_hash"]
        or (TITLE_ONLY in article["review_flags"]) != (proof.web_shingles == 0)
        or (TEXT_ONLY in article["review_flags"]) != (proof.other_page_max is not None)
        or (CONTINUATION in article["review_flags"]) != bool(proof.continuation_page)
        or (LATER_WEB_DATE in article["review_flags"]) != bool(proof.web_day)
    ):
        raise ValueError("Inconsistent print placement evidence")
