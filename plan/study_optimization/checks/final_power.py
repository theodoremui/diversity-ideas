"""Chance that each fixed test passes with 150 core and 60 other columns. Resamples saved held-out columns; B stands in for D. CPU, under a minute.
Run after masking.py. Totals only."""
import numpy as np, pandas as pd
R = 'data/derived/09_collapse_wild/rewrites/'; z = pd.read_parquet(R + 'rewrite_scores_v8.parquet'); q = pd.read_parquet('plan/study_optimization/local/columns.parquet'); q = q[q.campus != 'cornell']
O = z[z['mode'] == 'original'].set_index('article_id'); ids = list(q.a.unique()); T = []; r = np.random.default_rng(21)
for m in ('4b', '8b', 'gemma'):
    t = pd.DataFrame({'qO': O.qd.reindex(ids), 'wO': O.words.reindex(ids)})
    for c, v in dict(A='draft_notes_only', B='draft_record', C='draft_record_outside').items():
        x = z[(z.model_key == m) & (z['mode'] == v)].set_index('article_id'); t['q' + c], t['w' + c] = x.qd.reindex(ids), x.words.reindex(ids)
    T.append(t.join(q[q.m == m].set_index('a')[['own', 'oA', 'oB', 'oC', 'tA', 'tC']]).to_numpy(float))
T = np.stack(T, 1); own = T[:, 0, 8]; hi, lo = np.flatnonzero(own >= 2), np.flatnonzero(own < 2); W = len(hi) / len(ids); B = 4000
def core(s):                                                             # s: ... x model x field sums
    k = 100 * ((s[..., 11] - s[..., 9]) / s[..., 8]).mean(-1); obs = ((s[..., 6] / s[..., 7]) / (s[..., 2] / s[..., 3])).mean(-1)
    imp = (((s[..., 12] - s[..., 9] + s[..., 11]) / s[..., 7]) / (s[..., 12] / s[..., 3])).mean(-1); return k, obs, imp, obs - imp
c = lambda x: '(%.3f to %.3f)' % tuple(np.percentile(x, [2.5, 97.5])); e = core(T[hi].sum(0)); b = core(T[hi][r.integers(len(hi), size=(B, len(hi)))].sum(1))
print('saved core columns (%d): own C-A %.1f %s | count C/A %.3f %s | count if nothing replaced the lost names %.3f | gap %.3f %s' % (len(hi), e[0], c(b[0]), e[1], c(b[1]), e[2], e[3], c(b[3])))
s = T[hi][r.integers(len(hi), size=(B, 150))]; k, obs, imp, gap = core(s.sum(1))
print('150 core: own C-A SE %.2f; gap SE %.3f; chance both parts of test 1 pass, as saved %.0f%%, if both are half as large %.0f%%' % (k.std(), gap.std(), 100 * np.mean((k + 1.96 * k.std() < 0) & (gap - 1.96 * gap.std() > 0)), 100 * np.mean((k - k.mean() / 2 + 1.96 * k.std() < 0) & (gap - gap.mean() / 2 - 1.96 * gap.std() > 0))))
cd = 100 * ((s.sum(1)[..., 11] - s.sum(1)[..., 10]) / s.sum(1)[..., 8]).mean(-1); sd = cd.std(); n = r.normal(size=40000) * sd
print('C-D SE %.2f, detects %.1f; ' % (sd, 2.8 * sd) + '; '.join('true %+d: C lower %.0f%%, equal within 4 %.0f%%' % (t, 100 * np.mean(n + t + 1.96 * sd < 0), 100 * np.mean((np.abs(n + t) + 1.645 * sd < 4) & (n + t + 1.96 * sd >= 0))) for t in (0, -2, -3, -4)))
o = T[lo][r.integers(len(lo), size=(B, 60))]; w = np.r_[np.full(150, W / 150), np.full(60, (1 - W) / 60)]; a = np.concatenate([s, o], 1); S = (a * w[None, :, None, None]).sum(1)
ch = ((S[..., 6] / S[..., 7]) / (S[..., 0] / S[..., 1])).mean(-1); print('210 weighted: C against human %.2f, SE %.3f; chance the 90%% interval is inside 0.90 to 1.10: as saved %.0f%%, if truly 1.00 %.0f%%' % (ch.mean(), ch.std(), 100 * np.mean((ch - 1.645 * ch.std() > .9) & (ch + 1.645 * ch.std() < 1.1)), 100 * np.mean(np.abs(ch - ch.mean()) + 1.645 * ch.std() < .1)))
f = lambda i, j: 1000 * a[..., i] / a[..., j]; h, A, C = f(0, 1), f(2, 3), f(6, 7); w3 = w[None, :, None]; hc = h - (w3 * h).sum(1, keepdims=True); sl = lambda y: ((w3 * hc * y).sum(1) / (w3 * hc * hc).sum(1)).mean(-1); d = sl(C) - sl(A)
print('slope C-A %.3f, SE %.3f; chance of an interval below zero as saved %.0f%%, if half as large %.0f%%' % (d.mean(), d.std(), 100 * np.mean(d + 1.96 * d.std() < 0), 100 * np.mean(d - d.mean() / 2 + 1.96 * d.std() < 0)))
