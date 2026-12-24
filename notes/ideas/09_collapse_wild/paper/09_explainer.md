# Companion explainer for paper draft 1

*Proposal 09, written Dec 23, 2026, the day of the first freeze. It goes with [paper_draft_1.md](paper_draft_1.md) and [results_by_state.md](results_by_state.md). It summarizes the plan documents and aggregate logs; when it and the plan disagree, the plan in [09_experiments.md](../09_experiments.md) wins.*

This document is for a researcher who is new to the project and wants to follow it from the question to the decision rule. It also makes the case, with its weak points, for sending the paper to the ACL 2027 theme track on homogenization and knowledge collapse. Every number below carries a label that says where it comes from:

- **Cornell development**: computed on the development campus, which may use text from after the release because it is not part of the field test.
- **Pre-release held-out**: computed on Dartmouth, Penn and UT Austin text published before 2022. The code refuses to read their later text before the single frozen run.
- **Simulation**: computed on simulated worlds built from the pre-2022 held-out series, with known planted effects.
- **Rewrite diagnostic**: computed on local-model rewrites of pre-2022 columns, scored for grounding only.
- **Archive metadata**: counts of articles, formats and coverage that compute no grounding or novelty score.

None of these is a held-out outcome. The held-out field results do not exist yet, and nothing here should be read as one.

---

## 1. The question

Knowledge collapse is the worry that when people can get cheap answers from language models, the knowledge that circulates narrows, and rare local knowledge thins out first. Most evidence so far comes from two places. Lab studies have people write with an assistant and find that their texts grow more alike. Counts of AI-style wording show that assistants are now common in published writing, news and opinion included. Neither kind of evidence says whether published writing still adds anything to what was already known.

This project studies that question in student newspapers. A campus paper keeps a dense, dated record of a small community: its offices, buildings, groups, officials and events. When a student column says something about one of those entities, we can check whether the paper had already said it. The project measures two things:

- **Grounding** measures whether a column refers to entities that the campus record documents.
- **Entity-grounded novelty** ("novelty") measures whether a statement about such an entity adds something the paper's recent news and opinion had not already published.

The two can come apart. A model given a few old articles can name the right clinic and dean while adding nothing new. The paper measures that gap first in a benchmark against human judgments (Study 1), then in a controlled drafting experiment (Study 2), and finally in a frozen, held-out comparison of opinion with news on the same campuses before and after ChatGPT (Study 3). "Contribution" is the theory's word for what a column adds; the measured outcomes are always called grounding and novelty.

---

## 2. Contributions and how they fit the theme track

### 2.1 What the theme call asks for

The ACL 2027 call names a special theme, "Homogenization and knowledge collapse in LLMs". In paraphrase, it invites empirical, theoretical, survey and position work on whether language models produce low-diversity responses, repetitive structures and convergence on narrow solutions. Its listed topics are (1) metrics and methodologies for assessing homogenization, cultural flattening and knowledge collapse, (2) the mechanisms that could cause these trends, such as training data, alignment, decoding and objectives, with mitigation, (3) exploration versus convergence in generative models, (4) human versus model diversity, including epistemic diversity, (5) cross-linguistic homogenization, and (6) language models and ideological polarization. Theme papers can be long or short. The fallback area is Computational Social Science and Cultural Analytics.

### 2.2 The candidate contributions

| Contribution | What exists on Dec 23 | Theme topic | Fit |
|---|---|---|---|
| **Entity-grounded novelty and its human benchmark (Study 1).** A sentence-level measure of whether a statement about a documented local entity is new relative to the community's own 24-month record, tested against about 340 hand labels, three simpler measures, AlignScore and a local Qwen3 8B judge. | Scorer features on Cornell. On constructed contrasts the excess-similarity feature separates record paraphrases from first news reports with AUROC 0.956 (MiniLM) and 0.961 (MPNet) **[Cornell development]**. All label sets are drawn. No human label, threshold or gate result exists yet. | Topic 1, metrics and methods for knowledge collapse. | Strong in kind, unproven in evidence until B1 is scored. |
| **Controlled drafting study (Study 2).** For the same column, a local model drafts from rule-built notes alone, from notes plus three passages from the campus record, and from notes plus record and older passages; partial adoption and four polish strengths complete the set. | 200 pre-2022 columns, three local models, 3,400 realistic generations plus 400 robustness generations, all scored for grounding **[rewrite diagnostic]**. Novelty scores, the C1 to C4 checks and the 60 human claim-survival pairs are pending. | Topic 2, mechanisms; topic 4, human versus model diversity. | Moderate. It studies a usage mechanism, what a model keeps from a writer when given the record, while the call lists training, alignment and decoding. |
| **Held-out field test (Study 3).** Opinion relative to campus-beat news, same campus and month, at three held-out campuses, 2014 to 2026, decided by rules frozen before any post-release held-out outcome is computed. | Rule A, the scoring unit, M = 0.874, the snapshots and the reference pool were frozen on Dec 23 (tag `v8-first-freeze-2026-12-23`). Simulations and an end-to-end dry run exist **[simulation; pre-release held-out]**. No field result exists. | Topic 1 (trends) and topic 4 (diversity in human writing). | Strong in question, weak in expected power. |
| **Archive audit.** A set of checks showing how page layout, missing coverage and site redesigns can imitate a change in writing, with the cleaning rules that answer each. | Format counts across 11 papers, legacy-match gaps, 1,320 paired legacy and archive versions of the same article across 11 papers, a Cornell injection test **[archive metadata; Cornell development]**. Cleaning is frozen. | Topic 1, methodology for any longitudinal claim about homogenization. | Moderate as a contribution of its own; strong as support for the other three. |

