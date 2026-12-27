"""Core sample of columns with two or more own names (the cause test) plus a smaller sample of the rest, drafted only in arms A and C (needed for the count).
Resamples saved held-out columns; B stands in for the unrelated arm. CPU, under a minute. Run after masking.py. Totals only."""
import numpy as np, pandas as pd
R = 'data/derived/09_collapse_wild/rewrites/'; z = pd.read_parquet(R + 'rewrite_scores_v8.parquet'); q = pd.read_parquet('plan/study_optimization/local/columns.parquet'); q = q[q.campus != 'cornell']
O = z[z['mode'] == 'original'].set_index('article_id'); ids = list(q.a.unique()); T = []
for m in ('4b', '8b', 'gemma'):
    t = pd.DataFrame({'qO': O.qd.reindex(ids), 'wO': O.words.reindex(ids)})
    for c, v in dict(A='draft_notes_only', B='draft_record', C='draft_record_outside').items():
        x = z[(z.model_key == m) & (z['mode'] == v)].set_index('article_id'); t['q' + c], t['w' + c] = x.qd.reindex(ids), x.words.reindex(ids)
    T.append(t.join(q[q.m == m].set_index('a')[['own', 'oA', 'oB', 'oC']]).to_numpy(float))
T = np.stack(T, 1); n = T[:, 0, 8]; r = np.random.default_rng(8); f = lambda s, i, k: ((s[..., i] / s[..., i + 1]) / (s[..., k] / s[..., k + 1])).mean(-1); own = lambda s, i, j: 100 * ((s[..., i] - s[..., j]) / s[..., 8]).mean(-1)
for lab, k in (('all', n >= 0), ('no own name', n == 0), ('one', n == 1), ('two or more', n >= 2)):
    b = T[k][r.integers(k.sum(), size=(4000, k.sum()))].mean(1); e = T[k].mean(0); ci = lambda x: '(%.2f to %.2f)' % tuple(np.percentile(x, [2.5, 97.5]))
    print(f'{lab:12s} {k.sum():3d} columns: count C against A {f(e, 6, 2):.2f} {ci(f(b, 6, 2))}, C against human {f(e, 6, 0):.2f} {ci(f(b, 6, 0))}, A against human {f(e, 2, 0):.2f}', '' if lab == 'no own name' else f'| own names C-A {own(e, 11, 9):+.1f}')
hi = n >= 2; W = hi.mean(); print('\nShare of columns with two or more: %.0f%%.  SE of weighted counts in percent, own names in points' % (100 * W))
for a, b0 in ((150, 0), (150, 60), (150, 90), (180, 60), (120, 80)):
    x = T[hi][r.integers(hi.sum(), size=(4000, a))].mean(1); core = x
    if b0: y = T[~hi][r.integers((~hi).sum(), size=(4000, b0))].mean(1); s = W * x + (1 - W) * y
    else: s = x
    e = f(s, 6, 2); lo = e - 1.96 * e.std(); print(f'{a} core + {b0} others: count C/A SE {100 * e.std():.1f}%, estimate {e.mean():.2f}; chance the lower limit clears 0.95 if the count is unchanged {np.mean(e - e.mean() + 1 - 1.96 * e.std() > .95):.0%}, if as saved {np.mean(lo > .95):.0%}; own C-A weighted {own(s, 11, 9).std():.2f}; core C-D {own(core, 11, 10).std():.2f}, detects {2.8 * own(core, 11, 10).std():.1f}; {a * 9 + b0 * 6} drafts, {(a * 9 + b0 * 6) * 34.5 / 3600:.1f} h')
