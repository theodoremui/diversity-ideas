"""Is it a swap inside a draft, and does the total look like the human original's? CPU, under a minute. Run after masking.py. Totals only."""
import sys; sys.path.insert(0, 'plan/claude/crowding_out/checks')
from common import *
q = pd.read_parquet('plan/study_optimization/local/columns.parquet'); s = sample(); norm = lambda t: ' ' + ' '.join(toks(t)) + ' '
U = {c: sorted({norm(x) for v in json.load(open(D + f"lists/{c}_to{2026 if c == 'cornell' else 2021}_consensus_primary.json")).values() for x in v}) for c in CAMPUSES}
o = {}
for a, c in s.iterrows():
    t = norm(' '.join(c.kept_paragraphs)); n = [x for x in U[c.campus] if x in t]; o[a] = (len([x for x in n if not any(x != k and x in k for k in n)]), len(t.split()))
q['tO'] = q.a.map(lambda a: o[a][0]); q['wO'] = q.a.map(lambda a: o[a][1]); h = q[q.campus != 'cornell'].copy()
def ci(x, f, n=3000):
    k = x.a.unique(); g = {a: v for a, v in x.groupby('a')}; v = x.select_dtypes('number').columns; T = np.stack([g[a][v].sum().to_numpy(float) for a in k]); r = np.random.default_rng(2)
    e = f(dict(zip(v, T.sum(0)))); b = [f(dict(zip(v, T[r.integers(len(k), size=len(k))].sum(0)))) for _ in range(n)]; return '%.2f (%.2f to %.2f)' % (e, *np.percentile(b, [2.5, 97.5]))
for m, x in [('all', h)] + list(h.groupby('m')):
    print(m, '| local names a word, against the human original: A', ci(x, lambda t: t['tA'] / t['wA'] / (t['tO'] / t['wO'])), 'C', ci(x, lambda t: t['tC'] / t['wC'] / (t['tO'] / t['wO'])), '| C against A', ci(x, lambda t: t['tC'] / t['wC'] / (t['tA'] / t['wA'])), '| own share kept A', ci(x, lambda t: t['oA'] / t['own']), 'C', ci(x, lambda t: t['oC'] / t['own']))
h['do'] = h.oC - h.oA; h['dp'] = h.pC - h.pA; w = h[h.own > 0]
print('correlation, change in own names with change in names from passages: %.2f' % w.do.corr(w.dp, method='spearman'), '| own names change a draft: borrowed more %.2f (n %d), did not %.2f (n %d)' % (w[w.dp > 0].do.mean(), (w.dp > 0).sum(), w[w.dp <= 0].do.mean(), (w.dp <= 0).sum()))
print('where total names come from, per 100 drafts: own %+.0f, passages %+.0f, all %+.0f' % (100 * w.do.mean(), 100 * w.dp.mean(), 100 * (w.tC - w.tA).mean()))
print('drafts with NO own name available: total A %.2f C %.2f' % (h[h.own == 0].tA.mean(), h[h.own == 0].tC.mean()))
