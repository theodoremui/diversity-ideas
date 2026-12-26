"""The candidate headline on the project's frozen unit: distinct listed local names per word (qd / words in rewrite_scores_v8.parquet), against the human
original, beside the share of the writer's own names kept. Column bootstrap. CPU, under a minute. Run after masking.py. Totals only."""
import sys; sys.path.insert(0, 'plan/claude/crowding_out/checks')
from common import *
z = pd.read_parquet(R + 'rewrite_scores_v8.parquet'); q = pd.read_parquet('plan/study_optimization/local/columns.parquet'); assert z.year.max() <= 2021
O = z[z['mode'] == 'original'].set_index('article_id'); M = dict(A='draft_notes_only', B='draft_record', C='draft_record_outside')
def table(m, campuses):
    k = [a for a in q[(q.m == m) & q.campus.isin(campuses)].a]; t = pd.DataFrame({'qO': O.qd.reindex(k), 'wO': O.words.reindex(k)})
    for c, v in M.items():
        x = z[(z.model_key == m) & (z['mode'] == v)].set_index('article_id'); t['q' + c], t['w' + c] = x.qd.reindex(k), x.words.reindex(k)
    y = q[q.m == m].set_index('a').reindex(k); return t.join(y[['own', 'oA', 'oB', 'oC']])
F = {'density A / human': lambda t: t['qA'] / t['wA'] / (t['qO'] / t['wO']), 'density B / human': lambda t: t['qB'] / t['wB'] / (t['qO'] / t['wO']), 'density C / human': lambda t: t['qC'] / t['wC'] / (t['qO'] / t['wO']),
     'density C / A': lambda t: t['qC'] / t['wC'] / (t['qA'] / t['wA']), 'own kept A': lambda t: t['oA'] / t['own'], 'own kept B': lambda t: t['oB'] / t['own'], 'own kept C': lambda t: t['oC'] / t['own'], 'own kept C - A': lambda t: (t['oC'] - t['oA']) / t['own']}
def show(label, T):
    ids = sorted(set().union(*[set(t.index) for t in T.values()])); r = np.random.default_rng(3); ix = r.integers(len(ids), size=(3000, len(ids))); est, bs = {}, {}
    for m, t in T.items():
        V = t.reindex(ids).fillna(0); A = V.to_numpy(float); B = A[ix].sum(1); est[m] = {k: f(dict(zip(V, A.sum(0)))) for k, f in F.items()}; bs[m] = {k: f({c: B[:, i] for i, c in enumerate(V)}) for k, f in F.items()}
    print('\n' + label, len(ids), 'columns; models weighted equally')
    for k in F:
        e = np.mean([est[m][k] for m in T]); b = np.mean([bs[m][k] for m in T], 0); print(f'  {k:18s} {e:+.3f} ({np.percentile(b, 2.5):+.3f} to {np.percentile(b, 97.5):+.3f})   ' + '  '.join(f"{m} {est[m][k]:.2f} ({np.percentile(bs[m][k], 2.5):.2f} to {np.percentile(bs[m][k], 97.5):.2f})" for m in T))
    d = np.mean([bs[m]['density C / A'] for m in T], 0) > 1; w = np.mean([bs[m]['own kept C - A'] for m in T], 0) < 0; print('  share of resamples where the count rises AND the own share falls: %.3f' % (d & w).mean())
show('Held out (Dartmouth, Penn, UT Austin)', {m: table(m, CAMPUSES[1:]) for m in ('4b', '8b', 'gemma')})
show('UT Austin and Cornell, the two papers with no pending permission request; Qwen3 8B covers UT Austin only', {'4b': table('4b', ['utaustin', 'cornell']), '8b': table('8b', ['utaustin']), 'gemma': table('gemma', ['utaustin', 'cornell'])})
show('Cornell', {m: table(m, ['cornell']) for m in ('4b', 'gemma')})
# control: light polish should keep both at 1; a title-and-summary draft has a normal count only if names are invented or known
s, X, N = drafts(('4b', 'gemma')); norm = lambda t: ' ' + ' '.join(toks(t)) + ' '
U = {c: {norm(x) for v in json.load(open(D + f"lists/{c}_to{2026 if c == 'cornell' else 2021}_consensus_primary.json")).values() for x in v} for c in CAMPUSES}
P = json.load(open(R + 'draft_passages.json'))['columns']
for mode in ('polish_light', 'polish_persuasive', 'polish_concise'):
    k = n = 0
    for a, c in s.iterrows():
        nt = norm(' . '.join(statements(c, N[a], 1))); src = norm(' . '.join(p['text'] for v in ('record', 'outside') for p in P[a][v])); own = [x for x in U[c.campus] if x in nt]; own = [x for x in own if not any(x != y and x in y for y in own) and x not in src]
        for m in ('4b', 'gemma'):
            if (m, a, mode) in X: t = norm(X[m, a, mode]); k += sum(x in t for x in own); n += len(own)
    print('control,', mode, 'own names kept %.3f of %d' % (k / n, n))
