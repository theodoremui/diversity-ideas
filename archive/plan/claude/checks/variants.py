"""Language change: writers changing, or writers replaced? Kitagawa-style accounting of year-to-year change in the share of the newer form.
Variant list fixed before counting. Aggregates only."""
import pickle,re,sys,numpy as np,pandas as pd
sys.path.insert(0,'.')
from src.collapse_wild.pipeline import check_years
c,last=sys.argv[1],int(sys.argv[2]); check_years(c,last)
V={ # name: (newer, older, governed by house style?)
'% / percent':(r'\d%',r'\bpercent\b',1),'Black / black':(r'\bBlack (?:people|student|students|women|men|community|Americans?)\b',r'\bblack (?:people|student|students|women|men|community|Americans?)\b',1),'email / e-mail':(r'\b[Ee]mails?\b',r'\b[Ee]-mails?\b',1),
'first-year / freshman':(r'\b[Ff]irst-years?\b',r'\b[Ff]resh(?:man|men)\b',0),'chair / chairman':(r'\b[Cc]hair(?:person)?\b(?!s)',r'\b[Cc]hair(?:man|woman)\b',0),'LGBTQ / LGBT':(r'\bLGBTQ',r'\bLGBT\b',0),
'Latinx / Latino':(r'\bLatin[xe]\b',r'\b(?:Latin[oa]s?|Hispanics?)\b',0),'people of color / minorities':(r'\b(?:people|students|women) of color\b|\bBIPOC\b',r'\bminorit(?:y|ies)\b',0),
'unhoused / homeless':(r'\bunhoused\b',r'\bhomeless\b',0),'undocumented / illegal':(r'\bundocumented\b',r'\billegal (?:im|a)',0),'survivor / victim':(r'\bsurvivors?\b',r'\bvictims?\b',0),'enslaved / slave':(r'\benslaved\b',r'\bslaves?\b',0)}
p=pickle.load(open(f'data/derived/09_collapse_wild/cache/{c}_to{last}_v8.pkl','rb')); d=p['df']; keep=(d.year>=2016)&d.writer.notna()&(d.writer!='')
txt=[' '.join(s) for s in p['sents']]; rows=[]
for i in np.flatnonzero(keep.to_numpy()):
    for k,(n,o,h) in V.items():
        a,b=len(re.findall(n,txt[i])),len(re.findall(o,txt[i]))
        if a+b: rows.append((k,h,d.writer.iat[i],d.year.iat[i],a/(a+b)))
r=pd.DataFrame(rows,columns=['item','house','w','y','p'])
def acc(x):
    g=x.groupby(['y','w']).p.agg(['sum','size']); T=dict(within=0.,mix=0.,entry=0.,exit=0.); pairs=0; ys=sorted(x.y.unique())
    for a,b in zip(ys,ys[1:]):
        A,B=g.loc[a],g.loc[b]; sA,sB=A['size']/A['size'].sum(),B['size']/B['size'].sum(); pA,pB=A['sum']/A['size'],B['sum']/B['size']; P=((sA*pA).sum()+(sB*pB).sum())/2
        C=A.index.intersection(B.index); pairs+=len(C)
        T['within']+=((sA[C]+sB[C])/2*(pB[C]-pA[C])).sum(); T['mix']+=(((pA[C]+pB[C])/2-P)*(sB[C]-sA[C])).sum()
        N=B.index.difference(C); X=A.index.difference(C); T['entry']+=(sB[N]*(pB[N]-P)).sum(); T['exit']+=-(sA[X]*(pA[X]-P)).sum()
    return T,pairs,sum(T.values())
print(c,'writer-years with an adjacent year',sum((r.groupby('item').apply(lambda x:acc(x)[1],include_groups=False))))
for k in V:
    x=r[r.item==k]
    if len(x)<60: print(k,'too few',len(x)); continue
    T,n,tot=acc(x); m=x.groupby('y').p.mean()
    q=x.groupby('w').y.transform('min'); new=x.y==q  # first year seen
    print(f"{k:30s} house={V[k][2]} n={len(x)} writers={x.w.nunique()} adj={n} first3={m.iloc[:3].mean():.2f} last3={m.iloc[-3:].mean():.2f} total={tot:+.2f} within={T['within']:+.2f} mix={T['mix']:+.2f} turnover={T['entry']+T['exit']:+.2f}")
print('newcomers minus returning writers in the same year')
allw=d[keep].groupby('writer').year.min(); r['new']=r.w.map(allw)==r.y; r=r[r.y>=2017]; rng=np.random.default_rng(1); G=[]
for k in V:
    x=r[r.item==k]
    if len(x)<60: continue
    e=x.p-x.groupby('y').p.transform('mean'); f=x.new-x.groupby('y').new.transform('mean'); cw,u=pd.factorize(x.w); num=np.bincount(cw,e*f); den=np.bincount(cw,f*f)
    b=[num[i].sum()/den[i].sum() for i in (rng.integers(len(u),size=len(u)) for _ in range(1000))]
    print(f"  {k:30s} {num.sum()/den.sum():+.3f} [{np.percentile(b,2.5):+.3f},{np.percentile(b,97.5):+.3f}] newcomers {x.new.sum()} of {len(x)}")
