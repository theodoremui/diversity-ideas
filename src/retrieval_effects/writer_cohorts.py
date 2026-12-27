"""Writer designs (experiments, Section 6): Design 2 (same writers) and Design 3 (newcomer cohorts).

Both take the piece-level panel of designs.py (one campus or several) plus every byline of the campus's
two sections, so that newcomer status can look back across both.
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm

from .article_cleaning import writer_key, HOUSE_BYLINE
from .archive_corpus import semester_index
from .field_study_designs import REMOTE, LESS_SEARCH, add_keys

# First semester whose four-semester look-back is covered in both sections (coverage >= 0.95).
# Cornell's opinion coverage in 2015 is 0.63 and its news starts mid-2015, so its look-back is covered
# only from spring 2016, and the first valid Cornell cohort is spring 2018.
COVERED_FROM = {'cornell': '2016S', 'dartmouth': '2014S', 'upenn': '2014S', 'utaustin': '2014S', 'ucsd': '2014S'}


def sem_shift(sem, k):
    i = semester_index(sem) + k
    return f"{i // 2}{'F' if i % 2 else 'S'}"


def sems_between(a, b):
    return [sem_shift(a, k) for k in range(semester_index(b) - semester_index(a) + 1)]


# ----------------------------------------------------------------------------- bylines

def all_bylines(df):
    """One row per (campus, writer key, section, semester) from every named single person in a byline.

    House accounts are dropped. News bylines with several reporters give one row per reporter."""
    rows = []
    for c, desk, sem, authors, w in zip(df.campus, df.desk, df.semester, df.authors, df.writer):
        names = [a for a in authors if not HOUSE_BYLINE.search(a)]
        keys = {writer_key(a) for a in names} - {None}
        if desk == 'opinion' and w:
            keys = {w} if len(authors) <= 1 else keys
        for k in keys:
            rows.append((c, k, desk, sem))
    return pd.DataFrame(rows, columns=['campus', 'writer', 'desk', 'semester']).drop_duplicates()


# ----------------------------------------------------------------------------- Design 2

def career_terms(op):
    """Earlier pieces by the writer (log1p) and semesters since the first byline, per piece."""
    op = op.sort_values(['campus', 'writer', 'date'])
    op['prior_pieces'] = op.groupby(['campus', 'writer']).cumcount()
    first = op.groupby(['campus', 'writer']).semester.transform(lambda s: min(s, key=semester_index))
    op['career_sem'] = [semester_index(s) - semester_index(f) for s, f in zip(op.semester, first)]
    op['log_prior'] = np.log1p(op.prior_pieces)
    return op


def career_shape(op):
    """Coefficients of the career curve, from pre-2022 writers whose run ended before 2022 and lasted
    at least four semesters (fixed before the freeze; used as an offset)."""
    span = op.groupby(['campus', 'writer']).semester.agg(
        lambda s: (min(s, key=semester_index), max(s, key=semester_index)))
    ok = [k for k, (a, b) in span.items() if semester_index(b) < semester_index('2022S')
          and semester_index(b) - semester_index(a) >= 3]
    d = op.set_index(['campus', 'writer']).loc[ok].reset_index()
    X = pd.concat([pd.get_dummies(d.campus + ':' + d.writer, dtype=float), d[['log_prior', 'career_sem']]], axis=1)
    r = sm.GLM(d.q.to_numpy(), X, family=sm.families.Poisson(), offset=np.log(d.n_sent.to_numpy())).fit()
    return dict(log_prior=float(r.params['log_prior']), career_sem=float(r.params['career_sem']),
                writers=len(ok), pieces=len(d))


def news_level(panel):
    """The campus's mean news grounding share by month (falling back to the semester)."""
    news = panel[panel.desk == 'news'].assign(share=lambda d: d.q / d.n_sent)
    by_m = news.groupby(['campus', 'ym']).share.mean()
    by_s = news.groupby(['campus', 'semester']).share.mean()
    return by_m, by_s


def select_writers(op, start, lookback=4, min_pieces=2):
    """Writers with at least two single-author pieces in the four semesters before `start`."""
    window = [sem_shift(start, -k) for k in range(lookback, 0, -1)]
    pre = op[op.semester.isin(window)]
    if start == '2023S':
        pre = pre[pre.date < '2022-11-30']
    n = pre.groupby(['campus', 'writer']).size()
    return set(n[n >= min_pieces].index), window


