"""Static figures for the tutorial, the slides and the entry page. Numbers come from toy_numbers.json."""
import json
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
T = json.loads((HERE / 'toy_numbers.json').read_text(encoding='utf-8'))
ANNUAL = json.loads((HERE / 'annual_published.json').read_text(encoding='utf-8'))
INK, DIM, LINE, PANEL = '#f3f3f1', '#b4b8bf', '#3a3d44', '#0e1013'
BLUE, ORANGE, GREEN, PINK, YELLOW = '#63bdff', '#ffb14a', '#74e6a5', '#ff8fc0', '#f3e36b'


def attr(name, value):
    return f'{name}="{value}"' if value else ''


def t(x, y, s, size=14, fill=INK, anchor='start', weight=400):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{escape(str(s))}</text>'


def lines(x, y, rows, size=14, gap=19, **kw):
    return ''.join(t(x, y + i * gap, r, size, **kw) for i, r in enumerate(rows))


def box(x, y, w, h, stroke=LINE, fill=PANEL, dash='', r=8, sw=1.5):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {attr("stroke-dasharray", dash)}/>'


def line(x1, y1, x2, y2, stroke=DIM, w=1.6, dash='', arrow=False):
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{w}" '
            f'{attr("stroke-dasharray", dash)} {attr("marker-end", "url(#arr)" if arrow else "")}/>')


def curve(points, stroke, w=2, dash=''):
    return f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in points)}" fill="none" stroke="{stroke}" stroke-width="{w}" {attr("stroke-dasharray", dash)}/>'


def mark(x, y, kind, fill, r=6):
    if kind == 'circle':
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}"/>'
    if kind == 'square':
        return f'<rect x="{x - r:.1f}" y="{y - r:.1f}" width="{2 * r}" height="{2 * r}" fill="{fill}"/>'
    if kind == 'tri':
        return f'<path d="M{x:.1f} {y - r * 1.15:.1f}l{r * 1.1:.1f} {r * 2:.1f}h{-2.2 * r:.1f}z" fill="{fill}"/>'
    k = r * 1.3
    return f'<path d="M{x:.1f} {y - k:.1f}l{k:.1f} {k:.1f}l{-k:.1f} {k:.1f}l{-k:.1f} {-k:.1f}z" fill="#000" stroke="{fill}" stroke-width="2"/>'


def svg(w, h, body, label):
    return (f'<div class="figwrap" tabindex="0"><svg viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}" style="min-width:{min(w, 680)}px">'
            f'<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0 0L10 5L0 10z" fill="{DIM}"/></marker></defs>{body}</svg></div>')


def study_map():
    b = t(10, 40, 'One observation, followed upward', 16, weight=600) + t(10, 62, 'Each arrow changes the unit being counted.', 14, DIM)
    steps = [('Passage', 'A¶2, A¶6', 'who says what'), ('Column', 'A', 'answer and reason'), ('Column pair', 'A and B', 'same or different')]
    for i, (h, ex, what) in enumerate(steps):
        x = 10 + i * 178
        b += box(x, 96, 150, 92, BLUE) + t(x + 14, 122, h, 16, weight=600) + t(x + 14, 146, ex, 14, YELLOW) + t(x + 14, 170, what, 14, DIM)
        if i < 2:
            b += line(x + 150, 142, x + 176, 142, arrow=True)
    b += line(516, 142, 549, 72, arrow=True) + line(516, 142, 549, 218, arrow=True)
    b += box(552, 10, 338, 122, GREEN) + t(568, 34, 'Public benchmark', 16, GREEN, weight=600)
    b += lines(568, 57, ['Unit: claim family (24, then 112 more)', 'Evidence: existing human labels, and', 'speakers that a program assigned', 'Stops at: these templates and claims'])
    b += box(552, 158, 338, 122, ORANGE, dash='7 4') + t(568, 182, 'Campus analysis', 16, ORANGE, weight=600)
    b += lines(568, 205, ['Unit: year, then a five-year period', 'Evidence: agent output, archived text,', 'and inserts with a known outside author', 'Stops at: what a procedure reports'])
    b += lines(10, 222, ['The branches never merge into one number.', 'Benchmark error rates cannot correct campus trends', 'without assuming that errors transfer.'], 14, 21, fill=DIM)
    return svg(900, 290, b, 'Study map from passage to column to pair, branching into the public benchmark and the campus analysis')


