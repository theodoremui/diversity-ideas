from pathlib import Path
import sys, json, re
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from test_geometry import load,assets,unit,MODELS
from wording import axis,background
ROOT=assets.ROOT
SEED=16401
def panels(min_groups=4):
    sets={n:load(n) for n in ['ArgKP','PERSPECTRUM']}
    for d,x,z,t,n in sets.values():
        for k in list(t):
            if min(map(len,t[k]))<min_groups:del t[k]
    return sets

def draw(t,rng):
    return np.array([[rng.choice(side[j]) for side in sides for j in rng.permutation(len(side))[:4]] for sides in t.values()])

def campus(school='cornell',first=2010,last=2024,count=20,interior=False):
    import pyarrow.parquet as pq
    rng=np.random.default_rng(SEED)
    ok={'author_in_bio','student_in_bio','author_in_publisher_note','column_schedule','classified_by_headline','author_in_signature','rendered_headline','signed_column','longer_than_legacy','classified_by_self_description','opinion_contact_note'}
    rec=[]
    seen=set()
    for year in range(first,last+1):
        f=ROOT/f'data/corpus/opinions_2010_2026/current/articles/{school}/{year}.parquet'
        rows=pq.read_table(f,columns=['genre','extraction_status','review_flags','paragraphs','authors','duplicate_group','word_count','published']).to_pylist()
        pool={}
        for i in rng.permutation(len(rows)):
            r=rows[i]
            if r['extraction_status'] not in ['verified','review'] or set(r['review_flags'])-ok:continue
            if r['genre'] not in ['column','op_ed','opinion','guest_essay','viewpoint','open_letter'] or len(r['authors'] or [])!=1 or r['word_count']<200:continue
            if pd.to_datetime(r['published'],errors='coerce').year!=year:continue
            k=r['duplicate_group']
            if k is not None and k in seen:continue
            if k is not None:seen.add(k)
            words=' '.join(r['paragraphs']).split()
            if len(words)<200:continue
            author=r['authors'][0].lower().strip()
            if not author:continue
            pool[author]=(' '.join(words[:48]),' '.join(words[-48:]))
            if interior:
                pool[author]+= (' '.join(words[48:96]), ' '.join(words[-96:-48]))
        ids=rng.permutation(len(pool))[:count]
        assert len(ids)>=10
        rec.extend([(year,*list(pool.values())[j]) for j in ids])
    return rec

def directions(sets):
    def read(stem):
        return json.loads((ROOT/'data/external/perspectrum'/f'{stem}_v1.0.json').read_text())
    pool={p['pId']:' '.join(p['text'].lower().split()) for p in read('perspective_pool')}
    claims=read('perspectrum_with_answers')
    test=set(sets['PERSPECTRUM'][3])
    def strings(c):
        return {pool[i] for g in c['perspectives'] for i in g['pids']}
    forbidden=set().union(*(strings(c) for c in claims if c['cId'] in test))
    forbidden.update(' '.join(s.lower().split()) for s in sets['ArgKP'][0].argument)
    drop=set().union(*(strings(c) for c in claims if strings(c)&forbidden))
    raw,e,z=background(forbidden|drop)
    assert not {' '.join(s.lower().split()) for s in raw}&forbidden
    out={}
    for m in MODELS:
        v=e[m]
        d=v[:,0]-v[:,1]
        w=axis(d)
        C=d.T@(z[:,0]-z[:,1])
        Q=np.linalg.qr(C)[0]
        residual=unit(w-Q@(Q.T@w))
        print(m,'axis share projected on three controls',round(float(np.linalg.norm(Q.T@w)**2),3))
        out[m]={'para':w,'sent':unit(C[:,0]),'opp':axis((v[::2]-v[1::2]).reshape(-1,v.shape[-1])),'resid':residual}
    return out
