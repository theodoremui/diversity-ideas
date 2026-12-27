"""Designs, periods, the decision statistics and inference for Study 3 (experiments, Section 6.3).

Everything here works on a panel with one row per scored piece:
    campus, desk ('opinion' or 'news'), date, ym, semester, q (qualifying sentences, a mean over list
    draws), n_sent (scored sentences), words, writer, crisis (campus-semester crisis intensity),
    flash (piece touches a flashpoint topic), and optionally topic, w_topic (a factor that reweights
    each campus's news to opinion's pre-2022 topic mix, 1.0 for opinion) and beat (False for news from
    off-campus beats, which leaves the primary sample).

Version 8 decides on one scale: a Poisson model of q with the piece's sentence count as exposure, so
an effect is a proportional change in opinion relative to news. The same functions fit the linear
model of the share q / n_sent, which only sets the wording ("holds on both scales" or "depends on the
scale").

The decision pieces, in the order the plan uses them:
    calendar_event_study   opinion-minus-news semester effects on the full calendar grid
    week_bootstrap         their sampling spread, from resampling whole weeks within campus and semester
    campus_test, holm      the campus-level t-test (Ibragimov and Müller 2010) and Holm's correction
    campus_rr, robust_interval, breakdown_value
                           the trend-robust interval (Rambachan and Roth 2023), campus by campus, combined
    smoothness_M           M, the largest unshrunk change in slope before the release
    centred_placebo_gate   three-against-three contrasts at placebo dates, centred on their mean
The test states, the wording table and the claim table are in reading_rule.py.

Functions marked "version 7" are kept only so that scripts/09_collapse_wild/cornell_v7.py still
reproduces the Dec 21 rerun (evidence, Section 5.2). The version 8 decision does not use them.
"""
import re
import warnings
from contextlib import nullcontext

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import linalg, optimize, stats

from .archive_corpus import semester_index
from .study_settings import SEED

try:
    from threadpoolctl import threadpool_limits
except ImportError:  # pragma: no cover
    threadpool_limits = None

# ----------------------------------------------------------------------------- periods

REMOTE = ('2020S', '2020F', '2021S')
LESS_SEARCH = ('2023S', '2023F', '2024S')
TRANSITION = ('2024F',)
TRANSITION_MONTHS = ('2022-12',)
REFERENCE_FIRST = '2016S'

PRIMARY_SCALE = 'poisson'
# The scoring unit (plan Section 5.3). The perturbation rule fired on Dec 22 (filler moved the sentence share
# by more than a quarter of the content shift), so the primary unit is distinct documented entities per piece
# with word count as exposure; the sentence unit is reported beside it. Functions keep the sentence unit as
# their default so that the version 7 reruns and the unit tests are unchanged; the frozen run passes this.
PRIMARY_SPEC = dict(outcome='q_distinct', exposure='words')
SENTENCE_SPEC = dict(outcome='q', exposure='n_sent')
NEWSREF_SPEC = dict(outcome='q_newsref_distinct', exposure='words')
NORMALIZATION = ('2021F', '2022S', '2022F')  # semester effects average zero over these three
REFERENCE = '2022F'                           # left out when fitting; effects are re-centred afterwards
LAST_PRE = '2022F'                            # last semester before the release
LAST_FOR_M = '2021F'                          # M and the largest jump use semesters up to this one
MORE_SEARCH_FIRST = '2025S'                   # the period of more search runs from spring 2025 on
SLOPE_YEARS = ('2016-01-01', '2020-01-01')    # the crisis slope is fitted on 2016 to 2019


def sem_name(index):
    """Inverse of semester_index: 4046 -> '2023S', 4047 -> '2023F'."""
    return f"{index // 2}{'F' if index % 2 else 'S'}"


def calendar_grid(first, last):
    """Every semester from `first` to `last` in calendar order, remote semesters included."""
    return [sem_name(i) for i in range(semester_index(first), semester_index(last) + 1)]


def period_of(semester, ym, first=REFERENCE_FIRST):
    """The period a piece belongs to; None for the dropped transition month and pieces before `first`."""
    if ym in TRANSITION_MONTHS or semester_index(semester) < semester_index(first):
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


# ----------------------------------------------------------------------------- weights and sample

def campus_weights(panel, equal=True):
    """Each campus carries equal total weight in each section (mean weight 1); else article weights."""
    if not equal:
        return np.ones(len(panel))
    n = panel.groupby(['campus', 'desk']).q.transform('size').to_numpy()
    cells = panel.groupby(['campus', 'desk']).ngroups
    return len(panel) / (cells * n)


def piece_weights(panel, equal=True, topic=True):
    """Weights of the primary estimate: equal campus weight per section times the news topic factor.

    campus_weights gives each campus equal total weight in each section. When the panel carries
    w_topic, each campus's news is also reweighted to opinion's pre-2022 topic mix (opinion keeps 1.0).
    topic=False gives the unweighted-news version, which the wording table reports."""
    w = campus_weights(panel, equal)
    if topic and 'w_topic' in panel:
        w = w * panel.w_topic.fillna(1.0).to_numpy(float)
    return w


def scored_sample(panel, all_subsections=False):
    """Rows of the primary estimate: when the panel marks beats, news from off-campus beats leaves it.

    Opinion rows and rows without a beat label stay. all_subsections=True keeps every news subsection,
    the version the wording table reports."""
    if all_subsections or 'beat' not in panel:
        return panel
    return panel[panel.beat.astype('boolean').fillna(True).to_numpy(bool)]


# ----------------------------------------------------------------------------- version 7 period model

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


