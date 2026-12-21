"""Designs, periods, pre-trend intervals and inference (experiments, Section 6).

Everything here works on a panel with one row per scored piece:
    campus, desk ('opinion' or 'news'), date, ym, semester, q (qualifying sentences, a mean over list
    draws), n_sent (scored sentences), words, writer, crisis (campus-semester crisis intensity),
    flash (piece touches a flashpoint topic), topic (optional).

Scales: the primary estimator is a Poisson model of q with log(n_sent) as exposure (proportional
effects); the linear model of the share q / n_sent is always reported beside it.
"""
import re

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import optimize, stats

from .corpus import semester_index
from .settings import SEED

# ----------------------------------------------------------------------------- periods

REMOTE = ('2020S', '2020F', '2021S')
LESS_SEARCH = ('2023S', '2023F', '2024S')
TRANSITION = ('2024F',)
TRANSITION_MONTHS = ('2022-12',)
REFERENCE_FIRST = '2016S'


def period_of(semester, ym):
    """The period a piece belongs to; None for the dropped transition month and pre-2016 pieces."""
    if ym in TRANSITION_MONTHS or semester_index(semester) < semester_index(REFERENCE_FIRST):
        return None
    if semester in REMOTE:
        return 'remote'
    if semester_index(semester) <= semester_index('2022F'):
        return 'pre'
    if semester in LESS_SEARCH:
        return 'less'
    if semester in TRANSITION:
        return 'transition'
    return 'more'


def academic_year(date):
    """Academic year starting in July: Sept 2022 and March 2023 are both 2022."""
    return date.year - (date.month < 7)


# ----------------------------------------------------------------------------- covariates

CRISIS_WORDS = re.compile(
    r"\b(protest\w*|rall(y|ies|ied)|encampment\w*|arrest\w*|lawsuit\w*|sued|su(e|ing) the|investigation\w*|"
    r"resign\w*|federal funding|executive order\w*|visas?|sit-in\w*|walkout\w*|deport\w*|subpoena\w*)\b", re.I)
FLASHPOINT_WORDS = re.compile(
    r"\b(israel\w*|gaza\w*|palestin\w*|hamas|antisemit\w*|anti-semit\w*|encampment\w*|federal funding|"
    r"dei|diversity, equity,? and inclusion|sb ?17|sb ?37|senate bill 17|senate bill 37)\b", re.I)


def crisis_intensity(df):
    """Share of a campus's news articles in each semester that match the fixed crisis word list."""
    news = df[df.desk == 'news']
    hit = news.kept_paragraphs.map(lambda ps: bool(CRISIS_WORDS.search(' '.join(ps))))
    return hit.groupby([news.campus, news.semester]).mean().rename('crisis')


def flashpoint(df):
    """A piece touches a flashpoint topic if its title or first 200 words match the fixed list."""
    first = df.kept_paragraphs.map(lambda ps: ' '.join(' '.join(ps).split()[:200]))
    return (df.title.fillna('') + ' ' + first).map(lambda t: bool(FLASHPOINT_WORDS.search(t)))


# ----------------------------------------------------------------------------- weights

def campus_weights(panel, equal=True):
    """Each campus carries equal total weight in each section (mean weight 1); else article weights."""
    if not equal:
        return np.ones(len(panel))
    n = panel.groupby(['campus', 'desk']).q.transform('size').to_numpy()
    cells = panel.groupby(['campus', 'desk']).ngroups
    return len(panel) / (cells * n)


# ----------------------------------------------------------------------------- estimation

def _design(panel, terms, fe, offset_extra=None):
    """Design matrix: fixed-effect dummies (dense) plus the named term columns."""
    blocks = []
    for f in fe:
        blocks.append(pd.get_dummies(panel[f], prefix=f, drop_first=False, dtype=float))
    X = pd.concat(blocks + [panel[terms].astype(float)], axis=1)
    # drop one dummy per extra FE block to avoid exact collinearity with the first block
    keep = []
    for k, f in enumerate(fe):
        cols = [c for c in X.columns if c.startswith(f + '_')]
        keep += cols if k == 0 else cols[1:]
    X = X[keep + list(terms)]
    X = X.loc[:, X.std() > 0]
    return X


