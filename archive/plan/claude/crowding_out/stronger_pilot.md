# A stronger pilot for the crowding-out study

*December 25, 2026. A proposal that needs the author's approval. No drafting model has been run and no frozen file has changed. It would replace the pilot in [the current plan](../../crowding_out/crowding_out.md).*

## The question, sharpened

**If the passages only repeat facts that are already in the writer's notes, does the draft lose the writer's other facts?**

Passages like these add no information, so a careful assistant's draft should not change. Any loss is a distortion caused by what the sources repeat. That is a cleaner claim than "sources push out the writer's detail".

## The design

Take 48 Cornell columns that no earlier check has used, each with at least 18 note statements. Split the statements at random, in neighbouring groups of three, into **group 1**, **group 2** and a **held-back group**. The notes always hold groups 1 and 2, so every draft of a column starts from the same notes.

| Draft | The passages contain | What it is for |
|---|---|---|
| **R1** | Group 1, restated | Group 2 is the "other facts" |
| **R2** | Group 2, restated | Group 1 is the "other facts" |
| **New** | The held-back group, restated | Same column and topic, but new facts instead of repeats |
| **Unrelated** | Facts from a different column, restated | Same length, different topic |

The held-back group is the main improvement. Chance alone decides which facts are repeated and which are held back, so the two kinds of passage match in topic, style, author and closeness to the notes.

**Main result:** how much of the unrepeated facts survives in R1 and R2, minus how much of the same facts survives with unrelated passages.
**Second result:** the same comparison against the passages of new facts.
**Check that it worked:** the repeated facts should survive more often.

## What changes, and why

| Weakness in the current pilot | Change | Evidence |
|---|---|---|
| The scorer misses 23% of statements that are present word for word, so the pilot fails its own check | Compare each statement with single sentences as well as three-sentence blocks | Finds 99.7% in original columns and 99.3% in polished ones, with 2.0% false matches in a different column |
| Yes-or-no scoring is noisy | Main score: the share of each statement's distinctive words that reach the draft. The repaired scorer is the backup | The smallest loss it can reliably detect falls from 6.2 to 3.0 points |
| The control is off topic, so a loss could come from topic alone | Add the held-back group | By design |
| One weak dose, so a null result says little | State each repeated fact three times, in different words | If the strongest dose does nothing, stop |
| Any restatement is accepted if 70% are good overall | Check every restatement before drafting, and drop a fact from all drafts if none passes | By design |
| The prompt says the passages came from "a search on the topic", which is false for the control | Use one neutral sentence for every draft | Prompt text in `rewrite_columns.py` |
| Passages always sit after the notes | Put them first in half of the columns | By design |
| It reuses columns that helped suggest the idea | Use new columns | 1,652 Cornell columns are unused. In a random 200, 27% had 18 or more statements, so roughly 450 should qualify |

**Where the noise comes from.** Two drafts from the *same* prompt differ as much as two drafts from different prompts (28 points a statement in both cases). So the noise is the model's own randomness, and extra drafts of a column help about as much as extra columns.

**The word score has limits.** When I deleted 10.3% of statements on purpose, it fell 8.3 points, so it understates a loss by about a fifth. It also counts a faithful paraphrase as a partial loss. That is why the statement scorer stays in as a second measure. **No new human labels are needed.** The 20 columns already scheduled for proposal 09 can serve as an outside check.

## Decision rule, to fix before it runs

| Pilot result | Decision |
|---|---|
| The 90% interval is below zero, the loss is at least 1.5 points, and at least two of three models agree | **Go** |
| Not a go, and the interval rules out a loss of 3 points | **Stop.** Run study Q alone |
| Anything else | Add 24 columns once, then decide. If still unclear, stop |

If it is a go, the second result decides which paper to write:

| Unrepeated facts survive... | Meaning | Next study |
|---|---|---|
| less than with both unrelated and new-fact passages | Repetition itself does the damage | Crowding out leads |
| less than with unrelated passages only | Related sources cost the writer facts even when they add nothing | One study joined with Q |

**How often the rule decides correctly.** I replayed the design on real saved drafts, so the noise is measured, not assumed.

| True change in points | Go | Stop | Unclear |
|---:|---:|---:|---:|
| 0 | 5% | 86% | 9% |
| -2 | 58% | 23% | 19% |
| -3 | 87% | 5% | 8% |
| -4 | 98% | 1% | 2% |

For comparison, five real passages lowered this word score by 4.5 points in the saved drafts. The current pilot's size rule says go 50% of the time at a true loss of 3 points and 9% of the time at zero. Its points are statements, not words, so the two are similar but not the same unit.

## Cost and order of work

| Step | Time | What stops it |
|---|---|---|
| 1. Build and test the code on invented text | no GPU | A planted loss is not recovered |
| 2. Restate the facts and check each one | about 45 minutes to 1 hour of GPU time | Fewer than 40 columns keep at least 5 checked facts in each group |
| 3. Draft 5 columns with one model, and check only length, format and that repeated facts rise | about 12 minutes | Broken or cut-off drafts |
| 4. Draft the rest: 576 drafts in all | at most 5.8 GPU-hours | none |
| 5. Score, then read the result once | about 20 minutes | A measurement check fails |

Ask for a column about twice as long as the notes, as in the saved drafts. The notes are shorter here, so the drafts should be shorter too, and step 4 may take less time.

The GPU goes to proposal 09 first. This uses Cornell text only, so the Dartmouth and Penn replies do not affect it.

## What this pilot still cannot show

- That the effect occurs in ordinary use. Here every passage repeats the notes, three times over. Real search overlaps much less. The full study needs a single-repeat version and real retrieved passages.
- That it holds for larger models or other kinds of writing.
- That the lost facts mattered to the writer. That would need human readers, so the paper should not claim it.

## Evidence

Scripts are in [`checks/`](checks/) and outputs in [`results/`](results/): `scorer_audit`, `noise`, `planted`, `design_power` and `pool`. All use saved pre-2022 text and print totals only. Run them from the repository root, `noise.py` before `design_power.py`:

```sh
uv run --frozen --group collapse-wild python plan/claude/crowding_out/checks/noise.py
```
