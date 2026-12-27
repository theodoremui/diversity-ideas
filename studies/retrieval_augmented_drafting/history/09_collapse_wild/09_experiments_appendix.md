# Detailed experiment protocol

The [experiment guide](09_experiments.md) explains the designs in plain language. This appendix retains the version 8 procedures, including the test labels used by the code and open discrepancies. For later decisions and the exact frozen artifacts, see the [first-freeze packet](freeze/first_freeze_packet.md).

<a id="scope-decision-dec-23"></a>

## Scope decision, December 23, 2026

The author narrowed the study on December 23 to what a main-track ACL paper needs, before any held-out outcome after the release was computed. Where older text below conflicts with this section, this section wins. The paper reports these removals as a stated change to the plan.

- **Study 1 keeps** the 100 Cornell development items, the three test arms (100 pre-release, 40 rewrites, 100 post-release), the 40 repeat labels, the 120 local-reference labels, and a second reader on 50 pre-release items when one is available. It compares novelty with five baselines: local-name count, unrestricted embedding similarity, trigram overlap with the BM25 top ten, AlignScore on those ten, and a Qwen3 8B judge.
- **Study 2 keeps** C1 to C4, the 20 claim-survival columns, all three models and the second-wording set, all already generated.
- **Study 3 keeps** T1a, T1b, T2 and the first stage, the rule A sign variants, and the wording variants the frozen grounding code already computes.
- **Campuses.** Every campus eligible at the second freeze enters the pool. Oregon, Northwestern and Wisconsin are the remaining candidates. Swarthmore, UC Riverside, UCSB and UC Davis are no longer pursued.
- **Dropped:** T5, T6 and T7 (they enter the frozen claim code as gated with p = 1, which leaves T2 at its frozen level of 0.0125, and claim rows 2 and 9 can no longer occur); T3, T4 and E1 to E6; the five diagnostic modes; the hosted (frontier) comparison; entity density, DeBERTa inference, SummaC and the Gemma judge as Study 1 baselines; the original-dependent metrics in Study 2; the page-text and corroboration label samples (the automatic corroboration step stays in the scorer); the wild score bootstrap and new wording variants for novelty; the calibrated-share calculations; and the status check of missing legacy URLs.
- **Why.** With three to five campuses the dropped tests have almost no power (the Holm step needs a critical t of 6.21 with three campuses), none of their code existed, and none of the other items can change a conclusion. The papers' terms keep article text off hosted models, so the hosted comparison could not repeat Study 2.

## Study specifications

### 6.1 Study 1: the measure against people and simpler measures

