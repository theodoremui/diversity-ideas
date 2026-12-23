# Entity-Grounded Novelty: Measuring New Local Claims in Student Newspapers Before and After ChatGPT

<a id="09-analysis-tasks-from-dec-21-to-the-paper"></a>

## Author actions at a glance

**Status as of Dec 22, 2026, based on saved records.** Cornell is the development campus. Dartmouth, Penn and UT Austin are the current holdouts. UC Davis and Oregon can join if their news is validated and eligible by Dec 27. UC San Diego and the opinion-only campuses are outside the analysis pool. The Dec 21 grounding tag is a development milestone. Both formal freezes and the single held-out run are still pending in the records reviewed. [Evidence and campus eligibility](09_evidence.md#corpus-snapshots-and-campus-eligibility).

| Status | Author action | Due or trigger | What it unlocks |
|---|---|---|---|
| **Done** Dec 22 | Decide the grounding trend rule, start window and registered $M$. | Before the Dec 23 freeze | The author chose rule A (campus t-test, straight-line limit, centred placebo gate, required signs; breakdown value reported as the headline sensitivity), spring 2014 starts where coverage allows, the six-mode first-stage reference with the realistic slope for shares only, and `src/collapse_wild/` as the reference implementation. The unit rule fired, so the primary unit is distinct entities with word exposure and the registered $M$ is 0.874. A news-only shock is simulated but adds no separate check. |
| **Open** | Start or confirm the UC Davis and Oregon news crawls. Check permission replies from The Dartmouth and The Daily Pennsylvanian. | Start or confirm Dec 21–22. Validate by Dec 27. Act on objections when received. | Final campus pool. If a paper objects, follow the protocol's deletion and recomputation procedure. [Eligibility and rights](09_experiments.md#eligibility-and-periods), [rights procedure](09_experiments.md#12-ethics-rights-and-release) |
| **Open** | Review prompt and seed provenance and the first-freeze packet, then make the embargoed OSF deposit. | Dec 23, after the grounding decision and first dry run | First registration and a documented basis for interpreting pre-freeze generated rewrites. |
| **Open** | Label the 100 Cornell development items. Review the novelty commit. | Label Dec 23–24, then review Dec 25 | Encoder selection and thresholds, then held-out rewrite scoring and benchmark comparisons. |
| **Open** | Label the test sets, validate candidate campuses and review and register the second freeze. | Dec 25–27, in the order below | Final pool and decision branches for the single held-out run. |
| **Open** | Label and commit the last 100 B1 items. | Dec 27–28, only after the logged pause | Resume the held-out run and apply the frozen gates. |

**Status labels.** **Done** has a dated artifact or log. **In progress** has evidence of a start or partial output. **Blocked** awaits a named decision or input. **Open** is pending or lacks completion evidence. Owners below are roles. The **author** decides protocol and rights matters, labels, reviews and registers. The **operator** runs local jobs and records checkpoints. The same person can fill both roles. Machine time is elapsed compute. Hands-on time is intervention or labeling.

## Where things stand on Dec 21

### Completed work by Dec 22

| Status and date | Completed work | Record |
|---|---|---|
| **Done**, Dec 19 and 21 | Validated opinion `b0fdb7a4` and news `c5823806`. Penn's remaining opinion URLs are from 2010–11, outside the study window. | [Snapshot history](09_evidence.md#corpus-snapshots-and-campus-eligibility) |
| **Done**, Dec 21 | Implemented and tested the v8 decision code. Tagged grounding and crisis lists at `93391a1`, `v8-grounding-2026-12-21`, before the held-out pre-release event studies. Completed entity top-up back to 2013, list tiers and grounding panels through 2021 for the current holdouts. | `grounding_v8/`, `heldout/`, [Cornell decision runs](09_evidence.md#december-21-version-8-decision-checks) |
| **Done**, Dec 21–22 | Completed the story-list experiment, provisional grounding curvature calculation, initial first-stage validation and pre-release decision simulations. The proposed list floor is 550 stories per half-window. The first-stage development estimates used the then-available partial rewrite reference. | [List experiment and curvature](09_evidence.md#grounding-list-stability-and-pre-release-curvature), [first-stage results](09_evidence.md#december-21-version-8-decision-checks), [simulations](09_evidence.md#planted-grounding-declines-and-false-claims) |
| **Done**, Dec 21–22 | Counted disclosures and missing legacy matches. Ran the metadata-only audit of duplicates and dates. Added and tested the post-tag date-straddle exclusion. | `audit/data_audit.json`, [audit and older gaps](09_evidence.md#3-archive-audit) |
| **Done**, Dec 21–22 | Built the label tool and initial manifests for `novelty_dev` (100), `b1_pre` (100, including 20 student quotes), consistency (40), page text (30) and local reference (120). Completed Cornell paraphrase generation and computed diagnostic features on both encoders. | `labels/`, `novelty/`, [feature checks](09_evidence.md#cornell-novelty-features-and-drafting-inputs-dec-22) |
| **Done**, Dec 22, 11:48 | Drew the claim-survival worksheet for 20 held-out pre-release originals and their three drafting conditions. Drawing is separate from author labeling. | `labels/claim_survival_manifest.json`, `labels/claim_survival_worksheet.csv` |

Keep both snapshots pinned in each freeze packet. A changed snapshot requires cache top-up and recorded checks before use. The v8 decision code uses within-campus week resampling for trend weights and across-campus spread for the pooled interval. The author still needs to decide the operative trend rule and close the [remaining protocol discrepancies](09_experiments.md#protocol-discrepancies-for-the-author).

### Rewrite queue and prompt record

Run one GPU job at a time, with the Mac powered. Check whether the preceding job is active and read its saved progress before starting or resuming a job. Use the existing sample and cache.

| Status | Job | Dated checkpoint and next action |
|---|---|---|
| **Done** | Qwen3 4B realistic, primary | Finished Dec 22 at about 10:20. Log records 1,526 new calls in 11.1 machine hours on top of 74 cached polish calls. Next use the outputs for scoring and label preparation. `logs/rewrite_4b_realistic.log` |
| **Done** | Qwen3 4B robustness, second wording and seed | Finished Dec 22: 400 new calls in 3.11 hours of generation. `logs/rewrite_4b_robustness.log` |
| **Done** | Gemma 3 4B realistic | Finished Dec 22 at about 22:50: 1,200 new calls in 9.42 hours of generation, the full set (no fallback needed). Interim scoring of the first 97 columns: drafting with record passages raises grounding (ratio 1.155, outside passages 1.169). Next, score all of it. `logs/rewrite_gemma_realistic.log` |
| **Done** | Qwen3 8B replication | Finished Dec 23 at about 11:00: 600 new calls in 12.40 hours of generation (the Mac probably slept overnight, and calls slowed to about 74 s while scoring shared the machine). Scoring of all models is running on the GPU. `logs/rewrite_8b_realistic.log` |
| **In progress** | Qwen3 4B diagnostics | Dec 21 checkpoint saved 493 rewrites from Cornell and Dartmouth. The job stopped to free the GPU. Preserve cached calls. Confirm whether remaining diagnostics can fit without delaying the realistic sequence, and record any unfinished diagnostic checks at the applicable freeze. `rewrites/run_2026-12-21b.log` |
| **Open** | Prompt and seed commitment | The primary batch generated before the planned prompt freeze. The author and operator must identify the saved template and prompt hashes, seeds and sample for the batches, reconcile them with the planned templates, and record the provenance in the first-freeze commit. No later prompt-freeze commit was identified in the reviewed Git history. [Prompt provenance discrepancy](09_experiments.md#protocol-discrepancies-for-the-author) |

Generation outputs and label manifests are evidence of separate milestones. Keep the approved Gemma fallback, C3 replication coverage and any prompt mismatch in the freeze record. [Rewrite commands](#commands).

## Stage 1: before the first freeze (Dec 21 to 22)

Use Cornell and permitted pre-release material. The existing held-out development panels end in 2021. Keep held-out post-release text and outcomes out of analysis until the registered run. The metadata-only checks are separately logged.

| Status | Owner and task | Deadline or dependency | Completion condition |
|---|---|---|---|
| **Done** Dec 22 | Author decides grounding rule and freeze parameters. Operator documents and implements the chosen version. | Before preparing the final first-freeze packet. | Rule A is in `reading_rule.py` (tests pass, every claim row reachable), in `frozen_run.py` and in the plan ([decision rules](09_experiments.md#decision-rules), discrepancy table). The rule A simulation in the primary unit is running (`logs/sim_rules_distinct.log`). |
| **Analysis done Dec 22; author choices open** | Operator reruns first-stage `planted` and `cornell` checks and scores available rewrites for the grounding unit rule. The six-mode reference gives content slopes of 0.93 to 0.95 and a polish slope of 0.05; adding realistic modes gives content slopes of 0.47 to 0.49 and polish 0.03. Cornell opinion minus news is +0.017 (SE 0.015) and +0.146 (SE 0.024) under the six-mode reference, versus +0.024 and +0.163 with realistic modes. The CPU scorer processed 2,061 rewrites: grounding ratios to originals are 0.79 for notes-only, 0.85 with record passages, 0.86 with record and outside passages, 0.86 for partial adoption, and 0.96 to 1.00 across polish strengths. The provisional smallest grounding effect is 0.014 log points (0.001 in sentence share) for 10% adoption of record-plus-outside drafting. Filler changes sentence share by -0.017, crossing the saved unit-rule trigger. The author still needs to choose the registered reference and confirm the primary scale. | Completed after the primary realistic batch; record decisions before the first freeze. | Refreshed outputs are recorded; registration choices remain open. |
| **Open** | Author starts or confirms the two candidate crawls. | Dec 21–22, then the Dec 27 validation cutoff. | Recorded collection status for UC Davis and Oregon under the same collector rules. |
| **Partly done Dec 22** | Operator prepares remaining label draws and verifies the fixed sample inputs and scripts. Drawn with manifests: novelty_dev, b1_pre, b1_rewrite (40, balanced by campus and realistic mode), consistency, page_text, local_reference, claim_survival (20 columns, 2,757 worksheet rows; the original text now comes from the sample's cleaned paragraphs). Left: corroboration after the thresholds | Following the realistic rewrites for `b1_rewrite`, and after novelty thresholds for corroboration. Follow the code-commit boundary when attaching or scoring with novelty. | Seed and checksum manifests for each permitted draw. The claim-survival manifest is already present. The final B1 arm stays undrawn until the frozen run. |

## The first freeze (Dec 23)

**Operator · In progress.** Assemble the final grounding and crisis code and test it against the Cornell development results. Resolve or document the post-tag audit changes and check the pool and data inputs. Pin both full snapshot hashes. Run the end-to-end dry run on permitted pre-release holdouts, about **1 machine hour**. Record the commit, tests and run log. Dec 22 progress: `frozen_run.py dry-run` ran end to end on the held-out panels to 2021 with a pseudo-release in spring 2018 (log `frozen/dry_run_grounding.log`), the pinned snapshot hashes match the archive, `freeze_manifest.py` and `tests/collapse_wild/test_frozen_cornell.py` are written, and the four panels are being rebuilt with the distinct news-reference column, which also checks that the rebuild is deterministic.

**Author · Open.** Review that packet before freezing, then deposit the embargoed OSF registration, about **30 minutes hands-on** for the upload. The [protocol freeze list](09_experiments.md#freeze-and-run-procedure) governs the contents, including the grounding and unit decisions, trend and first-stage settings, field designs, gates, drafting checks and prompts, labeling scripts, and ethics and crash rules. Completion is the freeze commit and registration receipt. Post-freeze changes follow the protocol's exploratory and crash rules.

## Stage 2: novelty finished and committed (Dec 23 to 25)

| Status | Owner and task | Deadline or dependency | Completion condition |
|---|---|---|---|
| **Open** | Author labels Cornell's 100 novelty development items, including the story-cluster boundary set. Budget **1.7 hours hands-on**. | Dec 23–24, using the saved `novelty_dev` manifest. | Completed development label file delivered to the operator. |
| **Open** | Operator chooses the encoder and jointly fits both thresholds on Cornell. Finish the record, matching and placebo rules, number and experience rules, new-name labeler and corroboration. | After Cornell labels, by Dec 25. The paraphrases and draft features are already available. | Reproducible threshold configuration and checks, including at least 90% of paraphrases on the repetition side. [Novelty rules](09_proposal.md#52-co-primary-outcome-2-entity-grounded-novelty) |
| **Open** | Author reviews and operator commits the novelty scorer. | Dec 25, before comparing with any test labels or scoring held-out rewrites with novelty. | Dated novelty commit and recorded configuration. |
| **In progress** | Operator continues the GPU queue. Author or operator keeps the laptop powered. | During Dec 22–24, after preceding jobs release the GPU. | Model logs and cached call counts reconcile with the [rewrite queue](#rewrite-queue-and-prompt-record). |

## Stage 3: tests on pre-2022 material (Dec 25 to 27)

Continue to keep held-out post-release text closed. During this stage, “held-out rewrites” refers to rewrites of pre-release source columns.

| Status | Owner and task | Deadline or dependency | Completion condition |
|---|---|---|---|
| **Open** | Author labels B1 pre-release (100) and rewrite (40), survival and origin (60 pairs), corroboration (60), page text (30), local reference (120) and repeat consistency (40). Budget **about 7 hours hands-on**. | Dec 25–27, after the relevant draws and before the benchmark is finalized. | Label files reconcile with manifests. If a second human annotator is available, reserve about three hours of their time for development and pre-release items. |
| **Open** | Operator runs the benchmark, discriminant tests and C1–C4 on the primary model. Author reviews results. | After the novelty commit, labels and rewrite scores. Budget **about 2 machine hours**. | Results for both available B1 arms, human checks, baselines and local judges. Tag any unresolved model coverage. |
| **Open** | Operator computes smallest effects, novelty's $M$, remaining simulations, T6 patterns and margin, T7 polish calibration and implied shares. | After eligible scores and checks, before second freeze. Budget **2–4 machine hours**. | Saved values, simulations and both decision branches for the final B1 arm. |
| **Open** | Author validates candidate news crawls and checks about 50 missing legacy URLs from Penn and Dartmouth by HTTP status only. Operator checks entity lists for eligible candidates. | By Dec 27. Eligibility checks use permitted pre-release data. Entity pass about **1 machine hour per candidate**. | Validated snapshot hashes, list-size results, documented rights status and URL-status counts. Final campus decision follows the protocol, including estimation-only if fewer than three holdouts qualify. |
| **Open** | Author runs the exploratory hosted comparison if time allows. | Dec 25–27, using 20 author-written prompts, each with search on and off. About **1 hour hands-on**, minutes for local scoring. | 40 outputs stored locally. Prompts include no archive text or student names. Outputs are exploratory. |

## The second freeze and the run (Dec 27 to 29)

### Before starting the held-out run

1. **Operator · Open.** Assemble the second-freeze packet after the available B1 arms, field calibration and campus reviews. Include the confirmatory rules for both pass and fail of the post-release arm. Log any unfinished steps as exploratory and complete the second end-to-end dry run on permitted pre-release data, about **1 machine hour**.
2. **Author · Open.** Review and deposit the second embargoed OSF registration on Dec 27. Confirm the final campus pool, frozen hashes and commit, and the exact run invocation with the operator. The current records do not identify a verified end-to-end held-out launcher. Resolve and record it with the freeze packet. Individual helper scripts are not a substitute for the single-run procedure.
3. **Operator · Open.** Start the single run only with the second freeze complete and the registered inputs and branches in place. Verify the pause checkpoint and the saved seed and manifest. [Binding freeze and run procedure](09_experiments.md#freeze-and-run-procedure).

### At the labeling pause

1. **Operator · Open.** Check that the run drew the 100 post-release B1 items with the frozen script and seed, logged the pause and stopped before any aggregate was computed.
2. **Author · Open.** Label those 100 items locally on Dec 27 or 28, about **1.7 hours hands-on**. Commit the label file with its checksum. Keep archive text and sensitive artifacts local under the release rules.
3. **Operator · Open.** Verify the committed label checksum and resume the same frozen run. Allow **2–3 machine hours** for lists, scores, gates, designs and equivalence tests. Record the completed run and open the results together. Apply the precommitted fallback if B1 fails. [Decision states](09_experiments.md#state-rules).

### After a crash

The operator records the failure without inspecting outcomes. Apply only an output-independent fix permitted by the protocol, log the time and fix commit, and restart from the beginning. If a fix would depend on results, or if a retry could change the committed pause or label artifacts, refer to the author and the [frozen-run policy](09_experiments.md#freeze-and-run-procedure) before proceeding. The crash rule governs restarts through Dec 29. Report any unfinished work under that rule.

## Your part, in one list

Use the [author action table](#author-actions-at-a-glance) for the immediate queue. After the second registration, protect the Dec 27–28 labeling window and review the joint output once the run completes.

**Dec 30–Jan 3 · Author and operator · Open.** Choose the title by Dec 30. Draft the paper from the frozen results and approved exploratory outputs, citing both registrations, freeze commits and the run log. Extra exploratory work depends on available time. **Jan 4, 2027 · Author · Open.** Anonymize and submit. Completion is the submitted manuscript and receipt.

## Commands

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

**Trigger:** use the next unfinished line in the [rewrite queue](#rewrite-queue-and-prompt-record). The first line finished and the second had already started at the last checkpoint. **Prerequisite:** use the existing pre-release sample, cached BM25 passages and real `lists/<campus>_notes_names_v8.json` for drafting. Add `--dry-run` to count calls and build prompts without loading a model. Before real name lists exist, the first job can use `--modes partial polish_light polish polish_persuasive polish_concise`. Check that the preceding job has released the GPU. **Checkpoint:** model log and saved rewrite entries account for the scheduled modes, cached calls and any fallback.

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
