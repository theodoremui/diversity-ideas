# Study map

The repository has two research projects: **Retrieval-Augmented Drafting** and the earlier embedding study. The drafting experiment, previously called Study Q, is exploratory.

| What you want | Where to go |
|---|---|
| The question, result and limits | [Retrieval-Augmented Drafting](studies/retrieval_augmented_drafting/README.md) |
| How the data, prompts and measures were constructed | [Methods](studies/retrieval_augmented_drafting/methods.md) |
| The evidence trail and how to interpret the saved output | [Provenance](studies/retrieval_augmented_drafting/provenance.md) |
| Drafting experiment and frozen rules | [Experiment](studies/retrieval_augmented_drafting/experiment.py), [protocol](studies/retrieval_augmented_drafting/protocol.md), [code and tests](plan/study_optimization/README.md) |
| Study plans and earlier checks | [Plan index](plan/README.md) |
| Shared analysis modules | [Code guide](src/retrieval_effects/README.md) |
| Local data and preserved inputs | [Data guide](data/README.md) |
| Drafting notebook | [From-scratch tutorial](studies/retrieval_augmented_drafting/notebook.ipynb) and [earlier notebooks](notebooks/retrieval_effects/archive/) |
| Drafting pilots and unfinished follow-ups | [Earlier work and status](studies/retrieval_augmented_drafting/history/09_collapse_wild/09_analysis_tasks.md) and [follow-up rules](plan/study_optimization/study_q_followups_rules.md) |
| Earlier embedding study | [Study overview](studies/embedding_analysis/README.md), [ICHMS paper](notes/reference/ICHMS2026_Paper.pdf), [notebooks](notebooks/campus_discourse/), [code](src/campus_discourse/) |
| Newspaper collection and coverage | [Collector](src/ingest/opinions/README.md), [coverage reports](docs/opinions/README.md), [article loader](src/archive_corpus.py) |
| Research permissions and collection instructions | [Permission requests](notes/permission_requests.md), [instructions](notes/instr/README.md), [commands](notes/commands/) |

Article text, reconstructed notes and individual drafts are local in `data/` and ignored by Git. The drafting experiment's frozen files retain the paths recorded by their tags; see [provenance](studies/retrieval_augmented_drafting/provenance.md) before attempting to reproduce it.
