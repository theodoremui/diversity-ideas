# Campus opinion archive

Run from the repository root. All private output lives in the ignored directory
`data/corpus/opinions_2010_2026/`. The collector leaves the original Parquets and LFS
pointers in place. It uses direct HTTP, deterministic parsers
and local tools. No API key, paid service or model is needed.
Keep the files private. Check `publisher_notices` in the snapshot manifest
before any reuse. Cornell, Dartmouth and Penn prohibit AI model training.
Penn limits downloads to personal use.

## Layout

| Folder | Modules |
|---|---|
| `config/` | `newspapers.yaml` (papers, scope and access holds); `newspaper_sites.py` (loads it, URL identity and dates) |
| `storage/` | `progress_store.py` (the progress database and work queue); `snapshot_export.py` (validated, checksummed snapshots); `snapshot_backup.py` (copies to an external drive) |
| `collect/` | `publisher_client.py` (polite HTTP client and robots rules); `crawl_queue.py` (pilot gates and per-paper workers); `listing_discovery.py` (section listings and pagination); `snworks_search.py` (dated SNworks search); `quiet_month_checks.py` (verifies months with few articles); `wordpress_api.py` (WordPress REST batches); `supplement_sources.py` (paginated posts and embedded letters) |
| `parsing/` | `article_extraction.py` (HTML to article records); `media_formats.py` (prose versus media descriptions); `repeated_passages.py` (repeated text in imports) |
| `papers/` | One newspaper each: `aggie_signatures.py` (UC Davis); `emerald_credits.py` (Oregon); `guardian_introductions.py` and `guardian_print_sections.py` (UCSD); `penn_features.py` (Penn); `sun_archive.py` (Cornell); `texan_firing_lines.py` (UT Austin) |
| `archives/` | Sources other than the live site: `wayback_recovery.py` and `wayback_cdx_index.py` (Wayback captures); `clipping_recovery.py` (permitted clippings); `historical_text.py` (legacy text for missing pages); `dpla_catalog.py` (DPLA issue references) |
| `baseline/` | `parquet_inventory.py` (the original Parquet files); `baseline_dates.py` (independent date evidence) |
| `quality/` | `integrity_checks.py` (source audits, consistency checks and duplicates); `coverage_reports.py` (aggregate reports) |

`__main__.py` is the command line interface.

## Usage

