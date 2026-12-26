"""Can 200 columns support the two added tests? Same method as power.py: resamples saved statement scores.
Run from the repository root (needs plan/claude/local/nli_*.parquet and the saved drafts):
    uv run --frozen --group collapse-wild python plan/crowding_out/checks/power_upgrades.py
"""
import json
import numpy as np, pandas as pd
from scipy.stats import norm
rng = np.random.default_rng(1)
D = []
for m in ('4b', '8b', 'gemma'):
    d = pd.read_parquet(f'plan/claude/local/nli_{m}.parquet')
    D.append(d.assign(x=(d.C > .5).astype(float) - (d.B > .5), m=m)[['a', 'k', 'm', 'x']])
w = pd.concat(D).pivot(index=['a', 'k'], columns='m', values='x').dropna()
g = [v.values for _, v in w.groupby('a')]


def se(size, n=200):
    return 100 * np.std([np.mean([g[i][rng.integers(len(g[i]), size=size)].mean() for i in rng.integers(len(g), size=n)]) for _ in range(3000)])


both, half, three = se(15), se(7), se(11)
power = lambda effect, s: norm.cdf(abs(effect) / s - 1.96)
print(f'SE in points, 200 columns: all statements {both:.2f}, one half only {half:.2f}, three quarters {three:.2f}')
gap = np.hypot(both, three)
print(f'25% arm against 50% arms: SE about {gap:.2f}; power to see a 2-point step {power(2, gap):.0%}, a 4-point step {power(4, gap):.0%}')
for name, s in (('one long half arm', half), ('both long half arms', both)):
    print(f'long drafts, {name}: power to see a 4-point loss {power(4, s):.0%}; to see a 4-point loss vanish {power(4, np.hypot(s, both)):.0%}')
R = 'data/derived/09_collapse_wild/rewrites/'
S = pd.read_parquet(R + 'sample.parquet').set_index('article_id')
rows = []
with open(R + 'rewrites_4b.jsonl') as f:
    for l in f:
        r = json.loads(l)
        if r['mode'] == 'draft_record_outside' and r['campus'] in ('cornell', 'dartmouth', 'upenn', 'utaustin'):
            c = S.loc[r['article_id']]
            rows.append((sum(len(c.kept_paragraphs[i][s:e].split()) for i, s, e, _ in r['notes']), c.kept_words, len(r['text'].split())))
n, target, got = np.array(rows, float).T
print(f'{len(n)} columns: notes {n.mean():.0f} words, requested {target.mean():.0f}, drafted (Qwen3 4B) {got.mean():.0f}; notes are {np.mean(n / target):.0%} of the requested length, over 80% in {np.mean(n / target > .8):.0%} of columns')
