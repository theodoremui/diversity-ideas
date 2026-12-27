"""Stress tests of the own/shared split. Archive frequency from pre-2022 articles only. Aggregates only.
Run from the repository root (after word_split.py; about 4 minutes):
    uv run --frozen --group collapse-wild python plan/crowding_out/checks/word_split_matched.py
"""
import json,re,collections,numpy as np,pandas as pd,unicodedata,os
d=pd.read_pickle('data/derived/crowding_out/items.pkl');rng=np.random.default_rng(20261225)
norm=lambda t:' '+' '.join(re.findall(r"[a-z0-9]+",unicodedata.normalize('NFKD',t.replace('’',"'")).encode('ascii','ignore').decode().lower().replace("'s",'')))+' '
F=[]
for c in d.campus.unique():
    w=set(x.strip() for x in d[(d.campus==c)&(d.kind=='word')].t.unique());nm=set(d[(d.campus==c)&(d.kind=='name')].t.unique());df=collections.Counter();n=0
    for desk in('opinions','news'):
        for y in range(2012,2022):
            p=f'data/corpus/{desk}_2010_2026/current/articles/{c}/{y}.parquet'
            if not os.path.exists(p):continue
            for b in pd.read_parquet(p,columns=['body']).body.dropna():
                n+=1;s=norm(b);df.update(set(s.split())&w)
                tk=s.split();g=set()
                for i in range(len(tk)):
                    for k in range(1,7):
                        z=' '+' '.join(tk[i:i+k])+' '
                        if z in nm:g.add(z)
                df.update(g)
    q=d[d.campus==c][['campus','t','kind']].drop_duplicates();q['df']=[df[t if k=='name' else t.strip()]/n for t,k in zip(q.t,q.kind)];F.append(q);print(c,n,'articles to 2021')
d=d.merge(pd.concat(F),on=['campus','t','kind']);
def boot(x,fn,B=2000):
    g=[v for _,v in x.groupby('a')];e=fn(x);ids=x.a.unique();pos=x.groupby('a').indices;out=[]
    for _ in range(B):
        ix=np.concatenate([pos[i] for i in rng.choice(ids,len(ids))]);out.append(fn(x.iloc[ix]))
    return e,np.nanpercentile(out,[2.5,97.5],axis=0)
h=d[(d.campus!='cornell')]
w=h[h.kind=='word'].copy();w['d']=100*(w.C.astype(float)-w.A);w['dB']=100*(w.B.astype(float)-w.A);w['sh']=(w.g!='own')
w['bin']=pd.qcut(w.df.rank(method='first'),10,labels=False)
def matched(col,pos):
    def f(x):
        s=x[x.g.isin(pos)];o=x[x.g=='own'];a=s.groupby('bin')[col].agg(['mean','size']);b=o.groupby('bin')[col].mean();return ((a['mean']-b.reindex(a.index))*a['size']).sum()/a['size'].sum()
    return f
for t,c,p in(('C-A shown minus own, matched on archive frequency','d',['rec','out']),('B-A record minus own, matched','dB',['rec']),('B-A PLACEBO hidden outside minus own, matched','dB',['out'])):
    e,ci=boot(w,matched(c,p),500);print(t,round(e,1),ci.round(1))
for m,x in w.groupby('m'):
    e,ci=boot(x,matched('d',['rec','out']),500);print('   ',m,round(e,1),ci.round(1))
# rarity inside the writer's own items
for k in('word','name'):
    o=h[(h.kind==k)&(h.g=='own')].copy();o['d']=100*(o.C.astype(float)-o.A);o['q']=pd.qcut(o.df.rank(method='first'),4,labels=['rarest','2','3','commonest'])
    print(k,'own, by archive frequency quarter');
    for q,x in o.groupby('q',observed=True):
        e,ci=boot(x,lambda z:z.d.mean(),1000);print('   ',q,'median share of articles %.4f'%x.df.median(),'kept A %.2f'%x.A.mean(),'C-A',round(e,1),ci.round(1),'relative %.0f%%'%(e/x.A.mean()))
