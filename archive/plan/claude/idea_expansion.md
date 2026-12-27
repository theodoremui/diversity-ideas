# Whose local detail survives in an AI draft?

*Research plan, December 25, 2026. All new results here are exploratory. None changes a frozen file, a fixed test or the main claims of proposal 09.*

## Recommendation

**Pursue one study first: when a language model drafts a column from a writer's notes, does adding retrieved local articles push out the writer's own local detail?** Call it study Q.

- **What we already see.** We compared saved drafts of the same 150 columns, written from the notes alone and from the notes plus five passages from the same newspaper. With the passages, the drafts kept 75% of the writer's own local names instead of 82%, a loss of **7.2 points (95% interval 4.5 to 10.2)**. All three small models moved the same way. In 50 further Cornell columns, which we had kept out of the earlier name checks, the loss was 11.3 points (4.2 to 19.4).
- **Why it matters.** The total number of local names did not fall, and in one model it rose by 31%. A count of local detail can therefore look healthy while less of that detail comes from the writer. This bears directly on proposal 09, which counts local names.
- **How firm it is.** A separate check of whole statements agrees overall, with a smaller loss of 3.4 points (1.2 to 5.7). It finds the loss in two of the three models.
- **What we cannot say yet.** Any longer prompt might do the same, whatever the added text is about.
- **Smallest informative test.** Draft the same 150 columns once more with five *unrelated* passages. This takes about 4.3 hours of local compute and no labels. The confirming test uses 300 new columns and about 26 hours.
- **What would change this advice.** If unrelated passages do equal harm, the finding shrinks to a prompt-length effect and study P should lead. If new columns show no loss, drop Q.

**Second: study P,** a warning that tests built from machine paraphrases make a repetition detector look better than it is on real archives. The evidence is useful but rests on 18 repetitions, so it needs more labels.

**Not recommended now: study R,** on whether a newsroom's memory leaves with its writers. It looked strong until review. A corrected analysis leaves a small effect that we cannot establish.