New crawls are run by the author. `validate` publishes a snapshot and changes
`current`; see the [repository rules](../../../CLAUDE.md#rules) before use.

```sh
uv sync --frozen --group dev
uv run python -m src.ingest.opinions inventory
uv run python -m src.ingest.opinions pilot
uv run python -m src.ingest.opinions collect --start 2010 --end 2026
uv run python -m src.ingest.opinions status
uv run python -m src.ingest.opinions resume
uv run python -m src.ingest.opinions validate
uv run python -m src.ingest.opinions verify
uv run python -m src.ingest.opinions backup "/Volumes/Your Drive"
```

* `inventory` verifies any fetched LFS objects in a separate staging area, then removes them. Install Git LFS to fetch missing objects. Use `--offline` for local files only.
* To add UC San Diego and UC Riverside issue references before validation, run
  `uv run python -m src.ingest.opinions catalog /path/to/cdl.jsonl --release 2026-12`.
  Use the corresponding California Digital Library directory of compressed
  `part-*.gz` files from the [DPLA bulk export](https://pro.dp.la/developers/bulk-download).
  The import works offline. It also accepts filtered parts that retain the
  original filenames and JSON lines. An issue listing alone cannot verify
  whether a print section contained opinion articles.
* For an older archive, rerun `inventory --offline` before validation to add the 1.2 inventory date check. In `metadata/legacy.parquet`, keep `year`, `month`, and `day` for replication. Use `supported_date` with `date_precision` for the independent calendar check. These values never supply dates to the new collection.
* `pilot` checks early, middle and recent articles and at least two genres per accessible paper. Review the [access notes](../../../docs/opinions/README.md) and [config/newspapers.yaml](config/newspapers.yaml) before a new run. A blocked pilot leaves a documented gap. After publisher conditions change, rerun the pilot for that paper, then collect. Never override a hold without authorization.
* One writer owns `progress.sqlite`. Each publisher has one request in flight and a persisted delay of at least three seconds. Ctrl-C is safe. `status` and `validate` can run during collection. After a pause, `resume` reopens the queue. When repeated connection errors pause a paper, unresolved requests remain queued through their backoff period. HTTP responses and access restrictions keep their own dispositions. Use `--retry-failed` for a deliberate retry of exhausted failures, subject to current access rules. Repeat `--school KEY` to select papers. `collect` and `resume` support `--limit N` jobs per paper. Use `--root PATH` before the command for a separate run.
* An authorized incremental collection uses `uv run python -m src.ingest.opinions collect --start 2010 --end 2026 --incremental`, followed by validation and backup. This revisits listings with an October overlap and follows undated listings to the end. A newer publisher modification timestamp triggers a conditional refresh when validators are available. No scheduled job runs automatically.
* `validate` freezes a consistent SQLite copy and publishes an immutable checksummed snapshot under `snapshots/`. The `current` link changes only after readback and reconciliation. `articles/<school>/<year>.parquet` contains accepted text. Filter `extraction_status` and inspect `review_flags` before analysis. Missing date components are null. `publisher_notes` stores recognized credits and publication notices separately from body text and word counts. Private `metadata/` includes the manifest, URL dispositions, provenance, duplicates, baseline matches, pending work and audit. Open `reports/coverage.html` locally. Store only aggregates in Git.
* Temporary downloads are capped at 5 GiB. Collection pauses before the free-space reserve falls below 10 GiB. `backup` requires a separate mounted volume. It copies and verifies the complete current snapshot, including the frozen progress database. To restore, verify the snapshot with `uv run python -m src.ingest.opinions verify PATH_TO_SNAPSHOT`, copy its `progress.sqlite` into a new private root, then use `--root PATH resume` and validate again. Leave backup snapshots unchanged.

## News sections

The same code collects a paper's news section as a comparison group. Add
`--desk news` before the command. News output goes to its own private root,
`data/corpus/news_2010_2026/`, and never into the opinion archive.

```sh
uv run python -m src.ingest.opinions --desk news --root data/corpus/news_2010_2026 pilot --school cornell
uv run python -m src.ingest.opinions --desk news --root data/corpus/news_2010_2026 collect --school cornell --start 2016 --end 2026
uv run python -m src.ingest.opinions --desk news --root data/corpus/news_2010_2026 status
uv run python -m src.ingest.opinions --desk news --root data/corpus/news_2010_2026 validate
```

* A paper has a news desk only if its entry in `newspapers.yaml` has a `news`
  block. The block lists the news `sections`, three `pilot` articles and the
  `excluded` paths with the reason for each. Everything else, including the
  delay, robots rules and access holds, comes from the paper's own entry.
* News uses only the section listings. The opinion desk's archive searches,
  editorial indexes, legacy files, month checks and supplements are skipped.
* Every news article has the genre `news`. `section` is the desk, `subsection`
  is the most specific news section the publisher assigned, and
  `section_labels` keeps every publisher label, including labels from other
  desks, so the analysis can filter later. Paragraph rules, `publisher_notes`
  and duplicate rules are the same as for opinion.
* News listings record each story's headline in the private `notes` table.
  `metadata/unfetched.parquet` lists every article URL that is not captured,
  with its listing headline, listing date, status and reason. The aggregate
  `reports/extraction_methods.csv` gives the share of articles for each
  extraction rule by year.
* The root remembers its desk. A news command refuses a root that already
  holds opinion results, and an opinion command refuses a news root.
  Inventory, recovery, catalog and Wayback commands are opinion only.

## Recovery

The queue also tracks publisher supplements. A paginated Highlander guide must
match the original opening text and every section heading in the full post.
For an embedded Guardian letter, install Poppler for `pdftotext`. The collector
requires a single dated attachment from the same post, a matching title and
signatures named in the introduction. Until then the parent URL has an explicit
gap. After verification the article keeps its original ID, publication evidence
and byline. The complete text source is in `source_archive`, and `metadata/notes.parquet`
retains the header page hash.

For the Emerald's site transition, run the following after the Oregon pilot.
The [Wayback CDX index](https://archive.org/help/wayback_api.php) provides
available snapshots of the opinion desk. Each year refers to the capture
date. Repeating the command leaves completed requests in place.

```bash
uv run python -m src.ingest.opinions queue-web --index-year 2012 --index-year 2013 --index-year 2014
uv run python -m src.ingest.opinions resume --school uoregon
```

For additional reviewed captures, `queue-web captures.txt` accepts a private
file with one HTTPS replay URL per line, for example
`https://web.archive.org/web/20130404234301/http://dailyemerald.com/section/opinion/letters-to-the-editor/`.
The opinion indexes can link to earlier issues. Only dated article paths on
this publisher between 2010 and 2014 are eligible. Each article needs
independent publication evidence and an opinion label or a signed column
in a matching index. The queue checks both
hosts' access directives, preserves the replay citation and uses the original
publisher URL for identity. An archived redirect can change the publisher's
`www` prefix or upgrade to HTTPS once on the same dated path. The destination
must independently permit access. A capture timestamp cannot supply a publication day.

When publisher access fails, `recover-legacy --school yale --school ucsb --school ucsantacruz --school swarthmore --school ucdavis` checks
the original file hashes and separates usable text under `historical/` at the
next validation. These records have no known retrieval time. They remain
outside current counts and disappear from that export when the publisher copy
is accepted or the URL is confirmed to be outside the collection.
The single-line Santa Cruz bodies are flagged for lost paragraph boundaries.
Davis recovery requires a matched heading and explicit opinion evidence.
A missing cartoon with only an artist credit and disclaimer in the verified
historical file keeps its HTTP status and is excluded from written coverage.

For permitted clippings use `recover clips.json`. Each JSON list item describes a
single article and a source citation. Paths are relative to the manifest.

```json
[{
  "institution": "utaustin", "source": "https://example.org/issues/2014-04",
  "file": "issue.pdf", "page": 4, "crop": [140, 260, 1120, 2150],
  "title": "Example column", "section": "Opinion", "published": "2014-04"
}]
```

Use a one-based PDF page and a 300-dpi crop in left, top, width, height order.
Poppler extracts embedded text first. Tesseract handles cropped scans. Cropped
images and plain text transcripts also work. Supply `byline`, `authors`,
`subsection`, `rights_notice` and a citation for any separate `permission` where
applicable. For an image with separate text panels, `regions` takes a list of pixel
crops in reading order. A `publisher_url` can link a clipping to a failed article.
Check recovered text against the original. After inspection, `ocr_corrections`
can record reviewed single-token replacements with `from`, `to` and exact `count`
fields. The transcript remains flagged. Only use
`verify-empty SCHOOL YYYY-MM "archive citation"` after independently confirming
that the month had no opinion articles.

Run offline tests with `uv run --frozen python -m pytest -q tests/ingest`.
