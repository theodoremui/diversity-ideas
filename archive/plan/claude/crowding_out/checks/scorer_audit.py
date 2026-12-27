"""Why does the pilot's scorer miss statements, and what fixes it? About a minute on the Apple GPU. Totals only.
Positives: the original column (holds each statement word for word) and a lightly polished copy. Negatives: another column.
Usage: scorer_audit.py"""
from common import *
import torch, time
from sentence_transformers import CrossEncoder, SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
s, X, N = drafts(('4b',))
c = s[s.campus == 'cornell']; r = np.random.default_rng(3); ids = list(c.index)
P = []
for a in ids:
    st = statements(c.loc[a], N[a])
    if len(st) >= 6: P.append((a, [st[k] for k in sorted(r.choice(len(st), 6, replace=False))]))
wrong = {a: P[(i + 7) % len(P)][0] for i, (a, _) in enumerate(P)}
orig = {a: ' '.join(c.kept_paragraphs[a]) for a in ids}
dev = 'mps'; ce = CrossEncoder('cross-encoder/nli-deberta-v3-base', device=dev, max_length=256)
e = [k for k, v in ce.model.config.id2label.items() if v.lower().startswith('entail')][0]
nli = lambda p: torch.softmax(torch.tensor(ce.predict(p, batch_size=48, show_progress_bar=False)), 1)[:, e].numpy()
pairs, meta = [], []
for a, st in P:
    pairs += [(x, x) for x in st]; meta += [('same sentence', 'self', a, k) for k in range(len(st))]
    for tag, t in (('original', orig[a]), ('polished', X['4b', a, 'polish_light']), ('other column', orig[wrong[a]])):
        ss = sents(t); w3 = [' '.join(ss[i:i + 3]) for i in range(max(1, len(ss) - 2))]
        v = TfidfVectorizer().fit(ss + st)
        for rule, u, top in (('window', w3, 2), ('sentence', ss, 2)):
            z = (v.transform(st) @ v.transform(u).T).toarray()
            for k in range(len(st)):
                for j in np.argsort(-z[k])[:top]: pairs.append((u[j], st[k])); meta.append((tag, rule, a, k))
t0 = time.time(); q = nli(pairs)
d = pd.DataFrame(meta, columns='text rule a k'.split()).assign(p=q).groupby(['text', 'rule', 'a', 'k']).p.max().unstack('rule')
print(len(P) * 6, 'statements;', len(pairs), 'pairs in', round(time.time() - t0), 's. Share found, entailment above 0.5')
d['either'] = d[['window', 'sentence']].max(axis=1)
print((d > .5).where(d.notna()).groupby('text').mean().astype(float).round(3).to_string())
mp = SentenceTransformer('all-mpnet-base-v2', device=dev); rows = []
for a, st in P:
    E = mp.encode(st, normalize_embeddings=True, show_progress_bar=False)
    for tag, t in (('original', orig[a]), ('polished', X['4b', a, 'polish_light']), ('notes-only draft', X['4b', a, 'draft_notes_only']), ('other column', orig[wrong[a]])):
        T = mp.encode(sents(t), normalize_embeddings=True, show_progress_bar=False); G = [set(map(stem, toks(x))) - STOP for x in sents(t)]
        for k, x in enumerate(st):
            g = {w for w in set(map(stem, toks(x))) - STOP if len(w) > 2}
            rows.append((tag, float((E[k] @ T.T).max()), max((len(g & h) / max(1, len(g)) for h in G))))
z = pd.DataFrame(rows, columns=['text', 'mpnet', 'words']); neg = z[z.text == 'other column']
for m in ('mpnet', 'words'):
    cut = neg[m].quantile(.98); print(m, 'cut-off that lets 2%% of other-column statements through: %.2f;' % cut, 'found:', z.assign(f=z[m] > cut).groupby('text').f.mean().round(3).to_dict())
