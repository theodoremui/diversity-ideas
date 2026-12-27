"""Cornell development run of the version 7 pipeline (task 3): grounding v7 and Design 1.

Cornell is the development campus, so its post-2022 text may be scored. Every number printed here is a
Cornell-only development result. Outputs go to data/derived/09_collapse_wild/cornell_dev/ (Git ignores it).

Usage, from the repository root:
    uv run --group collapse-wild python scripts/09_collapse_wild/cornell_v7.py [panel|design1|all]
"""
import json
import pickle
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd

from src.collapse_wild import field_study_designs as D
from src.collapse_wild.archive_corpus import DERIVED, NEWS_DIR, OPINION_DIR, snapshot_id, semester_index
from src.collapse_wild.local_grounding import (GROUNDING, Grounding, article_sentences, load_campus, load_spacy_cache,
                                         reference_texts, story_clusters)
from src.collapse_wild.study_settings import OPINION_GENRES

CAMPUS = 'cornell'
OUT = DERIVED / 'cornell_dev'
YEARS = (2016, 2026)


def build_panel():
    t0 = time.time()
    df = load_campus(CAMPUS, 2015, 2026)
    cache = load_spacy_cache(CAMPUS)
    sents, names = article_sentences(df, cache)
    del cache
    news = df[df.desk == 'news']
    story_of = story_clusters(news, {a: names[i] for i, a in zip(news.index, news.article_id)})
    df['n_sent'] = [len(s) for s in sents]
    out = {}
    for ref_source in ('opinion', 'news'):
        ref, used = reference_texts(CAMPUS, ref_source)
        G = Grounding(CAMPUS, df, sents, names, story_of, ref, (2015, 2026), n_per_half=None)
        n = min(len(G.pool(y, h)) for y in range(*YEARS) for h in (0, 1))
        G.n = n
        lists, _ = G.build_all(range(YEARS[0], YEARS[1] + 1))
        scored = df[df.year.between(*YEARS) & (df.n_sent >= GROUNDING['min_sentences'])
                    & ((df.desk == 'news') | df.genre.isin(OPINION_GENRES))]
        q = G.score(scored.index.to_numpy(), lists)
        out[ref_source] = (scored.index, q, n, used, np.mean([len(v) for v in lists.values()]))
        print(f'reference {ref_source}: N={n} per half, mean list size {out[ref_source][4]:.0f}, '
              f'reference campuses {used} ({time.time() - t0:.0f}s)', flush=True)
    idx = out['opinion'][0]
    panel = df.loc[idx, ['article_id', 'campus', 'desk', 'date', 'ym', 'semester', 'year', 'genre', 'title',
                         'writer', 'authors', 'n_sent', 'words']].copy()
    panel['q'] = out['opinion'][1]
    panel['q_newsref'] = pd.Series(out['news'][1], index=out['news'][0]).reindex(idx).to_numpy()
    crisis = D.crisis_intensity(df)
    panel = panel.join(crisis, on=['campus', 'semester'])
    panel['flash'] = D.flashpoint(df.loc[idx]).to_numpy()
    topics = pd.read_parquet(OUT / 'panel.parquet', columns=['article_id', 'topic'])
    panel = panel.merge(topics, on='article_id', how='left')
    panel['authors'] = panel.authors.map(list)
    panel.to_parquet(OUT / 'panel_v7.parquet', index=False)
    meta = dict(news_snapshot=snapshot_id(NEWS_DIR), opinion_snapshot=snapshot_id(OPINION_DIR),
                N=out['opinion'][2], N_newsref=out['news'][2], list_size=out['opinion'][4],
                reference_campuses=out['opinion'][3], reference_campuses_news=out['news'][3],
                stories=int(pd.Series(story_of).nunique()), news=int(len(news)), rows=int(len(panel)),
                seconds=round(time.time() - t0))
    (OUT / 'panel_v7_meta.json').write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta), flush=True)
    return panel


