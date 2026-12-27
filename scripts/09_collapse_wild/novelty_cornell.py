"""Novelty features on Cornell for development (plan Section 5.2; tasks 8 and 11).

This computes everything novelty needs before any threshold (record size, highest similarity to the
same-entity record, highest similarity to the placebo record, their difference, the trigram share, the
changed-number flag and the early-mention flag) for one statement set and one encoder, and writes it
to novelty/features_<set>_<encoder>.parquet with keys and no text. The thresholds are then chosen in
task 11 from these files and the hand labels.

Statement sets:

    paraphrases     Qwen2.5 3B paraphrases of Cornell record sentences (paraphrases.py), each scored as
                    a statement dated the day after its original, so its record holds the original.
                    Paraphrases that lose the entity's name are dropped and counted. Expected: not new.
    first_reports   one sentence per news story cluster from the story's first article (campus-beat news,
                    2018 to 2021), about a list entity that already has record sentences: a new event
                    about a known entity. 300 stories, fixed seed. Expected: new.
    dev             the 100 Cornell development items (labels/novelty_dev_key.parquet)
    statements      every local statement in Cornell's scored pieces from 2018 to 2021, one row per
                    sentence and list name (use --limit for a pilot)

The placebo record comes from one other paper campus, fixed in advance: Cornell's from Dartmouth (read
only to 2021), Dartmouth's from Penn, Penn's from UT Austin and UT Austin's from Cornell. Cornell
statements are therefore scored from 2018 to 2021 here, since Dartmouth's text after 2021 cannot be read
before the frozen run.

Usage, from the repository root (after the lists and tiers exist for Cornell and Dartmouth):
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/novelty_cornell.py paraphrases --encoder minilm
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts/09_collapse_wild'))

import draw_labels as DL  # noqa: E402
from src.collapse_wild import entity_novelty as NV  # noqa: E402
from src.collapse_wild.archive_corpus import DERIVED  # noqa: E402
from src.collapse_wild.local_grounding import candidate_hits, load_spacy_cache, load_tiers, text_key  # noqa: E402
from src.collapse_wild.campus_pipeline import parts, record_sentences  # noqa: E402
from src.collapse_wild.study_settings import HELD_OUT  # noqa: E402

PLACEBO = {'cornell': 'dartmouth', 'dartmouth': 'upenn', 'upenn': 'utaustin', 'utaustin': 'cornell'}
YEARS = [2018, 2019, 2020, 2021]
OUT = DERIVED / 'novelty'


def campus_store(campus, last_year):
    """The record store, the list names, the year lists and the (type, tier) of each name."""
    p = parts(campus, last_year)
    rec = record_sentences(campus, last_year, p)
    lists = DL.campus_lists(campus, last_year)
    names = frozenset().union(*lists.values())
    store = NV.SentenceStore(campus, p['df'], rec, names, p['ents'])
    cache = load_spacy_cache(campus)
    ents = [{(e, lab) for para in kp for _, _, es in cache.get(text_key(para), ()) for e, lab in es}
            for kp in p['df'].kept_paragraphs]
    del cache
    types = NV.entity_types(p['df'], ents, names, load_tiers(campus))
    return p, rec, lists, store, types


def statements_paraphrases(p, lists):
    rows, lost = [], 0
    for line in (OUT / 'paraphrases_cornell.jsonl').read_text().splitlines():
        r = json.loads(line)
        if not candidate_hits([r['paraphrase']], {r['name']})[0]:
            lost += 1
            continue
        date = pd.Timestamp(r['date']) + pd.Timedelta(days=1)
        rows.append(dict(key=r['key'], row=r['row'], j=r['j'], name=r['name'], date=date, desk=r['desk'],
                         text=r['paraphrase'], exclude=None))
    print(f'paraphrases: {len(rows)} kept, {lost} dropped for losing the name', flush=True)
    return rows


def statements_first_reports(p, lists, store, n=300):
    df = p['df']
    story = pd.Series(p['story_of']).rename('story')
    news = df[(df.desk == 'news')].join(story, on='article_id').dropna(subset=['story'])
    first = news.sort_values(['date', 'article_id']).groupby('story').head(1)
    first = first[first.beat & first.year.isin(YEARS)]
    rng = DL.rng_for('first_reports')
    rows = []
    for i in rng.permutation(first.index.to_numpy()):
        if len(rows) >= n:
            break
        ss = p['sents'][i]
        hits = candidate_hits(ss, lists.get(int(df.year.at[i]), frozenset()))
        ok = [(j, nm) for j, h in enumerate(hits) for nm in sorted(h)
              if len(store.record(nm, df.date.at[i], exclude_article=df.article_id.at[i])) > 0]
        if not ok:
            continue
        j, nm = ok[int(rng.integers(len(ok)))]
        rows.append(dict(key=f'{df.article_id.at[i]}|{j}', row=int(i), j=j, name=nm, date=df.date.at[i],
                         desk='news', text=ss[j], exclude=df.article_id.at[i]))
    return rows


def statements_dev(p):
    key = pd.read_parquet(DERIVED / 'labels' / 'novelty_dev_key.parquet')
    df = p['df']
    return [dict(key=r.id, row=int(r.row), j=int(r.j), name=r['name'], date=df.date.iat[int(r.row)], desk=r.desk,
                 text=p['sents'][int(r.row)][int(r.j)], exclude=r.article_id) for _, r in key.iterrows()]


def statements_all(p, lists, limit=None):
    df = p['df']
    rows = []
    for desk in ('opinion', 'news'):
        for i in DL.scored(df, YEARS, desk):
            ss = p['sents'][i]
            for j, h in enumerate(candidate_hits(ss, lists.get(int(df.year.iat[i]), frozenset()))):
                for nm in sorted(h):
                    rows.append(dict(key=f'{df.article_id.iat[i]}|{j}|{nm}', row=int(i), j=j, name=nm,
                                     date=df.date.iat[i], desk=desk, text=ss[j], exclude=df.article_id.iat[i],
                                     writer=df.writer.iat[i]))
    if limit:
        rows = [rows[k] for k in sorted(DL.rng_for('statements_pilot').choice(len(rows), size=limit, replace=False))]
    return rows


def main(which, encoder_key, limit):
    t0 = time.time()
    campus = 'cornell'
    p, rec, lists, store, types = campus_store(campus, 2026)
    pc = PLACEBO[campus]
    _, _, _, pstore, ptypes = campus_store(pc, 2021 if pc in HELD_OUT else 2026)
    store.build_trigram_index()
    print(f'stores built in {time.time() - t0:.0f} s: {len(store.s):,} record sentences, '
          f'{len(pstore.s):,} placebo sentences', flush=True)
    if which == 'paraphrases':
        rows = statements_paraphrases(p, lists)
    elif which == 'first_reports':
        rows = statements_first_reports(p, lists, store)
    elif which == 'dev':
        rows = statements_dev(p)
    else:
        rows = statements_all(p, lists, limit)
    enc = NV.Encoder(encoder_key)
    out = []
    for k, r in enumerate(rows, 1):
        f = NV.statement_features(r['text'], p['ents'][r['row']], r['name'], r['date'], store, enc, pstore, types,
                                  ptypes, exclude_article=r['exclude'], seed_key=r['key'])
        f.update(key=r['key'], row=r['row'], j=r['j'], desk=r['desk'], date=str(pd.Timestamp(r['date']).date()),
                 type=str(types.get(r['name'])))
        if which == 'statements':
            g = NV.statement_features(r['text'], p['ents'][r['row']], r['name'], r['date'], store, enc, pstore,
                                      types, ptypes, exclude_article=r['exclude'], exclude_writer=r['writer'],
                                      seed_key=r['key'])
            f.update(record_n_nowriter=g['record_n'], excess_nowriter=g['excess'],
                     trigram_share_nowriter=g['trigram_share'])
        out.append(f)
        if k % 500 == 0:
            print(f'  {k:,}/{len(rows):,} in {time.time() - t0:.0f} s', flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    res = pd.DataFrame(out)
    path = OUT / f'features_{which}_{encoder_key}.parquet'
    res.to_parquet(path, index=False)
    summary = dict(set=which, encoder=encoder_key, n=len(res), record_empty=int((res.record_n == 0).sum()),
                   placebo_missing=int(res.sim_placebo.isna().sum()),
                   excess_median=round(float(res.excess.median()), 3) if res.excess.notna().any() else None,
                   trigram_median=round(float(res.trigram_share.median()), 3), seconds=round(time.time() - t0))
    (OUT / f'features_{which}_{encoder_key}_meta.json').write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('set', choices=['paraphrases', 'first_reports', 'dev', 'statements'])
    ap.add_argument('--encoder', choices=sorted(NV.ENCODERS), default='minilm')
    ap.add_argument('--limit', type=int, default=None)
    a = ap.parse_args()
    main(a.set, a.encoder, a.limit)
