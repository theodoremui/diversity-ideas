# Roadmap for proposal 02: Causal redistribution

This roadmap was written on November 27, 2026 from two blind rubric reviews of the [complete version](02_causal_redistribution_extended.md). It lists, for each criterion, the actions that would most raise the score, ranked by expected gain for the effort. The [improvement roadmap](../reviews/improvement_roadmap.md) summarizes it alongside the other two proposals.

## 1. Scores

Two blind reviews gave identical scores. These are their assessments of the proposed completed study, including its promised releases.

| Criterion | Review 1 | Review 2 | Mean |
|---|---:|---:|---:|
| Originality | 3.5 | 3.5 | 3.5 |
| Significance | 3 | 3 | 3.0 |
| Soundness | 3.5 | 3.5 | 3.5 |
| Clarity | 4.5 | 4.5 | 4.5 |
| Reproducibility | 4 | 4 | 4.0 |
| NeurIPS and ICML overall | 3 | 3 | 3.0 |
| ARR overall | 3 | 3 | 3.0 |

The five criteria and ARR overall have a maximum of 5. NeurIPS and ICML overall have a maximum of 6.

The actions below are ranked within each criterion by expected gain per unit of effort. They describe a path toward 5, not a promise that completing a checklist will earn that score.

## 2. Roadmap by criterion

### Originality

The distinctive contribution is the experiment on two excluded reasons supporting the same position. Both reviewers find close precedents for the individual ingredients, so another demonstration that preference training affects unseen answers would add relatively little. A higher score requires a new finding about when reasoning at the level of whole reason classes changes our conclusions.

