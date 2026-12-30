"""Classify publisher pages into the requested section."""

import html
import re
from copy import copy

from ..config.newspaper_sites import year_month_day
from ..papers import sun
from ..papers.aggie import AGGIE_CARTOON, AGGIE_SATIRE, AGGIE_SENIOR_NOTE, aggie_byline
from ..papers.emerald_content import emerald_archive_genre
from ..papers.guardian import (
    GUARDIAN_GREETING, GUARDIAN_GUEST, GUARDIAN_QUICK, guardian_board_position,
    guardian_editorial_reply, guardian_letter_authors, guardian_signatures,
)
from .common import Excluded, LETTER_HEADING, ParseError, clean, text, unique
from .genres import untagged_dartmouth
from .paragraphs import paragraphs_from


NON_TEXT = re.compile(
    r"^(?:cartoon|comic|illustration|photo gallery|podcast|video|crossword|poll)\s*[:|–—-]",
    re.IGNORECASE,
)


OPINION = re.compile(
    r"\b(?:opini[oó]ns?|editorials?|guest[ -](?:columns?|room|essays?|contributions?|submissions?|viewpoints?)|open letters?|letter[s]? (?:to|from)|op[ -]?eds?|columns?|viewpoints?|commentary|rebuttals?|perspectives?|submissions?)\b",
    re.IGNORECASE,
)


def guardian_archive_genre(site, soup, title, labels):
    """Require the publisher's own heading, sign-off or statement of genre."""
    if any(
        x.casefold() in {"arts & entertainment", "sports", "science", "lifestyle"}
        for x in labels
    ):
        return None
    if LETTER_HEADING.match(title):
        return "Open Letter" if re.search(
            "open letter", title, re.IGNORECASE
        ) else "Letter to the Editor", "classified_by_headline"
    if match := re.match(
        r"^(Editorial|Opinion|Op-Ed|Guest Column|Guest Commentary)\s*:",
        title,
        re.IGNORECASE,
    ):
        return match[1], "classified_by_headline"
    node = next((n for sel in site.body if (n := soup.select_one(sel))), None)
    if not node:
        return None
    # These migrated articles may wrap the whole feature in a single div
    # and split a name or role across inline tags. Preserve the original DOM.
    paragraphs = paragraphs_from([copy(node)], site, title)
    if not paragraphs:
        return None
    if guardian_board_position(title, paragraphs):
        return "Editorials", "signed_by_editorial_board"
    if GUARDIAN_GUEST.match(paragraphs[0]):
        return "Guest Submission", "guest_submission"
    if guardian_editorial_reply(paragraphs, title)[0]:
        return "Letter to the Editor", "signed_letter_outside_opinion_index"
    if GUARDIAN_GREETING.match(paragraphs[0]):
        if guardian_letter_authors(paragraphs)[0] or any(
            re.match(r"^[—–-]\s*\S", p.lstrip("\u00ad")) for p in paragraphs[-4:]
        ):
            return "Letter to the Editor", "signed_letter_outside_opinion_index"
        raise ParseError("letter salutation without confirmed signature")
    if len(guardian_signatures(paragraphs, title)) >= 2:
        if GUARDIAN_QUICK.match(title):
            return "Quick Takes", "signed_opinion_roundtable"
        if any(
            re.fullmatch(r"(?:Associate |Senior )?Opinion Editor", p)
            for p in paragraphs
        ):
            return "Debate", "signed_opinion_roundtable"
    if re.fullmatch(
        r"[—–-]?\s*(?:The )?(?:UCSD )?Guardian Editorial Board",
        paragraphs[-1],
        re.IGNORECASE,
    ):
        return "Editorials", "signed_by_editorial_board"
    if any(
        re.search(
            r"\b(?:(?:I (?:write|am writing|started writing)|I['’]m writing) this column"
            r"|(?:writing|reemergence of|last installment of) my column)\b",
            p,
            re.IGNORECASE,
        )
        for p in paragraphs[:3] + paragraphs[-2:]
    ):
        return "Column", "classified_by_self_description"
    return None


