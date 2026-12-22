# 09. Testing for Knowledge Collapse with Entity-Grounded Novelty: Student Newspapers before and after ChatGPT (Evidence and Data)

Companion to the [research plan](09_proposal.md) and the [experiments](09_experiments.md). The plan states the idea and the measures, and the experiments document states the designs. This document records what has been checked in the data so far and what data the study still needs.

Last updated Dec 21, 2026 (version 8 of the plan). Sections 1 to 4 use the opinion snapshot `b0fdb7a4` (38,939 articles), which replaced the Dec 16 snapshot (28,833 articles; see Section 3.0), and the news snapshot `d76a8444` of Dec 20. A later news snapshot, `c5823806`, exported at 22:25 on Dec 20 after the Penn crawl finished, adds Penn and UT Austin news from 2010 to 2015 and leaves every count from 2016 on unchanged (Section 4). It was validated on Dec 21 and is the news snapshot to be pinned at the first freeze.

Every number in those sections comes either from format and coverage counts, which may use any year, or from local-name scores on text published before December 2022. Section 5 is the one exception: it reports the development run on Cornell, which scored Cornell's post-2022 text as the plan allows, since Cornell is the development campus.

Version 5 renamed the old local-specificity score *grounding* and added a second outcome, which version 6 rebuilt around new statements, version 7 limited to named campus entities, and version 8 names *entity-grounded novelty* and limits to statements about entities the campus paper has documented (plan, Sections 5.1 and 5.2). No held-out campus's post-2022 grounding or novelty has been computed; those campuses stay unseen until the two stages of the analysis plan are frozen in Git ([experiments](09_experiments.md), Section 6.3). The held-out volume counts in Section 4.1 and the disclosure count in Section 3.4 are format counts, but because they bear on the study they are treated as seen.

UC San Diego and the opinion-only campuses left the study on Dec 21, UC San Diego because its news is too thin for the local lists. Their text still enters the reference sample that decides whether a name is common elsewhere, and their figures below are kept as a record of what was checked.

## 1. Summary

- **A stand-in version of the measure works on pre-ChatGPT text.** Built from opinion columns before news was crawled, it separates a campus's own columns from other campuses' columns by a factor of 10 to 52, and it scores campus-life columns above national-politics columns at all 10 campuses tested (Section 2). Both tests are rerun on the primary measure before the first freeze.
- **The within-writer design is small.** With the sample fixed by status before the release, as the plan requires, 51 held-out writers continued after it (Section 4). An earlier count of about 110 columnists with two pieces on each side of the release included Cornell and opinion-only campuses.
- **News is in hand for five campuses.** The Dec 20 news snapshots hold Cornell, Dartmouth, UC San Diego, Penn and UT Austin, with coverage of 0.97 or higher in every year from 2016. The last one, exported after the Penn crawl finished, reaches back to 2010 at the four held-out campuses. UC Riverside's news crawl returned almost nothing, so it is treated as opinion-only (Section 7).
- **The Cornell development run is complete** and changed several parts of the plan, most importantly how a pre-release trend is handled and on which scale the main comparison is made: on Cornell, the sign of the opinion-minus-news change depends on the scale (Section 5.1).
- **The old score measures use of the published record.** On Cornell, 98 to 100 percent of the sentences it credits name at least one thing campus news had reported before the piece's date, which led to the second outcome, now entity-grounded novelty (Section 5.1).
- **Volume did not fall at most campuses with news.** Relative to news, distinct opinion writers rose at Penn and UT Austin, new writers rose at three of the four held-out campuses with news, and one-time writers wrote a larger share of pieces at Cornell, Dartmouth, Penn and UT Austin. Distinct writers fell relative to news at Dartmouth and UC San Diego, and opinion pieces fell at several opinion-only campuses (Section 4.1). This contradicts the volume prediction of version 4.
- **The version 7 rerun on Cornell exposed two faults in the decision code** (Section 5.2). The covariance behind the trend-robust interval was singular, and the placebo gate passed only because its windows sat on the 2016 to 2018 rise. Version 8 fixes both before the first freeze.
- **Some legacy articles are missing from the archive, and at Penn the gap grows with age** (Section 3.5). Of Penn's 2014 to 2023 legacy opinion articles, 545 of 3,233 are absent from the archive, up to a third of those from 2015 to 2017, which would thin the earlier record and make old content look new. Version 8 makes a record thinned for deletions a hard condition for any decline in novelty.
- **The archive has two threats that could fake a trend.** Page text the writer did not write, such as author bios, carries local names and changes format over time, most sharply at Cornell after 2024. The archive was also not collected the same way throughout: extraction rules changed at two papers, and legacy files disagree with the archive at three papers. Coverage gaps in the earlier snapshot are now closed (Section 3). The plan's Section 5.5 sets out how each is handled.

