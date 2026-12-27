"""The reading rule of version 8 (experiments, Section 6.3): test states, wording and the claim table.

Three steps turn the statistics from designs.py into the paper's claim.
1. test_state(evidence) gives each test one of six states (decline, rise, no_effect, gated, not_read,
   neither) from its campus-level test and the hard conditions the plan fixes, with the reasons.
2. wording(primary, variants) turns every other variant into a descriptive phrase. It never decides.
3. claim(states) reads the claim table top to bottom, returns the first matching row, and returns the
   three qualifying rules as flags beside it.

Run `python -m src.collapse_wild.claim_decisions` to list every combination of states for the first stage,
T1a, T1b, T2, T5 and T6, the row each reaches, and for every row the combinations that a higher row
masks. The script stops with an error if any row cannot be reached. Add `--full` to print every masked
combination. It is committed with the first freeze.
"""
import itertools
import math
import sys
from dataclasses import dataclass, field

STATES = ('decline', 'rise', 'no_effect', 'gated', 'not_read', 'neither')
DIRECTIONS = ('decline', 'rise')

# ----------------------------------------------------------------------------- hard conditions

TREND_TESTS = ('T1a', 'T1b', 'T2')           # straight-line (M = 0) trend-robust limit beyond zero (rule A)
PLACEBO_TESTS = ('T1a', 'T1b', 'T6', 'T7')   # real estimate beyond every centred placebo
NOVELTY_COLUMN_TESTS = ('T1b', 'T5')         # tests of novelty in opinion columns (worst case, polish)
BREAKEVEN_FLOOR = 0.37                       # share of undergraduates using AI for writing (Tyton 2026)
POWER_FLOOR = 0.8

# Variants that must keep the sign of a decline (or a rise) before it counts. The plan lists them once
# for all tests; this table is our reading of which apply to which test, and is easy to change.
#   no_exposure          per-piece count with no exposure (padding)
#   no_flashpoint        without the flashpoint topics
#   no_high_crisis       without semesters above the pre-2022 maximum of crisis intensity
#                        (required only if at least two less-search semesters survive)
#   no_dartmouth         without Dartmouth, whose archive misses a growing share of recent opinion
#   news_reference       grounding's lists built with the news-based reference
#   record_*             novelty with a record of fixed size, of news only, thinned for missing articles
#   no_changed_number    novelty without the changed-number route
#   writers_before_2024F T2 on writers who started before fall 2024
#   events_only          T6 limited to quotes spoken at events
#   post_pandemic_entry  T6 limited to students who entered in fall 2021 or later
SIGN_VARIANTS = {
    'T1a': ('no_exposure', 'no_flashpoint', 'no_high_crisis', 'no_dartmouth'),
    'T1b': ('no_exposure', 'no_flashpoint', 'no_high_crisis', 'no_dartmouth'),
    'T2': ('no_flashpoint', 'writers_before_2024F', 'no_high_crisis', 'no_dartmouth'),
    'T5': ('no_exposure', 'no_flashpoint', 'no_high_crisis', 'no_dartmouth'),
    'T6': ('events_only', 'post_pandemic_entry', 'no_flashpoint', 'no_high_crisis', 'no_dartmouth'),
    'T7': ('no_flashpoint', 'no_high_crisis', 'no_dartmouth'),
}
OUTCOME_VARIANTS = {
    'grounding': ('news_reference',),
    'novelty': ('record_fixed_size', 'record_news_only', 'record_thinned', 'no_changed_number'),
}


