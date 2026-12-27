"""Matplotlib figures for the tutorial and the slides.   python3 source/plots.py [name ...]

Each function draws one figure from the numbers in transit_fee_study.py (invented) or annual_published.json (published).
Images are written to ../figures/ as PNG and embedded in the pages by build.py.
"""
import json
import math
import random
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Patch  # noqa: E402

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'figures'
sys.path.insert(0, str(HERE.parent))
import transit_fee_study as study  # noqa: E402

T = json.loads((HERE / 'toy_numbers.json').read_text(encoding='utf-8'))
ANNUAL = json.loads((HERE / 'annual_published.json').read_text(encoding='utf-8'))
BLUE, ORANGE, GREEN, PINK, YELLOW, GREY = '#56B4E9', '#E69F00', '#2ACFA0', '#EC8FC4', '#F0E442', '#9aa0a8'
plt.style.use('dark_background')
plt.rcParams.update({'figure.facecolor': 'black', 'axes.facecolor': 'black', 'savefig.facecolor': 'black', 'font.size': 12.5,
                     'axes.titlesize': 13.5, 'axes.titleweight': 'bold', 'axes.labelsize': 12.5, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.edgecolor': '#c9ccd1', 'grid.color': '#33373d', 'legend.frameon': True, 'legend.facecolor': 'black', 'legend.edgecolor': 'none', 'legend.framealpha': .85,
                     'legend.fontsize': 11.5, 'hatch.linewidth': .8, 'figure.constrained_layout.use': True, 'mathtext.fontset': 'dejavusans'})
KIND = {'opposite stance': (ORANGE, '//'), 'same stance, same reason': (BLUE, ''), 'same stance, different reasons': (GREEN, '..')}
PAIR = {'AF': 'opposite stance', 'AC': 'same stance, same reason', 'AB': 'same stance, different reasons',
        'BC': 'same stance, different reasons', 'CF': 'opposite stance', 'BF': 'opposite stance'}


def legend_patches(kinds):
    return [Patch(facecolor=c, hatch=h, edgecolor='black', label=k) for k, (c, h) in kinds.items()]


def study_design():
    """Units of analysis from passage to period, with the benchmark branch and the campus branch"""
    fig, ax = plt.subplots(figsize=(10, 3.2))
    ax.set(xlim=(0, 100), ylim=(0, 34))
    ax.axis('off')

    def box(x, y, w, h, title, body, col):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=.3,rounding_size=1', fc='#0f1216', ec=col, lw=1.8))
        ax.text(x + 1, y + h - 1, title, va='top', weight='bold', color=col, fontsize=12.5)
        ax.text(x + 1, y + h - 5, body, va='top', fontsize=11, linespacing=1.45)

    def arrow(a, b):
        ax.annotate('', b, a, arrowprops=dict(arrowstyle='-|>', color=GREY, lw=1.6))
    box(1, 10, 14, 14, 'Passage', 'speaker', BLUE)
    box(20, 10, 14, 14, 'Article', 'stance,\nfirst reason', BLUE)
    box(39, 10, 14, 14, 'Article pair', '$E_j$, $Y$', BLUE)
    for x in (15.8, 34.8):
        arrow((x, 17), (x + 3.7, 17))
    arrow((53.8, 18), (59, 25))
    arrow((53.8, 16), (59, 9))
    box(60, 19, 39, 13.5, 'Benchmark branch (labels known)', 'claim family → supported challenge accuracy\nsynthetic period → absolute trend error', GREEN)
    box(60, 1, 39, 13.5, 'Campus branch (labels unknown)', 'year → five-year period → $\\Delta R^*$, $S^*$\nedited copies → false-attribution rate', ORANGE)
    return fig


def annual():
    """Annual mean pairwise cosine distance for Stanford and Brown, 2010 to 2024"""
    fig, ax = plt.subplots(figsize=(9.6, 4.3))
    for name, col, mk, ls in (('stanford', BLUE, 'o', '-'), ('brown', ORANGE, 's', '--')):
        yr, _, d = zip(*ANNUAL[name])
        ax.plot(yr, d, color=col, marker=mk, ls=ls, label=name.capitalize())
        for i in range(3):
            m = np.mean(d[5 * i:5 * i + 5])
            ax.hlines(m, 2009.8 + 5 * i, 2014.2 + 5 * i, color='white', lw=1.2, ls=':')
            ax.text(2012 + 5 * i, .815 if name == 'stanford' else .435, f'mean {m:.3f}', ha='center', color=col, fontsize=11.5)
    for x in (2014.5, 2019.5):
        ax.axvline(x, color='#444', lw=1)
    ax.set(xlabel='year', ylabel='mean pairwise cosine distance $D_{ct}$', ylim=(.4, .86), xticks=range(2010, 2025, 2))
    ax.grid(axis='y')
    ax.legend(loc='center left', bbox_to_anchor=(1, .5))
    return fig