### 2.3 A plain judgment of each

**The measure and benchmark.** This is the paper's strongest claim on the theme. The call asks for metrics that assess knowledge collapse, and most existing metrics score diversity in the surface of a text (lexical variety, embedding spread, detector rates). Novelty ties a statement to a dated record, which lets it separate "names the right things" from "adds something". The weak point is that, today, the only evidence that it works comes from constructed contrasts on Cornell: model paraphrases of record sentences against first reports of new events. Real boundary cases (a follow-up story that adds one detail, a column that restates a dean's quote in new words) are harder. If B1 fails, the benchmark still reports where archive-based novelty works and where simpler tools do as well, which is a useful negative result for the theme, but the headline becomes weaker. One annotator labels everything, which limits what the paper can say about agreement between readers.

**The controlled drafting study.** It answers a question the theme cares about: when an assistant drafts from a writer's notes and is handed passages from the community record, does the draft keep the writer's new local statements or replace them with restatements of the record? Because both conditions get the same notes, the comparison isolates what the record passages do. The weak points are that the drafting models are small (4B and 8B parameters, run locally because article text may not leave the machine), that the notes are built by rule and only approximate what a writer brings, and that "mechanism" in the call mostly means causes inside the model. The fit to topic 2 is therefore partial. The study also says nothing about how often students work this way.

**The field test.** It applies the theme's question to human writing in the wild, and its design (two freezes, one held-out run that pauses for the last labels) is unusual for this literature. The weak points are power and identification. With three campuses, the frozen grounding rule returned a decline in 78% of simulated worlds when a decline of 1.0 log point was planted, and in 29.5% at 0.5 **[simulation]**, while the realistic drafting modes at 10% to 30% adoption imply declines of a few hundredths of a log point at most **[rewrite diagnostic]**. An inconclusive result ("counts neither way") is therefore the likeliest single state for grounding even if a real effect exists. The comparison is observational and relative to news, and it can say nothing about any person's use of AI.

**The archive audit.** It is the most transferable part for anyone who measures trends in web-collected text. A recommendation box that attaches recent headlines to older pages, or a redesign that removes author bios, can move a local-name score as much as the effect being sought. Reviewers may see the audit as engineering rather than a contribution. It reads best as a short section with one figure and a pointer to the full checks in an appendix.

**Overall.** The paper belongs in the theme track if it is framed as a measurement paper with an application frozen in advance: a way to test for knowledge collapse in the human record, checked against people and against controlled drafts, then applied once to held-out campuses. Framed as a field finding, it depends on a result that may well be inconclusive, and the Computational Social Science and Cultural Analytics area would be the more natural home. The draft takes the first framing.

### 2.4 What the paper cannot claim

- **No model training.** The study trains and fine-tunes nothing, so it says nothing about model collapse from training on generated text (Shumailov et al., 2024) or about how alignment narrows model outputs (Kirk et al., 2024).
- **Small local drafting models.** Qwen3 4B, Gemma 3 4B and Qwen3 8B are not the tools students used. Study 2 shows what these models do under these prompts and inputs. Hosted assistants cannot be given the same inputs, because the papers' terms keep article text on the machine, and the exploratory hosted comparison was dropped on Dec 23.
- **Observational field test.** The field comparison is opinion relative to news on the same campus and month. A relative decline can come from thinner opinion, richer news or both, and news may itself use assistants.
- **No individual claims.** The paper reports aggregates only. It makes no claim about any person's AI use and releases no per-article or per-writer score. The measure is not valid for judging one article.
- **New relative to one record.** Novelty means new relative to the same paper's previous 24 months. A statement can be new to that record and old to the world, or retrieved from a university web page.
- **A null or inconclusive field result is a real possibility**, and the paper is written so that it still makes its measurement and controlled contributions in that case.

---

## 3. What we have learned so far

These are the findings a reader in this area would not expect. Each gives its numbers, its sample, its date and its status.

**3.1 Counting campus names says almost nothing about whether a statement is new.** Among Cornell opinion sentences credited with a local reference under the older name measure, 98% to 100% named an entity that Cornell news had already mentioned before the column's date, in every era from 2016 to mid-2026. Credited sentences with no previously reported name were at most 0.001 of all opinion sentences. *Cornell development; notebook-era measure; Dec 20. Status: the motivation for novelty.* Names enter the list through reporting, so most listed names have been reported before, and a count of names cannot stand in for new knowledge.

**3.2 Local-model drafting keeps or adds documented names in most conditions.** Measured as distinct documented entities per word, rewrite over original:

| Mode | Qwen3 4B (200 columns) | Gemma 3 4B (200) | Qwen3 8B (150 held-out) |
|---|---|---|---|
| Notes only | 0.893 | 0.864 | 1.025 |
| Notes plus record passages | 0.971 | 1.063 | 1.087 |
| Notes plus record and older passages | 0.989 | 1.085 | 1.012 |
| Partial adoption | 0.838 | 0.726 | 0.863 |
| Light polish | 1.002 | 1.006 | not run |
| Persuasive polish | 0.999 | 1.088 | not run |

*Rewrite diagnostic; all realistic rewrites scored on Dec 23; columns from 2016 to 2021. Status: grounding only; novelty, C1 to C4 and human survival labels pending.* Adding record passages to the same notes raised grounding in all three models (from 0.893 to 0.971, from 0.864 to 1.063 and from 1.025 to 1.087). Partial adoption, where the model rewrites one or two paragraphs, lowered it in all three. The unit matters for one model: counting grounded sentences instead of distinct entities, Qwen3 8B's drafts with record passages fall slightly below its notes-only drafts (0.833 against 0.861), while distinct-entity counts are higher with the record in all three models. If a model given the campus record keeps the names and drops the writer's new statements, grounding does not change. Study 2 uses novelty to detect that failure.

