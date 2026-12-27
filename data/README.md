# Local data

The data files in this directory stay on this machine and are ignored by Git. This guide is tracked. Article text, reconstructed notes, individual drafts and per-article outputs must remain local; see the repository [data rules](../CLAUDE.md#data).

| Location | Contents and use |
|---|---|
| `derived/study_q/` | Retrieval-Augmented Drafting inputs, individual drafts, run records and original aggregate results. The former Study Q name is retained because the frozen code uses it. |
| `derived/09_collapse_wild/` | Inputs and caches shared with the drafting study and its pilot, including name lists and article-processing records. |
| `derived/crowding_out/` | A retained input for an earlier drafting check; it is not a separate current project. |
| `corpus/news_2010_2026/` and `corpus/opinions_2010_2026/` | Newspaper snapshots and collection records. `current` links point to the snapshots used by the drafting experiment. |
| `corpus/news_ucr/`, `news_ucsd/`, `news_utaustin/` | Local collection progress databases and locks, not article snapshots. |
| `legacy_2023/` | Earlier opinion data associated with the embedding research. The rules for using these files are in [CLAUDE.md](../CLAUDE.md#rules). |

The corpus folders also hold older snapshots and staging records. Their presence does not make them validated study inputs. The [study lock](../plan/study_optimization/study_q_lock.json) records the snapshots used in the completed experiment. Do not change `current`, remove study inputs or overwrite saved results when checking reproduction; see [provenance](../studies/retrieval_augmented_drafting/provenance.md#reproduction-limits).

For a read-only collection overview, run `uv run python -m src.ingest.opinions status` from the repository root. The [collector guide](../src/ingest/opinions/README.md) explains the archive layout and commands.
