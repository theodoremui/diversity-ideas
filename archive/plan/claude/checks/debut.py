"""Which desk first names a local entity, and does the other desk follow? Cornell, 2016-2021 only (pre-release)."""
import pickle,json,sys,collections,numpy as np,pandas as pd
sys.path.insert(0,'.')
from src.collapse_wild.grounding import candidate_hits
D='data/derived/09_collapse_wild/'; c='cornell'; last=2026
p=pickle.load(open(D+f'cache/{c}_to{last}_v8.pkl','rb')); rec=pickle.load(open(D+f'cache/{c}_to{last}_v8_record.pkl','rb'))
df=p['df']; L=json.load(open(D+f'lists/{c}_to{last}_consensus_primary.json')); U=set().union(*map(set,L.values()))
ok=(df.date<'2022-01-01').to_numpy()
day=df.date.values.astype('datetime64[D]').astype(int); m=collections.defaultdict(lambda:{'news':set(),'opinion':set()})
for i in np.flatnonzero(ok):
    for n in set().union(*candidate_hits(rec[i],U)) if len(rec[i]) else (): m[n][df.desk.iat[i]].add(int(day[i]))
start=int(np.datetime64('2017-01-01').astype(int)); end=int(np.datetime64('2021-01-01').astype(int))
nd=df[ok&(df.date>='2017-01-01')].groupby('desk').size(); print('articles 2017-21',nd.to_dict(),'opinion share',round(nd['opinion']/nd.sum(),3))
rows=[]
for n,x in m.items():
    d0=min(x['news']|x['opinion'])
    if not start<=d0<end: continue           # one burn-in year, one year of follow-up
    who='both' if d0 in x['news'] and d0 in x['opinion'] else ('news' if d0 in x['news'] else 'opinion')
    rows.append((n,who,*(any(d0<z<=d0+h for z in x[k]) for h in (30,365) for k in ('news','opinion'))))
r=pd.DataFrame(rows,columns=['n','first','news30','op30','news365','op365'])
print(r.groupby('first').agg(n=('n','size'),news30=('news30','mean'),op30=('op30','mean'),news365=('news365','mean'),op365=('op365','mean')).round(3))