**3.3 The unit rule fired, and the primary unit became distinct documented entities with word-count exposure.** The rewording suite inserts one generic sentence after every third sentence. That filler moved the grounded-sentence share by −0.0175, while the realistic content-generating modes moved it by −0.0098 to −0.0153. The frozen rule switches units when any rewording shift exceeds a quarter of the smallest content shift, so it fired. *Rewrite diagnostic; Dec 22 to 23. Status: frozen.* A share of sentences can fall because a model adds sentences, with no change in content. One caveat matters for reviewers: word-count exposure also moves when words are added or cut. Concise polish cut words by a third (ratio 0.673) and raised entities per word by 41% (ratio 1.409). The frozen rule handles padding through a required sign check on the raw per-piece count, which filler does not move, but the suite has not yet been rerun on the per-word unit itself (Section 7, item 9).

**3.4 Cornell's removal of author bios would fake part of a decline.** The share of Cornell columns ending with a bio fell from 80% to 11% in April 2025, and among the same 26 writers from 81% to 12%, so the template changed while the writers stayed the same. Attaching one real bio raised a column's uncleaned score by 0.015 in sentence share, about 30% of the average writer-only score. At the 2026 bio rate, layout alone would lower the uncleaned opinion score by 0.012, about the size of the notebook-era opinion-minus-news estimate (−0.014). Uncleaned text gave −0.021 for that estimate and cleaned text −0.014. Dartmouth moved the other way, from 3% of columns with a bio in 2016 to 27% to 28% in 2025 and 2026. *Archive metadata (bio rates, all years) and Cornell development (injection and estimates, Dec 19 to 20). Status: every score is computed on cleaned writer text; the page-text hand labels were dropped on Dec 23 because cleaning is frozen and the bio experiment already measures this threat.*

**3.5 A pre-2022 reference made national names look local, and bare campus names flipped the sign.** When the "common elsewhere" reference came only from other campuses' pre-2022 text, the Cornell list counted Israel, Gaza and Hamas as Cornell names in 2024. A same-year reference removed them. Separately, keeping bare names such as "Cornell" and "Ithaca" on the list turned the notebook-era estimate from −0.014 to +0.016. *Cornell development; Dec 19 to 20. Status: both rules frozen.*

**3.6 The sign of a Cornell estimate depended on the scale and on the trend assumption.** In the version 7 rerun, Cornell's opinion-relative-to-news grounding in the less-search period was +0.41 log points (SE 0.13) on the proportional scale and −0.003 (SE 0.022) on the linear scale, against the full pre-release period. In a scratch fit, the same within-topic contrast was +0.240 log points assuming the pre-release trend stopped and −1.070 projecting it as a straight line. Opinion had gained on news throughout 2016 to 2022. *Cornell development; Dec 20 to 21; standard errors from about 11 academic-year clusters at one campus. Status: motivated the single Poisson scale, the trend-robust rule and plotting both sections.*

**3.7 A relative measure can move because news moved.** Cornell news grounding jumped in fall 2023, from 4.5% to 7.5% of sentences in the version 8 panel (6.8% after topic reweighting), with longer articles and about twice the crisis intensity. *Cornell development; Dec 21. Status: unresolved.* This is the reason both sections are always plotted and the reason a news-only jump is the weak point of the frozen rule (Section 3.9).

**3.8 Why UC San Diego was dropped.** Its thinnest three-year news window held 271 articles, about 135 stories per half-list, against a floor of 550 stories per half-window that the list-size experiment supports. Its annual news ran from 80 to 240 articles. *Archive metadata and pre-release list experiment; Dec 21. Status: decided; its text still enters the reference sample that decides whether a name is common elsewhere.* At 550 stories per half-window, list reliability exceeded 0.99 for both sections at all four paper campuses; Dartmouth's thinnest window (555 stories) clears the floor by five stories.

**3.9 The frozen field rule detects only large declines, and the rule it replaced detected none.** In 200 simulated worlds per scenario, built from the real pre-2022 held-out series in the primary unit, rule A returned a decline in this share of worlds:

| Scenario | Three campuses | Five campuses (two noise stand-ins) |
|---|---|---|
| No effect | 0% | 0% |
| Planted decline of 0.2 log points | 5.5% | 22% |
| Planted decline of 0.5 | 29.5% | 79% |
| Planted decline of 1.0 | 78% | 94% |
| Two-semester crisis | 0.5% | 6% |
| Bending trend | 2% | 9% |
| Jump in news only | 9.5% | 52% |
| Realistic drafting modes at 10% or 30% adoption | 0% to 0.5% | 0% to 0.5% |

*Simulation; Dec 23; files `heldout/simulation_rules_v8_distinct.json` and `_five.json`. Status: rule A frozen.* The rule it replaced required the interval at the frozen M (0.874) to exclude zero; it returned a decline in no world in any scenario, including a planted decline of 1.0. That result is why the author chose rule A on Dec 22, with the breakdown value reported as the headline sensitivity. The five-campus column uses two stand-ins built from Penn and UT Austin noise and no UC Davis or Oregon outcome.

**3.10 The smallest effect of interest makes "no effect" unreachable for grounding.** Under the plan's rule (the least destructive realistic mode with a net decline in Qwen3 4B, at 10% adoption), the interim smallest grounding effect is 0.003 log points, from drafting with record passages (ratio 0.971). *Rewrite diagnostic; Dec 23; fixed at the second freeze. Status: interim.* No design with three to five campuses has 80% power at that size, so a null grounding result will read "counts neither way", reported with its interval.

