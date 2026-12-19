"""Draw the figures for proposal 09 as SVG files.

Usage (from the repository root):
    python scripts/09_collapse_wild/make_figures.py

Writes notes/ideas/09_collapse_wild/images/*.svg. Every figure is a schematic
except fig08, which plots format counts (share of columns ending with an author
bio) from the archive audit log. No figure shows a local-specificity score for
text published after November 2022.

The script checks its own layout: it warns when a line of text is wider than
its box, when two text labels overlap, and when two boxes overlap.
"""
import math
from pathlib import Path
from xml.sax.saxutils import escape

R = Path(__file__).resolve().parents[2]
OUT = R / 'notes/ideas/09_collapse_wild/images'
FONT = 'Helvetica, Arial, sans-serif'
C = dict(ink='#1f2937', muted='#6b7280', line='#9ca3af', grid='#e5e7eb', panel='#f8fafc',
         op='#2563eb', opl='#dbeafe', news='#4b5563', newsl='#e5e7eb',
         ai='#c2410c', ail='#ffedd5', loc='#0f766e', locl='#ccfbf1',
         bad='#b91c1c', badl='#fee2e2', fix='#047857', fixl='#d1fae5',
         vio='#6d28d9', viol='#ede9fe')

NARROW = set("iljtfr.,;:'|!() ")
WIDE = set('mwMW@')


def tw(s, size, bold=False):
    """Rough rendered width of a string in Helvetica."""
    w = 0.0
    for ch in s:
        if ch in NARROW:
            w += 0.30
        elif ch in WIDE:
            w += 0.85
        elif ch.isupper():
            w += 0.68
        elif ch.isdigit():
            w += 0.56
        else:
            w += 0.54
    return w * size * (1.07 if bold else 1.0)


class Fig:
    def __init__(self, name, w, h, title, desc):
        self.name, self.w, self.h = name, w, h
        self.title, self.desc = title, desc
        self.parts, self.texts, self.rects, self.markers = [], [], [], set()
        self.warn = []

    # ---------- primitives ----------
    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, size=15, anchor='start', weight='normal', fill=None,
             italic=False, check=True, rotate=None):
        fill = fill or C['ink']
        bold = weight == 'bold'
        w = tw(s, size, bold)
        x0 = {'start': x, 'middle': x - w / 2, 'end': x - w}[anchor]
        if check and rotate is None:
            self.texts.append((x0, y - size * 0.78, x0 + w, y + size * 0.22, s))
        st = ' font-style="italic"' if italic else ''
        rt = f' transform="rotate({rotate} {x} {y})"' if rotate is not None else ''
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" '
                 f'font-weight="{weight}" fill="{fill}"{st}{rt}>{escape(s)}</text>')
        return w

    def spans(self, x, y, parts, size=15):
        """One line made of (text, color, bold) pieces, left aligned."""
        out, total = [], 0.0
        for s, col, b in parts:
            out.append(f'<tspan fill="{col}" font-weight="{"bold" if b else "normal"}">{escape(s)}</tspan>')
            total += tw(s, size, b)
        self.texts.append((x, y - size * 0.78, x + total, y + size * 0.22, ''.join(p[0] for p in parts)))
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}">{"".join(out)}</text>')
        return total

    def rect(self, x, y, w, h, fill='none', stroke='none', rx=8, sw=1.5, dash=None, track=False):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
                 f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')
        if track:
            self.rects.append((x, y, x + w, y + h))

    def box(self, x, y, w, h, lines, fill, stroke, size=15, head=None, head_color=None,
            lh=None, color=None, sw=1.5):
        """Rounded box with centred lines. `head` is an optional bold first line."""
        self.rect(x, y, w, h, fill, stroke, sw=sw, track=True)
        lh = lh or size * 1.38
        rows = ([(head, True)] if head else []) + [(l, False) for l in lines]
        top = y + h / 2 - lh * len(rows) / 2 + size * 0.95
        for i, (s, b) in enumerate(rows):
            col = (head_color or C['ink']) if b else (color or C['ink'])
            ww = self.text(x + w / 2, top + i * lh, s, size + (1 if b else 0), 'middle',
                           'bold' if b else 'normal', col)
            if ww > w - 16:
                self.warn.append(f'text wider than box: "{s}" ({ww:.0f} > {w - 16:.0f})')

    def marker(self, col):
        mid = 'a' + col.strip('#')
        if mid not in self.markers:
            self.markers.add(mid)
        return mid

    def arrow(self, pts, col=None, sw=2, dash=None, head=True):
        col = col or C['line']
        d = ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts)
        da = f' stroke-dasharray="{dash}"' if dash else ''
        me = f' marker-end="url(#{self.marker(col)})"' if head else ''
        self.add(f'<polyline points="{d}" fill="none" stroke="{col}" stroke-width="{sw}" '
                 f'stroke-linejoin="round"{da}{me}/>')

    def path(self, d, col=None, sw=2, dash=None, head=True, fill='none'):
        col = col or C['line']
        da = f' stroke-dasharray="{dash}"' if dash else ''
        me = f' marker-end="url(#{self.marker(col)})"' if head else ''
        self.add(f'<path d="{d}" fill="{fill}" stroke="{col}" stroke-width="{sw}"{da}{me}/>')

    def line(self, x1, y1, x2, y2, col=None, sw=1.5, dash=None):
        col = col or C['line']
        da = f' stroke-dasharray="{dash}"' if dash else ''
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" '
                 f'stroke-width="{sw}"{da}/>')

    # ---------- output ----------
    def check(self):
        t = self.texts
        for i in range(len(t)):
            a = t[i]
            if a[0] < 2 or a[2] > self.w - 2 or a[1] < 0 or a[3] > self.h:
                self.warn.append(f'text outside canvas: "{a[4]}"')
            for b in t[i + 1:]:
                if a[0] < b[2] - 1 and b[0] < a[2] - 1 and a[1] < b[3] - 1 and b[1] < a[3] - 1:
                    self.warn.append(f'text overlap: "{a[4]}" / "{b[4]}"')
        r = self.rects
        for i in range(len(r)):
            for b in r[i + 1:]:
                a = r[i]
                if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                    self.warn.append(f'box overlap: {a} / {b}')

    def save(self):
        self.check()
        defs = ''.join(
            f'<marker id="{m}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="11" markerHeight="11" '
            f'markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#{m[1:]}"/></marker>'
            for m in sorted(self.markers))
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
               f'width="{self.w}" height="{self.h}" font-family="{FONT}" role="img">'
               f'<title>{escape(self.title)}</title><desc>{escape(self.desc)}</desc>'
               f'<defs>{defs}</defs><rect width="100%" height="100%" fill="#ffffff"/>'
               + '\n'.join(self.parts) + '</svg>\n')
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f'{self.name}.svg').write_text(svg)
        for w in self.warn:
            print(f'[{self.name}] WARNING {w}')
        print(f'[{self.name}] saved, {len(self.warn)} warnings')


