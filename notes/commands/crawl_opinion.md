# Opinion crawl commands (any college)

Run commands from the repository root. Replace `SCHOOL` with a configured key,
for example `cornell`, `dartmouth`, `upenn`, or `utaustin`.

## Run the crawl

```sh
caffeinate -i uv run python -m src.ingest.opinions.scrapers.SCHOOL collect
```

`caffeinate -i` is optional. Articles are saved locally as they arrive. Use the shared collector command with repeated `--school` flags
to collect several newspapers in parallel. Each publisher has its own pace
and access rules. The default covers 1700 through the current
year; add `--start` and `--end` to limit the years.

## Check or resume

```sh
uv run python -m src.ingest.opinions.scrapers.SCHOOL status
uv run python -m src.ingest.opinions.scrapers.SCHOOL resume
uv run python -m src.ingest.opinions.scrapers.SCHOOL resume --retry-failed
```

Pending means requests still in the queue. Failed means requests that could
not be collected. An empty queue does not prove every article was found.
Another `collect` revisits archive pages and retries failed requests.

## Use the articles

The live opinion database is `data/corpus/opinions_2010_2026/progress.sqlite`.
To refresh the Parquet files for analysis:

```sh
uv run python -m src.ingest.opinions export
```

Each crawl writes one Parquet file per college beside its monthly counts in
the desk's `parquet/` folder. The Cornell notebook loads these files directly. For the news desk, see
[the news guide](crawl_news.md). Article text stays local.
