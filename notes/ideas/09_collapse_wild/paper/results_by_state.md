# Results paragraphs for each decision state

*Proposal 09, paper draft 1, written Dec 23, 2026, before any held-out outcome after the release exists. Companion to [paper_draft_1.md](paper_draft_1.md) and [09_explainer.md](09_explainer.md).*

The frozen rules decide the state of each test, and the paper must report whatever state is reached. This file drafts the paragraph for every state in advance, so that the wording is fixed before the results are seen and cannot drift toward a preferred story. After the run, pick the paragraph that matches the reached state, fill in the `[[TBD]]` values from the frozen run's output, and paste it into the Results paragraph of Study 1 or Study 3 and the first paragraph of the Discussion.

Every number already given here comes from development work, a simulation or the rewrite diagnostics, and is labeled as such. None is a held-out result.

## 1. Gate B1 (Study 1)

B1 decides whether novelty enters the field test. In each of the three test arms it needs AUROC of at least 0.75, precision of at least 0.70 and recall of at least 0.50 at the frozen thresholds, and in each 100-item arm a one-sided 90% lower bound on precision of at least 0.60.

### 1a. B1 passes

> Entity-grounded novelty passed gate B1 in all three test arms (Table 2). AUROC was [[TBD: AUROC in the pre-release, rewrite and post-release arms]], precision [[TBD: three values]] with one-sided 90% lower bounds of [[TBD: two values]] in the 100-item arms, and recall [[TBD: three values]]. The strongest simpler measure was [[TBD: name]], with AUROC [[TBD: value]]; novelty [[TBD: led it by X, or trailed it by X]]. The ablations show that [[TBD: the part whose removal cost the most AUROC]] matters most, and the most common errors were [[TBD: two leading failure modes from the labeled errors, for example claims spread over two sentences or missed aliases]]. Repeat labels agreed on [[TBD: share]] of 40 items, and the author and a local Qwen3 8B rating agreed on [[TBD: share]]. Novelty therefore enters the field test as a co-primary outcome.

*Source:* the benchmark run after the Dec 25 novelty commit (first two arms) and the frozen run after the labelling pause (third arm). If novelty passes but trails a simpler measure or a local judge by more than 0.05 AUROC, add: "Because [[TBD: judge]] led by more than 0.05 AUROC, we also scored a fixed field subsample with it as a secondary check; its estimate was [[TBD]]."

### 1b. B1 fails

> Entity-grounded novelty failed gate B1 in the [[TBD: arm or arms]] arm, where [[TBD: the criterion that failed and its value, for example precision 0.64 against 0.70]]. In the other arms it reached [[TBD: values]]. The strongest simpler measure, [[TBD: name]], reached AUROC [[TBD: value]]. The errors concentrate in [[TBD: failure modes]], which suggests that [[TBD: one plain sentence on why record-based novelty fails there, for example that follow-up stories add one detail to a sentence the record already holds]]. Under the frozen rules, the novelty tests T1b and T2 are gated and enter their families with p = 1, the newcomer comparison T5 is reported for grounding as a description, and the quote comparison T6 uses its simpler fallback score. The field test therefore answers RQ2 for grounding only.

*Development context to cite in either case (Cornell development, before any human label):* on constructed contrasts, excess similarity separated 295 model paraphrases of record sentences from 300 first reports of new events with AUROC 0.956 (MiniLM) and 0.961 (MPNet), against about 0.81 for trigram overlap and 0.46 for similarity to the placebo record alone. A failure on human labels would show that constructed contrasts overstate how well the measure handles real boundary cases.

## 2. The six states of a field test (Study 3)

The states are checked in this order: gated, not read, decline, rise, no effect, counts neither way. T1a is grounding and T1b is novelty, both in the period of less search (spring 2023 to spring 2024), relative to campus-beat news on the same campus and month.

### 2.1 Gated

*T1a* (if grounding fails its gate of precision 0.70 and recall 0.50 in either era):

> Grounding did not pass its validation gate: in the [[TBD: era]] labels its [[TBD: precision or recall]] was [[TBD: value]], below the frozen threshold of [[TBD]]. Under the frozen rules, T1a is gated and enters its family with p = 1. We report the estimate descriptively in Appendix [[TBD]] and draw no conclusion from it.

*T1b and T2* (if B1 fails): use paragraph 1b above and add:

> Because novelty did not pass B1, we do not report whether opinion added more or fewer new local statements relative to news. The estimate is shown for completeness in Appendix [[TBD]] and is not a result.

### 2.2 Not read (T2 and T7 only)

*T2:*

