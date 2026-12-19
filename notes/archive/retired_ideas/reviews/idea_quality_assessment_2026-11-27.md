# Quality assessment of the seven research ideas

Assessment date: November 27, 2026. Scores assess the proposals currently in this checkout, not completed papers or demonstrated findings.

**Recommendation:** prioritize **02 Causal redistribution** for a causal training study or **03 Conditional arguments** for an evaluation study requiring no training. **07 Goodhart in people and machines** has the strongest combination of novelty and potential significance, but its full program needs substantially more funding and coordination. **05 Model merging** is the strongest alternative for a methods-oriented project. **04 Time-capsule campuses** needs the most revision before its main attribution claim is defensible.

The seven ideas are distinct. The short and extended documents for 01–03 are versions of the same ideas, not six separate proposals. I used the extended versions for their operative designs and recorded consequential differences from the summaries below.

## Rubric and interpretation

I retain the repository's [1–5 rubric](../../../ideas/reviews/review_rubric.md), in half-point increments, for novelty, significance and technical soundness, and add feasibility as requested. I do not score clarity as a substitute for technical quality.

| Dimension | 1 | 3 | 4 | 5 |
|---|---|---|---|---|
| Novelty | Already established in substantially the same form | Useful extension or combination with close precedents | Clearly new contribution in an important respect | Exceptional departure with only distant precedents |
| Significance | Little useful knowledge or practical consequence | Useful to a particular research community | Likely to inform subsequent research or practice | Credible potential to change a field |
| Technical soundness | Design cannot support its central claim | Plausible design with material unresolved assumptions | Strong design; limitations are manageable and claims appropriately scoped | Exceptionally complete and convincing justification |
| Feasibility | No credible execution path | Executable with a capable team, but substantial work or dependencies remain | Manageable scope, established methods and modest unresolved dependencies | Ready to execute with verified resources and minimal delivery risk |

Half points indicate intermediate judgments. **Significance concerns a credible successful result; feasibility concerns obtaining an informative result, including a null, with the full design as written.** A high significance score therefore does not imply a recommendation to undertake the whole project now. Feasibility assumes the proposed small academic team and shared H100 access; neither funding, staffing nor an allocation was independently confirmed.

For comparability with the existing review record, I use its October 4, 2026 contemporaneous-work cutoff. Papers first public on or after that date inform comparisons and execution priorities but do not reduce novelty scores. This is the repository's review convention, not a claim that contemporaneous overlap is irrelevant to project selection.

These are judgment scores, not measured quantities. Treat a half-point difference as a weak ordering. I omit an averaged overall score because the dimensions are ordinal and a severe identification or feasibility problem should not disappear inside an average.

## Scorecard

| ID | Idea | Novelty | Significance | Technical soundness | Feasibility | Assessment |
|---|---|---:|---:|---:|---:|---|
| 01 | Audited coverage | **3.0** | **3.5** | **4.0** | **3.5** | Strong measurement design; narrower standalone contribution |
| 02 | Causal redistribution | **3.5** | **4.0** | **4.0** | **3.5** | Best controlled causal study of training effects |
| 03 | Conditional arguments | **3.5** | **4.0** | **4.0** | **3.5** | Best focused evaluation study; clear, testable outcome |
| 04 | Time-capsule campuses | **3.5** | **4.0** | **2.5** | **2.5** | Interesting forecasting program; attribution remains fragile |
| 05 | Merging erases local voices | **3.5** | **4.0** | **3.5** | **3.0** | Promising predictive audit; theory's applicability is decisive |
| 06 | Version shocks | **3.5** | **4.5** | **3.0** | **2.5** | Important question; strongest evidence comes from its randomized study |
| 07 | Goodhart in people and machines | **4.0** | **4.5** | **3.5** | **2.5** | Highest research upside; too broad for one initial study |

Confidence is higher in the design and resource comparisons than in claims of literature completeness or eventual impact. The literature checks were targeted searches and primary-source checks, not an exhaustive systematic review.

## 01 — Audited coverage

Sources: [summary](../01_audited_coverage/01_audited_coverage.md), [extended plan](../01_audited_coverage/01_audited_coverage_extended.md), especially §§3, 5.3–5.6, 6.5 and 8.

