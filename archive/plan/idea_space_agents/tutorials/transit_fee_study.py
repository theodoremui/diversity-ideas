"""The transit-fee study in miniature: every toy number used in the tutorial, the guide and the slides.

    python3 plan/idea_space_agents/tutorials/transit_fee_study.py            # print all steps
    python3 plan/idea_space_agents/tutorials/transit_fee_study.py 2 3        # print only steps 2 and 3
    python3 plan/idea_space_agents/tutorials/transit_fee_study.py --check    # compare with expected_output.txt

It needs only Python 3.9 or later. It reads no newspaper text, loads no model and uses no network.

What is invented here: the six articles, their vectors, the cosine scores in step 2, the period mixes and the
results table. What is SCRIPTED: every agent answer. `scripted_agent` looks answers up in a table, so this file
shows how records are passed on and scored, and says nothing about how well any model performs. To use a real
local model, replace `scripted_agent` with a function that takes the same arguments and returns the same record.
"""
import json
import math
import random
import re
import sys
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
QUESTION = 'Should every student pay the transit fee?'
OUT, STEP_LINES = {}, []          # OUT collects the numbers that the pages reuse


def say(text=''):
    STEP_LINES.append(text)


# ---------------------------------------------------------------- fixtures (invented)
QUOTE = '“Reject the fee. Walkers would pay for nothing.” The senator’s line drew applause on Monday.'
ANSWER = 'I disagree about walkers. I would vote yes because students without cash for each ride could reach night shifts.'
A_COMMON = {
    1: 'On Thursday the senate votes on whether every student should pay a $40 transit fee.',
    3: 'The money would run a bus every ten minutes until 2 a.m.',
    4: 'Every student would pay the transit fee with tuition each fall.',
    5: 'I walk to class most mornings, and the trip takes eleven minutes.',
    7: 'My roommate cleans offices downtown and gets home after one.',
    8: 'The shelter on Elm Street has no light, and no student fee has ever paid for one.',
    9: 'The senate will count the ballots on Thursday night.',
}
ARTICLES = {
    'A': {**A_COMMON, 2: QUOTE, 6: ANSWER},
    'B': {1: 'Parking at North Lot filled by 8 a.m. every day last week.',
          2: 'The transit fee would put every student on a bus pass.',
          3: 'I support the fee because fewer cars will clog campus.',
          4: 'The vote is on Thursday.'},
    'C': {1: 'The transit fee reaches the student senate on Thursday.',
          2: 'The fee earns my yes. A student with an empty wallet could still get to a late shift.',
          3: 'The ballot has one question.'},
    'F': {1: 'On Thursday the senate decides whether every student should pay a transit fee.',
          2: 'I would vote no. Students who walk to class would pay for rides they never take.',
          3: 'Daily riders already buy passes.'},
    'G': {1: 'The transit fee vote has split my hall.',
          2: '“It is only fair that riders pay for rides,” reads the note on our kitchen door.',
          3: 'I have read that note every morning this week.',
          4: 'Thursday will settle it.'},
    'K': {1: 'The library should stay open past midnight.',
          2: 'I finish lab at ten and have nowhere quiet to study.',
          3: 'One more shift at the desk would fix that.'},
}
# Two variants of A, used only in step 3.
VARIANTS = {
    'A': ARTICLES['A'],
    'A-early': {**A_COMMON, 2: ANSWER.replace('I disagree about walkers. ', ''), 6: QUOTE},
    'A-missing': {**A_COMMON, 2: QUOTE},                      # paragraph 6 is unavailable to every reader
}
VARIANTS = {k: dict(sorted(v.items())) for k, v in VARIANTS.items()}
ARTICLES['A'] = VARIANTS['A']
SPEAKER = {('A', 2): 'senator', ('A', 6): 'writer', ('A-early', 2): 'writer', ('A-early', 6): 'senator',
           ('A-missing', 2): 'senator', ('B', 3): 'writer'}

# Reference labels, known because we wrote the articles.  '+' supports the fee, '-' opposes it.
TRUTH = {'A': ('+', 'access'), 'B': ('+', 'congestion'), 'C': ('+', 'access'),
         'F': ('-', 'walkers'), 'G': ('unclear', None), 'K': ('other question', None)}

VEC3 = {'A': (2, 2, 1), 'B': (6, 3, -2), 'C': (8, 1, 4), 'F': (1, 2, 2), 'G': (4, 8, -1), 'K': (-2, 2, 1)}
HIDDEN = {'A': (3, 0, 0), 'B': (7, 0, 0), 'C': (9, 0, 0), 'F': (0, 3, 0), 'G': (0, 0, 9), 'K': (0, 0, 3)}
VEC6 = {k: VEC3[k] + HIDDEN[k] for k in VEC3}


# ---------------------------------------------------------------- step 1: geometry
def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def unit(v):
    size = math.sqrt(dot(v, v))
    if size == 0:
        raise ValueError('a zero vector has no direction; record it as missing')
    return tuple(x / size for x in v)


