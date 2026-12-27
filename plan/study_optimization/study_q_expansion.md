# Historical expansion ideas for Retrieval-Augmented Drafting

> This proposal was written before the core result and uses the former name Study Q. It is not a record that the proposed extensions were completed. For the current result and open work, see the [study overview](../../studies/retrieval_augmented_drafting/README.md) and [work record](../../studies/retrieval_augmented_drafting/history/09_collapse_wild/09_analysis_tasks.md).

*Drafted December 26, 2026, about 4 pm, with 2,548 of 2,700 core drafts written and no result computed. Nothing here is approved or has been run. It changes no locked file, and it cannot change the main test.*

## The larger claim

Today the paper would say: *adding related articles makes a draft keep less of the writer's own local names, while the count of local names holds up.*

The expanded paper would say: **retrieval changes whose knowledge a draft carries, and the measures we normally use do not show it.** One drafting tool can make every draft look well informed while a group of writers ends up saying fewer different things. That is the ACL 2027 theme, homogenization and knowledge collapse in LLMs, whose call asks for metrics, mechanisms and mitigation.

Each part of the claim needs its own evidence. The core supplies the first row only.

| Part of the claim | Evidence | New drafts |
|---|---|---|
| Writers' own details are lost while the count holds | Study Q core | none |
| 1. It is not limited to small models or two student papers | Open study, below | yes, HAIC |
| 2. Usual measures miss it | Score the same drafts with the usual measures | none |
| 3. Groups of writers say fewer different things | Group test | yes, HAIC |
| 4. We know why | Related passages with their names removed | yes, HAIC |
| 5. It can be prevented | "Keep every point" (approved), then a draft-and-check method | 900 on the Mac; more on HAIC |

## 1. Open study on larger models

- **Text.** [CommonsWire](https://arxiv.org/abs/2612.05772) 0.3.0: 297,287 articles, 157,673 in English, nearly all CC BY, from 2001 to November 24, 2026. Global Voices alone has 101,583 in English. It includes articles newer than most models' training data, which answers "the model had already read it". License, credit lines and suitability must be checked before any download. No student newspaper text goes to HAIC.
- **Items.** 300 to 400 recent articles, one per writer, with at least two own details. The notes come from the same written rule as study Q, which uses no model. Passages come only from earlier articles.
- **Own details.** Names in the notes that appear in none of the passages, and whole statements by the scorer already in use. There are no campus lists here, so this is a second experiment and not a repeat of the first.
- **Models.** One family at three or more sizes, plus one model from another family, so that size and family can be told apart.
- **Test.** As in study Q: own details fall from A to C, and the total count holds. Then the change with model size.
- **Main risk.** Larger models may lose much less. In [DELEGATE-52](https://arxiv.org/abs/2604.15597), removing related but unneeded files improved four strong models by only 0.4 to 4% early on. That result would still be reported, and would limit the claim to smaller models.

## 2. Do the usual measures miss it?

Score the same drafts on (a) how much of the draft its sources support, (b) how much of the passages the draft uses, as in [Long2RAG](https://arxiv.org/abs/2410.23000), and (c) names per word. The claim holds only if these stay level or improve while own details fall. The new measure splits every detail in a draft by source: the writer, the passages, both, or neither. It would be released as a small tool.

This is the best value of the five: it needs no new drafts and turns a finding into something others can use. A completeness measure over the notes would catch the loss, so the paper must say that plainly.

## 3. Group test

Sets of about five writers on one subject. Arms: notes only; every writer gets the *same* five passages; each writer gets *different* passages. The outcome is the number of different details across the set, at equal length. The striking result would be drafts that each look as rich as before while the set holds less. [Doshi and Hauser (2024)](https://www.science.org/doi/10.1126/sciadv.adn5290) found the same shape for story ideas, so it must be cited, and what is new would be the cause (a shared source) and the writer's own facts.

## 4. Cause

Arm M: the same related passages with their names replaced by neutral descriptions. If own names recover, the passages' names were taking their place. If not, the related content is enough.

## 5. Prevention

Compare, with the same number of model calls: "keep every point"; a plain second revision; and **draft, check, repair**, where a small model lists the statements missing from the draft and the writer model restores them. The method counts only if it beats the plain revision without losing what the passages add.

## What is already known

- Related passages distract models more than random ones when answering questions ([Power of Noise](https://arxiv.org/abs/2401.14887), [The Distracting Effect](https://arxiv.org/abs/2505.06914), [reproduced in 2026](https://arxiv.org/abs/2607.03615)). "Related costs more than unrelated" is therefore an extension to drafting, not a new idea.
- Models lean on documents over users when the two conflict ([Li et al., 2026](https://arxiv.org/abs/2604.22193)). Study Q's details do not conflict with the passages.
- Tools already help writers control what enters a draft ([WriTrace, December 2026](https://arxiv.org/abs/2612.21949)).
- Vendor guides already say that support scores cannot see omissions. The new part would be measuring it for the writer's own facts.

Searches on December 26 found no paper that shows the writer's own facts falling while usual measures hold. Only abstracts were read for most papers, so this is not proof that none exists. Read the closest ones in full before claiming novelty.

## What fits before January 4

1. **Do:** part 2, and part 1 with arms A, C, D, K and M in the same run (which also covers part 4 and half of part 5).
2. **Only if part 1 works on its trial run:** part 3.
3. **Leave for later:** real writers, other languages, and drafts that re-enter the archive and are retrieved again.

Rules are written and tagged before any draft is scored. The paper states that parts 1 to 5 were planned before the core result was known and whether they were approved before or after it. If the trial run is not working by the night of December 27, or results are not scored by December 31, they stay out.
