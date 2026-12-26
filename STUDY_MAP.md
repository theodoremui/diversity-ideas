# Study map

*Which files belong to the current study, and which do not. Written December 25, 2026. Nothing was moved to make this map: the freeze and study Q's lock depend on file paths, so moves wait until after submission.*

**If you only open five things:**

1. [What to do next](notes/ideas/09_collapse_wild/09_analysis_tasks.md)
2. [Study Q's fixed rules](plan/study_optimization/study_q_rules.md)
3. [The earlier proposal 09](notes/ideas/09_collapse_wild/09_proposal.md), for background
4. [What the evidence shows so far](notes/ideas/09_collapse_wild/09_evidence.md)
5. [The paper draft](notes/ideas/09_collapse_wild/paper/paper_draft_1.md), written before Q became the main study

## Current: the ACL 2027 paper

| Part | Documents | Code | Data (stays on this machine) |
|---|---|---|---|
| **Study Q**, the main experiment | [plan/study_optimization](plan/study_optimization/) | `study_q.py`, `study_q_power.py` and `test_study_q.py` in the same folder | `data/derived/study_q/` |
| **Proposal 09**, earlier plans and supporting work | [notes/ideas/09_collapse_wild](notes/ideas/09_collapse_wild/) | [src/retrieval_effects](src/retrieval_effects/), [scripts/09_collapse_wild](scripts/09_collapse_wild/), [tests/collapse_wild](tests/collapse_wild/), [notebooks/retrieval_effects](notebooks/retrieval_effects/) | `data/derived/09_collapse_wild/` |

**Do not move or rename these folders before submission.** Most of proposal 09's code is recorded by path and hash at the first freeze.

## Supporting: used by the current study, but not a study

| Folder | What it is |
|---|---|
| [src/ingest/opinions](src/ingest/opinions/), [tests/ingest](tests/ingest/) | The article collector and its tests |
| `data/corpus/`, `data/legacy_2023/` | The article archives |
| [docs/opinions](docs/opinions/) | Archive coverage reports |
| [notes/instr](notes/instr/), [notes/commands](notes/commands/) | Your task instructions and crawl commands |
| [notes/ideas/reviews](notes/ideas/reviews/) | Dated reviews and the scoring rubric |

## Background: how study Q was chosen

Finished. Keep these, because Q's plan and scripts refer to them.

| File or folder | What it is |
|---|---|
| [plan/acl_direction_review.md](plan/acl_direction_review.md) | The comparison of possible leads. Its note naming crowding out as the next step is out of date |
| [plan/claude](plan/claude/) | The plan that proposed Q, with its checks. `crowding_out/` inside it is parked |
| [plan/study_q](plan/study_q/) | Precision and review checks for Q. **Q's own code is not here**, it is in `plan/study_optimization/` |

## Parked: ideas for a later paper

| Idea | Where |
|---|---|
| Crowding out | [plan/crowding_out](plan/crowding_out/), and a second version in [plan/claude/crowding_out](plan/claude/crowding_out/) |
| Which test sets flatter a repetition detector | [plan/codex](plan/codex/) |
| Have columnists stopped answering objections? | [plan/counterargument_pilot.md](plan/counterargument_pilot.md), `plan/check_counterargument.py` |
| Proposal 08, what models edit out | [notes/ideas/08_edited_out](notes/ideas/08_edited_out/) |

## Archived: do not use for the current paper

| Folder or file | What it was |
|---|---|
| [src/campus_discourse](src/campus_discourse/), [notebooks/campus_discourse](notebooks/campus_discourse/), [notes/archive](notes/archive/) | The 2023 and 2024 work, and proposals 01 to 07 |
| [src/fact_shift](src/fact_shift/), [notebooks/fact_shift](notebooks/fact_shift/), [scripts/experiment_1](scripts/experiment_1/), [tests/fact_shift](tests/fact_shift/) | Code for proposal 03 |
| `scripts/proposal03_computational_power.py`, `scripts/generate_cynicism_prevalence_graph.py` | One-off scripts for proposal 03 and the cynicism study |
| [src/util](src/util/), [config](config/) | Helpers and settings for the 2023 scrapers |
| [docs/plans](docs/plans/) | An earlier embedding proposal |
| [publications/2024](publications/2024/) | The 2024 paper |

## After submission

These moves would make the folders match this map. Do them in one commit, fix the links and run the tests.

| Move | To |
|---|---|
| `src/fact_shift`, `src/util` | `src/campus_discourse/` |
| `notebooks/fact_shift` | `notebooks/campus_discourse/` |
| `scripts/experiment_1` and the two one-off scripts | `scripts/archive/` |
| `tests/fact_shift` | `tests/archive/` |
| `config` | `src/campus_discourse/config/` |
| `docs/plans` | `notes/archive/` |
| Parked ideas in `plan/` | `plan/parked/` |

The archived `fact_shift` code imports itself by its current path, so those imports need changing in the same commit.
