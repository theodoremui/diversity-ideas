# Provenance and results

## Which result is this?

This page describes the **300-column core experiment**, not the earlier pilot of saved drafts from 150 columns. The rules were fixed under Git tag `study-q-rules-2026-12-v2` before drafting. The [work record](history/09_collapse_wild/09_analysis_tasks.md) states that all 2,700 drafts were completed on December 26, 2026 and scored under those rules. The main test passed; the related-versus-unrelated comparison also met its locked criterion.

| Record | Location |
|---|---|
| Rules and tests | [Frozen rules](protocol.md), [test code](../../plan/study_optimization/test_study_q.py) |
| Original scoring and sampling code | [Experiment](experiment.py) |
| Tutorial | [Notebook](notebook.ipynb), with invented data |
| Input snapshot identifiers and file hashes | [Study lock](../../plan/study_optimization/study_q_lock.json) |
| Completed run and subsequent status | [Work record](history/09_collapse_wild/09_analysis_tasks.md) |
| Earlier pilot outputs | [Pilot results](history/pilot_results/) |
| Portable aggregate extract | [results.json](results.json), containing only overall, model and campus aggregates |
| Original local aggregate output | `data/derived/study_q/results.json` |
| Individual notes and drafts | `data/derived/study_q/`, local and Git-ignored |

The portable extract was copied from the original local aggregate output. Its recorded source SHA-256 is `0fff97fd6e287c266855f9048ab9005d2f3a8e18f114194388e374a850986388`. The [lock](../../plan/study_optimization/study_q_lock.json) records the opinion and news snapshot identifiers and hashes of the selected-column file and locked code. A hash identifies an input or file; it does not by itself reproduce the experiment.

For each estimate in the portable extract, `interval_95` gives the 2.5th and 97.5th percentiles of the column bootstrap. Values for name retention and differences are percentages or percentage points; density values are ratios. The original output also contains 90% intervals and additional descriptive results.

To redraw the overview figure from the portable extract, run `python3 studies/retrieval_augmented_drafting/make_figure.py` from the repository root. It reads no article text and does not rescore the experiment.

## Model results

Differences in retention are in percentage points. The first column compares related passages with notes alone; the second compares related with matched unrelated passages. These model-specific results are descriptive, with 95% column-bootstrap intervals.

| Model | Related minus notes only | Related minus unrelated |
|---|---:|---:|
| Qwen3 4B | -2.5 (-5.5 to +0.5) | -4.5 (-7.4 to -1.6) |
| Qwen3 8B | -8.1 (-11.3 to -4.8) | -4.5 (-8.1 to -0.8) |
| Gemma 3 4B | -8.3 (-11.3 to -5.2) | -1.2 (-4.5 to +2.1) |

The pooled comparisons give the models equal weight. The model rows reuse the same columns; they are not independent experiments. Campus-level estimates are also in the [aggregate extract](results.json).

## Reproduction limits

The frozen files were moved into `archive/` after the run and restored to their original paths on December 27. A separate checkout of `study-q-rules-2026-12-v2` can reproduce the historical tree, but a tag alone does not provide the pinned snapshots, local derived inputs, models or compatible environment. Reproduction remains subject to the data-use rules. The original scorer writes to the local output directory, so preserve the saved output when checking or reproducing it.

The article text, names tied to individual columns and generated drafts stay local. The portable extract and figure contain only aggregates; no individual article or writer scores are published here.

## File locations

The project home is the normal entry point. Its `experiment.py` and `protocol.md` are symbolic links to the frozen files in `plan/study_optimization/`. The frozen code checks that exact path against the original Git tag, so the originals have not been renamed. `support/` links to `src/retrieval_effects/`, the shared implementation used by the experiment through the `src/collapse_wild/` compatibility package. Its descriptive module names and the legacy imports needed by the frozen code are explained in the [code guide](../../src/retrieval_effects/README.md). It also contains utilities from the earlier research that produced the experiment; it is not a second project. The notebook lives here, with a compatibility link at its former path in `notebooks/retrieval_effects/`.