**Novelty — 3.0.** Neither human-reference coverage nor correcting automated evaluations with human labels is new. [Yang et al.](https://arxiv.org/abs/2608.05576) measure coverage of human response distributions, [PluralEval](https://aclanthology.org/2026.acl-long.1957/) evaluates coverage of crowd viewpoints, and [prediction-powered inference](https://arxiv.org/abs/2301.09633) supplies the general correction principle. The distinct contribution is estimating the *signed distortion of a difference in coverage gains across checkpoints and budgets*, together with a measured reader-cost comparison. That is a useful, well-specified extension, but a narrow one. The combinatorial identity and inverse-probability correction should not carry claims of theoretical originality.

**Significance — 3.5.** A matcher can change the apparent benefit of extra sampling even when its pairwise accuracy looks acceptable. Demonstrating a consequential error would matter to pluralism, ideation and judge-based repeated-sampling evaluations. However, the main study establishes adequacy or inadequacy for one matcher, one lineage, one budget contrast and one reference population. The transfer studies are too small to establish broad prevalence. If error cancels and the simpler audit is equally efficient, the main value is methodological infrastructure for the other proposals.

**Technical soundness — 4.0.** The fixed-pool/fresh-generation distinction, paired machine–human residuals, probability sampling, complete reading of random subsets, and explicit equivalence margin are strong. I independently checked the random-subset gain identity by exhaustive enumeration in a small example. The plan also correctly admits that rare corrections and small numbers of events can undermine the normal approximation.

Remaining issues: a four-event pilot is weak support for selecting between designs; reader agreement does not establish correctness; repeated writers and related events can reduce effective replication. There is also a concrete bound qualification: the stated ±160-point event-distortion bound assumes normalized target weights, whereas inverse-probability target sampling allows their realized sum to exceed one. Any bounded-variable calculation must use the actual sampling weights and inclusion probabilities. This does not invalidate the audit's unbiasedness.

**Feasibility — 3.5.** About 73 H100-hours is modest; approximately **945 reader-hours**, roughly $19,000 at the stated rate before additional overhead, is not. The required number of eligible multi-article events is also unverified. Execution is plausible over eight months with the specified readers, but this is not a cheap labeling exercise.

**What would raise the scores:** demonstrate consequential distortion in a recognizable published evaluation; benchmark against strong standard difference-estimator allocation methods at equal cost; publish the interval and design-choice scripts; validate agreement and timing on natural difficult cases. Preserve the short plan's wider estimator baselines when narrowing the confirmatory design.

**Best first investment:** establish the event frame and time a fully adjudicated pilot. Expand only if the contrast can be resolved within the available reading budget. The audit is useful to the portfolio even if a separate paper is not justified.

## 02 — Causal redistribution

Sources: [summary](../02_causal_redistribution/02_causal_redistribution.md), [extended plan](../02_causal_redistribution/02_causal_redistribution_extended.md), especially §§3, 5.2–5.4, 6.1, 6.5 and 8.

**Novelty — 3.5.** Preference-training spillover and update-based prediction have close precedents in [Learning Dynamics of LLM Finetuning](https://arxiv.org/abs/2407.10490) and [Alignment Dynamics](https://arxiv.org/abs/2605.18309). [Value Drifts, §6.1](https://arxiv.org/html/2510.26707v2) explicitly reverses preference labels on fixed candidate texts. The new question is the change in the balance between *two untrained reason classes supporting the same stance*, plus whether class-level probes improve on individual phrasings. This is a substantive refinement, not a new general theory of preference generalization. [Predicting Alignment Generalization](https://arxiv.org/abs/2610.12410), first posted October 8, is a contemporaneous comparison, not a novelty deduction.

**Significance — 4.0.** The experiment can identify a training-data intervention that changes which people's concerns a model expresses, even when its stated policy position remains unchanged. That is more informative than another aggregate diversity decrease. Predicting such shifts could help preference-data construction. The main limitation is that the admission gate excludes genuinely rare reasons: findings cannot establish what happens to the hardest-to-recover minority concerns.

**Technical soundness — 4.0.** Reversing winners while holding texts, exposure, initialization and optimization settings matched gives a clear causal estimand. The relative-share outcome separates selective redistribution from a common multiplicative decline. Absolute rates, mention-based access, manipulation checks and empty-cell bounds prevent several tempting misinterpretations. Auditing whole paired cells is a particularly good response to the bias of correcting counts and then forming a ratio.

The gradient identity is valid for fixed classes and the specified sampling distribution, but a deliberately enriched one-step probe is not the actual stochastic training trajectory. Its terminal ranking must be established empirically. The seed-level interval supports the fixed bank, not new event families; about six families cannot establish a universal semantic law. The style control is underpowered for equivalence, as §6.5 acknowledges. Its H5 wording should therefore not treat an interval containing zero as evidence that style has no effect. Shared human misclassification of rewarded and untrained reasons remains a plausible artifact.

**Feasibility — 3.5.** The default design needs about **207 H100-hours with reserve**, **517 annotation hours**, and hundreds of adapter fits over nine months. Computation is manageable; finding 16 valid blocks, keeping the untrained reasons distinct, and satisfying the frequency gate are the main risks. The all-human fallback adds substantial work.

**What would raise the scores:** validate the blocks and manipulation first; compare forecasts on entirely new event families; give a stronger style control a meaningful equivalence margin; show a practically useful prediction gain over lexical and existing gradient baselines. Extend to rare reasons or another training regime only after the core result is secure.

**Best first investment:** the four-block pilot, with fully human-coded outputs and an actual one-step forecast check. This is my first choice if the desired contribution is causal understanding of post-training.

## 03 — Conditional arguments

Sources: [summary](../03_conditional_arguments/03_conditional_arguments.md), [extended plan](../03_conditional_arguments/03_conditional_arguments_extended.md), especially §§3, 5.1–5.6, 6.1, 6.5 and 8.

**Novelty — 3.5.** [Argument Collapse](https://arxiv.org/abs/2606.01736) already documents repeated supporting arguments, and [PairPref](https://arxiv.org/abs/2609.34526) already changes contextual applicability while comparing selection and free generation. Those precedents narrow the claim. The contribution here is the conjunction of an *unannounced argumentative reason*, randomized enabling/disabling facts, freely chosen positions, lineage-stage comparisons and same-information human writing. It is a clear new evaluation target, although most experimental components are established.

**Significance — 4.0.** Whether models spontaneously use the facts that make an argument applicable matters directly to writing quality. The paired briefs could become a useful benchmark for training and evaluation. The interpretation is strongest for context-conditioned assertion behavior, not internal reasoning or argument quality in general.

**Technical soundness — 4.0.** The plan carefully separates assertion from factual appropriateness, validates that the disabling fact really rules out even hedged versions, includes placebo edits and comprehension probes, and randomizes assigned position instead of conditioning on a post-treatment stance. The 64-family extension and half-audited replication improve the original design materially.

The principal interpretive limitation is already recognized but must govern the headline: a smaller difference between enabling and disabling conditions need not mean worse reasoning. A model can stop making both valid and invalid versions, or choose a different supported reason. The supporting and disabling rates, alternative supported reasons, length and refusals should accompany every primary result. Comparing released checkpoints identifies a difference between training packages; it does not isolate the DPO objective. Four human writers per brief give a rough reference, not a strong equivalence test against people. Closely related scenarios or events can also lower power below the 64-independent-family calculation.

**Feasibility — 3.5.** About **30 H100-hours**, **700 annotation hours** and **512 writers** are plausible over six months, with roughly $16,700 in the plan's reading and writer payments. Scenario construction and reliable coding dominate the workload. This is the easiest core experiment to start because it requires no model training, although its full human evaluation is substantial.

**What would raise the scores:** show that the effect survives independent briefs, strict assertion labels and adequate output-length comparisons; validate the same pattern beyond campus policies; reproduce power calculations under measured disagreement and event clustering; report selective appropriateness and valid alternatives alongside the rate difference. A subsequent randomized training intervention would strengthen causal interpretation.

**Best first investment:** eight carefully checked development families, followed by the registered core factorial study. Defer the natural-link reconstruction study, which adds cost and a different estimand.

## 04 — Time-capsule campuses

Source: [plan](../04_time_capsule_campuses/04_time_capsule_campuses.md), especially §§5.4–5.8, 6.4–6.5 and 8.

**Novelty — 3.5.** [Chronologically Consistent LLMs](https://arxiv.org/abs/2502.21206) supplies the temporal-model premise, and [Chernozhukov, Wüthrich and Zhu](https://arxiv.org/abs/1712.09089) supplies the counterfactual permutation-inference framework. Applying them jointly to community writing, with planted editing and prospective validation, is interesting. CollapseCast's prospective multi-step forecasts could be the more distinctive contribution if low-dimensional state variables predict independent long runs. Neither a chronological model nor a calibrated forecast is itself a newly identified no-AI counterfactual.

**Significance — 4.0.** A dependable way to assess community-level change would be valuable, and a benchmark exposing the limits of social simulators could also matter. The present main design is better positioned to detect a departure from historical predictability than to quantify how much AI caused it. Its recipe-equivalent share is explicitly an equivalent experimental dose, not adoption prevalence.

**Technical soundness — 2.5.** Several remaining issues affect central claims:

1. **Prediction error is not treatment identification.** The permutation test needs invariance of semester residuals. Overlapping tuning windows, changing model vintages, pandemic effects and editorial turnover make that a strong substantive assumption. Passing a few pre-period diagnostics cannot establish it. Synthetic plants validate recovery under the planted process, not absence of real-world confounding.
2. **The primary distinctiveness measure is incomplete.** In population form, with unit embeddings, it depends on campus centroids. Two campuses can have the same centroid and entirely different multimodal distributions, producing zero distinctiveness. Thus the statement that zero means interchangeable campuses is too strong. Add a distribution-sensitive outcome and a human argument-composition check.
3. **The rollout analysis has seven clusters and endogenous adoption.** Permuting adoption dates requires an assignment-exchangeability assumption stronger than ordinary parallel trends. Residualizing outcomes does not create it. A Wald ratio additionally needs a valid exclusion restriction and a defensible exposure measure; a weak-instrument interval alone does not supply these.
4. **CollapseCast needs a rate qualification.** Its triangular recurrence can have an error proportional to `k q^k` when the drift and dispersion contraction factors coincide, rather than a uniform constant times `q^k`. Convergence can still hold; the stated exact geometric-rate claim and its finite-horizon use need revision. The fixed-point error bound also should not be described as a bound for every transient without an initial-error term.

These are additional issues beyond the important limitations the plan already acknowledges. The detailed counterexample below isolates the rate problem.

**Feasibility — 2.5.** Approximately **540 H100-hours**, **94 annotation hours**, a **200-person co-writing study**, two corpora, retrospective and prospective collections, and separate forecasting and collapse programs create a large integration burden. The fall-2027 validation cannot finish before January 2028. The small number of independent historical periods remains a constraint even with ample computation.

**What would raise the scores:** separate calibrated forecasting from causal attribution; validate a distribution-sensitive outcome; make a direct non-generative predictor a serious stopping baseline; correct the dynamical result; narrow the first paper to either simulator validation or CollapseCast. Reserve causal AI-effect claims for an independently defensible assignment or exposure design.

**Best first investment:** pre-2023 backtests against a direct predictor and a sufficient-state test for CollapseCast. Do not start the complete attribution program before those pass.

## 05 — Merging erases local voices

Source: [plan](../05_merging_erases_local_voices/05_merging_erases_local_voices.md), especially §§3, 5.4–5.11, 6.3–6.5 and E6–E8.

**Novelty — 3.5.** [Fuse to Forget](https://aclanthology.org/2024.emnlp-main.1045/) already finds selective loss of unshared knowledge. [Twin-Merging](https://arxiv.org/abs/2406.15479) and [Split-Merge](https://aclanthology.org/2025.emnlp-main.1533/) already combine shared and specialized components with routing. The meaningful new contribution is a *prospective audit of retention and leakage*, its regime of validity, and whether it improves a deployment decision. The `m/K` penalty is a consequence of the local pooling approximation; thresholding a posterior under a linear objective is classical decision theory. The plan appropriately acknowledges much of this.

**Significance — 4.0.** Average model performance can hide losses to smaller linguistic or community groups. An audit that predicts these losses before expensive selection or deployment would be useful. The significance depends on showing loss of relevant knowledge or arguments, not merely a lower probability for campus names or familiar local tokens.

**Technical soundness — 3.5.** The exact ensemble reference, planted support/exposure factorial, update-scaled control, dense-product LoRA averaging, quality measures and equal-gate comparisons are strong. It is also correct to distinguish token log-odds from passage likelihood and to label the sampled curvature bound as uncertified.

The major uncertainty is applicability. The static-ray and routing-frontier results depend on separable private components, a specified combination class and a particular normalized linear objective. Real dense updates, overlapping varieties and arbitrary public merges need not satisfy those conditions. A sampled Hessian maximum plus bootstrap does not certify a supremum over a continuous region. The audit's abstention rate and the size of its error allowances matter as much as correlations among retained cases. Its value must also beat simply evaluating candidate merges on held-out data after accounting for audit cost. Where the target campus or language is explicitly supplied, a direct label router is a necessary baseline: recognition is not always an inference problem.

**Feasibility — 3.0.** About **960 H100-hours**, **160 annotation hours**, roughly **380 experts**, 14 language varieties and 60 public merges is a substantial six-month engineering program. Checkpoint downloading, architecture/configuration validation, routing and curvature computation may dominate the nominal GPU arithmetic. The claim that one student can execute the entire program needs a demonstrated pilot.

**What would raise the scores:** prove predictive usefulness under measured residual overlap; compare with abstaining Split-Merge and thresholded Twin-Merging at equal cost; report aggregate argument/fact retention as well as normalized shares; assess audit decision regret, uncertainty calibration and rejected cases. A clear win on genuinely unseen model families would be more valuable than adding every extension.

**Best first investment:** a small campus experiment establishing whether the bound is informative and the audit predicts behavioral retention. Defer federated training and preference soups until the core mechanism survives.

## 06 — Version shocks

Source: [plan](../06_version_shocks/06_version_shocks.md), especially §§5.3–5.6, 6.1, 6.5 and E1–E7.

**Novelty — 3.5.** Human uptake of model language is established: [Yakura et al.](https://arxiv.org/abs/2409.01754) includes a randomized experiment with persistence after a distractor task, and [Beyond Via](https://arxiv.org/abs/2603.25638) models changing language-model contributions to academic text. The strongest remaining novelty is durable, randomized exposure reversal in independently written essays, together with version-specific field evidence. The retraining law is a useful conditional recurrence, not a general new model-collapse mechanism.

**Significance — 4.5.** Establishing that assistant behavior persists in unaided writing for months, changes substantive reasons, and can be redirected would have consequences beyond NLP evaluation. The connection to future training corpora is potentially important, but the proposed small-model experiment cannot by itself quantify what future frontier models will lose.

**Technical soundness — 3.0.** The distinction between median-zero assumptions for signs and mean-zero assumptions for magnitudes is careful. The observational-equivalence result correctly explains why one aggregate switch cannot separate copying from internalization. The randomized crossover is much stronger evidence than the retrospective time series.

The field identification remains fragile. The main 2024 change bundled new models, expanded access and changing adoption; campus dates are often only monthly and the principal windows span months. API snapshots, WildChat outputs and donated chats can differ in prompts, user mix and product configuration. Splitting prompt batteries reduces sampling error; it does not remove those systematic discrepancies. Feature-selection on both fingerprint halves can also invalidate the intended independent-measurement interpretation unless selection uses a separate split. Reversals support internalization only with credible bounds on remaining copying, stable exposure and a counterfactual trend. The plan states many of these conditions, but observing many correlated features does not replace independent treatment variation.

The retraining recurrence is algebraically correct under constant feature shortfall and pass-through. Those constants may change across generations, and exponentially tilted historical documents are a proxy for internalized human writing, not a validation of that channel itself.

**Feasibility — 2.5.** About **300 H100-hours**, **175 annotation hours**, **$27,000 participant payments**, a **300-donor panel**, **180 crossover participants**, 90 million API tokens and prolonged follow-up are substantial dependencies. Historical product outputs cannot simply be regenerated. The impending API deadlines are real: the official [deprecation table](https://developers.openai.com/api/docs/deprecations) lists December 11, 2026 for the named GPT-5 snapshot and January 14, 2027 for the listed GPT-4o snapshots. There is also an arithmetic inconsistency in E1: 600 tasks × four operations × five samples gives **12,000**, not 6,000, outputs per version unless an unstated allocation halves the battery.

**What would raise the scores:** center the paper on the randomized writing study; run the export and recruitment pilot before relying on donated history; preserve exact product/API distinctions; use a third split for selecting features; correct the sampling budget; include genuinely unaided post-exposure texts in a smaller retraining validation. Use the historical analyses as corroborating evidence with explicitly conditional effect sizes.

**Best first investment:** assess fingerprint recoverability and run a small randomized exposure pilot. The crossover could become a strong standalone project even if retrospective attribution fails.

## 07 — Goodhart in people and machines

Source: [plan](../07_pluralism_paradox/07_pluralism_paradox.md), especially §§3, 5.3–5.8, 6.4–6.5 and E3–E7.

**Novelty — 4.0.** Gaussian quadratic selection updates have a close algorithmic precedent in [MORE](https://proceedings.neurips.cc/paper/2015/hash/36ac8e558ac7690b6f44e2cb5ef93322-Abstract.html), and strategic incentives that affect content diversity are studied by [Eilat and Rosenfeld](https://proceedings.mlr.press/v202/eilat23a.html). The distinctive contribution is measuring feasible changes in real writers, manipulating score curvature, and filing quantitative forecasts of *between-writer convergence* before outcomes exist. This is more original than the general claim that evaluators induce gaming. [Wang et al.](https://arxiv.org/abs/2611.03244), first posted November 2, is a close contemporaneous machine-side forecasting comparison. Its covariance approach makes the second-moment and human-transfer tests particularly important, without reducing the score under the chosen convention.

**Significance — 4.5.** If an audit predicts which graders induce hollow signals or convergence, and a corrected evaluator improves substantive reasoning without erasing differences, the result would inform education, writing tools and reward-model design. The optimizer-specific perspective is useful: the same judge may behave differently when optimized by people and models.

**Technical soundness — 3.5.** Randomized score-only arms, no-feedback controls, an independent human outcome audit, explicit baselines, actual finite-menu choice rules, a non-Gaussian failure diagnostic and a free-revision replication are unusually thorough. The plan correctly separates diversity of positions from polarization, and contraction in the feasible-change metric from contraction in ordinary measured coordinates.

What remains uncertain is the bridge from the equations to people. Four revision alternatives give little information about individual feasible variation; pooled covariance and pilot choice behavior may shift under repeated feedback and across debates. Creating a deliberately concave score makes directional convergence unsurprising, so *accurate held-out magnitude forecasts and gains over candidate reweighting* must carry the main contribution. Instrument-derived scores and instrument-derived outcomes also risk measuring optimization of the same imperfect proxy twice; the blinded ratings are essential, not optional.

Two analysis rules need revision. Non-significant contraction is not by itself a refutation; it may be an inconclusive result. A failed 90% prediction interval is a calibration failure with an expected false-failure rate, not certain disproof of the mechanism. Also, trimming the arm with less attrition is not automatically a valid bound on a covariance/differentiation ratio: specify the missingness/monotonicity assumptions and derive bounds for this outcome. Last-observation carry-forward estimates the effect on recorded revisions, not necessarily final writing.

**Feasibility — 2.5.** The complete program proposes **1,680 participants**, approximately **$57,000 in participant payments**, **440 annotation hours**, and **1,700 H100-hours with reserve**, plus classroom partners and follow-ups. It is a funded multi-study program. The proposed January machine-only submission also omits the human forecasting evidence that earns much of this idea's novelty and significance; its rating should not inherit the full program's scores automatically.

**What would raise the scores:** prospectively beat nonparametric candidate reweighting and second-moment covariance baselines; establish transfer to new debates and free revision; show calibrated forecasts on an unseen real judge; demonstrate that the remedy improves blinded substantive ratings. Secure staffing and participant funding before treating all eight experiments as a deliverable.

**Best first investment:** validate the instruments, run the menu pilot, then conduct a properly powered control-versus-concave forecast experiment with a matched machine study. Add the remedy and real-judge replication after that core succeeds.

## Cross-proposal findings and priorities

**The present documents are unusually explicit about limitations.** They distinguish observations from illustrative numbers, include negative controls, and often state exactly what their estimands cannot show. These are reasons for the relatively strong soundness ratings of 01–03. Acknowledging an assumption, however, does not make the assumption plausible or establish power under it.

**The proposed power calculations are not yet reproducible from this checkout.** I did not locate the named `checks_identities.py`, `interval_checks.py`, `design_rule_r16.py`, `worked_example.py` or `feasibility.py` files. Other simulation tables also lack an executable path here. Their percentages should be treated as reported planning results until scripts, seeds and inputs are versioned. I did not rerun the proposed full experiments or their power simulations.

**The archive is a resource, not a ready benchmark.** A read-only local check confirmed ten materialized Parquet files and eight pointer files. The 2010–2024 filter gives 41,631 stored rows, including 5,113 Stanford rows; excluding Stanford gives 36,518 before deduplication and eligibility screening. Stanford's median stored body length is 90 characters across its file. These observations corroborate the plans' extraction concern. They do not verify every historical trend, article count after cleaning, or eligible event/family count.

**Reference populations require discipline.** Published arguments are selected by writers and editors. Coverage of those arguments is not coverage of everything students think, and matching their distribution is not automatically good reasoning. The controlled plans address this by making narrower operational claims. The historical plans need the same restraint in their headlines.

**Reconcile versions before preregistration.**

| Idea | Consequential difference |
|---|---|
| 01 | Summary emphasizes target-sampled stopping and fixed-pool bounds; extended plan makes complete reading or a random 16 the main design and uses a frame-level interval. |
| 02 | Summary proposes correcting multinomial counts before a share calculation; extended plan correctly recognizes ratio bias and corrects whole paired-cell contrasts instead. It also changes the probe step and confirmation scope. |
| 03 | Summary has 40 scenarios, a 256-token cap and an eight-scenario assigned-position pilot; extended plan has 64 test families, a 512-token cap and assignment across all families. |

These are not extra ideas and were not counted as extra contributions. The more complete designs received the ratings above.

**Recommended order of investment:**

1. **Choose 02 or 03 as the first main study.** Prefer 02 for causal training effects and 03 for a clearer evaluation artifact with less engineering. They are tied on the four-dimensional scorecard for different reasons.
2. **Build only the portion of 01 needed to validate the chosen study**, unless its pilot independently reveals a compelling transferable evaluator error.
3. **Choose 05 for a methods-focused expansion**, or **a reduced 07 for the larger conceptual bet**. They call for different skills and resource commitments.
4. **Separate 06's randomized internalization study from its field-attribution and retraining programs.** Preserve time-sensitive data only after a concrete battery and budget are settled.
5. **Reframe 04 around forecasting validity or CollapseCast first.** Treat historical AI attribution as an additional research problem, not an automatic consequence of calibration.

## Mathematical checks supporting the ratings

These checks establish or challenge specific claims; they are not empirical results for the proposals.

**01: random-subset correction.** For an eight-response pool, budget four, human-positive positions `{0,3}` and machine-positive positions `{0,1,2}`, the exact difference in gains is `0.0178571428571429`. Exhaustively averaging the paired subset estimator over all 70 subsets gives the same value. This supports the proposed unbiasedness argument. Separately, two target weights `0.9, 0.1`, sampled one at a time with probability `0.5`, give realized inverse-probability weight sums `1.8` or `0.2`. Thus normalized-weight bounds cannot simply be reused after such sampling.

**04: equal centroids do not imply equal communities.** Let one campus place equal mass on unit vectors `+x` and `−x`, and another on `+y` and `−y`, with orthogonal axes. Both means are zero, both population dispersions are one, and the pooled dispersion is one. The proposed population distinctiveness is therefore zero, although the distributions have disjoint support. Finite-sample normalization does not repair this population-level limitation.

**04: coincident contraction factors.** Use the proposed recursion with `λ = 0.5`, `T(x) = x`, `H(x) = 0.1 + x` and real dispersion `r = 0.4`. The stated assumptions give `L = κ = 1` and contraction factor `q = 0.5`. Its fixed point is `g* = 0.2, d* = 0.42`. Starting from `g₀ = 0.3, d₀ = 0.42`, direct substitution gives

```text
g_k − g* = 0.1 × 0.5^k
d_k − d* = 0.5^k × [0.02 k + 0.01(1 − 0.5^k)].
```

The second error is not bounded by a constant times `0.5^k` for all k, although it converges and has asymptotic root rate 0.5. State the polynomial prefactor, distinguish root rate from a finite-step bound, or use any slightly larger geometric factor. A numerical recurrence reproduced normalized errors `0.025`, `0.1096875`, `0.209990234` and `0.40999999` at steps 1, 5, 10 and 20.

**02, 03, 05–07: scope of the algebra.** Direct differentiation supports 02's class-gradient identity under fixed class labels; linearity supports 03's audited rate contrast; Taylor expansion supports 05's pooling remainder with a true curvature bound; substitution supports 06's constant-parameter tail recurrence; completing the square supports 07's Gaussian quadratic tilt. None of those identities establishes the empirical assumptions needed for terminal-training prediction, causal field attribution or human revision behavior. Those remain the decisive experimental tests.