def add_keys(panel, first=REFERENCE_FIRST):
    """Fixed-effect and cluster keys, period dummies and the opinion indicator.

    Pieces from December 2022 and from before the campus's first study semester are dropped. `first` is
    one semester for every campus or a dict by campus (spring 2014 where the 2013 to 2015 coverage
    allows it, spring 2016 otherwise); campuses missing from the dict start in spring 2016."""
    p = panel.copy()
    p['opinion'] = (p.desk == 'opinion').astype(int)
    p['cym'] = p.campus + ':' + p.ym
    p['cdesk'] = p.campus + ':' + p.desk
    p['ay'] = p.date.map(academic_year)
    p['cluster'] = p.campus + ':' + p.ay.astype(str)
    starts = [first.get(c, REFERENCE_FIRST) if isinstance(first, dict) else first for c in p.campus]
    p['period'] = [period_of(s, m, f) for s, m, f in zip(p.semester, p.ym, starts)]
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
    rows = ((panel.date >= SLOPE_YEARS[0]) & (panel.date < SLOPE_YEARS[1])).to_numpy()
    w = None if weights is None else np.asarray(weights)[rows]
    b, _, _ = fit(panel[rows], ['op_crisis'], scale, weights=w)
    return float(b.get('op_crisis', 0.0))


PERIOD_TERMS = ['op_remote', 'op_less', 'op_transition', 'op_more']


def design1(panel, scale='poisson', within_topic=False, equal_weights=True, topic_weights=True,
            all_subsections=False):
    """Opinion versus news by period (description): crisis slope fixed from 2016 to 2019.

    The decision uses calendar_event_study instead; this period model is reported beside it."""
    panel = scored_sample(panel, all_subsections)
    w = piece_weights(panel, equal_weights, topic_weights)
    beta_c = crisis_slope(panel, scale, w)
    fe = ('cym', 'cdesk_topic') if within_topic else ('cym', 'cdesk')
    b, V, res = fit(panel, PERIOD_TERMS, scale, fe=fe, weights=w, crisis_beta=beta_c)
    return dict(params=b, cov=V, crisis_beta=beta_c, n=len(panel))


# ----------------------------------------------------------------------------- fast fixed-effect fits
#
# The decision refits the event study hundreds of times (the week bootstrap and the variants), and a
# dense design with one dummy per campus-month is too slow and too large for the held-out pool. The two
# fitters below absorb the campus-by-month effects by weighted demeaning within each campus-month,
# which gives exactly the coefficients the dummies would give (the Frisch-Waugh-Lovell result). The
# test test_fast_fit_matches_statsmodels checks this against statsmodels.

def _single_thread():
    """Run the linear algebra on one thread.

    The matrices here are small, so extra threads do not help; on a busy machine (load above 30, with a
    GPU job running) OpenBLAS's worker threads made a fit stall instead of speeding it up."""
    return threadpool_limits(1) if threadpool_limits else nullcontext()


def _group_means(M, g, n_groups, W):
    """Weighted mean of M (a vector or each column of a matrix) within each group."""
    wg = np.bincount(g, weights=W, minlength=n_groups)
    wg = np.where(wg > 0, wg, 1.0)
    if M.ndim == 1:
        return np.bincount(g, weights=W * M, minlength=n_groups) / wg
    out = np.empty((n_groups, M.shape[1]))
    for j in range(M.shape[1]):
        out[:, j] = np.bincount(g, weights=W * M[:, j], minlength=n_groups) / wg
    return out


def _demean(M, g, n_groups, W):
    """M minus its weighted group means: the part of M that varies within campus-months."""
    return M - _group_means(M, g, n_groups, W)[g]


def _independent_columns(X, g, n_groups, w, tol=1e-9):
    """Indices of the columns of X that vary within groups and do not repeat other columns."""
    raw = np.linalg.norm(X, axis=0)
    Xt = _demean(X, g, n_groups, w) * np.sqrt(w)[:, None]
    varying = np.flatnonzero(np.linalg.norm(Xt, axis=0) > tol * np.maximum(raw, 1.0))
    if len(varying) == 0:
        return varying
    _, R, piv = linalg.qr(Xt[:, varying], mode='economic', pivoting=True)
    d = np.abs(np.diag(R))
    rank = int(np.sum(d > tol * d[0]))
    return np.sort(varying[piv[:rank]])


def _ppml(y, X, g, offset, w, tol=1e-10, max_iter=200):
    """Poisson pseudo-likelihood with campus-month effects absorbed; returns the coefficients of X.

    Campus-months whose outcome is zero throughout carry no information (their effect would go to minus
    infinity) and are dropped, as ppmlhdfe does. Columns that do not vary within campus-months, or that
    repeat other columns, get NaN."""
    G = int(g.max()) + 1
    has = np.bincount(g, weights=y, minlength=G)[g] > 0
    y, X, offset, w = y[has], X[has], offset[has], w[has]
    g = np.unique(g[has], return_inverse=True)[1]
    G = int(g.max()) + 1
    beta = np.full(X.shape[1], np.nan)
    cols = _independent_columns(X, g, G, w)
    if len(cols) == 0:
        return beta
    Xk = X[:, cols]
    mu = (y + y.mean()) / 2
    eta = np.log(mu)
    dev_old = np.inf
    for _ in range(max_iter):
        W = w * mu
        z = eta - offset + (y - mu) / mu
        sw = np.sqrt(W)
        b = np.linalg.lstsq(_demean(Xk, g, G, W) * sw[:, None], _demean(z, g, G, W) * sw, rcond=None)[0]
        eta = offset + Xk @ b + _group_means(z - Xk @ b, g, G, W)[g]
        mu = np.exp(eta)
        ylogy = np.where(y > 0, y * np.log(np.where(y > 0, y, 1.0) / mu), 0.0)
        dev = 2 * np.sum(w * (ylogy - (y - mu)))
        if abs(dev - dev_old) <= tol * (abs(dev) + 0.1):
            break
        dev_old = dev
    beta[cols] = b
    return beta


def _wls(y, X, g, w):
    """Weighted least squares with campus-month effects absorbed; returns the coefficients of X."""
    G = int(g.max()) + 1
    beta = np.full(X.shape[1], np.nan)
    cols = _independent_columns(X, g, G, w)
    if len(cols) == 0:
        return beta
    sw = np.sqrt(w)
    beta[cols] = np.linalg.lstsq(_demean(X[:, cols], g, G, w) * sw[:, None], _demean(y, g, G, w) * sw,
                                 rcond=None)[0]
    return beta