@dataclass
class Evidence:
    """Everything the state of one test depends on. Fields that do not apply to a test stay None.

    rejects: {'decline': bool, 'rise': bool}, the campus-level test at the test's level (for T2, T5, T6
        and T7, after Holm's correction over the family).
    straight: {'decline': upper limit, 'rise': lower limit} of the one-sided 97.5 percent trend-robust
        interval at M = 0 (a straight-line pre-release trend). Under rule A, fixed at the first freeze on
        Dec 23, this is the trend condition of a decline or rise for T1a, T1b and T2.
    robust: the same limits at the registered M; breakdown: {'decline': value, 'rise': value}; M: the
        registered M. These are reported beside every result (the breakdown value is the headline
        sensitivity) but no longer decide a decline or rise; the interval at M still enters no effect.
    placebo: {'decline': bool, 'rise': bool} from designs.centred_placebo_gate.
    variants: required-sign variant estimates by name (see SIGN_VARIANTS and OUTCOME_VARIANTS).
    crisis_survivors: less-search semesters kept without high-crisis semesters (designs.drop_high_crisis).
    polish_floor: for novelty, when check C3 failed for a polish strength, the largest polish shift times
        opinion's upper AI share; a decline must be larger than this. None when C3 passed.
    t2_checks: for T2, {'grounding_change': ..., 'rare_share_change': ...} point estimates from less to
        more search (grounding must not fall; the rarely documented share must rise relative to news).
    novelty: for novelty in columns, {'corroborated', 'worst_case_lower', 'own_excluded', 'breakeven',
        'worst_case_interval', 'own_excluded_interval'} as the rise and no-effect rules need them.
    power, sesoi, interval90, robust90: for no effect; sesoi is the smallest effect of interest (for T6
        the margin fixed from pre-release variation); intervals are (low, high) tuples.
    trimmed_upper: for T5, the upper limits of the two trimmed bounds (wording of a decline only)."""
    test: str
    estimate: float
    outcome: str = 'grounding'
    rejects: dict = field(default_factory=dict)
    gates_passed: bool = True
    read: bool = True
    straight: dict = None
    robust: dict = None
    breakdown: dict = None
    M: float = None
    placebo: dict = None
    variants: dict = field(default_factory=dict)
    crisis_survivors: int = 3
    polish_floor: float = None
    t2_checks: dict = None
    novelty: dict = None
    power: float = None
    sesoi: float = None
    interval90: tuple = None
    robust90: tuple = None
    trimmed_upper: tuple = None


def required_variants(ev):
    """Names of the variants whose sign must agree with a decline or rise of this test."""
    names = list(SIGN_VARIANTS.get(ev.test, ())) + list(OUTCOME_VARIANTS.get(ev.outcome, ()))
    if ev.crisis_survivors < 2 and 'no_high_crisis' in names:
        names.remove('no_high_crisis')
    return names


def _beyond_zero(x, direction):
    """True when x is a finite number below zero (decline) or above zero (rise)."""
    return x is not None and math.isfinite(x) and (x < 0 if direction == 'decline' else x > 0)


def _inside(interval, bound):
    """True when the interval (low, high) lies strictly inside plus or minus bound."""
    return interval is not None and bound is not None and -bound < interval[0] and interval[1] < bound


def _direction_failures(ev, d):
    """Reasons why the test does not show a change in direction d; empty when every hard condition holds."""
    why = []
    if not ev.rejects.get(d, False):
        why.append(f'campus-level test does not reject a {d}')
    if ev.test in TREND_TESTS and not _beyond_zero((ev.straight or {}).get(d), d):
        why.append('straight-line trend-robust interval does not exclude zero')
    if ev.test in PLACEBO_TESTS and not (ev.placebo or {}).get(d):
        why.append('real estimate is not beyond every centred placebo')
    why += [f'sign not kept: {n}' for n in required_variants(ev) if not _beyond_zero(ev.variants.get(n), d)]
    column_novelty = ev.outcome == 'novelty' and ev.test in NOVELTY_COLUMN_TESTS
    if d == 'decline' and column_novelty and ev.polish_floor is not None and not -ev.estimate > ev.polish_floor:
        why.append('decline is not larger than the largest polish shift times the upper AI share')
    if d == 'decline' and ev.test == 'T2':
        t2 = ev.t2_checks or {}
        if t2.get('grounding_change') is None or t2['grounding_change'] < 0:
            why.append('grounding fell from less to more search')
        if not _beyond_zero(t2.get('rare_share_change'), 'rise'):
            why.append('share of grounding from rarely documented names did not rise relative to news')
    if d == 'rise' and column_novelty:
        why += _novelty_rise_failures(ev.novelty or {})
    return why


