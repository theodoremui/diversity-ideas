"""Is the loss hidden, what could cause it, and how precise would new columns be? Saved pre-2022 drafts, totals only. CPU, about a minute.
Run from the repository root: uv run --frozen --group collapse-wild python plan/study_optimization/checks/masking.py"""
import sys; sys.path.insert(0, 'plan/claude/crowding_out/checks')
from common import *
s, X, N = drafts(); M = dict(A='draft_notes_only', B='draft_record', C='draft_record_outside'); P = json.load(open(R + 'draft_passages.json'))['columns']
norm = lambda t: ' ' + ' '.join(toks(t)) + ' '
U = {c: sorted({norm(x) for v in json.load(open(D + f"lists/{c}_to{2026 if c == 'cornell' else 2021}_consensus_primary.json")).values() for x in v}) for c in CAMPUSES}
def maximal(ns): return [n for n in ns if not any(n != k and n in k for k in ns)]
rows, col = [], []
for a, c in s.iterrows():
    nt = [norm(x) for x in statements(c, N[a], 1)]; notes = ' '.join(nt); head = norm(P[a]['query']); src = norm(' . '.join(p['text'] for k in ('record', 'outside') for p in P[a][k]))
    cand = [n for n in U[c.campus] if n in notes or n in head]; own = [n for n in maximal(cand) if n not in src]
    for m in ('4b', '8b', 'gemma'):
        if (m, a, M['C']) not in X: continue
        T = {k: norm(X[m, a, v]) for k, v in M.items()}; tot = {k: maximal([n for n in U[c.campus] if n in t]) for k, t in T.items()}
        rep = norm(X[m, a, M['A'] + '|s2']) if (m, a, M['A'] + '|s2') in X else None
        col.append((c.campus, a, m, len(own), *[len(T[k].split()) for k in 'ABC'], *[len(tot[k]) for k in 'ABC'], *[sum(n in T[k] for n in own) for k in 'ABC'], sum(n in src for n in tot['A']), sum(n in src for n in tot['C'])))
        for n in own:
            where = next((i / max(1, len(nt) - 1) for i, x in enumerate(nt) if n in x), np.nan)
            rows.append((c.campus, a, m, n in head, where, len(n.split()), *[n in T[k] for k in 'ABC'], (n in rep) if rep else np.nan))
d = pd.DataFrame(rows, columns='campus a m head where len A B C A2'.split()); q = pd.DataFrame(col, columns='campus a m own wA wB wC tA tB tC oA oB oC pA pC'.split())
d.to_parquet('plan/study_optimization/local/names.parquet'); q.to_parquet('plan/study_optimization/local/columns.parquet')
def ci(x, f, n=2000):
    g = [v.to_numpy(float) for _, v in x.groupby('a')]; r = np.random.default_rng(1); e = f(np.concatenate(g)); b = [f(np.concatenate([g[i] for i in r.integers(len(g), size=len(g))])) for _ in range(n)]
    return '%+.1f (%.1f to %.1f)' % (e, *np.percentile(b, [2.5, 97.5]))
diff = lambda z: 100 * (z[:, 1] - z[:, 0]).mean()
h, qh = d[d.campus != 'cornell'], q[q.campus != 'cornell']
f = lambda x, a, b: ci(x[['a', a, b]].assign(**{a: x[a].astype(float), b: x[b].astype(float)}).pipe(lambda z: z.assign(g=z.a.astype('category').cat.codes)[['g', a, b]].rename(columns={'g': 'a'}).pipe(lambda y: y)), lambda z: 100 * (z[:, 2] - z[:, 1]).mean())
print('C-A', f(h, 'A', 'C'))
print('\nRival 1, draft length: words A %.0f, B %.0f, C %.0f' % tuple(qh[k].mean() for k in ('wA', 'wB', 'wC')), '| ratio C/A by model', (qh.groupby('m').wC.sum() / qh.groupby('m').wA.sum()).round(3).to_dict())
print('Control outcome, names also in the headline: C-A', f(h[h['head']], 'A', 'C'), 'n', h['head'].sum(), '| names only in the notes', f(h[~h['head']], 'A', 'C'), 'n', (~h['head']).sum())
z = h[~h['head']].copy(); z['third'] = pd.cut(z['where'], [-.01, 1 / 3, 2 / 3, 1], labels=['first', 'middle', 'last'])
print('Rival 2, place in the notes:'); [print('   ', t, 'kept in A %.2f' % x.A.mean(), 'C-A', f(x, 'A', 'C'), 'n', len(x)) for t, x in z.groupby('third', observed=True)]
print('\nHidden loss: column-drafts with an own name', (qh.own > 0).sum())
w = qh[qh.own > 0]; lost = w[w.oC < w.oA]; print('  lost own names overall: %d; of these the total local count stayed level or rose in %.0f%%; total rose in %.0f%%' % (len(lost), 100 * (lost.tC >= lost.tA).mean(), 100 * (lost.tC > lost.tA).mean()))
print('  total local names a draft: A %.2f C %.2f; own A %.2f C %.2f; from the passages A %.2f C %.2f' % (w.tA.mean(), w.tC.mean(), w.oA.mean(), w.oC.mean(), w.pA.mean(), w.pC.mean()))
print('  per 1,000 words, total: A %.1f C %.1f' % (1000 * w.tA.sum() / w.wA.sum(), 1000 * w.tC.sum() / w.wC.sum()))
