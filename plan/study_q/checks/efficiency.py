"""Can study Q reach the same precision with fewer drafts? Saved pre-2022 drafts, aggregates only.
A column with none of the writer's own local names adds nothing to Q's main result, and this is known before drafting.
Prints the standard error of C minus A, and of C minus B as a stand-in for related minus unrelated passages, by screening rule.
Run from the repository root (about a minute):
    uv run --frozen --group collapse-wild python plan/study_q/checks/efficiency.py
"""
import json, sys
import numpy as np, pandas as pd
from scipy.stats import norm
sys.path[:0] = ['.']
from src.collapse_wild.local_grounding import candidate_hits
D = 'data/derived/09_collapse_wild/'; R = D + 'rewrites/'
M = {'draft_notes_only': 'A', 'draft_record': 'B', 'draft_record_outside': 'C'}
S = pd.read_parquet(R + 'sample.parquet').set_index('article_id')
S = S[S.campus.isin(['cornell', 'dartmouth', 'upenn', 'utaustin'])]
assert S.year.max() <= 2021
P = json.load(open(R + 'draft_passages.json'))['columns']
U = {c: set().union(*map(set, json.load(open(D + f"lists/{c}_to{2026 if c == 'cornell' else 2021}_consensus_primary.json")).values())) for c in S.campus.unique()}


def names(texts, listed):
    """Listed names in the texts, keeping only the longest when one contains another (as in plan/claude/checks/names4.py)."""
    out = set()
    for h in (candidate_hits(texts, listed) if texts else []):
        h = set(h)
        out |= {e for e in h if not any(e != f and e.lower() in f.lower() for f in h)}
    return out


rows, secs = [], []
for m in ('4b', '8b', 'gemma'):
    X = {}
    for l in open(R + f'rewrites_{m}.jsonl'):
        r = json.loads(l)
        if r['mode'] in M and r['article_id'] in S.index and r['key'].count('|') == 1:
            X[r['article_id'], M[r['mode']]] = r
    for a, c in S.iterrows():
        if any((a, k) not in X for k in 'ABC'):
            continue
        ps = [p['text'] for k in ('record', 'outside') for p in P[a][k]]
        own = names([c.kept_paragraphs[i][s:e] for i, s, e, _ in X[a, 'A']['notes']] + [P[a]['query']], U[c.campus]) - names(ps, U[c.campus])
        hit = {k: set().union(*map(set, candidate_hits([X[a, k]['text']], U[c.campus]))) for k in 'ABC'}
        secs.append((m, a, c.campus, len(own), c.kept_words, np.median([X[a, k].get('seconds', np.nan) for k in 'ABC'])))
        rows += [(m, a, c.campus, len(own), c.kept_words, *(e in hit[k] for k in 'ABC')) for e in own]
d = pd.DataFrame(rows, columns=['m', 'a', 'campus', 'n', 'words', 'A', 'B', 'C']); t = pd.DataFrame(secs, columns=['m', 'a', 'campus', 'n', 'words', 'sec'])
d['CA'] = 100 * (d.C.astype(float) - d.A); d['CB'] = 100 * (d.C.astype(float) - d.B)
u = t.drop_duplicates('a')
print('columns with at least 1, 2, 3 own names:', {c: [f'{(x.n >= k).mean():.0%}' for k in (1, 2, 3)] for c, x in [*u.groupby('campus'), ('all', u)]})
print('median seconds a draft:', t.groupby('m').sec.median().round(1).to_dict())
rng = np.random.default_rng(1)
for tag, keep in (('no screening', lambda x: x.n >= 0), ('at least 1 name', lambda x: x.n >= 1), ('at least 2 names', lambda x: x.n >= 2), ('at least 3 names', lambda x: x.n >= 3),
                  ('at least 2 names, Cornell and UT Austin', lambda x: (x.n >= 2) & x.campus.isin(['cornell', 'utaustin']))):
    k, x = u[keep(u)], d[keep(d)]
    sec = t[keep(t)].groupby('m').sec.median().sum()   # medians, because the Mac slept during one draft
    g = x.groupby('a')[['CA', 'CB']].sum().assign(n=x.groupby('a').size()).reindex(k.a).fillna(0).to_numpy(float)
    print(f'{tag}: {len(k)} saved columns, {k.n.mean():.1f} names a column, C-A {g[:, 0].sum() / g[:, 2].sum():+.1f}')
    for N in (100, 120, 150, 200, 300):
        b = g[rng.integers(len(g), size=(4000, N))].sum(1); b = b[b[:, 2] > 0]
        e = [(b[:, j] / b[:, 2]).std() for j in (0, 1)]
        print(f'   {N} new columns, {N * 9} drafts, {sec * 3 * N / 3600:4.1f} h | standard error C-A {e[0]:.2f}, C-B {e[1]:.2f} | difference detected 80% of the time {2.8 * e[1]:.1f} | chance to confirm no difference within 4 points {max(0, 2 * norm.cdf((4 - 1.96 * e[1]) / e[1]) - 1):.0%}')