**3.11 The curvature allowance and the expected interval width.** The frozen M for grounding is 0.874 in the primary unit (bootstrap 5th to 95th percentile 0.63 to 1.14; campus values 0.707 to 0.902). The spread of campus placebo contrasts, 0.123 log points, implies one-sided 97.5% half-widths of 0.31 with three campuses, 0.20 with four and 0.15 with five, before any trend allowance. *Pre-release held-out; Dec 22 to 23. Status: frozen.*

**3.12 The volume prediction failed.** An earlier version predicted fewer opinion writers after release. Relative to news, new opinion writers rose at all three held-out campuses (+0.11, +0.56 and +0.65 log points at Dartmouth, Penn and UT Austin), and the share of pieces by one-time writers rose at all four paper campuses (for example from 21% to 39% at Dartmouth). UT Austin's newsroom shrank by about half, which inflates its relative figure. *Archive metadata; counts seen on Dec 20, before either freeze. Status: descriptive only. The newcomer test T5 that would have needed selection bounds because of it was dropped on Dec 23.*

**3.13 Archive gaps run in opposite directions at two campuses.** Legacy matching finds 29% to 33% of Penn's 2015 to 2017 opinion articles missing from the archive (545 of 3,233 over 2014 to 2023), and 13% to 23% of Dartmouth's 2020 to 2023 articles. *Archive metadata; Dec 21. Status: a thinned-record sign check and a leave-out-Dartmouth sign check are required for a novelty decline.* Missing older articles make older statements look new and push measured novelty downward over time. Missing recent articles can hide a decline.

**3.14 The first stage moves with drafting and hardly with polish.** The word-frequency mixture (after Liang et al., 2024) recovers planted content-generating rewrites with a slope of 0.93 to 0.95 and polish with a slope of 0.05. With the realistic drafting modes added to the reference, the content slope falls to about 0.48, which suggests that realistic drafting keeps much of the writer's vocabulary. Cornell's opinion-minus-news mixture share rose by +0.017 (SE 0.015) in the less-search period and +0.146 (SE 0.024) in the more-search period. *Cornell development and rewrite diagnostic; Dec 22. Status: the six original modes are the frozen reference; the realistic slope converts a change into shares only.*

**3.15 Novelty features separate constructed contrasts but not yet real boundaries.** On Cornell, 295 of 300 model paraphrases of record sentences kept the entity name. Excess similarity separated them from 300 first reports of new events with AUROC 0.956 (MiniLM) and 0.961 (MPNet); trigram overlap alone reached about 0.81 and similarity to the placebo record alone about 0.46. The median excess similarity was 0.465 for paraphrases and 0.069 for first reports (MPNet). *Cornell development; Dec 21 to 22. Status: no human labels, encoder choice or thresholds yet.*

---

## 4. Methods as a tutorial

### 4.1 Three time windows

Three different windows of time appear in the method, and most confusion comes from mixing them up (Figure 14).

![Three time windows around a column published in October 2019.](../images/fig14_windows.svg)

*Figure 14. The name list for a column published in October 2019 uses campus news from 2018, 2019 and 2020, and other campuses' opinion from the same years as the reference. The earlier record is the campus's news and opinion in the 24 months before the column, ending the day before it. Later staff news in the 12 months after the column can corroborate a new statement.*

- **The list window** is three calendar years of campus news around the column's year (the previous, current and following years, shifted inward at the ends of the archive). It decides which names count as documented local entities. Because it reaches into the following year, a name can qualify partly because of later coverage. Grounding therefore measures reference to the documented record, which can include coverage that came after the column.
- **The earlier record** is the 24 calendar months of the same paper's cleaned news and opinion before the column, through the day before. It decides whether a statement is new. It keeps quotations, since a column that repeats what a dean told the paper adds nothing.
- **The corroboration window** is the 12 months of later staff news after the column. It can support a new statement after the fact. It never changes whether the statement counted as new.

### 4.2 A constructed column

The worked example below is constructed. It follows the form of pre-2022 columns in the archive but paraphrases no particular article, and its names are invented (Figure 15). This document cannot quote or paraphrase a real column, because article text never reaches a hosted model; the author can substitute a paraphrase of a real pre-2022 column that names no student.

![A constructed column scored step by step.](../images/fig15_worked_example.svg)

*Figure 15. Seven sentences of an invented column about counseling waits, and its bio. Five name a listed entity. Against the invented earlier record, two add a new statement: one through a changed number, one with no close match in the record, which later news corroborates. The first-person experience is set aside.*

**Step 1. Clean the page.** The last sentence on the web page is a bio: "the writer is a junior on the Student Assembly." It names a campus entity, so if it stayed it would add a grounded sentence the writer did not write as part of the argument. Cleaning removes it, along with taglines, contact lines, standing notices and any paragraph repeated in three or more articles from the same paper (five-word shingles, Jaccard similarity of at least 0.75, MinHash with 128 permutations). The end-of-column rules look at the last three paragraphs of 90 words or fewer. They are fixed rules, because the papers' terms rule out training a classifier on their text.

**Step 2. Find candidate names.** A pretrained spaCy transformer splits the text into sentences and proposes entity strings (people, organizations, facilities, places and events). Names are normalized: lowercased, with titles, leading articles, possessives and punctuation removed.

**Step 3. Check the local list.** "Halvorsen Counseling Center" and "Student Assembly" count only if they are on the campus-year list. To build the list, campus news articles are grouped into stories (articles within 14 days that are near duplicates or share two rare names). The stories are split into two fixed halves. From each half, the same number of stories is drawn in every window, set by the campus's thinnest window and never below 550, and this is repeated over 20 draws. A name enters a draw's list if it appears in at least three of the drawn stories and is at least four times as common there as in a reference sample of 40 opinion pieces per campus and year from every other campus, from the same years. A local Qwen3 8B model labels each list name as campus, town, state or national; the primary list keeps campus and town names and excludes the campus's own name, its short name, its host town, its state and the paper's title. News is scored with the list built from the other half of the stories, so that an article never helps build the list it is scored against; opinion gets the average over both halves.

