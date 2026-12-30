"""UC Davis article text and byline handling."""

import itertools
import re
from difflib import SequenceMatcher

from bs4 import BeautifulSoup

from ..parsing.common import Excluded, ImageOnly, ParseError, clean, meta, text, unique
from ..parsing.common import PRINTED_NAME, STUDY_YEAR

def check_aggie_image(site, soup, title, url):
    """Some Aggie posts have a headline, image and at most an artist credit."""
    article = soup.select_one("article")
    image = site.url(meta(soup, "og:image"), url)
    if not article or not title or not image.startswith(site.base + "/api/media/"):
        return
    copy = text(article)
    if not copy.startswith(title) or not article.select_one("figure img"):
        return
    rest = copy[len(title) :].strip()
    if rest and not re.fullmatch(r"By [A-Z][\w.’'-]+(?: [A-Z][\w.’'-]+){1,4}", rest):
        return
    if re.search(r"\b(?:cartoon|comic)s?\s*:", title, re.IGNORECASE) or re.search(
        r"[/_-](?:comic|cartoon)s?[-_.]", image, re.IGNORECASE
    ):
        raise Excluded("publisher-identified cartoon without article prose")
    raise ImageOnly(image)


def aggie_opening(nodes, description, flags, title):
    """Verify an opening paragraph migrated into a headshot's caption.

    The publisher's description must continue the deck into the caption.
    When the migration dropped linked words, require a single insertion and
    an exact overlap with the remainder before joining the two source spans.
    """
    # Some earlier columns have no deck. Their headshot and lead immediately
    # precede the first body container, inside the same article.
    figure = nodes[0].find_previous_sibling()
    hero = nodes[0].parent.find_previous_sibling()
    if (
        not figure
        and title.startswith("Humor:")
        and hero
        and hero.name == "figure"
        and hero.select_one(":scope > figure img")
        and (heading := hero.find_previous_sibling())
        and heading.name == "h1"
        and text(heading) == title
        and (lead := text(hero.select_one(":scope > figcaption")))
        and len(lead.split()) >= 50
        and len(re.findall(r"[.?!](?:\s|$)", lead)) >= 2
        and description.startswith(lead[:140])
        and not re.search(r"/\s*(?:AGGIE|COURTESY)\b", lead, re.IGNORECASE)
    ):
        figure, offset, excerpt = hero, 0, description
    elif (
        figure
        and figure.name == "figure"
        and not figure.find_previous_sibling()
        and (image := figure.select_one("img[alt]"))
        and re.search(r"headshot|_op$", image["alt"], re.IGNORECASE)
    ):
        offset, excerpt = 0, description
    elif len(nodes) >= 2 and len(nodes[0].select("p")) == 1:
        figure = nodes[0].find_next_sibling()
        deck = text(nodes[0])
        if (
            not figure
            or figure.name != "figure"
            or figure.find_next_sibling() is not nodes[1]
            or not figure.select_one("img")
            or not 1 <= len(deck) < 220
            or not description.startswith(deck + " ")
        ):
            return None
        offset, excerpt = 1, description[len(deck) + 1 :]
    else:
        return None
    caption = text(figure.select_one(":scope > figcaption"))
    if (
        not 100 <= len(caption) <= 6000
        or (offset == 0 and len(caption.split()) < 25)
        or caption[:64] in text(nodes[offset])
    ):
        return None
    excerpt = excerpt[:1000]
    parts = SequenceMatcher(None, caption, excerpt, autojunk=False).get_opcodes()
    if (
        len(parts) >= 3
        and [part[0] for part in parts[:3]] == ["equal", "insert", "equal"]
        and parts[0][2] >= 5
        and parts[1][4] - parts[1][3] <= 100
        and parts[2][2] - parts[2][1] >= 80
    ):
        _, _, end, _, through = parts[2]
        caption = excerpt[:through] + caption[end:]
        flags.append("link_text_from_publisher_description")
    elif not excerpt.startswith(caption[:80]):
        return None
    flags.append("opening_in_caption")
    return offset, caption


