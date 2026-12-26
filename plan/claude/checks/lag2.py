import pickle,json,sys,numpy as np,pandas as pd,collections
sys.path.insert(0,'plan/claude/checks'); sys.path.insert(0,'.')
from lag import Y,SKIP,D
from src.collapse_wild.grounding import candidate_hits
from src.collapse_wild.pipeline import check_years
def rows(c,last):
    check_years(c,last)
    p=pickle.load(open(D+f'cache/{c}_to{last}_v8.pkl','rb')); df=p['df']
    L=json.load(open(D+f'lists/{c}_to{last}_consensus_primary.json'))
    U=set().union(*map(set,L.values()))
    # names listed in at least two thirds of the years: offices, buildings, programs rather than one-off events
    cnt=collections.Counter(n for v in L.values() for n in set(v)); P={n for n,k in cnt.items() if k>=len(L)*2/3}
    out=[]
    for i,(a,y,desk,at) in enumerate(zip(df.article_id,df.year,df.desk,df.author_type)):
        if str(y) not in L: continue
        ss=[s for s in p['sents'][i]]; hy=candidate_hits(ss,set(L[str(y)])); hu=candidate_hits(ss,U); hp=candidate_hits(ss,P)
        for s,b,u,q in zip(ss,hy,hu,hp):
            if SKIP.search(s): continue
            for z in set(map(int,Y.findall(s))):
                if 0<=y-z<=30: out.append((a,y,desk,at,y-z,bool(b),bool(u),bool(q)))
    return pd.DataFrame(out,columns=['a','year','desk','at','lag','yr','any','perm'])
if __name__=='__main__':
    for c in sys.argv[1:]:
        r=rows(c,2026 if c=='cornell' else 2021); r.to_parquet(f'plan/claude/local/lag_{c}.parquet')
        for desk,g in r.groupby('desk'):
            t=g.groupby('lag').agg(n=('yr','size'),yr=('yr','mean'),any=('any','mean'),perm=('perm','mean')).round(3)
            print(c,desk); print(t.loc[:12].T.to_string())
