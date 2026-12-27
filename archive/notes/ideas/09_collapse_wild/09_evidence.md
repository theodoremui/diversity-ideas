# Evidence so far

> **Since Dec 26** the main project is the [idea-diversity study](../../../plan/idea_diversity/plan.md). The note below is the scope before that.
>
> **Current scope, Dec 25:** Study Q is the main experiment. The evidence below is background from the earlier plan; the novelty benchmark and held-out field test were dropped before any held-out outcome was computed. **Update, Dec 26:** the idea-diversity study is now the main project. Study Q's 2,700 core drafts were finished at 17:19 and scored at 17:30 under the locked rules. The main test passes: with related articles, drafts keep 6.3 points fewer of the writer's own names than with notes alone (95% interval 4.6 to 8.0), while the count of local names holds (ratio 1.06, 1.02 to 1.10). Related articles cost 3.4 points more than unrelated ones (1.5 to 5.3). See the [current work plan](09_analysis_tasks.md).

<a id="1-summary"></a>

## What we know as of December 23, 2026

The Cornell development notebook found that local names became more common in both news and opinion under the old sentence score. The relative comparison changed under reasonable choices about which names counted, how pages were cleaned, and how the pre-release trend was projected. The results below explain how those lessons changed the study. The main post-release field outcomes are still sealed.