def aggie_endorsements(nodes, title):
    """A candidate's written assessment sometimes sits under their portrait."""
    if not re.match(r"^(?:ASUCD )?Senate Endorsements\b", title, re.IGNORECASE):
        return False
    recovered = False
    for before, after in itertools.pairwise(nodes):
        figure = before.find_next_sibling()
        if (
            not figure
            or figure.name != "figure"
            or figure.find_next_sibling() is not after
            or not (img := figure.select_one("img[alt]"))
        ):
            continue
        surname = clean(img["alt"])
        if not re.fullmatch(r"[A-Z][\w'’-]{2,40}", surname):
            continue
        label = text(before.select_one("p:last-child strong"))
        caption = text(figure.select_one(":scope > figcaption"))
        if (
            re.search(rf"\b{re.escape(surname)} [–—-] [A-Z]+\s*$", label)
            and len(caption.split()) >= 60
            and re.search(rf"\b{re.escape(surname)}\b", caption)
            and re.search(
                r"\b(?:endorse\w*|deserving|recommend\w*)\b", caption, re.IGNORECASE
            )
            and all(caption[:80] not in text(node) for node in nodes)
        ):
            paragraph = BeautifulSoup("", "html.parser").new_tag("p")
            paragraph.string = caption
            before.append(paragraph)
            recovered = True
    return recovered


def aggie_photo_recap(nodes, title):
    """A humor photo essay uses the sequence of captions as its punchlines."""
    if (
        not re.match(r"^Humor: (?:A )?photo recap of\b", title, re.IGNORECASE)
        or len(nodes) != 2
        or not text(nodes[0]).endswith("captured of the event:")
    ):
        return False
    captions = []
    figure = nodes[0].find_next_sibling()
    while figure and figure.name == "figure":
        cap = text(figure.select_one(":scope > figcaption"))
        image = figure.select_one(":scope > img[alt]")
        if (
            not image
            or len(cap) < 20
            or clean(image["alt"]).replace("…", "...") != cap.replace("…", "...")
        ):
            raise ParseError("incomplete photo recap")
        captions.append(cap)
        figure = figure.find_next_sibling()
    if figure is not nodes[1] or len(captions) < 2:
        raise ParseError("incomplete photo recap")
    for cap in captions:
        paragraph = BeautifulSoup("", "html.parser").new_tag("p")
        paragraph.string = cap
        nodes[0].append(paragraph)
    return True


def aggie_byline(paragraphs, byline, authors):
    """Move matching printed credits at either edge into byline metadata."""
    prefix = re.compile(r"^(?:written |submitted )?by\s*:?\s+(?=\S)", re.IGNORECASE)

    def credited(credit):
        value = prefix.sub("", credit)
        name = re.split(r"\s*[—–]+\s*|\s+-\s+|\s+\S+@", value)[0].strip(" ,–—-")
        return [
            part.strip()
            for part in re.split(r"\s+(?:AND|and|&)\s+", name)
            if part.strip()
        ]

    # Some editorials carry an unsigned board credit at the top as well as
    # the contact line at the bottom. Prefer the more detailed printed credit.
    board = ""
    for idx in sorted(
        set(range(min(len(paragraphs), 4)))
        | set(range(max(0, len(paragraphs) - 4), len(paragraphs)))
    ):
        p = paragraphs[idx]
        if re.fullmatch(
            r"(?:Written )?By\s*:?\s+the Editorial Board", p, re.IGNORECASE
        ):
            if not byline or "editorial board" in byline.casefold():
                board, paragraphs[idx] = p, ""
            continue
        if not (
            prefix.match(p)
            and len(p) < 180
            and (
                "@" in p
                or " — " in p
                or "by:" in p.lower()
                or (
                    idx == 0
                    and re.fullmatch(
                        r"(?:Written )?By [A-ZÀ-Þ][A-ZÀ-Þ.’'-]+(?: [A-ZÀ-Þ][A-ZÀ-Þ.’'-]+){1,4}",
                        p,
                    )
                )
            )
        ):
            continue
        if not byline or not prefix.match(byline):
            byline = p
        if (
            clean(p).casefold() == clean(byline).casefold()
            or [x.casefold() for x in credited(p)]
            == [x.casefold() for x in credited(byline)]
            or set(re.findall(r"[\w.+-]+@[\w.-]+", p.casefold()))
            & set(re.findall(r"[\w.+-]+@[\w.-]+", byline.casefold()))
        ):
            paragraphs[idx] = ""
    paragraphs[:] = [p for p in paragraphs if p]
    if board and not byline:
        byline = board
    if byline and prefix.match(byline):
        authors = credited(byline) or authors
    return byline, authors



