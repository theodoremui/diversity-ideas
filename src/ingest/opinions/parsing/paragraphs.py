"""Extract article paragraphs and discard page furniture."""

import itertools
import re

from bs4 import BeautifulSoup

from .common import ParseError, clean, text
from .common import LETTER_HEADING, PRINTED_NAME

NOISE = re.compile(
    r"^(?:advertisement|advertising|sponsored content|share this:?|related (?:stories|articles)|read more(?: here)?|"
    r"click here to subscribe|leave a reply|most read|sign up for (?:our|the) [^.!?]{0,50}newsletter[.!]?|"
    r"tweets by \w+|comments? powered by disqus|\[ad[^\]]*\])$",
    re.IGNORECASE,
)
BOILERPLATE = re.compile(
    r"^(?:Opinion articles represent the views of their author|Disclaimer: The views and opinions expressed by individual columnists|"
    r"The Cornell Daily Sun is interested in publishing|"
    r"Want to keep up with breaking news\?|Get the DP delivered straight|SEE MORE FROM .+:|The Dartmouth welcomes (?:letters|guest)|"
    r"The views expressed in this (?:article|column|piece) are (?:solely )?(?:those|the views) of (?:the|its) author)",
    re.IGNORECASE,
)
REMOVE = """
script,style,noscript,iframe,nav,aside,footer,form,button,figure,figcaption,video,audio,svg,canvas,
[hidden], [aria-hidden=true], [role=navigation], [role=complementary], .ad, .ads, .ad-container,
.advertisement, .advert, .inline-ad, .ad-wrapper, .wp-block-embed, .wp-caption, .wp-caption-text,
.related, .related-articles, .related-posts, .related-stories, .recommended, .recommendations, .comments,
#comments, .comment-form, .comment-content, .sharedaddy, .sharing, .social-links, .share-buttons, .newsletter-box,
.author-bio, .author-box, .author-info, .pp-multiple-authors-wrapper, .sno-story-body-media, .sno-story-photo-caption, .sno-story-card,
.sno-story-related, .sno-story-pullquote, .sno-story-staff-profile, .sno-story-ad, .storycredit, .caption,
.md-info-box, .donate-box, .td-a-rec, .td-post-sharing, .td-post-source-tags, .td-post-featured-image,
.td-post-related, .jp-relatedposts, .post-navigation, .entry-footer, .article-header, .article-footer,
.trendingheadline, .sidebar, .elementor-widget-share-buttons, .pullquote, .wp-block-pullquote,
[data-ad-slot], [id^='gpt-ad-'], [class*='advertisement-'], [class*='related-posts-']
"""
BLOCKS = "p,li,h2,h3,h4,h5,h6,blockquote,pre,.segment-heading,.segment-byline"


def source_check(source, paragraphs):
    """Each paragraph must occur in order without reusing the same source span."""
    cursor = 0
    for paragraph in paragraphs:
        value = "".join(paragraph.split())
        position = source.find(value, cursor)
        if position < 0:
            return False
        cursor = position + len(value)
    return bool(paragraphs)


