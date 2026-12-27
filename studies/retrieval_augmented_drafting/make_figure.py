"""Draw the drafting study overview from saved aggregates, without article text."""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
results = json.loads((HERE / "results.json").read_text())
pooled = results["pooled"]

svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1180 440" role="img" '
    'aria-labelledby="title description">',
    '<title id="title">Local names in retrieval-augmented drafts</title>',
    '<desc id="description">Names from the writer material are retained less often with '
    'related passages. Overall local-name density is higher than with notes alone. '
    'The points are model-averaged estimates and the lines are 95 percent intervals.</desc>',
    '<rect width="1180" height="440" fill="#fff"/>',
    '<g font-family="Arial, Helvetica, sans-serif" fill="#172332">',
    '<text x="24" y="35" font-size="23" font-weight="700">Local detail in the finished draft</text>',
    '<text x="24" y="60" font-size="14" fill="#4b5c6d">300 columns, three models, 2,700 drafts</text>',
    '<text x="225" y="100" font-size="16" font-weight="700">Writer-provided names retained</text>',
    '<text x="225" y="120" font-size="13" fill="#4b5c6d">Percentage of qualifying names</text>',
    '<text x="755" y="100" font-size="16" font-weight="700">All listed local names per word</text>',
    '<text x="755" y="120" font-size="13" fill="#4b5c6d">Ratio to notes only, averaged across models</text>',
]

def left_x(value):
    return 225 + (value - 70) / 20 * 300

def right_x(value):
    return 755 + (value - 0.9) / 0.25 * 300

for tick in (70, 75, 80, 85, 90):
    x = left_x(tick)
    svg.append(f'<line x1="{x}" y1="139" x2="{x}" y2="340" stroke="#e0e6ec"/>')
    svg.append(f'<text x="{x}" y="363" text-anchor="middle" font-size="12">{tick}%</text>')
for tick in (0.90, 0.95, 1.00, 1.05, 1.10, 1.15):
    x = right_x(tick)
    color = "#738598" if tick == 1 else "#e0e6ec"
    svg.append(f'<line x1="{x}" y1="139" x2="{x}" y2="340" stroke="{color}"/>')
    svg.append(f'<text x="{x}" y="363" text-anchor="middle" font-size="12">{tick:.2f}</text>')

rows = [
    ("Notes only", "own kept A", None, "#536d86", 165),
    ("Unrelated passages", "own kept D", "count D/A", "#356c91", 235),
    ("Related passages", "own kept C", "count C/A", "#bf593b", 305),
]
for label, name_key, density_key, color, y in rows:
    svg.append(f'<text x="24" y="{y + 5}" font-size="15">{label}</text>')
    value = pooled[name_key]
    lo, hi = value["interval_95"]
    estimate = value["estimate"]
    svg.append(f'<line x1="{left_x(lo)}" y1="{y}" x2="{left_x(hi)}" y2="{y}" stroke="{color}" stroke-width="3"/>')
    svg.append(f'<circle cx="{left_x(estimate)}" cy="{y}" r="6" fill="{color}"/>')
    svg.append(f'<text x="545" y="{y + 5}" font-size="13">{estimate:.1f}% ({lo:.1f} to {hi:.1f})</text>')
    if density_key:
        value = pooled[density_key]
        lo, hi = value["interval_95"]
        estimate = value["estimate"]
        svg.append(f'<line x1="{right_x(lo)}" y1="{y}" x2="{right_x(hi)}" y2="{y}" stroke="{color}" stroke-width="3"/>')
        svg.append(f'<circle cx="{right_x(estimate)}" cy="{y}" r="6" fill="{color}"/>')
        svg.append(f'<text x="1068" y="{y + 5}" font-size="13">{estimate:.2f}</text>')
    else:
        svg.append(f'<circle cx="{right_x(1)}" cy="{y}" r="6" fill="{color}"/>')
        svg.append(f'<text x="1068" y="{y + 5}" font-size="13">1.00</text>')

svg.extend([
    '<text x="24" y="410" font-size="13" fill="#4b5c6d">Points are estimates; lines are 95% intervals. '
    'Notes-only density is the reference and has no interval.</text>',
    '</g></svg>',
])
(HERE / "results.svg").write_text("\n".join(svg) + "\n")
