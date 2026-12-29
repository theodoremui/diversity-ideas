# Local data

Data files in this directory stay on this machine and are ignored by Git. Article text and per-article results must remain local; see the [data rules](../CLAUDE.md#data).

| Location | Contents and use |
|---|---|
| `corpus/news_2010_2026/` and `corpus/opinions_2010_2026/` | Private newspaper snapshots and collection records. The local-knowledge notebook selects specific historical snapshots rather than the `current` links. |
| `legacy_2023/` | Earlier opinion data used by the campus study and the Cornell notebook's paired extraction comparison. |
| `derived/local_knowledge/cornell_dev/` | Default output and caches for new Cornell notebook runs. |
| `derived/09_collapse_wild/cornell_dev/` | Existing historical Cornell outputs and caches, preserved separately. |
| `preserved/retrieval-study-workspace/` | Previously ignored files from the removed drafting-study `plan/` and study folders, preserved locally with their internal paths. |

Other local data and older snapshots are preserved but are not tracked in Git. Do not change `current`, remove inputs, or overwrite historical results while checking reproduction. See [local-knowledge provenance](../studies/local_knowledge/provenance.md) and the [collector guide](../src/ingest/opinions/README.md).