def annual():
    b, x = '', lambda y: 70 + (y - 2010) * 50
    yy = lambda v: 300 - (v - .40) / .45 * 260
    for v in (.4, .5, .6, .7, .8):
        b += line(60, yy(v), 780, yy(v), LINE, 1) + t(50, yy(v) + 5, f'{v:.1f}', 14, DIM, 'end')
    for yr in range(2010, 2025, 2):
        b += t(x(yr), 324, yr, 14, DIM, 'middle')
    for name, col, kind, dash in (('stanford', BLUE, 'circle', ''), ('brown', ORANGE, 'square', '6 4')):
        pts = [(x(r[0]), yy(r[2])) for r in ANNUAL[name]]
        b += curve(pts, col, 2, dash) + ''.join(mark(a, c, kind, col, 4.5) for a, c in pts)
        for i in range(3):
            m = sum(r[2] for r in ANNUAL[name][5 * i:5 * i + 5]) / 5
            b += line(x(2010 + 5 * i) - 14, yy(m), x(2014 + 5 * i) + 14, yy(m), INK, 1.5, '2 3')
            b += t(x(2012 + 5 * i) + (20 if name == 'stanford' and i == 2 else 0), yy(m) + (-46 if name == 'stanford' else 32), f'block mean {m:.3f}', 14, INK, 'middle')
        b += t(784, pts[-1][1] + 5, name.capitalize(), 15, col, weight=600)
    return svg(860, 335, b, 'Published annual mean pairwise cosine distance for Stanford and Brown, 2010 to 2024, with five-year block means')


REL = {'AD': ('opposite answers', 'tri', ORANGE), 'AC': ('same answer, same reason', 'circle', BLUE), 'AB': ('same answer, different reasons', 'square', GREEN),
       'BC': ('same answer, different reasons', 'square', GREEN), 'CD': ('opposite answers', 'tri', ORANGE), 'BD': ('opposite answers', 'tri', ORANGE)}


def pair_bars():
    b = ''
    for i, (p, (rel, kind, col)) in enumerate(REL.items()):
        d, y = T['geometry']['d3'][p], 20 + i * 34
        b += t(10, y + 14, f'{p[0]}–{p[1]}', 16, weight=600) + mark(70, y + 9, kind, col, 6)
        b += f'<rect x="90" y="{y}" width="{d * 640:.1f}" height="18" fill="{col}" opacity=".85"/>' + t(98 + d * 640, y + 14, f'{d:.3f}   {rel}')
    return svg(800, 226, b, 'Cosine distances of six pairs, sorted. The closest pair gives opposite answers')


def graphs():
    pos = {'A': (40, 40), 'B': (190, 40), 'C': (40, 170), 'D': (190, 170)}
    lab = {'correct': {'AB': 'd', 'AC': 's', 'AD': 'o', 'BC': 'd', 'BD': 'o', 'CD': 'o'},
           'A misread': {'AB': 'o', 'AC': 'o', 'AD': 's', 'BC': 'd', 'BD': 'o', 'CD': 'o'},
           'abstain on A': {'AB': 'u', 'AC': 'u', 'AD': 'u', 'BC': 'd', 'BD': 'o', 'CD': 'o'}}
    titles = {'correct': 'Correct labels', 'A misread': 'Quote taken as A’s view', 'abstain on A': 'Abstain on A'}
    sty = {'d': (GREEN, 5, ''), 's': (BLUE, 5, '12 4'), 'o': (ORANGE, 2.5, '3 5'), 'u': (DIM, 1.5, '1 7')}
    b = ''
    for g, (name, e) in enumerate(lab.items()):
        x0, m = 20 + g * 290, T['pairs'][name]
        b += t(x0 + 10, 22, titles[name], 16, weight=600)
        for p, k in e.items():
            (x1, y1), (x2, y2) = pos[p[0]], pos[p[1]]
            b += line(x0 + x1, y1 + 20, x0 + x2, y2 + 20, *sty[k])
        for n, (x, y) in pos.items():
            b += f'<circle cx="{x0 + x}" cy="{y + 20}" r="17" fill="#000" stroke="{INK}" stroke-width="2"/>' + t(x0 + x, y + 26, n, 16, anchor='middle', weight=600)
        b += t(x0 + 10, 244, f'R = {m["Y"]}/{m["E"]}', 17, YELLOW, weight=600) + t(x0 + 120, 244, f'S = {m["opposite"]}/{m["definite"]}', 17, YELLOW, weight=600)
        b += t(x0 + 10, 266, f'unresolved pairs: {m["unresolved"]}', 14, DIM)
    for x, k, name in ((10, 'd', 'same answer, different reasons'), (270, 's', 'same answer, same reason'), (500, 'o', 'opposite answers'), (690, 'u', 'unresolved')):
        b += line(x, 298, x + 36, 298, *sty[k]) + t(x + 44, 303, name)
    return svg(860, 315, b, 'Three pair graphs showing how one misread or one abstention changes three of six pairs')


