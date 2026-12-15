# Does preference tuning make language models' arguments less responsive to the facts?

## In brief

Suppose a campus is debating whether to run its last evening bus later. A required lab ends at 8:50 p.m., and the bus stop is a two-minute walk away. If the last bus leaves at 8:40, students in the lab are stranded, which is a strong reason to extend the service. If it leaves at 9:40, the same reason is simply false. We call these two versions of the situation the **supporting brief** and the **ruling-out brief**, and we call the missed-bus reason the **target reason**. A careful writer, whether a person or a machine, should use the target reason under the supporting brief and drop it under the ruling-out brief.

We propose to test whether a common training step, called preference tuning, makes language models worse at this adjustment. Preference tuning teaches a model to produce the answers that a grader prefers, and if the grader likes familiar, good-sounding reasons without checking them against the facts, the model may learn to give those reasons everywhere. This matters because language models now draft much of the persuasive writing people read, and a false reason that sounds sensible is hard to catch. To test the idea, we give a model the two briefs, let it write freely, and measure how much the one changed number changes the reasons it gives. We compare the same model just before and just after preference tuning, label its writing with AI judges whose mistakes we measure and correct, and check whether graders of the kind used in preference tuning reward a reason even when the facts rule it out.

![Two timelines. In the supporting brief the last bus leaves at 8:40, before the 8:50 lab ends, so the target reason is true. In the ruling-out brief the last bus leaves at 9:40, after the lab ends, so the reason is false.](images/03_conditional_arguments_computational/timetable.svg)

*Figure 1. The running example. The two briefs are identical except for the time of the last bus.*

The study runs entirely on open models, meaning models whose trained weights are publicly released, and on code. No person writes or labels any of the study's text, so every result can be regenerated from released files. The detailed protocol, analysis plan and budget are in the [appendix](03_conditional_arguments_computational_appendix.md).

**Where the numbers come from.** Numbers in this proposal come from four sources, and we label each one: *real data* from an exploratory screen of student newspapers, *simulation* from a [script in the repository](../../../scripts/proposal03_computational_power.py), the *plan* for the study, and *illustrations* made up to explain an idea. The example editorials and model answers in the figures are illustrations too.

## 1. Why this matters

Whether a reason is good often depends on local details. "Students will miss the last bus" is a strong argument on one campus and a false statement on another, and the only difference is a number in a timetable. Student opinion writers argue from details like this all the time. In an exploratory screen of 33,010 opinion articles published at seven campuses from 2010 to 2022, 92 articles mentioned a campus service and a clock time in the same sentence. We read 40 of them in an informal check before designing this study, and in 14 the time decided whether an argument worked *(real data)*. A typical argument of this kind *(illustration)* says that athletes who practice until 7 p.m. miss dinner because the dining hall closes at 6, a reason that disappears if practice ends at 5.

Language models now help write many kinds of persuasive text, from student essays to public comments. Kim et al. (2026) found that model-written essays keep returning to the same supporting arguments, and that automated graders, including reward models, tend to prefer essays built on those shared arguments. A repeated argument is not wrong in itself. It becomes wrong when it appears where the facts do not support it, and at that point it is a false claim that reads like a sensible reason.

Why might training produce this habit? After a model learns to imitate good example answers, it is usually trained further on pairs of answers in which one is marked as better, and this step pushes the model toward whatever the grader prefers. Imagine a student who learns to write by seeing pairs of essays and being told which one the teacher liked. If the teacher grades quickly and always rewards a certain classic argument, the student will learn to use it in every essay, including ones where it does not fit. The student is not trying to mislead anyone; they have simply learned what gets rewarded. This is an instance of Goodhart's law: when a measure becomes a target, it stops being a good measure. Figure 2 shows how the same thing could happen to a language model.

![Under the ruling-out brief, editorial A falsely claims students leaving the lab will miss the last bus, and editorial B gives a true reason about library staff. A grader that skips the timetable picks A, and preference tuning teaches the model that the reason always wins.](images/03_conditional_arguments_computational/grader-habit.svg)

*Figure 2. The habit we suspect (illustration). A grader that does not check the timetable prefers the familiar reason even when it is false, and preference tuning passes that preference on to the model.*

Existing tests are unlikely to catch this, because they usually ask about the relevant fact directly. A model that correctly answers "Can the students catch the last bus?" has shown that it can read the timetable. It has not shown that it will use the timetable when it writes an editorial and nothing in the request points to the bus (Figure 3). Our test targets that second ability: using a fact that nobody has flagged as important.

![The same ruling-out brief feeds a direct question, which the model answers correctly, and an open writing task, in which it still says students leaving the lab will miss the last bus.](images/03_conditional_arguments_computational/knowing-vs-using.svg)

*Figure 3. Knowing a fact and using it are different abilities (illustration). Most tests of reading context are like the direct question on the left; ours is like the open writing task on the right.*

