# Analysis work plan

<a id="09-analysis-tasks-from-dec-21-to-the-paper"></a>

The project is between the grounding freeze and the novelty benchmark. A **freeze** records the exact inputs, code, and rules that the team commits to before examining the test results. The first freeze was tagged and the pre-release dry run completed. Keep the held-out post-release writing sealed until the frozen run. The [experiment guide](09_experiments.md) explains the studies, and the [evidence log](09_evidence.md) records the results already seen.

The **author** owns labeling, rights decisions, and approving each freeze. The **operator** runs local jobs, saves manifests, and records checkpoints. One person can do both. A job is complete when its output or log exists. Generated drafts, a drawn worksheet, and completed human labels are separate milestones.

![Work sequence. Grounding freeze, novelty commit, second freeze, then the held-out run with a pause for local labeling before results.](images/explainer-run.svg)

<a id="author-actions-at-a-glance"></a>

## What needs attention now

- **Decision, Dec 24: plan for a main-track paper.** After an outside review of the design, the author adopted the plan below. The measure (Study 1) and the drafting experiment (Study 2) become the core of the paper, and the field test (Study 3) is reported as an application with its detection limit. Nothing frozen changes. The additions are reporting and descriptive checks, declared at the second freeze before any held-out outcome. [Plan](#plan-for-a-main-track-paper-december-24)
- **Decision, Dec 23: scope narrowed for a main-track ACL paper.** Dropped before any held-out outcome was computed: T3 to T7 and E1 to E6 (T5 to T7 enter the frozen claim code as gated, so T2 keeps its frozen level of 0.0125), the diagnostic modes, the frontier comparison, four Study 1 baselines and the Gemma judge, the extra Study 2 metrics, the page-text and corroboration label samples, the wild bootstrap, the calibrated shares and the missing-URL status check. Kept: B1 with five baselines, a second reader on 50 items if available, C1 to C4, T1a, T1b, T2 and the first stage. Every campus eligible at the second freeze enters the pool; Swarthmore, UC Riverside, UCSB and UC Davis are no longer pursued. [Scope decision](09_experiments_appendix.md#scope-decision-dec-23)
- **Author.** Record how the saved prompts and seeds map to the batches generated before the freeze, for the second freeze record. The [packet's provenance section](freeze/first_freeze_packet.md#4-prompt-and-seed-provenance) documents the template evidence. Decision, Dec 23: the author dropped OSF registration to keep the process simple. Each freeze is recorded by a Git tag and a hash manifest only. (An embargoed OSF registration of the first freeze was deposited on Dec 23 with the frozen code archive `frozen/v8-first-freeze-2026-12-23_code.zip`, SHA-256 `5db11128`; it is not cited and needs no further work.)
- **Author.** Label the 40 extra Cornell opinion items (`labels/novelty_dev_opinion2_items.json`, drawn Dec 24, 20:04), about 25 minutes. Novelty is weakest on opinion, and the first 100 items held only 5 already-stated opinion statements. The Cornell development labels (100 of 100, Dec 24) gave AUROC 0.645 for MPNet on all usable items and 0.815 on news follow-ups. [Dec 24 fit](09_evidence.md#cornell-development-labels-and-novelty-fit-dec-24)
- **Author and operator.** Check candidate news archives and document the final pool at the second freeze. Dartmouth, Penn, and UT Austin are the currently validated holdouts. Dartmouth and Penn permission requests were emailed by the author on Dec 23; replies are pending. Dec 23, 14:00: Swarthmore news 2016 to 2026 finished (1,953 accepted, about 180 a year, which may fall below the 550-story list floor); Oregon 1,061 accepted and 3,235 pending; UC Davis scout and UCSB failed; UC Riverside is paused after repeated failures. Dec 23, 15:55: Oregon news 1,798 accepted and 3,003 pending, still running. The author started news crawls for Northwestern (Daily Northwestern) and Wisconsin (Badger Herald); both pilots passed, and each has 12 accepted so far. Neither has its opinion section collected yet (0 accepted, pilot required), and neither has had a terms review. Decision, Dec 23: the author added both as backup candidates in case Dartmouth or Penn refuses permission; they follow the same eligibility rule and need a terms review. Status Dec 25, about 02:00 (`status`, read-only): news accepted and pending: Oregon 4,790 and 1,862 (1,593 failed, still running), Wisconsin 8,996 and 4,991 (still running), Northwestern 7,410 and 0 (1,776 failed; paused at an access challenge, which must not be bypassed), Swarthmore 4,117 and 0 (finished; no longer pursued). Opinion: Oregon 3,188 accepted and 83 pending (paused after repeated failures), Swarthmore 2,140 (finished), Northwestern and Wisconsin not started (pilot required). These crawls write to the main news root, so it must not be validated until the operator has checked that the frozen campuses' files are unchanged. [Eligibility](09_experiments_appendix.md#eligibility-and-periods), [Rights procedure](09_experiments_appendix.md#12-ethics-rights-and-release)

<a id="plan-for-a-main-track-paper-december-24"></a>

## Plan for a main-track paper · December 24

**What decides acceptance.** Novelty must pass B1, including on opinion, and Study 2 must show a clear novelty loss with human support. Everything below either serves those two results or answers a criticism reviewers would raise. The field test supports the paper; it is not the headline.

**Decisions.**
- Approved Dec 24: lead with the measure and the drafting study, with the newspapers as the application; the fixes in the table below; a news-only check that qualifies wording only; logging the post-freeze change to `make_figures.py` rather than restoring it.
- Open: a second reader for 50 Cornell development items (author to find one by Dec 26; otherwise the repeat items alone measure consistency). Oregon joined only if both sections were complete and passed the coverage rule. Checked Dec 25 (read-only `status` and the progress database; counts only, no outcome): its news crawl stopped with 4,879 pages captured and 3,470 failed, 3,411 of them at the site's access challenge, which must not be bypassed. Captured shares by year are 0.92 to 0.99 for 2018 to 2021 but 0.86 to 0.88 for 2022 and 2023, 0.64 for 2024 and 0.56 for 2025, and news volume is about 130 to 290 articles a year after 2022. Its opinion section stopped with 83 pages pending. Oregon fails the coverage rule after the release and does not join; the pool stays Dartmouth, Penn and UT Austin. If Dartmouth or Penn refuses permission, the estimation-only rule applies. Wisconsin and Northwestern are not pursued further.
- Approved Dec 24, later: the faster schedule and cuts below.

**Faster schedule (approved Dec 24).** The novelty commit gates only when the operator may open test labels, not when the author labels, so the author labels on Dec 25 while the operator finishes novelty, and the operator opens no test-label file until the commit. Claim survival and local reference are not novelty test labels (grounding is already frozen). The second freeze moves to the evening of Dec 26, so that all results arrive on the afternoon of Dec 27 with the evening left as a restart buffer before the author leaves on Dec 28.

| When | Author | Operator |
|---|---|---|
| Dec 24, night | The 40 Cornell opinion items, if possible | |
| Dec 25, morning | The 100 pre-release B1 items (unopened by the operator) | Verifier decision on 140 items, remaining rules, tests, review packet |
| Dec 25, about 14:00 | Review and approve; novelty commit | |
| Dec 25, afternoon | The 120 local-reference items and the 40 rewrites (rewrites may move to Dec 26) | GPU: pre-release held-out novelty pass. CPU: B1 scripts, run additions |
| Dec 25, evening | Commit the label files with checksums | B1 on the pre-release and rewrite arms; then the Qwen3 8B judge and AlignScore |
| Dec 26, morning | Claim survival, then the 40 repeat items | Novelty's $M$ and simulations, C1 to C4, the second-freeze packet and dry run |
| Dec 26, evening | Approve; second freeze; start the run | Confirm the run paused after drawing the post-release items |
| Dec 27, morning | The 100 post-release items, then commit with checksum | Verify the checksum and resume the run |
| Dec 27, afternoon | All results in | Short summary; the evening is a restart buffer |

Label in blocks of about 25 items with breaks; accuracy matters more than finishing a block on its day.

**Cuts (Dec 24).** First-time-writer shares (one sentence in Limitations instead); the masking ablation; the Oregon collection push; a second reader if none is found by Dec 26; AlignScore is time-boxed to 1.5 hours, after which the DeBERTa NLI model stands in as the entailment baseline and the paper says so.

**Not cut: every main experiment.** Study 1: novelty against all three B1 arms (100 pre-release, 40 rewrites, 100 post-release), the five baselines, the three remaining ablations, the 120 local-reference labels for grounding, the 40 repeat items and the harder B1 reporting. Study 2: the drafting study for all three models, C1 to C4 and the claim-survival worksheet. Study 3: the frozen run with T1a, T1b, T2 and the first stage, plus the declared descriptive outputs.

**Fixes adopted.**

| Weak spot | Fix | Who and cost |
|---|---|---|
| Field novelty is too slow on the CPU (about a second per statement; about 139,000 pre-2022 held-out statements) | Run the encoder on the Apple GPU and check that development decisions do not change | Operator, about 2 hours |
| Novelty is weak on opinion (specificity 0.2 on 20 Cornell opinion items) | Test an entailment check on the same entity-grounded record, under the adoption rule below | Operator, about 3 hours |
| Too few already-stated development items | 40 more Cornell opinion items (`draw_dev_extra.py`) | Author, about 25 minutes |
| B1's precision and recall bars can be met by calling everything new | Report specificity, average precision against the share of new items, the always-new scorer, and results by desk (opinion, news, quotes) beside B1. Pass marks unchanged | Operator, inside the B1 script |
| Which parts of the measure matter | Ablations: no same-entity matching, no placebo, no number rule (the masking ablation was cut on Dec 24) | Operator, about 1 hour |
| One labeller | The 40 repeat items, and a second reader on 50 Cornell development items if available (Cornell avoids Penn's terms) | Author and reader |
| Study 2's novelty results depend on the measure | Keep the claim-survival worksheet as human evidence | Author, 2 to 3 hours |
| A loss shared by opinion and news is invisible | Show each section's series beside the ratio (descriptive), and say early that the test is relative to news | Operator, about 1.5 hours |
| Other causes of a decline | A news-only check that qualifies wording; writer turnover named in Limitations (the first-time-writer shares were cut on Dec 24) | Operator, about 1 hour |
| The main window may hold little AI use | Estimates for spring 2025 on, as estimates only, with the first stage in both windows | Operator, about 30 minutes |
| The first-freeze check fails | Record in `freeze/freeze_log.md` which files changed and why | Operator, done Dec 24 |

**Verifier adoption rule (written Dec 24, before the verifier was run).** Keep the MPNet scorer unless an entailment verifier meets all four conditions on the Cornell development labels (the 100 items plus the 40 opinion items): AUROC on all usable items at least 0.05 higher than MPNet's excess score; specificity on opinion items higher at a recall of at least 0.70; at least 90% of the Qwen2.5 3B paraphrases still rejected; and an estimated field cost of at most about 2 GPU hours for the pre-2022 held-out statements. The Qwen3 8B judge is too slow for the field and stays a baseline.

**Writing.** The title and introduction lead with the measure and the drafting result. The field test is described as testing opinion relative to news, with the shared-loss blind spot stated early. Study 2 supports "AI drafting can displace local knowledge", not "did". The joint reading of grounding and novelty (grounding steady with novelty down suggests restating the record; both down suggests less local engagement) is fixed at the second freeze, before any held-out result. Limitations name the small local models, rule-built notes, three campuses with 2 degrees of freedom, the single main labeller and other causes of a decline. Submit to the Computational Social Science and Cultural Analytics area.

**Not done.** No change to the primary window, rule A, M, the grounding definition or the B1 pass marks. No push for Wisconsin or Northwestern, no larger drafting model, no hosted AI, no new comparison design. No test-label file is opened before novelty is committed, and no label is changed because a score seems to disagree.

<a id="where-things-stand-on-dec-21"></a>
<a id="stage-1-before-the-first-freeze-dec-21-to-22"></a>
<a id="the-first-freeze-dec-23"></a>

## Done through the first freeze · December 23

- Pinned the opinion and news snapshots. Built and tested the grading and decision code. Ran the permitted end-to-end check on pre-release writing, including the Cornell reproduction. Tag, commit, manifest, and exact rehearsal details are in the [first-freeze packet](freeze/first_freeze_packet.md).
- Audited coverage, repeated text, dates, legacy matches and disclosures. Drew the development items and the pre-release and rewrite benchmark sets. Prepared local worksheets for claim survival, consistency, page text (no longer needed after Dec 23), and local naming. The final post-release benchmark set remains for the frozen run. [Evidence and artifacts](09_evidence.md), [Evaluation sample specification](09_experiments_appendix.md#61-study-1-the-measure-against-people-and-simpler-measures)
- Generated the realistic batches for the primary Qwen model and the Gemma and larger Qwen replications. The evidence log reports the completed grounding scores. The older diagnostic job paused to free the GPU and will not be resumed (dropped Dec 23). Keep one GPU job active at a time. [Grounding scores](09_evidence.md#december-23-grounding-scores-of-all-three-local-models), [Commands](#commands)
- Prepared the ACL paper draft and the paragraphs for possible result states. Fill the placeholders from the committed scorer, benchmark, freeze tags, and final run as each becomes available. [Paper draft](paper/paper_draft_1.md), [Draft result wording](paper/results_by_state.md)

<a id="stage-2-novelty-finished-and-committed-dec-23-to-25"></a>

## Commit novelty · December 25

1. **Author.** Finish the local Cornell development labels, including borderline follow-ups. Done Dec 24, 16:01: 100 of 100 (73 new, 17 already stated, 10 unusable; 130 rows, the newest per item counts). Labelling now uses `label_app.py` on port 8791 (port 8765 is held by the Claude Science app, and `label_tool.py` is frozen); see [Label preparation and checksum](#label-preparation-and-checksum).
2. **Author.** Choose the encoder and the number rule. Decided Dec 24: MPNet with the same-quantity rule. Fitted the same day: t_x 0.145, t_3 0.30, follow-up balanced accuracy 0.829, 0.956 of paraphrases rejected ([Dec 24 fit](09_evidence.md#cornell-development-labels-and-novelty-fit-dec-24)); `novelty_fit.py` and the new tests are written. The operator recommended MPNet with cutoffs fitted on the 48 follow-ups (t_x 0.145, t_3 0.15; 0.94 of paraphrases rejected), and a changed-number route that fires only when the same quantity changes, since the current route marks 7 of the 17 already-stated items as new. Following the plan literally gives MiniLM (higher AUROC on all 90 items) with cutoffs that sit at the 90% paraphrase limit. [Dec 24 fit](09_evidence.md#cornell-development-labels-and-novelty-fit-dec-24)
3. **Operator.** Once the author has chosen:
   - Done Dec 24: the configuration (`NOVELTY_CONFIG` in `src/collapse_wild/novelty.py`), the same-quantity rule with tests, and the refit.
   - Dec 24 evening: done, the encoder runs on the Apple GPU (MPNet 389 sentences a second against 159 on the CPU, embeddings equal to about 1e-6, all tests pass) and the 40 extra opinion items are drawn. First verifier pass done (`verifier_cornell.py`, `verifier_eval.py`): on the first 100 items the mean rank of MPNet and the NLI verifier meets all four adoption conditions, but narrowly (AUROC 0.701 against 0.645; opinion specificity 2 of 5 against 1 of 5). [Verifier first pass](09_evidence.md#verifier-first-pass-on-cornell-development-items-dec-24)
   - Dec 25 morning, after the author labels the 40 items: apply the verifier adoption rule on all 140 development items and refit the cutoffs if the verifier is adopted.
   - Finish the remaining rules: the earlier-record window, date handling, what counts as one distinct new statement, the two-entity rule, first-person and new-name treatment, how unusable items enter B1, the continuous B1 score, and the automatic later-news corroboration step.
   - Add exact tests in `tests/collapse_wild/test_novelty.py` and a dev report of errors on follow-ups, paraphrases and first reports.
   - Prepare a short review packet for the author.
4. **Author and operator.** Review and commit the configuration and scorer before comparing with test labels or scoring held-out rewrites with novelty. [Measurement specification](09_proposal_appendix.md#measurement-rules)

<a id="stage-3-tests-on-pre-2022-material-dec-25-to-27"></a>

## Evaluate the scorer and prepare the second freeze · by December 26

1. **Author.** Label the pre-release (100) and rewrite (40) benchmark sets, the 20 claim-survival columns, the 120 local-reference items and the 40 repeat items, in the order of the faster schedule above (Dec 25: the 100 pre-release items, local reference and rewrites; Dec 26 morning: claim survival and the 40 repeat items, a different day from the originals). The operator opens none of these files before the novelty commit. If a second reader is available by Dec 26, they label 50 Cornell development items on the Mac, with the same instructions and no scores. About 6 hours of author time in all.
2. **Operator.** Before any test label is compared:
   - Build the five Study 1 baselines (local-name count, embedding similarity, trigram overlap, AlignScore, Qwen3 8B judge), tuned on the Cornell development items only.
   - Prepare the label scripts that read the finished label files: B1 metrics (AUROC, precision, recall, the 90% lower bound on precision) with bootstrap intervals, plus specificity, average precision against the share of new items, the always-new scorer and results by desk; repeat-label consistency, second-reader agreement and local-reference precision and recall.
   - Run the ablations on the development items.
   - Score novelty on the pre-2022 held-out text (from the afternoon of Dec 25, on the Apple GPU) for novelty's $M$ and the simulations.
   - AlignScore is time-boxed to 1.5 hours (its package is not installed); after that, the DeBERTa NLI model stands in.
3. **Operator.** After the author's labels are committed with checksums:
   - Run B1 on the pre-release and rewrite arms and the baseline comparison.
   - Score the rewrites for novelty and run C1 to C4, with the claim-survival worksheet as human evidence.
   - Save novelty's $M$, the smallest effects of interest, the power simulations and both branches of the rules for the last benchmark arm.
4. **Author and operator.** Oregon was checked on Dec 25 and does not join (it fails the coverage rule after the release), so no campus decision remains. Decided Dec 24: the second-freeze packet includes the [replacement rule](09_experiments_appendix.md#eligibility-and-periods) (Wisconsin, then Northwestern, one for one, same code and eligibility rules, results reported with and without). The author collects Wisconsin's opinion section so that a replacement exists; Northwestern's news hit an access challenge and may not meet the coverage rule. Before the author validates any archive, the operator checks that the frozen campuses' files are unchanged. Apply the existing estimation-only rule if the final pool is too small.
5. **Operator.** Add the declared descriptive outputs to the run: each section's series, the news-only check, the spring-2025-on estimates and the first stage in both windows. None of them decides a test.
6. **Operator.** Assemble the second packet and rehearse on permitted pre-release data. Verify the exact end-to-end invocation before the author approves the packet and the second freeze is tagged. The prior task record had no verified held-out launcher. [Freeze procedure](09_experiments_appendix.md#freeze-and-run-procedure)

<a id="the-second-freeze-and-the-run-dec-27-to-29"></a>

## Run the held-out analysis · December 26–27

After the second freeze, start the frozen run. It draws the last benchmark set with the frozen seed and pauses before field aggregates are computed. The author labels the sample locally and commits the label checksum. The operator verifies it, resumes the same run, logs completion, and opens the outcomes together.

1. **Operator.** Start the frozen run from the second-freeze tag on the evening of Dec 26 and confirm that it paused after drawing the 100 post-release B1 items.
2. **Author.** Label the 100 items on the morning of Dec 27 (about 1 to 1.5 hours) and commit the file with its checksum. The evening of Dec 27 is kept free as a restart buffer, because the author is away Dec 28 to 30 without the Mac.
3. **Operator.** Verify the checksum, resume the run, and record T1a, T1b, T2, the first stage and the third B1 arm in the run log. Results are expected on the afternoon of Dec 27; if the run is still going when the author leaves, it may continue unattended on Dec 28 if the Mac stays on (`caffeinate -i`). Fill the paper's result tables and the matching state in `paper/results_by_state.md`.

If execution fails, record it without inspecting outcomes. Follow the frozen procedure for an outcome-independent fix and restart. Escalate any change that could affect the frozen procedure or labeling checkpoint. [Run and restart rules](09_experiments_appendix.md#freeze-and-run-procedure)

## Write and submit · December 30–January 4

Fill the manuscript from the frozen results, following the writing plan above. Cite both freeze tags, their commits and the run log. Select the title, anonymize the paper and record the submission receipt.

- **Dec 28 to 30.** The author drafts the introduction, related work, limitations and ethics away from the Mac (no article text leaves it). The operator fills the result tables and drafts the results.
- **Dec 31 to Jan 3.** Full results and discussion, then polishing. **Jan 4.** Anonymize and submit.

<a id="rewrite-queue-and-prompt-record"></a>

## Appendix: generation log pointers

- **Qwen3 4B realistic and robustness batches.** Generation complete. See `logs/rewrite_4b_realistic.log` and `logs/rewrite_4b_robustness.log`.
- **Gemma 3 4B and Qwen3 8B.** Generation complete. See `logs/rewrite_gemma_realistic.log` and `logs/rewrite_8b_realistic.log`. [Latest scoring record](09_evidence.md#december-23-grounding-scores-of-all-three-local-models)
- **Qwen3 4B diagnostics.** Partial output saved in `rewrites/run_2026-12-21b.log`. Dropped on Dec 23 and not resumed.
- **Claim survival worksheet.** The original text is taken from the sample’s cleaned paragraphs. See `labels/claim_survival_manifest.json` and `labels/claim_survival_worksheet.csv`.

## Appendix: time allowances from the task record

These are planning estimates. Hands-on time is work the author or operator does at the machine. Machine time is elapsed compute.

- Cornell development labels: about 1.7 hours hands-on, plus about 25 minutes for the 40 extra opinion items. Evaluation label sets after the Dec 23 cuts: about 6 hours hands-on (about 3 to 3.5 hours for the four sentence sets, 2 to 3 hours for claim survival), or about 4.5 hours if a second person takes the local-reference items, plus about 1 hour for a second reader if available.
- Benchmark and drafting checks: about 2 machine hours. Entity pass: about 1 machine hour per eligible candidate.
- Second rehearsal: about 1 machine hour.
- Final label pause: about 1 to 1.5 hours hands-on. After resume: about 2–3 machine hours.

<a id="commands"></a>

## Appendix: commands

Run from the repository root. Commands below are references for the designated stage, not a batch to launch together. Caches, rewrites and logs are local under `data/derived/09_collapse_wild/`, which is Git-ignored. Archive text stays local and the local models load offline.

### Snapshot cache top-up

**Trigger:** a pinned-input refresh for the current holdouts. **Prerequisite:** verify snapshot hashes and that extraction settings and permitted date scope match the protocol. This cache task is complete for the current snapshots. **Checkpoint:** extraction logs show the top-up and reuse of existing cached paragraphs. Entity extraction does not authorize post-release outcome scoring.

```bash
caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/extract_entities.py dartmouth upenn utaustin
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

**Trigger:** `b1_rewrite` is already drawn (40 items); rerun only if its source rewrites change. The corroboration sample was dropped on Dec 23. **Prerequisite:** pinned scripts and samples, locally stored outputs and the novelty commit before scoring held-out rewrites or comparing with test labels. The author reads label items locally and keeps keys separate. **Checkpoint:** items and manifest under `labels/` and, at the final pause, a checksum for the completed author label file. The final B1 draw is invoked only by the frozen run.

```bash
uv run --frozen --group collapse-wild python scripts/09_collapse_wild/draw_labels.py b1_rewrite
```

To label any set, use `label_app.py` (added Dec 24, not part of the freeze) in one browser tab at http://127.0.0.1:8791. It labels new items and lets the labeller go back with the arrow keys or the side list to change earlier ones. It ignores keys pressed with Cmd, Ctrl or Alt and repeats from a held key, refuses a second new label for an item and identical repeated changes, and logs every accepted label to `<set>_labels_events.log`. It writes the same CSV as the frozen `label_tool.py` (newest row per item counts). It replaced the earlier port-8791 wrapper and `label_review.py`, whose number keys picked up tab-switching shortcuts and double presses on Dec 24.

```bash
uv run --frozen python scripts/09_collapse_wild/label_app.py data/derived/09_collapse_wild/labels/novelty_dev_items.json

# the 40 extra Cornell opinion items (drawn Dec 24); a second port if another page is already open
uv run --frozen python scripts/09_collapse_wild/label_app.py data/derived/09_collapse_wild/labels/novelty_dev_opinion2_items.json 8793
```

At the held-out labeling pause, supply the path to the completed label file for `FINAL_LABEL_FILE`, then record the checksum with the label commit.

```bash
uv run --frozen --group collapse-wild python scripts/09_collapse_wild/draw_labels.py checksum "$FINAL_LABEL_FILE"
```
