"""First look at Cornell, the development paper: does a yearly diversity score move, and could it see arguments?

Uses only the saved article embeddings (MiniLM on the title and the first words of each piece) and plain
arithmetic, so it never touches the GPU. It prints yearly totals only. Exploratory.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
import archive_corpus as C  # noqa: E402

GENRES = ['column', 'op_ed', 'opinion', 'guest_essay', 'viewpoint', 'open_letter']


def mpd(e):
    n = len(e); s = e.sum(0)
    return 1 - (s @ s - n) / (n * (n - 1))


def main():
    df = C.drop_reuploads(C.load_desk(C.OPINION_DIR, 'opinion', 'cornell', 2010))
    q = pd.read_parquet(C.DERIVED / 'cornell_dev/embeddings.parquet').set_index('article_id').embedding
    df = df[df.genre.isin(GENRES) & (df.word_count >= 200)]
    df['year'] = df.date.dt.year
    have = df[df.article_id.isin(q.index)].reset_index(drop=True)
    e = np.vstack([np.asarray(x, dtype=np.float64) for x in q.loc[have.article_id]])
    e /= np.linalg.norm(e, axis=1, keepdims=True)
    who = have.authors.map(lambda a: a[0] if a else '').values
    print('pieces', len(df), 'with a saved embedding', len(have))
    print('year    n  distance   pairs>=.4  >=.5  >=.6  >=.7 (percent of pairs by different writers)   most the score could fall if those >=.4 / >=.5 pairs all said the same')
    ys = [y for y in range(2016, 2027) if (have.year == y).sum() >= 100]; out = []
    for y in ys:
        i = np.where(have.year == y)[0]; x = e[i]; iu = np.triu_indices(len(i), 1); c = (x @ x.T)[iu]
        diff = who[i][iu[0]] != who[i][iu[1]]; c = c[diff]
        cap = [np.where(c >= t, 1 - c, 0).mean() for t in (.4, .5)]
        out.append((y, 1 - c.mean()))
        print(f'{y} {len(i):4d}    {1 - c.mean():.4f}      ' + '  '.join(f'{100 * (c >= t).mean():5.2f}' for t in (.4, .5, .6, .7)) + f'        {cap[0]:.4f} / {cap[1]:.4f}')
    o = np.array(out); keep = o[:, 0] <= 2025
    b = np.polyfit(o[keep, 0], o[keep, 1], 1)[0]; print(f'trend 2016 to 2025: {b:+.5f} a year')
    rng = np.random.default_rng(1); early, late = have.year.between(2016, 2021).values, have.year.between(2023, 2025).values
    for k in (10, 20, 40):
        t = KMeans(k, n_init=10, random_state=1).fit_predict(e)
        def parts(mask):
            """Average over years: shares of topic pairs and their mean distances."""
            P, M, Y = np.zeros((k, k)), np.zeros((k, k)), sorted(set(have.year[mask]))
            for y in Y:
                i = np.where(mask & (have.year.values == y))[0]; S = np.zeros((k, e.shape[1])); np.add.at(S, t[i], e[i]); n = np.bincount(t[i], minlength=k).astype(float)
                N = np.outer(n, n); G = S @ S.T; N[np.diag_indices(k)] = n * (n - 1); G[np.diag_indices(k)] -= n
                P += N / N.sum() / len(Y); M += (N - G) / N.sum() / len(Y)
            return P, np.divide(M, P, out=np.full_like(M, np.nan), where=P > 0)
        (p0, m0), (p1, m1) = parts(early), parts(late); ok = ~np.isnan(m0) & ~np.isnan(m1)
        a, b2 = p0 * ok / (p0 * ok).sum(), p1 * ok / (p1 * ok).sum(); m0, m1 = np.nan_to_num(m0), np.nan_to_num(m1)
        tot = (b2 * m1).sum() - (a * m0).sum(); mix = ((b2 - a) * (m0 + m1) / 2).sum(); fix = ((a + b2) / 2 * (m1 - m0)).sum()
        print(f'{k:2d} topics: 2023-25 minus 2016-21 {tot:+.4f} = topic mix {mix:+.4f} + same mix {fix:+.4f}')


if __name__ == '__main__':
    main()