## 2. First run of the measure

6,270 opinion columns from 10 campuses, 2017 to Nov 2022, up to 60 per campus-semester, with entities from the small spaCy model. Each campus-year's local list was built from the other columns of the same campus and year (leaving the scored column out), and a name was kept only if it was at least four times more frequent there than at the other nine campuses. This list is a stand-in until news is crawled; the real lists will come from news. This run used the Dec 16 snapshot and has not been repeated on the rebuilt one; the audit rerun in Section 3 moves campus averages by at most 0.03, so its conclusions should hold.

- **Swap test: strong pass.** Scored against its own campus's list, a column's local share is 10 to 52 times higher than when scored against other campuses' lists (Cornell 0.175 vs 0.007; Penn 0.253 vs 0.007; UT Austin 0.166 vs 0.003). 81% of columns score higher with their own list; 8% score zero on both.
- **Known groups: strong pass.** Campus-life columns (dining, housing, student government, tuition, deans) average 0.236 local share and national-politics columns 0.115, higher at all 10 campuses (n = 1,074 and 1,440).
- **COVID: the measure tracks topic.** In fall 2020 and spring 2021, 55% of columns concerned COVID, and those columns were more local than the others in the same semesters (0.177 vs 0.135; higher at 8 of 10 campuses). Excluding COVID columns, the remote semesters show the expected small dip and recovery (lower than before at 6 of 10 campuses, higher again after return at 7 of 10), but the pattern is weak at 60 columns per campus-semester. COVID is therefore treated as a topic shock, which the within-topic estimand handles.
- **Typical levels.** With this stand-in list, 10 to 25 percent of sentences in a column carry a campus-specific reference. The primary measure, with lists built from news, gives lower levels: 0.06 to 0.10 for Cornell opinion (Section 5).

## 3. Archive audit

The audit asked whether anything other than the writers could change the score over time. It first ran on Dec 18, 2026 and was rerun on Dec 19 over the 11 papers in the rebuilt snapshot; the figures below are from the rerun.

### 3.0 Snapshot rebuilt on Dec 19

The Dec 16 snapshot was exported while the refresh crawl was still running, so about 10,100 articles fetched later that day were in the collector's database but not in the snapshot. Most were early years: Cornell 2010 to 2019 (2016 to 2018 were missing entirely), Penn 2010 to 2016, UT Austin 2010 to 2012, Dartmouth 2010 to 2013 and Oregon 2013 to 2014, plus 20 to 45 articles a year at Penn and UT Austin in every later year.

A new export on Dec 19 includes them. Its single validation failure, a 2011 Oregon satire piece whose writer's name came from an archived copy of the page, was fixed by allowing satire in the archived-credit rule. Opinion pieces now number 5,483 at Cornell (from 2,819), 4,890 at Penn (from 2,585), 7,144 at UT Austin (from 5,714) and 4,392 at Dartmouth (from 3,205). About 1,330 dated URLs are still queued, almost all from 2010 to 2015 at Cornell, Penn and Oregon.

### 3.1 Text the writer did not write

Many papers end each column with an author bio, a column tagline or a contact line, and some pages carry recommendation boxes. This text is dense with local names, for example: "Sara Stober '22 is a senior in the College of Arts and Sciences. Guest Room runs periodically throughout the semester. Comments can be sent to opinion@cornellsun.com."

- **It inflates the score where bios are common.** At Cornell, Penn and UT Austin, where most columns end with a bio, 12 to 20 percent of the sentences that carry a local reference sit in a bio or a repeated block. Including them raises a paper's average score by 0.020 to 0.026, which is 8 to 16 percent of its level. At the other eight papers the effect is close to zero. Columns that end with a bio lose 0.023 when the bio is removed; columns without one lose nothing.
- **Its format changes over time, at one paper right after the release.** Cornell columns ended with a bio in 74 to 99 percent of cases from 2016 to 2024, then in 43 percent in 2025 and 13 percent in 2026. On the pre-2022 figures, that redesign alone would lower Cornell's measured score by about 0.02, roughly an eighth of its level, with no change in what students wrote.

  Dartmouth moves the other way, from 3 percent of columns with a bio in 2016 to 27 to 28 percent in 2025 and 2026, which would hide part of a real decline. At Penn the share of columns with a paragraph repeated across articles falls from 0.55 to 0.67 in 2017 to 2019 to 0.18 in 2026, and at UT Austin it rises from about 0.5 to 0.7.

- **Recommendation boxes can do worse.** In the legacy Princeton files, two recurring "Read More" boxes listing January 2025 stories were attached to almost every 2016 to 2024 column, and they were enough to reverse a measured diversity trend ([earlier analysis](../../../docs/plans/acl2027_embedding_proposal.md)). The current archive is free of such boxes: recommendation phrases appear in under 1 percent of article endings at 9 of 11 papers, and the matches at Penn and UT Austin are ordinary bios.
- **The repeated-block detector finds them.** Run on the legacy Princeton text as a positive control, it flags 92 percent of 2016 to 2024 columns and finds the repeated superintendent headline in exactly the 1,890 records that the earlier analysis identified by hand.