def fit(panel, terms, scale='poisson', fe=('cym', 'cdesk'), weights=None, cluster='cluster',
        crisis_beta=None, outcome='q'):
    """Fit the Design 1 equation on one scale; returns (params, cluster-robust covariance, result)."""
    d = panel
    X = _design(d, list(terms), list(fe))
    w = np.ones(len(d)) if weights is None else np.asarray(weights)
    groups = pd.factorize(d[cluster])[0]
    adj = 0.0 if crisis_beta is None else crisis_beta * d.opinion.to_numpy() * d.crisis.to_numpy()
    if scale == 'poisson':
        model = sm.GLM(d[outcome].to_numpy(), X, family=sm.families.Poisson(),
                       offset=np.log(d.n_sent.to_numpy()) + adj, var_weights=w)
        res = model.fit(cov_type='cluster', cov_kwds={'groups': groups}, maxiter=200)
    else:
        y = d[outcome].to_numpy() / d.n_sent.to_numpy() - adj
        res = sm.WLS(y, X, weights=w).fit(cov_type='cluster', cov_kwds={'groups': groups})
    names = [t for t in terms if t in X.columns]
    return res.params[names], res.cov_params().loc[names, names], res


def add_keys(panel):
    """Fixed-effect and cluster keys, period dummies and the opinion indicator."""
    p = panel.copy()
    p['opinion'] = (p.desk == 'opinion').astype(int)
    p['cym'] = p.campus + ':' + p.ym
    p['cdesk'] = p.campus + ':' + p.desk
    p['ay'] = p.date.map(academic_year)
    p['cluster'] = p.campus + ':' + p.ay.astype(str)
    p['period'] = [period_of(s, m) for s, m in zip(p.semester, p.ym)]
    p = p[p.period.notna()].copy()
    for per in ('remote', 'less', 'transition', 'more'):
        p[f'op_{per}'] = ((p.period == per) & (p.opinion == 1)).astype(int)
    p['op_post'] = (p.period.isin(['less', 'transition', 'more']) & (p.opinion == 1)).astype(int)
    p['op_crisis'] = p.opinion * p.crisis
    if 'topic' in p:
        p['cdesk_topic'] = p.cdesk + ':' + p.topic.astype(str)
    return p


def crisis_slope(panel, scale='poisson', weights=None):
    """Slope of opinion x crisis intensity, estimated on 2016 to 2019 and then held fixed."""
    pre = panel[panel.date < '2020-01-01']
    w = None if weights is None else np.asarray(weights)[(panel.date < '2020-01-01').to_numpy()]
    b, _, _ = fit(pre, ['op_crisis'], scale, weights=w)
    return float(b.get('op_crisis', 0.0))


PERIOD_TERMS = ['op_remote', 'op_less', 'op_transition', 'op_more']


def design1(panel, scale='poisson', within_topic=False, equal_weights=True):
    """Opinion versus news: total (or within-topic) change in each period, crisis slope fixed from 2016-19."""
    w = campus_weights(panel, equal_weights)
    beta_c = crisis_slope(panel, scale, w)
    fe = ('cym', 'cdesk_topic') if within_topic else ('cym', 'cdesk')
    b, V, res = fit(panel, PERIOD_TERMS, scale, fe=fe, weights=w, crisis_beta=beta_c)
    return dict(params=b, cov=V, crisis_beta=beta_c, n=len(panel))


# ----------------------------------------------------------------------------- event study

def event_semesters(panel):
    """Semester grid without the remote semesters (fall 2021 follows fall 2019 for this purpose)."""
    sems = sorted({s for s in panel.semester if s not in REMOTE}, key=semester_index)
    return sems


def event_study(panel, scale='poisson', reference=('2022F',), equal_weights=True, within_topic=False):
    """Opinion-minus-news coefficients by semester relative to the reference semester(s).

    The remote semesters get their own indicators and are not part of the event-time grid."""
    p = panel.copy()
    sems = event_semesters(p)
    terms = []
    for s in sems + list(REMOTE):
        if s in reference:
            continue
        col = f'es_{s}'
        p[col] = ((p.semester == s) & (p.opinion == 1)).astype(int)
        if p[col].sum():
            terms.append(col)
    w = campus_weights(p, equal_weights)
    beta_c = crisis_slope(add_crisis_cols(p), scale, w)
    fe = ('cym', 'cdesk_topic') if within_topic else ('cym', 'cdesk')
    b, V, _ = fit(p, terms, scale, fe=fe, weights=w, crisis_beta=beta_c)
    return b, V, sems


def add_crisis_cols(p):
    if 'op_crisis' not in p:
        p = p.assign(op_crisis=p.opinion * p.crisis)
    return p


# ----------------------------------------------------------------------------- pre-trend intervals

