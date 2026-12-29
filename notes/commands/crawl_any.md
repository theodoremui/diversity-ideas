# News crawl commands (any college)

This is a historical command reference. New crawls are run by the author; see
the [repository rules](../../CLAUDE.md#rules). Validate creates a snapshot and
changes `current`, so it is not a read-only check.

Replace `SCHOOL` with the paper's key, for example `dartmouth`. Run every
command from the repository root (`diversity-ideas`). All papers share one
archive, `data/corpus/news_2010_2026/`, which Git ignores.

You can run collectors for different papers at the same time, one terminal
each, as long as each command names its paper with `--school`. Each paper has
its own lock, so a second collector for the same paper is refused. Commands
that cover the whole archive (`resume` without `--school`, `inventory`,
`recover`, `catalog`) wait until no collector is running. `status` and `verify`
only read. `validate` can run during collection, but it publishes a snapshot
and changes `current`. Ctrl+C stops a crawl safely, and running the same command
again resumes from the saved queue.

Papers with opinion settings: brown, cornell, dartmouth, harvard, princeton,
stanford, swarthmore, ucdavis, ucr, ucsantacruz, ucsb, ucsd, uoregon, upenn,
utaustin, yale. Only those with a `news:` block can use the news desk.

## 1. Set up the paper (once per paper)

The paper needs a `news:` block in
`src/ingest/opinions/config/newspapers.yaml`. The scout writes one for you.
It reads the site's menu (SNworks papers) or its category list (WordPress and
SNO papers), sorts the sections with the rules in
`src/ingest/opinions/config/section_rules.py`, and finds three pilot articles
that pass the pilot's own checks. It takes about 10 to 20 requests and a few
minutes per paper, and stores nothing in the archive.

Look at the proposal first. This prints it and changes nothing:

```
uv run python -m src.ingest.opinions --desk news scout --school SCHOOL
```

Then add it to the file. Repeat `--school` to do several papers in turn:

```
uv run python -m src.ingest.opinions --desk news scout --school SCHOOL --write
```

Open the file and review the new block:

- Lines marked `# REVIEW` are sections no rule recognised. Uncomment each one
  to collect it, or move it to `excluded` with a reason.
- Check that `excluded` does not hold anything that is really news.
- A `# PILOT NEEDED` line means no story from that period passed. `--write`
  refuses such a block, so add a pilot by hand from the paper's site.

The scout skips papers that allow only an inventory or metadata (Brown,
Princeton, Harvard, Stanford) and stops at bot challenges (Yale, UCSB). Do
not scout a paper while it is being collected.

Check that the paper is now listed:

```
uv run python -c "from src.ingest.opinions.config.newspaper_sites import load_sites; print(sorted(load_sites('news')))"
```

## 2. Run the pilot and check it by hand

```
uv run python -m src.ingest.opinions --desk news --root data/corpus/news_2010_2026 pilot --school SCHOOL
```

`collect` refuses to start until the pilot passes. Compare the three pilot
records with the live pages: paragraphs, title, byline, date and labels.

## 3. Run the crawl

`caffeinate -i` keeps the Mac awake and is optional.

| Option | What it does |
|---|---|
| (none) | Normal pace: waits as long as the paper's robots.txt asks, and never less than 3 seconds |
| `--fast` | Ignores the robots.txt delay and sends 1 request per second |
| `--fast --rate 2` | Same, at up to 2 requests per second (the maximum) |

Fast mode still obeys a server's "slow down" replies and stops at block or
challenge pages. A paper that blocks the crawler is recorded as a gap, not
worked around.

1. Collect 2016 to 2026:

   ```
   caffeinate -i uv run python -m src.ingest.opinions --fast --rate 2 --desk news --root data/corpus/news_2010_2026 collect --school SCHOOL --start 2016 --end 2026
   ```

