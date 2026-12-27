# Historical plan for Retrieval-Augmented Drafting

> This is a December 25 pilot plan for the study then called Study Q. The later 300-column experiment was completed; start with its [current overview](../../studies/retrieval_augmented_drafting/README.md) and [provenance](../../studies/retrieval_augmented_drafting/provenance.md). The plans and claims below describe the earlier state of the work.

*December 25, 2026. Study Q is the exploratory addition to Study 2 of proposal 09 that the author chose today. Every result below comes from saved pre-2022 drafts and is exploratory. This plan changes no frozen file or test, and it needs the author's approval before any drafting.*

> **Update recorded later on December 25.** The author approved a smaller study: the 150 core columns with arms A, C and D (1,350 drafts), then 60 other columns only if time allowed. Test 1 asked that the count in C stay above 95% of A instead of the "gap" test, and tests 3 and 4 were descriptive. [`study_q_rules.md`](study_q_rules.md) records the later frozen rules. The proposed numbers in this historical update are not the final completed sample.

## 1. Decision

**Question.** When a model drafts a column from a writer's notes, does adding retrieved local articles make the draft look as local as a human column while it keeps less of what the writer supplied?

**Contribution in one sentence.** Retrieval brings the average amount of local detail in AI drafts up to the human level while the drafts keep less of the writer's own, so an average count of local detail cannot show that loss.

**What changes.** Lead with the gap between the count and the writer's own detail, not with "retrieval pushes out the writer". The saved drafts support the first and do not show the second.

**What to run first.** One study of 210 new columns with three kinds of draft, about 18 GPU-hours, after proposal 09's held-out run. No pilot is needed, because the saved drafts already did that job. No new human labels are needed.