### 3.2 Changes in how the archive was collected

- **Extraction rules change with site templates.** UT Austin's pages used a different template, and so a different extraction rule, for 80 percent of 2021 articles, all 2022 articles and about half of 2023 articles, before switching back in 2024. UCSB moved from text served by its WordPress interface to page HTML, for 48 percent of articles in 2023 and 97 percent in 2025 and 2026. Different rules can keep or drop captions, pull quotes and bios. No article in the archive comes from the Wayback Machine.
- **Second sources sometimes disagree.** We linked 1,320 articles from 2017 to 2022 (120 per paper, all 11 papers) that exist both in the older legacy files in `data/` and in the archive, and scored both versions with the same local-name lists: the legacy text as stored, and the archive text after removing bios and repeated blocks. Articles were matched on URL, or on year and URL slug where a paper changed its URL format (Cornell, UC Davis).

| Paper | Legacy minus archive | Paper | Legacy minus archive |
|---|---|---|---|
| Cornell | +0.001 | UCSB | -0.002 |
| Dartmouth | -0.003 | UCSD | +0.002 |
| Swarthmore | -0.006 | Oregon | +0.005 |
| UC Davis | +0.012 | Penn | +0.020 |
| UC Riverside | -0.002 | UT Austin | +0.016 |
| UC Santa Cruz | -0.003 | All papers | +0.004 |

  At eight papers the two versions agree within 0.006, including Cornell, so the bridge audit finds no source effect there; version 8 nevertheless never uses legacy text to fill the 46 pieces from 2015 that the archive lacks (a different set from the 46 pieces that appeared in both crawls, Section 5), since a missing article may have been removed on request. At Penn 25 percent of pairs differ by more than 0.05, against 7 percent across all papers. A legacy pre-period compared with an archive post-period at Penn, UT Austin or UC Davis would show a change by itself.