2. Once Pending shows 0, collect 2010 to 2015. This re-reads the listing
   pages but does not fetch articles it already has:

   ```
   caffeinate -i uv run python -m src.ingest.opinions --fast --rate 2 --desk news --root data/corpus/news_2010_2026 collect --school SCHOOL --start 2010 --end 2026
   ```

3. Validate, then verify. This exports every paper in the archive into one
   new snapshot:

   ```
   uv run python -m src.ingest.opinions --desk news --root data/corpus/news_2010_2026 validate
   uv run python -m src.ingest.opinions --desk news --root data/corpus/news_2010_2026 verify
   ```

## Run several papers at once

Each paper needs its own terminal and a passed pilot. Every command must name
its paper with `--school`. For example, for UCSD, UC Riverside, UT Austin and
Penn, run one line per terminal:

```
caffeinate -i uv run python -m src.ingest.opinions --fast --rate 2 --desk news --root data/corpus/news_2010_2026 collect --school ucsd --start 2016 --end 2026
caffeinate -i uv run python -m src.ingest.opinions --fast --rate 2 --desk news --root data/corpus/news_2010_2026 collect --school ucr --start 2016 --end 2026
caffeinate -i uv run python -m src.ingest.opinions --fast --rate 2 --desk news --root data/corpus/news_2010_2026 collect --school utaustin --start 2016 --end 2026
caffeinate -i uv run python -m src.ingest.opinions --fast --rate 2 --desk news --root data/corpus/news_2010_2026 collect --school upenn --start 2016 --end 2026
```

When a paper shows Pending 0, run its 2010 pass in the same terminal (the
same command with `--start 2010`). The papers finish at different times, so
each one moves on separately. After each paper finishes, run `validate` and
`verify` to make and check a snapshot. Validation changes `current`, even when
other crawls keep going.

To resume a stopped paper, run its `collect` command again. Running `resume`
without `--school` locks the whole archive and has to wait for every
collector to stop.

If something is refused:

| Message | Meaning |
|---|---|
| Another writer is already running for SCHOOL | That paper already has a collector. Use the one running. |
| A whole-archive command is running | A command that locks the whole folder is running, or a collector started before Dec 20, 2026, when the per-paper locks were added. Press Ctrl+C on it and start it again. |

Find running collectors with:

```
ps aux | grep src.ingest.opinions
```

## Keep opinion out of the news set

Papers often list an opinion piece under a news section or tag, for example
a column tagged "Elections". The extractor rejects such pages when it
finds the publisher's Opinion label (or Cornell's plural "Columns" category)
or a signed letter to the editor, and records them as excluded with the
reason. The UCSD Guardian's singular "Column" label marks news briefs and is
kept.

The same check also leaves out posts without writing: redirect stubs ("You
should be redirected"), short pages that hold only a video, gallery or form,
and short pages titled "Photos:", "Slideshow:", "Watch:", "Video Recap:",
"IMAGE:" or "LIVE COVERAGE:". A titled page with 100 words or more is kept,
because photo essays with long captions and real live blogs use the same
titles. Penn's Daily Penn email newsletters (Daybreak, the earlier
"newsletter" and Voices of Penn) are recorded as excluded rather than failed.

Articles saved before a rule change stay in the archive until you rescope
them. Rescoping reads only saved records, never the network, and logs each
change in the archive's notes. Earlier snapshots keep the original records.
See what would change first, then apply it and make a new snapshot:

```
uv run python -m src.ingest.opinions --desk news --root data/corpus/news_2010_2026 rescope --dry-run
uv run python -m src.ingest.opinions --desk news --root data/corpus/news_2010_2026 rescope
uv run python -m src.ingest.opinions --desk news --root data/corpus/news_2010_2026 validate
uv run python -m src.ingest.opinions --desk news --root data/corpus/news_2010_2026 verify
```

Add `--school SCHOOL` to rescope one paper while collectors for other papers
keep running.

## Retry a paused paper