> T2 tests whether the opinion-to-news novelty yield fell from the period of less search to the period of more search. It is read only if the first stage shows a relative rise in AI-modified opinion text in both periods. The first stage rose by [[TBD: value and interval]] in less search and [[TBD]] in more search, so [[TBD: the condition that failed]] and T2 is not read. Its estimate appears in Appendix [[TBD]] as a description.

*T7:*

> T7 tests whether opinion lost campus distinctiveness relative to news once names are masked. It is read only if polish alone moves distinctiveness by less than half as much as drafting does. In the rewrites, polish moved it by [[TBD]] against [[TBD]] for drafting, so T7 is not read, because a fall could come from polish that changes no content.

### 2.3 Decline

*T1a:*

> Relative to campus-beat news, grounding in opinion fell by [[TBD: percent change, 100(e^β − 1)]] in the period of less search (campus t-test t = [[TBD]] with [[TBD: G − 1]] degrees of freedom, against a critical value of [[TBD: 4.30 for three campuses]]). The one-sided 97.5% limit that allows a straight-line trend in each campus was [[TBD]], below zero; the real contrast lay below every centered placebo contrast; and the raw count per piece, the samples without flashpoint topics, without high-crisis semesters and without the campus with recent gaps, and the news-based name reference all kept the sign. The decline survives a change in the slope of the pre-release trend of up to [[TBD: breakdown value]] per semester; at the registered allowance of 0.874 the 97.5% limit is [[TBD]] and the 90% interval is [[TBD]]. Opinion mentioned fewer documented campus entities per word than before, relative to news. Grounding measures reference to the record, so this result on its own says nothing about whether opinion added less.

*T1b:*

