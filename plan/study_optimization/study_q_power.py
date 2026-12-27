"""Chance that study Q's tests pass, from saved UT Austin and Cornell drafts only. Totals only. CPU, under a minute.

It simulates 75 or 150 columns from each campus (150 is the core in force) by resampling the saved core columns (two or more own names). The older
arm with three record passages (B) stands in for D, whose drafts do not exist. Qwen3 8B has no Cornell drafts, so
its Cornell columns are filled in two ways and both are reported:
  borrowed   8B results of randomly chosen UT Austin core columns, independent of the other two models
  copied     for each Cornell column, the average change of the other two models applied to 8B, which makes the three
             models move together and so gives the widest interval
A second table allows for the small number of saved columns: it first redraws the saved columns themselves, so the
true effect varies as much as the saved sample leaves open.

Run from the repository root, after checks/masking.py:
    uv run --frozen --group collapse-wild python plan/study_optimization/study_q_power.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import study_q as Q  # noqa: E402

SIMS, f = 4000, Q.F
z = pd.read_parquet(Q.DERIVED / 'rewrites/rewrite_scores_v8.parquet')
q = pd.read_parquet(Q.HERE / 'local/columns.parquet')
human = z[z['mode'] == 'original'].set_index('article_id')
MODE = dict(A='draft_notes_only', D='draft_record', C='draft_record_outside')


def saved(campus, model):
    k = q[(q.campus == campus) & (q.m == model) & (q.own >= 2)].set_index('a').sort_index()
    T = np.full((len(k), len(Q.FIELDS)), np.nan)
    T[:, f['own']], T[:, f['qO']], T[:, f['wO']] = k.own, human.qd.reindex(k.index), human.words.reindex(k.index)
    for a, mode in MODE.items():
        s = z[(z.model_key == model) & (z['mode'] == mode)].set_index('article_id').reindex(k.index)
        T[:, f['o' + a]], T[:, f['q' + a]], T[:, f['w' + a]] = k['o' + {'A': 'A', 'C': 'C', 'D': 'B'}[a]], s.qd, s.words
    return T


UT = np.stack([saved('utaustin', m) for m in Q.MODELS], 1)
CO = np.stack([saved('cornell', m) if m != '8b' else np.full((14, len(Q.FIELDS)), np.nan) for m in Q.MODELS], 1)
assert UT.shape[0] == 24 and CO.shape[0] == 14 and np.isfinite(UT).all() and np.isfinite(CO[:, [0, 2]]).all()


def draw(r, how, sims, redraw, n_each):
    """Sums over n_each + n_each simulated columns, (sims, model, field)."""
    def pick(n_saved, n):
        if not redraw:
            return r.integers(n_saved, size=(sims, n))
        base = r.integers(n_saved, size=(sims, n_saved))
        return np.take_along_axis(base, r.integers(n_saved, size=(sims, n)), 1)
    u, c = pick(24, n_each), pick(14, n_each)
    C = CO[c].copy()
    if how == 'borrowed':
        C[:, :, 1] = UT[r.integers(24, size=(sims, n_each)), 1] if not redraw else UT[np.take_along_axis(
            u[:, :24], r.integers(24, size=(sims, n_each)), 1), 1]
    else:
        C[:, :, 1] = np.nanmean(CO[:, [0, 2]], 1)[c]
    return UT[u].sum(1) + C.sum(1)


def passes(s, sd, shift=1.0):
    """Shares of simulations in which each part passes, using the sampling SD `sd`. `shift` scales the loss of own
    names from its average (0.5 is half as large)."""
    v = {k: x.mean(-1) for k, x in Q.statistics(s).items()}
    own = v['own C-A'] - (1 - shift) * v['own C-A'].mean()
    loss, held = own + 1.96 * sd['own C-A'] < 0, v['count C/A'] - 1.96 * sd['count C/A'] > Q.COUNT_FLOOR
    return loss.mean(), held.mean(), (loss & held).mean()


print(f'saved core columns: UT Austin {len(UT)}, Cornell {len(CO)}; {SIMS} simulations')
for n_each, how in [(75, 'borrowed'), (75, 'copied'), (150, 'borrowed'), (150, 'copied')]:
    r = np.random.default_rng(5)
    s = draw(r, how, SIMS, False, n_each)
    v = {k: x.mean(-1) for k, x in Q.statistics(s).items()}
    sd = {k: x.std() for k, x in v.items()}
    print(f'\n{2 * n_each} core columns, Qwen3 8B at Cornell {how}')
    print('  own C-A {:+.1f} (SE {:.2f}); count C/A {:.3f} (SE {:.3f}); own C-D SE {:.2f}, detects {:.1f} points'.format(
        v['own C-A'].mean(), sd['own C-A'], v['count C/A'].mean(), sd['count C/A'], sd['own C-D'], 2.8 * sd['own C-D']))
    say = lambda x: 'own names fall %.0f%%, count holds %.0f%%, both %.0f%%' % tuple(100 * np.array(x))  # noqa: E731
    print('  if the saved result is exactly right:', say(passes(s, sd)))
    print('  if the loss is half as large:        ', say(passes(s, sd, .5)))
    n = r.normal(size=200000)
    for true in (1.0, .98, .97, .95):
        print(f'  count part alone, if the true ratio is {true:.2f}: {100 * np.mean(true + n * sd["count C/A"] - 1.96 * sd["count C/A"] > .95):.0f}%')
    w = draw(r, how, SIMS, True, n_each)
    print('  allowing for so few saved columns:   ', say(passes(w, sd)), '| spread of count C/A %.3f' % Q.statistics(w)['count C/A'].mean(-1).std())
    cd, da = sd['own C-D'], sd['own D-A']
    for t in (0, -2, -3, -4):
        e = t + n * cd
        lower = e + 1.96 * cd < 0
        same = ~lower & (np.abs(e) + 1.645 * cd < Q.MARGIN)
        print(f'  cause, true C-D {t:+d}: related cost more {100 * lower.mean():.0f}%, close enough to equal {100 * same.mean():.0f}%, neither {100 * (~lower & ~same).mean():.0f}%')
    print('  "any added text" also needs D-A below zero: SE {:.2f}; chance if D loses 7 points {:.0f}%, 3.5 points {:.0f}%'.format(
        da, *[100 * np.mean(-t + n * da + 1.96 * da < 0) for t in (7, 3.5)]))
