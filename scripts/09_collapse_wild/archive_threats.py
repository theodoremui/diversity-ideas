# Checks for two threats to proposal 09:
#  (1) page text that is not the writer's (author bios, taglines, repeated blocks) and carries local names;
#  (2) mixing of text sources and uneven coverage over time.
# Outcome scores (local specificity) are computed ONLY on articles published before 2022-12-01.
# Post-2022 data are used only for format and coverage counts, never for local specificity.
#
# Usage (from the repository root, with spacy and en_core_web_sm installed):
#     python scripts/09_collapse_wild/archive_threats.py > archive_threats.log
# Derived per-article scores and the NER cache go to data/derived/09_collapse_wild/ (git-ignored).
# Only aggregate tables are printed. No text leaves the machine.
import pandas as pd, numpy as np, glob, re, collections, pickle, os, sys, time
from pathlib import Path
R = str(Path(__file__).resolve().parents[2])
A = R + '/data/corpus/opinions_2010_2026/current/articles'
OUT = os.environ.get('THREATS_OUT', R + '/data/derived/09_collapse_wild/')
os.makedirs(OUT, exist_ok=True)
t0 = time.time()
def log(*x): print(f'[{time.time()-t0:6.0f}s]', *x, flush=True)

cols = ['institution','year','month','genre','paragraphs','body','source_archive','extraction_method','original_url','canonical_url','published']
a = pd.concat([pd.read_parquet(f, columns=cols) for f in glob.glob(A+'/*/*.parquet')], ignore_index=True)
a = a[~a.genre.astype(str).isin(['satire','letter'])].reset_index(drop=True)
a['t'] = pd.to_datetime(a.published, errors='coerce', utc=True)
log('archive articles (no satire/letters):', len(a))

# ---------- furniture detection ----------
def normp(p): return re.sub(r'\s+',' ', re.sub(r'[^a-z0-9 ]',' ', p.lower())).strip()
BIO = re.compile(r"(\b(is|are|was) (a|an|the)\b.{0,90}\b(freshman|first-year|sophomore|junior|senior|student|graduate|alum\w*|professor|lecturer|columnist|candidate|major|studying|resident|staffer|fellow|member|editor|writer|director|president)\b)"
                 r"|(\b(her|his|their) (email|e-mail)\b)|(@[\w.]+\.(edu|com|org))|(\bcan be reached at\b)|(\bfollow (him|her|them|us) on\b)"
                 r"|(\b(usually|regularly) appears\b)|(\bappears (every|on alternate|biweekly)\b)|(\bcolumn (runs|appears)\b)|(\bviews expressed\b)"
                 r"|(\bwrites (a|the)\b.{0,40}\bcolumn\b)|(\bsubmit (a|your)\b.{0,30}\b(op-ed|letter|guest)\b)", re.I)
def tail_bio_flags(ps):
    f = [False]*len(ps)
    for k in (1,2):
        if len(ps) >= k+1:
            p = ps[-k]
            if len(p.split()) <= 90 and BIO.search(p): f[-k] = True
    return f
a['ps'] = a.paragraphs.map(lambda x: [str(p) for p in x] if x is not None and len(x) else [])
rep = collections.defaultdict(set)
for i,(c,ps) in enumerate(zip(a.institution,a.ps)):
    for p in ps:
        n = normp(p)
        if len(n.split()) >= 8: rep[(c,n)].add(i)
REP = {k for k,v in rep.items() if len(v) >= 3}
def flags(i):
    c, ps = a.institution[i], a.ps[i]
    tb = tail_bio_flags(ps)
    rp = [(c,normp(p)) in REP for p in ps]
    return tb, rp
F = [flags(i) for i in range(len(a))]
a['bio_tail'] = [any(tb) for tb,_ in F]
a['any_rep'] = [any(rp) for _,rp in F]
a['furn_share'] = [ (sum(len(p.split()) for p,b,r in zip(ps,tb,rp) if b or r) / max(sum(len(p.split()) for p in ps),1)) for ps,(tb,rp) in zip(a.ps,F)]
a['furn_flags'] = [[b or r for b,r in zip(tb,rp)] for tb,rp in F]