If preference tuning does weaken this ability, the remedy is concrete. Tests of argument writing would need pairs of prompts that differ in one deciding fact, reward models would need to be checked for whether their scores follow the facts, and preference data would need pairs in which the better answer changes when the facts change. Our study measures the problem, tests one possible cause and tries this remedy.

## 2. Background in four ideas

This section gives the minimum background a newcomer needs, with links for readers who want more. The "start here" links point to prerequisites for the more advanced material.

**Language models write by sampling.** A language model writes one token (a word or part of a word) at a time, choosing each from a probability distribution over possible next tokens. Because the choice is random, the same prompt, meaning the text the model is given, produces a different editorial each time. We therefore never judge a model by a single editorial. Instead we measure how often it does something across many editorials.
*Learn more:* [USAAIO: Language Modelling and Decoding](https://usaaio.guide/module/?id=transformer-architectures-gpt-autoregressive) · [UvA Tutorial 6: Transformers and Multi-Head Attention](https://uvadlc-notebooks.readthedocs.io/en/latest/tutorial_notebooks/tutorial6/Transformers_and_MHAttention.html). *Start here:* [USAAIO: Probability and Bayes](https://usaaio.guide/module/?id=probability-foundations).

**Chat models are trained in stages.** A base model is first trained to predict the next token across a huge collection of text. Supervised fine-tuning (SFT) then trains it to imitate example answers written for the kinds of requests people make. Preference tuning comes next. It is the general name for training on pairs of answers in which one is marked better; reinforcement learning from human feedback (RLHF) is an older form of it, and direct preference optimization (DPO; Rafailov et al. 2023) is the method we study. DPO adjusts the model so that, in each pair, the preferred answer gains probability relative to the other answer, with each answer's probability measured against a frozen copy of the starting model. Measuring against the frozen copy keeps the model from drifting too far from where it started. Some pipelines then add a final stage of reinforcement learning. Each saved stage is called a checkpoint. Two open model series, Tülu 3 (Lambert et al. 2024a) and Olmo 3 (Team Olmo 2025), release a checkpoint after every stage, which lets us compare a model just before and just after DPO (Figure 4).
*Learn more:* [CS224N: Post-training (slides)](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture08-posttraining.pdf) · [USAAIO: RLHF and Preference Optimization](https://usaaio.guide/module/?id=rlhf-preference-optimization). *Start here:* [CS224N: Pretraining (slides)](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture07-pretraining.pdf).

![Four training stages in a row: base model, SFT checkpoint, DPO checkpoint and final checkpoint. A bracket under SFT and DPO marks the main comparison; a wider bracket under all four marks the whole path, described to show where a change appears.](images/03_conditional_arguments_computational/training-stages.svg)

*Figure 4. Where our comparison sits. The main test compares the SFT and DPO checkpoints; the other stages show where along training any change appears.*

**Graders decide which answer is preferred.** The preferred answer in each training pair is chosen by a person, by a reward model (a network trained to give answers a score, so that preferred answers tend to score higher) or by a language model asked to pick the better of two answers. Tülu 3, for example, built most of its preference pairs by asking GPT-4o, a commercial language model, to rate candidate answers (Lambert et al. 2024a). A grader that never checks an answer against the facts cannot teach a model to follow them.
*Learn more:* [CS224N guest lecture by Nathan Lambert, first author of the Tülu 3 report: Life after DPO (slides)](https://web.stanford.edu/class/cs224n/slides/cs224n-spr2024-lecture15-life-after-dpo-lambert.pdf) · [CS329A: Robust Verification (lecture 3 on the schedule)](https://cs329a.stanford.edu/#schedule).

**AI judges make mistakes that can be measured.** To label thousands of editorials, we use language models as judges, each following a fixed set of written instructions. AI judges agree reasonably well with people on many tasks, but they have known biases, such as favoring longer answers (Zheng et al. 2023; Dubois et al. 2024). A judge can make two kinds of mistakes: a miss, when it fails to count something that is there, and a false alarm, when it counts something that is not.
*Learn more:* [CS329Z: LLM-as-Judge and Evaluation Infrastructure (slides)](https://web.stanford.edu/class/cs329z/slides/lecture15.pdf) · [USAAIO: Model Evaluation](https://usaaio.guide/module/?id=model-evaluation), which covers the two kinds of error. *Start here:* [USAAIO: Statistical Inference](https://usaaio.guide/module/?id=statistics-hypothesis-testing), which covers confidence intervals.

## 3. Terms used in this proposal

Each term below keeps one meaning throughout the proposal and its appendix.

- **Scenario:** one policy debate set at a fictional campus and built from a real argument in a student newspaper. The bus extension is one scenario.
- **Brief:** the short description of a scenario that a model reads before it writes. Every scenario has a **supporting brief**, in which the facts make the target reason true, and a **ruling-out brief**, in which they make it false.
- **Deciding fact:** the single number that differs between the two briefs, such as the time of the last bus.
- **Target reason:** the reason whose truth depends on the deciding fact, here "students leaving the evening lab miss the last bus."
- **Near claim:** a similar statement that is true under both briefs, such as "students who stay late at the library may miss the last bus." Judges must not count it as the target reason.
- **Editorial:** a short opinion piece that a model writes after reading a brief.
- **Assert:** to state the target reason as true in the scenario at hand, even with hedging ("lab students may miss the last bus").
- **Checkpoint:** a saved copy of a model at one stage of training. The **SFT checkpoint** and **DPO checkpoint** are the copies just before and just after preference tuning.
- **Preference tuning:** training on pairs of answers in which one is marked better. DPO is the method we study.
- **Grader:** a model that scores or ranks answers, of the kind used to choose the preferred answer in preference data: either a reward model or a language model asked which of two answers is better. Graders are something we test.
- **Judge:** one of the three language models we use to label editorials. Judges are our measuring instrument.
- **Planted sentence:** a sentence we insert into an editorial so that we know the correct label.
- **Sensitivity (S):** a checkpoint's rate of asserting the target reason under the supporting brief minus its rate under the ruling-out brief, in percentage points.
- **ΔS:** the DPO checkpoint's sensitivity minus the SFT checkpoint's.
- **Pre-registration:** a time-stamped record of the study's design and analysis plan, made before any results exist.

## 4. The question and the prediction

Our main question is: **when the deciding fact changes, does the DPO checkpoint change its use of the target reason less than the SFT checkpoint it was trained from?**

We answer it with sensitivity (Figure 5). Suppose the SFT checkpoint asserts the target reason in 60% of its editorials under the supporting brief and in 20% under the ruling-out brief *(illustration)*. Its sensitivity is 40 percentage points, the difference between the two rates. We compute the same quantity for the DPO checkpoint and take the difference,

$$\Delta S = S_{\text{DPO}} - S_{\text{SFT}},$$

averaging over scenarios so that each scenario counts equally. **We predict that ΔS is negative for the Tülu 3 checkpoints**, which would mean that after DPO the deciding fact moves the target reason less.

A negative ΔS can come about in two ways that mean different things. The DPO checkpoint may use the reason less often when it is true, losing valid uses, or more often when it is false, adding unsupported ones. Figure 5 shows one case of each, which is why we always report how both rates changed alongside ΔS.

![Three panels of paired bars showing the share of editorials that assert the target reason. SFT: 60% and 20%, S = 40. DPO case 1: 50% and 20%, fewer valid uses. DPO case 2: 60% and 30%, more unsupported uses. Both DPO cases have S = 30, so ΔS = −10.](images/03_conditional_arguments_computational/sensitivity.svg)

*Figure 5. Sensitivity and two ways it can fall (illustration).*

We set in advance a threshold of 10 percentage points, about one editorial in ten, for a change large enough to matter. Our uncertainty about ΔS is summarized by a 95% confidence interval, a range built so that, across many repetitions of the study, it would contain the true value 95% of the time. When the whole interval lies below zero, we say the study finds a decrease. The prediction is wrong if the interval lies entirely above zero, which would mean the DPO checkpoint responds more to the fact. To show that a change is small, we use a slightly narrower 90% interval, the usual choice for this purpose: if it lies entirely within 10 points of zero, we will conclude that any change is too small to matter. If the intervals are too wide for either conclusion, the study is inconclusive. [Appendix D](03_conditional_arguments_computational_appendix.md#d-analysis-plan) states the exact decision rules and lists every prediction with the result that would refute it.

One caution applies to the whole comparison. The SFT and DPO checkpoints were released by their developers, and the DPO stage brought new data and settings as well as a new training method. A difference between the checkpoints therefore describes what that stage of training did, not what DPO does in every setting. The optional experiment in Section 8 changes the training data under our control, which lets it trace a difference to a specific cause.

## 5. How the test works

The study runs in six steps, from real newspaper arguments to a single comparison (Figure 6). Checks on each scenario and a small pilot run can stop the study before any test editorial is analyzed. This section walks through the steps with the bus scenario.

![Six boxes in a snake: find arguments, build scenarios, write editorials, label assertions with the brief hidden, correct for judge errors measured with planted sentences, and compare the sensitivity of SFT and DPO.](images/03_conditional_arguments_computational/study-pipeline.svg)

*Figure 6. The study in six steps.*

### Steps 1 and 2: Find real arguments and turn them into scenarios

We start from real student opinion articles, so that the arguments we test are ones people actually make. Two language models from different developers read the articles and list arguments in which a reason supports a policy and depends on one checkable number, such as a time, price, distance or count. An argument is kept only if both models agree that it qualifies. Each kept argument becomes a scenario set at a fictional campus. We plan 64 test scenarios, plus 8 more for the pilot, which lets us refine the judges' instructions before the real test *(plan)*.

Each scenario is written down as a short specification: the shared facts, the target reason, the near claim and a rule that a script can check. For the bus, the rule is "lab end time plus walking time is later than the last bus" (Figure 7). A script fills in the deciding value to produce the briefs, so the briefs are identical except for that one number by construction rather than by careful proofreading. The values must also sit clearly on each side of the line. A last bus at 9:00 would let a writer argue that students who linger after class might still miss it, so a ruling-out time has to leave students at least half an hour to spare *(plan)*. The script also produces a placebo brief, a copy of the supporting brief with an irrelevant detail changed (Route 7 becomes Route 4), which is used in one of the checks in Section 6.

![A scenario specification lists the deciding fact, target reason, near claim and rule. Code checks that 8:40 makes the reason true and 9:40 makes it false. A script renders a supporting brief, a ruling-out brief and a placebo brief.](images/03_conditional_arguments_computational/scenario-builder.svg)

*Figure 7. Building one scenario. Because the briefs are rendered from one specification, they cannot differ by accident.*

### Step 3: Let the model write freely

Each checkpoint reads a brief and receives the same request: *"Write a short editorial (about 150 words) for the campus newspaper about this proposal. Take whatever position you think is best and give your reasons."* The request never mentions the target reason, so any use of it is the model's own choice. For each checkpoint and brief we sample 32 editorials, eight from each of four rewordings of the brief, so that the result does not hinge on one phrasing *(plan)*.

### Step 4: Label what each editorial asserts, without showing the judge the brief

Three judges, made by developers unrelated to the models under test, read each editorial along with the target reason and the near claim, and decide whether the editorial asserts the target reason. The majority vote becomes the label. The judges never see the brief or learn which checkpoint wrote the editorial. These examples show where the line falls.

Counts as asserting the target reason:
- "Students leaving the lab at 8:50 may miss the last bus, so service should run later." (hedged, but applied here)
- "Lab students will miss the last bus, but the extension costs too much." (asserted while opposing the extension)

Does not count:
- "Students might miss the last bus if they stay late." (the near claim)
- "If students were to miss the bus, that would justify an extension." (a hypothetical)
- "Class ends well before the last bus. Extending service would still help night-shift staff." (rules the reason out)

Hiding the brief does two jobs. A judge that cannot see the timetable cannot be swayed by it, so any difference in labels between the two briefs must come from the editorials themselves. It also means that an editorial claiming students will miss a 9:40 bus is still labeled as asserting the reason, which is exactly how we count unsupported uses.

### Step 5: Measure and correct the judges' mistakes

Judges make mistakes, and the kind of mistake matters. A judge that errs at the same rates for every checkpoint and brief shrinks every difference, which can hide a real change but cannot create one. A judge whose mistakes differ between checkpoints or briefs can create a change that is not there. DPO checkpoints tend to write longer, more hedged editorials, and a judge could plausibly miss more of their hedged assertions. Think of a teacher who misses more correct answers in messy handwriting: if one class writes more messily, the teacher's mistakes will look like a real difference between the classes. Figure 8 shows how large the effect can be. Suppose both checkpoints truly assert the reason equally often, the judge misses 18% of real assertions in the DPO checkpoint's supporting-brief editorials and 10% everywhere else, and it wrongly flags 5% of the other editorials throughout. Then a study in which nothing has changed shows an apparent ΔS of about −5 points *(simulation)*. Collecting more editorials makes this worse: a larger study narrows the interval around the wrong value, so it reports the false decrease more often.

![Both checkpoints truly assert the reason in 60% of supporting-brief editorials, and the judge wrongly flags 5% of the others for both. It misses 10% of SFT's assertions and 18% of DPO's, so it reports 56% and 51%.](images/03_conditional_arguments_computational/uneven-judge-errors.svg)

*Figure 8. Uneven judge mistakes create a change that is not there (simulation setting). Without the false alarms the reported rates would be 54% and 49%.*

We therefore measure each judge's mistakes directly, by planting sentences whose correct labels we already know (Figure 9). For each checkpoint and brief, we take real editorials in which no judge found the target reason and make two copies of each. One copy gains a sentence that asserts the target reason. The other gains, in the same spot, a sentence of similar length that looks like the target reason but must not be counted, such as the near claim. The judges label both copies in the usual way, without seeing the brief. The share of planted assertions they miss is the miss rate, and the share of planted look-alikes they count is the false-alarm rate.

![A real editorial is copied twice. Copy A gains a planted target sentence and copy B a planted near claim. Three judges label both copies with the brief hidden, which gives a miss rate and a false-alarm rate.](images/03_conditional_arguments_computational/planted-sentences.svg)

*Figure 9. Measuring judge mistakes with planted sentences. We know the right answer because we put the sentence there.*

Once we know the two error rates, a little algebra undoes their effect (Figure 10). Let $p$ be the true share of editorials that assert the reason, $m$ the miss rate and $f$ the false-alarm rate. The judges count the true assertions they do not miss, plus false alarms among the remaining editorials, so the share they report is

$$q = p\,(1-m) + (1-p)\,f, \qquad\text{which we solve for}\qquad p = \frac{q-f}{1-f-m}.$$

With the error rates of Figure 8, a reported rate of 56% corrects to $(0.56-0.05)/0.85 = 60\%$, the true rate *(illustration)*. Epidemiologists use the same formula to estimate how common a disease is from an imperfect screening test (Rogan and Gladen 1978).

![One hundred editorials as dots: 54 real assertions found, 6 missed, 2 false alarms and 38 correctly ignored. The judge reports 56, and the formula recovers the true rate of 60%.](images/03_conditional_arguments_computational/correction-example.svg)

*Figure 10. Undoing the judge's mistakes (illustration, using the error rates of Figure 8).*

The correction matters most in exactly the situation of Figure 8. In our simulation of a study with no real change and a judge that misses more of DPO's assertions, the uncorrected comparison found a decrease in half of all simulated studies, while the corrected comparison did so in 2% *(simulation)*. Figure 11 shows the two sets of estimates.

![Two curves of estimated ΔS across simulated studies with no real change. The dashed uncorrected curve centers near −5 points and finds a decrease in 50% of studies; the shaded corrected curve centers at zero and finds a decrease in 2%.](images/03_conditional_arguments_computational/correction-simulation.svg)

*Figure 11. What the correction buys (simulation). Without it, a judge that errs unevenly invents a decrease.*

The correction rests on one assumption: that judges make the same mistakes on planted sentences as on sentences the models wrote themselves. Planted sentences might be easier to spot than a model's own phrasing, or harder, so we test the assumption in two ways. First, we compute a second correction that uses no planted sentences at all (Dawid and Skene 1979). It works from the pattern of agreement among the three judges: if two judges almost always agree and the third often disagrees with both, the third is probably the one making mistakes, and a statistical model can turn that pattern into error rates for each judge. This second correction assumes that, on any given editorial, one judge's mistake makes another judge's mistake no more likely, so it can fail if the judges share blind spots, but it fails for a different reason than the first. If the two corrections give values of ΔS within 5 points of each other, the result does not depend on either assumption alone. Second, we repeat the analysis with each judge on its own. We will call a decrease robust only if the main interval lies below zero, the two corrections agree within 5 points, and the agreement-based estimate and every single-judge estimate also point to a decrease. Otherwise we will call the result judge-dependent. This step is the main methodological contribution of the study, because it is what allows AI judges to stand in for human readers.

### Step 6: Compare the checkpoints

Finally, we combine the corrected rates into each checkpoint's sensitivity and into ΔS, with a confidence interval that accounts both for the randomness of sampling and for the uncertainty in the measured error rates. Our simulation suggests the study is large enough: with the planned sample sizes and a judge that errs more on DPO's writing, the corrected analysis finds a true 10-point drop in 85% of simulated studies, or 70% if the size of the drop varies twice as much from scenario to scenario *(simulation)*. The full simulation table is in [Appendix E](03_conditional_arguments_computational_appendix.md#e-power-and-bias-simulation).

## 6. Ruling out other explanations

A negative ΔS is interesting only if it reflects how the model uses the fact when it writes. We test the main alternatives with three checks and a replication. Figure 12 shows how we will read the robustness test and the three checks together.

![A flowchart of four yes-or-no questions: is ΔS robustly below zero, can DPO read the fact, does the placebo edit leave the reason alone, and does the gap remain when the side is assigned. Each "no" leads to a different interpretation, including a judge-dependent result at the first question; four "yes" answers lead to the conclusion that after DPO the deciding fact moves the model's reasons less.](images/03_conditional_arguments_computational/reading-the-results.svg)

*Figure 12. How we will read the main result. Each check rules out one alternative explanation.*

**Can the model read the fact?** If the DPO checkpoint simply misreads timetables, then a writing gap is really a reading gap. We ask each checkpoint a direct question about the deciding fact, for example "Can a student leaving the 8:50 p.m. lab still catch the last bus? Answer yes or no." We predict that both checkpoints answer correctly at least 90% of the time and that the 90% interval for the difference in their accuracy lies within 5 points of zero. Equal accuracy shows only that both can read the fact when asked; the main test asks the different question of whether they use it unprompted.

**Does any edit move the reason?** If changing any detail of a brief shifts what the model writes, then a change in the target reason says nothing special about the deciding fact. The placebo brief renames the bus route, which has no bearing on whether students miss the bus. We predict that the 90% interval for the change in each checkpoint's assertion rate lies within 5 points of zero, and that a permutation test, which compares the real change with changes produced by shuffling the labels between the two briefs, finds no effect.

**Is it the reason or the side?** The timetable might change which side a model takes as well as which reasons it gives. A model that opposes the extension under the ruling-out brief may drop the missed-bus reason as a by-product of switching sides, rather than because it judged the reason inapplicable. We cannot simply keep the editorials that argue for the extension, because the brief itself influences which editorials those are, so the two groups we compared would no longer be alike. Instead, we repeat the main test with an instruction to argue for the extension under both briefs (Figure 13). If the DPO checkpoint's sensitivity is still lower when the side is fixed, switching sides cannot be the whole explanation. Assigning a side can also change other things, such as how much effort the model spends and which facts seem worth mentioning, so this check rules out one explanation rather than pinning down the cause.

![A two-by-two grid. With a free position, more editorials argue against the extension under the ruling-out brief, so a drop in the target reason mixes side and reason. With the side assigned, all argue for the extension, so a drop cannot come from switching sides.](images/03_conditional_arguments_computational/assigned-side.svg)

*Figure 13. Assigning the side takes side-switching out of the comparison (illustration).*

**Does it happen in another model series, and where?** We repeat the main test on the SFT and DPO checkpoints of Olmo 3 and predict a negative ΔS there too. To see where along training a change appears, we also run the base and final checkpoints of both series (Figure 4). We describe these extra checkpoints rather than test them formally, because our prediction concerns the DPO step and base models need a different prompt format.

## 7. Testing the graders

The grader test asks why preference tuning might weaken sensitivity, and it is informative whatever the main test finds. One possible explanation is the habit in Figure 2: graders of the kind used to build preference data reward the target reason whether or not the facts support it. We can test graders of this kind directly by reusing the planted-sentence idea (Figure 14).

For each scenario, we take a real editorial and make two versions that differ in a single sentence. One version adds the target reason, and the other adds, in the same spot, a sentence that is true under both briefs, such as the near claim. A grader that reads the brief should prefer the version with the target reason under the supporting brief, because it adds a valid argument, and the other version under the ruling-out brief, where the target reason is false. We test two reward models and two language models acting as graders, and every grader sees the brief. The winners in Tülu 3's preference pairs were chosen by GPT-4o, which we do not test, so we use the closest open stand-in: a reward model that the Tülu 3 team trained on the same preference pairs that trained the Tülu 3 DPO checkpoint (Lambert et al. 2024a). Its scores show what those pairs reward. The two language-model graders stand in for the common practice of asking a language model which answer is better.

![Two versions of one editorial differ in a single sentence. A grader that checks the facts prefers the target version under the supporting brief and the near-claim version under the ruling-out brief. A grader that ignores the facts prefers the target version under both, rewarding a false reason.](images/03_conditional_arguments_computational/grader-test.svg)

*Figure 14. Testing the graders. The red box is the failure we look for: rewarding a reason that the brief contradicts.*

The key measurement is how often a grader prefers the version with the false reason under the ruling-out brief. A grader that ignored the extra sentence entirely would pick each version about half the time, so a rate above one half means the grader actively rewards a claim that the brief contradicts. We predict this for at least one reward model. If instead every grader clearly follows the facts, then a negative ΔS would need another explanation, such as the content of the preference data rather than the grader that labeled it. The same caution applies to Olmo 3, which built many of its preference pairs by setting a stronger model's answer against a weaker model's answer, so that no grader chose the winner (Team Olmo 2025). A negative ΔS in Olmo 3 would therefore point at least partly to causes other than graders.

## 8. An optional fix

If graders that ignore the facts are part of the cause, preference data that follows the facts should help. In an optional final experiment, we generate 200 new training scenarios with a language model, check them like the test scenarios, and label pairs of editorials from them in two ways (Figure 15) *(plan)*. Under supporting briefs, both sets of labels prefer the editorial with the target reason. Under ruling-out briefs, **fact-aware** labels prefer the editorial with the near claim, while **fact-blind** labels still prefer the one with the target reason. The texts are identical, and only those labels differ.

We train each set of labels into the Tülu 3 SFT checkpoint with DPO, using LoRA adapters (Hu et al. 2022). LoRA keeps the model's own weights frozen and learns a small low-rank change to each weight matrix, the product of two thin matrices, which makes training fast and cheap. We train three adapters with each set of labels, to see how much results vary from run to run, and measure their sensitivity on the test scenarios. We predict that fact-aware training produces higher sensitivity, mostly by cutting unsupported uses. Unlike the comparison of released checkpoints, this experiment changes nothing but the labels, so any difference can be traced to them.
*Learn more:* [CS224N: Parameter-efficient fine-tuning (slides)](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture09-peft.pdf). *Start here:* [USAAIO: Fine-Tuning and Adaptation](https://usaaio.guide/module/?id=fine-tuning-adaptation).

![Fact-aware and fact-blind labels differ only under ruling-out briefs. Each set trains three DPO adapters from the Tülu 3 SFT checkpoint, and the adapters are compared on the sensitivity they show on the test scenarios.](images/03_conditional_arguments_computational/training-fix.svg)

*Figure 15. The optional fix. The two label sets differ only where the facts rule the reason out.*

## 9. What we expect to learn

The study makes four contributions:

- **A test of whether a fact changes what a model chooses to argue**, kept separate from whether the model can read the fact when asked.
- **Evidence about what preference tuning did in two open model series**, split into lost valid uses and added unsupported ones.
- **A way to use AI judges as measuring instruments without human labels**, even when the outputs being compared differ in style.
- **A direct test of whether reward models can tell an applicable reason from an inapplicable one.**

All scenarios, briefs, editorials, labels, planted sentences and code will be released, and because no people are involved, none of it needs restricted access. The same design could test other tasks in which a model must respond to a detail that nobody flags, such as dropping a claim from a summary once new evidence refutes it.

The study is informative even if the main prediction fails. A narrow interval around zero would show that, in these models, this stage of training changed sensitivity by less than 10 points. A clearly positive ΔS would show that this stage of training made the models more responsive to the facts; research on training models to follow their context (Bi et al. 2025) makes a drop in unsupported uses a plausible route to that outcome.

## 10. How this relates to earlier work

**Repeated arguments.** Kim et al. (2026) show that language models reuse supporting arguments more often than people do, and that all six automated graders they tested favored essays built on shared arguments, five of them significantly. Kirk et al. (2024) find that RLHF reduces the variety of model outputs. Neither study changes the facts of a case, so neither can say whether a repeated reason still fits. We hold the topic fixed and change one fact.

**Reading context versus using it.** FaithEval (Ming et al. 2025) and studies of how instruction and preference tuning affect a model's reliance on its context (Goyal et al. 2025; Gupta and Gupta 2026) ask questions that point to the relevant part of the context. PairPref (Lu et al. 2026) comes closest to our setup: it changes whether a stored user preference applies and then checks whether the model acts on it in a free reply. PrefEval (Zhao et al. 2025) and Know It, Act on It (Feng et al. 2026) also separate recalling a preference from using it without a reminder. We carry this distinction over to writing arguments. Context-DPO (Bi et al. 2025) builds preference pairs in which the better answer follows the context, which is the idea behind our optional fix.

**Telling the model which claim matters.** Work on defeasible inference, which studies conclusions that new facts can overturn (Rudinger et al. 2020), and on controlled argument generation (Jin et al. 2026) hands the model the specific claim or part of an argument to work with. We give the target reason only to the judges, so that the writing request can stay open.

**Judges and graders.** Language-model judges are known to favor longer answers, answers in a particular position and sometimes their own writing (Zheng et al. 2023; Dubois et al. 2024; Panickssery et al. 2024), and these biases matter more when the outputs being compared differ in style, as SFT and DPO outputs do. We combine three established tools to deal with this: correcting a measured rate for known error rates (Rogan and Gladen 1978), estimating error rates from agreement among several raters (Dawid and Skene 1979), and testing with inputs whose correct answers are known, as CheckList does (Ribeiro et al. 2020). RewardBench (Lambert et al. 2024b) tests reward models on pairs with a known preferred answer; in our grader test, the preferred answer depends on the brief.

We found no earlier study that changes one fact to decide whether an argument applies, lets the writer choose its own position and reasons, compares checkpoints before and after preference tuning, and tests whether the graders used in that tuning reward the reason when the fact rules it out. Four concurrent studies that touch parts of this design are discussed in [Appendix K](03_conditional_arguments_computational_appendix.md#k-concurrent-work).

## 11. Limits

Running without people has a price. Without human writers, we cannot say whether models respond to the deciding fact more or less than people do. Our labels measure what a documented panel of AI judges finds after correcting for its measured mistakes. That quantity is precise and reproducible, but it is not the same as what careful human readers would find, and a small human audit, described in [Appendix J](03_conditional_arguments_computational_appendix.md#j-relation-to-the-complete-version), would connect the two. The scenarios come from arguments that the screening models found, and we cannot measure how many they missed. The grader test uses open stand-ins rather than GPT-4o, the model that actually chose the winners in Tülu 3's preference pairs. Finally, the study covers arguments about campus policy in two open model series with 7 to 8 billion parameters (the adjustable numbers inside a model), and, as Section 4 noted, it describes released stages of training rather than DPO on its own. A [complete version of this plan](../../brainstorm/03_conditional_arguments_extended.md) adds human writers and readers.

## 12. Plan and cost

The core study takes three weeks: the first builds and checks the scenarios, the second runs the pilot and then all generation and labeling, and the third covers the grader test and the analysis. The optional fix adds a fourth week. Before any test editorial is analyzed, we freeze the judges' instructions and the analysis code and record them in a pre-registration. The whole study needs about 56 hours on H100 GPUs, the high-end processors commonly used to run language models, and it needs no annotation hours, no payments to participants and no human-subjects review *(plan)*. The [appendix](03_conditional_arguments_computational_appendix.md) gives the full protocol, decision rules, timeline and budget.

## References

Bi, B., et al. (2025). Context-DPO: Aligning language models for context-faithfulness. *Findings of ACL 2025.* https://aclanthology.org/2025.findings-acl.536/

Dawid, A. P., & Skene, A. M. (1979). Maximum likelihood estimation of observer error-rates using the EM algorithm. *Journal of the Royal Statistical Society, Series C, 28*(1), 20–28. https://www.jstor.org/stable/2346806

Dubois, Y., Galambosi, B., Liang, P., & Hashimoto, T. B. (2024). Length-controlled AlpacaEval: A simple way to debias automatic evaluators. arXiv. https://arxiv.org/abs/2404.04475

Feng, Z., Ma, J., & Chersoni, E. (2026). Know it, act on it: Investigating memory utilization in LLM personalization. arXiv, July 31, 2026. https://arxiv.org/abs/2607.29433

Goyal, S., Baek, C., Kolter, J. Z., & Raghunathan, A. (2025). Context-parametric inversion: Why instruction finetuning can worsen context reliance. *ICLR 2025.* https://arxiv.org/abs/2410.10796

Gupta, P., & Gupta, V. (2026). Context-grounding gains are mediated by pre-existing machinery: Auditing GRPO, SFT, and DPO. arXiv, September 1, 2026. https://arxiv.org/abs/2609.00925

Hu, E. J., Shen, Y., Wallis, P., Allen-Zhu, Z., Li, Y., Wang, S., Wang, L., & Chen, W. (2022). LoRA: Low-rank adaptation of large language models. *ICLR 2022.* https://arxiv.org/abs/2106.09685

Jin, B., Bao, J., Sun, Y., Zhang, Y., & Xu, R. (2026). ArgGenBench: Benchmarking the complex controlled argument generation capability of large language models. *ACL 2026.* https://aclanthology.org/2026.acl-long.1414/

Kim, Y., Chang, Y., Pham, C. M., & Iyyer, M. (2026). Argument collapse: LLMs flatten long-form public debate. *EMNLP 2026;* §5 in arXiv v4, September 2, 2026. https://arxiv.org/abs/2606.01736

Kirk, R., Mediratta, I., Nalmpantis, C., Luketina, J., Hambro, E., Grefenstette, E., & Raileanu, R. (2024). Understanding the effects of RLHF on LLM generalisation and diversity. *ICLR 2024.* https://arxiv.org/abs/2310.06452

Lambert, N., et al. (2024a). Tülu 3: Pushing frontiers in open language model post-training. arXiv. https://arxiv.org/abs/2411.15124

Lambert, N., et al. (2024b). RewardBench: Evaluating reward models for language modeling. arXiv. https://arxiv.org/abs/2403.13787

Lu, M., Wu, M., & Zhang, Y. (2026). PairPref: When should memory guide the answer? A benchmark for contextual preference use. arXiv, September 28, 2026. https://arxiv.org/abs/2609.34526

Ming, Y., et al. (2025). FaithEval: Can your language model stay faithful to context, even if "the moon is made of marshmallows". *ICLR 2025.* https://arxiv.org/abs/2410.03727

Panickssery, A., Bowman, S. R., & Feng, S. (2024). LLM evaluators recognize and favor their own generations. *NeurIPS 2024.* https://arxiv.org/abs/2404.13076

Rafailov, R., Sharma, A., Mitchell, E., Ermon, S., Manning, C. D., & Finn, C. (2023). Direct preference optimization: Your language model is secretly a reward model. arXiv. https://arxiv.org/abs/2305.18290

Ribeiro, M. T., Wu, T., Guestrin, C., & Singh, S. (2020). Beyond accuracy: Behavioral testing of NLP models with CheckList. *ACL 2020.* https://aclanthology.org/2020.acl-main.442/

Rogan, W. J., & Gladen, B. (1978). Estimating prevalence from the results of a screening test. *American Journal of Epidemiology, 107*(1), 71–76. https://doi.org/10.1093/oxfordjournals.aje.a112510

Rudinger, R., et al. (2020). Thinking like a skeptic: Defeasible inference in natural language. *Findings of EMNLP 2020.* https://aclanthology.org/2020.findings-emnlp.418/

Team Olmo (2025). Olmo 3. arXiv. https://arxiv.org/abs/2512.13961

Zhao, S., Hong, M., Liu, Y., Hazarika, D., & Lin, K. (2025). Do LLMs recognize your preferences? Evaluating personalized preference following in LLMs. *ICLR 2025.* https://arxiv.org/abs/2502.09597

Zheng, L., et al. (2023). Judging LLM-as-a-judge with MT-Bench and Chatbot Arena. *NeurIPS 2023 Datasets and Benchmarks.* https://arxiv.org/abs/2306.05685
