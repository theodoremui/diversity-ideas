# Diversity of Ideas Project
```
Author: Theodore Mui
Email: tedmui@stanford.edu
```
In this project, we use web scraping and natural language processing to measure the diversity of ideas in colleges. We want to determine whether there is a relationship between the diversity of ideas and the size or prestige of the college. We scrape the opinion section of college newspapers and use word vectors to calculate the similarity between words. 

## Research documentation

**Start with the [study map](STUDY_MAP.md).** It shows which files belong to the current study and which are parked or archived.

The current paper's main study is [Study Q](plan/study_optimization/study_q_rules.md), a controlled drafting experiment on whether retrieved articles displace a writer's own local detail. The earlier [proposal 09](notes/ideas/09_collapse_wild/09_proposal.md) and its supporting records provide background; its novelty benchmark and held-out field test were dropped. Earlier proposals and notes are in [notes/archive](notes/archive/README.md). Archive coverage reports and research plans are in [docs](docs/README.md).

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
