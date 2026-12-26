"""How noisy is each outcome, and what is worth paying for: more columns, more drafts or a better score? CPU, under a minute. Totals only."""
from common import *
s, X, N = drafts()
M = ['draft_notes_only', 'draft_record', 'draft_record_outside']
P = json.load(open(R + 'draft_passages.json'))['columns']
df = collections.Counter(); n = 0
for a in s.index: df.update(set(map(stem, toks(' '.join(s.kept_paragraphs[a]))))); n += 1
rows = []
for a in s.index:
    st = statements(s.loc[a], N[a]); q = set(map(stem, toks(P[a]['query'])))
    shown = set(map(stem, toks(' '.join(p['text'] for k in ('record', 'outside') for p in P[a][k]))))
    G = [{stem(w) for w in toks(x) if (len(w) > 3 or w.isdigit()) and w not in STOP} - q for x in st]
    cnt = collections.Counter(w for g in G for w in g)
    U = [{w for w in g if cnt[w] == 1 and w not in shown} for g in G]                     # words only this statement supplies
    for (m, b, mode), t in ((k, v) for k, v in X.items() if k[1] == a and k[2].split('|')[0] in M):
        T = set(map(stem, toks(t))); SS = [set(map(stem, toks(x))) for x in sents(t)]; SS = [x | y for x, y in zip(SS, SS[1:] + [set()])]
        for k, (g, u) in enumerate(zip(G, U)):
            if not u: continue
            idf = {w: np.log(n / df[w]) if df[w] else np.log(n) for w in u}
            rows.append((m, s.campus[a], a, mode, k, len(u), sum(w in T for w in u) / len(u), sum(v for w, v in idf.items() if w in T) / max(1e-9, sum(idf.values())),
                         float(max(len(g & x) / len(g) for x in SS) >= .5)))
d = pd.DataFrame(rows, columns='m campus a mode k n share idf half'.split()); d.to_parquet('plan/claude/local/crowd_noise.parquet')
print(d.groupby(['a', 'k']).ngroups, 'statements,', d.a.nunique(), 'columns; distinctive words a statement: median', d.drop_duplicates(['a', 'k']).n.median())
r = np.random.default_rng(5); ids = list(s.index); wrong = dict(zip(ids, np.roll(ids, 17)))
low = []
for a in ids[::2]:
    T = set(map(stem, toks(X['4b', wrong[a], M[0]]))); st = statements(s.loc[a], N[a])
    for x in st:
        g = {stem(w) for w in toks(x) if (len(w) > 3 or w.isdigit()) and w not in STOP}
        if g: low.append(np.mean([w in T for w in g]))
print('chance level (another column\'s draft): word share %.2f' % np.mean(low))
def paired(z, y, n=49):
    """Mean change per column, SE of the pooled mean for n columns."""
    g = z.dropna(subset=['A', 'B']).assign(x=lambda w: w.B - w.A).groupby('a').x.agg(['sum', 'size']).to_numpy(float)
    b = boot(g, lambda t: t[:, 0].sum() / t[:, 1].sum(), 1500)
    return 100 * g[:, 0].sum() / g[:, 1].sum(), 100 * b.std(), 100 * b.std() * np.sqrt(len(g) / n)
for y in ('share', 'idf', 'half'):
    w = d.pivot_table(index=['m', 'a', 'k'], columns='mode', values=y)
    print(f'\n== {y}: kept in notes-only {100 * w[M[0]].mean():.1f}%')
    for tag, p, q in (('B-A', M[0], M[1]), ('C-A', M[0], M[2]), ('C-B', M[1], M[2])):
        e, se, s49 = paired(w[[p, q]].set_axis(['A', 'B'], axis=1).reset_index(), y); print(f'  {tag} {e:+.1f} (SE {se:.2f}, z {e / se:+.1f}); SE for 49 columns {s49:.2f}')
    for p in M:                                                                         # same prompt, second seed
        z = w[[p, p + '|s2']].dropna().set_axis(['A', 'B'], axis=1).reset_index(); e, se, s49 = paired(z, y)
        zz = z.B - z.A; print(f'  same prompt, new seed, {p}: {e:+.1f} (SE {se:.2f}); statement SD of change {100 * zz.std():.0f}; column SD {100 * z.assign(x=zz).groupby("a").x.mean().std():.1f}')
    for tag, p, q in (('C-A 4b', M[0], M[2]),):
        z = w.loc['4b'][[p, q]].dropna(); print('  statement SD of change, different prompts', round(100 * (z[q] - z[p]).std()), 'column SD', round(100 * (z[q] - z[p]).groupby('a').mean().std(), 1))
    c = w.reset_index().assign(x=lambda t: t[M[2]] - t[M[0]]).groupby(['a', 'm']).x.mean().unstack(); print('  correlation of column changes across models', c.corr().values[np.triu_indices(3, 1)].round(2))