fmt = a[(a.year>=2016)].groupby(['institution','year']).agg(n=('bio_tail','size'), bio=('bio_tail','mean'), rep=('any_rep','mean'), furn=('furn_share','mean')).reset_index()
log('PART 1: furniture prevalence by campus-year (format only, all years)')
print(fmt.pivot(index='institution', columns='year', values='bio').round(2).to_string())
print('any repeated paragraph:'); print(fmt.pivot(index='institution', columns='year', values='rep').round(2).to_string())
# swing in bio rate within campus over 2016-2026
sw = fmt.groupby('institution').bio.agg(lambda s: s.max()-s.min()).round(2)
print('within-campus range of bio-tail rate 2016-2026:', sw.to_dict())

# source mix
a['wayback'] = a.source_archive.astype(str).str.contains('web.archive.org')
modal = a.groupby('institution').extraction_method.agg(lambda s: s.value_counts().index[0])
a['nonmodal_extractor'] = a.extraction_method != a.institution.map(modal)
sm = a[a.year>=2016].groupby(['institution','year']).agg(wayback=('wayback','mean'), other_extractor=('nonmodal_extractor','mean')).reset_index()
print('share from Wayback copies:'); print(sm.pivot(index='institution',columns='year',values='wayback').round(2).to_string())
print('share not using the campus\'s main extractor:'); print(sm.pivot(index='institution',columns='year',values='other_extractor').round(2).to_string())

# ---------- coverage from the current snapshot's aggregate report ----------
cov = pd.read_csv(R+'/data/corpus/opinions_2010_2026/current/reports/coverage.csv')
cov = cov[cov.institution.isin(a.institution.unique()) & (cov.year>=2016)]
cov['complete'] = cov.articles/(cov.articles+cov.unresolved_dated_urls).replace(0,np.nan)
log('coverage: accepted / (accepted + unresolved dated URLs)')
print(cov.pivot(index='institution',columns='year',values='complete').round(2).to_string())

# ---------- PART 2: local specificity with and without furniture (pre-2022 only) ----------
import spacy
nlp = spacy.load('en_core_web_sm', disable=['lemmatizer'])
KEEP = {'PERSON','ORG','FAC','GPE','LOC','EVENT','NORP','WORK_OF_ART'}
def norme(s): return re.sub(r"^(the|a)\s+","",re.sub(r"[’'`]s$","",s.lower().strip()))
pre = a[(a.t>='2017-01-01')&(a.t<'2022-12-01')&(a.ps.map(len)>=3)].copy()
pre['sem'] = pre.t.dt.year.astype(str)+np.where(pre.t.dt.month<=6,'S','F')
pre = pre.sample(frac=1, random_state=0).groupby(['institution','sem']).head(60)
log('PART 2 docs (pre-Dec-2022):', len(pre))
CK = OUT+'para_ner.pkl'
if os.path.exists(CK):
    para_sents = pickle.load(open(CK,'rb'))
else:
    flat = [(i,j,p[:4000]) for i,ps in zip(pre.index, pre.ps) for j,p in enumerate(ps)]
    para_sents = collections.defaultdict(list)
    for (i,j,_), doc in zip(flat, nlp.pipe([x[2] for x in flat], batch_size=64)):
        for s in doc.sents:
            para_sents[i].append((j, {norme(e.text) for e in s.ents if e.label_ in KEEP and len(e.text)>2}))
    para_sents = dict(para_sents); pickle.dump(para_sents, open(CK,'wb'))