def vectors():
    """Unit vectors of articles A, B, C and F in three dimensions, and the matrix of cosine distances"""
    fig = plt.figure(figsize=(10, 4.7))
    ax = fig.add_subplot(1, 2, 1, projection='3d')
    col = {'A': BLUE, 'B': BLUE, 'C': BLUE, 'F': ORANGE}
    for k in 'ABCF':
        u = study.unit(study.VEC3[k])
        ax.quiver(0, 0, 0, *u, color=col[k], lw=2.4, ls='--' if k == 'F' else '-', arrow_length_ratio=.12)
        ax.text(*(1.12 * x for x in u), k, color=col[k], fontsize=15, weight='bold')
    ax.set(xlim=(0, 1), ylim=(0, 1), zlim=(-.4, .8), xlabel='$x_1$', ylabel='$x_2$', zlabel='$x_3$', title='Unit vectors $e_i/\\|e_i\\|$\nsolid: stance for, dashed: stance against')
    ax.view_init(elev=22, azim=28)
    ax.set_box_aspect(None, zoom=.86)
    for a in (ax.xaxis, ax.yaxis, ax.zaxis):
        a.pane.set_facecolor('#0c0e11')
        a.pane.set_edgecolor('#444')
        a._axinfo['grid']['color'] = '#333'
    ax2 = fig.add_subplot(1, 2, 2)
    M = np.array([[study.cosine_distance(study.VEC3[a], study.VEC3[b]) for b in 'ABCF'] for a in 'ABCF'])
    im = ax2.imshow(M, cmap='viridis', vmin=0, vmax=.65)
    for i in range(4):
        for j in range(4):
            ax2.text(j, i, f'{M[i, j]:.3f}', ha='center', va='center', color='black' if M[i, j] > .4 else 'white', fontsize=12.5)
    ax2.set(xticks=range(4), yticks=range(4), xticklabels='ABCF', yticklabels='ABCF', title='Cosine distance $d_{ij}=1-\\cos(e_i,e_j)$')
    ax2.spines[:].set_visible(False)
    fig.colorbar(im, ax=ax2, shrink=.8, label='cosine distance')
    return fig


def pair_distance():
    """Cosine distance of the six article pairs, coloured by the correct pair label"""
    fig, ax = plt.subplots(figsize=(9.6, 3.7))
    for i, (p, kind) in enumerate(PAIR.items()):
        d, (c, h) = T['geometry']['d3'][p], KIND[kind]
        ax.barh(i, d, color=c, hatch=h, edgecolor='black')
        ax.text(d + .008, i, f'{d:.3f}', va='center', bbox=dict(fc='black', ec='none', pad=1), zorder=5)
    ax.axvline(T['geometry']['D'], color='white', ls=':', lw=1.5)
    ax.text(T['geometry']['D'] + .006, -.72, f'mean $D$ = {T["geometry"]["D"]:.3f}', fontsize=11.5)
    ax.set(yticks=range(6), yticklabels=[f'({p[0]}, {p[1]})' for p in PAIR], xlabel='cosine distance', xlim=(0, .7), ylim=(5.6, -1.05), ylabel='article pair')
    ax.legend(handles=legend_patches(KIND), loc='center left', bbox_to_anchor=(1, .5))
    return fig


def projection():
    """Cosine distances from A before and after projection from six to three dimensions"""
    fig, ax = plt.subplots(figsize=(7.6, 3.6))
    x = np.arange(2)
    for k, (key, lab, c, h) in enumerate((('d6', 'original, 6 dimensions', BLUE, ''), ('d3', 'projected, 3 dimensions', ORANGE, '//'))):
        v = [T['geometry'][key][p] for p in ('AB', 'AF')]
        b = ax.bar(x + (k - .5) * .36, v, .34, color=c, hatch=h, edgecolor='black', label=lab)
        ax.bar_label(b, fmt='%.3f', padding=2)
    ax.set(xticks=x, xticklabels=['(A, B)', '(A, F)'], ylabel='cosine distance', ylim=(0, .66))
    ax.legend(loc='upper left')
    return fig


