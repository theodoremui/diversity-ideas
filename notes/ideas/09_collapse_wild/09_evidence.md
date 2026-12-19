# 09. Evidence and Data: Knowledge Collapse in the Wild

Companion to the [research plan](09_collapse_wild.md). The plan states the idea, the measures and the designs. This document records what has been checked in the data so far and what data the study still needs.

Last updated Dec 18, 2026. Every number below comes either from format and coverage counts, which may use any year, or from local-specificity scores on text published before December 2022. Local specificity has not been computed on any later text, so the outcome stays unseen until the pre-registration is posted.

## 1. Summary

- **The measure works on pre-ChatGPT text.** It separates a campus's own columns from other campuses' columns by a factor of 10 to 52, and it scores campus-life columns above national-politics columns at all 10 campuses tested (Section 2).
- **The within-writer design is feasible.** About 110 columnists wrote at least two pieces before and two after the release (Section 4).
- **The archive has two threats that could fake a trend.** Page text the writer did not write, such as author bios, carries local names and changes format over time, most sharply at Cornell after 2024. The archive was also not collected the same way throughout: extraction rules changed at two papers, legacy files disagree with the archive at three papers, and coverage drifts at UCSD (Section 3). The plan's Section 5.4 sets out how each is handled.

## 2. First run of the measure

6,270 opinion columns from 10 campuses, 2017 to Nov 2022, up to 60 per campus-semester, with entities from the small spaCy model. Each campus-year's local list was built from the other columns of the same campus and year (leaving the scored column out), and a name was kept only if it was at least four times more frequent there than at the other nine campuses. This list is a stand-in until news is crawled; the real lists will come from news.

- **Swap test: strong pass.** Scored against its own campus's list, a column's local share is 10 to 52 times higher than when scored against other campuses' lists (Cornell 0.175 vs 0.007; Penn 0.253 vs 0.007; UT Austin 0.166 vs 0.003). 81% of columns score higher with their own list; 8% score zero on both.
- **Known groups: strong pass.** Campus-life columns (dining, housing, student government, tuition, deans) average 0.236 local share and national-politics columns 0.115, higher at all 10 campuses (n = 1,074 and 1,440).
- **COVID: the measure tracks topic.** In fall 2020 and spring 2021, 55% of columns concerned COVID, and those columns were more local than the others in the same semesters (0.177 vs 0.135; higher at 8 of 10 campuses). Excluding COVID columns, the remote semesters show the expected small dip and recovery (lower than before at 6 of 10 campuses, higher again after return at 7 of 10), but the pattern is weak at 60 columns per campus-semester. COVID is therefore treated as a topic shock, which the within-topic estimand handles.
- **Typical levels.** 10 to 25 percent of sentences in a column carry a campus-specific reference, which leaves ample room to detect a decline.

## 3. Archive audit

The audit asked whether anything other than the writers could change the score over time. It ran on Dec 18, 2026 over the 11 papers in the current archive.

### 3.1 Text the writer did not write

Many papers end each column with an author bio, a column tagline or a contact line, and some pages carry recommendation boxes. This text is dense with local names, for example: "Sara Stober '22 is a senior in the College of Arts and Sciences. Guest Room runs periodically throughout the semester. Comments can be sent to opinion@cornellsun.com."

- **It inflates the score where bios are common.** At Cornell, Penn and UT Austin, where most columns end with a bio, 12 to 19 percent of the sentences that carry a local reference sit in a bio or a repeated block. Including them raises a paper's average score by 0.019 to 0.026, which is 8 to 16 percent of its level. At the other eight papers the effect is close to zero. Columns that end with a bio lose 0.022 when the bio is removed; columns without one lose nothing.
- **Its format changes over time, at one paper right after the release.** Cornell columns ended with a bio in 83 to 100 percent of cases from 2018 to 2024, then in 43 percent in 2025 and 13 percent in 2026. On the pre-2022 figures, that redesign alone would lower Cornell's measured score by about 0.02, roughly an eighth of its level, with no change in what students wrote. Dartmouth moves the other way, from 3 percent of columns with a bio in 2016 to 28 percent in 2025 and 2026, which would hide part of a real decline. At Penn the share of columns with a paragraph repeated across articles falls from 0.6 to 0.7 before 2020 to 0.14 in 2026, and at UT Austin it rises from about 0.5 to 0.8.
- **Recommendation boxes can do worse.** In the legacy Princeton files, two recurring "Read More" boxes listing January 2025 stories were attached to almost every 2016 to 2024 column, and they were enough to reverse a measured diversity trend ([earlier analysis](../../../docs/plans/acl2027_embedding_proposal.md)). The current archive is free of such boxes: recommendation phrases appear in under 1 percent of article endings at 9 of 11 papers, and the matches at Penn and UT Austin are ordinary bios.
- **The repeated-block detector finds them.** Run on the legacy Princeton text as a positive control, it flags 92 percent of 2016 to 2024 columns and finds the repeated superintendent headline in exactly the 1,890 records that the earlier analysis identified by hand.

### 3.2 Changes in how the archive was collected