def design2(panel, career, start='2023S', post=LESS_SEARCH, news_adjust=True):
    """Within-writer change after `start` for writers selected by pre-release status.

    Poisson with writer fixed effects; exposure log(n_sent); offsets: the career curve, and (if
    news_adjust) the log of the campus's news level in the same month. Returns the estimate, its
    writer-clustered SE and the attrition counts."""
    p = panel[panel.desk == 'opinion']
    op = career_terms(p[p.writer.notna() & (p.authors.map(len) <= 1)].copy())
    sel, window = select_writers(op, start)
    outcome_pre = [s for s in window if s not in REMOTE]
    d = op[[k in sel for k in zip(op.campus, op.writer)]]
    d = d[d.semester.isin(outcome_pre + list(post))].copy()
    if start == '2023S':
        d = d[(d.date < '2022-11-30') | (d.date >= '2023-01-01')]
    d['post'] = d.semester.isin(post).astype(int)
    npost = d[d.post == 1].groupby(['campus', 'writer']).size()
    cont = set(npost[npost >= 2].index)
    d = d[[k in cont for k in zip(d.campus, d.writer)]]
    off = np.log(d.n_sent.to_numpy()) + career['log_prior'] * d.log_prior.to_numpy() + career['career_sem'] * d.career_sem.to_numpy()
    if news_adjust:
        by_m, by_s = news_level(panel)
        lvl = [by_m.get((c, m), by_s.get((c, s), np.nan)) for c, m, s in zip(d.campus, d.ym, d.semester)]
        off = off + np.log(np.asarray(lvl, dtype=float))
    ok = np.isfinite(off)
    d, off = d[ok], off[ok]
    if d.post.sum() == 0 or len(d) == 0:
        return dict(est=np.nan, se=np.nan, selected=len(sel), continuing=len(cont))
    X = pd.concat([pd.get_dummies(d.campus + ':' + d.writer, dtype=float), d[['post']].astype(float)], axis=1)
    r = sm.GLM(d.q.to_numpy(), X, family=sm.families.Poisson(), offset=off).fit(
        cov_type='cluster', cov_kwds={'groups': pd.factorize(d.campus + ':' + d.writer)[0]})
    return dict(est=float(r.params['post']), se=float(r.bse['post']), selected=len(sel), continuing=len(cont),
                pieces=len(d), continuation_rate=len(cont) / max(1, len(sel)))


D2_PLACEBOS = {'2018S': ('2018S', '2018F', '2019S'), '2018F': ('2018F', '2019S', '2019F'), '2019S': ('2019S', '2019F')}


def design2_all(panel):
    career = career_shape(career_terms(panel[(panel.desk == 'opinion') & panel.writer.notna()
                                             & (panel.authors.map(len) <= 1)].copy()))
    out = {'career': career}
    for adj in (True, False):
        out[f'real_news_adjusted={adj}'] = design2(panel, career, news_adjust=adj)
        for s, post in D2_PLACEBOS.items():
            out[f'placebo_{s}_news_adjusted={adj}'] = design2(panel, career, start=s, post=post, news_adjust=adj)
    return out


# ----------------------------------------------------------------------------- Design 3

def cohort_group(sem):
    i = semester_index(sem)
    if semester_index('2016S') <= i <= semester_index('2019F'):
        return 'pre'
    if semester_index('2020S') <= i <= semester_index('2021F'):
        return 'remote'
    if semester_index('2022S') <= i <= semester_index('2022F'):
        return 'straddle'
    if semester_index('2023S') <= i <= semester_index('2024S'):
        return 'post1'
    if i >= semester_index('2024F'):
        return 'post2'
    return None


