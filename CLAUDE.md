# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

It follows **version 8 of the plan (Dec 21, 2026)**. When the plan documents change in a way that affects how work is done (a new version, a campus added or dropped, a freeze, a schedule change, a new rule), update this file in the same session and bump the version line above. If this file and the plan disagree, the plan in `notes/ideas/09_collapse_wild/` wins; fix this file.

## Scope

This repo is for **proposal 09, Knowledge Collapse in the Wild** (working title "Testing for Knowledge Collapse with Entity-Grounded Novelty: Student Newspapers before and after ChatGPT"). The question: did student opinion writing keep adding local knowledge after generative AI arrived, or did it start restating what was already published? The target is ACL 2027 (ARR deadline Jan 4, 2027).

Version 8 rests on three studies:
- **Study 1** tests the measure, entity-grounded novelty, against about 340 hand labels and against simpler measures and local model judges. Novelty enters the field test as a confirmatory outcome only if it passes the gate B1.
- **Study 2** is a controlled drafting study. Notes are built by rule from 200 pre-2022 columns (50 from each paper campus), and local models draft from the notes alone, from the notes plus campus record paragraphs, and from the notes plus record and outside paragraphs. Its checks C1 to C4 are fixed at the first freeze.
- **Study 3** is the pre-registered field test: opinion relative to news on the same campus and month, at the held-out campuses, from 2014 (where coverage allows) to 2026.

The two co-primary outcomes are **grounding** (documented local reference) and **entity-grounded novelty** ("novelty" for short). "Contribution" is only the theory term.

Everything else is archived and out of date. Don't build on it, run it or update it unless asked. That includes:
- `src/fact_shift/`, `notebooks/fact_shift/`, `scripts/experiment_1/` and `tests/fact_shift/`
- `src/archive/`, `notebooks/archive/` and `notes/archive/`
- proposal 08 and the top-level `config/*.yaml`

The opinion archive collector (`src/ingest/opinions/`) is not a study. It is the data source for 09.

| What | Where |
|---|---|
| Plan (idea, theory, predictions, measures, references) | `notes/ideas/09_collapse_wild/09_proposal.md` |
| Studies, reading rule, freeze procedure (Section 6.3), schedule (Section 10), ethics (Section 12) | `notes/ideas/09_collapse_wild/09_experiments.md` |
| What has been checked in the data, and what data is still needed (Section 7) | `notes/ideas/09_collapse_wild/09_evidence.md` |
| Current status and every task to the deadline | `notes/ideas/09_collapse_wild/09_analysis_tasks.md` |
| User's task specs (binding) | `notes/instr/` (for example `02_cornell_analysis.md` for the notebook, `00_git_pr.md` for branches and PRs) |
| Development notebook | `notebooks/collapse_wild/01_cornell_development.ipynb` |
| Shared code | `src/collapse_wild/`: `settings.py`, `corpus.py`, `cleaning.py`, `coverage.py`, `grounding.py`, `designs.py`, `writers.py`, `reading_rule.py`, `pipeline.py` |
| Task scripts | `scripts/09_collapse_wild/` |
| Tests | `tests/collapse_wild/` |
| Scoring rubric for plans | `notes/ideas/reviews/review_rubric.md` |

## Keeping documents current

- When a job starts or stops, a download finishes, a task is done or a decision is made, update `09_analysis_tasks.md` in the same turn, together with the matching status lines in `09_evidence.md` (Section 7) and `09_experiments.md` (Section 10). Use measured numbers from the logs.
- After every major update to the study (see the top of this file), reread this file against the plan and fix anything that no longer matches.

## Commands

Run everything from the repository root. Always sync both groups. `uv sync` is exact, so leaving out `collapse-wild` uninstalls spaCy, GLiNER, MLX and the rest.

```sh
uv sync --frozen --group dev --group collapse-wild
uv run --frozen --group collapse-wild python -m pytest tests/collapse_wild        # offline, a few seconds
uv run --frozen --group collapse-wild --with jupyterlab jupyter lab               # the Cornell notebook

# Task scripts (each docstring gives its full usage and outputs)
uv run --frozen --group collapse-wild python scripts/09_collapse_wild/cornell_v7.py [panel|design1|all]
uv run --frozen --group collapse-wild python scripts/09_collapse_wild/list_size_experiment.py cornell dartmouth upenn utaustin
caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/extract_entities.py dartmouth upenn utaustin
caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/rewrite_columns.py run --model 4b --campus cornell dartmouth upenn utaustin [--limit N]
uv run --frozen --group collapse-wild python scripts/09_collapse_wild/score_rewrites.py --n-per-half 550
uv run --frozen --group collapse-wild python scripts/09_collapse_wild/make_figures.py   # redraws notes/ideas/09_collapse_wild/images/*.svg

# Archive, read-only
uv run --frozen python -m src.ingest.opinions status
uv run --frozen python -m src.ingest.opinions verify
```