def check_written_format(site, labels, paragraphs):
    """Exclude publisher-identified artwork and video credits, not transcripts."""
    if (
        site.key == "dartmouth"
        and len(paragraphs) == 1
        and "cartoon" in {label.casefold() for label in labels}
        and re.fullmatch(
            r"This cartoon is featured in the \d{4} [\w -]{1,70} special issue\.",
            paragraphs[0],
            re.IGNORECASE,
        )
    ):
        raise Excluded("special issue cartoon notice without prose")
    if site.key == "ucdavis" and paragraphs:
        cartoon = AGGIE_CARTOON
        labelled = any(re.match(cartoon, p, re.IGNORECASE) for p in paragraphs)
        drawing = r"""[‘’“”'"]?(?:Drawn|Illustrated) by\b"""
        prose = [
            p
            for p in paragraphs
            if not re.match(
                rf"(?:{cartoon}|{drawing}|Original:|Title: Cartoon$|Headline:|\S+@\S+$)",
                p,
                re.IGNORECASE,
            )
        ]
        if labelled and (not prose or (len(prose) == 1 and len(prose[0].split()) < 5)):
            raise Excluded("cartoon credits and disclaimer without prose")
        if not prose and any(
            re.fullmatch(drawing + r":?\s+.{1,80}\s+\S+@\S+", p, re.IGNORECASE)
            for p in paragraphs
        ):
            raise Excluded("drawing credit without prose")
    if site.key == "cornell" and (
        any(x.lower() == "video" for x in labels)
        or (
            any(x.lower() == "multimedia" for x in labels)
            and any(p.casefold().startswith("filmed by ") for p in paragraphs)
        )
    ):
        credits = sum(
            bool(re.match(r"^(?:Hosted|Filmed|Edited|Produced) by\b", p, re.IGNORECASE))
            for p in paragraphs
        )
        if (
            credits >= 2
            and len(paragraphs) - credits <= 2
            and sum(len(p.split()) for p in paragraphs) < 100
        ):
            raise Excluded("video introduction and credits without transcript")


def nexus_sections(site, labels):
    """The Nexus mixes category names, slugs and author names in articleSection."""
    found = []
    # Match entire names before splitting any labels. Mind, Body & Soul is
    # a single category, and Opinion Editor can be a byline.
    for label in labels:
        value = clean(html.unescape(label)).casefold()
        for path, category in site.sections.items():
            slug = path.rstrip("/").split("/")[-1].replace("-", " ")
            if value == slug or f", {category.casefold()}, " in f", {value}, ":
                found.append(category)
    return unique(found)


def migrated_self_description(site, canonical, soup, byline):
    """Require a self-description, not a reference to someone else's work."""
    if site.key != "ucsantacruz" or not (
        "2010-01" <= year_month_day(canonical)[:7] < site.month_checks_from
    ):
        return ""
    for i, para in enumerate(soup.select(".post-single-content p")):
        p = clean(para.get_text())
        if p.startswith(('"', "“")) or para.find_parent("blockquote"):
            continue
        # The archive account was shared with news stories. Require an
        # explicit institutional position, which can appear at the close.
        if byline == "City on a Hill Press":
            if i < 2 and re.search(r"\bdeploying a major update to our website\b", p):
                raise Excluded("publisher website maintenance notice")
            if re.search(
                r"(?:^|[.!?] )(?:We at (?:City on a Hill Press|CHP) "
                r"(?:stand (?:with|in support)|take issue with|look forward to|ask, (?:when|why|how)(?= .+\?))"
                r"|City on a Hill Press (?:believes|supports|urges|applauds|wants YOU to|would like (?:to respond to|[\w.-]+ to)))\b",
                p,
            ):
                return "Editorials"
        if i >= 5:
            continue
        if re.search(
            r"editor['’]s note:\s*this editorial\b|(?:in|of) this editorial,\s*(?:the )?City on a Hill Press"
            r"|expected to read this editorial\.",
            p,
            re.IGNORECASE,
        ):
            return "Editorials"
        if re.search(
            r"\b(?:write|writing) this column\b|of my columns,\s*I['’]m writing this one\b",
            p,
            re.IGNORECASE,
        ):
            return "Columns"
    return ""


