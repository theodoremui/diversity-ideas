# Local data

Data files in this directory stay on this machine and are ignored by Git. Article text and per-article results must remain local; see the [data rules](../CLAUDE.md#data).

| Location | Contents and use |
|---|---|
| `corpus/news_2010_2026/` and `corpus/opinions_2010_2026/` | Private newspaper snapshots and collection records. The local-knowledge notebook selects specific historical snapshots rather than the `current` links. |
| `legacy_2023/` | Earlier opinion data used by the campus study and the Cornell notebook's paired extraction comparison. |
| `derived/local_knowledge/cornell_dev/` | Default output and caches for new Cornell notebook runs. |
| `derived/local_knowledge/historical/` | Historical results and caches from the earlier collapse-wild work, including Cornell development outputs in `cornell_dev/`. Files may record their original paths. |

The local-knowledge notebook originated in the earlier collapse-wild study. Its historical Cornell results use news snapshot `bbcbc9800b83d47382e5facc63574a10da6fca90749f4ca27c07747b56ec7486` and opinion snapshot `b0fdb7a496654cf8b490f8a0258e16851c7a5ce2595824b2e3ace59682b01b4c`. Historical caches should not be reused without checking their input, model, and settings provenance.

Other local data and older snapshots are preserved but are not tracked in Git. Do not change `current`, remove inputs, or overwrite historical results while checking reproduction. See the [local-knowledge notebook](../notebooks/local_knowledge/01_cornell_development.ipynb) and the [collector guide](../src/ingest/opinions/README.md).