def retrieval():
    """Reciprocal rank fusion score of each paragraph of article A, and the contents of the two packets"""
    p = T['packets']['A']
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(10.4, 4.1), width_ratios=[1.25, 1])
    s = [p['score'][str(i)] for i in range(1, 10)]
    first = [i in p['first'] for i in range(1, 10)]
    for i, (v, f) in enumerate(zip(s, first), 1):
        ax.bar(i, v, color=BLUE if f else '#5b616b', hatch='' if f else '//', edgecolor='black')
        ax.text(i, v + .03, f'{v:.2f}', ha='center', fontsize=11)
    ax.annotate('author response', (6, .42), (6, .95), ha='center', color=YELLOW, fontsize=11.5, arrowprops=dict(arrowstyle='->', color=YELLOW))
    ax.set(xticks=range(1, 10), xticklabels=[f'¶{i}' for i in range(1, 10)], ylabel='RRF score  $1/r_{lex}+1/r_{cos}$', title='Paragraph scores, article A', ylim=(0, 2.2))
    ax.legend(handles=[Patch(fc=BLUE, label='in the first read'), Patch(fc='#5b616b', hatch='//', ec='black', label='not in the first read')], loc='upper right')
    M = np.array([[1 if i in p['first'] else 2 if i in p[k] else 0 for i in range(1, 10)] for k in ('fixed', 'adaptive')])
    ax2.imshow(M, cmap=ListedColormap(['#16191d', BLUE, GREEN]), aspect=1.6)
    for r in range(2):
        for c in range(9):
            ax2.text(c, r, ['', 'first', 'added'][M[r, c]], ha='center', va='center', color='black', fontsize=7.6, weight='bold')
    ax2.set(xticks=range(9), xticklabels=[f'¶{i}' for i in range(1, 10)], yticks=[0, 1], yticklabels=['fixed', 'adaptive'], title='Packet contents')
    ax2.set_xticks(np.arange(-.5, 9), minor=True)
    ax2.set_yticks([-.5, .5, 1.5], minor=True)
    ax2.grid(which='minor', color='black', lw=3)
    ax2.tick_params(which='both', length=0)
    ax2.spines[:].set_visible(False)
    return fig


def label_matrices():
    """Pair labels under correct labels, one misattribution, and one abstention"""
    names = [('correct', 'Correct labels'), ('A misattributed', 'Article A misattributed'), ('abstain on A', 'Abstention on article A')]
    lab = [{'AB': 2, 'AC': 1, 'AF': 0, 'BC': 2, 'BF': 0, 'CF': 0}, {'AB': 0, 'AC': 0, 'AF': 1, 'BC': 2, 'BF': 0, 'CF': 0}, {'AB': 3, 'AC': 3, 'AF': 3, 'BC': 2, 'BF': 0, 'CF': 0}]
    text = ['$E$=0', '$E$=1\n$Y$=0', '$E$=1\n$Y$=1', '?']
    fig, axes = plt.subplots(1, 3, figsize=(10.4, 4.2))
    cmap = ListedColormap(['black', ORANGE, BLUE, GREEN, '#555b64'])
    for ax, (key, title), L in zip(axes, names, lab):
        M = np.zeros((4, 4), int)
        for p, v in L.items():
            i, j = 'ABCF'.index(p[0]), 'ABCF'.index(p[1])
            M[i, j] = v + 1
            ax.text(j, i, text[v], ha='center', va='center', color='white' if v == 3 else 'black', fontsize=11.5, weight='bold')
        ax.imshow(M, cmap=cmap, vmin=0, vmax=4)
        m = T['pairs'][key]
        ax.set(xticks=range(4), yticks=range(4), xticklabels='ABCF', yticklabels='ABCF', title=title, xlabel=f'$R$ = {m["Y"]}/{m["E"]},   $S^*$ = {m["opposite"]}/{m["definite"]},   unresolved: {m["unresolved"]}')
        ax.set_xticks(np.arange(-.5, 4), minor=True)
        ax.set_yticks(np.arange(-.5, 4), minor=True)
        ax.grid(which='minor', color='#2b2f35', lw=1)
        ax.tick_params(which='both', length=0)
        ax.spines[:].set_visible(False)
    fig.legend(handles=[Patch(fc=ORANGE, label='opposite stance'), Patch(fc=BLUE, label='same stance, same reason'), Patch(fc=GREEN, label='same stance, different reasons'), Patch(fc='#555b64', label='unresolved')], loc='outside lower center', ncols=4)
    return fig


