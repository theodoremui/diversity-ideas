"""Could format changes explain why pieces on the same topics look more alike? Totals by year only, to 2021 outside Cornell."""
import sys
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT / 'src'))
import archive_corpus as C  # noqa: E402
G = ['column', 'op_ed', 'opinion', 'guest_essay', 'viewpoint', 'open_letter']
for c in ('cornell', 'upenn', 'utaustin', 'dartmouth'):
    d = C.drop_reuploads(C.load_desk(C.OPINION_DIR, 'opinion', c, 2014, 2025 if c == 'cornell' else 2021)); d['y'] = d.date.dt.year
    d = d[d.genre.isin(G) & (d.word_count >= 200) & (d.y <= (2025 if c == 'cornell' else 2021))]
    g = d.groupby('y'); t = d.title.fillna('')
    out = pd.DataFrame({'n': g.size(), 'words': g.word_count.median(), 'title_bar': (t.str.contains(r'[|]')).groupby(d.y).mean(), 'title_colon': t.str.contains(':').groupby(d.y).mean(),
                        'writers': d.assign(w=d.authors.map(lambda a: a[0] if a else None)).groupby('y').w.nunique(),
                        'column': (d.genre == 'column').groupby(d.y).mean()})
    print(c); print(out.round(2).to_string())