def migrated_heading(site, title, labels):
    if site.key == "ucdavis" and not labels:
        return LETTER_HEADING.match(title) or re.match(
            r"^(?:Column|Editorial|Guest Opinion)(?=\s*:)", title, re.IGNORECASE
        )
    if site.key == "swarthmore" and not labels:
        return LETTER_HEADING.match(title) or re.match(
            r"^(?:Staff )?Editorial(?=\s*:)", title, re.IGNORECASE
        )
    if site.key == "ucsantacruz" and all(
        re.fullmatch(
            r"primer(?:[\s-]?\d{2,4})?(?:[\s-]op)?|other stories",
            item,
            re.IGNORECASE,
        )
        for item in labels
    ):
        return LETTER_HEADING.match(title)
    return None


def archived_opinion(site, soup, title, canonical, byline, labels, keywords):
    """An archive account alone cannot establish a story's genre."""
    if (
        site.key == "dartmouth"
        and not labels
        and "2013-03" <= year_month_day(canonical)[:7] <= "2013-12"
    ):
        node = soup.select_one("article.full-article .article-content")
        if not node or re.search(
            r"\b(?:mirror|sports|arts)@thedartmouth\.com\b", text(node), re.IGNORECASE
        ):
            return None
        return untagged_dartmouth(title, byline, text(node.select_one("p")))
    if (
        site.key == "cornell"
        and not labels
        and "Uncategorized" in keywords
        and "2010-01" <= year_month_day(canonical)[:7] <= sun.LAST_MONTH
    ):
        body = "\n".join(
            p.get_text()
            for p in soup.select("article.full-article .article-content > p")
        )
        return sun.evidence(title, body)
    if site.key == "ucdavis" and not labels:
        if NON_TEXT.match(title):
            raise Excluded("non-written format")
        # The dated issue index does not link every signed senior column.
        # Require the paper's own endnote and a matching publication year.
        paragraphs = [
            line
            for p in soup.select("article p.overflow-wrap-anywhere")
            if (line := clean(p.get_text()))
        ]
        for line in paragraphs[-2:]:
            notice = re.fullmatch(AGGIE_SENIOR_NOTE, line, re.IGNORECASE)
            if notice and notice[1] == year_month_day(canonical)[:4]:
                return "Senior Issue", "senior_issue_notice"
            if re.match(AGGIE_SATIRE, line, re.IGNORECASE):
                return "Humor", "satire_notice"
            if re.match(AGGIE_CARTOON, line, re.IGNORECASE):
                # A cartoon can have a title without the usual Cartoon: prefix.
                aggie_byline(paragraphs, "", [])
                check_written_format(site, [], paragraphs)
                break
    if site.key == "ucsantacruz" and byline == "The Editorial Board":
        sections = {x.casefold() for x in labels}
        if sections and sections <= {"other stories", "elections"}:
            return "Editorials", "board_byline_outside_opinion_index"
    if site.key != "swarthmore" or labels:
        return None
    paragraphs = soup.select(".entry-content > p")
    if not paragraphs:
        return None
    first, last = text(paragraphs[0]), text(paragraphs[-1])
    if (
        re.match(
            r"^(?:A )?Letter to the (?:student body|campus|college community)\b",
            title,
            re.IGNORECASE,
        )
        and re.search(r"/letter-to-", canonical)
        and re.match(r"^(?:We|I) (?:are writing|am writing|write)\b", first)
    ):
        return "Open Letter", "addressed_to_community"
    if "-letter-from-" in canonical and re.search(
        r"\b(?:we|I) (?:wish to |write to )?respond to [^.!?]{0,40}\beditorial\b",
        first,
        re.IGNORECASE,
    ):
        return "Letter to the Editor", "reply_and_letter_permalink"
    gazette = re.match(
        r"Editor['’]s note: This article was initially published in The Daily Gazette\b",
        first,
        re.IGNORECASE,
    )
    if gazette and last.casefold() == "the daily gazette editorial board":
        return "Editorials", "signed_by_editorial_board"
    if byline != "The Editorial Board":
        return None
    if any(clean(k).casefold() in {"editorial", "staff editorial"} for k in keywords):
        return "Editorials", "board_byline_and_tag"
    if any(
        re.search(
            r"\bwe at The Phoenix (?:call|ask|urge|believe)\b", text(p), re.IGNORECASE
        )
        for p in paragraphs
    ):
        return "Editorials", "board_byline_and_statement"
    if gazette and title.casefold().startswith("commentary on "):
        return "Commentary", "archive_note_and_headline"
    return None