def trend_stopped_upper(b, V, post=LESS_SEARCH, alpha=0.025):
    """Interval 1: mean post coefficient, event study normalized at fall 2021 to fall 2022.

    Returns (estimate, one-sided upper 1-alpha bound, lower 1-alpha bound)."""
    names = [f'es_{s}' for s in post if f'es_{s}' in b.index]
    l = np.zeros(len(b))
    for nme in names:
        l[list(b.index).index(nme)] = 1 / len(names)
    est = float(l @ b.to_numpy())
    se = float(np.sqrt(l @ V.to_numpy() @ l))
    z = stats.norm.ppf(1 - alpha)
    return est, est + z * se, est - z * se, se


def _sd_bias_lp(c, n_periods, ref_pos):
    """max c'delta over delta with delta[ref]=0 and |second differences| <= 1 (M = 1)."""
    T = n_periods
    A, bnd = [], []
    for t in range(1, T - 1):
        row = np.zeros(T)
        row[t - 1], row[t], row[t + 1] = 1, -2, 1
        A.append(row); bnd.append(1.0)
        A.append(-row); bnd.append(1.0)
    A_eq = np.zeros((1, T)); A_eq[0, ref_pos] = 1
    best = 0.0
    for sign in (1, -1):
        r = optimize.linprog(-sign * c, A_ub=np.array(A), b_ub=np.array(bnd), A_eq=A_eq, b_eq=[0.0],
                             bounds=[(None, None)] * T, method='highs')
        if r.status == 3:
            return np.inf
        best = max(best, -r.fun)
    return best


def flci_sd(b, V, sems, M, post=LESS_SEARCH, reference='2022F', alpha=0.025):
    """Rambachan and Roth (2023) fixed-length interval under the smoothness class Delta^SD(M).

    Target: the mean opinion-minus-news effect over the `post` semesters. Event study normalized at
    `reference` (coefficient 0). The estimator is l'beta_post + v'beta_pre with v chosen to minimize
    worst-case bias plus the one-sided critical value times the standard error; v must cancel linear
    trends, which the class leaves unrestricted. Returns (centre, one-sided upper and lower bounds)."""
    grid = [s for s in sems if semester_index(s) <= semester_index(post[-1])]
    pos = {s: i for i, s in enumerate(grid)}
    ref = pos[reference]
    pre = [s for s in grid if semester_index(s) < semester_index(reference) and f'es_{s}' in b.index]
    pst = [s for s in post if f'es_{s}' in b.index]
    t = np.array([pos[s] - ref for s in grid], dtype=float)
    names_pre = [f'es_{s}' for s in pre]
    names_post = [f'es_{s}' for s in pst]
    beta_pre, beta_post = b[names_pre].to_numpy(), b[names_post].to_numpy()
    Vall = V.loc[names_pre + names_post, names_pre + names_post].to_numpy()
    l = np.full(len(pst), 1 / len(pst))
    tpre = np.array([pos[s] - ref for s in pre], dtype=float)
    tpost = np.array([pos[s] - ref for s in pst], dtype=float)
    z = stats.norm.ppf(1 - alpha)

    def c_vec(v):
        c = np.zeros(len(grid))
        for k, s in enumerate(pre):
            c[pos[s]] += v[k]
        for k, s in enumerate(pst):
            c[pos[s]] += l[k]
        return c

    def sd(v):
        a = np.concatenate([v, l])
        return float(np.sqrt(a @ Vall @ a))

    def objective(v):
        bias = M * _sd_bias_lp(c_vec(v), len(grid), ref) if M > 0 else 0.0
        return bias + z * sd(v)

    # start: minus the post-mean of a linear extrapolation from the two semesters before the reference
    v0 = np.zeros(len(pre))
    if len(pre):
        k1 = pre.index(pre[-1])
        v0[k1] = float(l @ tpost)      # cancels slope: v * t_pre(-1) + l't_post = 0
    cons = [{'type': 'eq', 'fun': lambda v: v @ tpre + l @ tpost}]
    r = optimize.minimize(objective, v0, constraints=cons, method='SLSQP', options={'maxiter': 500, 'ftol': 1e-10})
    v = r.x
    centre = float(l @ beta_post + v @ beta_pre)
    bias = M * _sd_bias_lp(c_vec(v), len(grid), ref) if M > 0 else 0.0
    return centre, centre + bias + z * sd(v), centre - bias - z * sd(v), dict(bias=bias, se=sd(v), weights=dict(zip(pre, v)))


