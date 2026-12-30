# CLAUDE.md

This repository studies campus discourse and local knowledge in student newspapers. Start with [README.md](README.md), the [Cornell development notebook](notebooks/local_knowledge/01_cornell_development.ipynb), and the [data guide](data/README.md).

## Rules

- **Choose methods and tools for the research question.** Use local or hosted tools as appropriate. Record the data versions, methods, tool versions or identifiers, and settings needed to reproduce reported results.
- **Honor source permissions and protect research data.** Obtain any required permission before using or sharing data. When using a third party, share only what the task needs and meet applicable retention and reuse requirements. Keep credentials, raw corpora, and unpublished individual-level results out of version control, including generated outputs.
- **Respect collection controls.** Follow source access rules, rate limits, and documented holds. Stop on access blocks.
- **Report what the evidence supports.** Report findings about students in aggregate. Avoid unsupported claims about individuals and make causal claims only when the design supports them.

## Project reference

The Cornell development notebook is exploratory. Collection settings and access holds are recorded in [newspapers.yaml](src/ingest/opinions/config/newspapers.yaml).

### Recorded publisher restrictions

Earlier project records flag AI-training restrictions for Cornell, Dartmouth, and Penn and a personal-use download limit for Penn. Dartmouth and Penn permission requests were pending when last recorded. Confirm the current status before uses that require permission. If a publisher declines, remove the affected material and recompute affected results as required by the project's commitments.

## Working with the data

The live `progress.sqlite` databases hold collected articles. Use `status` to inspect progress and `export` to refresh Parquet from SQLite. Check extraction status, review flags, and archive coverage before analyzing the exports. See the [collector guide](src/ingest/opinions/README.md) for collection commands.

From the repository root:

```sh
uv sync --frozen --group dev --group local-knowledge
uv run --frozen --group dev --group local-knowledge python -m pytest tests
```
