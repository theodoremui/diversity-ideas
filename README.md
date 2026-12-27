# Diversity of Ideas Project
```
Author: Theodore Mui
Email: tedmui@stanford.edu
```
In this project, we use web scraping and natural language processing to measure the diversity of ideas in colleges. We want to determine whether there is a relationship between the diversity of ideas and the size or prestige of the college. We scrape the opinion section of college newspapers and use word vectors to calculate the similarity between words. 

## Research documentation

**Start with the [study map](STUDY_MAP.md).**

The project has two active parts: the original embedding study ([ICHMS paper](notes/reference/ICHMS2026_Paper.pdf)) and the [idea-diversity study](plan/idea_diversity/plan.md), which asks what the embedding score misses and whether topics, positions or reasons narrowed. Unrelated work is in the [archive](archive/README.md), and archive coverage reports are in [docs](docs/README.md).

## Opinion archive, 2010–2026

Use the [opinion collection CLI](src/ingest/opinions/README.md) for the historical refresh. It keeps article text in a separate private archive, checks publisher permissions and supports interrupted runs. The [coverage reports](docs/opinions/README.md) track all 16 newspapers and known gaps.

## Usage

Run these from the top level of the project. The collector resumes where it stopped, then `validate` publishes a checked snapshot and `backup` copies it to an external drive.

```sh
uv run python -m src.ingest.opinions status
uv run python -m src.ingest.opinions resume
uv run python -m src.ingest.opinions validate
uv run python -m src.ingest.opinions backup "/Volumes/Your Drive"
```

The 2023 per-campus scrapers that built the original Parquet files in `data/` are kept in [src/campus_discourse](src/campus_discourse/README.md).

## Development

Install the dependencies with [uv](https://docs.astral.sh/uv/) from the top level of the project, then run the tests.

```sh
uv sync --frozen --group dev
uv run python -m pytest tests
```