1. **State the precise contribution and repair the literature comparison.**  
   **Where:** Section 3, “What is known and what is missing,” and Section 4, “The machine learning contribution.” **Type: writing change now.**

   Replace the opening of “What is missing” with: “Prior work studies preference spillover, behavior-level attribution, and diversity among arguments for a fixed stance. We test whether reversing preferences between two reasons changes the relative probability of two excluded reasons supporting that same stance, and whether measuring whole reason classes improves prediction.”

   Add Kowal et al.’s [*Concept Influence*](https://arxiv.org/html/2602.14869v1) and Sunwoo Kim et al.’s [*Form Over Content*](https://arxiv.org/html/2609.19589v1). Correct the blanket description of earlier outcomes as strings or broad properties, since Cao et al. already study [argument diversity under claim and stance constraints](https://aclanthology.org/2025.findings-emnlp.1223/). Both missing papers appeared before the rubric’s cutoff. This would persuade a strict reviewer that the contribution survives a fair comparison with its closest predecessors.

2. **Separate the benefit of averaging from the benefit of using the model’s own phrasings.**  
   **Where:** Section 6.4, “Forecasting rules,” and E4–E5 in Section 7, “Experiments.” **Type: design change.**

   Compare one human phrasing, five human phrasings averaged together, one model-sampled phrasing, five model-sampled phrasings averaged together, and the full model sample. Use the same update and share conversion throughout. Choose individual phrasings and five-answer subsets by a registered random rule, and report variation across those choices.

   The existing five human phrasings make this inexpensive. It would show whether improvement comes from averaging more examples or from sampling the particular distribution required by the class-gradient identity. Without this comparison, the strongest apparent methodological finding could have a simple sample-size explanation.

3. **Create a controlled test where meaning and wording make different predictions.**  
   **Where:** Section 6.1, “Reasons and blocks” and “Candidate pairs,” and E6, “Is the effect about reasons, and about this foil?” **Type: design change.**

   Replace “some blocks” with a registered subset and a concrete construction rule. For that subset, express the same reason comparisons in independently written versions that reverse which reason has greater word overlap with the rewarded text. Independently assign concise and elaborated styles to both sides, then repeat label reversal within each fixed version.

   Compare whether the redistribution follows the reason relationship, the wording, or an interaction between them. This would turn the acknowledged format concern into a test capable of revealing a new boundary on semantic spillover, rather than leaving it as a limitation after a positive result.

4. **Make the main discovery a tested failure boundary for existing probes.**  
   **Where:** Section 4, “The machine learning contribution,” E4–E5, and Section 9, “Risks, and what we learn even if the main hypothesis fails.” **Type: needs results.**

   Register this question: “When do individual phrasings give the wrong direction of change, and does class aggregation correct that error at an equal phrasing budget?” Measure the answer at the probe step and at the end of training, and test any proposed explanation on a separately reserved policy family.

   Report conditions under which the advantage disappears as carefully as conditions under which it holds. A repeatable finding that changes how researchers should measure transfer would provide substantially more originality than a positive average spillover effect.

### Significance

The current design can produce a useful result for researchers studying argument generation and preference training. Its selected campus-policy blocks, one model, and frequency gate do not yet establish broad usefulness or consequences for reasons that are already difficult to elicit. The forecast also lacks a direct demonstration that it improves a decision someone needs to make.

1. **Make forecast superiority a properly sized research question.**  
   **Where:** Section 6.5, “Forecasting (H3),” E4, and Section 8, “Feasibility, timeline, and resources.” **Type: design change.**

   Designate the class rule’s comparison with the five-human-phrasing average as a main forecasting comparison. Estimate the difference between their split-half contrasts using the same confirmation seeds, and size the experiment for a registered, useful difference between methods. Keep word overlap and reader similarity as additional comparisons with a stated correction for multiple tests.

   Allocate extra seeds or blocks according to pilot simulations of this comparison. A positive split-half contrast alone only establishes that one rule contains some information. Direct evidence that it improves on an inexpensive alternative would establish a reason for others to use it.

2. **Add a prospective preference-data selection experiment.**  
   **Where:** Section 7, “Experiments,” as a new E7, with corresponding additions to Sections 4 and 8. **Type: needs results.**

   For each rewarded reason, prepare several eligible competing reasons or pair sets. Before training, use the forecast to select the option predicted to disturb the balance between the excluded reasons least. Compare that choice with random selection and a simple similarity rule, using fresh training seeds.

   Hold the training budget fixed and require comparable learning of the intended preference and comparable answer quality. Measure both the excluded reasons’ relative balance and their absolute mention rates, since preserving one does not guarantee preserving the other. This would demonstrate practical value while ruling out the trivial strategy of avoiding redistribution by barely learning the preference.

3. **Run one focused transfer study before expanding the benchmark broadly.**  
   **Where:** Sections 6.1–6.2, “Data” and “Models and tools,” and E2–E4. **Type: needs results.**

   First test the frozen forecasting and selection rules on a new policy domain using the original model. Then repeat a prespecified subset on a second model family. Choose the subset before seeing confirmation effects, and keep the two extensions separate so that a failure can be attributed to the changed domain or model.

   State what may be recomputed, such as the new model’s baseline gradients, and what must remain fixed, such as selection rules and thresholds. This would provide evidence of reuse beyond the original bank without requiring an expensive survey of many models.

4. **Test the access concern on reasons excluded by the current gate.**  
   **Where:** Section 1, “A concrete puzzle from campus opinion pages,” Section 6.1, “Admission gate,” E3, and Section 9. **Type: needs partners or data.**

   Add a separate study of infrequent but relevant reasons, selected with domain experts or affected communities before inspecting treatment outcomes. Retain the existing gate for the main experiment, but use absolute mention rates and five-answer access as the principal outcomes in this extension. Size generation for those lower baseline rates.

   Ask partners to validate why the reasons matter, rather than inferring social importance from their frequency or topic. This would connect the motivating concern about whose constraints are heard to evidence that the present benchmark cannot provide. Its annotation cost should appear explicitly in Section 8.

### Soundness

Both reviewers regard the main label-reversal comparison and most of the mathematics as sound. The remaining problems concern shared randomness in forecast evaluation, uncertainty in secondary analyses, and whether human-coded categories support the intended semantic interpretation. These are repairable without replacing the central experiment.

1. **Use a probe seed that never enters confirmation.**  
   **Where:** Section 6.3, “Procedure,” step 4, and Section 6.5, “Forecasting (H3).” **Type: design change.**

   Replace the seed-1 construction with: “We construct the probe using an initialization and label draw reserved solely for forecasting. Every confirmation seed is independent of that probe. Forecasts and tie-breaking rules are frozen before confirmation training.”

   Keep the two arms paired within each confirmation seed. State that the forecast interval is conditional on the frozen probe, and record separate random streams for probe construction, training, generation, and auditing. This removes the specific source of optimistic ranking identified independently by both reviewers.

2. **Correct what the style experiment can establish.**  
   **Where:** Section 2, H5; Section 6.5, “Phrasings, controls and registration”; and E6. **Type: writing change now.**

   Replace H5 with: “E6 tests whether this particular style preference changes the balance between the excluded reasons. An interval containing zero is inconclusive. We call the effect small only if its 90% interval lies within ±2.5 percentage points.”

   Replace E6’s interpretation of a positive result with: “A detected style effect demonstrates sensitivity to this style manipulation; it does not establish that style caused the main effect.” Retain the admission that four seeds cannot establish equivalence at the proposed margin. This would make the claims match the evidence the control actually supplies.

3. **Validate the boundaries between trained and excluded reasons.**  
   **Where:** Section 6.1, “Reasons and blocks,” Section 6.5, “Coder confusion,” and E1. **Type: design change.**

   Build a separate validation set containing clear examples and difficult boundary cases for \(a/b\) and \(f/c\), including small edits that change the premise or consequence. Have readers who did not build the codebook explain which premise supports each label. Include generated answers on which the original coders agreed, because agreement can conceal shared mistakes.

   Then vary plausible class-specific confusion rates and recompute the main effect, including uncertainty in those rates. Review 2’s example shows that 5% confusion can create an apparent shift of about 4.55 points, nearly the meaningful-effect threshold. Surviving this analysis would make the semantic interpretation much more credible.

4. **Carry uncertainty through the entire phrasing-disagreement analysis.**  
   **Where:** Section 6.4, “One-step checks,” Section 6.5, “Phrasings, controls and registration,” and E5. **Type: design change.**

   Define H4 as a statement about the prespecified reason-events and human phrasings in this bank. Resample baseline answers within each reason-event while keeping each answer’s two arm weights together. In every resample, recompute the class change, its resolution decision, its sign, and the resulting disagreement rate.

   Keep the fixed blocks fixed unless a separate population-level target is introduced. Report unresolved classes, whether a few answers dominate the weights, and sensitivity to the resolution threshold. Validate the complete procedure in simulations with near-zero changes and extreme weights. This addresses uncertainty in deciding which examples count, rather than treating that decision as known.

5. **Replace the pilot-based precision guarantee with calibrated planning.**  
   **Where:** Section 6.5, “Power” and “Coding design,” E1, and Section 8. **Type: design change.**

   Replace “at least as precise as 8 all-human seeds” with: “The pilot informs a conservative planning estimate; achieved precision will be reported from the confirmation runs.”

   Simulate the full sequence from a small pilot through the choice of audit fraction and seed count to final inference. Include uncertainty in the variance inflation factor, the change from four to sixteen blocks, correlated training noise, and empty cells. Select a conservative rule and freeze it before confirmation outcomes are available. If the pilot cannot support that choice, expand the pilot or use the fallback. This would replace an unjustified guarantee with evidence about the procedure actually being used.

### Clarity

The proposal already earns 4.5 because it explains the experiment, quantities, and limitations unusually well. The remaining deductions come mainly from contradictions between headline hypotheses and later qualifications, plus a few interpretations that claim more than their tests establish.

1. **Separate effect direction, practical size, and uncertainty.**  
   **Where:** Section 2, “Hypotheses and what would falsify them,” and Section 6.5, “Decision rules.” **Type: writing change now.**

   Replace H1’s decision wording with: “We assess direction and practical size separately. An effect can be statistically positive and still smaller than five percentage points. A wide interval supports neither a directional conclusion nor a small-effect conclusion.”

   Apply the same distinction throughout the hypothesis table, including the corrected H5 wording. Treat H4 outcomes between its stated thresholds as inconclusive, and identify H6 as a limited robustness check. This would prevent readers from interpreting significance, equivalence, and failed detection as interchangeable verdicts.

2. **Put the scope of the causal claim next to its first statement.**  
   **Where:** The opening summary, Section 4, and Section 6.4, “Labels and shares.” **Type: writing change now.**

   Add: “Our primary estimate is the effect of reversing preference labels on human-coded reason shares for this fixed bank, model, and training recipe. ‘Untrained’ means absent from the experimental preference bank, not absent from the model’s earlier training.”

   Follow it with: “Human auditing corrects automatic labels toward the human coding protocol; separate validation tests whether that protocol distinguishes the intended reasons.” This would make the operational measurement and its broader interpretation visible before the statistical details.

3. **Remove explanations that do not follow from forecast comparisons.**  
   **Where:** E4, “What would change our mind,” and E5, “What would change our mind.” **Type: writing change now.**

   Replace “If word overlap ranks as well, a wording account suffices” with: “If word overlap performs as well within a prespecified useful margin, the gradient rule has not demonstrated added predictive value. That result alone does not identify why redistribution occurs.”

   Similarly, replace the claim that reader similarity winning establishes what shifts “follow” with a statement about predictive performance. Limit any conclusion that single phrasings are adequate to the tested bank, probe step, resolved classes, and error tolerance. This would preserve useful negative results without turning prediction into a causal explanation.

4. **Add one real block that connects every stage.**  
   **Where:** Section 5.5, “A worked example,” with links to Sections 6.1 and 6.4. **Type: needs results.**

   Once the pilot exists, show one actual brief, the four reason definitions, one training pair, all five human phrasings, and several generated answers with their labels. Include an ambiguous answer and explain its adjudication. Then show how the counts produce the share and how the forecast is evaluated.

   Distinguish pilot observations from hypothetical numbers and reserve confirmation outcomes for the registered analysis. A complete example would let reviewers check that “distinct reason,” “excluded from training,” and “whole class” mean what they expect.

### Reproducibility

The plan specifies substantial detail and promises a valuable release, which supports the current score of 4. Both reviewers nevertheless could not locate the simulation scripts supporting the numerical claims, and several implementation and annotation choices remain open. A 5 requires an executable record that another researcher can follow without reconstructing those choices.

1. **Make every numerical planning claim executable and traceable.**  
   **Where:** Section 6.5, “Statistical analysis,” Section 8, and the release commitments. **Type: design change.**

   Provide a command for each power table and coverage claim, with the configuration, random seed, simulation count, and uncertainty from finite simulation. Include the revised probe separation, audit selection, H4 resolution procedure, and pilot-based sizing rule.

   Distinguish simulations of a simplified component from simulations of the complete pipeline. Add a table mapping each reported number to its generating script and output. This directly addresses the reviewers’ inability to verify the current figures.

2. **Replace software names and defaults with a complete run specification.**  
   **Where:** Section 6.2, “Models and tools,” and Section 6.3, “Procedure.” **Type: design change.**

   Pin model, tokenizer, dataset, and package revisions. Record AdamW settings, warmup, gradient clipping, LoRA initialization and target modules, loss reduction, batching, accumulation, prompt and answer truncation, stopping rules, and all random seeds.

   Specify the probe’s optimizer state and how its 128-example batch produces one update. Verify the intended reference-model behavior in the pinned implementation. This would prevent reasonable implementation choices from silently creating a different experiment.

3. **Release the full chain from source material to scored answer.**  
   **Where:** Section 6.1, “Data,” Section 6.3, “Coding,” and Section 6.5’s registration commitments. **Type: design change.**

   Give each event, reason, pair, answer, and annotation a stable identifier. Release briefs, reason definitions, training texts, rejected candidates and rejection reasons, gate results, split assignments, label draws, audit assignments, raw judgments, and adjudication records. Specify the candidate length tolerance and the exact single-phrasing selection rule.

   Document what source material can be redistributed and provide a reconstruction route where necessary. Another group should be able to rebuild the experimental bank without repeating undocumented judgments. This would make both the data construction and the analysis reproducible.

4. **Require an independent reproduction before submission.**  
   **Where:** Section 8, milestone M5, “Analysis and release.” **Type: needs partners or data.**

   Replace “All registered analyses reported” with a concrete acceptance check: someone who did not implement the pipeline must regenerate every main table from released outputs, reproduce the simulation summaries, and run one complete block through training, generation, coding, and analysis in a clean environment.

   Publish commands, hardware requirements, observed runtime, and acceptable numerical tolerances. Include a smaller example for readers without the full compute budget. Successful independent execution would supply much stronger evidence of easy reproduction than an extensive artifact checklist alone.

## 3. What a 5 in originality and significance would really require

**Originality 5 requires a discovery beyond the current combination of established methods.** A credible route is a new, repeatable principle explaining when individual phrasings misrepresent changes in whole reasons, with evidence that the principle survives equal-budget comparisons and new settings. Another is a previously unknown boundary between spillover and substitution. Better positioning can establish the contribution’s real novelty, but cannot make its close precedents disappear.

**Significance 5 requires consequences for research or practice beyond this benchmark.** The strongest evidence would show that the finding changes how researchers measure preference-training effects or choose training data, with useful gains that transfer. A precise null could also matter if it rules out a widely consequential concern across relevant conditions. A positive five-point shift in the current selected bank, by itself, is unlikely to meet that standard.