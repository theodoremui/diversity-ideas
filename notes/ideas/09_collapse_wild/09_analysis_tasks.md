# Analysis work plan

<a id="09-analysis-tasks-from-dec-21-to-the-paper"></a>

The project is between the grounding freeze and the novelty benchmark. A **freeze** records the exact inputs, code, and rules that the team commits to before examining the test results. The first freeze was tagged and the pre-release dry run completed. The registration deposit is still marked open in the task record. Keep the held-out post-release writing sealed until the registered run. The [experiment guide](09_experiments.md) explains the studies, and the [evidence log](09_evidence.md) records the results already seen.

The **author** owns labeling, rights decisions, and registration. The **operator** runs local jobs, saves manifests, and records checkpoints. One person can do both. A job is complete when its output or log exists. Generated drafts, a drawn worksheet, and completed human labels are separate milestones.

![Work sequence. Grounding freeze, novelty commit, second freeze, then the held-out run with a pause for local labeling before results.](images/explainer-run.svg)

<a id="author-actions-at-a-glance"></a>

## What needs attention now

- **Author.** Complete the first registration deposit and record how the saved prompts and seeds map to the batches generated before the freeze. The [packet’s provenance section](freeze/first_freeze_packet.md#4-prompt-and-seed-provenance) documents the available template evidence. The [protocol discrepancy list](09_experiments_appendix.md#protocol-discrepancies-for-the-author) tracks remaining questions.
- **Author.** Label the Cornell development examples. This is the input needed to choose the sentence encoder and fix the novelty cutoffs.
- **Author and operator.** Check candidate news archives and document the final pool at the second freeze. Dartmouth, Penn, and UT Austin are the currently validated holdouts. Dartmouth and Penn permission responses are pending. The older plan lists UC Davis and Oregon. Later task notes report starts for Oregon and Swarthmore and failed checks for UC Davis and UCSB. The evidence notes also list UC Riverside as a candidate. Use the validated snapshots and the eligibility rules to settle the final pool. [Eligibility](09_experiments_appendix.md#eligibility-and-periods), [Rights procedure](09_experiments_appendix.md#12-ethics-rights-and-release)

<a id="where-things-stand-on-dec-21"></a>
<a id="stage-1-before-the-first-freeze-dec-21-to-22"></a>
<a id="the-first-freeze-dec-23"></a>

## Done through the first freeze · December 23

- Pinned the opinion and news snapshots. Built and tested the grading and decision code. Ran the permitted end-to-end check on pre-release writing, including the Cornell reproduction. Tag, commit, manifest, and exact rehearsal details are in the [first-freeze packet](freeze/first_freeze_packet.md).
- Audited coverage, repeated text, dates, legacy matches and disclosures. Drew the development items and the pre-release and rewrite benchmark sets. Prepared local worksheets for claim survival, consistency, page text, and local naming. The final post-release benchmark set remains for the frozen run. [Evidence and artifacts](09_evidence.md), [Evaluation sample specification](09_experiments_appendix.md#61-study-1-the-measure-against-people-and-simpler-measures)
- Generated the realistic batches for the primary Qwen model and the Gemma and larger Qwen replications. The evidence log reports the completed grounding scores. The older diagnostic job paused to free the GPU. Use the same cache and sample if resuming diagnostics. Keep one GPU job active at a time. [Grounding scores](09_evidence.md#december-23-grounding-scores-of-all-three-local-models), [Commands](#commands)
- Prepared the ACL paper draft and the paragraphs for possible result states. Fill the placeholders from the committed scorer, benchmark, registrations, and final run as each becomes available. [Paper draft](paper/paper_draft_1.md), [Draft result wording](paper/results_by_state.md)

<a id="stage-2-novelty-finished-and-committed-dec-23-to-25"></a>

## Commit novelty · December 25

1. **Author.** Finish the local Cornell development labels, including borderline follow-ups.
2. **Operator.** Use those labels to choose the encoder and cutoffs. Finish the earlier-record rules, number and date handling, distinct-claim counting, first-person and new-name treatment, and later-news check.
3. **Author and operator.** Review and commit the configuration and scorer before comparing with test labels or scoring held-out rewrites with novelty. [Measurement specification](09_proposal_appendix.md#measurement-rules)

<a id="stage-3-tests-on-pre-2022-material-dec-25-to-27"></a>

## Evaluate the scorer and prepare the second freeze · by December 27

1. **Author.** Label the pre-release and rewrite benchmark sets and the claim-survival, corroboration, page-text, local-reference and consistency samples as they become available. Draw corroboration examples after the novelty cutoffs are fixed. If a second reader is available, use the cases specified for an agreement check.
2. **Operator.** Run the available benchmark arms, the controlled drafting checks, and the permitted field calibration. Save novelty trend sensitivity and margins, simulations, quote checks, polish calibration, and both branches of the rules for the last benchmark arm.
3. **Author and operator.** Validate eligible candidate archives and verify rights status. Record the outcome of the status-only sample of missing Penn and Dartmouth URLs. Apply the existing estimation-only rule if the final pool is too small. Use any hosted comparison only as exploratory work and with author-written prompts that contain neither archive text nor student names.
4. **Operator.** Assemble the second packet and rehearse on permitted pre-release data. Record any incomplete exploratory work. Verify the exact end-to-end invocation before the author approves and deposits the packet. The prior task record had no verified held-out launcher. [Freeze procedure](09_experiments_appendix.md#freeze-and-run-procedure)

<a id="the-second-freeze-and-the-run-dec-27-to-29"></a>

## Run the held-out analysis · December 27–29

After the second freeze, start the registered run. It draws the last benchmark set with the frozen seed and pauses before field aggregates are computed. The author labels the sample locally and commits the label checksum. The operator verifies it, resumes the same run, logs completion, and opens the outcomes together.

If execution fails, record it without inspecting outcomes. Follow the frozen procedure for an outcome-independent fix and restart. Escalate any change that could affect the frozen procedure or labeling checkpoint. [Run and restart rules](09_experiments_appendix.md#freeze-and-run-procedure)

## Write and submit · December 30–January 4

Fill the manuscript from the frozen results and approved exploratory outputs. Cite both registrations, commits and the run log. Select the title, anonymize the paper and record the submission receipt.

<a id="rewrite-queue-and-prompt-record"></a>

## Appendix: generation log pointers

- **Qwen3 4B realistic and robustness batches.** Generation complete. See `logs/rewrite_4b_realistic.log` and `logs/rewrite_4b_robustness.log`.
- **Gemma 3 4B and Qwen3 8B.** Generation complete. See `logs/rewrite_gemma_realistic.log` and `logs/rewrite_8b_realistic.log`. [Latest scoring record](09_evidence.md#december-23-grounding-scores-of-all-three-local-models)
- **Qwen3 4B diagnostics.** Partial output saved. See `rewrites/run_2026-12-21b.log`. Record which diagnostics and replication modes finish at the applicable freeze.
- **Claim survival worksheet.** The original text is taken from the sample’s cleaned paragraphs. See `labels/claim_survival_manifest.json` and `labels/claim_survival_worksheet.csv`.

## Appendix: time allowances from the task record

These are planning estimates. Hands-on time is work the author or operator does at the machine. Machine time is elapsed compute.

- First registration deposit: about 30 minutes hands-on.
- Cornell development labels: about 1.7 hours hands-on. Initial evaluation and other label sets: about 7 hours hands-on, plus about 3 hours for a second reader if available.
- Benchmark and drafting checks: about 2 machine hours. Later calibrations: 2–4 machine hours. Entity pass: about 1 machine hour per eligible candidate.
- Exploratory hosted comparison: about 1 hour hands-on. Second rehearsal: about 1 machine hour.
- Final label pause: about 1.7 hours hands-on. After resume: about 2–3 machine hours.

<a id="commands"></a>

## Appendix: commands

Run from the repository root. Commands below are references for the designated stage, not a batch to launch together. Caches, rewrites and logs are local under `data/derived/09_collapse_wild/`, which is Git-ignored. Archive text stays local and the local models load offline.

### Snapshot cache top-up

**Trigger:** a pinned-input refresh for the current holdouts. **Prerequisite:** verify snapshot hashes and that extraction settings and permitted date scope match the protocol. This cache task is complete for the current snapshots. **Checkpoint:** extraction logs show the top-up and reuse of existing cached paragraphs. Entity extraction does not authorize post-release outcome scoring.

```bash
caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/extract_entities.py dartmouth upenn utaustin
```

### Diagnostic rewrite continuation

**Trigger:** resume the remaining diagnostics when scheduled and the GPU is free. **Prerequisite:** existing pre-release sample and cached rewrites. The campus argument excludes UC San Diego. **Checkpoint:** inspect the local Qwen3 rewrite output and log for newly finished calls and retained cached calls.

```bash
caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/rewrite_columns.py run --model 4b --campus cornell dartmouth upenn utaustin
```

### Realistic rewrite sequence

**Trigger:** these commands record the realistic batches. Consult the [generation logs](#rewrite-queue-and-prompt-record) before resuming an incomplete mode. **Prerequisite:** use the existing pre-release sample, cached BM25 passages and real `lists/<campus>_notes_names_v8.json` for drafting. Add `--dry-run` to count calls and build prompts without loading a model. Before real name lists exist, the first job can use `--modes partial polish_light polish polish_persuasive polish_concise`. Check that the preceding job has released the GPU. **Checkpoint:** model log and saved rewrite entries account for the scheduled modes, cached calls and any fallback.

```bash
caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/rewrite_columns.py run --model 4b --set realistic
caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/rewrite_columns.py run --model 4b --set robustness
caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/rewrite_columns.py run --model gemma --set realistic   # fallback: --per-campus 30
caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/rewrite_columns.py run --model 8b --set realistic
```

### First-stage refresh and grounding-only rewrite scoring

**Trigger:** primary realistic outputs are available before the first freeze. **Prerequisite:** pinned input archives and rewrite sample, permitted pre-release holdout panels, Cornell development panel and non-stub lists. Run the scorer when the GPU is free. The scorer also documents `CW_SPACY_CPU=1` as a CPU option. **Checkpoint:** refreshed planted-mixture and Cornell first-stage outputs, plus the grounding and perturbation comparison used for the unit rule. This scorer does not replace the frozen novelty scorer.

```bash
uv run --frozen --group collapse-wild python scripts/09_collapse_wild/first_stage.py planted
uv run --frozen --group collapse-wild python scripts/09_collapse_wild/first_stage.py cornell
uv run --frozen --group collapse-wild python scripts/09_collapse_wild/score_rewrites.py
```

### Label preparation and checksum

**Trigger:** draw `b1_rewrite` once its source rewrites are available, and draw `corroboration` once the novelty step writes `novelty/corroboration_candidates.parquet` from material permitted at this stage. Novelty thresholds and development features alone do not produce that input. **Prerequisite:** pinned scripts and samples, locally stored outputs and the novelty commit before scoring held-out rewrites or comparing with test labels. The author reads label items locally and keeps keys separate. **Checkpoint:** items and manifest under `labels/` and, at the final pause, a checksum for the completed author label file. The final B1 draw is invoked only by the frozen run.

```bash
uv run --frozen --group collapse-wild python scripts/09_collapse_wild/draw_labels.py b1_rewrite
uv run --frozen --group collapse-wild python scripts/09_collapse_wild/draw_labels.py corroboration
```

At the held-out labeling pause, supply the path to the completed label file for `FINAL_LABEL_FILE`, then record the checksum with the label commit.

```bash
uv run --frozen --group collapse-wild python scripts/09_collapse_wild/draw_labels.py checksum "$FINAL_LABEL_FILE"
```