log('NER done')
camps = sorted(pre.institution.unique())
def score(version):
    # version 'full' uses all sentences; 'clean' drops sentences in furniture paragraphs (for lists and scoring)
    docs = {}
    for i in pre.index:
        ff = a.furn_flags[i]
        S = [E for j,E in para_sents.get(i,[]) if version=='full' or not ff[j]]
        docs[i] = S
    yr = pre.t.dt.year
    df = collections.defaultdict(collections.Counter); nd = collections.Counter()
    for i in pre.index:
        E = set().union(*docs[i]) if docs[i] else set()
        df[(pre.institution[i], yr[i])].update(E); nd[(pre.institution[i], yr[i])] += 1
    memo = {}
    def local(c,y,e,own):
        if (df[(c,y)][e] - (1 if e in own else 0)) < 2: return False
        k=(c,y,e)
        if k not in memo:
            oth = sum(df[(k2,y)][e] for k2 in camps if k2!=c); n_oth = sum(nd[(k2,y)] for k2 in camps if k2!=c)
            memo[k] = df[(c,y)][e]/max(nd[(c,y)],1) > 4*((oth+0.5)/max(n_oth,1))
        return memo[k]
    out = {}; hits_in_furn = {}
    for i in pre.index:
        c,y = pre.institution[i], yr[i]
        S = docs[i]; own = set().union(*S) if S else set()
        out[i] = sum(any(local(c,y,e,own) for e in s) for s in S)/max(len(S),1)
        if version=='full':
            ff = a.furn_flags[i]
            hs = [j for j,E in para_sents.get(i,[]) if any(local(c,y,e,own) for e in E)]
            hits_in_furn[i] = (sum(ff[j] for j in hs), len(hs))
    return pd.Series(out), hits_in_furn, (df, nd, local)
full, hf, _ = score('full')
clean, _, lists_clean = score('clean')
pre['loc_full'] = full; pre['loc_clean'] = clean; pre['gap'] = pre.loc_full - pre.loc_clean
pre['furn_hits'] = [hf[i][0] for i in pre.index]; pre['all_hits'] = [hf[i][1] for i in pre.index]
pre['yr'] = pre.t.dt.year
log('PART 2 results: local specificity, full text vs furniture removed (pre-2022 only)')
g = pre.groupby('institution').agg(n=('gap','size'), full=('loc_full','mean'), clean=('loc_clean','mean'), gap=('gap','mean'), bio=('bio_tail','mean'), furn_hits=('furn_hits','sum'), all_hits=('all_hits','sum'))
g['share_hits_in_furniture'] = g.furn_hits/g.all_hits
print(g.round(3).to_string())
cy = pre.groupby(['institution','yr']).agg(gap=('gap','mean'), bio=('bio_tail','mean')).reset_index()
print('campus-year gap (full - clean):'); print(cy.pivot(index='institution',columns='yr',values='gap').round(3).to_string())
# does the artifact move with format? within-campus correlation of campus-year gap and bio rate
cy['gap_dm'] = cy.gap - cy.groupby('institution').gap.transform('mean'); cy['bio_dm'] = cy.bio - cy.groupby('institution').bio.transform('mean')
print('within-campus corr(gap, bio rate) across campus-years: %.2f (n=%d)' % (cy.gap_dm.corr(cy.bio_dm), len(cy)))
# docs with vs without a bio tail
print('mean gap, docs with bio tail: %.3f; without: %.3f' % (pre[pre.bio_tail].gap.mean(), pre[~pre.bio_tail].gap.mean()))

# ---------- PART 3: same article, two extractions (legacy vs archive), pre-2022 only ----------
def nurl(u): return re.sub(r'^https?://(www\.)?','',str(u)).split('?')[0].rstrip('/').lower()
def slugkey(u, y):
    # last path segment plus year: matches Cornell's old WordPress URLs to its SNworks URLs
    # and UC Davis's zero-padded dates to unpadded ones
    seg = nurl(u).split('/')[-1]
    return (int(y), seg) if len(seg) >= 12 and not seg.isdigit() else None
legmap = {'cornell':'cornell-opinion','dartmouth':'dartmouth-opinion','upenn':'upenn-opinion','swarthmore':'swarthmore-opinions','ucdavis':'ucdavis-opinions',
          'ucr':'ucr-opinions','ucsb':'ucsb-opinion','ucsd':'ucsd-opinion','uoregon':'uoregon-opinion','utaustin':'utaustin-opinions','ucsantacruz':'ucsantacruz-opinion'}