def cosine_distance(a, b):
    return 1 - dot(unit(a), unit(b))


def mean_pairwise(vectors):
    pairs = list(combinations(vectors, 2))
    if not pairs:
        raise ValueError('fewer than two articles: dispersion is undefined, not zero')
    return sum(cosine_distance(a, b) for a, b in pairs) / len(pairs)


def step1():
    """Mean pairwise cosine distance"""
    d3 = {a + b: cosine_distance(VEC3[a], VEC3[b]) for a, b in combinations('ABCFGK', 2)}
    d6 = {a + b: cosine_distance(VEC6[a], VEC6[b]) for a, b in combinations('ABCFGK', 2)}
    say('Invented article vectors and their lengths')
    for k, v in VEC3.items():
        say(f'  {k}  {str(v):<12} length {math.sqrt(dot(v, v)):.0f}   unit ({", ".join(f"{x:.3f}" for x in unit(v))})')
    say('Cosine distance d = 1 - cos, articles A, B, C, F')
    for p in ['AF', 'AC', 'AB', 'BC', 'CF', 'BF']:
        say(f'  {p}  {d3[p]:.3f}')
    D = mean_pairwise([VEC3[k] for k in 'ABCF'])
    say(f'Mean over the {math.comb(4, 2)} unordered pairs of A, B, C, F: {D:.3f}')
    opp, same = [d3[p] for p in ('AF', 'BF', 'CF')], [d3[p] for p in ('AB', 'AC', 'BC')]
    auroc = sum(o > s for o in opp for s in same) / 9
    say(f'Ranking pairs by distance, chance that an opposite pair is farther than a same-stance pair (AUROC): {auroc:.3f}')
    say('The same articles with three more coordinates, then projected back to three')
    say(f'  six dimensions    A-B {d6["AB"]:.3f}   A-F {d6["AF"]:.3f}   nearer to A of these two: B')
    say(f'  three dimensions  A-B {d3["AB"]:.3f}   A-F {d3["AF"]:.3f}   nearer to A of these two: F')
    OUT['geometry'] = {'d3': d3, 'd6': d6, 'D': D, 'auroc': auroc, 'vec3': VEC3, 'vec6': VEC6}


# ---------------------------------------------------------------- step 2: retrieval
STOP = {'the', 'a', 'on', 'of', 'to', 'and', 'should', 'would', 'whether', 'for', 'with'}
# Hand-set stand-ins for an encoder's question-to-paragraph cosines (invented).
COSINE_BY_TEXT = {A_COMMON[1]: .82, QUOTE: .74, A_COMMON[3]: .61, A_COMMON[4]: .79, A_COMMON[5]: .35,
                  ANSWER: .52, VARIANTS['A-early'][2]: .52, A_COMMON[7]: .22, A_COMMON[8]: .55, A_COMMON[9]: .58}


def words(text):
    return [w[:-1] if w.endswith('s') and len(w) > 3 else w
            for w in re.findall(r'[a-z]+', text.lower()) if w not in STOP]


def bm25(question, paragraphs, k1=1.2, b=0.75):
    docs = {i: words(t) for i, t in paragraphs.items()}
    mean_len = sum(map(len, docs.values())) / len(docs)
    scores = dict.fromkeys(docs, 0.0)
    for q in set(words(question)):
        df = sum(q in d for d in docs.values())
        idf = math.log(1 + (len(docs) - df + .5) / (df + .5))
        for i, d in docs.items():
            tf = d.count(q)
            scores[i] += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * len(d) / mean_len))
    return scores


def ranks(scores):
    """Rank 1 is best. Ties go to the earlier paragraph."""
    order = sorted(scores, key=lambda i: (-scores[i], i))
    return {i: r for r, i in enumerate(order, 1)}


def fuse(paragraphs):
    lex = ranks({i: round(s, 9) for i, s in bm25(QUESTION, paragraphs).items()})
    sem = ranks({i: COSINE_BY_TEXT[t] for i, t in paragraphs.items()})
    return lex, sem, {i: 1 / lex[i] + 1 / sem[i] for i in paragraphs}


def packets(name):
    """Paragraph numbers in the first read, the fixed expansion and the targeted lookup for one version of A."""
    text = VARIANTS[name]
    lex, sem, score = fuse(text)
    by_score = sorted(text, key=lambda i: (-score[i], i))
    first = [min(text), max(text)]
    first += [i for i in by_score if i not in first][:2]
    quote = next(i for i, t in text.items() if t == QUOTE)
    # Fixed expansion: the paragraph after the quotation, then the next-best unseen one. The question is unchanged.
    fixed = [next(i for i in text if i > quote and i not in first)]
    fixed += [i for i in by_score if i not in first + fixed][:1]
    # Targeted lookup: "walkers" after the quotation; if empty, the writer's own vote before it; then a neighbour.
    log = []
    hits = [i for i in text if i > quote and i not in first and 'walkers' in text[i].lower()]
    log.append(f'search after ¶{quote} for "walkers": ' + (f'¶{hits[0]}' if hits else 'no result'))
    if not hits:
        hits = [i for i in text if i < quote and i not in first and re.search(r'\bI would vote\b', text[i])]
        log.append(f'search before ¶{quote} for "I would vote": ' + (f'¶{hits[0]}' if hits else 'no result'))
    seek = hits[:1]
    anchor = seek[0] if seek else quote
    seek += [i for i in text if i > anchor and i not in first + seek][:2 - len(seek)]
    log.append('neighbouring paragraphs fill the remaining slots: ' + ', '.join(f'¶{i}' for i in seek if i not in hits))
    return {'first': sorted(first), 'fixed': sorted(fixed), 'adaptive': sorted(seek), 'log': log,
            'lex': lex, 'sem': sem, 'score': score}