def packets():
    p, b = T['packets']['A'], ''
    for i in range(1, 10):
        b += t(216 + (i - 1) * 62, 24, f'¶{i}', 15, INK, 'middle', 600)
    for r, (name, key, arms) in enumerate((('Fixed', 'fixed', 'same question'), ('Targeted', 'adaptive', 'follows the quotation'))):
        y = 40 + r * 84
        b += t(10, y + 24, name, 16, weight=600) + t(10, y + 45, arms, 14, DIM)
        for i in range(1, 10):
            x, first, new = 190 + (i - 1) * 62, i in p['first'], i in p[key]
            seen, col = first or new, {2: ORANGE, 6: BLUE}.get(i, DIM)
            b += box(x, y, 52, 56, col if seen else LINE, '#20242b' if seen else '#000', '' if seen else '3 4', 6, 2.5 if seen else 1)
            b += t(x + 26, y + 34, 'read' if first else 'new' if new else '–', 14, INK if seen else DIM, 'middle')
    b += t(190, 226, '¶2 is the senator’s quotation (orange). ¶6 is the writer’s answer (blue).', 14, DIM)
    b += t(190, 247, 'Both packets hold six paragraphs. Only the targeted one contains ¶6.')
    return svg(760, 258, b, 'Paragraphs of column A in the fixed and targeted packets')


def handoff():
    b = ''
    cols = [('1  Lead reads', BLUE, ['Sees ¶1, 2, 4, 9.', 'Provisional: against,', 'because of walkers.', 'Flag: no owner for', 'that conclusion.']),
            ('2  Lead looks up', BLUE, ['Searches after ¶2', 'for “walkers”.', 'Gets ¶6, plus its', 'neighbour ¶7.', 'Two new windows.']),
            ('3  Verifier reads', GREEN, ['Same passages, no', 'vote, no confidence.', '¶2: senator, rejected.', '¶6: writer adopts,', 'reason is access.']),
            ('4  Lead decides', BLUE, ['Checks ¶2 and ¶6 in', 'the original text.', 'Final: for, because', 'of access. Or else', 'it abstains.'])]
    for i, (h, c, ls) in enumerate(cols):
        x = 8 + i * 218
        b += box(x, 10, 188, 150, c) + t(x + 14, 36, h, 16, c, weight=600) + lines(x + 14, 62, ls, 14, 20)
        if i < 3:
            b += line(x + 188, 85, x + 216, 85, arrow=True)
    b += t(8, 188, 'The verifier receives the raw passages and the missing-slot request. It never sees the lead’s provisional answer.', 14, DIM)
    return svg(860, 200, b, 'Evidence handoff from lead reader to lookup to independent verifier to final decision')