def title(f, s, sub=None):
    f.text(30, 38, s, 20, weight='bold')
    if sub:
        f.text(30, 62, sub, 14, fill=C['muted'])


# =====================================================================
def fig01_overview():
    f = Fig('fig01_overview', 1120, 330, 'The study in one picture',
            'Four boxes from left to right: the shock, two routes to loss, what is measured, and how the effect is identified.')
    title(f, 'The study in one picture')
    specs = [('The shock', ['ChatGPT free to all', 'from Nov 30, 2022;', 'campus licenses', 'from Aug 2023'], C['ai'], C['ail']),
             ('Two routes to loss', ['A: writing drifts to', 'the common center', 'B: less effort, thinner', 'shared knowledge'], C['bad'], C['badl']),
             ('What we measure', ['share of sentences with', 'a campus-specific name,', "only in the writer's", 'own text'], C['loc'], C['locl']),
             ('How we identify it', ['opinion vs news,', 'same writers over time,', 'staggered licenses'], C['op'], C['opl'])]
    x = 30
    for i, (h, lines, col, fill) in enumerate(specs):
        f.box(x, 85, 235, 160, lines, fill, col, size=15, head=h, head_color=col)
        if i < 3:
            f.arrow([(x + 238, 165), (x + 277, 165)], C['line'])
        x += 280
    f.text(560, 285, 'Did local knowledge in student opinion writing decline after generative AI arrived,',
           15, 'middle', fill=C['muted'])
    f.text(560, 307, 'by how much, for which writers, and through which kind of AI use?', 15, 'middle', fill=C['muted'])
    f.save()


# =====================================================================
def fig05_local_specificity():
    f = Fig('fig05_local_specificity', 980, 450, 'What local specificity measures',
            'A student column with two of five sentences naming campus-specific things scores 0.40; a generic rewrite scores 0.00.')
    title(f, 'Local specificity: the share of sentences with a campus-specific reference',
          'Illustrative sentences, not archive text')
    L, T = C['loc'], C['ink']
    left = [[('The ', T, 0), ('counseling center', L, 1), (' wait list hit three weeks.', T, 0)],
            [('Mental health matters for every student.', T, 0)],
            [('Dean Ruiz', L, 1), (' promised two new counselors by spring.', T, 0)],
            [('Other schools have already solved this.', T, 0)],
            [('Students deserve better care.', T, 0)]]
    right = [[('Long waits for counseling are a real problem.', T, 0)],
             [('Mental health matters for every student.', T, 0)],
             [('Administrators should hire more counselors.', T, 0)],
             [('Other schools have already solved this.', T, 0)],
             [('Students deserve better care.', T, 0)]]
    for x0, head, rows, local, score in [(30, "A student's column", left, {0, 2}, '0.40  (2 of 5 sentences)'),
                                         (505, 'A generic AI rewrite', right, set(), '0.00  (0 of 5 sentences)')]:
        f.rect(x0, 85, 445, 300, C['panel'], C['grid'], track=True)
        f.text(x0 + 20, 115, head, 16, weight='bold')
        for i, parts in enumerate(rows):
            y = 152 + i * 40
            if i in local:
                f.rect(x0 + 12, y - 22, 421, 34, C['locl'], 'none', rx=6)
                f.add(f'<circle cx="{x0 + 26}" cy="{y - 5}" r="5" fill="{L}"/>')
            w = f.spans(x0 + 40, y, parts, 15)
            if w > 395:
                f.warn.append(f'sentence too wide: {w:.0f}')
        f.text(x0 + 20, 365, 'Score: ' + score, 16, weight='bold', fill=L if local else C['muted'])
    f.add(f'<circle cx="38" cy="415" r="5" fill="{L}"/>')
    f.text(52, 420, 'Sentence with a local reference. A name counts as local if it recurs in that campus\'s', 14, fill=C['muted'])
    f.text(52, 440, "news that year and is rare at other campuses. Bios, taglines and repeated blocks are removed first.", 14, fill=C['muted'])
    f.save()


