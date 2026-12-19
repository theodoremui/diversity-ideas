"""Evidence for distinguishing stand-alone prose from media descriptions."""

import re


def media_only(key, title, labels, medium, paragraphs, notes):
    """Return an exclusion only for a recognizable non-article presentation.

    A short piece or an embedded player alone is insufficient. In particular
    keep written commentary, interviews and transcripts with accompanying media.
    """
    sections = {s.casefold() for s in labels}
    words = sum(len(p.split()) for p in paragraphs)
    if words > 300 or any(
        re.match(
            r"^(?:(?:edited|full) )?(?:transcript|Q\s*&\s*A|Q:|A:)(?:\W|$)",
            p,
            re.IGNORECASE,
        )
        for p in paragraphs
    ):
        return ""
    first = paragraphs[0] if paragraphs else ""
    single = len(paragraphs) == 1
    if (
        key == "upenn"
        and medium == "application form"
        and single
        and re.fullmatch(r"Redirecting\s*(?:…|\.{3})", first)
    ):
        return "columnist application redirect without article"
    if (
        key == "utaustin"
        and medium == "picture panel"
        and paragraphs == ["An overview."]
    ):
        return "picture panel without article prose"
    if key == "ucdavis" and single:
        if re.fullmatch(
            r"Disclaimer: The views and opinions expressed by individual cartoonists "
            r".{0,200}The California Aggie\.",
            first,
        ):
            return "cartoonist disclaimer without prose"
        if (
            medium == "illustration"
            and words < 18
            and (
                re.search(r"\bcartoon$", title, re.IGNORECASE)
                or re.search(r"\(click comic to enlarge\)$", first, re.IGNORECASE)
            )
        ):
            return "cartoon caption without article prose"
        if (
            medium == "illustration"
            and words < 60
            and re.search(r"\bbingo\b", title, re.IGNORECASE)
            and "here is a BINGO card" in first
            and "print one out" in first
        ):
            return "game card instructions without article prose"
    if key == "ucsd" and single:
        if re.fullmatch(
            r"\[issuu [^\]]*\bdocumentId=[a-z0-9-]+[^\]]*\]", first, re.IGNORECASE
        ):
            return "embedded issue without article prose"
        if re.fullmatch(r"\{gallery\}[0-9:]+\{/gallery\}", first):
            return "gallery placeholder without article prose"
    if key == "dartmouth" and (
        sections & {"cartoons", "cartoon", "cartoon-of-the-day"}
        and len(paragraphs) == 2
        and re.fullmatch(r"Correction Appended \([^)]+\):", first, re.IGNORECASE)
        and re.fullmatch(
            rf'The print version of ["“]{re.escape(title)}["”] included an incorrect title and byline\. '
            r"The online version has been updated to reflect the correct title and cartoonist\.",
            paragraphs[1],
        )
    ):
        return "cartoon correction without article prose"
    if key == "dartmouth" and single:
        if (
            "cartoon" in sections
            and re.match(
                r"^Correction appended \([^)]+\): This cartoon was mistakenly attributed\b",
                first,
            )
            and words < 55
        ):
            return "cartoon correction without article prose"
        if (
            medium == "poll"
            and words < 50
            and re.search(r"\bone-word\b", title, re.IGNORECASE)
            and re.match("When asked in a recent poll by The Dartmouth", first)
            and "in one word" in first
        ):
            return "one-word poll graphic without article prose"
    if key == "swarthmore":
        if any(
            p.startswith("Click on a question to show the video") for p in paragraphs
        ) and any(
            p.startswith("Video by ") and "Interview/Editing by " in p
            for p in paragraphs
        ):
            return "video question menu without transcript"
        if (
            words < 110
            and len(paragraphs) == 3
            and re.fullmatch(r"https?://vimeo\.com/\d+/?", first)
            and paragraphs[1].startswith(("“", '"'))
            and "sits down with" in paragraphs[2]
        ):
            return "video interview preview without transcript"
        if (
            single
            and words < 25
            and "You can also download the mp3." in notes
            and any("student radio station WSRN" in p for p in notes)
        ):
            return "radio show description without transcript"
        if (
            words < 80
            and len(paragraphs) <= 3
            and paragraphs
            and paragraphs[-1].startswith("Video: ")
            and (
                medium in {"show", "video"}
                or re.fullmatch(r"https?://vimeo\.com/\d+/?", first)
            )
        ):
            return "embedded video without written transcript"
    if key == "uoregon":
        if (
            single
            and words <= 20
            and re.fullmatch(
                r"Illustrator [\w .’'-]{3,60} (?:pokes fun at|illustrates|depicts) .{1,140}",
                first,
            )
        ):
            return "illustrator caption without article prose"
        if medium == "audio":
            if (
                "podcasts" in sections
                and words < 100
                and re.match(r"^How It['’]s Reported:", title, re.IGNORECASE)
                and re.match(
                    r"^(?:Host|Podcast producer) .{2,65} sits down with\b", first
                )
                and len(paragraphs) in {2, 3}
                and (len(paragraphs) == 2 or paragraphs[1].startswith("Edited by "))
                and paragraphs[-1].startswith("Music is ")
                and "Free Music Archive" in paragraphs[-1]
            ):
                return "podcast introduction and production credits"
            if (
                "podcasts" in sections
                and words < 75
                and re.search(r"\b(?:discuss|talk about)\b", first, re.IGNORECASE)
                and (
                    single
                    or (len(paragraphs) == 2 and paragraphs[1].startswith("*Warning,"))
                )
            ):
                return "podcast introduction without transcript"
            if (
                words < 230
                and len(paragraphs) <= 4
                and "podcast" in title.casefold()
                and any("Emerald Podcast Network" in p for p in paragraphs)
                and any("produced and edited this podcast" in p for p in paragraphs)
            ):
                return "podcast introduction and production credits"
        if (
            medium == "video"
            and "video" in sections
            and single
            and words < 85
            and re.search(r"\bopinion columnist\b", first, re.IGNORECASE)
            and first.count("@") >= 2
        ):
            return "video introduction and credits without transcript"
    if (
        key == "cornell"
        and words < 90
        and "podcast" in first.casefold()
        and sum(
            p.startswith(
                ("http://www.youtube.com/watch?", "https://www.youtube.com/watch?")
            )
            for p in paragraphs
        )
        >= 2
        and any(p.startswith("Click here to read ") for p in paragraphs)
    ):
        return "podcast links without transcript"
    if medium == "video" and "video" in sections:
        if (
            key == "utaustin"
            and words < 110
            and len(paragraphs) <= 4
            and any(p.startswith("Produced by ") for p in paragraphs)
            and any(p.startswith("Cover Photo by ") for p in paragraphs)
        ):
            return "video introduction and credits without transcript"
        if key == "cornell" and words < 200 and len(paragraphs) <= 6:
            credits = sum(
                bool(re.match(r"^(?:Interview|Filmed|Produced|Edited) by ", p))
                for p in paragraphs
            )
            if (
                credits >= 3
                and len(paragraphs) - credits <= 3
                and (
                    first.startswith("OPINION/VIDEO |")
                    or any("in a conversation with" in p for p in paragraphs[:3])
                    or re.search(
                        r"\b(?:sat down|sits down|discussed|debated|discussion|interview)\b",
                        first,
                        re.IGNORECASE,
                    )
                )
            ):
                return "video introduction and credits without transcript"
            if (
                "podcast" in sections
                and words < 90
                and len(paragraphs) <= 3
                and "sat down with" in first
                and paragraphs[-1].startswith(
                    "The Sun is committed to providing diverse perspectives"
                )
            ):
                return "video interview preview without transcript"
    return ""
