# Task: collect one campus paper's news section, 2010 to 2026

This is a historical collection task, not an instruction to start a crawl. New crawls are run by the author; see the [repository rules](../../CLAUDE.md#rules).

## Which paper
SCHOOL = cornell

Use one of the keys in `src/ingest/opinions/config/newspapers.yaml`. Collect only this paper in this run. Never start a second paper in the same session.

Suggested order, one run each: cornell, dartmouth, upenn, utaustin, ucdavis, ucsd, uoregon, ucr, then swarthmore, ucsb, ucsantacruz.

## Why this data is needed
The earlier local-knowledge research used each campus's news section in two ways:
1. It supplies that campus's list of local names for each year.
2. It is the comparison group for the campus's opinion section, in the same month.

Comparable collection methods matter for the news and opinion comparison. See the current [local-knowledge methods](../../studies/local_knowledge/methods.md) and [limitations](../../studies/local_knowledge/limitations.md).

## Use the existing collector; do not write a new one
The opinion archive was built by `src/ingest/opinions/`. Read `src/ingest/opinions/README.md` first, then the config, the collectors and the parsers.
- **Extend the package. Do not copy it.** Add news support as a small, tested extension: a news section mapping for SCHOOL only (later runs add the other papers), a section or genre value of `news`, and whatever command option is needed to select it. If an earlier run already added news support, reuse it and only add SCHOOL's mapping.
- **Reuse the same machinery for news:** the HTTP client, robots handling, delays, queue, parsers, paragraph extraction, `publisher_notes` handling, duplicate rules and snapshot export.
- **Keep news output separate from the opinion snapshot.** Write it under its own private root: `uv run python -m src.ingest.opinions --root data/corpus/news_2010_2026 ...`. Do not modify or revalidate `data/corpus/opinions_2010_2026/`.
- **Keep opinion behaviour unchanged.** The offline test suite must still pass: `uv run --frozen python -m pytest -q tests/ingest`. It had 718 passing tests before your change. Add tests for the news extension.

## What counts as news
- **Include:** staff-reported news and its subsections, such as campus, university or administration, city or local, student government, and science or research.
- **Exclude:** opinion (already collected), sports, arts and entertainment, multimedia, podcasts, photo galleries, puzzles and sponsored content.
- **Find the paths on the live site.** SNworks papers usually use `/section/news`. WordPress and SNO papers usually use `/category/news/` and its children. Record every path you include, and why, in the paper's config entry.
- **Keep the section labels.** Store each article's section and subsection exactly as the publisher labels it, so the analysis can filter later.

## Fields every article must keep
The opinion archive's schema covers most of these. Confirm that each one is filled.
- Title, byline and authors, publication date with its precision and evidence, and canonical URL.
- The body with **paragraph boundaries kept**.
- The **extraction rule** used for this article (`extraction_method`). Template changes show up as changes in this field.
- `publisher_notes` kept separate from the body, as for opinion. **Do not strip bios or boxes at collection time.** Removal happens in the analysis, the same way for both sections.
- `section`, `subsection` and `section_labels`.
- For **every dated article that could not be fetched**: keep its listing title, URL and date in the metadata, with the reason it failed. The missing-article test in Section 5.4 needs these.

## Order of work
1. **Pilot.** Run the pilot gate for SCHOOL's news section on one early, one middle and one recent article. Check the extracted paragraphs, byline, date, section label and extraction rule by hand against the live page.
   - If a template's selectors miss the body or pick up page furniture (navigation, recommendation boxes such as "Read More" lists, newsletter prompts), fix the parser and add a test before collecting.
2. **Collect 2016 to 2026 first** (`--start 2016 --end 2026`). The event study starts in 2016, so this range matters most.
3. **Then collect 2010 to 2015** in the same root.
4. **Validate** to produce a checksummed snapshot under the news root. Then produce the aggregate coverage report for the year and month counts.
5. Use `status` and `resume` freely. Ctrl-C is safe, and the work will take many hours. Do not change the delay to speed it up.
6. **Hand off the long crawl.** After the pilot passes, start the collection as a background process that writes to a log file, report the exact command and the log path, and stop. Do not wait for the crawl to finish. The user will run `status`, `resume`, the 2010 to 2015 pass and `validate` later; give the exact commands for each in your report.

## Hard rules
- **Access.** Respect robots.txt, the per-publisher delays and any access hold in `newspapers.yaml`.
  - Never override a hold.
  - Never bypass a CAPTCHA, a bot challenge or a login.
  - If a paper blocks you or returns a challenge, stop, record the gap and report it.
- **Sources.** Use the live publisher site only. Do not use the Wayback Machine, clippings or legacy files for news. One collection path keeps the comparison with opinion clean. Leave real gaps as recorded gaps.
- **Privacy and rights.** Text stays local in the git-ignored archive folder.
  - Never send article text to an outside API, a model or a paid service.
  - Never use it for training. Cornell, Dartmouth and Penn prohibit AI training, and Penn limits downloads to personal use.
  - Commit code, tests, config and aggregate reports only. Never commit article text or per-article tables.
- **No content analysis.** Do not compute named entities, local-name lists, topic models, AI detectors or any other content measure on this text. The analysis is pre-registered. Your job ends at collection and aggregate counts: articles, words, coverage, extraction rules and failure reasons.
- **Resources.** Several papers may be crawled at once, one collector process per paper. Each process keeps its own publisher's robots.txt delays and rate limits, so running papers in parallel does not raise the load on any one site. Keep the built-in disk caps: 5 GiB of temporary downloads and a 10 GiB free-space reserve. Do not write to the external drive except through the existing `backup` command, and only if asked.
- **Git.** Work on a new branch. Do not commit or push unless the user asks. Stop only the processes you started.
- **Writing style.** Use plain English in any notes or docs you write, and do not use em dashes.

## Done when
- [ ] Offline tests pass, including new tests for the news extension.
- [ ] Pilot articles were checked by hand, and each looks correct.
- [ ] The snapshot validates, and `verify` passes on it.
- [ ] Every year from 2010 to 2026 has news counts, or a documented reason for a gap.
- [ ] Every unfetched dated URL keeps its listing title, URL, date and failure reason.

## Report back with
1. The news section paths you included and excluded, with reasons.
2. A table by year: accepted articles, median words, and capture rate (accepted divided by accepted plus unresolved).
3. The extraction rules seen, the share of articles each covers by year, and the dates any rule changed.
4. Gaps, blocks or holds, with their causes.
5. The code changes, with file paths and test results.
6. Anything that differs from how the opinion section of this paper was collected.
