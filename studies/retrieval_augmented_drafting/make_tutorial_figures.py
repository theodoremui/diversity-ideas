"""Render the tutorial's Matplotlib figures from the portable aggregate extract."""

import json
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FormatStrFormatter


HERE = Path(__file__).resolve().parent
BACKGROUND, INK, MUTED, GRID = '#08090b', '#f3f5f8', '#bcc6d4', '#313943'
MINT, AMBER, VIOLET = '#65e6bd', '#f5c581', '#b5a1ff'
LABEL_BOX = {'facecolor': BACKGROUND, 'edgecolor': 'none', 'pad': 1.5}
CONDITIONS = [('A', 'Source excerpts\nonly', MINT, 'o'), ('D', 'Matched unrelated\npassages', AMBER, 's'), ('C', 'Related passages', VIOLET, 'D')]
MODELS = [('4b', 'Qwen3 4B'), ('8b', 'Qwen3 8B'), ('gemma', 'Gemma 3 4B')]


def point(ax, row, result, color, marker):
    estimate = result['estimate']
    lo, hi = result['interval_95']
    ax.errorbar(estimate, row, xerr=[[estimate - lo], [hi - estimate]], fmt=marker,
                color=color, markersize=6, linewidth=2, capsize=3, zorder=3)


def panel(ax, title, xlabel, rows, limits, ticks):
    ax.set_title(title, loc='left', color=INK, fontweight='bold', fontsize=14, pad=14)
    ax.set_xlabel(xlabel, labelpad=9)
    ax.set(xlim=limits, ylim=(-0.68, len(rows) - 0.32), xticks=ticks,
           yticks=range(len(rows)), yticklabels=rows)
    ax.invert_yaxis()
    ax.set_axisbelow(True)
    ax.grid(axis='x', color=GRID, linewidth=0.8)
    ax.tick_params(axis='both', length=0, pad=7)
    ax.spines[['left', 'top', 'right']].set_visible(False)
    ax.spines['bottom'].set_color(GRID)


def row_value(ax, row, end, value, color):
    ax.annotate(value, (end, row), xytext=(8, 0), textcoords='offset points',
                ha='left', va='center', color=color, fontweight='bold', fontsize=12, bbox=LABEL_BOX)


def setup():
    fig, (left, right_panel) = plt.subplots(1, 2, figsize=(11.5, 4.65))
    fig.subplots_adjust(left=0.20, right=0.965, top=0.79, bottom=0.25, wspace=0.26)
    return fig, left, right_panel


def save(fig, filename, note):
    fig.text(0.20, 0.055, note, color=MUTED, fontsize=10)
    for ext in ('svg', 'png'):
        metadata = {'Date': None} if ext == 'svg' else None
        fig.savefig(HERE / 'images' / f'{filename}.{ext}', dpi=160, metadata=metadata)
    plt.close(fig)


def conditions(pooled):
    fig, left, right = setup()
    panel(left, 'Writer-provided name retention', 'Qualifying names retained (%)',
          [label for _, label, _, _ in CONDITIONS], (73, 91), [75, 80, 85, 90])
    panel(right, 'Local-name density', 'Ratio to source excerpts only', ['', '', ''],
          (0.98, 1.14), [1.00, 1.04, 1.08, 1.12])
    right.xaxis.set_major_formatter(FormatStrFormatter('%.2f'))
    right.axvline(1, color=MUTED, linewidth=1, linestyle='--')
    for row, (arm, _, color, marker) in enumerate(CONDITIONS):
        retained = pooled[f'own kept {arm}']
        point(left, row, retained, color, marker)
        row_value(left, row, retained['interval_95'][1], f"{retained['estimate']:.1f}%", color)
        if arm == 'A':
            right.plot(1, row, marker=marker, color=color, markersize=6, zorder=3)
            row_value(right, row, 1, '1.00', color)
        else:
            density = pooled[f'count {arm}/A']
            point(right, row, density, color, marker)
            row_value(right, row, density['interval_95'][1], f"{density['estimate']:.2f}", color)
    save(fig, 'retention-density', '300 columns · Equal weight per model · 95% column-bootstrap intervals')


def pooled_contrasts(pooled):
    fig, left, right = setup()
    panel(left, 'Paired retention differences', 'Related minus comparison (percentage points)',
          ['vs. source\nexcerpts only', 'vs. matched\nunrelated'], (-9.5, 1), [-8, -6, -4, -2, 0])
    panel(right, 'Paired density ratio', 'Related passages / source excerpts only', [''],
          (0.92, 1.13), [0.95, 1.00, 1.05, 1.10])
    right.xaxis.set_major_formatter(FormatStrFormatter('%.2f'))
    left.axvline(0, color=MUTED, linewidth=1.1, linestyle='--')
    right.axvline(0.95, color=AMBER, linewidth=1.2, linestyle='--')
    right.axvline(1, color=MUTED, linewidth=1, linestyle=':')
    for row, (arm, marker) in enumerate([('A', 'o'), ('D', 's')]):
        result = pooled[f'own C-{arm}']
        point(left, row, result, VIOLET, marker)
        row_value(left, row, result['interval_95'][1], f"{result['estimate']:+.1f}", VIOLET)
    result = pooled['count C/A']
    point(right, 0, result, VIOLET, 'D')
    right.text(result['estimate'], 0.22, f"{result['estimate']:.2f}",
               ha='center', va='center', color=VIOLET, fontweight='bold', fontsize=12, bbox=LABEL_BOX)
    right.annotate('Locked floor', (0.95, 0.51), xytext=(6, 0), textcoords='offset points',
                   ha='left', va='center', color=AMBER, fontsize=10)
    save(fig, 'paired-contrasts', '95% intervals · 10,000 paired column resamples stratified by campus')


def model_contrasts(by_model):
    fig, left, right = setup()
    labels = [label for _, label in MODELS]
    for ax, comparison, arm, rows, marker in [
        (left, 'Related minus source excerpts only', 'A', labels, 'o'),
        (right, 'Related minus matched unrelated', 'D', ['', '', ''], 's'),
    ]:
        panel(ax, comparison, 'Retention difference (percentage points)', rows,
              (-12.5, 5.25), [-12, -9, -6, -3, 0, 3])
        ax.axvline(0, color=MUTED, linewidth=1.1, linestyle='--')
        for row, (key, _) in enumerate(MODELS):
            result = by_model[key][f'own C-{arm}']
            point(ax, row, result, VIOLET, marker)
            row_value(ax, row, result['interval_95'][1], f"{result['estimate']:+.1f}", VIOLET)
    save(fig, 'model-contrasts', 'Descriptive estimates · 95% column-bootstrap intervals · Models were evaluated on the same columns')


def main():
    results = json.loads((HERE / 'results.json').read_text())
    (HERE / 'images').mkdir(exist_ok=True)
    plt.rcParams.update({
        'figure.facecolor': BACKGROUND, 'axes.facecolor': BACKGROUND, 'savefig.facecolor': BACKGROUND,
        'font.family': 'DejaVu Sans', 'font.size': 11, 'text.color': INK, 'axes.labelcolor': MUTED,
        'xtick.color': MUTED, 'ytick.color': INK, 'svg.hashsalt': 'retrieval-augmented-drafting',
    })
    conditions(results['pooled'])
    pooled_contrasts(results['pooled'])
    model_contrasts(results['by_model'])


if __name__ == '__main__':
    main()