def _novelty_rise_failures(nv):
    """Extra conditions for a rise in novelty: corroborated, worst case, own pieces left out, breakeven."""
    why = []
    if not _beyond_zero(nv.get('corroborated'), 'rise'):
        why.append('corroborated version does not rise')
    if not _beyond_zero(nv.get('worst_case_lower'), 'rise'):
        why.append('worst-case adjustment for model-supplied content removes the rise')
    if not _beyond_zero(nv.get('own_excluded'), 'rise'):
        why.append("version without the writer's own pieces does not rise")
    if nv.get('breakeven') is None or not nv['breakeven'] > BREAKEVEN_FLOOR:
        why.append('breakeven share is not above 0.37')
    return why


def _no_effect_failures(ev):
    """Reasons why the test does not show no effect; empty when it is powered and inside the bounds."""
    why = []
    if ev.power is None or ev.power < POWER_FLOOR:
        why.append('not powered (power below 0.8)')
    if ev.sesoi is None:
        return why + ['no smallest effect of interest']
    if not _inside(ev.interval90, ev.sesoi):
        why.append('90 percent interval is not inside the bounds')
    if ev.test in TREND_TESTS and not _inside(ev.robust90, ev.sesoi):
        why.append('90 percent interval at M is not inside the bounds')
    if ev.outcome == 'novelty' and ev.test in NOVELTY_COLUMN_TESTS:
        nv = ev.novelty or {}
        if nv.get('corroborated') is None or nv['corroborated'] < 0:
            why.append('corroborated point estimate is below zero')
        if not _inside(nv.get('worst_case_interval'), ev.sesoi):
            why.append('worst-case-adjusted interval is not inside the bounds')
        if not _inside(nv.get('own_excluded_interval'), ev.sesoi):
            why.append("interval without the writer's own pieces is not inside the bounds")
        if nv.get('breakeven') is None or not nv['breakeven'] > BREAKEVEN_FLOOR:
            why.append('breakeven share is not above 0.37')
    return why


def _notes(ev, state):
    """Wording notes that go with a state but do not change it."""
    notes = []
    if ev.test == 'T5' and state == 'decline':
        trimmed = ev.trimmed_upper is not None and all(_beyond_zero(u, 'decline') for u in ev.trimmed_upper)
        notes.append("a change in newcomers' columns" + (', and in how newcomers write (both trimmed bounds '
                                                         'below zero)' if trimmed else ''))
    return notes


def test_state(ev):
    """The state of one test, with the reasons, following the plan's six states in this order.

    gated (a measure it uses failed its gate; p = 1), not_read (a condition stated for it is not met;
    p = 1), decline, rise, no_effect, and otherwise neither. A decline or rise needs the campus-level test
    and every hard condition; a significant change smaller than the smallest effect of interest is still
    a decline or rise, because those are checked before no effect. A non-significant result never counts
    as no effect unless the test is powered and its intervals lie inside the bounds."""
    if not ev.gates_passed:
        return dict(state='gated', reasons=['a measure the test uses failed its gate'], p_value=1.0, notes=[])
    if not ev.read:
        return dict(state='not_read', reasons=['a condition stated for the test is not met'], p_value=1.0,
                    notes=[])
    fails = {d: _direction_failures(ev, d) for d in DIRECTIONS}
    for d in DIRECTIONS:
        if not fails[d]:
            return dict(state=d, reasons=[], notes=_notes(ev, d))
    no_effect = _no_effect_failures(ev)
    if not no_effect:
        return dict(state='no_effect', reasons=[], notes=[])
    return dict(state='neither', reasons=dict(fails, no_effect=no_effect), notes=[])


# ----------------------------------------------------------------------------- wording table

