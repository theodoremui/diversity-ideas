"""Draw the figures for proposal 09 as SVG files.

Usage (from the repository root):
    python scripts/09_collapse_wild/make_figures.py

Writes notes/ideas/09_collapse_wild/images/*.svg. Every figure is a schematic
except fig09, which plots format counts (share of columns ending with an author
bio) from the archive audit log. No figure shows a grounding or novelty score for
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
            'Four boxes from left to right: the shock, two routes to loss and a route that hides them, the two measures, and the three studies.')
    title(f, 'The study in one picture')
    specs = [('The shock', ['ChatGPT free to all', 'from Nov 30, 2022;', 'search the default in', 'free tools by 2025'], C['ai'], C['ail']),
             ('Routes to loss', ['A: drafting drift', 'B: knowledge thinning', 'retrieval can hide', 'both from counts'], C['bad'], C['badl']),
             ('Two measures', ['grounding: mentions', 'the published record', 'novelty: adds what', 'the record lacks'], C['loc'], C['locl']),
             ('Three studies', ['1: the measure', 'against people', '2: AI drafting on', 'real columns', '3: a field test'], C['op'], C['opl'])]
    x = 30
    for i, (h, lines, col, fill) in enumerate(specs):
        f.box(x, 85, 235, 160, lines, fill, col, size=15, head=h, head_color=col)
        if i < 3:
            f.arrow([(x + 238, 165), (x + 277, 165)], C['line'])
        x += 280
    f.text(560, 285, 'Does student opinion writing keep adding to what the campus paper has published once AI can draft and search,',
           15, 'middle', fill=C['muted'])
    f.text(560, 307, 'or only restate it? We test the measure against people, what models do to real columns, and the field.', 15, 'middle', fill=C['muted'])
    f.save()


# =====================================================================
def fig05_local_specificity():
    f = Fig('fig05_local_specificity', 980, 450, 'What grounding measures',
            'A student column with two of five sentences naming campus-specific things scores 0.40; a generic rewrite scores 0.00.')
    title(f, 'Grounding: the share of sentences with a campus-specific reference',
          'Illustrative sentences, not archive text')
    L, T = C['loc'], C['ink']
    left = [[('The ', T, 0), ('Cornell Health', L, 1), (' wait list hit three weeks.', T, 0)],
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
    f.text(52, 420, 'Sentence with a local reference. A name counts as local if it recurs in the campus\'s news in the', 14, fill=C['muted'])
    f.text(52, 440, "three years around it and is rare at other campuses. Bios, taglines and repeated blocks are removed first.", 14, fill=C['muted'])
    f.save()


# =====================================================================
def fig02_mechanisms():
    f = Fig('fig02_mechanisms', 1000, 470, 'Two kinds of loss',
            'Left: a bell curve whose rare tails are pulled toward the center, for drafting drift. Right: a four-step loop for knowledge thinning, in which AI answers reduce effort and learning, contributions thin and the shared stock shrinks.')
    for x0, h, sub in [(20, 'A. Drafting drift', 'Padmakumar and He 2024; Agarwal et al. 2025'),
                       (520, 'B. Knowledge thinning', 'Peterson 2024; Acemoglu, Kong and Ozdaglar 2026')]:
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
    f.text(cx, base - peak - 12, 'typical, general content', 14, 'middle', fill=C['news'])
    f.text(100, base + 22, 'rare, local', 14, 'middle', 'bold', C['loc'])
    f.text(400, base + 22, 'rare, local', 14, 'middle', 'bold', C['loc'])
    f.arrow([(160, base + 17), (210, base + 17)], C['ai'], 2.5)
    f.arrow([(340, base + 17), (290, base + 17)], C['ai'], 2.5)
    f.text(cx, base + 62, 'model help pulls the text toward the typical', 14, 'middle', fill=C['ai'])
    f.text(40, 428, 'Signature: columns change, spoken quotes do not', 14, weight='bold')
    # loop
    nodes = {'top': (750, 140, ['AI gives tailored', 'answers']),
             'right': (880, 245, ['Less effort,', 'less learning']),
             'bottom': (750, 350, ['Thinner', 'contributions']),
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
    f.text(540, 428, "Signature (Peterson's form): spoken quotes thin too", 14, weight='bold')
    f.save()


# =====================================================================
def fig03_predictions():
    rows = [('B1', 'Novelty agrees with people in all three gate arms', '', 'Study 1, gate'),
            ('C1', 'Search results crowd out the writer, grounding kept', 'R', 'Study 2'),
            ('C2', 'Notes drafting, partial adoption lower net novelty', 'A', 'Study 2'),
            ('C3', 'Polish keeps both counts within 10 percent', '', 'Study 2'),
            ('C4', 'Novelty tracks human claim survival best', '', 'Study 2'),
            ('T1a', 'Grounding falls in opinion vs news (less search)', 'Ab', 'Study 3, co-primary'),
            ('T1b', 'Novelty falls in opinion vs news (less search)', 'Ab', 'Study 3, co-primary'),
            ('T2', 'Novelty yield falls further once search is the default', 'R', 'Secondary'),
            ('T3', 'The same writers add less', 'AB', 'Description'),
            ('T4', 'Occasional writers lose more than regulars', 'AB', 'Description'),
            ('T5', 'Newcomers start lower than earlier newcomers', 'AB', 'Secondary'),
            ('T6', "Students' spoken quotes thin vs faculty quotes", 'b', 'Secondary'),
            ('T7', 'Campuses harder to tell apart, names masked', 'Ab', 'Secondary'),
            ('E1', 'Corroborated institutional content holds up better', 'R', 'Exploratory'),
            ('E2', 'Smaller declines where papers pool more', 'B', 'Descriptive'),
            ('E3', 'Larger declines where models know the campus', 'B', 'Exploratory'),
            ('E4', 'Weaker after AI bans, stronger after licenses', 'ab', 'Exploratory'),
            ('E5', 'Newcomers add less when their record holds less', 'B', 'Exploratory'),
            ('E6', "Less of opinion's new content is corroborated later", '', 'Exploratory')]
    f = Fig('fig03_predictions', 1080, 1010, 'Predictions and the route behind each',
            'A table of the benchmark gate B1, the controlled-study checks C1 to C4, predictions T1a to T7 and E1 to E6, with filled dots where drafting drift (A), knowledge thinning (B) or retrieval predicts the result and hollow dots where it does so only in part.')
    title(f, 'Predictions and the route behind each')
    xa, xb, xr, xt = 600, 700, 800, 860
    f.text(xa, 92, 'Drift (A)', 14, 'middle', 'bold', C['op'])
    f.text(xb, 92, 'Thinning (B)', 14, 'middle', 'bold', C['bad'])
    f.text(xr, 92, 'Retrieval', 14, 'middle', 'bold', C['ai'])
    f.text(xt, 92, 'Study and test', 14, weight='bold', fill=C['muted'])
    group = lambda tid: 0 if tid[0] in 'BC' else (1 if tid[0] == 'T' else 2)
    prev = 0
    for i, (tid, s, src, test) in enumerate(rows):
        g = group(tid)
        y = 130 + i * 40 + 14 * g
        if g != prev:
            f.line(20, y - 31, 1060, y - 31, C['line'], 1.2, '4 4')
            prev = g
        if i % 2 == 0:
            f.rect(20, y - 25, 1040, 40, C['panel'], 'none', rx=4)
        f.text(36, y, tid, 15, weight='bold')
        ww = f.text(82, y, s, 15)
        if ww > xa - 100:
            f.warn.append(f'prediction text too wide: {s}')
        for key, x, col in [('A', xa, C['op']), ('B', xb, C['bad']), ('R', xr, C['ai'])]:
            if key in src:
                f.add(f'<circle cx="{x}" cy="{y - 5}" r="9" fill="{col}"/>')
            elif key.lower() in src:
                f.add(f'<circle cx="{x}" cy="{y - 5}" r="8" fill="#ffffff" stroke="{col}" stroke-width="2.5"/>')
        f.text(xt, y, test, 15, fill=C['muted'])
    f.text(30, 946, 'Filled dot: predicted. Hollow dot: predicted only in part or only under a condition (Section 2.6). E6 tracks invented content.', 14, fill=C['muted'])
    f.text(30, 968, 'B1 and C1 to C4 are fixed in the first freeze. T1a and T1b are co-primary (0.025 each); T2, T5, T6 and T7 form a Holm family.', 14, fill=C['muted'])
    f.text(30, 990, "T3 and T4 are description and E1 to E6 exploratory. T6 tests only Peterson's form of B.", 14, fill=C['muted'])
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
    f = Fig('fig04_accounts', 1120, 500, 'Five accounts and their signatures',
            'A grid of expected changes after spring 2023 in grounding, novelty, student quotes, style markers and volume under drafting drift, knowledge thinning, recycling, polish and selection.')
    title(f, 'Five accounts, five signatures in the data', 'Expected change after spring 2023, relative to the comparison series')
    cols = [('Drafting', 'drift', C['op'], C['opl']), ('Knowledge', 'thinning', C['bad'], C['badl']),
            ('Recycling', 'by search', C['ai'], C['ail']), ('Polish', 'style only', C['fix'], C['fixl']),
            ('Selection', 'who writes', C['vio'], C['viol'])]
    xs = [520, 640, 760, 880, 1000]
    for (h, sub, col, fill), x in zip(cols, xs):
        f.box(x - 56, 80, 112, 56, [sub], fill, col, head=h, head_color=col, size=14)
    rows = [('Grounding, opinion vs news', ['down', 'dot', 'flat', 'flat', 'dot']),
            ('Novelty, opinion vs news', ['down', 'dot', 'down', 'flat', 'dot']),
            ("Students' spoken quotes", ['flat', 'down', 'dot', 'flat', 'dot']),
            ('AI style markers', ['up', 'dot', 'up', 'up', 'dot']),
            ('Number of columns and writers', ['dot', 'dot', 'dot', 'flat', 'dot'])]
    for i, (lab, gl) in enumerate(rows):
        y = 180 + i * 56
        if i % 2 == 0:
            f.rect(20, y - 28, 1080, 56, C['panel'], 'none', rx=4)
        f.text(36, y + 5, lab, 15)
        for x, g in zip(xs, gl):
            _glyph(f, x, y, g)
    f.text(36, 455, 'Recycling also leaves a mark in time: the novelty yield falls further once search becomes the default.', 14, fill=C['muted'])
    f.text(36, 477, "Thinner quotes are Peterson's learning channel; the effort channel lowers what columns add, as drift does.", 14, fill=C['muted'])
    f.text(36, 499, 'Selection by exit lowers volume and leaves columns as local; selection by entry raises volume and thins the average column.', 14, fill=C['muted'])
    y = 539
    _glyph(f, 50, y - 5, 'down'); f.text(80, y, 'falls', 14, fill=C['muted'])
    _glyph(f, 170, y - 5, 'up'); f.text(200, y, 'rises', 14, fill=C['muted'])
    _glyph(f, 300, y - 5, 'flat'); f.text(335, y, 'no change', 14, fill=C['muted'])
    _glyph(f, 460, y - 5, 'dot'); f.text(476, y, 'not diagnostic', 14, fill=C['muted'])
    f.h = 562
    f.save()


# =====================================================================
def fig06_pipeline():
    f = Fig('fig06_pipeline', 1160, 420, 'Scoring one column',
            'A pipeline from column text to two scores: grounding, from same-year campus news lists, and novelty, from statements about documented campus entities that are new to the earlier record.')
    title(f, 'Scoring one column: two outcomes from the same text')
    steps = [('Column text', ['one opinion', 'article'], C['news'], C['newsl']),
             ("Writer's text only", ['drop bios, taglines,', 'repeated blocks'], C['fix'], C['fixl']),
             ('Match names', ['case-insensitive', 'match to the lists'], C['op'], C['opl']),
             ('Grounding test', ['on the same-year', 'campus news list?'], C['loc'], C['locl']),
             ('Grounding', ['mentions the', 'published record'], C['loc'], C['locl'])]
    for i, (h, lines, col, fill) in enumerate(steps):
        x = 30 + i * 226
        f.box(x, 80, 196, 96, lines, fill, col, size=14, head=h, head_color=col)
        if i < 4:
            f.arrow([(x + 198, 128), (x + 224, 128)], C['line'])
    f.box(708, 236, 196, 140, ['a statement about a', 'documented entity', 'that the earlier', 'record does not', 'already contain'],
          C['viol'], C['vio'], size=14, head='Novelty test', head_color=C['vio'])
    f.box(934, 258, 196, 96, ['puts forward what', 'the record lacks'], C['viol'], C['vio'], size=14,
          head='Novelty', head_color=C['vio'])
    f.arrow([(580, 178), (580, 306), (706, 306)], C['line'])
    f.arrow([(906, 306), (932, 306)], C['line'])
    f.text(30, 236, 'The news lists are rebuilt every year from a', 14, fill=C['muted'])
    f.text(30, 256, 'fixed number of stories. The earlier record', 14, fill=C['muted'])
    f.text(30, 276, 'is the 24 months before the piece, with', 14, fill=C['muted'])
    f.text(30, 296, 'fixed-size and news-only versions too.', 14, fill=C['muted'])
    f.text(30, 336, 'A model can invent or retrieve new-looking', 14, fill=C['muted'])
    f.text(30, 356, 'content, so later news must corroborate it', 14, fill=C['muted'])
    f.text(30, 376, 'before any claim that novelty held.', 14, fill=C['muted'])
    f.save()


# =====================================================================
def fig07_topic_split():
    f = Fig('fig07_topic_split', 980, 340, 'Splitting the change by topic',
            'A waterfall: the total change, which is primary, split into a between-topic part and a within-topic part.')
    title(f, 'Splitting the change: what students write about, and how locally', 'Sizes are arbitrary: the split is what the study estimates')
    x0, x1, x2 = 420, 660, 900
    f.text(30, 115, 'Total change', 16, weight='bold')
    f.rect(x0, 95, x2 - x0, 30, C['newsl'], C['ink'], rx=4)
    f.text(30, 185, 'Between-topic part', 16, weight='bold', fill=C['news'])
    f.text(30, 205, 'students write about different subjects', 14, fill=C['muted'])
    f.rect(x0, 165, x1 - x0, 30, '#f3f4f6', C['news'], rx=4)
    f.text(30, 255, 'Within-topic part', 16, weight='bold', fill=C['loc'])
    f.text(30, 275, 'same subject, written less locally', 14, fill=C['muted'])
    f.rect(x1, 235, x2 - x1, 30, C['locl'], C['loc'], rx=4)
    f.line(x1, 125, x1, 235, C['line'], 1.2, '4 4')
    f.line(x2, 125, x2, 235, C['line'], 1.2, '4 4')
    f.text(30, 318, 'The total change is primary, because the topic clusters are coarse; the within-topic part is reported beside it.', 14, fill=C['muted'])
    f.text(30, 336, 'Topic centers are fit on name-masked text from before 2022.', 14, fill=C['muted'])
    f.h = 350
    f.save()


# =====================================================================
def fig09_bio_rates():
    years = list(range(2016, 2027))
    # Share of columns whose last paragraphs read as an author bio (format counts, all years),
    # from data/derived/09_collapse_wild/archive_threats.log, PART 1.
    series = {
        'Cornell': [0.89, 0.80, 0.74, 0.90, 0.93, 0.95, 0.99, 0.95, 0.81, 0.43, 0.13],
        'Penn': [0.71, 0.86, 0.90, 0.78, 0.78, 0.81, 0.95, 0.93, 0.95, 1.00, 0.88],
        'UT Austin': [0.86, 0.90, 0.91, 0.75, 0.72, 0.81, 0.85, 0.84, 0.81, 0.76, 0.83],
        'Dartmouth': [0.03, 0.12, 0.11, 0.11, 0.16, 0.15, 0.19, 0.22, 0.25, 0.28, 0.27],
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
            'Line chart, 2016 to 2026. Cornell falls from about 0.9 to 0.13 after 2024; Penn and UT Austin stay between 0.7 and 1.0; Dartmouth rises from 0.03 to 0.28; seven other papers stay low.')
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
            'Two lanes. Threat 1, text the writer did not write, leads to five steps. Threat 2, changes in how the archive was collected and what it lost, leads to seven steps.')
    title(f, 'Two threats from the archive, and the steps that handle them')
    lanes = [(80, 'Threat 1', ['Text the writer', 'did not write', '', 'bios, taglines,', 'recommendation boxes'],
              ['Remove paragraphs repeated in 3+ articles (MinHash)',
               'Tag end-of-column bios with fixed rules',
               'Score the removed text as a placebo series',
               'Bound the effect by injecting bios into old columns',
               'Flag names first reported after the column date']),
             (340, 'Threat 2', ['The archive changes', 'over time', '', 'extraction rules,', 'coverage, deletions'],
              ['One pipeline, one audit and pinned snapshots',
               'Treat extractor switches as placebo events',
               'Bridge samples for any second source',
               'Keep campus-months with 80%+ coverage, then weight',
               'Compare captured and missing articles (Lee bounds)',
               'Report composition; reweight writer status as a check',
               'Count missing legacy articles by age; thin newer records'])]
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
            'Three panels: opinion versus news around Nov 2022, a slope chart of the same writers before and after, and two cohort lines over writers\' first semesters.')
    W = 345
    heads = [('Design 1: opinion vs news', 'same campus, same month', 'Fails if the sections drift apart', 'for reasons unrelated to AI'),
             ('Design 2: same writers', 'description only; about 50 continue', 'Fails if writers change for', 'other reasons as they age'),
             ('Design 3: newcomer cohorts', 'first semester, same career stage', 'Fails if different kinds of students', 'start writing for other reasons')]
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
    f.text(a, 322, 'grounding or novelty over time', 13, fill=C['muted'])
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
    sx = lambda k: x0 + 50 + (k - 1) / 3 * 250
    f.line(x0 + 40, 290, x0 + 320, 290, C['line'], 1.2)
    f.add(f'<line x1="{x0 + 30}" y1="104" x2="{x0 + 54}" y2="104" stroke="{C["op"]}" stroke-width="3"/>')
    f.text(x0 + 62, 109, 'started 2016 to 2019', 14, weight='bold', fill=C['op'])
    f.add(f'<line x1="{x0 + 30}" y1="128" x2="{x0 + 54}" y2="128" stroke="{C["ai"]}" stroke-width="3" stroke-dasharray="6 4"/>')
    f.text(x0 + 62, 133, 'started 2023 or later', 14, weight='bold', fill=C['ai'])
    f.path(f'M{sx(1)},215 L{sx(2)},192 L{sx(3)},175 L{sx(4)},162', C['op'], 3, head=False)
    f.path(f'M{sx(1)},250 L{sx(2)},238 L{sx(3)},229 L{sx(4)},222', C['ai'], 3, dash='6 4', head=False)
    for k in range(1, 5):
        f.text(sx(k), 310, str(k), 13, 'middle', fill=C['muted'])
    f.text(x0 + 185, 330, 'semester since first column', 13, 'middle', fill=C['muted'])
    f.text(565, 420, "Two further tests: students' spoken quotes in news (T6) and campus distinctiveness with names masked (T7).", 15, 'middle', 'bold')
    f.text(565, 444, 'Shapes are illustrative, not results.', 13, 'middle', fill=C['muted'])
    f.save()


# =====================================================================
def fig11_yardstick():
    f = Fig('fig11_yardstick', 1210, 470, 'A calibrated share of content-generating use',
            'Real columns are rewritten in realistic modes of use and planted at known rates; the drop in novelty per mode gives calibration lines, and under stated assumptions a content-generating line turns an observed change into a calibrated share of content-generating use.')
    title(f, 'Rewritten columns turn a change in novelty into a calibrated share of use', 'Illustrative slopes')
    f.box(30, 185, 150, 64, ['before 2022'], C['newsl'], C['news'], size=14, head='Real columns', head_color=C['news'])
    modes = [('Notes + record', 'search results added', C['ai'], C['ail']),
             ('Notes alone', "from the writer's notes", C['bad'], C['badl']),
             ('Partial', 'one or two paragraphs', C['vio'], C['viol']),
             ('Polish', 'four strengths', C['fix'], C['fixl'])]
    ys = [105, 180, 255, 330]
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
    f.text(890, 392, 'share of columns with content-generating help', 14, 'middle', fill=C['news'])
    f.text(668, 300, 'drop in novelty', 14, 'middle', fill=C['news'], rotate=-90)
    for v in (0, 50, 100):
        xx = X0 + v / 100 * (X1 - X0)
        f.line(xx, Y0, xx, Y0 + 6, C['news'], 1.5)
        f.text(xx, Y0 + 22, f'{v}%', 13, 'middle', fill=C['muted'])
    slopes = [(0.11, 'search', C['ai']), (0.08, 'notes', C['bad']), (0.04, 'partial', C['vio']), (0.01, 'polish', C['fix'])]
    sy = lambda d: Y0 - d / 0.12 * (Y0 - Y1)
    obs = 0.03
    for k, name, col in slopes:
        f.line(X0, Y0, X1, sy(k), col, 3)
        f.text(X1 + 12, sy(k) + 5, name, 15, weight='bold', fill=col)
    s = obs / slopes[0][0]
    x = X0 + s * (X1 - X0)
    f.line(x, sy(obs), x, Y0, C['bad'], 1.5, '3 3')
    f.add(f'<circle cx="{x:.1f}" cy="{sy(obs):.1f}" r="6" fill="{C["bad"]}"/>')
    f.text(x, Y0 + 22, 'calibrated share', 13, 'middle', 'bold', C['bad'])
    f.line(X0, sy(obs), X1, sy(obs), C['ink'], 1.5, '6 4')
    f.text(X1, sy(obs) - 10, 'observed change', 13, 'end', 'bold')
    f.text(30, 432, 'Under the stated assumptions, a content-generating line converts the observed change into a share of columns; a null uses the shallowest.', 14, fill=C['muted'])
    f.text(30, 452, 'Frontier models may remove or add more than the local ones, so the share is called calibrated, not a bound.', 14, fill=C['muted'])
    f.save()


# =====================================================================
def fig12_reading():
    f = Fig('fig12_reading', 1180, 690, 'Reading the result',
            'A simplified decision tree: whether the first stage rose, then the state of novelty (T1b), grounding (T1a) and the fall in novelty yield (T2), leading to description only, loss on both, recycling, new content lost, fewer references, or a bound.')
    title(f, 'Reading the result (simplified)')
    q = lambda x, y, lines: f.box(x - 125, y - 30, 250, 60, lines, '#ffffff', C['ink'], size=14)
    q(590, 100, ['Did the first stage rise in', 'opinion relative to news?'])
    q(700, 215, ['Novelty (T1b)', 'in opinion vs news'])
    q(300, 335, ['Grounding (T1a)', 'in opinion vs news'])
    q(860, 335, ['Grounding (T1a)', 'in opinion vs news'])
    q(450, 455, ['Novelty yield fell', 'further (T2)?'])
    LW = 200
    leaf = lambda x, y, h, lines, col, fill: f.box(x - LW / 2, y - 42, LW, 84, lines, fill, col, size=14, head=h, head_color=col)
    leaf(170, 215, 'Description only', ['no causal reading;', 'all as description'], C['news'], C['newsl'])
    LY = 575
    leaf(120, LY, 'Loss on both', ['less grounding and', 'less novelty'], C['bad'], C['badl'])
    leaf(340, LY, 'Recycling', ['yield fell further', 'once search spread'], C['ai'], C['ail'])
    leaf(560, LY, 'New content lost', ['grounding held;', 'not traced to search'], C['vio'], C['viol'])
    leaf(790, LY, 'Fewer references', ['less grounding;', 'novelty reported apart'], C['op'], C['opl'])
    leaf(1030, LY, 'A bound', ['largest decline the', 'data allow (likeliest)'], C['fix'], C['fixl'])

    def edge(x1, y1, x2, y2, lab, lx=None):
        ym = (y1 + y2) / 2
        f.arrow([(x1, y1), (x1, ym), (x2, ym), (x2, y2 - 2)], C['line'])
        f.text(lx if lx is not None else (x1 + x2) / 2, ym - 7, lab, 13, 'middle', 'bold', C['muted'])
    f.arrow([(590, 130), (590, 155), (170, 155), (170, 171)], C['line'])
    f.arrow([(590, 155), (700, 155), (700, 183)], C['line'])
    f.text(380, 148, 'no', 13, 'middle', 'bold', C['muted'])
    f.text(645, 148, 'yes', 13, 'middle', 'bold', C['muted'])
    edge(700, 245, 300, 305, 'decline')
    edge(700, 245, 860, 305, 'no decline')
    edge(300, 365, 120, LY - 42, 'decline')
    edge(300, 365, 450, 425, 'no decline', lx=390)
    edge(450, 485, 340, LY - 42, 'yes')
    edge(450, 485, 560, LY - 42, 'no')
    edge(860, 365, 790, LY - 42, 'decline')
    edge(860, 365, 1030, LY - 42, 'otherwise')
    f.text(30, 648, 'The binding version is the table in Section 6.3 of the experiments document, which also covers rises, conflicts and gated measures.', 14, fill=C['muted'])
    f.text(30, 670, '"No detectable loss" needs T1a, T1b and T6 all to show no effect; a decline in student quotes (T6) is always its own finding.', 14, fill=C['muted'])
    f.save()


# =====================================================================
def fig13_plan():
    tasks = [('Cornell build: grounding, decision code', 21, 22),
             ('Study 2 rewrites, one model at a time', 21, 27),
             ('Novelty built, committed Dec 25', 21, 25),
             ('Freeze 1, dry run, OSF deposit', 23, 23),
             ('Hand labels: development, then test', 23, 27),
             ('Benchmark and checks C1 to C4', 25, 27),
             ('UC Davis and Oregon news (author)', 21, 27),
             ('Freeze 2, dry run, OSF deposit', 27, 27),
             ('Run starts; pause for post-2022 labels', 27, 28),
             ('Run resumes: gates, designs, tests', 28, 29),
             ('Writing; title chosen by Dec 30', 30, 34),
             ('Anonymize and submit', 35, 35)]
    f = Fig('fig13_plan', 1000, 590, 'Plan to the Jan 4 deadline',
            'A Gantt chart of twelve work blocks from Dec 21, 2026 to Jan 4, 2027, with freezes on Dec 23 and Dec 27 and one run on the held-out campuses after the second, which pauses while the post-2022 items of the gate are labeled.')
    title(f, 'Plan to the ARR deadline (Jan 4, 2027)')
    X0, X1 = 380, 960
    day = (X1 - X0) / 15
    sx = lambda d: X0 + (d - 21) * day
    for d, lab in [(21, 'Dec 21'), (23, 'Dec 23'), (25, 'Dec 25'), (27, 'Dec 27'), (29, 'Dec 29'), (32, 'Jan 1'), (35, 'Jan 4')]:
        f.line(sx(d), 80, sx(d), 545, C['grid'], 1)
        f.text(sx(d), 567, lab, 13, 'middle', fill=C['muted'])
    for i, (lab, a, b) in enumerate(tasks):
        y = 92 + i * 38
        f.text(30, y + 18, lab, 15)
        fill = C['bad'] if 'Freeze' in lab else '#64748b'
        f.rect(sx(a), y + 2, (b - a + 1) * day - 8, 24, fill, 'none', rx=5)
    f.line(sx(36), 80, sx(36), 545, C['bad'], 2, '5 4')
    f.text(sx(36) - 6, 74, 'deadline, end of Jan 4', 13, 'end', 'bold', C['bad'])
    f.save()



if __name__ == '__main__':
    for fn in [fig01_overview, fig02_mechanisms, fig03_predictions, fig04_accounts, fig05_local_specificity,
               fig06_pipeline, fig07_topic_split, fig08_archive_threats, fig09_bio_rates, fig10_designs,
               fig11_yardstick, fig12_reading, fig13_plan]:
        fn()