pairs = []
for c,f in legmap.items():
    try:
        L = pd.read_parquet(f'{R}/data/legacy_2023/opinion/{f}.parquet', columns=['url','body','year'])
    except Exception as ex:
        log('skip unreadable legacy file', f, type(ex).__name__); continue
    L = L[L.body.notna() & (L.year>=2017) & (L.year<=2022)]
    L['k'] = L.url.map(nurl)
    sub = a[(a.institution==c)&(a.t>='2017-01-01')&(a.t<'2022-12-01')]
    km, ks = {}, {}
    for i,u1,u2,y in zip(sub.index, sub.original_url, sub.canonical_url, sub.t.dt.year):
        km[nurl(u1)] = i; km[nurl(u2)] = i
        for u in (u1,u2):
            sk = slugkey(u, y)
            if sk: ks[sk] = i
    L['i'] = [km.get(k, ks.get(slugkey(u, y))) for k,u,y in zip(L.k, L.url, L.year)]
    L = L[L.i.notna()].drop_duplicates('i')
    log(f'  {c}: {len(L)} linked legacy-archive pairs')
    L = L.sample(min(len(L),120), random_state=0)
    for i,b in zip(L.i.astype(int), L.body): pairs.append((c, i, b))
log('PART 3 linked pairs:', len(pairs), collections.Counter(p[0] for p in pairs))
df_c, nd_c, local_c = lists_clean
def loc_text(c, y, text, nlp_docs):
    S = [{norme(e.text) for e in s.ents if e.label_ in KEEP and len(e.text)>2} for s in nlp_docs.sents]
    return sum(any(local_c(c,y,e,set()) for e in s) for s in S)/max(len(S),1), len(S)
res = []
texts_leg = [b[:12000] for _,_,b in pairs]
texts_arc = ['\n\n'.join(p for p,ff in zip(a.ps[i], a.furn_flags[i]) if not ff)[:12000] for _,i,_ in pairs]
texts_arc_full = [a.body[i][:12000] if isinstance(a.body[i],str) else '' for _,i,_ in pairs]
dl = list(nlp.pipe(texts_leg, batch_size=32)); da = list(nlp.pipe(texts_arc, batch_size=32)); dfu = list(nlp.pipe(texts_arc_full, batch_size=32))
for (c,i,_),x,y_,z in zip(pairs, dl, da, dfu):
    yy = a.t[i].year
    l,_ = loc_text(c,yy,'',x); r_,_ = loc_text(c,yy,'',y_); f_,_ = loc_text(c,yy,'',z)
    res.append((c, l, r_, f_))
r = pd.DataFrame(res, columns=['c','legacy','archive_clean','archive_full'])
r['d_legacy_vs_clean'] = r.legacy - r.archive_clean
r['d_full_vs_clean'] = r.archive_full - r.archive_clean
log('PART 3 results: same articles, legacy extraction vs archive extraction (furniture removed)')
print(r.groupby('c')[['legacy','archive_full','archive_clean','d_legacy_vs_clean','d_full_vs_clean']].mean().round(3).to_string())
print('overall mean legacy - archive_clean: %.3f; share of pairs differing by >0.05: %.2f' % (r.d_legacy_vs_clean.mean(), (r.d_legacy_vs_clean.abs()>0.05).mean()))
print('share of pairs differing by >0.05, by campus:', (r.assign(big=r.d_legacy_vs_clean.abs()>0.05).groupby('c').big.mean().round(2)).to_dict())

# ---------- PART 4: positive control for the repeated-block detector on Princeton legacy text ----------
P = pd.read_parquet(R+'/data/legacy_2023/opinion/princeton-opinion.parquet', columns=['body','year'])
P = P[P.body.notna() & (P.year>=2016) & (P.year<=2024)].reset_index(drop=True)
blocks = [[normp(x) for x in re.split(r'\n\s*\n', b) if len(normp(x).split())>=6] for b in P.body]
cnt = collections.Counter(x for bl in blocks for x in set(bl))
reps = {x for x,n in cnt.items() if n>=3}
P['flag'] = [any(x in reps for x in bl) for bl in blocks]
P['supt'] = [any(('superintendent' in x) and x in reps for x in bl) for bl in blocks]
log('PART 4 Princeton: articles with a repeated block: %.3f; with the repeated superintendent headline: %d of %d' % (P.flag.mean(), P.supt.sum(), len(P)))
pre[['institution','sem','loc_full','loc_clean','gap','bio_tail']].to_parquet(OUT+'threat_scores.parquet')
log('done')
