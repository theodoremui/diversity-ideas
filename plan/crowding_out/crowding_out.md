# Do repeated facts crowd out the ones only the writer has?

*Study brief, December 25, 2026, revised the same day. Exploratory and separate from proposal 09. No frozen file or fixed test changes. Nothing below has been run on a model yet.*

> **What changed in the revision.** The first version could not have produced a result: its scorer was reported to miss about a quarter of statements that a text contains word for word. Its control passages were also about a different topic, so it could not tell repetition from relatedness. The scorer and the control are both replaced below.

## Recommendation

**Keep this as the follow-up to study Q, not the next study.** The pilot asks one question: when retrieved passages repeat some of a writer's notes, do the writer's *other* notes survive less often in the AI draft?

- **Why it might be true.** In saved drafts, words that the passages also contained were kept 6 points more often than words only the writer had, compared with drafts made without passages.
- **Why it might not.** That result is about single words. The check on whole statements used the faulty scorer, so it says little either way.
- **What it would add.** Adding text pushes text out, which is no surprise. Showing that repeating some facts costs a writer the others would be a finding about *what* gets lost.
- **What can be done early.** Testing the scorer needs no new drafts, and study Q's statement check needs a working scorer too.

## Question and contribution

A student's notes say the campus clinic cut its hours, which the paper already reported, and that her roommate waited 23 days, which only she knows. A model drafts her column with old clinic articles in view. Does repeating the first fact lower the chance that the second reaches the draft?

**The claim we could defend:** *when sources repeat part of what a writer supplies, a model's draft keeps less of the rest, even with the same notes, prompt and length of sources.* This matters to anyone building tools that search an archive while drafting. A larger claim about writing in general would need other kinds of text and larger models.

### Closest work

Searched December 25, 2026, through search results and excerpts only, because page fetching is turned off here. Read the first four in full before writing the paper.

