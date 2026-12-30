# Campus Discourse and Local Knowledge

This repository studies college newspapers to understand the ideas and local knowledge expressed in student writing.

## Studies

- **Campus discourse** examines topics, viewpoints, and the diversity of ideas in student newspapers. Explore the [2023 notebooks](notebooks/2023/), [2024 notebooks](notebooks/2024/), [archived analysis code](src/archive/), and [plot scripts](scripts/).
- **Local knowledge** examines how student newspapers discuss comparable issues, how often unusual contributions appear, and whether they recur in later writing. The analysis is exploratory.

## Setup

Install Python 3.11 or later and [uv](https://docs.astral.sh/uv/). From the repository root, install the dependencies and run the tests:

```sh
uv sync --frozen --group dev --group local-knowledge
uv run --frozen --group dev --group local-knowledge python -m pytest tests
```

The local knowledge notebook also requires private data and locally available model files. See the [data guide](data/README.md) for inputs and output locations.

## Data and collection

Keep newspaper text and unpublished per-article results out of Git. Research may use local or hosted models and compute where source permissions and service settings allow. See the [repository rules](CLAUDE.md#rules) and [collection guide](src/ingest/opinions/README.md).
