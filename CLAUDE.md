# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

When a decision changes how work should be done, update this file in the same session.

## Scope

There are two active pieces of work. [STUDY_MAP.md](STUDY_MAP.md) lists every folder.

1. **The original embedding study (ICHMS paper):** yearly average embedding distance across student newspapers. Paper: `notes/reference/ICHMS2026_Paper.pdf`. Notebooks and code: `notebooks/campus_discourse/`, `src/campus_discourse/`, `publications/2024/`.
2. **The idea-diversity study:** whether the range of ideas in campus opinion writing is shrinking, and whether topics, positions or reasons are what shrank. Plan, checks and results: `plan/idea_diversity/`. First target ACL (January 4), fallback ICML (January 22).

**Everything in `archive/` and `notes/archive/` is out of scope** (author decision, Dec 26). That includes Study Q, proposals 08 and 09, and the other plans. Don't build on it, run it, update it or suggest returning to it unless the author asks.

- The idea-diversity rules are not locked. Until the author says otherwise, text after 2021 is read for Cornell only, and Dartmouth, Penn and UT Austin are read to 2021. Using the other seven papers also needs the author's approval.
- Measure every new suggestion against the author's question above, and say so before starting anything that moves away from it.
- When a job, check or decision changes the state of the study, update `plan/idea_diversity/plan.md` in the same turn, with measured numbers.

## Commands

Run everything from the repository root. Always sync both groups, because `uv sync` is exact. The group is still called `collapse-wild`, but idea diversity needs it.

```sh
uv sync --frozen --group dev --group collapse-wild
uv run --frozen --group collapse-wild python -m pytest tests
uv run --frozen --group collapse-wild python plan/idea_diversity/checks/known_change.py

# Article archive, read-only
uv run --frozen python -m src.ingest.opinions status
uv run --frozen python -m src.ingest.opinions verify
```

## Data

- `src/archive_corpus.py` reads the validated snapshots through their `current` links: `data/corpus/opinions_2010_2026/current` and `data/corpus/news_2010_2026/current`. Running `validate` moves those links and would silently change the inputs.
- Article text is in `articles/<school>/<year>.parquet`. Filter on `extraction_status` and check `review_flags` before analysis.
- Public argument data is in `data/external/`. Idea-diversity outputs go to `data/derived/idea_diversity/`. Its checks also read saved embeddings in `data/derived/09_collapse_wild/`, so keep that folder.
- `data/` is ignored by Git. `*.parquet` goes through Git LFS, and an LFS pointer is not data.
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
