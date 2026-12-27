# Did campus opinion writers stop answering objections?

**Keep as a supporting observation about wording.** In comparable Cornell columns, use of “to be sure” or “on the other hand” fell from **6.88% in 2023–24 to 2.40% in 2025–26**. The change was −4.48 percentage points (95% interval −7.98 to −0.98). We cannot tell whether writers answered fewer objections. Changing conventions for introducing an objection, alongside turnover among contributors, could produce this pattern even if the replies stayed the same.

## Reconstructing the December 17 result

The [pilot, §5](../notes/ideas/reviews/argument_diversity_pilot_2026-12-17.md) counted 300–1,500-word columns with **any** match, including “critics” alone. Its saved seven-campus averages for 2013–16, 2017–19, 2020–22 and 2023–26 were 16.4%, 15.8%, 16.3% and 11.7%. Averaging the first three periods gives 16.17%, close to the reported 16%. The 30,849 saved IDs span the whole archive sample. The original filtered denominators and article flags are missing, so the exact pooled change and interval cannot be recovered. The surviving 11-campus table measures hits per 1,000 words. Ten campuses declined between the first and last periods on that measure. **The reported 9 of 11 decline in article shares remains unverified.**

The [review, §2](../notes/ideas/reviews/argument_diversity_pilot_review_2026-12-17.md) required a verb after “critics” and added alternatives including “one might argue.” Its equal-campus means were 13.8%, 13.2%, 14.2%, then 13.3% and 10.2% after splitting the last period at 2025 (5,716, 3,668, 2,172, 1,456 and 1,593 articles).

| 2023–24 to 2025–26 | Change in points | Approximate 95% interval |
|---|---:|---:|
| Seven campuses | −3.03 | −11.59 to +5.54 |
| Omit UC San Diego | +0.23 | −3.62 to +4.09 |
| Also omit UC Davis | +1.48 | −1.36 to +4.32 |

UC San Diego fell from 26.5% to 3.9%, UC Davis from 15.6% to 9.6%. Dartmouth fell 1.4 points. Swarthmore, UC Riverside, UCSB and UT Austin rose 0.7, 3.4, 0.5 and 4.2 points. The two campuses explain the **late swing**. Even without both, 2025–26 was 2.38 points below 2020–22 (−7.57 to +2.81). These t intervals describe variation across a handful of selected campuses using rounded rates.

## Comparing similar columns at Cornell

Cornell is the development campus. Its rebuilt archive supports a separate descriptive check. Of 3,252 cleaned opinion columns, 3,180 had 300–1,500 words. The pilot rule matched 308/2,316 in 2016–22 and 95/864 in 2023–26. Mean hits per 1,000 words fell from 0.185 to 0.154.

| Pilot rule, later minus earlier | Earlier / later articles | Points [95% interval] |
|---|---:|---:|
| All eligible | 2,316 / 864 | −2.30 [−4.98, +0.38] |
| Same topic and genre | 2,313 / 845 | −3.71 [−6.39, −1.03] |
| Also same 200-word length band | 2,175 / 805 | −3.98 [−6.48, −1.49] |
| Same three controls, end in 2024 | 2,009 / 371 | −2.07 [−5.44, +1.30] |
| End in 2025 | 2,111 / 608 | −4.05 [−6.79, −1.31] |
| Start in 2020, end in 2026 | 893 / 733 | −0.02 [−2.97, +2.94] |

We matched archive genre and [20 broad topics](../src/collapse_wild/topics.py) learned before 2022. Shared groups received weights proportional to the harmonic mean of their period counts. Intervals cluster by single writer, treating unresolved or joint bylines separately per article. Clustering by semester gives −6.94 to −1.03 for the length-adjusted estimate. Applying the review rule gives −2.79 [−5.41, −0.17] and using just the two named phrases gives −1.44 [−3.25, +0.37].

**When did wording change?** After seeing the baseline sensitivity, we fixed the weights and retained the same 63 topic, genre and length groups throughout.

| Period | Articles | Pilot rule | Two named phrases |
|---|---:|---:|---:|
| 2016–19 | 1,086 | 17.07% | 6.02% |
| 2020–22 | 744 | 12.12% | 5.81% |
| 2023–24 | 288 | 12.84% | 6.88% |
| 2025–26 | 341 | 9.46% | 2.40% |

