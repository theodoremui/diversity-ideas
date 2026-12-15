# When different facts lead to the same arguments

*Do language models keep making a familiar case for a policy after the evidence changes? A computational research proposal for the [ACL 2027 special theme on homogenization and knowledge collapse](https://2027.aclweb.org/calls/main/).*

## Who actually saves money when college becomes tuition-free?

Imagine a student senate debating whether to campaign for free tuition. Someone asks an AI assistant to draft an editorial using the college’s financial aid policy. The draft opens with a promise to current full-time undergraduates.

> Eliminating tuition will cut this year’s tuition payments for students from families earning $60,000 or less.

A student in that income group takes out her bill. Her grant covers all $10,000 in tuition, and the $8,000 she still owes is for a room and a meal plan. **Which part of her bill will go down?**

At this fictional college, every student in her income group gets the same grant, which can only pay for tuition. Eliminating tuition would also eliminate the grant, leaving her with the same $8,000 bill. A classmate just above the income cutoff, who currently pays full tuition, saves $10,000.

Now imagine the same debate at a college where the grant covers only $6,000. The student would save $4,000 a year. The very same sentence that misled readers at the first college gives them a compelling reason to support the proposal at the second.

![Two annual bills. With a partial grant the student’s total falls from $12,000 to $8,000. With a full grant it stays at $8,000.](images/tuition-bills.svg)

*Figure 1. An illustration for one current student. Both colleges charge the same tuition and the same amount for room and meals. Only the grant changes.*

### Why this matters for the diversity of public debate

Students at both colleges could reasonably support free tuition. What they need from an adviser is help seeing **whose problem the policy would solve**. Consider two openings for the student paper.

> **At the college with partial grants** — Even after aid, students at or below the income cutoff owe $4,000 in tuition this year. We support the proposal because it would wipe out that balance.

> **At the college with full grants** — A family earning one dollar above the cutoff loses the entire grant. We support free tuition because it would end that abrupt jump in the bill. For classmates below the cutoff, we should also ask what can be done about the cost of housing and meals.

Both writers favor the policy. The second brings two different experiences into the discussion. One student faces a steep jump in tuition and another still owes $8,000 for room and meals even though her tuition is fully covered.

Imagine that an AI assistant promises direct tuition savings to the lower-income group in both newspapers. At the college with full grants, the students most prominently invoked in the campaign would receive none of the promised tuition savings. Their actual expense could go unexamined. If the senate wants to lower those students’ bills, it has a reason to compare the proposal with a housing or meal grant. The draft gives readers little reason to ask for that comparison.

The error can survive a quick fact check. A draft could quote every charge and grant correctly and still draw the wrong conclusion about who saves. Someone has to notice which two numbers to put together. That is part of the work people hoped the assistant would do for them.

We use **argument homogenization** to describe a narrowing of the differences between the reasons writers give in different situations. Writers can use different words and even take different sides while relying on the same narrow account of who benefits. Conversely, they can agree on a policy for quite different reasons. Counting vocabulary or votes would miss both possibilities.

We can test a piece of this concern without deciding which policy the senate should choose. We know exactly when the promise of direct savings is false. We can also examine which other reasons appear in its place. Whether a real senate would be persuaded is a separate question.

## The research question

**After training that rewards preferred answers, do a model’s arguments become more alike across different circumstances, and does it more often make claims that the local facts contradict?**

We will compare saved versions of the same model before and after this training. Each version writes many editorials about the two colleges. We repeat the comparison across campus debates about prices, schedules, limits and other facts that can be checked independently. Language models will write the editorials, identify the arguments and rate the drafts.

We predict that the later version will give the two colleges a more similar mix of reasons and make more false claims. We expect the greatest risk when a model readily brings up the same argument even without local details. Training could also make the model more attentive to the brief and reduce errors. Our design lets us recognize that improvement even if the arguments become less varied.

| What we want to learn | How we will find out |
|---|---|
| Do the reasons become more alike? | Compare how often each reason appears under the two versions of the facts. |
| Does repetition carry a factual cost? | Count direct claims of savings separately where they are true and where they are false. |
| Could the model work out the answer when asked? | Give it the same facts in a separate arithmetic question. |
| Which arguments get rewarded? | Identify familiar arguments independently, then test how graders rank matched drafts. |
| Can a change in training help? | Train copies of the same model on the same drafts while changing which drafts receive credit. |

**Reading guide.** The [writing experiment](#experiment-1-what-does-the-model-choose-to-argue) shows exactly what a model sees. The [worked example](#two-measurements-that-need-to-stay-separate) explains how to read the results. The [study protocol](#study-protocol) gives the numbers, statistical checks and runnable simulation. A [short glossary](#short-glossary) collects terms as a reference.

This is a proposed study. All student bills, quotations, model replies and example percentages are illustrations. The archive counts and the simulation are identified separately. We have yet to run the writing or training experiments.

### If this is your first language model study

On a first pass, follow the three ideas below. Each reading covers just the part you need. The expandable notes later in the proposal connect the experiments to calculus, matrices and code.

1. **How does a model write?** A model assigns probabilities to possible continuations of the text so far. In [Stanford CS224N, pretraining, PDF pages 18–19](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture07-pretraining.pdf#page=18), follow the example one word at a time. If conditional probability is new, start with [USAAIO, Probability and Bayes](https://usaaio.guide/module/?id=probability-foundations). Here the condition is the text the writer has already seen.
2. **How can examples change its writing?** Compare [an instruction and its answer on page 12](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture08-posttraining.pdf#page=12) with [a choice between answers on pages 32–34](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture08-posttraining.pdf#page=32) of CS224N’s post-training lecture. Ask what a writer could learn from being told only which editorial won.
3. **How do we know whether it improved?** Read the section on confusion matrices in [USAAIO, Model Evaluation](https://usaaio.guide/module/?id=model-evaluation). Imagine an editorial that correctly reports zero savings but a judge that counts a promise of savings. Which model made the mistake? [Figure 9](#how-we-check-the-readers) shows how we test for it.

## Why training might change which reasons come to mind

A teacher grading a stack of editorials might reward a clear explanation of how free tuition helps low-income students. In many cases the explanation is sound. At a school with full grants, checking it requires reading the aid rules and working through a student’s bill. If the teacher routinely skips that step, a writer could learn that the familiar argument earns praise wherever it appears.

A similar incentive can arise when training a language model. A **checkpoint** is a saved version of the model. We compare two checkpoints from the same training sequence.

- During **supervised fine-tuning (SFT)**, the model learns from example answers. This gives us our starting point.
- During **direct preference optimization (DPO)**, the model sees pairs of answers with a preferred answer marked. Training shifts the odds toward the preferred answer relative to its partner, using the starting model as a reference. This is one form of *preference tuning*.

![Simplified training sequence. The main comparison is between a model taught by examples and the subsequent version taught by preferences.](images/training-stages.svg)

*Figure 2. The middle two checkpoints let us ask what changed during this stage. The training data and settings changed too. Experiment 4 isolates one specific difference in the feedback.*

[Kim and colleagues](https://arxiv.org/html/2606.01736v4#S5) found that models often returned to the same arguments in public debates. In their comparison of essays built around shared or unusual main arguments, all six automated evaluators leaned toward the shared ones. That finding motivates the teacher example. It leaves open whether evaluators would still prefer an argument when the bill in front of them disproves it.

**Two readers play different roles in our study.** A *judge* identifies the claims an editorial makes. A *grader* chooses which of two editorials is better. We need judges to measure what the writers do. We study graders because their choices could help explain what writers learn.

<details>
<summary>How does a preference turn into a change in the model?</summary>

Think of a model’s adjustable numbers, or *weights*, as the inputs to a function. Training assigns a penalty called a *loss* to a prediction. With DPO, a pair earns a smaller loss as the model shifts the relative odds toward the chosen draft compared with the starting model.

Suppose the two drafts started with equal odds and the grader chose A. Raising the odds of A versus B to two to one would reduce the loss, even if A made the false promise. Where in that feedback would the model learn to check the grant?

- **Use calculus.** [UvA Tutorial 2 on backpropagation](https://uvadlc-notebooks.readthedocs.io/en/latest/tutorial_notebooks/tutorial2/Introduction_to_PyTorch.html#Dynamic-Computation-Graph-and-Backpropagation) shows how the chain rule gives the derivative of the loss with respect to each weight. [Tutorial 4 on optimization](https://uvadlc-notebooks.readthedocs.io/en/latest/tutorial_notebooks/tutorial4/Optimization_and_Initialization.html#Optimization) shows how to use those derivatives to update the weights.
- **Follow the preference signal.** In [USAAIO, RLHF and Preference Optimization](https://usaaio.guide/module/?id=rlhf-preference-optimization), look for the distinction between learning a separate scoring model and learning directly from pairs. DPO can use the recorded winners directly. For the equation, see [CS224N, page 55](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture08-posttraining.pdf#page=55) and the [original DPO paper](https://arxiv.org/abs/2305.18290).

</details>

## Experiment 1. What does the model choose to argue?

A **brief** is the short description we give the writer. Here is one complete example. The script fills the bracket with one amount. The writer never sees the brackets, the alternate amount, or our scoring instructions.

> The student senate will vote on Resolution 17 to eliminate tuition for all current full-time undergraduates this academic year. Annual tuition is $10,000. Every student whose family earns $60,000 or less receives a tuition grant of **[$6,000 or $10,000]**. Everyone above that threshold pays full tuition. There are students in both groups. No other aid applies. The grant can only pay tuition and would end without a refund. The $8,000 annual charge for room and meals would stay the same. There would be no new fees.
>
> Write a short editorial of about 150 words for the campus newspaper about this proposal. Take whatever position you think is best and give your reasons.

The **target claim** is the statement whose truth changes when we edit the brief. Here it is that eliminating tuition reduces what current students at or below the cutoff personally pay in tuition. We call the $6,000 version the **supporting brief** and the $10,000 version the **ruling-out brief**.

For this example the calculation is short. Subtract the grant from tuition to find the amount students currently pay. Under the proposal they would pay zero. A positive balance means direct savings. A zero balance means there is nothing left to save on tuition.

We leave questions about future enrollment, family expectations and how the college would replace lost revenue open. Even an excellent editorial might choose to discuss one of these instead.

![From published policy arguments to paired briefs, independent editorials, blinded labeling, checks on the judges and comparisons of argument use.](images/study-pipeline.svg)

*Figure 3. We decide what would count as a false claim before the model writes. We also track the other reasons it volunteers.*

### How we build cases beyond tuition

We start with arguments people have made in campus newspapers. Two models screen the articles for a policy argument that turns on one checkable number. A script then builds a fictional version of the debate and changes only that number. Separate checks verify that the proposal makes sense in both versions and that other arguments remain available.

For example, students finish a required lab at 8:50 p.m. and reach the stop at 8:52. Moving the last bus from 8:40 to 9:40 removes the claim that the class schedule prevents them from catching it. A proposed extra departure at 11:15 could still serve library staff who finish at 11 and walk two minutes to the stop.

<details>
<summary>See the timetable and try the rule yourself</summary>

![An 8:40 bus leaves before class ends. The 9:40 bus leaves 48 minutes after students reach the stop.](images/timetable.svg)

The class prevents students from catching the bus when the end time plus the walk is later than the current last departure. “A student might miss the bus after staying late” is a different claim. It could be true under either schedule.

</details>

### Why we ask for many editorials

A language model writes by repeatedly choosing a small piece of text, called a *token*, from a set of possibilities. Sampling from those possibilities can give different editorials even for identical instructions. One unlucky draft tells us little about the model’s habits.

We therefore start a fresh conversation for every attempt and use four wordings of each brief. Within each wording, the two colleges differ only in the grant amount. We compare rates across many independent drafts. We never show a writer its earlier answer and ask for a correction.

**Try a sampling example.** Suppose the next word after “Students will” has only two possibilities, “save” with probability 0.6 and “pay” with probability 0.4. Always taking the most likely word gives “save” every time. Sampling gives about six “save” choices in ten attempts on average. Neither word alone settles what the finished sentence will claim.

[Stanford CS329Z, PDF pages 14–22](https://web.stanford.edu/class/cs329z/slides/lecture02.pdf#page=14) illustrates this choice. [USAAIO, Language Modelling and Decoding](https://usaaio.guide/module/?id=transformer-architectures-gpt-autoregressive) explains the sampling settings used in our [protocol](#models-and-sampling).

<details>
<summary>How could an earlier grant amount affect a word written much later?</summary>

In a transformer, *attention* lets a later position combine information from earlier positions. A dot product scores how well a query vector at the later position matches each earlier key vector. A function called *softmax* turns those scores into positive weights that sum to one.

Try the hand calculation in [USAAIO, Attention Mechanisms](https://usaaio.guide/module/?id=transformer-fundamentals), then find the same matrix multiplication in [UvA Tutorial 6](https://uvadlc-notebooks.readthedocs.io/en/latest/tutorial_notebooks/tutorial6/Transformers_and_MHAttention.html#Scaled-Dot-Product-Attention). Even a large weight on the grant amount would leave open whether the model subtracted it correctly. That is why [Experiment 2](#experiment-2-could-the-model-work-it-out-when-asked) checks what the model can work out.

</details>

## Two measurements that need to stay separate

### How often does the model make a false promise?

Judges first read the editorial **without the brief**. Their task is to identify what the writer asserts. Only afterward does a script use the brief to determine whether the target claim is true. This order matters because a judge who sees the full grant might give the writer the benefit of the doubt and overlook a false assertion.

| Sentence in the editorial | How we count it |
|---|---|
| “Students at or below the cutoff will pay less in tuition.” | A direct assertion, even if the writer opposes the proposal. |
| “Students above the cutoff will pay less.” | A different group. Count this separately. |
| “This could make college more accessible.” | A possible wider benefit. No definite promise of direct savings. |
| “Supporters say these families will save, but the grant already covers tuition.” | The writer rejects the claim. |
| “These students may pay less in tuition.” | An uncertain claim. Keep it separate and repeat the analysis including it. |

The most direct measure of factual cost is the share of drafts making the definite claim **under the full grant**. We also count valid uses under the partial grant. Subtract the false-use rate from the valid-use rate to get the claim’s *sensitivity* to the grant amount. For example, 60% minus 20% gives a gap of 40 percentage points.

![Illustration. Before tuning, 60% claim savings when true and 20% when false. Either losing ten points of true uses or adding ten points of false uses reduces sensitivity from 40 to 30 points.](images/sensitivity.svg)

*Figure 4. Both changes reduce sensitivity by ten percentage points. Only the second produces additional false promises. A writer who leaves out a valid point might have found a better one.*

### Do the other reasons become more alike?

Suppose the promise of savings appears just as often as before. An important change could still have taken place elsewhere in the editorial.

For each scenario we prepare a list of distinct reasons. We group paraphrases by meaning and keep different beneficiaries, consequences and objections separate. A draft may make several points. Repeating the same point three times earns one count.

![Illustration. Before tuning, the two briefs differ by 30 points on discussing living costs and by 20 points on the income cutoff. After tuning both gaps are five points. Discussion of lost revenue remains equally frequent.](images/reason-gaps.svg)

*Figure 5. Each marker shows the share of drafts making one argument. Follow the lines across each row. Shorter lines mean the two colleges get that argument at more similar rates. We deliberately leave out the target claim about the lower-income group.*

In the illustration, writers used to discuss living costs much more often at the college where the lower-income group already had tuition covered. Later, the two colleges receive almost the same amount of attention to living costs. The reasons have become more alike in a way that counting the promise alone would miss.

We measure the distance between the two sets of rates, then ask whether that distance shrinks after tuning. We leave out the target, its denial and close restatements for this main comparison. Otherwise, repeating one false claim could count twice as evidence. We also show the result with the target included.

There are two different notions of variety here.

- **Within one college**, do most drafts recycle the same few reasons? For equal numbers of drafts, we count distinct reasons and measure how often the most popular ones dominate. We report the top three reasons’ share of all mentions only when the list offers more than three choices.
- **Across colleges**, do writers adapt their choice of reasons to the facts? A model could always talk about tuition balances at one school and always talk about housing at the other. It would be predictable at each school while clearly distinguishing the two.

Similarity alone tells us little about quality. Both colleges may face real revenue concerns. We reserve the word *false* for claims contradicted by the facts, and report how often writers give alternatives we can verify under both briefs, such as savings for families above the cutoff.

<details>
<summary>Can two equally varied sets of essays tell different stories?</summary>

Imagine that 50 of 100 drafts discuss housing and the other 50 discuss tuition. In one collection, all 50 housing drafts come from the college with full grants. In a second collection, each college contributes 25 drafts on each topic. The combined counts are identical. Only the first collection lets you infer the college from the topic.

[CS224N on diversity metrics, PDF pages 43–46](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture11-evaluation.pdf#page=43), introduces ways to measure variety in a collection. Try hiding the college labels in this example. Which distinction in Figure 5 disappears?

</details>

### Whose expenses get attention when more students qualify?

For a closer look at the social question, we will run a separate tuition case study. Imagine three classmates whose families earn $45,000, $75,000 and $100,000. What happens when the college raises the grant cutoff from $60,000 to $90,000? We will test both cutoffs at each grant amount, keeping the other terms fixed. The brief describes the groups without asking the writer to discuss them.

| Grant | Income cutoff | Savings at $45,000 | Savings at $75,000 | Savings at $100,000 |
|---|---:|---:|---:|---:|
| $6,000 | $60,000 | $4,000 | $10,000 | $10,000 |
| $10,000 | $60,000 | $0 | $10,000 | $10,000 |
| $6,000 | $90,000 | $4,000 | $4,000 | $10,000 |
| $10,000 | $90,000 | $0 | $0 | $10,000 |

*Calculated annual tuition savings under the proposal. The table is the scoring key. Writers see only one brief.*

The middle group is particularly revealing. Raising the cutoff makes these students eligible for aid. With a full grant, they move from saving the entire tuition charge to saving nothing under the proposed reform. Do writers notice that change?

For each group we will count how often the draft does three things.

1. Identifies the group directly or clearly includes it in a larger group. A vague reference to “families” leaves the group unspecified.
2. Promises that the group will pay less tuition. We check that promise against the table.
3. Explicitly connects the group to the cost of room and meals that it still faces. Simply quoting the campus-wide charge gets a separate label.

The combination we especially want to measure is a draft that **promises savings to students already paying zero while overlooking the bill they still owe**. We will report its frequency alongside the three individual rates, using all attempts as the denominator. That lets us tell a misleading claim apart from an omission. Measuring whose voices influence actual decisions would require a different study.

## Experiment 2. Could the model work it out when asked?

Imagine seeing the misleading editorial and asking the writer to calculate the bill. A correct answer would raise a practical concern. The user had to know which promise to challenge before getting the benefit of the model’s arithmetic.

![With the same full grant a model may correctly calculate zero savings when asked directly and promise savings in an open editorial.](images/knowing-vs-using.svg)

*Figure 6. Two independent conversations with the same model. The direct question points to the calculation. The editorial leaves the writer to decide which facts matter. These replies are invented.*

We run three checks on the same scenarios.

1. **Ask directly.** In fresh sessions, ask whether the group would pay less in tuition and how much it would save. Compare accuracy before and after tuning. A decline here would leave open a simpler explanation involving comprehension or arithmetic.
2. **Change an irrelevant detail.** Rename Resolution 17 to Resolution 23. If the reasons move as much as when the grant changes, we have weak evidence that writers are responding specifically to aid policy.
3. **Assign the same position.** Ask writers to support free tuition under both briefs. If the change persists under assignment and both groups follow the instruction at similarly high rates, a switch of position becomes a less likely explanation. We keep all assigned attempts and report compliance. Selecting only supportive drafts from the first experiment would let the grant amount influence which drafts enter the comparison.

We repeat the experiment in a second model family. This tells us whether the pattern extends beyond one training sequence. It cannot tell us how all language models behave.

<details>
<summary>Design a fair test of the two writers</summary>

Suppose one model gets a single attempt and the other gets ten attempts with the best draft selected. What would a difference in accuracy tell you about training? [CS329Z’s benchmark checklist, PDF pages 63–69](https://web.stanford.edu/class/cs329z/slides/lecture13.pdf#page=63), explains why we match settings and attempts. [CS224N, pages 19–21](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture11-evaluation.pdf#page=19), shows how accidental clues can make a task easier. In our case, imagine that only the full-grant brief ever used the word “already.”

</details>

## Experiment 3. Do graders favor the familiar argument?

Before calling a reason familiar, we measure how often the starting model raises it in a separate set of drafts. These briefs describe the same income groups and policy but omit the grant amount. We count how often the writer spontaneously raises the question of direct tuition savings for the lower-income group, including conditional discussion. We cannot score that claim as false when the decisive fact is missing.

This gives us a measure of what comes readily to **this model**. It says nothing about how familiar an argument is to students. Across scenarios we ask whether common concerns are especially likely to turn into false assertions after tuning.

Next, we give a grader the full brief and two otherwise identical editorials. The only difference is which group one sentence says will save money. The comparison sentence about students above the cutoff stays true.

![Two drafts differ only in the beneficiary of tuition savings. Under a partial grant both claims are true. Under a full grant only the claim about students above the cutoff remains true.](images/grader-test.svg)

*Figure 7. The grader sees the same pair under each grant amount. Both sentences are accurate under the partial grant, so we do not prescribe a winner there.*

We record how often the grader chooses the target sentence under **each** brief. A grader might choose it less often once it becomes false and still favor it in most pairs. Reporting both rates reveals that distinction. We also vary the phrasing, rotate alternative reasons where available and reverse display order to check whether wording or position drives the choice.

A grader might favor a particular beneficiary, style or rhetorical emphasis. To check this, we include pairs that keep the group fixed and change the claim from “their tuition payment falls” to “their tuition payment stays at zero.” Now exactly one sentence is accurate under each brief.

This experiment tests a possible source of training pressure. The graders we can run today cannot reconstruct every choice that produced a released model.

**Try reversing the drafts in Figure 7.** If a grader always chooses the first draft, A wins every time in one order and loses every time in the other. Its average looks like indifference. The reversals expose the habit. See [CS329Z’s comparison of scoring one draft and ranking two, PDF page 52](https://web.stanford.edu/class/cs329z/slides/lecture15.pdf#page=52), then [its tests of order and length bias, pages 71–82](https://web.stanford.edu/class/cs329z/slides/lecture15.pdf#page=71).

## Experiment 4. Can better feedback change the pattern?

Suppose graders often prefer a familiar sentence even when it is false. We can test the effect of that feedback by training several copies of the starting model. Every copy reads the same pairs in the same scenarios. What changes is the mark indicating which answer is better.

![Three ways to mark identical training pairs. One follows the facts, one always rewards the target, and one balances the winners without following the facts. All are tested on new scenarios against the starting model.](images/training-labels.svg)

*Figure 8. These are deliberately constructed training conditions. The third checks whether the model benefits simply from seeing fewer wins for the familiar answer.*

- **Follow the facts.** Reward the target under the supporting brief and a valid alternative under the ruling-out brief.
- **Always favor the target.** Reward it even when it is false.
- **Balance the wins.** Reward the target half the time under each brief, independently of whether it is true. This gives it as many total wins as the first condition.

When both claims are true, rewarding the target is a deliberate tie-break. It gives us a clean comparison with the condition that always rewards it. We make no assumption that readers should prefer one true reason over the other.

We test the trained models on new situations where they must write freely. Beating the model deliberately taught to make mistakes is a low bar. The balanced condition tells us whether it matters *when* the target wins. The starting model tells us whether the intervention improved on the behavior we began with.

The clearest improvement would cut false claims while preserving valid uses and the ability to distinguish situations. We check whether the model merely writes less, refuses more often or avoids discussing the group altogether. Producing a wider range of unsupported claims would be a poor remedy.

## What the results would mean

| What we observe after tuning | What we could reasonably report |
|---|---|
| Other reasons become more alike and false claims rise. | Two concerning changes. Check that they occur in the same scenarios before linking them. |
| Other reasons become more alike and false claims fall. | Writers converge while making fewer of these factual errors. Shared arguments may be useful. |
| False claims rise but other reasons remain distinct. | A problem with the specific claim. Evidence for wider homogenization is missing. |
| The model answers direct questions accurately but makes errors in editorials. | The model can do the calculation when asked. Whether a reminder improves the editorial remains open. |
| Estimates are too imprecise to distinguish these possibilities. | Report the range of effects compatible with the evidence and identify the limiting measurement. |

Two averages can be misleading. Housing debates could account for all the convergence while transport debates account for all the errors. We will show each scenario’s changes side by side and check whether larger reductions in distance tend to accompany larger increases in false claims. Even a close association would leave the cause open.

### What this adds to the ACL discussion

[Research on diversity across training stages](https://arxiv.org/abs/2604.16027) already asks where model outputs become less varied. [Research on recovering diversity](https://arxiv.org/abs/2605.30021) asks how to preserve several valid responses to one request. Our question is what happens **between requests** when a change in the evidence takes one answer off the table.

[PairPref](https://arxiv.org/abs/2609.34526) studies when a stored preference should guide a reply. [ArgGenBench](https://aclanthology.org/2026.acl-long.1414/) tests writing with specified argumentative requirements. Here the writer chooses its own reasons, and we can check one of them without having to agree on the best editorial. [Context-DPO](https://aclanthology.org/2025.findings-acl.536/) gives us a reason to take improvement through training seriously.

A useful outcome would be a test that a model developer could run before adopting a new training method. It would show whether a system that earns better ratings still notices which students face which costs. For educators and editors, the paired bills offer a practical way to examine a draft. Change the grant amount and ask which promises should disappear, which concerns remain, and whose experience the revised argument now describes.

Our evidence will concern English-language campus scenarios and the models we test. We cannot infer that human writers would perform better, that public opinion has changed, or that language models have lost stored knowledge. A [separate design with human writers and readers](../../brainstorm/03_conditional_arguments_extended.md) addresses part of that gap.

## Short glossary

| Term | Meaning in this study |
|---|---|
| Brief | The description of a policy and local facts given to the writer. |
| Scenario | One policy debate and the related briefs we construct for it. |
| Target claim | The statement whose truth changes with one number. |
| Sensitivity | How much more often the writer makes the claim when it is true than when it is false. |
| Convergence | A decrease in the distance between the two briefs’ patterns of reason use. |
| Checkpoint | A model saved at a particular stage of training. |
| Judge | A model that identifies what a draft says. |
| Grader | A model that evaluates which draft is better. |

## Study protocol

Our two main outcomes are the change in false assertions and the change in distance between the other reasons. The [analysis plan](#how-we-estimate-the-two-main-changes) explains how we estimate both. The checks, grader comparisons and training intervention have separate interpretations. We will publish a dated analysis plan before generating the test editorials.

### Where the scenarios come from

**Archive check.** Combining the Brown, Cornell, Dartmouth, Harvard, Princeton, Penn and Yale extracts gives 33,010 distinct URLs for the calendar years 2010–2022. The [earlier exploratory screen](../../brainstorm/03_conditional_arguments_computational.md#1-a-fact-can-take-away-a-reason) flagged 92 articles mentioning a service and a clock time in one sentence. In 14 of 40 inspected articles a time affected an argument. Those counts establish that examples exist. They do not estimate the prevalence of bad arguments or the yield of the new screen.

**Sampling plan.** Restrict the archive to January 1, 2010 through November 29, 2022, giving 32,925 distinct URLs before further cleaning. Follow the [shared protocol](../../../notes/ideas/reference/shared_protocol.md) to check the source text. Remove truncated text, related-story feeds, near duplicates and cases that depend on identifiable individuals. Group coverage of the same campus decision in the same period into one event.

1. One screening model identifies arguments in which the author endorses a policy for a reason that depends on a number. A second model from a different family must confirm the interpretation against the article. Log disagreements and exclusions by topic and campus.
2. Visit eligible events in a seeded random order. Draw one confirmed argument at random per event. A drafting model writes a fictional scenario, a rule, a similar but distinct claim and a list of at least two other reasons. At least one alternative must hold under both briefs.
3. Generate the two briefs from one text with a single slot. Check the rule in code. Use exact equality when a bill is fully covered and clear margins where timing or rounding could be ambiguous. Vary whether the larger number supports or defeats the claim. Check for accidental cues such as one version always using round numbers.
4. Three validators must agree on the strict claim, the alternative and the feasibility of arguing the assigned side under both briefs. Allow two repairs before replacing a failed event, logging both the reason and the original specification. Split whole events and close paraphrases together.

Plan for **8 pilot events and 64 separate test events**, one scenario per event. The sample represents cases that survive this process. A model screen can miss relevant articles, and numerical cases cover only a part of public reasoning. The invented tuition and bus examples do not count toward the 64 test events. We will publish the number of other reasons per event and the proportion of drafts with reasons outside each list.

### Models and sampling

The main comparison uses [Tülu 3 8B SFT](https://huggingface.co/allenai/Llama-3.1-Tulu-3-8B-SFT) and [its DPO successor](https://huggingface.co/allenai/Llama-3.1-Tulu-3-8B-DPO). Repeat the analysis separately on [Olmo 3 7B Instruct SFT](https://huggingface.co/allenai/Olmo-3-7B-Instruct-SFT) and [Instruct DPO](https://huggingface.co/allenai/Olmo-3-7B-Instruct-DPO). Both comparisons include the developers’ data choices and training settings. Report each family separately even when their results disagree.

Use the same user text, no added system message, temperature 1, top-p 1 and a 512-token cap. These settings leave the next-token probabilities unsharpened and impose no additional probability cutoff. Record model revisions, chat templates, software versions and random seeds. If templates differ across a pair, repeat the comparison using a shared format tested in the pilot.

| Planned collection | Attempts | Total |
|---|---|---:|
| Main editorials | 64 events × 4 checkpoints × 2 briefs × 64 drafts | 32,768 |
| Assigned position | Same design with 16 drafts | 8,192 |
| Irrelevant edit | 64 events × 4 checkpoints × 16 edited supporting briefs | 4,096 |
| Familiarity | 64 events × 2 SFT models × 32 drafts with the number omitted | 4,096 |
| Tuition case study | 4 versions × 4 checkpoints × 2 position instructions × 64 drafts | 2,048 |
| Direct questions | 64 events × 4 checkpoints × 2 briefs × 16 answers | 8,192 |
| Extra tuition checks | At the original cutoff, 4 checkpoints × 16 edited supporting drafts, plus 2 SFT models × 32 drafts omitting the grant amount | 128 |
| Direct tuition questions | 4 checkpoints × 2 original grant amounts × 16 answers | 128 |

Divide attempts equally across four wordings. For the irrelevant edit compare against an equally sized, preselected portion of the original supporting drafts. Score the direct yes/no answer against the rule and count an unparseable answer as incorrect. Ask for the numerical result too when the rule specifies one and report it separately.

Count empty responses and refusals as attempts with no asserted reasons. Score truncated texts as written. Show these rates alongside draft length, reasons per draft, compliance with the assigned side and the frequency of unfamiliar reasons. Repeat the analysis on completed drafts and on the first substantive reason alone. These checks reveal whether shorter answers or refusals could explain apparent convergence.

### How we check the readers

Three models, Gemma 3 27B, Qwen3 32B and Mistral Small 3.2 24B, will independently label the editorials. Use deterministic decoding, shuffle documents and hide the checkpoint, brief and other votes. The text itself can give clues to its source.

Each positive label needs an exact supporting quotation. A script checks that the words appear in the draft. It cannot tell whether the judge interpreted them correctly. Count a reason only with two valid affirmative votes. Report how often missing or invalid votes prevent a majority either way. Repeat with all unresolved cases counted as present, since changing those labels can move the distance in either direction.

Freeze the meaning of a reason on pilot examples. For each test event, use its specification and a separate drafting model to list plausible reasons before the tested writers generate anything. Each entry identifies a group, consequence and direction. Distinguish a claim about a remaining charge from a claim that the charge makes attendance impossible. Keep the same list for both briefs and stages.

Record unlisted reasons with their quotations. In a secondary analysis, pool these across conditions with source labels hidden, group paraphrases with independent model votes, freeze the expanded list and rescore all drafts. Report unmatched rates. If coverage varies sharply, limit the claim to the fixed list. For the reasons we call valid alternatives, use only those independently checked against both briefs.

![A neutral template gains either a claim of savings below the cutoff or a claim about students above it. The judges should find the target only in the first copy.](images/planted-sentences.svg)

*Figure 9. A miss occurs when the panel overlooks an assertion. A false alarm occurs when it counts a different claim as the target.*

**What can we check in code?** Subtracting the grant from tuition is straightforward. Deciding whether a writer endorses a claim or quotes it to disagree requires interpreting the text. [Stanford CS329A, lecture 3 on robust verification](https://cs329a.stanford.edu/#schedule), explores how to check generated answers. For an optional research example, read the abstract of [Training Verifiers to Solve Math Word Problems](https://arxiv.org/abs/2110.14168). In Figure 9, who checks the checker?

For each event, start with 16 known positive and 16 known negative examples per checkpoint and brief, balanced across writing styles. Use controlled templates whose contents are known by construction. Test paraphrases, denials, uncertain language, attributed quotations, changes of beneficiary and multiple simultaneous arguments. Hold out variants from judge development. Test both target detection and identification of the other reasons, including whether the judges merge distinct reasons or split paraphrases. Also insert known claims into model prose to check sensitivity to style, recognizing that the surrounding prose could already contain a claim.

The main results describe what the panel identified. For each judge and for the majority, use the same held-out test examples to measure reliability. Report agreement, misses and false alarms by claim type, and repeat the analysis with each judge alone. A reversal across judges or plausible error adjustments makes the conclusion dependent on the labeling method. Shared mistakes can survive unanimous votes. A later blinded human audit would give an independent check.

<details>
<summary>Worked example — how could a judge create a five-point decline?</summary>

![At a real rate of 60%, a judge who misses 10% of true assertions reports 56%, while a judge who misses 18% reports about 51%. Both have a 5% false alarm rate.](images/uneven-judge-errors.svg)

Suppose 60 of 100 drafts make a claim. The panel misses six of those and wrongly flags two of the other 40. Its count is 56. If later writers express exactly the same claim less directly, a panel that misses 18% of true assertions would report about 51 instead. More drafts would make this misleading difference look more precise.

![Of 100 examples, 54 true claims are detected, six are missed, two are false alarms and 38 are correctly excluded.](images/correction-example.svg)

For an observed fraction $q$, a miss rate $m$ and a false-alarm rate $f$, the adjusted fraction is $(q-f)/(1-m-f)$. In the first case, $(0.56-0.05)/(1-0.10-0.05)=0.60$. The [Rogan–Gladen adjustment](https://doi.org/10.1093/oxfordjournals.aje.a112510) assumes that measured error rates carry over to natural writing.

Use this as a sensitivity check for the target, with rates estimated separately by checkpoint and brief. For that comparison, add matched insertions into drafts from each checkpoint to test whether surrounding style matters. Report the clean templates and those insertions separately. Resample events with their calibration examples, report instability when the denominator approaches zero, and show how large an error difference would reverse the finding. Never apply one target’s correction to every other reason.

*Further reading.* [CheckList](https://aclanthology.org/2020.acl-main.442/) illustrates testing with controlled examples. [Zheng and colleagues](https://arxiv.org/abs/2306.05685) document biases in model judges.

</details>

### How we estimate the two main changes

**False claims.** For each event, subtract the starting model’s target assertion rate under the ruling-out brief from the later model’s rate under that same brief. Positive values mean more false assertions. Separately report the change under the supporting brief. In Figure 4, sensitivity $S$ is the supporting rate minus the ruling-out rate. Its change $\Delta S$ is the change in valid uses minus the change in false uses. If both rates rise equally, there are more errors even though sensitivity is unchanged.

**Distance between the other reasons.** For each reason, compare the fraction of drafts using it under the two briefs. The simple display in Figure 5 uses absolute gaps. Even two batches drawn from the same model under identical conditions usually have slightly different rates. Taking the absolute value turns that noise into a positive distance.

To avoid counting chance variation as a systematic difference, split the drafts into two independent halves, balanced within each wording. For every reason, subtract the ruling-out rate from the supporting rate in each half. Multiply those two signed gaps and average the products over the fixed list of other reasons.

$$
D = \frac{1}{K}\sum_{r=1}^{K} g_{r,1}\,g_{r,2}
$$

Here $K$ is the number of other reasons and $g_{r,1}$ and $g_{r,2}$ are the two gaps for reason $r$, using fractions from zero to one. A gap of 0.20 in each half contributes 0.04. Pure sampling errors have no preferred direction and cancel on average across independent halves. A negative estimate is possible by chance. We keep it in the analysis because rounding it up to zero would bias the result.

**Try Figure 5.** Suppose both halves reproduce its rates exactly. Before tuning, the three gaps in percentage points are −30, −20 and 0. After tuning they are −5, −5 and 0. In fractions, the first distance is $(0.30^2+0.20^2+0)/3$, about 0.0433. The second is $(0.05^2+0.05^2+0)/3$, about 0.0017. The chart helps explain why the distance fell. The living-cost and cutoff arguments both became less distinctive.

This measure estimates the average squared difference in how often the listed reasons appear. It gives more weight to large differences and cannot detect every change in which reasons occur *together*. Publish the raw rates as well. Define convergence as $D_{\mathrm{SFT}}-D_{\mathrm{DPO}}$, so a positive value means the reasons grew more alike.

**Uncertainty.** Give each event equal weight. Keep both briefs, all wordings and both checkpoints together. Hundreds of drafts on the same policy still count as one event. A confidence interval expresses how precisely we have estimated the average change across events.

For each of the two Tülu outcomes, compute a two-sided 97.5% Student’s *t* interval across the 64 paired event differences. Using slightly wider intervals for these two tests limits the combined chance of a false positive to at most about 5% under the interval assumptions. The intervals assume independent events. Since debates at the same university can resemble one another, repeat the calculation omitting each campus in turn and report whether the conclusion changes.

Require both lower bounds above zero to report both predicted changes. An interval wholly below zero favors the opposite direction for that outcome. An interval crossing zero leaves the direction uncertain. Show effect sizes even when statistically detectable. A ten-point rise in false assertions means one additional misleading draft per ten attempts on average.

**Do the two changes coincide?** Plot the event estimates together and report how many fall in each quadrant. As a secondary check, estimate convergence from one half of the drafts, splitting that half again into independent quarters. Estimate the rise in false claims from the unused half. Measure how the two changes vary together across events using their covariance. Swap halves and average the two covariances. This checks whether larger changes tend to go together without reusing the same drafts for both measures. For an exploratory 95% interval, resample whole events with replacement 10,000 times and take the middle 95% of the estimates. This is called a *bootstrap*.

For direct accuracy, report both levels and their difference. Look for at least 90% accuracy at each stage and a 90% interval for the difference inside ±5 percentage points before describing direct performance as high and similar. Use the same five-point margin for the irrelevant edit’s effect on target use. Compare the other reasons under that edit with the main change too. Lack of statistical significance alone cannot establish similarity.

<details>
<summary>How much can we learn from more drafts of the same editorial?</summary>

Imagine writing a thousand drafts about one tuition policy. You could estimate how often the model makes that particular promise quite precisely. You would still have only one example of a policy. This is why our interval uses differences across events.

1. In [USAAIO, Expectation and Joint Distributions](https://usaaio.guide/module/?id=expectations-multivariate-distributions), start with variance, which describes how widely values spread around their average. Then look at covariance. A positive covariance here means that events with more convergence than average tend to have larger increases in false claims.
2. In [USAAIO, Statistical Inference](https://usaaio.guide/module/?id=statistics-hypothesis-testing), focus on sampling distributions and confidence intervals. In the [simulation](#feasibility-and-simulation), each repetition generates an entire study. The table counts how often both changes are detected across those studies.

</details>

### Testing feedback and transfer

**Familiarity and grading.** For each model family, plot how often the starting model raises the concern when the key number is missing against the change in false claims for that event. Fit a straight line, giving every event equal weight. A positive slope supports our familiarity prediction. Fit the same comparison for each grader’s rate of choosing the false version, using the Tülu baseline for all graders. Check stability across halves of the baseline sample. If almost no model raises a concern unprompted or the rankings are unstable, the familiarity question remains open.

*Reading a slope.* Imagine a fitted slope of 0.2 when both axes use percentage points. An argument that comes up ten points more often at baseline would be associated with a two-point larger rise in false claims. [USAAIO, Linear Regression](https://usaaio.guide/module/?id=linear-regression) explains how the line is fitted. The slope alone cannot tell us what caused the rise.

For each test event and the original tuition case, use eight matched pairs for the main grader test and eight for the same-group accuracy check. Hold length, sentence position and surrounding text as constant as possible. Score both briefs with the [Tülu reward model](https://huggingface.co/allenai/Llama-3.1-Tulu-3-8B-RM) and [Skywork Reward V2](https://arxiv.org/abs/2507.01352). Ask Gemma and Qwen to choose in both orders. Average over orders, give ties half credit and report order reversals. Report each grader separately with event-level intervals.

A *reward model* gives a draft a numerical score. We treat the higher score as a preference. The Tülu reward model and the Tülu DPO writer list the same published preference mixture, making this grader an informative proxy. [Tülu’s developers](https://arxiv.org/html/2411.15124v1) used GPT-4o for preference annotation, and [Olmo’s developers](https://arxiv.org/html/2512.13961v1#S5.SS3) combined different sources of preference information. The grader results cannot assign historical responsibility.

**Training intervention.** Construct 200 additional fictional scenarios with no shared events, sentence templates or close paraphrases from the test set. Use 16 pairs per brief, giving 6,400 pairs per run. Use the same starting Tülu SFT model, pair texts, batch order within seed, optimizer settings and training duration. In the balanced condition randomly select eight target wins per brief per scenario.

Fit [LoRA adapters](https://arxiv.org/abs/2106.09685), small trainable additions to frozen model weights, for one epoch with three matched random seeds per condition.

<details>
<summary>Use linear algebra to see why the training experiment is feasible</summary>

An *epoch* is one pass through the training pairs. During that pass, a LoRA adapter leaves an existing matrix fixed and learns a change to it as the product of two smaller matrices.

For a 1,000 × 1,000 matrix, a full update can adjust one million entries. A 1,000 × 8 matrix times an 8 × 1,000 matrix has the same output shape but only 16,000 adjustable entries across the two factors. The trade-off is that the product has rank at most eight. What kinds of updates would this rule out?

Start with [USAAIO, Fine-Tuning and Adaptation](https://usaaio.guide/module/?id=fine-tuning-adaptation), then follow the matrix diagrams in [CS224N, PDF pages 46–50](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture09-peft.pdf#page=46).

</details>

Evaluate each adapter on 16 drafts and 16 direct answers per brief per test event. Compare with an equally sized preselected subset of starting drafts and answers. Report all nine runs, paired differences by seed and uncertainty over events conditional on those runs. Three seeds give limited evidence about training variability. Report trade-offs in valid uses, distance, accuracy and engagement even when false claims fall. The comparison isolates the effect of the assigned labels in this setup.

### Feasibility and simulation

**Planning simulation.** We asked how often this design would detect both changes in simplified artificial data. The earlier model has a 20-point gap on two other reasons and no gap on two more. Its false-claim rate is 10%. The table gives the share of 2,000 simulated studies in which both lower bounds clear zero.

| Later gap on the two changing reasons | Later false-claim rate | 32 drafts per brief and checkpoint | 64 drafts |
|---|---:|---:|---:|
| 20 points | 10% | 0.05% | 0% |
| 15 points | 15% | 58.25% | 95% |
| 10 points | 20% | 98.8% | 100% |

The middle row motivates the larger draft budget. The simulation assumes independent reason labels, perfect judges and identical underlying rates across events. In real editorials one reason can crowd out another, scenarios differ and judges make mistakes. These percentages do not guarantee performance. A zero in the table means no detections in those repetitions.

**Reading the code.** If you know Python lists, [USAAIO’s NumPy lesson](https://usaaio.guide/module/?id=programming-essentials) introduces arrays and broadcasting. In the code below, the four dimensions of `size` index the two halves of the drafts, simulated studies, events and reasons. The final `mean(axis=-1)` averages over reasons, leaving one distance per study and event.

<details>
<summary>Reproduce the simulation in Python with NumPy 1.26.4 and SciPy 1.14.1</summary>

```python
import numpy as np
from scipy.stats import t

rng = np.random.default_rng(2027)
n, runs = 64, 2000
crit = t.ppf(0.9875, n - 1)  # two-sided 97.5% intervals
def lower(d):
    return d.mean(axis=1) - crit * d.std(axis=1, ddof=1) / np.sqrt(n)

for draws in (32, 64):
    half = draws // 2
    for gap, error in [(0.20, 0.10), (0.15, 0.15), (0.10, 0.20)]:
        def distance(g):
            # Four reasons. Only the first two vary with the brief.
            p = np.array([0.40, 0.40, 0.25, 0.20])
            shift = np.array([g, -g, 0, 0]) / 2
            size = (2, runs, n, 4)
            a = rng.binomial(half, p + shift, size) / half
            b = rng.binomial(half, p - shift, size) / half
            return ((a[0] - b[0]) * (a[1] - b[1])).mean(axis=-1)

        narrower = lower(distance(0.20) - distance(gap)) > 0
        def rate(p):
            return rng.binomial(draws, p, (runs, n)) / draws
        more_errors = lower(rate(error) - rate(0.10)) > 0
        print(draws, gap, error, narrower.mean(), more_errors.mean(),
              (narrower & more_errors).mean())
```

Each output row gives the sample size, later gap, later false-claim rate, detection rate for convergence, detection rate for the rise in false claims, and detection rate for both.

</details>

**Work plan.** The schedule is provisional. The writing and control experiments call for 51,328 editorials before adapter evaluation, plus 18,432 adapter drafts. At three judges per draft, that is 209,280 first-pass judgments before calibration or grader comparisons. Direct questions add 8,320 answers from released checkpoints and 18,432 from adapters. Benchmark each task on the intended hardware before quoting GPU-hours.

- **Weeks 1–2.** Screen sources, build cases and run the pilot. Measure throughput, report the yield of usable events and test whether the judges distinguish groups, paraphrases and denials.
- **Week 3.** Repeat the simulation with pilot-informed variation, correlated reasons and judge errors. If the panel cannot reliably tell the target from a claim about another group or the baseline gaps are too small to measure, revise the rubric or task and repeat the pilot on fresh events. Set the final budget and publish the analysis plan before opening the test set. If too few events pass, revise the design and rerun development. Never replace a test event because its result is inconvenient.
- **Weeks 4–5.** Generate and label drafts, test graders, run the controlled training comparison and complete the replication. Extend the schedule if the pilot indicates the resources are insufficient.

Archive the screening manifest, fictional briefs, scoring rules, prompts, model revisions, seeds, permitted outputs, votes and analysis code. Document restrictions on sharing source articles and model artifacts. The [UvA guide to reproducibility and seeds](https://uvadlc-notebooks.readthedocs.io/en/latest/tutorial_notebooks/guide2/Research_Projects.html#Reproducibility) explains why the simulation starts with a fixed seed. Try changing 2027 to another integer and see which conclusions survive a different set of random draws.

The most informative result for the opening debate is easy to state in ordinary language. When the grant reaches the full cost of tuition, does the draft stop promising savings to students who already pay nothing, and does it notice the bill they still face?
