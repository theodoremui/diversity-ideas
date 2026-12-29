# Provenance and reproduction

The [notebook](../../notebooks/local_knowledge/01_cornell_development.ipynb) was introduced in commit `0459b78` as `notebooks/collapse_wild/01_cornell_development.ipynb` and later moved through the retrieval-effects archive. Its original notebook content remains available in Git history. The reorganization changes its title and setup paths; the analysis cells and historical narrative are retained.

The original notebook reports the following local snapshots for its development results:

| Desk | Snapshot ID |
|---|---|
| Cornell and other-campus news | `bbcbc9800b83d47382e5facc63574a10da6fca90749f4ca27c07747b56ec7486` |
| Cornell and other-campus opinion | `b0fdb7a496654cf8b490f8a0258e16851c7a5ce2595824b2e3ace59682b01b4c` |

The notebook now points directly to those snapshot directories beneath `data/corpus/`, rather than the potentially changing `current` links. It also reads `data/legacy_2023/opinion/cornell-opinion.parquet`. These inputs are private and are not included in Git. Their presence and IDs alone do not establish that a rerun reproduces the historical result.

New runs write to `data/derived/local_knowledge/cornell_dev/`; the earlier `data/derived/09_collapse_wild/cornell_dev/` files are left in place. Do not copy or reuse caches without checking their input, model and settings provenance. The notebook uses local spaCy, GLiNER and sentence-transformer models and sets Hugging Face offline mode. The existing `collapse-wild` and `dev` dependency groups supply its packages, but the model files must already be available locally. A full run is resource-intensive and requires the appropriate article permissions.

The original study records at commit `0459b78` contain context beyond this notebook and use different versions of the measure. Consult them as historical material, not as proof that the notebook's sentence-share score was validated or preregistered. The notebook's closing results are a record of the earlier run, not results of the reorganization.