def smoothness_M(b, se_second_diff, first='2016F', last='2019F', sems=None):
    """M: the largest noise-shrunk change in slope between adjacent semesters, fall 2016 to fall 2019.

    Each second difference is shrunk toward zero by 1.645 of its bootstrap standard error, floor 0."""
    grid = [s for s in sems if semester_index(first) - 1 <= semester_index(s) <= semester_index(last) + 1]
    vals, raw = [], []
    for k in range(1, len(grid) - 1):
        a, m, c = (b.get(f'es_{s}', 0.0) for s in grid[k - 1:k + 2])
        d2 = a - 2 * m + c
        raw.append(abs(d2))
        vals.append(max(0.0, abs(d2) - 1.645 * se_second_diff[grid[k]]))
    return max(vals) if vals else 0.0, max(raw) if raw else 0.0


# ----------------------------------------------------------------------------- wild score bootstrap

WEBB = np.array([-np.sqrt(1.5), -1.0, -np.sqrt(0.5), np.sqrt(0.5), 1.0, np.sqrt(1.5)])


def score_bootstrap(panel, term, other_terms, scale='poisson', fe=('cym', 'cdesk'), weights=None,
                    crisis_beta=None, B=399, seed=SEED, direction='decline'):
    """Wild cluster score bootstrap with the null imposed (Kline and Santos 2012), Webb weights.

    Clusters are campus by academic year. Returns the one-sided p-value for a decline (or a rise)
    in `term` and the observed score statistic."""
    d = panel
    w = np.ones(len(d)) if weights is None else np.asarray(weights)
    X2 = _design(d, list(other_terms), list(fe))
    x1 = d[term].astype(float).to_numpy()
    adj = 0.0 if crisis_beta is None else crisis_beta * d.opinion.to_numpy() * d.crisis.to_numpy()
    g = pd.factorize(d['cluster'])[0]
    G = g.max() + 1
    if scale == 'poisson':
        off = np.log(d.n_sent.to_numpy()) + adj
        r = sm.GLM(d.q.to_numpy(), X2, family=sm.families.Poisson(), offset=off, var_weights=w).fit(maxiter=200)
        mu = r.fittedvalues.to_numpy() if hasattr(r.fittedvalues, 'to_numpy') else np.asarray(r.fittedvalues)
        resid = d.q.to_numpy() - mu
        W = w * mu
    else:
        y = d.q.to_numpy() / d.n_sent.to_numpy() - adj
        r = sm.WLS(y, X2, weights=w).fit()
        resid = y - np.asarray(r.fittedvalues)
        W = w
    # residualize x1 on X2 with weights W (the efficient score for the single restriction)
    Xm = X2.to_numpy()
    sw = np.sqrt(W)
    coef, *_ = np.linalg.lstsq(Xm * sw[:, None], x1 * sw, rcond=None)
    x1t = x1 - Xm @ coef
    s_i = w * x1t * resid
    s_g = np.bincount(g, weights=s_i, minlength=G)
    T = s_g.sum() / np.sqrt((s_g ** 2).sum())
    rng = np.random.default_rng(seed)
    v = rng.choice(WEBB, size=(B, G))
    num = v @ s_g
    den = np.sqrt((v ** 2) @ (s_g ** 2))
    Tb = num / den
    p = float((np.sum(Tb <= T) + 1) / (B + 1)) if direction == 'decline' else float((np.sum(Tb >= T) + 1) / (B + 1))
    return p, float(T), G


# ----------------------------------------------------------------------------- placebo gate

PLACEBO_DATES = ('2017S', '2017F', '2018S', '2018F')


def window_estimate(panel, start, scale='poisson', post_n=3, pre_n=2, equal_weights=True):
    """Short-window estimate: the post_n semesters from `start` against the pre_n semesters before it."""
    sems = sorted(set(panel.semester), key=semester_index)
    sems = [s for s in sems if s not in REMOTE]
    k = sems.index(start)
    pre, post = sems[k - pre_n:k], sems[k:k + post_n]
    d = panel[panel.semester.isin(pre + post)].copy()
    d['op_win'] = ((d.opinion == 1) & d.semester.isin(post)).astype(int)
    w = campus_weights(d, equal_weights)
    b, V, _ = fit(d, ['op_win'], scale, weights=w)
    return float(b['op_win']), float(np.sqrt(V.iloc[0, 0]))


def placebo_gate(panel, scale='poisson', direction='decline'):
    """The real less-search estimate (against spring and fall 2022) must lie beyond every placebo."""
    real = window_estimate(panel, '2023S', scale)
    plac = {s: window_estimate(panel, s, scale) for s in PLACEBO_DATES}
    vals = [v[0] for v in plac.values()]
    passed = real[0] < min(vals) if direction == 'decline' else real[0] > max(vals)
    return dict(real=real, placebo=plac, passed=bool(passed))
