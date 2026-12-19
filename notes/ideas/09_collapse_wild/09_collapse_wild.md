# 09. Knowledge Collapse in the Wild: Entity-Grounded Measurement of Local Specificity in Human Writing

Target: ACL 2027, special theme "Homogenization and Knowledge Collapse in LLMs". ARR deadline Jan 4, 2027.
Version 3 (Dec 18, 2026). Version 2 answered every concern raised in review of version 1; Section 10 maps each concern to its fix. Version 3 adds Section 5.4, which handles two threats that come from the archive itself rather than from the writers: page text the writer did not write, and changes over time in how the archive was collected.

## 1. The idea

Two theories predict that reliance on language models could thin what a community knows, by different routes. Peterson (2024) argues that models represent the common center of their training data best, so content produced with them drifts toward that center and the rare, local and personal tails are lost. Acemoglu, Kong and Ozdaglar (2026) argue that AI substitutes for the human effort that produces shared knowledge: when people get tailored answers from AI, they work through their own problems less, contribute less to the community's common stock, and later cohorts inherit less, a loop that can end in collapse. Lab studies show that the first mechanism can operate: AI autocomplete pushed Indian writers toward Western descriptions of their own food and festivals (Agarwal, Naaman and Vashistha, CHI 2025), and co-writing with an instruction-tuned model made essays less diverse because of the text the model contributed (Padmakumar and He, ICLR 2024). The second has support only from activity data on Stack Overflow and Wikipedia, which shows people contributing less but not what content a community loses. Whether either mechanism operates in a real community's writing, over years, has never been tested.

Student opinion pages are an unusually good test bed. Columns are full of knowledge only insiders have: the counseling center's December wait list, the dean's email, the dining contract, the 2 a.m. bus. Every campus paper also runs a news section written by staff under newsroom rules, which gives a built-in comparison on the same campus in the same month. Archives reach back well before ChatGPT. And campuses gave students licensed AI tools at very different times, from Michigan in Aug 2023 to Cornell in 2027.

We ask: **did local knowledge in student opinion writing decline after generative AI arrived, by how much, for which writers, and through which kind of AI use?** We answer with a validated measure of local specificity, scored only on what the writer wrote and checked against changes in how the archive was collected, three identification strategies that fail for different reasons, predictions derived from the two theories that let the data say which mechanism is at work, and model-written versions of real columns that convert any change into an implied share of AI use.

## 2. Theory: two mechanisms of knowledge collapse

### 2.1 Mechanism A: drift toward the common center (Peterson 2024)

Models reproduce the frequent, central content of their training data more readily than the rare tails. When people draft or edit with model help, what they produce drifts toward that center. Local detail is lost inside each piece of writing, even if people write as much as before and put in the same effort. The loss shows up within the writing of the same people as their use of AI rises.

### 2.2 Mechanism B: effort substitution (Acemoglu, Kong and Ozdaglar 2026)

Their dynamic model has five parts:

- **Two kinds of knowledge that work together.** Good decisions need general knowledge, which a community shares, and context-specific knowledge about a person's own situation.
- **Effort produces both at once.** When a person makes the effort to understand their own situation, the same effort produces a "thin public signal" that adds to the community's shared stock. Their example is an engineer who fixes a rare bug: the fix serves the engineer, while a public write-up on Stack Overflow would help many future developers but brings the writer little.
- **Islands and cohorts.** Shared knowledge is pooled only within each island (a community) and passed to future cohorts of short-lived agents. How well an island pools knowledge is its aggregation capacity.
- **Agentic AI replaces effort.** AI hands people tailored answers about their own situation, so they put in less effort. Less effort means thinner public signals, later cohorts inherit less shared knowledge, and with less shared knowledge the return to effort falls further.
- **When collapse happens.** If effort responds strongly to incentives and AI answers pass an accuracy threshold, the community can tip into a steady state in which shared knowledge disappears, even though each person's AI advice is good. Better pooling of shared knowledge always raises resilience. Limiting how precise AI answers are can prevent collapse, which the authors use to motivate information-design regulation.

### 2.3 How the campus maps onto Mechanism B

| Model | Campus study |
|---|---|
| Island | A campus community |
| Short-lived agents in cohorts | Students, who turn over every four years |
| Thin public signal | A student column: the writer works through a local problem, such as the counseling wait list, and the column adds to what the campus collectively knows |
| The island's shared knowledge stock | Local knowledge in the opinion pages, which local specificity measures |
| Aggregate effort | Columns, writers, and local content per column |
| Aggregation capacity | How well a campus pools knowledge: publication frequency, size of the paper, and the news section |
| Agentic AI | Students using models to draft columns instead of working the issue out themselves |
| Information-design regulation | Papers' bans on AI-written op-eds; campus licenses work in the opposite direction by raising access and quality |

Two cautions. First, the model concerns learning effort and decisions, not writing; treating a column as the public signal is our interpretation, though a natural one, since the authors' own example is a public write-up. Second, collapse in the model is a long-run steady state. With about three years of post-ChatGPT data, the study tests the early signs (direction, channels and subgroup patterns), not whether collapse is complete.

The mapping also implies that two kinds of local content should move differently. In the model, AI supplies individual context-specific knowledge, and what thins is the community's shared stock. Campus-specific references (offices, officials, events) belong to the shared stock. Writing about one's own experience is closer to individual context-specific knowledge, which AI can supply or prompt.