The long jobs (`rewrite_columns.py`, `extract_entities.py`) append results after every call. You can stop and restart them without losing work. The rewrite sample also holds 50 UC San Diego columns; pass `--campus` with the paper campuses (it defaults to `PAPER_CAMPUSES`) so they are skipped. Some script docstrings still list `ucsd` in their example commands; follow the commands above.

`make_figures.py` warns about text that overflows its box and about overlapping labels or boxes, but it does not fail. Read its output. Only fig09 draws real data, and it needs `data/derived/09_collapse_wild/archive_threats.log`.

## Data

- **Input.** `src/collapse_wild/corpus.py` reads the validated archive snapshots through their `current` links:
  - opinion: `data/corpus/opinions_2010_2026/current` (snapshot `b0fdb7a4`, validated Dec 19)
  - news: `data/corpus/news_2010_2026/current` (snapshot `c5823806`, validated Dec 21)
- **Snapshot contents.** Article text is in `articles/<school>/<year>.parquet`. Filter on `extraction_status` and check `review_flags` before analysis.
- **Pinned inputs.** Both snapshots are pinned by hash at the first freeze, and the frozen code must read the same two. Running `validate` moves `current`, so it would silently change the inputs. If an archive does change before the freeze, top up the entity caches by rerunning `extract_entities.py`.
- **Bridge test.** The notebook's bridge test also reads `data/legacy_2023/opinion/cornell-opinion.parquet`.
- **Outputs** go to `data/derived/09_collapse_wild/` (entity caches in `heldout/<campus>/`, Cornell runs in `cornell_dev/`, rewrites in `rewrites/`, labels in `labels/`).
- **Git.** `data/` is ignored. `*.parquet` goes through Git LFS, and an LFS pointer is not data.

## Campuses

`src/collapse_wild/settings.py` is the source of truth.
- `DEVELOPMENT_CAMPUS = 'cornell'`
- `PAPER_CAMPUSES = cornell, dartmouth, upenn, utaustin` (Cornell for development, the other three held out)

**Analyse only `PAPER_CAMPUSES`.** Don't spend compute on other campuses for rewrites, extraction or scoring. Text from every collected campus still enters the reference sample that decides whether a name is common elsewhere.
- **Dropped on Dec 21:** UC San Diego, because its news is too thin for the local lists.
- **Opinion-only, not analysed:** UC Riverside, UC Santa Cruz, UCSB and Swarthmore.
- **May join the held-out pool:** UC Davis and Oregon. Their opinion sections are collected. They join only if the user's own news crawls, run with the same collector and rules, are validated by Dec 27, and the final pool is fixed at the second freeze. Until then, treat them like any held-out campus: no post-2022 outcome, and no work on them unless the user asks.
- **May leave:** Dartmouth and Penn have been asked for permission. If either paper declines, at any time, its text is deleted, it leaves the study and the results are recomputed without it.

**Campus constants are copied in several places.** `HELD_OUT` in `settings.py` and the hard-coded `HELD_OUT` in `extract_entities.py` still include `ucsd`. `CAMPUSES_WITH_NEWS` keeps `ucsd` on purpose, because the rewrite sample's seeds depend on its order. Per-campus entries also live in `PAPERS` (`settings.py`), `EXCLUDED_NAMES` (`grounding.py`) and `COVERED_FROM` (`writers.py`). Ask before changing any of these, because cached outputs depend on them. If UC Davis or Oregon joins, all of them need the new campus together.

## Code conventions

**Settings are copied by hand.** The notebook has its own `SETTINGS` cell and does not import `settings.py`. Some scripts hard-code constants too, for example `HELD_OUT`, `LABELS` and `FIRST_YEAR` in `extract_entities.py`. If you change a value, update every copy together.

**`src/collapse_wild/` is the reference implementation (author decision, Dec 22).**
- The notebook stays a readable development record, but the frozen code is `src/collapse_wild/` with the task scripts in `scripts/09_collapse_wild/`. The field-test decision for grounding is `scripts/09_collapse_wild/frozen_run.py`.
- `tests/collapse_wild/test_frozen_cornell.py` recomputes Cornell's numbers from `src/` and the frozen Cornell panel and compares them with `frozen_cornell_expected.json` to relative 1e-12. It reads local derived files and skips where they are missing.
- `scripts/09_collapse_wild/freeze_manifest.py first [--check]` records and checks the hashes of the frozen code, the pinned snapshots and the derived inputs (`notes/ideas/09_collapse_wild/freeze/`).
- The primary scoring unit is distinct documented entities with word-count exposure (`designs.PRIMARY_SPEC`), because the unit rule fired on Dec 22. Function defaults keep the sentence unit so that older reruns and tests are unchanged; pass the spec explicitly.

**Held-out guard.** `pipeline.py` and `grounding.py` refuse to read held-out text from 2022 on unless `CW_FROZEN_RUN=1` is set. Only the single frozen run sets it. Never set it, or work around the guard, before then.

**Notebook outputs.** Clear them before committing (`notes/instr/02_cornell_analysis.md`). Outputs show titles, bylines and sentences from articles.