def classify_news(site, soup, info, title, label, origin="listing"):
    """Keep the publisher's labels for an article found in a news listing.

    The listing is the evidence of scope, as a section index is for opinion.
    No label is inferred from the text, and labels from other desks stay in
    section_labels so that the analysis can filter them later.
    """
    keywords = info.get("keywords") or []
    if isinstance(keywords, str):
        keywords = keywords.split(",")
    if not isinstance(keywords, list):
        keywords = []
    section = info.get("articleSection", "")
    labels = [
        clean(t) for t in ([section] if not isinstance(section, list) else section)
    ]
    labels.extend(
        text(x)
        for x in soup.select(
            'article.full-article .kicker a, article header a[href*="/category/"], .td-category a, .sno-story-wrap a[rel="category tag"]'
        )
    )
    labels.extend(
        clean(x.get("content")) for x in soup.select('meta[property="article:section"]')
    )
    for el in soup.select("article.post, article.post-item-single")[:1]:
        labels.extend(
            c[9:].replace("-", " ")
            for c in el.get("class", [])
            if c.startswith("category-")
        )
    if site.layout == "snworks":
        labels.extend(clean(x) for x in keywords if isinstance(x, str))
    labels = unique(
        x
        for x in labels
        # SNworks fills articleSection with this placeholder on older pages.
        if x.lower() not in {"homepage", "featured", "home"}
    )
    if NON_TEXT.match(title):
        raise Excluded("non-written format")
    names = {v.casefold(): v for v in site.sections.values()}
    targeted = [names[x.casefold()] for x in labels if x.casefold() in names]
    if origin == "sitemap" and label == "Archive search":
        if not targeted:
            raise Excluded("no news evidence in publisher archive")
        label = site.section
    section = site.section
    sub = next((x for x in targeted if x != section), "")
    if not sub and label and label != section:
        sub = label
    return section, sub, unique(labels + [label])