- **Extraction rules change with site templates.** UT Austin's pages used a different template, and so a different extraction rule, for 80 percent of 2021 articles, all 2022 articles and about half of 2023 articles, before switching back in 2024. UCSB moved from text served by its WordPress interface to page HTML, for 48 percent of articles in 2023 and 97 percent in 2025 and 2026. Different rules can keep or drop captions, pull quotes and bios. No article in the archive comes from the Wayback Machine.
- **Second sources sometimes disagree.** We linked 1,320 articles from 2017 to 2022 (120 per paper, all 11 papers) that exist both in the older legacy files in `data/` and in the archive, and scored both versions with the same local-name lists: the legacy text as stored, and the archive text after removing bios and repeated blocks. Articles were matched on URL, or on year and URL slug where a paper changed its URL format (Cornell, UC Davis).

| Paper | Legacy minus archive | Paper | Legacy minus archive |
|---|---|---|---|
| Cornell | 0.000 | UCSB | -0.001 |
| Dartmouth | -0.002 | UCSD | +0.002 |
| Swarthmore | -0.006 | Oregon | -0.003 |
| UC Davis | +0.012 | Penn | +0.027 |
| UC Riverside | -0.001 | UT Austin | +0.015 |
| UC Santa Cruz | -0.003 | All papers | +0.004 |

  At eight papers the two versions agree within 0.006, including Cornell, whose 2016 to 2019 text currently comes only from the legacy file. At Penn 28 percent of pairs differ by more than 0.05, against 7 percent across all papers. A legacy pre-period compared with an archive post-period at Penn, UT Austin or UC Davis would show a change by itself.
- **Coverage drifts.** The share of dated URLs captured (accepted divided by accepted plus unresolved, from the [coverage reports](../../../docs/opinions/README.md)) is nearly complete at most papers. At UCSD it falls from 0.73 to 0.82 before 2023 to 0.64, 0.58 and 0.57 in 2024, 2025 and 2026, and at UT Austin it dips to 0.79 in 2025. Cornell's archive text is nearly absent for 2016 to 2019 (0.00 for 2016 to 2018, 0.06 for 2019), a gap filled so far by the legacy file, and Penn's is 0.40 in 2016. If missing articles differ from captured ones, the post-period sample changes composition.

### 3.3 Legacy files

All 18 legacy files in `data/` now read with the same six columns (title, url, body, year, month, day). Eight of them (Swarthmore, UC Davis, UC Riverside, UC Santa Cruz, UCSB, UCSD, Oregon, UT Austin) were Git LFS placeholders until Dec 18, 2026, when they were pulled from the repository's LFS store and checked with `git lfs fsck`. Swarthmore has 2,134 articles from 2005 to 2024, UC Davis 5,324, UCSB 8,003 and UT Austin 4,614.

## 4. Feasibility of the designs

- **Writers spanning the release.** About 110 columnists in the current archive wrote at least two pieces on each side of the release: Cornell 24, UT Austin 19, Penn 18, Oregon 11, Dartmouth 10, UC Riverside 10. These are counted from bylines only; their scores are unseen. Design 2 is feasible.
- **Extraction stability.** Median column length is flat across 2010 to 2026 (635 to 773 words). Length alone can miss changes in what the extraction keeps, which is why the direct checks in Section 3 were added.

## 5. Reproducing the checks

The archive audit is reproduced by [`scripts/09_collapse_wild/archive_threats.py`](../../../scripts/09_collapse_wild/archive_threats.py). It prints aggregate tables only, scores only text published before December 2022, and writes per-article scores, the entity cache and its log to `data/derived/09_collapse_wild/`, which is git-ignored so that derived features of the archive are never committed. Archive text stays local and is never sent to outside services or used for training.

## 6. Data needed (for your crawl job)

1. **News sections, 2010 to 2026,** for all current campuses (Cornell, Dartmouth, Penn, UT Austin, UC Davis, UCSD, Oregon, UC Riverside). Required for the local-name lists and Design 1.
2. **Michigan Daily and Daily Tar Heel, opinion and news.** The two early-license campuses for Design 3.
3. **Rest of Wave 1** (Daily Bruin, Badger Herald, The Hoya, The Reveille), opinion and news, as more comparison campuses.
4. **Bylines and section labels** for all of the above.
5. **Collected the same way as the opinion archive.** News should go through the same ingest code as opinion, keep paragraph boundaries and the extraction rule used for each article, and keep the listing title and URL for every dated article that could not be fetched (the missing-article test in the plan's Section 5.4 needs them).
6. **UCSD pending queue** (about 1,000 dated URLs). UCSD's captured share falls from about 0.8 before 2022 to about 0.6 in 2024 to 2026, the largest coverage drift in the archive.
7. **Optional: fall 2020 reopening mode** per campus from public sources (the Chronicle of Higher Education list), to model the COVID topic shock more finely; the College Crisis Initiative dataset requires permission.

## Sources

- Research plan and full reference list: [09_collapse_wild.md](09_collapse_wild.md)
- Archive coverage reports: [docs/opinions](../../../docs/opinions/README.md)
- Earlier analysis of recommendation boxes in the Princeton legacy files: [acl2027_embedding_proposal.md](../../../docs/plans/acl2027_embedding_proposal.md)
- Campus AI-access dates and terms of use: [campus_selection_2026-12-17.md](../reviews/campus_selection_2026-12-17.md)