def _dummies_but_one_per_campus(labels, campus):
    """Dummy columns for each level of `labels`, leaving out the first level within each campus.

    With campus-by-month effects absorbed, a campus's levels sum to its own constant, so one level per
    campus must go. For campus-by-section this leaves one opinion indicator per campus."""
    levels = sorted(set(zip(campus, labels)))
    first = {}
    for c, lab in levels:
        first.setdefault(c, lab)
    kept = [(c, lab) for c, lab in levels if first[c] != lab]
    col = {lv: j for j, lv in enumerate(kept)}
    D = np.zeros((len(labels), len(kept)))
    for i, lv in enumerate(zip(campus, labels)):
        if lv in col:
            D[i, col[lv]] = 1.0
    return D


class _EventData:
    """The numbers the event-study fits need, built once from a panel (no text is kept).

    outcome: the count column (q, or q_newsref for the news-based reference).
    exposure: 'n_sent' (primary), 'words', or None for the count with no exposure (the padding check).
    within_topic: campus-by-section-by-topic effects instead of campus-by-section.
    equal: equal campus weight per section (primary); False gives article weights.
    topic_weights: multiply by w_topic when present (primary); False gives unweighted news.
    all_subsections: keep news from off-campus beats (wording table only)."""

    def __init__(self, panel, outcome='q', exposure='n_sent', within_topic=False, equal=True,
                 topic_weights=True, all_subsections=False):
        p = scored_sample(panel, all_subsections)
        if within_topic:
            p = p[p.topic.notna()]
        sems = sorted(set(p.semester), key=semester_index)
        self.grid = calendar_grid(sems[0], sems[-1])
        self.y = p[outcome].to_numpy(float)
        self.expo = np.ones(len(p)) if exposure is None else p[exposure].to_numpy(float)
        self.opinion = (p.desk == 'opinion').to_numpy(float)
        self.crisis = p.crisis.to_numpy(float)
        self.g = pd.factorize(p.campus + ':' + p.ym)[0]
        self.cell = pd.factorize(p.campus + ':' + p.desk)[0]
        self.equal = equal
        self.wtopic = (p.w_topic.fillna(1.0).to_numpy(float) if topic_weights and 'w_topic' in p
                       else np.ones(len(p)))
        campus = p.campus.to_numpy()
        second = (p.desk + ':' + p.topic.astype(str)) if within_topic else p.desk
        self.fe2 = _dummies_but_one_per_campus(second.to_numpy(), campus)
        self.fe_slope = _dummies_but_one_per_campus(p.desk.to_numpy(), campus)
        pos = {s: i for i, s in enumerate(self.grid)}
        self.sem_pos = p.semester.map(pos).to_numpy()
        self.ref_pos = pos[REFERENCE]
        self.es_pos = [i for i in range(len(self.grid)) if i != self.ref_pos]
        self.ES = np.zeros((len(p), len(self.es_pos)))
        for j, i in enumerate(self.es_pos):
            self.ES[:, j] = self.opinion * (self.sem_pos == i)
        self.slope_rows = ((p.date >= SLOPE_YEARS[0]) & (p.date < SLOPE_YEARS[1])).to_numpy()
        iso = p.date.dt.isocalendar()
        units = pd.DataFrame(dict(c=campus, s=p.semester.to_numpy(),
                                  w=(iso.year * 100 + iso.week).to_numpy()))
        self.unit = units.groupby(['c', 's', 'w'], sort=True).ngroup().to_numpy()
        self.stratum_of_unit = (units.assign(u=self.unit).drop_duplicates('u').sort_values('u')
                                .groupby(['c', 's'], sort=True).ngroup().to_numpy())

    def weights(self, idx):
        """Equal total weight per campus-section cell on the rows idx, times the news topic factor."""
        if not self.equal:
            return self.wtopic[idx].copy()
        cell = self.cell[idx]
        counts = np.bincount(cell)
        n_cells = int(np.sum(counts > 0))
        return len(idx) / (n_cells * counts[cell]) * self.wtopic[idx]


def _crisis_beta(d, idx, w, scale):
    """Opinion x crisis slope on the 2016 to 2019 rows of idx (weights from the whole sample idx).

    The plan fixes this slope from 2016 to 2019 so that post-release semesters cannot use it to absorb
    the effect. Within one campus the crisis intensity is a campus-semester number, so the slope cannot
    be fitted jointly with a full set of semester effects; it is fitted without them and then held
    fixed, as in version 7."""
    rows = d.slope_rows[idx]
    if not rows.any():
        return 0.0
    sub = idx[rows]
    X = np.column_stack([d.fe_slope[sub], d.opinion[sub] * d.crisis[sub]])
    g = np.unique(d.g[sub], return_inverse=True)[1]
    if scale == 'poisson':
        b = _ppml(d.y[sub], X, g, np.log(d.expo[sub]), w[rows])
    else:
        b = _wls(d.y[sub] / d.expo[sub], X, g, w[rows])
    return 0.0 if np.isnan(b[-1]) else float(b[-1])


def _fit_event(d, idx, scale, crisis_beta=None):
    """Semester effects on the grid for the rows idx (reference semester 0, unidentified NaN)."""
    w = d.weights(idx)
    beta_c = _crisis_beta(d, idx, w, scale) if crisis_beta is None else crisis_beta
    adj = beta_c * d.opinion[idx] * d.crisis[idx]
    X = np.column_stack([d.fe2[idx], d.ES[idx]])
    g = np.unique(d.g[idx], return_inverse=True)[1]
    if scale == 'poisson':
        b = _ppml(d.y[idx], X, g, np.log(d.expo[idx]) + adj, w)
    else:
        b = _wls(d.y[idx] / d.expo[idx] - adj, X, g, w)
    coefs = np.full(len(d.grid), np.nan)
    coefs[d.es_pos] = b[d.fe2.shape[1]:]
    coefs[d.ref_pos] = 0.0
    return coefs, beta_c


