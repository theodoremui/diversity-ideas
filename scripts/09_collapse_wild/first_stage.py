"""First stage of proposal 09: the share of AI-modified text by campus, section and period.

The method, after Liang et al. (2024), and every choice fixed for the freeze are described in the module
docstring of src/collapse_wild/first_stage.py (plan Section 5.3).

Usage, from the repository root:
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/first_stage.py docs
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/first_stage.py planted [--sizes 300 1500] [--mixtures 100] [--bootstrap 200] [--frontier FILE]
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/first_stage.py cornell [--bootstrap 500]
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/first_stage.py heldout [--bootstrap 500]

docs      Builds the per-piece feature caches: the four paper campuses read to 2021 (the human reference and
          the planted pools) and Cornell read to 2026. The other subcommands build missing caches themselves.
          Loading and cleaning a campus takes 5 to 15 minutes; the caches make later runs take seconds.
planted   The check required before the freeze. The Study 2 columns are split by draw_rank: the rewrites of
          even ranks form Q, and the rewrites of odd ranks are planted in target sets of pre-2022 human
          opinion columns that are not in Study 2 (each scored with the other fold's tables), at true AI
          shares of 0, 0.05, 0.10, 0.20 and 0.30, 100 mixtures for each target size, with a fixed seed.
          Reports bias, RMSE and the coverage of 95 percent intervals (estimate plus or minus 1.96 bootstrap
          standard errors, resampling the target and Q's columns) by true share, for all column modes
          together, for polish alone and for the content modes, and the slope of the mean estimate on the
          true share. Reads only text from before 2022 and the rewrites. `--frontier` plants frontier-anchor
          columns as their own family once they exist (exploratory).
cornell   The development estimate: alpha for each section and period at Cornell, the first-stage contrast
          for each period with its bootstrap standard error, news's own change, and the markers.
heldout   Before the frozen run, a dry run on held-out text to 2021: the remote years against the pre
          period, which computes no post-release outcome. With CW_FROZEN_RUN=1, the frozen first stage for
          Dartmouth, Penn and UT Austin and the campus-level test in each tested period.

Every subcommand also takes --smoothing, --window, --min-docs, --reference and --ai for sensitivity runs,
with --tag to give their outputs a suffix. Times on Dec 21 with other jobs running: docs about 22 minutes,
planted about 5 minutes, cornell and heldout about 20 seconds each once the caches exist.

Inputs: the pinned archive snapshots (through src/collapse_wild/corpus.py), the Study 2 sample and the
Qwen3 4B rewrites in data/derived/09_collapse_wild/rewrites/ (read defensively while the rewrite job is still
appending), and NLTK's WordNet 3.0 and English stop-word list from the local nltk_data folder.

Outputs, in data/derived/09_collapse_wild/first_stage/ (Git ignores data/):
    docs_<campus>_to<year>_<news>_<opinion>_<version>.parquet   per-piece features (candidate words, marker counts; no text)
    vocabulary_<run>.txt                                        the vocabulary each run used
    planted_mixtures.parquet, planted_summary.csv, planted_meta.json
    cornell_cells.csv, cornell_contrasts.csv, cornell_markers.csv, cornell_marker_contrasts.csv, cornell_meta.json
    heldout_<dryrun|frozen>_*.csv and heldout_<dryrun|frozen>_meta.json
Only counts and aggregates are printed: no article text, rewrite text or title.
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd

from src.collapse_wild.archive_corpus import DERIVED, NEWS_DIR, OPINION_DIR, snapshot_id
from src.collapse_wild.ai_exposure import (
    AI_FILES, FIRST_STAGE, PERIODS, TESTED_PERIODS, ai_documents, build_reference, calibration_slope,
    campus_documents, campus_first_stage, campus_level_test, column_weights, frontier_documents, frozen_run, guard,
    marker_contrasts, marker_table, planted_mixtures, score_documents, summarize_planted, windowed)
from src.collapse_wild.study_settings import DEVELOPMENT_CAMPUS, PAPER_CAMPUSES, SEED

OUT = DERIVED / 'first_stage'
FEATURES_VERSION = 'f2'          # change when document_features changes, so the caches rebuild
SHARES = (0.0, 0.05, 0.10, 0.20, 0.30)
HELD_OUT_CAMPUSES = [c for c in PAPER_CAMPUSES if c != DEVELOPMENT_CAMPUS]

pd.set_option('display.width', 160)
pd.set_option('display.max_columns', 20)


def log(msg):
    print(time.strftime('%H:%M:%S'), msg, flush=True)


def study_ids():
    return set(pd.read_parquet(DERIVED / 'rewrites' / 'sample.parquet', columns=['article_id']).article_id)


def docs_path(campus, last_year):
    snaps = f'{snapshot_id(NEWS_DIR)[:8]}_{snapshot_id(OPINION_DIR)[:8]}'
    return OUT / f'docs_{campus}_to{last_year}_{snaps}_{FEATURES_VERSION}.parquet'


def load_docs(campus, last_year):
    """One campus's feature table, from the cache or built (and cached) from the archive."""
    path = docs_path(campus, last_year)
    if not path.exists():
        t0 = time.time()
        docs = campus_documents(campus, last_year, study_ids())
        OUT.mkdir(parents=True, exist_ok=True)
        docs.to_parquet(path)
        log(f'{campus} to {last_year}: {len(docs)} pieces cached in {time.time() - t0:.0f}s')
    return windowed(pd.read_parquet(path))


