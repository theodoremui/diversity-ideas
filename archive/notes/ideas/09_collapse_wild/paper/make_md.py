"""Write paper_draft_1.md from paper_draft_1.tex, so the two copies never drift apart.

Run after LaTeX has built (it reads paper_draft_1.aux for the numbers of sections, tables and figures).
The LaTeX source is simplified first (numbered headings, figures as an image and a caption, cross-references
as plain numbers), then pandoc writes Markdown and renders the citations from references.bib, and the
result is tidied: the abstract is restored, [[TBD]] brackets are unescaped and figure links point at the
SVG sources in ../images.

Usage, from this folder:  python3 make_md.py
"""
import re
import subprocess
from pathlib import Path

TEX, AUX, OUT = Path('paper_draft_1.tex'), Path('paper_draft_1.aux'), Path('paper_draft_1.md')
TITLE = 'Testing for Knowledge Collapse with New Local Statements in Student Newspapers'


def labels():
    """Label -> number, from \\newlabel{X}{{num}{page}...} lines in the .aux file."""
    out = {}
    for m in re.finditer(r'\\newlabel\{([^}]+)\}\{\{([^}]*)\}', AUX.read_text(encoding='utf-8')):
        out[m.group(1)] = m.group(2)
    return out


def braced(s, i):
    """Return (content, end) of the brace group that opens at s[i] == '{'."""
    depth = 0
    for j in range(i, len(s)):
        if s[j] == '{':
            depth += 1
        elif s[j] == '}':
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
    raise ValueError('unbalanced braces')


def simplify(tex, lab):
    body = tex[tex.index('\\begin{document}'):]
    pre = tex[:tex.index('\\begin{document}')]
    abstract = body[body.index('\\begin{abstract}') + 16:body.index('\\end{abstract}')].strip()
    body = body[body.index('\\end{abstract}') + 14:]

    # Figures: an image followed by an italic caption with the figure's number.
    def fig(m):
        env = m.group(0)
        path = re.search(r'\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}', env).group(1)
        k = env.index('\\caption{') + 8
        cap, _ = braced(env, k)
        lm = re.search(r'\\label\{([^}]+)\}', env)
        num = lab.get(lm.group(1), '?') if lm else '?'
        return f'\\includegraphics{{{path}}}\n\n\\emph{{Figure {num}. {cap}}}\n'
    body = re.sub(r'\\begin\{figure\*?\}.*?\\end\{figure\*?\}', fig, body, flags=re.S)
    body = body.replace('{table*}', '{table}')

    # Table captions get their number.
    def tabcap(m):
        env = m.group(0)
        lm = re.search(r'\\label\{([^}]+)\}', env)
        num = lab.get(lm.group(1), '?') if lm else '?'
        return env.replace('\\caption{', f'\\caption{{Table {num}. ', 1)
    body = re.sub(r'\\begin\{table\}.*?\\end\{table\}', tabcap, body, flags=re.S)

    # Numbered headings: 1, 2, ... before \appendix and A, B, ... after it.
    main, _, app = body.partition('\\appendix')
    def number(part, names):
        out, k = [], 0
        for piece in re.split(r'(\\section\{)', part):
            if piece == '\\section{':
                out.append(f'\\section*{{{names[k]} ')
                k += 1
            else:
                out.append(piece)
        return ''.join(out)
    main = number(main, [str(i) for i in range(1, 50)])
    app = number(app, [chr(ord('A') + i) for i in range(26)])
    body = main + '\\section*{Appendices}\n' + app

    # Cross-references as plain numbers; paragraph heads inline and bold; equations as display math.
    body = re.sub(r'\\ref\{([^}]+)\}', lambda m: lab.get(m.group(1), '?'), body)
    body = re.sub(r'\\paragraph\{([^}]*)\}', r'\\textbf{\1}', body)
    body = re.sub(r'\\begin\{equation\}(.*?)\\end\{equation\}', r'\\[\1\\]', body, flags=re.S)
    body = re.sub(r'\\label\{[^}]+\}', '', body)
    body = body.replace('\\bibliography{references}', '')
    body = body.replace('\\end{document}', '\\section*{References}\n\\end{document}')
    return pre + '\\begin{document}\n' + body, abstract


def main():
    lab = labels()
    tex, abstract = simplify(TEX.read_text(encoding='utf-8'), lab)
    tmp = Path('.md_src.tex')
    tmp.write_text(tex, encoding='utf-8')
    fmt = ('markdown-raw_html-native_divs-native_spans-fenced_divs-bracketed_spans-header_attributes'
           '-link_attributes-raw_attribute-simple_tables-multiline_tables-grid_tables-implicit_figures')
    run = lambda src: subprocess.run(
        ['pandoc', '--from', 'latex', '--to', fmt, '--citeproc', '--bibliography', 'references.bib',
         '--wrap=none'], input=src, capture_output=True, text=True, check=True).stdout
    md = run(tex)
    # The abstract through the same macros (it holds a \tbd).
    macros = tex[:tex.index('\\begin{document}')]
    abs_md = run(macros + '\\begin{document}\n' + abstract + '\n\\end{document}').strip()
    tmp.unlink()

    md = re.sub(r'figures/(fig\d+_[a-z0-9_]+)\.pdf', r'../images/\1.svg', md)
    md = md.replace('\\[\\[', '[[').replace('\\]\\]', ']]')
    abs_md = abs_md.replace('\\[\\[', '[[').replace('\\]\\]', ']]')
    md = re.sub(r'^(#+) ', r'#\1 ', md, flags=re.M)          # sections become level 2
    md = re.sub(r'^: (Table \d+\..*)$', r'*\1*', md, flags=re.M)   # table captions in italics
    md = md.replace('![image](', '![](')
    md = md.replace('\\(', '(').replace('\\)', ')')
    sep = re.compile(r'^\|[\s:|-]+\|$')                     # table rule lines keep their hyphens
    md = '\n'.join(l if sep.match(l) else l.replace('---', '\u2013').replace('--', '\u2013')
                   for l in md.split('\n'))   # en-dashes, as in the PDF
    abs_md = abs_md.replace('--', '\u2013')
    md = re.sub(r'\n{3,}', '\n\n', md).strip() + '\n'
    head = (f'# {TITLE}\n\n'
            '*Paper draft 1, Dec 23, 2026. Anonymous ACL submission. This file is generated from '
            'paper_draft_1.tex by build.sh; edit the .tex file. Every [[TBD: ...]] marks a value that '
            'does not exist yet.*\n\n## Abstract\n\n' + abs_md + '\n\n')
    OUT.write_text(head + md, encoding='utf-8')
    print(f'wrote {OUT}')


if __name__ == '__main__':
    main()
