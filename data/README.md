# Local data

Data in this directory stays on this machine and is ignored by Git. Article text
and per-article results must remain local; see the [data rules](../CLAUDE.md#data).

| Location | Contents |
|---|---|
| `corpus/news_2010_2026/` and `corpus/opinions_2010_2026/` | Live article databases plus `parquet/<school>.parquet` and `parquet/<school>.monthly.csv` for analysis. The databases can hold articles outside the years in their folder names. |
| `legacy_2023/opinion/` | Earlier opinion files, retained for the Cornell notebook's comparison. |
| `derived/local_knowledge/cornell_dev/` | Outputs and caches for current Cornell notebook runs. |

See the [Cornell notebook](../notebooks/local_knowledge/01_cornell_development.ipynb)
and the [collector guide](../src/ingest/opinions/README.md).