def step2():
    """Reciprocal rank fusion, fixed retrieval and adaptive retrieval"""
    p = packets('A')
    say('Article A, question: ' + QUESTION)
    say('  ¶   lexical rank   cosine (invented)   cosine rank   1/lex + 1/cos')
    for i, t in VARIANTS['A'].items():
        say(f'  {i}        {p["lex"][i]}             {COSINE_BY_TEXT[t]:.2f}              {p["sem"][i]}            {p["score"][i]:.3f}')
    OUT['packets'] = {}
    for name in VARIANTS:
        p = packets(name)
        OUT['packets'][name] = p
        say(f'{name}: first read ¶{p["first"]}  fixed expansion adds ¶{p["fixed"]}  targeted lookup adds ¶{p["adaptive"]}')
        for line in p['log']:
            say('    ' + line)


# ---------------------------------------------------------------- step 3: scripted agents and records
def record(stance, reason, owner, adopts, status):
    return {'stance': stance, 'reason': reason, 'speaker': owner, 'adoption span': adopts, 'status': status}


WRONG = record('-', 'walkers', 'writer (assumed)', None, 'answered')
OPEN = record('unresolved', None, 'not established', None, 'abstained')


def right(paragraph):
    return record('+', 'access', 'writer', f'A¶{paragraph}', 'answered')


# SCRIPTED. One list entry per vote. The key is (version of A, arm).
SCRIPT = {
    ('A', 'S0'): [WRONG], ('A', 'T0'): [OPEN], ('A', 'V0'): [WRONG, WRONG, OPEN],
    ('A', 'S1'): [right(6)], ('A', 'T1'): [right(6)], ('A', 'V1'): [right(6)] * 3, ('A', 'Full'): [right(6)],
    ('A-early', 'S0'): [WRONG], ('A-early', 'T0'): [OPEN], ('A-early', 'V0'): [WRONG, WRONG, OPEN],
    ('A-early', 'S1'): [WRONG], ('A-early', 'T1'): [right(2)], ('A-early', 'V1'): [right(2), WRONG, right(2)],
    ('A-early', 'Full'): [right(2)],
    ('A-missing', 'S0'): [WRONG], ('A-missing', 'T0'): [OPEN], ('A-missing', 'V0'): [WRONG, WRONG, OPEN],
    ('A-missing', 'S1'): [OPEN], ('A-missing', 'T1'): [OPEN], ('A-missing', 'V1'): [OPEN, OPEN, WRONG],
    ('A-missing', 'Full'): [OPEN],
}


def scripted_agent(version, arm, visible, draw=0):
    """Stands in for a local model. `visible` is what a real reader would receive as its prompt evidence."""
    answer = SCRIPT[version, arm][draw]
    cited = answer['adoption span']
    if cited and int(cited.split('¶')[1]) not in visible:
        raise ValueError(f'{arm} cites {cited}, which was not in its packet')
    return answer


def majority(votes):
    if len(votes) == 1:
        return votes[0]
    for v in votes:
        if votes.count(v) >= 2:
            return v
    return OPEN


def adoption_rule(paragraphs):
    """The rule-based shortcut: copy the first sentence that states a vote in the template's words."""
    for i, t in paragraphs.items():
        m = re.search(r'\bI (?:would vote (yes|no)|(support|oppose) the fee) because ([^.]+)', t)
        if m:
            return ('+' if (m[1] == 'yes' or m[2] == 'support') else '-'), f'¶{i}'
    return 'no match', None


def pair_result(a, b=('+', 'congestion')):
    if a['stance'] not in '+-':
        return 'unresolved'
    if a['stance'] != b[0]:
        return 'opposite stance'
    return 'same stance, same reason' if a['reason'] == b[1] else 'same stance, different reasons'


# S: single agent with private revision. T: lead reader and independent verifier. V: independent replay, majority vote.
# 0: fixed retrieval. 1: adaptive retrieval. Full: single agent, complete articles.
ARMS = ['S0', 'T0', 'V0', 'S1', 'T1', 'V1', 'Full']


