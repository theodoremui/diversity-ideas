"""Grounding version 8 for one campus: lists by stories, tiers, and the scored panel (task 2).

Steps, each a subcommand:

    lists   Build the corpus, sentences and news stories (cached), set N from the thinnest half-window,
            draw the 20 lists per half and year for both references, and write the names the labeller
            must tier, each with the earliest news sentence that carries it.
    panel   Score every piece with the tiered lists and write the panel that Design 1 reads, with the
            versions the plan reports beside the primary score.
    notes   Write the single list per campus and year that Study 2's writer's notes use (names in at
            least half of the year's primary lists), for 2016 to 2021.

Held-out campuses are read only to 2021 before the frozen run (`--last-year 2021`); Cornell, the
development campus, may be read to 2026. Outputs go to data/derived/09_collapse_wild/, which Git ignores.
Article text stays on this machine and nothing is printed except counts.

Usage, from the repository root:
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/grounding_v8.py lists cornell --last-year 2026
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/grounding_v8.py panel cornell --last-year 2026
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/grounding_v8.py notes
"""
import argparse
import copy
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd

from src.collapse_wild import field_study_designs as D
from src.collapse_wild import topic_reweighting as T
from src.collapse_wild.archive_corpus import DERIVED, NEWS_DIR, OPINION_DIR, snapshot_id
from src.collapse_wild.local_grounding import (GROUNDING, PRIMARY_TIERS, STATE_TIERS, EXCLUDED_NAMES, consensus_list,
                                         load_spacy_cache, load_tiers, normalize_name)
from src.collapse_wild.campus_pipeline import groundings, parts
from src.collapse_wild.study_settings import HELD_OUT, PAPER_CAMPUSES
LISTS = DERIVED / 'lists'
OUT = DERIVED / 'grounding_v8'


def cmd_lists(campus, last_year):
    t0 = time.time()
    p = parts(campus, last_year)
    gs, years, n = groundings(campus, last_year, p)
    LISTS.mkdir(parents=True, exist_ok=True)
    allnames, info = set(), {}
    for src, (G, used) in gs.items():
        lists, _ = G.build_all(years)
        allnames |= {nm for L in lists.values() for nm in L}
        info[src] = dict(mean_list_size=round(float(np.mean([len(v) for v in lists.values()])), 1),
                         candidates=len(G.candidates), reference_campuses=used)
    # the earliest news sentence carrying each name, for the labeller (stays on this machine)
    G = gs['opinion'][0]
    hits = G.hits()
    df = p['df']
    example = {}
    for i in df[df.desk == 'news'].sort_values('date').index:
        for s, h in zip(p['sents'][i], hits[i]):
            for nm in h & allnames:
                if nm not in example:
                    example[nm] = s[:400]
        if len(example) == len(allnames):
            break
    tiers = load_tiers(campus)
    todo = sorted(allnames - set(tiers))
    path = LISTS / f'{campus}_to{last_year}_names_to_label.json'
    path.write_text(json.dumps([{'name': nm, 'example': example.get(nm, '')} for nm in todo]))
    meta = dict(campus=campus, last_year=last_year, N_stories_per_half=n, years=[years[0], years[-1]],
                stories=int(pd.Series(p['story_of']).nunique()), news_articles=int((df.desk == 'news').sum()),
                names_in_any_list=len(allnames), already_tiered=len(allnames) - len(todo), to_label=len(todo),
                with_example=sum(1 for nm in todo if nm in example), seconds=round(time.time() - t0), **info)
    (LISTS / f'{campus}_to{last_year}_lists_meta.json').write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta), flush=True)


def scored_rows(df, years):
    """Pieces that enter the panel: study years, at least three sentences, news or the column tier."""
    return df[df.year.between(years[0], years[-1]) & (df.n_sent >= GROUNDING['min_sentences'])
              & df.tier.isin(['news', 'column'])].index.to_numpy()