def _normalize(coefs, grid):
    """Shift the semester effects so that they average zero over fall 2021 to fall 2022."""
    pos = [grid.index(s) for s in NORMALIZATION if s in grid]
    return coefs - np.nanmean(coefs[pos])


def calendar_event_study(panel, scale=PRIMARY_SCALE, crisis_beta=None, **spec):
    """Opinion-minus-news effect in every semester of the calendar grid, averaging zero over 2021F-2022F.

    The equation is the committed one: campus-by-month effects (absorbed), campus-by-section effects,
    the opinion x crisis slope fixed from 2016 to 2019, and one opinion effect per semester. The remote
    semesters (2020S to 2021S) keep their own effects in their calendar places, as free nuisance terms,
    so that a trend straight in calendar time stays straight. December 2022 is dropped by add_keys.
    With several campuses the effects are pooled, each campus carrying equal total weight per section.

    Returns a Series indexed by semester (NaN where a semester has no opinion pieces); its attribute
    'crisis_beta' holds the slope used. `spec` passes the variant options of _EventData."""
    d = _EventData(panel, **spec)
    with _single_thread():
        coefs, beta_c = _fit_event(d, np.arange(len(d.y)), scale, crisis_beta)
    es = pd.Series(_normalize(coefs, d.grid), index=d.grid, name=scale)
    es.attrs['crisis_beta'] = beta_c
    return es


def week_bootstrap(panel, scale=PRIMARY_SCALE, B=199, seed=SEED, **spec):
    """Bootstrap draws of the calendar event study, resampling whole weeks within campus and semester.

    Opinion and news published in the same ISO week are drawn together, and each campus-semester keeps
    its number of weeks (a stratified bootstrap), so every draw has the full grid. The crisis slope and
    the weights are re-estimated in every draw. The plan uses these draws only to choose each campus's
    trend-robust weights; the uncertainty of the decision comes from the spread across campuses,
    because the same columnists write every week and a week bootstrap understates the variance.

    Returns a DataFrame with one row per draw and one column per semester (normalized like
    calendar_event_study)."""
    d = _EventData(panel, **spec)
    rng = np.random.default_rng(seed)
    order = np.argsort(d.unit, kind='stable')
    bounds = np.flatnonzero(np.diff(d.unit[order])) + 1
    rows_of_unit = np.split(order, bounds)
    strata = [np.flatnonzero(d.stratum_of_unit == k) for k in range(d.stratum_of_unit.max() + 1)]
    draws = np.empty((B, len(d.grid)))
    with _single_thread():
        for r in range(B):
            picked = np.concatenate([units[rng.integers(0, len(units), len(units))] for units in strata])
            idx = np.concatenate([rows_of_unit[u] for u in picked])
            draws[r] = _normalize(_fit_event(d, idx, scale)[0], d.grid)
    return pd.DataFrame(draws, columns=d.grid)


def target_weights(target):
    """Weights on post-release semesters: a list means their equal-weight mean, a dict gives the weights."""
    return dict(target) if isinstance(target, dict) else {s: 1 / len(target) for s in target}


def t2_target(last):
    """T2's contrast: the mean effect over the period of more search (spring 2025 to `last`) minus the
    mean over the period of less search. Fall 2024 belongs to neither period."""
    more = calendar_grid(MORE_SEARCH_FIRST, last)
    return {**{s: -1 / len(LESS_SEARCH) for s in LESS_SEARCH}, **{s: 1 / len(more) for s in more}}


def real_contrast(es, target=LESS_SEARCH):
    """The confirmatory contrast: mean effect over the target semesters minus the normalization mean.

    For a list of semesters, those missing from es (for example semesters dropped as high-crisis) are
    skipped. For a dict of weights (such as t2_target) every semester must be present, and the
    normalization mean enters with the weights' total, which is zero for T2."""
    base = [s for s in NORMALIZATION if s in es.index and pd.notna(es[s])]
    if isinstance(target, dict):
        if any(s not in es.index or pd.isna(es[s]) for s in target) or not base:
            return np.nan
        return float(sum(w * es[s] for s, w in target.items()) - sum(target.values()) * es[base].mean())
    post = [s for s in target if s in es.index and pd.notna(es[s])]
    return float(es[post].mean() - es[base].mean()) if post and base else np.nan


def high_crisis_semesters(panel, last_pre=LAST_PRE):
    """By campus, the post-release semesters whose crisis intensity exceeds the pre-release maximum.

    "Pre-2022" in the plan is read as before the release (semesters up to fall 2022)."""
    cs = panel.groupby(['campus', 'semester']).crisis.first().reset_index()
    cs['i'] = cs.semester.map(semester_index)
    out = {}
    for c, d in cs.groupby('campus'):
        top = d[d.i <= semester_index(last_pre)].crisis.max()
        out[c] = sorted(d[(d.i > semester_index(last_pre)) & (d.crisis > top)].semester, key=semester_index)
    return out


def drop_high_crisis(panel, last_pre=LAST_PRE):
    """The panel without its high-crisis semesters, and the fewest less-search semesters any campus keeps.

    The plan reads the version without high-crisis semesters only if at least two semesters of the
    period of less search survive; the count is taken at the campus that keeps the fewest."""
    high = high_crisis_semesters(panel, last_pre)
    drop = np.array([s in high.get(c, ()) for c, s in zip(panel.campus, panel.semester)])
    survivors = min(sum(s not in high.get(c, ()) for s in LESS_SEARCH) for c in set(panel.campus))
    return panel[~drop], survivors


# ----------------------------------------------------------------------------- campus-level inference

SECONDARY_FAMILY = ('T2', 'T5', 'T6', 'T7')


def im_critical_value(G, alpha=0.025):
    """Critical t for the campus-level test with G campuses: the 1 - alpha quantile of t with G-1 df."""
    return float(stats.t.ppf(1 - alpha, G - 1))