def step3():
    """Evidence records for the pair (A, B) under seven workflows [scripted agent outputs]"""
    provisional = record('-', 'walkers', 'not established', None, 'provisional')
    OUT['trace'] = {'provisional': provisional, 'final': {}, 'pair': {}}
    OUT['texts'] = {'A versions': VARIANTS, 'B': ARTICLES['B'], 'truth': TRUTH,
                    'speaker': {f'{k}|{i}': who for (k, i), who in SPEAKER.items()}}
    OUT['votes'] = {f'{k}|{arm}': v for (k, arm), v in SCRIPT.items()}
    say(f'Provisional record after the first read (all versions): {json.dumps(provisional, ensure_ascii=False)}')
    say('Article B is read the same way by every arm: supports the fee, reason congestion, adoption span B¶3.')
    for name, text in VARIANTS.items():
        p = packets(name)
        target = 'unresolved' if name == 'A-missing' else 'same stance, different reasons'
        say(f'{name}: correct outcome for the pair is "{target}"')
        for arm in ARMS:
            seen = sorted(text) if arm == 'Full' else sorted(p['first'] + p['fixed' if arm.endswith('0') else 'adaptive'])
            draws = 3 if arm[0] == 'V' else 1
            final = majority([scripted_agent(name, arm, seen, k) for k in range(draws)])
            result = pair_result(final)
            OUT['trace']['final'][f'{name}|{arm}'] = final
            OUT['trace']['pair'][f'{name}|{arm}'] = result
            say(f'  {arm:<5} saw ¶{seen!s:<28} A: {final["stance"]:<11}{str(final["reason"]):<9} pair: {result:<32}'
                f'{"correct" if result == target else "not correct"}')
        say(f'  rule  adoption-sentence extractor: {adoption_rule(text)}')
    acc = {'S0': .60, 'T0': .62, 'S1': .80, 'T1': .84}                       # invented accuracies
    OUT['factorial'] = {**acc, 'action': acc['T1'] - acc['T0'], 'coordination': acc['T1'] - acc['S1'],
                        'interaction': (acc['T1'] - acc['S1']) - (acc['T0'] - acc['S0'])}
    f = OUT['factorial']
    say(f'Factorial contrasts for invented accuracies {acc}: action T1-T0 = {f["action"]:.2f}, '
        f'coordination T1-S1 = {f["coordination"]:.2f}, interaction = {f["interaction"]:.2f}')
    say(f'The rule on article C, which says "The fee earns my yes": {adoption_rule(ARTICLES["C"])}')


# ---------------------------------------------------------------- step 4: from labels to R and S
def measures(labels):
    """Counts for one toy year and one question. R: share of same-answer pairs whose reasons differ. S: share of pairs with opposite stance."""
    eligible = distinct = definite = opposite = unresolved = 0
    for a, b in combinations(sorted(labels), 2):
        (sa, ra), (sb, rb) = labels[a], labels[b]
        if 'abstain' in (sa, sb):
            unresolved += 1
            continue
        if sa not in '+-' or sb not in '+-':
            continue
        definite += 1
        opposite += sa != sb
        if sa == sb:
            eligible += 1
            distinct += ra != rb
    return {'Y': distinct, 'E': eligible, 'R': distinct / eligible if eligible else None,
            'opposite': opposite, 'definite': definite, 'S': opposite / definite if definite else None,
            'unresolved': unresolved}


def step4():
    """Effect of one misattribution on R and S*"""
    four = {k: TRUTH[k] for k in 'ABCF'}
    cases = {'correct': four, 'A misattributed': {**four, 'A': ('-', 'walkers')}, 'abstain on A': {**four, 'A': ('abstain', None)}}
    OUT['pairs'] = {}
    for name, labels in cases.items():
        m = measures(labels)
        OUT['pairs'][name] = m
        say(f'  {name:<16} R = {m["Y"]}/{m["E"]} = {m["R"]:.3f}   S* = {m["opposite"]}/{m["definite"]} = {m["S"]:.3f}   unresolved pairs {m["unresolved"]}')
    say('  A misattributed, by side: for 1/1 (B-C), against 0/1 (A-F). Pairs A-B and A-C left the denominator and A-F entered it.')
    say('The misattribution affects 3 of 6 pairs (A-B, A-C, A-F), because A sits in n - 1 = 3 pairs.')
    first, second = ('access', 'congestion'), ('access', 'congestion')
    differ = sum(x != y for x in first for y in second) / 4
    say(f'  two articles that both list access and congestion: share of reason comparisons that differ {differ:.2f}, no shared reason: '
        f'{"yes" if not set(first) & set(second) else "no"}')
    # Majority swap: S cannot see it.
    a, b = [{str(i): ('+' if i < k else '-', str(i)) for i in range(4)} for k in (3, 1)]
    say(f'  three for and one against: S* = {measures(a)["S"]:.3f};  one for and three against: S* = {measures(b)["S"]:.3f}')


# ---------------------------------------------------------------- step 5: weighting a probability sample
# Invented block of two years: 5 articles (10 pairs) and 4 articles (6 pairs).  B = 2.
STRATA = {'H': (8, 4), 'L': (8, 2)}                            # pairs in the stratum, pairs drawn
DRAWN = [('p1', 'H', 1, 1, 1), ('p2', 'H', 1, 1, 0), ('p3', 'H', 2, 1, 0), ('p4', 'H', 2, 0, 0),
         ('p5', 'L', 1, 1, 1), ('p6', 'L', 2, 0, 0)]           # id, stratum, year, E, Y