def cmd_panel(campus, last_year):
    t0 = time.time()
    p = parts(campus, last_year)
    gs, years, n = groundings(campus, last_year, p)
    df = p['df']
    idx = scored_rows(df, years)
    G, used = gs['opinion']
    raw, _ = G.build_all(years, keep_support=True)
    prim, state = G.tiered(raw, PRIMARY_TIERS), G.tiered(raw, STATE_TIERS)
    panel = df.loc[idx, ['article_id', 'campus', 'desk', 'tier', 'beat', 'date', 'ym', 'semester', 'year', 'title',
                         'writer', 'authors', 'n_sent', 'words', 'subsection']].copy()
    panel['q'] = G.score(idx, prim)
    panel['q_distinct'] = G.score(idx, prim, distinct=True)   # distinct primary-list names (unit rule)
    panel['q_state'] = G.score(idx, state)
    panel['q_untiered'] = G.score(idx, raw)
    Gn, used_news = gs['news']
    raw_n, _ = Gn.build_all(years)
    prim_n = Gn.tiered(raw_n, PRIMARY_TIERS)
    panel['q_newsref'] = Gn.score(idx, prim_n)
    panel['q_newsref_distinct'] = Gn.score(idx, prim_n, distinct=True)
    # symmetric cross-fit for opinion (reported version)
    op_idx = idx[(df.loc[idx, 'desk'] == 'opinion').to_numpy()]
    linked = G.linked_stories(op_idx, p['names'], p['rare'])
    xfit = pd.Series(G.score_xfit(op_idx, prim, linked), index=op_idx)
    panel['q_xfit'] = xfit.reindex(idx).to_numpy()
    panel.loc[panel.desk == 'news', 'q_xfit'] = panel.loc[panel.desk == 'news', 'q']
    # opinion with quoted speech removed too (reported version)
    Gq = copy.copy(G)
    Gq.sentences = [p['sents_opq'].get(i, s) for i, s in enumerate(p['sents'])]
    Gq._hits = None
    panel['q_opquotes'] = Gq.score(idx, prim)
    panel['n_sent_opquotes'] = [len(Gq.sentences[i]) for i in idx]
    # topics (names masked, centres from pre-2022 pieces) and the news reweighting
    cache = load_spacy_cache(campus)
    cands = G.candidates | {normalize_name(x) for x in EXCLUDED_NAMES[campus]} - {None}
    emb = T.embed_campus(campus, df.loc[idx], cache, cands)
    del cache
    km = T.fit_topics(emb, panel.date)
    panel['topic'] = km.predict(emb)
    panel['w_topic'] = T.news_topic_weights(panel[panel.beat]).reindex(panel.index).fillna(0.0)
    crisis = D.crisis_intensity(df)     # share of all the campus's news articles, as in version 7
    panel = panel.join(crisis, on=['campus', 'semester'])
    panel['flash'] = D.flashpoint(df.loc[idx]).to_numpy()
    panel['authors'] = panel.authors.map(list)
    # one list per year (names in at least half of the year's primary lists), for the label draws
    (LISTS / f'{campus}_to{last_year}_consensus_primary.json').write_text(json.dumps(
        {str(y): consensus_list(prim, y) for y in years}))
    OUT.mkdir(parents=True, exist_ok=True)
    panel.to_parquet(OUT / f'{campus}_to{last_year}_panel.parquet', index=False)
    meta = dict(campus=campus, last_year=last_year, news_snapshot=snapshot_id(NEWS_DIR),
                opinion_snapshot=snapshot_id(OPINION_DIR), N_stories_per_half=n,
                list_size_primary=round(float(np.mean([len(v) for v in prim.values()])), 1),
                list_size_state=round(float(np.mean([len(v) for v in state.values()])), 1),
                list_size_untiered=round(float(np.mean([len(v) for v in raw.values()])), 1),
                reference_campuses=used, reference_campuses_news=used_news, rows=int(len(panel)),
                rows_by_tier=panel.tier.value_counts().to_dict(), news_off_beat=int((~panel.beat).sum()),
                opinion_linked_to_stories=int(sum(1 for v in linked.values() if v)),
                seconds=round(time.time() - t0))
    (OUT / f'{campus}_to{last_year}_panel_meta.json').write_text(json.dumps(meta, indent=1, default=str))
    print(json.dumps(meta, default=str), flush=True)


def cmd_notes():
    """Single lists for the writer's notes of Study 2 (columns from 2016 to 2021)."""
    for campus in PAPER_CAMPUSES:
        last = 2026 if campus not in HELD_OUT else 2021
        p = parts(campus, last)
        gs, years, n = groundings(campus, last, p)
        G = gs['opinion'][0]
        prim = G.tiered(G.build_all([y for y in years if 2016 <= y <= 2021])[0], PRIMARY_TIERS)
        out = {str(y): consensus_list(prim, y) for y in range(2016, 2022)}
        path = LISTS / f'{campus}_notes_names_v8.json'
        path.write_text(json.dumps({'stub': False, 'rule': 'names in at least half of the year primary lists',
                                    'years': out}))
        print(campus, {y: len(v) for y, v in out.items()}, flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['lists', 'panel', 'notes'])
    ap.add_argument('campus', nargs='?')
    ap.add_argument('--last-year', type=int, default=2021)
    a = ap.parse_args()
    if a.cmd == 'notes':
        cmd_notes()
    else:
        {'lists': cmd_lists, 'panel': cmd_panel}[a.cmd](a.campus, a.last_year)