> Relative to campus-beat news, novelty in opinion fell by [[TBD: percent change]] in the period of less search (t = [[TBD]], critical value [[TBD]]). The straight-line limit was [[TBD]], the contrast lay below every centered placebo, and the decline held with the raw count, without flashpoint topics, without high-crisis semesters, without the campus with recent gaps, with a fixed-size record, with a news-only record, with a record thinned to the profile of missing articles and without the changed-number route. [[TBD, only if C3 failed: The decline also exceeds the polish floor of X.]] The breakdown value is [[TBD]], and at the registered allowance [[TBD: novelty's M]] the 90% interval is [[TBD]]. Split into its parts, [[TBD: share]] of the change comes from fewer eligible grounded sentences and [[TBD: share]] from a lower yield of new statements among them. Opinion put forward fewer new statements about documented campus entities than before, relative to news.

*Add when the news qualifier applies:* "News's own first stage [[TBD: rose by X / its corroborated share fell to X, below its pre-2022 level]], so we state this result only as a comparison with news and do not attribute it to AI use in opinion."

*Simulation context (simulation, Dec 23):* with three campuses, rule A returned a grounding decline in 29.5% of simulated worlds with a planted decline of 0.5 log points and in 78% with 1.0, and in 9.5% of worlds with a jump confined to news. A certified decline therefore implies a large relative change, and the news qualifier matters.

### 2.4 Rise

*T1a:*

> Relative to campus-beat news, grounding in opinion rose by [[TBD: percent change]] in the period of less search (t = [[TBD]]), and the trend, placebo and sign conditions of rule A held in that direction. The breakdown value is [[TBD]]. No row of the claim table names a grounding rise, so unless novelty also certifies a state, the headline comes from row 10 and the rise is reported as a finding about references to the record. It does not show that opinion added more, and it says nothing on its own about where the extra names came from. (Context for the discussion, not part of the result: in the drafting study, record passages raised grounding in all three local models; rewrite diagnostic.)

*T1b:*

> Relative to campus-beat news, novelty in opinion rose by [[TBD: percent change]] in the period of less search (t = [[TBD]]), and rule A held in that direction. The rise also held for statements later corroborated by independent news ([[TBD]]), after excluding the writer's own earlier articles from the record ([[TBD]]), and at the worst-case adjustment for model-supplied content ([[TBD]]). The breakeven share, the fraction of columns with model-supplied content at which the rise would vanish, is [[TBD]], above the frozen threshold of 37%. Opinion put forward more new statements about documented campus entities than before, relative to news. This is a result about written content; it does not show where the content came from.

*If a check fails:* "The contrast pointed upward, but [[TBD: the corroborated estimate / the estimate without the writer's own articles / the breakeven share]] did not support a rise, so the frozen rules do not call it one; the test counts neither way."

### 2.5 No effect

> T[[TBD]] showed no effect within the margin. The design had [[TBD: power]] power at the smallest effect of interest, [[TBD: value]] log points, and both the ordinary and the trend-robust 90% intervals ([[TBD]] and [[TBD]]) lay inside that margin. [[TBD, novelty only: The corroborated estimate was at least zero, the worst-case-adjusted and own-articles-excluded intervals fit inside the margin, and the breakeven share was [[TBD]], above 37%.]] Within the margin, opinion's [[TBD: grounding or novelty]] did not change relative to news.

*Context:* for grounding, the interim smallest effect is 0.003 log points (drafting with record passages at 10% adoption in Qwen3 4B; rewrite diagnostic), and no design with three to five campuses has 80% power at that size, so this state is out of reach for T1a. Use this paragraph only for a test whose power was shown in the second-freeze simulations.

### 2.6 Counts neither way

*T1a:*

> The grounding contrast in the period of less search was [[TBD: percent change]] (t = [[TBD]], 90% interval [[TBD]]), and none of the frozen states applies, so the test counts neither way. The data are compatible with a relative change in either direction of up to [[TBD: the interval bounds in percent]]. With three campuses, the design detects only large changes: in simulations it returned a decline in 29.5% of worlds with a planted decline of 0.5 log points and 78% with 1.0, while the realistic drafting modes at 10% to 30% adoption imply declines of a few hundredths of a log point (simulation and rewrite diagnostic). The result neither shows nor rules out a change of the size that realistic AI use would produce.

*T1b:*

> The novelty contrast was [[TBD]] (t = [[TBD]], 90% interval [[TBD]]), and the test counts neither way. [[TBD: if a condition of rule A failed, name it, for example "The campus t-test rejected, but the contrast did not lie beyond every centered placebo."]] The largest relative decline compatible with the data is [[TBD]]; under the three calibration assumptions of the plan, that corresponds to at most [[TBD: share, or "no informative share" if above 100%]] of columns written with content-generating help.

## 3. Headlines from the claim table

Read from row 1 down and use the first row that matches. "Decline", "rise" and "no effect" mean certified states.

| Row | When | Headline sentence for the abstract and introduction |
|---|---|---|
| 1 | No relative first-stage rise in less search | "Model-style wording did not rise in opinion relative to news, so we describe the post-release changes without attributing them to AI; the largest decline compatible with the data is [[TBD]]." |
| 2 | Primary and newcomer designs conflict | "The comparison of all opinion with news and the comparison of new writers point in opposite directions, so the field evidence is conflicting and we make no causal claim." |
| 3 | T1a declines and T1b rises | "Opinion referred to fewer documented campus entities but made more new-looking statements about them, relative to news; corroboration supports [[TBD]] of the new statements." |
| 4 | T1b rises | "Relative to news, student opinion put forward more new statements about documented campus entities after ChatGPT." |
| 5 | T1a and T1b decline | "Relative to news, student opinion referred to less of the campus record and added less to it after ChatGPT." |
| 6 | T1b and T2 decline, T1a does not | "Relative to news, opinion added less after ChatGPT, and the yield of new statements fell further once assistants could search, a pattern consistent with recycling of retrieved content or with better-informed models; grounding [[TBD: state]]." |
| 7 | T1b declines, T1a does not | "Relative to news, student opinion added fewer new local statements after ChatGPT; grounding [[TBD: state]]." |
| 8 | T1a declines | "Relative to news, student opinion referred to fewer documented campus entities after ChatGPT; novelty [[TBD: state]]." |
| 9 | T1a, T1b and T6 show no effect | "Within the margins, opinion's grounding, opinion's novelty and the novelty of students' spoken quotes did not change relative to news." (Out of reach for grounding at the interim margin.) |
| 10 | Otherwise | "The field evidence is inconclusive: the campus estimates range from [[TBD]] to [[TBD]], and the data are compatible with changes of up to [[TBD]] in either direction." |

**Qualifiers that apply across rows.**

- If news's own first stage rises, or its corroborated share falls below its pre-2022 level: "This is a comparison with news; we do not attribute it to AI use in opinion."
- If T6 declines: "Separately, students quoted in news made fewer new statements about documented entities than faculty and administrators quoted in the same articles, which fits a change in what students know as well as in what they write." Report it as its own finding; it does not explain a section-relative decline.
- If T7 declines: "Opinion also became less distinctive to its campus once names are masked, a form of homogenization whose mechanism this design leaves open."

## 4. Sentences that hold in every state

- "Studies 1 and 2 stand apart from the field result: Study 1 reports whether record-based novelty agrees with a human reader, and Study 2 reports what local models do with a writer's statements when given the campus record."
- "These results describe aggregates of published text. They make no claim about any person's use of AI, and the measures are not valid for judging one article."
- "All field numbers come from a single run of code frozen before any outcome after the release was computed at the held-out campuses; development, simulation and rewrite numbers are labeled as such."
