"""How many unused Cornell columns have enough note statements for three groups of facts? CPU. Totals only.
Notes are rebuilt with Study 2's own rule. Reads pre-2022 Cornell text only."""
from common import *
import time; t0 = time.time(); sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/09_collapse_wild')]
import rewrite_columns as RC
from src.collapse_wild.grounding import candidate_hits  # noqa: F401
df = RC.campus_corpus('cornell'); print('corpus', round(time.time() - t0), 's', flush=True)
s = RC.load_sample(); used = set(s.article_id); url = df.canonical_url.fillna('') + ' ' + df.original_url.fillna('')
ok = ((df.desk == 'opinion') & df.genre.isin(RC.COLUMN_GENRES) & df.year.between(*RC.YEARS) & (df.authors.map(len) == 1)
      & ~df.authors.map(lambda a: bool(a) and bool(RC.HOUSE_BYLINE.search(a[0]))) & df.kept_words.between(RC.MIN_WORDS, RC.MAX_WORDS) & ~url.str.contains(RC.SATIRE_URL))
p = df[ok & ~df.article_id.isin(used)]; names = RC.load_notes_names('cornell', False)['years']
q = p.sample(200, random_state=1); n = []
for _, c in q.iterrows():
    paras = list(c.kept_paragraphs); spans = RC.build_notes(paras, names.get(str(c.year), set()))
    st = [paras[a][i:j] for a, i, j, _ in spans]; st = [x for x in st if len(x.split()) >= 6]; n.append((len(st), sum(len(x.split()) for x in st) / c.kept_words))
n = np.array(n); print(len(p), 'unused columns by', p.authors.map(lambda a: a[0]).nunique(), 'writers; of 200 checked, share with at least 12, 15, 18 statements:', [(n[:, 0] >= k).mean() for k in (12, 15, 18)], '| notes are %.0f%% of the column in those with 15 or more' % (100 * n[n[:, 0] >= 15, 1].mean()), round(time.time() - t0), 's')
