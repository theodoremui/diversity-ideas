# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Scope

This repo is for **proposal 09, Knowledge Collapse in the Wild**. The question: did student opinion writing keep adding local knowledge after generative AI arrived, or did it start restating what was already published?

Everything else is archived and out of date. Don't build on it, run it or update it unless asked. That includes:
- `src/fact_shift/`, `notebooks/fact_shift/`, `scripts/experiment_1/` and `tests/fact_shift/`
- `src/archive/`, `notebooks/archive/` and `notes/archive/`
- proposal 08 and the top-level `config/*.yaml`

The opinion archive collector (`src/ingest/opinions/`) is not a study. It is the data source for 09.

| What | Where |
|---|---|
| Plan | `notes/ideas/09_collapse_wild/09_proposal.md` |
| Experiments, tasks and timeline | `notes/ideas/09_collapse_wild/09_experiments.md` |
| Evidence and data notes | `notes/ideas/09_collapse_wild/09_evidence.md` |
| User's task specs (binding) | `notes/instr/` (for example `02_cornell_analysis.md` for the notebook) |
| Development notebook | `notebooks/collapse_wild/01_cornell_development.ipynb` |
| Shared code | `src/collapse_wild/` (`settings.py`, `corpus.py`, `cleaning.py`) |
| Task scripts | `scripts/09_collapse_wild/` |
| Tests | `tests/collapse_wild/` |
| Scoring rubric for plans | `notes/ideas/reviews/review_rubric.md` |

## Commands

Run everything from the repository root. Always sync both groups. `uv sync` is exact, so leaving out `collapse-wild` uninstalls spaCy, GLiNER, MLX and the rest.

```sh
uv sync --frozen --group dev --group collapse-wild
uv run --frozen --group collapse-wild python -m pytest tests/collapse_wild        # a few seconds
uv run --frozen --group collapse-wild --with jupyterlab jupyter lab               # the Cornell notebook

# Task scripts (each docstring gives its full usage and outputs)
uv run --frozen --group collapse-wild python scripts/09_collapse_wild/cornell_v7.py [panel|design1|all]
uv run --frozen --group collapse-wild python scripts/09_collapse_wild/list_size_experiment.py cornell dartmouth upenn utaustin
caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/extract_entities.py dartmouth upenn utaustin
caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/rewrite_columns.py run --model 4b [--limit N]
uv run --frozen --group collapse-wild python scripts/09_collapse_wild/score_rewrites.py --n-per-half 550
uv run --frozen --group collapse-wild python scripts/09_collapse_wild/make_figures.py   # redraws notes/ideas/09_collapse_wild/images/*.svg

# Archive, read-only
uv run --frozen python -m src.ingest.opinions status
uv run --frozen python -m src.ingest.opinions verify
```

The long jobs (`rewrite_columns.py`, `extract_entities.py`) append results after every call. You can stop and restart them without losing work.

`make_figures.py` warns about text that overflows its box and about overlapping labels or boxes, but it does not fail. Read its output. Only fig09 draws real data, and it needs `data/derived/09_collapse_wild/archive_threats.log`.

## Data

- **Input.** `src/collapse_wild/corpus.py` reads the validated archive snapshots through their `current` links:
  - opinion: `data/corpus/opinions_2010_2026/current`
  - news: `data/corpus/news_2010_2026/current`
- **Snapshot contents.** Article text is in `articles/<school>/<year>.parquet`. Filter on `extraction_status` and check `review_flags` before analysis.
- **Pinned inputs.** At each freeze, the snapshot hashes are pinned. Running `validate` moves `current`, so it would silently change the inputs.
- **Bridge test.** The notebook's bridge test also reads `data/legacy_2023/opinion/cornell-opinion.parquet`.
- **Outputs** go to `data/derived/09_collapse_wild/`.
- **Git.** `data/` is ignored. `*.parquet` goes through Git LFS, and an LFS pointer is not data.

## Campuses

`src/collapse_wild/settings.py` is the source of truth.
- `DEVELOPMENT_CAMPUS = 'cornell'`
- `PAPER_CAMPUSES = cornell, dartmouth, upenn, utaustin`

**Analyse only `PAPER_CAMPUSES`.** UC San Diego was dropped on 2026-12-21 because its news is too thin. The six opinion-only campuses were dropped too. Don't spend compute on dropped campuses for rewrites, extraction or scoring. Text from other campuses still enters the reference sample that decides whether a name is common elsewhere.

`HELD_OUT` in `settings.py` and the hard-coded set in `extract_entities.py` still include `ucsd`. Ask before changing them, because some cached outputs depend on them.

## Code conventions

**Settings are copied by hand.** The notebook has its own `SETTINGS` cell and does not import `settings.py`. Some scripts hard-code constants too, for example `HELD_OUT`, `LABELS` and `FIRST_YEAR` in `extract_entities.py`. If you change a value, update every copy together.

**The notebook is the reference implementation.**
- Core logic stays inline in the notebook so it can be read as a lesson.
- At the first freeze, the final functions are copied **unchanged** into `src/collapse_wild/`. Tests in `tests/collapse_wild/` must reproduce the notebook's Cornell numbers to the last digit, offline.
- Don't refactor `src/collapse_wild/` away from the notebook.

**Notebook outputs.** Clear them before committing (`notes/instr/02_cornell_analysis.md`). Outputs show titles, bylines and sentences from articles.

**Local runs only.** Models load offline from local files, and no model is trained. Keep pilots small, run GPU jobs one at a time, and save checkpoints in long jobs. Machine-specific paths and limits are in `CLAUDE.local.md`.

## Rules

**Article text stays local.**
- Never send article text to hosted APIs, hosted models or the HAIC cluster.
- Never train or fine-tune on it.
- Cornell, Dartmouth and Penn prohibit AI training, and Penn limits downloads to personal use.
- A hosted "frontier anchor" is allowed only as exploratory work, and only from prompts the authors write, with no archive text.

**No crawling without asking.**
- Without asking, run only `status`, `verify` and `--help` from `src.ingest.opinions`.
- Every other subcommand crawls or changes the archive, including `validate`. Ask first.
- Never override an access hold in `src/ingest/opinions/config/newspapers.yaml`.
- When more data is needed, end with a specific data request to the user.

**Freeze.** Two freezes, then one held-out run. Details are in `09_experiments.md`.
- **Timeline:**
  - Dec 23, 2026: first freeze (everything except novelty), with a dry run on pre-2022 held-out text
  - Dec 23 to 25: novelty is built on Cornell and committed on Dec 25, then tested on pre-2022 held-out labels and rewrites
  - Dec 27: second freeze, with a second dry run
  - Dec 27 to 29: the single held-out run. It first draws the post-2022 items of the novelty gate and pauses. Those items are labelled and committed with a checksum, and then the run resumes
- **Allowed before the run:**
  - all Cornell text
  - text from any campus published before 2022-11-30 (`RELEASE_DATE`)
  - held-out entity caches, which compute no outcome
- **Not allowed before the run:**
  - computing any outcome on held-out text dated after 2022-11-30
  - reading or hand-labelling that text before the second freeze
- Any change after a freeze is labelled exploratory and reported next to the frozen result.
- Update this section after the run.

**Writing (notes, proposals, docstrings, SVG labels).**
- Plain, connected English. No jargon, no staccato fragments, no chains of logical steps, no rare words.
- Never use em-dashes (U+2014). Leave em-dashes in article text and test fixtures unchanged.
- Score plans with `review_rubric.md`.
- Proposal numbers are permanent.
- Files in `notes/ideas/reviews/` with a date in their name keep their content. Fixing broken links is fine.
