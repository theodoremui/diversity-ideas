"""Held-out reason-balanced cross-dataset evaluation. No test-time training."""
import re
from collections import defaultdict
from itertools import combinations
import numpy as np
import pandas as pd
from scipy.stats import rankdata
from sklearn.feature_extraction.text import TfidfVectorizer
from encode_transfer import CACHE, corpus
from pilot import OUT, SEED, SentimentIntensityAnalyzer, assets, direction, unit
from nli_transfer import examples

def training(enc):
    d = assets.load()
    x = unit(np.load(assets.OUT / f'argkp_{enc}.npy').astype(float))
    vader = SentimentIntensityAnalyzer()
    cues = np.column_stack([[vader.polarity_scores(s)['compound'] for s in d.argument],
            d.argument.str.contains(r"\b(?:no|not|never|cannot|without|none|neither|nor)\b|n't\b",flags=re.I),
            np.log1p(d.argument.str.split().str.len())])
    diffs, residues, covars, terms, groups = [], [], [], [], []
    for _, part in d.groupby('topic'):
        g = part.index
        residues.append(x[g]-x[g].mean(0))
        covars.append(cues[g]-cues[g].mean(0))
        diffs.append(x[part[part.stance==1].index].mean(0)-x[part[part.stance==-1].index].mean(0))
        A,B = [np.array([x[h.index].mean(0) for _,h in p.groupby('key_point')]) for _,p in part.groupby('stance')]
        groups.append((A,B))
        if min(len(A),len(B))>=2:
            delta = A.mean(0)-B.mean(0)
            terms.append(np.outer(delta,delta)-np.cov(A.T)/len(A)-np.cov(B.T)/len(B))
    R = np.vstack(residues)
    axes = np.linalg.qr(R.T @ np.vstack(covars),mode='reduced')[0]
    mu = unit(x.mean(0))
    u = direction(np.stack(diffs),mu)
    M = np.mean(terms,axis=0)
    M -= np.outer(mu,mu@M)
    M -= np.outer(M@mu,mu)
    vectors = dict(reflect=u,sentiment=axes[:,0],pc=np.linalg.eigh(R.T@R)[1][:,-1],
                   residual=unit(u-axes@(axes.T@u)),corrected=np.linalg.eigh(M)[1][:,-1])
    rng = np.random.default_rng(SEED)
    shuffles = []
    for _ in range(100):
        perm = [rng.permutation(np.vstack([A,B])) for A,B in groups]
        shuffles.append(direction(np.stack([z[:len(A)].mean(0)-z[len(A):].mean(0)
                           for z,(A,B) in zip(perm,groups)]),mu))
    return vectors,np.stack(shuffles),d

def compare(S, q, a, b):
    delta = S[q,b]-S[q,a]
    return (delta>0).astype(float)+.5*(delta==0)


def evaluate(z,y,vectors,null,nli):
    base = z@z.T
    scores = {'raw':base,'reverse':-base,'nli':-np.outer(nli,nli)}
    for name,u in vectors.items():
        diff = -2*np.outer(z@u,z@u)
        scores[name] = base+diff
        scores[name+'_change'] = diff
    def ranks(S):
        temp = S.copy()
        np.fill_diagonal(temp,-np.inf)
        return rankdata(temp,axis=1)
    scores['fusion'] = ranks(scores['nli']) + ranks(scores['reflect_change'])
    tri, weight = [], []
    for i,label in enumerate(y):
        same = np.flatnonzero((y==label)&(np.arange(len(y))!=i))
        other = np.flatnonzero(y!=label)
        local = [(i,j,k) for j in same for k in other]
        tri.extend(local)
        weight.extend([.5/((len(same)+1)*len(local))]*len(local))
    q,a,b = np.array(tri).T
    assert np.isclose(sum(weight),1)
    w = np.array([.5/(y==t).sum() for t in y])
    ans = {}
    for name,S in scores.items():
        ans[name] = np.dot(weight,compare(S,q,a,b))
        tmp = S.copy()
        np.fill_diagonal(tmp,-np.inf)
        wins = tmp==tmp.max(1,keepdims=True)
        ans[name+'_top'] = w @ ((wins*(y[:,None]!=y)).sum(1)/wins.sum(1))
    zz = z @ null.T
    delta = base[q,b,None]-base[q,a,None]-2*zz[q]*(zz[b]-zz[a])
    draws = np.array(weight) @ ((delta>0)+.5*(delta==0))
    ans.update({f'null{i}':value for i,value in enumerate(draws)})
    ans['shuffle'] = draws.mean()
    return ans

