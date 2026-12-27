"""Do writers re-explain a name after a summer intake more than after an equal gap without one?
Unit: first mention of a name in a news article. Outcome: an explaining phrase right after the name (", a/an/the/which/who ..." or a parenthesis).
Usage: reintro.py campus last_year. Aggregates only."""
import pickle,json,re,sys,collections,numpy as np,pandas as pd
sys.path.insert(0,'.')
from src.collapse_wild.pipeline import check_years
from src.collapse_wild.grounding import load_tiers,normalize_name
c,last=sys.argv[1],int(sys.argv[2]); check_years(c,last)
D='data/derived/09_collapse_wild/'
p=pickle.load(open(D+f'cache/{c}_to{last}_v8.pkl','rb')); df=p['df']; S=pickle.load(open(D+f'cache/{c}_to{last}_v8_record.pkl','rb'))
L=json.load(open(D+f'lists/{c}_to{last}_consensus_primary.json')); local=set().union(*map(set,L.values()))
news=np.flatnonzero((df.desk=='news').to_numpy()&(df.date.notna()).to_numpy()); news=news[np.argsort(df.date.values[news],kind='stable')]
# national placebo: frequent entity strings never on a local list
cnt=collections.Counter(); 
for i in news: cnt.update({normalize_name(e) for e in p['names'][i]})
nat={n for n,k in cnt.items() if k>=15 and n not in local and len(n)>3}
EXPL=re.compile(r"^(?:'s)?\s*(?:\([A-Z][\w.&\- ]{1,12}\)|,\s+(?:a|an|the|which|who|whose|one of|Cornell's|Penn's|Dartmouth's|UT's)\b)")
last_seen={}; rows=[]
for i in news:
    text=' '.join(S[i]); low=text.lower(); d=df.date.iat[i]
    for n in {normalize_name(e) for e in p['names'][i]}&(local|nat):
        k=low.find(n); 
        if k<0: continue
        prev=last_seen.get(n); last_seen[n]=d
        if prev is None or prev==d: continue
        rows.append((n,n in local,d,(d-prev).days,prev,bool(EXPL.match(text[k+len(n):]))))
r=pd.DataFrame(rows,columns=['name','local','date','gap','prev','expl'])
def crosses(a,b,m,day): 
    y=pd.to_datetime(dict(year=a.dt.year,month=m,day=day)); y2=y+pd.DateOffset(years=1); return ((a<y)&(b>=y))|((a<y2)&(b>=y2))
r['intake']=crosses(r.prev,r.date,8,20); r['winter']=crosses(r.prev,r.date,1,5)
r.to_parquet(f'plan/claude/local/reintro_{c}.parquet')
r['bin']=pd.cut(r.gap,[0,7,30,60,120,240,400,2000])
print(c,len(r),'names',r.groupby('local').name.nunique().to_dict()); 
print(r.groupby(['local','bin'],observed=True).expl.agg(['size','mean']).round(3).unstack(0).to_string())
m=r[r.gap.between(30,150)&(r.intake!=r.winter)]
print(m.groupby(['local','intake']).agg(n=('expl','size'),expl=('expl','mean'),gap=('gap','median'),names=('name','nunique')).round(3).to_string())