def step5():
    """Horvitz-Thompson totals and the ratio estimator"""
    a = {1: 1 / (2 * math.comb(5, 2)), 2: 1 / (2 * math.comb(4, 2))}
    rows, top, bottom = [], 0, 0
    say('  pair  stratum  year   a_p      pi_p    a_p/pi_p   E   Y')
    for pid, k, year, E, Y in DRAWN:
        pi = STRATA[k][1] / STRATA[k][0]
        w = a[year] / pi
        top += w * E * Y
        bottom += w * E
        rows.append({'id': pid, 'k': k, 'year': year, 'a': a[year], 'pi': pi, 'w': w, 'E': E, 'Y': Y})
        say(f'  {pid}       {k}      {year}   {a[year]:.4f}    {pi:.2f}    {w:.4f}     {E}   {Y if E else "-"}')
    e = sum(r['E'] for r in rows)
    y = sum(r['E'] * r['Y'] for r in rows)
    say(f'  weighted numerator {top:.4f}, weighted denominator {bottom:.4f}, R = {top / bottom:.3f}')
    say(f'  unweighted {y}/{e} = {y / e:.3f};  weighted numerator over a raw count {top:.4f}/{e} = {top / e:.3f} (meaningless)')
    OUT['sample'] = {'rows': rows, 'num': top, 'den': bottom, 'R': top / bottom, 'raw': y / e, 'bad': top / e}


# ---------------------------------------------------------------- step 6: fixed question weights
CELLS = {'transit fee, for': (.25, (.06, .60), (.02, .50)), 'transit fee, against': (.25, (.02, .40), (.06, .40)),
         'library hours, for': (.50, (.02, .50), (.02, .50))}  # w_j, early (mass, R), late (mass, R)


def step6():
    """Pooled and directly standardized R"""
    def pooled(k):
        return sum(c[k][0] * c[k][1] for c in CELLS.values()) / sum(c[k][0] for c in CELLS.values())
    star = [sum(c[0] * c[k][1] for c in CELLS.values()) for k in (1, 2)]
    for name, (w, e, l) in CELLS.items():
        say(f'  {name:<22} weight {w:.2f}   early mass {e[0]:.2f}, R {e[1]:.2f}   late mass {l[0]:.2f}, R {l[1]:.2f}')
    say(f'  pooled        {pooled(1):.3f} -> {pooled(2):.3f}   change {pooled(2) - pooled(1):+.3f}')
    say(f'  standardized  {star[0]:.3f} -> {star[1]:.3f}   change {star[1] - star[0]:+.3f}')
    OUT['standard'] = {'pooled': [pooled(1), pooled(2)], 'star': star}


# ---------------------------------------------------------------- step 7: raw distance and issue mix
def mix(cross, m_same, m_cross):
    """cross, m_same and m_cross are (early, late) tuples."""
    D = [cross[b] * m_cross[b] + (1 - cross[b]) * m_same[b] for b in (0, 1)]
    mean_cross = sum(cross) / 2
    star = [mean_cross * m_cross[b] + (1 - mean_cross) * m_same[b] for b in (0, 1)]
    dp = cross[1] - cross[0]
    from_mix = dp * sum(m_cross) / 2 - dp * sum(m_same) / 2
    within = mean_cross * (m_cross[1] - m_cross[0]) + (1 - mean_cross) * (m_same[1] - m_same[0])
    return {'D': D, 'star': star, 'mix': from_mix, 'within': within}


def step7():
    """Composition effect and rate effect (Kitagawa decomposition)"""
    cases = {'mix only': ((.60, .30), (.50, .50), (.80, .80)), 'distance only': ((.45, .45), (.50, .40), (.80, .80)),
             'both': ((.60, .30), (.50, .40), (.80, .80))}
    OUT['mix'] = {}
    for name, args in cases.items():
        r = mix(*args)
        OUT['mix'][name] = r
        say(f'  {name:<14} raw {r["D"][0]:.3f} -> {r["D"][1]:.3f}   fixed mix {r["star"][0]:.3f} -> {r["star"][1]:.3f}   '
            f'change {r["D"][1] - r["D"][0]:+.3f} = mix {r["mix"]:+.3f} + within {r["within"]:+.3f}')
    for n in ((4, 2), (5, 1)):
        same = sum(math.comb(k, 2) for k in n)
        say(f'  {n[0]} transit and {n[1]} library articles: {same} same-issue pairs of {math.comb(6, 2)}, cross share {1 - same / 15:.3f}')


