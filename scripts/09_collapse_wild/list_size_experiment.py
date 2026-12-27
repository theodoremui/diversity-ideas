"""List-size and sampling-fraction experiments for grounding, by news stories (plan Section 5.1, task 3).

Uses pre-2022 text only, at the four paper campuses, so it may run before the freeze. It sets the smallest
number of news stories per half-list N that gives stable scores, which is one of the pool rules: a campus
whose thinnest window cannot reach that N is reported on its own and left out of the pooled test.

For each campus and each N in a grid (stories per half-window), the pre-2022 lists are built twice from
independent sets of 20 draws (A: draws 0 to 19, B: draws 20 to 39), and pre-2022 opinion columns and news
are scored with each. The lists are the version 8 lists before the tier filter, which is applied name by
name afterwards and does not depend on N. Reported per N:
  * list size and the overlap of the two half-lists;
  * reliability: the correlation between the A and B scores of the same pieces;
  * draw noise in the yearly opinion-minus-news gap, on the log and linear scales
    (the standard deviation of A minus B, divided by the square root of 2);
  * distortion against the largest N: how much the yearly log gap bends when lists are thinner.
Then, at half the campus's pre-2022 N (so that pools of 2N exist), the sampling-fraction test draws the N
stories from pools of N, 1.5N and 2N stories in the years whose windows allow it.

Story counts after 2021 cannot be computed at the held-out campuses before the run (they need the text),
so article counts per three-year window for every year are reported as a format count, with the
campus's pre-2022 ratio of stories to articles.

Usage, from the repository root:
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/list_size_experiment.py cornell dartmouth upenn utaustin
"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd

from src.collapse_wild.archive_corpus import DERIVED, NEWS_DIR, OPINION_DIR, snapshot_id
from src.collapse_wild.local_grounding import GROUNDING, list_window
from src.collapse_wild.campus_pipeline import groundings, parts
from src.collapse_wild.study_settings import NEWS_FIRST_YEAR, STUDY_START

OUT = DERIVED / 'list_size'
GRID = [100, 150, 200, 300, 400, 550, 700, 900]
LAST = 2021


def window_article_counts(campus):
    """News articles per three-year window over the whole study (format counts only, no text)."""
    counts = {}
    for f in sorted((NEWS_DIR / 'articles' / campus).glob('*.parquet')):
        y = int(f.stem)
        if NEWS_FIRST_YEAR[campus] <= y <= 2026:
            counts[y] = len(pd.read_parquet(f, columns=['article_id']))
    wins = {}
    for y in range(STUDY_START[campus], 2027):
        lo, hi = list_window(y, NEWS_FIRST_YEAR[campus], 2026)
        wins[y] = sum(counts.get(k, 0) for k in range(lo, hi + 1))
    return wins


def gap(scores, frame):
    """Yearly opinion and news mean shares and their gap, linear and log."""
    d = frame.assign(q=scores)
    d['share'] = d.q / d.n_sent
    m = d.groupby(['year', 'desk']).share.mean().unstack()
    return m, (m.opinion - m.news), np.log(m.opinion) - np.log(m.news)


def run(campus):
    t0 = time.time()
    p = parts(campus, LAST)
    gs, years, n_thin = groundings(campus, LAST, p, sources=('opinion',))
    G, used = gs['opinion']
    df = p['df']
    scored = df[df.year.between(years[0], LAST) & (df.n_sent >= GROUNDING['min_sentences'])
                & df.tier.isin(['news', 'column']) & df.beat]
    idx = scored.index.to_numpy()
    op = (scored.desk == 'opinion').to_numpy()
    G.hits()
    stories = pd.Series(G.story_year)
    news = df[(df.desk == 'news') & (df.year <= LAST)]
    info = dict(campus=campus, seconds_setup=round(time.time() - t0), reference_campuses=used,
                news_articles=int(len(news)), stories=int(len(stories)),
                stories_per_article=round(len(stories) / len(news), 3), min_pool_pre2022=int(n_thin),
                window_articles_all_years=window_article_counts(campus), scored=scored.desk.value_counts().to_dict())
    print(json.dumps(info), flush=True)

    rows, series = [], {}
    for n in [g for g in GRID if g < n_thin] + [n_thin]:
        res = {}
        for tag, offset in (('A', 0), ('B', GROUNDING['list_draws'])):
            lists = {}
            for y in years:
                for h in (0, 1):
                    for d in range(GROUNDING['list_draws']):
                        lists[(y, h, d)] = G.build_list(y, h, d + offset, n)[0]
            res[tag] = (lists, G.score(idx, lists))
        (la, qa), (lb, qb) = res['A'], res['B']
        ma, ga, lga = gap(qa, scored)
        mb, gb, lgb = gap(qb, scored)
        sa, sb = qa / scored.n_sent.to_numpy(), qb / scored.n_sent.to_numpy()
        size = np.mean([len(v) for v in la.values()])
        overlap = np.mean([len(la[(y, 0, d)] & la[(y, 1, d)]) / max(1, len(la[(y, 0, d)] | la[(y, 1, d)]))
                           for y in years for d in range(GROUNDING['list_draws'])])
        rows.append(dict(campus=campus, n=n, list_size=round(size, 1), half_overlap=round(overlap, 3),
                         reliability_opinion=round(np.corrcoef(sa[op], sb[op])[0, 1], 4),
                         reliability_news=round(np.corrcoef(sa[~op], sb[~op])[0, 1], 4),
                         gap_noise_linear=round(float(np.std(ga - gb, ddof=1) / np.sqrt(2)), 5),
                         gap_noise_log=round(float(np.std(lga - lgb, ddof=1) / np.sqrt(2)), 5),
                         opinion_mean=round(float(ma.opinion.mean()), 4), news_mean=round(float(ma.news.mean()), 4),
                         log_gap_mean=round(float(lga.mean()), 4)))
        series[n] = (lga, sa)
        print(rows[-1], flush=True)
    n_max = max(series)
    lg_max, s_max = series[n_max]
    yrs = np.array(lg_max.index, dtype=float)
    for r in rows:
        lg, sa = series[r['n']]
        dev = (lg - lg_max) - (lg - lg_max).mean()
        r['corr_with_max_opinion'] = round(float(np.corrcoef(sa[op], s_max[op])[0, 1]), 4)
        r['log_gap_distortion_sd'] = round(float(dev.std(ddof=1)), 5)
        r['log_gap_distortion_slope'] = round(float(np.polyfit(yrs, dev.to_numpy(), 1)[0]), 5)
        r['n_max'] = n_max
    print(pd.DataFrame(rows)[['n', 'list_size', 'reliability_opinion', 'corr_with_max_opinion', 'log_gap_distortion_sd',
                              'log_gap_distortion_slope']].to_string(), flush=True)
    return info, rows, G, scored, idx, years


def sampling_fraction(G, scored, idx, n, years):
    """Score with N stories drawn from sub-pools of N, 1.5N and 2N (years whose pools allow 2N)."""
    ok = [y for y in years if min(len(G.pool(y, 0)), len(G.pool(y, 1))) >= 2 * n]
    if not ok:
        return None
    sub = scored[scored.year.isin(ok)]
    sub_idx = sub.index.to_numpy()
    out = {}
    for mult in (1.0, 1.5, 2.0):
        lists = {}
        for y in ok:
            for h in (0, 1):
                for d in range(GROUNDING['list_draws']):
                    lists[(y, h, d)] = G.build_list(y, h, d, n, pool_size=int(mult * n))[0]
        q = G.score(sub_idx, lists)
        m, g, lg = gap(q, sub)
        out[mult] = dict(opinion=float(m.opinion.mean()), news=float(m.news.mean()), gap=float(g.mean()),
                         log_gap=float(lg.mean()))
    return dict(n=n, years=ok, by_pool=out)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    meta = dict(news_snapshot=snapshot_id(NEWS_DIR), opinion_snapshot=snapshot_id(OPINION_DIR), grid=GRID,
                unit='stories per half-window', settings=GROUNDING, created=time.strftime('%Y-%m-%d %H:%M'))
    all_rows, infos, fractions = [], [], {}
    for campus in sys.argv[1:]:
        info, rows, G, scored, idx, years = run(campus)
        infos.append(info)
        all_rows += rows
        fractions[campus] = sampling_fraction(G, scored, idx, min(info['min_pool_pre2022'], 550) // 2, years)
        print('sampling fraction:', json.dumps(fractions[campus]), flush=True)
        pd.DataFrame(all_rows).to_csv(OUT / 'list_size_v8.csv', index=False)
        (OUT / 'list_size_v8_meta.json').write_text(json.dumps(dict(meta, campuses=infos, sampling_fraction=fractions),
                                                               indent=1, default=str))