def reference_docs():
    """Human reference: pieces with a window from the reference periods (2016 to 2021), Study 2 columns left
    out, from loads that end in 2021. Also returns every piece of those loads."""
    docs = pd.concat([load_docs(c, 2021) for c in PAPER_CAMPUSES], ignore_index=True)
    ref = docs.period.isin(FIRST_STAGE['reference_periods']) & docs.tokens.notna() & ~docs.study2
    return docs[ref].reset_index(drop=True), docs


REALISTIC_POLISH = ('polish_light', 'polish_persuasive', 'polish_concise')
REALISTIC_CONTENT = ('draft_notes_only', 'draft_record', 'draft_record_outside', 'partial')


def use_realistic_modes():
    """Sensitivity run (--with-realistic): add the realistic Study 2 modes to Q and to the planted families.

    The registered reference uses the six original column modes; whether the realistic modes join it is a
    first-freeze decision. This changes the module's mode tables in place for this process only."""
    import src.collapse_wild.ai_exposure as FS
    FS.POLISH_MODES = FS.POLISH_MODES + REALISTIC_POLISH
    FS.AI_MODES = FS.AI_MODES + REALISTIC_POLISH + REALISTIC_CONTENT
    FS.CONTENT_MODES = tuple(m for m in FS.AI_MODES if m not in FS.POLISH_MODES)
    FS.FAMILIES.update(all=FS.AI_MODES, polish=FS.POLISH_MODES, content=FS.CONTENT_MODES)


def windowed_ai(sources):
    """The AI reference documents that have a window, from the named rewrite files."""
    import src.collapse_wild.ai_exposure as FS
    ai = windowed(ai_documents(sources=tuple(sources), modes=FS.AI_MODES))
    return ai[ai.tokens.notna()].reset_index(drop=True)


def inputs_meta(ref, ai, name):
    """What a run read, so the freeze can pin it: snapshots, settings, rewrite keys and vocabulary."""
    (OUT / f'vocabulary_{name}.txt').write_text('\n'.join(ref['vocab']) + '\n')
    sha = lambda xs: hashlib.sha1('\n'.join(sorted(xs)).encode()).hexdigest()[:16]
    return dict(news_snapshot=snapshot_id(NEWS_DIR), opinion_snapshot=snapshot_id(OPINION_DIR),
                settings=FIRST_STAGE, ai_files=AI_FILES, ai_docs=len(ai), ai_columns=int(ai.column.nunique()),
                ai_docs_by_mode=ai['mode'].value_counts().to_dict(), ai_keys_sha=sha(ai.key),
                human_docs=ref['n_human'], vocabulary=len(ref['vocab']), vocabulary_sha=sha(ref['vocab']),
                created=time.strftime('%Y-%m-%d %H:%M'))


# ----------------------------------------------------------------------------- subcommands

def cmd_docs(args):
    for c in PAPER_CAMPUSES:
        load_docs(c, 2021)
    load_docs(DEVELOPMENT_CAMPUS, 2026)
    log('feature caches ready')


