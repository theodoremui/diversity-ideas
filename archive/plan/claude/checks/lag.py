"""How far back do explicit year references reach, in sentences that name a listed campus entity and in others?"""
import pickle,re,json,sys,numpy as np,pandas as pd,collections
sys.path.insert(0,'.')
from src.collapse_wild.grounding import candidate_hits
from src.collapse_wild.pipeline import check_years
D='data/derived/09_collapse_wild/'
Y=re.compile(r'\b(19[5-9]\d|20[0-2]\d)\b(?!\s*-?\s*(?:word|people|student))')
SKIP=re.compile(r'\bclass(?:es)? of\b|\bgraduat|\bterm\b',re.I)
def run(c,last):
    check_years(c,last)
    p=pickle.load(open(D+f'cache/{c}_to{last}_v8.pkl','rb')); df=p['df']
    L=json.load(open(D+f'lists/{c}_to{last}_consensus_primary.json'))
    out=collections.Counter(); sent=collections.Counter()
    for i,(y,desk,at) in enumerate(zip(df.year,df.desk,df.author_type)):
        if y>last or y<2016 or str(y) not in L: continue
        ss=p['sents'][i]; hits=candidate_hits(ss,set(L[str(y)]))
        for s,h in zip(ss,hits):
            loc=bool(h); sent[desk,loc]+=1
            if SKIP.search(s): continue
            for z in set(map(int,Y.findall(s))):
                k=y-z
                if 0<=k<=40: out[desk,loc,k]+=1
    return out,sent
if __name__=='__main__':
    for c in sys.argv[1:]:
        o,s=run(c,2026 if c=='cornell' else 2021); print(c,dict(s))
        t=pd.Series(o).rename_axis(['desk','loc','lag']).unstack(['desk','loc']).fillna(0).astype(int).sort_index(axis=1)
        print(t.loc[:14].to_string())