AGGIE_CONTACT = (
    rf"You can (?:reach|contact) ({PRINTED_NAME}) at \S+@\S+\.\S+.{{0,160}}$"
)
AGGIE_REACH = rf"({PRINTED_NAME}) can be reached at \S+@\S+\.\S+$"
AGGIE_CREDIT = rf"(?:Reach|Contact|E-?mail) ({PRINTED_NAME}) at \S+@\S+\.\S+$"
AGGIE_ART = re.compile(rf"(?:Photo|Graphic|Illustration) by {PRINTED_NAME}\.?")
AGGIE_SENIOR_NOTE = (
    r"This column is (?:a )?part of our (\d{4}) Senior Issue\. "
    r"The rest of the issue can be found\s*here\.$"
)
AGGIE_SATIRE = r"(?:Disclaimer:\s*)?\(?This article is humor and/or satire"
AGGIE_CARTOON = r"(?:\S+@\S+\s+)?(?:Disclaimer:\s*)?\(?This cartoon is humor\b"
AGGIE_CAPS = re.compile(
    r"(?<![\w’'-])[A-ZÀ-ÖØ-Þ][A-ZÀ-ÖØ-Þ.’'-]+"
    r"(?: [A-ZÀ-ÖØ-Þ][A-ZÀ-ÖØ-Þ.’'-]+){1,3}(?![\w'-])"
)
AGGIE_ORGANIZATION = re.compile(
    r"\b(?:help|desk|committee|club|staff|senate|office|center|association|department|board|UC|ASUCD|aggie)\b",
    re.IGNORECASE,
)


def aggie_contact(p):
    match = (
        re.fullmatch(AGGIE_CONTACT, p)
        or re.fullmatch(AGGIE_REACH, p)
        or re.fullmatch(AGGIE_CREDIT, p)
    )
    return match if match and not AGGIE_ORGANIZATION.search(match[1]) else None


def aggie_bio_credit(bio):
    """Older columns often sign off with a personal message in the third person."""
    if bio.startswith(('"', "“")):
        return ""
    addresses = re.findall(r"([\w.+-]+)@[\w.-]+\.[A-Za-z]{2,}", bio)
    if len(addresses) != 1:
        return ""
    direct = re.search(
        rf"(?:^| )(?:[Ee]-?mail|[Rr]each|[Cc]ontact) ({PRINTED_NAME}) at \S+@"
        rf"|^({PRINTED_NAME}) can be reached at \S+@",
        bio,
    )
    if direct:
        name = direct[1] or direct[2]
        # A playful sign-off can repeat fragments before the printed name.
        # Narrow the match only when each fragment is a prefix of that name.
        if len(parts := name.split()) > 2:
            first = parts[-2].casefold()
            if (
                parts[-1].isupper()
                and parts[-2].isupper()
                and all(
                    first.startswith(part.casefold()) and len(part) < len(first)
                    for part in parts[:-2]
                )
            ):
                name = " ".join(parts[-2:])
        if not AGGIE_ORGANIZATION.search(name):
            return name
    # A contact address can corroborate a printed credit, never supply a name.
    names = {
        n.rstrip(".").removesuffix("’S").removesuffix("'S")
        for n in AGGIE_CAPS.findall(bio)
    }
    if len(names) != 1:
        return ""
    name = names.pop()
    if AGGIE_ORGANIZATION.search(name):
        return ""
    surname = name.split()[-1].casefold()
    if (
        (len(surname) >= 3 and surname[:4] in addresses[0].casefold())
        or re.search(
            rf"\b(?:compiled by|[Tt]ell|[Ee]-?mail|[Cc]ontact|[Rr]each|to) {re.escape(name)}\b",
            bio,
        )
        or (
            bio.startswith(name + " ")
            and re.search(
                r"\b(?:questions?|concerns?|message|comments?|talk|email|thoughts|what you think)\b",
                bio,
                re.IGNORECASE,
            )
        )
    ):
        return name
    return ""


