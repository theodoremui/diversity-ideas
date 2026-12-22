# 09. Analysis tasks from Dec 21 to the paper

This page lists every task between now and the submission for proposal 09 (version 8 of the plan), in the order they need to happen, with how long each one takes and who has to do it. The plan behind these tasks is in [09_experiments.md](09_experiments.md), and the deadline schedule is in its Section 10.

"Machine time" means how long the computer runs. "Your time" means time you need to spend at the keyboard. Most tasks run on their own, and your part is mainly the hand labels, the crawls and the two freeze reviews.

## Where things stand on Dec 21

The study analyses Cornell (development) and three held-out campuses, Dartmouth, Penn and UT Austin. UC Davis and Oregon join the held-out pool if their news is crawled and validated by Dec 27. UC San Diego and the opinion-only campuses left the study on Dec 21; their text enters only the reference sample.

| Item | State |
|---|---|
| News archive | Snapshot `c5823806`, validated and verified on Dec 21 |
| Opinion archive | Snapshot `b0fdb7a4`, validated on Dec 19. Penn's 677 pending pages are from 2010 and 2011, before the study period |
| Entity extraction for the held-out campuses | Done on Dec 21 for Dartmouth, Penn and UT Austin from 2015. Being topped up on Dec 21 to start in 2013, because the held-out campuses now start in spring 2014 and the 2014 list window reaches back to 2013. Caches are in `data/derived/09_collapse_wild/heldout/` |
| Cornell rerun with the version 7 lists | Done on Dec 21 ([evidence, Section 5.2](09_evidence.md#52-version-7-rerun-on-dec-21)). It showed that the trend interval's covariance is singular and that the placebo gate rides on the pre-trend; both are fixed in task 1 |
| Missing legacy articles and AI disclosures | Counted on Dec 21 ([evidence, Sections 3.4 and 3.5](09_evidence.md#34-ai-disclosures)) |
| Study 2 rewrites with Qwen3 at 4 billion parameters (diagnostic modes and one polish) | Restarted and stopped again at about 17:20 on Dec 21 to free memory and the GPU for the version 8 lists, with 493 rewrites saved: all 50 Cornell columns (310) and 25 of Dartmouth's (183). Under memory pressure a call took about 60 seconds, against 28 seconds earlier. The job restarts with `--campus cornell dartmouth upenn utaustin`, which skips the 50 UC San Diego columns in the drawn sample and keeps every saved rewrite |
| Study 2 realistic modes (task 6) | Coded and dry-run tested on Dec 21 in `rewrite_columns.py` (`--set realistic` and `--set robustness`), with no model loaded. The search results for conditions (b) and (c) are cached for all 200 columns in `rewrites/draft_passages.json`, and the faster BM25 matches rank_bm25 on every campus. Calls still to run: Qwen3 4B realistic 1,526 of 1,600 (about 12 hours at 28 seconds a call, since 74 polish rewrites are already saved), the second wording and seed 400 (about 3 hours), Gemma 1,200 (about 9 hours, or 720 at 30 columns per campus) and Qwen3 8B 600 (about 9 hours). The drafting modes wait for the writer's-notes name lists (`lists/<campus>_notes_names_v8.json`), and `run` refuses them until the lists exist and are not stubs. Partial adoption and the polish strengths can run before that. The prompts are not yet committed |

The frozen code must read the same two snapshots. If either archive changes before the freeze, the entity caches need topping up by rerunning the extraction command (see the commands at the end), which skips paragraphs it has already done.

## Stage 1: before the first freeze (Dec 21 to 22)

Everything in this stage uses Cornell, the development campus, plus text from any campus published before Nov 30, 2022. Nothing here may compute a post-2022 score for any campus other than Cornell.

| # | Task | Why it is needed | Machine time | Your time |
|---|---|---|---|---|
| 1 | Fix the decision code: one Poisson scale; the campus-level test with its critical values; the trend-robust interval computed campus by campus on the calendar grid, with a covariance from a bootstrap over weeks, and combined with the campus-level test; M unshrunk; the breakdown value; placebo contrasts centred on the mean placebo contrast; the hard conditions, the wording table and the script that checks every combination of states reaches one row of the reading rule **Done on Dec 21** (`designs.py`, `reading_rule.py`, `scripts/09_collapse_wild/decision_cornell.py`, 22 tests). On Cornell, as development: M is 0.84 unshrunk, so each campus's worst-case bias alone is about 2.8 on the log scale and the trend-robust condition is close to impossible to meet; the centred placebo gate passes; the less-search contrast is +0.16 on the log scale and -0.035 on the linear scale ("depends on the scale"). Output in `cornell_dev/decision_v8.json` | The Cornell rerun showed two faults, and version 8 changed the decision rule | Minutes per run, about half a day of coding | None |
| 2 | Build version 8 grounding on Cornell: the three-story floor, campus, town and state tiers from a local labeller, the cleaned reference, the symmetric cross-fit, campus-beat news chosen by URL rules and reweighted to opinion's topic mix, and quote removal by paragraph. Then tag the grounding code and the crisis lists in Git | These are the measure changes fixed in the first freeze, and the tag must come before any event study on pre-2022 held-out text | About 1 hour for the labeller, half a day of coding | None |
| 3 | Run the list-size experiment by stories on pre-2022 news of Cornell, Dartmouth, Penn and UT Austin | Sets the minimum list size, which is one of the pool rules. The last run crashed on UC San Diego, which is no longer needed | 30 to 60 min | None |
| 4 | Set M for grounding from pooled held-out pre-2022 text. Set the first stage by period (2016 to 2019, less search, more search; fall 2022 left out) and check it on planted mixtures built from columns that do not supply the AI reference **First stage built and checked on Dec 21** (`src/collapse_wild/first_stage.py`, 25 tests): on planted mixtures of the content modes the estimate tracks the planted share with slope about 0.89, and polish is invisible to it. On Cornell, as development, opinion minus news is +0.016 (SE 0.012) in the less-search period and +0.107 (SE 0.021) in the more-search period. Rerun `planted` and `cornell` once the Qwen3 4B rewrites are complete (Q now holds 75 of 200 columns). M for grounding waits for the held-out panels | Both are fixed in the first freeze | About 1 hour | None |
| 5 | Run the decision-procedure simulation for the scenarios that need neither novelty nor the new rewrites, about 100 runs each | Shows how often the rule can be met and checks the claims in each kind of world | 1 to 3 hours | None |
| 6 | Add Study 2's realistic modes to `rewrite_columns.py`: the rule that builds writer's notes, the three drafting conditions (notes alone, notes with three BM25 record paragraphs, notes with record and outside paragraphs), partial adoption and four polish strengths; commit the prompts and start the Qwen3 realistic modes overnight | The crowd-out comparison is Study 2's central check, and the running job does not include it | 2 to 3 hours of coding | None |
| 7 | Write the label tool and the scripts that draw every label set with fixed seeds, including the script that draws B1's post-2022 arm inside the run | The sampling must be fixed before the first freeze | Half a day of coding | None |
| 8 | Start novelty on Cornell: the record, the same-entity lookup and the placebo record from same-type entities at other campuses | Novelty must be committed on Dec 25 | Coding continues into Stage 2 | None |

## The first freeze (Dec 23)

| # | Task | Machine time | Your time |
|---|---|---|---|
| 9 | Copy the final grounding and decision functions from the Cornell notebook into `src/collapse_wild/`, add tests that reproduce the Cornell numbers exactly, pin both snapshots by hash, run the frozen code once on pre-2022 held-out text as a dry run (no post-release outcome is computed), and commit with the frozen plan text: grounding, the designs, the decision rule, Study 2's design, prompts and checks C1 to C4, the gate B1 and its three arms, the crash rule, the pool rules and the ethics rules | About 1 hour for the dry run | Review the commit before it is made, then upload the plan to OSF as an embargoed registration (about 30 min) |

After this commit no frozen choice may change. Anything changed later is labelled exploratory and reported next to the frozen result.

## Stage 2: novelty finished and committed (Dec 23 to 25)

| # | Task | Machine time | Your time |
|---|---|---|---|
| 10 | Label Cornell's 100 development novelty items, which include the boundary set from story clusters | None | About 1.7 hours, on Dec 23 or 24 |
| 11 | Finish novelty on Cornell: choose the encoder (MiniLM or mpnet) on the development labels; generate the paraphrase set with Qwen2.5 at 3 billion parameters; set both thresholds together on the boundary set, keeping at least 90 percent of paraphrases on the "not new" side; the number rule, the new-name labeller and the corroborated version | About 1 hour for the paraphrases | None |
| 12 | Commit the novelty code on Dec 25, before it meets any test label or scores any held-out rewrite | Minutes | Review the commit |
| 13 | Overnight generation, one job at a time: the Qwen3 realistic modes on the 200 study columns (about 11 hours), then Gemma 3 in the drafting conditions, partial adoption and two polish strengths (about 9 hours; cut to 120 columns if it is behind on Dec 24) | About 20 hours over the nights of Dec 22 to 24 | Keep the Mac plugged in |

## Stage 3: tests on pre-2022 material (Dec 25 to 27)

No post-2022 held-out text is read in this stage.

| # | Task | Machine time | Your time |
|---|---|---|---|
| 14 | Label the test sets: B1's pre-2022 arm (100 items, 20 of them student quotes) and rewrite arm (40 items), 60 claim-survival pairs with the origin of added statements, 60 corroboration items, 30 columns for page text, 120 local-reference sentences, and a consistency relabel of 40 items | None | About 7 hours |
| 15 | Study 1's benchmark against the baselines (including AlignScore and SummaC) and the local judges, on the two arms; the discriminant tests; C1 to C4 on the held-out rewrites of the primary model | About 2 hours | Read the results |
| 16 | Qwen3 at 8 billion parameters on the 150 held-out columns (drafting conditions and partial adoption) and the second prompt wording and seed on 40 columns. If this slips, the 8-billion run moves to after the held-out run | About 12 hours | None |
| 17 | The frontier anchor (exploratory): 20 author-written prompts, each with search on and off, giving 40 columns scored locally | Minutes to score | Write or edit the prompts and run the API script with your key (about 1 hour) |
| 18 | Smallest effects, M and the rest of the simulation for novelty, with the planted realistic modes; the quote patterns and margin for T6; the polish calibration for T7 | 2 to 4 hours | None |
| 19 | If the UC Davis and Oregon news crawls are validated: entity extraction for both and their pre-2022 list-size check | About 1 hour each | Run and validate the crawls by Dec 27 |

## The second freeze and the run (Dec 27 to 29)

| # | Task | Machine time | Your time |
|---|---|---|---|
| 20 | Second freeze: the novelty results on B1's first two arms, every rule that depends on the gate written for both branches, novelty's smallest effect, M and simulation, the T6 and T7 settings, the calibrated shares and the final pool; a second dry run on pre-2022 held-out text; unfinished steps declared exploratory | About 1 hour for the dry run | Review the commit and upload the second OSF registration |
| 21 | Start the one run of the frozen code on the held-out pool. It first draws the 100 items of B1's post-2022 arm and pauses before any aggregate is computed, logging the pause | Minutes | None |
| 22 | Label the 100 post-2022 items and commit the file with a checksum | None | About 1.7 hours, Dec 27 or 28 |
| 23 | Resume the run: lists, scores, gates on the committed labels, designs, tests and equivalence tests. If it crashes, only fixes that do not depend on any output are allowed, each logged before the restart | 2 to 3 hours | Read the results |

Writing runs from Dec 30 to Jan 3, with the title chosen by Dec 30 and the exploratory analyses only if time allows. The paper is anonymized and submitted on Jan 4.

## Your part, in one list

- Dec 21 to 22: start the UC Davis and Oregon news crawls; keep the Mac plugged in overnight.
- By Dec 27: check the HTTP status of about 50 missing legacy URLs from Penn and Dartmouth, which reads no page text.
- Dec 23: review the first freeze commit and upload the OSF registration; begin the development labels (about 1.7 hours by Dec 24).
- Dec 25: review the novelty commit.
- Dec 25 to 27: the test labels (about 7 hours); the frontier prompts and API run (about 1 hour); validate the two news crawls. If a second labeller can be found, about 3 hours of their time on the development and pre-2022 items.
- Dec 27: review the second freeze commit and upload the second registration.
- Dec 27 to 28: label the 100 post-2022 items during the run's pause (about 1.7 hours).
- Any time: the replies to your permission requests to the Daily Pennsylvanian and The Dartmouth. If either declines, its text is deleted and it leaves the study.

## Commands

Entity extraction, already done for the three held-out campuses. Rerun it to top up a cache after a snapshot change:

```bash
caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/extract_entities.py dartmouth upenn utaustin
```

Study 2 rewrites for the four study campuses only (the script's `--campus` option keeps UC San Diego out):

```bash
caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/rewrite_columns.py run --model 4b --campus cornell dartmouth upenn utaustin
```

Study 2's realistic modes, one job at a time and in this order. Add `--dry-run` to any of them to count the calls and build the prompts without loading a model. Before the name lists exist, the first job can run its other modes with `--modes partial polish_light polish polish_persuasive polish_concise`:

```bash
caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/rewrite_columns.py run --model 4b --set realistic
caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/rewrite_columns.py run --model 4b --set robustness
caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/rewrite_columns.py run --model gemma --set realistic   # fallback: --per-campus 30
caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/rewrite_columns.py run --model 8b --set realistic
```

The caches, rewrites and logs are written to `data/derived/09_collapse_wild/`, which Git ignores. Article text stays on the local machine, and the models load offline.
