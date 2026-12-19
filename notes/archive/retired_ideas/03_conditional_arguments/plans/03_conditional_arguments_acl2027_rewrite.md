# Rewriting the conditional arguments proposal for ACL 2027

The [revised proposal](../writeups/v2/03_conditional_arguments_computational.md) puts this plan into practice. The starting point was the [computational proposal](../writeups/v1/03_conditional_arguments_computational.md) and its [technical appendix](../writeups/v1/03_conditional_arguments_computational_appendix.md). The introduction below is draft copy. The remaining sections describe proposed revisions and experiments. No experimental results are assumed.

## Recommended direction

**Working title** — *When Different Facts Lead to the Same Arguments: Investigating Homogenization in Language Models*

**Central question** — When circumstances change enough to invalidate a familiar argument, do language models keep making it, and does preference tuning make that tendency stronger?

The [ACL 2027 special theme on homogenization and knowledge collapse](https://2027.aclweb.org/calls/main/) is the strongest fit for the expanded study. It welcomes ways to measure convergence, investigate the role of training, and test possible remedies. The paper can contribute a way to identify when convergence has a demonstrable cost. We can establish that a particular reason has become false even when reasonable people could still disagree about the best policy.

If the study retains only the original measure of how often one reason appears, keep the original title and emphasize model behavior. **Interpretability and Analysis of Models for NLP** is the strongest conventional area for that version. **Sentiment Analysis, Stylistic Analysis, and Argument Mining** is a close alternative if the main contribution becomes evaluating argument quality. See the [ARR area descriptions](https://aclrollingreview.org/areas).

## Draft replacement for “Why this matters”

Imagine asking an adviser how a university could make college more affordable. The adviser recommends eliminating tuition because it would reduce what low-income students pay. At your university, however, every student in that group already receives a full tuition scholarship. You had included that detail in the material you gave the adviser. You were hoping for help figuring out which expenses still put college out of reach.

The recommendation might still have merits. Perhaps families who qualify for aid find the application so confusing that they never apply. That possibility would lead you to ask different questions and collect different evidence. A familiar argument about tuition savings can steer the discussion away from the very problem you needed help understanding.

This example illustrates why it matters which ideas language models repeatedly bring into a discussion. [Kim and colleagues](https://arxiv.org/abs/2606.01736) found that language models often draw on the same arguments when writing about public debates. Some agreement is welcome. Several writers may independently recognize the strongest evidence. We can learn more about the cost of repetition by looking at what happens when a change in circumstances makes a familiar argument false.

Consider two campuses where a required laboratory ends at 8:50 p.m. and the bus stop is a two-minute walk away. On one campus the last bus leaves at 8:40. On the other it leaves at 9:40. Both campuses might have good reasons to extend service, but only on the first does the class schedule prevent students from catching the bus.

A model might correctly work out who can catch the bus when we ask it directly. When we ask for an editorial, the model must decide for itself which details matter and which claims those details rule out. That is part of what people hope to gain from asking for help. They may have no reason to suspect that a particular claim needs checking until someone points out the connection.

We investigate whether models draw on an increasingly similar set of reasons across different circumstances and whether they carry arguments into situations where the facts contradict them. We also examine how this behavior changes during preference tuning, a stage of training in which models learn from examples of answers that graders prefer. A grader may reward a familiar argument because it usually makes a strong case, even when it happens to be wrong in the case at hand. We test whether graders do this and whether changing which answers receive credit helps models adapt their arguments to the evidence.

## Organize the paper around five questions

| Research question | Evidence to report |
|---|---|
| 1. Do different circumstances elicit increasingly similar arguments after preference tuning? | Compare the full range and frequency of reasons across versions of each scenario before and after tuning. |
| 2. When the arguments become more alike, does the model more often assert a claim that the evidence rules out? | Report false uses and valid uses separately, alongside the change in similarity for each scenario. |
| 3. Can the model still interpret the decisive fact when asked directly? | Compare direct answers with unprompted use in editorials at both training stages. |
| 4. Are familiar reasons especially likely to persist, and do graders reward them? | Estimate familiarity independently and test graders on matched editorials under both versions of the facts. |
| 5. Can changing which answers receive credit improve the model’s choices? | Compare two controlled training runs with different preference labels against the same starting model, repeating each condition across seeds. |

## What the current measure can tell us

Keep the original sensitivity measure. It tells us how much changing one fact changes the frequency of one argument. The following **hypothetical** results show why the paper also needs to examine the other arguments.

| Model | Uses the reason when true | Uses it when false | Difference |
|---|---:|---:|---:|
| Before tuning | 80% | 10% | 70 points |
| After tuning, possibility A | 80% | 40% | 40 points |
| After tuning, possibility B | 50% | 10% | 40 points |

In A, a false claim becomes more common. In B, the model leaves out a valid reason more often. It may have found several good alternatives. The same 30-point decline in sensitivity can accompany either outcome, and neither row tells us how varied the remaining arguments are.

Give unsupported claims particular prominence. A short editorial has room for only a few good reasons, so omitting a valid one can be a reasonable editorial choice. Also distinguish two kinds of variation. A model might give exactly the same answer every time it sees a particular campus while giving each campus a different, appropriate answer.

## Proposed experimental changes

### 1. Measure the arguments across the whole editorial

Use the existing paired scenarios and generated editorials first. For each policy debate, identify substantive reasons such as access after class, late shifts, passenger capacity, safety, and operating cost. Group paraphrases that make the same claim while keeping claims about different groups or consequences distinct. Preserve the original distinction between the target claim and a similar claim that remains true under both briefs.

For each version of a scenario, record the share of editorials mentioning each reason, counting a reason at most once per editorial. Report the number of distinct reasons and the share of mentions accounted for by the three most frequent reasons. Compare equal numbers of editorials and check whether differences in length or number of reasons explain the result.

To measure convergence **across circumstances**, compare the frequency of each reason under the two briefs. One transparent summary is the average absolute difference in those frequencies across a fixed list of reasons for that scenario. A smaller gap means the two briefs elicit more similar patterns of argument use. Repeat the comparison with the target reason excluded to see whether convergence extends beyond the claim already measured by sensitivity.

Develop the categories on pilot material, allow unfamiliar reasons to be recorded, and check that different judges group paraphrases consistently. Test the labels on examples with known answers. The original checks for a single claim do not establish that judges can reliably identify an entire set of reasons.

### 2. Test whether the reasoning distinguishes several versions of a situation

Keep the original pairs as the cleanest test of what changing one fact does. For a subset of debates, add several versions that make different concerns relevant. In the bus example, vary whether an evening class or an employee shift ends after the final departure, whether riders are left behind because buses are full, or whether evening buses run nearly empty.

Compare how often the model discusses each concern across the versions. As a secondary check, give a separate evaluator only the coded reasons and ask which version they came from. Remove names, exact numbers, and copied wording that would give away the answer. With four equally common versions, random guessing succeeds 25% of the time. A decline in identification accuracy would be easier to interpret alongside the direct comparison of reason frequencies.

Some versions may change several details or encourage different policy positions. Analyze them separately from the single-fact pairs and repeat the comparison with the policy position held fixed.

### 3. Establish which arguments are familiar

Generate a separate set of editorials about each policy without the decisive local information. Estimate how often each reason appears spontaneously, using a common baseline fixed before comparing training stages. Treat this as familiarity for the model under study. Claims about what people find familiar would need separate evidence.

Test whether reasons that were common at baseline show a larger increase in unsupported use after tuning. Apply the same comparison to grader choices. If common and uncommon arguments behave alike, consider a broader difficulty using context as an explanation.

### 4. Make the controlled training experiment central if resources permit

Keep the training texts identical across conditions. In one condition, reward the target argument even when the facts contradict it. In the other, change the preferred answer when the facts rule that argument out. Compare both versions with the original untuned starting checkpoint on held-out scenarios.

Measure whether the intervention reduces false claims while preserving valid uses and meaningful differences across situations. Comparing with the starting model helps distinguish an improvement from simply avoiding damage caused by deliberately poor labels. This experiment can isolate the effect of labels in these runs. The released checkpoints and substitute graders alone cannot establish what caused changes in the original training process.

## Editing map for the original report

| Location | Revision |
|---|---|
| Title and “In brief” | Open with the question of when agreement becomes costly. Introduce the bus example and preview both the diversity and factual accuracy measures. |
| §1 | Use the draft above. Move the newspaper screening counts into §5, where they explain how scenarios were found. |
| §§2–4 | Define familiarity, diversity within a situation, and similarity across situations. Retain the sensitivity formula and separate predictions for valid and false uses. |
| §§5–6 | Add the argument labels and comparisons. Keep the direct question, irrelevant edit, assigned position, and second model series as checks. |
| §§7–8 | Connect grader preferences to independently measured familiarity. Give the controlled intervention its own research question if funded. |
| §§9–10 | Explain how changing a decisive fact extends prior work on repeated arguments. Separate evidence of convergence from evidence that a claim is false. |
| §11 | Limit claims to the models, campus scenarios, and measured behavior. The study cannot establish lost stored knowledge, changes in human opinions, or society-wide effects. |
| §12 and appendix | Update the sample sizes, judge checks, statistical analysis, simulations, timeline, and cost before committing to the expanded design. The existing estimates cover the original protocol. |

## Priority if time is limited

Start with the full set of arguments in the existing paired editorials and the independent estimate of familiarity. These additions address the two biggest gaps in the theme paper. Next, prioritize the controlled training experiment if the paper aims to explain why convergence occurs. The multi-version scenarios can follow as a broader test.

If the results show weaker factual responsiveness without broader convergence, report that finding under the original model-analysis framing. If arguments converge while remaining accurate, describe the convergence and leave its practical cost open. The strongest evidence for harmful homogenization would be a pattern in which increasingly similar arguments across situations are accompanied by more frequent use of familiar claims that the local facts contradict.
