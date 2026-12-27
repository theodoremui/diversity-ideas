"""Review of the four tests in plan/study_optimization/study_optimization.md. Saved pre-2022 drafts, totals only, CPU, under a minute.
1. What does the second half of test 1 measure? 2. Is the leveling test a separate finding? 3. How do the tests fare at the two papers the study will use?
Run from the repository root, after plan/study_optimization/checks/masking.py:
    uv run --frozen --group collapse-wild python plan/study_q/checks/review_tests.py
"""
import numpy as np, pandas as pd
R = 'data/derived/09_collapse_wild/rewrites/'
z = pd.read_parquet(R + 'rewrite_scores_v8.parquet'); q = pd.read_parquet('plan/study_optimization/local/columns.parquet')
O = z[z['mode'] == 'original'].set_index('article_id'); r = np.random.default_rng(3); B = 4000
MODE = dict(A='draft_notes_only', B='draft_record', C='draft_record_outside')
F = 'qO wO qA wA qB wB qC wC own oA oB oC tA tC'.split(); I = {k: i for i, k in enumerate(F)}


def build(campuses, models):
    ids = list(q[q.campus.isin(campuses) & (q.m == models[0])].a.unique()); T = []
    for m in models:
        t = pd.DataFrame({'qO': O.qd.reindex(ids), 'wO': O.words.reindex(ids)})
        for c, v in MODE.items():
            x = z[(z.model_key == m) & (z['mode'] == v)].set_index('article_id'); t['q' + c], t['w' + c] = x.qd.reindex(ids), x.words.reindex(ids)
        T.append(t.join(q[q.m == m].set_index('a')[['own', 'oA', 'oB', 'oC', 'tA', 'tC']])[F].to_numpy(float))
    return np.stack(T, 1), np.array([q[q.a == a].campus.iloc[0] for a in ids])


g = lambda s, k: s[..., I[k]]
ci = lambda e, b, f='%+.3f': (f + ' (' + f + ' to ' + f + ')') % (e, *np.percentile(b, [2.5, 97.5]))
kept = lambda s: 100 * ((g(s, 'oC') - g(s, 'oA')) / g(s, 'own')).mean(-1)
count = lambda s: (g(s, 'qC') / g(s, 'wC') / (g(s, 'qA') / g(s, 'wA'))).mean(-1)
human = lambda s, k='C': (g(s, 'q' + k) / g(s, 'w' + k) / (g(s, 'qO') / g(s, 'wO'))).mean(-1)
gap = lambda s: count(s) - ((g(s, 'tA') - g(s, 'oA') + g(s, 'oC')) / g(s, 'wC') / (g(s, 'tA') / g(s, 'wA'))).mean(-1)
other = lambda s: ((g(s, 'tC') - g(s, 'oC') - g(s, 'tA') + g(s, 'oA')) / g(s, 'tA') * g(s, 'wA') / g(s, 'wC')).mean(-1)


def slope(y, h, w):
    c = h - (w * h).sum(0) / w.sum(0); return ((w * c * y).sum(0) / (w * c * c).sum(0)).mean(-1)


for name, campuses, models in (('Dartmouth, Penn, UT Austin; three models', ['dartmouth', 'upenn', 'utaustin'], ['4b', '8b', 'gemma']),
                               ('UT Austin; three models', ['utaustin'], ['4b', '8b', 'gemma']),
                               ('UT Austin and Cornell; Qwen3 4B and Gemma', ['utaustin', 'cornell'], ['4b', 'gemma'])):
    T, camp = build(campuses, models); own = T[:, 0, I['own']]; hi, lo = np.flatnonzero(own >= 2), np.flatnonzero(own < 2)
    C = T[hi]; e = C.sum(0); b = C[r.integers(len(hi), size=(B, len(hi)))].sum(1)
    print(f'\n{name}: {len(T)} columns, {len(hi)} core')
    print('  core: own names', ci(kept(e), kept(b), '%+.1f'), '| count C/A', ci(count(e), count(b), '%.2f'), '| count C/human', ci(human(e), human(b), '%.2f'))
    print('  test 1, second half (gap)', ci(gap(e), gap(b)), '| added names that are not the writer\'s own, C minus A, as a share of A\'s names', ci(other(e), other(b)), '| correlation over resamples %.2f' % np.corrcoef(gap(b), other(b))[0, 1])
    x = C[r.integers(len(hi), size=(B, 150))].sum(1); s = count(x).std()
    print('  150 new core columns: SE of count C/A %.3f; chance the 95%% interval stays above 0.95 as saved %.0f%%, if the count is unchanged %.0f%%' % (s, 100 * np.mean(count(x) - 1.96 * s > .95), 100 * np.mean(count(x) - count(x).mean() + 1 - 1.96 * s > .95)))
    all_ = T.sum(0); ba = T[r.integers(len(T), size=(B, len(T)))].sum(1); W = len(hi) / len(T)
    print('  all columns: count C/human', ci(human(all_), human(ba), '%.2f'), '| by model', dict(zip(models, (T.sum(0)[:, I['qC']] / T.sum(0)[:, I['wC']] / (T.sum(0)[:, I['qO']] / T.sum(0)[:, I['wO']])).round(2))))
    xs = np.concatenate([C[r.integers(len(hi), size=(B, 150))] * W / 150, T[lo][r.integers(len(lo), size=(B, 60))] * (1 - W) / 60], 1).sum(1); h = human(xs); s = h.std()
    print('  test 3 with 150 + 60 columns: chance the 90%% interval is inside 0.90 to 1.10 as saved %.0f%%, if truly 1.00 %.0f%%' % (100 * np.mean((h - 1.645 * s > .9) & (h + 1.645 * s < 1.1)), 100 * np.mean(np.abs(h - h.mean()) + 1.645 * s < .1)))
    rate = lambda a, w: 1000 * T[..., a] / T[..., I[w]]
    yA, yC, H = rate(I['qA'], 'wA'), rate(I['qC'], 'wC'), rate(I['qO'], 'wO'); yL = yA + 1000 * (T[..., I['oC']] - T[..., I['oA']]) / T[..., I['wC']]
    w = np.stack([np.bincount(i, minlength=len(T)) for i in r.integers(len(T), size=(2000, len(T)))], 1)[:, :, None].astype(float)
    f = lambda y, ww: slope(y, H, ww); one = np.ones((len(T), 1)); fb = lambda y: np.array([f(y, w[:, k]) for k in range(w.shape[1])])
    print('  test 4, slope C minus A', ci(f(yC, one) - f(yA, one), fb(yC) - fb(yA)), '| slope change from the lost own names alone', ci(f(yL, one) - f(yA, one), fb(yL) - fb(yA)), '| what is left', ci(f(yC, one) - f(yL, one), fb(yC) - fb(yL)))