def wrap_inline_runs(node, site):
    """Keep text on either side of a nested block in document order."""
    items = list(node.select("li:has(> ol), li:has(> ul), li:has(> p)"))
    if site.key == "cornell" and "article-content" in node.get("class", ()):
        # Older Sun imports have blank-line prose and inline links between
        # conventional paragraphs. Include only the article container and
        # its anonymous text blocks, leaving adjacent widgets out.
        items.append(node)
        items.extend(
            child for child in node.find_all("div", recursive=False) if not child.attrs
        )
    if site.key == "utaustin":
        # A pasted manuscript in a blockquote can have one styled DIV per
        # paragraph followed by a DIV containing the remaining P elements.
        items.extend(
            node.select(
                ':scope > blockquote[style] > div[style] > div[style*="line-height"]:not([class]):not([id])'
            )
        )
    if site.key in {"swarthmore", "ucr", "ucsd", "uoregon"}:
        # Unstyled containers in migrated articles mix text, links, and P nodes.
        bare = "div:not([class]):not([id])"
        if site.key == "uoregon":
            # Embedded audio players also use anonymous DIVs for credits.
            bare += ":not([style])"
            items.extend(
                node.select(":scope > .vw-row-shortcode > .vw-column-shortcode")
            )
            # Some migrated drafts mix ordinary P elements with paragraphs
            # pasted from Gmail. Do not import forwarded conversations.
            items.extend(node.select(":scope > div.gmail_default"))
            # Archived letters can continue in an inner WordPress body
            # after an opening P, with each remaining paragraph split by BR.
            items.extend(
                node.select(":scope > div.entry-content, :scope > div.entrybody")
            )
        top = node.select(f":scope > {bare}")
        if site.key == "ucsd":
            # Guardian imports nest whole paragraphs inside typography spans.
            # Flatten only formatting around blocks. This keeps drop capitals
            # attached to the opening word even with several layers of spans.
            for container in top:
                for tag in container.find_all(["span", "i", "em", "strong", "b"]):
                    if tag.find(["p", "div", "blockquote"]):
                        tag.unwrap()
        # Follow consecutive anonymous DIVs only, without descending into
        # unrelated widgets. Some issue features have a DIV per contributor.
        stack = list(top)
        while stack:
            container = stack.pop()
            items.append(container)
            stack.extend(container.select(f":scope > {bare}"))
    for item in items:
        wrapper = None
        for child in list(item.children):
            if child.name in {
                "div",
                "table",
                "hr",
                "pre",
                "ol",
                "ul",
                "p",
                "blockquote",
                "h2",
                "h3",
                "h4",
                "h5",
                "h6",
            } or (child.name and child.select_one(BLOCKS)):
                wrapper = None
                continue
            if wrapper is None:
                if child.name is None and not clean(child):
                    continue
                wrapper = BeautifulSoup("", "html.parser").new_tag("p")
                child.insert_before(wrapper)
            wrapper.append(child.extract())


def photo_diary(node, title):
    """A dated sequence of diary entries can live entirely in figure captions."""
    if not re.search(r"\bdiary\b", title, re.IGNORECASE):
        return False
    entries = []
    for center in node.select(":scope > center"):
        figure = center.find("figure", recursive=False)
        heading = center.select_one(":scope > b, :scope > strong") if figure else center
        if re.fullmatch(
            r"Day #\d+|The \d{1,2}(?:st|nd|rd|th) of [A-Za-z]+",
            text(heading),
            re.IGNORECASE,
        ):
            entries.append(
                (heading, figure or center.find_next_sibling(["center", "figure"]))
            )
    if len(entries) < 2:
        return False
    for heading, figure in entries:
        if (
            not figure
            or figure.name != "figure"
            or not (caption := figure.select_one("figcaption"))
            or not text(caption)
        ):
            raise ParseError("incomplete photo diary")
        heading.name = "h3"
        figure.replace_with(caption)
        caption.name = "p"
        caption.attrs = {}
    return True


def quoted_dialogue(node):
    """A migrated Santa Cruz review prints each exchange as an ADDRESS tag."""
    lines = node.select(":scope > address")
    if (
        len(lines) < 3
        or not text(lines[-1]).startswith("— ")
        or any(line.select_one("a, img, iframe") for line in lines)
        or any(a.find_next_sibling() is not b for a, b in itertools.pairwise(lines))
    ):
        return False
    speakers = set()
    for line in lines[:-1]:
        name, _, speech = text(line).partition(": ")
        if not speech or not re.fullmatch(PRINTED_NAME, name):
            return False
        speakers.add(name)
    if len(speakers) < 2:
        return False
    for line in lines:
        line.name = "p"
    return True


