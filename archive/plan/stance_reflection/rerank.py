"""Explore fixed 20-to-5 retrieval policies using the original folds. No gold topic filter."""
import numpy as np
import pandas as pd
from math import comb
from pilot import OUT, assets, SEED, unit, direction, SentimentIntensityAnalyzer
from transfer import report


def top(sim,k):
    return np.argpartition(-sim,k-1,axis=1)[:,:k]


def rerank(x,d,val,train,test):
    groups = [d.index[d.topic==t].to_numpy() for t in train]
    y = d.stance.values
    mu = unit(x[np.concatenate(groups)].mean(0))
    u = direction(np.stack([x[g[y[g]==1]].mean(0)-x[g[y[g]==-1]].mean(0) for g in groups]),mu)
    w = unit(sum((val[g]-val[g].mean())@(x[g]-x[g].mean(0)) for g in groups))
    part = d.loc[d.topic.isin(test)]
    z = x[part.index]
    tone,stance = z@w,z@u
    raw = z@z.T
    np.fill_diagonal(raw,-np.inf)
    first = top(raw,5)
    feedback = (z+z[first].sum(1))@z.T/6
    np.fill_diagonal(feedback,-np.inf)
    policies = dict(raw=first,reflect=top(raw-2*np.outer(stance,stance),5))
    for label,sim in [('cos',raw),('mean',feedback)]:
        shortlist = top(sim,20)
        policies[label+'Random'] = shortlist
        short_sim = np.take_along_axis(sim,shortlist,axis=1)
        for name,score in [('Shift',-stance[:,None]*stance[shortlist]),
                           ('Tone',-tone[:,None]*tone[shortlist]),
                           ('Sign',short_sim+3*(stance[:,None]*stance[shortlist]<0)),
                           ('SignTone',short_sim+3*(tone[:,None]*tone[shortlist]<0)),
                           ('Reverse',-short_sim),('Nearest',short_sim)]:
            policies[label+name] = np.take_along_axis(shortlist,top(score,5),axis=1)
    # Only now use test labels.
    out = part[['topic','stance']].copy()
    t,s,k = part.topic.values,part.stance.values,pd.factorize(part.key_point)[0]
    breadth = {}
    for label,idx in policies.items():
        match = t[idx]==t[:,None]
        opp = match & (s[idx]!=s[:,None])
        out[label] = opp.mean(1)
        out[label+'Rel'] = match.mean(1)
        def coverage(keys):
            counts = np.unique(keys,return_counts=True)[1]
            if idx.shape[1]==5:
                return len(counts)
            return sum(1-comb(20-int(n),5)/comb(20,5) for n in counts)
        out[label+'KP'] = [coverage(keys[mask]) for mask,keys in zip(opp,k[idx])]
        if idx.shape[1]==5:
            out[label+'Hit'] = opp.any(1)
            breadth[label+'Reach'] = {m: len(np.unique(idx[t==m][match[t==m]]))/(t==m).sum()
                                       for m in np.unique(t)}
    averaged = out.groupby(['topic','stance']).mean().groupby(level=0).mean()
    return averaged.join(pd.DataFrame(breadth))


if __name__=='__main__':
    data = assets.load()
    vader = SentimentIntensityAnalyzer()
    val = np.array([vader.polarity_scores(t)['compound'] for t in data.argument])
    halves = np.array_split(np.random.default_rng(SEED).permutation(sorted(data.topic.unique())),2)
    for enc in ['mpnet','minilm']:
        x = unit(np.load(assets.OUT/f'argkp_{enc}.npy').astype(float))
        df = pd.concat([rerank(x,data,val,halves[1-i],test) for i,test in enumerate(halves)]).sort_index()
        old = pd.read_csv(OUT/f'{enc}.csv').groupby('topic').mean(numeric_only=True)
        for name in ('raw','reflect'):
            assert np.allclose(df[name],old[name+'_opp5'],atol=1e-8)
            assert np.allclose(df[name+'Rel'],old[name+'_topic5'],atol=1e-8)
        df.to_csv(OUT/f'rerank_{enc}.csv')
        print(enc,'     opponent%    topic%  distinct opposing reasons/5')
        for name in [c[:-2] for c in df if c.endswith('KP')]:
            print(f'{name:16} {100*df[name].mean():6.2f} {100*df[name+"Rel"].mean():9.2f}  {df[name+"KP"].mean():7.3f}')
        print('probability of at least one opponent / fraction of in-topic items ever retrieved')
        for name in ['raw','reflect','meanShift','meanTone','meanReverse','meanSign','meanSignTone','cosSign','cosSignTone']:
            print(name,round(100*df[name+'Hit'].mean(),2),round(100*df[name+'Reach'].mean(),2))
        df['component'] = df.index
        report(df,'cosShift-reflect cosShiftRel-rawRel cosShift-cosTone cosShift-cosRandom meanShift-reflect meanShiftRel-rawRel meanShift-meanTone meanShift-meanRandom meanShift-meanReverse meanShiftHit-reflectHit meanShiftReach-reflectReach meanSign-reflect meanSignReach-reflectReach cosSign-reflect cosSignReach-reflectReach cosSign-cosSignTone cosSignRel-rawRel'.split())
