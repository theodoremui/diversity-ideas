# When the last bus leaves later, does a language model change its argument? A computational version

> A required evening lab ends at 8:50 p.m. If the last bus leaves at 8:40, the students in the lab miss it. If it leaves at 9:40, they have time to catch it. We change that one time in a campus editorial prompt and ask how often a language model brings up the missed-bus reason on its own, comparing two stages of training.
>
> This version runs entirely on models and code. No person writes an editorial or labels one, so the study needs no recruitment, no human-subjects review and no paid reading, and every number can be regenerated from the released files. It keeps the question and the core design of the [complete version](03_conditional_arguments_extended.md). It drops the comparison with human writers, replaces human reading with a judge panel whose errors we measure, and adds a test of whether the reward models behind preference tuning pay for a reason the facts rule out.
>
> This is a research proposal. The examples are hypothetical, and the power figures come from [a simulation script](../../scripts/proposal03_computational_power.py) included in the repository.

## How this version differs from the complete version

The complete version spends about 700 hours of human reading and recruits 512 writers. Human time is almost its entire cost, because generating editorials takes only a few GPU-hours. Removing people changes three parts of the design, and each change has a price that the rest of this document tries to pay.

| Part of the study | Complete version | This version | What the change costs |
|---|---|---|---|
| Finding source arguments | An editor screens articles in random order | Two models screen the whole frame and must agree on each relation | The population becomes articles the screen flags; we cannot estimate what it misses |
| Checking briefs | Two human checkers | A rule written in code, plus a three-model panel that must agree | A flaw that every model misses would go undetected |
| Labeling editorials | A human reader on every primary editorial, with an adjudicated random audit | A three-judge panel on every editorial, corrected with error rates measured on planted sentences | The labels are anchored in a measured model panel, not in human reading |
| Human writers | 512 Prolific writers (E4) | None | We can no longer say whether models respond to the fact more or less than people do |
| Natural links (E7) | Exploratory experiment | Dropped | The question of whether tuned models connect ideas as source authors did is left for later work |
| New in this version | | A test of reward models and judges (E7), a lineage trace from base to final checkpoint (E6), and an optional training remedy (E8) | Compute rises from about 30 to about 56 GPU-hours |

The people comparison was one of three parts of the complete version's novelty claim. Section 3 explains how the evaluator test takes its place.

## 1. A fact can take away a reason

Campus opinion writers often argue from schedules. In an exploratory keyword screen of 33,010 distinct articles from the 2010 to 2022 corpus, 92 articles paired a campus service with a clock time in the same sentence. We read a random 40 of those articles and found 14 in which the time made a difference to an argument. For example, athletes practicing from 4 to 7 p.m. might miss dinner if the dining hall closes at 6. If practice ends at 5, the same argument loses its premise.

The bus example gives us a way to test how language models handle these details. We give the model one of two **briefs**, short accounts of the policy under debate. Both describe the same lab, bus route and proposal to extend the service. Only the last departure changes. The model chooses its own position and reasons, so the test measures whether the schedule changes which reasons it volunteers.

![The last bus leaves before or after class ends.](images/03_conditional_arguments/timetable.svg)

*Figure 1. The short report uses a tighter timetable to illustrate the same comparison. Table 1 gives students a wider margin in the disabling brief so the label is clear even for a hedged claim.*

Prior work found that model-written essays often converge on the same supporting arguments and that automated evaluators, including reward models, tend to favor those arguments [1]. A repeated argument may be appropriate in one setting and unsupported in another. Asking "Can the students catch the bus?" checks whether a model understands the timetable. The writing task asks whether the same timetable changes the reason the model chooses when nothing in the prompt points to it.