def campus_test(estimates, direction='decline', alpha=0.025):
    """Campus-level test (Ibragimov and Müller 2010): a t-test on one estimate per campus.

    Each held-out campus gives its own contrast, and the campus estimates are compared with zero by a
    t-test with G-1 degrees of freedom. It stays valid when shocks persist within a campus for years and
    when campuses differ in their effects. With fewer than three campuses the plan allows no test, so
    the result is "estimation only". The p-value is one-sided in `direction` ('decline' or 'rise')."""
    est = np.asarray(list(estimates.values()) if isinstance(estimates, dict) else estimates, float)
    G = len(est)
    out = dict(G=G, mean=float(est.mean()) if G else np.nan, direction=direction, alpha=alpha)
    if G < 3:
        return dict(out, state='estimation_only', se=None, t=None, df=None, p=None, critical=None,
                    reject=False)
    se = float(est.std(ddof=1) / np.sqrt(G))
    if se > 0:
        t = out['mean'] / se
    else:
        t = 0.0 if out['mean'] == 0 else np.copysign(np.inf, out['mean'])
    p = stats.t.cdf(t, G - 1) if direction == 'decline' else stats.t.sf(t, G - 1)
    return dict(out, state='test', se=se, t=float(t), df=G - 1, p=float(p),
                critical=im_critical_value(G, alpha), reject=bool(p < alpha))


def holm(pvalues, alpha=0.05, family=SECONDARY_FAMILY):
    """Holm's step-down correction over a family of fixed size (T2, T5, T6 and T7 at 0.05).

    A test missing from `pvalues`, or given None because it is gated or not read, gets p = 1, so the
    family keeps its size. The smallest p must be below alpha/4, the next below alpha/3, and so on;
    testing stops at the first failure. Returns, for each test, its p, threshold, adjusted p and
    whether it rejects."""
    p = {k: 1.0 if pvalues.get(k) is None else float(pvalues[k]) for k in family}
    m, out, running, going = len(family), {}, 0.0, True
    for j, k in enumerate(sorted(family, key=lambda k: p[k])):
        threshold = alpha / (m - j)
        going = going and p[k] < threshold
        running = max(running, min(1.0, (m - j) * p[k]))
        out[k] = dict(p=p[k], threshold=threshold, adjusted=running, reject=going)
    return out


# ----------------------------------------------------------------------------- trend-robust interval

def _second_cumsum_matrix(T):
    """Matrix Phi with D'(Phi c) = c for every c that is orthogonal to constants and straight lines.

    D is the (T-2) x T matrix of second differences. Row k of Phi gives w_k = sum over j > k of
    (j - k) c_j."""
    k = np.arange(1, T - 1)[:, None]
    j = np.arange(T)[None, :]
    return np.where(j > k, j - k, 0).astype(float)


def worst_case_bias(c, M=1.0):
    """Largest c'delta over trends delta whose second differences are all at most M in size.

    This is the linear program of Rambachan and Roth's smoothness class Delta^SD(M) over the whole grid.
    By duality its value is M times the sum of |w| with D'w = c, which is finite only when c cancels
    constants and straight lines (otherwise a linear trend makes the bias unbounded). The test
    test_worst_case_bias_matches_lp checks it against scipy's linprog."""
    c = np.asarray(c, float)
    t = np.arange(len(c))
    if abs(c.sum()) > 1e-7 or abs(c @ t) > 1e-7 * max(1.0, len(c)):
        return np.inf
    return float(M * np.abs(_second_cumsum_matrix(len(c)) @ c).sum())


def _pre_semesters(b, reference=REFERENCE):
    """Pre-release semesters that inform the trend: identified, not remote and not the reference."""
    return [s for s in b.index if semester_index(s) <= semester_index(LAST_PRE) and s not in REMOTE
            and s != reference and pd.notna(b[s])]


def _rr_weights(A, a0, Sigma, l, t_pre, t_post, M, z):
    """Pre-release weights v that minimize M * worst-case bias + z * standard error (convex problem).

    The bias is M * sum|A v + a0| and the variance is a' Sigma a with a = (v, l). The weights must cancel
    straight lines: v't_pre + l't_post = 0. Solved with SLSQP on (v, u) with -u <= A v + a0 <= u."""
    p, m = A.shape[1], A.shape[0]
    Svv, Svl, Sll = Sigma[:p, :p], Sigma[:p, p:], Sigma[p:, p:]

    def sd(v):
        return np.sqrt(max(v @ Svv @ v + 2 * v @ Svl @ l + l @ Sll @ l, 1e-300))

    def objective(x):
        return M * x[p:].sum() + z * sd(x[:p])

    def gradient(x):
        g = np.empty(p + m)
        g[:p] = z * (Svv @ x[:p] + Svl @ l) / sd(x[:p])
        g[p:] = M
        return g

    eye = np.eye(m)
    cons = [dict(type='eq', fun=lambda x: x[:p] @ t_pre + l @ t_post,
                 jac=lambda x: np.concatenate([t_pre, np.zeros(m)])),
            dict(type='ineq', fun=lambda x: x[p:] - (A @ x[:p] + a0), jac=lambda x: np.hstack([-A, eye])),
            dict(type='ineq', fun=lambda x: x[p:] + (A @ x[:p] + a0), jac=lambda x: np.hstack([A, eye]))]
    v0 = np.zeros(p)
    j = int(np.argmax(t_pre))                 # the pre semester closest to the reference
    v0[j] = -(l @ t_post) / t_pre[j]          # straight-line extrapolation through it and the reference
    x0 = np.concatenate([v0, np.abs(A @ v0 + a0) + 1e-6])
    res = optimize.minimize(objective, x0, jac=gradient, constraints=cons, method='SLSQP',
                            options=dict(maxiter=2000, ftol=1e-13))
    v = res.x[:p]
    v = v - t_pre * (v @ t_pre + l @ t_post) / (t_pre @ t_pre)  # remove the tiny constraint residual
    if not res.success:
        warnings.warn(f'trend-robust weights: optimizer stopped ({res.message}); result may not be optimal')
    return v, sd(v), bool(res.success)