def classify(site, soup, info, title, label, origin, flags, canonical, byline):
    if site.desk == "news":
        return classify_news(site, soup, info, title, label, origin)
    keywords = info.get("keywords") or []
    if isinstance(keywords, str):
        keywords = keywords.split(",")
    if not isinstance(keywords, list):
        keywords = []
    section = info.get("articleSection", "")
    labels = [
        clean(t) for t in ([section] if not isinstance(section, list) else section)
    ]
    labels.extend(
        text(x)
        for x in soup.select(
            'article.full-article .kicker a, article header a[href*="/category/"], .td-category a, .sno-story-wrap a[rel="category tag"]'
        )
    )
    labels.extend(
        clean(x.get("content")) for x in soup.select('meta[property="article:section"]')
    )
    # Related story cards often have the same post classes and unrelated tags.
    for el in soup.select("article.post, article.post-item-single")[:1]:
        labels.extend(
            c[9:].replace("-", " ")
            for c in el.get("class", [])
            if c.startswith("category-")
        )
    if site.layout == "snworks":
        labels.extend(clean(x) for x in keywords if isinstance(x, str))
    uncategorized = any(x.casefold() == "uncategorized" for x in labels)
    labels = unique(
        x
        for x in labels
        if x.lower()
        not in {"homepage", "uncategorized", "featured", "opinion top", "home"}
    )
    targeted = [
        x
        for x in labels
        if OPINION.search(x) or x.lower() in {v.lower() for v in site.sections.values()}
    ]
    from_search = site.key in {"cornell", "upenn", "dartmouth"} and label == sun.SEARCH_LABEL
    if label == "Archive search" and not from_search:
        # An all-desk search result does not establish its own section.
        label = ""
        if site.key == "ucsd":
            targeted = [t for t in targeted if t.casefold() != "column"]
    # WordPress has separate categories for Columns and columns-sports.
    # Cross-listed articles keep the full set of category labels.
    if (
        site.key == "uoregon"
        and origin in {"legacy", "sitemap"}
        and {t.casefold() for t in targeted} == {"columns-sports"}
    ):
        targeted = []
    filed = targeted.copy()
    if site.key == "swarthmore" and "letters" in {t.casefold() for t in labels}:
        links = soup.select(".entry-content a[href]")
        if (
            len(links) >= 10
            and sum(
                bool(re.search(r"jerseys?|wholesale", a["href"], re.IGNORECASE))
                for a in links
            )
            >= 3
            and re.search(
                r"\bbetting\b", text(soup.select_one(".entry-content")), re.IGNORECASE
            )
        ):
            raise Excluded("commercial link spam in migrated letters archive")
    if site.key == "uoregon" and label == "Editor's Note":
        if byline.casefold() == "ethos" or any(t.casefold() == "ethos" for t in labels):
            raise Excluded("Ethos magazine outside newspaper scope")
        if "opinion" not in {t.casefold() for t in labels}:
            if not re.search(
                r"\bDaily Emerald Editor[- ]in[- ]Chief\b", byline, re.IGNORECASE
            ):
                raise Excluded("unverified newspaper editor note")
            flags.append("standalone_editor_note")
            return label, "", unique([*labels, label])
    if site.key == "utaustin" and label == "30 Column" and "Opinion" not in labels:
        if "30 Column" not in labels:
            raise ParseError("farewell column missing article category")
        flags.append("standalone_farewell_column")
        return label, "", labels
    # Staff Columns is shared with Arts and Sports. Its presence on a story
    # from another desk cannot stand in for the paper's Opinion designation.
    if (
        site.key == "dartmouth"
        and label in {"Staff Columns", "Guest Columns", "Senior Columns"}
        and "opinion" not in {tag.casefold() for tag in labels}
        and any(
            tag.casefold() in {"arts", "sports", "news", "mirror"} for tag in labels
        )
    ):
        raise Excluded("publisher section outside opinion")
    if site.key == "ucsb":
        targeted = nexus_sections(site, labels)
        if targeted:
            labels = targeted.copy()
    if from_search:
        if not any(
            re.fullmatch(
                r"opinions?|(?:guest[ -])?opinion[ -]columns?", item, re.IGNORECASE
            )
            for item in labels
        ) and any(
            re.match(
                r"^(?:arts|sports|news|dining|science|multimedia|mirror)(?:\b|_)",
                item,
                re.IGNORECASE,
            )
            for item in labels
        ):
            raise Excluded("publisher section outside opinion")
        # The search index spans every desk. Its title is never a section.
        label = ""
    if not targeted and origin in {"legacy", "sitemap"}:
        if site.key == "uoregon":
            if inference := emerald_archive_genre(
                site,
                soup,
                title,
                byline,
                labels,
                canonical,
                uncategorized=uncategorized,
            ):
                sub, flag = inference
                flags.append(flag)
                section = next(iter(labels), "Uncategorized")
                return section, sub, unique([*labels, section, sub])
            if not label:
                raise Excluded("no opinion evidence in publisher archive search")
        if site.key == "ucsd":
            if evidence := guardian_archive_genre(site, soup, title, labels):
                sub, flag = evidence
                flags.append(flag)
                section = next(iter(labels), "Uncategorized")
                return section, sub, unique([*labels, section, sub])
            if not label:
                raise Excluded("no opinion evidence in publisher archive search")
        if (
            site.key == "swarthmore"
            and "voices" in {x.casefold() for x in labels}
            and LETTER_HEADING.match(title)
        ):
            sub = (
                "Open Letter"
                if re.search("open letter", title, re.IGNORECASE)
                else "Letter to the Editor"
            )
            flags.append("classified_by_headline")
            return labels[0], sub, unique([*labels, sub])
        if site.key == "ucsantacruz" and re.match(
            r"^Correction\s*:", title, re.IGNORECASE
        ):
            raise Excluded("correction notice")
        if heading := migrated_heading(site, title, labels):
            targeted = [heading.group()]
            labels.extend(targeted)
            flags.append("classified_by_headline")
        elif evidence := archived_opinion(
            site, soup, title, canonical, byline, labels, keywords
        ):
            subtype, flag = evidence
            targeted = [subtype]
            labels.extend(targeted)
            flags.append(flag)
            if site.key == "cornell":
                labels.insert(0, "Uncategorized")
            if from_search and site.key == "dartmouth":
                original_section = (
                    clean(info.get("articleSection", ""))
                    if isinstance(info.get("articleSection"), str)
                    else ""
                )
                original_section = original_section or "Uncategorized"
                return original_section, subtype, unique([original_section, subtype])
        elif (
            site.key == "ucsantacruz"
            and not labels
            and re.search(
                r"/letters?-to-the-editors?(?:-\d+)?/?$", canonical, re.IGNORECASE
            )
            and re.fullmatch(
                r"(?:Dear|To the) Editors?[,:]?",
                text(soup.select_one(".post-single-content p")),
                re.IGNORECASE,
            )
        ):
            targeted = ["Letter to the Editor"]
            labels.extend(targeted)
            flags.append("letter_salutation_and_permalink")
        elif labels:
            raise Excluded("publisher section outside opinion")
        elif from_search and site.key in {"upenn", "dartmouth"}:
            raise Excluded("no opinion evidence on unclassified article")
        elif (
            site.key == "cornell"
            and "Uncategorized" in keywords
            and origin == "sitemap"
            and not label
        ):
            raise Excluded("no opinion evidence on uncategorized article")
        elif (
            site.key == "swarthmore"
            and re.search(r"-op-ed/?$", canonical, re.IGNORECASE)
            and re.match(
                r"Editor['’]s note: This article was initially published in The Daily Gazette\b",
                text(soup.select_one(".entry-content p")),
                re.IGNORECASE,
            )
        ):
            targeted = ["Op-Ed"]
            labels.extend(targeted)
            flags.append("archive_note_and_permalink")
        elif description := migrated_self_description(site, canonical, soup, byline):
            targeted = [description]
            labels.extend(targeted)
            flags.append("classified_by_self_description")
        else:
            raise ParseError("opinion classification unverified")
    if (
        site.layout == "snworks"
        and not targeted
        and labels
        and re.search(
            r"^(?:news|sports|arts|multimedia|campus news)$", labels[0], re.IGNORECASE
        )
    ):
        raise Excluded("publisher section outside opinion")
    if NON_TEXT.match(title):
        raise Excluded("non-written format")
    if site.key == "ucsb":
        categories = nexus_sections(site, [*labels, label])
        section = "Opinión" if "Opinión" in categories else site.section
        sub = next((c for c in categories if c not in {"Opinion", "Opinión"}), "")
        return section, sub, categories
    section = next(
        (x for x in targeted if x.lower() in {"opinion", "opinions", "opinión"}),
        site.section,
    )
    if site.key == "cornell" and "Uncategorized" in labels:
        section = "Uncategorized"
    if (
        site.key in {"ucsd", "swarthmore"}
        and filed
        and not any(x.casefold() in {"opinion", "opinions"} for x in filed)
    ):
        section = filed[0]
    if "board_byline_outside_opinion_index" in flags:
        section = next(
            (x for x in labels if x.casefold() in {"elections", "other stories"}),
            section,
        )
    sub = next(
        (
            x
            for x in targeted
            if not re.fullmatch(r"opini[oó]ns?", x, re.IGNORECASE)
            and "," not in x
            # This is the umbrella Opinion category's URL slug, not a byline genre.
            and not (site.key == "ucsantacruz" and x == "op ed")
        ),
        "",
    )
    if site.key in {"ucsd", "swarthmore"} and section == sub:
        sub = ""
    # The Guardian's migrated Editorials index also contains film features
    # and sports recaps. Retain its classification and make it filterable.
    if site.key == "ucsd" and section == "Editorials" and not sub:
        flags.append("standalone_editorials_category")
    if (
        not sub
        and label.lower() != section.lower()
        and not (site.key in {"ucsd", "swarthmore"} and label == site.section)
    ):
        sub = label
    return section, sub, unique(labels + [label])
