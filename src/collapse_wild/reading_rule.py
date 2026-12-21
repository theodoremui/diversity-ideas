"""The reading rule (experiments, Section 6): test states and the claim table, read top to bottom.

Each test ends in one of six states. `claim(states)` returns the first matching row of the table.
`enumerate_table()` lists every combination of states for the first stage, T1a, T1b, T2, T6 and the two
writer designs, and checks that each reaches exactly one row (the first match) and that every row is
reachable; the script is committed with the first freeze.
"""
import itertools

STATES = ('decline', 'rise', 'no_effect', 'gated', 'not_read', 'neither')

# Which states each input can take.
DOMAINS = {
    'first_stage': ('rise', 'no_rise'),
    'T1a': ('decline', 'rise', 'no_effect', 'gated', 'neither'),
    'T1b': ('decline', 'rise', 'no_effect', 'gated', 'neither'),
    'T2': ('holds', 'not', 'not_read'),
    'T6': ('decline', 'rise', 'no_effect', 'gated', 'neither'),
    'D2': ('decline', 'rise', 'no_effect', 'gated', 'neither'),
    # Design 3 decline counts as a writer-design decline only with both trimmed bounds below zero.
    'D3': ('decline_trimmed', 'decline_untrimmed_only', 'rise', 'no_effect', 'gated', 'neither'),
    # Design 1 status on each outcome is T1a / T1b; 'neither' covers "counts neither way".
}


def writer_decline(s):
    return s['D2'] == 'decline' or s['D3'] == 'decline_trimmed'


def writer_rise(s):
    return s['D2'] == 'rise' or s['D3'] == 'rise'


def opposite(s):
    """Two designs show effects in opposite directions on the same outcome (contribution: T1b, D2, D3;
    grounding: T1a only, since the writer designs test contribution)."""
    dec = s['T1b'] == 'decline' or writer_decline(s) or s['D3'] == 'decline_untrimmed_only'
    ris = s['T1b'] == 'rise' or writer_rise(s)
    return dec and ris


ROWS = [
    ('The first stage does not rise in opinion relative to news in the period of less search',
     lambda s: s['first_stage'] == 'no_rise',
     'No causal reading. All results, including T6, are reported as description'),
    ('Both outcomes are gated, or Design 1 counts neither way on both outcomes while neither a writer '
     'design nor T6 shows a decline',
     lambda s: (s['T1a'] == 'gated' and s['T1b'] == 'gated')
     or (s['T1a'] == 'neither' and s['T1b'] == 'neither' and not writer_decline(s) and s['T6'] != 'decline'),
     'No claim about content; the first stage, the calibrated shares and volume are reported as description'),
    ('Two designs show effects in opposite directions on the same outcome',
     opposite,
     'Conflicting evidence; no causal claim, and each design is reported with its failure mode'),
    ('T1b shows a rise',
     lambda s: s['T1b'] == 'rise',
     'Opinion columns put forward more new local content relative to news (not read as a gain in knowledge)'),
    ('T1a and T1b show declines, and a writer design shows a decline in contribution',
     lambda s: s['T1a'] == 'decline' and s['T1b'] == 'decline' and writer_decline(s),
     'AI use lowered the local content of opinion writing relative to news; the loss also appears among '
     'the same writers or among newcomers'),
    ('T1a and T1b show declines, and neither writer design does',
     lambda s: s['T1a'] == 'decline' and s['T1b'] == 'decline',
     'Opinion writing mentioned less of the record and added less to it, relative to news; may reflect '
     'who writes'),
    ('T1b shows a decline, T1a shows no effect or a rise, and T2 holds',
     lambda s: s['T1b'] == 'decline' and s['T1a'] in ('no_effect', 'rise') and s['T2'] == 'holds',
     'Recycling: contribution fell while grounding showed no decline, and grounding rose more than '
     'contribution from less to more search'),
    ('T1b shows a decline, and T1a shows no effect or a rise',
     lambda s: s['T1b'] == 'decline' and s['T1a'] in ('no_effect', 'rise'),
     'Opinion writing added less new local content relative to news, while grounding showed no decline'),
    ('T1b shows a decline',
     lambda s: s['T1b'] == 'decline',
     'Opinion writing added less new local content relative to news; grounding inconclusive'),
    ('T1a shows a decline, and T1b is gated',
     lambda s: s['T1a'] == 'decline' and s['T1b'] == 'gated',
     'Columns mentioned less of the published record; contribution could not be measured validly'),
    ('T1a shows a decline, and T1b shows no effect',
     lambda s: s['T1a'] == 'decline' and s['T1b'] == 'no_effect',
     'Columns mentioned less of the shared record, with no detectable change in new local content'),
    ('T1a shows a decline, and T1b counts neither way',
     lambda s: s['T1a'] == 'decline' and s['T1b'] == 'neither',
     'Loss of grounding; the change in contribution is inconclusive'),
    ('Design 1 shows no decline on either outcome, and a writer design shows a decline in contribution',
     lambda s: s['T1a'] != 'decline' and s['T1b'] != 'decline' and writer_decline(s),
     'Decline supported by the writer designs only; Design 1 is reported as description'),
    ('T6 shows a decline',
     lambda s: s['T6'] == 'decline',
     "Students' spoken local content thinned relative to faculty and staff; attributed to AI only tentatively"),
    ('T1a and T1b show no effect, no writer design shows a decline, and T6 shows no effect',
     lambda s: s['T1a'] == 'no_effect' and s['T1b'] == 'no_effect' and not writer_decline(s) and s['T6'] == 'no_effect',
     'No detectable loss, either in opinion writing relative to news or in spoken quotes'),
    ('T1a and T1b show no effect, no writer design shows a decline, and T6 counts neither way',
     lambda s: s['T1a'] == 'no_effect' and s['T1b'] == 'no_effect' and not writer_decline(s) and s['T6'] == 'neither',
     'No detectable loss specific to opinion writing; a change in what students know cannot be ruled out'),
    ('Anything else',
     lambda s: True,
     "Inconclusive, with each test's state reported"),
]


def claim(states):
    """Index and text of the first matching row."""
    for k, (pattern, rule, text) in enumerate(ROWS):
        if rule(states):
            return k, text
    raise AssertionError('no row matched')


def enumerate_table():
    """Every combination reaches exactly one row (the first match); report rows that are never reached."""
    keys = list(DOMAINS)
    hits = [0] * len(ROWS)
    n = 0
    for combo in itertools.product(*(DOMAINS[k] for k in keys)):
        s = dict(zip(keys, combo))
        k, _ = claim(s)
        hits[k] += 1
        n += 1
    unreachable = [ROWS[k][0] for k, h in enumerate(hits) if h == 0]
    return n, hits, unreachable


if __name__ == '__main__':
    n, hits, unreachable = enumerate_table()
    print(f'{n:,} combinations of states')
    for (pattern, _, _), h in zip(ROWS, hits):
        print(f'{h:>6}  {pattern}')
    print('unreachable rows:', unreachable or 'none')
