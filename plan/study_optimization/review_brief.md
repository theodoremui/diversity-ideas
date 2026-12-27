# Historical pilot brief for reviewers

> This brief predates the completed [Retrieval-Augmented Drafting](../../studies/retrieval_augmented_drafting/README.md) experiment, formerly Study Q. Its estimates are from the pilot, and its proposed test is not the completed 300-column study. See the [current results and provenance](../../studies/retrieval_augmented_drafting/provenance.md).

**Study.** A small local language model drafts a student opinion column from a writer's notes. Does adding retrieved articles from the same newspaper make the draft keep less of the writer's own local detail, while the total amount of local detail in the draft stays level or rises?

**Where it sat.** An exploratory addition to Study 2 of the [earlier proposal](../../studies/retrieval_augmented_drafting/history/09_collapse_wild/09_proposal.md), alongside its [experiments](../../studies/retrieval_augmented_drafting/history/09_collapse_wild/09_experiments.md) and [work record](../../studies/retrieval_augmented_drafting/history/09_collapse_wild/09_analysis_tasks.md). The proposed submission was ACL Rolling Review, January 4, 2027. The task log then said the novelty measure was more likely than not to fail its validation gate.

**Saved evidence (all from text before 2022).** 150 held-out columns (Dartmouth, Penn, UT Austin) by three models (Qwen3 4B, Qwen3 8B, Gemma 3 4B), plus 50 Cornell columns by two models. Arm A is notes only. Arm B adds three passages from the previous 24 months. Arm C adds two older passages to B. Notes are sentences copied by rule from the real column. An own name is a listed local name in the notes or headline that appears in none of the five passages.

- Own names kept: 82% in A, 75% in C. C minus A is -7.2 points (95% interval -10.2 to -4.5). B minus A is -0.9 (-4.1 to 2.2). Cornell, C minus A: -11.3 (-19.4 to -4.2).
- By model, C minus A: 4B -6.0 (-12.9 to 0.0), 8B -9.2 (-13.4 to -4.8), Gemma -6.3 (-12.4 to -1.0).
- All local names, C against A: +13% (6 to 21), mostly Gemma (+31%); 8B 0%, 4B +5% (-5 to 15).
- Distinctive words of the notes kept, C minus A: about -4.4 points (-5.6 to -3.2); B minus A about -2.4.
- 40 columns drafted again (4B only): new seed -4.6, second prompt wording -4.6, each unclear alone. With the second wording the loss sits at B (-12.3).
- Columns that borrow more from the passages do not lose more.
- The five-passage contrast was chosen after the three-passage one showed no clear loss.
- Two drafts from the same prompt with different seeds differ as much as drafts from different prompts.

**Planned test.** Arms A, C and D (five unrelated passages, matched in length) on 300 new pre-2022 columns, three models, about 26 GPU-hours on one 16 GB M4 Mac. No new human labels are wanted.

**Preserved files.** [Pilot checks](../claude/checks/), [pilot results](../claude/results/) and [drafting code](../../scripts/09_collapse_wild/rewrite_columns.py). The former review and expansion documents are no longer present.

**Hard limits.** Never open, print or send article text, titles, bylines, notes, passages, drafts or label items. Print totals only. No held-out text from 2022 on, no label files, no crawling, no generation, no GPU use, no edits outside your own scratch files, no commits. Do not put the user's or project's details in outside requests. No em dashes in writing.
