# Entity-Grounded Novelty: Measuring New Local Claims in Student Newspapers Before and After ChatGPT

<a id="1-summary"></a>

## Summary

Evidence through **December 22, 2026**, before the planned first freeze. The field outcomes remain sealed. This record uses archive metadata, permitted pre-release scores, Cornell development results, and simulated or model-generated material. See the [proposal](09_proposal.md) for the measures, the [experiments protocol](09_experiments.md) for decision rules, and the [analysis tasks](09_analysis_tasks.md) for live job status.

| Finding | Bearing on the study |
|---|---|
| **Campus pool, Dec 22.** Cornell is for development. Dartmouth, Penn and UT Austin are the current holdouts. UC Davis and Oregon are conditional. UC San Diego is out. | Three campuses currently supply the field comparison. The pool is subject to coverage, list-size and rights checks. [Corpus and eligibility](#corpus-snapshots-and-campus-eligibility) |
| **Archive audit, Dec 19–22.** The rebuild repaired substantial gaps in capture among discovered URLs. Legacy matching still finds pronounced older gaps at Penn and more recent gaps at Dartmouth. Cornell's bio format also changed sharply. | Missing record material can bias novelty in either direction. Page layout can move a local-name score independently of the writer's text. [Capture audit](#32-changes-in-how-the-archive-was-collected), [legacy gaps](#35-legacy-articles-missing-from-the-archive), [page text](#31-text-the-writer-did-not-write) |
| **Writer feasibility, Dec 20–21.** Of the current pool's 149 pre-eligible single-author writers, 49 published at least twice after release. The earlier count of 51 included UC San Diego. | The continuing-writer comparison is descriptive. The pre-freeze volume counts also contradict the original broad prediction of falling participation. [Writer count reconciliation](#4-feasibility-of-the-designs), [volume counts](#41-volume-counts-examined-dec-20-before-any-freeze) |
| **Cornell development, Dec 19–21.** Relative grounding changes direction across scales and is sensitive to the pre-release trend and normalization. News grounding jumps in fall 2023 even with revised scoring. | Report the desks separately and treat their gap as sensitive to changes on either side. The v7 singular covariance and trend-sensitive placebo check motivated the v8 implementation. [Development estimates](#5-cornell-development-run), [v7 and v8 decision runs](#52-version-7-rerun-on-dec-21) |
| **Simulations, Dec 21–22.** With either observed pre-release curvature allowance, the draft T1a rule found no decline in the initial simulations, even when a large decline was planted. More permissive alternatives often mistook a news-only shock for an opinion decline. | An inconclusive field result is plausible even with a real change. The trend rule remains a pre-freeze decision. [Curvature estimates and simulations](#pre-release-simulations-and-rewrite-diagnostics) |

The observed post-release metadata include article coverage and formatting, writer volume and disclosures. Treat those counts as seen. Cornell is the only campus whose post-release grounding was examined here. Stand-in scores, the primary list-size experiment, and diagnostic separability on Cornell address different measurement questions. None supplies the held-out field estimate or the human validation gate.

<a id="3-archive-audit"></a>

## Archive and coverage audit

### Corpus snapshots and campus eligibility

The archive matters twice. It provides the pieces scored in the field test and the earlier record used to judge whether each statement is new. Missing pages or text added by a site can change either side.

| Snapshot | Export and scope | Use in this record |
|---|---|---|
| Dec 16 opinion export | 28,833 articles, exported while refresh was still running | Stand-in specificity checks and the first archive audit. See [rebuild details](#30-snapshot-rebuilt-on-dec-19). |
| Opinion `b0fdb7a4` | Dec 19 rebuild, 38,939 articles, 11 papers | Rebuilt archive audit and proposed first-freeze input. |
| News `d76a8444` | Earlier Dec 20 export | Initial news coverage checks. Penn and UT Austin news in that export starts in 2016. |
| News `c5823806` | Dec 20, 22:25, after the Penn crawl. 58,696 articles, validated Dec 21. | Adds pre-2016 news at Penn and UT Austin with reported counts unchanged from 2016 onward. Proposed first-freeze input. |

The validated news export covers Cornell, Dartmouth, Penn, UT Austin and UC San Diego. Cornell stays outside the held-out pool. UC San Diego was removed on Dec 21 because it had too few eligible stories for stable lists. UC Davis and Oregon can enter if their news is validated by Dec 27 and meets the same rules. UC Riverside's crawl returned very little news. UC Riverside, UC Santa Cruz, UCSB and Swarthmore remain opinion-only. Out-of-pool papers can contribute to the cross-campus name reference subject to its sampling rule. [Field eligibility](09_experiments.md#eligibility-and-periods), [reference sample rule](09_proposal.md#51-co-primary-outcome-1-grounding-documented-local-reference).

<a id="30-snapshot-rebuilt-on-dec-19"></a>

### December 19 opinion rebuild

The Dec 16 export omitted about 10,100 articles that the collector fetched later that day. The main gaps were at Cornell (2010–19, including no 2016–18 articles), Penn (2010–16), UT Austin (2010–12), Dartmouth (2010–13) and Oregon (2013–14). At Penn and UT Austin the audit also found about 20–45 additional articles per year in later years.

| Paper | Dec 16 opinion articles | Dec 19 opinion articles |
|---|---:|---:|
| Cornell | 2,819 | 5,483 |
| Dartmouth | 3,205 | 4,392 |
| Penn | 2,585 | 4,890 |
| UT Austin | 5,714 | 7,144 |

The Dec 19 export initially had one validation failure, a 2011 Oregon satire byline from an archived copy. The validator was adjusted for that genre. About 1,330 dated URLs were still queued at the rebuild, mostly from 2010–15 at Cornell, Penn and Oregon. The Dec 21 task log identifies Penn's remaining 677 opinion URLs as 2010–11, outside the study window. [Archive status](09_analysis_tasks.md#where-things-stand-on-dec-21).

<a id="31-text-the-writer-did-not-write"></a>

### Page text added outside the article

Author bios, taglines, contact lines and recommendations can carry campus names. Adding or removing them can change the score while the writer's sentences stay the same. The first audit ran on Dec 18 and the rerun on Dec 19 used the rebuilt 11-paper opinion archive. Format counts span all available years. The effect on specificity comes from the audit's older scoring window and stand-in measure.

| Check | Result |
|---|---|
| Added local references in Cornell, Penn and UT Austin | Bios and repeated blocks contain 12–20% of sentences credited with a local reference. Keeping them raises the mean by 0.020–0.026 in sentence share (2.0–2.6 percentage points, or 8–16% relative to the level). |
| Pieces with a bio | Removing the bio reduces the mean by 0.023 in sentence share. The audit finds little change at the eight schools with less of this material. |
| Cornell bio rate | 74–99% of columns in 2016–24, 43% in 2025, 13% in 2026. Applying the pre-2022 audit effect suggests a layout-only shift of about −0.02 in sentence share. The April 2025 change is also visible within the same writers in the [Cornell development audit](#5-cornell-development-run). |
| Dartmouth bio rate | 3% of columns in 2016 and 27–28% in 2025–26. The direction is opposite Cornell's. |
| Repeated-paragraph share | At Penn, 55–67% of columns in 2017–19 and 18% in 2026. At UT Austin, roughly 50% rising to 70%. |
| Princeton legacy positive control | Repeated “Read More” boxes listing January 2025 stories attached to older pieces reversed an earlier diversity trend. The detector flags 92% of 2016–24 columns and recovers the repeated superintendent headline in all 1,890 hand-identified records. |

Recommendation phrases appear in under 1% of article endings at nine of the eleven rebuilt archives. The matches at Penn and UT Austin were ordinary bios. The Princeton example shows how a recommendation module can change the contents associated with earlier dates. [Princeton analysis](../../../docs/plans/acl2027_embedding_proposal.md), [archive audit script](../../../scripts/09_collapse_wild/archive_threats.py), local aggregate logs `archive_threats_2026-12-18.log` and `archive_threats.log`.

<a id="32-changes-in-how-the-archive-was-collected"></a>

### Capture, extraction and duplicate checks

**Capture among discovered URLs.** Annual coverage is accepted dated URLs divided by accepted plus unresolved dated URLs, under each export's discovery and classification rules. It does not measure the fraction of all articles ever published. News was discovered from section listings, while opinion also used other routes, so compare within the snapshot rules.

| Audit sample | Annual capture among discovered dated URLs |
|---|---|
| Dec 16 opinion examples | 0% at Cornell in 2016–18, 40% at Penn in 2016, 79% at UT Austin in 2025 and 57–64% at UC San Diego in 2024–26. |
| Rebuilt opinion, all 11 papers, 2016–26 | 98–100%. |
| Validated news export, five campuses, 2016–26 | At least 97% in the recorded annual audit. |
| Historical coverage in `c5823806` | From 2013, Penn news is at least 95% and Dartmouth and UT Austin news are reported at 100%. UC San Diego is at 91–92% in 2013 and 2014. Opinion coverage in 2014–15 was at least 93% in the four-campus historical comparison and 63–64% at Cornell. |

The UC San Diego opinion resolution involved about 3,350 previously unclassified site-index URLs. Publisher archive search returned no opinion evidence for them. This classification depends on that search. Annual capture also hides empty discovery years and low individual months. Cornell's 2010–14 news report shows 100% despite almost no discovered dated news articles. Its 2015 news archive starts around midyear and contains 314 articles, with two or fewer per year before that. In the expanded 2010–15 news export Penn has 447–1,476 news articles per year, and UT Austin 306–1,851. [Aggregate coverage reports](../../../docs/opinions/README.md).

**Earlier-record coverage, Dec 21.** The local `record_coverage.csv` flags every month from January 2016 to December 2026 as eligible for Dartmouth, Penn and UT Austin. At Cornell the first eligible month is October 2017, consistent with a spring 2018 semester start. The report starts in January 2016, so it does not settle earlier start dates. Audit coverage flags and actual news presence against the frozen 24-month rule. These flags cannot account for missing articles outside the discovery denominator. One partly collected Cornell opinion month, July 2026, was below the notebook's 80% floor. [Earlier-record requirements](09_proposal.md#52-co-primary-outcome-2-entity-grounded-novelty).

**Extraction and website changes.** A different template at UT Austin applied to roughly 80% of 2021 pages, all 2022 pages and half of 2023 pages before reverting in 2024. Opinion and news moved together in metadata terms, though different effects on the extracted text remain possible. The shares recorded for the two desks in 2021 were 79% and 82%. UC San Diego had a similar coincident switch in 2023. At UCSB, page HTML replaced the WordPress interface for 48% of 2023 articles and 97% in 2025–26. The opinion archive audit counted no Wayback articles. Across years, the recorded median column lengths ranged from 613 to 763 words, which cannot detect differential retention of bios or captions.

**Paired source comparison, Dec 19.** Compare different versions of the same article to isolate changes associated with the source or cleaning. The 11-paper audit matched 1,320 pairs, 120 per paper, using URL or year plus slug. It scored legacy copies as stored and current copies with page text removed using the same local-name lists. This contrast combines differences in source and cleaning. It differs from the larger Cornell-only bridge in [Section 5](#5-cornell-development-run).

| Paper | Mean legacy − cleaned archive (sentence-share units) | Paper | Mean legacy − cleaned archive (sentence-share units) |
|---|---:|---|---:|
| Cornell | +0.001 | UCSB | −0.002 |
| Dartmouth | −0.003 | UC San Diego | +0.002 |
| Swarthmore | −0.006 | Oregon | +0.005 |
| UC Davis | +0.012 | Penn | +0.020 |
| UC Riverside | −0.002 | UT Austin | +0.016 |
| UC Santa Cruz | −0.003 | All 11 papers | +0.004 |

Eight papers have mean differences within 0.006 in sentence share. At Penn 25% of pairs differ by over 0.05 in absolute terms, versus 7% overall. Using legacy text for the earlier period and current extracts for the later period could induce a discontinuity, especially at Penn, UT Austin or UC Davis. Use legacy copies to audit the archive, with missing articles handled by metadata only. [Audit code](../../../scripts/09_collapse_wild/archive_threats.py), local `archive_threats.log`.

**Duplicate, section and date checks, Dec 22.** The metadata audit found no within-desk URL or hash duplicates after re-uploads were removed in the four-campus sample. It found 62 cross-desk copies, 61 at UT Austin and one at Penn. Their IDs match opinion articles, and the scoring loader assigns them to opinion. The task log records that 12 UT Austin copies dated 2013 can still contribute to the 2014 name lists. The consequence for list eligibility is a separate question from double counting scored pieces. The earlier Cornell notebook dropped 46 copies under its older input and procedure. The current audit finds zero Cornell matches, so the two Cornell results need a snapshot or matching reconciliation before being treated as the same check.

Nine articles have URL and publication dates straddling December 2022, seven Penn news articles, one Penn opinion article and one Cornell opinion article. The Dec 22 tasks report a post-tag drop rule tested without opening outcomes. It changes one Cornell piece and no held-out panel through 2021. Check the final code and preserve the audit trail. [Metadata script](../../../scripts/09_collapse_wild/audit_data.py), local `audit/data_audit.json`, [task record](09_analysis_tasks.md#where-things-stand-on-dec-21).

<a id="33-legacy-files"></a>

### Legacy file inventory

The Dec 18 file check recorded 18 readable legacy opinion files with six fields (title, URL, body, year, month and day). Eight had been LFS placeholders: Swarthmore, UC Davis, UC Riverside, UC Santa Cruz, UCSB, UC San Diego, Oregon and UT Austin. After retrieval they passed the recorded LFS check. Example counts are 2,134 Swarthmore articles (2005–24), 5,324 at UC Davis, 8,003 at UCSB and 4,614 at UT Austin. These counts describe the legacy inputs, which are separate from the rebuilt archive counts.

<a id="35-legacy-articles-missing-from-the-archive"></a>

### Legacy articles missing from the archive

Legacy matching detects opinion articles outside the coverage report's discovered-URL denominator. On Dec 21, normalized URLs, URL slugs and normalized titles were used to match the 2012–23 legacy files to the current archive. The table shows unmatched shares by publication year. There is no comparable legacy news file. Parenthesized counts refer to the size of a very small legacy sample rather than an unmatched rate.

| Year | Cornell | Dartmouth | Penn | UT Austin | UC Davis | Oregon |
|---|---:|---:|---:|---:|---:|---:|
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

Penn has 545 unmatched legacy opinion articles out of 3,233 in 2014–23. Dartmouth's larger gaps are later. At Cornell the 2015 row includes 46 legacy-only pieces, a separate count from the old cross-desk duplicate audit. The unmatched pieces from Cornell, Dartmouth, Penn and UT Austin had no identified match in news either. Possible causes include removal, a discovery miss, a renamed or redirected page, or a failed match. Dartmouth's unmatched links resemble its captured year/month URL patterns. The pattern leaves several possible causes open.

A thinner earlier record can make earlier statements look new and produce a downward trend in measured novelty. A thinner later record can conceal a decline. The proposal checks campus-specific random thinning and a version leaving Dartmouth out. Thinning cannot reproduce the effects of selective removal and uses the opinion missingness profile as a proxy for news. The author plans to spot-check URL status to distinguish live pages from pages unavailable at their old address. A status code alone cannot establish why a page is missing. The source for the year table is the Dec 21 metadata recount as recorded here. A standalone match manifest or aggregate output for that recount is not linked in the repository notes. [Thinning procedure](09_proposal.md#55-two-threats-from-the-archive-itself-and-how-the-study-handles-them), [pending URL check](#7-data-status-and-what-is-still-needed).

<a id="2-first-run-of-the-measure"></a>

## Stand-in local-name checks

The pre-release stand-in asked whether name frequencies can identify obvious local subject matter before campus news lists are ready. It scored 6,270 opinion columns at ten campuses from 2017 through November 2022, with up to 60 per campus-semester, using the small spaCy model and the Dec 16 opinion snapshot. The scored piece was left out of its campus-year list. Names had to occur at least four times as frequently in their own campus list as in the comparison sample.

| Check | Result |
|---|---|
| Own versus other campuses' lists | Reported own-to-other ratios of 10–52 across campuses. 81% of columns score higher with their own list, and 8% score zero under both. Rounded own versus other-campus sentence shares were 0.175 vs 0.007 at Cornell, 0.253 vs 0.007 at Penn and 0.166 vs 0.003 at UT Austin. |
| Campus-life versus national-politics columns | Mean 0.236 vs 0.115 in sentence share, with 1,074 and 1,440 columns respectively. The ordering holds at all ten campuses. |
| Topic during remote semesters | In fall 2020 and spring 2021, 55% of sampled columns concerned COVID. Their mean was 0.177 vs 0.135 for other columns, higher at eight campuses. Excluding COVID columns, the score fell at six campuses during remote semesters and rose at seven after return. |
| Typical score level | Roughly 10–25% of opinion sentences contained a local reference under the opinion-built lists. |

These are sanity checks on an older proxy. The rebuilt archive audit moves campus averages by at most 0.03 in sentence share, but it does not repeat these exact tests. Grounding uses news-based lists and entity-grounded novelty asks a separate question about claims. Their validation remains with the [measure checks and benchmark](09_proposal.md#54-validation-and-the-human-benchmark-study-1). The stand-in estimates come from the earlier evidence summary, which does not link an exact sample or run manifest.

<a id="4-feasibility-of-the-designs"></a>

## Pre-freeze article and writer counts

Article counts determine archive depth. Bylines determine how many writers can be compared. Neither count determines the number of independent campuses in the primary inference.

| Campus and status as of Dec 22 | Approximate annual news articles, 2016–26 | Approximate annual opinion articles, 2016–26 |
|---|---:|---:|
| Cornell, development | 1,000 before the contraction, 500–560 after 2021 | 210–450 |
| Dartmouth, holdout | 340–470 | 120–270 |
| Penn, holdout | 860–1,500 | 185–325 |
| UT Austin, holdout | About 1,700 before the contraction and 560 after | 230–710 |
| UC San Diego, historical comparison | 80–240 | 40–145 |

Design 2 fixes eligibility at two or more single-author opinion pieces from spring 2021 through fall 2022. A continuer has at least two pieces after release. The Dec 21 feasibility counts are approximate byline-based counts and do not apply a content threshold.

| Campus or pool | Pre-release eligible writers | Continuing writers | First opinion byline spring 2023–spring 2025 |
|---|---:|---:|---:|
| Dartmouth | 30 | 10 | 147 |
| Penn | 55 | 21 | 163 |
| UT Austin | 64 | 18 | 165 |
| **Current three holdouts** | **149** | **49** | **475** |
| UC San Diego, removed Dec 21 | 13 | 2 | 24 |
| Earlier four holdouts, including UC San Diego | 162 | 51 | 499 |
| Cornell, development | 68 | 23 | — |

The newcomer counts describe a wider post-release window than the confirmatory T5 contrast and predate its full look-back rules. The recorded comparison of about 850 starts in 2016–19 includes UC San Diego. Earlier headline counts of about 110 writers spanning the release included Cornell and opinion-only campuses and selected writers on both sides of release. The broader single-author recount under that earlier definition gave 102 before the snapshot rebuild and 105 afterward, with Penn rising from 18 to 21. Cornell's historical notebook count under that definition was 24. Keep those counts separate from the Design 2 prespecified sample above. [Writer and newcomer rules](09_experiments.md#secondary-and-descriptive-analyses).

Site genre and author labels are unstable. Dartmouth's main label changed from “column” to “opinion,” UC Davis lost its “satire” label, and Cornell's student label fell from 55% to 29% as “unknown” grew. The plan uses prior bylines for writing history, and bios with an explicit unknown category for student status. The original byline feasibility calculation has no linked machine-readable count table. The current pool total above is the sum of the named campus counts.

<a id="41-volume-counts-examined-dec-20-before-any-freeze"></a>

### December 20 volume comparison

The count-only comparison asked whether participation fell after release. Each log contrast compares mean counts per semester in spring 2023–spring 2026 with 2016–19, in opinion relative to news. Positive values can reflect a change in either section. The last column is the share of opinion pieces by one-time writers in the two periods, expressed as percentages. Approximate byline matching was used for this pre-freeze description.

| Campus | Distinct writers, relative change (log points) | New writers, relative change (log points) | Pieces by one-time writers, before → after |
|---|---:|---:|---:|
| Cornell, development | +0.28 | +0.07 | 16% → 29% |
| Dartmouth | −0.10 | +0.11 | 21% → 39% |
| Penn | +0.37 | +0.56 | 21% → 35% |
| UT Austin | +0.25 | +0.65 | 19% → 23% |
| UC San Diego, historical comparison | −0.22 | −0.33 | 24% → 25% |

All three current holdouts gained newcomers relative to news. UT Austin's reporter count fell by about half, inflating its relative opinion growth. At the opinion-only archives, article counts fell sharply at UCSB, Swarthmore and UC Santa Cruz, with pre-2020 declines at several. The share of newcomers who wrote again within two semesters was mostly stable, with falls from 30% to 18% at Dartmouth and 54% to 24% at UC Riverside. The counts do not support a general decline in participation. They also leave open how much new content a growing or shrinking set of writers contributed. [Volume interpretation](09_proposal.md#4-evidence-available-before-the-freezes).

<a id="34-ai-disclosures"></a>

### Pre-freeze AI disclosure counts

The Dec 21 disclosure search tested whether explicit disclosures could ground a first-stage comparison. It screened publisher notes and endings after November 2022. There were zero publisher-note matches and four endings flagged by the search: three opinion (Dartmouth 2026, UC Davis 2024 and 2026) and one news (UT Austin 2022). The count is descriptive and was seen before the freezes. It gives no reliable denominator for AI use and cannot classify an arbitrary article as human- or AI-written. The UT Austin match is recorded at year resolution in the earlier evidence note. Confirm its release-boundary treatment in the source audit if the disclosure statistic is used.

<a id="5-cornell-development-run"></a>

## Cornell development analyses

The Dec 19–20 [Cornell notebook](../../../notebooks/collapse_wild/01_cornell_development.ipynb) used 3,918 opinion and 8,497 news pieces from 2016–26. The full run took about two hours including spaCy and GLiNER extraction. The recorded cached rerun took about two minutes. These data informed method choices. All outcome estimates in this section are development-only. Local results are in `cornell_dev/`.

**Cleaning and score construction.** To determine whether preprocessing can drive the estimates, the notebook compared article versions and tested adding real page text back into earlier columns.

| Notebook check | Cornell result |
|---|---|
| April 2025 bio redesign | Bio rate fell from 80% to 11%. Among the same 26 writers, it fell from 81% to 12%. A publisher's note appears on 27% of pieces from January 2026 onward in this record. |
| Repeated text and cleaning | 486 groups of repeated paragraphs, 2,583 paragraphs altogether. Cleaning removed 2–4% of opinion words. Removed text added 0.013–0.015 in sentence share through 2022, versus 0.001 in 2026. |
| Bio injection | One real bio added 0.015 in sentence share. The simulated 2026 layout shifted the uncleaned score by −0.012. |
| Entity recognizer | Lists had 510–850 names per half. Adding GLiNER increased one comparison from 545 to 643 names, with score correlation 0.98. |
| Cornell-only legacy bridge, 2016–19 | 1,390 matched pairs gave mean legacy minus archive +0.003 (95% interval +0.0025 to +0.0041). Of the pairs, 1.2% differed by over 0.05 in absolute terms. The notebook recorded 23 unmatched legacy pieces in 2016–19 beyond the 46 in 2015. |

**Desk levels and pre-trend.** Fixed effects can remove changes shared across sections, while a change confined to news can still dominate their gap. The table is mean sentence share under the notebook-era score.

| Period | Opinion | News |
|---|---:|---:|
| 2016–19 | 0.060 | 0.214 |
| 2020–22 | 0.062 | 0.207 |
| 2023–26 | 0.104 | 0.264 |

News moved from 0.17 in spring 2023 to 0.26 in fall 2023 under that score, despite a stable recorded extraction rule and broadly similar section mix and removed text. The raw opinion–news gap narrowed by 0.023 in sentence share per year from 2016–19 (p = 0.002 across eight semesters). The pre-release event-study terms were jointly nonzero (p < 0.001). Coarse topic clusters (silhouette about 0.05) explain about 0.010 of the +0.044 change in opinion levels through topic mix and 0.034 through within-topic change. These observations motivate explicit reporting of topics and desk-specific trends.

**Other notebook checks.** The 24 continuing writers under the old two-pieces-on-each-side definition had a mean change of +0.001 in sentence share (SE 0.009) with 10 of 24 lower after release. Subtracting news gave −0.029 (SE 0.013). Within the main notebook's linear comparison, the spring 2023 onward total was −0.014 (SE 0.012), with −0.031 after length control, −0.021 on uncleaned text, +0.016 keeping campus names and −0.054 (SE 0.018) projecting a linear pre-trend. The 2016–19 reference with COVID terms gave −0.011 (SE 0.012) total and −0.019 (SE 0.010) within topic. These are exploratory variants. AI-typical words changed by +0.013 per 1,000 words relative to news (SE 0.067). Long dashes changed by +1.37 per 1,000 (SE 0.39), with opinion reaching 6.06 per 1,000 in 2025. A style marker can move while other markers do not.

<a id="51-checks-added-on-dec-20-for-versions-5-and-6"></a>

### December 20 checks for versions 5 and 6

**What the older name measure captures.** Among credited sentences, 98–100% name at least one entity that Cornell news had already mentioned by the article date. Credited sentences with no previously reported name were at most 0.001 of all opinion sentences or 0.003 of all news sentences in each measured period. This outcome is expected when recurring names enter the list through reporting. It gives little evidence about whether the statement itself was new, retrieved or supplied by the writer.

| Cornell opinion period | Grounded sentences with a name reported in prior 30 days | All sentences with a name in the provisional tail |
|---|---:|---:|
| 2016–19 | 0.78 | 0.101 |
| 2020–Nov 2022 | 0.70 | 0.107 |
| 2023–24 | 0.80 | 0.122 |
| 2025–mid 2026 | 0.73 | 0.129 |

The recency series lacks a clear increase across eras. The provisional tail counts names absent from the list, occurring in at most two Cornell news articles and absent from the other-campus text for the same window. The sample mixes real, rarely mentioned specifics, national names and tagging artifacts. It uses a news-only record and lacks alias normalization and a local labeler. Its rate cannot be substituted for novelty. [Current novelty definition](09_proposal.md#52-co-primary-outcome-2-entity-grounded-novelty).

**Quote feasibility.** In 2016–26 Cornell news had 7.4–11.7 quoted passages per article, roughly 100,000–205,000 quoted words per year, and 490–1,080 yearly student attributions detected with a class year within 120 characters, distributed across 27–53% of news articles. These counts show candidate material for T6. They do not verify spoken attribution or the narrower confirmed-event and cohort samples.

**Scale and trend.** The Dec 20 scratch fits applied alternative scales and projections to saved Cornell entities. The linear estimates are in sentence-share units (0.01 is one percentage point). Poisson coefficients are log changes in the opinion-to-news rate ratio.

| Comparison and specification | Linear estimate (SE) | Poisson log estimate (SE) |
|---|---:|---:|
| Spring 2023 onward, total | −0.014 (0.013) | +0.359 (0.127) |
| Spring 2023 onward, within topic | −0.022 (0.009) | +0.175 (0.085) |
| Pre-release 2016–19, within-topic trend per year | +0.012 (0.004) | +0.203 (0.030) |
| Less search within topic, reference fall 2019, assuming trend stopped | −0.011 (0.002) | +0.240 (0.035) |
| Same window, projecting a straight-line continuation | −0.075 (0.004) | −1.070 (0.080) |

News increased more in absolute units, while opinion increased more proportionally. The trend assumption can change the sign even on the same scale. The standard errors use about 11 academic-year clusters at one campus and are weak evidence about sampling uncertainty. These checks used notebook caches and were recorded from a scratch session, without a separate saved results table in that run.

<a id="52-version-7-rerun-on-dec-21"></a>

### December 21 version 7 rerun

The [v7 runner](../../../scripts/09_collapse_wild/cornell_v7.py) used `b0fdb7a4` and `c5823806` and built 7,018 stories from 8,793 news articles for list construction. The same-year comparison used 748 opinion pieces per half across nine other campuses, giving mean list size 512. The news-reference version used four other news archives and gave mean size 320. The recorded cached command was `python scripts/09_collapse_wild/cornell_v7.py all`. Aggregate output is `cornell_dev/design1_v7.json`.

| Estimate against full pre-release period (SE) | Remote | Less search | Transition | More search |
|---|---:|---:|---:|---:|
| Poisson log, total | −0.01 (0.16) | +0.41 (0.13) | +1.03 (0.12) | +0.83 (0.21) |
| Poisson log, within topic | −0.04 (0.12) | +0.24 (0.11) | +0.71 (0.07) | +0.57 (0.17) |
| Linear share, total | −0.014 (0.018) | −0.003 (0.022) | +0.019 (0.015) | +0.009 (0.018) |
| Linear share, within topic | −0.001 (0.015) | −0.013 (0.011) | +0.019 (0.011) | +0.004 (0.015) |

The v7 log event study relative to fall 2022 moved from −0.96 in spring 2016 to −0.48 in fall 2017 and within 0.08 of zero from fall 2018 to spring 2022. Later effects include +0.09 in spring 2023, −0.22 in fall 2023 and +0.54 in spring 2024. Using spring and fall 2022 alone as the reference gave −0.07 log points (SE 0.11) and −0.05 in sentence share (SE 0.03) over less search. This shorter window still differs from the v8 normalization.

**Superseded interval and placebo specifications.** The v7 trend covariance was singular because it used 12 clusters for 21 semester coefficients. Shrinkage gave $M=0$, and the reported interval had zero standard error. The centers at +0.01 log points and −0.047 in sentence share are retained as diagnostics of that failed calculation. The v7 wild-bootstrap p-values for decline were 0.94 on the log scale and 0.43 on the linear scale. In the uncentered placebo comparison, pre-release log changes of +0.40 to +0.52 created an easy benchmark for the real estimate of −0.07. The corresponding linear placebos ranged from +0.02 to +0.06. The v8 implementation centers each campus's contrasts using its placebo mean. Older notes phrased this as removing a fitted linear trend. Those procedures need not coincide when the trend bends.

### December 21 version 8 decision checks

Two saved outputs apply the v8 decision code to different Cornell grounding panels. Both use fall 2021 through fall 2022 for normalization, the less-search interval as the target, and 199 week-bootstrap draws. The standard errors here describe the Cornell resampling check only.

| Panel and local aggregate | Scored rows | Poisson log contrast (SE) | Linear share contrast (SE) | Raw Cornell $M$ | Worst-case drift bound at that $M$ |
|---|---:|---:|---:|---:|---:|
| v7 panel, `cornell_dev/decision_v8.json` | 11,886 | +0.1644 (0.1895) | −0.0353 (0.0169) | 0.8420 | 2.8066 |
| v8 panel, `cornell_dev/decision_v8_panel_v8.json` | 11,708 | +0.2002 (0.2862) | −0.0184 (0.0348) | 1.0169 | 3.3897 |

Both checks pass the centered placebo comparison in the decline direction. On the decision scale the point estimates are positive, and the trend calculations do not place a robust decline below zero. A placebo pass alone cannot establish a decline. The version 8 panel narrows the scored news sample to campus beats and changes list and quote handling. In the task log, fall 2023 news grounding still rises from 4.5% to 7.5% of sentences, or to 6.8% after topic reweighting, with longer news articles and around twice the crisis intensity. This records co-movement and leaves the cause unresolved. [Panel task](09_analysis_tasks.md#stage-1-before-the-first-freeze-dec-21-to-22).

The [Cornell decision runner](../../../scripts/09_collapse_wild/decision_cornell.py) defaults to the v7 panel. Its `--v8` option selects the v8 panel. In the tagged implementation, week-resampling covariance chooses weights within each campus. The pooled decision interval with at least three campuses uses the spread across campus estimates and the mean worst-case drift bound. Each Cornell file also contains a synthetic split by week that exercises the pooled code path. Those groups are partitions of Cornell, not three independent universities. [Trend inference](09_experiments.md#inference).

**First-stage development check, Dec 21.** The word-frequency mixture needs to recognize content-generating assistance at known rates before it is used to support a desk-exposure contrast. With disjoint source columns and 100 planted mixtures per setup, the slope for content modes was 0.881 at 300 documents and 0.893 at 1,500 documents. For polish the slopes were 0.064 and 0.060. The Cornell opinion-minus-news contrast relative to 2016–19 was +0.016 (SE 0.012) for less search and +0.107 (SE 0.021) for more search, in units of the estimated mixture share. These used a partial rewrite reference from 75 original columns. The content-mode check cannot establish sensitivity to editing that preserves style, and the Cornell comparison is not a held-out first-stage result. [First-stage runner](../../../scripts/09_collapse_wild/first_stage.py), local `first_stage/planted_meta.json`, `first_stage/cornell_meta.json` and `first_stage/cornell_contrasts.csv`.

### December 22 first-stage refresh and grounding-only rewrite scoring

With the current six-mode reference, planted content slopes are 0.93 to 0.95 and the polish slope is 0.05. Adding the realistic drafting modes as a sensitivity reference lowers the content slopes to 0.47 to 0.49 and polish to 0.03. On Cornell, opinion minus news is +0.017 (SE 0.015) in less search and +0.146 (SE 0.024) in more search with the six-mode reference; the sensitivity reference gives +0.024 and +0.163. The reference to register remains an author decision. The CPU grounding scorer processed 2,061 rewrites. Relative to each original, grounding ratios were 0.79 for notes-only drafting, 0.85 with record passages, 0.86 with record and outside passages, 0.86 for partial adoption, and 0.96 to 1.00 across four polish strengths. At 10% adoption of record-plus-outside drafting, the interim smallest grounding effect is 0.014 log points, or 0.001 in sentence share. Filler shifts sentence share by -0.017, crossing the saved unit-rule trigger; the author must confirm the primary scale for the freeze. These are aggregate development checks, not human validation or held-out field outcomes. The local records are `first_stage/unit_rule_v8.json`, `first_stage/` and `logs/score_rewrites.log`; see the [task entry](09_analysis_tasks.md#stage-1-before-the-first-freeze-dec-21-to-22). The separate claim-survival worksheet was drawn for 20 pre-release originals and contains 2,757 rows; author labeling is still pending. Its original text comes from the sample’s cleaned paragraphs.

### December 23 grounding scores of all three local models

Every realistic rewrite was scored on Dec 23 in the primary unit (distinct documented entities per word, rewrite over original). Qwen3 4B, 200 columns: notes only 0.893, with record paragraphs 0.971, with record and outside paragraphs 0.989, partial adoption 0.838, polish about 1.00. Gemma 3 4B, 200 columns: 0.864, 1.063, 1.085 and 0.726, light polish 1.006, persuasive polish 1.088. Qwen3 8B, 150 held-out columns: 1.025, 1.087, 1.012 and 0.863. Partial adoption lowers grounding in all three models; drafting with record paragraphs raises it in Gemma and the 8B model. The smallest effect under the plan's rule stays 0.003 log points. Record: `rewrites/mode_summary_v8.csv`, `logs/score_rewrites_all.log`.

## Pre-release simulations and rewrite diagnostics

### Grounding list stability and pre-release curvature

The Dec 21 list-size experiment asks how much changing the number of documented stories moves the score. It uses pre-2022 scoring under version 8, independently split story lists and the two proposed snapshots. The neighboring news years used to build those lists are recorded in the three-year window settings. At 300 stories per half-window, reliability ranges from 0.994 to 0.997 for opinion and 0.989 to 0.993 for news, using the saved unrounded results. The task log summarizes these as about 0.99 or better. Both desks exceed 0.99 at 550 in all four campuses. Decision sensitivity also depends on stability of the opinion–news gap, so the experiment compared 550-story half-lists with the largest available half-lists.

| Campus | Thinnest pre-release half-window (stories) | Yearly log-gap difference at 550 (SD) | Rows in holdout event-study panel through 2021 |
|---|---:|---:|---:|
| Cornell | 916 | 0.028 | Development |
| Dartmouth | 555 | 0.004 | 5,693 |
| Penn | 1,188 | 0.042 | 11,973 |
| UT Austin | 1,079 | 0.036 | 14,044 |

The proposed floor is 550 stories per half-window. Cornell's all-period panel used 652 stories per half-window, because the thinner later windows enter that calculation. The figures are distinct from the early approximate article counts. This experiment estimates sensitivity to list size. It leaves the human validity checks and the sampling-fraction perturbation requirement to the protocol. [List-size script](../../../scripts/09_collapse_wild/list_size_experiment.py), local `list_size/list_size_v8.csv`, `list_size/list_size_v8_meta.json`, `logs/list_size_v8.log`.

**Curvature allowance $M$, Dec 21.** The field rule uses the largest absolute pre-release second difference in the pooled gap to characterize possible trend drift. Use two candidate starting points to see how much early coverage affects the allowance.

| Pre-release sample through fall 2021 | $M$ (log scale) | Context |
|---|---:|---|
| Pooled Dartmouth, Penn and UT Austin, spring 2014 start | 0.742 | Largest absolute adjacent jump 0.431. Maximum curvature in fall 2015 across 10 eligible second differences. The 5th–95th percentiles across 99 week-bootstrap draws were 0.598–1.141. |
| Same pool, spring 2016 sensitivity | 0.408 | Six eligible second differences, as recorded in the task log. |
| Dartmouth, Penn, UT Austin separately, spring 2014 start | 1.757, 0.585, 0.851 | Separate campus estimates. The draft decision rule uses the pooled value. |

The aggregate uses fall 2021 as the reference level because the permitted panels stop there. Re-centering by a constant does not change differences or curvature. The 2014 and 2016 windows include different semesters, so they are materially different choices. The spring 2016 sensitivity has no separate saved run linked in the task log. [Pre-release runner](../../../scripts/09_collapse_wild/m_heldout.py), local `heldout/m_grounding_v8.json`, [dated task record](09_analysis_tasks.md#stage-1-before-the-first-freeze-dec-21-to-22).

### Planted grounding declines and false claims

The Dec 21 decision simulation draws residuals in three-semester blocks from the three holdouts' pre-2022 grounding series. It then plants changes in simulated post-release gaps to estimate how often the draft T1a rule detects a known drop. It used 100 runs per scenario and a placeholder margin. The checks that require other measures, text variants or real exposures are simplified, so these are conditional scenario rates rather than final operating characteristics.

| Planted decline magnitude (log points) | Campus test rejects decline | T1a decline with $M=0$ | T1a decline with either positive $M$ above |
|---:|---:|---:|---:|
| 0.2 | 13% | 1% | 0% |
| 0.3 | 25% | 7% | 0% |
| 0.5 | 59% | 22% | 0% |
| 1.0 | 95% | 69% | 0% |

With a straight-line trend ($M=0$), a simulated news-only shock triggered a false decline in 6% of runs. The null and two-semester crisis triggered no declines in that exercise. The placebo gate alone passed in 17% of null runs. The rule can be far more restrictive than the campus-level test, so the latter's power cannot be used as the power of the full procedure. [Simulation script](../../../scripts/09_collapse_wild/simulate_decision.py), local `heldout/simulation_grounding_v8.json`.

**Rule comparison, Dec 22.** A second exercise gave each candidate rule the same 200 simulated worlds per scenario. The table reports percent reaching a decline. The last four columns are false-decline rates for scenarios without an opinion effect. The five-campus sensitivity adds two noise stand-ins based on Penn and UT Austin. It uses no UC Davis or Oregon outcomes.

| Candidate and simulated pool | Planted 0.2 | Planted 0.5 | Null | Two-semester crisis | News-only shock | Trend bend |
|---|---:|---:|---:|---:|---:|---:|
| Current trend-robust rule, three | 0 | 0 | 0 | 0 | 0 | 0 |
| Placebo-based test + straight-line interval, three | 4 | 33.5 | 0.5 | 2.5 | 11.5 | 1 |
| Placebo-based test alone, three | 32 | 91 | 5.5 | 26.5 | 67 | 27.5 |
| Campus test alone, three | 14.5 | 53.5 | 1.5 | 10 | 34.5 | 5 |
| Placebo-based test + straight-line interval, five (two stand-ins) | 20 | 68.5 | 0 | 9.5 | 39 | 14.5 |

The alternative rules increase sensitivity at the cost of some false claims, especially under a news-only jump. A statistic based on the opinion–news gap cannot tell whether opinion fell or news rose by the same amount. The simulations motivate reporting both desk series and evaluating the news-shock check independently. They leave the final choice of trend rule open. The table uses rates from the JSON outputs. The operations log rounds these rates. A within-topic sensitivity is available separately. [Candidate rule script](../../../scripts/09_collapse_wild/simulate_rules.py), local `heldout/simulation_rules_v8.json`, `heldout/simulation_rules_v8_five.json` and `heldout/simulation_rules_v8_within_topic.json`.

### Cornell novelty features and drafting inputs, Dec 22

The first feature experiment asks whether the scorer distinguishes constructed repetitions from first news reports. Features were built on Cornell for 295 paraphrases that kept the target name (of 300 generated), 300 first reports, and 100 development candidates. The manifests record a nonempty earlier comparison and a placebo match for every item in those sets. The status labels used to compare paraphrases to first reports follow from their construction.

| Feature check | Result |
|---|---|
| Excess embedding similarity, MiniLM | AUROC 0.956 on paraphrases versus first reports |
| Excess embedding similarity, MPNet | AUROC 0.961 on the same contrast |
| Trigram overlap alone | AUROC about 0.81 |
| Placebo comparison similarity alone | AUROC about 0.46 |

These are contrasting constructed examples. They do not select an encoder on the human-labeled boundary set, establish the frozen thresholds or pass B1 on real columns. The task log records that MPNet took roughly three to five times longer for these features. [Cornell feature script](../../../scripts/09_collapse_wild/novelty_cornell.py), local `novelty/features_*_meta.json` and [feature and label task records](09_analysis_tasks.md#stage-1-before-the-first-freeze-dec-21-to-22).

**Drafting inputs.** The pre-release source columns' rebuilt notes retain 39–54% of sentences by campus under the version 8 name lists. This is a check on the input material, not a finding about displacement. The Qwen3 4B realistic run log records 1,526 new calls completing at about 10:20 on Dec 22, in 11.1 hours. Prompt and seed provenance must be tied to the pre-freeze batch and the registered design. Generation completion does not establish claim survival or C1–C4. [Rewrite code](../../../scripts/09_collapse_wild/rewrite_columns.py), local `logs/notes_v8.log` and `logs/rewrite_4b_realistic.log`, [controlled comparison](09_experiments.md#62-study-2-a-controlled-drafting-study).

<a id="7-data-status-and-what-is-still-needed"></a>

## Open evidence gaps

Open as of **December 23**, after the first freeze (tag `v8-first-freeze-2026-12-23`, commit `8b45d49`). For progress on jobs, time estimates and owner actions, use the [analysis task list](09_analysis_tasks.md).

- **Campus inclusion and rights.** Oregon's news is being collected by the author into its own root; UC Davis scout and UCSB failed, and UC Riverside is the remaining candidate. Validate by Dec 27, with the list-size check. Dartmouth and Penn permission responses are still pending. Removing a current holdout without a replacement would leave two campuses and no test.
- **Missing archive pages.** The author plans a status-only check on about 50 old Penn and more recent Dartmouth legacy URLs. A live response can identify a page for follow-up. An unavailable response leaves removal and relocation among the explanations. Keep legacy missing text out of scores and retain the match counts and date-range provenance. [Legacy audit](#35-legacy-articles-missing-from-the-archive).
- **Novelty and drafting evidence.** The primary Qwen3 4B realistic batch has a grounding-only score for 2,061 rewrites, and the label draws, including a 20-column claim-survival worksheet, are prepared. These checks do not replace human boundary labels or establish C1–C4. The six-mode versus realistic-mode first-stage reference and the primary scale still need author decisions before the first freeze. Boundary labels, threshold selection, and a code commit remain prerequisites to held-out rewrite scoring; corroboration labels wait for the frozen novelty thresholds. The planned post-release benchmark arm stays inside the frozen run. [Refresh results](#december-22-first-stage-refresh-and-grounding-only-rewrite-scoring), [benchmark plan](09_experiments.md#61-study-1-the-measure-against-people-and-simpler-measures), [label tasks](09_analysis_tasks.md#stage-3-tests-on-pre-2022-material-dec-25-to-27).
- **Field decision and reproducibility.** Resolved at the first freeze: rule A, spring 2014 starts, M = 0.874 in the distinct unit, the frozen reference pool, exact Cornell tests and a dry run on held-out text to 2021. Open for the second freeze: the novelty M, the final campus pool, and whether to add a news-only check.
- **Optional exploratory inputs.** Hosted search-on/off drafts require author-written prompts without article text or student names. Newspaper policy dates require sources for the license and ban analyses. These additions do not close the measurement gates. [Exploratory protocol](09_experiments.md#secondary-and-descriptive-analyses), [release limits](09_experiments.md#12-ethics-rights-and-release).

<a id="6-reproducing-the-checks"></a>

## Reproducing the checks

Paths written as local artifacts are relative to `data/derived/09_collapse_wild/` and are Git-ignored. The permitted scripts and recorded inputs are linked beside each check. The [task commands](09_analysis_tasks.md#commands) cover the operational reruns, and the [freeze procedure](09_experiments.md#freeze-and-run-procedure) governs new analysis. No archive text or per-article scores are part of this evidence summary.

The older archive audit script reads the mutable `current` opinion export and uses a December 1, 2022 cutoff for its historical specificity scores. Use the dated logs to reproduce the historical summary from existing results. An exact recomputation requires pinning the matching export and resolving whether any Nov 30 rows fall in the older cutoff but outside the current prerelease rule. The simulated grounding results used panels ending in 2021. Only the Cornell development commands in this record use post-release text to compute outcomes.

## Sources

- [Research plan and full references](09_proposal.md)
- [Experiments and reading rules](09_experiments.md)
- [Analysis tasks and live status](09_analysis_tasks.md)
- [Archive coverage reports](../../../docs/opinions/README.md)
- [Princeton legacy recommendation-box analysis](../../../docs/plans/acl2027_embedding_proposal.md)
- [Campus AI-access dates and terms of use](../reviews/campus_selection_2026-12-17.md)
