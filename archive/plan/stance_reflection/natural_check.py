"""Post hoc diagnostic on natural arguments with matched query identity."""
from collections import defaultdict
from itertools import product
import numpy as np
import pandas as pd
from nli_transfer import examples
from transfer import training, components, report
from pilot import OUT, SentimentIntensityAnalyzer, unit
from encode_transfer import CACHE


def main():
    rows,pool = examples()
    graph = components(rows,pool)
    by_claim = defaultdict(list)
    for cid,_,side,p,_ in rows:
        by_claim[cid].append((p,side))
    vader = SentimentIntensityAnalyzer()
    nli_data = np.load(CACHE/'nli.npz')
    nli = dict(zip(map(tuple,nli_data['keys']),nli_data['margins']))
    for enc in ('mpnet','minilm'):
        cache = np.load(CACHE/f'{enc}.npz')
        vec = dict(zip(cache['ids'],unit(cache['x'].astype(float))))
        u = training(enc)[0]['reflect']
        data = []
        for cid,entries in by_claim.items():
            ids = [p for p,_ in entries]
            z = np.stack([vec[p] for p in ids])
            vals = [vader.polarity_scores(pool[p]['text'])['compound'] for p in ids]
            m = [nli[cid,p] for p in ids]
            lex = -np.outer(vals,vals)
            base = z@z.T
            change = -2*np.outer(z@u,z@u)
            scores = dict(raw=base,reflect=base+change,shift=change,nli=-np.outer(m,m))
            for i,(pid,side) in enumerate(entries):
                ally = [j for j,(_,s) in enumerate(entries) if s==side and j!=i]
                opp = [j for j,(_,s) in enumerate(entries) if s!=side]
                for a,b in product(ally,opp):
                    sign = np.sign(lex[i,b]-lex[i,a])
                    if sign==0:
                        continue
                    v = {k: .5+.5*np.sign(S[i,b]-S[i,a]) for k,S in scores.items()}
                    data.append(dict(cid=cid,query=pid,side=side,aligned=sign>0,**v))
        r = pd.DataFrame(data)
        paired = r.groupby(['cid','side','query','aligned'])[list(scores)].mean().unstack().dropna()
        print(enc,'matched queries',len(paired),'among',len(rows))
        tab = paired.groupby(level=[0,1]).mean().groupby(level=0).mean()
        tab.columns = [name+('_agree' if agree else '_conflict') for name,agree in tab.columns]
        tab['component'] = [graph[c] for c in tab.index]
        for condition in ('agree','conflict'):
            tab['gain_'+condition] = tab['reflect_'+condition]-tab['raw_'+condition]
        report(tab,[c for c in tab if c!='component']+['gain_agree-gain_conflict','shift_agree-shift_conflict'])
        tab.to_csv(OUT/f'natural_{enc}.csv')

if __name__=='__main__':
    main()