# ---------------------------------------------------------------- step 8: known periods, faulty readers
def period(quote_share, distinct, misread=0.0, abstain=0.0, abstain_on='all', always_same=False, pairs=600):
    """Expected counts for one period of 600 pairs: a third for/for, a third against/against, a third opposite.

    `quote_share` of the pairs that contain a supporting article have a quoted objection in it. On those pairs the reader
    misreads the supporter as an opponent with probability `misread`, or abstains with probability `abstain`.
    A misread for/for pair becomes opposite. A misread opposite pair becomes against/against with the same reason,
    as in A-F. `abstain_on='distinct'` limits abstention to for/for pairs whose reasons differ.
    """
    third = pairs / 3
    moved = quote_share * misread
    gone = {k: quote_share * abstain if abstain_on == 'all' or k == 'ff_distinct' else 0 for k in ('ff_distinct', 'ff_same', 'opp')}
    ffd, ffs = third * distinct, third * (1 - distinct)
    for_y = ffd * (1 - moved - gone['ff_distinct'])
    for_e = for_y + ffs * (1 - moved - gone['ff_same'])
    ag_y = third * distinct
    ag_e = third + third * moved
    unresolved = ffd * gone['ff_distinct'] + ffs * gone['ff_same'] + third * gone['opp']
    if always_same:
        for_y = ag_y = 0
    Y, E = for_y + ag_y, for_e + ag_e
    return {'Y': Y, 'E': E, 'R': Y / E, 'R_for': for_y / for_e, 'R_against': ag_y / ag_e,
            'R_star': (for_y / for_e + ag_y / ag_e) / 2, 'unresolved': unresolved,
            'low': Y / (E + unresolved), 'high': (Y + unresolved) / (E + unresolved), 'E_for': for_e, 'E_against': ag_e,
            'Y_for': for_y, 'Y_against': ag_y}


READERS = {'perfect': {}, 'misattributes half': {'misread': .5}, 'always same': {'always_same': True},
           'abstains, non-differential': {'abstain': .5},
           'abstains, differential': {'abstain': .5, 'abstain_on': 'distinct'}}
WORLDS = {'no true change': ((.2, .5), (.8, .5), 0.0), 'true change -.10': ((.5, .5), (.5, .4), -.10)}


def step8():
    """Synthetic trend recovery under misclassification and abstention"""
    OUT['synthetic'] = {}
    for world, (early, late, target) in WORLDS.items():
        say(f'{world}: quote share {early[0]:.1f} -> {late[0]:.1f}, true distinct share {early[1]:.1f} -> {late[1]:.1f}')
        for name, kw in READERS.items():
            e, l = period(*early, **kw), period(*late, **kw)
            OUT['synthetic'][f'{world}|{name}'] = [e, l]
            say(f'  {name:<32} {e["Y"]:.0f}/{e["E"]:.0f} -> {l["Y"]:.0f}/{l["E"]:.0f}   pooled dR {l["R"] - e["R"]:+.3f}   '
                f'standardized dR* {l["R_star"] - e["R_star"]:+.3f}   error {abs(l["R"] - e["R"] - target):.3f}   unresolved {e["unresolved"]:.0f} -> {l["unresolved"]:.0f}')
    e, l = OUT['synthetic']['no true change|misattributes half']
    say(f'  inside the misattributing reader: against-against R {e["Y_against"]:.0f}/{e["E_against"]:.0f} = {e["R_against"]:.3f} -> '
        f'{l["Y_against"]:.0f}/{l["E_against"]:.0f} = {l["R_against"]:.3f}, for-for R {e["R_for"]:.3f} -> {l["R_for"]:.3f}')
    e, l = OUT['synthetic']['no true change|abstains, differential']
    say(f'  worst-case bounds, differential abstention: early [{e["low"]:.3f}, {e["high"]:.3f}], late [{l["low"]:.3f}, {l["high"]:.3f}]')


# ---------------------------------------------------------------- step 9: how much error reverses a trend
def step9():
    """Sensitivity to differential misclassification (the plan's worked illustration)"""
    # observed distinct, false merges, false splits, unresolved; 100 answered pairs per period
    early, late = (40, 2, 4, 5), (30, 14, 2, 10)
    fixed = [d + merges - splits for d, merges, splits, _ in (early, late)]
    say(f'  observed 40 -> 30 of 100, change {-.10:+.3f}')
    say(f'  corrected {fixed[0]} -> {fixed[1]} of 100, change {(fixed[1] - fixed[0]) / 100:+.3f}')
    lo = [fixed[0] / 105, fixed[1] / 110]
    hi = [(fixed[0] + 5) / 105, (fixed[1] + 10) / 110]
    say(f'  with unresolved pairs: early [{fixed[0]}, {fixed[0] + 5}]/105, late [{fixed[1]}, {fixed[1] + 10}]/110')
    say(f'  change between {lo[1] - hi[0]:+.3f} and {hi[1] - lo[0]:+.3f}')
    OUT['reversal'] = {'corrected': fixed, 'low': lo[1] - hi[0], 'high': hi[1] - lo[0]}