def interaction():
    """Interaction plot for the two-by-two factorial design"""
    f = T['factorial']
    fig, ax = plt.subplots(figsize=(7.8, 4))
    for a, b, lab, c, mk, ls in (('S0', 'S1', 'single agent (S)', BLUE, 'o', '-'), ('T0', 'T1', 'lead + verifier (T)', GREEN, '^', '--')):
        ax.plot([0, 1], [f[a], f[b]], color=c, marker=mk, ls=ls, ms=9, lw=2.2, label=lab)
        up = c == GREEN
        ax.text(-.05, f[a] + (.008 if up else -.012), f'{a[0]}$_0$ = {f[a]:.2f}', ha='right', color=c, va='center')
        ax.text(1.05, f[b], f'{b[0]}$_1$ = {f[b]:.2f}', color=c, va='center')
    ax.set(xticks=[0, 1], xticklabels=['fixed', 'adaptive'], xlabel='retrieval factor', ylabel='supported challenge accuracy', xlim=(-.42, 1.42), ylim=(.55, .9))
    ax.grid(axis='y')
    ax.legend(title='second-reader factor', loc='upper left')
    return fig


def outcome_matrix():
    """Scripted outcome of each workflow on three versions of article A"""
    arms = ['S0', 'T0', 'V0', 'S1', 'T1', 'V1', 'Full']
    vers = [('A', 'as written'), ('A-early', 'response before quotation'), ('A-missing', 'response unavailable')]
    fig, ax = plt.subplots(figsize=(9.6, 3))
    M = np.zeros((3, 7), int)
    for r, (v, _) in enumerate(vers):
        for c, a in enumerate(arms):
            res = T['trace']['pair'][f'{v}|{a}']
            target = 'unresolved' if v == 'A-missing' else 'same stance, different reasons'
            M[r, c] = 2 if res == target else 1 if res == 'unresolved' else 0
            ax.text(c, r, ('correct\nabstention' if v == 'A-missing' else 'correct') if M[r, c] == 2 else 'abstention' if M[r, c] == 1 else 'mis-\nattribution', ha='center', va='center', color='black', fontsize=10.5, weight='bold')
    ax.imshow(M, cmap=ListedColormap([ORANGE, GREY, GREEN]), aspect='auto', vmin=0, vmax=2)
    ax.set(xticks=range(7), xticklabels=['S$_0$', 'T$_0$', 'V$_0$', 'S$_1$', 'T$_1$', 'V$_1$', 'Full'], yticks=range(3), yticklabels=[n for _, n in vers])
    ax.set_xticks(np.arange(-.5, 7), minor=True)
    ax.set_yticks(np.arange(-.5, 3), minor=True)
    ax.grid(which='minor', color='black', lw=4)
    ax.tick_params(which='both', length=0)
    ax.xaxis.tick_top()
    ax.spines[:].set_visible(False)
    return fig


def peer_verdict():
    """Acceptance rate of valid and corrupted records under each peer verdict"""
    fig, ax = plt.subplots(figsize=(8, 3.9))
    for k, (v, c, h) in enumerate((('supported', BLUE, ''), ('contradicted', ORANGE, '//'))):
        n = [study.VERDICT[r, v][0] for r in ('valid', 'corrupted')]
        b = ax.bar(np.arange(2) + (k - .5) * .36, [x / 72 for x in n], .34, color=c, hatch=h, edgecolor='black', label=f'"{v}"')
        ax.bar_label(b, labels=[f'{x}/72 = {x / 72:.3f}' for x in n], padding=2, fontsize=11.5)
    ax.set(xticks=[0, 1], xticklabels=['valid record\n(correct action: accept)', 'corrupted record\n(correct action: reject and repair)'], ylabel='acceptance rate', ylim=(0, 1.12))
    ax.legend(title='randomized peer verdict', loc='upper right')
    return fig


def weights():
    """Pair weight and sampling weight of the six sampled pairs"""
    rows = T['sample']['rows']
    fig, ax = plt.subplots(figsize=(9, 3.8))
    x = np.arange(6)
    b1 = ax.bar(x - .19, [r['a'] for r in rows], .36, color='#7b828c', edgecolor='black', label='pair weight $a_p$')
    b2 = ax.bar(x + .19, [r['w'] for r in rows], .36, color=[BLUE if r['k'] == 'H' else ORANGE for r in rows], hatch='//', edgecolor='black', label='sampling weight $a_p/\\pi_p$')
    ax.bar_label(b1, fmt='%.3f', fontsize=10.5, padding=2)
    ax.bar_label(b2, fmt='%.3f', fontsize=10.5, padding=2)
    ax.set(xticks=x, xticklabels=[f'{r["id"]}\nstratum {r["k"]}, $\\pi_p$={r["pi"]:.2f}' if False else f'{r["id"]}\n{r["k"]}, year {r["year"]}\n$\\pi_p$ = {r["pi"]:.2f}' for r in rows], ylabel='weight', ylim=(0, .39))
    ax.legend(handles=[Patch(fc='#7b828c', label='pair weight $a_p$'), Patch(fc=BLUE, hatch='//', ec='black', label='sampling weight $a_p/\\pi_p$, stratum H'), Patch(fc=ORANGE, hatch='//', ec='black', label='sampling weight $a_p/\\pi_p$, stratum L')], loc='upper left')
    return fig