### 2.4 Pre-registered predictions

| ID | Prediction | Source | Test |
|---|---|---|---|
| T1 | Local specificity falls in opinion relative to news after spring 2023 | A and B | Design 1 |
| T2 | The same writers' columns become less local while their output holds steady, and columns with stronger AI markers are less local | A | Design 2; dose check |
| T3 | The decline is larger among guest and occasional writers, whose effort responds easily, than among regular columnists with deadlines and editors; their volume also falls more | B (effort responsiveness) | Subgroups; volume outcome |
| T4 | Writers who began after 2023 write less locally than earlier cohorts did at the same stage (for example, in their first semester of columns), beyond any change within writers | B (feedback across cohorts) | Cohort comparison using each writer's first byline |
| T5 | Declines are smaller at campuses with higher aggregation capacity (daily publication, more news per student) | B (aggregation capacity) | Pre-registered heterogeneity |
| T6 | Declines are larger at campuses that models know well, measured by a campus-knowledge probe for each model | B (accuracy threshold) | Heterogeneity using probe scores from the yardstick models |
| T7 | Campus-specific references fall more than lived-experience share | B (which knowledge thins) | Compare primary and secondary outcomes |
| T8 | Declines weaken after a paper bans AI-written op-eds and strengthen after a campus license | B (information design and access) | AI-ban subgroup; Design 3 |

**How the results discriminate.** Within-writer drift toward generic content with steady volume points to Mechanism A. Falling volume, a guest-writer gap, a cohort effect, and protection from aggregation capacity point to Mechanism B. Both can operate together; the designs estimate each channel's share.

**Measuring what the theory leaves unmeasured.** A critique of the Acemoglu model argues that its pivotal parameter, how strongly human effort responds to AI, has not been measured (arXiv 2607.13272). The volume results and the within-writer and cohort comparisons give an early field estimate of that response in a real community.

## 3. Competing predictions (why the answer is not obvious)

It is obvious that a model writing from nothing produces generic text. It is not obvious that a community's writing loses local knowledge when its members use models, because several forces push the other way. The paper states three accounts in advance, each with a distinct signature:

| Account | Mechanism | Signature in the data |
|---|---|---|
| **Collapse** | Writers let models generate content, so output drifts to the center (Mechanism A), or writers put in less effort and contribute less to the shared stock (Mechanism B) | Local specificity falls in opinion relative to news; larger for guest writers; falls within the same writers; tracks AI-exposure markers |
| **Polish** | Writers use models to edit drafts that already contain local detail (in our pilot, polishing left argument content unchanged, 0.19 vs 0.19) | AI style markers rise but local specificity does not change: AI changed how students write, not what they know |
| **Selection** | Writers who would have written generic columns stop writing, as easy questions vanished on Stack Overflow (arXiv 2609.36069) | Column volume and writer counts fall; remaining columns are as local or more local; within-writer specificity unchanged |

Each pattern is a strong, citable finding. The design below is built to tell them apart.

## 4. Contributions

1. **The first field test of knowledge collapse in community writing.** About 13 US campuses, opinion and news, 2010 to 2026, estimated with three convergent designs (Section 6).
2. **A validated measure of local specificity** grounded in each campus's same-year news and scored only on the writer's own text. It is tested for stability of error over time, against planted AI-written columns, and against two artifacts that can fake a trend in any archive-based study of change: page text such as author bios and recommendation boxes, and changes in extraction rules and coverage (Section 5.4). The artifact checks are released as a reusable audit for longitudinal web corpora.
3. **Evidence on which kind of AI use erases local knowledge.** Model-written versions of real columns under three assistance modes (generate from a brief, draft from the writer's notes, polish the writer's draft) show how much local knowledge each mode removes, and convert the observed change into an implied share of each kind of use, which we compare with what students report in national surveys (Tyton Partners 2026: 37% of undergraduates use AI for writing and editing; Inside Higher Ed 2025: 19% have used it to write full essays).
4. **Resources.** A dated, sourced timeline of campus AI rollouts; the measure, planted-test harness, archive audit and analysis code; per-article derived features with URLs; a time-stamped pre-registration.

## 5. Measures

### 5.1 Primary outcome: local specificity

The share of a column's sentences that contain at least one reference only an insider would make: a campus or host-town place, office, official, student group or event. Sentence share is bounded, readable ("38% of sentences mention something only a Cornellian would know") and insensitive to length.

- **Finding references.** Named entity recognition (spaCy transformer model, with GLiNER for types such as student groups and buildings), coreference for "the president" style mentions, and noun-phrase matching for unnamed local detail ("the new swipe system").
- **Deciding what counts as local.** For each campus-year, a list of local names built from that year's news section (with the year before and after for stability): names that recur in campus news and are distinctive against a pooled sample of other campuses' news. Same-year lists keep new names (a new president, a renamed building) from faking a decline. When news is itself scored, lists are cross-fitted: built from one half of the news and applied to the other.
- **A second, list-free version.** A local model labels each entity as campus, town, state or national. It guards against errors in the list method and works if news is missing.
- **Scoring only what the writer wrote.** Author bios, column taglines, contact lines, correction notes and repeated blocks are removed before local names are counted and before local-name lists are built. Section 5.4 explains why this matters and how it is done.
- **Topic handling.** Topics come from a model fit on pre-2022 text only. The total change is split into a between-topic part (writing about different subjects) and a within-topic part (writing about the same subject less locally). The within-topic part is the primary estimand; the total and the split are reported in full. National shocks in 2024 and 2025 (encampments, federal funding actions) mostly move the between-topic part.

