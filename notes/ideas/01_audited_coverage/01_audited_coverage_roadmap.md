# Roadmap for proposal 01: Audited coverage

This roadmap was written on November 27, 2026 from two blind rubric reviews of the [complete version](01_audited_coverage_extended.md). It lists, for each criterion, the actions that would most raise the score, ranked by expected gain for the effort. The [improvement roadmap](../reviews/improvement_roadmap.md) summarizes it alongside the other two proposals.

## 1. Scores

These are the reviewers’ scores, not new assessments. The five criteria and ARR overall use a maximum of 5. NeurIPS and ICML overall uses a maximum of 6.

| Criterion | Review 1 | Review 2 | Mean |
|---|---:|---:|---:|
| Originality | 3.0 | 3.5 | 3.25 |
| Significance | 3.5 | 3.0 | 3.25 |
| Soundness | 2.5 | 2.5 | 2.50 |
| Clarity | 4.5 | 4.5 | 4.50 |
| Reproducibility | 4.0 | 4.0 | 4.00 |
| NeurIPS and ICML overall | 3 | 3 | 3.00 |
| ARR overall | 2.5 | 2.5 | 2.50 |

The immediate priorities are to repair the confirmatory inference and collect the labels that E5 requires. Within each criterion below, actions are ranked by expected gain per unit of effort. These changes would move the proposal toward 5, but cannot guarantee that score.

## 2. Originality

Both reviewers recognize a useful new combination, centered on the signed error in a checkpoint comparison across sampling budgets. They give moderate scores because human coverage judgments, repeated-sampling errors, probability audits and stopping rules already have close precedents. The proposal also misses two relevant papers and understates the overlap with the CoT-Pass@k audit.