def unique_pullquotes(node, site):
    """Keep standalone argument text absent from the surrounding prose."""
    kept = False
    selector = "h2" if site.key == "ucr" else "p"
    for figure in node.select(":scope > figure.wp-block-pullquote"):
        block = figure.select_one(f":scope > blockquote > {selector}")
        quote = text(block)
        if (
            not block
            or len(quote.split()) < 10
            or text(figure) != quote
            or figure.has_attr("hidden")
            or figure.get("aria-hidden") == "true"
            or figure.select_one(
                "cite, figcaption, img, iframe, [hidden], [aria-hidden=true]"
            )
        ):
            continue
        normalized = re.sub(r"\W+", "", quote.casefold())
        surrounding = re.sub(r"\W+", "", text(node).casefold())
        if normalized and surrounding.count(normalized) == 1:
            figure.replace_with(block)
            kept = True
    return kept


def paragraphs_from(nodes, site, title=""):
    chunks = []
    for node in nodes:
        if site.key == "ucsantacruz" and re.match(
            r"^Public Discourse\b", title, re.IGNORECASE
        ):
            # In this feature the participants' answers are the captions.
            # Keep quoted answers in document order alongside any question.
            for figure in node.select("figure.wp-caption"):
                caption = figure.select_one("figcaption")
                if caption and text(caption).startswith(("“", '"')):
                    figure.replace_with(caption)
                    caption.name = "p"
                    caption.attrs = {}
        for remove in node.select(REMOVE):
            remove.decompose()
        if site.key == "uoregon":
            # In the older SNO layout a popup can carry an unrelated
            # 50-word preview in a paragraph after the entire column.
            for photo in node.select(
                ".sfiphotowrap.modal-photo:has(img) .photocaption"
            ):
                photo.decompose()
            for mail in node.select(".gmail_quote, .gmail_signature"):
                mail.decompose()
            for box in node.select(".vw-infobox"):
                heading = text(box.select_one(".vw-infobox-title"))
                listing = box.select_one(".vw-infobox-content")
                if (
                    heading.casefold().startswith("read more about ")
                    and listing
                    and (links := listing.select("li > a[href]"))
                    and text(listing) == " ".join(map(text, links))
                ):
                    box.decompose()
        if site.layout == "snworks":
            for remove in node.select(
                ":scope > .row, :scope > .mt-4, :scope > .d-md-none, :scope > .h5, :scope > .newsletter"
            ):
                remove.decompose()
        for br in node.select("br"):
            br.replace_with("\n\n")
        # Empty P elements at the end of LI text are not child paragraphs.
        for blank in node.select("li p"):
            if not text(blank):
                blank.replace_with("\n\n")
        wrap_inline_runs(node, site)
        # Some migrated posts mix headings or greetings with DIV paragraphs.
        # A fallback only for pages with no P nodes loses the main text.
        candidates = BLOCKS
        if site.key == "uoregon":
            # Older graduation guides present the recommendations as
            # line-separated text blocks beneath each heading.
            candidates += (
                ", :scope > .vw-infobox > .vw-infobox-inner > "
                ".vw-infobox-content:not(:has(a[href]))"
            )
        if site.key == "ucsd":
            candidates += ", :scope > address"
        if site.key == "swarthmore":
            candidates += ", :scope > h1.wp-block-heading"
        if site.key in {"ucsantacruz", "ucsb"}:
            candidates += ', :scope > div:is(:not([class]), [class=""]):not([id])'
        blocks = [b for b in node.select(candidates) if not b.select_one(BLOCKS)]
        if not blocks:
            # Older posts are plain text separated by BRs or top-level divs.
            blocks = node.find_all("div", recursive=False) or [node]
        for block in blocks:
            raw = block.get_text()
            for p in re.split(r"\n\s*\n|\u2029", raw):
                p = clean(p)
                p = p.partition("Opinion articles represent the views of their author")[
                    0
                ].strip()
                if p and not NOISE.fullmatch(p) and not BOILERPLATE.search(p):
                    chunks.append(p)
    if site.key == "ucsantacruz" and LETTER_HEADING.match(title):
        for index, p in enumerate(chunks):
            if re.match(
                r"^(?:We are eager to hear your opinions|City on a Hill Press welcomes your feedback|"
                r"Please note that letters to the editor are published at the discretion)",
                p,
                re.IGNORECASE,
            ):
                chunks = chunks[:index]
                if chunks and re.fullmatch(r"~{3,}", chunks[-1]):
                    chunks.pop()
                break
    return chunks