### 5.2 Secondary outcomes (Holm-corrected)

- **Lived-experience share.** Sentences reporting the writer's own experience or observation, separated from rhetorical first person by a classifier trained on local-model labels and checked against hand labels.
- **Argument rarity.** Share of a column's claims that are rare across campuses, from the existing extraction pipeline.
- **AI exposure markers.** Published LLM-favored vocabulary and structures, plus a Fast-DetectGPT score. These serve as the first stage: exposure must rise where and when the designs assume.
- **Volume.** Columns and distinct writers per campus-semester, for the selection account.

### 5.3 Validation

1. **Agreement with people, and stability over time.** About 200 columns stratified by campus and year (including post-2022), with dates and bylines removed and order shuffled, hand-labelled for local references. Annotators also mark text the writer did not write (bios, taglines, notes, boxes), which tests the removal step in Section 5.4. We report correlation with the automatic score and, crucially, whether precision and recall differ before and after 2022 or across campuses. Error that drifts over time would bias the result, so equal error is a pre-registered requirement.
2. **Planted adoption.** Real pre-2022 campus-semesters with 10, 30 and 100 percent of columns replaced by model-written versions in each assistance mode. The measure must detect each level; this also gives the smallest detectable effect for each mode.
3. **Discriminant and known-group validity.** A column must score far higher against its own campus's local names than against other campuses' names (swap test), and columns about campus life must score higher than columns about national politics. Both passed on a first run (Section 9).
4. **Sensitivity to real changes in discourse.** The remote semesters of 2020-21 showed that the measure moves with what columns are about: columns about the administration's COVID decisions were more local than other columns in the same semesters. This is why the within-topic estimand and the topic split are required, and why COVID is modelled as a topic shock rather than used as a simple positive control.

### 5.4 Two threats from the archive itself, and how the study handles them

Local specificity counts local names, so anything that adds or removes local names without the writer's involvement can fake a decline or hide one. Checks of the archive on Dec 18, 2026 found two such threats. Both were measured with format and coverage counts for all years and with local-specificity scores for pre-2022 text only, so the post-2022 outcome is still unseen.

**Threat 1: text the writer did not write.** Many papers end each column with an author bio, a column tagline or a contact line, and some pages carry recommendation boxes. This text is dense with local names, for example: "Sara Stober '22 is a senior in the College of Arts and Sciences. Guest Room runs periodically throughout the semester. Comments can be sent to opinion@cornellsun.com." Three findings show why it matters.

- **It inflates the score where bios are common.** At Cornell, Penn and UT Austin, where most columns end with a bio, 12 to 19 percent of the sentences that carry a local reference sit in a bio or a repeated block. Including them raises a paper's average score by 0.019 to 0.026, which is 8 to 16 percent of its level. At the other eight papers the effect is close to zero.
- **Its format changes over time, at one paper right after the release.** Cornell columns ended with a bio in 95 to 99 percent of cases from 2018 to 2023, then in 43 percent in 2025 and 13 percent in 2026. On the pre-2022 figures, that redesign alone would lower Cornell's measured score by about 0.02, roughly an eighth of its level, with no change in what students wrote. Dartmouth moves the other way, from 3 percent of columns with a bio in 2016 to 28 percent in 2025 and 2026, which would hide part of a real decline.
- **Recommendation boxes can do worse.** In the legacy Princeton files, two recurring "Read More" boxes listing January 2025 stories were attached to almost every 2016 to 2024 column, and they were enough to reverse a measured diversity trend ([earlier analysis](../../../docs/plans/acl2027_embedding_proposal.md)). The current archive is free of such boxes (they appear in under 1 percent of article endings), but the news crawl and any legacy text must be checked.

The study handles this threat in five steps.

1. **Repeated-block removal.** A paragraph that appears, exactly or nearly, in three or more articles from the same paper is treated as page text and removed before scoring and before local-name lists are built. Near matches use five-word shingles with a Jaccard similarity of at least 0.75, the archive's existing duplicate rule, with MinHash for speed (Broder 1997). This catches recommendation boxes, standing notices and the recurring bios of regular columnists. On the Princeton legacy text, the detector flags 92 percent of 2016 to 2024 columns and finds the repeated superintendent headline in exactly the 1,890 records that the earlier analysis identified.
2. **End-of-column tagging.** The bio of a one-time guest writer does not repeat, so the last paragraphs of each article are also tagged, first by rules for bios, taglines, contact lines and corrections, then by a small paragraph classifier that uses position, length and a fine-tuned small encoder, trained on the rule labels. This follows the long line of boilerplate detection work that separates main text from page furniture with shallow features (Kohlschütter, Fankhauser and Nejdl 2010). The blinded hand labels (Section 5.3) mark these spans, and the removal must have equal precision and recall before and after 2022.
3. **Furniture placebo series.** The removed text is scored on its own by campus and semester. It should show the layout changes, such as Cornell's 2025 redesign, that the cleaned series does not.
4. **Injection bound.** Following the Princeton experiment, fixed pre-2022 columns are re-scored after attaching real bios and blocks at the rates observed in each later year. The resulting change is the largest shift that layout alone can produce. After removal it must be near zero, and the main estimate is reported next to it.
5. **Anachronism test, once news arrives.** Every local name has a first date in the campus's news. A column that names something first reported after the column's own date contains text added later. The share of such names by year measures any contamination that remains, and a pre-registered ceiling of 0.5 percent of local references must hold.