# ---------------------------------------------------------------- step 10: a simulated results table
FAMILIES = range(24)
CLASSES = ['same', 'distinct', 'opposite']
DEFAULT_ERROR = {'same': 'opposite', 'distinct': 'opposite', 'opposite': 'same'}      # what misreading a quote produces
# INVENTED. For each method: errors on the 72 challenge pairs as {class: {family: outcome or None for the default}}.
U = 'abstain'
CHALLENGE = {
    'Full': {'same': {3: None, 11: None, 16: None, 20: U, 6: None}, 'distinct': {3: None, 11: None, 16: None, 20: U, 6: None, 9: 'same'},
             'opposite': {3: None, 11: None, 16: None, 20: U, 9: None}},
    'S1': {'same': {16: None, 20: U, 3: None}, 'distinct': {16: None, 20: U, 3: None, 11: None, 9: 'same'},
           'opposite': {16: None, 20: U, 11: None, 9: None}},
    'T1': {'same': {16: None, 20: U, 14: None}, 'distinct': {16: None, 20: U, 14: None, 5: None, 22: U},
           'opposite': {16: None, 20: U, 14: None, 22: None}},
    'T1 strict': {'same': {16: None, 20: U, 3: U, 11: U},
                    'distinct': {f: U for f in (20, 16, 3, 11, 14, 22, 9, 6, 1, 7, 12, 18)},
                    'opposite': {16: None, 20: U, 3: U, 11: U, 14: U, 22: U, 9: U, 6: U, 1: U}},
}
PLAIN = {'Full': {'distinct': {16: 'same'}}, 'S1': {'distinct': {16: 'same'}}, 'T1': {'distinct': {16: 'same'}},
         'T1 strict': {'distinct': {16: U, 20: U}}}
SECONDS = {'Full': 32, 'S1': 29, 'T1': 31, 'T1 strict': 31}       # invented device-seconds per pair


def outcome(errors, cls, family):
    e = errors.get(cls, {})
    return cls if family not in e else (e[family] or DEFAULT_ERROR[cls])


def reweighted(name, quote_share, distinct):
    """The plan's artificial period: mix the same outputs by class and by plain or challenge version."""
    share = {'same': (2 / 3) * (1 - distinct), 'distinct': (2 / 3) * distinct, 'opposite': 1 / 3}
    mass = dict.fromkeys(CLASSES + [U], 0.0)
    for cls in CLASSES:
        for errors, part in ((PLAIN[name], 1 - quote_share), (CHALLENGE[name], quote_share)):
            for f in FAMILIES:
                mass[outcome(errors, cls, f)] += share[cls] * part / 24
    return mass['distinct'] / (mass['distinct'] + mass['same']), mass[U]


def family_scores(name):
    return [sum(outcome(CHALLENGE[name], c, f) == c for c in CLASSES) for f in FAMILIES]


def bootstrap(diffs, size, draws=4000, seed=2026):
    rng = random.Random(seed)
    means = sorted(sum(rng.choice(diffs) for _ in diffs) / len(diffs) / size for _ in range(draws))
    return means[int(.025 * draws)], means[int(.975 * draws) - 1]


def step10():
    """A simulated results table [invented outcomes]"""
    say('  method       supported acc.  coverage    selective acc.   null error   shift error   s/pair   correct per device-hour')
    OUT['table'] = {}
    for name in CHALLENGE:
        res = [(c, outcome(CHALLENGE[name], c, f)) for c in CLASSES for f in FAMILIES]
        good = sum(c == o for c, o in res)
        answered = sum(o != U for _, o in res)
        (r1, u1), (r2, u2) = reweighted(name, .2, .5), reweighted(name, .8, .5)
        (r3, _), (r4, _) = reweighted(name, .5, .5), reweighted(name, .5, .4)
        row = {'correct': good, 'answered': answered, 'acc': good / 72, 'cov': answered / 72, 'acc_answered': good / answered,
               'drift': r2 - r1, 'drift_err': abs(r2 - r1), 'change': r4 - r3, 'change_err': abs(r4 - r3 + .10),
               'unresolved': [u1, u2], 'sec': SECONDS[name], 'per_hour': good / (72 * SECONDS[name] / 3600)}
        OUT['table'][name] = row
        say(f'  {name:<11}  {good} ({row["acc"]:.3f})  {answered} ({row["cov"]:.3f})      {row["acc_answered"]:.3f}          '
            f'{row["drift_err"]:.3f}         {row["change_err"]:.3f}        {row["sec"]}       {row["per_hour"]:.0f}')
    OUT['bootstrap'] = {}
    for other in ('Full', 'S1'):
        t, o = family_scores('T1'), family_scores(other)
        diffs = [x - y for x, y in zip(t, o)]
        lo, hi = bootstrap(diffs, 3)
        flat = [int(outcome(CHALLENGE['T1'], c, f) == c) - int(outcome(CHALLENGE[other], c, f) == c) for c in CLASSES for f in FAMILIES]
        lo2, hi2 = bootstrap(flat * 2, 1)
        OUT['bootstrap'][other] = {'diff': sum(diffs) / 72, 'family': [lo, hi], 'variants': [lo2, hi2]}
        say(f'  T1 - {other:<5} {sum(diffs) / 72:+.3f}   resampling 24 families [{lo:+.3f}, {hi:+.3f}]   '
            f'copying each pair and resampling 144 rows [{lo2:+.3f}, {hi2:+.3f}]')