- **Coverage is now complete for 2016 to 2026.** The share of dated URLs captured (accepted divided by accepted plus unresolved, from the snapshot's coverage report) is 0.98 to 1.00 at every paper in every year from 2016 to 2026. In the Dec 16 snapshot it was 0.00 at Cornell for 2016 to 2018, 0.40 at Penn in 2016, 0.79 at UT Austin in 2025, and 0.57 to 0.64 at UCSD in 2024 to 2026.

  The UCSD drop was not missing columns: about 3,350 URLs from its site index were still unclassified, and the refresh resolved them as pages with no opinion evidence in the publisher's archive search. That classification rests on the publisher's search, so a sample of these URLs is worth checking by hand.

### 3.3 Legacy files

All 18 legacy files in `data/` now read with the same six columns (title, url, body, year, month, day). Eight of them (Swarthmore, UC Davis, UC Riverside, UC Santa Cruz, UCSB, UCSD, Oregon, UT Austin) were Git LFS placeholders until Dec 18, 2026, when they were pulled from the repository's LFS store and checked with `git lfs fsck`. Swarthmore has 2,134 articles from 2005 to 2024, UC Davis 5,324, UCSB 8,003 and UT Austin 4,614.

### 3.4 AI disclosures

Publisher notes and article endings were searched on Dec 21 at every campus, in every year after Nov 2022, for statements that AI was used. No publisher note mentions AI. Article endings gave three matches in opinion (Dartmouth 2026, UC Davis 2024 and UC Davis 2026) and one in news (UT Austin 2022). Disclosure is therefore too rare to serve as ground truth for AI use in any article, and the first stage must be estimated from the text. Because this is a count at the held-out campuses after the release, it is treated as seen.

### 3.5 Legacy articles missing from the archive

The 2023 legacy files hold opinion pieces only, so they can measure missing articles in opinion but not in news. On Dec 21 each legacy article from 2012 to 2023 was matched to the current opinion archive by normalized URL, by the last part of the URL, or by normalized title, using counts only; no text was read or scored. The table gives the share of legacy articles that match nothing.

| Year | Cornell | Dartmouth | Penn | UT Austin | UC Davis | Oregon |
|---|---|---|---|---|---|---|
| 2014 | (2 articles) | 0.00 | 0.12 | 0.00 | 0.00 | (3 articles) |
| 2015 | 0.29 | 0.00 | 0.29 | 0.01 | 0.01 | 0.00 |
| 2016 | 0.02 | 0.00 | 0.33 | 0.00 | 0.08 | 0.01 |
| 2017 | 0.00 | 0.08 | 0.32 | 0.00 | 0.06 | 0.00 |
| 2018 | 0.00 | 0.16 | 0.25 | 0.00 | 0.16 | 0.00 |
| 2019 | 0.01 | 0.14 | 0.10 | 0.00 | 0.10 | 0.00 |
| 2020 | 0.00 | 0.19 | 0.03 | 0.00 | 0.05 | 0.00 |
| 2021 | 0.00 | 0.13 | 0.02 | 0.00 | 0.10 | 0.02 |
| 2022 | 0.01 | 0.23 | 0.00 | 0.00 | 0.11 | 0.14 |
| 2023 | 0.02 | 0.23 | 0.02 | 0.00 | 0.15 | 0.20 |

None of the missing Cornell, Dartmouth, Penn or UT Austin articles appears in the news archive either, so they were not moved between sections. A missing article may have been deleted from the site, never found by the collector, or published under a different title and address, and counts alone cannot tell these apart. The patterns differ. At Penn the gap is largest for 2015 to 2017 and close to zero from 2020, the pattern deletions that grow with age would leave. At Dartmouth, UC Davis and Oregon it is larger in recent years, which points to discovery rather than deletion. At Dartmouth the missing pieces use the same `article/<year>/<month>` URL pattern as the legacy pieces that were found, so they do not come from a section or URL family that the crawl skipped; whether they were deleted or never discovered can be settled only by checking their HTTP status (Section 7). Cornell's 2015 gap is the known set of 46 pieces that only the legacy file holds.

Two consequences follow for the plan. Penn's earlier record is thinner before 2019 than after, which would make old content look new in the years before the release and could fake a decline in novelty. Dartmouth's record is thinner in recent years, which would make recent content look new and could hide a decline. The thinning check (plan, Section 5.5, step 7) therefore runs in whichever direction each paper's profile runs, and applies the opinion profile to news, for which no legacy files exist. Because random thinning cannot copy a gap whose missing pieces differ from the rest, a decline must also hold without Dartmouth. And if deleted pieces differ from the rest, for example because writers asked for them to be removed, the pre-release sample at Penn is selected; the missing-article test reports this. Legacy text itself is never scored or used to fill a gap, because a removed article may have been taken down on request.

## 4. Feasibility of the designs
- **Article counts with news.** Counts per year from 2016 to 2026 (format counts only):

| Campus | News per year | Opinion per year |
|---|---|---|
| Cornell | about 1,000, falling to about 500 to 560 after 2021 | 210 to 450 |
| Dartmouth | about 340 to 470 | 120 to 270 |
| UC San Diego | about 80 to 240 | about 40 to 145 |
| Penn | about 860 to 1,500 | 185 to 325 |
| UT Austin | 1,700, falling to about 560 | 230 to 710 |

  The local-name lists need the same number of news articles in every year of a campus (plan, Section 5.1). Dartmouth's three-year windows hold about 1,200 news articles and UC San Diego's about 300, against 1,560 per window used at Cornell, so the list size must scale with each campus. UC San Diego will probably fall below the minimum and be reported on its own.

- **Writers spanning the release.** About 110 columnists wrote at least two pieces on each side of the release: Cornell 24, UT Austin 19, Penn 18, Oregon 11, Dartmouth 10, UC Riverside 10. These are counted from bylines only; their scores are unseen. A stricter recount on both snapshots (single named author, house accounts removed) gives 102 before the rebuild and 105 after, the gain coming from Penn (18 to 21), since the recovered articles are mostly from before 2020.

  Design 2 is feasible. Version 6 fixes the Design 2 sample by status before the release instead (at least two pieces in spring 2021 to fall 2022), which gives about 160 writers at the held-out campuses with news (Penn 55, UT Austin 64, Dartmouth 30, UC San Diego 13), of whom 51 wrote at least two pieces afterwards (Penn 21, UT Austin 18, Dartmouth 10, UC San Diego 2); at Cornell the counts are 68 and 23.

- **Extraction stability.** Median column length is flat across 2010 to 2026 (613 to 763 words). Length alone can miss changes in what the extraction keeps, which is why the direct checks in Section 3 were added. At UT Austin (2021 to 2023) and UC San Diego (2023), where extraction rules changed with site templates, the switches hit opinion and news in the same years and in nearly the same shares (for example 0.79 and 0.82 of 2021 articles at UT Austin), so the section contrast in Design 1 absorbs them.
- **Writers starting after the release.** About 500 writers at the four held-out campuses with news wrote their first opinion piece between spring 2023 and spring 2025 (Penn 163, UT Austin 165, Dartmouth 147, UC San Diego 24), against about 850 who started in 2016 to 2019, so Design 3 has about ten times as many writers as Design 2.
- **Site labels drift.** The genre and author-type labels that the sites assign change with templates: Dartmouth's most common opinion label moved from "column" to "opinion", UC Davis's "satire" label disappeared, and the share of Cornell pieces labelled as by a student fell from 0.55 to 0.29 while "unknown" rose. Writer type is therefore taken from bylines.

### 4.1 Volume counts (examined Dec 20, before any freeze)

These are format counts that need no text scoring. Because they bear on a prediction of the plan, they are reported here and treated as seen; the plan reports volume as description only. Each figure compares the mean per semester in spring 2023 to spring 2026 with 2016 to 2019, in log points (0.10 is roughly a 10 percent change), and names were matched with a simple rule, so the figures are approximate.

| Campus | Distinct writers, opinion minus news | New writers, opinion minus news | Share of pieces by one-time writers, before and after |
|---|---|---|---|
| Cornell (development) | +0.28 | +0.07 | 0.16 to 0.29 |
| Dartmouth | -0.10 | +0.11 | 0.21 to 0.39 |
| Penn | +0.37 | +0.56 | 0.21 to 0.35 |
| UT Austin | +0.25 | +0.65 | 0.19 to 0.23 |
| UC San Diego | -0.22 | -0.33 | 0.24 to 0.25 |

UT Austin's gap is inflated by the fall of its news (distinct reporters fell by about half), and UC San Diego's counts are small. At the opinion-only campuses, opinion pieces fell sharply at UCSB, Swarthmore and UC Santa Cruz, but several of these papers were already shrinking before 2020. The share of newcomers who wrote again within two semesters was steady at most campuses and fell at Dartmouth (0.30 to 0.18) and UC Riverside (0.54 to 0.24).

## 5. Cornell development run

The run was made on Dec 19 and 20 in [`notebooks/collapse_wild/01_cornell_development.ipynb`](../../../notebooks/collapse_wild/01_cornell_development.ipynb), on Cornell's 3,918 opinion pieces and 8,497 news articles from 2016 to 2026. Cornell is the development campus, so these numbers were used to choose methods and are not evidence for the paper's claims. Per-article results are in `data/derived/09_collapse_wild/cornell_dev/`, which Git ignores. The full run took about two hours on the development machine, most of it entity extraction (spaCy about 45 minutes, GLiNER about an hour). A rerun from the saved entities takes about two minutes and gives identical numbers.

- **Data.** News fell from about 1,000 articles a year to about 500 to 560 after 2021, and its section labels change in 2024 to 2026. One opinion month falls below the 80 percent completeness floor (July 2026, which is only partly collected). The share of columns ending with a bio fell from 0.80 to 0.11 in April 2025, and among the same 26 writers from 0.81 to 0.12, so the change is in the page layout, not in who writes.

  A publisher's note appears on 27 percent of pieces from January 2026. 46 opinion pieces also appeared in the news crawl and were dropped from news (not the same pieces as the 46 from 2015 that only the legacy file holds). 24 columnists wrote at least two pieces on each side of the release.

- **Cleaning.** 486 groups of repeated paragraphs (2,583 paragraphs) were found. Cleaning removes 2 to 4 percent of opinion words. The removed text added 0.013 to 0.015 to the opinion score through 2022 and 0.001 in 2026.
- **Measure.** Each half of the local-name list holds 510 to 850 names. Adding GLiNER to spaCy enlarges the lists (643 names against 545) but barely changes scores (correlation 0.98).
- **Supporting checks.** Topic clusters are coarse (silhouette about 0.05). Of the rise in opinion scores (+0.044), +0.010 comes from a change in topics and +0.034 from within topics. In the legacy bridge, 1,390 linked pairs from 2016 to 2019 differ by +0.003 (95% interval +0.0025 to +0.0041), and 1.2 percent of pairs differ by more than 0.05, so Cornell's legacy file passes the 0.01 rule; 23 legacy pieces from 2016 to 2019 are missing from the archive, besides the 46 from 2015.

  In the injection test, one real bio adds 0.015 to a column's score, about 30 percent of the average level, and the 2026 layout alone shifts the uncleaned score by -0.012.

- **Levels.** Opinion scores averaged 0.060 in 2016 to 2019, 0.062 in 2020 to 2022 and 0.104 in 2023 to 2026; news averaged 0.214, 0.207 and 0.264. News jumped from 0.17 in spring 2023 to 0.26 in fall 2023 and stayed near that level, with the same extraction rule, no change in removed text and a similar section mix. The cause is not known and is worth checking on the site.
- **Pre-trend.** Opinion and news did not move together before the release. In a semester event study the pre-release terms are jointly nonzero (p < 0.001). On raw semester averages of the total score, the gap between them narrowed by 0.023 a year over 2016 to 2019 (p = 0.002, 8 semesters); the within-topic event study gives about 0.012 a year (SE 0.004), the figure used in the experiments document. Treating the COVID semesters of 2020 to 2022 as their own period does not remove the trend.
- **Design 1 (development).** Opinion relative to news, from spring 2023 on: -0.014 (SE 0.012) in total, -0.022 (0.009) within topic, -0.031 with a length control, -0.021 on the uncleaned text, +0.016 when campus names are kept, and -0.054 (0.018) when a linear pre-trend is projected forward. Against a 2016 to 2019 baseline with the COVID semesters as their own period, the estimate is -0.011 (0.012) in total and -0.019 (0.010) within topic.
- **Design 2 (development).** The 24 writers with at least two pieces on each side of the release (an earlier definition; under the version 6 rule, 23 of Cornell's 68 writers continued) did not change: +0.001 (SE 0.009), with 10 of 24 lower after the release. Relative to news in the same months, -0.029 (0.013).
- **AI-style markers.** The rate of AI-typical words did not change in opinion relative to news (+0.013 per 1,000 words, SE 0.067). Long dashes rose by 1.37 per 1,000 words (SE 0.39) in opinion relative to news, peaking at 6.06 per 1,000 words in opinion in 2025.

### 5.1 Checks added on Dec 20 for versions 5 and 6

These checks reran the notebook's list building from the saved entities in a scratch session that wrote nothing to `data/derived/`. The outcome checks use Cornell only; the coverage checks are format counts.

- **What the old score counts.** For each sentence the score credits, we asked whether every local name in it had already appeared in Cornell news before the piece's own date. In opinion, sentences that the score credits although none of their local names had yet appeared in news made up 0.001 or less of all sentences in every period (2016 to 2019, 2020 to Nov 2022, 2023 to 2024, 2025 to mid 2026), against a score of 0.06 to 0.10; in news they made up 0.003 or less. So 98 to 100 percent of the sentences the score credits name at least one thing already in the published record.

  This is largely expected, because the lists require a name to appear in several news articles and local names recur in the news over the years. Grounding is the name version 5 gives to this score.

- **Recency.** The share of opinion grounding sentences that name something reported in Cornell news in the previous 30 days was 0.78 in 2016 to 2019, 0.70 in 2020 to Nov 2022, 0.80 in 2023 to 2024 and 0.73 in 2025 to mid 2026, so there is no sign on the development campus that columns began recycling recent news.
- **The unpublished tail.** Names in opinion pieces that are not on the local list, appear in at most two Cornell news articles, and appear in no other campus's reference text in the same window are carried by 10 to 13 percent of opinion sentences (0.101 in 2016 to 2019, 0.107 in 2020 to Nov 2022, 0.122 in 2023 to 2024, 0.129 in 2025 to mid 2026).

  A sample mixes plainly local, unpublished specifics (a library's stacks, the counseling director, a named lecture, a community-planning center) with national names absent from the sample and fragments the entity models tagged by mistake. This series used a looser rule than the plan (no labeller, no alias normalization, news only as the record), so it is a first look, not the novelty measure. It is why novelty is limited to statements about documented entities, and why new-name statements are a reported part, filtered by a labeller and entering the corroborated version only when the statement itself is corroborated.

- **Student quotes.** Cornell news carries 7.4 to 11.7 quoted passages per article in 2016 to 2026, and 490 to 1,080 a year are attributed to a student by a class year (such as '25) within 120 characters, in 27 to 53 percent of news articles. Quoted speech totals about 100,000 to 205,000 words a year. That is enough for the quote test (T6).
- **The scale of the comparison.** On the development panel (a Poisson model of qualifying sentences with the piece's sentence count as exposure, month fixed effects, and standard errors clustered by academic year), the opinion-minus-news change from spring 2023 on is -0.014 (SE 0.013) in levels and +0.359 on the log scale (SE 0.127, a factor of 1.43) in total, and -0.022 (SE 0.009) in levels and +0.175 (SE 0.085, a factor of 1.19) within topic.

  The sign flips because news rose more in absolute terms (0.21 to 0.26) and opinion more in relative terms (0.06 to 0.10). The pre-release trend within topic is +0.012 a year in levels (SE 0.004) and +0.203 a year on the log scale (SE 0.030), so it remains on both scales.

  For the period of less search alone (spring 2023 to spring 2024, within topic, with a semester event study and fall 2019 as the reference), the estimate is -0.011 (SE 0.002) in levels and +0.240 (SE 0.035) on the log scale if the trend stopped at the release, and -0.075 (SE 0.004) and -1.070 (SE 0.080) if the 2016 to 2019 trend continued in a straight line.

  These standard errors come from clustering by about 11 academic years at one campus and are too small to trust. The answer therefore turns on the pre-trend, not only on the scale, which is why version 7 required a decline to hold under both assumptions; version 8 replaces that rule with one estimand and a trend-robust interval.

- **How far back the earlier record can reach.** In the news snapshot `d76a8444`, Penn and UT Austin news began in 2016 and Cornell's in mid-2015 (314 articles in 2015, two or fewer a year before), while Dartmouth and UC San Diego had earlier years. In `c5823806`, Penn has 447 to 1,476 news articles a year and UT Austin 306 to 1,851 from 2010 to 2015, with coverage of 0.95 or higher from 2013 at Penn, 1.00 at UT Austin and Dartmouth, and 0.91 to 0.92 at UC San Diego in 2013 and 2014.

  Opinion coverage in 2014 and 2015 is 0.93 or higher at the four held-out campuses and 0.63 to 0.64 at Cornell. Cornell's coverage report shows 1.00 for 2010 to 2014 only because discovery found no dated news URLs in those years, so coverage rates alone can mislead. Novelty's 24-month record is therefore covered from spring 2016 at the held-out campuses and from spring 2018 at Cornell.

The changes these findings made to the plan are listed at the end of Section 6.3 of the [experiments document](09_experiments.md).

### 5.2 Version 7 rerun on Dec 21

`scripts/09_collapse_wild/cornell_v7.py all` reran grounding on Cornell with the version 7 lists: built by news story (7,018 stories from 8,793 articles), scored against a same-year reference of 748 pieces per half from the nine other collected campuses (mean list size 512), with a news-based reference from the four other campuses with news as a check (mean list size 320). It used the opinion snapshot `b0fdb7a4` and the news snapshot `c5823806`, and took five minutes from the saved entities. Cornell is the development campus, so these numbers chose methods and are not evidence for the paper's claims.

Opinion grounding relative to news, by period, against the whole pre-release period (standard errors clustered by academic year, which are too small to trust at one campus):

| Model | Remote semesters | Less search | Transition | More search |
|---|---|---|---|---|
| Poisson, log scale, total | -0.01 (0.16) | +0.41 (0.13) | +1.03 (0.12) | +0.83 (0.21) |
| Poisson, log scale, within topic | -0.04 (0.12) | +0.24 (0.11) | +0.71 (0.07) | +0.57 (0.17) |
| Linear, total | -0.014 (0.018) | -0.003 (0.022) | +0.019 (0.015) | +0.009 (0.018) |
| Linear, within topic | -0.001 (0.015) | -0.013 (0.011) | +0.019 (0.011) | +0.004 (0.015) |

- **The rise comes from before 2019.** In the semester event study on the log scale, relative to fall 2022, opinion stood 0.96 below news in spring 2016, 0.48 below in fall 2017 and within 0.08 of zero from fall 2018 to spring 2022. After the release it moved to +0.09 in spring 2023, -0.22 in fall 2023, +0.54 in spring 2024 and +0.27 to +0.96 after that. Against spring and fall 2022 alone, the change in the period of less search is -0.07 (SE 0.11) on the log scale and -0.05 (SE 0.03) on the linear scale. The positive estimate against the whole pre-release period therefore reflects the 2016 to 2017 rise, when Cornell's news record was youngest.
- **The trend-robust interval failed in the code.** The noise-shrunk M was zero (the largest raw change in slope was 0.84 on the log scale), so the interval reduced to a straight-line projection, centred at +0.01 on the log scale and -0.047 on the linear scale. Its standard error came back as zero, because a covariance clustered by academic year has 12 clusters for 21 semester coefficients and is singular. The "trend stopped" interval (+0.16, SE 0.012) has the same fault. Version 8 takes the covariance from a bootstrap over weeks within campus ([experiments, Section 6.3](09_experiments.md#63-study-3-the-pre-registered-field-test)).
- **The placebo gate passed for the wrong reason.** On the log scale the real short-window estimate (-0.07) lay below every placebo estimate (+0.40 to +0.52, at spring 2017 to fall 2018), and on the linear scale -0.05 lay below +0.02 to +0.06. The placebo windows sat on the 2016 to 2018 rise, so almost any decline would have passed. Version 8 computes real and placebo contrasts after removing each campus's linear trend from its first semester to fall 2019.
- **The wild bootstrap** with 12 campus-year clusters gave a one-sided p-value for a decline of 0.94 on the log scale and 0.43 on the linear scale, which version 8 reports only beside the campus-level test.

**Coverage of the earlier record.** Monthly counts made on Dec 21 show every month from January 2016 to December 2026 eligible for novelty's 24-month record at Dartmouth, Penn and UT Austin, and every month from October 2017 at Cornell, which fits the plan's start in spring 2018 there. Penn's missing legacy articles (Section 3.5) mean that eligibility by coverage does not rule out a record thinned by deletions.

## 6. Reproducing the checks

The archive audit is reproduced by [`scripts/09_collapse_wild/archive_threats.py`](../../../scripts/09_collapse_wild/archive_threats.py). It prints aggregate tables only, scores only text published before December 2022, and writes per-article scores, the entity cache and its log to `data/derived/09_collapse_wild/`, which is git-ignored so that derived features of the archive are never committed. Archive text stays local and is never sent to outside services or used for training.

## 7. Data status and what is still needed

**In hand on Dec 21.** Opinion sections for 11 papers (Cornell, Dartmouth, Penn, UT Austin, UC San Diego, UC Riverside, Oregon, UC Davis, UC Santa Cruz, UCSB and Swarthmore). News sections, collected with the same ingest code, for Cornell, Dartmouth, UC San Diego, Penn and UT Austin, in the news snapshot `c5823806` (58,696 articles), validated on Dec 21. The study analyses Cornell (development), Dartmouth, Penn and UT Austin; the other papers enter only the reference sample. Penn's 677 opinion pages still pending are from 2010 and 2011, before the study window, so the opinion queue does not need to be finished before the freeze. The Qwen3 4-billion diagnostic rewrites for Study 2 began at 11:34 on Dec 21 and were stopped at 14:30 with 468 rewrites saved (all 50 Cornell columns and 20 of Dartmouth's); a restart was stopped again at about 17:20 with 493 saved (Dartmouth 25 columns), to free memory and the GPU for the version 8 lists. On the evening of Dec 21 the held-out entity caches were topped up to start in 2013 (Dartmouth 26,003, Penn 53,270 and UT Austin 46,366 new paragraphs), version 8 lists were built for all four paper campuses (Cornell to 2026, the held-out campuses to 2021) and the local tier labeller started on 15,000 names; Qwen2.5 3B Instruct (4-bit MLX, 1.7 GB) was downloaded for the paraphrase set, since the copy on the drive was the base model.

**Still needed, in order of importance.**

1. **News crawls for UC Davis and Oregon, 2012 to 2026, validated by Dec 27.** With the same collector and the same rules on robots.txt, request delays and access holds; UC Davis disallows its archive pages, and the crawl must leave them out. With three held-out campuses the campus-level test needs a t-statistic above 4.30; with five it needs 2.78, so these two crawls matter more than anything else for the field test. Please send the snapshot hash once each is validated.
2. **Four models, downloaded on Dec 21.** Gemma 3 at 4 billion parameters (instruction-tuned, 4-bit MLX, 3.2 GB), for Study 2's second model family; and the checkpoints for three faithfulness metrics, all run locally and used as they are: AlignScore (large; the 4.6 GB file holds training state, and the model weights are about 1.4 GB), the zero-shot SummaC model (0.5 GB), and the RoBERTa-large model that BERTScore uses by default (1.3 GB). All four are on the external drive, and no action is needed.
3. **The frontier anchor (exploratory).** Twenty prompts, five topics for each of the four campuses, each run with search on and off, giving 40 columns that enter no decision rule. Each prompt names the campus, its paper and a topic, contains no archive text and names no student. A draft set of topic prompts can be prepared for the authors to edit; the authors run the API script with their own key, and the outputs stay on the local machine.
4. **Replies from the Daily Pennsylvanian and The Dartmouth** to the author's permission requests. If either declines, its text is deleted and it leaves the study, which makes the UC Davis and Oregon crawls essential.
5. **Labelling time, about ten hours in all**: about 1.7 hours on Dec 23 and 24 for Cornell's 100 development items, about 7 hours from Dec 25 to 27 for the 140 test items, the 60 claim-survival pairs and the smaller sets, and about 1.7 hours during the run's pause on Dec 27 and 28 for the 100 post-2022 items, all on the local machine.
6. **Needed by Dec 27: whether a sample of missing legacy URLs still resolves.** For about 50 URLs from Penn (2015 to 2017) and Dartmouth (2018 to 2023) that the archive lacks, the HTTP status alone shows whether the pages were deleted (404 or 410) or simply never found (200), which decides how the thinning check and the condition without Dartmouth are described (Section 3.5). It reads no page text, but it touches the live sites, so the author decides and runs it.
7. **Optional: dates when each newspaper adopted an AI policy** for opinion or news, with a source for each, for E4, which is exploratory.
8. **Strongly recommended: a second human labeller** for about three hours, who labels about 150 novelty items from the development set and the pre-2022 arm on the local machine between Dec 25 and 27, so that the paper can report agreement between people as well as with a local model. Main-track reviewers are likely to ask for it, since the gate rests on one person's labels.

## Sources

- Research plan and full reference list: [09_proposal.md](09_proposal.md)
- Designs, reading rules, plan and self-score: [09_experiments.md](09_experiments.md)
- Archive coverage reports: [docs/opinions](../../../docs/opinions/README.md)
- Earlier analysis of recommendation boxes in the Princeton legacy files: [acl2027_embedding_proposal.md](../../../docs/plans/acl2027_embedding_proposal.md)
- Campus AI-access dates and terms of use: [campus_selection_2026-12-17.md](../reviews/campus_selection_2026-12-17.md)
