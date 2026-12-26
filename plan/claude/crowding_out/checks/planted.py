"""Does the word score recover a loss we plant? Deletes whole statements from original columns. CPU, seconds. Also counts statements a column."""
from common import *
s, X, N = drafts(('4b',)); r = np.random.default_rng(11); rows = []
for a in s.index:
    st = statements(s.loc[a], N[a]); body = ' '.join(re.sub(r'\s+', ' ', p) for p in s.kept_paragraphs[a])
    G = [{stem(w) for w in toks(x) if (len(w) > 3 or w.isdigit()) and w not in STOP} for x in st]; c = collections.Counter(w for g in G for w in g)
    U = [{w for w in g if c[w] == 1} for g in G]; gone = r.random(len(st)) < .10; t = body
    for x, g in zip(st, gone):
        if g: t = t.replace(x, ' ')
    T = set(map(stem, toks(t)))
    rows += [(a, bool(g), np.mean([w in T for w in u])) for u, g in zip(U, gone) if u]
d = pd.DataFrame(rows, columns=['a', 'gone', 'kept'])
print('statements deleted %.1f%%; score falls %.1f points; a deleted statement still scores %.2f' % (100 * d.gone.mean(), 100 * (1 - d.kept.mean()), d[d.gone].kept.mean()))
n = pd.Series({a: len(statements(s.loc[a], N[a])) for a in s.index}); w = pd.Series({a: sum(len(x.split()) for x in statements(s.loc[a], N[a])) for a in s.index})
print('statements a column by campus, quartiles:', n.groupby(s.campus).quantile([.25, .5, .75]).unstack().to_dict('index'), '| share of columns with 15 or more: %.2f, 18 or more: %.2f' % ((n >= 15).mean(), (n >= 18).mean()), '| words a statement %.0f' % (w.sum() / n.sum()))