**Threat 2: the archive changes over time.** A before-and-after comparison assumes the text was collected the same way throughout. In this archive it was not, and some of the changes line up with the release.

- **Extraction rules change with site templates.** UT Austin's pages used a different template, and so a different extraction rule, for 80 to 100 percent of 2021 and 2022 articles and about half of 2023 articles, before switching back in 2024. UCSB moved from text served by its WordPress interface to page HTML in 2025, for 97 percent of articles. Different rules can keep or drop captions, pull quotes and bios.
- **Second sources sometimes disagree.** We linked 1,320 articles from 2017 to 2022 (120 per paper, all 11 papers) that exist both in the older legacy files and in the archive, and scored both versions with the same local-name lists. At eight papers the two versions agree within 0.006, including Cornell, whose 2016 to 2019 text currently comes only from the legacy file. At Penn the legacy text scores 0.027 higher, and 28 percent of its pairs differ by more than 0.05; UT Austin (0.015) and UC Davis (0.012) also differ. A legacy pre-period compared with an archive post-period at those papers would show a change by itself.
- **Coverage drifts.** The share of dated URLs captured is nearly complete at most papers, but at UCSD it falls from about 0.8 before 2022 to between 0.57 and 0.64 in 2024 to 2026, and at UT Austin it dips to 0.79 in 2025. Cornell's archive text is nearly absent for 2016 to 2019, a gap filled so far by legacy files. If missing articles differ from captured ones, the post-period sample changes composition.

The study handles this threat in six steps.