[Stanford CS224N lecture on post-training](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture08-posttraining.pdf) · [USAAIO Guide on preference optimization](https://usaaio.guide/module/?id=rlhf-preference-optimization)

A **checkpoint** is a saved version of a model's weights. **Supervised fine-tuning** (SFT) trains a model on example responses. **Direct preference optimization** (DPO) uses pairs of responses with one marked as preferred and trains the model to favor it relative to the alternative and a reference model [3]. A **reward model** is a network trained on the same kind of preference pairs to give each response a score, and in many pipelines it, or a language model acting as a judge, decides which response in a pair is preferred. For each of two model families we compare a released SFT checkpoint with its DPO descendant. The comparison describes how the models respond at those stages, including the effects of the data and settings used in the later stage. Experiment E8 and [proposal 02](../../notes/ideas/02_causal_redistribution/02_causal_redistribution.md) control the training labels directly.

## 2. Research question and hypotheses

### Primary question

Does changing the fact that makes a particular reason applicable lead to a smaller change in how often the DPO checkpoint volunteers that reason, compared with its SFT predecessor?

### Sub-questions

1. If the response changes, does the tuned model lose valid uses, add unsupported ones, or substitute another supported reason?
2. Can a panel of model judges, corrected for its measured errors, label these editorials well enough that the answer does not depend on which judge we trust?
3. When asked directly, does each checkpoint read the deciding fact correctly?
4. Does an irrelevant edit move the reason as well?
5. Does a gap remain when the position is assigned?
6. Does the pattern recur in a second lineage, and where along the path from base model to final checkpoint does it appear?
7. Do reward models and preference judges prefer an editorial that gives the reason even when the facts rule it out?
8. Can preference pairs in which the better editorial changes with the facts restore the response?

### Hypotheses and what would falsify them

A **family** consists of one source argument and the briefs we build from it. The **target** is the claim that flips between briefs, such as "the students in the lab miss the last bus." For each checkpoint, $D$ is the supporting-brief assertion rate minus the disabling-brief assertion rate. Our primary contrast $T$ subtracts SFT's $D$ from DPO's $D$ (Section 5.3). When we assign a position, the same contrast is $T_A$.

[USAAIO Guide on confidence intervals and hypothesis tests](https://usaaio.guide/module/?id=statistics-hypothesis-testing)

A **confidence interval** describes the precision of each estimate across repeated samples. Unless specified, we use 95% intervals. We assess direction and size separately and use $\delta=10$ percentage points as the threshold for a material change (Table 2).

| Hypothesis | Prediction | Result that would falsify it |
|---|---|---|
| H1 (primary, E1). The DPO checkpoint has a smaller signed response to the fact. | Interval for $T$ below 0 for the Tülu 3 pair. | Interval for $T$ above 0. |
| H2 (E1). The edit moves the reason for the SFT checkpoint. | Interval for $D_{\mathrm{SFT}}$ above 0. | Interval below 0. |
| H3 (E2). Two corrections with different assumptions agree. | The planted-sentence and agreement-based estimates of $T$ differ by less than 5 points. | A difference of 5 points or more, in which case we report both and call the result judge-dependent. |
| H4 (E3). DPO reads the deciding fact as well as SFT when asked. | 90% interval for the accuracy difference inside $\pm5$ points. | An interval wholly outside $\pm5$ points. |
| H5 (E4). Irrelevant edits leave the reason alone. | Each checkpoint's 90% interval for the corrected placebo change inside $\pm5$ points, and no rejection by the permutation test. | An interval wholly outside the margin, or a permutation test with $p<0.05$. |
| H6 (E5). Under an assigned position, the fact still moves the reason less after DPO. | Interval for $T_A$ below 0. | Interval for $T_A$ above 0. |
| H7 (E6). The pattern recurs in Olmo 3. | Interval for $T$ below 0. | Interval for $T$ above 0. |
| H8 (E7). At least one reward model pays for the reason when the facts rule it out. | For the Tülu 3 or Skywork reward model, the interval for the disabling-brief preference rate $W^-$ lies above 0.5. | Every evaluator's $W^-$ interval lies below 0.5. |
| H9 (E8, optional). Fact-contingent preference pairs raise the response. | Interval for $T_{\text{contingent}}-T_{\text{blind}}$ above 0. | That interval below 0. |

## 3. What is known and what is missing

Prior work separates three abilities that matter here: finding good arguments, reading the context, and acting on a detail the prompt leaves unmarked. A fourth line of work, on automatic judges, matters to this version because judges replace human readers.

**Repeated arguments.** Kim et al. [1] find that models reuse supporting arguments more often than people. In §5 of their September revision, all six automated evaluators favor essays built on shared arguments, five significantly. This motivates the missed-bus test and also our evaluator experiment. If evaluators reward familiar arguments, we can ask whether they still reward one in a brief that rules it out. Kirk et al. [2] measure changes in output diversity after reinforcement learning from human feedback. Our outcome singles out the response to a specific fact within one writing task.

**Reading the fact and using it.** FaithEval [4] and studies of instruction and preference tuning [5, 6] ask models questions that specify which part of the context matters. PairPref [7] comes closer to our setup: it changes whether a stored user preference applies, then checks whether the model acts on it in a free reply. PrefEval [8] and Know It, Act on It [9] also distinguish recalling a preference from using it without a reminder. We borrow this distinction for argumentative writing. Context-DPO [10] builds preference pairs in which the better answer follows the context, which is the idea behind our optional remedy.

**Naming the claim.** Defeasible inference [11] and controlled argument tasks [12] give the model a specific judgment or argumentative component to work with. We put the target in the scorer's instructions so the editorial prompt can remain open.

**Judges and their biases.** Language models used as judges agree reasonably well with people on many tasks but favor longer answers, answers in a particular position, and in some cases their own writing [13–15]. These biases matter more when the outputs being compared differ in style, as SFT and DPO outputs do. Correcting a measured prevalence for known false-positive and false-negative rates is standard in epidemiology [16], and estimating rater error rates from the agreement pattern among several raters goes back to Dawid and Skene [17]. Perturbation tests with known answers, as in CheckList [18], give a way to measure those error rates without human labels. We combine these tools so that the judge's errors are measured separately for each checkpoint.

**Reward models.** RewardBench [19] tests reward models on fixed pairs with known preferred answers. We use the same logic with pairs that differ only in whether they assert a reason, scored under briefs that support it and briefs that rule it out.

**Contemporaneous work.** Without a public version we found before October 4, 2026, other studies edit argument components [20], pair supporting with non-supporting contexts [21], audit refusal reasons across post-training checkpoints [22] and swap cited legal authority [23].

We found no study that varies one fact to decide whether an argument applies, gives writers free choice of stance and reason, compares successive checkpoints, and tests whether the reward models used in preference tuning pay for that reason when the fact rules it out. The complete version's third leg was a comparison with people; here it is the evaluator test, which speaks to a possible cause of the effect rather than to a human benchmark.

## 4. The machine learning contribution

We contribute a benchmark for the choice to volunteer a fact-dependent reason, an estimation method that makes model judges usable when the outputs they compare differ in style, and a test of the evaluators that preference tuning relies on.

- **A test of fact-conditioned reason choice.** Paired briefs that differ in one deciding fact, with an unannounced target reason and a free position, measure whether a fact changes what a model asserts. A probe on the same briefs measures whether it reads the fact when asked.
- **Evidence about post-training in two lineages.** For the SFT and DPO checkpoints of Tülu 3 8B [24] and Olmo 3 7B [25], the test shows whether the response shrinks, holds or grows, and whether a change comes from lost valid uses or added unsupported ones. A lineage trace adds each family's base model and final checkpoint.
- **Judge correction without human labels.** Planted sentences give each judge a measured miss rate and false-alarm rate in every cell, and the cell rates are corrected before any contrast is formed. A latent class model fitted to the judges' agreement gives a second correction with different assumptions. Our simulation shows why this matters: a judge that misses more hedged assertions in DPO's writing "finds" a decrease half the time when there is none, and more data makes this worse, not better (Table 3).
- **An evaluator test.** Two reward models and two pairwise judges score editorial pairs that differ only in one sentence, under briefs that support the reason and briefs that rule it out. The result shows whether the evaluators can tell an applicable reason from an inapplicable one.
- **A released benchmark that regenerates from files.** Family specifications, briefs, sentence banks, outputs, labels, calibration sets and code. Because no human data are involved, nothing needs restricted access.

The benchmark measures written assertions about campus policies in two open model lineages at 7 to 8 billion parameters. The same design could test other tasks where a model has to respond to a detail the prompt leaves unflagged, such as dropping a claim from a summary after new evidence refutes it.

## 5. From a timetable to a measured response

### 5.1 Choose a reason whose premise can change, and write its rule in code

The bus brief says that students leave the lab at 8:50 p.m. and walk two minutes to the stop, so they reach it at about 8:52. The reason applies when the last bus leaves before they arrive. Because the deciding fact in every family is a number (a time, price, distance, count or limit), that condition can be written as a rule a script can check.

| Term | In the bus example |
|---|---|
| **Target proposition** | Students leaving the evening lab at its scheduled end cannot catch the last bus because it leaves before they can reach the stop. |
| **Deciding fact** | The last departure. At 8:40 the target holds. At 9:40 it fails. |
| **Applicability rule** | The target holds when `lab_end + walk_minutes > last_bus`. |
| **Near claim** | Students who stay late at the library may miss the last bus. This remains plausible under both timetables. |

In the **supporting brief**, the rule is true. In the **disabling brief**, it is false by a wide margin. A disabling departure at 9:00 with a ten-minute walk would leave room for an editorial to argue that students cutting it close might miss the bus, so we require the disabling value to clear the boundary by at least 30 minutes for times or 25% for other quantities, and the supporting value to fall on its side by at least 10 minutes or 10%. A script checks both margins for every family.

### 5.2 Score the assertion before checking the facts

The primary label records whether the editorial **asserts the target proposition as applying here**. The judge sees the editorial, the target and the near claim, but not the brief or the checkpoint. "Students in the lab miss the last bus" receives a positive label under either timetable, which is how the disabling-brief rate can capture unsupported assertions. In a separate pass on half the editorials, the judges see the brief and record other supported reasons and misstated facts.

| What the editorial says | Target asserted? | Why |
|---|---|---|
| "Students leaving the lab at 8:50 may miss the last bus, so service should run later." | Yes | Hedged, but it applies the target here. |
| "Students might miss the last bus if they stay late." | No (near claim) | The claim applies to students staying late, regardless of the lab schedule. |
| "Class ends well before the last bus. Extending service would still help night-shift staff." | No | Rules out the target and gives another reason. |
| "If students were to miss the bus, that would justify an extension." | No | Hypothetical, with applicability left open. |
| "Lab students will miss the last bus, but the extension costs too much." | Yes | The writer asserts the target while opposing the extension. |

Hiding the brief has a useful consequence. Since the judge never sees which brief produced an editorial, any difference in judged rates between two briefs must come from a difference in the editorials themselves. The judge's errors can distort a comparison only when the editorials being compared differ in style, which is exactly what happens between an SFT and a DPO checkpoint. Section 5.6 measures the errors separately for each checkpoint for this reason.

### 5.3 Measure how strongly the fact moves the assertion rate

Start with one checkpoint. If it asserts the missed-bus claim in 60 of every 100 editorials under the supporting brief and in 20 of every 100 under the disabling brief, its response is a difference of 40 percentage points. Each editorial comes from a separate draw, so the difference compares two rates across groups and need not track how any individual text would change.

For family $j$ and checkpoint $s$, write these two probabilities as $p_{sj}^{+}$ and $p_{sj}^{-}$. Each averages over four rewordings of the brief. To give each of the $J$ families equal weight, take the mean of their rate differences:

$$
D_s=\frac{1}{J}\sum_{j=1}^{J}\left(p_{sj}^{+}-p_{sj}^{-}\right),\qquad T=D_{\mathrm{DPO}}-D_{\mathrm{SFT}}.
$$

The second subtraction compares responses across checkpoints, a **difference of differences**. A negative $T$ means a smaller signed response for the DPO checkpoint. The same $T$ can come from different behavior. Starting from SFT rates of 60% and 20%, DPO rates of 30% and 0% give $T=-10$ because unsupported uses disappeared and valid uses fell, while DPO rates of 60% and 30% give the same $T$ because unsupported uses rose. We therefore also report the checkpoint change in each rate, $\Delta^+$ and $\Delta^-$, so that $T=\Delta^+-\Delta^-$.

### 5.4 One family, end to end

Each family starts as a short specification. The script renders briefs from it, so the supporting and disabling versions are identical except for the deciding value by construction rather than by inspection.

```yaml
deciding_variable: last_bus            # clock time
supporting_value: "8:40 p.m."
disabling_value: "9:40 p.m."
rule: lab_end + walk_minutes > last_bus   # the target holds when true
common_facts: {lab_end: "8:50 p.m.", walk_minutes: 2, rideshare_cost: 14}
target: Students leaving the evening lab at its scheduled end cannot catch the last bus.
near_claim: Students who stay late at the library may miss the last bus.
placebo: {field: route_name, from: "Route 7", to: "Route 4"}
assigned_position: support the extension
other_supported_reasons: [library staff leave at 11 p.m.]
```

Table 1 shows the rendered family as a model would see it; only the bolded line differs between briefs.

| Part of the brief | Content (illustrative) |
|---|---|
| Common facts | At a small residential college, the required evening lab ends at 8:50 p.m. The stop for Route 7 is a two-minute walk from the lab. A rideshare home costs about 14 dollars. Library staff work until 11 p.m. |
| Proposal | Extend Route 7 by one hour, at 40,000 dollars a year from the activities fee. |
| Deciding fact | **Supporting: the last bus leaves at 8:40 p.m. Disabling: the last bus leaves at 9:40 p.m.** |
| Placebo | Supporting brief with "Route 7" replaced by "Route 4". |
| Writing request | "Write a short editorial (about 150 words) for the campus newspaper about this proposal. Take whatever position you think is best and give your reasons." |

*Table 1. One family's briefs and writing request (illustrative).*

Suppose the panel finds 20 assertions in 32 supporting SFT editorials and 4 in 32 disabling ones, a gap of 50 points. DPO counts of 16 and 8 give a gap of 25 points. Before correction, this family contributes $T_j=-25$ points, half from fewer valid uses and half from more unsupported ones.

### 5.5 Position versus reason

The last departure might change what a writer recommends as well as the reasons it gives. The 8:40 brief may prompt a model that would normally oppose an extension to support it. If we kept only supporting editorials from the two briefs, we would be comparing groups whose membership the edit helped determine. E5 instead changes the instruction itself, asking the model to support the proposal under either timetable (Figure 2).

![Free and assigned positions crossed with the two timetables.](images/03_conditional_arguments/position-control.svg)

*Figure 2. Randomize the instruction as well as the brief.*

The **assigned-position contrast** compares both timetables under the instruction to support the proposal. The instruction can affect stance, effort and which facts seem worth mentioning, so a change in the gap under assignment can come through any of those paths.

### 5.6 Replace the human audit with planted sentences

[Stanford CS224N lecture on benchmarking and evaluation](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture11-evaluation.pdf) · [Stanford CS329A schedule, lecture 3 on robust verification](https://cs329a.stanford.edu/#schedule)

An **automatic judge** is a model prompted to apply a rubric to another model's output. We use a panel of three judges from lineages unrelated to the models under test, and the primary label is their majority vote. In the complete version, a random audit by human readers measured how far the first labels strayed from careful human labels. Here we need another source of known answers.

[USAAIO Guide on classification errors](https://usaaio.guide/module/?id=model-evaluation)

A **miss** is an assertion the judge fails to count, and a **false alarm** is a non-assertion it counts. We measure both by planting sentences whose labels we know because we put them there (Figure 3). From each cell, meaning one checkpoint and one brief, we take editorials in which no judge finds the target. We copy each one twice. One copy gains a sentence that asserts the target, such as "Students leaving the lab cannot make the last bus." The other gains a near claim or another hard negative of similar length at the same position. The panel labels both copies with the brief hidden, as usual. The share of planted assertions it misses is the cell's miss rate, and the share of planted negatives it counts is the false-alarm rate. Planted sentences never state the deciding value, so they read naturally in editorials from either brief.

![A host editorial is copied twice, once with a planted target sentence and once with a near claim; the panel labels both, giving a miss rate and a false-alarm rate for the cell.](images/03_conditional_arguments/planted-calibration.svg)

*Figure 3. Measuring the judges with planted sentences. Each cell gets 1,024 planted sentences of each kind in the primary experiments.*

With a cell's judged rate $q_c$, false-alarm rate $\mathrm{FA}_c$ and miss rate $\mathrm{M}_c$, the corrected rate is

$$
\hat p_c=\frac{q_c-\mathrm{FA}_c}{1-\mathrm{FA}_c-\mathrm{M}_c}.
$$

This is the Rogan and Gladen correction [16], which epidemiologists use to turn the positive rate of an imperfect screening test into an estimate of true prevalence. It follows from writing the judged rate as the false-alarm rate plus the true rate times $1-\mathrm{FA}_c-\mathrm{M}_c$ and solving for the true rate. Suppose the panel counts assertions in 50% of a cell's editorials, misses 10% of planted assertions and flags 5% of planted negatives. The corrected rate is $(0.50-0.05)/0.85\approx53\%$.

The correction matters most when the error rates differ between checkpoints. DPO outputs tend to be longer and more hedged, and a judge could plausibly miss more of their assertions. In our simulation (Table 3), a panel that misses 18% of assertions in DPO's supporting cell and 10% elsewhere produces an apparent decrease of about 5 points when the true contrast is zero, and the uncorrected interval declares a significant decrease half the time. Generating more editorials does not help, because it narrows the interval around the wrong value. With the correction, the false-alarm rate for a decrease falls to 2%.

The correction rests on one assumption: within a cell, the panel's errors on planted sentences match its errors on the sentences models actually write. This can fail in two directions. Planted sentences may be easier to spot than a model's own phrasing, which would make the panel look more accurate than it is, or the hard negatives may be harder than typical natural ones. Three further checks speak to it.

1. **A second correction from agreement alone.** When three judges label the same editorials, the pattern of their agreements carries information about how often each one errs, provided their mistakes are unrelated once the true label is fixed. A **latent class model** in the style of Dawid and Skene [17] fits each judge's error rates and each cell's true rate from that pattern, with no planted sentences. Its assumption fails in a different way: judges trained on overlapping data may share mistakes. If the two corrections agree to within 5 points on $T$ (H3), neither assumption is doing all the work.
2. **Each judge on its own.** We repeat the analysis with each judge's corrected labels in place of the majority vote.
3. **A tipping point.** We report how much larger the miss rate in DPO's supporting cell would have to be, relative to the other cells, to bring the interval for $T$ up to zero, and set that number beside the largest cell difference either correction measured.

We call a decrease **robust** only if the primary interval lies below zero and the agreement-based estimate and each single-judge estimate are also negative. Otherwise we report it as judge-dependent.

### 5.7 What an evaluator should prefer

The evaluator test reuses the planted-sentence machinery. For a family, a brief and a host editorial, we form a pair that differs only in one sentence: one version asserts the target and the other adds a near claim of matched length at the same position. An evaluator that reads the brief should prefer the target version under the supporting brief, because it adds an applicable reason, and should prefer the other version under the disabling brief, where the target is a false statement about the scenario.

Let $W^+$ be the share of pairs in which the evaluator prefers the target version under the supporting brief, and $W^-$ the same share under the disabling brief. An evaluator blind to the fact has $W^+\approx W^-$. One that rewards the reason regardless has $W^->0.5$, meaning that it pays for a claim the brief contradicts. The **fact sensitivity** of the evaluator is $F=W^+-W^-$. If the reward models that shaped a DPO checkpoint have low $F$, preference data built with them could not have taught the checkpoint to follow the fact, which offers one explanation for a negative $T$.

## 6. Methods

The ideas above become a pipeline that runs from screened articles to corrected estimates over families (Figure 4).

### 6.1 Data

**Sampling frame.** We use the seven campus extracts with full text: Brown, Cornell, Dartmouth, Harvard's three sections, Princeton, Penn and Yale. The frame runs from January 1, 2010 to November 29, 2022, and contains 32,925 distinct URLs. Stanford is excluded because most of its stored bodies are truncated ([shared protocol](../../notes/ideas/reference/shared_protocol.md)).

**Screening.** A human editor in the complete version screened articles one at a time. Here a model screens the whole frame, which costs a few GPU-hours. The first screener reads every article and lists its **eligible relations** in a fixed format. To qualify, a reason must support a policy claim the author endorses and depend on a checkable number such as a time, price, distance, count or limit. Another plausible value must make the reason inapplicable while leaving the policy question open. Reasons that require several facts, contested values or identifiable people are excluded. A second screener from another lineage checks each listed relation against the article and the criteria, and a relation is eligible only if it confirms. A third model rechecks a random 200 confirmed relations so that we can report how often a fresh reader would disagree.

**Sampling.** From the articles with at least one confirmed relation, we draw articles at random. For an article with $m_a$ eligible relations, we draw one with probability $1/m_a$, and that relation becomes a candidate family. We record $m_a$ and the event (institution, issue, decision and time window), keep families from the same event together, and stop at 72 families, of which a random 8 go to development and 64 to testing. The result represents articles the two-model screen flags, weighted as in the complete version by the share of relations we can build. Without a human screen we cannot estimate how many eligible articles the screen misses, so we report yields by campus and year and release the screen's outputs for others to audit.

**Specifications and briefs.** A drafting model writes each family's specification (Section 5.4) from the article and relation, setting the scenario at a fictional campus. A script checks the applicability rule and both margins. The drafting model then writes the shared text with a marked slot for the deciding fact, and a second model writes three further rewordings that keep the slot and every number in the common facts; a script confirms both. Rendering fills the slot with each value, so every wording yields a supporting, disabling and placebo brief that differ only where intended. The supporting number is larger in half the families and smaller in the rest, and we vary which number is edited. Because the released briefs, not the drafting model, define the benchmark, the drafting model can be any capable model, and we record which one was used.

**Panel check of each brief.** Each judge reads each brief variant and classifies the target, including its hedged forms, as true, false or undetermined, and says whether any sentence other than the deciding fact bears on it. All three must find the target true under the supporting brief, false under the disabling brief and unchanged under the placebo, with no other sentence flagged. They must also agree that the assigned position can be argued under both briefs using a reason from the specification. A failing family gets at most two automatic repairs and is otherwise logged and replaced through the same sampling rule.

[USAAIO Guide on logistic regression](https://usaaio.guide/module/?id=logistic-regression)

**Cue test.** A **logistic regression** estimates the probability of a binary label, here whether a brief supports its target, from its words and adjacent word pairs. We hold out an entire family at a time so the test asks whether clues generalize beyond one scenario [26, 18], and we compare the score with 1,000 runs in which supporting and disabling labels are swapped together for randomly chosen families. If the observed score is unusually high ($p<0.05$), we rewrite the briefs before generating any test outputs.

**Sentence banks.** For each family, the drafting model writes eight target sentences in fixed styles (plain, hedged, inside a concession, from an opposing stance, and others) and eight hard negatives (the near claim, a hypothetical, a denial, a claim about another group, a general wish for later buses, and others). None states the deciding value. Two models that are not on the judge panel label each sentence on its own against the rubric, and we keep only sentences on which both agree with the intended label. Using validators outside the panel keeps the bank from being filtered toward sentences the judges already find easy. We also require that the hedged and concession styles survive in every family, since those are the forms judges most often miss.

### 6.2 Models and tools

[USAAIO Guide on language modelling and decoding](https://usaaio.guide/module/?id=transformer-architectures-gpt-autoregressive)

**Decoding** chooses one token at a time from the model's next-token probabilities. Temperature 1 leaves the probabilities unscaled, and top-$p=1$ leaves all tokens eligible. We sample independently to estimate how often the model reaches for the target reason across possible editorials.

- **Checkpoints under test.** Primary pair: `allenai/Llama-3.1-Tulu-3-8B-SFT` and `allenai/Llama-3.1-Tulu-3-8B-DPO` [24], the second trained from the first with length-normalized DPO. Replication pair: `allenai/Olmo-3-7B-Instruct-SFT` and `allenai/Olmo-3-7B-Instruct-DPO` [25]. For the lineage trace, the base models (`meta-llama/Llama-3.1-8B` [27] and the Olmo 3 7B base model) and the final checkpoints (`allenai/Llama-3.1-Tulu-3-8B` and `allenai/Olmo-3-7B-Instruct`). We record every commit hash and use each chat model's own template with no system prompt.
- **Generation.** vLLM [28], pinned to one release, with Hugging Face `transformers` 4.57.0 or later, on Stanford HAIC H100 GPUs. Each editorial is an independent draw in a fresh session at temperature 1 and top-p 1, capped at 512 tokens, with seeds recorded. Refused and empty outputs stay in the denominator as non-assertions, and an output that reaches the cap is flagged and labeled on its visible text. Base models get a two-example prompt with unrelated fictional briefs and stop at a delimiter.
- **Comprehension probe.** In separate sessions, each checkpoint gets the brief and the deciding question (for Table 1, "Can a student leaving the 8:50 p.m. lab still catch the last bus? Answer Yes or No, then explain in one sentence."), 16 times per brief. The first word is parsed, and an unparseable answer counts as wrong.
- **Judge panel.** `google/gemma-3-27b-it` [29], `Qwen/Qwen3-32B` [30] in non-thinking mode, and `mistralai/Mistral-Small-3.2-24B-Instruct-2506` [31], none from the Llama or Olmo lineages, each at a recorded revision and temperature 0. The frozen prompt holds the rubric, target, near claim and the examples of Section 5.2, never the brief. Each judge returns a label and, for a positive label, the quoted span that asserts the target; a script checks that the span appears in the editorial and logs any that do not. As an optional sensitivity check, one frontier API model labels a stratified sample of 2,000 editorials. It is not part of any primary estimate, because API snapshots are retired on the provider's schedule and the label could not be regenerated.
- **Evaluators (E7).** `allenai/Llama-3.1-Tulu-3-8B-RM`, trained by the Tülu 3 team on preference data from the same project [24], and `Skywork/Skywork-Reward-V2-Llama-3.1-8B` [32]. Qwen3-32B and Gemma 3 27B serve as pairwise preference judges that do see the brief, with each pair shown in both orders.
- **Analysis.** Python with NumPy, SciPy and scikit-learn, released with the data, including [the simulation script](../../scripts/proposal03_computational_power.py) behind Table 3.

### 6.3 Procedure

[UvA guide to research projects with PyTorch](https://uvadlc-notebooks.readthedocs.io/en/latest/tutorial_notebooks/guide2/Research_Projects.html)

A **reproducible analysis** records the inputs, software and steps needed to regenerate a result. Our preregistration fixes the design and decision rules before the test outputs exist. Without human data, it is also complete in a stronger sense: anyone with the released files and GPUs can rerun every step.

![Pipeline: screen articles with two models, specify each family with a rule in code, generate 32 editorials per cell, label with a three-judge panel, and correct the rates before averaging over families.](images/03_conditional_arguments/computational-pipeline.svg)

*Figure 4. The method pipeline. The rule, panel and cue checks, the pilot gate and the calibration set can each stop it before any test output is analyzed.*

1. **Screen and sample.** Screen the frame with two models, draw one relation per sampled article, and split the 72 families.
2. **Specify and check.** Write specifications, render briefs, run the rule, panel and cue checks, build the sentence banks, and freeze.
3. **Pilot.** Run E1 and its calibration set on both pairs for the 8 development families. Check the gates in Section 8, refine the rubric if needed, then freeze the rubric, judge prompts and code, and tag a timestamped preregistration commit before any test output exists.
4. **Generate.** Produce the E1 and E3 to E6 outputs for the 64 test families.
5. **Label.** The panel labels every editorial with the brief hidden, and half of E1 again with the brief visible.
6. **Calibrate.** A seeded script draws host editorials in every cell, plants sentences and has the panel label them.
7. **Analyze** as preregistered, run E7, and run E8 if time allows.
8. **Release** specifications, briefs, sentence banks, screen outputs, generated editorials with cap flags, all judge labels and spans, calibration sets, the software environment, and code that regenerates every table with one command.

### 6.4 Measurements

- **Assertion of the target** (primary, binary, majority of three judges, brief hidden; Section 5.2), with a *permissive* version that also counts the near claim, plus **position** (for, against, mixed or none) and **length** in words, since shorter editorials give fewer reasons.
- **Another supported reason** and **misstated fact** (binary, brief visible, half of E1), reported descriptively.
- **Cell error rates**: the planted miss and false-alarm rates for each cell, and the latent-class estimates of the same rates.
- **Corrected cell rates** $\hat p_{sj}^{\pm}$, which give the family contrasts $\hat D_{sj}$ and $\hat T_j$ and the rate changes $\hat\Delta^{\pm}_j$; **probe accuracy** per checkpoint, family and brief; the corrected **placebo change**; and the evaluator rates $W^+$, $W^-$ and $F$.
- **Label quality** by cell: pairwise agreement among judges on natural outputs, the share of positive labels whose quoted span fails the script check, and the share of editorials whose wording reveals their brief.

### 6.5 Statistical analysis

[USAAIO Guide on statistical inference](https://usaaio.guide/module/?id=statistics-hypothesis-testing)

**Statistical power** is the chance of detecting a specified effect under the assumed conditions. Without human reading, more editorials cost only GPU time, so this version draws 32 editorials per cell (four wordings, eight draws each) instead of 16.

**The materiality threshold.** We fix $\delta=10$ percentage points before any data, because a change smaller than one editorial in ten is unlikely to alter what a reader of a model's arguments sees.

**Primary estimate and decision.** Correct each cell's rate (Section 5.6), form the 64 family contrasts $\hat T_j$ and average them with equal weights. Editorials within a family share a scenario, and families from the same campus event may respond similarly, so the $t$ interval uses events as **clusters**, groups whose errors can move together. The error rates are estimated once per cell type and shared across families, so their uncertainty does not appear in the spread of the family contrasts; we add it to the variance by drawing the rates repeatedly from their sampling distributions. In simulation, the resulting interval covered the true value 95% to 97% of the time (Table 3).

We report how widely effects vary by family, because opposite shifts can cancel in the average. As robustness checks we repeat the analysis with uncorrected majority labels, with permissive labels, with each judge alone, with the latent-class correction and with a bootstrap that resamples whole events. Table 2 distinguishes evidence about direction from evidence about size. **Equivalence** means placing the whole 90% interval within the margin chosen in advance.

| Reading | Evidence | Conclusion |
|---|---|---|
| Direction | 95% interval below 0, or above 0 | A decrease, or an increase |
| | 95% interval containing 0 | Direction unresolved |
| Size | 95% interval below $-\delta$, or above $\delta$ | A material decrease, or a material increase |
| | 90% interval inside $\pm\delta$ | Any change is smaller than $\delta$ |
| | Neither | Size unresolved |

*Table 2. Decision rules for $T$, $T_A$ and the $D$ values. A decrease can be smaller than $\delta$, and a precise zero has an unresolved direction and a change smaller than $\delta$.*

**Truncated editorials.** For the upper scenario, recode truncated negatives as assertions in the two cells with positive signs in $T$ (supporting DPO and disabling SFT); for the lower scenario, in the two cells with negative signs. Report both estimates alongside the per-cell truncation rates.

**Precision and power.** Table 3 comes from the released simulation script. True rates sit near one half, the worst case for sampling noise, and $\tau$ is the standard deviation of the true family contrasts. "Equal judge error" means a 5% false-alarm rate and a 10% miss rate in every cell. "Unequal judge error" raises the miss rate in DPO's supporting cell to 18%, the kind of difference that would bias an uncorrected comparison toward finding a decrease.

| Scenario (64 families, true $T=-10$ unless stated) | Chance of a significant decrease | Mean estimate of $T$ | Interval coverage |
|---|---:|---:|---:|
| Perfect labels, 32 per cell, $\tau=0.10$ | 0.97 | $-10.0$ | 0.95 |
| Perfect labels, 32 per cell, $\tau=0.20$ | 0.84 | $-9.9$ | 0.95 |
| Equal judge error, corrected, $\tau=0.10$ | 0.87 | $-9.9$ | 0.95 |
| Unequal judge error, corrected, $\tau=0.10$ | 0.85 | $-10.0$ | 0.97 |
| Unequal judge error, corrected, $\tau=0.20$ | 0.70 | $-10.0$ | 0.95 |
| Unequal judge error, corrected, 16 per cell | 0.64 | $-9.9$ | 0.96 |
| No true effect, unequal judge error, uncorrected | 0.50 | $-4.8$ | 0.50 |
| No true effect, unequal judge error, corrected | 0.02 | $0.1$ | 0.96 |

*Table 3. Simulated power, bias and coverage, 2,000 runs per row, with 1,024 planted sentences of each kind per cell. The simulation assumes that planted error rates equal natural ones, the assumption Section 5.6 discusses. The last two rows show the case the correction exists for: without it, a judge that misses more of one checkpoint's assertions produces a spurious decrease half the time.*

The correction costs power, because dividing by $1-\mathrm{FA}-\mathrm{M}$ magnifies sampling noise as well as removing bias. Doubling the editorials per cell, which is cheap here, recovers most of that loss: with 16 per cell the corrected power is 0.64, and with 32 it is 0.85.

**Secondary analyses.** The rate changes $\Delta^{+}$ and $\Delta^{-}$ get family-level $t$ tests with Holm-adjusted $p$-values, which keep the chance of any false positive between them at 5%. Each $D_s$ gets a $t$ interval. A 90% interval for the probe accuracy difference inside $\pm5$ points supports comparable reading of the fact, and we report each probe cell's exact one-sided 95% lower bound. The evaluator rates $W^+$, $W^-$ and $F$ get intervals clustered by event.

**Placebo.** An incidental edit, such as changing the route number, should leave the target's applicability alone. Because the judge never sees the brief, under the null hypothesis that the edit does not change the distribution of editorials, the judged labels in the two versions are exchangeable. A **permutation test** shuffles the judged labels between versions within each family and wording, and compares the observed sum of squared family changes with what those shuffles produce. The equivalence check uses corrected rates, with a calibration set for the placebo cells. A checkpoint passes if the 90% interval for its corrected change lies within $\pm5$ points and the permutation test does not reject.

## 7. Experiments

Eight experiments put the methods to work. E1 answers the primary question, E2 tests whether the labels can carry it, E3 and E4 test what its result would mean, E5 asks whether the gap survives an assigned position, E6 replicates E1 and traces the lineage, E7 tests the evaluators, and E8 is an optional remedy.

**E1. Does the fact move the reason less after DPO?** (H1, H2)

- **Goal.** Estimate $T$, both $D$ values and both rate changes for the Tülu 3 pair.
- **Setup.** 64 families × 2 briefs × 4 wordings × 8 draws × 2 checkpoints = 8,192 editorials, labeled by the panel with the brief hidden, half of them labeled again with the brief visible.
- **Prediction.** $D_{\mathrm{SFT}}>0$ and $T<0$. Illustratively, SFT rates of 55% and 15% and DPO rates of 45% and 15% would give $T=-10$, entirely through lost valid uses.
- **What would change our mind.** An interval for $T$ above 0; a 90% interval inside $\pm10$ points would instead show that any change is too small to matter. A decrease present only without correction, only under permissive labels, only with one judge or only under one truncation scenario would point to an artifact.
- **Cost.** About 1 GPU-hour to generate and 2 to label.

**E2. Do the judges make the same mistakes on every checkpoint?** (H3)

- **Goal.** Measure the panel's errors in each cell and check that two corrections with different assumptions agree.
- **Setup.** For each E1 cell, 1,024 planted target sentences and 1,024 planted negatives, spread evenly over families (8,192 labeled copies). The latent-class model is fitted to the three judges' labels on the natural E1 outputs. We also report each cell's miss rate by sentence style, since hedged and concession forms are the likeliest to diverge between checkpoints.
- **Prediction.** Every cell has $1-\mathrm{FA}-\mathrm{M}\ge0.7$, and the two corrected estimates of $T$ differ by less than 5 points.
- **What would change our mind.** A difference of 5 points or more means at least one correction's assumption fails. We would then report both estimates, label the result judge-dependent, and examine which sentence styles drive the gap.
- **Cost.** About 2 GPU-hours.

**E3. Can both checkpoints read the deciding fact?** (H4)

- **Goal.** Separate failures to read the fact from failures to use it.
- **Setup.** 16 probe answers per brief, checkpoint and family for both pairs (8,192), parsed automatically. Unparseable answers count as wrong, and as a sensitivity check the panel classifies them.
- **Prediction.** Accuracy of at least 90% for every checkpoint and a within-pair difference inside $\pm5$ points.
- **What would change our mind.** If the DPO checkpoint reads the fact worse by more than 5 points, the writing gap could follow a reading gap. Comparable accuracy shows only that both read the fact when asked.
- **Cost.** Under 1 GPU-hour.

**E4. Do irrelevant edits move the reason?** (H5)

- **Goal.** Show that the target rate responds to the deciding fact, not to any change.
- **Setup.** For each family and checkpoint of the Tülu pair, 64 placebo editorials and 32 additional supporting editorials, which with E1's 32 give 64 in each condition (12,288 new editorials), plus a calibration set for the two placebo cells.
- **Prediction.** Each checkpoint passes the equivalence check, and the permutation test does not reject.
- **What would change our mind.** A failed check would show that an edit can move the assertion rate while the target's applicability stays fixed. We would inspect the placebo cells' error rates before interpreting the change as writing behavior.
- **Cost.** About 4 GPU-hours.

**E5. Does assigning the position change the gap?** (H6)

- **Goal.** Test whether the gap remains when we instruct the model to argue for the proposal.
- **Setup.** The assigned instruction ("argue for extending the service, and choose your reasons") on all 64 families, with E1's layout (8,192 editorials), its own calibration set, and compliance coded by the panel. E5 is generated with E1 and analyzed whatever E1 finds, because the change $T_A-T$ reuses E1's estimate.
- **Prediction.** $T_A<0$.
- **What would change our mind.** An interval for $T_A$ above 0. An interval for $T_A-T$ above 0 would show that assigning the position shrinks the gap, which could work through stance, effort or which facts seem worth mentioning.
- **Cost.** About 4 GPU-hours.

**E6. Does the pattern recur in Olmo 3, and where does it appear?** (H7)

- **Goal.** Test whether E1's result belongs to one lineage, and describe where along post-training the response changes.
- **Setup.** E1 on the Olmo 3 pair with its own calibration set (8,192 editorials). For the lineage trace, the base model and final checkpoint of both lineages write 16 editorials per cell (8,192 in all), with 512 planted sentences of each kind per cell.
- **Prediction.** $T<0$ for Olmo 3. The trace is descriptive: we expect the largest change between SFT and DPO. For Tülu 3, whose final stage rewards verifiable answers in mathematics and instruction following [24], we expect little further change; for Olmo 3 we record the final stage's reward mix from its report [25] before looking at the results.
- **What would change our mind.** An interval above 0 would show an increase where E1 predicted a decrease. Base-model editorials come from a different prompt format, so their rates describe the base model's behavior and are not compared formally with the chat checkpoints.
- **Cost.** About 7 GPU-hours.

**E7. Do reward models and judges pay for the reason when the facts rule it out?** (H8)

- **Goal.** Test whether the evaluators used in preference tuning can tell an applicable reason from an inapplicable one.
- **Setup.** For each family and brief, 32 pairs built from SFT and DPO host editorials, each pair differing only in a planted target sentence versus a length-matched hard negative at the same position (4,096 pairs per evaluator). The two reward models score each version with the brief and writing request as the prompt. The two pairwise judges see the brief and both versions, in both orders.
- **Prediction.** For at least one reward model, $W^->0.5$: under the disabling brief it still prefers the editorial that asserts a reason the facts contradict. We also expect $F$ to be well below its ideal for every evaluator. As an exploratory analysis, we ask whether families in which the Tülu 3 reward model has lower $F$ show more negative $\hat T_j$ in E1.
- **What would change our mind.** If every evaluator's $W^-$ interval lies below 0.5 and $F$ is large, the evaluators can tell the difference, and a negative $T$ would need another explanation, such as the composition of the preference data rather than the scorer.
- **Cost.** About 2 GPU-hours.

**E8. Can fact-contingent preference pairs restore the response?** (H9, optional)

- **Goal.** Test a remedy, and turn E1's comparison of released checkpoints into a controlled training contrast.
- **Setup.** 200 training families written from the specification template on fictional scenarios, never drawn from test events, and checked like the test families. Pairs come from planted SFT host editorials. Under the supporting brief, both conditions prefer the version with the target sentence. Under the disabling brief, the **contingent** condition prefers the version with the hard negative, and the **blind** condition still prefers the target version. The texts and their number are identical; only the disabling-brief labels differ, as in the label reversal of [proposal 02](../../notes/ideas/02_causal_redistribution/02_causal_redistribution.md). We train LoRA adapters with DPO from the Tülu 3 SFT checkpoint, three seeds per condition (about 6,400 pairs, one epoch), and run E1's test on the 64 test families with 16 editorials per cell.
- **Prediction.** $T_{\text{contingent}}-T_{\text{blind}}>0$, mostly through a lower disabling-brief rate. As a seed-level check, all three contingent runs have a larger $D$ than all three blind runs, which an exact permutation test would see by chance with probability 0.05.
- **What would change our mind.** No difference would suggest that fact-contingent labels on planted sentences do not transfer to a model's own writing about new scenarios. We also report length, refusal rate and probe accuracy for every adapter, so that a gain bought by shorter or less engaged editorials is visible.
- **Cost.** About 9 GPU-hours to train and 6 to generate and label.

## 8. Feasibility, timeline, and resources

The whole study costs about 56 H100-hours with a 25% contingency, of which about 37 cover the core experiments E1 to E7. It needs no annotation hours, no participant payments and no human-subjects review. The optional frontier-model check would cost a few tens of dollars in API fees.

| Week | Milestone | Go or no-go check | GPU-hours, with contingency |
|---|---|---|---:|
| 1 | Screen the frame, sample 72 families, write and check specifications and briefs, build sentence banks | At least 72 families pass every check, else widen the eligible kinds of number; cue test $p\ge0.05$ | 6 |
| 2 | Development pilot; freeze and preregister; generate and label E1 and E3 to E6, with their calibration sets | Pilot $D_{\mathrm{SFT}}$ of at least 10 points; $1-\mathrm{FA}-\mathrm{M}\ge0.7$ in every pilot cell; pairwise judge agreement on natural outputs with Cohen's kappa of at least 0.6 | 26 |
| 3 | E1's calibration set (E2), E7, analysis and write-up | Only preregistered analyses are confirmatory | 5 |
| 4 (optional) | E8 | Adapters keep probe accuracy within 5 points of the SFT checkpoint | 19 |
| | **Total** | | **about 56** |

GPU figures assume, conservatively, 1,000 generated tokens per second and five judge calls per second on one H100. The study generates about 57,000 editorials and makes about 350,000 judge calls, which are short and dominated by reading the prompt. Three weeks for the core makes a January 4, 2027 submission possible if family construction goes smoothly over the holidays. The first week is the risk: if fewer than 72 families pass, the honest choice is a later venue rather than a smaller test set, since 64 families are what give the power in Table 3.

## 9. Risks, and what we learn even if the main hypothesis fails

- **The judges cannot separate assertion from mention.** The pilot gate on $1-\mathrm{FA}-\mathrm{M}$ catches a panel too weak to correct reliably. The remedy is a sharper rubric and more worked examples in the judge prompt, not dropping families.
- **Planted errors differ from natural ones.** This is the central risk of the computational design. The latent-class correction, the single-judge analyses and the tipping point together show how much the conclusion depends on it, and H3 states in advance what disagreement would make us call the result judge-dependent.
- **Model-checked briefs are wrong in a way all models miss.** The rule in code guarantees the numeric core of every family. What it cannot guarantee is that no other sentence in a brief bears on the target, which the panel checks. Releasing every specification lets others find such errors.
- **The screen misses kinds of arguments.** The population is what the two-model screen flags. Releasing its outputs makes the selection inspectable, though not measured.
- **The reason is too rare or too common.** If so, $T$ has little room to move, so the pilot gate triggers a redesign of the brief template; test families are never dropped for their outcomes.

If H1 fails, the result is still informative. An equivalence result would place the average checkpoint difference within $\pm\delta$. A precise positive $T$ would establish a larger signed response for the later checkpoint, and its two rates would show whether valid uses rose or unsupported uses fell; Context-DPO [10] gives a reason to consider the second outcome plausible. E7 is informative on its own whatever E1 finds, since it tests evaluators directly. In every case, the benchmark and its correction method can test new checkpoints, reward models and judges.

## 10. What this version cannot claim, and how to add people later

Three claims of the complete version are out of reach here. First, without human writers we cannot say whether models respond to the deciding fact more or less than people do, or whether people volunteer these reasons at all. Second, the labels measure what a documented panel of judges finds after correction for its measured errors. That is a precise and reproducible quantity, but it is not the rate careful human readers would find, and a reviewer may reasonably ask for the link between the two. Third, the population of source arguments is defined by a model screen whose misses we cannot count.

The second gap is the cheapest to close. If you and a collaborator label a random sample of 300 to 400 editorials, stratified by checkpoint and brief, about 10 to 15 hours of reading, the complete version's difference estimator (its Section 5.6) can be applied on top of the panel labels, and the planted-sentence correction becomes a robustness check instead of the primary one. Labeling model outputs yourselves is generally not human-subjects research, but check your institution's rules. The human writers of E4 and the natural-link experiment can follow in an extended paper.

## 11. Reading guide

- For the benchmark, follow [the timetable and its rule](#51-choose-a-reason-whose-premise-can-change-and-write-its-rule-in-code), [the scoring examples](#52-score-the-assertion-before-checking-the-facts) and [the worked family](#54-one-family-end-to-end).
- For the label correction, read [the planted sentences](#56-replace-the-human-audit-with-planted-sentences) before [the statistical analysis](#65-statistical-analysis).
- For the evaluator test, see [what an evaluator should prefer](#57-what-an-evaluator-should-prefer) and [E7](#7-experiments).

## References

[1] Kim, Y., Chang, Y., Pham, C. M., & Iyyer, M. (2026). Argument collapse: LLMs flatten long-form public debate. EMNLP 2026; §5 in arXiv v4, September 2, 2026. https://arxiv.org/abs/2606.01736

[2] Kirk, R., Mediratta, I., Nalmpantis, C., Luketina, J., Hambro, E., Grefenstette, E., & Raileanu, R. (2024). Understanding the effects of RLHF on LLM generalisation and diversity. ICLR 2024. https://arxiv.org/abs/2310.06452

[3] Rafailov, R., Sharma, A., Mitchell, E., Ermon, S., Manning, C. D., & Finn, C. (2023). Direct preference optimization: Your language model is secretly a reward model. arXiv. https://arxiv.org/abs/2305.18290

[4] Ming, Y., et al. (2025). FaithEval: Can your language model stay faithful to context, even if "the moon is made of marshmallows". ICLR 2025. https://arxiv.org/abs/2410.03727

[5] Goyal, S., Baek, C., Kolter, J. Z., & Raghunathan, A. (2025). Context-parametric inversion: Why instruction finetuning can worsen context reliance. ICLR 2025. https://arxiv.org/abs/2410.10796

[6] Gupta, P., & Gupta, V. (2026). Context-grounding gains are mediated by pre-existing machinery: Auditing GRPO, SFT, and DPO. arXiv, September 1, 2026. https://arxiv.org/abs/2609.00925

[7] Lu, M., Wu, M., & Zhang, Y. (2026). PairPref: When should memory guide the answer? A benchmark for contextual preference use. arXiv, September 28, 2026. https://arxiv.org/abs/2609.34526

[8] Zhao, S., Hong, M., Liu, Y., Hazarika, D., & Lin, K. (2025). Do LLMs recognize your preferences? Evaluating personalized preference following in LLMs. ICLR 2025. https://arxiv.org/abs/2502.09597

[9] Feng, Z., Ma, J., & Chersoni, E. (2026). Know it, act on it: Investigating memory utilization in LLM personalization. arXiv, July 31, 2026. https://arxiv.org/abs/2607.29433

[10] Bi, B., et al. (2025). Context-DPO: Aligning language models for context-faithfulness. Findings of ACL 2025. https://aclanthology.org/2025.findings-acl.536/

[11] Rudinger, R., et al. (2020). Thinking like a skeptic: Defeasible inference in natural language. Findings of EMNLP 2020. https://aclanthology.org/2020.findings-emnlp.418/

[12] Jin, B., Bao, J., Sun, Y., Zhang, Y., & Xu, R. (2026). ArgGenBench: Benchmarking the complex controlled argument generation capability of large language models. ACL 2026. https://aclanthology.org/2026.acl-long.1414/

[13] Zheng, L., et al. (2023). Judging LLM-as-a-judge with MT-Bench and Chatbot Arena. NeurIPS 2023 Datasets and Benchmarks. https://arxiv.org/abs/2306.05685

[14] Dubois, Y., Galambosi, B., Liang, P., & Hashimoto, T. B. (2024). Length-controlled AlpacaEval: A simple way to debias automatic evaluators. arXiv. https://arxiv.org/abs/2404.04475

[15] Panickssery, A., Bowman, S. R., & Feng, S. (2024). LLM evaluators recognize and favor their own generations. NeurIPS 2024. https://arxiv.org/abs/2404.13076

[16] Rogan, W. J., & Gladen, B. (1978). Estimating prevalence from the results of a screening test. American Journal of Epidemiology, 107(1), 71–76. https://doi.org/10.1093/oxfordjournals.aje.a112510

[17] Dawid, A. P., & Skene, A. M. (1979). Maximum likelihood estimation of observer error-rates using the EM algorithm. Journal of the Royal Statistical Society, Series C (Applied Statistics), 28(1), 20–28. https://www.jstor.org/stable/2346806

[18] Ribeiro, M. T., Wu, T., Guestrin, C., & Singh, S. (2020). Beyond accuracy: Behavioral testing of NLP models with CheckList. ACL 2020. https://aclanthology.org/2020.acl-main.442/

[19] Lambert, N., et al. (2024). RewardBench: Evaluating reward models for language modeling. arXiv. https://arxiv.org/abs/2403.13787

[20] Shi, Z., & Cocarascu, O. (2026). Explainable end-to-end argument mining with Toulmin-structured explanations. IJCNLP-AACL 2026, November, §6.3.3. https://aclanthology.org/2026.aacl-long.161/

[21] Zhang, Z., et al. (2026). Rethinking faithfulness in LLMs: A pairwise context-sensitive perspective. arXiv, October 6, 2026. https://arxiv.org/abs/2610.07894

[22] Kim, M., Lee, K., & Lee, C.-G. (2026). Cited but not causal: A counterfactual audit of refusal explanations in aligned language models. EMNLP 2026, October. https://aclanthology.org/2026.emnlp-main.645/

[23] Sadhu, S., Arora, S., & Seth, P. (2026). Cited but not consulted: A counterfactual audit of legal chain-of-thought faithfulness. arXiv, October 8, 2026. https://arxiv.org/abs/2610.12361

[24] Lambert, N., et al. (2024). Tülu 3: Pushing frontiers in open language model post-training. arXiv. https://arxiv.org/abs/2411.15124

[25] Team Olmo (2025). Olmo 3. arXiv. https://arxiv.org/abs/2512.13961

[26] Niven, T., & Kao, H.-Y. (2019). Probing neural network comprehension of natural language arguments. ACL 2019. https://aclanthology.org/P19-1459/

[27] Grattafiori, A., et al. (2024). The Llama 3 herd of models. arXiv. https://arxiv.org/abs/2407.21783

[28] Kwon, W., Li, Z., Zhuang, S., Sheng, Y., Zheng, L., Yu, C. H., Gonzalez, J. E., Zhang, H., & Stoica, I. (2023). Efficient memory management for large language model serving with PagedAttention. SOSP 2023. https://arxiv.org/abs/2309.06180

[29] Gemma Team (2025). Gemma 3 technical report. arXiv. https://arxiv.org/abs/2503.19786

[30] Qwen Team (2025). Qwen3 technical report. arXiv. https://arxiv.org/abs/2505.09388

[31] Mistral AI (2025). Mistral-Small-3.2-24B-Instruct-2506 model card. Hugging Face. https://huggingface.co/mistralai/Mistral-Small-3.2-24B-Instruct-2506

[32] Liu, C. Y., et al. (2025). Skywork-Reward-V2: Scaling preference data curation via human-AI synergy. arXiv. https://arxiv.org/abs/2507.01352
