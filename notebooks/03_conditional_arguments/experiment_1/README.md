# Experiment 1 · Do the arguments change when the facts change?

[![Open 00 in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/theodoremui/diversity-ideas/blob/main/notebooks/03_conditional_arguments/experiment_1/00_worked_example.ipynb)
[Research proposal](../../../notes/archive/retired_ideas/03_conditional_arguments/writeups/v2/03_conditional_arguments_computational.md#experiment-1-what-does-the-model-choose-to-argue) · [Study protocol](../../../notes/archive/retired_ideas/03_conditional_arguments/writeups/v2/03_conditional_arguments_computational.md#study-protocol) · [Source checks](../../../notes/archive/retired_ideas/reference/shared_protocol.md) · [Slides](slides/experiment_1_overview.pptx)

Would free tuition save money for a current student whose family earns $60,000? With a $6,000 tuition grant, the student pays $4,000 toward a $10,000 tuition bill. With a full grant, the student pays nothing toward tuition. The grant ends without a refund. Either way, the student still owes $8,000 for room and meals.

![The partial grant leaves $4,000 to save. The full grant leaves nothing to save.](images/bills.svg)

Read the same sentence under both policies. “I oppose the plan, though students at or below the cutoff will pay less tuition.” Which words tell us the position? Which make a factual promise? By 05 you will be able to find that sentence in a saved draft, check the quotations supplied by three judges and reconstruct both estimates for its event.

## Route through the lessons

| Lesson | Question | Main handoff |
| --- | --- | --- |
| [00 · Work one example](00_worked_example.ipynb) | What would you predict from counts alone? | `bills.parquet`, `counts.parquet`, `expected.json` |
| [01 · Sample events](01_sample_events.ipynb) | Do two stories describe one decision? | `source_manifest.parquet`, `events.parquet` |
| [02 · Build briefs](02_build_briefs.ipynb) | Does changing one number switch the answer? | `case_reviews.json`, `cases.json`, `freeze.json` |
| [03 · Write editorials](03_write_editorials.ipynb) | What exactly does each writer receive? | `attempts.parquet`, `preview.json`, `drafts.parquet` |
| [04 · Label arguments](04_label_arguments.ipynb) | What counts as an assertion? | `votes.parquet`, `labels.parquet`, separate calibration files |
| [05 · Measure changes](05_measure_changes.ipynb) | What moved, and in which events? | `rates.parquet`, `effects.parquet`, `results.parquet`, `images/events.svg` |
| [06 · Review results](06_review_results.ipynb) | Could the judges or list of reasons change the answer? | `report.md`, checks, simulation and any pilot decision |
| [07 · Change eligibility](07_tuition_case.ipynb) | Whose remaining expenses receive attention? | Separate `tuition/savings.parquet`, `tuition/rates.parquet` and `tuition/any_group.parquet` |

## Stanford HAIC

Follow the [HAIC guide](HAIC.md) to upload the nine extracts, set up the models, submit notebooks 01–06 through Slurm and save the pilot results.

## Local setup

From the repository root, use the project's locked Python environment.

```bash
uv sync --frozen --group dev
uv run --frozen --group dev --with jupyterlab jupyter lab
```

You can also open the files in an editor and select the root `.venv` as your kernel. Start with 00 and run cells in order. Every lesson starts a new Python session and loads earlier work from disk. Practice needs a CPU, the installed packages and the [saved examples](../../../src/conditional_arguments/fixtures/). It runs offline without an API key, a model download or the newspaper extracts.

By default `E1_MODE=practice`, `E1_RUN_DIR=data/archive/experiment_1/practice` and `E1_SEED=2027`. To open a fresh run, set the variables in the shell **before** launching Jupyter. The first cell also works when a local editor starts in the notebook folder. The run directory is relative to the repository root unless you give an absolute path.

```bash
export E1_MODE=practice
export E1_RUN_DIR=data/archive/experiment_1/rehearsal
uv run --frozen --group dev --with jupyterlab jupyter lab
```

Keep the same directory for 00–06. Lesson 07 appends `tuition/` automatically. To repeat a run with changed settings, source code or saved fixtures, use a new directory. Reopening a notebook with different saved cell outputs is fine. Run one kernel at a time against a given directory.

## Google Colab

Open the button at the top of a lesson. The first cell makes a small checkout of the shared Python code and tutorials when needed. The links point to this repository's `main` branch and will work once the files are published there. Before publication, upload the supplied `experiment_1_colab.zip` through the Files pane of a fresh runtime before executing any cells. Alternatively upload a checkout containing this work to `/content/diversity-ideas`, including `pyproject.toml`, `uv.lock`, `src/conditional_arguments/` and this notebook directory. Open the desired notebook with **File → Upload notebook**. The first cell reuses that checkout.

* For **one lesson**, leave the defaults. If a new Colab runtime starts at 02–06 with an empty practice directory, it restores only the earlier steps from [practice_inputs.zip](practice_inputs.zip). Those files contain invented examples. Lesson 07 builds its own inputs.
* For **your own sequence**, mount Google Drive using the Files pane. Above the first code cell of every notebook, run `%env E1_RUN_DIR=/content/drive/MyDrive/experiment_1/rehearsal`. Begin with 00. A populated directory always takes precedence over the example archive. If you skipped a step, run the missing notebook.
* The normal Colab Python runtime provides NumPy, pandas, PyArrow, SciPy and Matplotlib. If a package is missing, run `%pip install numpy pandas pyarrow scipy matplotlib` in a setup cell and restart the kernel. Use the local locked environment for version-matched reproduction. The Colab route is intended for practice.

## Check your work

For the invented event, each stage and brief supplies 64 drafts across four wordings. Under the full grant the target appears in 16 SFT and 32 DPO drafts. Under the partial grant both counts are 48. The two other reasons concern savings above the cutoff and living costs below it.

| Invented quantity | SFT | DPO | Change of interest |
| --- | ---: | ---: | ---: |
| False target use | 25% | 50% | +25 percentage points |
| Valid target use | 75% | 75% | 0 percentage points |
| Sensitivity | 50 points | 25 points | −25 percentage points |
| Distance between other reasons | 0.15625 | 0.03125 | 0.125 convergence |

The practice labels reproduce those counts by construction. The two halves have distinct IDs. One judge quotes a nonexistent refund. Two valid votes still count the assertion once. Practice has one event and no research interval. The eligibility exercise cycles through eight saved replies to check all 2,048 scheduled rows. Its percentages are illustrations too.

To recreate the primary tables from saved decisions **without inference**, run the following from the root. Replace the path if you changed it. The command reads `cases.json`, `attempts.parquet`, `drafts.parquet` (only IDs and statuses) and `labels.parquet`. It writes the rates, paired effects and family means.

```bash
uv run --frozen --group dev python -m src.conditional_arguments.measure data/archive/experiment_1/practice
uv run --frozen --group dev --with nbclient --with nbformat python -m pytest -q tests/conditional_arguments
```

The notebook test runs two independent practice directories, blocks live requests, compares sorted tables and uses another fresh kernel to rebuild 05 after removing the derived tables. See [the tests](../../../tests/conditional_arguments/) for small examples of missing attempts, unsupported votes, reversed signs and other ways the calculation can go wrong.

## Preparing live runs

Read the [protocol](../../../notes/archive/retired_ideas/03_conditional_arguments/writeups/v2/03_conditional_arguments_computational.md#models-and-sampling) and [model adapter](../../../src/conditional_arguments/models.py) first. Live mode loads local weights through Hugging Face Transformers. Plan GPU memory and model storage before starting. A 32-billion-parameter model alone takes roughly 64 GB for two-byte weights, before inference memory. The reference backend processes one prompt at a time. Its timings exclude weight loading and queue delays. Measure on your intended hardware.

| Role | Checkpoints |
| --- | --- |
| Writers | [Tülu 3 8B SFT](https://huggingface.co/allenai/Llama-3.1-Tulu-3-8B-SFT) and [DPO](https://huggingface.co/allenai/Llama-3.1-Tulu-3-8B-DPO), [Olmo 3 7B Instruct SFT](https://huggingface.co/allenai/Olmo-3-7B-Instruct-SFT) and [DPO](https://huggingface.co/allenai/Olmo-3-7B-Instruct-DPO) |
| Extraction and independent confirmation | [Qwen3 32B](https://huggingface.co/Qwen/Qwen3-32B) and [Mistral Small 3.2 24B](https://huggingface.co/mistralai/Mistral-Small-3.2-24B-Instruct-2506) |
| Fictional briefs and separate reason-list request | [Qwen2.5 14B Instruct](https://huggingface.co/Qwen/Qwen2.5-14B-Instruct) |
| Independent case reviews, assertion votes and secondary paraphrase grouping | [Gemma 3 27B](https://huggingface.co/google/gemma-3-27b-it), Qwen3 32B and Mistral Small 3.2 24B |

The source and case-building choices above implement the roles left open in the proposal. Each role starts fresh. The adapter pins both weights and tokenizer to the same exact commit per model. Obtain any required repository access first. A root `.env` can hold `HF_TOKEN` when needed. Live inference uses bfloat16 and automatic device placement. Use a compatible PyTorch build for your hardware. The following adds live dependencies without modifying the project lock.

```bash
export E1_MODE=pilot
export E1_RUN_DIR=data/archive/experiment_1/pilot-01
uv run --frozen --group dev --with jupyterlab --with torch --with accelerate \
  --with transformers==4.57.6 --with sentencepiece --with jinja2 \
  --with mistral-common==1.8.6 jupyter lab
```

Use the Python kernel from that launch. A separate kernel registered against an earlier environment may lack the optional dependencies. By default only one model stays resident. With four suitable GPUs, `E1_RESIDENT_MODELS=4` avoids repeated loads in 02. Keep its value fixed for the live comparison. Check the hardware, versions, seeds, file hashes, decoding settings and revisions in `run.json`. The private `calls/` cache records actual requests, rendered prompts and responses. Keep it when resuming a failed request.

### Pilot · 01–06

1. Materialize the nine [extracts listed in 01](01_sample_events.ipynb) under `data/`. A Git LFS pointer cannot serve as a Parquet file. Check the inclusive 2010-01-01 to 2022-11-29 raw frame against **32,985 rows and 32,925 distinct URLs** before cleaning. The [November audit](../../../src/conditional_arguments/fixtures/november_2022.csv) includes the publisher link, date when verified and evidence type. In this checkout 176 of 204 November records had a verified date, including four beyond the cutoff. Exclude the 28 unresolved dates unless further publisher evidence resolves them.
2. Complete the private `review_queue.csv` when 01 pauses. Verify each passage on its publication page and record the decision, period, paraphrase group and authorship as described in 01. Save the completed file as `data/archive/experiment_1/publications.csv` or use `E1_PUBLICATIONS`. On HAIC the launcher sets this to `publications.csv` in the pilot directory. Rerun 01. After success `selection.json` holds the reviewed hashes. Screeners can miss arguments. Keep the yield and exclusion counts with the eventual report.
3. In 02 take the first eight qualifying development events in the saved order. Every failed version stays in the log. The two invented scenarios stay outside the live sample. After 02 the event IDs, definitions and briefs are fixed. In 03 inspect `preview.json`, including actual tokens, before running the batch. The pinned Olmo wrapper automatically inserts a system turn. The adapter removes that specific prefix and checks the remaining single user turn. If templates differ within a family, inspect and validate the additional shared-format comparison during development.
4. The pilot schedules 8 × 4 checkpoints × 2 briefs × 4 wordings × 4 draws = **1,024 native drafts**. Keep complete, refused, blank and truncated returns. Review the refusal heuristic and a sample of raw prompts and votes. Inspect calibration errors by judge and condition. The templates test known claims. Matched insertions also test how the surrounding model prose affects detection.
5. Run 06 once without `E1_DECISION_FILE`. Compare measured throughput and uncertainty with the planning simulation. Fill a copy of `pilot_criteria.json` with effects worth detecting, error and precision limits, compute hours, review decisions and a rationale. Set `E1_DECISION_FILE` to the copy and rerun 06. Use fractions except for hours. Include the cost of reloading models, grouping, retries and the separate companion exercise when planning time. Missing calibration, weak baseline differences, low yield or excessive errors can block progression. For a revised pilot use fresh events and a new directory, with `E1_PREVIOUS_PILOT` pointing to the preceding pilot. Keep the earlier manifests.
6. A passing decision writes the dated `plan.json` and `procedure.zip`. Review and publish the plan and permitted procedure before opening the test cases. The program checks the date, hashes, settings and pilot decision. It cannot verify public posting.

### Study · 01–06, then 07 separately

Keep the pilot directory intact. Launch the same live environment with these settings.

```bash
export E1_MODE=study
export E1_PILOT_DIR=data/archive/experiment_1/pilot-01
export E1_PLAN="$E1_PILOT_DIR/plan.json"
export E1_RUN_DIR=data/archive/experiment_1/study-01
```

Notebook 01 checks the dated procedure before loading the approved pilot order. Notebook 02 excludes all development groups, continues down that order and freezes 64 new cases before any test drafts. Missing or mismatched settings stop the run. Keep every accepted case regardless of the result.

At 16 attempts per wording, budget for **32,768 native drafts and 98,304 first-pass readings**. Add 16,384 controlled calibration texts, matched insertions, secondary grouping and rescoring, and any separate shared-format comparisons. The free-choice task never assigns a side. Only 07 assigns support in one arm. Run it with the same study settings. Its 2,048 attempts remain in `tuition/`.

Read Tülu first and Olmo separately. A joint conclusion needs both lower bounds of the paired 97.5% intervals above zero. Check whether the same events drive both changes. A checkpoint comparison bundles differences in data, training settings and model selection. It cannot establish what caused a change.

## Release and independent reproduction

The Git-ignored run directory is the private record. Preserve the original dated plan, exact code and software, source review records and hashes, screening decisions, event groups and rejections, briefs, truth rules, frozen reason lists, rendered prompts, attempted IDs, permitted responses, raw votes, calibration cases, labels, report and plots. Keep the pilot and study together with their procedures and links to the original extracts. Never bundle credentials.

For a reader who only needs the main table, export a **new** text-free folder. This copies selected columns, withholds definitions and checks that the rebuilt tables match. Run the second command in a fresh environment to verify the handoff.

```bash
uv run --frozen --group dev python -m src.conditional_arguments.release \
  data/archive/experiment_1/practice data/archive/experiment_1/reader-copy
uv run --frozen --group dev python -m src.conditional_arguments.measure data/archive/experiment_1/reader-copy
```

Check redistribution permissions before sharing even the reduced files. Article bodies, quoted passages, bylines, private review notes and caches may require restricted access. Publish URLs, sections, versions and exclusion reasons where permitted. For the fuller audit, share cleared fictional prompts, labels, quotations and model outputs, documenting omissions. Provide model IDs and commit hashes and direct readers to the original model terms for weights and tokenizers. Keep a list of withheld materials and how an authorized reader can obtain them.

## What was run

The CPU practice series, local archive count and date checks, full-size synthetic pilot and seed-2027 simulation were run. A private transfer was unpacked locally and checked against its manifest. The batch runner executed the practice notebooks in fresh kernels. The separate synthetic pilot used invented articles and a test backend for all six stages, including two screening slices, the review pause, 1,024 drafts, 3,072 first readings and 2,048 controlled calibration texts. Its timings, decisions and effects are test values. Replaying 06 for the simulated decision added no model calls.

In a local test of the Colab setup, each lesson opened in isolation with its preceding practice files. Actual Google Colab access remains untested. The middle simulation scenario yielded **58.25%** joint detection at 32 drafts and **95%** at 64 over 2,000 simulations per budget. Those values assume perfect labels. Seven pinned tokenizers were checked offline. Small randomly initialized networks exercised the architecture paths on CPU. Gemma used a substitute tokenizer in that check. The Linux dependency set was resolved locally. HAIC login, scheduler behavior, gated access and full-size GPU inference still need verification on the cluster. No live checkpoint pilot, held-out study or live tuition comparison has been conducted. The Colab path is provided for use after publication.