**Local runs only.** Models load offline from local files, and no model is trained. Keep pilots small, run GPU jobs one at a time, and save checkpoints in long jobs. Machine-specific paths and limits are in `CLAUDE.local.md`.

## Rules

**Article text stays local.**
- Never send article text to hosted APIs, hosted models or the HAIC cluster.
- Never train or fine-tune on it, classifiers included. Frequency tables, thresholds, cluster centres on pretrained embeddings and mixing weights are analysis, not training, and stay on the machine.
- Cornell, Dartmouth and Penn prohibit AI training, and Penn limits downloads to personal use.
- The **frontier anchor** is exploratory only and enters no decision rule. It uses 20 topic prompts the authors write (five per paper campus), each run with search on and off. The prompts contain no archive text and name no student. The user runs the API script with their own key, and the outputs are scored locally and never released or quoted word for word. You may draft prompts for the user to edit.

**No crawling.**
- New crawls are run by the user, not by Claude. The paper's ethics statement says so, so keep it true. This includes the UC Davis and Oregon news crawls and the HTTP status check of missing legacy URLs, which touches the live sites.
- You may write and test collector code offline (`notes/instr/01_crawl_news.md`), but don't run it against live sites.
- Without asking, run only `status`, `verify` and `--help` from `src.ingest.opinions`. Every other subcommand crawls or changes the archive, including `validate`. Ask first.
- Never override an access hold in `src/ingest/opinions/config/newspapers.yaml`, and respect robots.txt. UC Davis disallows its archive pages, and a crawl must leave them out.
- When more data is needed, end with a specific data request to the user.

**Ethics and release** (`09_experiments.md`, Section 12).
- No ethics board review was sought, because the study uses only openly published text and no contact with anyone. Results are reported only in aggregate.
- Never report or release a per-article or per-writer score, and make no claim about any person's AI use.
- Bylines in derived files are replaced by keyed hashes, with the key kept apart from the data. Released tables have no cell smaller than ten writers.
- Examples in the paper are paraphrased, taken from text before 2022, and name no student.
- Articles in the 2023 legacy files that are gone from the live sites are never scored, quoted or used to fill a gap. Only counts by year are kept.
- Released: code, prompts, the frozen plan and registrations, the label protocol, aggregate tables and figures. Not released: article text, labels that contain article text, and per-article scores.

**Freeze.** One development campus, two freezes, then one held-out run. Details are in `09_experiments.md`, Section 6.3.
- **Timeline:**
  - Dec 21 to 22: grounding and the decision code are finished on Cornell. The grounding code and the crisis and flashpoint lists are tagged in Git before any event study on pre-2022 held-out text.
  - Dec 23: first freeze (everything except novelty). **Done:** tag `v8-first-freeze-2026-12-23`, commit `8b45d49`, manifest `notes/ideas/09_collapse_wild/freeze/first_freeze_manifest.json` (check with `freeze_manifest.py first --check`). Rule A, the distinct-entity unit, M = 0.874 and the reference pool (`grounding.REFERENCE_POOL`) are frozen; the OSF upload is the author's. The final functions move into `src/collapse_wild/` with exact tests, the snapshots are pinned, the frozen code has a dry run on pre-2022 held-out text, and the user uploads an embargoed OSF registration.
  - Dec 23 to 25: novelty is built on Cornell and committed on Dec 25, before it meets any test label or scores any held-out rewrite. It is then tested on the pre-2022 and rewrite arms of B1.
  - Dec 27: second freeze, with a second dry run and a second OSF registration. It fixes the final pool, including UC Davis and Oregon if their news is validated. Unfinished steps are declared exploratory.
  - Dec 27 to 29: the single held-out run. It first draws the 100 post-2022 items of B1 and pauses before any aggregate is computed. The user labels them and commits the file with a checksum, and then the run resumes.
  - Dec 30 to Jan 3: writing. Jan 4: anonymize and submit.
- **Allowed before the run:**
  - all Cornell text
  - text from any campus published before 2022-11-30 (`RELEASE_DATE`). The code guard is stricter and reads held-out text only to 2021.
  - held-out entity caches, which compute no outcome
- **Not allowed before the run:**
  - computing any outcome on held-out text dated after 2022-11-30
  - reading or hand-labelling that text before the second freeze
- **Crash rule.** If the run crashes, only a fix that does not depend on any output (a missing file, a memory limit, a path typo) is allowed. It is logged with its time and commit before the run restarts from the beginning.
- Any other change after a freeze is labelled exploratory and reported next to the frozen result.
- Update this section after each freeze and after the run.

**Writing (notes, proposals, docstrings, SVG labels).**
- Plain, connected English. No jargon, no staccato fragments, no chains of logical steps, no rare words.
- Never use em-dashes (U+2014). Leave em-dashes in article text and test fixtures unchanged.
- Score plans with `review_rubric.md`.
- Proposal numbers are permanent.
- Files in `notes/ideas/reviews/` with a date in their name keep their content. Fixing broken links is fine.