def aggie_contributors(paragraphs, notices, flags):
    """A missing top byline can coexist with signed columns or a contact note."""
    credits = [
        m[1]
        for i, p in enumerate(paragraphs)
        if i
        and (m := re.fullmatch(rf"By ({PRINTED_NAME})", p))
        and re.search(
            r", [\w &-]+Editor(?:-in-Chief)?$|, Editor-in-Chief$", paragraphs[i - 1]
        )
    ]
    if len(credits) >= 2:
        flags.append("author_in_signature")
        return unique(credits)
    for note in notices:
        if m := aggie_contact(note):
            flags.append("author_in_publisher_note")
            return [m[1]]
    if paragraphs and any(
        re.fullmatch(AGGIE_SENIOR_NOTE, n, re.IGNORECASE) for n in notices
    ):
        editor = re.match(
            rf"^({PRINTED_NAME}) (?:served as|was) the [\w &–-]+editor\b",
            paragraphs[-1],
        )
        if editor and "joined The California Aggie" in paragraphs[-1]:
            flags.append("author_in_bio")
            return [editor[1]]
    if paragraphs and len(paragraphs[-1]) < 420:
        bio = paragraphs[-1]
        if name := aggie_bio_credit(bio):
            flags.append("author_in_bio")
            return [name]
        m = re.match(rf"^({PRINTED_NAME}) ([a-z].+)$", bio)
        if (
            m
            and m[1].isupper()
            and not AGGIE_ORGANIZATION.search(m[1])
            and not bio.startswith(('"', "“"))
            and (
                re.search(
                    r"\b(?:reach|contact|reached|feedback)\b.{0,80}\S+@\S+\.\S+",
                    bio,
                    re.IGNORECASE,
                )
                or re.match(rf"is (?:a |an )?{STUDY_YEAR}\b", m[2], re.IGNORECASE)
            )
        ):
            flags.append("author_in_bio")
            return [m[1]]
    return []


NOT_A_PERSON = re.compile(
    r"\b(?:UC|UCD|ASUCD|association|department|library|assistant|committee|board|"
    r"executive|staff|harbor|chapter|assembly|society|member|members|school|college|"
    r"professor|director|directorate|coalition|coordinator|office|editor|"
    r"students?|university|advocates?|intern|chancellor|resident|faculty|officer|"
    r"representative|senator|president|campus|class|team|community|friends|union|"
    r"dean|foundation|commission|chair|organization|project|group|alumni)\b",
    re.IGNORECASE,
)
ROLE = re.compile(
    r"\b(?:chancellor|editor|director|professor|faculty|lecturer|teaching assistant|"
    r"graduate student|staff member|manager|resident|research associate|senator|"
    r"president|representative|assembly majority leader|assistant|columnist|"
    r"coordinator|chair|organizer|alum(?:na|nus|ni)?|major|sophomore|freshman|"
    r"junior|senior|candidate|undergraduate|secretary|lawyer|mayor|councilmember|"
    r"class of [‘’']?\d{2,4}|Ph\.?D\.? student|Department of|Davis, CA|ASUCD)\b",
    re.IGNORECASE,
)
SIGNOFF = re.compile(
    r"(?:Sincerely|In solidarity|Regards|Signed|Respectfully|Thank you),?",
    re.IGNORECASE,
)
ACADEMIC = re.compile(
    r"(?:[A-Za-z &-]+ )?(?:graduate student|Ph\.?D\.? (?:student|candidate))\b"
    r"|(?:first|second|third|fourth|fifth|sixth)[- ]year\b.{0,90}\bmajor\b",
    re.IGNORECASE,
)


