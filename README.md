# Campus Discourse and Local Knowledge

This repository contains two related research projects on college newspapers:

- [Campus discourse](notebooks/campus_discourse/): the earlier embedding, topic and polarity analyses, with supporting [code](src/campus_discourse/).
- [Local knowledge](notebooks/local_knowledge/01_cornell_development.ipynb): a Cornell development notebook for measuring references to local people, places, organizations and events.

Some historical campus discourse notebooks and scripts depend on the removed `src/util` helpers and are not self-contained.

Newspaper text and per-article results stay in the Git-ignored `data/` directory; see the [data guide](data/README.md).

## Development

Run from the repository root. The `local-knowledge` dependency group includes the packages needed by the Cornell notebook.

```sh
uv sync --frozen --group dev --group local-knowledge
uv run --frozen --group dev --group local-knowledge python -m pytest tests
```

The [collector guide](src/ingest/opinions/README.md) describes the local newspaper archive; [coverage reports](docs/opinions/README.md) document its limits. Do not crawl or change snapshots without the author's authorization.