**Question and sample.** Can the scorer tell a new local statement from a restatement of earlier reporting? Use 100 Cornell development items and three held-out evaluation arms. The test arms contain 100 pre-release items including 20 student quotes, 40 Qwen3 rewrites, and 100 post-release items. Draw the last arm inside the frozen run and stop before computing any aggregate. The author labels locally against retrieved passages, with scores hidden. The one-human protocol records repeat-label consistency and agreement with a local model as separate quantities. A second reader labels 50 pre-release items when one is available. [Label protocol](09_proposal_appendix.md#54-validation-and-the-human-benchmark-study-1).

**Comparison and outcome.** On the same test items, compare [entity-grounded novelty](09_proposal_appendix.md#52-co-primary-outcome-2-entity-grounded-novelty) with five baselines: local-name count, unrestricted embedding similarity to the record, trigram overlap with the BM25 top ten, AlignScore on those ten, and Qwen3 8B as a judge given the labeler's context. Report AUROC, average precision and F1, bootstrap intervals, ablations and labeled failure modes. The gate evaluates absolute performance, while the benchmark reports relative performance.

**Decision and fallback.** Use the [exact B1 thresholds and grounding gate](09_proposal_appendix.md#54-validation-and-the-human-benchmark-study-1) in every specified arm, including the precision lower bound in the two larger arms. Grounding and the novelty diagnostics have their own checks. Commit the novelty code before any comparison with test labels or scoring of held-out rewrites. Evaluate the first two arms before the second freeze and apply the frozen pass/fail branch after the logged pause for the third. Failure of B1 gates T1b and T2. See the [state rules](#state-rules), [freeze and run procedure](#freeze-and-run-procedure), and [quote fallback](09_proposal_appendix.md#53-other-outcomes-and-covariates).

### 6.2 Study 2: a controlled drafting study

**Primary experiment (C1).** Compare (a) with (b) for the same column and model. Ask whether adding campus-record passages reduces the count of new local statements while preserving the count of documented references. Use the human annotations below to see which writer claims survive and what the drafts add.

**Sample and input construction.** Draw 200 columns or guest essays of 400–1,200 words published in 2016–21 with a fixed seed, 50 each from Cornell, Dartmouth, Penn and UT Austin. Use Cornell for development and the other 150 for testing. The draw also contains 50 UC San Diego columns excluded from analysis. Objections to use of a paper's text remove its columns under the [rights procedure](#12-ethics-rights-and-release). Build ordered notes by retaining verbatim every sentence with a campus-list name, a number or a date, plus the first sentence of each paragraph. This preserves sentences eligible for the primary name-based score. The reconstructed notes may omit unnamed local details or context elsewhere in the text.

| Condition | Input or edit |
|---|---|
| (a) Notes only | Draft from the rule-built notes. |
| (b) Notes plus record | Add three paragraphs retrieved by BM25 using the title as the query, within the [earlier record](09_proposal_appendix.md#52-co-primary-outcome-2-entity-grounded-novelty). |
| (c) Notes plus record and outside text | Add the same three paragraphs plus two older campus paragraphs outside that record. |
| Partial adoption | Replace one or two paragraphs using the surrounding text. Preserve the opening paragraph. |
| Polish | Use light grammar/spelling, clarity and flow, persuasive, and concise prompts, all directing the model to preserve content. |

Condition (c) samples a narrower set of outside sources than live web search. Conditions (a) and (b) test the effect of supplying the retrieved passages under the specified prompts. Neither input forces the assistant to discard the writer's claims.

**Outcomes and displacement.** Score each original and rewrite for grounding and novelty counts and shares, novelty yield, new-name rate, name counts and entity density, AI style markers, length and sentence count. A net drop means more novelty sentences were lost than added under the scoring rule. A stable count can hide replacement of one original claim with a different new one. Report what was retained, lost and added. Match each local statement against the original, shown sources and earlier record using the inference model and corroboration thresholds. Record support from the writer, the record, outside paragraphs or no located source, and check later news for the last category. A match identifies available support and may leave the model's actual source unknown.

For 20 held-out originals, the author marks original new local claims, whether each survives under (a), (b) and (c), and whether added statements match the notes, supplied sources or neither. These 60 pairs provide human evidence for displacement. For example, fewer original claims surviving in (b) together with more restatements of the supplied record supports the displacement interpretation of a C1 net decline. Keep survival and source evidence visible if it diverges from the net counts. [Grounding](09_proposal_appendix.md#51-co-primary-outcome-1-grounding-documented-local-reference), [novelty and corroboration](09_proposal_appendix.md#52-co-primary-outcome-2-entity-grounded-novelty), [human label protocol](09_proposal_appendix.md#54-validation-and-the-human-benchmark-study-1).

**Local models.** Run the pretrained models locally in 4-bit form with fixed prompt templates. Commit the prompts with the first freeze and use a second wording and sampling seed on a 40-column subset. Qwen2.5 3B paraphrases used to calibrate novelty are separate from the drafting models.

| Model | Planned coverage |
|---|---|
| Qwen3 4B, primary | All modes on the full study sample, with the named-brief diagnostic on its specified subset. |
| Qwen3 8B, size check | The three drafting conditions and partial adoption on the held-out columns. |
| Gemma 3 4B, family check | The three drafting conditions, partial adoption, light polish and persuasive polish. |

The operational schedule specifies the [compute fallbacks](#10-plan-to-jan-4). The stated replication rule and the listed modes differ for C3. See [Protocol discrepancies](#protocol-discrepancies-for-the-author).

**Diagnostics and hosted comparison (dropped December 23).** The five diagnostic modes and the hosted comparison are not run further and enter no result. The partial diagnostic output stays on disk unused. Hosted assistants cannot receive the study's inputs without sending article text off the machine.

#### Drafting checks and consequences

Use paired comparisons on held-out columns from the primary model. Obtain 95% intervals from a column bootstrap with campus fixed effects and apply Holm correction across C1–C4 at 0.05. The plan requires the other local models to retain the sign before a check is reported as a finding. Their coverage differs by mode. Finish the decision about replication scope before freezing the protocol.

| ID | Criterion | Consequence |
|---|---|---|
| C1 · Record passages and displacement | Per-column novelty is lower in (b) than (a), with grounding count no lower. | Cite the controlled result in the recycling interpretation if supported. If C1 fails, the recycling row cannot cite Study 2 as evidence of displacement. |
| C2 · Net loss | Notes-only drafting and partial adoption each reduce novelty count relative to the original, counting additions. | A failing mode supplies no calibrated share. |
| C3 · Polish equivalence | At every strength, both count intervals lie within ±10% of the original and style markers rise. | A failure adds the polish floor to the field novelty decline rule. |
| C4 · Tracking the human labels | Spearman correlation with human survival is stronger for change in novelty count than for the three simpler measures. | If it fails, show the best simpler measure alongside every field novelty estimate. |

For C4, the simpler comparisons are local-name counts, unrestricted embedding novelty and n-gram novelty. Compare correlations by paired bootstrap over columns. Sampling uncertainty with 60 pairs can obscure small performance differences. The experiment identifies what the tested model–prompt combinations do to the supplied material. Student adoption, tools, and knowledge are outside its direct measurement. Narrow the claim if losses shrink in the larger-model condition.

<a id="63-study-3-the-pre-registered-field-test"></a>

### 6.3 Study 3: the held-out field test

**Co-primary field tests (T1a and T1b).** Compare the change in opinion with the change in campus news within campus and month. T1a tests whether opinion came to mention documented campus entities less often relative to news. T1b tests whether opinion contributed fewer new statements about those entities relative to news. Both target the less-search period and use the same field comparison. The writer and quote analyses address separate questions.

[Eligibility and periods](#eligibility-and-periods) · [Primary design and estimand](#primary-design-and-estimand) · [Secondary and descriptive analyses](#secondary-and-descriptive-analyses) · [Inference](#inference) · [Decision rules](#decision-rules) · [Freeze and run procedure](#freeze-and-run-procedure)

#### Eligibility and periods

Develop on Cornell. An eligible held-out campus has news and opinion collected with the same collector, reaches the pre-release minimum list size, and has its news snapshot validated by the second freeze. The [list-size experiment](09_analysis_tasks.md#stage-1-before-the-first-freeze-dec-21-to-22) supports a proposed 550-story floor per half-window. Dartmouth, Penn and UT Austin are in the validated news snapshot. Oregon was checked on December 25 and fails the coverage rule after the release, so it does not enter. Northwestern and Wisconsin, added on December 23 as backups in case Dartmouth or Penn refuses permission, are not in the main run; they serve only under the replacement rule below. Every campus eligible at the second freeze enters the pool. UC Davis, Swarthmore, UC Riverside and UCSB are no longer pursued (December 23). UC San Diego lacks sufficient news for list construction. Its text and the opinion-only archives can contribute to the cross-campus name reference under the [reference sampling rule](09_proposal_appendix.md#51-co-primary-outcome-1-grounding-documented-local-reference). Papers that object are removed under the ethics protocol. Work with fewer than three eligible holdouts is estimation only.

**Replacement rule (added December 24, fixed at the second freeze).** If a campus in the frozen pool withdraws because its paper refuses permission, at any time, its text is deleted and every result is recomputed without it. The frozen code is then applied, unchanged, to replacement campuses in this order: Wisconsin, then Northwestern, one replacement for each campus withdrawn. A replacement counts only if its archive meets the same eligibility rules: both sections collected with the same collector, the coverage rule and the list floor met, the snapshot validated, and terms that allow the use. For Study 3, its post-release outcomes are computed only in a run of the same frozen procedure, with its own pause for the author's post-release B1 labels before any aggregate. For Study 1, its B1 items are drawn by the frozen draw code and labelled by the author before any score on that campus is compared. For Study 2, its columns are drawn and drafted with the frozen prompts and models. The paper reports the results both without the withdrawn campus and with the replacement, and names the change. A campus that does not meet the rules is skipped. With no eligible replacement, the recomputed results without the withdrawn campus stand, and fewer than three held-out campuses makes Study 3 estimation only. A replacement is not a choice made after seeing results, because the order and the rules are fixed before the held-out run.

Start the held-out grounding series in spring 2014 if both sections reach 90% annual coverage in every year from 2013 through 2015, otherwise in spring 2016. Start novelty in the first semester with a complete qualifying record, with spring 2016 supported at Dartmouth, Penn and UT Austin and earlier dates possible if the coverage audit permits. Cornell starts in 2016 for grounding and spring 2018 for novelty. Follow the proposal's [monthly archive floor](09_proposal_appendix.md#55-two-threats-from-the-archive-itself-and-how-the-study-handles-them) and [stricter record eligibility](09_proposal_appendix.md#52-co-primary-outcome-2-entity-grounded-novelty).

| Period or reference | Dates and use |
|---|---|
| Public release | November 30, 2022. Omit December 2022 from the article event study. |
| Remote period | Spring 2020 through spring 2021. Keep on the calendar grid with its own effects. |
| Primary normalization | Fall 2021, spring 2022 and fall 2022 excluding December. Mean effect zero over these terms. |
| Less search | Spring 2023 through spring 2024. Primary outcome window. |
| Transition | Fall 2024. Separate from the two main T2 periods. |
| More search | Spring 2025 onward. |
| First-stage baseline and crisis fitting | 2016–19. The first-stage time series omits all of fall 2022. |

The [search timeline](09_proposal.md#24-retrieval-a-route-that-can-hide-both-kinds-of-loss) describes relative availability. Some assistants offered retrieval early. The period split also overlaps changes in model versions, people and campus events. The less-search window is closest to the reference periods, so a projected pre-release trend can drift less, and widespread retrieval has less opportunity to mask a change. Lower use in this window can also reduce power. Report the all-post-release average with equal prominence.

#### Primary design and estimand

**T1a · Documented references and T1b · New local statements.** Use the same sample and model for each eligible outcome. Compare columns and guest essays with campus-beat staff news selected by URL rules fixed from pre-release pages. Remove whole paragraphs containing quoted speech from scored news prose. Keep quotes in the earlier record and for the quote analysis. Reweight news within campus and semester to opinion's pre-2022 topic mix. Report unweighted and all-subsection news, a version also removing opinion quotes, and the share of grounding from single-story names by era. Follow the [scoring and cleaning rules](09_proposal_appendix.md#51-co-primary-outcome-1-grounding-documented-local-reference) and their [archive checks](09_proposal_appendix.md#55-two-threats-from-the-archive-itself-and-how-the-study-handles-them). Discovery routes differ across sections, which makes their archive coverage and extractor audits consequential.

Fit the Poisson conditional mean of the primary unit under the [scoring unit rule](09_proposal_appendix.md#53-other-outcomes-and-covariates). The rule fired on Dec 22: adding filler moved the sentence share by 0.017, more than a quarter of every content-generating mode's shift (0.010 to 0.015), so the primary unit is the number of distinct documented entities per piece with the cleaned word count as exposure. Qualifying sentences with sentence-count exposure are reported beside it.

```text
E[qualifying count] = exposure × exp(
    campus-by-month effect + campus-by-section effect
    + opinion × campus-semester crisis intensity × pre-fit slope
    + opinion-by-semester effect
)
```

Fit the crisis slope on the baseline in the period table and hold it fixed after release. Report the observed crisis range and a check refitting the slope on all years. Campus-month effects absorb shifts common to both sections. The crisis term addresses differences in how each section reacts. Estimate each campus's mean normalized effect over the primary window, and report the equal-campus pooled result with an article-weighted check. The primary pooled model gives each campus equal total weight within section, without writer-composition reweighting. Transform the log-scale contrast $\beta$ to $100(e^\beta-1)$ for percent change in the opinion-to-news rate ratio. Show the change in percentage points alongside it. The Poisson specification retains zero qualifying counts and matches the multiplicative hypothesis. Report whether pre-release list perturbations moved the sections proportionally, and compare the within-topic effect using campus-by-section-by-topic terms. Total change is primary because the pre-release topic clusters are coarse and editing can move a piece across topics. Decompose total change into topic mix and within-topic change at pre-release weights. [Cornell scale and trend checks](09_evidence.md#51-checks-added-on-dec-20-for-versions-5-and-6).

**First stage · Relative exposure.** Estimate the shift in AI-associated word frequencies in opinion versus news for each relevant period, and report the corresponding shift in news alone. Use disjoint rewrite columns for the planted-mixture validation. The tagged code uses within-campus resampling for uncertainty about the individual estimates and the campus-level rise test across holdouts. Supporting style markers, effects per unit of the first stage, and own-trend comparisons have their stated reporting roles. Differential movement unrelated to AI can remain after campus-month adjustment. News drafting can shrink a relative decline, and retrieval or other changes can move the news series in a direction that exaggerates it. Report each section separately and apply the [claim qualifications](#ordered-claim-table). [First-stage measure](09_proposal_appendix.md#53-other-outcomes-and-covariates), [implementation](../../../../src/retrieval_effects/ai_exposure.py).

#### Secondary and descriptive analyses

**T2 · Novelty yield across search periods.** Use the T1 Poisson design with novelty sentences as the count and grounded sentences eligible for novelty as exposure. The contrast is the change in the opinion-to-news yield ratio from less search to more search, beyond the pre-release projection with novelty's $M$. The [state rules](#state-rules) specify the two supporting point estimates, sign checks and exposure prerequisites. Report a transition-boundary check assigning fall 2024 to the later period, plus the prior-30-day name share, rare-name share and eight-word overlap with earlier news after stripping quotes. The pattern is consistent with retrieval or better-informed models. It is also sensitive to other concurrent changes. E3 probes model vintages as an exploratory comparison.

**T3 to T7 and E1 to E6 (dropped December 23).** The newcomer design (T5), students' spoken quotes (T6), name-masked campus distinctiveness (T7), the descriptive writer analyses (T3, T4 and the dose check) and the exploratory analyses (E1 to E6) are not run. T5, T6 and T7 enter the frozen claim code as gated with p = 1. See the [scope decision](#scope-decision-dec-23).

#### Inference

**Campus-level decision tests.** Use separate campus estimates and an Ibragimov–Müller t-test with $G-1$ degrees of freedom and equal campus weights. This addresses dependence within campuses, including persistent shocks. It relies on cross-campus information and does not control a shock shared by campuses that hits the sections differently.

| Family | Level and test |
|---|---|
| T1a and T1b | One-sided 0.025 each. Critical t for 3, 4, 5 and 6 campuses is 4.30, 3.18, 2.78 and 2.57. |
| T2 | One-sided at 0.0125, the first step of the frozen Holm family, in which the dropped T5, T6 and T7 enter as gated with p = 1. Critical t for 3, 4 and 5 campuses is 6.21, 4.18 and 3.50. |
| First stage | One-sided at 0.05 per tested period. Critical t for 3, 4 and 5 campuses is 2.92, 2.35 and 2.13. |

Use the corresponding opposite-direction test at the same level for rises in the claim table and for conflicts. State that claims in either direction together carry twice the stated directional level. Use the fixed family sizes after gates. See [decision states](#state-rules).

**Trend-robust inference (T1a, T1b, T2).** Under the stated Rambachan–Roth smoothness class, bound the change in slope per calendar semester by $M$. Keep remote semesters in their calendar positions while allowing their effects to move freely. Estimate each campus's target contrast using pre-release and target semester effects with weights that cancel a straight-line trend. The tagged implementation uses the covariance of resampled weeks within each campus and semester to choose those weights. This distinguishes the weighting step from the final uncertainty calculation. For the pooled interval, average the campus centers and their worst-case bias bounds. Use the spread of the centers across campuses and a $t_{G-1}$ critical value for the sampling margin, and add the mean worst-case bias to the upper limit or subtract it from the lower limit. Within-campus bootstrap limits from fewer than three campuses are development or estimation output. The wild campus-year bootstrap is a separate reported check. [Implementation](../../../../src/retrieval_effects/field_study_designs.py), [Cornell check](../../../../scripts/09_collapse_wild/decision_cornell.py).

Fix $M$ as the largest absolute, unshrunk second difference across eligible adjacent pre-release semesters in the pooled held-out gap. Grounding's $M$ is frozen first and novelty's second. T2 uses novelty's $M$. **Rule A, fixed at the first freeze.** The directional trend condition is the one-sided 97.5% limit at $M = 0$, which allows a straight-line pre-release trend in each campus and nothing more. The breakdown value, the largest $M$ before the interval first includes zero, is the headline sensitivity and is reported with every directional result, together with the limit at the frozen $M$. Neither of these decides a decline or rise. Equivalence still requires the 90% interval at the frozen $M$. The reason is measured, not assumed: at grounding's pre-release $M$ (0.742 in sentence units, 0.874 in the distinct unit), no simulated run with three campuses reached a decline with a planted decline of 0.2 or 0.5 log points (200 worlds each, sentence unit), while rule A kept false declines at 0% under the null, a two-semester crisis and a bending trend, and 7% under a news-only jump. The distinct-unit simulation is recorded in the freeze packet. Report the alternative drift limit based on the largest pre-release jump and the election-cycle-adjusted estimate descriptively. The choice of pre-period start and final frozen $M$ remain subject to [author review](#protocol-discrepancies-for-the-author).

**Centered placebo gate (T1a, T1b, T6, T7).** Compare the real three-semester contrast with every eligible three-before versus three-after comparison ending before spring 2020. Center the real and placebo contrasts within each campus by subtracting that campus's mean placebo contrast, then average across campuses, using only those that have each date for that placebo estimate. This removes a straight-line drift contribution from equal-length windows. Exclude campuses with no eligible placebo from the gate calculation. A directional result must be beyond every centered placebo in the claimed direction. There are seven dates for a series starting in spring 2014 and three starting in spring 2016. A series starting in spring 2018 has none. The gate supplies a condition on the state. The campus-level test supplies the p-value.

**Smallest effects and simulation.** For each co-primary outcome, take the drop at 10% adoption of the least destructive realistic content-generating mode with a negative net change in Qwen3 4B. Consider notes drafting, drafting with record results and partial adoption. State the resulting margin in log/proportional and linear units. If every eligible mode has a nonnegative net change, gate that outcome's co-primary test. The interim Qwen3 4B value for grounding in the primary unit is 0.003 log points (drafting with record results, ratio 0.971), and 0.015 in the sentence unit (partial adoption, ratio 0.855); the value is fixed at the second freeze. A margin this small makes the no-effect state unreachable with three to five campuses, so a null result for grounding will read as "counts neither way" and is reported with its interval. The adoption share is a design judgment, informed in scale by survey responses about student AI use. Use [T6's separate quote margin](#secondary-and-descriptive-analyses). Simulate the full decision rule on pre-release data with planted effects and threats, following the [simulation protocol](09_proposal_appendix.md#54-validation-and-the-human-benchmark-study-1), item 8. If fewer than half the simulations with an effect at the margin reach the intended state, state in advance that Study 3 is unlikely to give a verdict. The 80% simulated-power requirement for declaring no effect is separate.

**Planning width.** Estimate between-campus spread from pre-2022 grounding placebo contrasts for the first freeze and translate the expected width into a conditional share at the second freeze. In the primary unit the spread of campus placebo contrasts is 0.123 log points (sentence unit 0.162), which gives one-sided 97.5% half-widths of 0.31 with three campuses, 0.20 with four and 0.15 with five (sentence unit 0.40, 0.26 and 0.20), before trend drift. Under the earlier noncentral-t planning assumptions, approximate 80%-power declines were 0.5–0.8 log points with three campuses and 0.3–0.4 with five, before the additional gates. These calculations rely on development estimates and are optimistic about precision. If the projected compatible share exceeds 100%, describe the field result as an application with no informative share bound and put the decision details in the paper's appendix. [Dated simulations and assumptions](09_analysis_tasks.md#stage-1-before-the-first-freeze-dec-21-to-22).

#### Decision rules

##### State rules

Apply the states in this order, as implemented in [claim_decisions.py](../../../../src/retrieval_effects/claim_decisions.py). Do so per named test after the [inference procedure](#inference). Gated or unread tests contribute $p=1$ with fixed families. Apply the designated T5 and T6 fallback analyses separately from the gated use of the full measure.

| Priority | State | Criterion |
|---|---|---|
| 1 | Gated | A measure used by the test failed its gate, or the outcome has no eligible smallest effect where that rule applies. |
| 2 | Not read | T2 lacks a relative first-stage rise in both search periods. Report descriptively. |
| 3 | Decline | Directional rejection and every applicable hard condition below. |
| 4 | Rise | Opposite-direction rejection and applicable hard conditions, including the extra novelty checks below. |
| 5 | No effect | At least 80% simulated power at the margin and equivalence under the required intervals and checks below. |
| 6 | Counts neither way | None of the preceding states applies. Report the estimate as inconclusive. |

**Directional hard conditions.** For T1a, T1b and T2, require the straight-line ($M = 0$) directional trend limit strictly beyond zero (rule A); report the breakdown value and the limit at the frozen $M$ beside the result. For T1a and T1b, require the centered placebo gate. Keep the required variants strictly in the claimed direction. The table makes explicit the test-level mapping in the December 21 decision code. The plan states the checks in prose, and differences in mapping or scope are recorded under [Protocol discrepancies](#protocol-discrepancies-for-the-author).

| Sign check | Tests indicated by the code or specific plan provision |
|---|---|
| Raw per-piece count, with no exposure, to check padding | T1a, T1b |
| Exclude flashpoint topics, exclude unusually high-crisis semesters, and leave out Dartmouth | All six confirmatory tests in the code. Skip the high-crisis variant when fewer than two less-search semesters survive the pre-freeze count. |
| Use news as the cross-campus name reference | Tests using grounding, per the code's outcome mapping. |
| Fixed-size earlier record, news-only record, record thinned according to the missing-article profile, and no changed-number route | Tests using novelty, per the code's outcome mapping. |
| Restrict to writers who started before the transition semester | T2 |

The code checks T2's retrieval signatures for a decline: grounding's between-period point estimate is nonnegative and the change in the share of rarely documented grounding names relative to news is positive. T2 requires both measurement gates. Apply the [C3 polish floor](#drafting-checks-and-consequences) to the relevant column-novelty decline: the decline must exceed the largest polish shift times the upper share of AI-modified opinion text. [Missing-article audit](09_evidence.md#35-legacy-articles-missing-from-the-archive), [proposal checks](09_proposal_appendix.md#52-co-primary-outcome-2-entity-grounded-novelty).

**Extra novelty requirements for a rise or for no effect.** For a column-novelty rise, the corroborated and worst-case-adjusted estimates and the estimate excluding the writer's own articles must support the rise. The breakeven share must exceed 37%. For no effect, place the ordinary 90% interval and the trend-robust 90% interval where applicable strictly within the equivalence margin. For column novelty, the corroborated point estimate must be at least zero, both the worst-case-adjusted and own-articles-excluded intervals must fit inside the margin, and the same breakeven threshold applies. The proposal also calls for held-or-rose claims to survive record thinning. See the [model-supplied-content adjustment](09_proposal_appendix.md#52-co-primary-outcome-2-entity-grounded-novelty), [archive sensitivity](09_proposal_appendix.md#55-two-threats-from-the-archive-itself-and-how-the-study-handles-them), and the [discrepancy note](#protocol-discrepancies-for-the-author).

**Wording checks.** Report the wording variants that the frozen grounding code already computes (the sentence unit and article weights among them) with the estimates. For novelty, compute only the sign variants that rule A requires; no further wording variants are built. [Scope decision](#scope-decision-dec-23)

##### Ordered claim table

Read from row 1 downward and use the first matching row. “Decline,” “rise” and “no effect” here are certified states. Report the actual grounding state wherever a condition admits several states. Enumerate all combinations and which rows they reach or mask with the script fixed at the first freeze. Record masked patterns in the paper appendix. [Enumeration script](../../../../src/retrieval_effects/claim_decisions.py).

| Row | Condition | Permitted headline |
|---|---|---|
| 1 | No relative first-stage rise in less search | Report post-release changes descriptively and the largest compatible decline. |
| 2 | Primary and newcomer designs give opposite directional results on the same outcome | Cannot occur, because T5 was dropped and enters as gated. |
| 3 | T1a declines and T1b rises | Mixed. Fewer documented references and more new-looking statements. Show corroboration and unmatched-source evidence. |
| 4 | T1b rises | Opinion puts forward more new local content relative to news under the novelty rise checks. This is a result about written content. |
| 5 | T1a and T1b decline | Opinion mentions less of the record and adds less relative to news.  |
| 6 | T1b declines, T1a is outside the decline state, and T2 declines | Report the period pattern consistent with recycling or better-informed models. State the actual T1a state. |
| 7 | T1b declines and T1a is outside the decline state | Opinion adds less relative to news. Report the actual grounding state. |
| 8 | T1a declines | Opinion mentions fewer documented entities relative to news. Report novelty in its own state. |
| 9 | T1a, T1b and T6 all show no effect | Cannot occur, because T6 was dropped and enters as gated. |
| 10 | All other combinations | Field evidence is inconclusive. Give campus estimates, interval bounds and conditional share where informative. |

One qualification applies across rows. If news's own first stage rises at the specified one-sided level, or its corroborated share falls below the pre-2022 level, restrict the result to a comparison with news and withhold attribution to AI in opinion. The [own-trend discrepancy](#protocol-discrepancies-for-the-author) concerns whether an additional sign requirement applies in this case.

For rows 6 and 7, a gated, unread or inconclusive grounding estimate does not establish stable grounding. An equivalence statement requires its own no-effect state. T2's nonnegative grounding point estimate refers to the comparison between search periods, and does not certify equivalence in T1a. Use “period of more search” for the time comparison. It cannot isolate web search from model knowledge, crisis coverage or cohort differences.

##### Worked decision traces

- **B1 passes, T1b declines.** Suppose all gate checks pass, the campus test rejects a decline, the trend and placebo conditions hold, and the hard sign variants and applicable polish floor pass. T1b is a decline. With a first-stage rise, no design conflict and T1a also a decline, row 5 applies. A news contamination flag restricts the claim to the comparison with news.
- **B1 fails.** A failed required arm gates T1b and T2, both with $p=1$. With a first-stage rise and a certified T1a decline, row 8 can still describe grounding. Row 9 cannot occur, because T6 was dropped.
- **Novelty rises.** An opposite-direction rejection that clears the standard and extra novelty checks yields a T1b rise. With a first-stage rise and no conflict, row 4 applies unless a T1a decline moves the result to row 3. A failed corroboration check blocks calling it a rise. Evaluate the other states using their own criteria.
- **Inconclusive versus equivalent.** With measure gates and other prerequisites satisfied, wide intervals and no directional result, a non-significant test reaches “counts neither way.” With a first-stage rise and no earlier row matching, row 10 applies. Row 9 requires the three separately powered equivalence states. Unread and gated results remain distinct even if the papers report point estimates for them.

#### Freeze and run procedure

Both planned freezes include an end-to-end dry run on permitted pre-release held-out text, and a dated commit with a Git tag and a hash manifest. (The author decided on December 23 not to use OSF registrations; the tags and manifests are the record.) Pin the opinion and news snapshots by hash. The [task list](09_analysis_tasks.md) records the current snapshot and job status. The freeze record should distinguish computation on pre-release holdouts and Cornell development text from access to held-out post-release outcomes.

| Milestone | Date |
|---|---|
| First freeze | December 23, 2026 |
| Novelty code commit | December 25, 2026 |
| Second freeze | December 26, 2026 (moved from December 27 on December 24) |
| Single held-out run and annotation pause | December 26–27, 2026 |
| Writing and submission | December 28, 2026–January 4, 2027 |

1. **Development and pre-freeze checks.** Tune on Cornell, including its post-release text. Commit grounding and the crisis and flashpoint lists before examining held-out pre-release event studies or crisis counts. Compute grounding's $M$, campus spread and crisis-window survival from the tagged estimator. Report Cornell separately. Held-out counts of volume and publisher disclosures were seen before the freezes. This is why volume is descriptive and T5 includes selection bounds. [Grounding tag and tasks](09_analysis_tasks.md#stage-1-before-the-first-freeze-dec-21-to-22), [disclosure count](09_evidence.md#34-ai-disclosures).
2. **First freeze.** Fix the grounding rules, story lists and campus/town/state tiers, longest match, news sample and reweighting, paragraph quote removal and perturbation-triggered unit rule. Fix the primary scale, period split, Designs 1 and 3, T6 and T7 designs, the trend rule and grounding's $M$, expected bound width, first-stage estimator and reference, inference, hard and wording rules, claim enumeration, archive eligibility, label scripts, B1 arms and gates, C1–C4 definitions, prompts, margins and consequences, crash rule and ethics. The first-stage reference is Qwen3, with Gemma added as a check when available. Run the tests that reproduce Cornell results and the first permitted held-out dry run. The schedule's “week-bootstrap covariance” refers to the trend-weight calculation in the tagged version. [First-freeze task list](09_analysis_tasks.md#the-first-freeze-dec-23).
3. **Novelty commit and pre-release testing.** Finish the record, same-entity lookup, same-type placebo reference, encoding and thresholds, number and experience rules, new-name labeler and corroboration on Cornell. Commit before comparing with test labels or scoring held-out rewrites. After committing, score the first two benchmark arms, discriminant tests and held-out drafting checks. Keep held-out post-release text for the final run under the planned separation. [Novelty tasks](09_analysis_tasks.md#stage-2-novelty-finished-and-committed-dec-23-to-25).
4. **Second freeze.** Commit the results for the two available B1 arms, both branches of every rule depending on the last arm, margin for each co-primary outcome, novelty's $M$, simulation results and final eligible campus pool. Declare unfinished steps exploratory. Run the second permitted dry run, then tag the second freeze and record its manifest. [Second-freeze task list](09_analysis_tasks.md#the-second-freeze-and-the-run-dec-27-to-29).
5. **One held-out run.** Use the committed script and seed to draw the post-release B1 arm. Pause and log it before computing aggregates. The author labels the items locally and commits the label file with a checksum. Resume, apply the gates and open all results together. Cite the two freeze tags, their commits and the run log.
6. **Crash or slippage.** An output-independent fix such as a path typo or memory issue may be made without viewing results. Log its time and commit and restart from the beginning. Other post-freeze changes are exploratory and reported alongside the frozen result. If the run fails to finish in the planned window, report its status and any remaining work under the same rule. [Operational fallbacks](#10-plan-to-jan-4).

## 7. Reading the result

Report percent and percentage-point changes, raw per-piece counts, and the novelty decomposition into eligible grounding and yield. Show the novelty sources and claims retained or lost by drafting mode and model, and the later-news corroboration fraction by era for both sections. Keep development, controlled, and held-out field estimates identifiable.



![Illustrative calibration curves link the fraction of rewritten columns to the loss of novelty under different drafting or polish modes.](images/fig11_yardstick.svg)

*Figure 11. Calibration can translate a field interval into a compatible share under the stated assumptions. Slopes and planting levels in the illustration are schematic. Use the frozen margins and simulations for decisions.*

## 8. Why this is new and significant

### Closest work and the difference

The novelty score combines community-relative novelty detection (Soboroff and Harman, Barron et al.) with documented names from research on local news (Martin and McCrain, LeBrun et al., Jaidka et al.). Its same-entity comparison and corroboration check address how much an article adds to the archive even when it names local places and people. Writing experiments (Agarwal et al., Padmakumar and He, Doshi and Hauser) motivate the controlled drafts. Research on style and claim diversity (Sourati et al., Wright et al., Moon et al., Reinhart et al.) motivates comparison with whole-text similarity, linguistic style and cross-campus homogenization.

Existing studies estimate AI-modified writing at scale (Ansari et al., Russell et al., Liang et al., Kobak et al.) and changes in Q&A participation (Burtch et al., del Rio-Chanona et al.). This protocol tests what happens to the claims inside articles and measures who writes separately from what articles say. T6 targets the learning channel described by Peterson. The effort mechanism in Acemoglu, Kong and Ozdaglar motivates the record contribution outcome and can produce the same field pattern as drafting drift. [Full references](09_proposal_appendix.md#references).

### Why it matters

The benchmark quantifies the accuracy of comparisons with a local archive. The controlled drafts test how particular forms of assistance affect the survival of local claims and how simpler measures respond. The field study tests whether comparable changes can be detected in real writing across held-out campuses. The pre-trend checks and archive audits are relevant to other longitudinal corpora, including community forums and local news.

## 9. Concerns raised in review and how this version fixes them

### Protocol discrepancies for the author

Items below that concern T3 to T7 are moot after the [scope decision](#scope-decision-dec-23).

The dated sources below distinguish the stated version 8 procedure, its implementation before the freezes, and decisions that still need author approval. The December 21 tag (`93391a1`, `v8-grounding-2026-12-21`) records code and a grounding milestone. It does not establish that the final analysis has been frozen.

- **Trend interval and freeze language.** The v7 Cornell analysis's academic-year covariance was singular. The evidence and older schedule entries say “week-bootstrap covariance,” while the later inference prose emphasizes campus-level uncertainty. In the tag and `decision_v8_panel_v8.json`, `campus_rr` uses week draws for the trend weights and `combine_campuses` uses across-campus variation for final held-out limits. The older schedule wording is superseded as a description of the decision variance.
- **Placebo detrending.** Evidence §5.2 mentions removing a fitted trend. The version 8 code and development run implement centered three-against-three comparisons. Use the centered description for version 8. The older fitted-detrending language is retained in the evidence history.
- **Padding.** The original state rule, `SIGN_VARIANTS` and Cornell v8 run distinguish `no_exposure` from `words_exposure`. Keep the per-piece count as the hard padding check. **Resolved Dec 22:** the unit rule fired (filler moved the sentence share by 0.017, more than a quarter of the content shift), so the primary unit is distinct documented entities with word-count exposure (`designs.PRIMARY_SPEC`), the sentence unit moves to the wording table, and `no_exposure` stays the hard padding check.
- **First-stage inference and reference.** The original proposal said bootstrap. Version 8 uses a campus-level decision, with bootstraps for individual campus estimates and validation. The Dec 22 refresh gives planted content slopes of 0.93 to 0.95 with the six-mode reference but 0.47 to 0.49 when realistic modes are added; the polish slopes are 0.05 and 0.03. **Resolved Dec 22 (author):** the six original modes are the frozen reference for the first-stage test, and the realistic slope (about 0.48) is used only to convert a first-stage change into shares. The reference uses Qwen3 4B, with Gemma added as a check when its run completes. The human reference covers 2016 to 2021, one year wider than the 2016 to 2019 baseline; this is stated in the freeze record.
- **Final trend rule and window.** **Resolved Dec 22 (author): rule A.** A decline or rise needs the campus-level t-test, the straight-line ($M = 0$) trend-robust limit beyond zero, the centred placebo gate and the required-sign variants. The breakdown value and the limit at the frozen $M$ are reported with every result but do not decide it. Equivalence still uses the interval at $M$. The window starts in spring 2014 where the 2013 to 2015 coverage allows it (all three held-out campuses) and in spring 2016 at Cornell. Grounding's frozen $M$ is 0.874 in the primary unit. The code is `reading_rule._direction_failures` and `scripts/09_collapse_wild/frozen_run.py`.
- **News contamination and own trend.** Version 8's ordered claim qualifications remove attribution when news rises or loses corroboration. The proposal and the older review response also require sign agreement against opinion's own projected trend in that case. The wording table and code generally treat own-trend as descriptive. Confirm whether conditional failure blocks the relative decline, the attribution, or only particular wording.
- **Hard variant scope.** The prose combines general and test-specific conditions. The tagged code applies common crisis and no-Dartmouth requirements broadly and adds record or reference variants by outcome. The proposal additionally requires record thinning for a claim of novelty holding and a sign check if the anachronism threshold is crossed. Those checks are absent from the corresponding equivalence or anachronism branches of the tagged state code. Confirm the desired test-by-variant routing, including conditional checks, T6 fallback and implementation of the T6/T7 placebo contrasts.
- **Novelty safeguards.** The proposal applies the worst-case adjustment to T1b, T3, T4 and T5. The tagged code uses novelty-specific decision branches for T1b and T5 and a C3 polish floor for either if supplied, while the drafting prose expressly names T1b. Confirm decision scope versus descriptive reporting and whether the worst-case lower value for a rise is an interval limit or an adjusted point estimate.
- **Claim precedence and wording.** Row 2 specifies opposite effects on the same outcome. The tagged `_conflict` checks the direction of either T1 result against T5 without matching outcome. Confirm the intended code mapping. Rows 6–7 include gated or inconclusive T1a states under the current predicate. The earlier tree collapses those distinctions, so the worked decision traces replace it. Confirm what field wording will be frozen.
- **C1 and C3.** C1's count criterion and the human displacement labels answer related questions. The sources specify “grounding no lower” without stating the inferential criterion or margin. C3 requires four polish strengths in the primary check, while Qwen3 8B omits polish and Gemma covers two strengths. Confirm required replication and how a failure affects wording and field checks. The December 22 evidence log records realistic Qwen3 runs before the planned prompt freeze. Confirm the fixed prompt and seed provenance for those runs.
- **Other freeze parameters.** Confirm the minimum list size and pool after validation, rarity in articles versus stories, details of multi-entity sentence scoring and early mentions from a sampled record, and any numeric margins still left to the frozen protocol. The proposal records these measurement ambiguities.

Sources for the discrepancy review are the [trend and placebo implementation](../../../../src/retrieval_effects/field_study_designs.py), [state and claim implementation](../../../../src/retrieval_effects/claim_decisions.py), [development runner](../../../../scripts/09_collapse_wild/decision_cornell.py), [Cornell v7 rerun](09_evidence.md#52-version-7-rerun-on-dec-21), [pre-freeze tasks and simulation records](09_analysis_tasks.md#stage-1-before-the-first-freeze-dec-21-to-22), and [proposal author review](09_proposal_appendix.md#author-review-unresolved-source-conflicts).

<details>
<summary>Review history and superseded specifications</summary>

- The early scale agreement requirement made a decline depend on parallel trends both in levels and ratios. The version 8 plan uses the ratio of ratios and reports the linear sign separately.
- The v7 comparison against the entire pre-release series gave trends a longer distance over which to accumulate. The version 8 design uses the three-term normalization for the confirmatory less-search window and shows longer contrasts descriptively.
- Using placebo p-values as decision p-values could make rejection unattainable with the available dates. Placebos now serve as a direction gate, and the campus test supplies the p-value. Version 8 keeps remote semesters in calendar time and uses unshrunk curvature. The earlier correction that shrank $M$ to zero on Cornell is superseded for this purpose. T6's quote-margin shrinkage is a separate rule.
- Grounding switched to same-year cross-campus references, balanced numbers of stories, cross-fitting by story, tiered entities and paragraph-level removal of quotes. Cornell's news jump and bio-layout change motivated the section and page-text audits. Legacy text remains an audit source. [Development findings](09_evidence.md#5-cornell-development-run), [archive audit](09_evidence.md#3-archive-audit).
- Novelty moved to statements about documented entities, with a news-only check, same-type placebo record, number-update sensitivity, corroboration and a worst-case adjustment. First-person experiences and new-name statements are reported separately. The benchmark thresholds are set on Cornell before held-out rewrites are scored, with an independent paraphrase model.
- The controlled drafting comparison was revised to give the same writer's notes to both drafting conditions. Diagnostic modes that discard writer content by construction are retained for validation. The model size and family checks and the hosted comparison address transportability with different roles.
- Selection and identification concerns motivated pre-release writer eligibility, attrition and cohort bounds, a quote fallback, name masking and a polish check for T7, aggregate exposure measurement and a single held-out run. A stable quote result bears on the narrower learning channel under its requirements. Writing differences can still reflect drafting or effort.

</details>

## 10. Plan to Jan 4

As of Dec 23, the first freeze is tagged (`v8-first-freeze-2026-12-23`, commit `8b45d49`), with rule A, the distinct-entity unit, M = 0.874, the frozen reference pool, exact Cornell tests and a dry run on held-out text to 2021. All realistic rewrites are generated and scored: Qwen3 4B (1,600 calls plus 400 robustness calls), Gemma 3 4B (1,200) and Qwen3 8B (600). The label manifests and claim-survival worksheet are drawn but still need author labeling. These results are recorded in [evidence](09_evidence.md#december-23-grounding-scores-of-all-three-local-models), the [freeze packet](freeze/first_freeze_packet.md) and the [live task list](09_analysis_tasks.md). The [freeze and run procedure](#freeze-and-run-procedure) holds the dated milestones. Novelty is committed on Dec 25 and the second freeze is on Dec 26 (moved from Dec 27 on Dec 24). If the 8B run had slipped it would have moved after the held-out run, but it finished on Dec 23. Local threshold paraphrases and the Qwen3 8B judge task fill the smaller compute slots.

Between the freezes, complete labels for the two initial B1 arms, claim survival, local references and repeated ratings, and the second reader's 50 items if available. Apply the benchmark and drafting checks after the novelty commit. Finish simulations and validate any additional campus crawls by the second freeze. Reserve the final window for the single paused run, writing, anonymization and submission. [Scope decision](#scope-decision-dec-23), [latest evidence and generation status](09_evidence.md#7-data-status-and-what-is-still-needed).

## 11. Rubric self-score (ARR scale, 1 to 5)

The planning self-score was 4 for originality and significance, and 3.5 for soundness, rising to 4 if B1 passes and at least four campuses enter. The overall planning score was 4 if the benchmark and drafting checks are clear and 3.5 otherwise. These are pre-results judgments. Material risks are a failed measurement gate, few eligible campuses, differential archive missingness, one human annotator, limited transportability of the local-model results, and missed compute milestones. Apply the documented fallbacks and rights conditions when they arise.

## 12. Ethics, rights and release

**Data and collection.** The corpus consists of articles that student newspapers published openly on their own sites. The collector follows each site's robots.txt, waits between requests, respects the access holds set in its configuration, uses no logins and never works around a challenge page or paywall. New crawls are run by the author, not by any automated assistant.

**Review by an ethics board.** The study uses only text that newspapers published openly, involves no contact or intervention with the writers or anyone else, and uses no private information. The protocol records the authors’ determination under the US Common Rule and their decision to forgo ethics-board review based on this use of public text. The paper’s ethics statement records that decision. Results are reported only in aggregate.

**Terms of use.** The authors’ terms review identifies no restrictions on the proposed use at Cornell, UT Austin, UC Davis and Oregon. UC Davis disallows its archive pages in robots.txt, and the crawl leaves them out. Dartmouth's terms ask for written permission to store pages in a retrieval system, and Penn's limit use to personal, non-commercial purposes and forbid copying to a server. The author emailed both papers on December 23, 2026 to ask for written permission; no request had been made before that date. (A check on December 23 found no terms page restricting this use at the Cornell Daily Sun, the Daily Emerald or The Phoenix; the Daily Texan's site could not be read, and its 2018 masthead forbids reproduction or republication without written permission.) If a paper declines, before submission or during review, its text is deleted, it leaves the study, the results are recomputed without it, and the paper reports the removal. A paper that does not reply is not treated as declining. Replacement campuses follow the [replacement rule](#eligibility-and-periods). Throughout, article text stays on the author's computer and is used only for the analysis described here.

**What never leaves the computer.** Article text is never sent to a hosted API or hosted model, paid or free, and is never used to train or fine-tune any model, classifiers included. Every step uses fixed rules or pretrained models as they are. Here "training" means fitting a model's parameters to archive text; simple statistics computed from the text, such as frequency tables, cluster centres on pretrained embeddings, thresholds and the first stage's mixing weight, are analysis, stay on the computer, and are never used to build a model that is shared. The frontier anchor that would have used author-written topic prompts was dropped on December 23.

**Student writers.** No per-article or per-writer score is reported or released, and the paper makes no claim about any individual's use of AI. Bylines are used only to define writer status and are replaced in derived files by keyed hashes, whose key is kept apart from the data, so that a public name cannot be hashed again to find its rows. Released tables have no cell smaller than ten writers. Examples in the paper are paraphrased so that a search cannot find them, are taken from text published before 2022, and name no student. The measure is not valid for judging one article, and the paper says so to discourage its use for policing students.

**Removed articles.** Articles that appear in the 2023 legacy files but are gone from the live sites may have been removed at a writer's request. Their text is never scored, quoted or used to fill a gap; the deletion count matches legacy and archive articles by URL and title and keeps only counts by year. The bridge audit compares the two versions only of articles that are still online.

**What is released.** The code, the prompts, the frozen plan and both freeze tags, the label protocol, the aggregate tables (with no cell smaller than ten writers) and the figures. Article text, labels that contain article text, and per-article scores are not released. For papers with no objection, the lists of article URLs and the hand labels as URLs with character offsets are shared on request for research use, with a script that rebuilds the corpus from the papers' own sites under their terms and warns that deleted articles cannot be recovered.

**Assistants and compute.** The paper's Responsible NLP checklist discloses the use of AI assistants in writing code and editing text. Confirmatory modeling and draft scoring run locally on one laptop. Report the energy cost of the local work.
