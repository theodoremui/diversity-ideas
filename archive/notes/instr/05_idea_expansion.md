# Research directions from the campus newspaper archive

## Objective

Act as an empirical NLP researcher and skeptical reviewer. Find original questions that could change how researchers understand or measure language and discourse. Explore NLP, computational social science, and adjacent fields before narrowing. Favor finalists whose central claim can be tested in a few focused experiments using the project's data, code, and saved outputs. Write the research plan and companion artifacts to the [output directory for your agent](#deliverables).

**Ultrathink where the decision could change.** Before committing to a question, interpreting a surprise, or ranking finalists, name the strongest alternative and the observation that would favor it. Spend the extra effort obtaining that evidence where possible.

## Scope and data rules

Follow `CLAUDE.md` and the active freeze protocol. Keep source data and frozen artifacts read-only. Use eligible development data, pre-release evidence, and saved aggregates for exploratory work. Keep article text and restricted artifacts local, including during review. Share only permitted aggregate evidence when delegating. Keep protected test labels and held-out post-release content and outcomes sealed until the protocol permits access. Keep exploratory extensions outside the frozen claims. Treat new collection as a dependency for the author.

## Workflow

Use the [source map](#source-map) and [evidence to revisit](#evidence-to-revisit) during step 1. When a major decision needs my judgment, follow the guidance under [Ask about major research decisions](#ask-about-major-research-decisions).

### 1. Establish the evidence

Read the project rules, task and evidence logs, and recent outputs. Use freeze records for binding decisions, task logs for current status, and saved outputs for measured results. Flag discrepancies and explain whether they change what can be tested.

Date the evidence review. For each key claim or dependency, give a repo-relative path and a section, notebook cell, report row, or artifact name. Distinguish archive metadata, development data, constructed examples, controlled drafts, simulations, and completed frozen results. Check usable coverage by campus, desk, and period for each serious candidate.

### 2. Generate distinct research questions

Leverage your rich background knowledge and scientific reasoning capabilities to connect observations the project has studied separately. Look for shared mechanisms, assumptions that may break in a new setting, measurements that disagree, and controls that reproduce an apparent effect. For a promising connection, explain the proposed link and derive a prediction that could be wrong. Verify consequential premises against primary papers or project evidence.

Start from three kinds of leads: an empirical surprise, an assumption in the literature the archive can test, and a question the project's current framing leaves open. Include a social-science question that would matter without a ChatGPT comparison. Consider both new findings about discourse and new findings about how to measure it. Borrow methods from adjacent fields when they enable a comparison the current pipeline cannot make.

**Fan out subagents for independent exploration** when available. Assign different leads and give each agent the same scope rules and only permitted aggregate evidence. Keep candidate lists independent until each agent returns a testable question, motivating evidence, and the smallest useful check. If subagents are unavailable, run the passes sequentially and disclose that.

Merge candidates that use the same evidence to support the same conclusion. Identify whether each idea extends proposal 09 or opens a distinct line of work. Use earlier reviews and archived proposals to identify repeated questions and failure modes. Revisit an earlier idea when new data, measurement, or design addresses the original objection.

### 3. Check the literature before narrowing

Search by scientific claim, underlying task, and related terminology across fields. Follow references and citing papers from close matches. Include recent preprints and peer-reviewed work. Read the relevant methods and results in the primary papers, cite them directly, and record the search date and consequential search terms.

For each finalist, compare its question, data, method, and possible result with the closest work. State the new conclusion the study could support and who would care. If prior work already answers the question, revise the idea around a meaningful boundary condition, conflicting evidence, or a consequential replication. A change of model or corpus earns its place when it enables a different test or conclusion. Repeat the closest-work check after major revisions.

### 4. Run small tests and update the candidates

Run the smallest eligible check that could change the design or ranking when the inputs allow it. Before running it, state what each competing explanation predicts and what difference would matter scientifically. If both explanations predict the same outcome, change the comparison. For example, test whether a diversity measure moves under a change in wording that preserves the argument, then see whether it detects removing a reason while keeping the author's position. Use literature for disputed premises and code for measurable predictions.

Compare techniques that make different assumptions against a simple baseline on the same eligible examples. Depending on the question, consider lexical or embedding retrieval, entailment, structured event matching, source-to-draft alignment, evidence-constrained local models, human coding, or transparent count and coverage models. Explain what each technique measures and where it should fail. Inspect disagreements when the data permit.

Record the snapshot or input version, sample and denominator, comparison, reproducible command or calculation, and effect size and uncertainty where estimable. State which choices were made after seeing the results. Keep exploratory checks separate from confirmation. Name an independent test and its decision criterion, or explain what evidence is missing. Compare the plausible effect with what the design could resolve before interpreting an inconclusive result.

Use each result to update the next round. Negative or unexpected findings can reveal a boundary condition, disfavor an explanation, or motivate a different test. Compare revised ideas with the strongest straightforward extension of existing work. Continue while a feasible check could materially change the recommendation.

### 5. Review and shortlist

Use the project's `notes/ideas/reviews/review_rubric.md` and relevant empirical papers to assess originality, significance, validity, and feasibility after the initial search and tests. Consider what each idea can establish if its predicted direction is absent or reversed. For ideas that depend on the B1 benchmark or the drafting study, explain what remains testable if a gate fails, human labels disagree with the scorer, or the field comparison is inconclusive.

**Run an adversarial review before settling the shortlist.** Give reviewers comparable briefs and permitted aggregate evidence. Where possible, use reviewers who did not propose the idea and withhold the provisional ranking. Assign each reviewer a distinct challenge:

- **Originality.** Find the closest result that could make the contribution redundant. Cite the exact overlap and identify what question would still be open.
- **Validity.** Give the strongest rival explanation for the expected result. Say what that explanation predicts and which feasible comparison would distinguish it from the proposed one.
- **Feasibility.** Check the data, code, and labeling or compute assumptions behind the first experiment. Identify any missing input that could block the central claim and the smallest useful test with what is available.

Ask reviewers to return the strongest objection, the evidence behind it, and the check or revision that would address it. Use sequential passes and disclose that when subagents are unavailable. Let primary sources and diagnostics settle disagreements where possible. Recheck an objection after revising the design and record whether it still affects the ranking. Preserve consequential dissent in the plan when the available evidence leaves the question open.

Advance an idea when you can state in one sentence what researchers would learn beyond the closest work, and name the few feasible checks that could support the claim. Prefer eligible data, labels, notebooks, and saved model outputs. If the central claim requires substantial collection, training, or GPU time, look for a smaller test of the same question. Keep larger versions as follow-ups when they still need that investment. If every candidate still depends on a weak premise or inaccessible evidence, identify the most useful next check and leave the lead recommendation open.

## Study brief template

Use this structure for each finalist.

1. **Question and contribution.** Give the testable question, closest precedent, strongest defensible claim, and why an audience beyond the campus setting would care. State what would need evidence elsewhere.
2. **Evidence and inputs.** Cite the motivating result. Name the available data, labels, code, and saved outputs. Give the unit of analysis, relevant sample sizes, and unresolved dependencies.
3. **Decisive experiment.** Specify the comparison, primary outcome, baseline, rival explanation, and a control that could distinguish them. State the uncertainty or detection limit and a checkable decision criterion. Use matched human or text-preserving controls for planted edits where feasible. For validation, account for rare classes and report relevant strata. For paired drafts, account for conditions or models applied to the same column.
4. **Interpretation.** State what positive, negative, and ambiguous outcomes would mean, including what remains supportable if a measurement check or key assumption fails.
5. **Minimum evidence and cost.** Identify the first investigation and the few essential checks needed to substantiate the claim. Estimate additional labeling and compute, with assumptions. Identify optional follow-ups.

## Deliverables

Use `plan/codex/` for Codex or `plan/claude/` for Claude Code, unless I give you a different output directory. Write `idea_expansion.md` and any companion scripts in that directory, with figures in its `images/` subfolder. Keep the other agent's files intact.

Lead with the recommendation or explain what still prevents one. Give the potential finding, the smallest informative test, and what would change the decision. Include a dated evidence summary and a comparison table with each candidate's contribution, closest precedent, evidence status, decisive check, and added cost. Follow with the study briefs, reproducible exploratory results, and review objections that changed the shortlist. Give any unresolved candidate a concrete dependency or next test.

For work spanning sessions, keep a short checkpoint in the plan with candidate status, relevant sources, changed decisions, and the next open check. Verify each finalist's pivotal result and closest-paper comparison before handoff. Add SVGs when they clarify a design or decision branch, and check their rendered labels and lines. Use plain English, define study-specific terms on first use, use no em dashes, and verify citations and repo paths.

## Ask about major research decisions

Use `AskUserQuestionTool` or the available structured user-input tool when my answer could materially change the research question, the claim we aim to test, the shortlist, or a consequential data or annotation commitment. Use the repository, literature, and eligible analyses to resolve factual questions and routine design choices.

Bring the decision in context. Summarize what the evidence shows, give the strongest viable alternatives, explain the tradeoff, and say which option you recommend and why. Ask targeted follow-ups when my answer opens a new research direction or leaves an important choice unresolved. Continue work that can proceed independently while awaiting my answer. Record consequential decisions and any deferred choices in your research plan.

## Source map

| Source | What to extract |
| --- | --- |
| `CLAUDE.md` and `notes/ideas/09_collapse_wild/09_analysis_tasks.md` | Current scope, eligibility, rights, and dependencies |
| `notes/ideas/09_collapse_wild/09_{proposal,experiments,evidence}.md`, their appendices, and `freeze/` in that directory | Definitions, adoption and validation gates, completed results, and decisions that are fixed |
| `notebooks/retrieval_effects/archive/01_cornell_development.ipynb`, `02_first_freeze_results.ipynb`, and `03_core_methods_tutorial.ipynb` | The older Cornell analysis, first-freeze diagnostics, and worked examples of the current methods. Check claims from the tutorial against saved results or the frozen protocol. |
| `notebooks/campus_discourse/2024/embedding_analysis/stanford.ipynb`, `notebooks/campus_discourse/2024/polarity_analysis/`, and `notebooks/campus_discourse/2024/outputs/` | Earlier diversity, sentiment, cynicism, and Moral Foundations Theory analyses. Read the implementations alongside their saved results. Check what each score actually measures, including whether the cynicism index separates how often articles are flagged from how strongly flagged articles score. |
| `data/corpus/{opinions,news}_2010_2026/reports/`, `docs/opinions/README.md`, and the legacy coverage audit in `09_evidence_appendix.md` | Snapshot IDs and usable campus, desk, and year coverage. Distinguish validated snapshots from crawl progress, and archive totals from the analysis sample. |
| `data/derived/09_collapse_wild/{audit,cornell_dev,novelty,rewrites,frozen}/`, `src/retrieval_effects/`, and `scripts/09_collapse_wild/` | Available aggregate scores, diagnostic runs, methods, and reusable entry points. Check provenance and completion before treating a file as evidence. |
| `notes/ideas/reviews/` and `notes/archive/retired_ideas/01_audited_coverage/01_audited_coverage.md` | Prior objections and overlap, especially the corpus trend and argument-diversity pilots, their review records, and the earlier idea of measuring model coverage of human arguments |

## Evidence to revisit

Use these as starting points. Refresh them against the current artifacts.

- The local coverage reports for opinion snapshot `b0fdb7a4` and news snapshot `c5823806` list 38,939 opinion articles across 11 institutions and 58,696 news articles across six with nonzero counts. These are archive totals. Build a proposal-specific coverage check for both desks and all needed periods. Cornell is the development campus. Dartmouth, Penn, and UT Austin are the current candidate holdouts, subject to the recorded rights and freeze decisions. Legacy articles missing from the current archive can inform coverage counts under project rules.
- The Dec 25 Cornell development evaluation has 117 usable labels out of 140. MPNet excess similarity had AUROC 0.627 overall and 0.49 on opinion, where only 6 of 47 usable items were already stated. The earlier follow-up subset had AUROC 0.815, and the constructed paraphrase versus first-report contrast reached 0.961 with MPNet. The verifier missed its adoption rule on the full development set. Use these differences to ask what the scorer recognizes, where it fails, and what evidence a stronger test would require. The B1 decision comes from the frozen benchmark.
- In the three scored local drafting-model runs, supplying earlier campus passages alongside the same notes increased grounding relative to notes alone. Grounding counts distinct documented local entities per word. Novelty asks whether a statement adds something to the earlier record. Claim survival requires tracing what the writer supplied through the draft. Check the status of the claim-survival labels and distinguish additional exploratory model runs from the three scored runs.
- Cornell comparisons were sensitive to page cleanup, entity definitions, and the trend model. In simulations based on pre-release data, the frozen field rule missed many modest declines and could report a relative decline when news alone rose. For a field proposal, show each desk's series, give the independent unit, and explain what the sample can resolve. Limit claims about AI to what the design identifies.
- Planting matched human originals could also increase mean pairwise distance and the Vendi score. Check which changes in composition can mimic a change in discourse. See the argument-diversity pilot's section on results that did not survive review in `notes/ideas/reviews/argument_diversity_pilot_2026-12-17.md`.
- The earlier cynicism index can rise when more articles are flagged or when flagged articles score more strongly. Before using the index as a prevalence measure, check whether the available evidence can separate those explanations. See the yearly MFT aggregation in `notebooks/campus_discourse/2024/embedding_analysis/stanford.ipynb`.