def newcomers(bylines, campus_cover=COVERED_FROM, lookback=4):
    """First semester in each section for each writer, whether they are new (no byline in either
    section in the four semesters before), and whether the look-back is covered."""
    by = bylines.copy()
    by['si'] = by.semester.map(semester_index)
    first = by.groupby(['campus', 'writer', 'desk']).si.min().rename('first_si').reset_index()
    any_sems = by.groupby(['campus', 'writer']).si.apply(set)
    rows = []
    for c, w, desk, fs in first.itertuples(index=False):
        prior = {s for s in any_sems[(c, w)] if fs - lookback <= s < fs}
        covered = fs - lookback >= semester_index(campus_cover[c])
        sem = f"{fs // 2}{'F' if fs % 2 else 'S'}"
        rows.append((c, w, desk, sem, not prior, bool(prior), covered))
    return pd.DataFrame(rows, columns=['campus', 'writer', 'desk', 'first_semester', 'new', 'switcher', 'covered'])


def design3_first_semester(panel, bylines):
    """First-semester grounding of new opinion writers against new reporters, post1 against pre.

    One observation per writer: qualifying sentences and scored sentences summed over the writer's
    first-semester pieces (each writer counts once). Poisson with campus-by-section and
    campus-by-cohort effects; the coefficient of opinion x post1 is the T5-style contrast."""
    nc = newcomers(bylines)
    nc = nc[nc.new & nc.covered]
    nc['group'] = nc.first_semester.map(cohort_group)
    nc = nc[nc.group.notna()]
    rows = []
    for desk in ('opinion', 'news'):
        p = panel[panel.desk == desk]
        if desk == 'opinion':
            p = p[p.writer.notna() & (p.authors.map(len) <= 1)]
            keyed = p.assign(wk=p.writer)
        else:
            keyed = p.assign(wk=p.authors.map(lambda a: [writer_key(x) for x in a if not HOUSE_BYLINE.search(x)])).explode('wk')
            keyed = keyed[keyed.wk.notna()]
        f = nc[nc.desk == desk].set_index(['campus', 'writer'])
        keyed = keyed[[(c, w) in f.index for c, w in zip(keyed.campus, keyed.wk)]]
        keyed = keyed[[s == f.loc[(c, w), 'first_semester'] for c, w, s in zip(keyed.campus, keyed.wk, keyed.semester)]]
        g = keyed.groupby(['campus', 'wk']).agg(q=('q', 'sum'), n_sent=('n_sent', 'sum'), pieces=('q', 'size')).reset_index()
        g['group'] = [f.loc[(c, w), 'group'] for c, w in zip(g.campus, g.wk)]
        g['desk'] = desk
        rows.append(g)
    d = pd.concat(rows, ignore_index=True)
    d = d[d.group.isin(['pre', 'post1', 'post2'])]
    d['opinion'] = (d.desk == 'opinion').astype(int)
    for gname in ('post1', 'post2'):
        d[f'op_{gname}'] = ((d.group == gname) & (d.opinion == 1)).astype(int)
    X = pd.concat([pd.get_dummies(d.campus + ':' + d.desk, dtype=float),
                   pd.get_dummies(d.campus + ':' + d.group, dtype=float, drop_first=True),
                   d[['op_post1', 'op_post2']].astype(float)], axis=1)
    X = X.loc[:, X.std() > 0]
    r = sm.GLM(d.q.to_numpy(), X, family=sm.families.Poisson(), offset=np.log(d.n_sent.to_numpy())).fit(cov_type='HC1')
    counts = d.groupby(['desk', 'group']).size().unstack(fill_value=0)
    # opinion-only comparison (no news contrast)
    o = d[d.opinion == 1]
    Xo = pd.concat([pd.get_dummies(o.campus, dtype=float), (o.group == 'post1').astype(float).rename('post1'),
                    (o.group == 'post2').astype(float).rename('post2')], axis=1)
    ro = sm.GLM(o.q.to_numpy(), Xo, family=sm.families.Poisson(), offset=np.log(o.n_sent.to_numpy())).fit(cov_type='HC1')
    return dict(did_post1=(float(r.params.get('op_post1', np.nan)), float(r.bse.get('op_post1', np.nan))),
                did_post2=(float(r.params.get('op_post2', np.nan)), float(r.bse.get('op_post2', np.nan))),
                opinion_only_post1=(float(ro.params['post1']), float(ro.bse['post1'])),
                counts=counts.to_dict(), switchers=int(newcomers(bylines).switcher.sum()))