The largest broad drop came before 2023 (−4.95 points from 2016–19 to 2020–22, writer interval −8.69 to −1.22, group jackknife −10.11 to +0.20). The two phrases dipped especially in 2025. Unadjusted counts were 11/198, 16/210, 5/251 and 8/205 in 2023 through December 11, 2026. A leave-one-group-out jackknife gives −7.92 to −1.04 points for the late change. These exploratory intervals omit adjustment for multiple comparisons.

**The contributor mix also changed.** Among single-author columns, writers publishing at least five eligible pieces that year supplied 71% before 2023 and 41% afterward. Matching annual output (1, 2–4, 5+) alongside topic, genre and length reduces the late two-phrase estimate from −4.70 (272/312 articles) to −3.05 [−6.43, +0.33] (216/267). Among 22 returning writers weighted equally it was −4.61 [−9.48, +0.26] (113/89). For the broad rule, 30 writers spanned the 2023 boundary (295/160), yielding −0.43 [−9.76, +8.91]. Matching writer, topic and genre left 26 writers (176/92) and −5.22 [−15.65, +5.22]. Turnover remains plausible.

## Does a match mean a writer answered an objection?

A substantive reply supplies evidence, a reason or a trade-off addressing a specific objection. We compared the phrase rule with a local DeBERTa model asking whether the next one or two sentences contradict the objection sentence (probability above 0.5).

| Constructed versions of 12 issues | Phrase hits | Contradiction hits |
|---|---:|---:|
| “Critics argue that” plus reasoned answer | 12 | 0 |
| Same objection, topical continuation only | 12 | 0 |
| Objection quoted without cue, same answer | 0 | 6 |
| Marked objection, bare denial | 12 | 0 |

Removing attribution before scoring recovered all six direct refutations and missed all six trade-offs. A writer can accept a shuttle's cost and explain why safer travel warrants it. Neither method reliably recognizes that answer. The controlled cases establish failure modes by construction.

In 2016–21 Cornell text we sampled one passage per article, 30 from 255 marked candidates and 30 from 835 alternatives with attribution verbs but no pilot cue in the passage. The model flagged 0/30 and 3/30. Swapping continuations across articles produced 1/30 and 3/30. These are unlabeled detection counts. The pilot's 0.93 agreement tested an extractor after sentence changes. [Existing human judgments](../scripts/09_collapse_wild/draw_labels.py) concern novelty and grounding. Neither validates engagement.

## What would change the decision?

[Stab and Gurevych](https://public.ukp.informatik.tu-darmstadt.de/UKP_Webpage/publications/2016/2016_Stab_ArgMinWS.pdf) tested opposing-argument cues in essays. [Crossley, Tian and Wan](https://www.jowr.org/index.php/jowr/article/download/831/872) separate counterclaims from rebuttals. [Breeze](https://www.benjamins.com/catalog/prag.26.1.01bre) studied concession followed by countering in Guardian editorials, and [Musi et al.](https://aclanthology.org/2018.dnd-9.4.pdf) found ambiguous concession cues in online debate. [Steenbergen et al.](https://content.csbs.utah.edu/~burbank/steenbergen2003.pdf) distinguish acknowledgment from valuing counterarguments in parliament. The additional test is longitudinal. Do comparable columns supply fewer reasoned replies, or does the probability of a cue given a reply fall? Stable rates of cues in both answered and unanswered cases alongside fewer human-confirmed replies would support a change in published argument. Stable reply rates alongside falling sensitivity would show how wording shifts distort historical comparisons.

**Smallest check, subject to approval.** Two readers independently review 24 whole Cornell columns locally, four per period (2023–24 and 2025–26) in each of three groups (marked, unmarked with attribution, random remainder). Hide dates, bylines and scores. Record no objection, mention only or reasoned answer, locating both objection and answering reason. Count agreements and inspect disagreements and missed answers. This tests whether readers can distinguish the cases. A trend estimate would need a larger independently sampled, weighted check. No new labels were collected.

## Reproduce locally · 25 December 2026

Run `.venv/bin/python -B plan/check_counterargument.py --cpu` from the repository root. Omit `--cpu` to skip offline model inference. The [script](check_counterargument.py) embeds the saved December 17 aggregates and rules, checks [first-freeze pins](../notes/ideas/09_collapse_wild/freeze/first_freeze_manifest.json), and reads `grounding_v8/cornell_to2026_panel.parquet` and `cache/cornell_to2026_v8.pkl` under `data/derived/09_collapse_wild/`. Seed 20261225. No new held-out outcomes, protected labels, drafting artifacts or GPU runs entered this check. The calendar comparisons do not identify an AI effect.
