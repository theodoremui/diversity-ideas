# Improvement roadmap for proposals 01 to 03

This document records where proposals 01, 02 and 03 stand after the revision rounds of November 27, 2026, and what would raise each of their scores further. Each proposal now exists in two forms: a short report of about 2,200 words, and a complete version of about 8,000 words with the same sections as research plans 04 to 07. Both forms were scored with the [review rubric](../../../ideas/reviews/review_rubric.md), which follows the reviewer guidelines of NeurIPS, ICML, ICLR and ACL Rolling Review.

## How to read the scores

Each score is the mean of two blind reviews that used the same prompt. The criteria run from 1 to 5. The NeurIPS and ICML overall score runs from 1 to 6, and a 4 there means a borderline or weak accept. The reviews judge each study as planned, not as carried out, so they measure how convincing the plan is.

Two reviews do not settle small differences. Proposal 01's original short report and a copy that changed only two sentences differed by a quarter point in soundness and a full point in the overall score. A difference of half a point or less should therefore be read as noise, while the larger and repeated differences described below are real.

## Final scores

| Proposal | Version | Originality | Significance | Soundness | Clarity | Reproducibility | NeurIPS/ICML overall | ARR overall |
|---|---|---|---|---|---|---|---|---|
| [01 Audited coverage](../01_audited_coverage/01_audited_coverage.md) | Short report | 3.5 | 3.5 | 3.5 | 4.5 | 4.0 | 3 | 3.0 |
| | [Complete version](../01_audited_coverage/01_audited_coverage_extended.md) | 3.25 | 3.25 | 2.5 | 4.5 | 4.0 | 3 | 2.5 |
| [02 Causal redistribution](../02_causal_redistribution/02_causal_redistribution.md) | Short report | 3.5 | 3.5 | 3.5 | 4.5 | 4.0 | 4 | 3.5 |
| | [Complete version](../02_causal_redistribution/02_causal_redistribution_extended.md) | 3.5 | 3.0 | 3.5 | 4.5 | 4.0 | 3 | 3.0 |
| [03 Conditional arguments](../03_conditional_arguments/03_conditional_arguments.md) | Short report | 4.0 | 3.5 | 3.5 | 4.5 | 4.0 | 4 | 3.5 |
| | [Complete version](../03_conditional_arguments/03_conditional_arguments_extended.md) | 4.0 | 3.5 | 3.5 | 4.5 | 4.0 | 4 | 3.5 |

For comparison, the four full research plans scored between 2.25 and 2.75 in soundness and between 2.5 and 3 overall when they were last reviewed with the same rubric.

## What the revision rounds taught us

The short reports outscored every longer document in the collection. Their claims were narrow, and they described each analysis at the level of its goal rather than its formula, which gave reviewers little to object to. Every time a revision spelled out estimators, intervals and safeguards, its soundness score fell, from about 3.75 to between 2.5 and 3.0. The reviewers were not penalizing detail as such. They checked each new procedure carefully and found real gaps: ratios of unbiased counts that are not themselves unbiased, tests that assume groups are interchangeable when they are not, and decision rules that let a result meet both its prediction and its falsifier.

A complete plan cannot avoid stating its procedures, so the remedy is to make each one exactly right rather than to stay vague. One targeted pass that answered the reviewers' specific objections brought proposal 03's complete version up to the same scores as its short report. The same pass raised soundness in proposal 02 from 3.0 to 3.5. Proposal 01's complete version still has two serious problems: its main confidence interval can cover the true value less often than it claims, and one experiment needs labels that one of its two reading designs never collects.

Originality is the hardest score to move by writing. The reviewers credit each proposal with a useful new combination of known parts, but each has close precedents, and a rewrite cannot remove them. Several of the closest papers first appeared after October 4, 2026. Under the rubric these count as contemporaneous: the proposals list them but do not concede novelty to them.

## The most valuable next steps

The full roadmaps give three to five ranked actions for every criterion. Each action names the section it applies to, the exact change, and whether it is a writing change, a design change, or something that needs results or partners. They are in [roadmaps/audited_coverage.md](../01_audited_coverage/01_audited_coverage_roadmap.md), [roadmaps/causal_redistribution.md](../02_causal_redistribution/02_causal_redistribution_roadmap.md) and [roadmaps/conditional_arguments.md](../03_conditional_arguments/03_conditional_arguments_roadmap.md). The actions that would do the most for each proposal are summarized below.

### 01 Audited coverage

The first task is soundness. The main decision rule should use an interval whose coverage is justified for the actual sampling design, and the uncertainty calculation should account for every sampling stage. Experiment E5 needs its own complete-label sample, budgeted honestly, because the random-reading branch never collects the labels it requires. Readers should be validated on the positive matches that decide coverage, since those are the judgments the result depends on.

For significance, the roadmap recommends making one faithful audit of a published comparison a core deliverable, rather than an option, and replacing the scattered small extensions with one adequately sized replication. For originality, it suggests rewriting the novelty claim around what remains distinctive after the closest work, and adding the strongest inexpensive comparison with an existing estimator. A short study specification near the beginning would help clarity, and an executable archive of the planning scripts would raise reproducibility.

### 02 Causal redistribution

The proposal's soundness is now reasonable, and the main gains lie elsewhere. For originality, the roadmap recommends stating the precise contribution and separating two benefits that the design currently mixes: averaging over many outputs, and measuring a reason through the model's own phrasings. A controlled test in which meaning and wording make different predictions would make that separation convincing. For significance, it suggests turning the headline finding into a tested boundary that shows when existing single-phrasing probes fail, and adding one prospective experiment on choosing preference data.

On soundness, three design changes remain: a probe seed that never enters confirmation, validated boundaries between trained and excluded reasons, and uncertainty carried through the whole phrasing-disagreement analysis. Clarity would improve by keeping effect direction, practical size and uncertainty separate in every decision rule, and by stating the scope of the causal claim next to its first appearance.

### 03 Conditional arguments

This proposal is the strongest of the three, and its remaining soundness work is specific. The final audit should be drawn once, after the reading instructions are frozen, and the power calculation should be calibrated to the disagreement the pilot actually measures. The uncertainty calculation should match the article sampling, and the placebo should allow the automated judge to make different mistakes in each condition.

For significance, the roadmap recommends giving model builders a decision the results can inform, such as a rule for choosing between two checkpoints. Beyond that, it suggests testing whether a change to the preference data improves how well writing follows the facts. For clarity, it suggests stating the headline result in the reader's own unit, editorials per 100, and making the decision table handle a change of sign.

## What a 5 would require

All three roadmaps reach the same honest conclusion. Better writing can bring soundness, clarity and reproducibility close to 5, but a 5 in originality or significance would need a result, not a rewrite. For proposal 03, that result would be a repeatable finding about which reasons change when the facts change. For proposal 02, it would be a principle that explains when single phrasings misrepresent changes in whole reasons. For proposal 01, it would be a semantic failure that explains coverage results across settings, or an audit with demonstrably better guarantees.

## Status of the other proposals

Plans 04 to 07 were not revised further in this round.
- Plans 05 and 06 were restored to their last scored versions after interrupted revisions.
- Plan 07 keeps the revision that raised its originality and significance to 4.0 each.
- Plan 04 still contains partial edits from an interrupted soundness pass on November 26. It should be reviewed, or restored from its backup, before anyone relies on it.