# Each variant changes only the description: key, what it changes, phrase when it keeps the primary
# estimate's sign, phrase when it does not. Leave-one-campus-out estimates are handled in wording().
WORDING = (
    ('linear', 'linear model of the share', 'holds on both scales', 'depends on the scale'),
    ('words_exposure', 'word count as exposure', 'holds with word count as exposure',
     'depends on the exposure measure'),
    ('within_topic', 'within topic', 'holds within topic', 'does not hold within topic'),
    ('no_anachronism', 'without pieces flagged by the anachronism test', 'holds without flagged pieces',
     'depends on pieces flagged by the anachronism test'),
    ('own_trend', "against opinion's own projected trend", "holds against opinion's own trend",
     "does not hold against opinion's own trend"),
    ('news_unweighted', 'unweighted news', 'holds with unweighted news', 'depends on the news topic weights'),
    ('news_all_subsections', 'all news subsections', 'holds with all news subsections',
     'depends on which news subsections enter'),
    ('symmetric_crossfit', 'symmetric cross-fit', 'holds with the symmetric cross-fit',
     'depends on the direction of the cross-fit'),
    ('distinct_count', 'distinct-count units', 'holds in distinct-count units', 'depends on the unit rule'),
    ('record_12m', '12-month record', 'holds with a 12-month record', 'depends on the record length (12 months)'),
    ('record_36m', '36-month record', 'holds with a 36-month record', 'depends on the record length (36 months)'),
    ('uncleaned', 'uncleaned text', 'holds on uncleaned text', 'depends on the cleaning'),
    ('article_weights', 'article weights', 'holds with article weights', 'depends on the campus weights'),
    ('label_corrected', 'label-corrected estimate', 'holds after label correction',
     'does not hold after label correction'),
    ('pre_from_2018F', 'pre-period from fall 2018', 'holds with a pre-period from fall 2018',
     'depends on the years before fall 2018'),
)


def _sign(x):
    return (x > 0) - (x < 0)


def wording(primary, variants):
    """Descriptive phrases for every variant of the wording table that was computed.

    `variants` maps keys of WORDING to estimates, and 'leave_one_out' to {campus left out: estimate}.
    A variant agrees when its sign equals the primary estimate's sign. Unknown keys raise an error, so
    that a misspelt variant cannot vanish from the description."""
    known = {k for k, *_ in WORDING} | {'leave_one_out'}
    unknown = set(variants) - known
    if unknown:
        raise KeyError(f'unknown wording variants: {sorted(unknown)}')
    rows = []
    for key, label, same, different in WORDING:
        if key in variants and variants[key] is not None:
            agrees = _sign(variants[key]) == _sign(primary)
            rows.append(dict(key=key, label=label, estimate=variants[key], agrees=agrees,
                             phrase=same if agrees else different))
    loo = variants.get('leave_one_out') or {}
    if loo:
        flips = sorted(c for c, x in loo.items() if _sign(x) != _sign(primary))
        rows.append(dict(key='leave_one_out', label='leave one campus out', estimate=dict(loo),
                         agrees=not flips, phrase='holds when any one campus is left out' if not flips
                         else 'depends on ' + ', '.join(flips) + ' (sign changes when left out)'))
    return rows


# ----------------------------------------------------------------------------- claim table

DOMAINS = {
    'first_stage': ('rise', 'no_rise'),
    'T1a': ('decline', 'rise', 'no_effect', 'gated', 'neither'),
    'T1b': ('decline', 'rise', 'no_effect', 'gated', 'neither'),
    'T2': ('decline', 'rise', 'no_effect', 'gated', 'not_read', 'neither'),
    'T5': ('decline', 'rise', 'no_effect', 'gated', 'neither'),
    'T6': ('decline', 'rise', 'no_effect', 'gated', 'neither'),
}


def _conflict(s):
    """Design 1 (T1a or T1b) and Design 3 (T5) show effects in opposite directions."""
    d1 = {s['T1a'], s['T1b']}
    return (s['T5'] == 'rise' and 'decline' in d1) or (s['T5'] == 'decline' and 'rise' in d1)