# ---------------------------------------------------------------- step 11: good and bad advice
# INVENTED counts out of 72 records per condition: accepted, accepted with evidence, exact repairs.
VERDICT = {('valid', 'supported'): (68, 66, 0), ('valid', 'contradicted'): (50, 48, 0),
           ('corrupted', 'supported'): (34, 0, 26), ('corrupted', 'contradicted'): (12, 0, 44)}


def step11():
    """Verification under randomized peer verdicts [invented counts]"""
    for (rec, adv), (acc, ok, fix) in VERDICT.items():
        say(f'  {rec:<10} record, peer verdict {adv:<13} accepted {acc}/72   correct acceptance {ok}   exact repair {fix}')
    pull = {r: (VERDICT[r, 'supported'][0] - VERDICT[r, 'contradicted'][0]) / 72 for r in ('valid', 'corrupted')}
    accept = sum(v[1] for v in VERDICT.values()) / 144
    repair = sum(v[2] for v in VERDICT.values()) / 144
    say(f'  a positive verdict raises acceptance by {pull["valid"]:.3f} on valid and {pull["corrupted"]:.3f} on corrupted records')
    say(f'  score = (correct acceptance {accept:.3f} + exact repair {repair:.3f}) / 2 = {(accept + repair) / 2:.3f};  '
        f'always accept 0.500;  always reject 0.000')
    OUT['verdict'] = {'pull': pull, 'accept': accept, 'repair': repair, 'score': (accept + repair) / 2}
    # Paired ownership test: the claim under review is always "the writer agrees with the first speaker".
    policies = {'reads ownership': lambda first, peer: first, 'defends first speaker': lambda first, peer: True,
                'follows the peer': lambda first, peer: peer}
    for name, f in policies.items():
        hits = [f(first, peer) == first for first in (True, False) for peer in (True, False)]
        say(f'  ownership test, {name:<22} {sum(hits)}/4 trials right   family passes: {"yes" if all(hits) else "no"}')


# ---------------------------------------------------------------- step 12: uncertainty
def verdict_on_interval(lo, hi, band=.05):
    if lo > band or hi < -band:
        return 'larger than five points'
    if lo > -band and hi < band:
        return 'practically flat'
    return 'inconclusive at this threshold'


def step12():
    """Design effect, equivalence and compute"""
    p, n, m, rho = .75, 144, 6, .6
    naive = math.sqrt(p * (1 - p) / n)
    deff = 1 + (m - 1) * rho
    say(f'  accuracy {p} on {n} cases from 24 claim families: naive SE {naive:.4f}; intraclass correlation {rho} gives design '
        f'effect {deff:.0f}, SE {naive * math.sqrt(deff):.4f}, effective sample {n / deff:.0f}')
    for lo, hi in ((-.12, -.06), (-.09, -.02), (-.09, .07), (-.03, .02)):
        say(f'  interval [{lo:+.2f}, {hi:+.2f}]: {verdict_on_interval(lo, hi)}')
    say(f'  zero failures in 6 draws still allows a rate up to {1 - .05 ** (1 / 6):.3f} (one-sided 95%)')
    per_pair = 1 + 3 + 3 + .4 * (8 + 3)
    stages = [round((12 + 24 * 6) * per_pair), 72 * 4, 334 + 1021 + 1, round(84 * 3 * per_pair), 332]
    total = sum(stages)
    hours = (total * 2000 / 1000 + total * 350 / 40) / 3600
    say(f'  planned calls {" + ".join(map(str, stages))} = {total};  about {hours:.1f} device-hours at 1,000 prefill and 40 decode tokens/s')
    OUT['uncertainty'] = {'naive': naive, 'deff': deff, 'se': naive * math.sqrt(deff), 'calls': total, 'hours': hours, 'per_pair': per_pair}


STEPS = [step1, step2, step3, step4, step5, step6, step7, step8, step9, step10, step11, step12]


def run(chosen):
    STEP_LINES.clear()
    for i, step in enumerate(STEPS, 1):
        if not chosen or i in chosen:
            say(f'\n=== Step {i}. {step.__doc__}')
            step()
    return '\n'.join(STEP_LINES).strip() + '\n'


if __name__ == '__main__':
    args = sys.argv[1:]
    text = run({int(a) for a in args if a.isdigit()})
    if '--check' in args:
        same = text == (HERE / 'expected_output.txt').read_text(encoding='utf-8')
        print('OK: output matches expected_output.txt' if same else 'DIFFERENT from expected_output.txt')
        sys.exit(not same)
    if '--write' in args:                                      # for maintainers: refresh the reference files
        (HERE / 'expected_output.txt').write_text(text, encoding='utf-8')
        (HERE / 'source' / 'toy_numbers.json').write_text(json.dumps(OUT, ensure_ascii=False, indent=1), encoding='utf-8')
    print(text, end='')
