# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

When a decision changes how work should be done, update this file in the same session.

## Scope

The repository has two projects: campus discourse and the Cornell local-knowledge development study. Start with `STUDY_MAP.md`, `studies/campus_discourse/README.md`, and `studies/local_knowledge/README.md`. The Cornell notebook is exploratory and its results are not a causal estimate of AI's effects.

- Until the author says otherwise, text after 2021 is read for Cornell only, and Dartmouth, Penn and UT Austin are read to 2021. Using the other seven papers also needs the author's approval. The historical Cornell notebook used other campuses' text for reference phrase counts; that is not authorization for new analyses.
- When a job, check or decision changes the state of a study, update its current study overview in the same turn, with measured numbers.

## Commands

Run from the repository root. The existing `collapse-wild` group includes the Cornell notebook's dependencies and keeps its historical name in the lock file.

```sh
uv sync --frozen --group dev --group collapse-wild
uv run --frozen --group dev --group collapse-wild python -m pytest tests

# Article archive, read-only
uv run --frozen python -m src.ingest.opinions status
uv run --frozen python -m src.ingest.opinions verify
```

## Data

- `src/archive_corpus.py` reads validated snapshots through their `current` links. Running `validate` moves those links and would silently change inputs. The Cornell notebook uses its recorded historical snapshots directly; see `studies/local_knowledge/provenance.md`.
- Article text is in `articles/<school>/<year>.parquet`. Filter on `extraction_status` and check `review_flags` before analysis.
- New Cornell notebook outputs use `data/derived/local_knowledge/cornell_dev/`; historical outputs in `data/derived/09_collapse_wild/cornell_dev/` and other existing local data are preserved. Do not overwrite historical results.
- Data files under `data/` are ignored by Git; only the navigation guide `data/README.md` is included. `*.parquet` goes through Git LFS, and an LFS pointer is not data.
- UC San Diego, UC Riverside, UC Santa Cruz, UCSB, Swarthmore and UC Davis were dropped from the earlier local-knowledge proposal. Ask before using them here.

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