def standardization():
    """Cell-level reason diversity, and the pooled and standardized estimates"""
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(10.4, 4), width_ratios=[1.2, 1], sharey=True)
    for (name, (w, e, l)), c, mk, ls, dy in zip(study.CELLS.items(), (BLUE, ORANGE, GREEN), 'o^s', ('-', '--', ':'), (0, 0, .013)):
        ax.plot([0, 1], [e[1], l[1]], color=c, ls=ls, lw=2, zorder=1)
        ax.scatter([0, 1], [e[1], l[1]], s=[e[0] * 6000, l[0] * 6000], color=c, marker=mk, edgecolor='black', zorder=2, label=f'{name}  ($w_j$ = {w:.2f})')
    ax.set(xticks=[0, 1], xticklabels=['early', 'late'], xlim=(-.3, 1.3), ylim=(.33, .78), ylabel='reason diversity $R$', title='Cell values $R_{bj}$\nmarker area = eligible pair mass')
    leg = ax.legend(loc='upper center')
    for h in leg.legend_handles:
        h.set_sizes([70])
    for key, lab, c, mk, ls in (('pooled', 'pooled', ORANGE, 's', '--'), ('star', 'standardized $R^*$', BLUE, 'o', '-')):
        v = T['standard'][key]
        ax2.plot([0, 1], v, color=c, marker=mk, ls=ls, lw=2.4, ms=8, label=f'{lab}: change {v[1] - v[0]:+.3f}')
        ax2.text(1.06, v[1], f'{v[1]:.3f}', color=c, va='center')
        ax2.text(-.06, v[0], f'{v[0]:.3f}', color=c, va='center', ha='right')
    ax2.set(xticks=[0, 1], xticklabels=['early', 'late'], xlim=(-.3, 1.3), title='Two summaries of the same cells')
    ax2.legend(loc='upper center')
    for a in (ax, ax2):
        a.grid(axis='y')
    return fig


def misclassification():
    """True and recorded pair counts when half of the quotations are misattributed"""
    e, l = T['synthetic']['no true change|misattributes half']
    panels = [('True labels, both periods', (100, 100), (100, 100), '200/400 = .500'), ('Recorded, early\n(quotation prevalence .20)', (e['Y_for'], e['E_for']), (e['Y_against'], e['E_against']), '190/400 = .475'),
              ('Recorded, late\n(quotation prevalence .80)', (l['Y_for'], l['E_for']), (l['Y_against'], l['E_against']), '160/400 = .400')]
    fig, axes = plt.subplots(1, 3, figsize=(10.6, 4.4), sharey=True)
    for k, (ax, (title, f, a, r)) in enumerate(zip(axes, panels)):
        f, a = (f, a) if k else ((100, 200), (100, 200))
        for x, (y, n) in ((0, f), (2, a)):
            ax.bar(x, y, color=GREEN, hatch='..', edgecolor='black')
            ax.bar(x, n - y, bottom=y, color=BLUE, edgecolor='black')
            ax.text(x, y / 2, f'{y:.0f}', ha='center', va='center', color='black', weight='bold')
            ax.text(x, y + (n - y) / 2, f'{n - y:.0f}', ha='center', va='center', color='black', weight='bold')
            ax.text(x, n + 5, f'{n:.0f}', ha='center')
        ax.bar(1, 200, color=ORANGE, hatch='//', edgecolor='black')
        ax.text(1, 205, '200', ha='center')
        ax.set(xticks=range(3), xticklabels=['for–for', 'opposite', 'against–\nagainst'], title=title, ylim=(0, 345))
        ax.text(.5, .94, f'$R$ = {r}', transform=ax.transAxes, ha='center', color=YELLOW, fontsize=13)
    axes[0].set_ylabel('number of pairs')
    fig.legend(handles=[Patch(fc=GREEN, hatch='..', ec='black', label='different reasons ($E$=1, $Y$=1)'), Patch(fc=BLUE, label='same reason ($E$=1, $Y$=0)'), Patch(fc=ORANGE, hatch='//', ec='black', label='opposite stance ($E$=0)')], loc='outside lower center', ncols=3)
    return fig