A collector stops by itself after 8 failed requests in a row, for example
HTTP 500 server errors, and records "paused after repeated failures". The
other collectors keep going. When it stops, the last line shows the outcome
of its requests, for example `ucr  8 requests {'queued': 6, 'failed': 2}`.
"queued" means an error the crawler planned to try again, and "failed" means
it gave up on that page.

The crawler tries pages it has not tried yet before it retries failed ones,
so a single broken page cannot pause the paper while the rest of its queue
waits. (Collectors started before Dec 20, 2026 lack this ordering.)

To continue, work in two steps at normal speed (without `--fast`):

1. Rerun the paper as it is. Failed pages stay failed, so the collector goes
   straight to the pages it has not tried:

   ```
   caffeinate -i uv run python -m src.ingest.opinions --desk news --root data/corpus/news_2010_2026 collect --school SCHOOL --start 2016 --end 2026
   ```

2. Once that finishes, add `--retry-failed` to put the failed pages back in
   the queue for another try:

   ```
   caffeinate -i uv run python -m src.ingest.opinions --desk news --root data/corpus/news_2010_2026 collect --school SCHOOL --start 2016 --end 2026 --retry-failed
   ```

If untried pages also return server errors, the paper's site is having
trouble. Stop and try another day. If only a few pages keep failing, note
them as a gap.

To see which pages failed and why:

```
uv run python -c "
import sqlite3
db = sqlite3.connect('file:data/corpus/news_2010_2026/progress.sqlite?mode=ro', uri=True)
for row in db.execute(\"select status, attempts, reason, url from urls where school='SCHOOL' and status in ('failed','queued') order by attempts desc limit 20\"): print(*row)
"
```

Options go in two places. `--root`, `--desk`, `--fast` and `--rate` come
before the action name (`collect`, `pilot`, `status` and so on). `--school`,
`--start`, `--end` and `--retry-failed` come after it. Putting one in the wrong
place gives "unrecognized arguments".

## Expected time

Each article or listing page is one request. In fast mode a request takes
about 1.2 seconds on Cornell's site, so roughly 3,000 requests an hour. A
paper's total depends on its number of news articles plus listing pages (20
links per page on SNworks sites). Cornell's 2016 to 2026 run was about 9,000
requests, or about 3 hours.

## Check progress

The crawl's terminal prints a line about every 100 requests. For overall
progress, run this in a second terminal (read-only, safe during a crawl):

```
uv run python -m src.ingest.opinions --desk news --root data/corpus/news_2010_2026 status
```

| Column | Meaning |
|---|---|
| Accepted | Articles saved so far, across all runs |
| Pending | Items still in the queue. The crawl is done at 0. |
| Failed | Pages that loaded without a usable article body, or kept erroring |
| Excluded | Items skipped on purpose (outside the date range, galleries, videos) |
| Listings | Section listing pages read |

The last line shows free disk space and the time of the last save. If that
time stops moving while a crawl should be running, it has stalled.

Refresh once a minute (Ctrl+C stops the loop, not the crawl):

```
while true; do clear; uv run python -m src.ingest.opinions --desk news --root data/corpus/news_2010_2026 status; sleep 60; done
```

Articles saved per paper and year:

```
uv run python -c "
from pathlib import Path
from src.ingest.opinions.storage.progress_store import Store
with Store(Path('data/corpus/news_2010_2026'), read_only=True) as s:
    for row in s.db.execute('select school, year, count(*) from articles group by 1, 2 order by 1, 2'): print(*row)
"
```

## Known limits

- Yale is paused in the opinion archive after a bot challenge; news will
  likely meet the same block.
- Penn limits downloads to personal use. Cornell, Dartmouth and Penn prohibit
  AI training on their text.
- Papers whose opinion settings allow only metadata or an inventory keep that
  limit for news.
- Article text stays on this machine. Do not send it to outside APIs or models.