| Work | What it found | What stays open |
|---|---|---|
| [Whose Facts Win?](https://aclanthology.org/2026.acl-long.1357/) (ACL 2026) | Repeating information can reverse which source a model prefers | Sources there *conflict*. Ours do not |
| [Retriever redundancy and diversity](https://arxiv.org/abs/2608.13956) (August 2026) | Duplicate passages barely change short answers. The authors say crowding out makes sense for long answers but fails for short ones | Whether it happens in long drafts, and to the user's own facts |
| [More Agents, More Echo](https://arxiv.org/abs/2612.24280) (December 2026, contemporaneous) | Facts every agent holds outweigh facts only one holds | Groups of agents, not one draft |
| [RAG Collapse](https://arxiv.org/abs/2608.22118) (August 2026) and a [workshop follow-up](https://aclanthology.org/2026.groundlm-1.45.pdf) | Answers converge when models retrieve their own writing | What happens to a user's facts |
| [What Matters to an LLM?](https://arxiv.org/abs/2602.00459) (February 2026) and [Trienes et al.](https://aclanthology.org/2025.findings-acl.1204.pdf) (Findings of ACL 2025) | Shorter summaries show which content models treat as important. The first notes that how often something was mentioned predicted selection in older systems | Whether repeating one fact costs *another* its place |
| [Hidden profiles meta-analysis](https://pubmed.ncbi.nlm.nih.gov/21896790/) (2012) | Human groups mention shared information far more than unique information | Whether a drafting model does the same |

**Two consequences.**

- **Drop the multi-round study.** I suggested it earlier as the biggest gain in novelty. RAG Collapse and its follow-up already cover the main idea.
- **Watch for contrary evidence.** One excerpt of More Agents, More Echo says single agents mention hidden facts *more* often than shared ones (61% against 49%). A second search did not confirm those figures. If they hold, a single model may not favor repeated facts, and the pilot could fail.

## Evidence so far

All from saved drafts of 150 pre-2022 held-out columns by three models, comparing five passages with none. I chose this split after seeing study Q's result.

| Change, in points (95% interval) | Estimate |
|---|---:|
| Words only the writer had | -4.4 (-5.6 to -3.2) |
| Words also in the three recent passages | +1.8 (-0.4 to +3.9) |
| Gap between them | +6.2 (+4.0 to +8.4) |
| Gap for words in passages the model was *not* shown | +1.4 (-1.3 to +4.2) |
| Whole statements close to a passage, against those far from one (old scorer, unreliable) | +0.2 (-5.4 to +5.9) |

- The gap appears in all three models and at Cornell. For all passage words together, matching on how common each word is gives +6.4 (4.5 to 8.0).
- **The main rival is simple.** The model sees a shared word twice, so it has two chances to use it. That would raise survival of repeated facts without harming the others. The pilot separates the two.
- Rarer words and names were not lost faster, so do not claim that rare knowledge goes first.

## The experiment

![Four kinds of draft share the same notes. Passages restate held-back facts, group 1, group 2 or another column.](images/design.svg)

1. Take each column's note statements three neighbours at a time and deal them at random into three groups, so every group covers the whole column.
2. **Hold group 0 back.** No draft in any arm is given it as a note. Groups 1 and 2 are the writer's notes in every arm.
3. A small model that writes no drafts restates every statement in new words. The restatements become "passages from earlier articles".
4. Draft each column four times, changing only the passages: group 0 (the main control), group 1, group 2, or another column.
5. A scorer checks each note against each draft.

**Main result.** The share of notes kept when only the *other* group is repeated, minus the share kept when the passages restate the held-back group. Every note plays both roles. Whole columns are resampled for the interval.

### Why this control is fairer

The held-back facts come from the same column and were picked by chance. So the main control and the repeated passages differ in one planned way: whether they repeat notes the writer supplied.

| On the 49 Cornell columns, before restating | Repeated notes | Held-back control | Unrelated control |
|---|---:|---:|---:|
| Closeness to the notes they do not repeat (word overlap) | 0.074 | 0.071 | 0.002 |
| Mean length in words | 114 | 115 | 113 |

**One difference remains.** The control brings in *new* facts, and those can also take up space in a draft. That works against finding crowding out, so a loss would be more convincing and a null less so. The comparison with unrelated passages helps to read a null.

**The price.** A third of the notes is no longer tested. The drafts are also a third shorter, about 545 words, so that the notes fill the same share of a draft as in Study 2.

### The new scorer

The old scorer showed an entailment model two three-sentence windows of the draft. For the original columns those windows contained the statement 99.7% of the time, but the model often missed it among the other sentences. *Correction, later on December 25:* another session showed that the same model finds 99.7% of statements in the original columns when it is also shown single sentences, with 2% false matches ([audit](../claude/crowding_out/results/scorer_audit.txt)). That cheaper repair should be compared with the new scorer on the author's 60 labels before choosing.

The new one shows Qwen3 8B the whole draft and asks whether it states the note, yes or no. Word-for-word copies count without asking. **It has not been run yet**, so it must pass the tests below before any draft is written.

| Rival explanation | How it is handled |
|---|---|
| Passages on the same topic distract | The main control is equally close to the topic |
| Longer prompt | All passages have about the same length |
| Machine-written style | All passages are restated by the same model |
| Position in the notes | Neighbours are dealt at random |
| Repeated facts simply get a second chance | The main result looks only at notes that were *not* repeated |
| The scorer favors its own model's drafts | Qwen3 8B also writes a third of the drafts, but each comparison is within one model |

### Rules, fixed before the pilot runs

**Before drafting.** The script writes no draft until all of these pass.

| Check | Must be |
|---|---:|
| Statements found in their own original column (word-for-word rule off) | at least 95% |
| Statements found in the lightly polished column (word-for-word rule off) | at least 90% |
| Statements "found" in their column after being cut from it | at most 20% |
| Statements "found" in a different column | at most 5% |
| **Agreement with the author**, on 60 statements in saved drafts: found when the author found it, and not found when the author did not | at least 80% each |
| Restatements that still state the original fact | at least 70% |
| Notes already stated by the other group's or the held-back passages (left out of the main result) | at most 20% |

The author's labels matter most, because only they test *reworded* facts. If the scorer fails, change it and label new statements. Do not lower a bar. With 60 labels, each agreement figure is good to roughly 10 to 15 points either side.

**After drafting.** At most 5% of notes may be "found" in a draft of another column, and every column must have every arm in every model. The script shows no result otherwise.

**Decision.**

| Pilot result | Next step |
|---|---|
| Repeated notes clearly survive more often, main result is -3 points or lower, the comparison with unrelated passages is also negative, and at least two models are negative | Run the full study |
| Main result is zero or positive | Drop crowding out |
| Repeated notes do not clearly survive more often | The test did not work as built |
| Anything between | Too small or uneven to justify the full study |

**The pilot cannot prove the effect, and it can miss a real one.** Its interval will be about 5 points either side. The first version quoted a 67% chance of "go" for a true 4-point loss, which counted only the size rule. Counting every rule, it is about **26% to 59%**, if repeating a note raises that note's own survival by 4 to 8 points. If there is no effect, "go" comes up at most 9% of the time. These figures rest on the old scorer's data, so redo them after the new scorer passes.

## Full study, if the pilot passes

- **Design.** 200 new pre-2022 columns, 100 each from UT Austin and Cornell, with three models and six arms: notes only, held-back control, unrelated control, group 1, group 2, and group 1 with an instruction to keep every note. For the last arm, only group 2 tests the main effect.
- **Cost.** About 24 to 35 GPU-hours, depending on how far shorter drafts save time. The interval should be about 2.4 points either side, with 80% power for a 3.4-point effect.
- **Claim.** The notes that were not repeated must survive less often than under *both* controls, with each 95% interval below zero.
- **Human check.** Label more statement and draft pairs, across all three models. A second reader should label part of them.
- **Broader test.** Repeat a smaller version on openly licensed news, such as [Global Voices](https://globalvoices.org/about/global-voices-attribution-policy/), with a larger open-weight model. The design needs no campus name lists. The author would download the text.

| Full-study outcome | What the paper can say |
|---|---|
| Below both controls | Repeated facts crowd out the writer's own |
| Below the unrelated control only | On-topic sources do the damage, repeated or not. This supports study Q |
| No loss | The word-level pattern was a second-chance effect. Report it as a caution, not a lead |

## Two additions that could make it more novel

*Added December 25, 2026. They change nothing in the pilot, and neither is worth running unless the pilot passes. Their costs, precision and percentages were worked out for the first version, with two halves and longer drafts, so redo them first. "Half 1" is now group 1, and "control" is the held-back control.*

### 1. Is it only a matter of space? (recommended)

**The objection.** A draft has a word limit, so something has to go.

**What we already know.** The notes average 357 words, about 49% of the requested length, and never exceed 80% of it. The drafts already have room for every note. Space alone is therefore an unlikely cause, but reviewers will want it tested.

**The test.** Repeat the control and half 1 arms while asking for a column 1.5 times as long. First confirm that these drafts are at least 25% longer. If not, the test does not count.

| Result with longer drafts | Meaning |
|---|---|
| The loss remains | The model favors what sources repeat even when everything fits. This is the more interesting result |
| The loss disappears | Space was the cause. The practical fix is to ask for longer drafts |
| Unclear | Report both estimates and leave the cause open |

**Cost and precision.** About 18 GPU-hours, assuming time grows with length. With one half arm, there is about 90% power to see a 4-point loss in the longer drafts, and 68% to show that a 4-point loss has vanished.

### 2. Frame it as a cost of good search (framing now, extra arm optional)

**The claim.** *The more closely search results match a writer's notes, the less of the rest reaches the draft.* That runs against the usual assumption that better matches only help. The planned arms already compare 0% of the notes restated with 50%, so this framing needs no extra compute.

**The extra arm.** Restating 25% of the notes, topped up with control passages to keep the length equal, would show whether the loss grows step by step. It costs about 6 GPU-hours but is **too weak to be a main test**. If the loss is 2 points at 25% and 4 points at 50%, 200 columns would detect that step only about 25% of the time. Run it only if the pilot shows a much larger loss.

**A limit to state plainly.** Real search rarely restated the notes. In the saved drafts, only about 6% of the notes' content words also appeared in the five passages. The effect would matter most for tools that find close matches, so do not claim it is common until real search results show it.

### What the search found

I looked for both ideas on December 25. I found no test of whether better-matching passages cost a user their own facts. I also found no study of repetition that varied the length of the draft. The nearest work is on [length alone hurting accuracy](https://aclanthology.org/2025.findings-emnlp.1264/) and on the summary-length studies in the table above. These were excerpts, not full papers.

### Order if time is short

1. The six arms of the full study (about 35 GPU-hours).
2. The longer-draft test (about 18).
3. The 25% arm (about 6), only after a large pilot effect.

Items 1 and 2 total about 53 GPU-hours. That fits before January 1 only if the held-out run is postponed.

## Cost and dependencies

| Step | Compute | Author |
|---|---|---|
| Restate 733 statements | about 15 minutes | none |
| Test the scorer | not yet measured | about an hour: 60 statements in 12 drafts |
| Write 588 drafts (49 columns, four arms, three models) | about 4 hours, 5.8 at most | none |
| Score and check | not yet measured | none |
| Full study | about 24 to 35 hours | 2 to 4 hours of labels |

One of the 50 saved Cornell columns has too few statements and is left out.

- **Approval.** The December 24 plan allows no new comparison design, so the author must approve this before it runs.
- **GPU.** Proposal 09's runs come first, then study Q if approved.
- **Permission.** The pilot uses Cornell only, so replies from Dartmouth and Penn do not affect it.

## My scores

If the full study works, I would expect originality 3.5, significance 3.5 to 4 and soundness 3.5. That is slightly lower than I said earlier, because the multi-round idea is taken and the redundancy paper names the question. The longer-draft test could move originality toward 4 if the loss remains when there is plenty of room. These are one reviewer's judgments and assume success.

## Running it

```sh
P="uv run --frozen --group collapse-wild python plan/crowding_out/pilot.py"
$P plan                      # counts, balance of the control and time, no model
caffeinate -i $P restate
caffeinate -i $P calibrate   # test the scorer
$P label                     # the author judges 60 statements, no model
$P check                     # must say "Ready to draft"
caffeinate -i $P draft       # safe to stop and restart
caffeinate -i $P score       # safe to stop and restart
$P check                     # checks only
$P analyze                   # result, only if every check passes
```

The script covers the pilot only. The full study and the additions still need code for new columns, longer drafts and the 25% arm.

**What has been tested.** Twenty [offline tests](test_pilot.py) on invented columns pass. A planted effect is recovered, and no effect gives no "go". A loss caused only by on-topic passages is *not* called crowding out. A bad scorer, missing labels or labels that disagree stop the pilot before drafting. The scorer's code gives the same answers with and without its speed shortcut on a tiny random model. The `plan` step ran on the real Cornell columns. **No real model has been loaded**, so whether the new scorer is good enough is still unknown.

**Safety.** Text stays on this machine. Outputs go to `data/derived/crowding_out/`, which Git ignores. The script imports proposal 09's saved prompts and changes none of its files. It refuses to start while another project GPU job runs, but proposal 09's scripts do not check for this one, so do not start them during the pilot.

**Evidence scripts and outputs:** [word split](checks/word_split.txt), [matched on word frequency](checks/word_split_matched.txt), [whole statements](checks/statement_split.txt), [power of the first version](checks/power.txt), [power of this version, with every rule counted](checks/power_revised.txt), [power and note length for the additions](checks/power_upgrades.txt). Each `.txt` sits beside the script that made it.
