"""Sort a newspaper's sections into news, out of scope, or needs review.

The scout proposes a news block from these rules, and a person reviews it.
The rules read the section's path and menu label. They never read article
text. Anything the rules do not recognise is left for review, not guessed.
"""

import re
from dataclasses import dataclass

INCLUDE = "include"
EXCLUDE = "exclude"
REVIEW = "review"

# Out of scope for every news desk, whatever the parent section. Checked
# before the news words, so "Sports News" stays out.
STRONG = (
    (
        r"sports?|athletics?|football|basketball|baseball|softball|soccer|hockey"
        r"|lacrosse|volleyball|tennis|rowing|crew|swim\w*|golf|wrestling|track-and-field"
        r"|cross-country|field-hockey|squash|fencing|olympics?|intramurals?",
        "Sports desk is out of scope.",
    ),
    (
        r"opinions?|editorials?|columns?|columnists?|letters?|op-?eds?|viewpoints?"
        r"|commentary|perspectives?|guest-room|guest-columns?|verbum-ultimums?|endorsements?",
        "Collected separately by the opinion desk.",
    ),
    (
        r"multimedia|photos?|photography|videos?|galler(?:y|ies)|podcasts?|cartoons?"
        r"|comics?|crosswords?|puzzles?|games?|graphics|audio|broadcasts?|radio|tv"
        r"|newsletters?|slideshows?",
        "Multimedia, audio, comics and games are not written news.",
    ),
    (r"weather|forecasts?", "Forecasts are not reporting."),
    (r"uncategori[sz]ed", "Uncategorized posts carry no desk label."),
    (
        r"featured|latest|placement|row-\d+|sub-\d+|promoted\w*|showcase|editors-picks"
        r"|top-stories|slider|homepage",
        "Homepage layout and promotion tags, not a desk.",
    ),
    (
        r"newspapers|print-(?:issues?|editions?)|e-?editions?",
        "Print edition files, not article pages.",
    ),
    (
        r"sponsored|advertis\w*|classifieds?|promotions?|donate|subscribe|jobs"
        r"|join-us|about|masthead|staff|contact|policies|privacy|terms|corrections?"
        r"|life-at-the-\w+",
        "Newsroom pages, advertising and corrections are not news reporting.",
    ),
)

# A magazine or listicle name wins over a news word in the same name, so
# "Ethos World" and "Best of Campus" stay out.
MAGAZINE = (
    r"ethos|mirror|weekender|magazines?|best-of",
    "Features, lifestyle and magazine sections are out of scope.",
)

# Arts and features desks are out of scope, but a news section beneath them
# would be unusual, so the news words are checked first for these.
WEAK = (
    (
        r"arts?|a-?and-?e|culture|entertainment|music|film|movies?|theat(?:er|re)"
        r"|books?|reviews?|dance|television",
        "Arts and culture desk is out of scope.",
    ),
    (
        r"lifestyles?|features?|magazines?|weekend\w*|mirror|food|dining|fashion|style"
        r"|travel|horoscopes?|sex|advice|humou?r|satire|spoof|special-issues?|ethos"
        r"|mosaic|diversions?|scene|life",
        "Features, lifestyle and magazine sections are out of scope.",
    ),
)

NEWS = (
    r"news|campus|city|local|metro|state|national|nation|world|politics|political"
    r"|government|administration|elections?|investigations?|investigative|science"
    r"|sci-?tech|tech|technology|research|health|medicine|data|in-data|college"
    r"|university|higher-ed\w*|education|student-government|assembly|senate|crime"
    r"|police|public-safety|courts?|business|economy|labor|environment|climate"
    r"|community|communities|breaking|coronavirus|covid\w*|faculty|admissions"
    r"|housing|transportation|town|county|region|regional|legislature|policy"
)


def words(value: str) -> str:
    """Turn a path or label into one hyphenated, lowercase slug."""
    value = value.casefold().replace("&", " and ").replace("'", "").replace("’", "")
    return "-".join(re.findall(r"[a-z0-9]+", value))


def slug(path: str) -> str:
    return words(path.rstrip("/").rsplit("/", 1)[-1])


def matches(pattern: str, *values: str) -> bool:
    """Match whole hyphen-separated words, so 'state' never matches 'statement'."""
    rule = re.compile(rf"(?:^|-)(?:{pattern})(?:-|$)")
    return any(rule.search(v) for v in values if v)


@dataclass(frozen=True)
class Decision:
    action: str
    reason: str = ""
    rule: str = ""


def decide(path: str, label: str) -> Decision:
    """Sort one section by its own name, ignoring its parent."""
    # "Year in Review" is a recap, not an arts review. Leave it for a person.
    names = tuple(n.replace("year-in-review", "yearinreview") for n in (slug(path), words(label)))
    for pattern, reason in STRONG:
        if matches(pattern, *names):
            return Decision(EXCLUDE, reason, "strong")
    if matches(MAGAZINE[0], *names):
        return Decision(EXCLUDE, MAGAZINE[1], "weak")
    if matches(NEWS, *names):
        return Decision(INCLUDE, "", "news")
    for pattern, reason in WEAK:
        if matches(pattern, *names):
            return Decision(EXCLUDE, reason, "weak")
    return Decision(REVIEW)


def sort_sections(sections, opinion_paths=()):
    """Decide every section, letting a child follow its parent.

    sections: objects with path, label and parent (a path or "").
    opinion_paths: the paper's opinion desk sections, always excluded.

    Returns {path: Decision}. A child of an excluded section is covered by
    its parent's exclusion and gets the action "covered". A child of a news
    section joins it unless its own name is strongly out of scope.
    """
    opinion = {p.rstrip("/") for p in opinion_paths}
    by_path = {s.path: s for s in sections}
    decided = {}

    def visit(section, seen=()):
        if section.path in decided:
            return decided[section.path]
        if section.path.rstrip("/") in opinion:
            result = Decision(EXCLUDE, "Collected separately by the opinion desk.", "opinion")
        else:
            own = decide(section.path, section.label)
            parent = by_path.get(section.parent)
            if parent is None or parent.path in seen:
                result = own
            else:
                above = visit(parent, seen + (section.path,))
                if above.action in {EXCLUDE, "covered"}:
                    result = Decision("covered", above.reason, "parent")
                elif above.action == INCLUDE and own.rule != "strong":
                    result = Decision(INCLUDE, "", "parent" if own.action != INCLUDE else own.rule)
                else:
                    result = own
        decided[section.path] = result
        return result

    for section in sections:
        visit(section)
    return decided
