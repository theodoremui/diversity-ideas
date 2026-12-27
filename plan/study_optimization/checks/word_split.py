"""Does retrieval keep what the archive already says and drop what only the writer has? Saved pre-2022 drafts, aggregates only.
Groups of note items (headline items removed): own = in no passage; rec = in a record passage (shown in B and C); out = only in an outside passage (shown in C, hidden in B: placebo).
Run from the repository root (about 30 seconds; run first):
    uv run --frozen --group collapse-wild python plan/study_optimization/checks/word_split.py
"""
import json,re,numpy as np,pandas as pd,unicodedata
D='data/derived/09_collapse_wild/';R=D+'rewrites/';M=['draft_notes_only','draft_record','draft_record_outside']
S=pd.read_parquet(R+'sample.parquet').set_index('article_id');S=S[S.campus.isin(['cornell','dartmouth','upenn','utaustin'])];assert S.year.max()<=2021
P=json.load(open(R+'draft_passages.json'))['columns']
norm=lambda t:' '+' '.join(re.findall(r"[a-z0-9]+",unicodedata.normalize('NFKD',t.replace('’',"'")).encode('ascii','ignore').decode().lower().replace("'s",'')))+' '
U={c:sorted({norm(x) for v in json.load(open(D+f"lists/{c}_to{2026 if c=='cornell' else 2021}_consensus_primary.json")).values() for x in v}) for c in S.campus.unique()}
STOP=set("the a an and or but of to in on at for with by from as is are was were be been has have had it its this that these those he she they we you i his her their our your not no do does did so if than then there what which who when how all more most some any can will would should could just about into over out up also only them such very because while where being other many much even make made like through after before during between both each same own every still here must might well good people student students university college campus".split())
rows=[]
for m in ('4b','8b','gemma'):
    X={}
    for l in open(R+f'rewrites_{m}.jsonl'):
        r=json.loads(l)
        if r['mode'] in M and r['article_id'] in S.index:X[r['article_id'],r['mode']]=norm(r['text']);N=r['notes'];X[r['article_id'],'n']=N
    for a,c in S.iterrows():
        if any((a,k) not in X for k in M):continue
        notes=norm(' . '.join(c.kept_paragraphs[i][s:e] for i,s,e,_ in X[a,'n']));q=norm(P[a]['query'])
        rec=norm(' . '.join(p['text'] for p in P[a]['record']));out=norm(' . '.join(p['text'] for p in P[a]['outside']))
        names=[n for n in U[c.campus] if n in notes and n not in q];names=[n for n in names if not any(n!=k and n in k for k in names)]
        words=[f' {w} ' for w in set(notes.split())-set(q.split())-STOP if len(w)>3 and not w.isdigit()]
        for kind,its in(('name',names),('word',words)):
            for t in its:
                g='rec' if t in rec else 'out' if t in out else 'own'
                rows.append((m,c.campus,a,kind,g,t,*[t in X[a,k] for k in M]))
d=pd.DataFrame(rows,columns='m campus a kind g t A B C'.split());d.to_pickle('data/derived/crowding_out/items.pkl')
rng=np.random.default_rng(20261225)
def go(x,tag,B=3000):
    ids=x.a.unique();T={}
    for g in('own','rec','out'):
        y=x[x.g==g].groupby('a')[['A','B','C']].agg('sum').assign(n=x[x.g==g].groupby('a').size()).reindex(ids).fillna(0);T[g]=y.values.astype(float)
    ix=rng.integers(len(ids),size=(B,len(ids)))
    f=lambda s,j:100*(s[...,j]-s[...,0])/s[...,3]
    p={g:(T[g].sum(0),T[g][ix].sum(1)) for g in T};fmt=lambda e,b:f"{e:+.1f} [{np.nanpercentile(b,2.5):+.1f},{np.nanpercentile(b,97.5):+.1f}]"
    print(tag,len(ids),'columns');
    for g in T:print('   ',g,'items',int(p[g][0][3]),'kept in A %.2f'%(p[g][0][0]/p[g][0][3]),'| B-A',fmt(f(p[g][0],1),f(p[g][1],1)),'| C-A',fmt(f(p[g][0],2),f(p[g][1],2)))
    for g in('rec','out'):print('    gap',g,'minus own | B-A',fmt(f(p[g][0],1)-f(p['own'][0],1),f(p[g][1],1)-f(p['own'][1],1)),'| C-A',fmt(f(p[g][0],2)-f(p['own'][0],2),f(p[g][1],2)-f(p['own'][1],2)))
h=d[d.campus!='cornell']
for k in('name','word'):
    go(h[h.kind==k],f'== {k}, held-out, three models')
    go(d[(d.kind==k)&(d.campus=='cornell')],f'{k}, cornell, two models')
    for m,x in h[h.kind==k].groupby('m'):go(x,f'{k}, held-out {m}')
