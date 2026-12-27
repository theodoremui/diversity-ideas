# Retrieval-Augmented Drafting: frozen code and records

This is the original code and record for [Retrieval-Augmented Drafting](../../studies/retrieval_augmented_drafting/README.md), formerly Study Q. The files were returned to their original paths on December 27, 2026, so the frozen code can find its tagged files and shared imports. The project home links to these files using clearer names.

| File | Purpose |
|---|---|
| [study_q_rules.md](study_q_rules.md) | Frozen core design and decision rules |
| [study_q.py](study_q.py) | Sampling, drafting and scoring code |
| [study_q_lock.json](study_q_lock.json) | Input identifiers and file hashes |
| [test_study_q.py](test_study_q.py) | Offline core tests using invented text |
| [study_q_followups_rules.md](study_q_followups_rules.md) and [study_q_followups.py](study_q_followups.py) | Planned follow-ups, separate from the completed core |

The model-independent tutorial is [notebook.ipynb](../../studies/retrieval_augmented_drafting/notebook.ipynb). [review_brief.md](review_brief.md), [study_optimization.md](study_optimization.md), and [study_q_expansion.md](study_q_expansion.md) are historical proposals based on pilot work. Their estimates and proposed next steps are not the 300-column core result. The [plan index](../README.md) distinguishes them from the completed study.

The repaired statement-scorer output and word ledger are kept once with the other [pilot results](../../studies/retrieval_augmented_drafting/history/pilot_results/).

The original code imports [rewrite_columns.py](../../scripts/09_collapse_wild/rewrite_columns.py), [score_rewrites.py](../../scripts/09_collapse_wild/score_rewrites.py) and modules in [src/retrieval_effects](../../src/retrieval_effects/README.md), through the compatibility package in `src/collapse_wild/`. The [entity-extraction, name-list and labeling scripts](../../scripts/09_collapse_wild/) are also kept for input preparation. The [provenance page](../../studies/retrieval_augmented_drafting/provenance.md#reproduction-limits) describes the remaining input and environment requirements. Do not overwrite saved results when testing reproduction.