def campus_rr(es, draws, M, alpha=0.025, target=LESS_SEARCH, reference=REFERENCE):
    """Trend-robust estimate for one campus under Rambachan and Roth's smoothness class Delta^SD(M).

    The target is the mean effect over the three less-search semesters (or any weights from
    target_weights, such as T2's contrast between periods). The estimator is the target combination plus
    a weighted sum of the campus's pre-release effects, with weights that cancel
    straight lines and minimize M times the worst-case bias plus z times the standard error, the
    one-sided rule Rambachan and Roth give for a fixed-length interval. The worst-case bias is computed
    over the whole calendar grid from the first pre-release semester to the last target semester, so
    smoothness holds through the remote semesters, whose own effects get zero weight because COVID moved
    them freely. The standard error comes from the week bootstrap `draws` and is used only to choose the
    weights. Effects are taken relative to the reference semester, which gives the same interval as the
    average-zero normalization, because the weights range over every combination of pre-release effects.

    Returns the centre, the worst-case bias at M, the bootstrap standard error, one-sided limits from
    this campus alone, and the weights."""
    z = stats.norm.ppf(1 - alpha)
    b = es - es[reference]
    tw = target_weights(target)
    pre, post = _pre_semesters(b, reference), sorted(tw, key=semester_index)
    if b[post].isna().any():
        raise ValueError(f'missing target semester effect: {b[post].to_dict()}')
    bd = draws.sub(draws[reference], axis=0)[pre + post].dropna()
    if len(bd) < len(draws) * 0.9:
        warnings.warn(f'{len(draws) - len(bd)} bootstrap draws had unidentified semesters and were dropped')
    Sigma = np.cov(bd.to_numpy(), rowvar=False) + 1e-12 * np.eye(len(pre) + len(post))
    grid = calendar_grid(min(pre + [reference], key=semester_index), post[-1])
    pos = {s: i for i, s in enumerate(grid)}
    r = pos[reference]
    l = np.array([tw[s] for s in post])
    t_pre = np.array([pos[s] - r for s in pre], float)
    t_post = np.array([pos[s] - r for s in post], float)
    Cv, c0 = np.zeros((len(grid), len(pre))), np.zeros(len(grid))
    for j, s in enumerate(pre):
        Cv[pos[s], j], Cv[r, j] = 1.0, -1.0
    for k, s in enumerate(post):
        c0[pos[s]] = l[k]
    c0[r] = -l.sum()
    Phi = _second_cumsum_matrix(len(grid))
    v, se, ok = _rr_weights(Phi @ Cv, Phi @ c0, Sigma, l, t_pre, t_post, M, z)
    centre = float(l @ b[post].to_numpy() + v @ b[pre].to_numpy())
    bias = worst_case_bias(Cv @ v + c0, M)
    return dict(centre=centre, bias=bias, se=float(se), upper=centre + bias + z * se,
                lower=centre - bias - z * se, M=M, z=float(z), converged=ok,
                weights={s: float(x) for s, x in zip(pre, v)})


def combine_campuses(per_campus, alpha=0.025):
    """Combine campus trend-robust estimates: equal-weight mean, spread across campuses, mean bias.

    With at least three campuses the uncertainty is the campuses' standard error with a t critical value
    on G-1 df, and the average worst-case bias widens each one-sided limit. With fewer campuses no test
    is allowed; the limits then use the within-campus bootstrap and are labelled as such (development
    only)."""
    G = len(per_campus)
    cen = np.array([r['centre'] for r in per_campus.values()])
    bias = float(np.mean([r['bias'] for r in per_campus.values()]))
    if G >= 3:
        se, crit, basis = float(cen.std(ddof=1) / np.sqrt(G)), im_critical_value(G, alpha), 'campus-level t'
    else:
        se = float(np.sqrt(sum(r['se'] ** 2 for r in per_campus.values())) / G)
        crit, basis = float(stats.norm.ppf(1 - alpha)), 'within-campus week bootstrap (no test below 3 campuses)'
    centre = float(cen.mean())
    return dict(centre=centre, se=se, critical=crit, bias=bias, upper=centre + crit * se + bias,
                lower=centre - crit * se - bias, G=G, decision_possible=G >= 3, basis=basis)


def robust_interval(campus_inputs, M, alpha=0.025, target=LESS_SEARCH):
    """Trend-robust interval at M: campus_rr for each campus, then combine_campuses.

    campus_inputs maps each campus to (event-study Series, week-bootstrap draws). alpha=0.025 gives the
    one-sided 97.5 percent limits of the decision; alpha=0.05 gives the 90 percent two-sided interval
    (two one-sided 95 percent limits) used for the equivalence check."""
    with _single_thread():
        per = {c: campus_rr(es, dr, M, alpha, target) for c, (es, dr) in campus_inputs.items()}
    return dict(combine_campuses(per, alpha), M=M, alpha=alpha, per_campus=per)


def _excludes_zero(interval, direction):
    """True when the interval lies below zero (decline) or above zero (rise)."""
    return interval['upper'] < 0 if direction == 'decline' else interval['lower'] > 0


def breakdown_value(campus_inputs, direction='decline', alpha=0.025, n_grid=20, tol=1e-4, target=LESS_SEARCH):
    """The largest M up to which the combined trend-robust interval excludes zero (the headline sensitivity).

    The weights are re-chosen at every M, so the limit need not move monotonically with M. The value is
    therefore defined as the first M at which zero enters the interval: a coarse grid finds the first
    such grid point and bisection refines it. Every M below the returned value excluded zero on the
    grid. Returns 0.0 when the interval includes zero already at M = 0."""
    def excludes(M):
        return _excludes_zero(robust_interval(campus_inputs, M, alpha, target), direction)

    if not excludes(0.0):
        return 0.0
    hi = 0.05
    while excludes(hi):
        hi *= 2
        if hi > 1e3:
            return np.inf
    grid = np.linspace(0.0, hi, n_grid + 1)
    k = next(k for k in range(1, len(grid)) if not excludes(grid[k]))
    lo, hi = grid[k - 1], grid[k]
    while hi - lo > tol * max(1.0, hi):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if excludes(mid) else (lo, mid)
    return float(lo)