**Step 4. Score grounding.** Five of the seven cleaned sentences name a listed entity, so the grounded-sentence share is 5/7. The primary unit counts distinct documented entities in the piece (two here) with the word count (700) as exposure. Sentences 5 and 7 name nothing local and count toward neither measure.

**Step 5. Compare with the earlier record.** Each grounded sentence is compared with record sentences that mention the same entity, with every name masked so that the shared name cannot decide the match. Sentence 1 says the wait list hit three weeks; the record already says so, so it repeats the record. Sentence 2 says the center took 23 days to book in December; the closest record sentences say 10 days, so the changed number makes it new. Sentence 3 repeats the Assembly's request, which news reported. Sentence 4 is the writer's own experience (first-person singular subject, an event verb in the past, a named campus entity); it counts toward grounding but is set aside from novelty and reported separately, because news prose has no comparable first-person series and model-written anecdotes are hard to tell apart from real ones. Sentence 6, about the listening line's hours, has no close match in the record, so it is new. Novelty is 2/7, and the novelty yield, new statements over grounded sentences eligible for novelty, is 2/4.

**Step 6. Look for corroboration.** In the 12 months after the column, an independent staff news story reports that the listening line has no evening hours. That supports sentence 6. A later story that only names the Student Assembly would corroborate the name and nothing else. Corroboration is a separate report: it adds evidence that a new statement was true, and it cannot say who supplied it.

### 4.3 The formulas, and where each tends to go wrong

**Grounding, sentence unit.** With $S$ cleaned sentences and $G$ of them naming at least one primary-list entity, grounding is $G/S$. Pieces with fewer than three cleaned sentences are left out.
*Why:* it is the simplest reading of "refers to the documented record".
*Where it goes wrong:* it falls when a model adds generic sentences, with no change in content (Section 3.3).

**Grounding, primary unit.** For piece $i$, $D_i$ is the number of distinct primary-list entities in its cleaned text, averaged over the list draws (and both halves for opinion), and $w_i$ is its word count. The field model treats $D_i$ as a count with exposure $w_i$.
*Why:* the distinct count does not change when sentences are split or pronouns are replaced by names.
*Where it goes wrong:* entities per word rises when a model cuts words and keeps names (concise polish raised it by 41%) and falls when filler is added. The raw per-piece count, which filler leaves unchanged, is a required sign check for any decline.

**Novelty.** Let $E$ be the grounded sentences set aside as first-person experience and $N$ the remaining grounded sentences that the rule scores as new. Then

$$
\text{novelty} = \frac{N}{S}, \qquad \text{yield} = \frac{N}{G-E}, \qquad \frac{N}{S} = \Bigl(\frac{G}{S} - \frac{E}{S}\Bigr)\times \frac{N}{G-E}.
$$

If $G = E$, novelty is zero and the yield is undefined for that piece. In the field model, yield uses novelty counts with eligible grounded counts as exposure.
*Why:* the decomposition shows whether a change in novelty comes from fewer local references or from a smaller share of them being new.
*Where it goes wrong:* invented, recalled or retrieved details look new if the record lacks them, which pushes measured novelty up; a thin record makes old statements look new. The primary unit for novelty under the fired unit rule is distinct new statements per piece with word-count exposure; how "distinct" is defined for statements is still to be fixed in the novelty commit.

**Excess similarity.** For a statement $s$ about entity $e$, let $R_e$ be the record sentences that mention $e$ and $P_e$ an equal number (at most 200) of name-masked sentences from a fixed other campus's record in the same months, about an entity of the same type and tier (the placebo record). With a pretrained sentence encoder $f$ applied to name-masked text,

$$
x(s) = \max_{r \in R_e} \cos\bigl(f(s), f(r)\bigr) \;-\; \max_{p \in P_e} \cos\bigl(f(s), f(p)\bigr).
$$

*Why:* an entity with a long record gives more chances for a close match by accident. Two sentences about unrelated dining halls can look similar because both discuss opening hours. Subtracting the best placebo match removes that background similarity.
*Where it goes wrong:* a placebo entity of the wrong kind leaves too much or too little background; claims spread across two sentences are missed.

**Trigram share.** The share of the statement's content-word trigrams (sequences of three content words, after masking) that appear in $R_e$.

**Decision.** A statement is new by the first route that applies:
1. no same-entity sentence in its 24-month record (an *early mention* if the entity first appears in the campus's text on or after the piece's date, otherwise *absent*);
2. *dissimilar*: $x(s) < t_x$ and trigram share $< t_3$;
3. *changed number*: it carries a normalized number or date that none of the three closest record sentences carries ("two weeks" and "14 days" match after normalization).

The two thresholds are fitted jointly on Cornell development labels to maximize balanced accuracy on news follow-ups that either add to a story or restate it, subject to rejecting at least 90% of record paraphrases written by Qwen2.5 3B, a model separate from the drafting models. The encoder (MiniLM-L6-v2 or MPNet-base-v2) is chosen by AUROC on the same labels. Everything is committed on Dec 25, before any comparison with test labels.
*Where it goes wrong:* the early-mention route is exposed to tagging errors and invented names; the number route can fire on a typo. Every route is reported separately, and the decline test is repeated without the changed-number route.