def cmd_planted(args):
    t0 = time.time()
    rng = np.random.default_rng(SEED)
    ref_docs, docs = reference_docs()
    for c in PAPER_CAMPUSES:
        guard(c, docs.date[docs.campus == c])
    ai = windowed_ai(args.ai)
    q_half, planted = ai[ai.draw_rank % 2 == 0], ai[ai.draw_rank % 2 == 1].reset_index(drop=True)
    families = ['all', 'polish', 'content']
    if args.frontier:                       # exploratory hook: frontier columns planted as their own family
        front = windowed(frontier_documents(args.frontier))
        planted = pd.concat([planted, front[front.tokens.notna()]], ignore_index=True)
        families.append('frontier')
    ref = build_reference(ref_docs, q_half)
    weights = column_weights(len(ref['sizes']), args.bootstrap, rng)
    llr_a = score_documents(ref, planted.assign(section='opinion'), weights)
    # Human pool: pre-2022 columns outside Study 2, each scored with the tables of the other fold.
    pool = docs[(docs.section == 'opinion') & docs.tokens.notna() & ~docs.study2 & (docs.date < '2022-01-01')]
    log(f'Q from {len(q_half)} rewrites of {q_half.column.nunique()} even-rank columns; planted pool of '
        f'{len(planted)} rewrites of {planted.column.nunique()} odd-rank columns '
        f'({planted["mode"].value_counts().to_dict()}); human pool {len(pool)} columns; vocabulary {len(ref["vocab"])}')
    llr_h = score_documents(ref, pool.reset_index(drop=True), weights)
    res = planted_mixtures(llr_h, llr_a, planted['mode'].to_numpy(), SHARES, args.sizes, args.mixtures, rng, families)
    summary = summarize_planted(res)
    slopes = calibration_slope(summary)
    tag = f'_{args.tag}' if args.tag else ''
    res.to_parquet(OUT / f'planted_mixtures{tag}.parquet')
    summary.to_csv(OUT / f'planted_summary{tag}.csv', index=False)
    meta = inputs_meta(ref, q_half, f'planted{tag}') | dict(
        planted_docs=len(planted), planted_by_mode=planted['mode'].value_counts().to_dict(),
        human_pool=len(pool), sizes=args.sizes, mixtures=args.mixtures,
        bootstrap=args.bootstrap, slopes=slopes.to_dict('records'), seconds=round(time.time() - t0))
    (OUT / f'planted_meta{tag}.json').write_text(json.dumps(meta, indent=1, default=str))
    print(summary.round(3).to_string(index=False))
    print(slopes.round(3).to_string(index=False))
    log(f'planted check done in {time.time() - t0:.0f}s')


def estimate_campus(campus, last_year, ref, weights, rng, periods):
    """alpha by cell, contrasts and markers for one campus (Study 2 columns left out)."""
    docs = load_docs(campus, last_year)
    docs = docs[~docs.study2 & docs.period.isin(periods)].reset_index(drop=True)
    target = docs[docs.tokens.notna()].reset_index(drop=True)
    guard(campus, target.date)
    llr = score_documents(ref, target, weights)
    cells, contrasts = campus_first_stage(target, llr, rng, periods)
    markers = marker_table(docs, periods)
    mcon = marker_contrasts(docs, rng, periods=[t for t in periods if t != 'pre'])
    return [x.assign(campus=campus) for x in (cells, contrasts, markers, mcon)]


def write_run(name, parts, meta):
    for label, frame in zip(('cells', 'contrasts', 'markers', 'marker_contrasts'), parts):
        frame.to_csv(OUT / f'{name}_{label}.csv', index=False)
    (OUT / f'{name}_meta.json').write_text(json.dumps(meta, indent=1, default=str))


def show(parts):
    cells, contrasts, markers, mcon = parts
    print(cells.round(4).to_string(index=False))
    print(contrasts.round(4).to_string(index=False))
    print(markers.round(3).to_string(index=False))
    print(mcon.round(3).to_string(index=False))


def cmd_cornell(args):
    t0 = time.time()
    rng = np.random.default_rng(SEED)
    ref_docs, _ = reference_docs()
    ai = windowed_ai(args.ai)
    ref = build_reference(ref_docs, ai)
    weights = column_weights(len(ref['sizes']), args.bootstrap, rng)
    parts = estimate_campus(DEVELOPMENT_CAMPUS, 2026, ref, weights, rng, PERIODS)
    name = f'cornell_{args.tag}' if args.tag else 'cornell'
    meta = inputs_meta(ref, ai, name) | dict(bootstrap=args.bootstrap, seconds=round(time.time() - t0))
    write_run(name, parts, meta)
    show(parts)
    log(f'Cornell first stage done in {time.time() - t0:.0f}s')


