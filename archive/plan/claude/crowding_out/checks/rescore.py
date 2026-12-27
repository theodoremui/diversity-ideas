"""Study Q's statement check with the repaired scorer (single sentences as well as three-sentence windows), and whether statements that
the real passages already state survive better. One model per call, about two minutes on the Apple GPU. Usage: rescore.py 4b|8b|gemma | pool"""
from common import *
M = dict(A='draft_notes_only', B='draft_record', C='draft_record_outside'); held = CAMPUSES[1:]
if sys.argv[1] != 'pool':
    import torch, time
    from sentence_transformers import CrossEncoder
    from sklearn.feature_extraction.text import TfidfVectorizer
    m = sys.argv[1]; s, X, N = drafts((m,)); s = s[s.campus.isin(held)]; P = json.load(open(R + 'draft_passages.json'))['columns']
    r = np.random.default_rng(20261225); ids = list(s.index); wrong = dict(zip(ids, np.roll(ids, 1))); pairs, meta = [], []
    for a in ids:                                                        # the same six statements a column as plan/claude/checks/nli.py
        st = statements(s.loc[a], N[a]); st = [st[k] for k in sorted(r.choice(len(st), min(6, len(st)), replace=False))]
        src = {c: X[m, a, v] for c, v in M.items()} | {'wrong': X[m, wrong[a], M['A']]}
        if m == '4b': src['passages'] = ' '.join(p['text'] for k in ('record', 'outside') for p in P[a][k])
        for c, t in src.items():
            if not t: continue
            ss = re.split(r'(?<=[.!?])\s+', t.strip()); u = ss + [' '.join(ss[i:i + 3]) for i in range(max(1, len(ss) - 2))]
            v = TfidfVectorizer().fit(u + st); z = (v.transform(st) @ v.transform(u).T).toarray()
            for k in range(len(st)):
                one, win = z[k, :len(ss)], z[k, len(ss):]
                for j in list(np.argsort(-one)[:2]) + [len(ss) + i for i in np.argsort(-win)[:2]]: pairs.append((u[j], st[k])); meta.append((a, k, c))
    ce = CrossEncoder('cross-encoder/nli-deberta-v3-base', device='mps', max_length=256)
    e = [k for k, v in ce.model.config.id2label.items() if v.lower().startswith('entail')][0]; t0 = time.time()
    q = torch.softmax(torch.tensor(ce.predict(pairs, batch_size=64, show_progress_bar=False)), 1)[:, e].numpy()
    pd.DataFrame(meta, columns=['a', 'k', 'c']).assign(p=q).groupby(['a', 'k', 'c']).p.max().unstack('c').reset_index().to_parquet(f'plan/claude/local/rescore_{m}.parquet')
    print(m, len(pairs), 'pairs', round(time.time() - t0), 's')
else:
    d = pd.concat([pd.read_parquet(f'plan/claude/local/rescore_{m}.parquet').assign(m=m) for m in ('4b', '8b', 'gemma')])
    for c in ('A', 'B', 'C', 'wrong'): d[c] = (d[c] > .5).astype(float)
    def ci(x, y):
        g = x.assign(z=y).groupby('a').z.agg(['sum', 'size']).to_numpy(float); b = boot(g, lambda t: t[:, 0].sum() / t[:, 1].sum())
        return '%+.1f (%.1f to %.1f)' % (100 * g[:, 0].sum() / g[:, 1].sum(), *(100 * np.percentile(b, [2.5, 97.5])))
    for m, x in [('all', d)] + list(d.groupby('m')):
        print(m, 'found: A %.0f%% B %.0f%% C %.0f%%, wrong column %.1f%%' % tuple(100 * x[c].mean() for c in ('A', 'B', 'C', 'wrong')), '| C-A', ci(x, x.C - x.A), '| B-A', ci(x, x.B - x.A), '| C-B', ci(x, x.C - x.B))
    p = d[d.m == '4b'].set_index(['a', 'k']).passages; print('note statements that the five real passages already state: %.1f%% (%d of %d)' % (100 * (p > .5).mean(), (p > .5).sum(), len(p)))
