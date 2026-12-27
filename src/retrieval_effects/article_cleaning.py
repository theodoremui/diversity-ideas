"""Page-text removal: end-of-column furniture rules and repeated-paragraph detection.

Copied from Parts 1.5, 2.1 to 2.5 and 1.8 of the Cornell development notebook.
"""
import collections
import re
import unicodedata

from datasketch import MinHash, MinHashLSH

from .study_settings import CLEANING, SEED

FURNITURE_RULES = [
    ('editor_note', re.compile(r"^(editor[’']?s note|correction|clarification|update[d]?\b|an earlier version of this)"
                               r"|an earlier version of this (article|column|story|piece)"
                               r"|this (article|story|column|piece) has been (updated|corrected)", re.I)),
    ('standing_note', re.compile(r"the above editorial reflects|editorials are penned|interested in publishing a broad"
                                 r"|have a story to share|guidelines on how to submit|views expressed|opinions expressed"
                                 r"|do not necessarily reflect|submit (a|your) (letter|guest|op-ed)", re.I)),
    ('bio', re.compile(r"^(?:Prof\.|Professor|Dr\.)?\s*[A-Z][\w.’'\-]+(?:\s+(?:[A-Z(][\w.’'()\-]*|de|van|von|da|del|and))*"
                       r"\s*(?:[’']\d{2}|\b(?:grad|MBA|J\.D\.|Ph\.D\.)\s*[’']?\d{2})?,?\s+(?:is|was|are|serves|served)\s"
                       r"(?=.{0,160}\b(freshman|first-year|sophomore|junior|senior|student|graduate|alum\w*|professor|lecturer"
                       r"|candidate|major|fellow|member|editor|director|president|resident|staff|chair|columnist|writer"
                       r"|faculty|researcher|scholar|dean|class of|reporter|correspondent|contributor|photographer|intern)\b)", re.S)),
    ('contact', re.compile(r"can be reached at|comments can be sent to|may be reached at|\b[\w.+-]+@[\w-]+\.(edu|com|org)\b"
                           r"|follow (him|her|them|us) on|contributed reporting|contributed to this (report|story)", re.I)),
    ('tagline', re.compile(r"\b(runs|appears|will run)\s+(every|alternate|on alternate|biweekly|periodically|weekly|monthly|this semester)"
                           r"|\bruns every other\b|\bcolumn (runs|appears)\b", re.I)),
]


def classify_furniture(paragraph):
    """Return a furniture label for a short paragraph, or None if it looks like the writer's own text."""
    if len(paragraph.split()) > CLEANING['furniture_max_words']:
        return None
    for label, rule in FURNITURE_RULES:
        if rule.search(paragraph):
            return label
    return None


def tag_tail(paragraphs):
    """Label furniture among the last few paragraphs (and an editor's note at the top). None = writer's text."""
    labels = [None] * len(paragraphs)
    for k in range(1, min(CLEANING['tail_paragraphs'], len(paragraphs) - 1) + 1):
        lab = classify_furniture(paragraphs[-k])
        if lab is None:
            break
        labels[-k] = lab
    if len(paragraphs) > 1 and labels[0] is None:
        lab = classify_furniture(paragraphs[0])
        if lab == 'editor_note':
            labels[0] = lab
    return labels


def normalize_paragraph(p):
    """Lowercase, replace punctuation with spaces and collapse whitespace."""
    p = unicodedata.normalize('NFKC', p).lower()
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9 ]', ' ', p)).strip()


def word_shingles(text, k=CLEANING['shingle_words']):
    """The set of overlapping k-word sequences in a paragraph, after normalising it."""
    words = normalize_paragraph(text).split()
    if len(words) < k:
        return {' '.join(words)} if words else set()
    return {' '.join(words[i:i + k]) for i in range(len(words) - k + 1)}


def jaccard(a, b):
    """Shared shingles divided by all distinct shingles."""
    return len(a & b) / len(a | b) if (a or b) else 0.0


def minhash_signature(shingles):
    """A 128-number summary of a shingle set whose overlap estimates Jaccard similarity."""
    m = MinHash(num_perm=CLEANING['minhash_permutations'], seed=SEED)
    m.update_batch([s.encode('utf8') for s in shingles])
    return m


def find_repeated_paragraphs(texts, article_ids):
    """Group near-identical paragraphs and flag groups found in at least repeat_min_articles articles.

    Returns one group id per paragraph (-1 for paragraphs too short to compare) and the set of
    group ids that count as repeated."""
    norm = [normalize_paragraph(t) for t in texts]
    uniq = sorted({n for n in norm if len(n.split()) >= CLEANING['repeat_min_words']})
    shingles = [word_shingles(u) for u in uniq]
    lsh = MinHashLSH(threshold=CLEANING['near_duplicate_jaccard'], num_perm=CLEANING['minhash_permutations'])
    sigs = []
    for i, sh in enumerate(shingles):
        sigs.append(minhash_signature(sh))
        lsh.insert(i, sigs[i])
    parent = list(range(len(uniq)))

    def root(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for i in range(len(uniq)):
        for j in lsh.query(sigs[i]):
            if j > i and jaccard(shingles[i], shingles[j]) >= CLEANING['near_duplicate_jaccard']:
                parent[root(j)] = root(i)
    group_of = {u: root(i) for i, u in enumerate(uniq)}
    groups = [group_of.get(n, -1) for n in norm]
    articles = collections.defaultdict(set)
    for g, aid in zip(groups, article_ids):
        if g >= 0:
            articles[g].add(aid)
    repeated = {g for g, ids in articles.items() if len(ids) >= CLEANING['repeat_min_articles']}
    return groups, repeated


def clean_article(paragraphs, repeated_flags, tail_labels):
    """Split an article into the writer's paragraphs and the removed ones, with a reason for each removal."""
    reasons = [tl if tl else ('repeated' if rep else None) for rep, tl in zip(repeated_flags, tail_labels)]
    kept = [p for p, r in zip(paragraphs, reasons) if r is None]
    return kept, reasons


HOUSE_BYLINE = re.compile(r"department|editorial board|daily sun|^the sun$|guest author|letter to the editor|staff|^sun\b|editors?$", re.I)
BIO_NAME = re.compile(r"^(?:Prof\.\s+|Professor\s+|Dr\.\s+)?([A-Z][\w.’'\-]+(?:\s+(?:[A-Z(][\w.’'()\-]*|de|van|von|da|del))*?)"
                      r"\s*(?:[’']\d{2}\b)?,?\s+(?:is|was)\s")


def writer_key(name):
    """A matching key for a person's name: lowercase, no class year, nickname or middle initials."""
    name = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode()
    name = re.sub(r"\(.*?\)|[’']\d{2}\b|\b(grad|mba|jr|sr|iii|ii)\b\.?", ' ', name, flags=re.I)
    tokens = [t for t in re.sub(r"[^a-z\- ]", ' ', name.lower()).split() if len(t) > 1]
    return ' '.join(tokens) if len(tokens) >= 2 else None


def resolve_writer(authors, paragraphs, tail_labels):
    """Return (writer key, source) for one piece: from the byline, else from the bio, else None."""
    if len(authors) == 1 and not HOUSE_BYLINE.search(authors[0]):
        return writer_key(authors[0]), 'byline'
    if len(authors) > 1:
        return None, 'multiple authors'
    for p, lab in zip(paragraphs, tail_labels):
        if lab == 'bio':
            m = BIO_NAME.match(p)
            if m and ' and ' not in m.group(1):
                return writer_key(m.group(1)), 'bio'
    return None, 'house byline, no bio'