1. **One pipeline.** Every scored text, opinion and news in every year, comes from the same collection code, with the extraction rule recorded for each article. Legacy text is excluded from the primary analyses.
2. **Extractor switches as placebo events.** Each change of extraction rule or template found in the metadata (UT Austin in 2021 and 2024, UCSB and Cornell in 2025, and any others) enters the event study as a placebo date, and extractor fixed effects within each campus absorb shifts in level. A jump at a placebo date comparable in size to the main estimate flags an artifact.
3. **Bridge samples.** Wherever a second source is used, the same articles extracted both ways measure its effect on the score, and a pre-registered rule decides what happens next: a source whose paired difference is within 0.01 may fill gaps (as Cornell's legacy file can for 2016 to 2019), a source that differs by more is used only with a source indicator in robustness checks, and Penn, UT Austin and UC Davis legacy text is never used in the primary analyses.
4. **Coverage floor and weights.** The published [coverage reports](../../../docs/opinions/README.md) give each campus-month a completeness rate. The primary sample keeps campus-months with at least 80 percent of dated URLs captured, inverse-completeness weights serve as a robustness check, and UCSD is also reported separately.
5. **Missing-article test.** Articles that could not be fetched still have listing titles and URL slugs. Local-name hits in titles and slugs are compared between captured and missing articles in the same campus-month. If they differ, Lee bounds (Lee 2009), which trim the captured sample to match the capture rate, bracket the estimate.
6. **Composition held fixed.** Genre (column, guest essay, op-ed, editorial) and length are reweighted to their pre-2022 shares by entropy balancing (Hainmueller 2012), so a change in the mix of pieces is not read as a change in content.

The identification designs do not make these steps unnecessary. Campus-by-month fixed effects remove what hits a whole paper at once, and writer fixed effects remove changes in who writes, but a template change that affects only the opinion section, or only the bios of columnists, survives both. The steps above are aimed at exactly those cases. They also make a contribution of their own: any study that measures change in an archived web corpus faces the same two threats, and the audit is released with the code.

## 6. Identification: three designs that fail for different reasons

**Design 1 (primary): opinion versus news on the same campus in the same month.** Generative AI became available to everyone on Nov 30, 2022, so the first-order shock is national. What differs is exposure by section: opinion pieces are written by individual students and guests with light editing, while news is reported by staff under newsroom rules, and many of these papers ban AI in reporting. At major US papers, opinion pieces are 6.4 times more likely than news from the same outlets to contain AI text (Russell et al., ACL 2026); the Amherst Student's self-audit found more than 30% of 2025-26 opinion pieces flagged and news far less. We estimate the change in opinion local specificity relative to news after spring 2023, with campus-by-month fixed effects. Those effects absorb everything that hits a whole campus paper at once: encampments, federal actions, a quiet year, a smaller staff, COVID. An event study by semester from 2016 shows whether opinion and news moved together before 2023. We verify the exposure contrast in our own data with the first-stage markers. If news also absorbed some AI, the estimate is conservative. The fixed effects absorb collection changes only if both sections are collected the same way, so news is crawled with the same code, in the same pass, with the same removal of non-writer text (Section 5.4).

**Design 2: the same writers before and after.** About 110 columnists in the current archive wrote at least two pieces on each side of the release (Cornell 24, UT Austin 19, Penn 18, Oregon 11, Dartmouth 10, UC Riverside 10; counted from bylines, outcomes unseen). Writer fixed effects remove changes in who writes, which Designs 1 and 3 cannot fully rule out. Searches found no prior within-writer study of content change after ChatGPT; the closest work tracks the writing style of physicists.

**Design 3: staggered campus licenses.** A campus-wide license adds free premium models, privacy cover and institutional endorsement on top of the public tools. Comparing early campuses (Michigan Aug 2023, UNC Feb 2024), middle campuses (UCSD Jun 2025, Dartmouth Dec 2025) and campuses without a license through mid 2026 (Cornell, Penn, UT Austin, the UC campuses, Oregon and others) estimates the added effect of institutional adoption, using a triple difference (opinion minus news, licensed minus not, before and after) and a staggered estimator (Callaway and Sant'Anna). This speaks directly to a live policy question: universities are spending millions on campus licenses.

**Mechanism check (dose).** Within opinion, columns with stronger AI-exposure markers should show lower local specificity if the collapse account holds, and the same specificity if the polish account holds.

**Agreement across designs.** Design 1 fails if opinion and news drift apart for reasons unrelated to AI; Design 2 fails if writers change for other reasons as they age; Design 3 fails if licensing campuses differ in unmeasured ways. A conclusion supported by all three, with the dose check and the archive checks of Section 5.4, is far harder to dismiss than any single design. None of the three designs protects against an artifact that hits one section of one paper at the release date, such as a site redesign that drops author bios from opinion pages; Section 5.4 handles that case directly.

**Inference.** About 13 campuses means few clusters: wild cluster bootstrap, randomization inference over license dates, and leave-one-campus-out estimates. One primary test; secondary tests Holm-corrected.

## 7. Reading the result

- **Magnitude in plain units.** Change in the share of local sentences, and the implied share of AI use in each assistance mode from the planted tests and the yardstick.
- **Benchmark against reported use.** If students report heavy AI use for writing but the implied share of content-generating use is small, the polish account wins, a finding against naive collapse with clear implications for tool design. If the implied share of generation is large and concentrated among guest writers, collapse wins.
- **A null with a bound.** If nothing changes, the planted tests say which levels of each kind of use the data rule out.

## 8. Why this is new and significant

### Closest work and the difference

| Work | What it shows | What this paper adds |
|---|---|---|
| Agarwal et al., CHI 2025 | Autocomplete erases cultural detail in a lab | Same mechanism tested in real community writing over 16 years |
| Padmakumar and He, ICLR 2024 | Model-contributed text lowers essay diversity in a lab | Field evidence, plus which assistance mode erases local content |
| Ansari et al. 2025 (arXiv 2508.06445) | AI-flagged news articles carry fewer named entities; steepest AI rise in college and local news | Place-bound local knowledge in opinion writing, causal designs, validated measure |
| Russell et al., ACL 2026; Amherst audit 2026; GPTZero Dec 2026 | How much AI text appears | What content is lost, and why |
| Martin and McCrain, APSR 2019; LeBrun, Todd and Piper 2024; Jaidka et al. 2023 | Localness of news falls after ownership shocks; entity- and topic-based localness measures | A new shock (AI), community opinion writing, and a localness measure tested for stable error over time, planted adoption, and artifacts of page layout and collection |
| del Rio-Chanona et al. 2024; arXiv 2609.36069 | Stack Overflow lost questions, unevenly | Content change inside writing, separated from selection by Design 2 and the volume outcome |
| Peterson 2024 | Theory: model output drifts to the center of the data, losing the tails | First field test on human text; within-writer test of drift (T2) |
| Acemoglu, Kong and Ozdaglar 2026 | Theory: AI substitutes for the effort that builds a community's shared knowledge, which can tip into collapse; supported so far only by Stack Overflow and Wikipedia activity data | First test of its predictions on a community's content: effort responsiveness, the cohort feedback loop, aggregation capacity and the accuracy threshold (T3 to T8) |
| Moon et al. 2025; Reinhart et al., PNAS 2025 | Model text is less diverse and noun-dense, cross-sectionally | Change over time in human writing |

No public corpus of student newspaper text exists, and no multi-campus study of opinion pages was found.

### Why it matters

- **For the theme.** Most submissions will measure models. This measures whether a human community's knowledge actually thinned, the question the theme exists to answer.
- **For NLP methods.** It offers a validated way to measure knowledge collapse in real text, after our own pilot showed that popular diversity metrics give false alarms (MPD and Vendi rose for reasons unrelated to AI). It also shows, with numbers, how page layout and collection changes can fake a trend in an archived corpus, and gives an audit that other longitudinal studies can reuse.
- **For institutions.** Design 3 tells universities whether buying campus licenses changes what their communities write. The assistance-mode results tell newspapers which AI policies protect local content and tell tool builders what a specificity-preserving assistant must do.
- **Beyond campuses.** Local news, neighborhood forums and civic writing depend on the same kind of knowledge. Campuses are a model system: clear boundaries, deep archives, staggered shocks and a built-in news comparison. The measure and designs transfer directly.

## 9. Evidence gathered so far (pre-ChatGPT data only)

- **Writers spanning the release:** about 110 with at least two pieces before and two after (Design 2 is feasible).
- **Extraction stability:** median column length is flat across 2010 to 2026 (635 to 773 words). Length alone can miss changes in what the extraction keeps, so the direct checks below were added.
- **Archive artifacts (Dec 18, 2026; format and coverage counts for all years, scores for pre-2022 text only).** Details are in Section 5.4.
  - **Bios and repeated blocks** hold 12 to 19 percent of local-reference sentences at Cornell, Penn and UT Austin and raise their scores by 0.019 to 0.026; elsewhere the effect is close to zero.
  - **Cornell's bio rate** fell from 95 to 99 percent (2018 to 2023) to 13 percent (2026), enough to lower its measured score by about 0.02 with no change in content. Dartmouth's rose from 3 to 28 percent.
  - **Recommendation boxes** appear in under 1 percent of archive article endings. In the legacy Princeton text, the repeated-block detector flags 92 percent of 2016 to 2024 columns and recovers all 1,890 records carrying the known January 2025 headline.
  - **Extraction rules** changed at UT Austin (2021 to 2023) and UCSB (2025).
  - **Legacy versus archive text** for 1,320 linked articles across all 11 papers: agreement within 0.006 at eight papers, including Cornell and Swarthmore; legacy scores higher at Penn (0.027), UT Austin (0.015) and UC Davis (0.012). Overall, 7 percent of pairs differ by more than 0.05.
  - **Coverage** is nearly complete at most papers but drifts down at UCSD (about 0.8 to about 0.6) and dips at UT Austin in 2025.
  - The checks are reproducible with `scripts/09_collapse_wild/archive_threats.py`; derived scores stay in the git-ignored `data/derived/` folder.
- **First run of the measure (Dec 18, 2026).** 6,270 opinion columns from 10 campuses, 2017 to Nov 2022, up to 60 per campus-semester. spaCy small-model entities. A campus-year local list built from other columns of the same campus and year (leave-own-column-out) and kept only if the name is at least four times more frequent there than at the other nine campuses. This is a stand-in until news is crawled; the real lists will come from news.
  - **Swap test: strong pass.** Scored against its own campus's list, a column's local share is 10 to 52 times higher than when scored against other campuses' lists (Cornell 0.175 vs 0.007; Penn 0.253 vs 0.007; UT Austin 0.166 vs 0.003). 81% of columns score higher with their own list; 8% score zero on both.
  - **Known groups: strong pass.** Campus-life columns (dining, housing, student government, tuition, deans) average 0.236 local share and national-politics columns 0.115, higher at all 10 campuses (n = 1,074 and 1,440).
  - **COVID: the measure tracks topic.** In fall 2020 and spring 2021, 55% of columns concerned COVID, and those columns were more local than the others in the same semesters (0.177 vs 0.135; higher at 8 of 10 campuses). Excluding COVID columns, the remote semesters show the expected small dip and recovery (lower than before at 6 of 10 campuses, higher again after return at 7 of 10), but the pattern is weak at 60 columns per campus-semester. COVID is therefore treated as a topic shock, which the within-topic estimand handles.
  - **Typical levels.** 10 to 25 percent of sentences in a column carry a campus-specific reference, which leaves ample room to detect a decline.

## 10. Concerns raised in review and how this version fixes them

| Concern | Fix |
|---|---|
| ChatGPT was free to everyone from Nov 2022, so campus licenses are not "access" | Design 1 uses the national release with a section contrast; Design 3 is reframed as the added effect of institutional adoption |
| Only two early-license campuses | Designs 1 and 2 do not depend on them; Design 3 uses randomization inference and is one of three legs |
| Access is not use | First-stage markers by section and time; dose check; assistance-mode yardstick; benchmark against survey-reported use |
| National and campus shocks in 2024-25 | Campus-by-month fixed effects in Design 1; within-topic estimand; topic split reported |
| Topic control may remove part of the effect | Between-topic and within-topic parts both reported |
| Local-name lists go stale | Same-year news lists, with neighboring years for stability |
| News scored with a list built from news | Cross-fitting; list-free model version as a check |
| Measurement error could drift after 2022 | Blinded, year-stratified hand labels; equal error before and after is required |
| Changes in who writes | Design 2 with writer fixed effects; volume outcomes |
| COVID disrupts the baseline | Remote semesters modelled as a topic shock (first run showed COVID columns were more local, not less); within-topic estimand |
| Measure might not detect real change | Planted adoption, swap test (passed, 10 to 52 times), known groups (passed at 10 of 10 campuses), blinded hand labels |
| Yardstick models differ from what students used | Range across model sizes (4B to 20B) with a campus-knowledge probe for each model; a frontier-model condition using brief-only prompts (no archive text) if approved |
| Detector noise | Used only for dose and first stage, alongside lexical markers; per-article scores never released |
| Few clusters | Wild cluster bootstrap, randomization inference, leave-one-campus-out |
| "The answer is obvious" | Three competing accounts with distinct signatures, each publishable |
| Version 1 merged two theories into one sentence | Section 2 separates Peterson's drift mechanism from the Acemoglu, Kong and Ozdaglar effort-substitution mechanism and derives predictions T1 to T8 that tell them apart |
| Page text the writer did not write (bios, taglines, recommendation boxes) carries local names, and its format changes over time | Removal of repeated blocks and end-of-column bios before scoring; furniture placebo series; injection bound; anachronism test once news arrives; removal checked on hand labels (Section 5.4) |
| The archive itself changes: extraction rules, site templates and coverage shift around the release | One collection pipeline for both sections; extractor-switch dates as placebo events; bridge sample for any second source; coverage floor and weights; missing-article test with Lee bounds; genre and length reweighting (Section 5.4) |
| Earlier peeking at post-2022 data | Local specificity never computed on post-2022 text before pre-registration; earlier pilot views (topic diversity, novelty) disclosed |
| Rights | Text stays local and is never used for training; only derived features are released; permission requests to the Daily Pennsylvanian and The Dartmouth |
| Ethics | Aggregate results only; no claims about individual students' AI use |
| News crawl might not arrive | Fallback keeps three legs: Design 2, Design 3, and a genre contrast (guest essays and letters versus editorial boards) with the list-free measure |

## 11. Data needed (for your crawl job)

1. **News sections, 2010 to 2026,** for all current campuses (Cornell, Dartmouth, Penn, UT Austin, UC Davis, UCSD, Oregon, UC Riverside). Required for the local-name lists and Design 1.
2. **Michigan Daily and Daily Tar Heel, opinion and news.** The two early-license campuses for Design 3.
3. **Rest of Wave 1** (Daily Bruin, Badger Herald, The Hoya, The Reveille), opinion and news, as more comparison campuses.
4. **Bylines and section labels** for all of the above.
5. **Collected the same way as the opinion archive.** News should go through the same ingest code as opinion, keep paragraph boundaries and the extraction rule used for each article, and keep the listing title and URL for every dated article that could not be fetched (the missing-article test in Section 5.4 needs them).
6. **UCSD pending queue** (about 1,000 dated URLs). UCSD's captured share falls from about 0.8 before 2022 to about 0.6 in 2024 to 2026, the largest coverage drift in the archive.
7. **Optional: fall 2020 reopening mode** per campus from public sources (the Chronicle of Higher Education list), to model the COVID topic shock more finely; the College Crisis Initiative dataset requires permission.

## 12. Plan to Jan 4

| Dates | Work |
|---|---|
| Dec 18 to 19 | Pre-registration drafted and posted, including the removal rules, the extractor-switch placebo dates and the coverage floor. Measure built and tuned on pre-2022 data. Planted-test and injection harnesses. |
| Dec 19 to 21 | Your crawl (news, Michigan, UNC, Wave 1). Blinded hand labelling of about 200 columns (about 2 to 3 hours). |
| Dec 22 to 23 | Extraction: entities, topics, markers, detector, yardstick generation in three modes. |
| Dec 24 to 27 | Validation gates, then Designs 1 to 3, dose check, subgroups, power. |
| Dec 28 to Jan 2 | Writing. |
| Jan 3 to 4 | Polish, anonymize, submit. |

## 13. Rubric self-score (ARR scale, 1 to 5), assuming the validation gates pass

| Criterion | Score | Reason |
|---|---|---|
| Originality | 4.5 | First field test of knowledge collapse in community writing; new combination of a news-grounded localness measure, three convergent designs, an assistance-mode yardstick and an audit for artifacts of longitudinal web archives |
| Soundness | 4 | Campus-month fixed effects, within-writer design and staggered licenses that fail for different reasons; pre-registered; measure validated against people, planted adoption and known groups; layout and collection artifacts measured and removed before any outcome is seen |
| Significance | 4.5 | Answers the theme's central question on human writing; informative under every account; actionable for universities, newspapers and tool builders |
| Overall | 4 | Main conference |

## References

### Knowledge collapse and homogenization

1. Acemoglu, D., Kong, D., and Ozdaglar, A. (2026). *AI, Human Cognition and Knowledge Collapse*. Working paper, MIT, Feb 20, 2026. [PDF](https://economics.mit.edu/sites/default/files/2026-02/AI,%20Human%20Cognition%20and%20Knowledge%20Collapse%2002-20-26.pdf)
2. Agarwal, D., Naaman, M., and Vashistha, A. (2025). AI Suggestions Homogenize Writing Toward Western Styles and Diminish Cultural Nuances. In *Proceedings of CHI 2025*. [doi:10.1145/3706598.3713564](https://doi.org/10.1145/3706598.3713564), [arXiv:2409.11360](https://arxiv.org/abs/2409.11360)
3. Moon, K., Green, A., and Kushlev, K. (2025). Homogenizing effect of large language models (LLMs) on creative diversity: An empirical comparison of human and ChatGPT writing. *Computers in Human Behavior: Artificial Humans*. [ScienceDirect](https://www.sciencedirect.com/science/article/pii/S294988212500091X)
4. Padmakumar, V., and He, H. (2024). Does Writing with Language Models Reduce Content Diversity? In *Proceedings of ICLR 2024*. [arXiv:2309.05196](https://arxiv.org/abs/2309.05196)
5. Peterson, A. J. (2024). AI and the Problem of Knowledge Collapse. [arXiv:2404.03502](https://arxiv.org/abs/2404.03502)
6. The tragedy of the cognitive commons: collective intelligence beyond AI-induced knowledge collapse (2026). [arXiv:2607.13272](https://arxiv.org/abs/2607.13272)
7. Reinhart, A., et al. (2025). Do LLMs write like humans? Variation in grammatical and rhetorical styles. *Proceedings of the National Academy of Sciences*. [doi:10.1073/pnas.2422455122](https://www.pnas.org/doi/10.1073/pnas.2422455122)

### AI text in news and opinion writing

8. Ansari, et al. (2025). Echoes of Automation: The Increasing Use of LLMs in Newsmaking. In *Proceedings of SBP-BRiMS 2025*. [arXiv:2508.06445](https://arxiv.org/abs/2508.06445)
9. Russell, J., et al. (2026). AI use in American newspapers is widespread, uneven, and rarely disclosed. In *Proceedings of ACL 2026*. [arXiv:2510.18774](https://arxiv.org/abs/2510.18774)
10. The Amherst Student (2026, Apr 15). Letter to the Editor: The Opinion Section has an AI Problem. [amherststudent.com](https://amherststudent.com/article/letter-to-the-editor-the-opinions-section-has-an-ai-problem/)
11. Fortune (2026, Dec 13). 12.5% of guest op-eds at major publications are at least partly AI-written, detection firm says. [fortune.com](https://fortune.com/2026/12/13/ai-op-eds-wall-street-journal-financial-times-gptzero/)

### Measuring how local news is

12. Jaidka, K., Fischer, S., Lelkes, Y., and Wang, Y. (2023). News Nationalization in a Digital Age: An Examination of How Local Protests Are Covered and Curated Online. *The ANNALS of the American Academy of Political and Social Science*. [doi:10.1177/00027162231217873](https://journals.sagepub.com/doi/full/10.1177/00027162231217873)
13. LeBrun, B., Todd, K., and Piper, A. (2024). Buying the news: A quantitative study of the effects of corporate acquisition on local news. *New Media and Society*. [doi:10.1177/14614448221079030](https://journals.sagepub.com/doi/full/10.1177/14614448221079030)
14. Martin, G. J., and McCrain, J. (2019). Local News and National Politics. *American Political Science Review*, 113(2). [Cambridge Core](https://www.cambridge.org/core/journals/american-political-science-review/article/local-news-and-national-politics/C8EEA488A777C37C7987964F8F85AEB5)

### Effects of generative AI on public knowledge and writing

15. del Rio-Chanona, R. M., Laurentsyeva, N., and Wachs, J. (2024). Large language models reduce public knowledge sharing on online Q&A platforms. *PNAS Nexus*, 3(9). [doi:10.1093/pnasnexus/pgae400](https://doi.org/10.1093/pnasnexus/pgae400)
16. The Uneven Decline of Collective Knowledge Production: Evidence from Stack Overflow After Generative AI (2026). [arXiv:2609.36069](https://arxiv.org/abs/2609.36069)
17. Impact of ChatGPT on the writing style of condensed matter physicists (2024). [arXiv:2408.17325](https://arxiv.org/abs/2408.17325)

### Student AI use surveys

18. Inside Higher Ed (2025, Aug 29). Survey: College Students' Views on AI. [insidehighered.com](https://www.insidehighered.com/news/students/academics/2025/08/29/survey-college-students-views-ai)
19. Tyton Partners (2026). *Listening to Learners 2026*. [tytonpartners.com](https://tytonpartners.com/listening-to-learners-2026/general-ai-use/)

### Methods

20. Bao, G., Zhao, Y., Teng, Z., Yang, L., and Zhang, Y. (2024). Fast-DetectGPT: Efficient Zero-Shot Detection of Machine-Generated Text via Conditional Probability Curvature. In *Proceedings of ICLR 2024*. [arXiv:2310.05130](https://arxiv.org/abs/2310.05130)
21. Broder, A. Z. (1997). On the resemblance and containment of documents. In *Proceedings of Compression and Complexity of Sequences 1997*. [doi:10.1109/SEQUEN.1997.666900](https://doi.org/10.1109/SEQUEN.1997.666900)
22. Callaway, B., and Sant'Anna, P. H. C. (2021). Difference-in-Differences with multiple time periods. *Journal of Econometrics*, 225(2), 200 to 230. [doi:10.1016/j.jeconom.2020.12.001](https://doi.org/10.1016/j.jeconom.2020.12.001)
23. Hainmueller, J. (2012). Entropy Balancing for Causal Effects: A Multivariate Reweighting Method to Produce Balanced Samples in Observational Studies. *Political Analysis*, 20(1), 25 to 46. [doi:10.1093/pan/mpr025](https://doi.org/10.1093/pan/mpr025)
24. Kohlschütter, C., Fankhauser, P., and Nejdl, W. (2010). Boilerplate detection using shallow text features. In *Proceedings of WSDM 2010*. [doi:10.1145/1718487.1718542](https://doi.org/10.1145/1718487.1718542)
25. Lee, D. S. (2009). Training, Wages, and Sample Selection: Estimating Sharp Bounds on Treatment Effects. *Review of Economic Studies*, 76(3), 1071 to 1102. [doi:10.1111/j.1467-937X.2009.00536.x](https://doi.org/10.1111/j.1467-937X.2009.00536.x)

### Data sources

26. College Crisis Initiative, Davidson College. COVID-19 Data Dashboards. [collegecrisis.org](https://collegecrisis.org/covid-19-data-dashboard/)
27. Campus AI-access dates (about 30 institutions, each with its source): [campus_selection_2026-12-17.md](../reviews/campus_selection_2026-12-17.md)
28. Archive coverage reports (annual and monthly counts, quality statistics, limitations): [docs/opinions](../../../docs/opinions/README.md)
29. Earlier analysis of recommendation boxes in the Princeton legacy files: [acl2027_embedding_proposal.md](../../../docs/plans/acl2027_embedding_proposal.md)