def second_differences(es, last=LAST_FOR_M):
    """Second differences of adjacent calendar semesters, centred on each semester.

    Only triples whose three semesters are all non-remote, identified and dated no later than `last`
    are used. Held-out text after 2021 is not read before the run, and second differences do not depend
    on the normalization, so this needs nothing after fall 2021."""
    out = {}
    for s in es.index:
        i = semester_index(s)
        trio = [sem_name(i - 1), s, sem_name(i + 1)]
        if all(x in es.index and pd.notna(es[x]) and x not in REMOTE and semester_index(x) <= semester_index(last)
               for x in trio):
            out[s] = float(es[trio[0]] - 2 * es[s] + es[trio[2]])
    return pd.Series(out, dtype=float)


def smoothness_M(es, last=LAST_FOR_M):
    """M: the largest absolute change in slope between adjacent pre-release semesters, unshrunk.

    `es` is the pooled held-out event study. Version 8's draft shrank each change toward zero by its
    sampling error, which set M to zero on Cornell (raw 0.84 on the log scale) and turned the interval
    into a straight-line projection; the plan now takes the raw largest change."""
    d2 = second_differences(es, last)
    return float(d2.abs().max()) if len(d2) else np.nan


def largest_pre_jump(es, last=LAST_FOR_M):
    """The largest absolute change between adjacent non-remote calendar semesters up to `last`."""
    jumps = []
    for s in es.index:
        nxt = sem_name(semester_index(s) + 1)
        pair = [s, nxt]
        if all(x in es.index and pd.notna(es[x]) and x not in REMOTE and semester_index(x) <= semester_index(last)
               for x in pair):
            jumps.append(abs(float(es[nxt] - es[s])))
    return max(jumps) if jumps else np.nan


def relative_magnitude_interval(campus_inputs, J, Mbar=1.0, alpha=0.025, target=LESS_SEARCH,
                                reference=REFERENCE):
    """Reported only: post-release drift bounded by the largest pre-release jump (relative magnitudes).

    A simple version of Rambachan and Roth's Delta^RM: after fall 2022 the gap may move by at most
    Mbar * J per semester, where J is the largest pre-release jump in the pooled gap (largest_pre_jump).
    Each campus's centre is its target mean relative to fall 2022, its worst-case drift is Mbar * J times
    the mean distance of the target semesters from fall 2022 (2 for the less-search period), and the
    campuses are combined as in combine_campuses. It suits a level jump better than the smoothness
    bound. J is treated as fixed, and the conditional inference Rambachan and Roth use for this class
    is not attempted."""
    per = {}
    dist = np.mean([semester_index(s) - semester_index(reference) for s in target])
    for c, (es, draws) in campus_inputs.items():
        centre = float(es[list(target)].mean() - es[reference])
        se = float((draws[list(target)].mean(axis=1) - draws[reference]).std(ddof=1))
        per[c] = dict(centre=centre, bias=Mbar * J * dist, se=se)
    return dict(combine_campuses(per, alpha), J=J, Mbar=Mbar, per_campus=per)


# ----------------------------------------------------------------------------- placebo gate

def placebo_dates(start, last='2019F', n=3):
    """Placebo release dates whose two n-semester windows lie between `start` and `last`.

    With windows ending before spring 2020 this gives seven dates (2015F to 2018F) for a series that
    starts in spring 2014, three (2017F to 2018F) for one that starts in spring 2016, and none for one
    that starts in spring 2018 (novelty at Cornell)."""
    grid = calendar_grid(start, last)
    return [grid[k] for k in range(n, len(grid) - n + 1)]


def three_by_three(es, date, n=3):
    """Mean effect of the n semesters from `date` minus the mean of the n before it, on the non-remote grid.

    For the real contrast (date 2023S) the windows are 2023S-2024S and 2021F-2022F; for placebo dates
    they lie before 2020. Every window used is consecutive in calendar time, so a straight-line trend
    adds the same amount (n semesters of slope) to every contrast. NaN if a semester is missing."""
    grid = [s for s in calendar_grid(es.index[0], es.index[-1]) if s not in REMOTE]
    if date not in grid or grid.index(date) < n:
        return np.nan
    k = grid.index(date)
    pre, post = grid[k - n:k], grid[k:k + n]
    if len(post) < n or es[pre + post].isna().any():
        return np.nan
    return float(es[post].mean() - es[pre].mean())


def centred_placebo_gate(es_by_campus, start=None, real_date='2023S'):
    """The placebo gate, with every contrast centred on the campus's mean placebo contrast.

    For each campus the three-against-three contrast is computed at its real date and at every placebo
    date its series allows; each contrast, the real one included, is centred by subtracting the mean of
    that campus's placebo contrasts, which removes the campus's own straight-line trend exactly without
    fitting one. The centred values are then averaged across campuses with equal weights, each placebo
    date using only the campuses that have it. A campus with no placebo date cannot be centred and stays
    out of the gate. A decline passes only if the real centred estimate lies below every centred
    placebo, a rise only if it lies above every one; the gate can block a claim but never support one.

    `start` maps campus to the first semester of its series (default: its first identified semester)."""
    rows = {}
    for c, es in es_by_campus.items():
        first = start[c] if start else es.dropna().index[0]
        plac = {dt: three_by_three(es, dt) for dt in placebo_dates(first)}
        plac = {dt: v for dt, v in plac.items() if pd.notna(v)}
        if not plac:
            continue
        mean = float(np.mean(list(plac.values())))
        real = three_by_three(es, real_date)
        rows[c] = dict(real=real, placebo=plac, placebo_mean=mean, real_centred=real - mean,
                       placebo_centred={dt: v - mean for dt, v in plac.items()})
    if not rows:
        return dict(decline=None, rise=None, real_centred=np.nan, placebo_centred={}, per_campus={})
    real = float(np.mean([r['real_centred'] for r in rows.values()]))
    dates = sorted({dt for r in rows.values() for dt in r['placebo']}, key=semester_index)
    pooled = {dt: float(np.mean([r['placebo_centred'][dt] for r in rows.values() if dt in r['placebo']]))
              for dt in dates}
    return dict(decline=bool(real < min(pooled.values())), rise=bool(real > max(pooled.values())),
                real_centred=real, placebo_centred=pooled, campuses=sorted(rows), per_campus=rows)