def second_diff_se(panel, scale, B=99, seed=20261219):
    """Pairs cluster bootstrap (campus by academic year) of the event-study second differences."""
    p = D.add_keys(panel)
    b, V, sems = D.event_study(p, scale)
    clusters = p.cluster.unique()
    rng = np.random.default_rng(seed)
    grid = [s for s in sems if semester_index('2016S') <= semester_index(s) <= semester_index('2020S')]
    draws = []
    for r in range(B):
        pick = rng.choice(clusters, size=len(clusters), replace=True)
        parts = [p[p.cluster == c].assign(cluster=f'{c}#{k}') for k, c in enumerate(pick)]
        bb, _, _ = D.event_study(pd.concat(parts, ignore_index=True), scale)
        d2 = {}
        for k in range(1, len(grid) - 1):
            a, m, c = (bb.get(f'es_{s}', 0.0) for s in grid[k - 1:k + 2])
            d2[grid[k]] = a - 2 * m + c
        draws.append(d2)
    return pd.DataFrame(draws).std(ddof=1).to_dict(), b, sems


def design1_report(panel):
    p = D.add_keys(panel)
    res = {}
    for scale in ('poisson', 'linear'):
        for within in (False, True):
            if within and p.topic.isna().any():
                p = p[p.topic.notna()]
            r = D.design1(p, scale, within_topic=within)
            key = f'{scale}_{"within" if within else "total"}'
            res[key] = {t: (round(float(r['params'][t]), 4), round(float(np.sqrt(r['cov'].loc[t, t])), 4))
                        for t in r['params'].index}
            res[key]['crisis_beta'] = round(r['crisis_beta'], 4)
            print(key, res[key], flush=True)
    # event study, two normalizations, and the two intervals for the period of less search
    for scale in ('poisson', 'linear'):
        b3, V3, sems = D.event_study(p, scale, reference=('2021F', '2022S', '2022F'))
        est1, up1, lo1, se1 = D.trend_stopped_upper(b3, V3)
        se_d2, b1, sems1 = second_diff_se(panel, scale, B=49)
        M, M_raw = D.smoothness_M_v7(b1, se_d2, sems=sems1)
        _, V1, _ = D.event_study(p, scale)
        fl = {}
        for mult in (0.0, 0.5, 1.0, 2.0):
            c, up, lo, info = D.flci_sd(b1, V1, sems1, mult * M)
            fl[mult] = dict(centre=round(c, 4), upper=round(up, 4), lower=round(lo, 4), bias=round(info['bias'], 4),
                            se=round(info['se'], 4))
        res[f'{scale}_intervals'] = dict(trend_stopped=dict(est=round(est1, 4), upper=round(up1, 4), lower=round(lo1, 4),
                                                            se=round(se1, 4)),
                                         M_dev_cornell=round(M, 4), M_raw_max=round(M_raw, 4), flci_by_multiple_of_M=fl,
                                         event_study={k: round(float(v), 4) for k, v in b1.items()})
        print(scale, 'intervals', json.dumps(res[f'{scale}_intervals']['trend_stopped']), 'M', round(M, 4), 'raw', round(M_raw, 4),
              json.dumps(fl), flush=True)
    # wild score bootstrap p-value for the period of less search, and the placebo gate
    for scale in ('poisson', 'linear'):
        w = D.campus_weights(p)
        bc = D.crisis_slope(p, scale, w)
        pv, T, G = D.score_bootstrap(p, 'op_less', ['op_remote', 'op_transition', 'op_more'], scale, weights=w,
                                     crisis_beta=bc, B=399)
        pv_rise, _, _ = D.score_bootstrap(p, 'op_less', ['op_remote', 'op_transition', 'op_more'], scale, weights=w,
                                          crisis_beta=bc, B=399, direction='rise')
        gate = D.placebo_gate(p, scale)
        res[f'{scale}_inference'] = dict(p_decline=pv, p_rise=pv_rise, score_stat=round(T, 3), clusters=G,
                                         placebo=gate)
        print(scale, 'inference', json.dumps(res[f'{scale}_inference'], default=str), flush=True)
    (OUT / 'design1_v7.json').write_text(json.dumps(res, indent=1, default=str))
    return res


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what in ('panel', 'all'):
        panel = build_panel()
    else:
        panel = pd.read_parquet(OUT / 'panel_v7.parquet')
    if what in ('design1', 'all'):
        design1_report(panel)