1. **Rewrite the novelty claim around the remaining contribution.**

   **Where:** Opening summary; “What is known and what is missing”; “The machine learning contribution.”  
   **Type:** writing change now.

   Replace the broad novelty language with: “We measure how errors in matching claims and reasons change the difference between two checkpoints’ coverage gains. We test how accurately a probability sample of human judgments can recover this comparison, and what that accuracy costs in reading time.”

   Add a short comparison table covering [Fitas’s reusable audits](https://arxiv.org/abs/2608.21496), [Sarkar and Baichoo’s scaling-curve audits and first-success stopping](https://arxiv.org/html/2609.40190v1), and [Taşaltı et al.’s comparisons across model generations and budgets](https://arxiv.org/html/2609.32622v1). Identify precisely which question each leaves open. Keep the rubric’s distinction between prior and contemporaneous work. This would make the originality claim credible, although citation repair alone would not make the contribution more original.

2. **Add the strongest inexpensive estimator comparison.**

   **Where:** “Estimating the distortion on the same responses”; “Statistical analysis”; “Experiments,” E5.  
   **Type:** design change.

   Compare three estimates using the same human labels: the current paired estimate, the exact machine contrast minus the human estimate, and a weighted combination:
   \[
   \widehat\Delta_\lambda=(1-\lambda)M+\lambda m-h.
   \]
   Here, \(M\) uses all machine labels, while \(m\) and \(h\) use the sampled responses. Choose and freeze \(\lambda\) using independent pilot data.

   Credit prediction-dependent weighting to [PPI++](https://arxiv.org/html/2311.01453v2). Report when pairing helps and when it hurts. This costs no additional annotation and establishes whether the proposed efficiency benefit survives an obvious, strong baseline. The comparison could support a new empirical finding; the weighting formula itself should receive credit as established machinery.

3. **Turn H3 into a tested explanation of semantic error.**

   **Where:** “Measurements”; “Experiments,” E1 and E3.  
   **Type:** needs results.

   Extend E1 with matched response variants that preserve the conclusion while changing the reason, remove a necessary condition, or turn endorsement into rebuttal. Include faithful paraphrases as controls, with labels checked independently. Use these cases to develop predictions about matcher failures, then test those predictions on untouched main-study responses.

   In E3, report how false matches and missed paraphrases affect rare and common targets separately, retaining the existing correction in both orders. A strict reviewer would find a repeatable explanation more original than a collection of near-miss examples. The constructed cases must support an explanation that also holds in natural text.

4. **Make the reading-cost result prospective.**

   **Where:** “Experiments,” E2 and E5; “The machine learning contribution.”  
   **Type:** needs results.

   Use E2 to predict which reading design will achieve the best precision at a fixed cost. Freeze that prediction, then test it on separate, fully labeled validation events using actual reading sessions, independent reader assignments and recorded total time.

   Compare the prediction with observed estimation error, interval coverage and reader-hours, including the baselines above. Replay can supplement this experiment, but cannot establish how readers actually behave under another interface. A successful prediction on new events would contribute more than an illustrative crossover fitted to four pilot events.

## 3. Significance

The proposal addresses an important evaluation problem, and its annotated pools could help other researchers. Its present scope nevertheless supports a conclusion about one model pair and one genre, while the other settings receive only four-event checks. Making the published-comparison audit optional leaves the practical consequence uncertain.

1. **Specify the scientific decision that the audit will inform.**

   **Where:** “The machine learning contribution”; “Measurements”; “Risks, and what we learn even if the main hypothesis fails.”  
   **Type:** writing change now.

   Commit to a main results table showing the machine and human estimates of each checkpoint’s gain, their difference, the distortion interval, and the resulting adequacy, distortion or undecided judgment. State whether auditing changes the direction or substantive size of the reported checkpoint comparison.

   Add: “Our practical output is a decision about whether this matcher supports this particular comparison within five percentage points under the stated human protocol.” This gives reviewers a clear use for the measurement and prevents a statistically detectable error from being mistaken for an important scientific consequence.

2. **Make one faithful audit of a published comparison a core deliverable.**

   **Where:** “Experiments,” E7; “Feasibility, timeline, and resources.”  
   **Type:** needs partners or data.

   Secure the necessary outputs and reference materials before committing the annotation budget. Choose the published comparison before inspecting human corrections, and preserve its original reference definition, model conditions and generation unit. For PluralEval, preserve the grouping of ten responses generated in one call; those responses cannot silently become ten independent attempts. Its original claim-based references also differ from this proposal’s claim-and-reason references. [PluralEval](https://aclanthology.org/2026.acl-long.1957.pdf)

   Protect this experiment in the budget instead of dropping it first. If access fails, select another accessible published comparison before annotation begins. This would connect the audit to an existing scientific conclusion, whether that conclusion changes or survives.

3. **Replace scattered descriptive extensions with one adequately sized replication.**

   **Where:** “Experiments,” E6 and E7; “Statistical analysis”; “Feasibility, timeline, and resources.”  
   **Type:** design change.

   Choose one replication question in advance, such as whether the same audit remains useful on Reddit discussions. Size that experiment using the repaired interval procedure and a stated precision goal, rather than assigning four threads by default. Retain the additional response-wise matchers, which reuse existing human labels.

   Fund this replication by reducing weaker exploratory extensions or increasing the annotation budget. If the available sample cannot support a decisive conclusion, describe its limited purpose explicitly. One precise replication would give stronger evidence of usefulness beyond campus essays than several small checks of whether the sign agrees.

4. **Test whether another research team can use the audit to make a decision.**

   **Where:** “The machine learning contribution”; “Experiments,” as a final application; “Feasibility, timeline, and resources.”  
   **Type:** needs partners or data.

   Ask an independent evaluation team to apply the frozen protocol to a new comparison within a declared annotation budget. Record whether it changes or strengthens their model comparison, how much time setup requires, and whether the resulting uncertainty is useful.

   Publish failures as well as successes. This would provide direct evidence that the method can influence evaluation practice, which is closer to the rubric’s significance-5 standard than releasing a resource and predicting that others will use it.

## 4. Soundness

Both reviewers accept the central point-estimation identities and the distinction between descriptive checkpoint differences and causal training effects. They give 2.5 because the main confidence interval can substantially under-cover, while E5 requires labels that the random-16 branch never collects. Unresolved sampling, reader and stopping assumptions also affect the strongest claims.

1. **Replace the current confirmatory decision rule with one whose coverage is justified.**

   **Where:** “Statistical analysis,” especially “The interval,” “When the interval fails,” “The decision” and “Disputed verdicts.”  
   **Type:** design change.

   Replace the present response to failed calibration with: “The ordinary event-level t interval will not authorize a confirmatory conclusion when its coverage is unsupported. Confirmatory decisions will use a preregistered interval justified for the actual sampling design; if that interval crosses a decision boundary, the result is undecided.”

   Derive a conservative interval valid at the planned sample size using the actual sampling probabilities and bounds on weighted contributions. Any sharper procedure needs an explicit justification under stated assumptions. Stress-test the whole procedure under rare large corrections, unequal weights and nearly constant observed errors, but treat simulations as checks rather than proof of coverage. Apply the repair to disputed-label bounds and secondary claims too. This directly removes the principal acceptance blocker.

2. **Collect a separate complete-label sample for E5 and budget it honestly.**

   **Where:** “Experiments,” E5 and E6; “Feasibility, timeline, and resources.”  
   **Type:** design change.

   Before reading begins, randomly select main events for complete labeling of both 64-response pools. Use those events for alternative-subset replays, complete-count comparisons and retrieval-pipeline evaluations. For partially labeled events, preserve the original random 16 for the primary analysis and never treat unobserved labels as known.

   Eight fully labeled main events would add about 140 reader-hours to the 54-event random-16 plan at the proposal’s illustrative prices. Under the unchanged 450-hour cap, eight complete events plus 29 random-16 events would cost about 447 hours, leaving 37 main events and requiring a new power calculation. Eight is a budget illustration, not a justified validation sample size. This makes E5 executable and exposes its real tradeoff with primary precision.

3. **Make the uncertainty calculation match every sampling stage.**

   **Where:** “Data”; “Statistical analysis.”  
   **Type:** design change.

   Specify the event, article, target and response sampling algorithms and derive the uncertainty calculation for that complete procedure. Retain the stated inverse-probability target weights, and derive estimator bounds from their possible values rather than reusing the approximately ±160-point bound for normalized references.

   Separate variation from sampling events from variation due to articles, targets and fresh response pools. When all remaining frame events are sampled, the event-selection component disappears; the other components remain. Explain how any required variance components will be estimated, adding independent repeat draws where necessary. Recompute the design choice and power under this analysis. A strict reviewer could then verify that the claimed precision belongs to the study that will actually run.

4. **Validate readers on the positive matches that determine coverage.**

   **Where:** “Experiments,” E1, E2 and E4; “Risks, and what we learn even if the main hypothesis fails.”  
   **Type:** design change.

   Replace the 80% raw-agreement gate with separate checks for recognizing true witnesses, rejecting near misses, and correctly judging whether a 16-response set contains a match. Set acceptance thresholds before the main study by examining how these errors could move the final contrast, rather than choosing a convenient agreement percentage.

   Test context effects by showing the same response in different positions and neighboring sets to different readers, avoiding repeated exposure by the same reader. Balance reader assignments across conditions and propagate unresolved judgment uncertainty into the final decision. This would address the possibility that readers agree mainly because most answers are “no,” while preserving the honest claim that the endpoint is defined by the human protocol.

5. **Include possible stopping bias in the efficiency comparison.**

   **Where:** “Research question and hypotheses,” H5; “Statistical analysis”; “Experiments,” E4 and E5.  
   **Type:** design change.

   Replace “stopping without it, which is safe only if H5 holds” with: “An interval within ±2 points permits a nonzero stopping effect. Recommendations for future audits will account for that effect and its uncertainty.”

   Compare designs using total estimation error and valid interval coverage at equal cost. Propagate uncertainty about the stopping shift into any later adequacy decision, with joint coverage accounted for, or retain the randomized rereading correction. Include the exact-machine and pilot-weighted baselines described under originality. This would prevent a cheap but biased procedure from winning a comparison that considers only variance.

## 5. Clarity

Both reviews give 4.5 because the proposal explains its central question well, uses helpful examples and states many limitations explicitly. The remaining confusion concerns which claims are exact, which depend on approximations, and which experiments are possible under each reading design.

1. **Give the reader a compact study specification near the beginning.**

   **Where:** Opening summary; “Research question and hypotheses”; “Data.”  
   **Type:** writing change now.

   Add a short paragraph: “We compare the Tülu SFT and DPO checkpoints on the increase in argument coverage from one to sixteen responses. Our primary outcome is the automatic matcher’s estimate of that difference minus the estimate under a blinded human reading protocol. We ask whether this error exceeds five percentage points over the defined event frame.”

   Immediately explain that the reference weights published argument occurrences, with equal article weight, rather than counting every distinct reason equally. Keep the distinction between the observed pools and expected results from fresh pools nearby. This would let a reviewer identify the target quantity before encountering the notation.

2. **Separate mathematical facts, planning inputs and empirical claims.**

   **Where:** “Key ideas in plain language”; “Statistical analysis”; “Experiments.”  
   **Type:** writing change now.

   Label statements consistently as “proved under stated assumptions,” “illustrative planning input,” or “to be measured.” Add a design table listing, for complete reading, random-16 reading and stopping: required labels, estimator, remaining uncertainty, available replays and reading cost.

   Rewrite H4 as a prospective test: “We will test whether pilot measurements correctly predict the relative precision and cost of the reading designs on new events.” Keep the 6.6-point and 12.9-point crossovers in the illustrative calculation. This would stop hypothetical inputs from sounding like established properties of semantic auditing.

3. **Replace conclusions that the proposed evidence cannot identify.**

   **Where:** “A concrete puzzle from campus opinion pages”; “Experiments,” E4, E5 and E6; “Statistical analysis.”  
   **Type:** writing change now.

   Replace E6’s interpretation with: “Similar distortions across matchers are consistent with shared matcher failures, reference ambiguity, or both; this comparison does not distinguish them.” Replace E5’s diagnosis with: “A reversed ranking would require examining costs, variance estimates and reader behavior.”

   In E4, describe reader variation as an additional uncertainty source without declaring it larger than matcher error unless that comparison is measured. Change “Published work assumes otherwise” to identify PluralEval specifically, and change H2’s reference to wrong “levels” to wrong “gains.” These small edits would make each conclusion match the evidence that supports it.

## 6. Reproducibility

Both reviewers credit the planned release of outputs, labels, sampling records and analysis code. They stop at 4 because important procedures remain underspecified and neither could locate the planning scripts needed to reproduce all quantitative claims. The path to 5 is an executable archive with stable access to the necessary inputs.

1. **Deliver the planning implementation before using its numbers to justify the study.**

   **Where:** “Statistical analysis”; “Feasibility, timeline, and resources”; “Procedure.”  
   **Type:** design change.

   Supply `checks_identities.py`, `interval_checks.py`, `design_rule_r16.py`, `worked_example.py` and `feasibility.py`, with their inputs, random seeds, simulation counts and expected outputs. Provide one command that rebuilds every planning number and figure, including the stopping crossover that reviewers could not reconstruct.

   Include checks of the estimator identities and simulations that reproduce the documented interval failures. This would make the proposal’s quantitative foundation independently inspectable before expensive annotation begins.

2. **Specify the complete sampling and annotation record.**

   **Where:** “Data”; “Models and tools”; “Procedure,” with a protocol appendix.  
   **Type:** writing change now.

   Publish exact event queries and eligibility rules, article and target selection procedures, inclusion probabilities, prompts, chat templates, matcher settings, retrieval tie rules and adjudication instructions. Include concrete examples of a faithful match, a different reason, a missing condition and a rebuttal.

   Define a record format containing event, target and response identifiers; selection probabilities; subset and order; reader assignment; raw and adjudicated labels; witness quotations; timing; and whether the pool is fully labeled. Specify how malformed judge outputs and incomplete reading sessions are handled. A second team should be able to reconstruct the sample without asking which undocumented choice was made.

3. **Secure stable access to the reference material.**

   **Where:** “Data”; “Procedure”; “Feasibility, timeline, and resources.”  
   **Type:** needs partners or data.

   Create a source-by-source release inventory stating which exact passages, derived references and archived inputs can be shared, and how researchers can access any restricted material. Preserve version identifiers and content hashes alongside provenance and passage locations.

   Resolve access before finalizing the benchmark. Links to live newspaper pages alone do not preserve the text readers saw. This action would make it possible to reproduce the semantic judgments, rather than only rerun calculations over existing labels.

4. **Require an independent reproduction from the archive.**

   **Where:** “Procedure”; “Feasibility, timeline, and resources.”  
   **Type:** needs results.

   Have someone outside the analysis team rebuild the primary estimate, interval, decision and main figures from a clean environment using only the release instructions. Record discrepancies and repair the archive until the results agree.

   Provide a CPU-only route from saved outputs and labels, plus a separate route for regenerating model responses with pinned software and model revisions. State which regenerated quantities may vary. A successful independent run would directly support the rubric’s claim that the results are easily reproduced.

## 7. What a 5 in originality and significance would really require

A 5 in originality is difficult under this rubric because the current contribution has substantial close precedent. Better positioning can establish a strong, honest contribution, but the highest score would require an additional central insight: for example, a previously unrecognized semantic failure that explains results across settings, or a substantially better audit with demonstrated guarantees and practical savings.

A 5 in significance would require evidence that the work changes evaluation practice. That could mean revising consequential published conclusions, establishing reliable conditions under which those conclusions can be trusted, or enabling other teams to make useful comparisons at an affordable cost. A surprising reversal is not required, but usefulness beyond this one study must be demonstrated.