# ----------------------------------------------------------------------------- wild score bootstrap (reported beside)

WEBB = np.array([-np.sqrt(1.5), -1.0, -np.sqrt(0.5), np.sqrt(0.5), 1.0, np.sqrt(1.5)])


def score_bootstrap(panel, term, other_terms, scale='poisson', fe=('cym', 'cdesk'), weights=None,
                    crisis_beta=None, B=399, seed=SEED, direction='decline'):
    """Wild cluster score bootstrap with the null imposed (Kline and Santos 2012), Webb weights.

    Clusters are campus by academic year. Returns the one-sided p-value for a decline (or a rise)
    in `term` and the observed score statistic. Reported beside the campus-level test; it does not
    decide, because it treats academic years within a campus as independent."""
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


# ----------------------------------------------------------------------------- version 7 (not used by the decision)

def event_semesters(panel):
    """Version 7: semester grid without the remote semesters."""
    sems = sorted({s for s in panel.semester if s not in REMOTE}, key=semester_index)
    return sems


def event_study(panel, scale='poisson', reference=('2022F',), equal_weights=True, within_topic=False):
    """Version 7: opinion-minus-news coefficients by semester relative to the reference semester(s).

    Leaving out several reference semesters forces their effects to be equal, which is a restriction,
    not a normalization; calendar_event_study replaces this function."""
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
    """Version 7: add the opinion x crisis column if it is missing."""
    if 'op_crisis' not in p:
        p = p.assign(op_crisis=p.opinion * p.crisis)
    return p


def trend_stopped_upper(b, V, post=LESS_SEARCH, alpha=0.025):
    """Version 7: mean post coefficient with a covariance-based one-sided bound."""
    names = [f'es_{s}' for s in post if f'es_{s}' in b.index]
    l = np.zeros(len(b))
    for nme in names:
        l[list(b.index).index(nme)] = 1 / len(names)
    est = float(l @ b.to_numpy())
    se = float(np.sqrt(l @ V.to_numpy() @ l))
    z = stats.norm.ppf(1 - alpha)
    return est, est + z * se, est - z * se, se


def _sd_bias_lp(c, n_periods, ref_pos):
    """Version 7: max c'delta over delta with delta[ref]=0 and |second differences| <= 1 (M = 1)."""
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
    """Version 7: fixed-length interval under Delta^SD(M) on the grid without remote semesters.

    It used a covariance clustered by academic year, which is singular at one campus (evidence 5.2);
    campus_rr replaces it."""
    grid = [s for s in sems if semester_index(s) <= semester_index(post[-1])]
    pos = {s: i for i, s in enumerate(grid)}
    ref = pos[reference]
    pre = [s for s in grid if semester_index(s) < semester_index(reference) and f'es_{s}' in b.index]
    pst = [s for s in post if f'es_{s}' in b.index]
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

    v0 = np.zeros(len(pre))
    if len(pre):
        k1 = pre.index(pre[-1])
        v0[k1] = float(l @ tpost)
    cons = [{'type': 'eq', 'fun': lambda v: v @ tpre + l @ tpost}]
    r = optimize.minimize(objective, v0, constraints=cons, method='SLSQP', options={'maxiter': 500, 'ftol': 1e-10})
    v = r.x
    centre = float(l @ beta_post + v @ beta_pre)
    bias = M * _sd_bias_lp(c_vec(v), len(grid), ref) if M > 0 else 0.0
    return centre, centre + bias + z * sd(v), centre - bias - z * sd(v), dict(bias=bias, se=sd(v), weights=dict(zip(pre, v)))


def smoothness_M_v7(b, se_second_diff, first='2016F', last='2019F', sems=None):
    """Version 7: the largest noise-shrunk change in slope, fall 2016 to fall 2019 (set M to 0 on Cornell).

    Each second difference was shrunk toward zero by 1.645 of its bootstrap standard error, floor 0.
    smoothness_M replaces it with the unshrunk value."""
    grid = [s for s in sems if semester_index(first) - 1 <= semester_index(s) <= semester_index(last) + 1]
    vals, raw = [], []
    for k in range(1, len(grid) - 1):
        a, m, c = (b.get(f'es_{s}', 0.0) for s in grid[k - 1:k + 2])
        d2 = a - 2 * m + c
        raw.append(abs(d2))
        vals.append(max(0.0, abs(d2) - 1.645 * se_second_diff[grid[k]]))
    return max(vals) if vals else 0.0, max(raw) if raw else 0.0


PLACEBO_DATES = ('2017S', '2017F', '2018S', '2018F')


def window_estimate(panel, start, scale='poisson', post_n=3, pre_n=2, equal_weights=True):
    """Version 7: the post_n semesters from `start` against the pre_n semesters before it."""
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
    """Version 7: uncentred gate (passed on Cornell only because the placebos sat on the pre-trend)."""
    real = window_estimate(panel, '2023S', scale)
    plac = {s: window_estimate(panel, s, scale) for s in PLACEBO_DATES}
    vals = [v[0] for v in plac.values()]
    passed = real[0] < min(vals) if direction == 'decline' else real[0] > max(vals)
    return dict(real=real, placebo=plac, passed=bool(passed))
