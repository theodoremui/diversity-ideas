"""Convert the paper's SVG figures to one-page PDFs with headless Chrome.

No SVG converter (rsvg-convert, Inkscape, CairoSVG) is installed on the drafting machine, so this script
wraps each SVG in a small HTML page whose @page size equals the SVG's width and height, and prints it to
PDF with the installed Google Chrome. The figures hold no article text.

Usage, from this folder:
    python3 svg_to_pdf.py ../images/fig14_windows.svg [more.svg ...]

Each input writes a PDF with the same name next to it. Set CHROME to use another Chrome binary.
"""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

CHROME = os.environ.get(
    'CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')


def size(svg_text):
    w = re.search(r'<svg[^>]*\swidth="([0-9.]+)', svg_text)
    h = re.search(r'<svg[^>]*\sheight="([0-9.]+)', svg_text)
    if not (w and h):
        raise SystemExit('SVG lacks width and height attributes')
    return float(w.group(1)), float(h.group(1))


def convert(svg_path, profile):
    svg_path = Path(svg_path).resolve()
    text = svg_path.read_text(encoding='utf-8')
    w, h = size(text)
    html = (f'<!doctype html><html><head><meta charset="utf-8"><title>{svg_path.stem}</title><style>'
            f'@page{{size:{w}px {h}px;margin:0}}html,body{{margin:0;padding:0}}'
            f'svg{{display:block}}</style></head><body>{text}</body></html>')
    with tempfile.NamedTemporaryFile('w', suffix='.html', delete=False, encoding='utf-8') as f:
        f.write(html)
        page = f.name
    out = svg_path.with_suffix('.pdf')
    subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--no-pdf-header-footer',
                    f'--user-data-dir={profile}', f'--print-to-pdf={out}', f'file://{page}'],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.unlink(page)
    print(f'{svg_path.name} -> {out.name} ({w:.0f} x {h:.0f} px)')


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    with tempfile.TemporaryDirectory() as profile:
        for p in sys.argv[1:]:
            convert(p, profile)