def manuscript(title, subtitle, paragraphs, flags):
    """Separate intact production labels from the copy in older Aggie imports."""
    ps = paragraphs
    notes = []
    # A complete copy can reappear with slug, heading, deck and the same
    # opening and closing credit. Require the full second block to agree.
    if len(ps) >= 14 and len(ps) % 2 == 0:
        n = (len(ps) - 6) // 2
        if (
            re.fullmatch(r"Slug: \d{6}_[\w-]+", ps[n])
            and ps[n + 1].startswith("Edits: ")
            and ps[n + 2] == "Notes:"
            and ps[n + 3] == "Title: Column"
            and ps[n + 4] == "Headline: " + title
            and subtitle
            and ps[n + 5] == "Layercake: " + subtitle
            and ps[0].startswith("By ")
            and ps[-1].startswith("Written by: ")
            and ps[:n] == ps[n + 6 :]
        ):
            notes = ps[n : n + 6]
            ps = ps[:n]
            flags.append("repeated_source_block")
    if (
        len(ps) >= 7
        and re.fullmatch(r"Slug: \d{6}_op_\w+", ps[0])
        and ps[1].startswith("Edits: ")
        and ps[2:5] == ["Notes:", "Kicker:", "Headline:"]
    ):
        notes, ps = ps[:5], ps[5:]
    elif (
        len(ps) >= 6
        and re.fullmatch(r"\d{6}_op_ ?\w+", ps[0])
        and (
            (
                ps[1].startswith("Edits: ")
                and ps[2].startswith("Notes: ")
                and ps[3] == "Headline: " + title
            )
            or (ps[1] == "Headline: " + title and ps[2].startswith("Layercake: "))
        )
    ):
        count = 3 if ps[2].startswith("Layercake: ") else 4
        if ps[count].startswith("By ") and (
            count == 4 or not subtitle or ps[2].removeprefix("Layercake: ") == subtitle
        ):
            notes, ps = ps[:count], ps[count:]
            if count == 3:
                subtitle = notes[2].removeprefix("Layercake: ")
    if notes:
        flags.append("production_labels")
    if len(ps) >= 8 and len(ps) % 2 == 0:
        mid = len(ps) // 2
        if (
            ps[mid - 1] == "You can reach"
            and ps[mid:-1] == ps[: mid - 1]
            and ps[-1].startswith("You can reach ")
            and "@" in ps[-1]
        ):
            ps = ps[mid:]
            flags.append("repeated_source_block")
    return ps, subtitle, notes


def closing_block(paragraphs):
    for i in range(len(paragraphs) - 2, -1, -1):
        p = paragraphs[i]
        if SIGNOFF.fullmatch(p) or (
            len(p.split()) >= 4 and re.search(r"""[.!?]["”’]?$""", p)
        ):
            return paragraphs[i + 1 :]
    return []


def printed_credits(title, kind, paras, name_pattern, student_bio):
    """Accept a byline substitute only for complete, signed contributions."""
    if kind not in {"letter", "open_letter", "guest_essay"} or re.match(
        r"^Letters\b", title, re.IGNORECASE
    ):
        return [], []
    block = closing_block(paras)
    if not block or len(block) > 16:
        return [], []
    # A guest essay may end with a short biography of its author.
    if kind == "guest_essay" and len(block) == 1 and len(block[0]) < 375:
        bio = re.fullmatch(
            rf"(?:Dr\. )?({name_pattern}) is (?:an? |the )?(.+)", block[0]
        )
        if (
            bio
            and not NOT_A_PERSON.search(bio[1])
            and ROLE.search(bio[2][:110])
            and all(bio[1] not in line for line in paras[:-1])
        ):
            flags = ["author_in_bio"]
            if student_role(bio[2], student_bio):
                flags.append("student_in_bio")
            return [bio[1]], flags
    # Require a name followed by an explicit role, on the same line or the next.
    # Do not attribute a compound letter by its final signer.
    out = []
    students = []
    j = 0
    while j < len(block):
        line = block[j].lstrip("-–— ")
        name, _, role = line.partition(", ")
        if not re.fullmatch(name_pattern, name) or NOT_A_PERSON.search(name):
            return [], []
        j += 1
        if not role and j < len(block):
            role = block[j]
            j += 1
        if (
            not role
            or len(role) > 165
            or not ROLE.search(role)
            or re.search(
                r"[@!?]|\.$|\b(?:and \d+ others|signed by|endorsed by|we|I|you)\b",
                role,
                re.IGNORECASE,
            )
        ):
            return [], []
        out.append(name)
        students.append(student_role(role, student_bio))
    if len(set(out)) != len(out):
        return [], []
    flags = ["author_in_signature"]
    if all(students):
        flags.append("student_signatures")
    elif any(students):
        flags.append("mixed_author_roles")
    return out, flags


def student_role(role, bio):
    words = re.sub(r"^(?:UC Davis|UCD) ", "", role, flags=re.IGNORECASE).casefold()
    study = bio.match(words)
    return not words.startswith(
        ("former ", "student assistant", "student staff")
    ) and bool((study and not study[1]) or ACADEMIC.match(words))