**Corroboration.** A new statement is corroborated if, among the ten closest sentences in a fixed number of later staff news articles within 12 months, a natural-language inference model finds one that supports it, with all normalized numbers and dates matching. Pieces by the same author, news about an opinion piece or its author, shared eight-word sequences and stories within 14 days that share two names are excluded. Through mid-2025, every piece has a full window.
*Where it goes wrong:* true claims that news never picks up stay uncorroborated, and an assistant's claim found elsewhere can be corroborated.

### 4.4 Thresholds and gates

| Quantity | Value | Why the study needs it | Status |
|---|---|---|---|
| List rule | at least 3 distinct stories; at least 4 times the reference rate; 550 stories per half-window; 20 draws | keeps names that the campus record documents and other campuses rarely mention | frozen Dec 23 |
| Cleaning | 5-word shingles, Jaccard ≥ 0.75, repeated in ≥ 3 articles; last 3 paragraphs of ≤ 90 words | removes text the writer did not write | frozen |
| Unit rule | switch if any rewording shift exceeds 0.25 of the smallest content shift | keeps the unit from moving with padding | fired Dec 22 |
| Earlier record | 24 months before the piece; coverage floors per section | defines "new" for this study | rule frozen at Dec 25 commit |
| Novelty thresholds | $t_x$, $t_3$ fitted on Cornell; at least 90% of paraphrases rejected | separates new statements from restatements | Dec 25 |
| B1 gate | in each of three arms: AUROC ≥ 0.75, precision ≥ 0.70, recall ≥ 0.50; one-sided 90% lower bound on precision ≥ 0.60 in each 100-item arm | decides whether novelty enters the field test | frozen Dec 23 |
| Grounding gate | precision ≥ 0.70 and recall ≥ 0.50 in both eras | checks grounding against hand labels | frozen Dec 23 |
| C3 polish | both count intervals within ±10% of the original at every strength | sets the polish floor for the field rule | frozen Dec 23 |
| Smallest effect | the least destructive realistic mode with a net decline, at 10% adoption | sets the equivalence margin | rule frozen; value Dec 27 |
| Power for "no effect" | at least 0.8 at the smallest effect | keeps a null from reading as equivalence | frozen |
| Breakeven for a novelty rise | above 37% (survey share of undergraduates using AI for writing and editing) | guards against model-supplied content | frozen |
| Levels | T1a and T1b one-sided 0.025 each; T2 one-sided 0.0125 (first step of the frozen Holm family, with the dropped T5 to T7 entering as gated); first stage one-sided 0.05 | fixes error rates before the run | frozen; family trimmed Dec 23 |
| Critical t for T1a, T1b | 4.30, 3.18, 2.78, 2.57 for 3, 4, 5, 6 campuses | the campus-level test has G − 1 degrees of freedom | frozen |

### 4.5 The field design

**Design 1.** For each held-out campus, a Poisson model predicts the qualifying count of each piece with its exposure:

$$
\mathbb{E}[\text{count}_i] = \text{exposure}_i \times \exp\bigl(\alpha_{\text{campus}\times\text{month}} + \gamma_{\text{campus}\times\text{section}} + \kappa\,\text{opinion}_i \times \text{crisis}_{cs} + \delta_{\text{semester}}\,\text{opinion}_i\bigr).
$$

The campus-by-month terms absorb anything that hits both sections in the same month. The crisis slope $\kappa$ is fitted on 2016 to 2019 and held fixed, so a semester full of protests can move opinion and news differently. The opinion-by-semester terms $\delta$ trace the gap; they are normalized to average zero over fall 2021, spring 2022 and fall 2022 (December 2022 dropped), and the remote semesters of 2020 and 2021 get their own free terms. The confirmatory contrast $\beta$ is the mean of $\delta$ over spring 2023, fall 2023 and spring 2024 (the period of less search), and $100(e^\beta - 1)$ is the percent change in the opinion-to-news rate ratio. News is restricted to campus beats, its quoted speech is removed paragraph by paragraph, and it is reweighted within campus and semester to opinion's pre-2022 topic mix. Each campus has equal total weight within each section.

*Why a ratio of ratios:* if the opinion rate goes from 5% to 6% while the news rate goes from 10% to 12%, the ratio stays at one half although the gap in percentage points grows. The ratio matches the multiplicative hypothesis and keeps zero counts. The linear estimate and raw counts are reported beside it.

**The campus-level test.** Each campus gives one contrast $\beta_c$, and the decision uses a t-test on those $G$ numbers with $G-1$ degrees of freedom (Ibragimov and Müller, 2010). It stays valid when shocks persist within a campus. With three campuses it has two degrees of freedom, so the one-sided 0.025 critical value is 4.30.

**The trend-robust limit.** Opinion and news may already have been drifting apart. Under the smoothness class of Rambachan and Roth (2023), the slope of that drift can change by at most $M$ per semester. For each campus, the estimate adds a weighted sum of pre-release effects whose weights cancel any straight line, chosen using a week bootstrap within the campus; the pooled limit averages the campus centers, uses their spread across campuses with a $t_{G-1}$ critical value, and adds the mean worst-case bias at $M$. At $M = 0$ the bias term vanishes and the limit allows a straight-line trend in each campus and nothing more. The **breakdown value** is the largest $M$ at which the interval still excludes zero.

**The centered placebo gate.** The real three-semester-against-three contrast is compared with the same contrast at every placebo date whose windows end before spring 2020 (seven dates for a series that starts in spring 2014). Each campus's contrasts are centered by subtracting the mean of its placebo contrasts, which removes a straight-line drift. A directional result must lie beyond every centered placebo.