def cmd_heldout(args):
    """Dry run on text to 2021 before the frozen run; the frozen first stage with CW_FROZEN_RUN=1."""
    t0 = time.time()
    frozen = frozen_run()
    name, last_year = ('heldout_frozen', 2026) if frozen else ('heldout_dryrun', 2021)
    name = f'{name}_{args.tag}' if args.tag else name
    periods = PERIODS if frozen else ('pre', 'remote')
    tested = TESTED_PERIODS if frozen else ('remote',)
    rng = np.random.default_rng(SEED)
    ref_docs, _ = reference_docs()
    ai = windowed_ai(args.ai)
    ref = build_reference(ref_docs, ai)
    weights = column_weights(len(ref['sizes']), args.bootstrap, rng)
    runs = [estimate_campus(c, last_year, ref, weights, rng, periods) for c in HELD_OUT_CAMPUSES]
    parts = [pd.concat(frames, ignore_index=True) for frames in zip(*runs)]
    tests = []
    for t in tested:
        for stat in ('contrast', 'news_change'):
            x = parts[1][(parts[1].period == t) & (parts[1].statistic == stat)].estimate
            test = campus_level_test(x)
            tests.append(dict(period=t, statistic=stat, campuses=test['G'], mean=test['mean'], state=test['state'],
                              t=test['t'], critical=test['critical'], p_one_sided=test['p'], rises=test['reject']))
    tests = pd.DataFrame(tests)
    tests.to_csv(OUT / f'{name}_tests.csv', index=False)
    meta = inputs_meta(ref, ai, name) | dict(bootstrap=args.bootstrap, frozen=frozen, seconds=round(time.time() - t0))
    write_run(name, parts, meta)
    show(parts)
    print(tests.round(4).to_string(index=False))
    log(f'{name} done in {time.time() - t0:.0f}s')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('docs')
    p = sub.add_parser('planted')
    p.add_argument('--sizes', type=int, nargs='+', default=[300, 1500])
    p.add_argument('--mixtures', type=int, default=100)
    p.add_argument('--bootstrap', type=int, default=200)
    p.add_argument('--frontier', type=Path, help='JSONL of frontier-anchor columns (key, text) to plant; exploratory')
    for name in ('cornell', 'heldout'):
        p = sub.add_parser(name)
        p.add_argument('--bootstrap', type=int, default=FIRST_STAGE['bootstrap'])
    for p in sub.choices.values():
        p.add_argument('--smoothing', type=float, help='sensitivity run: smoothing weight in documents')
        p.add_argument('--window', type=int, help='sensitivity run: window in words (at most 400)')
        p.add_argument('--min-docs', type=int, help='sensitivity run: vocabulary floor in reference documents')
        p.add_argument('--reference', nargs='+', choices=['pre', 'remote'],
                       help='sensitivity run: periods of the human reference (default pre remote, 2016 to 2021)')
        p.add_argument('--tag', default='', help='suffix for output files of a sensitivity run')
        p.add_argument('--with-realistic', action='store_true', help='sensitivity run: add the realistic Study 2 modes to Q')
        p.add_argument('--ai', nargs='+', default=['qwen3_4b'], choices=sorted(AI_FILES),
                       help='AI reference sources (AI_FILES); add Gemma there as a check once its rewrites exist')
    args = ap.parse_args()
    if args.with_realistic:
        use_realistic_modes()
    for key, value in (('smoothing_docs', args.smoothing), ('window_words', args.window),
                       ('min_reference_docs', args.min_docs),
                       ('reference_periods', tuple(args.reference) if args.reference else None)):
        if value is not None:
            FIRST_STAGE[key] = value
            log(f'sensitivity setting: {key} = {value}')
    OUT.mkdir(parents=True, exist_ok=True)
    dict(docs=cmd_docs, planted=cmd_planted, cornell=cmd_cornell, heldout=cmd_heldout)[args.cmd](args)


if __name__ == '__main__':
    main()
