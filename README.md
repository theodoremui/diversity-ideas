# Diversity Colleges Project
```
Author: Theodore Mui
Email: theodoremui@gmail.com
```
We are glad that you are here!


In this project, we use web scraping and natural language processing to measure the diversity of ideas in colleges. We want to determine whether there is a relationship between the diversity of ideas and the size or prestige of the college. We scrape the opinion section of college newspapers and use word vectors to calculate the similarity between words. 

## Research documentation

The proposal under active development, [proposal 09, Knowledge Collapse in the Wild](notes/ideas/09_collapse_wild/09_collapse_wild.md), is in [notes/ideas](notes/ideas/README.md) with its companion proposal and supporting records. Earlier proposals and notes are in [notes/archive](notes/archive/README.md). Archive coverage reports and research plans are in [docs](docs/README.md).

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

The 2023 per-campus scrapers that built the original Parquet files in `data/` are kept in [src/archive](src/archive/README.md).

## Development

Install the dependencies with [uv](https://docs.astral.sh/uv/) from the top level of the project, then run the tests.

```sh
uv sync --frozen --group dev
uv run python -m pytest tests
```