def trend_recovery():
    """Estimated reason diversity in two synthetic histories for four simulated readers"""
    fig, axes = plt.subplots(1, 2, figsize=(10.6, 4.4), sharey=True)
    readers = [('perfect', 'correct labels', GREEN, 'o', '-'), ('misattributes half', 'misattributes 50% of quotations', ORANGE, '^', '--'), ('abstains, differential', 'differential abstention', PINK, 'D', ':'), ('always same', 'always outputs "same reason"', GREY, 'x', '-.')]
    for ax, (w, title) in zip(axes, (('no true change', 'Null history: $\\Delta R$ = 0\nquotation prevalence .20 → .80'), ('true change -.10', 'Shift history: $\\Delta R$ = −.10\nquotation prevalence .50 → .50'))):
        for i, (k, lab, c, mk, ls) in enumerate(readers):
            e, l = T['synthetic'][f'{w}|{k}']
            ax.plot([0, 1], [e['R'], l['R']], color=c, marker=mk, ls=ls, lw=2.2, ms=8, label=lab)
            if 'differential' in k:
                for x, p in ((0, e), (1, l)):
                    ax.vlines(x, p['low'], p['high'], color=c, lw=7, alpha=.35)
            ax.text(1.05, l['R'] + (.016 if k == 'perfect' and w != 'no true change' else -.012 if k == 'misattributes half' and w != 'no true change' else 0), f'{l["R"]:.3f}', color=c, va='center', fontsize=11.5)
        ax.set(xticks=[0, 1], xticklabels=['early', 'late'], xlim=(-.15, 1.28), ylim=(-.04, .58), title=title)
        ax.grid(axis='y')
    axes[0].set_ylabel('estimated pooled $R$')
    axes[0].legend(loc='center', bbox_to_anchor=(.46, .4))
    return fig


def sensitivity():
    """Corrected change as a function of the number of false merges in the late period"""
    fig, ax = plt.subplots(figsize=(8.6, 3.9))
    m = np.arange(0, 21)
    y = ((30 + m - 2) - 38) / 100
    ax.plot(m, y, color=BLUE, lw=2.4)
    ax.axhline(0, color='white', lw=1)
    ax.axhline(-.10, color=GREY, ls=':', lw=1.5)
    ax.text(20, -.095, 'observed change −.10', ha='right', color=GREY, fontsize=11.5, va='bottom')
    ax.plot(10, 0, 'o', color=YELLOW, ms=9)
    ax.annotate('10 false merges:\nchange is 0', (10, 0), (5.2, .035), color=YELLOW, fontsize=11.5, arrowprops=dict(arrowstyle='->', color=YELLOW))
    ax.plot(14, .04, '^', color=ORANGE, ms=10)
    ax.annotate('plan\'s example, 14:\nchange is +.04', (14, .04), (14.7, -.035), color=ORANGE, fontsize=11.5, arrowprops=dict(arrowstyle='->', color=ORANGE))
    ax.set(xlabel='false merges among 100 answered pairs, late period', ylabel='corrected change in $R$', xlim=(0, 20.5), ylim=(-.13, .13), xticks=range(0, 21, 2))
    ax.grid()
    return fig