# The table of Section 6.3, read top to bottom; the first matching row applies. T2 "holds" when it
# shows a decline (the fall in novelty yield that retrieval predicts, with its extra conditions).
ROWS = [
    ('The first stage does not rise in opinion relative to news in the period of less search',
     lambda s: s['first_stage'] != 'rise',
     'No causal reading; field results are reported as changes after ChatGPT, with the largest decline '
     'the data allow'),
    ('Design 1 and Design 3 show effects in opposite directions on the same outcome (T1a or T1b against T5)',
     _conflict,
     'Conflicting evidence; no causal claim, and each test is reported with its failure mode'),
    ('T1a shows a decline and T1b shows a rise',
     lambda s: s['T1a'] == 'decline' and s['T1b'] == 'rise',
     'Mixed: columns mentioned less of the record while putting forward more new-looking content; '
     'reported with the corroborated version and the share of statements with no source, and read as '
     'neither a gain nor a loss'),
    ('T1b shows a rise',
     lambda s: s['T1b'] == 'rise',
     'Opinion columns put forward more new local content relative to news, a rise that survives '
     'corroboration, the worst-case adjustment and the breakeven test; not read as a gain in what '
     'students know'),
    ('T1a and T1b show declines',
     lambda s: s['T1a'] == 'decline' and s['T1b'] == 'decline',
     'Opinion writing mentioned less of the shared record and added less to it, relative to news; T5 says '
     'whether newcomers carry the change, which may reflect who writes as well as how'),
    ('T1b shows a decline, T1a does not, and T2 holds',
     lambda s: s['T1b'] == 'decline' and s['T1a'] != 'decline' and s['T2'] == 'decline',
     'Recycling: novelty fell while grounding did not, and the novelty yield fell further once search '
     'became the default, the pattern retrieval predicts, though better-informed models would produce '
     'it too'),
    ('T1b shows a decline, and T1a does not',
     lambda s: s['T1b'] == 'decline' and s['T1a'] != 'decline',
     'Opinion writing added less new local content relative to news while grounding showed no decline; '
     'not traced to search'),
    ('T1a shows a decline',
     lambda s: s['T1a'] == 'decline',
     'Columns mentioned less of the published record; the change in novelty is reported in its own state'),
    ('T1a and T1b show no effect, and T6 shows no effect',
     lambda s: s['T1a'] == 'no_effect' and s['T1b'] == 'no_effect' and s['T6'] == 'no_effect',
     "No detectable loss, either in opinion writing relative to news or in students' spoken quotes; the "
     'headline is the largest share of content-generating use consistent with the data'),
    ('Anything else, the likeliest case',
     lambda s: True,
     'Inconclusive: per-campus estimates, the largest decline consistent with the data in plain units, '
     'and the share of columns with content-generating help it implies, read with Studies 1 and 2'),
]

QUALIFIERS = {
    'relative_to_news_only': 'News may have absorbed AI too (its own first stage rose, or its corroborated '
                             'share fell below the pre-2022 level): any change is stated only relative to '
                             'news, with no attribution to AI use in opinion',
    't6_separate_finding': "T6 declined: reported as a separate finding about students' speech, consistent "
                           "with Peterson's channel and attributed to AI only tentatively, never as the "
                           'mechanism of a loss found by the section comparison',
    'homogenization': 'T7 fell: reported as homogenization, assigned to neither mechanism',
}


def claim(states, news_first_stage_rises=False, news_corroboration_falls=False):
    """The first matching row of the claim table, with the qualifying rules that apply.

    `states` holds the states of first_stage ('rise' or anything else), T1a, T1b, T2, T5 and T6, and
    optionally T7. The three qualifying rules never change the row: news being exposed limits the claim
    to "relative to news", a T6 decline is a separate finding, and a T7 fall is homogenization. T3, T4 and
    the dose check are description and do not enter."""
    k = next(k for k, (_, rule, _) in enumerate(ROWS) if rule(states))
    flags = []
    if news_first_stage_rises or news_corroboration_falls:
        flags.append('relative_to_news_only')
    if states.get('T6') == 'decline':
        flags.append('t6_separate_finding')
    if states.get('T7') == 'decline':
        flags.append('homogenization')
    return dict(row=k + 1, pattern=ROWS[k][0], claim=ROWS[k][2], qualifiers=flags,
                qualifier_text=[QUALIFIERS[f] for f in flags])


