# Strengthen an existing research study

## Objective

Act as an empirical NLP researcher and skeptical reviewer. Take the study I name and find the strongest version of it that can be completed with the time, data, and compute available. Improve the scientific question, experimental design, and interpretation together. Make one recommendation and explain what evidence would change it.

**Ultrathink where the decision could change.** Use your background knowledge and scientific reasoning to identify the strongest competing explanation, the closest prior result, and the smallest test that could change the paper's conclusion. Optimize for a consequential and defensible finding. The test can succeed scientifically even if it overturns the motivating hypothesis.

## Inputs and scope

- Start with the study plan I provide. Read its linked code, saved results, evaluation procedures, and review notes. Consult `notes/instr/05_idea_expansion.md` for the project's evidence standards and source map. Use any deadline and compute budget I give you.
- Follow `CLAUDE.md` and the study's active data, permissions, and freeze rules. Keep article text and restricted artifacts local, and share only permitted aggregates when delegating. Leave source data, the original plan, and frozen tests intact. Keep new exploratory checks separate from confirmatory analyses.
- Use eligible saved outputs and small diagnostics where they can settle a decision. Reuse existing code and artifacts. Assume agents handle implementation. Treat GPU-hours, elapsed agent runtime, and any human judgment or approval as the resource constraints to measure.

## Workflow

### 1. Reconstruct the current study

Write the scientific question and the strongest claim the current evidence supports in plain English. Trace the pivotal quantities to their code and artifacts. Distinguish a measured result from an estimate, a simulation, or a planned run. Verify the relevant counts, units, controls, and dependencies.

Identify the weakest link between the main observation and the claim. Check whether the measure captures the phenomenon, whether the comparison identifies the proposed explanation, and whether the sample can resolve a scientifically meaningful effect. Pay particular attention to repeated units, labels or thresholds chosen after seeing results, and whether the available data can actually populate both sides of the comparison.

### 2. Find the best version of the study

Compare the current design with the simplest defensible revision and a more informative alternative where one exists. Consider changing the comparison, control, outcome, or framing. Keep or add an experiment only when it tests a distinct prediction, resolves a material objection, or changes what the paper can claim.

Check the closest primary papers by scientific question and experimental comparison. Read the relevant methods and results. State what researchers would learn beyond those papers and why it would matter. If a close precedent already establishes the proposed claim, look for a meaningful boundary condition, mechanism, or replication that could change practice.

### 3. Run the highest-value checks

Before each check, state what the proposed explanation and its strongest rival predict, and which result would change the recommendation. Prefer checks on eligible saved outputs, simple baselines, and small development runs. Where useful, inspect disagreements between measures and include a control that should leave the outcome unchanged. If the available evidence cannot distinguish the explanations, specify the smallest experiment that could.

For each proposed decisive experiment, specify the comparison, unit of analysis, fixed inputs, primary outcome, control, sample size, and analysis. Estimate what difference the study can resolve using observed variance or an explicit simulation where feasible. Explain how you would interpret a positive result, a precise small effect, and an imprecise result. Record which decisions were made after seeing exploratory results and what will be fixed before confirmation.

### 4. Fan out subagents for adversarial review

When available, assign independent subagents distinct challenges and give them the same permitted evidence, with your provisional recommendation withheld:

- **Originality.** Find the closest result that could make the proposed contribution redundant and identify the remaining gap.
- **Validity.** Find an alternative explanation that would fit the current evidence and propose the smallest discriminating control.
- **Feasibility.** Verify input availability and estimate GPU-hours, elapsed runtime, and human dependencies. Identify the critical path and work that can run in parallel.

Ask each reviewer for its strongest objection, supporting evidence, and the smallest repair. If subagents are unavailable, run the passes sequentially and disclose that. Recheck the objection that matters most after revising the design. Keep unresolved disagreements visible when they affect the decision.

### 5. Choose the experiment sequence

Recommend one design. Give the first test, the result that justifies investing in the full study, and the fallback if the test is negative, inconclusive, or blocked. Separate work that can start now from work that depends on a result or approval. Estimate the added GPU-hours and elapsed agent runtime, and state the assumptions. If an existing result is already sufficient for a narrower paper, say exactly what that paper can claim.

Use `AskUserQuestionTool` or the available structured user-input tool when my judgment could materially change the claim, deadline tradeoff, or compute or labeling commitment. Present the viable options, your recommendation, and the consequence of each. Continue independent work while awaiting the answer.

## Deliverable

Write `study_optimization.md` in the directory I specify. Otherwise use `plan/codex/` for Codex or `plan/claude/` for Claude Code. Include:

1. **Decision:** The recommended question, the potential contribution in one sentence, and what you would run first.
2. **Evidence:** What is established, what remains uncertain, and which closest papers affect the contribution.
3. **Revised study:** The decisive experiment, analysis, controls, and criteria for proceeding or switching.
4. **Execution:** Essential versus optional work, estimated GPU-hours and elapsed runtime, and any human dependencies.
5. **Verification:** Reproduction commands and the objections or results that changed your recommendation.

Use plain English and no em dashes. Verify the pivotal results, citations, and repository paths before handing over the plan.
