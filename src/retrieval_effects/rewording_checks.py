"""Rule-based rewording suite for the unit rule (plan Section 5.1, "Invariance to rewording").

AI editing can split sentences, repeat a full name where the writer used a pronoun, add filler and
reformat numbers, and each can move a per-sentence share with no change in content. Each rule below
changes a column's sentences in one of these ways and nothing else. The unit rule, fixed in the first
freeze: sentence share stays the primary unit if, across the suite, it moves by less than UNIT_RULE_FRACTION
of what the content-generating rewrite modes move it; otherwise both measures switch to counts of distinct
documented entities and distinct new statements per piece, with word count as exposure.

Every rule works on a list of sentences and returns a list of sentences, so no text is re-parsed.
"""
import re

UNIT_RULE_FRACTION = 0.25

FILLERS = ['This matters more than it might seem.', 'It is worth thinking about carefully.',
           'That is something we should all consider.', 'The point deserves attention.']
SPLIT_AT = re.compile(r'(;\s+|,\s+(?:and|but|which|while|because|so)\s+)')
PRONOUN_START = re.compile(r'^(He|She|They|It)\b')
SMALL = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen ' \
        'seventeen eighteen nineteen twenty'.split()


def split_long(sentences, min_words=25):
    """Split each sentence of at least min_words at its first clause boundary into two sentences."""
    out = []
    for s in sentences:
        m = SPLIT_AT.search(s)
        if len(s.split()) >= min_words and m and 5 <= len(s[:m.start()].split()) and len(s[m.end():].split()) >= 5:
            first = s[:m.start()].rstrip(' ,;') + '.'
            rest = s[m.end():]
            out += [first, rest[:1].upper() + rest[1:]]
        else:
            out.append(s)
    return out


def repeat_names(sentences, name_of):
    """Replace a sentence-initial He, She, They or It with the last name mentioned in the previous sentence.

    `name_of(sentence)` returns the list names found in a sentence, longest first (or an empty list)."""
    out, last = [], None
    for s in sentences:
        if last and PRONOUN_START.match(s):
            s = PRONOUN_START.sub(last.title(), s, count=1)
        found = name_of(s)
        last = found[0] if found else None
        out.append(s)
    return out


def add_filler(sentences, every=3):
    """Insert a generic sentence with no names after every third sentence."""
    out = []
    for k, s in enumerate(sentences, 1):
        out.append(s)
        if k % every == 0:
            out.append(FILLERS[(k // every) % len(FILLERS)])
    return out


def reformat_numbers(sentences):
    """Write small numbers as words and small number words as digits; write '%' as 'percent'."""
    def swap(m):
        t = m.group(0)
        if t.isdigit():
            return SMALL[int(t)] if int(t) < len(SMALL) else t
        return str(SMALL.index(t.lower())) if t.lower() in SMALL else t
    pat = re.compile(r'\b(\d{1,2}|' + '|'.join(SMALL) + r')\b', re.I)
    return [pat.sub(swap, s).replace('%', ' percent') for s in sentences]


SUITE = {'split': split_long, 'filler': add_filler, 'numbers': reformat_numbers}


def unit_rule(perturbation_shift, content_shift, fraction=UNIT_RULE_FRACTION):
    """True if sentence share stays the unit: the largest mean absolute shift under the suite is below
    `fraction` of the smallest mean absolute shift under the content-generating modes."""
    return max(abs(x) for x in perturbation_shift.values()) < fraction * min(abs(x) for x in content_shift.values())
