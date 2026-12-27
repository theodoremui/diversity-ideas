# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

When a decision changes how work should be done, update this file in the same session.

## Scope

The primary focus is **Retrieval-Augmented Drafting**, previously called Study Q. Start with `studies/retrieval_augmented_drafting/README.md`; [STUDY_MAP.md](STUDY_MAP.md) connects it to the original records. Its core experiment was completed under locked rules and remains exploratory. On December 27, the author requested that it and the original embedding study be the only research projects in the repository.

The drafting experiment's frozen files are at `plan/study_optimization/`, their original tagged paths. The project home links directly to them so the locked checks continue to work. Start the original embedding study at `studies/embedding_analysis/README.md`. Do not edit frozen files or overwrite their outputs; follow the provenance page when reproduction is needed.

The shared implementation lives in `src/retrieval_effects/`. `src/collapse_wild/` is a compatibility package for frozen imports; its `legacy_imports/` preserves the old module names. Do not remove those aliases or change the tagged imports. See `plan/README.md` for current and historical plans and `data/README.md` for local data locations.

- Until the author says otherwise, text after 2021 is read for Cornell only, and Dartmouth, Penn and UT Austin are read to 2021. Using the other seven papers also needs the author's approval.
- Measure new work against the writer-detail retention question and say so before starting work that moves away from it.
- When a job, check or decision changes the state of a study, update its current study overview in the same turn, with measured numbers.

## Commands

Run everything from the repository root. Always sync both groups, because `uv sync` is exact. The drafting experiment's dependency group is called `collapse-wild`.

```sh
uv sync --frozen --group dev --group collapse-wild
uv run --frozen --group collapse-wild python -m pytest tests
uv run --frozen --group collapse-wild python -m pytest plan/study_optimization/test_study_q.py plan/study_optimization/test_study_q_followups.py

# Article archive, read-only
uv run --frozen python -m src.ingest.opinions status
uv run --frozen python -m src.ingest.opinions verify
```

## Data

- `src/archive_corpus.py` reads the validated snapshots through their `current` links: `data/corpus/opinions_2010_2026/current` and `data/corpus/news_2010_2026/current`. Running `validate` moves those links and would silently change the inputs.
- Article text is in `articles/<school>/<year>.parquet`. Filter on `extraction_status` and check `review_flags` before analysis.
- Study Q's local data and outputs are in `data/derived/study_q/`; it also uses inputs in `data/derived/09_collapse_wild/` and an earlier check uses `data/derived/crowding_out/`, so keep those folders.
- Data files under `data/` are ignored by Git; only the navigation guide `data/README.md` is included. `*.parquet` goes through Git LFS, and an LFS pointer is not data.
- UC San Diego, UC Riverside, UC Santa Cruz, UCSB, Swarthmore and UC Davis were dropped from proposal 09. Ask before using them here.

## Rules

**Article text stays local.**
- Never send article text to hosted APIs, hosted models or the HAIC cluster.
- Never train or fine-tune on it, classifiers included. Frequency tables, thresholds, cluster centres on pretrained embeddings and mixing weights are analysis, not training, and stay on the machine.
- Cornell, Dartmouth and Penn prohibit AI training, and Penn limits downloads to personal use.
- Dartmouth's and Penn's terms require permission. The author emailed both on Dec 23 (`notes/permission_requests.md`) and replies are pending. If either declines, at any time, its text is deleted and results are recomputed without it. No reply is not a refusal.

**No crawling.**
- New crawls are run by the author, not by Claude. You may write and test collector code offline, but don't run it against live sites.
- Without asking, run only `status`, `verify` and `--help` from `src.ingest.opinions`. Every other subcommand crawls or changes the archive, including `validate`.
- Never override an access hold in `src/ingest/opinions/config/newspapers.yaml`, and respect robots.txt. UC Davis disallows its archive pages.
- When more data is needed, end with a specific data request to the author.

**Ethics and release.**
- No ethics board review was sought, because the work uses only openly published text and no contact with anyone. Results are reported only in aggregate.
- Never report or release a per-article or per-writer score, and make no claim about any person's AI use.
- Replace bylines in derived files with keyed hashes, with the key kept apart. Released tables have no cell smaller than ten writers.
- Examples in a paper are paraphrased, taken from text before 2022, and name no student.
- Articles in the 2023 legacy files that are gone from the live sites are never scored, quoted or used to fill a gap in new work. Only counts by year are kept.
- Clear notebook outputs before committing, because they show article text.

**Local runs only.** Models load offline from local files, and no model is trained. Keep pilots small, run GPU jobs one at a time, and save checkpoints in long jobs. Machine-specific paths and limits are in `CLAUDE.local.md`.

**Writing (notes, plans, docstrings, SVG labels).**
- Plain, connected English. No jargon, no staccato fragments, no chains of logical steps, no rare words.
- Never use em-dashes (U+2014). Leave them unchanged in article text and test fixtures.
- Score plans with `notes/ideas/reviews/review_rubric.md`.
- Files in `notes/ideas/reviews/` with a date in their name keep their content. Fixing broken links is fine.
