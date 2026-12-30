# College newspaper scrapers

Run the college's module from the repository root. Use its configured key,
such as `cornell`, `dartmouth`, `upenn`, or `utaustin`.

```sh
uv run python -m src.ingest.opinions.scrapers.cornell collect --start 2015 --end 2026
uv run python -m src.ingest.opinions.scrapers.cornell status
uv run python -m src.ingest.opinions.scrapers.cornell resume --retry-failed
uv run python -m src.ingest.opinions.scrapers.cornell --desk news collect --start 2015 --end 2026
```

Each college has a file under [scrapers](scrapers/). The publication's section
links and article selectors live in [newspapers.yaml](config/newspapers.yaml).
The scrapers share the fetcher, parser, and local queue. They follow linked
section pages, publisher sitemaps, and available WordPress feeds. Publisher
access settings, robots rules, and response delays apply to each request.

A new collect revisits discovery pages and retries failed URLs. Resume
continues the existing queue. Individual failed pages are retried when
appropriate and the scraper continues with other work. A publisher access
pause or unresolved failures after draining the queue are reported as an
unsuccessful exit. Use `--limit N` to cap queued attempts per college.

JavaScript-only archive pagination may need a publisher article inventory.
For example, Daily Bruin coverage depends on its available discovery links
or a supplied URL list. To supplement a crawl, pass `collect --url-file FILE`
with one publisher article URL per line. The scraper checks each page's desk
before saving it. An empty queue does not establish archive completeness.

## Parquet for the notebook

Each run writes the college's collected articles to
`data/corpus/opinions_2010_2026/parquet/<college>.parquet`. News uses the same
layout under `news_2010_2026`. A monthly count CSV is written beside each
Parquet file. SQLite holds the queue and saves articles during collection.
The notebook reads the Parquet files and monthly counts directly.

To prepare files from articles already in SQLite, run
`uv run python -m src.ingest.opinions export`. Use `--desk news` before
`export` for news. To collect multiple colleges with one command, use
`uv run python -m src.ingest.opinions collect --school cornell --school dartmouth`.
Handle article text according to the [repository rules](../../../CLAUDE.md#rules).
