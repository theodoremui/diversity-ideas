# Shared analysis code

These modules support [Retrieval-Augmented Drafting](../../studies/retrieval_augmented_drafting/README.md) and the pilot that preceded it. The implementation lives here; the study's `support/` directory links here too.

| Module | Purpose |
|---|---|
| `article_cleaning.py` | Clean article text and standardize writer identifiers. |
| `archive_corpus.py`, `archive_coverage.py` | Locate corpus snapshots and assess coverage. |
| `local_grounding.py`, `entity_novelty.py` | Identify local references and evaluate name novelty. |
| `campus_pipeline.py`, `study_settings.py` | Shared data preparation and study settings. |
| `rewording_checks.py` | Checks for changes under rewording. |
| `ai_exposure.py`, `field_study_designs.py`, `claim_decisions.py` | Earlier field-study exposure, analysis designs and decision rules. |
| `topic_reweighting.py`, `writer_cohorts.py` | Earlier topic and writer-cohort analyses. |

The `src/collapse_wild/` package preserves the import paths used by the frozen experiment. It searches this directory for the implementation, while its `legacy_imports/` files preserve the original short module names. Within each package, a legacy import resolves to the same module object as its descriptive name. The frozen experiment and its borrowed drafting functions retain their original imports so their recorded hashes remain valid.

The earlier field-study freeze manifest records the old file paths and source hashes. To inspect that historical tree exactly, use the associated Git tag; a manifest check against this reorganized tree will not match it.
