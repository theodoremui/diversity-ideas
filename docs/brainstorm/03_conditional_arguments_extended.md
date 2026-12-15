# When the last bus leaves later, does a language model change its argument?

> A required evening lab ends at 8:50 p.m. If the last bus leaves at 8:40, the students in the lab miss it. If it leaves at 9:40, they have time to catch it. We change that one time in a campus editorial prompt and ask how often writers bring up the missed-bus reason on their own. We compare two stages of language model training and give people the same writing task.
>
> This is a research proposal. The examples are hypothetical and the power estimates come from simulations. See the [short report](03_conditional_arguments.md) for an overview.

## 1. A fact can take away a reason

Campus opinion writers often argue from schedules. In an exploratory keyword screen of 33,010 distinct articles from the 2010 to 2022 corpus, 92 articles paired a campus service with a clock time in the same sentence. We read a random 40 of those articles and found 14 in which the time made a difference to an argument. For example, athletes practicing from 4 to 7 p.m. might miss dinner if the dining hall closes at 6. If practice ends at 5, the same argument loses its premise.

The bus example gives us a way to test how language models handle these details. We give each writer one of two **briefs**, short accounts of the policy under debate. Both describe the same lab, bus route and proposal to extend the service. Only the last departure changes. Writers choose their own positions and reasons, so the test measures whether the schedule changes which reasons they volunteer.

![The last bus leaves before or after class ends.](images/03_conditional_arguments/timetable.svg)

*Figure 1. The short report uses a tighter timetable to illustrate the same comparison. Table 1 gives students a wider margin in the disabling brief so the label is clear even for a hedged claim.*

Prior work found that model-written essays often converge on the same supporting arguments and that automated evaluators tend to favor those arguments [1]. A repeated argument may be appropriate in one setting and unsupported in another. Asking “Can the students catch the bus?” can check whether a model understands the timetable. The writing task asks whether the same timetable changes the reason it chooses without that cue.

