# Cornell news crawl commands

This is a historical command record. New crawls are run by the author; see the [repository rules](../../CLAUDE.md#rules).

Run every command from the repository root (`diversity-ideas`). The archive
lives in `data/corpus/news_2010_2026/`, which Git ignores.

Run only one collector at a time on this folder. Ctrl+C stops a crawl safely,
and running the same command again resumes from the saved queue.

## Run the crawl

`caffeinate -i` keeps the Mac awake and is optional.

### Speed options

| Option | What it does |
|---|---|
| (none) | Normal pace: waits as long as the paper's robots.txt asks, 10 seconds for Cornell, and never less than 3 |
| `--fast` | Ignores the robots.txt delay and sends 1 request per second |
| `--fast --rate 2` | Same, at up to 2 requests per second (the maximum) |

In fast mode the wait is counted from when each request is sent, so the time
spent receiving and saving a page overlaps it. Requests still go one at a
time, so once the gap is shorter than the server's response time (about 1 to
1.2 seconds for Cornell), the server sets the pace and `--rate 2` adds little.
Fast mode still obeys a server's "slow down" replies and stops at block pages.

### Expected times

Each article or listing page is one request.

| Pace | Time per request | Rest of Cornell (4,203 pending) | A whole Cornell-sized news section (about 9,000 requests) |
|---|---|---|---|
| Normal | about 11 seconds | about 13 hours | about 28 hours |
| `--fast` (or `--rate 2`) | about 1.2 seconds | about 1.5 hours | about 3 hours |

"A whole Cornell-sized news section" means crawling 2016 to 2026 from scratch:
about 8,557 articles plus 504 listing pages. It is a guide for other papers;
their totals depend on how many articles they have.

### Steps

1. Collect 2016 to 2026 (about 1.5 hours from 4,203 pending):

   ```
   caffeinate -i uv run python -m src.ingest.opinions --fast --rate 2 --desk news --root data/corpus/news_2010_2026 collect --school cornell --start 2016 --end 2026
   ```

2. Once Pending shows 0, collect 2010 to 2015:

   ```
   caffeinate -i uv run python -m src.ingest.opinions --fast --rate 2 --desk news --root data/corpus/news_2010_2026 collect --school cornell --start 2010 --end 2026
   ```

   Few news articles are expected for 2010 to 2015, because the paper's older
   posts are mostly not labelled as news.

3. Validate, then verify:

   ```
   uv run python -m src.ingest.opinions --desk news --root data/corpus/news_2010_2026 validate
   uv run python -m src.ingest.opinions --desk news --root data/corpus/news_2010_2026 verify
   ```

## Check progress

The crawl's own terminal prints a line about every 100 requests, for example
`cornell 600 requests {'accepted': 600}`. That count starts over with each run.

For overall progress, run this in a second terminal. It only reads the
archive, so it is safe while the crawl runs:

```
uv run python -m src.ingest.opinions --desk news --root data/corpus/news_2010_2026 status
```

| Column | Meaning |
|---|---|
| Accepted | Articles saved so far, across all runs |
| Pending | Articles still in the queue. The crawl is done at 0. |
| Failed | Should stay at 0 |
| Excluded | Items skipped on purpose, mostly galleries and other non-text pages |
| Listings | Section listing pages read |

The last line shows free disk space and the time of the last save. If that
time stops moving while the crawl should be running, it has stalled.

To refresh the status once a minute (Ctrl+C stops the loop, not the crawl):

```
while true; do clear; uv run python -m src.ingest.opinions --desk news --root data/corpus/news_2010_2026 status; sleep 60; done
```

The crawl log from earlier background runs is
`data/corpus/news_2010_2026/logs/cornell/collect_2016_2026.log`.