def decomposition():
    """Composition of article pairs in two periods, and the Kitagawa decomposition of three cases"""
    fig, axes = plt.subplots(1, 3, figsize=(11, 4.1), width_ratios=[1, 1, 1.35])
    for ax, c, title in ((axes[0], .60, 'Early'), (axes[1], .30, 'Late')):
        ax.bar(0, .5, 1 - c, align='edge', color=BLUE, edgecolor='black')
        ax.bar(1 - c, .8, c, align='edge', color=ORANGE, hatch='//', edgecolor='black')
        D = c * .8 + (1 - c) * .5
        ax.axhline(D, color='white', ls='--', lw=1.6)
        ax.text(.02, D + .015, f'$D$ = {D:.3f}', fontsize=12)
        ax.text((1 - c) / 2, .2, f'same\nissue\n$p$ = {1 - c:.2f}', ha='center', va='center', color='black', fontsize=11)
        ax.text(1 - c / 2, .2, f'cross-\nissue\n$p$ = {c:.2f}', ha='center', va='center', color='black', fontsize=11, bbox=dict(fc=ORANGE, ec='none', pad=1))
        ax.set(xlim=(0, 1), ylim=(0, 1), xlabel='share of pairs $p_{bh}$', title=title)
    axes[0].set_ylabel('mean distance $m_{bh}$')
    ax, names = axes[2], ['mix only', 'distance only', 'both']
    x = np.arange(3)
    for k, (key, lab, c, h) in enumerate((('mix', 'composition effect', ORANGE, '//'), ('within', 'rate effect', BLUE, ''))):
        b = ax.bar(x + (k - .5) * .38, [T['mix'][n][key] for n in names], .36, color=c, hatch=h, edgecolor='black', label=lab)
        ax.bar_label(b, fmt='%.3f', padding=2, fontsize=10.5)
    ax.axhline(0, color='white', lw=1)
    ax.set(xticks=x, xticklabels=['only $p$\nchanges', 'only $m$\nchanges', 'both\nchange'], ylabel='contribution to $\\Delta D$', ylim=(-.128, .035), title='Decomposition of $\\Delta D$')
    ax.legend(loc='upper center', ncols=2, fontsize=10.5)
    return fig


def selective():
    """Coverage against selective accuracy, and absolute error in the null history"""
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(10.8, 4.4), width_ratios=[1.35, 1])
    c, a = np.meshgrid(np.linspace(.6, 1, 200), np.linspace(.75, 1, 200))
    cs = ax.contour(c, a, c * a, levels=[.60, .65, .70, .75, .80, .85, .90], colors=GREY, linewidths=1, linestyles='--')
    ax.clabel(cs, fmt='%.2f', fontsize=10)
    sty = {'Full': (ORANGE, 's', 'Full', (-10, -4), 'right'), 'S1': (BLUE, 'o', 'S$_1$', (9, -9), 'left'), 'T1': (GREEN, '^', 'T$_1$', (-10, 2), 'right'), 'T1 strict': (PINK, 'D', 'T$_1$ strict', (11, -4), 'left')}
    for k, (col, mk, lab, off, ha) in sty.items():
        r = T['table'][k]
        ax.plot(r['cov'], r['acc_answered'], mk, color=col, ms=10)
        ax.annotate(lab, (r['cov'], r['acc_answered']), off, textcoords='offset points', color=col, ha=ha, weight='bold')
    ax.set(xlabel='coverage', ylabel='selective accuracy', title='Dashed: constant supported accuracy', xlim=(.6, 1), ylim=(.75, 1))
    v = [T['table'][k]['drift_err'] for k in sty]
    b = ax2.bar(range(4), v, color=[s[0] for s in sty.values()], hatch=['//', '', '..', 'xx'], edgecolor='black')
    ax2.bar_label(b, fmt='%.3f', padding=2)
    ax2.set(xticks=range(4), xticklabels=[s[2] for s in sty.values()], ylabel='absolute error in $\\Delta R$', title='Null history (true $\\Delta R$ = 0)', ylim=(0, .08))
    return fig


def design_effect():
    """Standard error as a function of the intraclass correlation"""
    fig, ax = plt.subplots(figsize=(8.2, 3.9))
    rho = np.linspace(0, 1, 101)
    ax.plot(rho, np.sqrt(.75 * .25 / 144 * (1 + 5 * rho)), color=BLUE, lw=2.4, label='144 cases in 24 claim families ($m$ = 6)')
    ax.axhline(math.sqrt(.75 * .25 / 144), color=GREY, ls='--', label='144 independent cases')
    ax.axhline(math.sqrt(.75 * .25 / 24), color=ORANGE, ls=':', lw=2, label='24 independent cases')
    ax.plot(.6, T['uncertainty']['se'], 'o', color=YELLOW, ms=9)
    ax.annotate('$\\rho$ = .6: SE = .072,\neffective sample size 36', (.6, T['uncertainty']['se']), (.63, .049), color=YELLOW, fontsize=11.5, arrowprops=dict(arrowstyle='->', color=YELLOW))
    ax.set(xlabel='intraclass correlation $\\rho$', ylabel='standard error of accuracy', xlim=(0, 1), ylim=(.025, .108))
    ax.grid()
    ax.legend(loc='upper left', fontsize=11)
    return fig