# =====================================================================
def fig02_mechanisms():
    f = Fig('fig02_mechanisms', 1000, 470, 'Two mechanisms of knowledge collapse',
            'Left: a bell curve whose rare tails are pulled toward the center. Right: a four-step feedback loop in which AI answers reduce effort, columns, and shared knowledge.')
    for x0, h, sub in [(20, 'A. Drift toward the common center', 'Peterson 2024'),
                       (520, 'B. Effort substitution', 'Acemoglu, Kong and Ozdaglar 2026')]:
        f.rect(x0, 20, 460, 430, C['panel'], C['grid'])
        f.text(x0 + 20, 52, h, 18, weight='bold')
        f.text(x0 + 20, 74, sub, 14, fill=C['muted'])
    # bell curve
    base, peak, cx, sd = 320, 160, 250, 62
    pts = [(x, base - peak * math.exp(-((x - cx) ** 2) / (2 * sd * sd))) for x in range(55, 446, 3)]

    def poly(sel):
        p = [q for q in pts if sel(q[0])]
        return f'M{p[0][0]},{base} ' + ' '.join(f'L{x:.1f},{y:.1f}' for x, y in p) + f' L{p[-1][0]},{base} Z'
    f.path(poly(lambda x: x <= 145), C['locl'], 0, head=False, fill=C['locl'])
    f.path(poly(lambda x: x >= 355), C['locl'], 0, head=False, fill=C['locl'])
    f.path('M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts), C['news'], 2.5, head=False)
    f.line(55, base, 445, base, C['line'], 1.5)
    f.text(cx, base - peak - 12, 'common, general content', 14, 'middle', fill=C['news'])
    f.text(100, base + 22, 'rare, local', 14, 'middle', 'bold', C['loc'])
    f.text(400, base + 22, 'rare, local', 14, 'middle', 'bold', C['loc'])
    f.arrow([(160, base + 17), (210, base + 17)], C['ai'], 2.5)
    f.arrow([(340, base + 17), (290, base + 17)], C['ai'], 2.5)
    f.text(cx, base + 62, 'model help pulls writing toward the center', 14, 'middle', fill=C['ai'])
    f.text(40, 428, 'Signature: same writers, same output, less local detail', 14, weight='bold')
    # loop
    nodes = {'top': (750, 140, ['AI gives tailored', 'answers']),
             'right': (880, 245, ['Less personal', 'effort']),
             'bottom': (750, 350, ['Fewer, thinner', 'columns']),
             'left': (620, 245, ['Smaller shared', 'knowledge stock'])}
    for k, (x, y, lines) in nodes.items():
        col, fill = (C['ai'], C['ail']) if k == 'top' else (C['bad'], C['badl'])
        f.box(x - 85, y - 27, 170, 54, lines, fill, col, size=14)
    f.path('M837,140 Q880,140 880,214', C['line'], 2)
    f.path('M880,274 Q880,350 840,350', C['line'], 2)
    f.path('M663,350 Q620,350 620,276', C['line'], 2)
    f.path('M620,216 Q620,140 662,140', C['line'], 2)
    f.text(750, 240, 'each cohort', 13, 'middle', fill=C['muted'])
    f.text(750, 258, 'inherits less', 13, 'middle', fill=C['muted'])
    f.text(540, 428, 'Signature: fewer pieces, guest-writer gap, weaker cohorts', 14, weight='bold')
    f.save()


# =====================================================================
def fig03_predictions():
    rows = [('T1', 'Opinion falls relative to news after spring 2023', 'AB', 'Design 1'),
            ('T2', 'Same writers become less local, output steady', 'A', 'Design 2'),
            ('T3', 'Bigger drop and fewer pieces from guest writers', 'B', 'Subgroups'),
            ('T4', 'Writers who start after 2023 begin less local', 'B', 'Cohorts'),
            ('T5', 'Smaller drop where papers pool more news', 'B', 'Heterogeneity'),
            ('T6', 'Bigger drop where models know the campus well', 'B', 'Model probe'),
            ('T7', 'Campus references fall more than lived experience', 'B', 'Two outcomes'),
            ('T8', 'Weaker after AI bans, stronger after licenses', 'B', 'Design 3')]
    f = Fig('fig03_predictions', 960, 540, 'Pre-registered predictions and the mechanism behind each',
            'A table of predictions T1 to T8 with dots marking whether each comes from drift (A), effort substitution (B), or both.')
    title(f, 'Pre-registered predictions and the mechanism behind each')
    xa, xb, xt = 600, 700, 770
    f.text(xa, 92, 'Drift (A)', 14, 'middle', 'bold', C['op'])
    f.text(xb, 92, 'Effort (B)', 14, 'middle', 'bold', C['bad'])
    f.text(xt, 92, 'Test', 14, weight='bold', fill=C['muted'])
    for i, (tid, s, src, test) in enumerate(rows):
        y = 130 + i * 46
        if i % 2 == 0:
            f.rect(20, y - 28, 920, 46, C['panel'], 'none', rx=4)
        f.text(36, y, tid, 15, weight='bold')
        f.text(82, y, s, 15)
        if 'A' in src:
            f.add(f'<circle cx="{xa}" cy="{y - 5}" r="9" fill="{C["op"]}"/>')
        if 'B' in src:
            f.add(f'<circle cx="{xb}" cy="{y - 5}" r="9" fill="{C["bad"]}"/>')
        f.text(xt, y, test, 15, fill=C['muted'])
    f.text(30, 500, 'Within-writer drift with steady volume points to A. Falling volume, a guest-writer gap, weaker cohorts', 14, fill=C['muted'])
    f.text(30, 520, 'and protection from strong news sections point to B. Both can operate at once.', 14, fill=C['muted'])
    f.save()


# =====================================================================
def _glyph(f, x, y, kind):
    col = {'down': C['bad'], 'up': '#0369a1', 'flat': C['news']}.get(kind)
    if kind == 'dot':
        f.add(f'<circle cx="{x}" cy="{y}" r="4" fill="{C["line"]}"/>')
        return
    dx, dy = {'down': (13, 13), 'up': (13, -13), 'flat': (20, 0)}[kind]
    f.arrow([(x - dx, y - dy), (x + dx, y + dy)], col, 3.5)


def fig04_accounts():
    f = Fig('fig04_accounts', 960, 450, 'Three accounts and their signatures',
            'A grid of expected changes after 2023 under the collapse, polish and selection accounts.')
    title(f, 'Three accounts, three signatures in the data', 'Expected change after spring 2023')
    cols = [('Collapse', C['bad'], C['badl']), ('Polish', C['fix'], C['fixl']), ('Selection', C['vio'], C['viol'])]
    xs = [470, 650, 830]
    for (h, col, fill), x in zip(cols, xs):
        f.box(x - 75, 82, 150, 40, [], fill, col, head=h, head_color=col, size=15)
    rows = [('Local specificity, opinion vs news', ['down', 'flat', 'flat']),
            ("Same writers' local specificity", ['down', 'flat', 'flat']),
            ('AI style markers', ['up', 'up', 'dot']),
            ('Number of columns and writers', ['down', 'flat', 'down'])]
    for i, (lab, gl) in enumerate(rows):
        y = 170 + i * 62
        if i % 2 == 0:
            f.rect(20, y - 30, 920, 62, C['panel'], 'none', rx=4)
        f.text(36, y + 5, lab, 15)
        for x, g in zip(xs, gl):
            _glyph(f, x, y, g)
        if i == 3:
            f.text(xs[0] + 22, y + 5, 'under B', 13, fill=C['muted'])
    y = 430
    _glyph(f, 50, y - 5, 'down'); f.text(80, y, 'falls', 14, fill=C['muted'])
    _glyph(f, 170, y - 5, 'up'); f.text(200, y, 'rises', 14, fill=C['muted'])
    _glyph(f, 300, y - 5, 'flat'); f.text(335, y, 'no change', 14, fill=C['muted'])
    _glyph(f, 460, y - 5, 'dot'); f.text(476, y, 'not diagnostic', 14, fill=C['muted'])
    f.save()


# =====================================================================
def fig06_pipeline():
    f = Fig('fig06_pipeline', 1160, 380, 'Scoring one column',
            'A five-step pipeline from column text to local specificity, with a campus news list feeding the locality test and a list-free check.')
    title(f, 'Scoring one column')
    steps = [('Column text', ['one opinion', 'article'], C['news'], C['newsl']),
             ("Writer's text only", ['drop bios, taglines,', 'repeated blocks'], C['fix'], C['fixl']),
             ('Find references', ['entities, coreference,', 'noun phrases'], C['op'], C['opl']),
             ('Is it local?', ['look up the', 'campus-year list'], C['loc'], C['locl']),
             ('Local specificity', ['share of sentences', 'with a local name'], C['loc'], C['locl'])]
    for i, (h, lines, col, fill) in enumerate(steps):
        x = 30 + i * 226
        f.box(x, 80, 196, 96, lines, fill, col, size=14, head=h, head_color=col)
        if i < 4:
            f.arrow([(x + 198, 128), (x + 224, 128)], C['line'])
    f.box(640, 248, 230, 96, ['names that recur in its news', 'but are rare elsewhere'], '#ffffff', C['loc'],
          size=14, head='Same-year campus news', head_color=C['loc'])
    f.arrow([(735, 246), (735, 180)], C['loc'])
    f.box(900, 248, 230, 96, ['a local model labels each name:', 'campus, town, state, national'], '#ffffff', C['muted'],
          size=14, head='List-free check', head_color=C['muted'])
    f.arrow([(1015, 246), (1015, 180)], C['muted'], dash='5 4', head=False)
    f.text(1025, 218, 'cross-check', 13, fill=C['muted'])
    f.text(30, 280, 'Lists are rebuilt every year, so a', 14, fill=C['muted'])
    f.text(30, 300, 'new president or a renamed building', 14, fill=C['muted'])
    f.text(30, 320, 'cannot fake a decline.', 14, fill=C['muted'])
    f.save()


# =====================================================================
def fig07_topic_split():
    f = Fig('fig07_topic_split', 980, 340, 'Splitting the change by topic',
            'A waterfall: total change in local specificity split into a between-topic part and a within-topic part, the primary estimand.')
    title(f, 'Splitting the change: what students write about, and how locally', 'Sizes are arbitrary: the split is what the study estimates')
    x0, x1, x2 = 420, 660, 900
    f.text(30, 115, 'Total change', 16, weight='bold')
    f.rect(x0, 95, x2 - x0, 30, C['newsl'], C['ink'], rx=4)
    f.text(30, 185, 'Between-topic part', 16, weight='bold', fill=C['news'])
    f.text(30, 205, 'students write about different subjects', 14, fill=C['muted'])
    f.rect(x0, 165, x1 - x0, 30, '#f3f4f6', C['news'], rx=4)
    f.text(30, 255, 'Within-topic part (primary)', 16, weight='bold', fill=C['loc'])
    f.text(30, 275, 'same subject, written less locally', 14, fill=C['muted'])
    f.rect(x1, 235, x2 - x1, 30, C['locl'], C['loc'], rx=4)
    f.line(x1, 125, x1, 235, C['line'], 1.2, '4 4')
    f.line(x2, 125, x2, 235, C['line'], 1.2, '4 4')
    f.text(30, 318, 'National shocks such as the 2024 encampments mostly move the between-topic part. Topics come from', 14, fill=C['muted'])
    f.text(30, 336, 'a model fit on pre-2022 text only.', 14, fill=C['muted'])
    f.h = 350
    f.save()


# =====================================================================
def fig09_bio_rates():
    years = list(range(2016, 2027))
    # Share of columns whose last paragraphs read as an author bio (format counts, all years),
    # from data/derived/09_collapse_wild/archive_threats.log, PART 1.
    series = {
        'Cornell': [None, None, 1.00, 0.83, 0.86, 0.95, 0.99, 0.98, 0.84, 0.43, 0.13],
        'Penn': [0.58, 0.66, 0.88, 0.78, 0.80, 0.80, 0.96, 0.92, 0.97, 1.00, 0.91],
        'UT Austin': [0.91, 0.93, 0.94, 0.84, 0.77, 0.90, 0.92, 0.91, 0.92, 0.94, 0.95],
        'Dartmouth': [0.03, 0.12, 0.11, 0.11, 0.16, 0.15, 0.19, 0.22, 0.25, 0.28, 0.28],
    }
    others = [[0.04, 0.06, 0.09, 0.02, 0.09, 0.07, 0.04, 0.02, 0.01, 0.05, 0.03],
              [0.13, 0.03, 0.05, 0.11, 0.13, 0.11, 0.09, 0.02, 0.01, 0.03, 0.03],
              [0.01, 0.00, 0.00, 0.00, 0.01, 0.01, 0.00, 0.04, 0.02, 0.02, 0.03],
              [0.03, 0.02, 0.07, 0.00, 0.03, 0.04, 0.05, 0.00, 0.00, 0.00, 0.25],
              [0.14, 0.08, 0.01, 0.01, 0.08, 0.04, 0.08, 0.02, 0.00, 0.00, 0.02],
              [0.02, 0.00, 0.01, 0.02, 0.04, 0.03, 0.00, 0.00, 0.02, 0.00, 0.01],
              [0.04, 0.02, 0.03, 0.00, 0.08, 0.05, 0.02, 0.03, 0.02, 0.04, 0.04]]
    cols = {'Cornell': '#111827', 'Penn': C['vio'], 'UT Austin': C['ai'], 'Dartmouth': C['loc']}
    f = Fig('fig09_bio_rates', 920, 470, 'Share of columns ending with an author bio',
            'Line chart, 2016 to 2026. Cornell falls from about 0.95 to 0.13 after 2024; Penn and UT Austin stay near 0.9; Dartmouth rises from 0.03 to 0.28; seven other papers stay low.')
    title(f, 'Share of columns that end with an author bio', 'Format counts from the archive audit, all years; no outcome scores. Grey: seven other papers (the 2026 rise is UC Santa Cruz).')
    X0, X1, Y0, Y1 = 90, 730, 400, 100
    sx = lambda yr: X0 + (yr - 2016) / 10 * (X1 - X0)
    sy = lambda v: Y0 - v * (Y0 - Y1)
    for v in [0, 0.25, 0.5, 0.75, 1.0]:
        f.line(X0, sy(v), X1, sy(v), C['grid'], 1)
        f.text(X0 - 12, sy(v) + 5, f'{v:.2f}'.rstrip('0').rstrip('.') if v not in (0, 1) else str(int(v)), 13, 'end', fill=C['muted'])
    for yr in years[::2]:
        f.text(sx(yr), Y0 + 24, str(yr), 13, 'middle', fill=C['muted'])
    xr = sx(2022.92)
    f.line(xr, Y1 - 12, xr, Y0, C['muted'], 1.5, '5 4')
    f.text(xr - 6, Y1 - 16, 'ChatGPT, Nov 2022', 13, 'end', fill=C['muted'])
    f.text(X0 - 12, Y1 - 16, 'share', 13, 'end', fill=C['muted'])
    for s in others:
        f.path('M' + ' L'.join(f'{sx(y):.1f},{sy(v):.1f}' for y, v in zip(years, s)), '#cbd5e1', 1.5, head=False)
    for name, s in series.items():
        p = [(sx(y), sy(v)) for y, v in zip(years, s) if v is not None]
        f.path('M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in p), cols[name], 3, head=False)
        for x, y in p:
            f.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="{cols[name]}"/>')
    labels = {'UT Austin': 0.99, 'Penn': 0.86, 'Dartmouth': 0.32, 'Cornell': 0.13}
    for name, v in labels.items():
        f.text(X1 + 14, sy(v) + 5, name, 15, weight='bold', fill=cols[name])
    f.text(X1 + 14, sy(0.03) + 5, 'seven others', 14, fill=C['muted'])
    f.save()


# =====================================================================
def fig08_archive_threats():
    f = Fig('fig08_archive_threats', 1100, 640, 'Two threats from the archive and the steps that handle them',
            'Two lanes. Threat 1, text the writer did not write, leads to five steps. Threat 2, changes in how the archive was collected, leads to six steps.')
    title(f, 'Two threats from the archive, and the steps that handle them')
    lanes = [(80, 'Threat 1', ['Text the writer', 'did not write', '', 'bios, taglines,', 'recommendation boxes'],
              ['Remove paragraphs repeated in 3+ articles (MinHash)',
               'Tag end-of-column bios (rules, then a classifier)',
               'Score the removed text as a placebo series',
               'Bound the effect by injecting bios into old columns',
               'Flag names first reported after the column date']),
             (340, 'Threat 2', ['The archive changes', 'over time', '', 'extraction rules,', 'second sources, coverage'],
              ['One collection pipeline for opinion and news',
               'Treat extractor switches as placebo events',
               'Bridge samples for any second source',
               'Keep campus-months with 80%+ coverage, then weight',
               'Compare captured and missing articles (Lee bounds)',
               'Reweight genre and length to pre-2022 shares'])]
    for y0, head, lines, steps in lanes:
        n = len(steps)
        hh = n * 42 - 8
        f.box(30, y0 + hh / 2 - 85, 270, 170, lines, C['badl'], C['bad'], size=15, head=head, head_color=C['bad'])
        bx = 380
        f.line(bx, y0 + 17, bx, y0 + (n - 1) * 42 + 17, C['line'], 2)
        f.arrow([(302, y0 + hh / 2), (bx - 2, y0 + hh / 2)], C['line'], 2, head=False)
        for i, s in enumerate(steps):
            y = y0 + i * 42
            f.line(bx, y + 17, 408, y + 17, C['line'], 2)
            f.rect(410, y, 660, 34, C['fixl'], C['fix'], rx=17, track=True)
            f.text(432, y + 23, f'{i + 1}', 15, weight='bold', fill=C['fix'])
            ww = f.text(456, y + 23, s, 15)
            if ww > 600:
                f.warn.append(f'pill text too wide: {s}')
    f.save()


# =====================================================================
def fig10_designs():
    f = Fig('fig10_designs', 1120, 460, 'Three identification designs',
            'Three panels: opinion versus news around Nov 2022, a slope chart of the same writers before and after, and a timeline of staggered campus licenses.')
    W = 345
    heads = [('Design 1: opinion vs news', 'same campus, same month', 'Fails if the sections drift apart', 'for reasons unrelated to AI'),
             ('Design 2: same writers', 'about 110 columnists span the release', 'Fails if writers change for', 'other reasons as they age'),
             ('Design 3: staggered licenses', 'added effect of institutional adoption', 'Fails if licensing campuses differ', 'in unmeasured ways')]
    for i, (h, sub, f1, f2) in enumerate(heads):
        x0 = 20 + i * (W + 22)
        f.rect(x0, 20, W, 370, C['panel'], C['grid'])
        f.text(x0 + 18, 50, h, 17, weight='bold')
        f.text(x0 + 18, 72, sub, 13, fill=C['muted'])
        f.text(x0 + 18, 350, f1, 13, fill=C['muted'])
        f.text(x0 + 18, 368, f2, 13, fill=C['muted'])
    # Design 1
    x0 = 20
    a, b, xr = x0 + 30, x0 + 320, x0 + 200
    f.line(a, 300, b, 300, C['line'], 1.2)
    f.line(xr, 110, xr, 300, C['muted'], 1.5, '5 4')
    f.text(xr, 103, 'Nov 2022', 13, 'middle', fill=C['muted'])
    f.add(f'<polygon points="{xr},160 {b},160 {b},215" fill="{C["ail"]}"/>')
    f.path(f'M{a},255 L{b},255', C['news'], 3, head=False)
    f.path(f'M{a},160 L{xr},160 L{b},215', C['op'], 3, head=False)
    f.path(f'M{xr},160 L{b},160', C['op'], 1.5, dash='5 4', head=False)
    f.text(a, 150, 'opinion', 14, weight='bold', fill=C['op'])
    f.text(a, 280, 'news', 14, weight='bold', fill=C['news'])
    f.text(b - 4, 178, 'estimate', 13, 'end', 'bold', C['ai'])
    f.text(a, 322, 'local specificity over time', 13, fill=C['muted'])
    # Design 2
    x0 = 20 + W + 22
    l, r = x0 + 90, x0 + 255
    for y1, y2 in [(125, 150), (165, 170), (200, 230), (235, 250), (265, 285)]:
        f.line(l, y1, r, y2, C['op'], 2)
        f.add(f'<circle cx="{l}" cy="{y1}" r="5" fill="{C["op"]}"/><circle cx="{r}" cy="{y2}" r="5" fill="{C["op"]}"/>')
    f.text(l, 320, 'before', 14, 'middle', fill=C['muted'])
    f.text(r, 320, 'after', 14, 'middle', fill=C['muted'])
    # Design 3
    x0 = 20 + 2 * (W + 22)
    t0, t1 = x0 + 130, x0 + 325
    sx = lambda t: t0 + (t - 2022) / 5 * (t1 - t0)
    rows = [('Michigan', 2023.6), ('UNC', 2024.1), ('UCSD', 2025.45), ('Dartmouth', 2025.92), ('No license yet', None)]
    for j, (name, d) in enumerate(rows):
        y = 125 + j * 36
        f.text(x0 + 18, y + 5, name, 14)
        f.line(t0, y, t1, y, C['grid'], 6)
        if d:
            f.line(sx(d), y, t1, y, C['news'], 6)
    for yr in range(2022, 2027):
        f.text(sx(yr), 320, str(yr), 13, 'middle', fill=C['muted'])
    f.line(sx(2022.92), 105, sx(2022.92), 300, C['muted'], 1.5, '5 4')
    f.text(sx(2022.92), 100, 'ChatGPT', 13, 'middle', fill=C['muted'])
    f.text(565, 420, 'A finding supported by all three designs is far harder to dismiss than any one of them.', 15, 'middle', 'bold')
    f.text(565, 444, 'Shapes are illustrative, not results.', 13, 'middle', fill=C['muted'])
    f.save()


# =====================================================================
def fig11_yardstick():
    f = Fig('fig11_yardstick', 1210, 430, 'Converting a change into an implied share of AI use',
            'Real columns are rewritten in three assistance modes and planted at known rates; the measured drop per mode gives three calibration lines that convert an observed change into an implied share of each kind of use.')
    title(f, 'Planted columns turn a measured change into an implied share of AI use', 'Illustrative slopes')
    f.box(30, 185, 150, 64, ['before 2022'], C['newsl'], C['news'], size=14, head='Real columns', head_color=C['news'])
    modes = [('Generate', 'from a brief', C['bad'], C['badl']),
             ('Draft', "from writer's notes", C['ai'], C['ail']),
             ('Polish', "writer's own draft", C['fix'], C['fixl'])]
    ys = [123, 217, 311]
    for (h, s, col, fill), y in zip(modes, ys):
        f.box(240, y - 30, 200, 60, [s], fill, col, size=14, head=h, head_color=col)
        f.arrow([(182, 217), (210, 217), (210, y), (238, y)], C['line'])
        f.arrow([(442, y), (480, y), (480, 217)], C['line'], head=False)
    f.arrow([(480, 217), (684, 217)], C['line'])
    f.text(540, 188, 'plant at', 13, 'middle', fill=C['muted'])
    f.text(540, 205, '10, 30, 100%', 13, 'middle', fill=C['muted'])
    X0, X1, Y0, Y1 = 690, 1090, 350, 110
    f.line(X0, Y0, X1, Y0, C['news'], 1.5)
    f.line(X0, Y0, X0, Y1, C['news'], 1.5)
    f.text(890, 392, 'share of columns written with AI', 14, 'middle', fill=C['news'])
    f.text(668, 300, 'drop in local specificity', 14, 'middle', fill=C['news'], rotate=-90)
    for v in (0, 50, 100):
        xx = X0 + v / 100 * (X1 - X0)
        f.line(xx, Y0, xx, Y0 + 6, C['news'], 1.5)
        f.text(xx, Y0 + 22, f'{v}%', 13, 'middle', fill=C['muted'])
    slopes = [(0.11, 'generate', C['bad']), (0.06, 'draft', C['ai']), (0.01, 'polish', C['fix'])]
    sy = lambda d: Y0 - d / 0.12 * (Y0 - Y1)
    obs = 0.03
    for k, name, col in slopes:
        f.line(X0, Y0, X1, sy(k), col, 3)
        f.text(X1 + 12, sy(k) + 5, name, 15, weight='bold', fill=col)
        s = obs / k
        if s <= 1:
            x = X0 + s * (X1 - X0)
            f.line(x, sy(obs), x, Y0, col, 1.5, '3 3')
            f.add(f'<circle cx="{x:.1f}" cy="{sy(obs):.1f}" r="5" fill="{col}"/>')
    f.line(X0, sy(obs), X1, sy(obs), C['ink'], 1.5, '6 4')
    f.text(X1, sy(obs) + 20, 'observed change', 13, 'end', 'bold')
    f.text(30, 412, 'Read across from the observed change to the share of each kind of use that would explain it.', 14, fill=C['muted'])
    f.text(30, 432, 'Polish alone cannot produce a large drop, so a large drop rules it out as the main channel.', 14, fill=C['muted'])
    f.h = 448
    f.save()


# =====================================================================
def fig12_reading():
    f = Fig('fig12_reading', 1120, 520, 'Reading the result',
            'A decision tree: whether opinion became less local than news, then which pattern appears, leading to drift, effort substitution, selection, polish, or a bounded null.')
    title(f, 'Reading the result')
    q = lambda x, y, lines: f.box(x - 125, y - 30, 250, 60, lines, '#ffffff', C['ink'], size=14)
    q(560, 100, ['Did opinion become less', 'local than news?'])
    q(237, 225, ['Which pattern', 'appears?'])
    q(667, 225, ['Did the number of', 'columns fall?'])
    q(882, 340, ['Did AI style', 'markers rise?'])
    LW, LY = 200, 455
    leaves = [(130, 'Drift (A)', ['same writers less local,', 'output steady'], C['op'], C['opl']),
              (345, 'Effort (B)', ['guest-writer gap,', 'weaker cohorts'], C['bad'], C['badl']),
              (560, 'Selection', ['fewer columns,', 'the rest as local'], C['vio'], C['viol']),
              (775, 'Polish', ['style changed,', 'content did not'], C['fix'], C['fixl']),
              (990, 'Null with a bound', ['planted tests rule', 'out large AI shares'], C['news'], C['newsl'])]
    for x, h, lines, col, fill in leaves:
        f.box(x - LW / 2, LY - 42, LW, 84, lines, fill, col, size=14, head=h, head_color=col)
    def edge(x1, y1, x2, y2, lab):
        ym = (y1 + y2) / 2
        f.arrow([(x1, y1), (x1, ym), (x2, ym), (x2, y2 - 2)], C['line'])
        f.text((x1 + x2) / 2, ym - 7, lab, 13, 'middle', 'bold', C['muted'])
    edge(560, 130, 237, 195, 'yes')
    edge(560, 130, 667, 195, 'no')
    edge(237, 255, 130, LY - 42, 'steady volume')
    edge(237, 255, 345, LY - 42, 'volume falls')
    edge(667, 255, 560, LY - 42, 'yes')
    edge(667, 255, 882, 310, 'no')
    edge(882, 370, 775, LY - 42, 'yes')
    edge(882, 370, 990, LY - 42, 'no')
    f.save()


# =====================================================================
def fig13_plan():
    tasks = [('Pre-registration, measure, harnesses', 18, 19, C['op']),
             ('Crawl; blinded hand labels', 19, 21, C['news']),
             ('Entities, topics, markers, rewrites', 22, 23, C['loc']),
             ('Validation gates, then Designs 1 to 3', 24, 27, C['ai']),
             ('Writing', 28, 33, C['vio']),
             ('Polish, anonymize, submit', 34, 35, C['bad'])]
    f = Fig('fig13_plan', 1000, 380, 'Plan to the Jan 4 deadline',
            'A Gantt chart of six work blocks from Dec 18, 2026 to Jan 4, 2027.')
    title(f, 'Plan to the ARR deadline (Jan 4, 2027)')
    X0, X1 = 360, 960
    day = (X1 - X0) / 18
    sx = lambda d: X0 + (d - 18) * day
    for d, lab in [(18, 'Dec 18'), (22, 'Dec 22'), (26, 'Dec 26'), (30, 'Dec 30'), (35, 'Jan 4')]:
        f.line(sx(d), 80, sx(d), 330, C['grid'], 1)
        f.text(sx(d), 352, lab, 13, 'middle', fill=C['muted'])
    for i, (lab, a, b, col) in enumerate(tasks):
        y = 100 + i * 38
        f.text(30, y + 18, lab, 15)
        f.rect(sx(a), y + 2, (b - a + 1) * day - 8, 24, '#64748b', 'none', rx=5)
    f.line(sx(36), 80, sx(36), 330, C['bad'], 2, '5 4')
    f.text(sx(36) - 6, 74, 'deadline, end of Jan 4', 13, 'end', 'bold', C['bad'])
    f.save()


if __name__ == '__main__':
    for fn in [fig01_overview, fig02_mechanisms, fig03_predictions, fig04_accounts, fig05_local_specificity,
               fig06_pipeline, fig07_topic_split, fig08_archive_threats, fig09_bio_rates, fig10_designs,
               fig11_yardstick, fig12_reading, fig13_plan]:
        fn()