![Change in the writer's own names and in all local names when five passages are added](images/own-names-lost.svg)

## Terms

| Term | Meaning here |
|---|---|
| Local name | A campus or town person, place, group or event on the newspaper's documented name list from proposal 09 |
| Writer's own name | A local name in the writer's notes or headline that appears in none of the five passages |
| Notes | Sentences copied by rule from a real pre-2022 column. They stand in for a writer's own notes |
| Arm A | Draft from the notes alone |
| Arm B | Notes plus three passages from the paper's previous 24 months |
| Arm C | Arm B plus two older passages from the same paper |
| Grounding | Proposal 09's count of distinct local names per word |
| Novelty score | Proposal 09's measure of whether a statement about a local name was already published. It compares sentence similarity with a baseline from another campus |
| B1 | The test on human labels that the novelty score must pass before proposal 09 relies on it |
| AUROC | The chance that a score ranks a random new statement above a random repeated one. 0.5 is guessing and 1.0 is perfect |
| Held out | Dartmouth, Penn and UT Austin, whose text from 2022 on stays unread until the frozen run |

## Comparison

| | Q. Whose detail survives? | P. Do paraphrase tests mislead? | R. Does memory leave with writers? |
|---|---|---|---|
| Relation to 09 | Extends Study 2 | Extends Study 1 | Separate study, and does not depend on ChatGPT |
| Contribution | Follows a fixed set of the writer's facts into a full draft as related text is added | Shows that a detector near ceiling on paraphrases can be near chance on repetition in an archive | Tests whether writers name past years they were present for |
| Closest work | Belém et al. 2024; Chen et al. 2023 | Becker et al. 2023; Goyal and Durrett 2021 | Lee and Hamilton 2022; "Aging and the Narrowing of Scientific Innovation" 2022 |
| Evidence now | Clear in 150 columns, repeated in 50, cause unknown | Large gap, 9 repetitions of each kind, one reader | Ratio 1.13 (1.00 to 1.27), not established |
| Deciding check | Unrelated passages matched to the related ones | About 50 repetitions of each kind, two readers | New campuses, with the ratio model fixed first |
| Added cost | 4 hours of compute first, then 26 | 8 to 12 hours of labelling | A new archive the author would have to collect |
| **Status** | **Lead** | **Second** | **Unresolved** |

## Evidence reviewed on December 25, 2026

Paths start at the repository root. `N/` is `notes/ideas/09_collapse_wild/` and `D/` is `data/derived/09_collapse_wild/`.

| Kind of evidence | What it shows | Source |
|---|---|---|
| Archive metadata | 38,939 opinion articles at 11 institutions (snapshot `b0fdb7a4`) and 58,696 news articles at 6 (`c5823806`) | `reports/coverage.csv` in each snapshot |
| Development data, Cornell | 117 usable labelled statements, 18 of them repetitions. The novelty score reaches AUROC 0.63 overall | `D/novelty/verifier_eval_cornell.json`, `N/09_evidence.md` |
| Constructed examples | 295 machine paraphrases of record sentences. The novelty score reaches 0.95 | `D/novelty/features_paraphrases_mpnet.parquet` |
| Controlled drafts | Three models and arms A, B and C, on 150 held-out columns. Cornell adds 50 columns with two models. A repeat seed and a second wording cover 40 columns with one model | `D/rewrites/`, `scripts/09_collapse_wild/rewrite_columns.py` |
| Simulations | Planted effects on the real layout of study R, run for this plan | `plan/claude/results/r_controls.txt` |
| Completed frozen results | **None.** The first freeze is tagged (`8b45d49`). The second freeze and the held-out run are due December 26 to 27 | `N/09_analysis_tasks.md` |

**Usable coverage for each study**

| Study | Campuses and desks | Period | Units |
|---|---|---|---|
| Q | 50 opinion columns each from Cornell, Dartmouth, Penn and UT Austin | 2016 to 2021 | 948 name-and-model pairs in 94 held-out columns that have a name of the writer's own; 4,960 unused held-out columns are eligible |
| P | Cornell only: 47 opinion, 22 news and 48 follow-up statements | 2018 to 2021 | 99 new, 18 repeated |
| R | Both desks at all four papers | Cornell 2018 to 2026; others 2013 to 2021. First bylines traced from 2010 | 39,170 articles, 4,208 writers |

**Discrepancies to fix in the project's own notes.** I did not edit these files.

1. `N/09_evidence.md` says 81% of usable items are new. That was true of the first 90 items (73 of 90). For all 117 it is 85% (99 of 117).
2. `N/09_proposal_appendix.md`, Section 5.1, still defines grounding as a share of sentences. The frozen unit is distinct names per word.
3. `N/freeze/first_freeze_packet.md` and the second notebook still give older dates for the second freeze and the run.
4. **Bylines are not coded.** The permission emails (`N/permission_requests.md`) say names in working files are replaced by codes. `writer_key` in `src/collapse_wild/cleaning.py` returns a plain lowercase name, and the cached panels keep it.
5. **The emails may not cover the drafting study.** They describe counting local names, and say that articles are not uploaded to any AI model. They do not mention that local models draft from columns. This affects Study 2 as well as Q and P.
6. A Mistral 7B run was set up, but its log shows only refusals because another job was running. There are no Mistral drafts.

## Study Q. Whose local detail survives?

**1. Question and contribution.** When related local passages are added to the same notes, what share of the writer's own local names still reaches the draft? Earlier work shows that models cover less of their input as documents are added, and that they weigh documents against users when the two conflict. We found no study that follows a fixed set of the writer's own facts into a full draft when the added text does *not* contradict them. The practical point is about measurement: local detail in a finished column does not show whose detail it is.

**2. Evidence and inputs.** Proposal 09's fixed check C1 compares arms A and B only. Arm C was drafted but has no fixed check.

| Change with five passages (C minus A) | Writer's own names kept | All local names |
|---|---:|---:|
| Qwen3 4B, held out | -6.0 points (-12.9 to 0.0) | +5% (-5 to +15) |
| Qwen3 8B, held out | -9.2 (-13.4 to -4.8) | 0% (-7 to +9) |
| Gemma 3 4B, held out | -6.3 (-12.4 to -1.0) | +31% (+20 to +46) |
| **All three, held out** | **-7.2 (-10.2 to -4.5)** | +13% (+6 to +21) |
| Cornell, two models | -11.3 (-19.4 to -4.2) | +23% (+5 to +57) |

- *By campus.* Dartmouth -11.1, Penn -5.6 and UT Austin -6.2. All three intervals exclude zero.
- *Shortened names do not explain it.* Counting a name as kept when any distinctive word of it survives gives -6.3 (-9.4 to -3.7).
- *A few columns do not explain it.* Pooled over models, 44 columns lose names, 10 gain and 40 are unchanged. Without the five largest losses the change is -5.0.
- *A different measure.* A local model that tests whether one text supports another looked for up to six note sentences per column in each draft.

| Note statements still supported by the draft | Notes alone | Five passages | Change |
|---|---:|---:|---:|
| Qwen3 4B | 36% | 37% | +0.8 points (-3.0 to +4.7) |
| Qwen3 8B | 52% | 46% | -5.7 (-9.4 to -1.7) |
| Gemma 3 4B | 46% | 41% | -5.2 (-9.2 to -1.1) |
| **All three** | 45% | 41% | **-3.4 (-5.7 to -1.2)** |

Checked against a draft of a different column, the same model finds support for 1% of statements or fewer.

**What weakens it.**
- The statement check shows no loss for Qwen3 4B, and a smaller loss than the name count overall.
- Three passages did not clearly lower the names kept (B minus A: -0.9, -4.1 to +2.2). In the second wording the order reversed: the loss appeared with three passages (-12.3) and shrank with five (-4.6, unclear).
- The Qwen3 4B result alone reaches zero, and Gemma carries the Cornell result.
- The +13% in total names comes mostly from Gemma.

**3. Deciding experiment.**

![Three drafting arms, one comparison and three possible decisions](images/deciding-experiment.svg)

- *Comparison.* Arms A, C and a new arm D on 300 unused pre-2022 columns, 100 from each held-out paper, with the same three models. D adds five passages from the same paper on other subjects, matched to C in length and in number of local names.
- *Primary outcome.* The share of the writer's own names kept, pooled over models and resampled by column. An own name must appear in neither C's nor D's passages, and the same set is used in all arms.
- *Baseline and rival.* A is the baseline. D tests the main rival, that any longer prompt dilutes the notes.
- *Control.* The notes come before the passages in both saved prompts. Put the passages first in half of the columns, so that position cannot explain the result.
- *Resolution.* From the saved drafts, the standard error should be near 1.1 points. That gives 80% power for a difference of about 3 points.
- *Criterion.* First C must be below A, then C must be below D, each with a 95% interval wholly under zero. C and D count as equal only if the interval for their difference lies within 4 points of zero. If they are truly equal, 300 columns would show it about 93% of the time, against about half the time with 150.
- *Independent human check.* The author is already due to label what survives in 20 columns under arms A, B and C. These labels cover Qwen3 4B only, the one model with no loss of statements above. They can check direction but not size.

**4. Interpretation.**
- *C below both A and D:* related passages compete with the writer's material. Tools that search an archive should show what was left out, and studies should trace names to their source.
- *C and D equal, both below A:* a prompt-length effect. This still warns against using name counts, but the originality is lower.
- *C not below A:* the saved result did not repeat. Drop the claim.
- *Anything else:* report it as undecided. Even a positive result covers names, and claims only so far as the human labels agree.

**5. Minimum evidence and cost.** Saved drafts took a median of 29 to 39 seconds each.

| Step | Compute | Labels |
|---|---|---|
| First look: arm D on the 150 saved columns, three models (450 drafts) | about 4.3 hours | none |
| Essential: A, C and D on 300 new columns (2,700 drafts) | about 26 hours, over several nights | none |
| Human check already scheduled for proposal 09 | none | 2 to 3 hours, not extra |
| Optional: the same 20 columns for Qwen3 8B | none | 1.5 to 2 hours |
| Optional: a larger model, which reviewers would want | depends on hardware that keeps article text local | none |

## Study P. Do paraphrase tests make a repetition detector look too good?

**1. Question and contribution.** Detectors of repeated or novel statements are often checked on machine paraphrases. Does a good score there carry over to repetitions found in a real news archive? Similar gaps are known for paraphrase detection and for factual errors. What remains open is archive repetition written by people and judged by people, and which kinds of repetition cause the gap.

**2. Evidence and inputs.** Each row uses the same 99 Cornell statements labelled new.

| Repeated statements | Count | Novelty score | Plain similarity |
|---|---:|---:|---:|
| Machine paraphrases | 295 | 0.95 (0.93 to 0.97) | 0.96 (0.94 to 0.97) |
| Found in follow-up stories | 9 | 0.82 (0.72 to 0.90) | 0.86 (0.77 to 0.93) |
| Found in the general sample | 9 | 0.43 (0.23 to 0.64) | 0.54 (0.39 to 0.68) |

- The larger gap is between two kinds of *found* repetition: 0.39 with the novelty score (0.16 to 0.59) and 0.32 with plain similarity (0.17 to 0.48). "Found against constructed" would therefore be the wrong description.
- A reviewer suspected that the score's baseline adjustment caused the gap. It did not: the gap remains with plain similarity, and also when records longer than 200 sentences are set aside.
- At the chosen cutoffs, the score correctly flags 8 of 9 follow-up repetitions but only 2 of 9 general ones.
- Giving the score more earlier passages to search did not help. If the score had simply been looking in the wrong place, this would have raised it. We wrote that prediction down before the test.

**3. Deciding experiment.** Collect about 50 repetitions of each kind from pre-2022 held-out text, plus paraphrases of the same source sentences. Two readers judge them without seeing scores and mark the passage that states each one. The primary outcome is the difference in AUROC between general and follow-up repetitions. Plain similarity is the baseline. The rivals are label error and closer wording, so compare the groups at equal word overlap. About 50 of each kind gives 80% power for a gap near 0.16. The claim holds if the interval excludes zero at equal overlap and among repetitions that both readers confirm.

**The sealed B1 set cannot settle this.** It has no follow-up stories, and at Cornell's rate it should hold only about 10 repetitions. It can test one narrow prediction, written here before any sealed label was opened: **AUROC on repetitions in the 100 pre-release items will be at least 0.15 below the 0.95 for paraphrases.** The author should finish labelling before reading this section again.

**4. Interpretation.** *Positive:* paraphrase tests do not validate a repetition detector for archives, and results should be reported by kind of repetition. *Negative:* the Cornell gap came from chance or label error, and the current validation is adequate. *Ambiguous:* if readers disagree on more than about a fifth of the repetitions, report the disagreement itself and make no claim about the score.

**5. Minimum evidence and cost.** The narrow prediction adds no labels. The full test needs roughly 780 judgments at Cornell's rates, or 8 to 12 hours for one reader. Sampling likely repetitions more often, with known probabilities, would cut that. The second reader is an added commitment. Scoring needs little compute.

## Study R. Does a newsroom's memory leave with its writers? (unresolved)

**1. Question and contribution.** Student papers replace most of their staff within a few years. Within one article, is a writer more likely to mention a local past year if they were already publishing then, beyond the general fading of the past? The question matters without any reference to AI. The closest study compares 73 campaign reporters and finds that experienced ones named earlier candidates 1.47 times as often.

**2. Evidence and inputs.** The first model gave clear increases at three papers (Cornell, Penn and UT Austin) and an unclear one at Dartmouth. A reviewer showed that a writer who names more years at *every* distance would create the same pattern. We then fixed two predictions, corrected each writer's first byline and used a model of ratios.

| | Cornell | Dartmouth | Penn | UT Austin | Pooled |
|---|---:|---:|---:|---:|---:|
| Ratio for years the writer was present | 1.38 | 1.01 | 1.08 | 1.16 | **1.13** |
| 95% interval | 1.05 to 1.80 | 0.83 to 1.22 | 0.92 to 1.28 | 0.94 to 1.44 | 1.00 to 1.27 |

The new model recovers a planted ratio of 1.4 (1.36 to 1.44 across papers). With no memory effect planted, the first model still reports a rise of 1.0 to 1.6 points, much of what we had seen. Without Cornell, where the idea was developed, the pooled ratio is 1.08 (0.97 to 1.21).

**3. Deciding experiment.** Fix the ratio model as it stands and run it once on campuses not yet used, taking first bylines from complete records. The outcome is the ratio, the baseline is 1, and the rival is that writers simply keep covering their own stories. To address that, compare writers naming the same entity in the same year. The claim needs a pooled interval above 1 on new campuses alone. With the precision of these four papers together, only a ratio near 1.18 or more would be detected reliably.

**4. Interpretation.** *Positive:* presence, not only seniority, shapes which past a paper recalls. It would not show whether living on campus or working at the paper is responsible. *Negative:* the archive and the staff carry the past about equally. *Ambiguous:* the present state, which more analysis of these four papers will not improve.

**5. Minimum evidence and cost.** At least three new papers with both desks, long coverage and permission for this use. Wisconsin's opinion section has not been collected, and proposal 09's replacement rule does not cover R. The study also needs its own ethics statement and coded bylines. Checking that named years refer to campus events would add about 2 hours of labels.

## What the literature check changed

Searched December 25, 2026, on the open web, arXiv and the ACL Anthology. Terms covered paraphrase detection on human and machine text, novelty detection in news, retrieved text against user content, long-form drafting with added documents, irrelevant context, input coverage in summarization, year mentions in newspapers, journalists' memory and staff turnover. The search was broad but not exhaustive. Work first public on or after October 4, 2026 counts as contemporaneous for the January deadline.

| Study | Closest paper | What it measured | What stays open |
|---|---|---|---|
| Q | [Belém et al., Oct 2024](https://arxiv.org/abs/2410.13961) | Summaries cover less of the reference as input grows from 2 to 10 documents | The target changes with the documents, and none belongs to a user |
| Q | [Chen et al., Oct 2023](https://arxiv.org/abs/2310.12150) | Long answers with relevant, random or no documents | Measures length, style and attribution, not what happens to a user's facts |
| Q | [Li et al., Apr 2026](https://arxiv.org/abs/2604.22193) | 27 models choosing between user and document statements | Multiple-choice questions with conflicts, not full drafts |
| Q | [How LLMs Distort Our Written Language, Mar 2026](https://arxiv.org/abs/2603.18161) | Revision by a model shifts the writer's meaning | No retrieval condition found |
| P | [Becker et al., Mar 2023](https://arxiv.org/abs/2303.13989) | Machine paraphrases are easier to detect than human ones | Paraphrase pairs, not repetition within an archive |
| P | [Goyal and Durrett, 2021](https://aclanthology.org/2021.naacl-main.114/) | Error detectors that do well on synthetic errors do poorly on real ones | A different task |
| P, contemporaneous | [Do AI Scientists Know What's New?, Oct 2026](https://arxiv.org/abs/2610.36511) | Novelty checkers catch disguised papers far more often than ideas that were already done | Its repeated ideas are model-written and model-labelled. **Must be cited** |
| R | [Lee and Hamilton, 2022](https://doi.org/10.1371/journal.pone.0263730) | Experienced reporters mention earlier candidates more often | Compares people, in one election |
| R | [Aging and the Narrowing of Scientific Innovation, Feb 2022](https://arxiv.org/abs/2202.04044) | Scientists' most-cited work clusters near their first publication | Another field, with no within-article comparison |

## Reproducible results

Every script, command and output is listed in [`checks/README.md`](checks/README.md). The seed is 20261225. The two main runs are:

```sh
uv run --frozen --group collapse-wild python plan/claude/checks/names3.py             # Q, about 30 seconds
uv run --frozen --group collapse-wild python plan/claude/checks/witness_ratio.py upenn 2021   # R, one campus
```

**Which choices came after seeing results.**
- *Q.* The headline contrast was chosen late. The first checks compared A with B and found no clear loss. A reviewer asked for a dose test, and the loss appeared in arm C on the held-out columns. Only then did we predict a loss for the Cornell columns and the repeat drafts. Cornell confirmed it when pooled. The repeats agreed in direction but were not clear alone. The matching rule was corrected once after review, which moved the pooled estimate by less than 0.1 points.
- *P.* The follow-up and general groups were set when the labels were drawn, but the comparison was made after they were known.
- *R.* Several forms were tried on three papers before the first model was settled, and two earlier memory predictions had failed. The ratio model and its predictions were fixed before it ran. A first run used a start-year rule that discarded most of UT Austin, so we replaced the rule using article counts alone.

**Limits on the work.** Only totals were printed, and no article text left the machine or was shown to the hosted assistant that wrote this plan. No held-out text from 2022 on, sealed label file or per-writer result was opened, and held-out drafts were not scored for novelty. A larger local judge, meant to test whether P's labels can be recovered from the displayed passages, was stopped because the Mac ran out of free memory. That check remains open. The first lead for P came from a script by another agent, now `plan/codex/check_idea_expansion.py`. I later saw the opening of that agent's plan, which ranks P first.

## Review objections that changed the shortlist

Three reviewers worked from the same neutral brief, without a ranking. Two checked the revised studies again.

| Objection | What we did | Effect |
|---|---|---|
| R's model turns "names more years overall" into a false memory effect | Ratio model, corrected bylines and planted controls | R fell from possible lead to unresolved |
| R assumes first bylines that the data date wrongly | Rebuilt them from every named author since 2010 | Dartmouth's estimate went to zero |
| Q is unsurprising: models copy names from any prompt | Followed only the writer's own names and added the five-passage arm | Q became a finding about loss, and moved to the lead |
| Q's matching could hide a name inside a longer borrowed one | Counted every match in the draft | Pooled result unchanged |
| P's gap may come from the score's baseline | Repeated it with plain similarity | Objection rejected |
| P's sealed set cannot test its main contrast | Confirmed in `scripts/09_collapse_wild/draw_labels.py` | P narrowed, and a larger set specified |

**Scores after the recheck** (1 to 5, from [the project rubric](../../notes/ideas/reviews/review_rubric.md)). Originality and significance come from one reviewer and soundness from another. Both scored Q before the statement check finished. Its mixed result may lower their soundness score for Q.

| | Originality | Significance | Soundness now | Soundness if the next test passes |
|---|---:|---:|---:|---:|
| Q | 3 | 3 | 3.5 | 4.5 |
| P | 3 | 3.5 | 2.5 | 3.5 |
| R | 3 | 2 | 2.5 | 3.5 |

**The reviewers disagree on the order.** The originality reviewer puts P first, because more people build novelty checks and because Q's direction could be guessed from earlier work. They would raise Q's originality to 3.5 if related passages clearly hurt more than unrelated ones. The validity reviewer puts Q first, because it alone holds in held-out columns, in all three models and under a looser match. I side with Q because its deciding test is cheap, needs no labels and does not depend on B1. On these scores, Q today is a good secondary result and not yet a main-conference paper.

## If proposal 09's own tests go badly

| Outcome | Still testable |
|---|---|
| The novelty score fails B1 | All three. Q and R do not use the score, and P becomes more useful because it helps explain the failure |
| Readers disagree on the labels | Q's name result and R. P stops until the definition of repetition is settled |
| The field comparison is inconclusive | All three, since none compares the years before and after ChatGPT |
| Dartmouth or Penn refuses permission | Q can use UT Austin (2,568 unused columns) and Cornell. P loses held-out labels. R loses a campus |

## Ideas set aside

| Idea | Why | What would reopen it |
|---|---|---|
| Papers re-explain names after new staff arrive | Seen at Cornell, not repeated at the other three papers | A direct label of explanations |
| Opinion or news names a local entity first | The name list is built from news, which favours news | A list built equally from both desks |
| Style changes come from new writers | The method failed its own control, and Kamath et al. 2025 is close | A valid control |
| Opinion headlines follow news | No timing effect at Cornell (0.001, -0.003 to 0.006) | Story-level links |
| Repetition hides inside clauses of new sentences | Untested, and could explain P's failure | About 120 clause labels, 2 to 3 hours |
| One-time writers crowd onto big stories | Untested | About 400 pieces at Cornell detect 8 to 10 points |

## Checkpoint

- **Status.** Q leads, P is second and R is unresolved.
- **Decisions changed today.** R lost the lead after the ratio model. Q moved from "imports names" to "loses the writer's names". P dropped its "found against constructed" label.
- **Deferred to the author.**
  1. Should Q's three-arm table be declared as exploratory at the second freeze on December 26? I suggest yes, in one table, with C1 to C4 unchanged. After the freeze it can still be reported, but only as a later addition.
  2. Should the two newspapers get a short note explaining that local models draft from columns?
  3. Is a second reader for P worth the hours?
- **Next open check.** Draft arm D on the 150 saved columns, after the frozen run has finished with the GPU. Code the bylines before any more work on R.
