"""List-size and sampling-fraction experiments for grounding (plan Section 5.1, task 2).

Uses pre-2022 text only, at every campus with news, so it may run before the freeze: it sets the
smallest number of news articles per half-list N that gives stable scores, which decides which
campuses join the pooled test.

For each campus and each N in a grid, the 2016 to 2021 lists are built twice from independent sets of
20 draws (A: draws 0 to 19, B: draws 20 to 39), and pre-2022 opinion and news are scored with each.
Reported per N:
  * list size and the overlap of the two half-lists;
  * reliability: the correlation between the A and B scores of the same pieces;
  * draw noise in the yearly opinion-minus-news gap, on the log and linear scales
    (the standard deviation of A minus B, divided by the square root of 2);
  * the mean score of each section.
Then, at each campus's own N, the sampling-fraction test draws the N articles from pools of N, 1.5N
and 2N articles where the window allows it.

Usage, from the repository root:
    uv run --group collapse-wild python scripts/09_collapse_wild/list_size_experiment.py cornell dartmouth upenn utaustin ucsd
"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd

from src.collapse_wild.corpus import DERIVED, NEWS_DIR, OPINION_DIR, snapshot_id
from src.collapse_wild.grounding import (GROUNDING, Grounding, article_sentences, load_campus, load_spacy_cache,
                                         reference_texts, story_clusters, story_half, list_window)
from src.collapse_wild.settings import OPINION_GENRES

OUT = DERIVED / 'list_size'
GRID = [100, 150, 200, 300, 400, 550, 700, 900, 1200]
SCORE_YEARS = list(range(2016, 2022))
NEWS_YEARS = (2015, 2021)
ALL_YEARS_COUNTS = (2015, 2026)


def thinnest_window_counts(campus):
    """News articles per three-year window over the whole study (format counts only, no text)."""
    counts = {}
    for f in sorted((NEWS_DIR / 'articles' / campus).glob('*.parquet')):
        y = int(f.stem)
        if ALL_YEARS_COUNTS[0] <= y <= ALL_YEARS_COUNTS[1]:
            counts[y] = len(pd.read_parquet(f, columns=['article_id']))
    wins = {}
    for y in range(2016, 2027):
        lo, hi = list_window(y, *ALL_YEARS_COUNTS)
        wins[y] = sum(counts.get(k, 0) for k in range(lo, hi + 1))
    return counts, wins


def gap(scores, frame):
    """Yearly opinion and news mean shares and their gap, linear and log."""
    d = frame.assign(q=scores)
    d['share'] = d.q / d.n_sent
    m = d.groupby(['year', 'desk']).share.mean().unstack()
    return m, (m.opinion - m.news), np.log(m.opinion) - np.log(m.news)


def run(campus):
    t0 = time.time()
    df = load_campus(campus, NEWS_YEARS[0], NEWS_YEARS[1])
    cache = load_spacy_cache(campus)
    sents, names = article_sentences(df, cache)
    del cache
    news = df[df.desk == 'news']
    story_of = story_clusters(news, {a: names[i] for i, a in zip(news.index, news.article_id)})
    ref, used = reference_texts(campus, 'opinion')
    G = Grounding(campus, df, sents, names, story_of, ref, NEWS_YEARS, n_per_half=None)
    df['n_sent'] = [len(s) for s in sents]
    scored = df[df.year.isin(SCORE_YEARS) & (df.n_sent >= GROUNDING['min_sentences'])
                & ((df.desk == 'news') | df.genre.isin(OPINION_GENRES))]
    idx = scored.index.to_numpy()
    op = (scored.desk == 'opinion').to_numpy()
    G.hits()
    sizes = pd.Series(story_of).value_counts()
    halves = pd.Series({a: story_half(s) for a, s in story_of.items()})
    pools = {(y, h): len(G.pool(y, h)) for y in SCORE_YEARS for h in (0, 1)}
    counts, wins = thinnest_window_counts(campus)
    info = dict(campus=campus, seconds_setup=round(time.time() - t0), reference_campuses=used,
                news_articles=int(len(news)), stories=int(len(sizes)), largest_story=int(sizes.max()),
                share_in_stories_of_10plus=float(sizes[sizes >= 10].sum() / len(news)),
                half1_share=float(halves.mean()), min_pool_pre2022=int(min(pools.values())),
                window_counts_all_years=wins, scored=scored.desk.value_counts().to_dict())
    print(json.dumps(info), flush=True)

    rows, series = [], {}
    for n in [g for g in GRID if g <= info['min_pool_pre2022']] + [info['min_pool_pre2022']]:
        res = {}
        for tag, offset in (('A', 0), ('B', GROUNDING['list_draws'])):
            lists = {}
            for y in SCORE_YEARS:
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
                           for y in SCORE_YEARS for d in range(GROUNDING['list_draws'])])
        rows.append(dict(campus=campus, n=n, list_size=round(size, 1), half_overlap=round(overlap, 3),
                         reliability_opinion=round(np.corrcoef(sa[op], sb[op])[0, 1], 4),
                         reliability_news=round(np.corrcoef(sa[~op], sb[~op])[0, 1], 4),
                         gap_noise_linear=round(float(np.std(ga - gb, ddof=1) / np.sqrt(2)), 5),
                         gap_noise_log=round(float(np.std(lga - lgb, ddof=1) / np.sqrt(2)), 5),
                         opinion_mean=round(float(ma.opinion.mean()), 4), news_mean=round(float(ma.news.mean()), 4),
                         log_gap_mean=round(float(lga.mean()), 4)))
        series[n] = (lga, sa)
        print(rows[-1], flush=True)
    # Distortion relative to the largest list: what a thinner list does to the yearly contrast.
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
    print(pd.DataFrame(rows)[['n', 'corr_with_max_opinion', 'log_gap_distortion_sd', 'log_gap_distortion_slope']].to_string(), flush=True)
    return info, rows, G, scored, idx


def sampling_fraction(G, scored, idx, n):
    """Score with N drawn from sub-pools of N, 1.5N and 2N (years whose pools allow 2N)."""
    years = [y for y in SCORE_YEARS if min(len(G.pool(y, 0)), len(G.pool(y, 1))) >= 2 * n]
    if not years:
        return None
    sub = scored[scored.year.isin(years)]
    sub_idx = sub.index.to_numpy()
    out = {}
    for mult in (1.0, 1.5, 2.0):
        lists = {}
        for y in years:
            for h in (0, 1):
                for d in range(GROUNDING['list_draws']):
                    lists[(y, h, d)] = G.build_list(y, h, d, n, pool_size=int(mult * n))[0]
        q = G.score(sub_idx, lists)
        m, g, lg = gap(q, sub)
        out[mult] = dict(opinion=float(m.opinion.mean()), news=float(m.news.mean()), gap=float(g.mean()),
                         log_gap=float(lg.mean()))
    return dict(n=n, years=years, by_pool=out)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    meta = dict(news_snapshot=snapshot_id(NEWS_DIR), opinion_snapshot=snapshot_id(OPINION_DIR), grid=GRID,
                settings=GROUNDING, created=time.strftime('%Y-%m-%d %H:%M'))
    all_rows, infos, fractions = [], [], {}
    for campus in sys.argv[1:]:
        info, rows, G, scored, idx = run(campus)
        infos.append(info)
        all_rows += rows
        n_campus = info['min_pool_pre2022']
        fractions[campus] = sampling_fraction(G, scored, idx, min(n_campus, 550))
        print('sampling fraction:', json.dumps(fractions[campus]), flush=True)
        pd.DataFrame(all_rows).to_csv(OUT / 'list_size.csv', index=False)
        (OUT / 'list_size_meta.json').write_text(json.dumps(dict(meta, campuses=infos, sampling_fraction=fractions),
                                                            indent=1, default=str))
