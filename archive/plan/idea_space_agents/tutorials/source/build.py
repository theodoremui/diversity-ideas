"""Builds the five pages from their sources.  Run from anywhere:  python3 source/build.py

Sources may contain   $...$ and $$...$$   TeX, turned into MathML by pandoc
                      [[expression|format]]   a number read from toy_numbers.json (T) or annual_published.json (ANNUAL)
                      <!--fig:name-->   a matplotlib figure, drawn by plots.py and embedded as PNG
                      <!--include:file-->   a style sheet or script
Every page is one self-contained file that works offline.
"""
import base64
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from plots import ANNUAL, FIGURES, OUT, T  # noqa: E402

PAGES = ['index', 'tutorial', 'guide', 'slides_problem', 'slides_experiment']
MATH = re.compile(r'\$\$(.+?)\$\$|\$([^$\n]+?)\$', re.S)
SKIP = re.compile(r'(<script.*?</script>|<style.*?</style>|<pre.*?</pre>|<code>.*?</code>)', re.S)


def number(m):
    expr, _, fmt = m[1].rpartition('|')
    text = format(eval(expr, {'T': T, 'ANNUAL': ANNUAL, 'abs': abs, 'sum': sum}), fmt).replace('-', '−')
    return re.sub(r'^([+−]?)0\.', r'\1.', text)                 # .500, as in the hand-written numbers


def to_mathml(items):
    source = '\n\n'.join(f'{"$$" if d else "$"}{x.strip()}{"$$" if d else "$"}' for d, x in items)
    html = subprocess.run(['pandoc', '--mathml', '-f', 'markdown', '-t', 'html'], input=source, capture_output=True, text=True, check=True).stdout
    found = re.findall(r'<math.*?</math>', html, re.S)
    if len(found) != len(items):
        raise SystemExit(f'pandoc returned {len(found)} equations for {len(items)}')
    return [re.sub(r'<annotation.*?</annotation>', '', f, flags=re.S) for f in found]


def image(m):
    data = base64.b64encode((OUT / f'{m[1]}.png').read_bytes()).decode()
    return f'<img src="data:image/png;base64,{data}" alt="{FIGURES[m[1]].__doc__}">'


def build(name):
    text = (HERE / f'{name}.src.html').read_text(encoding='utf-8')
    text = re.sub(r'\[\[(.+?)\]\]', number, text)              # before scripts are included, so [[ ]] in code is safe
    for _ in range(2):                                            # an included file may include another
        text = re.sub(r'<!--include:([\w.]+)-->', lambda m: (HERE / m[1]).read_text(encoding='utf-8'), text)
    text = re.sub(r'<!--fig:(\w+)-->', image, text)
    images = []                                                     # kept aside, so that $ in image data is not read as TeX
    text = re.sub(r'<img src="data:[^>]+>', lambda m: images.append(m[0]) or f'@@IMG{len(images) - 1}@@', text)
    parts = SKIP.split(text)
    items = [(bool(m[1]), m[1] or m[2]) for p in parts[::2] for m in MATH.finditer(p)]
    done = iter(to_mathml(items)) if items else iter(())
    parts[::2] = [MATH.sub(lambda m: f'<div class="eq">{next(done)}</div>' if m[1] else next(done), p) for p in parts[::2]]
    out = re.sub(r'@@IMG(\d+)@@', lambda m: images[int(m[1])], ''.join(parts))
    if '\u2014' in out:
        raise SystemExit(f'{name}: contains an em-dash')
    (HERE.parent / f'{name}.html').write_text(out, encoding='utf-8')
    print(f'{name}.html  {len(out) // 1024} KB, {len(items)} equations')


if __name__ == '__main__':
    for page in sys.argv[1:] or PAGES:
        build(page)