def components(rows,pool):
    ids = sorted({c for c,*_ in rows})
    root = {c:c for c in ids}
    def find(c):
        while root[c]!=c:
            c = root[c]
        return c
    seen = {}
    from encode_transfer import read_json
    for rec in read_json('perspectrum_with_answers'):
        c = rec['cId']
        if c not in root: continue
        for group in rec['perspectives']:
            for pid in group['pids']:
                text = pool[pid]['text'].lower().strip()
                root[find(c)] = find(seen.setdefault(text,c))
    return {c:find(c) for c in ids}

def report(df,metrics):
    groups = pd.factorize(df.component)[0]
    n = max(groups)+1
    draws = np.random.default_rng(SEED).multinomial(n,np.ones(n)/n,size=10000)[:,groups]
    draws = draws/draws.sum(1,keepdims=True)
    print('claims',len(df),'components',n)
    for metric in metrics:
        lhs,_,rhs = metric.partition('-')
        v = 100*(df[lhs].values-(df[rhs].values if rhs else 0))
        lo,hi = np.quantile(draws@v,[.025,.975])
        print(f'{metric:35} {v.mean():6.2f} [{lo:6.2f}, {hi:6.2f}]')

if __name__=='__main__':
    rows,pool = examples()
    graph = components(rows,pool)
    grouped = defaultdict(list)
    for cid,title,stance,p,alt in rows:
        grouped[cid].append((title,stance,p,alt))
    keys,texts = corpus()
    nli_data = np.load(CACHE/'nli.npz')
    nli = dict(zip(map(tuple,nli_data['keys']),nli_data['margins']))
    for enc in ('minilm','mpnet'):
        vectors,null,d = training(enc)
        cache = np.load(CACHE/f'{enc}.npz')
        assert np.array_equal(cache['ids'],keys) and np.array_equal(cache['texts'],texts)
        vec = dict(zip(keys,unit(cache['x'].astype(float))))
        norm = lambda s: re.sub(r'\W+',' ',s.lower()).strip()
        overlap = set(map(norm,d.argument)) & set(map(norm,texts))
        print(enc,'exact normalized text overlaps with training',len(overlap))
        titles = list(d.topic.unique()) + [g[0][0] for g in grouped.values()]
        emb = TfidfVectorizer(stop_words='english').fit_transform(titles)
        sims = (emb[41:]@emb[:41].T).toarray().max(1)
        out = []
        for (cid,g),sim in zip(grouped.items(),sims):
            labels = np.array([r[1] for r in g])
            for col in [2,3]:
                pids = [r[col] for r in g]
                z = np.array([vec[p] for p in pids])
                margins = np.array([nli[cid,p] for p in pids])
                out.append(dict(cid=cid,component=graph[cid],alt=col==3,similarity=sim,
                                **evaluate(z,labels,vectors,null,margins)))
        tab = pd.DataFrame(out)
        tab.to_csv(OUT/f'transfer_{enc}.csv',index=False,float_format='%.9g')
        primary = tab[~tab.alt]
        print('shuffle 95th',np.quantile(primary.filter(regex='^null').mean(),.95))
        report(primary, 'raw reflect sentiment pc shuffle residual corrected reflect-raw reflect-sentiment reflect-shuffle corrected-reflect reverse reflect_change sentiment_change reflect_change-sentiment_change nli fusion fusion-nli fusion-reflect_change raw_top reflect_top sentiment_top reflect_top-raw_top reflect_top-sentiment_top'.split())
        for title,subset in [('alt',tab[tab.alt]),('no shared title terms',primary[primary.similarity==0])]:
            print(title)
            report(subset,'raw reflect reflect-raw reflect-sentiment reflect_change nli fusion'.split())