def grid():
    b = t(300, 24, 'Fixed second passages', 16, anchor='middle', weight=600) + t(560, 24, 'Targeted second passages', 16, anchor='middle', weight=600)
    rows = [('One reader', 'private revision', 'S₀', 'S₁', BLUE), ('Lead + verifier', 'independent check', 'T₀', 'T₁', GREEN), ('Three votes', 'no shared notes', 'V₀', 'V₁', YELLOW)]
    for r, (h, s, a, c, col) in enumerate(rows):
        y = 40 + r * 92
        b += t(10, y + 30, h, 16, weight=600) + t(10, y + 51, s, 14, DIM)
        for x, name in ((210, a), (470, c)):
            b += box(x, y, 180, 66, col) + t(x + 90, y + 43, name, 26, col, 'middle', 600)
    b += line(392, 165, 466, 165, INK, 2, arrow=True) + t(429, 156, 'action', anchor='middle')
    b += line(560, 108, 560, 130, INK, 2, arrow=True) + line(560, 222, 560, 200, INK, 2, arrow=True) + t(572, 124, 'coordination') + t(572, 216, 'coordination')
    b += box(700, 40, 150, 158, ORANGE, dash='7 4') + t(775, 72, 'Full', 24, ORANGE, 'middle', 600) + lines(716, 100, ['Both complete', 'columns, one', 'reader, up to two', 'private checks'], 14, 20)
    b += box(700, 214, 150, 90, DIM, dash='2 4') + t(775, 240, 'Rule', 18, INK, 'middle', 600) + lines(716, 262, ['Copies the first', '“I support…” line'], 14, 20)
    b += t(10, 334, 'Within a column, every reader gets the same raw passages. Across a row, the reader is the same and the passages change.', 14, DIM)
    return svg(860, 345, b, 'Grid of fixed or targeted passages crossed with one reader, a lead and verifier, or three votes, beside the full-text reader and a rule')


def benchmark():
    b = box(8, 88, 150, 84, YELLOW) + t(22, 114, 'One claim', 16, YELLOW, weight=600) + lines(22, 137, ['human stance and', 'cluster labels'])
    rel = [('Same reason', 'paraphrase from A’s cluster', 'circle', BLUE), ('Different reason', 'other cluster, same side', 'square', GREEN), ('Opposite answer', 'point from the other side', 'tri', ORANGE)]
    for i, (h, s, k, c) in enumerate(rel):
        y = 14 + i * 84
        b += line(158, 130, 204, y + 32, arrow=True) + box(208, y, 250, 64, c) + mark(228, y + 25, k, c) + t(244, y + 30, h, 16, weight=600) + t(222, y + 52, s, 14, DIM)
        b += line(458, y + 32, 498, y + 32, arrow=True)
        for j, (v, d) in enumerate((('Plain', 'writer states the point'), ('Challenge', 'adds a rejected quote'))):
            x = 500 + j * 180
            b += box(x, y, 170, 64, c, dash='' if j == 0 else '6 4') + t(x + 12, y + 28, v, 15, weight=600) + t(x + 12, y + 50, d, 14, DIM)
    b += t(8, 284, '6 cases, but 1 independent unit: they share a claim, a topic and most of their words.', 15, YELLOW)
    return svg(860, 296, b, 'One claim family makes three pairs, each in a plain and a challenge version')


def slope(x0, title, series, lo, hi, h=190, w=230):
    """series: (name, (early, late), colour, marker, dash, label shift)"""
    yy = lambda v: 50 + (hi - v) / (hi - lo) * (h - 60)
    xa, xb = x0 + 50, x0 + w - 60
    b = t(x0, 22, title, 16, weight=600)
    for lab, x in (('early', xa), ('late', xb)):
        b += line(x, 44, x, h, LINE, 1) + t(x, h + 18, lab, 14, DIM, 'middle')
    for name, (e, l), col, kind, dash, dy, show in series:
        b += line(xa, yy(e), xb, yy(l), col, 2.6, dash) + mark(xa, yy(e), kind, col, 5) + mark(xb, yy(l), kind, col, 5)
        b += t(xb + 10, yy(l) + 5 + dy, f'{name} {l:.3f}', 14, col)
        if show is not None:
            b += t(xa - 9, yy(e) + 5 + show, f'{e:.3f}', 14, col, 'end')
    return b


def mix_fig():
    b, titles = '', {'mix only': 'Only the mix changes', 'distance only': 'Only a distance changes', 'both': 'Both change'}
    shift = {'mix only': (0, 0, 0, 0), 'distance only': (-9, 9, -8, 9), 'both': (0, 0, 0, 0)}
    for i, (k, title) in enumerate(titles.items()):
        r, (a, c, d, e) = T['mix'][k], shift[k]
        b += slope(6 + i * 292, title, [('raw', r['D'], ORANGE, 'square', '', a, d), ('fixed', r['star'], BLUE, 'circle', '7 4', c, e)], .5, .7)
    return svg(870, 215, b, 'Raw mean distance and fixed-mix distance in three invented cases')


