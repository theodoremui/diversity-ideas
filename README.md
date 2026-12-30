# Campus Discourse and Local Knowledge

This repository studies college newspapers to understand the ideas and local knowledge expressed in student writing.

## Studies

- **Campus discourse** examines topics, viewpoints, and the diversity of ideas in student newspapers. Explore the [2023 notebooks](notebooks/2023/), [2024 notebooks](notebooks/2024/), [archived analysis code](src/archive/), and [plot scripts](scripts/).
- **Local knowledge** explores how often Cornell newspaper articles refer to local people, places, organizations, and events. Start with the [Cornell development notebook](notebooks/local_knowledge/01_cornell_development.ipynb). Its results are exploratory and do not establish an effect of AI.

## Setup

Install Python 3.11 or later and [uv](https://docs.astral.sh/uv/). From the repository root, install the dependencies and run the tests:

```sh
uv sync --frozen --group dev --group local-knowledge
uv run --frozen --group dev --group local-knowledge python -m pytest tests
```

The local knowledge notebook also requires private data and locally available model files. See the [data guide](data/README.md) for inputs and output locations.

## Data and collection

Newspaper text and per-article results stay on this machine and are excluded from Git. Do not send article text to hosted services or use it to train models. See the [repository rules](CLAUDE.md#rules) and [collection guide](src/ingest/opinions/README.md). Article collection settings and access limits are described in the collector guide.