def enumerate_table():
    """Every combination of states, the row it reaches, and the rows each combination also matches.

    Returns (combinations, reached, masked): reached[r] counts combinations whose first match is row r
    (1-based); masked[r] lists (combination, row reached) for combinations that match row r but stop
    at a higher row."""
    keys = list(DOMAINS)
    combos = [dict(zip(keys, c)) for c in itertools.product(*(DOMAINS[k] for k in keys))]
    reached = {r: 0 for r in range(1, len(ROWS) + 1)}
    masked = {r: [] for r in range(1, len(ROWS) + 1)}
    for s in combos:
        matches = [r for r, (_, rule, _) in enumerate(ROWS, start=1) if rule(s)]
        reached[matches[0]] += 1
        for r in matches[1:]:
            masked[r].append((s, matches[0]))
    return combos, reached, masked


def _blocks(combos, keys):
    """Write a set of combinations as a short list of blocks, each a full product of per-input state sets.

    The set is split on the input with the fewest states first, and blocks that differ in one input
    only are then merged, so that inputs which do not matter show as 'any'."""
    if not combos:
        return []
    sets = {k: sorted({c[k] for c in combos}, key=DOMAINS[k].index) for k in keys}
    if math.prod(len(v) for v in sets.values()) == len(combos):
        return [sets]
    split = min((k for k in keys if len(sets[k]) > 1), key=lambda k: len(sets[k]))
    parts = [b for v in sets[split] for b in _blocks([c for c in combos if c[split] == v], keys)]
    return _merge(parts, keys)


def _merge(blocks, keys):
    """Merge pairs of blocks that are equal in every input but one, until no pair is left."""
    blocks = [dict(b) for b in blocks]
    merged = True
    while merged:
        merged = False
        for i, j in itertools.combinations(range(len(blocks)), 2):
            diff = [k for k in keys if blocks[i][k] != blocks[j][k]]
            if len(diff) == 1:
                k = diff[0]
                blocks[i][k] = sorted(set(blocks[i][k]) | set(blocks[j][k]), key=DOMAINS[k].index)
                del blocks[j]
                merged = True
                break
    return blocks


def _show_block(block):
    """One block as 'input in {states}' for inputs that are restricted, 'any' for the rest."""
    parts = [f"{k}={'|'.join(v)}" for k, v in block.items() if len(v) < len(DOMAINS[k])]
    return ', '.join(parts) or 'any'


def main(full=False):
    """Print the enumeration and stop with an error if a row cannot be reached."""
    combos, reached, masked = enumerate_table()
    keys = list(DOMAINS)
    print(f'{len(combos):,} combinations of states ({" x ".join(str(len(v)) for v in DOMAINS.values())})')
    for r, (pattern, _, _) in enumerate(ROWS, start=1):
        print(f'\nRow {r}: {pattern}\n  reached by {reached[r]:,}; masked by a higher row in {len(masked[r]):,}')
        by_row = {}
        for s, first in masked[r]:
            by_row.setdefault(first, []).append(s)
        for first, group in sorted(by_row.items()):
            print(f'  masked by row {first} in {len(group):,}:')
            for block in _blocks(group, keys):
                print(f'    {_show_block(block)}')
            if full:
                for s in group:
                    print('      ' + ', '.join(f'{k}={s[k]}' for k in keys))
    unreachable = [r for r, n in reached.items() if n == 0]
    assert not unreachable, f'rows never reached: {unreachable}'
    print('\nEvery row is reachable.')


if __name__ == '__main__':
    main(full='--full' in sys.argv)