def synthetic_fig():
    readers = [('perfect', 'perfect', GREEN, 'circle', ''), ('misreads half of quotes', 'misreads', ORANGE, 'tri', '8 4'), ('abstains on half, distinct only', 'abstains', PINK, 'diamond', '2 4')]
    shift = [{'perfect': (0, -8), 'misreads': (0, 14), 'abstains': (0, 4)}, {'perfect': (-9, -8), 'misreads': (12, 12), 'abstains': (3, 3)}]
    b = ''
    for i, (w, title) in enumerate((('no true change', 'Quoting rises, reasons do not change'), ('true change -.10', 'Quoting is steady, reasons converge'))):
        s = [(n, [x['R'] for x in T['synthetic'][f'{w}|{k}']], c, m, d, *shift[i][n]) for k, n, c, m, d in readers]
        b += slope(10 + i * 430, title, s, .33, .52, 250, 350)
    return svg(860, 278, b, 'Pooled reason diversity recovered by three invented readers in two artificial histories')


def tradeoff():
    b = ''
    X, Y = lambda c: 80 + (c - .6) / .4 * 520, lambda a: 300 - (a - .7) / .3 * 260
    for v in (.6, .7, .8, .9, 1.0):
        b += line(X(v), 300, X(v), 40, LINE, 1) + t(X(v), 322, f'{v:.1f}', 14, DIM, 'middle')
    for v in (.7, .8, .9, 1.0):
        b += line(80, Y(v), 600, Y(v), LINE, 1) + t(70, Y(v) + 5, f'{v:.1f}', 14, DIM, 'end')
    for q in (.65, .75, .85):
        pts = [(X(c / 100), Y(q * 100 / c)) for c in range(60, 101) if .7 <= q * 100 / c <= 1]
        if q < .7:
            b += curve(pts, DIM, 1.5, '4 5') + t(pts[-1][0] + 6, pts[-1][1] - 6, f'{q:.2f} of all cases', 14, DIM)
        else:
            b += curve(pts, DIM, 1.5, '4 5') + t(606, pts[-1][1] + 5, f'{q:.2f} of all cases correct', 14, DIM)
    lab = {'Full': ('Full', ORANGE, 'square', -14, 3, 'end'), 'S1': ('S₁', BLUE, 'circle', 12, 18, 'start'), 'T1': ('T₁', GREEN, 'tri', -12, -4, 'end'), 'T1 cautious': ('T₁ cautious', PINK, 'diamond', 14, 5, 'start')}
    for k, (n, c, m, dx, dy, an) in lab.items():
        r = T['table'][k]
        b += mark(X(r['cov']), Y(r['acc_answered']), m, c, 7) + t(X(r['cov']) + dx, Y(r['acc_answered']) + dy, n, 16, c, an, 600)
    b += t(340, 346, 'share of cases answered (coverage)', anchor='middle') + t(80, 26, 'accuracy among answered cases')
    return svg(800, 356, b, 'Coverage against accuracy among answered cases, with curves of equal supported accuracy')


def intervals():
    X = lambda v: 330 + v * 2200
    b = f'<rect x="{X(-.05)}" y="34" width="{X(.05) - X(-.05)}" height="172" fill="#1b2a22"/>' + t(X(0), 24, 'practically flat: inside ±.05', 14, GREEN, 'middle')
    b += line(X(0), 34, X(0), 206, DIM, 1.2, '3 3')
    rows = [((-.12, -.06), 'larger than five points', 'square', ORANGE), ((-.09, -.02), 'negative, size unsettled', 'tri', YELLOW), ((-.09, .07), 'imprecise, says very little', 'diamond', PINK), ((-.03, .02), 'practically flat', 'circle', GREEN)]
    for i, ((lo, hi), s, m, c) in enumerate(rows):
        y = 56 + i * 42
        b += line(X(lo), y, X(hi), y, c, 3) + mark(X((lo + hi) / 2), y, m, c, 6) + t(510, y + 5, s, 15, c)
    for v in (-.10, -.05, 0, .05):
        b += t(X(v), 226, f'{v:+.2f}' if v else '0', 14, DIM, 'middle')
    b += t(X(0), 248, 'late minus early', anchor='middle')
    return svg(720, 256, b, 'Four confidence intervals compared with a band of .05 either side of zero')


FIGURES = {f.__name__: f for f in (study_map, annual, pair_bars, graphs, packets, handoff, grid, benchmark, mix_fig, synthetic_fig, tradeoff, intervals)}