- **Archive audit.** An author bio or a recommendation box can add local names to a page. Missing earlier stories can make a repeated claim look new. The audit tests these problems directly and documents which parts of the archive can support the study. [Archive and coverage audit](#archive-and-coverage-audit)
- **Published metadata.** The original prediction of lower participation did not hold in the observed counts. New opinion writers increased relative to news at the current test campuses. Writer counts help frame the selection checks because the people publishing can change over time. [Writer counts](#december-20-volume-comparison)
- **Cornell development.** Both sections gained local mentions in the old notebook. Opinion's apparent change relative to news was sensitive to how the gap was measured. An increase in news can look like an opinion decline in a gap alone. [Cornell development estimates](#cornell-development-analyses)
- **Controlled drafts.** All three local models used more distinct listed names per word when they received earlier articles alongside the same notes. This is a grounding result. The check on whether the writers' new claims survived is still pending. [Grounding scores](#december-23-grounding-scores-of-all-three-local-models)
- **Constructed Cornell examples.** The prototype separated clear paraphrases from first reports. The human benchmark will test harder cases such as lightly updated follow-up stories. [Early novelty check](#cornell-novelty-features-and-drafting-inputs-dec-22)
- **Cornell development labels.** On 117 usable hand-labelled statements, the committed MPNet score ranks new above already-stated statements with AUROC 0.627, strong on news follow-ups (0.815) but at chance on opinion. An entailment verifier did not meet its adoption rule. [Verifier decision](#verifier-decision-on-all-140-cornell-development-items-dec-25)
- **Simulated outcomes.** The frozen grounding rule often misses small changes and can report a relative decline when only news jumps. Those are known effects planted in artificial series built from pre-release data. [Frozen simulation results](freeze/first_freeze_packet.md#2-simulation-of-rule-a-in-the-primary-unit)

![Evidence sources and scope. Archive audit checks the inputs, controlled drafts check model behavior, and simulated timelines check the test. The held-out field result is pending.](images/explainer-evidence.svg)

For definitions, start with the [proposal and worked example](09_proposal.md#did-students-get-the-rent-aid). For next steps, see the [work plan](09_analysis_tasks.md). In the detailed record below, the section and the bold source label identify where each result came from.

<a id="3-archive-audit"></a>
<a id="31-text-the-writer-did-not-write"></a>
<a id="32-changes-in-how-the-archive-was-collected"></a>
<a id="35-legacy-articles-missing-from-the-archive"></a>

## Archive and coverage audit

**Source: archive metadata and checks on collected pages.** Cornell’s author bios often contained local names. When the site began omitting most bios, the same writers’ pages looked less local even before their column text was scored. The audit put real bios back onto cleaned articles to estimate the size of that bias. [Bio experiment and page cleanup](09_evidence_appendix.md#page-text-added-outside-the-article)

Missing pages cause a different problem. Suppose a Penn story about counseling is missing from the older archive. A later column repeating that story can look new. Missing older articles can therefore raise the older novelty score and create an apparent decline over time. Gaps in more recent earlier records can push in the other direction. The audit compares the archive to a separately collected set of older articles and uses the missing-page patterns to plan sensitivity checks. [Legacy matching](09_evidence_appendix.md#legacy-articles-missing-from-the-archive)

<a id="corpus-snapshots-and-campus-eligibility"></a>
<a id="2-first-run-of-the-measure"></a>
<a id="4-feasibility-of-the-designs"></a>

The team rebuilt the archive when early exports were incomplete and tested whether small samples of news stories changed the name lists. Cornell is the development campus. Dartmouth, Penn, and UT Austin currently qualify for the test. UC San Diego had too little news to build a reliable list, though its text can help identify names used elsewhere. [Pinned archives](09_evidence_appendix.md#corpus-snapshots-and-campus-eligibility), [List-size test](09_evidence_appendix.md#grounding-list-stability-and-pre-release-curvature), [Writer feasibility counts](09_evidence_appendix.md#pre-freeze-article-and-writer-counts)

<a id="41-volume-counts-examined-dec-20-before-any-freeze"></a>

## December 20 volume comparison

**Source: observed publication metadata.** The original prediction was that fewer people would write opinion. New opinion writers increased relative to new news writers at the three current test campuses. The share of pieces written by people who appeared only once also rose. A fall in news participation can raise the relative measure, which matters at UT Austin.

The first two columns are log changes in the ratio of opinion to news. A value of $x$ means the ratio was multiplied by $e^x$. Positive means it rose. The last column is a direct share of opinion pieces.

| Campus | Distinct writers, relative change (log points) | New writers, relative change (log points) | Pieces by one-time writers, before → after |
|---|---:|---:|---:|
| Cornell, development | +0.28 | +0.07 | 16% → 29% |
| Dartmouth | −0.10 | +0.11 | 21% → 39% |
| Penn | +0.37 | +0.56 | 21% → 35% |
| UT Austin | +0.25 | +0.65 | 19% → 23% |
| UC San Diego, historical comparison | −0.22 | −0.33 | 24% → 25% |

This was an early count that the researchers had already seen. The newer idea that more people might write while each adds less appeared after the count. The field plan checks who publishes, what the typical column contributes, and the total distinct new claims. [Count definitions and scope](09_evidence_appendix.md#december-20-volume-comparison)

<a id="34-ai-disclosures"></a>

A disclosure search found too few explicit notes to estimate how often students used AI. [Disclosure audit](09_evidence_appendix.md#pre-freeze-ai-disclosure-counts)

<a id="5-cornell-development-run"></a>

## Cornell development analyses

**Source: Cornell development notebook, including post-release writing.** The older score was the fraction of sentences that used a listed campus name. Both sections rose. News rose by more percentage points, and opinion rose by more as a fraction of its smaller starting rate.

| Period | Opinion sentences with a local name | News sentences with a local name |
|---|---:|---:|
| 2016–19 | 6.0% | 21.4% |
| 2020–22 | 6.2% | 20.7% |
| 2023–26 | 10.4% | 26.4% |

Why does the distinction matter? A percentage-point change is a subtraction. A proportional change compares the increase with the starting value. The gap in percentage points could widen even when opinion’s rate grows faster proportionally. Choices about the pre-release trend and names such as “Cornell” and “Ithaca” changed the direction of some notebook comparisons. The topic breakdown was coarse. It leaves room for protests to increase campus naming even among articles already grouped as campus politics. [Notebook comparisons, bios, topics, and trend assumptions](09_evidence_appendix.md#cornell-development-analyses)

<a id="51-checks-added-on-dec-20-for-versions-5-and-6"></a>
<a id="52-version-7-rerun-on-dec-21"></a>
<a id="december-21-version-8-decision-checks"></a>

The old measure mostly found names that the paper had used before. The later reruns show why the field design treats grounding as a rate and shows both sections separately. [Old name-score checks](09_evidence_appendix.md#december-20-checks-for-versions-5-and-6), [Cornell reruns](09_evidence_appendix.md#december-21-version-7-rerun)

## December 22 first-stage refresh and grounding-only rewrite scoring

**Sources: controlled rewrites and Cornell development.** Adding generic sentences lowered the old sentence-share score even though the names stayed. That triggered the switch to distinct names per word. Trimming an article without changing its names raises the per-word rate. A planned decline therefore also needs to show up in the raw counts per article. The early AI-wording test was much less sensitive to light polishing than to model-written content. Treat it as an aggregate wording comparison. [Rewrite and wording diagnostics](09_evidence_appendix.md#december-22-first-stage-refresh-and-grounding-only-rewrite-scoring), [Frozen choices](freeze/first_freeze_packet.md#1-what-the-first-freeze-fixes)

## December 23 grounding scores of all three local models

**Source: controlled drafts of pre-release columns.** The same notes plus earlier campus passages gave higher grounding than the notes alone in all three models on the new measure. Compared with the original columns, the result varied by model. Partial rewriting lowered grounding in all three. These comparisons tell us which names survived per word. Claim-survival labeling is still pending. [Full score table](freeze/first_freeze_packet.md#what-the-three-local-models-do-to-grounding-primary-unit), [Scoring artifacts](09_evidence_appendix.md#december-23-grounding-scores-of-all-three-local-models)

## Cornell novelty features and drafting inputs, Dec 22

**Source: constructed Cornell examples.** The prototype compared obvious AI paraphrases with first reports. AUROC measures how often a randomly chosen first report scores above a randomly chosen paraphrase, with ties split. It measures ranking in this exercise. The next test checks harder cases, such as a follow-up story that changes one detail.

| Feature check | Result |
|---|---|
| Excess embedding similarity, MiniLM | AUROC 0.956 on paraphrases versus first reports |
| Excess embedding similarity, MPNet | AUROC 0.961 on the same contrast |
| Trigram overlap alone | AUROC about 0.81 |
| Placebo comparison similarity alone | AUROC about 0.46 |

[How the examples were constructed](09_evidence_appendix.md#cornell-novelty-features-and-drafting-inputs-dec-22)

## Cornell development labels and novelty fit, Dec 24

**Source: author labels on the 100 Cornell development items.** The author finished the labels on Dec 24: 73 new, 17 already stated and 10 unusable. The 90 usable items were compared with the novelty features computed on Dec 21 and 22. AUROC here is how often a statement labelled new has a lower similarity to its record than one labelled already stated. Intervals are 90% bootstrap intervals.

| Check | MiniLM | MPNet |
|---|---|---|
| Excess similarity, all 90 items | 0.688 (0.57 to 0.80) | 0.645 (0.51 to 0.77) |
| Record similarity without the placebo, all 90 | 0.719 (0.61 to 0.82) | 0.679 (0.56 to 0.79) |
| Excess similarity, 48 news follow-ups | 0.766 (0.62 to 0.90) | 0.815 (0.70 to 0.91) |
| Cutoffs fitted on the 48 follow-ups, as planned (at least 90% paraphrase rejection) | t_x 0.310, t_3 0.10 | t_x 0.145, t_3 0.15 |
| Follow-ups: balanced accuracy; recall, specificity, precision | 0.726; 0.90, 0.56, 0.90 | 0.731; 0.80, 0.67, 0.91 |
| Paraphrases rejected, first reports flagged new | 0.90, 0.93 | 0.94, 0.81 |
| Cutoffs fitted on all 90 instead | t_x 0.075, t_3 0.30 | t_x 0.145, t_3 0.15 |
| All 90: balanced accuracy; recall, specificity, precision | 0.635; 0.74, 0.53, 0.87 | 0.603; 0.80, 0.41, 0.85 |

**Same-quantity number rule, Dec 24.** The author chose MPNet and a number rule that counts a number as changed only when the closest record sentences give a different value for the same quantity (same kind and unit). With the MPNet features recomputed (the earlier columns were reproduced exactly), the fit on the 48 follow-ups gives t_x 0.145 and t_3 0.30: balanced accuracy 0.829, recall 0.77, specificity 0.89, precision 0.97, with 0.956 of paraphrases rejected and 0.72 of first reports flagged new. The number route now fires on 1 of the 17 already-stated items instead of 7. On all 90 items balanced accuracy is 0.664 (specificity 0.59). General opinion remains weak: 4 of its 5 already-stated items are still flagged new, through the dissimilarity route. Config and report: `novelty/config_cornell.json`, `novelty/fit_report_cornell.json`.

Under the Dec 21 rule, the changed-number route flags 7 of the 17 already-stated items as new, which is the main source of false positives. Precision is high mainly because 81% of usable items are labelled new. On the follow-up stratum alone the score clears 0.75 with either encoder, but the general news and opinion items pull the total down. No cutoff has been committed; the choice is recorded in the [task list](09_analysis_tasks.md).

## Verifier first pass on Cornell development items, Dec 24

**Source: the first 100 Cornell development labels (90 usable, 17 already stated, 5 of them opinion).** Following the adoption rule written before the run, a local NLI model (DeBERTa v3 base) checked whether any of the 5 closest earlier same-entity sentences entails the statement. Each score was cut where recall on all usable items stays at least 0.70.

| Score | AUROC (90% interval) | Opinion AUROC | Specificity, all / opinion | Paraphrases rejected |
|---|---|---|---|---|
| MPNet excess (committed scorer) | 0.645 (0.51 to 0.77) | 0.60 | 0.59 / 0.20 | 0.966 |
| NLI verifier alone | 0.648 (0.53 to 0.76) | 0.48 | 0.59 / 0.40 | 0.993 |
| Mean rank of the two | 0.701 (0.57 to 0.83) | 0.55 | 0.65 / 0.40 | 0.997 |

The combined score meets all four conditions of the rule on these items: an AUROC gain of 0.056 (the bar is 0.05), higher opinion specificity, paraphrase rejection above 0.90, and an added field cost of about 1.5 GPU hours (131 NLI pairs a second on the Apple GPU, 5 pairs per statement). The margin is thin. The opinion specificity gain is one item out of five, and both new scores rank opinion items worse than MPNet does. The decision is therefore taken on all 140 development items, after the author labels the 40 extra opinion statements. Running the encoder on the Apple GPU changed no feature by more than 1.5e-6 and no flag. Files: `novelty/verifier_eval_cornell.json`, `novelty/verifier_*_mpnet_deberta.parquet`.

## Verifier decision on all 140 Cornell development items, Dec 25

**Source: the author's labels on the 100 development items and the 40 extra opinion items (labelled Dec 25, 10:20; 26 new, 1 already stated, 13 unusable).** Together: 117 usable items, 18 already stated, 47 opinion items with 6 already stated.

| Score | AUROC (90% interval) | Opinion AUROC | Specificity, all / opinion | Paraphrases rejected |
|---|---|---|---|---|
| MPNet excess (committed scorer) | 0.627 (0.50 to 0.75) | 0.49 | 0.56 / 0.17 | 0.969 |
| NLI verifier alone | 0.597 (0.48 to 0.72) | 0.42 | 0.50 / 0.33 | 0.990 |
| Mean rank of the two | 0.665 (0.53 to 0.80) | 0.44 | 0.61 / 0.33 | 0.997 |

The combined score's AUROC gain is 0.038, below the 0.05 the adoption rule requires, so the verifier is not adopted and novelty stays MPNet with the same-quantity rule (t_x 0.145, t_3 0.30). Two findings matter for B1. First, on opinion statements no score ranks already-stated items below new ones better than chance (opinion AUROC 0.42 to 0.49, on only 6 already-stated items). Second, the author labelled only 13% of usable opinion statements as already stated (6 of 47), against 81% new overall, so opinion sentences about local entities rarely restate the 24-month record in the author's judgment. On news follow-ups MPNet remains strong (0.815). Since B1 requires AUROC of at least 0.75 in each test arm, and the pre-release arm is 40% opinion and 40% general news, a B1 failure is now the more likely outcome. File: `novelty/verifier_eval_cornell.json`.

<a id="novelty-depends-on-the-placebo-draw-dec-25"></a>

#### Novelty depends on the placebo draw (Dec 25)

**Source: `novelty_placebo_draw.py` on Cornell development data only.** Novelty subtracts the closest match in one random sample of sentences from another campus. The check redrew that sample 200 times for each statement. The first draw reproduces the saved features to 1e-6.

| Cornell development items | Saved draw | 200 draws, median (5th to 95th percentile) | Exact average over all draws |
|---|---:|---:|---:|
| AUROC, 48 follow-ups | 0.815 | 0.758 (0.695 to 0.812) | 0.781 |
| AUROC, all 117 usable items | 0.627 | 0.643 (0.589 to 0.690) | 0.663 |
| AUROC, 47 opinion items | 0.492 | 0.577 (0.463 to 0.696) | 0.614 |
| Balanced accuracy, follow-ups, cutoffs 0.145 and 0.30 | 0.829 | 0.699 (0.624 to 0.786) | 0.650 |

The decision changes in at least 5% of draws for 30% of the first 100 items. Refitted with the exact average, the cutoffs are 0.11 and 0.30, with follow-up balanced accuracy 0.778 (measured on the items used to fit) and 96% of paraphrases rejected. All values rest on 18 already-stated items. The change was proposed and not made, because the author dropped the novelty measure on Dec 25.

<a id="pre-release-simulations-and-rewrite-diagnostics"></a>
<a id="grounding-list-stability-and-pre-release-curvature"></a>
<a id="planted-grounding-declines-and-false-claims"></a>

## What the simulations say about the field test

**Source: simulated outcomes based on pre-release series.** The researchers built artificial timelines with known changes and checked when the decision rule reached a decline. It often missed modest changes. A jump confined to news could trigger a decline in the relative comparison even when opinion was flat. That matters directly for interpreting a result during unusual campus events. [Earlier candidate rules](09_evidence_appendix.md#planted-grounding-declines-and-false-claims), [Frozen rule’s simulation](freeze/first_freeze_packet.md#2-simulation-of-rule-a-in-the-primary-unit)

<a id="7-data-status-and-what-is-still-needed"></a>

## Open evidence gaps

- **Check the novelty score on human labels.** The constructed examples and the grounding scores cannot tell us which real updates the scorer will miss or which claims the drafts kept. [Evaluation and drafting plans](09_experiments.md)
- **Resolve remaining archive and campus questions.** The older Penn gaps and more recent Dartmouth gaps can bias the field comparison in different directions. Final campus eligibility also depends on coverage and rights. [Legacy audit](#35-legacy-articles-missing-from-the-archive), [Work plan](09_analysis_tasks.md)
- **Oregon cannot join (Dec 25).** Its news crawl stopped at the site's access challenge with 0.56 to 0.64 of 2024 and 2025 pages captured, below the coverage rule, so the held-out pool stays at three campuses. [Task list](09_analysis_tasks.md#plan-for-a-main-track-paper-december-24)
- **Scope narrowed on Dec 23.** The side tests T3 to T7, the exploratory analyses, the diagnostics, the frontier comparison and several baselines and label samples were dropped before any held-out outcome was computed, so the remaining evidence gaps concern B1, C1 to C4 and the co-primary field tests. [Scope decision](09_experiments_appendix.md#scope-decision-dec-23)
- **Finish the field test under the second freeze.** The first freeze fixed grounding decisions and completed a dry run on permitted material. The final campus pool, novelty decisions, and any additional news-only check are recorded at the next freeze. [Freeze record](freeze/first_freeze_packet.md), [Run procedure](09_experiments_appendix.md#freeze-and-run-procedure)

<a id="6-reproducing-the-checks"></a>

[Detailed evidence and reproduction records](09_evidence_appendix.md#reproducing-the-checks)