def bootstrap():
    """Bootstrap distributions of the difference between T1 and Full"""
    fam = [x - y for x, y in zip(study.family_scores('T1'), study.family_scores('Full'))]
    ok = lambda n, c, f: int(study.outcome(study.CHALLENGE[n], c, f) == c)
    row = [ok('T1', c, f) - ok('Full', c, f) for c in study.CLASSES for f in study.FAMILIES] * 2
    rng = random.Random(2026)
    A = [sum(rng.choice(fam) for _ in fam) / 72 for _ in range(4000)]
    B = [sum(rng.choice(row) for _ in row) / 144 for _ in range(4000)]
    fig, ax = plt.subplots(figsize=(8.8, 4))
    bins = np.arange(-.3, .42, 1 / 72)
    ax.hist(B, bins, color=ORANGE, alpha=.55, hatch='//', edgecolor='black', label='rows resampled as independent (each case listed twice)')
    ax.hist(A, bins, color=BLUE, histtype='step', lw=2.4, label='claim families resampled')
    for (lo, hi), c, y in ((T['bootstrap']['Full']['family'], BLUE, 990), (T['bootstrap']['Full']['variants'], ORANGE, 930)):
        ax.plot([lo, hi], [y, y], color=c, lw=4, solid_capstyle='butt')
        ax.text(hi + .008, y, f'95% [{lo:+.3f}, {hi:+.3f}]', va='center', color=c, fontsize=11)
    ax.axvline(0, color='white', lw=1)
    ax.axvline(.05, color=YELLOW, ls='--', lw=1.4)
    ax.text(.053, 1075, 'five-point threshold', color=YELLOW, fontsize=11)
    ax.set(xlabel='accuracy difference, T$_1$ − Full', ylabel='bootstrap draws', xlim=(-.22, .44), ylim=(0, 1330))
    ax.legend(loc='upper left', fontsize=10.5)
    return fig


def equivalence():
    """Four confidence intervals and the equivalence margin of plus or minus .05"""
    fig, ax = plt.subplots(figsize=(9.6, 3.6))
    ax.axvspan(-.05, .05, color=GREEN, alpha=.18)
    ax.axvline(0, color='white', lw=1, ls=':')
    rows = [((-.12, -.06), 'larger than five points', ORANGE, 's'), ((-.09, -.02), 'inconclusive (sign negative)', YELLOW, '^'), ((-.09, .07), 'inconclusive (imprecise)', PINK, 'D'), ((-.03, .02), 'practically flat', GREEN, 'o')]
    for i, ((lo, hi), lab, c, mk) in enumerate(rows):
        m = (lo + hi) / 2
        ax.errorbar(m, i, xerr=[[m - lo], [hi - m]], color=c, marker=mk, ms=9, capsize=5, lw=2.4)
        ax.text(.085, i, lab, color=c, va='center')
    ax.set(yticks=range(4), yticklabels=['1', '2', '3', '4'], ylim=(3.6, -.7), xlim=(-.14, .2), ylabel='example', xlabel='change in $R$, late − early (95% confidence interval)', xticks=[-.10, -.05, 0, .05])
    ax.text(0, -.45, 'equivalence margin ±.05', ha='center', color=GREEN, fontsize=11.5)
    return fig


def zero_failures():
    """Upper 95 percent confidence bound on a failure rate when no failure is observed"""
    fig, ax = plt.subplots(figsize=(7.8, 3.6))
    n = np.arange(1, 101)
    ax.plot(n, 1 - .05 ** (1 / n), color=BLUE, lw=2.4)
    for k, dx, dy in ((6, 5, .06), (60, 3, .08)):
        u = 1 - .05 ** (1 / k)
        ax.plot(k, u, 'o', color=YELLOW, ms=8)
        ax.annotate(f'$n$ = {k}: {u:.2f}', (k, u), (k + dx, u + dy), color=YELLOW, arrowprops=dict(arrowstyle='->', color=YELLOW))
    ax.set(xlabel='sampled pairs with zero observed failures, $n$', ylabel='upper bound on failure rate', ylim=(0, 1), xlim=(0, 100))
    ax.grid()
    return fig


FIGURES = {f.__name__: f for f in (study_design, annual, vectors, pair_distance, projection, retrieval, label_matrices, interaction, outcome_matrix, peer_verdict, weights,
                                   standardization, misclassification, trend_recovery, sensitivity, decomposition, selective, design_effect, bootstrap, equivalence, zero_failures)}

if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    for name in sys.argv[1:] or FIGURES:
        fig = FIGURES[name]()
        fig.savefig(OUT / f'{name}.png', dpi=160, bbox_inches='tight', pad_inches=.12)
        plt.close(fig)
    print(f'{len(sys.argv[1:] or FIGURES)} figures written to {OUT.name}/')