**Rule A.** A decline (or rise) requires all four: the campus-level test rejects; the straight-line ($M = 0$) one-sided 97.5% limit lies beyond zero; the real contrast lies beyond every centered placebo; and the required variants keep the sign. For grounding the variants are the raw per-piece count with no exposure, the sample without flashpoint topics, the sample without unusually high-crisis semesters (when at least two less-search semesters survive), the sample without Dartmouth, and the news-based name reference. Novelty adds a fixed-size record, a news-only record, a record thinned to the missing-article profile and a version without the changed-number route. The breakdown value, the limit at the frozen $M$ and the 90% interval at $M$ are reported with every result and decide nothing.

*Where it goes wrong:* a jump confined to news moves the gap in the same way as an opinion decline (9.5% false declines with three campuses, 52% with five, Section 3.9). The claim table therefore limits any decline to "relative to news" when news's own first stage rises or its corroborated share falls.

### 4.6 The six states and the claim table

![The six states of a test, in the order they are checked.](../images/fig18_states.svg)

*Figure 18. Each test takes the first state whose criterion holds. Gated and unread tests enter their families with p = 1.*

The claim table then reads the states of the first stage and the tests from the top and uses the first matching row:

| Row | Condition | Permitted headline |
|---|---|---|
| 1 | No relative first-stage rise in less search | Describe post-release changes and the largest compatible decline. |
| 2 | Primary and newcomer designs give opposite directional results on the same outcome | Cannot occur after Dec 23 (T5 dropped, entered as gated). |
| 3 | T1a declines and T1b rises | Mixed: fewer documented references, more new-looking statements. |
| 4 | T1b rises | Opinion puts forward more new local content relative to news. |
| 5 | T1a and T1b decline | Opinion mentions less of the record and adds less relative to news. |
| 6 | T1b declines, T1a outside the decline state, T2 declines | The period pattern consistent with recycling or better-informed models. |
| 7 | T1b declines and T1a outside the decline state | Opinion adds less relative to news; report the actual grounding state. |
| 8 | T1a declines | Opinion mentions fewer documented entities relative to news. |
| 9 | T1a, T1b and T6 all show no effect | Cannot occur after Dec 23 (T6 dropped, entered as gated). |
| 10 | All other combinations | Field evidence is inconclusive; give campus estimates and bounds. |

One qualifier applies across rows: news exposure or falling news corroboration limits a claim to "relative to news". Rows 2 and 9 can no longer occur, and row 10 is the expected row if no large change occurred. The paragraphs the paper will use for each state are drafted in advance in [results_by_state.md](results_by_state.md).

### 4.7 The three studies in brief

**Study 1** labels 340 novelty items: 100 Cornell development items (50 news follow-ups at story-cluster boundaries and 50 general local statements), 100 pre-release held-out items (including 20 student quotes), 40 Qwen3 4B rewrites and 100 post-release held-out items. The last arm is drawn inside the frozen run, which pauses before computing any aggregate; the author labels the items, commits the file with a checksum, and the run resumes. Each item shows the target sentence with up to 20 earlier record passages found by same-entity lookup, BM25 and dense retrieval, with dates and formatting normalized and scores hidden. Other label sets cover claim survival (60 pairs), named and unnamed local reference (120) and repeat consistency (40), and a second reader labels 50 pre-release items if one is available. The five baselines are local-name count, unrestricted embedding similarity to the record, trigram overlap on the BM25 top ten, AlignScore on those ten, and Qwen3-8B as a judge given the reader's context. The corroboration and page-text samples and four further baselines were dropped on Dec 23 ([scope decision](../09_experiments_appendix.md#scope-decision-dec-23)).

**Study 2** draws 200 columns of 400 to 1,200 words from 2016 to 2021, 50 from each paper campus, with a fixed seed. Cornell's 50 are for development and the other 150 are the test set. Notes are built by rule: every sentence with a listed name, a number or a date, plus the first sentence of each paragraph, kept word for word in order (39% to 54% of sentences by campus). The checks C1 to C4 are fixed: C1 tests whether adding record passages lowers the novelty count while the grounding count is no lower; C2 whether notes drafting and partial adoption each lower net novelty relative to the original; C3 whether every polish strength keeps both counts within 10%; C4 whether the change in novelty tracks human claim survival better than name counts, unrestricted embedding novelty and n-gram novelty. The checks use paired comparisons on the 150 test columns, column-bootstrap intervals with campus effects and Holm correction at 0.05.

