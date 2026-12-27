# Which plan to pursue for the ACL main track

*Decision review, December 25, 2026. Everything here is exploratory. It changes no frozen file, fixed test or main claim of proposal 09, and it needs the author's approval before any work starts.*

> **Later the same day:** the proposed next step is now the [crowding-out study](crowding_out/crowding_out.md), which builds on study Q. If its pilot passes, its full study replaces the experiment in Section 3 below. If the pilot fails, Section 3 stands.

## Decision

**Pursue the Claude plan's lead idea, study Q: when a model drafts from a writer's notes, does adding retrieved articles push out the writer's own local detail?** Give the Codex benchmark audit a short supporting section.

- **Why Q wins.** Its deciding experiment needs about 26 GPU-hours and no new labels. The Codex lead needs about 780 new judgments and a second reader to settle its question, and the author is away December 28 to 30.
- **What Q is today.** A solid secondary result, not yet a main-track paper. Its cause is unknown, and other work already shows that related distractors hurt more than unrelated ones.
- **Two changes to the Claude plan.** Skip its 4-hour first look, which cannot give a verdict. Run the confirming test on UT Austin and Cornell only, so that a refusal from Dartmouth or Penn cannot remove it.
- **Do today.** Check that an author qualifies as an ARR service contributor. The screening cut-off is December 28 (see [What could block completion](#what-could-block-completion)).

## Comparison

| | Claude lead: whose detail survives (Q) | Codex lead: which repetitions make a novelty benchmark look easy |
|---|---|---|
| **New lesson** | A count of local detail can hold steady or rise while the writer's own detail falls | The same scorer can look good or useless depending on how repetitions were sampled |
| **Evidence now** | 150 held-out columns, three models, plus 50 Cornell columns | 18 repetitions (9 and 9), one campus, one reader |
| **Strongest open rival** | Any longer prompt would do the same | Label error, or easier story clusters among the follow-ups |
| **Deciding test** | 300 new columns, three arms, three models | About 50 repetitions of each kind, two readers |
| **GPU and elapsed time** | About 26 hours, 2 days elapsed with scoring | Minutes of compute, but 8 to 12 labelling hours per reader |
| **If the test fails** | A measurement warning may survive | A development note inside proposal 09 |
| **Fit to the venue** | Direct: ACL 2027's theme is "Homogenization and Knowledge Collapse in LLMs" | Indirect |
| **My scores now** (originality, significance, soundness) | 3, 3.5, 3.5 | 3, 3.5, 2.5 |

The scores use the [project rubric](../notes/ideas/reviews/review_rubric.md) and are one reviewer's judgment. I would expect about 3 (Findings) from ARR for Q as it stands, and about 3.5 (borderline conference) if related passages prove worse than unrelated ones.

**Shared evidence.** Both plans analyze the same saved drafts and the same 117 Cornell labels. Where they agree, that is one piece of evidence, not two.

## 1. What each would teach beyond published work

**Q.** Three nearby results are known, so the paper cannot claim them:

- Models mostly favor documents over users when the two conflict ([Li et al., 2026](https://arxiv.org/abs/2604.22193)). Those tests are multiple-choice questions.
- Relevant documents change long answers more than random ones do ([Chen et al., 2023](https://arxiv.org/abs/2310.12150)).
- Related but misleading passages hurt question answering sharply even in small amounts ([Gao et al., May 2026](https://arxiv.org/abs/2605.10828)), and length alone hurts reasoning ([Levy et al., 2024](https://aclanthology.org/2024.acl-long.818/)). **Neither plan cites these two, and they weaken a claim that "related is worse than unrelated" is new.**

What I did not find is a study that follows a user's own, uncontradicted facts into a full draft as sources are added. The contribution should therefore lead with the hidden loss: total local detail does not reveal whose detail it is. The related-versus-unrelated contrast explains the loss and should come second.

**Codex lead.** That machine paraphrases are easier to detect than human ones is known ([Becker et al., 2023](https://arxiv.org/abs/2303.13989)), and TREC found opinion topics harder than event topics ([Soboroff and Harman, 2005](https://aclanthology.org/H05-1014/)). Swapping only the repetitions while holding the new items fixed is a clean diagnostic. [Do AI Scientists Know What's New?](https://arxiv.org/abs/2610.36511) (October 27, 2026, so contemporaneous) also audits novelty checkers, on 1,060 proposals, and would make an 18-repetition study look small.

## 2. What the evidence supports

I reran the scripts behind both lead ideas from the saved files. Q's two name-count outputs matched exactly, the Codex numbers I compared matched, and the pooled statement check matched from its saved scores. I did not rerun that check's model.

### Q

| Change with five passages, against notes alone | Estimate, points (95% interval) |
|---|---:|
| Writer's own names kept, three held-out papers | -7.2 (-10.2 to -4.5) |
| The same, my separate matcher | -7.3 (-10.7 to -4.2) |
| The same, UT Austin and Cornell only | -7.9 (-11.6 to -4.9) |
| Note statements still supported by the draft | -3.4 (-5.7 to -1.2) |
| Writer's own content words kept (new check) | -4.3 (-5.4 to -3.2) |
| Writer's own numbers kept (new check) | -2.6 (-5.4 to +0.1) |

- **Supported.** The loss is broader than names. In the content-word check, all three models lose, and so does Cornell (-4.8).
- **Supported.** The writer's own names fall from 90% to 73% of all listed names in the drafts. Part of this is automatic, because the passages bring in new names.
- **Weak for Qwen3 4B.** Its own interval reaches zero, and it shows no loss of statements. On the 40 columns drafted three times, its pooled change is -1.5 (-7.2 to +3.8). The first draft of those columns moved the other way (+4.6), which the Claude plan does not mention.
- **Chosen late.** The five-passage contrast was picked after the three-passage one showed no clear loss.

**Strongest rival: prompt length.** The evidence is split. The loss of content words grows roughly in step with the added text (-2.4 points for about 150 words, -4.3 for about 240), as length would predict. Names do not follow that pattern (-0.9, then -7.2). I would put the chance that related passages prove worse than unrelated ones at about even.

### Codex lead

- The gap reproduces: 0.820 against follow-up repetitions and 0.433 against general ones, a difference of 0.387 (0.172 to 0.600). An exact shuffle of the 18 repetitions gives p = 0.005, but the comparison was chosen after the labels were seen.
- With news alone there are three general repetitions, and the interval includes zero (-0.065 to 0.716). So sampling method and genre cannot be separated.
- **The planned labels cannot settle it.** The sealed pre-release benchmark set has no follow-up group. At Cornell's rate it would hold about 8 repetitions among its non-quote items.

## 3. The smallest experiment that could settle Q

**Draft 300 new pre-2022 columns, 150 from UT Austin and 150 from Cornell, under three arms with the same three models.**

| Arm | Input |
|---|---|
| A | Notes only |
| C | Notes plus five related passages, as in the saved drafts |
| D | Notes plus five unrelated passages from the same paper, matched to C in length and number of local names |

- **Outcome.** Share of the writer's own names kept, pooled over models and resampled by column. A name counts only if it appears in neither C's nor D's passages. Content words and supported statements are secondary.
- **Cost.** 2,700 drafts at the measured 29 to 41 seconds each is **26 GPU-hours**. Scoring adds under an hour. Allow **2 days elapsed**. One earlier draft took 6.8 hours, probably because the Mac slept, so keep it awake.
- **Precision.** The saved drafts imply 80% power for a C and D difference of about 3.3 points. If C and D are truly equal, the test shows it (interval within 4 points of zero) about 85% of the time.
- **Why not the 4-hour first look.** It adds D to the 150 saved columns and reuses the C drafts that suggested the idea. With 150 columns it would confirm true equality only about 30% to 50% of the time.
- **Why these two papers.** They have 2,568 and 1,652 unused columns, and the saved loss holds there without Dartmouth and Penn.

**Fix these readings before drafting starts:**

| Result | Reading |
|---|---|
| C below A, and C below D | Related sources displace the writer's detail |
| C below A, and C equal to D within 4 points | Any added text displaces it |
| C below A, C against D unclear | Loss confirmed, cause open |
| C not clearly below A | The saved result did not repeat. Drop the claim |

Write arm D in a new script, tag the rules and hashes before the first draft, and run columns in complete blocks without looking at results. This would be a confirmatory test of Q, reported apart from proposal 09's frozen tests.

## 4. What is still defensible if it fails

- **Loss confirmed, cause open or length.** The paper keeps its main lesson: local-detail counts can hide lost writer content. This is less original, and I would expect Findings.
- **No loss on new columns.** Q is dropped as a lead. What remains is proposal 09 as planned: the drafting result that added passages raise grounding in all three models, the benchmark result with the Codex diagnostic, and the field estimates. That is honest but unlikely to reach the main track. Consider a later ARR cycle.
- **For comparison, the Codex lead.** If its test cannot be run, 18 repetitions from one reader support a paragraph, not a paper.

## What would make me switch

**Switch to the Codex lead only if all three hold by December 31:**

1. C is not clearly below A on the new columns.
2. On the pre-release benchmark labels, general repetitions score at least 0.10 below the Cornell follow-ups, with a 95% interval below zero. With about 8 repetitions, this needs an observed gap of roughly 0.25 or more.
3. A second reader confirms most of the repetitions.

If only the first holds, neither lead is ready for January 4.

## What to take from the Codex plan

- **The swapped-repetitions table**, as a short exploratory passage beside the benchmark results. It explains why strong paraphrase scores did not carry over, and why Q avoids the novelty score. It cannot rescue a failed benchmark.
- **The source-wording trace**, as a secondary measure for Q. Four-word matches to the notes fall from 24.4% to 20.9% across the three arms, but nearly all of that is Qwen3 8B.
- **The null link between borrowing and loss.** Columns that borrow more do not lose more, so tracking source use would not warn a writer. Report it as exploratory.

Leave out the headline-timing and cynicism analyses.

## What could block completion

| Dependency | Owner and date | Effect if missing |
|---|---|---|
| **ARR service contributor.** [Papers without a qualified one enter a lottery](https://aclrollingreview.org/sustainable-reviewing-2026), and those not drawn are desk rejected. [Screening is guaranteed only for applications by December 28](https://aclrollingreview.org/qualifications) | Author, today | Could end the submission whatever the results |
| **Approval of Q as lead.** The December 24 plan rules out any "new comparison design" | Author, before the second freeze on December 26 | The test cannot start |
| **GPU order.** Proposal 09's benchmark and held-out runs come first | Operator, free about December 27 afternoon | Start by December 30 at the latest |
| **Mac awake and attended by an agent December 28 to 30** | Author, before leaving | The run stalls |
| **Newspaper permission.** The emails say articles are "not uploaded to any cloud service or AI model" and do not mention local drafting. Replies are pending | Author, a short clarifying note | A refusal removes saved Dartmouth or Penn drafts, but not the new test |
| **UT Austin terms.** The Daily Texan's site could not be read, and its 2018 masthead bars reproduction without permission | Author, optional courtesy note | A refusal would halve the new test |
| **Human check of survival.** The 20 scheduled columns cover only Qwen3 4B, the weakest case | Author, December 26. Add Qwen3 8B if possible (1.5 to 2 hours) | Claims stay limited to names and wording |
| **Release.** Text and per-article scores stay private | Fixed | Reviewers can rerun code but not the data |

## Schedule

| Date | Work |
|---|---|
| Dec 25 to 26 | Author checks ARR status and decides on Q. Agents build and test arm D on the CPU. Q is declared exploratory at the second freeze |
| Dec 27 | Proposal 09's held-out run finishes. Tag Q's rules, then start drafting |
| Dec 28 to 29 | Drafting and scoring. December 30 is the buffer |
| Dec 31 | Read the result against the table above and fix the paper's lead |
| Dec 31 to Jan 3 | Write and verify. The introduction and methods can be drafted earlier |
| Jan 4 | Submit by 11:59 PM, anywhere on Earth |

## Limits of this review

- **Papers.** Page fetching is turned off for this workspace, so I checked papers through search results, abstracts and excerpts, not full texts. Read Li, Chen, Gao and Levy in full before writing the related work.
- **Two citations to recheck in the Claude plan.** For Belém et al., I saw only a truncated caption saying recall "generally" drops with more documents. For *Do AI Scientists Know What's New?*, the excerpts show checkers that differ widely, not the simple pattern the plan describes.
- **New checks.** My content-word check uses words longer than three letters that appear in the notes or headline but in none of the five passages. The number check does the same for digits. I chose both after seeing Q's result.
- **Data.** The checks used pre-2022 drafts, saved aggregates and Cornell development labels. I opened no sealed label file and no held-out text from 2022 on.
- **A gap in the freeze log.** `rewrite_columns.py` is hashed in the first freeze and was changed on December 25 to add Mistral. The [freeze log](../notes/ideas/09_collapse_wild/freeze/freeze_log.md) does not record this yet.
- **Not updated.** The task list and other project notes still describe the current plan, because this decision awaits approval.

**Sources in the repository:** [Claude plan](claude/idea_expansion.md), [Codex plan](codex/idea_expansion.md), [Q name counts](claude/results/q_names_by_arm.txt), [Q statement check](claude/results/q_statements_kept.txt), [Codex script](codex/check_idea_expansion.py), [task list](../notes/ideas/09_collapse_wild/09_analysis_tasks.md), [permission emails](../notes/ideas/09_collapse_wild/permission_requests.md). Venue facts are from the [ACL 2027 call](https://2027.aclweb.org/calls/main/).