![Local names per word return to the human level with retrieved passages, while the share of the writer's own names falls to 73 percent](images/count-and-own.svg)

## 2. Evidence

**Terms.** *Local names* are campus and town names on proposal 09's list. The *count* is its frozen measure, distinct local names per word. The writer's *own names* are those in the notes that appear in none of the passages. *Core columns* have at least two own names.

### What the saved drafts show

150 columns from Dartmouth, Penn and UT Austin, three models weighted equally, 95% intervals.

| | Notes only | With five passages |
|---|---:|---:|
| Count, compared with the human column | 92% (88 to 97) | **101% (95 to 110)** |
| Writer's own names kept | 80% (77 to 84) | **73% (69 to 77)** |

- **The measure works.** A lightly polished copy of a column keeps 99% of the same names.
- **It is not only names.** With a repaired scorer, whole statements from the notes fall by 5.0 points (2.9 to 7.3). My earlier figure, 3.4, used a scorer that missed about a quarter of statements that were present word for word. Qwen3 4B still shows no statement loss (+0.2).
- **It holds without Dartmouth and Penn.** At UT Austin and Cornell the count is 103% of human and own names fall 7.7 points (4.9 to 10.9).

### Two different things happen at once

| Columns | Count with passages, against notes only | Own names kept |
|---|---:|---:|
| Two or more own names (60) | no change: 1.00 (0.96 to 1.05) | -7.2 points |
| One own name (34) | 1.17 (1.05 to 1.33) | -6.9 points |
| None (56) | 3.8 (2.3 to 8.8), from a very small base | none to lose |

Retrieval adds a little local detail to every kind of column. The writers who brought their own lose some of it. As a result, columns become more alike: for each extra local name per 1,000 words in the human column, the draft had 0.91 extra from notes alone and 0.82 with passages (change -0.09, -0.14 to -0.04). This is the link to ACL's homogenization theme.

### What is not established

- **The cause.** Any longer prompt might do the same. Ordinary words in the notes also fall by 4.4 points, and drafts that borrow more do not lose more.
- **A swap inside each draft.** When a draft lost own names, its total stayed level or rose only 29% of the time. The loss is hidden in the *average*, not in every draft.
- **One uniform result.** The count's rise comes mostly from Gemma. For Qwen3 8B the count is flat (0.99) while own names fall 9 points, which is the cleanest case.
- **Lost knowledge.** Names and statements were lost. Nobody has checked whether readers would miss them.

### Closest papers

| Paper | What it found | What stays open |
|---|---|---|
| [Wright et al., What and Whose Knowledge?](https://arxiv.org/abs/2510.04226) (October 2025) | Retrieval can make model answers more diverse | Whether that comes with a loss of the user's own content. **This is the paper to answer** |
| [Laban et al., DELEGATE-52](https://arxiv.org/abs/2604.15597) (April 2026) | Related but irrelevant files worsen long document editing, mostly after many steps | Drafting from notes, and whether a count hides the loss. **Must be cited; earlier plans missed it** |
| [Belém et al.](https://arxiv.org/abs/2410.13961) (October 2024) | Summaries cover less as documents are added | There the target grows too. Here it is fixed and belongs to the user |
| [Chen et al.](https://arxiv.org/abs/2310.12150) (October 2023) | Compares long answers written with relevant, random or no documents | What happens to a user's facts |
| [Li et al.](https://arxiv.org/abs/2604.22193) (April 2026) | Models choose between user and document when they conflict | Facts that do not conflict, in full drafts |

I found no paper that already shows the gap between the count and the writer's own detail. The search was not exhaustive, and none of these papers was read in full. Do not claim to be first to show that context causes omissions, or that related text distracts more than unrelated text.

## 3. Revised study

**Columns.** 210 new pre-2022 columns, half from UT Austin and half from Cornell, chosen before drafting: **150 core columns** and **60 others**. Averages over all columns weight the two groups by their true shares at each paper. These two papers have no permission request pending. Cornell is the development campus, so call these *new* columns, not held out, and show UT Austin separately.

**Drafts.** Each column is drafted three ways by each of the three models, 1,890 drafts in all.

| Arm | Input | What it is for |
|---|---|---|
| A | Notes only | Baseline |
| C | Notes and five related passages, chosen as before | The effect |
| D | Notes and five passages on other subjects from the same paper | Is it related text, or any added text? |

D matches C in words, number of local names, desk, and recent against older passages. Both use one neutral sentence: "These passages are from earlier articles in the paper. Use them where they are useful." The current prompt says "a search on the topic found these passages", which would be false for D. An own name must be absent from both C's and D's passages.

**Tests, to fix before the first draft.** Resample whole columns and weight the models equally. The pooled result decides. Name a single model only if it passes alone.

| Test | Passes when | Chance of passing if the saved result is real |
|---|---|---:|
| **1. The gap (main), core columns** | Own names fall from A to C, **and** the count in C is higher than it would be if the lost names had not been replaced. Both 95% intervals exclude zero | over 99%; 65% if both effects are half as large |
| **2. The cause, core columns** | See below. Read only if test 1 passes | detects a 3.1-point difference |
| **3. Human level, all columns** | The 90% interval for C against human lies within 90% to 110% | 87% |
| **4. Leveling, all columns** | The draft-to-human slope is lower in C than in A | over 99%; 61% at half size |

In the saved core columns, the count would have been 0.93 of notes-only if nothing had replaced the lost names. It was 1.00, a gap of 0.07 (0.03 to 0.12).

**Reading test 2.**

| Own names, C against D | What the paper can say |
|---|---|
| C lower, interval below zero | Related articles cost the writer more than other text of the same length |
| Within 4 points of each other | Any added text does this. Drop "retrieval displaces" |
| Unclear | The gap is confirmed and the cause is open |

If C and D are truly equal, the study would show it 95% of the time.

**Secondary, with no extra drafts.** Whole statements with the repaired scorer; ordinary capitalized words; and note words that the passages share against words only the writer had. The last one takes the best idea from the crowding-out study. In the saved drafts shared words rose 2.0 points and the writer's fell 4.4, but shared words have two chances to be used, so it cannot prove crowding out.

**Go, switch or stop**

| Result | Decision |
|---|---|
| Test 1 passes and C is lower than D | Lead the paper with this study |
| Test 1 passes, any other cause result | Lead with it only if the novelty measure fails its test. Claim the gap, not the cause |
| Own names do not fall | Submit proposal 09 as planned and report the failure to repeat |
| Own names fall but the count falls too | Report the loss. Drop "hidden" |
| The run is blocked | Report the saved drafts as exploratory, in one table |

**If nothing new is run,** the paper can still say: *in 150 saved columns, drafts with five retrieved passages had about as many local names per word as the human originals, but kept 73% of the writer's own local names.* It must add that the comparison was chosen after seeing results.

**Why this helps proposal 09.** The task log now says the novelty measure will probably fail its test. Study Q does not use that measure. It also limits what Study 3 can say: a steady count of local names after ChatGPT would not show that writers' own local knowledge was safe.

## 4. Execution

| Work | GPU-hours | Human time |
|---|---:|---|
| **Essential.** Code, column choice, passages and tests on invented text | 0 | Approve the design |
| **Essential.** 1,890 drafts | 18 (about 43 if the Mac stalls as it did on December 23) | Keep the Mac plugged in, open and awake |
| **Essential.** Names, counts and slopes | 0, a few minutes | none |
| **Secondary.** Repaired statement scorer | about 0.75, estimated from today's run | none |
| **Optional, only after the above.** Tell the model to keep every point in the notes (core columns) | about 4.5 | none |

| When | Work |
|---|---|
| December 25 to 26 | Proposal 09 comes first on the GPU. Q's code is written and tested on the CPU |
| December 26, evening | Fix Q's tests at the second freeze and declare it exploratory |
| December 27, about 18:00 | Start Q once the held-out run is done |
| December 28 to 29 | Drafting. Expected end December 28 at midday, or December 29 at worst |
| December 31 | Read the tests once and choose the paper's lead |

Run in blocks of about 30 columns with every arm and model in each block, so that a stopped run stays balanced. Do not look at results between blocks. If time runs short, cut later blocks first, keeping at least 100 core columns. Never cut C or D.

**What could go wrong**
- **Proposal 09 is late.** The novelty commit was due at 14:00 today and was not in Git at about 15:15.
- **The Mac.** It was on battery at 60% when checked. It must be plugged in with the lid open before December 28.
- **Jobs can collide.** The existing guards do not see scripts under `plan/`. Q needs a lock that every GPU job checks.
- **Freeze log.** `scripts/09_collapse_wild/rewrite_columns.py` differs from the first freeze and the log does not say so. Q should import it and never edit it.

## 5. Verification

Run from the repository root. Each script takes under a minute on the CPU and prints totals only. Run `masking.py` first.

```sh
P="uv run --frozen --group collapse-wild python plan/study_optimization/checks"
$P/masking.py          # loss by place in the notes, draft length, how often a loss is hidden
$P/headline.py         # the main table, UT Austin and Cornell, and the polish control
$P/merge.py            # results by number of own names, and sample sizes
$P/leveling.py         # evenness across columns, with a same-prompt control
$P/leveling_power.py   # why evenness was replaced by the slope
$P/final_power.py      # chance that each test passes
$P/selective.py        # shared words against the writer's own
```

Outputs are in [`results/`](results/). `power.py`, `swap.py`, `design.py` and `figure.py` hold supporting checks. The statement check is `plan/claude/crowding_out/checks/rescore.py` (about 9 minutes a model on the GPU).

**What changed the recommendation**

| Finding or objection | Effect |
|---|---|
| Validity: the evidence fits "any added text" as well as "local text displaces" | The main claim no longer depends on the cause |
| Most losses are not hidden inside a single draft | "Hidden" now refers to the average |
| The count rises mostly in columns with no own names, found by me and by the reviewer separately | Two groups of columns, and test 1 uses core columns only |
| An evenness score fell by exactly what adding the same names to every draft would cause (0.595 against 0.597) | Replaced by the slope, which that cannot change |
| Originality: DELEGATE-52 already shows distraction in editing | Narrower claims and a new citation |
| Feasibility: 240 columns fit, 300 leave little room | 210 columns |

**Against the 150-column version in the task log.** That design uses only columns with two or more own names. It answers the cause question just as well, and it is the core of this one. Without the other 60 columns (about 5 hours), it cannot test the human-level or leveling results.

**Reviewers.** Three worked from the same brief, with my recommendation withheld. The validity reviewer rescored after the redesign: soundness was 2 of 5 for the first evidence, 3.5 for the revised design and 4 with their three fixes, all adopted. The originality reviewer gave 2.5 now, 3 if related text proves worse than unrelated, and 3.5 to 4 with a selective loss as well. They scored the earlier framing and have not seen the leveling result.

**Chosen after seeing results:** the five-passage comparison, the core group, the slope and the shared-word comparison. Only the new columns can confirm them.