**Study 3** is described in Section 4.5. Its co-primary tests are T1a (grounding) and T1b (novelty) in the less-search period. T2 (novelty yield from less to more search) is tested one-sided at 0.0125. The newcomer, spoken-quote and distinctiveness tests (T5 to T7), the descriptive writer analyses (T3, T4) and the exploratory analyses were dropped on Dec 23, before any held-out outcome was computed, because with three to five campuses they had almost no power ([scope decision](../09_experiments_appendix.md#scope-decision-dec-23)).

---

## 5. Figures: which to reuse, and whether their captions still match

| Figure | Use | Caption check against version 8 |
|---|---|---|
| fig01_overview | explainer, talks | Matches. |
| fig02_mechanisms | explainer, related work | Matches the theory section. |
| fig03_predictions | appendix | Mostly matches. Its footnote cites "Section 2.6", which no longer exists after the proposal was renumbered. |
| fig04_accounts | explainer | Matches. |
| fig05_local_specificity | explainer | Drawn for the sentence unit (2/5 = 0.40). The primary unit is now distinct entities per word; the figure is still right as an illustration of the sentence unit, which is reported beside it. |
| fig06_pipeline | replaced by fig15 in the paper | The box "on the same-year campus news list?" is inaccurate: the list uses three years of news, and only the reference is same-year. The figure also omits the corroboration window. |
| fig07_topic_split | appendix | Matches. |
| fig08_archive_threats | paper Appendix C | Matches. |
| fig09_bio_rates | paper Appendix C | Matches; data are format counts from the Dec 19 audit log. |
| fig10_designs | explainer | Matches; Design 2 says "about 50 continue", and the current count is 49. |
| fig11_yardstick | explainer only | Illustrative slopes order "notes plus record" as the steepest loss of novelty. That is C1's prediction, untested, so the figure should not appear in the paper before Study 2 is scored. |
| fig12_reading | not reused | A simplified tree from an earlier version. It omits claim rows 2, 3, 4 and 9, and its leaf "A bound ... (likeliest)" anticipates an outcome. Use fig18 and the claim table instead. |
| fig13_plan | not reused | Lists "UC Davis and Oregon news", while the task list on Dec 23 records Oregon and Swarthmore crawls (UC Davis and UCSB failed). Rewrites are shown running to Dec 27; they finished on Dec 23. |
| fig14_windows (new) | paper Section 4, explainer | Drawn for version 8. |
| fig15_worked_example (new) | paper Section 4, explainer | Constructed column with invented names. |
| fig16_rewrite_grounding (new) | paper Section 6 (Study 2) | Rewrite diagnostic, grounding only, from `rewrites/mode_summary_v8.csv`. |
| fig17_rule_a_simulation (new) | paper Appendix E; its numbers are in Section 7 | Simulation, from `heldout/simulation_rules_v8_distinct*.json`. |
| fig18_states (new) | paper Appendix I, explainer | Drawn from `reading_rule.py`. |

All figures are drawn by `scripts/09_collapse_wild/make_figures.py`, which reported no overflow or overlap warnings on Dec 23. `paper/build.sh` converts the ones the paper uses to PDF.

---

## 6. Glossary

- **Documented entity**: a named campus or town entity on the campus-year list built from campus news stories.
- **Grounding**: the rate of documented local references; primary unit distinct documented entities per piece with word-count exposure.
- **Novelty**: the rate of statements about documented entities that the 24-month record does not already contain.
- **Novelty yield**: new statements over grounded sentences eligible for novelty.
- **Placebo record**: same-month sentences about an entity of the same type and tier at another campus, used to estimate background similarity.
- **Less search / more search**: spring 2023 to spring 2024, and spring 2025 onward; fall 2024 is the transition.
- **Rule A**: the frozen decision rule for a directional result (campus test, straight-line limit, centered placebo gate, required sign variants).
- **Breakdown value**: the largest curvature allowance $M$ at which the trend-robust interval still excludes zero.
- **First stage**: the estimated share of AI-modified text in opinion relative to news, from a word-frequency mixture.
- **B1**: the human-label gate novelty must pass in each of three test arms before it enters the field test.

## 7. Open points found while drafting

These are places where the sources disagree or leave a choice open. None was changed in the plan documents; the paper draft follows the most recent source and marks the rest.

1. **Candidate campuses.** Resolved Dec 23: every campus eligible at the second freeze enters the pool. Oregon, Northwestern and Wisconsin are the remaining candidates; UC Davis, UCSB, UC Riverside and Swarthmore are no longer pursued. The first-freeze packet still names UCSB with Oregon, as a record of that day.
2. **Proposal Section 4** still says no simulated run reached a decline even at 1.0 log points. That describes the old rule. Under rule A the rate is 78% with three campuses.
3. **Rounding of simulation rates.** The experiments plan gives 7% false declines under a news-only jump (sentence unit); the packet gives 10% (primary unit); the JSON gives 9.5%. The packet's 6% and 1% are 5.5% and 0.5% in the JSON. The paper uses the JSON.
4. **Record coverage floor.** The proposal says at least 90% of dated URLs each month; `coverage.py` uses 0.95 over 24 months, 0.90 over the last 6 months and a news presence floor of 0.25. The paper follows the code.
5. **`designs.py` docstring** still calls the sentence-count exposure primary.
6. **Smallest effect.** The evidence file gives 0.014 log points for record-plus-outside drafting (sentence unit, Dec 22); the experiments plan and `sesoi_grounding_v8.json` give 0.0146 for partial adoption in the sentence unit and 0.003 for drafting with the record in the primary unit. The paper uses 0.003, marked interim.
7. **Novelty's primary unit.** "Distinct new statements per piece" is not yet defined, nor how a sentence naming two entities is handled.
8. **B1's continuous score.** The score used to compute AUROC (excess similarity, a combination with trigram share, or a route indicator) is not named.
9. **Unit rule and the per-word exposure.** The rule was checked only on the sentence share. Distinct entities per word also move under filler and concise polish; only the raw-count sign check covers padding. Rerunning the perturbation suite in the primary unit would settle it.
10. **Old figure captions** (Section 5): fig03, fig06, fig10, fig11, fig12 and fig13.
11. **Prompt provenance.** The realistic rewrites were generated from tagged code before the prompt freeze; the packet records the template hashes.
12. **Check C1's "no lower" condition.** The plan requires that adding record passages leave the grounding count no lower, but it does not say which test or margin decides "no lower". The paper marks it as a placeholder.
13. **Number of news campuses.** The validated news snapshot has six campus folders, but UC Riverside's holds only 3 articles. The evidence file and the packet say the export covers five campuses, and the paper says five.

## 8. Sources

[09_proposal.md](../09_proposal.md), [09_experiments.md](../09_experiments.md), [09_evidence.md](../09_evidence.md), [09_analysis_tasks.md](../09_analysis_tasks.md), [freeze/first_freeze_packet.md](../freeze/first_freeze_packet.md), the reference implementation in `src/collapse_wild/` and the aggregate files under `data/derived/09_collapse_wild/` named beside each finding.
