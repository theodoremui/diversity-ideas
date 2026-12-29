# Campus Discourse and Local Knowledge

This repository contains two related research projects on college newspapers:

- [Campus discourse](studies/campus_discourse/README.md): the earlier embedding, topic and polarity analyses.
- [Local knowledge](studies/local_knowledge/README.md): a Cornell development notebook for measuring references to local people, places, organizations and events.

The [study map](STUDY_MAP.md) points to notebooks, code and supporting materials. Newspaper text and per-article results stay in the Git-ignored `data/` directory; see the [data guide](data/README.md).

## Development

Run from the repository root. The existing `collapse-wild` dependency group includes the packages needed by the Cornell notebook; its name is retained in the lock file.

```sh
uv sync --frozen --group dev --group collapse-wild
uv run --frozen --group dev --group collapse-wild python -m pytest tests
```

The [collector guide](src/ingest/opinions/README.md) describes the local newspaper archive. Do not crawl or change snapshots without the author's authorization.