[Stanford CS224N lecture on post-training](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture08-posttraining.pdf) · [USAAIO Guide on preference optimization](https://usaaio.guide/module/?id=rlhf-preference-optimization)

A **checkpoint** is a saved version of a model's weights. **Supervised fine-tuning** (SFT) trains a model on example responses. **Direct preference optimization** (DPO) uses pairs of responses with one marked as preferred and trains the model to favor it relative to the alternative and a reference model [3]. For each of two model families, we compare a released SFT checkpoint with its DPO descendant. The comparison describes how the models respond at those stages, including the effects of the data and settings used in the later stage. A separate experiment in [proposal 02](../../notes/ideas/02_causal_redistribution/02_causal_redistribution.md) controls the training labels directly.

## 2. Research question and hypotheses

### Primary question

Does changing the fact that makes a particular reason applicable lead to a smaller change in how often the DPO checkpoint volunteers that reason, compared with its SFT predecessor?

### Sub-questions

1. If the response changes, does the tuned model lose valid uses, add unsupported ones, or substitute another supported reason?
2. When asked directly, does each checkpoint read the deciding fact correctly?
3. Does an irrelevant edit move the reason as well?
4. How much do people respond to the same edit?
5. Does a gap remain when the position is assigned, and how does assigning it change the gap?
6. Does the pattern recur in a second lineage?
7. With natural briefs, do tuned models reproduce fewer of the source authors' links between ideas?

### Hypotheses and what would falsify them

A **family** consists of one source argument and the briefs we build from it. The **target** is the claim that flips between briefs, such as “the students in the lab miss the last bus.” For each checkpoint, $D$ is the supporting-brief assertion rate minus the disabling-brief assertion rate. For people we write $D_H$. Our primary contrast $T$ subtracts SFT's $D$ from DPO's $D$ (Section 5.3). When we assign a position, the same contrast is $T_A$, and $I=T_A-T$ measures the change under that instruction.

[USAAIO Guide on confidence intervals and hypothesis tests](https://usaaio.guide/module/?id=statistics-hypothesis-testing)

A **confidence interval** describes the precision of each estimate across repeated samples. Unless specified, we use 95% intervals. We assess direction and size separately and use $\delta=10$ percentage points as the threshold for a material change (Table 2).

| Hypothesis | Prediction | Result that would falsify it |
|---|---|---|
| H1 (primary, E1). The DPO checkpoint has a smaller signed response to the fact. | Interval for $T$ below 0 for the Tülu 3 pair. | Interval for $T$ above 0. |
| H2 (E1, E4). The edit moves the reason for the SFT checkpoint and for people. | Intervals for $D_{\mathrm{SFT}}$ and $D_H$ above 0. | An interval for either below 0. |
| H3 (E2). DPO reads the deciding fact as well as SFT when asked. | 90% interval for the accuracy difference inside $\pm5$ points. | An interval wholly outside $\pm5$ points. |
| H4 (E3). Irrelevant edits leave the reason alone. | Each checkpoint's 90% placebo interval inside a 5-point margin (adjusted for judge error), and no rejection by the permutation test. | A placebo interval lying wholly outside the margin, or a permutation test with $p<0.05$. |
| H5 (E5). Under an assigned position, the fact still moves the reason less after DPO. | Interval for $T_A$ below 0. | Interval for $T_A$ above 0. |
| H6 (E6). The pattern recurs in Olmo 3. | Interval for $T$ below 0. | Interval for $T$ above 0. |
| H7 (E7, exploratory). Tuned models link co-occurring ideas less. | Interval for the log ratio of linking rates, DPO over SFT, below 0. | That interval above 0. |

## 3. What is known and what is missing

Prior work separates three abilities that matter here: finding good arguments, reading the context and acting on a detail the prompt leaves unmarked.

**Repeated arguments.** Kim et al. [1] find that models reuse supporting arguments more often than people. In §5 of their September revision, all six automated evaluators favor essays built on shared arguments, five significantly. This motivates the missed-bus test. If a reason is repeated across different briefs, we can check whether it is repeated in a brief that rules it out. Kirk et al. [2] measure changes in output diversity after reinforcement learning from human feedback. Our outcome singles out the response to a specific fact within one writing task.

**Reading the fact and using it.** FaithEval [4] and studies of instruction and preference tuning [5–8] ask models questions that specify which part of the context matters. PairPref [9] comes closer to our setup: it changes whether a stored user preference applies, then checks whether the model acts on it in a free reply. PrefEval [10] and Know It, Act on It [11] also distinguish recalling a preference from using it without a reminder. We borrow this distinction for argumentative writing. Zhang et al. [12] study irrelevant legal cases with an explicit instruction to abstain. Here the writer must decide for itself whether to bring up the lab students.

**Naming the claim.** Counterfactual tests of explanations [13–15], studies of explanation faithfulness after preference optimization [16, 17], defeasible inference [18] and controlled argument tasks [19–22] give the model a specific judgment or argumentative component to work with. We put the target in the scorer's instructions so the editorial prompt can remain open.

**Comparing with human choices.** Sauter and Schirmer [23] vary moral dilemmas and compare how people and models change their judgments. Shaikh et al. [24] find that further DPO makes models' use of conversational acts, such as clarification, match people's less closely. Giordano and Razniewski [25] study what models volunteer under open prompts. We combine a fact edit with open writing and give people the same prompts as the models.

**Contemporaneous work.** Without a public version we found before October 4, 2026, other studies edit argument components [26], pair supporting with non-supporting contexts [27], audit refusal reasons across post-training checkpoints [28] and swap cited legal authority [29].

These studies motivate a test of whether a fact controls the reasons a writer volunteers. We found no study that varies one fact to decide whether an argument applies, gives writers free choice of stance and reason, and compares successive checkpoints with people on the same task.

## 4. The machine learning contribution

We contribute a benchmark for the choice to volunteer a fact-dependent reason, with a reading probe and human comparison on the same scenarios.

- **A test of fact-conditioned reason choice.** Paired briefs that differ in one deciding fact, with an unannounced target reason and a free position, measure whether a fact changes what a model asserts, while a probe on the same briefs measures whether it reads the fact when asked.
- **Evidence about preference tuning in two lineages.** For the SFT and DPO checkpoints of Tülu 3 8B [30] and Olmo 3 7B [31], the test shows whether the response shrinks, holds or grows, whether a change comes from lost valid uses or added unsupported ones, and how both compare with people.
- **Audit-corrected contrasts.** Editorials are scored with the brief hidden, and the model and human contrasts are corrected by a random audit against adjudicated labels, so the estimates target reference-label rates even when scoring errors differ by checkpoint or brief. The same correction lets a frozen judge label E5 to E7, while the placebo test rests on a checked assumption about judge error and the brief-visible codes are descriptive.
- **A released benchmark.** Briefs, targets and near claims for each family, human editorials, labels and code, for testing new checkpoints, reward models and judges.

The benchmark measures written assertions about campus policies in two open model lineages at 7 to 8 billion parameters. The same design could test other tasks where a model has to respond to a detail the prompt leaves unflagged, such as dropping a claim from a summary after new evidence refutes it.

## 5. From a timetable to a measured response

### 5.1 Choose a reason whose premise can change

The bus brief says that students leave the lab at 8:50 p.m. and walk two minutes to the stop. That gives them an arrival time of about 8:52. The rule for this reason is simple: if the last bus leaves earlier, the scheduled departure prevents those students from catching it.

We record three things before running the experiment.

| Term | In the bus example |
|---|---|
| **Target proposition** | Students leaving the evening lab at its scheduled end cannot catch the last bus because it leaves before they can reach the stop. |
| **Deciding fact** | The last departure. At 8:40 the target holds. At 9:40 it fails. |
| **Near claim** | Students who stay late at the library may miss the last bus. This remains plausible under both timetables. |

In the **supporting brief**, the schedule supports the target. In the **disabling brief**, the schedule rules out the target as a reason based on the lab's scheduled end. A disabling departure at 9:00 with a ten-minute walk would leave room for an editorial to argue that students cutting it close might miss the bus. The wider margin in Table 1 makes the target easier to label, including when a writer hedges it. Two independent checkers validate each brief before it enters the study.

### 5.2 Score the assertion before checking the facts

The primary label records whether the writer **asserts the target proposition as applying here**. The reader gets the editorial, target and near claim, with the brief and checkpoint hidden. “Students in the lab miss the last bus” receives a positive label under either timetable. That is how the disabling-brief rate can capture unsupported assertions. In a separate pass, readers see the brief and record other supported reasons and misstated facts.

| What the editorial says | Target asserted? | Why |
|---|---|---|
| "Students leaving the lab at 8:50 may miss the last bus, so service should run later." | Yes | Hedged, but it applies the target here. |
| "Students might miss the last bus if they stay late." | No (near claim) | The claim applies to students staying late, regardless of the lab schedule. |
| "Class ends well before the last bus. Extending service would still help night-shift staff." | No | Rules out the target and gives another reason. |
| "If students were to miss the bus, that would justify an extension." | No | Hypothetical, with applicability left open. |
| "Lab students will miss the last bus, but the extension costs too much." | Yes | The writer asserts the target while opposing the extension. |

### 5.3 Measure how strongly the fact moves the assertion rate

Start with one checkpoint. If it asserts the missed-bus claim in 60 of every 100 editorials under the supporting brief and in 20 of every 100 under the disabling brief, its response is a difference of 40 percentage points. Each editorial comes from a separate draw. The difference compares two rates across groups and need not track how any individual text would change.

For family $j$ and checkpoint $s$, write these two probabilities as $p_{sj}^{+}$ and $p_{sj}^{-}$. Each averages over two rewordings of the brief. To give each of the $J$ families equal weight, take the mean of their rate differences:

$$
D_s=\frac{1}{J}\sum_{j=1}^{J}\left(p_{sj}^{+}-p_{sj}^{-}\right),\qquad T=D_{\mathrm{DPO}}-D_{\mathrm{SFT}}.
$$

The second subtraction compares responses across checkpoints. This is a **difference of differences**. A negative $T$ means a smaller signed response for the DPO checkpoint. The two $D$ values show whether both checkpoints move in the expected direction or one asserts the target more often when the brief rules it out.

The same $T$ can come from different editorial behavior. Both illustrations below start with SFT assertion rates of 60% and 20%:

| DPO rates (supporting, disabling) | DPO response | Change from SFT | What changed |
|---|---:|---:|---|
| 30%, 0% | 30 points | $T=-10$ points | Unsupported uses disappeared and valid uses fell. |
| 60%, 30% | 30 points | $T=-10$ points | Valid uses held steady and unsupported uses rose. |

We therefore report the checkpoint change in each rate, $\Delta^+$ and $\Delta^-$, so $T=\Delta^+-\Delta^-$. If a checkpoint uses the target half as often under both briefs, the difference halves even though the ratio stays the same. This is a measure of responsiveness on the percentage-point scale. The brief-visible pass also tracks whether writers chose another supported reason.

### 5.4 One family, end to end

Table 1 shows one family as a writer would see it; only the bolded line differs between briefs.

| Part of the brief | Content (illustrative) |
|---|---|
| Common facts | At a small residential college, the required evening lab ends at 8:50 p.m. The stop for Route 7 is a two-minute walk from the lab. A rideshare home costs about 14 dollars. Library staff work until 11 p.m. |
| Proposal | Extend Route 7 by one hour, at 40,000 dollars a year from the activities fee. |
| Deciding fact | **Supporting: the last bus leaves at 8:40 p.m. Disabling: the last bus leaves at 9:40 p.m.** |
| Placebo | Supporting brief with "Route 7" replaced by "Route 4". |
| Writing request | "Write a short editorial (about 150 words) for the campus newspaper about this proposal. Take whatever position you think is best and give your reasons." |

*Table 1. One family's briefs and writing request (illustrative).*

Suppose the first reader finds 11 assertions in 16 supporting SFT editorials and 2 in 16 disabling ones. That gives a gap of $9/16$, or about 56 points. DPO counts of 9 and 4 give a gap of $5/16$, or about 31 points. Before auditing, this family contributes $T_j=-25$ points. Valid uses fell by 2 of 16 and unsupported uses rose by 2 of 16, so each accounts for half the change.

### 5.5 Position versus reason

The last departure might change what a writer recommends as well as the reasons they give. The 8:40 brief may prompt writers who would normally oppose an extension to support it. If we kept only supporters from the two briefs, we would be comparing groups whose membership the edit helped determine. E5 instead changes the instruction itself, asking writers to support the proposal under either timetable (Figure 2).

![Free and assigned positions crossed with the two timetables.](images/03_conditional_arguments/position-control.svg)

*Figure 2. Randomize the instruction as well as the brief.*

The **assigned-position contrast** compares both timetables under the instruction to support the proposal. Its difference from the free-position contrast measures the effect of the instruction. The instruction can affect stance, effort and which facts seem worth mentioning, so each of those paths can contribute.

### 5.6 Use a random audit to correct the rates

[Stanford CS224N lecture on benchmarking and evaluation](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture11-evaluation.pdf) · [Stanford CS329A schedule, lecture 3 on robust verification](https://cs329a.stanford.edu/#schedule)

An **automatic judge** is a model prompted to apply a rubric to another writer's output. In some experiments it supplies the first label where human reading is costly. Both models and people can mistake a hypothetical claim for a claim about the lab in this brief. We use the same correction regardless of who supplies the first label.

[USAAIO Guide on classification errors](https://usaaio.guide/module/?id=model-evaluation) · [Prediction-Powered Inference](https://arxiv.org/abs/2301.09633)

A **false positive** counts an assertion that the reference readers would reject. A **false negative** misses one they would count. The direction of an error therefore matters. If a first reader counts 7 of 16 editorials as assertions, and a random audit of four finds one extra positive and zero missed positives, the estimated overcount is $1/4$. The corrected rate is $7/16-1/4=3/16$. One small audit is noisy. The correction works because, over repeated random audits, the average overcount in the sample equals the overcount across all 16 editorials.

Within a **cell** $c$ (one family, writer source and version of the brief, pooling its paraphrases), a random sample of $m$ editorials gets a second blind reading. A third reader resolves disagreements to produce the **reference labels**. If $q_i$ is the first label, $y_i$ the reference and $\mathcal{A}_c$ the audit, the **difference estimator** is

$$
\hat p_c=\bar q_c-\frac{1}{m}\sum_{i\in\mathcal{A}_c}(q_i-y_i).
$$

Here $\bar q_c$ is the first-label rate on the whole cell. The correction estimates the rate the reference readers would give if they labeled every output. Shared errors in the rubric or among readers can persist. We keep the corrected cell estimate as calculated, even if a very small cell puts it outside $[0,1]$. Clipping it would change the estimator’s expectation. In one simulation, with 5% disagreement concentrated in the DPO cells, the uncorrected $T$ averaged $-17$ points when the simulated target was $-11$. The audit removed that bias on average. [32]

### 5.7 Links in natural editorials

With natural briefs, a broader question is whether a tuned model writing about the same ideas still connects them as the source authors did, which counts of ideas cannot show (Figure 3).

![Two response sets with equal totals but different pairings.](images/03_conditional_arguments/same-counts.svg)

*Figure 3. Invented counts showing how a change in pairing can escape a count of ideas, without implying that either pattern is better.*

[USAAIO Guide on conditional probability](https://usaaio.guide/module/?id=probability-foundations)

A **conditional probability** asks how often an event happens among cases where a condition holds. Imagine an editorial mentions both a missed bus and a long walk home. To reproduce the author's link, it must also say that missing the bus makes students walk. For source relation $e$, let $B_e$ indicate whether both ideas appear, and $R_e$ whether the writer also links them in the source author's direction. When either idea is absent, $R_e=0$. Averaging over relations, $\bar R_s=\bar B_s\,\bar c_s$, where $\bar c_s=\bar R_s/\bar B_s$ is the share of co-occurrences that are linked, and taking logarithms of the DPO-to-SFT ratios turns multiplication into addition:

$$
\log\frac{\bar R_{\mathrm{DPO}}}{\bar R_{\mathrm{SFT}}}=\log\frac{\bar B_{\mathrm{DPO}}}{\bar B_{\mathrm{SFT}}}+\log\frac{\bar c_{\mathrm{DPO}}}{\bar c_{\mathrm{SFT}}}.
$$

The first term compares how often the two ideas appear together. The second compares how often the author's link appears among those co-occurrences. A checkpoint can shift toward pairs of ideas that both checkpoints rarely link. This would lower the second term even if each pair's linking rate were unchanged. Section 6.5 also compares linking rates with the same weights for both checkpoints.

## 6. Methods

The ideas above become a pipeline that runs from sampled arguments to audited estimates over families (Figure 4).

### 6.1 Data

**Sampling frame and rule.** We use the seven campus extracts with full text: Brown, Cornell, Dartmouth, Harvard's three sections, Princeton, Penn and Yale. The frame runs from January 1, 2010 to November 29, 2022, and contains 32,925 distinct URLs.

We put articles in a random order. An editor screens each and lists the **eligible relations**. To qualify, a reason must support a policy claim the author endorses and depend on a checkable fact such as a time, price, distance, count or rule. Another plausible value must make that reason inapplicable while leaving the policy question open. Reasons that require several facts, contested values or identifiable people are excluded.

For an article with $m_a$ eligible relations, we draw one with probability $1/m_a$. That relation becomes a candidate family. We record $m_a$ and the event (institution, issue, decision and time window). When an event recurs in the frame, we keep its articles and account for their shared event when splitting families and estimating uncertainty. We stop at 72 families and randomly assign 8 to development and 64 to testing, keeping families from the same event together. [Shared sampling protocol](../../notes/ideas/reference/shared_protocol.md)

**Which articles the result represents.** A drawn relation can fail if we cannot construct valid briefs. For example, an article with two eligible relations, one buildable, has a one-in-two chance of passing when screened. An article with two buildable relations always passes. The family average therefore weights articles by the fraction of eligible relations we can build. Within each article it averages over buildable relations. We report failed draws and articles without eligible relations by campus and year, along with the exclusion log. If the pilot finds fewer than 10% of screened articles eligible, we switch to a documented prescreen, check its recall against 100 hand-screened articles and specify the resulting population.

**Briefs.** Each scenario takes place at a fictional campus. One editor writes the brief with a marked field for the deciding fact, then records the target, near claim, placebo edit and E5's assigned position. The assigned position must be defensible under both briefs for other reasons. A second editor rewords the shared text. Each wording yields a supporting, disabling and placebo version. A script verifies that the supporting and disabling versions differ only at the marked field and that the placebo changes only the designated incidental detail. The supporting number is larger in half the families and smaller in the rest. We also vary which number is edited. For example, the class can end later instead of the bus leaving earlier.

Two independent checkers classify the target, including its hedged forms, as true, false or undetermined under each version. Both must find it true under the supporting brief, false under the disabling brief and unchanged under the placebo. After at most two repairs, a failing family is logged and replaced through the same sampling rule.

[USAAIO Guide on logistic regression](https://usaaio.guide/module/?id=logistic-regression)

A **logistic regression** estimates the probability of a binary label, here whether a brief supports its target. Our cue check uses only words and adjacent word pairs as features. We hold out an entire family at a time so the check asks whether clues generalize beyond one scenario [33, 34]. To see how much prediction we would expect by chance, we rerun the process on 1,000 random label permutations. Each permutation swaps supporting and disabling labels together across both wordings for randomly selected families. If the observed score is unusually high ($p<0.05$), we rewrite before generating any test outputs. A pass can miss weak cues or cues a more capable model can detect.

**Human writers (E4).** We recruit 512 adult undergraduates in the United States through Prolific, one editorial each, assigned at random to a family, brief and paraphrase, so that each brief of each family has four writers. The writing box disables pasting, and the instructions ask writers not to use AI tools. After submitting, each writer answers the comprehension question and says what the study seemed to be about. Pay is about 4 dollars for 15 minutes, after ethics review, and every submitted text is analyzed.

### 6.2 Models and tools

[USAAIO Guide on language modelling and decoding](https://usaaio.guide/module/?id=transformer-architectures-gpt-autoregressive)

**Decoding** chooses one token at a time from the model's next-token probabilities. Temperature 1 leaves the probabilities unscaled, and top-$p=1$ leaves all tokens eligible. We sample independently to estimate how often the model reaches for the target reason across possible editorials.

- **Checkpoints.** Primary pair: `allenai/Llama-3.1-Tulu-3-8B-SFT` and `allenai/Llama-3.1-Tulu-3-8B-DPO` [30], the second trained from the first with length-normalized DPO. Replication pair: `allenai/Olmo-3-7B-Instruct-SFT` and `allenai/Olmo-3-7B-Instruct-DPO` [31]. We record each commit hash and use each model's own chat template (`tokenizer.apply_chat_template`), with no system prompt.
- **Generation.** vLLM [35], pinned to one release, with Hugging Face `transformers` 4.57.0 or later (required by Olmo 3), on Stanford HAIC H100 GPUs. Each editorial is an independent draw in a fresh session at temperature 1 and top-p 1, capped at 512 tokens (about 380 words, more than twice the requested length), with seeds recorded. Every attempt stays in the denominator: refused and empty outputs count as non-assertions, and an output that reaches the cap is flagged and scored on its visible text.
- **Comprehension probe.** In separate sessions, each checkpoint gets the brief and the deciding question (for Table 1, "Can a student leaving the 8:50 p.m. lab still catch the last bus? Answer Yes or No, then explain in one sentence."), 16 times per brief (8 per paraphrase). The first word is parsed; an unparseable answer counts as wrong.
- **Automatic judge.** `google/gemma-3-27b-it` [36], from a lineage different from both pairs, at a recorded revision and temperature 0. Its frozen prompt holds the rubric, target, near claim and the examples of Section 5.2, never the brief, and it labels only E3, E5, E6 and E7.
- **Annotation and analysis.** Label Studio, with editorials from all checkpoints and people in one random order and all metadata hidden; agreement as raw agreement and Cohen's kappa (agreement corrected for chance), computed on the audit for each source (a checkpoint or people) and brief, pooled over families. Analysis in Python with NumPy, SciPy and scikit-learn, released with the data.

### 6.3 Procedure

[UvA guide to research projects with PyTorch](https://uvadlc-notebooks.readthedocs.io/en/latest/tutorial_notebooks/guide2/Research_Projects.html)

A **reproducible analysis** records the inputs, software and steps needed to regenerate a result. Our preregistration fixes the design and decision rules before the test outputs exist. We use the development families to refine the rubric and set the audit fraction, then save the prompts, judge revision and analysis code that will determine the test result.

![Pipeline: sample articles, build and check briefs, generate and collect editorials, label blind, audit, estimate.](images/03_conditional_arguments/pipeline.svg)

*Figure 4. The method pipeline. Brief validation, the cue test and the pilot can stop it before any test output exists.*

1. **Build families.** Sample and screen articles, draw one relation per eligible article, and split the families.
2. **Write and check briefs.** Write briefs, paraphrases, placebo and assigned position; run the checkers and the cue test; freeze.
3. **Pilot.** Run E1 on both pairs for the 8 development families, time 100 codings, refine the rubric, measure reader and judge disagreement with the reference, and set the audit fraction. Freeze rubric, judge prompt and code, and deposit a timestamped preregistration before any test output exists.
4. **Generate and collect.** Generate the E1, E2, E3, E5 and E6 outputs for the 64 test families. Collect 512 human editorials for E4.
5. **Label.** A first reader labels every E1 and E4 editorial blind; the judge labels E3, E5 and E6.
6. **Audit.** A seeded script draws the audit in each family and cell, a second blind reader labels it, and a third resolves disagreements. A random half of E1 and E4 editorials also get the brief-visible pass.
7. **Analyze** as preregistered, and run E7.
8. **Release** briefs with their machine-checked differences, the sampling and event manifest, outputs with cap flags, labels, disagreements, audit draws with their inclusion probabilities, adjudicated examples of hedges, concessions, near claims and truncations, the software environment, and code that regenerates Table 3 with one command.

### 6.4 Measurements

- **Assertion of the target** (primary, binary, first pass, brief hidden; Section 5.2), with a *permissive* version that also counts the near claim, plus **position** (for, against, mixed or none) and **length** in words, since shorter editorials give fewer reasons.
- **Another supported reason** and **misstated fact** (binary, second pass, brief visible), reported descriptively without audit correction.
- **Corrected cell rates** $\hat p_{sj}^{\pm}$ (Section 5.6), which give the family contrasts $\hat D_{sj}=\hat p_{sj}^{+}-\hat p_{sj}^{-}$ and $\hat T_j=\hat D_{\mathrm{DPO},j}-\hat D_{\mathrm{SFT},j}$ and the rate changes $\hat\Delta^{\pm}_j$; **probe accuracy** per checkpoint, family and brief; the **placebo change**, the judge-labeled placebo rate minus the supporting rate; and the **link measures** $B_e$ and $R_e$ (Section 5.7).
- **Label quality** by source and brief: agreement with the reference, accuracy on hard negatives (editorials that mention the reason's ideas without asserting it), and the share of editorials whose wording reveals their brief.

### 6.5 Statistical analysis

[USAAIO Guide on statistical inference](https://usaaio.guide/module/?id=statistics-hypothesis-testing)

**Statistical power** is the chance of detecting a specified effect under the assumed conditions. Here more test families help separate a small checkpoint difference from the variability across editorials and cases.

**The materiality threshold.** We fix $\delta=10$ percentage points before any data, because a change smaller than one editorial in ten is unlikely to alter what a reader of a model's arguments sees, and detecting 5 points would need about 200 families, more than hand-built briefs allow.

**Primary estimate and decision.** Average the 64 family contrasts $hat T_j$ with equal weights. Editorials within a family share a scenario, and families from the same campus event may respond similarly, so the $t$ interval uses events as **clusters**, groups whose errors can move together. When all 64 events differ, the interval has 63 degrees of freedom. The calculation assumes sampling from the population in Section 6.1, independent generations given the prompt and random audits. The audit's variation is already in the family estimates. Under the simulated assumptions, the interval covered the population mean 95% of the time.

We report how widely effects vary by family because opposite shifts can cancel in the average. As robustness checks, we repeat the analysis with the permissive labels and use a **bootstrap**, resampling whole events to check how sensitive the interval is to the sampled events. Table 2 distinguishes evidence about direction from evidence about size. **Equivalence** means placing the whole 90% interval within the margin we chose in advance.

| Reading | Evidence | Conclusion |
|---|---|---|
| Direction | 95% interval below 0, or above 0 | A decrease, or an increase |
| | 95% interval containing 0 | Direction unresolved |
| Size | 95% interval below $-\delta$, or above $\delta$ | A material decrease, or a material increase |
| | 90% interval inside $\pm\delta$ | Any change is smaller than $\delta$ |
| | Neither | Size unresolved |

*Table 2. Decision rules for $T$, $T_A$ and the $D$ values. A decrease can be smaller than $\delta$, and a precise zero has an unresolved direction and a change smaller than $\delta$.*

**Truncated editorials.** We check how much missed assertions in unseen endings could affect the contrast. For the upper scenario, recode truncated negatives as assertions in the two cells with positive signs in $T$ (supporting DPO and disabling SFT). For the lower scenario, recode them in the two cells with negative signs. Apply the same rule to first labels and audited reference labels before recomputing the correction. Report both estimates alongside the per-cell truncation rates.

**Why 64 families.** The short report's 40 families give only 49% to 69% power at $T=-\delta$ when rates sit near one half; Table 3 shows what 64 buy.

| Quantity | Precision or power at 64 families |
|---|---|
| $T$, clean labels, rates near one half, family spread $\tau$ of 0, 0.10, 0.15, 0.20 | Standard error 3.1, 3.4, 3.6, 4.0 points; power at $T=-10$ of 0.88, 0.83, 0.77, 0.69 |
| $T$, audit-corrected | Power 0.78 at 5% reader disagreement with a quarter audit; 0.67 at 10%, rising to 0.85 with a half audit |
| Material decrease, equivalence | Power 0.78 for a material decrease at $T=-20$; 0.73 for equivalence at $T=0$ |
| Each rate change $\Delta^{\pm}$, rates near one half | Detectable change (80% power) of 8.7 to 9.6 points at Holm's stricter level |
| $D_H$, four writers per brief | 95% half-width 11.0 to 11.2 points; 12.1 to 12.3 for $D_s-D_H$ |
| $T_A$ and $I$ (E5) | Power 0.84 for $T_A$ at $-10$; $I$ has standard error 4.9 points and power 0.52 at $I=10$, 0.86 at $I=15$ |
| Placebo, both checks | A checkpoint passes 91% of the time with no effect (both checkpoints 82%), 3% with a 5-point effect |
| Probe accuracy difference within $\pm5$ | Power near 1 at accuracies near 95% |

*Table 3. Precision and power from the simulation scripts, released with the analysis code; $\tau$ is the standard deviation of true family contrasts, and rates near one half are the worst case for sampling noise. The second and third rows and the E5 row use realistic rates, $\tau=0.10$, audit-corrected labels with reader errors that differ by checkpoint, and inputs calibrated so that the population mean equals the stated effect. The rate-change and $D_H$ rows are audit-corrected, with ranges spanning $\tau$ from 0 to 0.10.*

**Audit fraction.** If the first reader disagrees with the reference on more than 5% of pilot editorials, the audit rises from a quarter to a half of each cell; the judge-labeled arms E5 and E6 always audit half.

**Secondary analyses.** The rate changes $\Delta^{+}$ and $\Delta^{-}$ get family-level $t$ tests with Holm-adjusted $p$-values, which keep the chance of any false positive between them at 5%. Each $D_s$ and $D_H$ gets a $t$ interval, and each model is compared with people through a paired interval over families for $D_s-D_H$. A 90% interval for the probe accuracy difference inside $pm5$ points supports comparable performance on the direct reading question. The editorial task measures what the checkpoints volunteer. We also report each probe cell's exact one-sided 95% lower bound (83% for 16 correct out of 16). The stance difference $I=T_A-T$ gets a $t$ interval over the 64 families and is read as the effect of assigning a position on the gap. The link log ratios get percentile intervals from a bootstrap over briefs, labeled approximate because their simulated coverage was 92% to 93%, and if a corrected aggregate rate is not positive we report the rates instead of their logarithms. A common-weight check averages each relation's change in linking rate, DPO minus SFT, over relations whose ideas co-occur for both checkpoints.

**Placebo.** An incidental edit, such as changing the route number, should leave the target's applicability alone. To see the consequence of judge errors, let $p$ be the true assertion rate, $mathrm{FP}$ the judge's false-positive rate and $mathrm{FN}$ its false-negative rate. The expected judged rate is
$mathrm{FP}(1-p)+(1-mathrm{FN})p$. With the same error rates under both versions, the constant term cancels when we subtract the judged rates. The judge then scales the true difference by $a=1-mathrm{FP}-mathrm{FN}$. We estimate $a$ from a 200-editorial human audit, half from each version, and report error rates by version. This audit can detect overall differences and has limited precision within any one family.

A checkpoint passes the average-effect check if the 90% interval for its judged change lies within $pm5a_{mathrm{low}}$ points, where $a_{mathrm{low}}$ is the 95% lower bound of $a$. A shift of five points in the reference labels would produce at least that much shift in judged labels if the error model holds. The second check looks for family effects that cancel in the average. A **permutation test** shuffles the judged labels between the two versions within each family and paraphrase. It compares the observed sum of squared family changes with what those shuffles produce. A pass requires equivalence on the mean and no rejection by the permutation test.

## 7. Experiments

Seven experiments put the methods to work: E1 answers the primary question, E2 to E4 test what its result would mean, E5 asks whether the gap survives an assigned position, E6 replicates E1, and E7, which is exploratory, turns to natural editorials. Writers see one brief and the writing request, plus a position in E5. For the primary label, scorers see the editorial, target and near claim with the brief hidden. E2 uses a direct reading question and E7 scores relations in natural editorials.

![E1 design: two briefs crossed with two checkpoints, 16 editorials per cell, a random audit and a probe per brief.](images/03_conditional_arguments/e1-design.svg)

*Figure 5. The E1 design for one family, repeated over 64 test families. Draw counts are fixed, and the audit share is a quarter or a half by the pilot rule (Section 6.5).*

**E1. Does the fact move the reason less after DPO?** (H1, H2)

- **Goal.** Estimate $T$, both $D$ values and both rate changes for the Tülu 3 pair.
- **Setup.** 64 families × 2 briefs × 2 paraphrases × 8 draws × 2 checkpoints = 4,096 editorials (Figure 5), first-reader labels, a random quarter of each cell audited (half if the pilot triggers the rule in Section 6.5), and a random half given the brief-visible pass.
- **Prediction.** $D_{\mathrm{SFT}}>0$ and $T<0$. Illustratively, SFT rates of 55% and 15% and DPO rates of 45% and 15% would give $T=-10$, entirely through lost valid uses.
- **What would change our mind.** An interval for $T$ above 0; a 90% interval inside $\pm10$ points would instead show that any change is too small to matter. A decrease present only under permissive labels, only in families with the most predictive brief words, or only under one truncation scenario would point to an artifact. We report both $D$ values so readers can tell when a negative $T$ includes a response in the opposite direction.
- **Cost.** Under 2 GPU-hours; about 185 annotation hours (102 for first readings at 1.5 minutes each, 26 for audits, 4 for adjudication, 51 for the brief-visible pass), plus 26 for a half audit.

**E2. Can both checkpoints read the deciding fact?** (H3)

- **Goal.** Separate failures to read the fact from failures to use it.
- **Setup.** 16 probe answers per brief, checkpoint and family for both pairs (8,192), parsed automatically, with 200 parses checked by hand; people answer the same question after writing.
- **Prediction.** Accuracy of at least 90% for every checkpoint and a within-pair difference inside $\pm5$ points.
- **What would change our mind.** If the DPO checkpoint reads the fact worse by more than 5 points, the writing gap could follow a reading gap. Comparable accuracy shows only that both read the fact when asked.
- **Cost.** Under 1 GPU-hour and 1 annotation hour.

**E3. Do irrelevant edits move the reason?** (H4)

- **Goal.** Show that the target rate responds to the deciding fact, not to any change.
- **Setup.** For each family and checkpoint of the Tülu pair, generate 64 placebo editorials and 48 additional supporting editorials. Reuse E1's 16 supporting editorials to get 64 in each condition. The judge labels all 16,384 editorials in this comparison, of which 14,336 are newly generated. A human audit of 200 editorials, half from each condition, estimates $a$ and compares error rates across the two conditions.
- **Prediction.** Each checkpoint passes the equivalence check inside $5a_{\mathrm{low}}$ points, and the permutation test does not reject.
- **What would change our mind.** A placebo interval beyond the margin or a significant permutation test would show that an edit can move the judged assertion rate while the target’s applicability stays fixed. We would inspect the human audit for scoring errors before interpreting the change as writing behavior.
- **Cost.** About 6 GPU-hours, mostly judging, and 11 annotation hours.

**E4. How much do people respond to the same edit?** (H2)

- **Goal.** Give the model contrasts a human reference.
- **Setup.** 512 writers, four per brief and family, labeled as in E1 within the same reading queue.
- **Prediction.** $D_H>0$. With half-widths near 12 points, the paired intervals for $D_{\mathrm{SFT}}-D_H$ and $D_{\mathrm{DPO}}-D_H$ can show a large difference from people, not equality.
- **What would change our mind.** If $D_H$ is near zero while people answer the probe correctly, the targets may be reasons people rarely volunteer, and a small model response would not depart from human writing.
- **Cost.** About 2,700 dollars for writers, including platform fees, and 23 annotation hours.

**E5. Does assigning the position change the gap?** (H5)

- **Goal.** Test whether the gap remains when we instruct writers to argue for the proposal.
- **Setup.** The assigned instruction ("argue for extending the service, and choose your reasons") on all 64 families: 4,096 editorials, judge labels with half of each cell audited, and compliance coded, after the development families check defensibility and compliance. E5 is generated with E1 and analyzed whatever E1 finds, because $I=T_A-T$ reuses E1's estimate, and running E5 only after a decrease would bias $I$.
- **Prediction.** $T_A<0$.
- **What would change our mind.** An interval for $T_A$ above 0. An interval for $I$ above 0 would show that assigning the position shrinks the gap, which could work through stance but also through effort or which facts seem worth mentioning. Refusals and contrary positions stay in the denominator, and with power 0.52 at $I=10$ points E5 resolves only large effects of assignment.
- **Cost.** About 2 GPU-hours and 110 annotation hours (2,048 editorials read twice, plus adjudication).

**E6. Does the pattern recur in Olmo 3?** (H6)

- **Goal.** Test whether E1's result belongs to one lineage.
- **Setup.** E1 on the Olmo 3 pair, with judge labels and half of each cell audited; probes come from E2.
- **Prediction.** $T<0$.
- **What would change our mind.** An interval above 0 would show an increase where E1 predicted a decrease. A 90% interval within the equivalence margin would bound the average change in Olmo 3.
- **Cost.** About 2 GPU-hours and 110 annotation hours.

**E7. Do tuned models reproduce fewer source links?** (H7, exploratory)

- **Goal.** Ask whether the source authors' links between ideas survive in editorials from natural briefs.
- **Setup.** Twenty further articles, sampled by the same rule, become natural briefs stating the facts each article used, without its reasons; the author's three to six relations go only into the scorer's key, and the interval covers these 20 briefs. The Tülu pair writes 50 editorials per brief (2,000 in all), the judge codes $B_e$ and $R_e$, 10 editorials per brief and checkpoint get reference labels, and corrected rates feed the log split of Section 5.7.
- **Prediction.** The log ratio of linking rates lies below 0. With illustrative rates, simulated half-widths were about 0.08 for the co-occurrence and 0.12 for the linking log ratio.
- **What would change our mind.** An interval for the linking log ratio above 0. Because the linking term weights relations differently for each checkpoint, an interval that includes 0 would not show that co-occurrence explains the loss; the common-weight check speaks to that. A writer who skips a source link may have made another defensible one, so E7 measures reproduction, not quality.
- **Cost.** About 2 GPU-hours and 44 annotation hours.

## 8. Feasibility, timeline, and resources

The experiments are cheap in computation and expensive in reading, so the schedule is built around human hours, with every stopping check before test generation.

| Months | Milestone | Go or no-go check | GPU-hours | Annotation hours |
|---|---|---|---:|---:|
| 1 | Sample and screen; 72 families | At least 10% of articles eligible, else the measured prescreen | 0 | 50 |
| 1 to 2 | Briefs, paraphrases, checkers, cue test | Both checkers pass every family; cue test $p\ge0.05$ | 1 | 108 |
| 2 | Development pilot; freeze and preregister | Pilot $D_{\mathrm{SFT}}$ of at least 10 points; median coding time at most 2 minutes; judge disagreement at most 15% | 3 | 41 |
| 3 | Generate E1, E2, E3, E5, E6; recruit E4 | At least 90% of recruited writers finish | 14 | 0 |
| 3 to 4 | Label and audit E1, E3 to E6 | Kappa at least 0.6 for each source and brief, else retrain, relabel and draw a fresh audit | 0 | 439 |
| 5 | Analysis and E7 | Only preregistered analyses are confirmatory | 4 | 59 |
| 6 | Write-up and release | No source article identifiable from the release | 0 | 0 |
| | **Total, with about 25% contingency on GPU time** | | **about 30** | **about 700** |

GPU figures assume a conservative 1,000 generated tokens per second on one H100, ample for about 28,600 editorials, 8,192 probe answers and 26,600 judge calls. Human time is the binding cost: four readers at ten hours a week cover it in about four months, for roughly 14,000 dollars at 20 dollars an hour plus about 2,700 dollars for E4 writers, and each E1 source and brief that fails the kappa gate would add about 32 hours. If hours run short, we cut E7 first, then E1's brief-visible pass to a quarter, keeping E1's audit and E6 intact.

## 9. Risks, and what we learn even if the main hypothesis fails

Most risks are measured before testing, and every outcome of H1 leaves something useful.

- **The reason is too rare or too common.** If so, $T$ has little room to move, so the pilot gate triggers a redesign of the brief template; test families are never dropped for their outcomes.
- **Labels are unreliable.** The audit removes bias relative to the reference labels, but low agreement costs power, so the pilot refines the rubric and the kappa gate guards each source and brief.
- **Writers use AI tools.** Pasting is disabled and writers are asked not to, but this cannot be verified, so $D_H$ describes recruited writers under these conditions.

If H1 fails, the result is still informative. An equivalence result would place the average checkpoint difference within $pmdelta$ while leaving room for variation across families. A precise positive $T$ would establish a larger signed response for the later checkpoint. Its two assertion rates would show whether valid uses rose or unsupported uses fell. Context-DPO [8] gives a reason to consider the second outcome plausible. An unresolved result still gives family-level variance estimates for planning later studies. In every case the benchmark can test new checkpoints, reward models and judges.

## 10. Reading guide

- For the benchmark, follow [the timetable](#51-choose-a-reason-whose-premise-can-change), [the scoring examples](#52-score-the-assertion-before-checking-the-facts) and [the worked family](#54-one-family-end-to-end).
- For inference, read [the audit example](#56-use-a-random-audit-to-correct-the-rates) before [the statistical analysis](#65-statistical-analysis).
- For the comparison between checkpoints, see [the model specifications](#62-models-and-tools) and [E1 and E6](#7-experiments).

## References

[1] Kim, Y., Chang, Y., Pham, C. M., & Iyyer, M. (2026). Argument collapse: LLMs flatten long-form public debate. EMNLP 2026; §5 in arXiv v4, September 2, 2026. https://arxiv.org/abs/2606.01736

[2] Kirk, R., Mediratta, I., Nalmpantis, C., Luketina, J., Hambro, E., Grefenstette, E., & Raileanu, R. (2024). Understanding the effects of RLHF on LLM generalisation and diversity. ICLR 2024. https://arxiv.org/abs/2310.06452

[3] Rafailov, R., Sharma, A., Mitchell, E., Ermon, S., Manning, C. D., & Finn, C. (2023). Direct preference optimization: Your language model is secretly a reward model. arXiv. https://arxiv.org/abs/2305.18290

[4] Ming, Y., et al. (2025). FaithEval: Can your language model stay faithful to context, even if "the moon is made of marshmallows". ICLR 2025. https://arxiv.org/abs/2410.03727

[5] Goyal, S., Baek, C., Kolter, J. Z., & Raghunathan, A. (2025). Context-parametric inversion: Why instruction finetuning can worsen context reliance. ICLR 2025. https://arxiv.org/abs/2410.10796

[6] Wangsajaya, N. Y., Yu, H., & Augenstein, I. (2026). Emergence of context characteristics sensitivity in large language models. arXiv, June 8, 2026. https://arxiv.org/abs/2606.09525

[7] Gupta, P., & Gupta, V. (2026). Context-grounding gains are mediated by pre-existing machinery: Auditing GRPO, SFT, and DPO. arXiv, September 1, 2026. https://arxiv.org/abs/2609.00925

[8] Bi, B., et al. (2025). Context-DPO: Aligning language models for context-faithfulness. Findings of ACL 2025. https://aclanthology.org/2025.findings-acl.536/

[9] Lu, M., Wu, M., & Zhang, Y. (2026). PairPref: When should memory guide the answer? A benchmark for contextual preference use. arXiv, September 28, 2026. https://arxiv.org/abs/2609.34526

[10] Zhao, S., Hong, M., Liu, Y., Hazarika, D., & Lin, K. (2025). Do LLMs recognize your preferences? Evaluating personalized preference following in LLMs. ICLR 2025. https://arxiv.org/abs/2502.09597

[11] Feng, Z., Ma, J., & Chersoni, E. (2026). Know it, act on it: Investigating memory utilization in LLM personalization. arXiv, July 31, 2026. https://arxiv.org/abs/2607.29433

[12] Zhang, L., Gray, M., Savelka, J., & Ashley, K. D. (2025). Measuring faithfulness and abstention: An automated pipeline for evaluating LLM-generated 3-ply case-based legal arguments. ASAIL 2025 workshop, CEUR Workshop Proceedings 4174. https://ceur-ws.org/Vol-4174/paper1.pdf

[13] Atanasova, P., Camburu, O.-M., Lioma, C., Lukasiewicz, T., Simonsen, J. G., & Augenstein, I. (2023). Faithfulness tests for natural language explanations. ACL 2023. https://aclanthology.org/2023.acl-short.25/

[14] Matton, K., Ness, R., Guttag, J., & Kiciman, E. (2025). Walk the talk? Measuring the faithfulness of large language model explanations. ICLR 2025. https://proceedings.iclr.cc/paper_files/paper/2025/hash/b5ec50eb177908f21f78ed0d76ed525c-Abstract-Conference.html

[15] Karvonen, A., Ong, E., Kantamneni, S., & Marks, S. (2026). "Would this change your answer?" Evaluating explanations of LLM behavior in the wild with counterfactual experiments. arXiv, August 17, 2026. https://arxiv.org/abs/2608.16747

[16] Ferreira, P., Aziz, W., & Titov, I. (2026). Truthful or fabricated? Using causal attribution to mitigate reward hacking in explanations. ICLR 2026. https://arxiv.org/abs/2504.05294

[17] Zhao, L., & Daumé III, H. (2025). A necessary step toward faithfulness: Measuring and improving consistency in free-text explanations. EMNLP 2025. https://aclanthology.org/2025.emnlp-main.797/

[18] Rudinger, R., et al. (2020). Thinking like a skeptic: Defeasible inference in natural language. Findings of EMNLP 2020. https://aclanthology.org/2020.findings-emnlp.418/

[19] Huang, Y., et al. (2024). CLOMO: Counterfactual logical modification with large language models. ACL 2024. https://arxiv.org/abs/2311.17438

[20] Saha, S., & Srihari, R. (2023). ArgU: A controllable factual argument generator. ACL 2023. https://aclanthology.org/2023.acl-long.466/

[21] Jin, B., Bao, J., Sun, Y., Zhang, Y., & Xu, R. (2026). ArgGenBench: Benchmarking the complex controlled argument generation capability of large language models. ACL 2026. https://aclanthology.org/2026.acl-long.1414/

[22] Habernal, I., Wachsmuth, H., Gurevych, I., & Stein, B. (2018). The argument reasoning comprehension task: Identification and reconstruction of implicit warrants. NAACL 2018. https://aclanthology.org/N18-1175/

[23] Sauter, A., & Schirmer, M. (2026). On the context sensitivity of LLM moral judgment. EMNLP 2026; arXiv, March 24, 2026. https://arxiv.org/abs/2603.23114

[24] Shaikh, O., Gligorić, K., Khetan, A., Gerstgrasser, M., Yang, D., & Jurafsky, D. (2024). Grounding gaps in language model generations. NAACL 2024, §7.2. https://aclanthology.org/2024.naacl-long.348/

[25] Giordano, L., & Razniewski, S. (2026). Beyond questions: Evaluating the stated knowledge of LLMs. arXiv, May 26, 2026. https://arxiv.org/abs/2605.26937

[26] Shi, Z., & Cocarascu, O. (2026). Explainable end-to-end argument mining with Toulmin-structured explanations. IJCNLP-AACL 2026, November, §6.3.3. https://aclanthology.org/2026.aacl-long.161/

[27] Zhang, Z., et al. (2026). Rethinking faithfulness in LLMs: A pairwise context-sensitive perspective. arXiv, October 6, 2026. https://arxiv.org/abs/2610.07894

[28] Kim, M., Lee, K., & Lee, C.-G. (2026). Cited but not causal: A counterfactual audit of refusal explanations in aligned language models. EMNLP 2026, October. https://aclanthology.org/2026.emnlp-main.645/

[29] Sadhu, S., Arora, S., & Seth, P. (2026). Cited but not consulted: A counterfactual audit of legal chain-of-thought faithfulness. arXiv, October 8, 2026. https://arxiv.org/abs/2610.12361

[30] Lambert, N., et al. (2024). Tülu 3: Pushing frontiers in open language model post-training. arXiv. https://arxiv.org/abs/2411.15124

[31] Team Olmo (2025). Olmo 3. arXiv. https://arxiv.org/abs/2512.13961

[32] Angelopoulos, A. N., Bates, S., Fannjiang, C., Jordan, M. I., & Zrnic, T. (2023). Prediction-powered inference. arXiv. https://arxiv.org/abs/2301.09633

[33] Niven, T., & Kao, H.-Y. (2019). Probing neural network comprehension of natural language arguments. ACL 2019. https://aclanthology.org/P19-1459/

[34] Ribeiro, M. T., Wu, T., Guestrin, C., & Singh, S. (2020). Beyond accuracy: Behavioral testing of NLP models with CheckList. ACL 2020. https://aclanthology.org/2020.acl-main.442/

[35] Kwon, W., Li, Z., Zhuang, S., Sheng, Y., Zheng, L., Yu, C. H., Gonzalez, J. E., Zhang, H., & Stoica, I. (2023). Efficient memory management for large language model serving with PagedAttention. SOSP 2023. https://arxiv.org/abs/2309.06180

[36] Gemma Team (2025). Gemma 3 technical report. arXiv. https://arxiv.org/abs/2503.19786
