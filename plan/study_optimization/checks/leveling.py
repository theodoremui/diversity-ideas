"""Does retrieval even out local detail across columns? And what count would we see if own names were lost and nothing replaced them?
CPU, under a minute. Run after masking.py. Totals only. The new-seed drafts are the control: a second notes-only draft should not even anything out."""
import numpy as np, pandas as pd
R = 'data/derived/09_collapse_wild/rewrites/'; z = pd.read_parquet(R + 'rewrite_scores_v8.parquet'); q = pd.read_parquet('plan/study_optimization/local/columns.parquet')
O = z[z['mode'] == 'original'].set_index('article_id'); M = dict(A='draft_notes_only', B='draft_record', C='draft_record_outside'); r = np.random.default_rng(12)
def gini(x): x = np.sort(x, axis=-1); n = x.shape[-1]; return (2 * (x * np.arange(1, n + 1)).sum(-1) / x.sum(-1) - (n + 1)) / n
def ci(b): return '(%.3f to %.3f)' % tuple(np.percentile(b, [2.5, 97.5]))
for lab, camps, ms in (('held out', ['dartmouth', 'upenn', 'utaustin'], ('4b', '8b', 'gemma')), ('Cornell', ['cornell'], ('4b', 'gemma'))):
    ids = list(q[q.campus.isin(camps)].a.unique()); d = {'human': np.stack([(1000 * O.qd / O.words).reindex(ids).to_numpy()] * len(ms))}
    for c, v in M.items(): d[c] = np.stack([(1000 * x.qd / x.words).reindex(ids).to_numpy() for x in (z[(z.model_key == m) & (z['mode'] == v)].set_index('article_id') for m in ms)])
    i = r.integers(len(ids), size=(3000, len(ids))); G = {k: gini(v[:, i]).mean(0) for k, v in d.items()}
    print(f'\n{lab}: {len(ids)} columns. Unevenness of local names per word across columns (Gini, 0 is even)'); [print(f'   {k:6s} {gini(v).mean():.3f} {ci(G[k])}   columns with no local name {np.mean(v == 0):.0%}   SD {v.std(1).mean():.2f}') for k, v in d.items()]
    print('   C minus A', round(gini(d['C']).mean() - gini(d['A']).mean(), 3), ci(G['C'] - G['A']), '| B minus A', ci(G['B'] - G['A']), '| C minus human', ci(G['C'] - G['human']), '| by model C minus A', dict(zip(ms, (gini(d['C']) - gini(d['A'])).round(3))))
s2 = z[(z['mode'] == M['A'] + '|s2')].set_index('article_id'); a1 = z[(z['mode'] == M['A']) & (z.model_key == '4b')].set_index('article_id').reindex(s2.index); c2 = z[(z['mode'] == M['C']) & (z.model_key == '4b')].set_index('article_id').reindex(s2.index)
g = lambda x: gini((x.qd / x.words).to_numpy()); print('\ncontrol, 40 columns, Qwen3 4B: notes only %.3f, notes only again %.3f, five passages %.3f' % (g(a1), g(s2), g(c2)))
h = q[(q.campus != 'cornell') & (q.own >= 2)]; print('\ncore columns (2+ own names), names a draft: total A %.2f C %.2f | own A %.2f C %.2f | count C/A if own names were lost and nothing replaced them: %.3f' % (h.tA.mean(), h.tC.mean(), h.oA.mean(), h.oC.mean(), (h.tA.sum() - (h.oA - h.oC).sum()) / h.tA.sum()))
