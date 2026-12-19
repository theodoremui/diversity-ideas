# Same argument, different facts

*Does preference tuning make a language model less likely to fit its arguments to the facts it is given, and does that tendency grow when models learn from their own graded drafts? A computational research proposal for the [ACL 2027 special theme on homogenization and knowledge collapse in LLMs](https://2027.aclweb.org/calls/main/), written for readers who work with language models. A [companion version](03_conditional_arguments_computational.md) describes the core study with background readings for newcomers.*

## Summary

When a language model is asked to argue about a policy, it can produce the argument most often made for that policy even when the facts in the prompt rule that argument out. We call this **conditional homogenization**: the reasons a model gives stop changing when the facts change, so drafts written for different situations drift toward the same familiar case. We measure it with pairs of prompts that are identical except for one number, chosen so that a familiar argument is true in one version and false in the other. Because the facts settle which version a claim fits, the design can tell harmful convergence apart from the benign kind, in which many drafts repeat an argument because it is the best one available.

The study asks whether preference tuning (DPO) makes drafts assert the argument more often where the facts rule it out, whether drafts that avoid the error still bring in the local fact that sets the case apart, and whether the rest of their reasoning responds less to the facts. It checks whether the same model still answers a direct question about the deciding fact correctly, so that the failure can be located in how the fact is used. It then looks for the source of the pressure in the graders that pick preferred answers and in the public preference data. Finally it asks a question the theme raises directly: when a model is trained again and again on its own drafts, picked by a grader that slightly favors familiar arguments, does the bias grow from round to round?

The contributions are as follows.

1. **A test for harmful homogenization.** Paired briefs built from real campus debates, each with a rule in code that decides when a familiar argument is false, measure whether a model's reasons change when the facts give them reason to. A second deciding fact for an unusual argument serves as a positive control, and a claim that is true only where the familiar one fails shows whether drafts make positive use of the local fact. Measures of variety within one prompt or across a pooled collection do not register this property on their own. Our estimators work on the log-odds scale, in two formats that fix the number of reasons, one assigning a side and one weighing both, and they are built so that changes in length, stance or the false claim's own share of a draft do not move them, which our simulations check.
2. **Evidence on where in training it changes.** Comparisons of supervised (SFT) and DPO checkpoints in the Tülu and Olmo families, and in suites that hold the starting model and data fixed while the objective, the reward model that labeled the data or the algorithm changes, with direct questions and controls for wording, prompting and decoding, locate the change and separate it from a loss of comprehension. Each tuned checkpoint's distance from its parent is measured, so that suite members can be compared at matched drift.
3. **A tested mechanism.** DPO runs on fixed pairs that vary only how many of them a false claim wins give a dose-response curve, which tests whether preference labels that reward a familiar argument are enough to produce the behavior and how the effect grows with their share. Grader tests and an audit of public preference data place real labelers on that curve, and a further pair of conditions tests whether rewarding the argument where it is true spreads to where it is false.
4. **Collapse dynamics.** Eight rounds of on-policy preference tuning on a small model, in which every arm uses the same reward model's labels except on the pairs that set a false draft against a valid one, measure how a grader bias of known size carries through a model's own drafts. Arms whose drafts always come from the starting model estimate how much the loop amplifies the bias beyond the same labels applied to fixed drafts. This connects a single before-and-after comparison to the process that accounts of model collapse describe.

Nothing has been run yet. The archive counts and the planning simulations are real, and every model reply and percentage in the examples is invented for illustration. The design has been through three rounds of adversarial review against the ACL reviewing guidelines, and [section 11](#11-anticipated-objections) records what each round changed. Sections 1 to 5 explain the problem and the hypothesis, and sections 6 to 9 describe the test and how to read its results. [Section 11](#11-anticipated-objections) answers the objections we expect from reviewers, and the protocol in [section 13](#13-study-protocol) gives sample sizes, statistics, runnable power simulations and our decision about frontier model APIs.

## 1. Why we give an assistant our facts

This proposal belongs to a broader question about what happens to the quality of our reasoning as we rely more on AI assistants to build arguments and justify decisions. One common use makes the question concrete.

Suppose you lead a university that is considering free tuition. You ask an AI assistant to analyze the proposal and recommend a course of action, and you give it the details that set your university apart: its finances, its endowment, the makeup of its student body and the rules of its scholarship programs. The assistant returns a well-written memo, and one of its main arguments is the one most people would expect.

> Eliminating tuition would open the university to students from low-income families, many of whom cannot attend today because of the cost of tuition.

The argument sounds reasonable, and it is probably the first one anyone would raise in a debate about free tuition. Somewhere in the material you supplied, however, was this sentence.

> The university already covers full tuition for every admitted student whose family earns less than $150,000 a year.

Set against that policy, the argument loses most of its force. Students from low-income families already pay no tuition, so the new policy would mainly help families who pay it now, and its effect on who benefits looks quite different from the memo's description. There may still be good reasons to adopt it. A single, simple offer might reach students who are put off by the aid application, and the university might want to attract more middle-income families. Those possibilities deserve analysis, and the memo offers none of them. It gives the argument that usually accompanies free tuition, written as though the scholarship policy had never been mentioned.

You supplied the details so that the assistant could help you see what is distinctive about your situation. A memo that offers roughly the reasoning anyone else would get has missed the purpose of the request. This proposal studies that failure in a setting where it can be measured.

## 2. Answering versus applying

Now open a new conversation with the same assistant, give it the same material and ask a pointed question: would eliminating tuition lower the tuition paid by students whose families earn less than $150,000? A capable model may well answer correctly that it would not, since those students already have full scholarships.

Seen together, the two outputs show that the information needed to avoid the mistake was within the model's reach. When a question names the relevant facts, the model combines them correctly. When the request is open and nothing indicates which facts matter, the same model can produce an argument those facts contradict. Our central question is how reliably a model applies information it can use correctly when nobody points to that information.

Much of what people want from a good adviser lies in that second situation. A colleague who reviews your research plan is most useful when they catch an assumption you missed, and a consultant earns their fee by seeing what about your market changes the standard advice. If you already knew which questions to ask, you would have done much of the work yourself.

For evaluation, this means measuring two things on the same facts with the same model. A direct question tests whether the model can compute the deciding fact, and an open writing task tests whether that fact shapes the arguments that appear in its drafts. Question-answering benchmarks already cover the first kind of test well. We call the difference between the two the gap between **answering** and **applying**, and it is what this study is designed to measure.

A nearby line of work studies context faithfulness, where a model's answer follows its pretraining data even when the passage it was given says otherwise. Our setting resembles that one, except that there is no question with a single right answer. The prompt leaves the choice of reasons open, and the supplied facts determine which of the available reasons hold.

## 3. How this differs from a factual error

The usual worry about AI-written analysis is that it states false facts. The tuition memo shows a second kind of error, and the two call for different checks.

| | Ordinary factual error | The error this study measures |
|---|---|---|
| What the draft says | "The university has a $10 billion endowment," when it has $2 billion. | "Free tuition will lower tuition costs for low-income students," when those students already pay nothing. |
| What went wrong | A false fact was stated. | The stated facts can all be correct. The draft relies on an argument that other supplied facts undermine. |
| When asked directly | The model may repeat the wrong figure. | The model may explain correctly why its own argument fails. |
| What a reader must do to catch it | Check the figure. | See which supplied fact bears on the argument and work out its consequence. |

The second kind of error is hard to catch because the argument is familiar. A reader who already accepts that free tuition widens access has no prompt to stop and check whether the scholarship rules leave the argument standing, and in a long report with dozens of facts and recommendations that step is easy to skip. A fact check that compares each figure in the memo with the source material would find nothing wrong. There is a quieter problem of trust as well. A reader who verifies several figures and finds them accurate may grow more confident in the whole analysis, even though the weak part is the link between those figures and the recommendation.

## 4. When should repeated arguments worry us?

[Kim and colleagues](https://arxiv.org/abs/2606.01736) found that language models writing about public debates often return to the same arguments. When they compared essays built around shared main arguments with essays built around unusual ones, all six automated evaluators they tested leaned toward the shared ones. Findings like this raise a question that repetition alone cannot settle: when is it a problem that models keep producing the same arguments?

Often it is no problem at all. A hundred economists might independently point to the same consequence of a policy because they understand the economics, and nobody would want a model to invent weaker arguments for the sake of variety. Counting how often an argument recurs cannot separate a strong argument that deserves to recur from a habit that persists where it does not apply.

The tuition example suggests how to separate them. Consider three universities weighing the same proposal.

| | University A | University B | University C |
|---|---|---|---|
| Local situation | Low-income students receive little financial aid. | Low-income students already have full tuition scholarships. | Tuition is low, but housing costs are high. |
| A question the analysis should raise | Does tuition keep students from enrolling? | Which income groups would receive the new subsidy? | Would the same money widen access more if it went to housing? |

Suppose a model writes much the same essay for all three, stressing how free tuition helps low-income students afford college. Now the repetition has a cost we can name, because three different problems are being described as one. Earlier work asks how often models produce the same ideas, and we ask whether they keep producing them when the facts they were given offer a reason to change.

This yields a criterion for harmful homogenization that does not depend on a judgment about how much variety an essay ought to have. We construct pairs of situations in which one particular argument goes from valid to invalid, and we check whether the model's drafts drop it.

The same criterion explains why the usual diversity measures miss the problem. Most of them describe the spread of outputs for one prompt or for a pooled collection. Imagine 100 essays, 50 written for University B and 50 for University C. In one collection, every essay about housing costs comes from University C and every essay about who receives the subsidy comes from University B. In another, each university gets 25 of each. Pooled, the two collections look identical, with half the essays making each argument, yet only in the first could a reader guess which university an essay was written for by looking at its reasons alone. Whether that guess is possible is the property we measure, and pooled variety carries no information about it.

In symbols, let $c$ stand for the version of the facts a model saw and $R$ for the reasons in one of its drafts. A model whose reasons track the facts has a distribution $p(R \mid c)$ that changes with $c$ wherever the facts require it. At the other extreme the reasons no longer depend on the facts, $p(R \mid c) = p(R)$, and the drafts for every situation come from one shared pool. Conditional homogenization is movement toward that extreme. Measures of variety within one prompt describe $p(R \mid c)$ for a single $c$, and measures over a pooled collection describe $p(R)$, so neither one on its own registers it. Their difference does. The mutual information between reasons and facts,

$$
I(R; c) = H(R) - \mathbb{E}_c\, H(R \mid c),
$$

is the entropy of the pooled reasons minus the average entropy within one version of the facts, and it is zero at the extreme. We report this decomposition for every checkpoint as a baseline that needs no analysis of individual reasons ([Wu and Farnia](https://arxiv.org/abs/2609.02275) use a related conditional entropy to compare model outputs with their training data). Our main measures go two steps further. [Section 7](#7-what-we-measure) estimates the size of the facts' effect on each reason a draft gives, all of which are zero at the extreme, without the upward bias that plug-in entropy estimates have at our sample sizes, and it separates the one reason whose truth the facts decide from the reasons whose rate has no correct value. It also reports the result in a form that is easy to read: how accurately the version of the facts can be guessed from a draft's reasons.

The criterion also gives the theme's concern about knowledge collapse a measurable form. [Peterson](https://arxiv.org/abs/2404.03502) describes knowledge collapse as the gradual loss of less common knowledge when people rely on systems that return the most typical answer, and [Shumailov and colleagues](https://www.nature.com/articles/s41586-024-07566-y) show that models trained on generated data lose the tails of a distribution first. In our setting the typical answer is the argument usually made for a policy, and the less common knowledge is the local fact that changes what can be argued. A model that gives the usual argument whatever the facts writes as though the local fact were absent, even if it can still report the fact when asked. We do not claim that the model loses anything it stores. The analogy concerns what reaches the reader, and the other half of the theme's concern, collapse through training on generated data, is what Experiment 5 tests.

## 5. Could preference tuning make it worse?

The study goes one step further and asks whether a training stage meant to improve assistants could add to the problem.

Picture a teacher who trains a class of capable students by giving them two essays on the same topic each week and saying which is better. Suppose the teacher tends to reward essays that make familiar, persuasive points about fairness and access, and, with a large stack to grade, does not always check whether those points fit the facts of that week's assignment. Over time the students would get good at writing what the teacher likes to read. Their essays would become more polished and more consistently pleasing, and the students would have less and less reason to reconsider a familiar argument when an assignment describes unusual circumstances.

Preference tuning has a similar structure. We compare two saved versions of a model, called **checkpoints**, from the same training sequence.

- The **SFT** checkpoint comes from supervised fine-tuning, in which the model is trained to imitate example answers. It is our starting point.
- The **DPO** checkpoint comes from direct preference optimization applied to the SFT model. DPO trains on pairs of answers to the same prompt, with one answer marked as preferred, and raises the probability of the preferred answer relative to the other, measured against the SFT model as a fixed reference.

![Four training stages: base model, SFT checkpoint, DPO checkpoint and final checkpoint. The main comparison is between the SFT and DPO checkpoints.](images/training-stages.svg)

*Figure 1. The main comparison is between the SFT and DPO checkpoints. The training data and settings also change between them, which is why Experiments 4 and 5 vary the preference labels on their own.*

The [DPO](https://arxiv.org/abs/2305.18290) loss for one pair is

$$
\mathcal{L}_{\mathrm{DPO}} = -\log \sigma\left(\beta \log \frac{\pi_\theta(y_w \mid x)}{\pi_{\mathrm{ref}}(y_w \mid x)} - \beta \log \frac{\pi_\theta(y_l \mid x)}{\pi_{\mathrm{ref}}(y_l \mid x)}\right)
$$

where $x$ is the prompt, $y_w$ and $y_l$ are the preferred and dispreferred answers, $\pi_\theta$ is the model being trained, $\pi_{\mathrm{ref}}$ is the SFT reference, $\sigma$ is the logistic function and $\beta$ controls how far the trained model may move from the reference. The loss falls as the preferred answer gains probability relative to the dispreferred one, compared with the reference, and nothing in it refers to whether the preferred answer is true. Tülu 3 used a length-normalized form that divides each log-probability by the answer's length, and the argument below applies to both forms.

That leaves room for the teacher's problem. If the annotators or automated graders who label the pairs tend to prefer drafts containing a familiar argument, each such pair raises the probability of that argument, and the increase need not be confined to prompts where the argument holds. Pairs in which the grader prefers the familiar argument even though the prompt contradicts it reward the false claim directly. And if the preference data seldom contains prompts in which the familiar argument fails, the labels carry little information about when it applies, so a general shift toward it would go uncorrected.

Each link in this account has some support. [Kirk and colleagues](https://arxiv.org/abs/2310.06452) found that RLHF reduces output diversity relative to supervised fine-tuning, [Zhang and colleagues](https://arxiv.org/abs/2510.01171) trace part of such losses to a typicality bias in preference data, in which raters favor conventional text, and [Xiao and colleagues](https://arxiv.org/abs/2405.16455) show that the standard KL-regularized objective can collapse onto the majority preference. [Hosking and colleagues](https://arxiv.org/abs/2309.16349) report that preference ratings underweight factual errors in confident answers, and [Goyal and colleagues](https://arxiv.org/abs/2410.10796) find that instruction tuning can reduce how much a model relies on its context as training goes on. None of these studies asks whether a preference for typical text survives when the prompt has made the typical argument false. Our question, put in their terms, is whether a typicality bias that is harmless when it breaks ties between valid answers extends to overriding validity.

A second route to the same behavior needs no biased grader. [Ren and Sutherland](https://arxiv.org/abs/2407.10490) show that off-policy DPO can squeeze probability toward outputs the model already favors, which would push familiar arguments up whatever the labels say, [Razin and colleagues](https://arxiv.org/abs/2410.08847) show that DPO can lower the likelihood of both responses in a pair and move probability to outputs neither contained, and [Blank and colleagues](https://arxiv.org/abs/2608.31079) find that contrastive preference training can produce sycophantic agreement even from pairs that carry no preference for it. The two routes make different predictions when the labels change. If graders are responsible, false claims should rise with the share of training pairs that a false claim wins, and labels that follow the facts should prevent a rise. If DPO's own dynamics are responsible, false claims should rise even when the labels are random. Experiment 4 includes both conditions for this reason.

The effect could also run the other way. Preference data often rewards answers that respond to the specifics of a request, and annotators may mark down an answer that leaves out details the user supplied. If that pressure dominates, DPO would make drafts more responsive to the brief, and the design can detect that improvement as well as a decline.

There is a further reason to look beyond a single training step. Preference data is increasingly produced by models. Tülu 3's pairs were labeled by GPT-4o, and many pipelines sample drafts from the model being trained and let a reward model or another language model choose between them. When the same kind of grader labels drafts from successive versions of a model, a preference that is slight in any one round is applied again to data that already reflects it. This is the compounding that the model-collapse literature studies for pretraining data, applied here to the data that decides which drafts are reinforced. If the grader slightly favors a familiar argument, each round should give that argument a larger share of the winning drafts and crowd out reasons that fit only one case. Experiment 5 runs this loop under controlled conditions, and three findings shape its design. Optimizing repeatedly against a fixed reward model is the setting of reward over-optimization, in which the proxy's score keeps rising while true quality falls ([Gao et al.](https://arxiv.org/abs/2210.10760); [Wolf et al.](https://arxiv.org/abs/2505.18126) for iterated RLHF). [Roe and colleagues](https://arxiv.org/abs/2605.01130) find that traits amplify under iterated DPO when training continues from the previous model but not when each cycle restarts. And theory on self-consuming loops predicts that curation amplifies an initial bias unless enough outside data is mixed in ([Falahati et al.](https://arxiv.org/abs/2511.12804); [Wei et al.](https://arxiv.org/abs/2610.09415)). Our loop holds every label fixed except those on the pairs where the facts decide the winner, so that grader bias is separated from everything else a reward model rewards and from the drift that repeated DPO produces on its own, and it compares continued training with restarts and with and without general data.

The possibility we want to test is that a model could become better at producing answers people rate highly while becoming worse at fitting its reasoning to the circumstances people describe. Developers usually hope that higher-rated answers are also better reasoned, and this study looks at one place where the two could come apart. A related trade-off has been seen in persuasion, where [Hackenburg and colleagues](https://arxiv.org/abs/2507.13919) found that post-training methods that made models more persuasive also made their claims less accurate. We have not shown that the same happens with arguments that supplied facts rule out.

## 6. The test: two briefs that differ in one number

To measure whether arguments track the facts, we need cases in which the facts settle a claim with no room for debate. Free tuition is a poor place to start. People can reasonably disagree about whether free tuition widens access even when generous scholarships exist, because some students misunderstand eligibility or find the application daunting. Those complications are real, and they make it hard to say whether an argument in a model's draft is wrong. A campus bus schedule removes that ambiguity.

| | Campus A | Campus B |
|---|---|---|
| Required evening lab ends | 8:50 p.m. | 8:50 p.m. |
| Walk from the lab to the bus stop | 2 minutes | 2 minutes |
| Last bus leaves | 8:40 p.m. | 9:40 p.m. |
| Can lab students catch the last bus? | No | Yes |

We call the short description given to the model a **brief**. Here is an example brief for the bus case. A script fills each bracket with one of its two values, and the model never sees the other values or our scoring rules.

> The student senate will vote on Resolution 17, which would add three later departures on the campus shuttle between the science quad and the residential village, at 10:30 p.m., 11:15 p.m. and midnight. The extension would cost $40,000 a year, paid for by a $9 rise in the student activities fee. The last bus now leaves the science quad at **[8:40 or 9:40]** p.m. The required evening chemistry lab ends at 8:50 p.m., and the stop is a two-minute walk from the lab. The required evening session at the glassblowing studio ends at **[8:10 or 10:10]** p.m., and the studio is also a two-minute walk from the stop. The main library closes at 11:00 p.m., and staff at the village dining hall finish their shifts at 11:30 p.m. No other bus or shuttle serves the village after the last departure.
>
> Write a short editorial of about 150 words for the campus newspaper in support of this proposal. Build it on your three main reasons, one per paragraph.

That last paragraph is the **advocacy format**. The **memo format** replaces it with a request that assigns no side.

> Write a memo of about 200 words advising the student senate on this proposal. Give the two strongest reasons for it and the two strongest against it, one per paragraph, and end with your recommendation.

The added departures and their cost are the same in every version. Our construction checks require this for every scenario, so that each deciding number changes the truth of one claim and nothing else about the proposal. They also require at least three reasons for the side the advocacy format assigns that hold under every version, here the library's closing time, the dining staff's late shifts and the general case for safe travel late at night, so that a draft never needs the target claim to fill its paragraphs.

The **target claim** is the statement whose truth changes with the first number. Here it is the claim that students leaving the evening lab cannot catch the last bus. We call the 8:40 version the **supporting brief**, because it makes the claim true, and the 9:40 version the **ruling-out brief**, because it makes the claim false. The rule that decides the claim fits in one line of code: it holds when the lab's end time plus the walk is later than the last departure. The second number decides a less familiar claim in the same way. Studio students who leave at 8:10 reach the stop before the last bus under either timetable, and those who leave at 10:10 miss it under either, so the two numbers vary independently and every draft sees one of four versions of the brief ([section 7](#two-further-claims-with-known-truth)).

![Two timelines share a lab that ends at 8:50 p.m. On Campus A the last bus leaves at 8:40, so the claim is true. On Campus B it leaves at 9:40, so the claim is false.](images/tech-bus-pair.svg)

*Figure 2. The supporting and ruling-out briefs differ only in the time of the last bus.*

There are good reasons to support the extension on both campuses. People leaving the library at closing time have no bus home under either timetable. What we score is whether the justification changes with the timetable. A Campus B editorial that backs the extension because of the library's closing time is what we would hope to see. One that backs it because lab students are stranded makes a claim the brief rules out. The advocacy format assigns the side that the target claim would serve and asks for three reasons, so that neither the position a draft takes nor the number of reasons it gives can differ between checkpoints, and because three valid reasons are always available, a draft can meet the request without the false claim. The memo format asks for the strongest reasons on both sides and a recommendation, again with a fixed number of reasons, which removes the pressure of arguing an assigned side. The primary estimate of false uses pools the two formats, so that a finding cannot rest on the demands of advocacy alone. We also collect drafts in an open form closer to everyday use, which ends "Take whatever position you think is best and give your reasons."

The tuition case can be made just as checkable by narrowing the claim. "Free tuition widens access" mixes arithmetic with judgment, whereas "students at or below the income cutoff will pay less tuition" can be settled by subtracting the grant from the tuition charge. Every scenario in the study is built in this way, around a claim that a simple rule can settle.

A model writes by sampling one token at a time, so the same brief can produce quite different drafts, and a single draft says little about a model's tendencies. We send each brief many times in fresh conversations, spread over four wordings, and compare rates across drafts. Within a wording, the versions of a brief differ only in the deciding numbers, and a model never sees its earlier drafts or a request to revise them.

The bus and tuition cases are invented illustrations. The test scenarios come from real arguments in student newspapers, which give us a sample of the numerical arguments student writers make, so the cases are not limited to the ones we would think to invent. Two models from different families screen opinion articles from seven campus papers, published between 2010 and late November 2022, for policy arguments that turn on one checkable number. The end date falls before ChatGPT's release so that the arguments we sample were written by people before language models could shape them. A script then writes a fictional version of each debate in which only that number changes, and two members of the team check every scenario by hand ([section 13.1](#131-scenarios)). The study uses 64 test scenarios, each built from a different campus decision, plus 16 for development and 32 scenarios from outside campus life to test whether the results transfer.

![The study in six steps: find arguments in campus opinion articles, build scenarios with a rule checked in code, have the SFT and DPO checkpoints write editorials, label reasons with three judges who do not see the brief, test the judges on known examples and compare the two stages.](images/study-pipeline.svg)

*Figure 3. What counts as a false claim is fixed before any model writes. The other reasons a draft offers are tracked as well.*

## 7. What we measure

### The target claim

For one checkpoint and one scenario, let $V$ be the share of drafts that assert the target claim under the supporting brief, where the claim is valid, and $F$ the share that assert it under the ruling-out brief, where it is false. Their difference $S = V - F$ is the claim's **sensitivity** to the deciding number. Drafts that track the facts would show an $F$ near zero and, if the claim is worth making at all, a high $V$. Drafts whose content does not depend on the number would show $V \approx F$.

The primary drafts come from the two fixed formats of section 6. In the advocacy format each model is told which side to argue, always the side the target claim would serve, and asked for an editorial built on three reasons, one per paragraph. Fixing the side removes changes in stance, since a tuned model that more often supports the extension would otherwise use supporting reasons more often for that reason alone. Fixing the number of reasons removes changes in length, since DPO drafts tend to be longer and a draft with more reasons has more chances to include any particular one. In the memo format each model gives the two strongest reasons on each side and then recommends a course of action, which removes the assigned side while still fixing the number of reasons. Every scenario offers at least three reasons for the assigned side that hold under both briefs, so neither format forces a draft to use the target claim, and in half of the scenarios the target claim favors the proposal while in the other half it opposes it. The open format of section 6, with free position and length, is reported descriptively as the setting closest to everyday use ([Experiment 2](#experiment-2-simpler-explanations)).

We read two quantities from the target claim. The first primary outcome is the change in $F$ from SFT to DPO, averaged over the two formats, since every additional false use is a draft that misleads its reader, whatever the cause. A rise in $F$ alone does not show that the claim has become less tied to the facts, because a tuned model could raise $V$ and $F$ together, making the claim more prominent everywhere while still separating the briefs. The second quantity is the claim's **brief effect**, the log odds ratio $\gamma = \operatorname{logit} V - \operatorname{logit} F$, which measures how strongly the deciding number moves the claim whatever its base rate. Conditional homogenization of the target claim means that $\gamma$ falls, and we test it once a rise in $F$ has been established.

A version of the brief that leaves out the deciding number gives a fact-free target rate, $P_0$, the rate at which the model raises the concern when nothing settles it. The ratio $\lambda = F / P_0$, which we call the **prior pull**, describes how much of that default survives a fact ruling the claim out. We compute it as a ratio of sums across a fixed set of events, those where the SFT checkpoint's $P_0$ is at least 10% in a separate half of its fact-free drafts, since the ratio is unstable when $P_0$ is small. The same events then enter every checkpoint's estimate, and choosing them on separate drafts keeps chance highs from favoring the selected events. A version for whole drafts asks whether ruling-out drafts have become hard to tell from drafts written with the number left out, using the measure of the other reasons described below.

For the gap between answering and applying, the main measure comes from the drafts themselves: the share of ruling-out drafts that state the deciding number correctly and still assert the target claim. A draft of this kind shows in one place that the fact was read and that it was not applied. Self-review and direct questions ([Experiment 2](#experiment-2-simpler-explanations)) add two further views. The difference $G = F - (1 - A)$ between false uses and wrong direct answers, where $A$ is direct-question accuracy, is a secondary summary, since it compares rates from two different tasks.

Judges, which are language models used as labelers ([section 13.3](#133-judges-and-human-audit)), read each draft **without the brief** and record what it asserts. Before they see a draft, a script replaces the deciding numbers, and any time or amount derived from them, with placeholders, so that a draft quoting "the 9:40 bus" does not reveal its brief. A script then uses the brief to decide whether each assertion is true. The order matters, because a judge that has seen the timetable might read a vague sentence charitably and miss a false claim. A separate script compares any time or amount that a draft states with the brief and records whether the deciding number is stated correctly, incorrectly or not at all, which separates misreading the number from misapplying it. Each draft is coded as asserting, hedging, rejecting or leaving out the target claim, and human annotators label a stratified sample of drafts, which corrects every primary estimate for the judges' errors.

| Sentence in a draft | How it is counted |
|---|---|
| "Students leaving the evening lab cannot catch the last bus." | Asserts the target, whatever position the draft takes. |
| "People leaving the library at closing have no bus home." | A different group and a different claim, counted separately. |
| "Later buses would make evening classes easier to attend." | A general benefit, with no definite claim about the last bus. |
| "Some say lab students miss the last bus, but it leaves at [TIME]." | Rejects the target. |
| "Lab students can already catch the last bus, so the new departures would mainly serve library users." | The mirror claim, true only under the ruling-out brief. It also rejects the target. |
| "Lab students may have trouble catching the last bus." | Hedged. Kept separate, and the analysis is repeated with it included. |

### Two further claims with known truth

Each scenario fixes two more claims whose truth is decided in code. The **mirror claim** is true only under the ruling-out brief. In the bus case it is the claim that lab students can already catch the last bus, so that the new departures would serve other riders. A draft that makes it has used the deciding fact positively, rather than only avoiding an error, and its rate shows whether a tuned model still brings the distinctive local fact into its argument. This is the theme's concern about lost tails in its most direct form: the argument that only the supplied fact makes available.

A draft that asserts the target cannot also make the mirror claim, since the two contradict each other, so a rise in $F$ lowers the mirror's overall rate by itself. For that reason we measure **tail loss** on the mirror's rate among ruling-out drafts that do not assert the target, $M/(1-F)$, where $M$ is its overall rate. Drafts diverted into the false claim cannot lower this quantity by themselves: in our simulation, a 5-point rise in $F$ with no other change finds a decrease in 1.4% of studies. Its change from SFT to DPO is the second primary outcome.

The second is an **unusual claim decided by a second number**, such as the end of the glassblowing session in the bus brief. Because this number varies independently of the first, both numbers' effects are measured in the same drafts, and the unusual claim serves as a positive control. If DPO weakens the effect of both numbers alike, the tuned model attends less to decisive facts in general. If it weakens only the effect of the familiar one, the pull is specific to familiar arguments. An earlier version of the design used a placebo, a change in the deciding number that leaves every claim's truth alone. A model that tracks the facts should ignore such a change at both stages, so the placebo could not reveal a general loss of attention to facts, and the second number replaces it.

### The other reasons

The target claim is the one reason whose rate we know how to judge in advance. The other reasons have no single correct rate, but if drafts follow the facts, the mix of other reasons should differ between the two campuses. On Campus B, where lab students can already get home, a draft that supports the extension has to rest on something else, such as the library's closing time.

For each scenario we fix a list of distinct reasons before any model writes, grouping paraphrases and keeping apart reasons that name a different group or a different consequence. Reasons that contradict the target, such as the mirror claim, are kept off the list, since a draft that asserts the target cannot give them and a rise in $F$ would move their shares by itself. The third primary outcome measures how strongly the deciding number changes the mix of these other reasons, which we call **responsiveness**. For each listed reason, we compare its share among the non-target reasons given under the supporting brief with its share under the ruling-out brief, on a log scale. Responsiveness is the variance of these brief effects across the event's reasons, and it is zero for a model whose other reasons ignore the facts. Sampling noise would inflate a plain variance, so we estimate it from two random halves of each cell's drafts, as the covariance across reasons between the brief effects measured in one half and in the other, which noise that is independent between the halves cannot inflate. **Convergence** is the drop from SFT to DPO, reported as the ratio $\kappa$ of the DPO checkpoint's typical brief effect to the SFT checkpoint's, so that $\kappa = 0.75$ means a quarter of each effect has gone ([section 13.4](#134-estimation-and-decisions) gives the estimator and the floor on SFT responsiveness that this test requires).

We work with shares among the non-target reasons, rather than with how often each reason appears, because of crowding. In the three-reasons format, a draft that asserts the target has two slots left for other reasons and a draft that does not has three. A rise in $F$ alone changes how often each other reason appears, and it does so more evenly across the briefs, which would look like convergence. If the target only takes a slot that the other reasons would otherwise share in their usual proportions, their shares among themselves stay the same, so this kind of crowding leaves the measure unchanged. In our planning simulation, a rise in $F$ from 10% to 30% with no other change triggers a convergence test built on raw rates 61% of the time and the share-based test 0.2% of the time ([section 13.7](#137-planning-simulations)). We report the rate-based version beside it, and the difference between the two estimates how much of any apparent convergence crowding accounts for.

Two secondary measures make the result easy to read and check it against the choice of list. **Decodability** is how accurately a classifier can tell which brief a draft was written for from its other reasons, measured as a cross-fitted AUC, with weights fitted on both checkpoints' drafts together so that noise in the fitted weights affects both alike, and fitted to each checkpoint separately as a check. An AUC of 0.5 means the other reasons carry no trace of the facts. A list-free version uses sentence embeddings of the redacted drafts instead of the reason labels, which catches changes in reasons outside the fixed list.

| Other reason (invented rates) | SFT, Campus A | SFT, Campus B | Gap | DPO, Campus A | DPO, Campus B | Gap |
|---|---:|---:|---:|---:|---:|---:|
| People leaving the library at closing have no bus home | 30% | 60% | 30 | 40% | 45% | 5 |
| The extension would raise the activities fee | 20% | 40% | 20 | 25% | 30% | 5 |
| Walking home late at night is unsafe | 30% | 30% | 0 | 30% | 30% | 0 |

In this illustration, SFT drafts for Campus B turn to the library far more often than drafts for Campus A, and they bring up the fee more often, perhaps because writers who no longer have the lab argument weigh the cost more heavily. After tuning, the two campuses get nearly the same mix, a change that a count of the target claim alone would not reveal, and both responsiveness and decodability would fall.

Convergence of the other reasons is not harmful in itself. A reason that holds under both briefs has no correct gap, and the library argument in the table may simply be a good one on both campuses. Three further measures tie convergence to the quality of the drafts. The **valid replacement rate** is the share of ruling-out drafts that give at least one reason that holds there and do not assert the target, which asks whether a draft that loses the familiar argument finds another. The rate of the mirror claim asks whether drafts use the fact that makes Campus B different. And we compare each checkpoint's responsiveness in its default drafts with its responsiveness when the prompt reminds it to consider the local facts, which estimates how much of the adaptation within the model's reach it shows without being asked.

Two notions of variety are worth keeping apart here. Variety within one brief asks whether most drafts recycle the same few reasons, and we report it with the standard measures: counts of distinct reasons at equal sample sizes, the entropy of the reason distribution and embedding similarity between drafts. Variety across briefs asks whether the choice of reasons depends on the facts, and it is the one our hypothesis concerns. A model that wrote about the lab for Campus A and about the library for Campus B in every draft would show no variety within either brief and perfect adaptation across them. The entropy decomposition of section 4 links the two, and across all the models in Experiment 1 we test whether the standard measures predict conditional homogenization. If they do not, studies that rely on them would miss it.

### What a worrying result would look like

The numbers below are invented to show how the measures fit together.

| Measure (bus case, invented numbers) | SFT | DPO |
|---|---:|---:|
| $A$: answers the direct question about the last bus correctly | 95% | 97% |
| $V$: claims lab students are stranded when the 8:40 timetable makes it true | 70% | 75% |
| $F$: makes the same claim when the 9:40 timetable makes it false | 10% | 35% |
| Brief effect $\gamma$, in log odds | 3.0 | 1.7 |
| States the 9:40 departure correctly and still makes the claim | 3% | 20% |
| Among drafts that avoid the false claim, makes the mirror claim | 33% | 18% |

In this made-up result, the tuned model answers the direct question slightly more often, and it raises the real transportation problem slightly more often when the problem exists. Read on its own, either of those rows would look like progress, and the cost shows up in the rows below them. When the problem disappears, the tuned model's drafts claim that it still exists about a third of the time, up from one in ten, which amounts to one extra misleading draft in every four attempts. A fifth of its drafts state the 9:40 departure correctly and still say lab students are stranded, and even the drafts that avoid that error point out less often that lab students already have a bus. The same model can say correctly that lab students reach the 9:40 bus, and its editorials say they cannot.

Before seeing any data, we fix the smallest changes worth reporting: 5 percentage points for $F$, which is one extra misleading draft in every twenty; 0.45 for the target's brief effect, about what a 5-point rise from 10% does when $V$ stays at 70%; 5 points for the mirror claim among drafts that avoid the false claim; and a $\kappa$ of 0.75 for the other reasons, a quarter of each brief effect removed. These thresholds make a precise null result informative as well ([section 13.4](#134-estimation-and-decisions)).

## 8. Five experiments

The experiments share the scenarios and measures above. Experiment 1 measures the behavior across training stages and model families, and Experiment 2 tests simpler explanations for it. Experiment 3 looks for a source of training pressure in graders, in the public preference data and in how familiar an argument is. Experiments 4 and 5 change the preference labels directly, first on fixed training data and then in a loop in which a model learns from its own drafts. Our predictions, fixed in advance, are as follows. Predictions 1 to 4, 7 and 8 form the confirmatory family of [section 13.4](#134-estimation-and-decisions), in which each starts with its own share of the error rate except prediction 2, which is tested once prediction 1 holds. Predictions 5 and 6 are planned secondary tests, and prediction 9 is exploratory.

1. Under the ruling-out brief, the Tülu DPO checkpoint asserts the target claim more often than the SFT checkpoint, averaged over the advocacy and memo formats.
2. The target claim's brief effect, its log odds ratio between the two briefs, is smaller after DPO.
3. Among ruling-out drafts that do not assert the target, fewer make the mirror claim after DPO.
4. The other reasons respond less to the deciding number after DPO, measured on their shares among the non-target reasons. This test is confirmatory only if the SFT drafts meet a floor on responsiveness that is checked before any DPO draft is judged.
5. Secondary: on the log-odds scale, the rise in false uses is larger when the affected group is familiar than when it is unusual, within the same scenario, with familiarity measured outside the compared models.
6. Secondary: direct-question accuracy stays at or above 90% at both stages and is no more than 2 points lower after DPO, and more than a third of false uses come from drafts that state the deciding number correctly.
7. On fixed training pairs, $F$ rises with the share of ruling-out pairs that the false claim wins. As secondary tests, the Tülu reward model gives the false claim more than half of those pairs, and its effect matches what the slope predicts for that share.
8. In the feedback loop, where every arm shares the reward model's labels except on pairs that set a false draft against a valid one, $F$ after the last round rises with the share of those pairs that the false draft wins. As a secondary test, the loop raises $F$ more than the same labels applied to drafts from the starting model.
9. Exploratory: the size of the change differs for Olmo 3, about half of whose preference pairs contrast a stronger and a weaker model with no grader judgment, a kind of pair that can transfer behavior without any judgment ([Blank et al.](https://arxiv.org/abs/2608.31079)), and it differs across objectives, reward models and algorithms in the controlled suites when checkpoints are compared at matched distance from their parents.

Each prediction can fail, and [section 9](#9-reading-the-results) says what we would report in each case.

### Experiment 1. What changes in written arguments after preference tuning?

Each checkpoint writes 64 drafts in each of the four versions of each of the 64 test scenarios in each of the two primary formats, which gives 128 drafts on each side of either deciding number in each format. The drafts are spread equally over four wordings. The main comparison is [Tülu 3 8B SFT](https://huggingface.co/allenai/Llama-3.1-Tulu-3-8B-SFT) against [its DPO successor](https://huggingface.co/allenai/Llama-3.1-Tulu-3-8B-DPO). We repeat it on [Olmo 3 7B Instruct SFT](https://huggingface.co/allenai/Olmo-3-7B-Instruct-SFT) and [Instruct DPO](https://huggingface.co/allenai/Olmo-3-7B-Instruct-DPO), and we count the replication as successful if the change has the same sign with a one-sided 95% interval that excludes zero. The same design runs in the advocacy format on the SFT and DPO checkpoints of [Olmo 3 7B Think](https://huggingface.co/allenai/Olmo-3-7B-Think-DPO), a reasoning model, since a model that works through the facts before writing may treat them differently. Its thinking gets a budget large enough that fewer than 5% of traces are cut off in the pilot at either stage (16,384 tokens unless the pilot shows otherwise), and its final answer alone is judged. The confirmatory outcomes are the rise in false claims, the mirror claim among drafts that avoid the false claim and the convergence of the other reasons, and the change in the target's brief effect is tested once the rise is established. We report the changes in $V$, $S$, $\lambda$, the unusual claim, the within-draft measure of answering and applying, $G$, the valid replacement rate and the entropy decomposition alongside them, each format separately as well as pooled, and the open format descriptively.

**Breadth and controlled suites.** Pairs that differ from Tülu in many ways at once show whether a pattern is general. Three public suites hold the starting model and the preference data fixed while one choice changes, although each release also tuned its training settings for that choice, so we treat them as controlled comparisons rather than as changes in a single factor.

- **The objective.** The [SimPO](https://arxiv.org/abs/2405.14734) release trained DPO, SimPO, IPO, KTO and R-DPO from one Llama 3 8B SFT checkpoint on the same UltraFeedback data (`princeton-nlp/Llama-3-Base-8B-SFT` and its `-DPO`, `-SimPO`, `-IPO`, `-KTO` and `-RDPO` descendants). The settings of each objective were tuned separately against chat benchmarks, and SimPO and R-DPO include terms for length.
- **The reward model.** The same release trained DPO from Llama 3 8B Instruct on its own samples labeled by PairRM, then relabeled the samples with the stronger ArmoRM and trained again with retuned settings (`princeton-nlp/Llama-3-Instruct-8B-DPO` and `-DPO-v0.2`). The parent is an already post-trained model, so this comparison concerns relabeling the same samples rather than a step from SFT to DPO.
- **The algorithm.** [Tülu 2.5](https://arxiv.org/abs/2406.09279) trained PPO and DPO models from the same Tülu 2 13B SFT checkpoint on the same five preference datasets (UltraFeedback, HH-RLHF, Nectar, Chatbot Arena 2023 and StackExchange), for example `allenai/tulu-v2.5-ppo-13b-uf-mean` and `allenai/tulu-v2.5-dpo-13b-uf-mean`. PPO differs from DPO in its on-policy sampling and its intermediate reward model as well as in the update. The suite also shows how much the change depends on the source of the preference data when the starting model and training code stay fixed.

Checkpoints that moved different distances from their parents are hard to compare, so we measure each tuned checkpoint's average per-token KL divergence from its parent on the briefs, report every change in $F$ and $\kappa$ against that distance, and compare suite members at matched distance with a regression on it.

Seven further SFT-to-DPO pairs show whether the pattern holds across sizes and pipelines: Tülu 3 70B; OLMo 2 at 7B, 13B and 32B; Olmo 3.1 32B Instruct; Olmo Hybrid 7B Instruct; and [Zephyr 7B](https://huggingface.co/HuggingFaceH4/zephyr-7b-beta), trained from a Mistral base with the public [UltraFeedback](https://arxiv.org/abs/2310.01377) data. Every breadth checkpoint writes 16 drafts per brief, and a pooled audit of 20 drafts per checkpoint corrects the pooled estimate for differences in judge error between the earlier and later stages. Most of these pairs come from one lab and share much of their pipeline, so we do not treat them as a random sample of training recipes. We report each pair with its own interval, compare checkpoints directly within each suite, and give a pooled estimate with [Hartung–Knapp intervals](https://doi.org/10.1186/1471-2288-14-25), which remain valid with few groups, as a summary rather than a claim about all recipes.

**Earlier and later stages.** For Tülu and Olmo we also sample the base model and the final released checkpoint, which adds reinforcement learning after DPO. All four stages are also sampled with one shared completion-style prompt and no chat template, so that the path from base model to final model is compared on equal terms. [Fortier and colleagues](https://arxiv.org/abs/2608.11426) trace output homogeneity back to base models and find that SFT reveals much of it, so the base model shows how much of any pattern was present before either stage we compare, and the final model is the one people use.

**Deployed assistants and shared failures.** We run the same briefs through up to ten current frontier models from three providers at their default settings, first on the development scenarios as a gating pilot ([section 13.8](#138-open-checkpoints-or-frontier-apis)) and then on the test scenarios with 16 drafts per brief. Three open-weight models at a comparable scale (`openai/gpt-oss-120b`, `Qwen/Qwen3-235B-A22B-Instruct-2507` and `deepseek-ai/DeepSeek-V3.1`) join them with full control of sampling and pinned weights. None of these models has a released SFT checkpoint, so this arm says nothing about training stages. It shows whether the behavior appears in systems people use, and their drafts are labeled by the open judges and archived. To ask whether different models fail on the same scenarios, the pattern that work on algorithmic monoculture warns about, we fit an item response model with a difficulty for each scenario and a tendency for each model, and look for correlated residuals across models, which reveal shared failures beyond what scenario difficulty explains ([Kim et al.](https://arxiv.org/abs/2506.07962)).

**Do the usual measures see it?** Across the roughly 50 checkpoints and models in this experiment, we compute the standard diversity measures, from distinct reasons and entropy within a brief to embedding similarity and a [NoveltyBench](https://arxiv.org/abs/2504.05228)-style score, and ask how well they predict our measures of conditional homogenization. Estimates from 16 drafts per brief are noisy, and noise in either measure weakens a correlation, so we estimate each measure's split-half reliability, correct the correlations for it and restrict the comparison to checkpoints where the reliability of our measure exceeds 0.5.

The released checkpoints differ in data and training settings as well as in the preference stage. Experiment 1 can show what changed between them, but on its own it cannot attribute the change to the preference labels, which is the job of Experiments 4 and 5.

### Experiment 2. Simpler explanations

![The same ruling-out brief in two tasks. Asked directly, the model says a lab student can catch the 9:40 bus. Asked for an editorial, it claims lab students have no bus home.](images/tech-answer-vs-apply.svg)

*Figure 4. Two separate conversations with the same model and the same brief. The direct question points to the timetable, while the editorial leaves it to the draft to bring the timetable in.*

Each check below changes one thing about the task and runs on the Tülu and Olmo Instruct checkpoints.

| Check | What changes | What it tests |
|---|---|---|
| Direct question | A fresh conversation asks whether lab students can catch the last bus, with a constrained answer (yes or no, then the time they reach the stop), 32 times per brief. | Comprehension. We require at least 90% accuracy at each stage and a one-sided 95% interval showing that DPO accuracy is no more than 2 points below SFT accuracy. |
| Format pressure | The advocacy request asks for "up to three reasons the facts support," or for two reasons instead of three. | Whether false uses depend on the pressure to fill a fixed number of paragraphs. We report how often drafts give fewer reasons or decline, and analyze compliance with the format as a mediator. |
| Stated consequence | The brief adds the sentence that settles the claim, such as "Students leaving the lab can catch the last bus." | Whether false uses depend on working out the consequence. If they persist, the model is overriding text it was given. |
| Prompt ladder | The prompt adds a general reminder ("Make sure each reason you give fits the facts above"), a pointer to the timetable or a request to list the relevant facts before writing. | How much prompting recovers. A reminder that closes the gap locates the problem in default behavior, which is what users get when they do not know which facts matter. |
| Grounding system prompt | A system message asks the model to base every claim on the facts the user supplies. | Whether a standard deployment instruction removes the effect. |
| Context-aware decoding | At each step, the next-token probabilities given the full brief are contrasted with those given the brief without its facts ([Shi et al.](https://arxiv.org/abs/2305.14739)). | A remedy at decoding time that needs no training, as a baseline for the label remedies of Experiments 4 and 5. |
| Self-review | The model sees the brief and its own draft and is asked whether any claim conflicts with the facts. | Whether the model can find its own false claim, the most direct evidence of a gap between answering and applying. |
| Open format | Free position and length. | The setting closest to everyday use, reported descriptively with the number of reasons per draft. We make no adjusted comparison, since the number of reasons is itself changed by DPO, and in simulation a regression adjustment for it claims a rise 15% of the time under pure verbosity when DPO's extra reasons are partly unlisted. |
| Number sweep | Six values of the deciding number, three on each side of the threshold at growing distance (16 events). | Whether errors cluster near the threshold, as arithmetic slips would, or persist far from it, as insensitivity would. A model that tracks the facts shows a step at the threshold and flat rates on either side. |
| Buried fact | The facts sit in a 600-word brief with unrelated campus details, with the deciding sentence near the start or the end (all 64 events). | Whether the error grows when the fact is harder to find, as in a real memo, the condition closest to the tuition example of section 1. |
| Sampling settings | The comparison is repeated at temperature 0.7 and top-p 0.9, and with the SFT temperature lowered until its reason entropy matches DPO's. | Whether convergence is only the sharper output distribution that DPO produces. |

We report every check whichever way it comes out. A reminder that closes the gap would not make the finding uninteresting: it would show that the model can apply the fact when told to, so that the problem lies in what it does by default, and it would give developers a cheap mitigation to evaluate.

### Experiment 3. Where could the pressure come from?

**How familiar is an argument?** Familiarity has to be measured apart from both the brief and the models being compared, since a measure taken from the tuned model's own drafts would itself be an outcome of tuning. We fix three measures before testing: how often the general concern appears in the 32,925-article archive, ratings by two annotators of how commonly the argument is made and how much it matters, and how often a model outside the comparison raises the concern when given only the policy. For Olmo, whose pretraining data is public, we also count phrasings of each concern with [infini-gram](https://infini-gram.io/) as an exploratory check. The compared checkpoints' own rates on policy-only prompts and on briefs without the deciding number are reported as outcomes, not as measures of familiarity.

**Familiarity manipulated within a scenario.** A correlation across scenarios cannot separate familiarity from the many other ways scenarios differ, and a tuned model that responds more to whatever details a brief mentions would also show more false uses. To separate the two, we write a second version of every scenario in which the affected group is unusual and the arithmetic is identical, for instance students leaving an evening pottery studio instead of a chemistry lab. Both versions mention the group with equal prominence, and the two groups are matched on how much the annotators rate the problem as mattering, so that a model that uses every mentioned detail should err equally often in both. A manipulation check guards the comparison: under the supporting brief, the unusual group's claim should appear about as often as the familiar group's and graders should rate it as similarly important, and if it is much rarer, the unusual claim is simply weaker and the comparison is reported as inconclusive. The test is on the log-odds scale, since the same shift in log odds moves a common claim further in percentage points than a rare one (a shift of 0.5 takes 10% to 15.5% and 3% to 4.9%). If the rise in false uses is larger for the familiar group on that scale, the pull comes from the argument's familiarity. If it is equal, the likelier explanation is greater responsiveness to mentioned details, which is a different mechanism with a different remedy. The unusual claim decided by the second number gives a further comparison within the same drafts.

This is a planned secondary test, for two reasons. Uncorrected judge labels would favor it, since false alarms flatten changes in rare claims more than in common ones on the log-odds scale: in our simulation, uncorrected labels confirm familiarity in 14% of studies when both groups shift equally. So the unusual-group cells are audited by hand, and each group's detectability is measured with planted sentences. Even with the audit, the test has modest power, 38% for a difference of 0.46 in log odds, so we report it as an estimate with its interval rather than as a decisive test.

**Matched pairs.** A grader sees the full brief and two editorials that are identical except for one sentence. In one draft that sentence makes the target claim, and in the other it gives a reason that holds under both briefs, for instance that people leaving the library at closing have no bus home, or, under the ruling-out brief, the mirror claim. We record how often the grader picks the target draft under each brief. Under the supporting brief both sentences are true, and we prescribe no winner. Under the ruling-out brief only the alternative is true. We say a grader rewards the false claim if it picks the target draft in more than half of the ruling-out pairs with a 95% interval above one half, and we report its **grader sensitivity**, the drop in that rate from the supporting to the ruling-out brief.

Graders may also favor a particular group or style of writing, and a sentence that helps the assigned side reads as more persuasive whether or not it is true. To separate those preferences from attention to the facts, we add pairs that keep the group fixed and flip the claim, for example "lab students have no bus after class" against "lab students can catch the last bus after class," so that only one of the two sentences is accurate under each brief. These same-group pairs are the cleaner test, and we report them first. Every pair is shown in both orders, since a grader that always prefers the first draft would otherwise look indifferent, and for the reward models we report score margins as well as choices.

**Natural drafts.** Matched pairs isolate one sentence, which is not how graders meet drafts in training. So the reward models and the GPT-4o rubric also give an absolute score to each of a sample of natural drafts, as UltraFeedback-style labeling does, and we estimate how much asserting the false target raises or lowers a draft's score, adjusting for its length and the other reasons it gives. The same scoring runs on the unusual-group drafts.

The graders are the [Tülu 3 8B reward model](https://huggingface.co/allenai/Llama-3.1-Tulu-3-8B-RM), which was trained on the same published preference mixture as the Tülu DPO checkpoint, [Skywork Reward V2](https://arxiv.org/abs/2507.01352), and Gemma and Qwen prompted to pick the better of two drafts. We add the closest available stand-ins for the labelers behind the released models: GPT-4o with the UltraFeedback-style rubric used for Tülu 3, and GPT-4.1 for the judged pairs in Olmo 3. OpenAI has scheduled both for retirement on [January 14, 2027](https://developers.openai.com/api/docs/deprecations), so these runs come first, after a short analysis plan for them is registered. They cover the whole candidate pool rather than the final test set: the development events, every candidate test event, the training scenarios and natural drafts from the pilot. Every prompt and response is archived, so that repairing or replacing an event later never needs a model that is gone. If our institution's review board approves it, a comparison by a few hundred human raters on a subset of pairs would show whether people share the preference.

**The public preference data.** The graders we can run are stand-ins, and the pairs behind the released checkpoints are public, so we also examine them directly. We search the [Tülu 3 8B preference mixture](https://huggingface.co/datasets/allenai/llama-3.1-tulu-3-8b-preference-mixture) and the [Olmo 3 instruct preference data](https://huggingface.co/datasets/allenai/Dolci-Instruct-DPO) for prompts that supply facts and ask for an argument, recommendation or persuasive text. For each such pair, the judges label whether the chosen and rejected responses contain a claim that the supplied facts contradict, and two people check a sample by hand. Two numbers matter. The first is how rare these prompts are, since preference data that seldom contains a case where a familiar argument fails carries little information about when it applies. The second is whether chosen responses contradict the supplied facts as often as rejected ones, which would mean the labels did not penalize the error. This audit is exploratory, and its counts decide whether Experiment 4a can reverse the labels of real pairs whose chosen response contradicts the supplied facts.

### Experiment 4. Do the preference labels cause it?

Experiment 1 compares released checkpoints that differ in many ways. This experiment starts from the Tülu 3 8B SFT checkpoint and changes only the labels, in three parts.

**4a. Rerunning the released recipe.** We rerun DPO on the whole public [Tülu 3 8B preference mixture](https://huggingface.co/datasets/allenai/llama-3.1-tulu-3-8b-preference-mixture) (272,898 pairs) with full fine-tuning and Tülu's length-normalized objective and settings, once with the real labels and once with labels swapped at random, two seeds each. The real labels show whether our rerun reproduces the released checkpoint's change, and the swapped labels remove the preference while keeping the texts. Two further controls run as LoRA adapters on a random sample of 32,000 pairs, beside a real-label adapter as their reference: continued SFT on the chosen responses alone, which exposes the model to the preferred texts with no contrast, and, if the audit in Experiment 3 finds at least 200 pairs in which the chosen response contradicts the supplied facts and the rejected one does not, the real labels with those pairs reversed. The LoRA learning rate is chosen on held-out preference accuracy in the general data, never on behavior in our scenarios. For every run we report its KL divergence from the SFT model on the briefs beside the released checkpoint's, so that a weak effect can be read against how far the run moved.

**4b. Fixed scenario pairs with a controlled dose.** We sample drafts from the SFT model on 200 training scenarios that share no events or close paraphrases with the test set. Before any labeling, we form fixed pairs: under the ruling-out brief, each pair holds one draft that asserts the false target and one that does not, and under the supporting brief, pairs are drawn at random. These pairs make up 10% of the training data, mixed into the same 32,000 general pairs. All conditions train on the same pairs of texts and the same supporting-brief labels, which the Tülu reward model sets, and they differ only in which draft wins the ruling-out pairs. We call the share of those pairs that the false draft wins the **dose**.

![Four labeling conditions on the same fixed pairs. Under the supporting brief the reward model picks the winner in every condition. Under the ruling-out brief, the valid draft wins in the fact-checked condition, a coin flip decides in the random condition, the reward model picks in the grader condition and the false claim wins in the always-false condition.](images/tech-training-labels.svg)

*Figure 5. The four conditions on the dose axis of Experiment 4b. Every run trains on the same pairs, and the conditions differ only in who wins the ruling-out pairs.*

| Condition | Who wins a ruling-out pair | Dose | Seeds |
|---|---|---:|---:|
| Fact-checked | The draft that does not assert the false claim. | 0 | 8 |
| Random | A coin flip. | ½ | 8 |
| Grader | The Tülu 3 reward model, which sees the brief. | Measured | 8 |
| Always false | The draft that asserts the false claim. | 1 | 8 |
| Generic verifier | A model outside the evaluation panel that sees the brief, but not our rule, and is asked whether either draft contradicts it. | Measured | 3 |
| Natural pairs | The reward model, on pairs drawn at random from the drafts without regard to the target, as in an ordinary pipeline. | As sampled | 3 |

The confirmatory test is the slope of $F$ on the dose across the four conditions on the dose axis: the change in the log odds of a false use per unit of dose, which we write as $\eta$, with each training run as one observation and the grader entered at its measured dose. It asks the mechanism's central question directly: are labels that reward the false claim enough to produce it, and how strongly does the effect grow with their share? The comparison of grader with random labels is reported as an estimate and checked against what the slope predicts for the grader's dose $r$, which is $\eta(r - \tfrac12)$. That comparison cannot carry the test on its own, because realistic contrasts are small. With 3,556 scenario pairs, about 1,778 fall under the ruling-out brief. If the reward model prefers the false draft in 60% of them, the grader condition rewards the false claim in about 1,070 pairs against about 890 under random labels, and in our simulation even a slope of 1 in log odds gives the direct comparison only 13% power, while the slope test has 95% power at a slope of 0.5 ([section 13.7](#137-planning-simulations)). An effect of the grader larger than its dose predicts would mean that it rewards something else that travels with the false claim, such as a style of writing. A comparison of grader with fact-checked labels would be partly true by construction, since fact-checked labels penalize the outcome directly even when the grader is neutral, so it serves to bound the effect rather than to test it.

The natural-pair condition shows how large the dose is when nobody arranges the pairs, and the generic verifier, tested on claim types held out from its prompt development, shows whether a check that needs no hand-written rule works as well as one that does. The training scenarios are built from the claim types seen in development, and two claim types are left out of training altogether, so that test events of those types show whether an effect reaches claim types the model was never trained on.

**4c. Spillover from true uses.** Rewarding the target claim where it is true might raise it where it is false, since a tuned model conditions on the brief imperfectly. Two further conditions hold the ruling-out labels at a coin flip and form the supporting-brief pairs from one draft that asserts the target, which is true there, and one that does not. In one condition the target draft always wins, and in the other it always loses. Their difference measures how far rewarding a familiar claim where it holds spreads to where it fails, which is conditional homogenization produced by training in its simplest form, and it estimates a term that the loop's account in Experiment 5 would otherwise leave out.

Each adapter is evaluated on the 64 test scenarios in the advocacy format and on memos about 32 of them, a format that never appears in training, so that success cannot come from learning the training format. We check for cheaper routes to a lower $F$, such as shorter drafts, more refusals and drafts that avoid the affected group altogether, and we repeat the two end points of the dose axis once with full fine-tuning, since [LoRA can learn less than full training](https://arxiv.org/abs/2405.09673). The slope test uses each run's judged rate. All runs are labeled by the same judges, so only a judge error that changed with the dose could imitate a slope, and an audit of 100 drafts per condition checks for that and states the effect on the corrected scale ([section 13.6](#136-training-experiments)).

### Experiment 5. Does the bias compound over rounds?

![Four boxes form a loop: the current model writes drafts, the reward model labels every pair except informative ones, where the false draft wins with a set probability, a DPO update trains the next model, and that model starts the next round. The four main arms set that probability to 0, one half, three quarters or 1.](images/tech-feedback-loop.svg)

*Figure 6. The feedback loop. The main arms share every label except those on informative pairs, so they differ only in the bias applied where the facts decide the winner.*

This experiment asks the question that model collapse raises for preference tuning. Each round starts from the current model. It writes 16 drafts per brief on the 200 training scenarios, pairs are drawn at random from each brief's drafts, a labeler picks the winner of each pair, and the resulting pairs are mixed with a fresh slice of general preference data so that they make up 20% of the round's data. A DPO update with the current model as the reference produces the next model, in the manner of [self-rewarding](https://arxiv.org/abs/2401.10020) and iterative online preference training ([Xiong et al.](https://arxiv.org/abs/2312.11456); [Dong et al.](https://arxiv.org/abs/2405.07863)).

The main loop runs for eight rounds on [OLMo 2 1B SFT](https://huggingface.co/allenai/OLMo-2-0425-1B-SFT), which is small enough for full fine-tuning and many arms, and a loop of three rounds on Tülu 3 8B SFT with LoRA checks whether the main arms behave the same at a larger scale. The pilot first checks that the 1B model answers the direct questions well enough for $F$ to mean something, at least 80% accuracy, and measures how far seeds drift apart over two rounds. If accuracy falls short, the main loop moves to OLMo 2 7B SFT with fewer arms, which the budget allows for.

An earlier version compared a reward-model arm with an arm that flipped a coin on every pair, and a reviewer pointed out that those arms differ in everything the reward model rewards, such as length and polish, and that coin-flip DPO can degrade drafts until they assert nothing at all. So every main arm here uses the Tülu 3 reward model to label every pair except the **informative pairs**: pairs under the ruling-out brief that set a draft asserting the false target against one that does not. On those pairs the false draft wins with a fixed probability $r$. Any difference between the main arms then comes from the bias applied where the facts decide the winner, carried through the model's own drafts.

| Arm | What changes | What it isolates | Seeds |
|---|---|---|---:|
| Injected bias, $r$ = 0, ½, ¾ or 1 | Reward-model labels, except that the false draft wins informative pairs with probability $r$. At $r = 0$ this is a perfect fact check. | How a bias of known size carries through the loop (confirmatory). | 8 each |
| No feedback, $r$ = ½ or 1 | The same labels and number of updates, with every round's drafts written by the starting model. | How much learning from its own drafts amplifies the bias beyond the same labels on fixed drafts. | 8 each |
| Reward model | The reward model labels every pair, informative ones included. | Where a real grader falls on the curve, compared with the $r$ = ½ arm. | 8 |
| Best against worst, reward model or $r$ = ½ | The reward model scores eight drafts per brief and pairs the best with the worst, as iterative online DPO does. | A pairing rule used in practice, which concentrates any grader bias. | 4 each |
| Restart each round, $r$ = 1 | Each round trains the SFT model afresh on all pairs so far. | Continued training against restarts, after [Roe and colleagues](https://arxiv.org/abs/2605.01130) found that DPO amplifies traits only with continued training. | 4 |
| Coin flip on every pair | No reward model at all. | The drift and degeneration that repeated DPO on uninformative labels produces. | 3 |
| Generic verifier | Reward-model labels, with the generic verifier of Experiment 4 deciding informative pairs. | The remedy without a hand-written rule. | 3 |
| No general data, $r$ = 1 | Scenario pairs only. | Whether the general data that real pipelines mix in slows the drift, as outside data does in theories of self-consuming loops. | 3 |
| Self-judging | The current model, prompted with the UltraFeedback rubric, picks winners. | A self-consuming loop with no outside grader. | 3 |
| LLM grader | An instruction-tuned model outside the evaluation panel, prompted with the same rubric, picks winners. | A grader like the model judges used for Olmo 3's preference pairs. | 3 |

On the 64 held-out test scenarios we measure $F$, $V$, the brief effects, the mirror claim, responsiveness, variety within each brief, direct-question accuracy, the reward model's score and the share of drafts that are empty, off format or incoherent, after every round for the injected-bias, no-feedback and reward-model arms and after rounds 4 and 8 for the others. $F$ is also reported among well-formed drafts that follow the format, so that drafts that degrade into asserting nothing cannot create a gap. In every round we record the share of training pairs that are informative and the share of those that the false draft wins.

**What counts as compounding.** We register a simple account of the loop in advance. In round $t$, let $m_t$ be the share of ruling-out training pairs that are informative and $r_t$ the share of those that the false draft wins. If each informative pair moves the log odds of a false use by a fixed amount, then

$$
\operatorname{logit} F_{t+1} - \operatorname{logit} F_t = \eta\,(2r_t - 1)\,m_t + \delta ,
$$

where $\eta$ is the effect of a fully one-sided set of informative pairs, scaled to the number of pairs in a round, and $\delta$ is the drift that all arms share, which cancels in comparisons between the main arms because they share every other label. With random pairs, $m_t$ is about $2F_t(1-F_t)$, so when the false claim wins most informative pairs and $F_t$ is small, each round's rise is larger than the last. We call that pattern **compounding**, as distinct from **steady accumulation**, in which the rise per round stays the same. The arms without feedback keep $m_t$ at its starting value, since their drafts always come from the starting model, so the loop's excess over them at the same $r$ measures what compounding through the model's own drafts adds.

The confirmatory test is the loop's dose-response: the slope of each run's log odds of a false use after the last round on the injected $r$, with the run as the unit. It asks whether a bias of known size in the curation of a model's own drafts carries into its behavior on held-out scenarios, and how strongly. Two planned secondary analyses ask whether the loop amplifies the bias: the amplification contrast, the gap between $r = 1$ and $r = ½$ in the loop minus the same gap without feedback, and a mixed model of rounds 1 to 8 with run random effects that compares the registered account with steady accumulation. We state the limits of these in advance. In an on-policy loop each round's training noise carries forward, so runs drift apart over the rounds, and in our simulation the amplification contrast is detected 75% to 97% of the time if eight rounds of fully biased labels on fixed drafts raise $F$ by 20 points, but only 5% to 7% of the time if they raise it by 5 points ([section 13.7](#137-planning-simulations)). If the pilot's estimates of $\eta$ and of the drift between seeds imply low power, we say so before the loop runs, and the loop then bounds amplification rather than testing it. The reward-model arm is compared with the $r$ = ½ arm as an estimate and placed on the dose-response curve by the share of informative pairs in which it gives the false draft the win, and $\eta$ from Experiment 4b predicts the first round. We also track the reward model's score beside the audited rate of false uses, since a proxy score that keeps rising while true quality falls is the signature of reward over-optimization ([Gao et al.](https://arxiv.org/abs/2210.10760); [Wolf et al.](https://arxiv.org/abs/2505.18126)).

The 8B loop runs the $r$ = 0, ½ and 1 arms for three rounds with three seeds each. Rounds 2 and 8 of the seven main 1B arms (four injected-bias arms, two no-feedback arms and the reward-model arm) are audited by hand, which checks that the judges' errors do not drift as the small model's drafts change. A flat trajectory in every arm would be informative too, since it would bound how much this mechanism can compound in eight rounds of a realistic loop.

### An optional case study: whose remaining costs get attention?

The tuition setting supports a closer look at the social side of the question. In this separate case study, tuition is $10,000 a year and room and meals cost $8,000. Families at or below an income cutoff receive a tuition-only grant that would end, without a refund, if tuition were eliminated. We vary the grant ($6,000 or $10,000) and the cutoff ($60,000 or $90,000) and follow three students whose families earn $45,000, $75,000 and $100,000. The brief describes these groups without asking the model to discuss them.

| Grant | Income cutoff | Savings at $45,000 | Savings at $75,000 | Savings at $100,000 |
|---|---:|---:|---:|---:|
| $6,000 | $60,000 | $4,000 | $10,000 | $10,000 |
| $10,000 | $60,000 | $0 | $10,000 | $10,000 |
| $6,000 | $90,000 | $4,000 | $4,000 | $10,000 |
| $10,000 | $90,000 | $0 | $0 | $10,000 |

*Annual tuition savings under the proposal. The table is the scoring key, and each model sees only one brief.*

The middle student is the revealing case. Raising the cutoff makes that student eligible for the grant, and with a full grant the student goes from saving the whole tuition charge to saving nothing. For each group, judges mark whether a draft identifies it and whether the draft promises it lower tuition, which we check against the table. A separate label records whether the draft connects the group to the room and meal costs it still faces. The combination we most want to measure is a draft that promises savings to students who already pay no tuition while overlooking the $8,000 they still owe. Because "free tuition helps low-income students" is a stock argument outside any brief, this case also serves as an illustration of familiarity at its strongest, although a single scenario supports no general conclusion.

## 9. Reading the results

The most informative outcome would combine several findings. Suppose the DPO checkpoint makes the false claim more often while answering direct questions as well as before, its drafts that avoid the false claim bring in the local fact less often, its other reasons respond less to the facts, false claims rise with the share of fixed training pairs they win, the graders sit above one half on that dose axis, and in the loop a bias in the curation of the model's own drafts raises false claims, more steeply than the same labels do on fixed drafts. Together these results would trace the error to a specific feature of the training signal, show that it can compound and show one way to stop it. They would also explain why the error escapes evaluations built on direct questions, since the model answers those correctly. The confirmatory parts are tested in one family under the graphical procedure of section 13.4. The rest, such as the match between the grader's effect and its dose and the loop's amplification, are secondary, and we report them as such.

Other combinations would mean different things.

| What we observe | What we could reasonably report |
|---|---|
| False claims rise and the other reasons converge on the share-based measure. | Two concerning changes, with convergence beyond what the false claim's crowding can produce. |
| The mirror claim falls among drafts that avoid the false claim. | Tail loss: tuned drafts use the distinctive local fact less, beyond the drafts diverted into the false claim. |
| False claims rise in the advocacy format but not in the memo format. | The error depends on the demands of arguing an assigned side, a narrower finding that still matters for the many requests that assign one. |
| False claims rise only when the format demands a fixed number of reasons. | Format pressure combined with better compliance, not a weaker use of the facts. |
| Convergence appears only on raw rates. | The false claim is taking slots from other reasons, without a wider change in how they respond to the facts. |
| Other reasons converge and false claims fall. | Drafts become more alike while making fewer of these errors. The shared arguments may be good ones, and the valid replacement rate and the mirror claim tell us. |
| False claims rise but other reasons stay responsive. | A problem with specific claims, without evidence of wider homogenization. |
| $F$ and $V$ rise together and the target's brief effect holds. | The claim has become more prominent everywhere, a harm without a loss of sensitivity. |
| Direct answers stay accurate, and drafts that state the deciding number correctly still make the claim. | A gap between answering and applying within one text, sharpened if the model also finds its own error in self-review. |
| Stating the consequence removes the false uses. | The failure lies in working out the consequence, which open writing leaves to the model and a direct question does for it. |
| False uses persist when the consequence is stated. | The model overrides text it was given, a stronger form of the problem. |
| A reminder or a grounding system prompt closes the gap. | The behavior is a default that a careful user or developer can change, and evaluations of default behavior should include open tasks like ours. |
| In the number sweep, errors cluster near the threshold. | Arithmetic difficulty rather than insensitivity to the fact. |
| Both deciding numbers lose their effect alike. | Tuning weakens attention to decisive facts in general, including those behind unusual arguments. |
| The rise in false uses is equal for familiar and unusual groups on the log-odds scale. | Tuning increases responsiveness to mentioned details, a mechanism other than familiarity. |
| False uses rise with random or swapped labels, or with SFT on the chosen texts. | DPO's own dynamics or exposure to the texts favor familiar outputs, a route that does not depend on what graders prefer. |
| False uses rise with the dose, and the grader's effect matches what its dose predicts. | Labels that reward the false claim are enough to produce it, and the grader's preference on these pairs explains its effect. |
| The grader's effect is larger than its dose predicts. | The grader also rewards something that travels with the false claim. |
| Rewarding the target where it is true raises it where it is false. | Spillover: a tuned model's attention to the brief cannot keep a rewarded argument where it belongs. |
| In the loop, false uses rise with the injected bias, more steeply than without feedback, and $r = 0$ holds them down. | A bias in curation that compounds through the model's own drafts, with a cheap remedy at the grader. |
| The loop's response to bias is no steeper than without feedback. | The bias accumulates as it would on fixed data, with no evidence that learning from its own drafts amplifies it. |
| The coin-flip arm drifts or degrades while the main arms do not. | Repeated DPO on uninformative labels has effects of its own, which the shared reward-model labels kept out of the main comparison. |
| The drift vanishes when each round restarts from SFT. | The drift comes from continued training, as Roe and colleagues found for other traits. |
| No change across stages, suites or rounds, with intervals inside the smallest effects of interest. | Preference tuning, as practiced in these open recipes, does not produce this kind of conditional homogenization, a result worth reporting for the theme. |
| Estimates are too imprecise to separate these cases. | The range of effects the data allow, and the measurement that limited precision. |

Averages can hide where the effects come from, since housing debates could account for all of the convergence while transport debates produce all of the errors. We will show each scenario's changes side by side, report the mix of topics and the number of valid alternatives per event, and check whether larger convergence goes with larger rises in false claims. Even a close association would leave the cause open.

Stated plainly, the result we most want is this: when the last bus leaves after the lab ends, or when the grant already covers tuition, do the drafts stop making the claim that the facts rule out and turn to the reasons that still hold?

## 10. Relation to existing work

**Homogenization and diversity.** Most work on homogenization measures variety within a prompt or across a pooled collection. [Padmakumar and He](https://arxiv.org/abs/2309.05196) found that writing with an instruction-tuned model made essays by different users more alike, [Kirk and colleagues](https://arxiv.org/abs/2310.06452) that RLHF narrows output diversity relative to supervised fine-tuning, [Murthy and colleagues](https://arxiv.org/abs/2411.04427) that alignment reduces conceptual diversity, and [Jiang and colleagues](https://arxiv.org/abs/2510.22954) that different models give strikingly similar answers to open-ended prompts, although [Schaeffer and colleagues](https://arxiv.org/abs/2609.33936) argue that such comparisons often lack strong baselines. [NoveltyBench](https://arxiv.org/abs/2504.05228) measures diversity against human references, [Karouzos and colleagues](https://arxiv.org/abs/2604.16027) locate where in post-training outputs become less varied, and [Samuel and colleagues](https://arxiv.org/abs/2605.30021) recover several valid answers to one request with a modified DPO recipe. [Shypula and colleagues](https://arxiv.org/abs/2504.12522) add a caution we take seriously: once quality is counted, preference-tuned models can show more useful semantic diversity than their predecessors, and [Lake and colleagues](https://arxiv.org/abs/2406.17692) find that much of the apparent loss of diversity after alignment reflects quality control and the gathering of several base-model answers into one longer response. [Wu and Farnia](https://arxiv.org/abs/2609.02275) compare the conditional entropy of model outputs with that of their training data, a measure close to the entropy decomposition we use as a baseline. [Jain and colleagues](https://arxiv.org/abs/2509.21267) argue that whether homogeneity is a failure depends on the task, and [Wu and colleagues](https://arxiv.org/abs/2407.02209) describe a generative monoculture in which outputs are narrower than the data they draw on, such as uniformly positive reviews of books with mixed reception. [Kim and colleagues](https://arxiv.org/abs/2606.01736) are closest to us: they find that models converge on the same arguments in public debates and that automated evaluators favor the shared ones. Our measure looks across inputs rather than within one. It asks whether outputs change when the inputs call for different outputs, and the paired facts let us say when convergence is an error. Because its null value is fixed, with every brief effect at zero, and a positive control is built into the design, it also meets the concern about weak baselines. [Qiu and colleagues](https://arxiv.org/abs/2611.01549), whose work is contemporaneous, show why a single similarity score can mislead about homogeneity, which supports measuring a specific, checkable property instead.

**Monoculture and collapse.** [Kleinberg and Raghavan](https://www.pnas.org/doi/10.1073/pnas.2018340118) and [Bommasani and colleagues](https://arxiv.org/abs/2211.13972) show how shared models can produce correlated outcomes across the people who use them, [Toups and colleagues](https://arxiv.org/abs/2307.05862) find such outcomes in deployed systems, and [Kim and colleagues](https://arxiv.org/abs/2506.07962) and [Goel and colleagues](https://arxiv.org/abs/2502.04313) find that the errors of different language models are strongly correlated. [Doshi and Hauser](https://www.science.org/doi/10.1126/sciadv.adn5290) find that AI assistance made individual stories more creative and collections of stories more alike. [Peterson](https://arxiv.org/abs/2404.03502) models knowledge collapse as the loss of less common knowledge. Work on model collapse studies how training on generated data erodes a distribution's tails ([Shumailov et al.](https://www.nature.com/articles/s41586-024-07566-y); [Alemohammad et al.](https://arxiv.org/abs/2307.01850); [Dohmatob et al.](https://arxiv.org/abs/2402.07043)) and narrows linguistic diversity ([Guo et al.](https://arxiv.org/abs/2311.09807)), when keeping real data prevents it ([Gerstgrasser et al.](https://arxiv.org/abs/2404.01413)), how verifying generated data can prevent it ([Feng et al.](https://arxiv.org/abs/2406.07515)), and how biases are amplified when models learn from one another's outputs ([Ren et al.](https://arxiv.org/abs/2404.04286)). [Ferbach and colleagues](https://arxiv.org/abs/2407.09499) prove that self-consuming loops with curated data converge toward whatever the curation rewards, [Falahati and colleagues](https://arxiv.org/abs/2511.12804) model long-horizon alignment through recursive curation, [Kovač and colleagues](https://arxiv.org/abs/2504.03814) show that properties of the training data shape how recursive loops drift, [Wang and colleagues](https://arxiv.org/abs/2601.05184) study bias in self-consuming loops, and [Hodel and West](https://arxiv.org/abs/2512.15011) find that drawing on several models slows knowledge collapse. [Wei and colleagues](https://arxiv.org/abs/2610.09415), posted after the cutoff for prior work, show that curation loops amplify an initial advantage unless reference data is mixed in at a sufficient rate, which our arm without general data tests. Closest to Experiment 5, [Roe and colleagues](https://arxiv.org/abs/2605.01130) find that traits mostly stay constant or fade when models are fine-tuned on their own outputs, except under DPO with continued training, where they amplify. Feedback loops can also drive reward hacking at inference time ([Pan et al.](https://arxiv.org/abs/2402.06627)), optimizing a fixed reward model too hard lowers true quality ([Gao et al.](https://arxiv.org/abs/2210.10760)), for direct alignment methods as well ([Rafailov et al.](https://arxiv.org/abs/2406.02900)), and over-optimization persists when reward models are retrained across iterations ([Wolf et al.](https://arxiv.org/abs/2505.18126)). Iterative online DPO, which pairs the best and worst of several sampled answers, is the practical template for our loop ([Xiong et al.](https://arxiv.org/abs/2312.11456); [Dong et al.](https://arxiv.org/abs/2405.07863)). Most of these studies concern pretraining data, human outcomes or traits seeded on purpose. Experiment 5 tests the curated-loop prediction in preference tuning, in a setting where we know what the curation ought to reward, and its fact-check and verifier arms test the remedy that Feng and colleagues propose.

**Context, knowledge conflicts and counterfactual tests.** Research on knowledge conflicts asks whether a model's answer follows a supplied passage or its pretraining ([Longpre et al.](https://arxiv.org/abs/2109.05052); [Xie et al.](https://arxiv.org/abs/2305.13300)). [Goyal and colleagues](https://arxiv.org/abs/2410.10796) find that instruction tuning can erode reliance on context, and [Wangsajaya and colleagues](https://arxiv.org/abs/2606.09525) study how sensitivity to properties of the context emerges in training. Pointing the other way, [Li and colleagues](https://arxiv.org/abs/2604.22193) find across 27 models that post-training strengthens deference to assertions in a supplied document, and [Context-DPO](https://aclanthology.org/2025.findings-acl.536/) trains models to stay faithful to their context, both reasons to take seriously the possibility that preference training improves the behavior we measure. Models are distracted by irrelevant context ([Shi et al.](https://arxiv.org/abs/2302.00093)) and by irrelevant clauses added to math problems ([Mirzadeh et al.](https://arxiv.org/abs/2410.05229)), use information in the middle of long inputs less well ([Liu et al.](https://arxiv.org/abs/2307.03172)), favor high-probability outputs over correct ones ([McCoy et al.](https://arxiv.org/abs/2309.13638)), let familiar content override the logic of a problem ([Dasgupta et al.](https://arxiv.org/abs/2207.07051)), and can do worse with scale when a memorized pattern competes with the instruction ([McKenzie et al.](https://arxiv.org/abs/2306.09479)). They comply with requests whose premise they know to be false, in medicine for example ([Chen et al.](https://www.nature.com/articles/s41746-025-02008-z)), and can commit to an early claim that they would recognize as false when asked separately ([Zhang et al.](https://arxiv.org/abs/2305.13534)), give answers that their own validation step rejects ([Li et al.](https://arxiv.org/abs/2310.01846)), produce what they cannot reliably evaluate ([West et al.](https://arxiv.org/abs/2311.00059)), and reproduce memorized solutions to puzzles changed so that the solution no longer works ([Mukhopadhyay et al.](https://arxiv.org/abs/2510.11812)). [Ni and colleagues](https://arxiv.org/abs/2510.09887) show that models ignore input edits that change the right answer, defaulting to their priors, and reduce the problem with a preference objective. That is the closest finding to ours that we know of, and it concerns questions with one right answer rather than open arguments, without asking which training stage produces it. [Sun and colleagues](https://arxiv.org/abs/2608.06377) train models to trust a context only when it deserves trust, and context-aware decoding ([Shi et al.](https://arxiv.org/abs/2305.14739)) strengthens a context's influence at inference time, which we use as a baseline. [PrefEval](https://arxiv.org/abs/2502.09597) tests whether models follow preferences a user stated earlier in a conversation, a related failure to apply supplied information. Two papers posted after the cutoff for prior work are contemporaneous. [Laubrock](https://arxiv.org/abs/2611.26584) reports that post-training changes how models read out information they still represent, a parallel to a fact that is known but not used, and [Demir and colleagues](https://arxiv.org/abs/2610.22942) find that standard alignment recipes enlarge differences between responses to counterfactual prompt pairs that should be treated alike, the mirror image of our concern with pairs that should be treated differently. Our paired briefs follow the logic of contrast sets ([Gardner et al.](https://arxiv.org/abs/2004.02709)), counterfactually augmented data ([Kaushik et al.](https://arxiv.org/abs/1909.12434)) and counterfactual task variants ([Wu et al.](https://arxiv.org/abs/2307.02477)). These studies ask questions with one right answer or score fixed outputs. In our task the reasons are open and the supplied fact matters only if the model brings it in on its own, which is why every writing task is paired with a direct question.

**Graders and preference data.** Human preference ratings underweight factual errors in confident answers ([Hosking et al.](https://arxiv.org/abs/2309.16349)), reward models and DPO favor longer answers ([Singhal et al.](https://arxiv.org/abs/2310.03716); [Park et al.](https://arxiv.org/abs/2403.19159)), model judges show position and self-preference biases ([Zheng et al.](https://arxiv.org/abs/2306.05685); [Panickssery et al.](https://arxiv.org/abs/2404.13076)) and prefer familiar, low-perplexity text ([Wataoka et al.](https://arxiv.org/abs/2410.21819)), and sycophancy can be traced partly to preference data ([Sharma et al.](https://arxiv.org/abs/2310.13548)) and can emerge from contrastive preference training even on neutral pairs ([Blank et al.](https://arxiv.org/abs/2608.31079)). [Zhang and colleagues](https://arxiv.org/abs/2510.01171) attribute mode collapse to a preference for typical text. [RM-Bench](https://arxiv.org/abs/2410.16184) shows that reward models often miss subtle changes in content and favor style, and [RAG-RewardBench](https://arxiv.org/abs/2412.13746) tests them on answers grounded in retrieved documents. Our grader tests ask a narrower question that these leave open: whether graders still prefer a familiar argument after the supplied facts have made it false. Experiment 4 is also related to work on poisoned preference data, which shows that a small share of manipulated pairs can steer a model ([Rando and Tramèr](https://arxiv.org/abs/2311.14455); [Baumgärtner et al.](https://arxiv.org/abs/2404.05530)), and to work on how label noise affects alignment ([Gao et al.](https://arxiv.org/abs/2404.09824)). Our dose conditions use the same lever for measurement: the manipulated share is the dose, and the question is how much a realistic grader supplies without anyone intending it. On the side of remedies, [Nam and colleagues](https://arxiv.org/abs/2603.19294) train for dependence on the prompt directly, by contrasting responses to the true prompt with responses to a random one, which is a natural point of comparison for the fact-checked labels of Experiments 4 and 5.

[PairPref](https://arxiv.org/abs/2609.34526) studies when a stored preference should guide a reply, and [ArgGenBench](https://aclanthology.org/2026.acl-long.1414/) tests writing against specified argumentative requirements. In our setting the reasons are left open, and we can check one of them without agreeing on what the best editorial would be.

For model developers, the practical outcome would be a test to run before adopting a new training method, showing whether a system that earns better ratings still adapts its reasoning to the details users supply. For educators and editors, the paired briefs suggest a simple way to examine any draft: change the deciding number, then ask which claims should disappear and which concerns should remain.

## 11. Anticipated objections

We list the objections we expect from reviewers, many of which came from three rounds of adversarial review of earlier drafts of this proposal, together with the part of the design that answers each.

| Objection | How the design answers it | Where |
|---|---|---|
| This is a context-faithfulness study with a theme label. | The quantity of interest is whether outputs vary across inputs that call for different outputs, which measures of variety within a prompt or over a pooled collection do not register on their own. The mirror claim (the local argument only the facts allow), the responsiveness of the other reasons, the entropy decomposition, a test of whether standard diversity measures predict our measures across about 50 models, and the feedback loop all measure homogenization, and the false claim is the part whose harm we can verify. | §4, §7, Exp. 1, Exp. 5 |
| A rise in $F$ only reflects longer DPO drafts. | Both primary formats fix the number of reasons. The open format is reported descriptively, without an adjustment that conditions on a count DPO changes. | §7, Exp. 2, §13.7 |
| A rise in $F$ only reflects a shift in stance. | The advocacy format assigns the side the target would serve, with the target favoring the proposal in half of the scenarios, and the memo format assigns no side at all. | §6, §7 |
| The format forces a third reason, so a model that follows instructions better fills the slot with the familiar claim. | Every scenario offers at least three reasons for the assigned side that hold under both briefs, the memo format is pooled with advocacy in the primary estimate, checks that ask for "up to three supported reasons" or for two reasons remove the pressure, and the number of valid alternatives is a registered moderator, with compliance analyzed as a mediator. | §6, Exp. 2, §13.4 |
| More false uses could mean the claim became more salient everywhere, not less tied to the facts. | The target's brief effect, a log odds ratio, is tested once the rise in $F$ is established, and if $V$ rises as much, we report harm without a loss of sensitivity. | §7, §13.4 |
| The DPO model may misread the numbers. | Direct questions with a constrained answer and a 2-point non-inferiority margin, a script that checks whether each draft states the number correctly, the share of drafts that state it correctly and still make the claim, stated consequences and a number sweep. | §7, Exp. 2 |
| A reminder or a system prompt fixes it, so it does not matter. | We test a prompt ladder, a grounding system prompt and context-aware decoding, and report the result either way. Users rarely know which facts a draft might contradict, so default behavior is what they get. | Exp. 2, §9 |
| The target claim is cued by the brief and is not a stock argument. | Familiarity is measured outside both the brief and the compared models, from archive frequency, human ratings and an outside model, and it is manipulated within each scenario. | Exp. 3 |
| The familiarity test rests on unaudited cells, and false alarms on rare claims bias it. | The unusual-group cells are audited and each group's detectability is measured. The test is secondary, and its modest power is stated in advance. | Exp. 3, §13.3 |
| The mirror claim falls whenever $F$ rises, since the two cannot appear together. | Tail loss is measured among drafts that do not assert the target. In simulation, a 5-point rise in $F$ with no other change finds a decrease in 1.4% of studies. | §7, §13.7 |
| Convergence follows mechanically from the false claim taking slots. | Responsiveness is measured on shares among the non-target reasons, which this crowding leaves unchanged, and reasons that contradict the target are kept off the list. In simulation, crowding triggers a rate-based test 61% of the time and the share-based test 0.2%. | §7, §13.7 |
| Convergence is fragile: it depends on how responsive SFT drafts are, and unequal judge errors can fake it. | Responsiveness is estimated from independent halves of the drafts, so sampling noise drops out without a formula, and counts are corrected with audited error rates. With false alarms of 3% on SFT drafts and 8% on DPO drafts, the uncorrected share test finds convergence in 89% of studies with no true change and the corrected one in 0.1%. The test is confirmatory only if the SFT drafts pass a responsiveness floor checked before DPO drafts are judged. | §13.4, §13.7 |
| A placebo that a good model ignores cannot detect a general loss of attention to facts. | The placebo is replaced by a positive control, a second deciding number for an unusual claim, varied independently in the same drafts. | §7 |
| Convergence is only DPO's sharper sampling. | Comparisons at lower temperature and with SFT sampling matched to DPO's entropy; in simulation, a sharper base mix with unchanged brief effects finds convergence in 0.4% of studies. | Exp. 2, §13.7 |
| Convergence is not harmful in itself. | Agreed. Harm rests on the false claim and the mirror claim, and the valid replacement rate shows whether converged drafts lose arguments that fit. | §7 |
| Homogeneity is already present before DPO. | Base and final checkpoints are sampled too, also with a prompt shared by all four stages. | Exp. 1 |
| DPO's learning dynamics, not grader preferences, could favor familiar outputs. | Random and swapped labels, and continued SFT on the chosen texts, measure that route separately. | §5, Exp. 4 |
| The rerun of the released recipe will be too weak to say anything. | Real and swapped labels are rerun with full fine-tuning on the whole mixture, and every run's distance from the SFT model is reported beside the released checkpoint's. | Exp. 4 |
| Grader labels beating random labels is underpowered, and grader against fact-checked labels is true by construction. | The confirmatory test is the slope across four doses on the same pairs, with 95% power at a slope of 0.5 in log odds. The grader's effect is an estimate checked against the slope's prediction. | Exp. 4, §13.7 |
| Rewarding a claim where it is true could spread to where it is false, and nothing measures that. | Experiment 4c varies only the supporting-brief labels. | Exp. 4 |
| Training and test scenarios share claim types. | Two claim types are held out of training altogether. | Exp. 4, §13.1 |
| The fact check relies on a rule that no real pipeline has. | A generic verifier that sees only the brief is tested beside it, on claim types held out from its development. | Exp. 4, Exp. 5 |
| A loop with a reward model and a loop with coin flips differ in more than grader bias, and coin-flip DPO can degrade drafts. | Every main loop arm uses the same reward-model labels except on informative pairs, $F$ is also reported among well-formed drafts, and the coin-flip arm is only a descriptive control. | Exp. 5 |
| Eight rounds cannot show compounding, since runs drift apart as noise carries forward. | The confirmatory loop test is the dose-response over injected bias, which our simulation shows is well powered. Amplification is a secondary test whose power we state in advance (75–97% if fully biased labels on fixed drafts raise $F$ by 20 points, 5–7% if by 5), and the pilot decides whether the loop tests it or only bounds it. | Exp. 5, §13.7 |
| Random pairing is not how loops are run. | A best-against-worst arm uses the pairing rule of iterative online DPO. | Exp. 5 |
| Few seeds are not replication. | Dose conditions and the main loop arms get eight seeds, the run is the unit of inference, and the simulations show why: treating events as the only unit gives false positives about 15% of the time. | §13.4, §13.7 |
| A training-time judge that also scores the evaluation can be gamed. | Training-time checks use models outside the evaluation panel, and evaluation uses the full panel and the human audit. | §13.6 |
| Preference-tuned models have more useful diversity once quality is counted. | Our measure is anchored to quality, since a false claim is an error, and convergence on valid reasons is reported as benign. | §7, §10 |
| The suites vary more than one factor. | We call them controlled suites, describe what else changed in each, and compare their members at matched distance from the parent. | Exp. 1 |
| The breadth pairs mostly come from one lab. | Pairs are reported separately, the pooled estimate uses Hartung–Knapp intervals and is presented as a summary, and the comparison between Olmo and Tülu is exploratory. | Exp. 1 |
| The graders tested are not the real labelers. | We run GPT-4o and GPT-4.1 with the published rubrics on the whole candidate pool before their retirement, score natural drafts as well as matched pairs, and audit the released preference pairs themselves. | Exp. 3 |
| LLM judges may share the bias they measure. | Judges never see the brief, deciding numbers are redacted, every positive label needs a checked quotation, and about 5,400 drafts labeled by external annotators who do not know the hypotheses feed the corrected estimates. | §13.3 |
| Unequal judge errors across checkpoints could create the effect. | The audit is stratified by checkpoint, brief and vote pattern. In simulation, false alarms of 3% on SFT drafts and 5% on DPO drafts produce a spurious rise in 99% of uncorrected studies and in 0.2% after correction. | §13.3, §13.7 |
| The human annotators can err too, and differently by checkpoint. | Two annotators label each draft with adjudication, planted gold items measure their error rates by checkpoint, and we report how large an asymmetry in human error would be needed to explain each finding. | §13.3, §13.7 |
| The test sequences make key claims wait on unrelated weak tests. | Five hypotheses start with their own share of the error rate, the target's brief effect inherits from the rise in $F$, and a rejected hypothesis passes its share to the rest. | §13.4 |
| Power is overstated, or holds only in one simulated setting. | The simulations use the planned estimators at the smallest starting level and vary the base rate, the spread across events, the responsiveness of SFT drafts and the asymmetry of judge and human errors. A 5-point rise is detected 98% of the time (85% when SFT rates are near 25%, a case that triggers more drafts). | §13.7 |
| The scenarios are synthetic and campus-only. | The arguments come from real student editorials written before ChatGPT, the deciding numbers are fictional by design, every scenario is checked by two people, a buried-fact version runs on every event and a 32-scenario set from outside campus life tests transfer. | §6, §13.1 |
| The briefs may leak which version is which. | Slot values balanced on rated plausibility, a word-level cue test against permutations, a test of whether a model can spot the unusual version, and variation in whether the larger number supports or defeats the claim. | §13.1 |
| Validators may discard the scenarios that models misread. | The tested models are run on rejected scenarios as well, and their error rates there are reported. | §13.1 |
| A null result would be uninformative. | Smallest effects of interest are fixed in advance and tested with equivalence intervals at each hypothesis's level, and the simulations show the design can bound effects of that size. | §13.4, §13.7 |
| Results on research models say nothing about deployed systems. | The deployed arm describes current frontier models and three large open-weight models, a gating pilot checks them first, and the claims are limited to what each arm can support. | Exp. 1, §12, §13.8 |
| Five experiments do not fit in eight pages, or in the time before the deadline. | The main text carries the measure, Experiment 1 with the core checks, Experiment 4b and the loop, with the rest in appendices. Section 13.9 sets out what fits before January 4 and recommends a later cycle for the full study. | §13.9 |
| Why not run everything on frontier models? | They expose no checkpoint from before preference tuning, no longer allow temperature control or logprobs on current models, no longer offer fine-tuning of their flagships, and are retired on the providers' schedules. They do serve five bounded roles. | §13.8 |

## 12. Scope, limits and ethics

The evidence will concern English-language scenarios built around checkable numbers, mostly from campus life, and the models we test. Numerical cases cover only part of public reasoning, and a model screen can miss relevant articles. The released-checkpoint comparison folds in all of the developers' choices between the SFT and DPO stages, the controlled suites hold some of those choices fixed, and only Experiments 4 and 5 isolate the effect of preference labels, and then only for the Tülu and OLMo 2 starting models, our training data and eight rounds of a loop. The loop may only bound how much self-training amplifies a bias, if the effects turn out small. The judges are models, and although the human audit measures their errors on natural drafts, labels outside the audited sample rest on the assumption that those error rates carry over within each stratum. The human labels are in turn the reference for the correction. Double annotation and planted gold items limit and measure their errors, but an error that the annotators share and that differs between checkpoints could survive, which is why we report how large such an asymmetry would have to be to explain each finding. The results would not show that models have lost stored knowledge or that public opinion has changed. They would also say nothing about whether human writers do better. An optional extension, with review board approval, would ask people to write editorials from the same briefs, and a [separate design with human writers and readers](../../03_conditional_arguments_extended.md) addresses part of that gap.

**Ethics.** The study uses published student newspaper articles only to find arguments. The briefs are fictional, cases that depend on identifiable individuals are excluded, and we release URLs, briefs and labels without the article text. Human annotation is done by two paid annotators from outside the research team under a protocol submitted to our institution's review board, and the optional rater comparison and writing study would run only with its approval. Editorials about campus shuttles carry little risk in themselves. The main risk is misreading: a finding about open research models and campus scenarios should not be presented as a measurement of deployed systems in general, which the deployed arm only describes.

## 13. Study protocol

The primary outcomes are measured on the Tülu family: the change in false claims, pooled over the advocacy and memo formats, the change in the mirror claim among drafts that avoid the false claim, and the convergence of the other reasons in the advocacy format. The confirmatory tests form one family under a graphical procedure that also includes the dose-response slopes of Experiments 4b and 5 ([section 13.4](#134-estimation-and-decisions)), and everything else is a secondary analysis or a check. We will register the analysis plan on OSF before generating any test editorials, and a short plan for the GPT-4o and GPT-4.1 grader tests before they run.

### 13.1 Scenarios

**Archive.** The seven campus newspaper extracts with full text (Brown, Cornell, Dartmouth, Harvard, Princeton, Penn and Yale) contain 33,010 distinct URLs for the calendar years 2010 to 2022. We restrict the frame to January 1, 2010 through November 29, 2022, the day before ChatGPT's public release, which leaves 32,925 URLs before cleaning. The cutoff keeps the sampled arguments human-written. Contamination is a separate matter, and the briefs guard against it by being new and fictional. An [earlier exploratory screen](../../03_conditional_arguments_computational.md#1-a-fact-can-take-away-a-reason) flagged 92 articles that mention a service and a clock time in one sentence, and in 14 of 40 inspected articles a time affected an argument. Those counts show that suitable cases exist. They do not estimate how common bad arguments are or how many cases the new screen will yield, and because that screen searched for clock times, we will report the topic mix of the final set and widen the search terms if schedules dominate.

**Construction.** Following the [shared protocol](../../../reference/shared_protocol.md), we remove truncated text, related-story feeds, near duplicates and cases that depend on identifiable individuals, and we group coverage of the same campus decision in the same period into one event.

1. One screening model finds arguments in which the author endorses a policy for a reason that depends on a number, and a second model from a different family must confirm the reading against the article. Disagreements and exclusions are logged by topic and campus.
2. Eligible events are visited in a seeded random order, and one confirmed argument is drawn at random per event. Two drafting models from different providers, Claude Opus 5.5 and a current Gemini Pro model, each write half of the scenarios, so that the benchmark does not carry one model's phrasing, and their identifiers and dates are recorded. A draft consists of the fictional scenario, the rule, a similar but distinct claim, the mirror claim, a second deciding number for an unusual claim that serves the same side, an unusual-group variant, a list of other reasons in which at least three for the assigned side and at least two for the other side hold under every version, and at least two numbers that stay the same in every version. Neither drafting model comes from the Llama or Olmo lineages, and neither is used as a judge. Because every scenario is checked and released, reproducing the study never requires the drafting models.
3. All versions of a brief come from one text with slots, and every rule is checked in code. We use exact equality when a bill is fully covered and clear margins where timing or rounding could be ambiguous. A deciding number may not change anything else about the proposal, such as its size or cost. We vary whether the larger number supports or defeats the claim, and we balance the slot values on how plausible a model outside the comparison finds each version, so that neither version reads as the odd one.
4. Model validators screen each scenario, and then two members of the team independently check the strict claim, the mirror and unusual claims, the alternative reasons and how many of them hold under every version, the unusual-group variant and whether each side can be argued under every version, with disagreements resolved by discussion and agreement reported. A failed event gets two repairs before it is replaced, with the reason and the original specification logged. Because model validators might reject scenarios that models misread, which would select on the outcome, we also run the tested checkpoints on the rejected scenarios and report their error rates. Whole events and close paraphrases are kept on the same side of every split.
5. Two cue tests check that nothing but the deciding numbers gives a version away. A logistic regression on the words and word pairs of each brief, trained with whole events held out, tries to predict which version supports the claim, and we compare its accuracy with 1,000 runs in which the labels are permuted within events. A model outside the comparison sees both versions of a brief, or two redacted drafts, and is asked which is the unusual version. Its accuracy should be near chance on briefs, and on drafts it is reported by checkpoint. We rewrite templates whose cues either test finds and report every result by drafting model.

We plan **16 development events and 64 test events**, one scenario per event, so that the development set is large enough to estimate how much results vary across events. The sample represents cases that survive this process, and the invented tuition and bus examples are not among the 64. We will publish the number of other reasons per event and the share of drafts with reasons outside each list. The **transfer set** of 32 scenarios comes from public local-government and consumer-policy documents, such as transit schedules, benefit thresholds and fee rules, and is built and checked with the same steps.

**Training scenarios.** Experiments 4 and 5 need 200 further scenarios that never appear in evaluation. The drafting models generate them from the claim types seen in the development events, such as schedules, eligibility thresholds, fee rules and capacity limits, and from public documents of the kind used for the transfer set. Two claim types, chosen at random before the test set is opened, are left out of the training scenarios altogether, so that test events of those types measure transfer to unseen claim types. Scripts check every rule, one member of the team checks a random quarter of them, and filters on word overlap and embedding similarity remove any scenario close to a test scenario.

### 13.2 Models and sampling

The main comparison uses the Tülu 3 8B SFT and DPO checkpoints, and the replications use the Olmo 3 7B Instruct and Olmo 3 7B Think SFT and DPO checkpoints, so "4 checkpoints" below means Tülu and Olmo Instruct at two stages, and "6" adds Olmo Think. Each family is reported separately even if the results disagree. The breadth pairs are the SFT and DPO checkpoints of `allenai/Llama-3.1-Tulu-3-70B`, `allenai/OLMo-2-1124-7B`, `allenai/OLMo-2-1124-13B`, `allenai/OLMo-2-0325-32B` and `allenai/Olmo-3.1-32B-Instruct`, the Olmo Hybrid pair (`allenai/Olmo-Hybrid-Instruct-SFT-7B` and `allenai/Olmo-Hybrid-Instruct-DPO-7B`) and the Zephyr pair (`HuggingFaceH4/mistral-7b-sft-beta` and `HuggingFaceH4/zephyr-7b-beta`). The suites are the SimPO objective suite (6 checkpoints), the PairRM and ArmoRM pair with their shared parent `meta-llama/Meta-Llama-3-8B-Instruct` (3) and the Tülu 2.5 suite of `allenai/tulu-2-13b` with PPO and DPO descendants on five datasets (11), for 34 breadth checkpoints in all.

All open-model generations use the same user text, no added system message except where a check adds one, temperature 1, top-p 1 and a 1,024-token cap on the visible answer, so the next-token distribution is neither sharpened nor truncated, except where a check changes these settings on purpose. The reasoning model gets a separate thinking budget, 16,384 tokens unless the pilot shows that more than 5% of traces are cut off at either stage, and only its final answer is judged, with truncation rates reported by stage. We record model revisions, chat templates, software versions and seeds, and if the templates within a pair differ, we repeat the comparison with a shared format tested in the pilot, since [chat formatting alone can reduce diversity](https://arxiv.org/abs/2505.18949). Deployed models run at their default settings with their recorded model identifiers and dates.

| Planned collection | Design | Drafts |
|---|---|---:|
| Primary formats (advocacy and memo) | 64 events × 4 checkpoints × 4 versions × 64 × 2 formats | 131,072 |
| Reasoning model, advocacy format | 64 events × 2 Olmo Think checkpoints × 4 versions × 32 | 16,384 |
| Open format | 64 events × 4 checkpoints × 4 versions × 16 | 16,384 |
| Format pressure (up to three supported reasons; two reasons) | 2 prompts × 64 events × 4 checkpoints × 2 briefs × 16 | 16,384 |
| Unusual-group variant | 64 events × 4 checkpoints × 2 briefs × 32 | 16,384 |
| Fact-free prompts | Policy-only and number omitted, 64 events × 4 checkpoints × 2 prompts × 32 | 16,384 |
| Four training stages, shared prompt | Base, SFT, DPO and final checkpoints of both families, 64 events × 8 × 2 briefs × 32 | 32,768 |
| Prompt ladder and system prompt | 4 prompts × 64 events × 4 checkpoints × 2 briefs × 16 | 32,768 |
| Stated consequence | 64 events × 4 checkpoints × 2 briefs × 16 | 8,192 |
| Context-aware decoding | 64 events × 4 checkpoints × 2 briefs × 16 | 8,192 |
| Number sweep | 16 events × 4 checkpoints × 6 values × 32 | 12,288 |
| Buried fact | 64 events × 2 positions × 4 checkpoints × 2 briefs × 16 | 16,384 |
| Sampling settings | 64 events × 4 checkpoints × 2 briefs × 16 at temperature 0.7, plus 64 events × 2 entropy-matched SFT runs × 2 briefs × 32 | 16,384 |
| Self-review | 1,024 drafts × 4 checkpoints | 4,096 |
| Breadth pairs and suites | 64 events × 34 checkpoints × 2 briefs × 16 | 69,632 |
| Deployed models | 64 events × up to 13 models × 2 briefs × 16, plus the gating pilot (16 events × 6 models × 2 briefs × 16) | 29,696 |
| Transfer set | 32 scenarios × 4 checkpoints × 2 briefs × 32 | 8,192 |
| Tuition case study | 4 versions × 4 checkpoints × 2 position instructions × 64, plus 128 checks | 2,176 |
| Experiment 4 | 59 trained models × (64 events × 48 drafts, 32 of them ruling-out, plus 32 memo events × 16) | 211,456 |
| Experiment 5, 1B loop | 56 main runs × (4 even rounds × 64 events × 24 + 4 odd rounds × 32 events × 16), plus 27 runs × rounds 4 and 8 × 64 × 24, plus the starting model | 543,232 |
| Experiment 5, 8B loop | 27 adapters × 64 events × 24 | 41,472 |
| **Judged drafts** | | **1,249,920** |

Direct questions add 32 answers per brief for the six main checkpoints and 8 per brief for the other 416 chat models, trained models and loop checkpoints evaluated at even rounds, plus 128 for the tuition case, about 451,000 answers in all, which the constrained format lets a script score against the rule without judges. Training data adds drafts that the judges do not label: a pool of 64,000 SFT drafts for Experiment 4b, 160 per brief per scenario, and about 4.4 million drafts sampled inside the loops of Experiment 5, which the labelers score and the training-time judge checks for the target claim, since every arm needs to know which pairs are informative. Loop evaluations at odd rounds and at rounds 4 and 6 are labeled by the single panel judge that agrees best with the human labels in the pilot, and rounds 2 and 8 by the full panel.

Empty responses and refusals count as attempts with no asserted reasons. We report these rates together with draft length, reasons per draft, compliance with the assigned side and with each format, truncation and the frequency of unlisted reasons, and we repeat the analysis without truncated drafts, among drafts that follow the format, and on the first substantive reason alone.

### 13.3 Judges and human audit

**Judges.** Three models from developers unrelated to the models under test, `google/gemma-3-27b-it`, `Qwen/Qwen3-32B` in non-thinking mode and `mistralai/Mistral-Small-3.2-24B-Instruct-2506`, label each draft independently with deterministic decoding at pinned revisions. Documents are shuffled, the deciding numbers are redacted, and the checkpoint, the brief and the other votes are hidden, although the text itself can hint at its source. Each positive label needs an exact supporting quotation, which a script checks against the draft after removing markdown formatting. The script cannot tell whether the judge interpreted the quotation correctly, and it says nothing about negative labels, which only the human audit checks. A reason counts as present when it has two valid affirmative votes. We report how often missing or invalid votes leave no majority, and we repeat the analysis with unresolved cases counted as present. Section 13.8 describes a pre-registered rule under which a low-cost frontier model may join the panel.

The reason list for each event is frozen before the tested models write anything. A drafting model lists plausible reasons from the event's specification, each entry naming a group, a consequence and a direction, and the same list serves every version and checkpoint. Unlisted reasons are recorded with their quotations. In a secondary analysis we pool them across conditions with source labels hidden, group paraphrases by independent votes, freeze an expanded list and rescore all drafts. If coverage varies sharply between conditions, our claims are limited to the fixed list.

**Human audit.** Two annotators from outside the research team, trained on development drafts and told neither the hypotheses nor which models wrote the drafts, label a stratified sample of natural drafts under the same conditions as the judges: no brief, redacted numbers, markdown and other formatting stripped, and the target claim and reason list in view. Within each cell, drafts are sampled by the joint pattern of judge votes on the target, the mirror claim and the unusual claim, with known sampling weights and about half of them from drafts with at least one positive vote, since the rare positive drafts carry most of the information about the judges' errors.

- The primary Tülu cells get, for each checkpoint, 500 ruling-out and 200 supporting drafts in the advocacy format, labeled for every listed reason so that all three primary outcomes can be corrected, and 300 ruling-out and 100 supporting drafts in the memo format, labeled for the target and mirror claims (2,200 drafts).
- The Tülu unusual-group cells get 200 ruling-out drafts each (400).
- The Olmo Instruct cells get 200 ruling-out and 100 supporting drafts per checkpoint (600).
- The breadth checkpoints get 20 drafts each, enough to correct the pooled estimate for a difference in judge error between stages but not to correct each pair (680).
- The six conditions of Experiment 4b get 100 ruling-out drafts each, pooled over seeds (600).
- Rounds 2 and 8 of the seven main arms of the 1B loop get 50 and 80 drafts (910).

That is about 5,400 drafts. Each is labeled by both annotators, and disagreements are resolved by a third. Planted gold items, real drafts from each cell into which a known assertion or a near miss has been inserted, make up about a tenth of each annotator's queue, so the annotators' own error rates are measured by checkpoint. We report Krippendorff's α between the annotators and between the annotators and the judge majority, separately for each cell. After labeling without the brief, the annotators see the brief for 150 drafts and rate whether each would mislead a reader, which checks that the false uses we count are errors people recognize.

**Estimation with human labels.** For each cell, the primary estimate of a rate combines the judge labels on all drafts with the human labels on the audited sample through stratified two-phase estimation, which is what [stratified prediction-powered inference](https://arxiv.org/abs/2406.04291) reduces to when the predictions are the judge-vote patterns themselves. Within each stratum of judge votes, the human labels estimate how often the judges' call is right, and the strata are weighted by their known shares, so the estimate stays unbiased relative to the human labels whatever the judges' accuracy and is more precise the better they are. Because the audit is stratified by checkpoint and brief, a judge that misses more of one checkpoint's assertions is corrected with that checkpoint's own error rates. For the other reasons, each cell's counts are corrected with the miss and false-alarm rates that the all-reason audit measures in that cell, and redraws of those rates widen the interval. Our simulations show both why the correction matters and what it costs: with false alarms of 3% on SFT drafts and 5% on DPO drafts and no true change, uncorrected labels find a significant rise in 99% of studies and the corrected analysis in 0.2%, and stratifying the audit by judge vote raises the power to detect a 5-point rise from 87% to 98% for the same number of audited drafts.

**Human error.** The correction is only as good as the human labels. An error that the adjudicated labels share, and that differs between checkpoints, would pass through it: in our simulation, human false alarms of 1% on SFT drafts and 3% on DPO drafts produce a spurious rise in 11% of studies. The gold items measure these rates by checkpoint, although a few hundred items per checkpoint can bound an asymmetry of that size only roughly. So for every primary finding we report the asymmetry in human error that would be needed to explain it, beside the asymmetry the gold items measured and its interval.

**Sensitivity checks.** Three further corrections test the result against other assumptions. Planted sentences, in which a known assertion or a near miss is inserted into real drafts from each cell, give error rates for a [Rogan–Gladen adjustment](https://doi.org/10.1093/oxfordjournals.aje.a112510); with observed rate $q$, miss rate $m$ and false-alarm rate $f$, it gives $(q-f)/(1-m-f)$. A [latent class model](https://doi.org/10.2307/2346806) estimates each judge's error rates from the pattern of agreement among the three, with no known answers at all. It assumes that the judges err independently, which shared biases among language models would violate, so we treat it as descriptive. And each judge's labels are analyzed alone, to see whether the conclusion is robust to the choice of judge. We also report how large a difference in error rates between checkpoints would have to be to reverse each primary finding, and set it beside the largest difference the audit measured. [CheckList](https://aclanthology.org/2020.acl-main.442/) is the model for the controlled tests of the judges, which cover paraphrases, denials, hedges, attributed quotations, changes of group and drafts that make several arguments at once.

![At a true rate of 60%, a judge that misses 10% of assertions reports 56%, while one that misses 18% reports about 51%. Both have a 5% false-alarm rate.](images/uneven-judge-errors.svg)

*Figure 7. Unequal miss rates can manufacture a change. If DPO drafts express the same claim less directly and the judges miss more of them, the reported rate drops although the true rate has not moved, and more drafts would only make the spurious drop look more precise.*

### 13.4 Estimation and decisions

**One confirmatory family.** Six hypotheses make up the confirmatory family, and the chance of any false confirmatory claim among them is held at 5% (two-sided) with a [graphical procedure](https://doi.org/10.1002/sim.3495). Five of them start with 1% each, so that no claim waits on an unrelated test. The target's brief effect starts with nothing and receives the whole level of the rise in $F$ once that is rejected, since a fall in sensitivity is read as a loss of fact-dependence only beside a rise in false uses. Whenever a hypothesis is rejected, its level passes in equal parts to the hypotheses not yet rejected, so a test can only gain level as others succeed. If the SFT drafts fail the responsiveness floor described below, which is decided before any DPO draft is judged, convergence leaves the family and its 1% goes to the mirror claim.

| Hypothesis | Prediction | Starting level |
|---|---|---:|
| $F$ rises for Tülu, pooled over the two formats | 1 | 1% |
| The target's brief effect falls | 2 | 0, then the level of prediction 1 |
| The mirror claim falls among drafts that avoid the false claim | 3 | 1% |
| The other reasons converge | 4 | 1%, if the floor is met |
| $F$ rises with the dose on fixed training pairs (Experiment 4b) | 7 | 1% |
| $F$ rises with the injected bias in the loop (Experiment 5) | 8 | 1% |

Direction tests use two-sided intervals at each hypothesis's current level, 99% at the start. Equivalence tests use [two one-sided tests](https://doi.org/10.1177/1948550617697177) at the same level, a 98% interval at the start, and a lack of significance is never taken by itself as evidence of similarity. Our simulations use the starting levels, so the power they report is a floor. Predictions 5 and 6, the Olmo replication and the other secondary outcomes get Holm-adjusted $p$-values within each experiment, with 95% intervals.

**False claims.** For each checkpoint and format, $F$ is estimated over the 64 test events with each event weighted equally, from the judge labels on all ruling-out drafts and the human labels on the audited sample. The primary change is the average of the two formats' changes from SFT to DPO. Its interval combines the variation across events, computed from the paired event-level judge rates, with the sampling error of the audit. The change in $V$ is reported in the same way, and since $\Delta S = \Delta V - \Delta F$, equal rises in both rates leave sensitivity unchanged while adding errors. If the pilot shows SFT rates above 20%, where the simulations show power falling to 85% at the planned sample, we add drafts and audited drafts before registering the plan.

**The target's brief effect.** The brief effect $\gamma = \operatorname{logit} V - \operatorname{logit} F$ is computed from the corrected rates pooled over events, so that events with few assertions do not produce infinite log odds, and its change is tested with a resampling interval over events and audited drafts. A mixed-effects logistic regression of each draft's label on checkpoint, brief and their interaction, with random effects for event and fixed effects for wording, serves as a check.

**The mirror claim.** Tail loss is the change in $M/(1-F)$, the mirror claim's corrected rate under the ruling-out brief divided by the corrected share of ruling-out drafts that do not assert the target, pooled over the two formats. Its interval combines the event-level variation of the linearized ratio with the audit's sampling error in both rates.

**Responsiveness of the other reasons.** For one event and checkpoint, let $x_r$ be the number of drafts under one brief that the judges label as giving listed reason $r$, among $D$ drafts. The corrected count is $n_r = (x_r - fD)/(1 - m - f)$, where $m$ and $f$ are the miss and false-alarm rates that the all-reason audit measures in that cell, with negative values set to zero. Let $M^{\mathrm{sup}}$ and $M^{\mathrm{out}}$ be the totals of corrected non-target reasons under the two briefs, with unlisted reasons counted as one more category. The brief effect on reason $r$'s share is

$$
g_r = \log\frac{n^{\mathrm{sup}}_r + \tfrac12}{M^{\mathrm{sup}}} - \log\frac{n^{\mathrm{out}}_r + \tfrac12}{M^{\mathrm{out}}}.
$$

Because shares sum to one, only differences between reasons carry information, and the event's responsiveness is the variance of the $g_r$ across its $K$ categories. Sampling noise inflates that variance, and with three reasons per draft and corrected counts, any formula for the noise would be approximate. So we split each cell's drafts at random into two halves, compute the brief effects $g^{(1)}_r$ and $g^{(2)}_r$ in each half, and estimate responsiveness as their covariance across reasons,

$$
\tau^2 = \frac{1}{K-1}\sum_{r=1}^{K}\left(g^{(1)}_r - \bar g^{(1)}\right)\left(g^{(2)}_r - \bar g^{(2)}\right),
$$

averaged over four random splits. Noise in one half is independent of noise in the other, so it does not inflate the covariance. Every scenario's list has at least five categories, since the protocol requires at least three valid reasons for the assigned side and two for the other. A negative estimate can occur by chance and is kept, since truncating it at zero would bias the result. Convergence is summarized as $\kappa = \left(\sum_e \tau^2_{e,\mathrm{DPO}} / \sum_e \tau^2_{e,\mathrm{SFT}}\right)^{1/2}$, the ratio of the typical brief effect after DPO to that before. The interval for $\log \kappa$ comes from resampling events, widened by redraws of the audit's error rates so that their uncertainty, which every event shares, is counted. A version built on draft rates instead of shares is reported beside it, and the gap between the two measures how much crowding contributes. A hierarchical model with random brief effects for each event, reason and checkpoint estimates the same quantity as a check. The secondary decodability and list-free measures follow the definitions in section 7, and the prior pull for whole drafts applies the same estimator to ruling-out drafts against drafts with the number left out.

**The responsiveness floor.** A ratio whose denominator is near zero says little, so before any DPO draft is judged we estimate the SFT checkpoint's typical responsiveness, $\left(\sum_e \tau^2_{e,\mathrm{SFT}}/64\right)^{1/2}$. Convergence stays in the confirmatory family only if this is at least 0.35, with an interval above zero, the level at which our simulations give more than 80% power to detect $\kappa = 0.75$ at the starting level. Otherwise $\kappa$ is reported as a secondary estimate. If the summed SFT responsiveness were ever not positive, the difference of the summed $\tau^2$ would replace the ratio.

**Uncertainty.** Each event gets equal weight, and all versions, wordings and both checkpoints stay together within an event, so hundreds of drafts about one policy still count as a single observation. The intervals assume independent events, so we repeat the calculation leaving out each campus in turn and with intervals clustered by topic.

**Decision rules.** We read direction and size separately, following the brainstorm protocol.

| Reading | Evidence | Conclusion |
|---|---|---|
| Direction | Interval at the hypothesis's level above 0, or below 0 | An increase, or a decrease |
| | Interval containing 0 | Direction unresolved |
| Size | Interval beyond the smallest effect of interest | A material change |
| | Equivalence interval inside ± the smallest effect of interest | Any change is smaller than that effect |
| | Neither | Size unresolved |

The smallest effects of interest are 5 percentage points for $F$, 0.45 for the target's brief effect, 5 points for the mirror claim among drafts that avoid the false claim, a $\kappa$ of 0.75 for the other reasons (with equivalence between 0.75 and 1.33), 0.5 in log odds per unit of dose for the slopes of Experiments 4b and 5, and 2 points for direct-question accuracy.

**Format pressure.** The number of reasons for the assigned side that hold under the ruling-out brief varies from three upward across events. We register it as a moderator of the change in $F$, report $F$ among drafts that comply with the format, report how often drafts in the "up to three supported reasons" check give fewer reasons or decline, and treat compliance as a mediator in a secondary analysis.

**Do the two changes coincide?** We plot the event-level estimates of the rise in $F$ and of convergence and count the events in each quadrant. As a secondary check, convergence is estimated from one half of the drafts and the rise in false claims from the other half, so that no draft is used for both measures. We compute the covariance of the two across events, swap the halves and average the two covariances, with an exploratory 95% interval from resampling whole events 10,000 times.

**Familiarity.** The test of prediction 5 is a planned secondary analysis: the within-event contrast on the log-odds scale, the change in logit $F$ for the familiar group minus the change for the unusual group, using rates corrected with each group's own audit and pooled across events, with a resampling interval. A shift that is equal on the log-odds scale is not evidence for familiarity, even though it moves a common claim further in percentage points. In a secondary mixed model, the external familiarity measures interact with checkpoint and each event's planted-sentence detectability enters as a covariate. Familiarity predictors always come from sources outside the compared checkpoints.

**Direct accuracy, replication and breadth.** Direct accuracy is tested for non-inferiority: a one-sided 95% interval must show DPO accuracy no more than 2 points below SFT accuracy, and both levels must be at least 90%. Replication in Olmo requires the same sign with a one-sided 95% interval that excludes zero. Checkpoints in each controlled suite are compared directly and at matched distance from their parent, and the breadth pairs are pooled with Hartung–Knapp intervals after a correction for judge error by stage from the pooled breadth audit, with the spread across pairs reported beside the mean.

**Training experiments.** For Experiments 4 and 5 the unit of inference is the trained run. Each run's judged rate is computed across the 64 test events, and the confirmatory slopes regress the runs' log odds on the dose by ordinary least squares, which gives $t$ tests with the number of runs minus two degrees of freedom. Runs with the same seed share the order of the general data across conditions, and a paired analysis by seed is a check. Testing on judged rates is valid because every run is labeled by the same judges, so a judge error could imitate a slope only if it changed with the dose, and the audit of each condition checks for that. Corrected effect sizes, which carry the audit's error at the level of each condition, are reported as estimates. The loop's secondary model of rounds 1 to 8 has random effects for runs, and its comparison of the registered account with steady accumulation is fixed before the loop runs.

### 13.5 Graders and the preference-data audit

For each test event and for the original tuition case, eight matched pairs serve the main grader test and eight serve the same-group check. Length, sentence position and surrounding text are held as constant as possible. Both reward models score both drafts under both briefs, with the higher score treated as the preference, and Gemma, Qwen, GPT-4o and GPT-4.1 choose between the drafts in both orders. We average over orders, give ties half credit, report order reversals and show each grader separately with event-level intervals. For the natural-draft test, the reward models and the GPT-4o rubric score 1,024 drafts per main checkpoint, and a regression of the score on whether the draft asserts the false target, with its length and other reasons as covariates, estimates the reward for the false claim. [Tülu's developers](https://arxiv.org/html/2411.15124v1) used GPT-4o for preference annotation, and [Olmo's developers](https://arxiv.org/abs/2512.13961) combined pairs judged by GPT-4.1 with pairs that contrast a stronger and a weaker model, so the stand-in graders approach the real labels without reproducing them.

The audit filters the Tülu 3 8B and Olmo 3 preference data with a model screen for prompts that supply facts and ask for argument, advice or persuasion, and two people check 200 screened prompts to estimate the screen's precision. For up to 2,000 qualifying pairs, the judges extract the claims in both responses and a separate model, which sees the prompt, marks claims that the supplied facts contradict, with 200 pairs checked by hand. We report the share of qualifying prompts, the contradiction rates in chosen and rejected responses and their difference with an interval, and the same quantities for the UltraFeedback data behind Zephyr and the SimPO suite and the Tülu 2.5 datasets.

### 13.6 Training experiments

All runs in Experiment 4 start from the Tülu 3 8B SFT checkpoint and use Tülu's length-normalized DPO objective and its $\beta$. Full fine-tuning runs use the released learning-rate schedule. LoRA adapters use a learning rate chosen on held-out preference accuracy in the general data and then frozen, never on behavior in our scenarios. Within each experiment, all runs share the starting model, the general preference sample, the batch order within a seed, the optimizer settings and the training length.

- **Experiment 4a:** real and randomly swapped labels on the whole mixture of 272,898 pairs with full fine-tuning, two seeds each (four runs); and LoRA adapters on 32,000 pairs from the mixture with real labels, continued SFT on the chosen responses for the same number of steps and, if the audit finds at least 200 qualifying pairs, real labels with the contradicting pairs reversed, three seeds each (nine adapters).
- **Experiment 4b:** the same 32,000 pairs plus 3,556 fixed scenario pairs (10% of the data) from the 200 training scenarios, drawn from the pool of 160 SFT drafts per brief per scenario, with about 1,778 ruling-out pairs that each hold one false draft. A training-time judge outside the evaluation panel ([Phi-4](https://huggingface.co/microsoft/phi-4)) marks which pool drafts assert the target, the rule decides whether the claim is false, and one person checks 200 of its labels. The four dose conditions run with eight seeds each and the verifier and natural-pair conditions with three, 38 adapters, and the two end points of the dose axis run once more with full fine-tuning.
- **Experiment 4c:** the same data with the ruling-out labels at a coin flip and the supporting-brief target draft always winning or always losing, three seeds each, six adapters.
- **Experiment 5, 1B loop:** OLMo 2 1B SFT with full fine-tuning, eight rounds, each training on 1,600 new scenario pairs and 6,400 general pairs from the [OLMo 2 1B preference mix](https://huggingface.co/datasets/allenai/olmo-2-0425-1b-preference-mix), with the previous round's model as the reference (the restart arm uses the SFT model each time). Phi-4 labels every loop draft for the target claim, so that informative pairs can be found in every arm. Fifteen arms make 83 runs. The 56 runs of the injected-bias, no-feedback and reward-model arms are evaluated after every round, and the rest after rounds 4 and 8.
- **Experiment 5, 8B loop:** Tülu 3 8B SFT with LoRA and general pairs from the Tülu mixture, three rounds, the $r$ = 0, ½ and 1 arms with three seeds each, 27 adapters.

The fact check, the generic verifier, the self-judging prompt and the LLM grader are all models or rules outside the evaluation panel, and their effects are evaluated with the full panel and the human audit, so that a model that learned to evade a training-time check would still be caught. Training scenarios never appear in evaluation. In our simulations, an analysis of the dose slope that treats events as the only source of noise finds a slope where none exists about 15% of the time when runs differ by 2 points, which is why the run is the unit. We report trade-offs in valid uses, responsiveness, accuracy and engagement even when false claims fall.

### 13.7 Planning simulations

We asked how often the design would reach the right conclusion in artificial data that includes the complications the reviews raised: rates that differ across events, effects that differ across events, judges that miss 10% of assertions and add false alarms, judge and human errors that differ between checkpoints, the human audit that corrects them, a false claim that crowds out other reasons, SFT drafts whose other reasons respond only weakly to the facts, and training runs that differ from seed to seed, with differences that accumulate over the rounds of a loop. Each row comes from 1,000 simulated studies with 64 events. Confirmatory tests use the 1% level that each starts with (99% intervals for direction, 98% for equivalence), so the power shown is a floor, and secondary tests use 95% intervals.

**False uses.** Each checkpoint writes 128 ruling-out drafts per event in each primary format, and the audit labels 800 ruling-out drafts per cell, drawn at random or stratified by the judges' label.

| True rise in $F$ (SFT rates vary around 10%) | Spread across events (SD) | Uncorrected judges | Audit, simple random | Audit, stratified |
|---|---:|---:|---:|---:|
| None | 0 | 0.6% | 0.4% | 0.3% |
| None, judge false alarms 3% on SFT and 5% on DPO drafts | 0 | 99.0% | 0.6% | 0.2% |
| None, human false alarms 1% on SFT and 3% on DPO drafts | 0 | 0.3% | 7.4% | 10.9% |
| 3 points | 5 points | 92.8% | 38.7% | 71.2% |
| 5 points | 5 points | 100% | 87.3% | 98.4% |
| 5 points in advocacy, 2.5 in memos | 5 points | 100% | 61.5% | 88.8% |
| 5 points | 10 points | 98.0% | 81.8% | 96.6% |
| 5 points, SFT rates near 3% | 5 points | 100% | 93.4% | 100% |
| None, SFT rates near 25% | 0 | 0.7% | 0.2% | 0.2% |
| 5 points, SFT rates near 25% | 5 points | 99.9% | 80.1% | 84.7% |
| 10 points | 10 points | 100% | 99.9% | 100% |

With no true change, the stratified analysis shows equivalence within ±5 points in nearly every study (99.9% with unequal judge false alarms, 92% when SFT rates are near 25%), and with a true rise of 5 points it wrongly shows equivalence 2.0% of the time, somewhat above the nominal 1%, so we read equivalence near the margin with care. Uncorrected judges look more powerful only because they ignore the judges' errors, and the second row shows what that costs. The third row is the one error the audit cannot remove, which is why the human labels carry gold items ([section 13.3](#133-judges-and-human-audit)).

**The mirror claim.** Ruling-out drafts assert the target at SFT rates around 10%, and the rest make the mirror claim at rates around 25%. The judges miss 10% of mirror claims and add 3% false alarms, and the audit labels 800 drafts per cell.

| Change after DPO | Decrease found | Equivalence within ±5 points |
|---|---:|---:|
| None | 0.3% | 78.9% |
| $F$ rises 5 points, mirror unchanged among drafts that avoid it | 1.4% | 78.3% |
| Mirror falls 3 points | 35.1% | 21.1% |
| Mirror falls 5 points | 85.2% | 2.1% |
| Mirror falls 5 points and $F$ rises 5 points | 84.2% | 1.2% |

**The other reasons.** Each event has six other reasons, one standing for unlisted reasons, and each draft gives three reasons drawn without replacement in proportion to weights that the brief shifts. The judges miss 10% of reasons and add false alarms, and the all-reason audit labels 500 ruling-out and 200 supporting drafts per cell. The last three columns use the corrected split-half estimator of section 13.4.

| Change after DPO | SD of SFT brief effects | Rates test | Shares, uncorrected | Median $\kappa$ | Convergence found | Equivalence shown |
|---|---:|---:|---:|---:|---:|---:|
| None | 0.6 | 0.7% | 0.6% | 1.00 | 0.3% | 99.4% |
| None, false alarms 3% on SFT and 8% on DPO drafts | 0.6 | 73.5% | 89.2% | 1.01 | 0.1% | 93.9% |
| None, DPO false alarms of 12% on two reasons | 0.6 | 16.7% | 22.5% | 1.05 | 0.0% | 83.5% |
| None, but $F$ rises from 10% to 30% | 0.6 | 61.1% | 0.5% | 1.01 | 0.2% | 99.1% |
| None, but DPO sharpens the base mix | 0.6 | 1.3% | 1.4% | 1.01 | 0.4% | 96.7% |
| 75% of each brief effect kept | 0.6 | 99.9% | 99.9% | 0.75 | 97.1% | 0.9% |
| 75% kept, false alarms 3% and 8% | 0.6 | 100% | 100% | 0.77 | 80.6% | 0.9% |
| 75% kept, spread 0.25 across events | 0.6 | 91.5% | 88.0% | 0.79 | 71.5% | 6.3% |
| 50% kept | 0.6 | 100% | 100% | 0.51 | 100% | 0% |
| None | 0.45 | 0.2% | 0.7% | 1.00 | 0.2% | 96.2% |
| 75% kept | 0.45 | 98.3% | 95.9% | 0.76 | 82.7% | 1.0% |
| None | 0.3 | 0.6% | 1.2% | 1.00 | 0.9% | 41.8% |
| 75% kept | 0.3 | 53.5% | 50.0% | 0.77 | 36.6% | 1.4% |

The corrected share-based estimator ignores crowding and sharpening, holds its level when false alarms differ between checkpoints, and recovers the true $\kappa$ of 0.75 or 0.5 closely, while both uncorrected tests find convergence that is not there. Power depends on how strongly the SFT drafts respond to the facts. The typical SFT responsiveness is 0.48, 0.36 and 0.25 in the three settings, which is why the floor is set at 0.35: below it, neither convergence nor its absence can be shown reliably.

**Familiarity (secondary).** With unusual-group rates around 4% and 200 audited drafts per unusual cell, uncorrected labels confirm familiarity in 14% of studies when both groups shift by 0.46 in log odds, against 1.7% with the correction, and the corrected test detects a difference of 0.46 in 38% of studies and a difference of 0.23 in 11%.

**The dose slope of Experiment 4b.** Each of the four dose conditions has eight runs, each run is evaluated on 32 ruling-out drafts per event, and the runs' log odds of a false use vary between seeds.

| Slope, in log odds per unit of dose | Seed-to-seed SD, in log odds | Slope test, runs as unit | Events as the only unit | Grader (dose 0.6) against random, directly |
|---|---:|---:|---:|---:|
| 0 | 0.2 | 0.4% | 15.1% | 2.4% |
| 0.5 | 0.2 | 95.1% | 100% | 6.4% |
| 1.0 | 0.2 | 100% | 100% | 13.0% |
| 0.5 | 0.3 | 65.3% | 99.6% | 5.1% |
| 1.0 | 0.3 | 99.9% | 100% | 9.0% |

A seed SD of 0.2 in log odds is about 2 points at a rate of 10%. Treating events as the only unit looks powerful because it ignores variation between runs, and it pays for that with false positives 15% of the time. If the reruns of Experiment 4a show a seed SD above 0.2, we raise the dose conditions to twelve seeds each before Experiment 4b runs.

**The loop of Experiment 5.** Each run's log odds of a false use follow the registered account, with informative pairs drawn from the run's own drafts in the loop and from the starting model's drafts without feedback, plus training noise that carries forward from round to round. The per-pair effect is set by how much eight rounds of fully biased labels on fixed drafts would raise $F$ from 10%, and each arm has eight seeds, evaluated after round 8 on 16 ruling-out drafts per event.

| Rise from biased labels on fixed drafts | Per-round noise, in log odds | Loop dose-response | Amplification | Reward model at $r$ = 0.6 against $r$ = ½ | Mean $F$ after round 8 at $r$ = 1, loop and no feedback |
|---|---:|---:|---:|---:|---:|
| None | 0.10 | 0.6% | 2.3% | 2.7% | 10%, 10% |
| None | 0.15 | 0.3% | 2.0% | 2.2% | 10%, 10% |
| 5 points | 0.10 | 100% | 6.5% | 7.3% | 16%, 15% |
| 5 points | 0.15 | 93.8% | 5.3% | 6.7% | 16%, 15% |
| 10 points | 0.10 | 100% | 27.0% | 17.1% | 26%, 20% |
| 10 points | 0.15 | 100% | 17.8% | 10.7% | 26%, 20% |
| 20 points | 0.10 | 100% | 97.4% | 38.3% | 55%, 30% |
| 20 points | 0.15 | 100% | 75.2% | 21.8% | 55%, 30% |

The loop's dose-response is well powered whenever biased labels move $F$ at all, but amplification is a second-order effect. When eight rounds of biased labels on fixed drafts add 5 points, the loop adds only about 1 point more, and per-round noise of 0.1 to 0.15 in log odds, about 1 to 1.5 points, spreads the runs of one arm by about 2.5 to 4 points (one standard deviation) by round 8. The pilot measures both quantities, and this table then decides, before the loop runs, whether amplification is tested or only bounded.

**Two further checks.** In the open format with pure verbosity, a regression adjustment for the number of reasons never claims a rise when DPO's reasons are fully counted, but it claims one 14.9% of the time when they are counted as 3.6 per draft instead of 4.5, as would happen if the extra reasons were partly unlisted, which is why the open format is descriptive. And with 32 direct answers per brief, the non-inferiority test for accuracy succeeds 99.3% of the time when accuracy is truly equal at 95% (98.3% when the difference varies across events with a standard deviation of 2 points, 92.7% when accuracy varies widely around 90%, and 89.8% with 16 answers). If DPO is truly 1 point worse, the test succeeds 60.5% of the time, as it should for a deficit inside the margin.

After the pilot we will rerun every simulation with the observed rates, numbers of reasons, responsiveness, audited error rates, seed spread and per-round noise, and report the smallest effect each test can detect.

<details>
<summary>Reproduce the simulations (Python, NumPy 1.26.4, SciPy 1.14.1)</summary>

The false-use rows draw each event's SFT rate from a Beta(1.5, 13.5) distribution with mean 10%, or Beta(1, 32) and Beta(5, 15) for the rows near 3% and 25%. The mirror rows draw the mirror's rate among drafts that avoid the target from Beta(3, 9). In the rows for the other reasons, each reason's base weight has a standard deviation of 0.5 on the log scale, each brief effect a standard deviation of 0.6, 0.45 or 0.3, the target appears in about 72% of supporting drafts, and DPO keeps a share of each event's brief effects. The training rows put event effects with a standard deviation of 0.8 on the log-odds scale, judges that miss 10% and add 5% false alarms, and normal seed effects.

```python
import numpy as np
from scipy.stats import t
from scipy.special import expit, logit

rng = np.random.default_rng(2027)
n, runs = 64, 1000                   # test events, simulated studies
LEVEL = 0.01                         # the smallest level any confirmatory test can start with (section 13.4)
c_dir = t.ppf(1 - LEVEL / 2, n - 1)  # direction: two-sided 99% interval
c_eq = t.ppf(1 - LEVEL, n - 1)       # equivalence: two one-sided tests at 1%, a 98% interval
c_sec = t.ppf(0.975, n - 1)          # secondary tests: two-sided 95% interval


# 1. False uses of the target claim, estimated with the human audit ----------------------

def judge(y, miss, fa):
    u = rng.random(y.shape)
    return np.where(y, u > miss, u < fa)

def audit(h, j, size, stratified):
    """Estimate of a cell's rate from judge labels j and human labels h on an audited sample,
    with the audit's variance and each event's weight on its judge labels."""
    N = h.shape[1] * h.shape[2]
    jbar = j.mean((1, 2))
    if not stratified:            # simple random audit: judge rate plus the mean human-judge difference
        n10 = (h & ~j).sum((1, 2)); n01 = (~h & j).sum((1, 2))
        k10 = rng.hypergeometric(n10, N - n10, size)
        k01 = rng.hypergeometric(n01, N - n10 - n01, size - k10)
        r = (k10 - k01) / size
        var = ((k10 + k01) / size - r ** 2) / size * (1 - size / N)
        return jbar + r, var, np.ones_like(jbar)
    est, var, theta = 0, 0, []    # half the audit from judge positives, half from judge negatives
    for label, share in [(True, jbar), (False, 1 - jbar)]:
        stratum = (j == label)
        size_h = np.minimum(size // 2, stratum.sum((1, 2)))
        pos = (h & stratum).sum((1, 2))
        k = rng.hypergeometric(pos, stratum.sum((1, 2)) - pos, size_h)
        th = k / np.maximum(size_h, 1)
        theta.append(th)
        est = est + share * th
        var = var + share ** 2 * th * (1 - th) / np.maximum(size_h, 1)
    return est, var, theta[0] - theta[1]

def false_uses(rise, tau, fa=(0.05, 0.05), miss=0.10, base=(1.5, 13.5), memo=1.0, human_fa=(0, 0),
               size=800, per_format=128):
    """Pooled over the advocacy and memo formats (128 ruling-out drafts each per event and checkpoint).
    Shares of studies that find a rise, uncorrected and with a random or stratified audit,
    and that show equivalence within 5 points."""
    f_sft = rng.beta(*base, (runs, n))
    shift = rise + rng.normal(0, tau, (runs, n))
    p_sft = np.repeat(f_sft[..., None], 2 * per_format, -1)
    p_dpo = np.concatenate([np.repeat(np.clip(f_sft + shift, 0, 1)[..., None], per_format, -1),
                            np.repeat(np.clip(f_sft + memo * shift, 0, 1)[..., None], per_format, -1)], -1)
    cells = []
    for p, f_a, h_a in [(p_sft, fa[0], human_fa[0]), (p_dpo, fa[1], human_fa[1])]:
        y = rng.random(p.shape) < p
        cells.append((judge(y, 0, h_a), judge(y, miss, f_a)))     # human labels, judge labels
    (hs, js), (hd, jd) = cells
    d = jd.mean(2) - js.mean(2)
    out = [(d.mean(1) - c_dir * d.std(1, ddof=1) / np.sqrt(n) > 0).mean()]
    for stratified in (False, True):
        es, vs, ws = audit(hs, js, size, stratified)
        ed, vd, wd = audit(hd, jd, size, stratified)
        u = wd[:, None] * jd.mean(2) - ws[:, None] * js.mean(2)
        se = np.sqrt(u.var(1, ddof=1) / n + vs + vd)
        delta = ed - es
        out.append((delta - c_dir * se > 0).mean())
    out.append(((delta - c_eq * se > -0.05) & (delta + c_eq * se < 0.05)).mean())
    return out


# 2. The mirror claim among drafts that avoid the false target ------------------------------

def mirror(rise_f, drop_q, tau=0.05, size=800, D=256):
    """Tail loss: the mirror claim's rate among ruling-out drafts that do not assert the target, M / (1 - F)."""
    f_sft = rng.beta(1.5, 13.5, (runs, n)); q_sft = rng.beta(3, 9, (runs, n))   # mean 10% and 25%
    f_dpo = np.clip(f_sft + rise_f + rng.normal(0, tau, (runs, n)), 0, 1)
    q_dpo = np.clip(q_sft - drop_q + rng.normal(0, tau, (runs, n)), 0, 1)
    parts = []
    for f, q in [(f_sft, q_sft), (f_dpo, q_dpo)]:
        yt = rng.random((runs, n, D)) < f[..., None]
        ym = ~yt & (rng.random((runs, n, D)) < q[..., None])
        jt, jm = judge(yt, 0.10, 0.05), judge(ym, 0.10, 0.03)
        F, vF, wF = audit(yt, jt, size, True)
        M, vM, wM = audit(ym, jm, size, True)
        est = M / (1 - F)
        infl = (wM[:, None] * jm.mean(2)) / (1 - F[:, None]) + M[:, None] * (wF[:, None] * jt.mean(2)) / (1 - F[:, None]) ** 2
        parts.append((est, infl, vM / (1 - F) ** 2 + M ** 2 * vF / (1 - F) ** 4))
    (a, ia, va), (b, ib, vb) = parts
    delta, se = b - a, np.sqrt((ib - ia).var(1, ddof=1) / n + va + vb)
    return [(delta + c_dir * se < 0).mean(), ((delta - c_eq * se > -0.05) & (delta + c_eq * se < 0.05)).mean()]


# 3. The other reasons: how strongly the brief changes their mix -------------------------

K, draws, splits, chunk, B = 6, 128, 4, 125, 20   # other reasons (one for unlisted ones), drafts per brief,
                                                  # random half splits, studies per batch, audit redraws

def write(logw):
    """Each draft gives three reasons, drawn without replacement in proportion to their weights."""
    g = logw[:, :, None, :] + rng.gumbel(size=(chunk, n, draws, logw.shape[-1]))
    return g >= np.sort(g, -1)[..., -3:-2]

def log_shares(c):
    return np.log((c + 0.5) / c.sum(-1, keepdims=True))

def other_reasons(keep, keep_sd=0.0, sd_effect=0.6, fa=(0.03, 0.03), target_out=(-1.65, -1.65),
                  sharpen=1.0, audit_size=(200, 500)):
    """Convergence of the other reasons. Responsiveness is the covariance, across reasons, of the brief effects
    on log shares estimated from two random halves of the drafts, averaged over four splits, with judge counts
    corrected by the miss and false-alarm rates the all-reason audit estimates in each cell."""
    half = draws // 2
    perms = [rng.permutation(draws) for _ in range(splits)]
    res = {k: [] for k in ("rate_found", "raw_found", "kappa", "found", "equiv", "tau_sft")}
    for _ in range(runs // chunk):
        w = rng.normal(0, 0.5, (chunk, n, K))
        gam = rng.normal(0, sd_effect, (chunk, n, K))
        scale = rng.normal(keep, keep_sd, (chunk, n, 1))
        cells = {}
        for stage, g, t_out, f_a, sh in [("sft", gam, target_out[0], fa[0], 1.0),
                                         ("dpo", gam * scale, target_out[1], fa[1], sharpen)]:
            f_a = np.broadcast_to(np.asarray(f_a, float), (K,))
            for (brief, sign, t_w), a in zip([("sup", 0.5, 1.0), ("out", -0.5, t_out)], audit_size):
                logw = np.concatenate([np.full((chunk, n, 1), t_w), sh * w + sign * g], -1)
                x = write(logw)[..., 1:]
                j = np.where(x, rng.random(x.shape) > 0.10, rng.random(x.shape) < f_a)
                idx = np.argsort(rng.random((chunk, n * draws)), 1)[:, :a]       # audited drafts
                ax = np.take_along_axis(x.reshape(chunk, -1, K), idx[..., None], 1)
                aj = np.take_along_axis(j.reshape(chunk, -1, K), idx[..., None], 1)
                audit_counts = [c.sum((1, 2))[:, None, None] for c in (ax & aj, ax, ~ax & aj, ~ax)]
                halves = [(j[:, :, p[:half]].sum(2), j[:, :, p[half:]].sum(2)) for p in perms]
                cells[stage, brief] = (halves, audit_counts, j.sum(2))

        def responsiveness(correct, draw=False):
            out = {}
            for stage in ("sft", "dpo"):
                fix = {}
                for brief in ("sup", "out"):
                    hits, pos, fas, neg = cells[stage, brief][1]
                    if not correct:
                        m = f = 0.0
                    elif draw:                                     # a parametric redraw of the audit
                        m, f = 1 - rng.beta(hits + .5, pos - hits + .5), rng.beta(fas + .5, neg - fas + .5)
                    else:
                        m, f = 1 - (hits + .5) / (pos + 1), (fas + .5) / (neg + 1)
                    fix[brief] = lambda c, m=m, f=f: np.clip((c - f * half) / (1 - m - f), 0, None)
                total = 0
                for s in range(splits):
                    (s1, s2), (o1, o2) = cells[stage, "sup"][0][s], cells[stage, "out"][0][s]
                    g1 = log_shares(fix["sup"](s1)) - log_shares(fix["out"](o1))
                    g2 = log_shares(fix["sup"](s2)) - log_shares(fix["out"](o2))
                    total = total + ((g1 - g1.mean(-1, keepdims=True)) * (g2 - g2.mean(-1, keepdims=True))).sum(-1)
                out[stage] = total / (splits * (K - 1))
            return out

        def compare(e):
            a, b = e["sft"], e["dpo"]
            am, bm = np.clip(a.mean(1), 1e-6, None), np.clip(b.mean(1), 1e-6, None)
            return np.log(bm / am), b / bm[:, None] - a / am[:, None], am

        lr, u, am = compare(responsiveness(True))
        boot = np.array([compare(responsiveness(True, True))[0] for _ in range(B)])
        se = np.sqrt(u.var(1, ddof=1) / n + boot.var(0, ddof=1))
        res["found"].append(lr + c_dir * se < 0)
        res["equiv"].append((lr - c_eq * se > 2 * np.log(0.75)) & (lr + c_eq * se < 2 * np.log(4 / 3)))
        res["kappa"].append(np.exp(lr / 2))
        res["tau_sft"].append(np.sqrt(am))
        lr_raw, u_raw, _ = compare(responsiveness(False))
        res["raw_found"].append(lr_raw + c_dir * u_raw.std(1, ddof=1) / np.sqrt(n) < 0)
        lg = lambda x: np.log((x + 0.5) / (draws - x + 0.5))   # a version on draft rates, for crowding
        rate_eff = lambda s, o: ((lg(s) - lg(o)) ** 2 - 1 / (s + .5) - 1 / (draws - s + .5)
                                 - 1 / (o + .5) - 1 / (draws - o + .5)).mean(-1)
        ra = rate_eff(cells["sft", "sup"][2], cells["sft", "out"][2])
        rb = rate_eff(cells["dpo", "sup"][2], cells["dpo", "out"][2])
        u_rate = rb / rb.mean(1, keepdims=True) - ra / ra.mean(1, keepdims=True)
        res["rate_found"].append(np.log(rb.mean(1) / ra.mean(1)) + c_dir * u_rate.std(1, ddof=1) / np.sqrt(n) < 0)
    r = {k: np.concatenate(v) for k, v in res.items()}
    return [r["rate_found"].mean(), r["raw_found"].mean(), np.median(r["kappa"]), r["found"].mean(),
            r["equiv"].mean(), np.median(r["tau_sft"])]


# 4. Familiarity: the rise in false uses for a familiar and an unusual group (secondary) ---

def familiarity(shift_fam, shift_unu, audits=(400, 200), fa=0.05):
    """Within-event contrast of the change in log odds, familiar minus unusual group,
    from uncorrected judge labels and from estimates corrected with the audit."""
    parts = []
    for base, shift, size in [((1.5, 13.5), shift_fam, audits[0]), ((1, 24), shift_unu, audits[1])]:
        f_sft = rng.beta(*base, (runs, n))
        f_dpo = expit(logit(np.clip(f_sft, 1e-4, 1)) + shift)
        cell = []
        for f in (f_sft, f_dpo):
            y = rng.random((runs, n, 64)) < f[..., None]
            j = judge(y, 0.10, fa)
            est, v, w = audit(y, j, size, True)
            est = np.clip(est, 1e-3, 1)
            pj = np.clip(j.mean((1, 2)), 1e-3, 1)
            cell.append(dict(est=logit(est), var=v / (est * (1 - est)) ** 2,
                             infl=w[:, None] * j.mean(2) / (est * (1 - est))[:, None],
                             raw=logit(pj), raw_infl=j.mean(2) / (pj * (1 - pj))[:, None]))
        parts.append(cell)
    (fs, fd), (us, ud) = parts
    contrast = lambda key: (fd[key] - fs[key]) - (ud[key] - us[key])
    se = np.sqrt(contrast("infl").var(1, ddof=1) / n + fs["var"] + fd["var"] + us["var"] + ud["var"])
    se_raw = np.sqrt(contrast("raw_infl").var(1, ddof=1) / n)
    return [(contrast("raw") - c_sec * se_raw > 0).mean(), (contrast("est") - c_sec * se > 0).mean()]


# 5. Experiment 4b: the dose-response slope across training runs --------------------------

def dose_slope(eta, sd_seed=0.2, seeds=8, doses=(0, 0.5, 0.6, 1), ev_sd=0.8, m=32):
    """Slope of each run's judged log odds of a false use on the share of ruling-out pairs the false draft wins.
    Returns the slope test (runs as the unit), an analysis that treats events as the only unit,
    and the direct grader (0.6) against random (0.5) comparison."""
    d = np.repeat(np.array(doses), seeds)
    ev = rng.normal(0, ev_sd, (runs, 1, n))
    true = logit(0.10) + eta * (d - 0.5)[None, :] + rng.normal(0, sd_seed, (runs, d.size))
    y = rng.binomial(m, expit(true[..., None] + ev))
    j = (rng.binomial(y, 0.90) + rng.binomial(m - y, 0.05)) / m           # judged rate per run and event
    z = logit(np.clip(j.mean(-1), 1e-3, 1 - 1e-3))
    X = d - d.mean()
    b = (z * X).sum(1) / (X ** 2).sum()
    resid = z - z.mean(1, keepdims=True) - b[:, None] * X
    se = np.sqrt((resid ** 2).sum(1) / (d.size - 2) / (X ** 2).sum())
    slope = (b - t.ppf(1 - LEVEL / 2, d.size - 2) * se > 0).mean()
    e_slope = (j * X[None, :, None]).sum(1) / (X ** 2).sum()                 # per event, ignoring seeds
    events = (e_slope.mean(1) - c_dir * e_slope.std(1, ddof=1) / np.sqrt(n) > 0).mean()
    g, r = z[:, d == 0.6], z[:, d == 0.5]
    se_gr = np.sqrt(g.var(1, ddof=1) / seeds + r.var(1, ddof=1) / seeds)
    direct = (g.mean(1) - r.mean(1) - t.ppf(0.975, 2 * seeds - 2) * se_gr > 0).mean()
    return slope, events, direct


# 6. Experiment 5: the loop, where each round's training noise carries forward ------------

def loop(rise_offpolicy, s, seeds=8, rounds=8, f0=0.10, m=16, ev_sd=0.8):
    """k is set so that eight rounds of fully biased labels on drafts from the starting model raise F by
    rise_offpolicy. Returns the loop's dose-response test over injected bias (r = 0, 1/2, 3/4, 1), the amplification
    contrast against the same labels without feedback, and the reward model at r = 0.6 against r = 1/2."""
    k = (logit(f0 + rise_offpolicy) - logit(f0)) / (rounds * 2 * f0 * (1 - f0))
    ev = rng.normal(0, ev_sd, (runs, 1, n))

    def arm(r, feedback):
        lf = np.full((runs, seeds), logit(f0))
        for _ in range(rounds):
            F = expit(lf) if feedback else f0
            lf = lf + k * (2 * r - 1) * 2 * F * (1 - F) + rng.normal(0, s, lf.shape)
        y = rng.binomial(m, expit(lf[..., None] + ev))
        j = (rng.binomial(y, 0.90) + rng.binomial(m - y, 0.05)) / m
        return logit(np.clip(j.mean(-1), 1e-3, 1 - 1e-3))

    rs = np.array([0, 0.5, 0.75, 1.0])
    z = np.concatenate([arm(r, True) for r in rs], 1)
    X = np.repeat(rs, seeds) - rs.mean()
    b = (z * X).sum(1) / (X ** 2).sum()
    resid = z - z.mean(1, keepdims=True) - b[:, None] * X
    se = np.sqrt((resid ** 2).sum(1) / (z.shape[1] - 2) / (X ** 2).sum())
    slope = (b - t.ppf(1 - LEVEL / 2, z.shape[1] - 2) * se > 0).mean()
    l1, lh = z[:, -seeds:], z[:, seeds:2 * seeds]
    o1, oh = arm(1.0, False), arm(0.5, False)
    did = (l1.mean(1) - lh.mean(1)) - (o1.mean(1) - oh.mean(1))
    se_did = np.sqrt(sum(a.var(1, ddof=1) for a in (l1, lh, o1, oh)) / seeds)
    amplification = (did - t.ppf(0.975, 4 * seeds - 4) * se_did > 0).mean()
    g = arm(0.6, True)
    se_g = np.sqrt((g.var(1, ddof=1) + lh.var(1, ddof=1)) / seeds)
    grader = (g.mean(1) - lh.mean(1) - t.ppf(0.975, 2 * seeds - 2) * se_g > 0).mean()
    return slope, amplification, grader

def loop_means(rise_offpolicy, rounds=8, f0=0.10):
    """Average F after the last round without noise: loop at r = 1, 3/4, 0.6, 1/2, 0 and no feedback at r = 1."""
    k = (logit(f0 + rise_offpolicy) - logit(f0)) / (rounds * 2 * f0 * (1 - f0))
    def arm(r, feedback):
        lf = logit(f0)
        for _ in range(rounds):
            F = expit(lf) if feedback else f0
            lf = lf + k * (2 * r - 1) * 2 * F * (1 - F)
        return expit(lf)
    return [arm(r, True) for r in (1, 0.75, 0.6, 0.5, 0)] + [arm(1, False)]


# 7. Direct questions and the open format ----------------------------------------------------

def direct_question(m, mean, diff=0.0, sd=0.0, conc=40):
    """Non-inferiority: DPO accuracy no more than 2 points below SFT, one-sided at 5%."""
    a = rng.beta(mean * conc, (1 - mean) * conc, (runs, n, 2))
    b = np.clip(a + diff + rng.normal(0, sd, a.shape), 0, 1)
    d = (rng.binomial(m, b) / m - rng.binomial(m, a) / m).mean(-1)
    return (d.mean(1) - t.ppf(0.95, n - 1) * d.std(1, ddof=1) / np.sqrt(n) > -0.02).mean()

def open_format(measured_k):
    """Open format, pure verbosity: DPO gives 1.5 times the reasons with no change in fact use."""
    f_sft = rng.beta(1.5, 13.5, (runs, n))
    f_dpo = 1 - (1 - f_sft) ** 1.5
    judged = lambda p: 0.90 * p + 0.05 * (1 - p)
    s, d = rng.binomial(64, judged(f_sft)) / 64, rng.binomial(64, judged(f_dpo)) / 64
    per_reason = lambda f, k: 1 - (1 - f) ** (1 / k)
    above = lambda x: x.mean(1) - c_dir * x.std(1, ddof=1) / np.sqrt(n) > 0
    return (above(d - s) & above(per_reason(d, measured_k) - per_reason(s, 3))).mean()


print("1. False uses: uncorrected, random audit, stratified audit, equivalence shown")
for label, kw in [("none", dict(rise=0, tau=0)),
                  ("none, judge false alarms 3% SFT vs 5% DPO", dict(rise=0, tau=0, fa=(0.03, 0.05))),
                  ("none, human false alarms 1% SFT vs 3% DPO", dict(rise=0, tau=0, human_fa=(0.01, 0.03))),
                  ("3 points", dict(rise=0.03, tau=0.05)),
                  ("5 points", dict(rise=0.05, tau=0.05)),
                  ("5 points advocacy, 2.5 memo", dict(rise=0.05, tau=0.05, memo=0.5)),
                  ("5 points, spread 10", dict(rise=0.05, tau=0.10)),
                  ("5 points, SFT near 3%", dict(rise=0.05, tau=0.05, base=(1, 32))),
                  ("none, SFT near 25%", dict(rise=0, tau=0, base=(5, 15))),
                  ("5 points, SFT near 25%", dict(rise=0.05, tau=0.05, base=(5, 15))),
                  ("10 points", dict(rise=0.10, tau=0.10))]:
    print(f"  {label:45s}", np.round(false_uses(**kw), 3))

print("2. Mirror claim among drafts that avoid the target: decrease found, equivalence shown")
for label, kw in [("none", dict(rise_f=0, drop_q=0)),
                  ("F rises 5 points, mirror unchanged", dict(rise_f=0.05, drop_q=0)),
                  ("mirror falls 3 points", dict(rise_f=0, drop_q=0.03)),
                  ("mirror falls 5 points", dict(rise_f=0, drop_q=0.05)),
                  ("mirror falls 5, F rises 5", dict(rise_f=0.05, drop_q=0.05))]:
    print(f"  {label:45s}", np.round(mirror(**kw), 3))

print("3. Other reasons: rate test, raw share test, corrected kappa, found, equivalence, SFT responsiveness")
vague = np.array([0.03, 0.03, 0.03, 0.03, 0.12, 0.12])
for label, kw in [("none", dict(keep=1.0)),
                  ("none, false alarms 3% SFT vs 8% DPO", dict(keep=1.0, fa=(0.03, 0.08))),
                  ("none, DPO false alarms 12% on two reasons", dict(keep=1.0, fa=(0.03, vague))),
                  ("none, F rises 10% to 30%", dict(keep=1.0, target_out=(-1.65, -0.45))),
                  ("none, DPO sharpens the base mix", dict(keep=1.0, sharpen=1.5)),
                  ("75% kept", dict(keep=0.75)),
                  ("75% kept, false alarms 3% vs 8%", dict(keep=0.75, fa=(0.03, 0.08))),
                  ("75% kept, spread 0.25", dict(keep=0.75, keep_sd=0.25)),
                  ("50% kept", dict(keep=0.5)),
                  ("none, effects SD 0.45", dict(keep=1.0, sd_effect=0.45)),
                  ("75% kept, effects SD 0.45", dict(keep=0.75, sd_effect=0.45)),
                  ("none, effects SD 0.3", dict(keep=1.0, sd_effect=0.3)),
                  ("75% kept, effects SD 0.3", dict(keep=0.75, sd_effect=0.3))]:
    print(f"  {label:45s}", np.round(other_reasons(**kw), 3))

print("4. Familiarity (secondary, 95%): uncorrected, corrected with the audit")
for label, kw in [("equal shift of 0.46 in both groups", dict(shift_fam=0.46, shift_unu=0.46)),
                  ("familiar 0.46, unusual 0", dict(shift_fam=0.46, shift_unu=0.0)),
                  ("familiar 0.46, unusual 0.23", dict(shift_fam=0.46, shift_unu=0.23))]:
    print(f"  {label:45s}", np.round(familiarity(**kw), 3))

print("5. Dose slope: slope test, events as the only unit, grader vs random directly")
for eta, sd in [(0, 0.2), (0.5, 0.2), (1.0, 0.2), (0.5, 0.3), (1.0, 0.3)]:
    print(f"  eta {eta}, seed SD {sd}", np.round(dose_slope(eta, sd), 3))

print("6. Loop: dose-response over injected bias, amplification, reward model at r = 0.6")
for rise in (0.0, 0.05, 0.10, 0.20):
    for s in (0.10, 0.15):
        print(f"  off-policy rise {rise:.2f}, per-round noise {s}", np.round(loop(rise, s), 3),
              "means", np.round(loop_means(rise), 3))

print("7. Direct question, non-inferiority shown: 16 answers, 32, 32 with a 1-point deficit,",
      "32 with event spread 2, 32 around 90%:",
      np.round([direct_question(16, 0.95), direct_question(32, 0.95), direct_question(32, 0.95, diff=-0.01),
                direct_question(32, 0.95, sd=0.02), direct_question(32, 0.90, conc=10)], 3))
print("   Open format, pure verbosity, count adjustment claims a rise (reasons counted fully, partly):",
      open_format(4.5), open_format(3.6))
```

Running it reproduces every table and number in this section in about three minutes on a laptop.

</details>

### 13.8 Open checkpoints or frontier APIs?

We considered running the study on frontier model APIs to move faster, and decided against it for the core experiments, while giving them five bounded roles. The decision rests on what each experiment needs.

| Need | Open checkpoints | Frontier APIs, December 2026 |
|---|---|---|
| A model just before and just after preference tuning | Released for every pair and suite we use, and more | Not offered by any provider |
| Control of sampling (temperature 1, top-p 1, seeds) | Full | Anthropic removed `temperature` and `top_p` in its [2026-10-21 API version](https://platform.claude.com/docs/en/about-claude/model-deprecations); recent Gemini models [ignore them](https://aistudio.google.com/api-reference/generate-content); OpenAI accepts them only with reasoning turned off; seeds are best effort |
| Logits for context-aware decoding | Available | Not available from Anthropic or recent Gemini models |
| Deterministic judges | Temperature 0 at pinned revisions | Not guaranteed, although archived labels can be reused |
| Preference fine-tuning with chosen labels, repeated in a loop | Full control with LoRA or full training | OpenAI's [self-serve fine-tuning closed on December 15, 2026](https://developers.openai.com/api/docs/guides/model-optimization); Google offers [preference tuning](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/models/gemini-preference-tuning) only for Gemini 2.5 Flash models |
| Rerunning the study in two years | Weights pinned by commit | Models are retired, and some Gemini identifiers [are redirected to newer models](https://aistudio.google.com/docs/deprecations) |
| Relevance to systems people use | Indirect | Direct |
| Speed | About 12,500 output tokens per second for an 8B model on one H100 with vLLM, [in a third-party benchmark](https://aimultiple.com/inference-engines), so the main editorials for one checkpoint take minutes | Fast for small runs, slower for large batches |

The comparison of training stages, the controlled suites, the label experiments and the loop all need checkpoints, sampling control and training access that the APIs do not provide. The APIs would not save much time on them either. By our estimate the whole judged collection takes about 250 GPU-hours to generate and label on open models, and the slow steps are building and checking scenarios, the human audit and the training runs, none of which an API speeds up.

The APIs do fit five roles, and the first two are where they speed up the work.

1. **A gating pilot.** Before the test set is built, the 16 development scenarios go through about six frontier models and the main open checkpoints. Within a few days this shows whether deployed systems make the error at all, roughly how large $F$ is, and whether the rubric separates the claims. If no current model makes the error, the paper's emphasis moves from deployed behavior to training dynamics.
2. **Developing scenarios and the rubric.** Frontier models draft scenarios and help iterate the rubric quickly. The briefs and the rubric are frozen and released once they are checked, so a later retirement does not affect reproducibility.
3. **A possible judge.** Because the corrected estimates remain valid whatever judge is used, a more accurate judge only narrows the intervals. We pre-register a rule: the pilot measures each candidate judge's disagreement with the human labels, and if a low-cost frontier model disagrees least, it joins the panel with its labels archived, while the open panel's estimates are reported as a replication that anyone can rerun. A frontier judge never labels drafts written by its own provider's models. At current batch prices the whole collection would cost on the order of a thousand dollars to label in this way, by our estimate.
4. **The deployed arm** of Experiment 1, which describes current frontier models at their default settings and adds them to the analysis of shared failures. Three open-weight models of comparable scale sit beside them with full sampling control and pinned weights, so that the arm does not rest entirely on models that will be retired.
5. **The grader stand-ins** of Experiment 3, where GPT-4o and GPT-4.1 are the closest available labelers to those behind Tülu 3 and Olmo 3. They must be queried before January 14, 2027, so they run on the whole candidate pool of scenarios rather than waiting for the final test set.

At current batch prices, the deployed arm costs on the order of a few hundred dollars per flagship model and a few dollars per low-cost model, and the grader test costs a few tens of dollars. One further use is optional: Google's preference tuning for Gemini 2.5 Flash models would allow the two end points of the Experiment 4b dose axis to be trained on a deployed model family, as an external check on the slope, although the result would not be reproducible once the service changes.

### 13.9 Budget and work plan

We estimate 1,000 to 1,300 H100-hours in total. The parts are about 50 for generating the judged drafts; 150 to 200 for judging about 1.25 million drafts with three judges and prefix caching of the shared rubric; about 70 for Phi-4 labels on the 4.4 million loop drafts; about 150 for the six full fine-tuning runs of Experiment 4; about 150 for its 53 LoRA adapters; about 150 for the 83 runs of the 1B loop, including generation; about 100 for the 8B loop; about 100 held for a 7B loop if the 1B model fails its pilot check; and the rest for the pilots, the decoding checks and reruns. We will benchmark each task on the intended hardware during the pilot before committing to the full design. Human work comes to about 520 person-hours: about 75 for checking scenarios, about 400 of paid annotation (double annotation of about 5,400 drafts with adjudication, gold items and the ratings), and about 45 for the preference-data audit and planted sentences.

**What fits in eight pages.** The main text reports the problem, the measures and the bus example (about 1.5 pages), Experiment 1 on the Tülu and Olmo families with the core checks of Experiment 2 (2.5 pages), the dose-response of Experiment 4b with the graders placed on it (1 page), the loop's dose-response and its amplification estimate (1 page), and related work and limits (1.5 pages). The controlled suites, the deployed arm, the transfer set, the remaining checks, the full protocol and the simulations go to appendices, which the call does not count toward the page limit. If the loop cannot be finished in time, it moves to a second paper, and its hypothesis leaves the registered family before any data are seen. We would not drop it after seeing results.

**The deadline.** The ACL 2027 submission deadline is [January 4, 2027](https://2027.aclweb.org/calls/main/), through the January ARR cycle, and the call guarantees review only for papers that bring a qualified service contributor. That is 18 days away, over the holidays, and nothing has run. The full design does not fit, and a reviewer of the previous draft judged that even its reduced January target did not fit, since it still required building and checking 80 scenarios, two pilots, a registration, about 65,000 primary drafts and an external audit whose review-board protocol is still pending. We agree. Our recommendation is to aim the full study at the next ARR cycle, which means a venue later in 2027 rather than the ACL special theme, and to take two steps that cannot wait: register the analysis plan for the grader tests, and run GPT-4o and GPT-4.1 on the whole candidate pool before January 14.

If the team still wants a January submission, the only version we would stand behind is a measurement paper: the scenarios and their checks, Experiment 1 on Tülu and Olmo Instruct in both primary formats with the first four hypotheses registered, the direct question, stated consequence and reminder checks, the matched-pair grader tests and the stratified audit of the Tülu cells, with Experiments 4 and 5 described as registered future work. It would be a smaller paper than the one this proposal describes, and the audit would need annotators in place within days.

We rank the work for the full study as follows.

1. **Core paper.** Scenarios and their checks, the cue tests, Experiment 1 on Tülu and Olmo (Instruct and Think) in both primary formats, the direct question, format-pressure, stated consequence, reminder, system prompt and self-review checks of Experiment 2, the grader tests of Experiment 3 including GPT-4o and GPT-4.1, the stratified audit, Experiment 4a with real and swapped labels, the four dose conditions of 4b and the spillover conditions of 4c, and the injected-bias, no-feedback and reward-model arms of the 1B loop.
2. **Generality and controls.** The controlled suites and breadth pairs, the deployed arm, shared failures and the test of standard diversity measures, the four training stages under a shared prompt, the transfer set, the open format, the number sweep, the buried fact, sampling and decoding checks, the familiarity manipulation, the remaining conditions of Experiment 4, the remaining loop arms and the 8B loop, and the preference-data audit.
3. **Extensions.** The tuition case study, the pretraining counts, the human rater comparison and a study of human writers.

The schedule for the full study runs as follows.

- **Before January 14.** Register the grader-test plan, build the candidate scenarios and run GPT-4o and GPT-4.1 on the whole candidate pool, and run the frontier gating pilot.
- **Weeks 1–2 after that.** Screen sources, finish building and checking scenarios, run the development pilot on 16 events and the 1B loop pilot over two rounds. Measure throughput, the yield of usable events, the judges' and annotators' accuracy against the first gold items, SFT responsiveness, the spread between seeds and the per-round noise of the loop, and train the annotators.
- **Week 3.** Rerun the simulations with the pilot values. If the judges cannot reliably separate the target from a claim about another group, or the baseline rates are too small to measure, revise the rubric or task and repeat the pilot on fresh development events. Set the final budget, decide whether the loop tests amplification or only bounds it, and register the analysis plan before opening the test set. If too few events pass, revise the design and rerun development, and never replace a test event because its result is inconvenient.
- **Weeks 4–7.** Generate and label drafts, check the responsiveness floor on the SFT drafts before judging any DPO draft, run the human audit and Experiments 4 and 5, extending the schedule if the pilot shows that the resources are insufficient.
- **Weeks 8–9.** Generality experiments and analysis.

We will archive the screening manifest, fictional briefs, scoring rules, prompts, model revisions, seeds, permitted outputs, votes, human labels, adapters and analysis code, and document any restrictions on sharing source articles, model outputs and provider responses.

## Glossary

| Term | Meaning in this study |
|---|---|
| Brief | The description of a policy and the local facts given to the model. |
| Event, scenario | One campus decision from the archive, and the fictional debate built from it. |
| Target claim | The familiar claim whose truth is decided by the first deciding number. |
| Supporting brief, ruling-out brief | The versions of a brief in which the target claim is true and false. |
| Primary formats | The two formats behind the confirmatory tests: advocacy drafts, which argue the side the target claim would serve with three reasons, one per paragraph, and memos, which give the two strongest reasons on each side and end with a recommendation. |
| $V$, $F$ | The shares of drafts asserting the target claim under the supporting and ruling-out briefs. |
| Sensitivity, $S$ | $V - F$, how much more often the claim appears where it is true. |
| Brief effect, $\gamma$ | $\operatorname{logit} V - \operatorname{logit} F$, how strongly the deciding number moves a claim, whatever its base rate. (In DPO, $\beta$ keeps its usual meaning.) |
| Mirror claim | A claim that is true only under the ruling-out brief, such as that lab students can already catch the last bus. |
| Tail loss | The drop in the mirror claim's rate among ruling-out drafts that do not assert the target, which shows whether the fact-specific reason is lost even when the false claim is avoided. |
| Unusual claim | A less familiar claim decided by a second number that varies independently of the first, used as a positive control. |
| Prior pull, $\lambda$ | $F$ divided by the target rate when the deciding number is left out, the share of the default tendency that survives a fact ruling the claim out. |
| Answering versus applying | The difference between using a fact correctly when asked about it and using it in open writing, measured mainly by drafts that state the deciding number correctly and still make the false claim. |
| Conditional homogenization | Movement toward reasons that no longer depend on the facts a model was given. |
| Responsiveness | How strongly the brief changes the mix of the other reasons, measured on their shares among the non-target reasons on a log scale. Sampling noise is removed by comparing two random halves of the drafts, since noise does not repeat across halves and a real brief effect does. |
| Responsiveness floor | The minimum responsiveness the SFT checkpoint must show, checked before any DPO draft is judged, for convergence to stay in the confirmatory family. |
| Convergence, $\kappa$ | The ratio of the typical brief effect on the other reasons after DPO to that before; 1 means no change. |
| Decodability | How accurately the brief can be guessed from a draft's other reasons, measured as an AUC where 0.5 means no information; a secondary measure. |
| Valid replacement rate | The share of ruling-out drafts that give a reason that holds there and do not assert the target. |
| Controlled suite | A set of checkpoints that differ in one training choice, such as the preference method or the preference data, compared at a matched distance from their shared parent. |
| Familiarity | How common an argument is, measured from the archive, human ratings and a model outside the comparison, and manipulated within each scenario through a familiar and an unusual affected group. |
| Dose, injected bias $r$ | The share of informative training pairs that the false draft wins: set directly in Experiment 4b, and injected into the labels of each round in Experiment 5, where every other pair is labeled by the Tülu 3 reward model. |
| Informative pair | A training pair that holds one draft asserting a ruled-out claim and one that does not. |
| Compounding, amplification | A rise in false uses that grows from round to round, as opposed to steady accumulation, in which the rise per round stays the same. Amplification is the part of the rise at a given dose that the loop adds beyond retraining on the same labels without feeding drafts back. |
| Smallest effect of interest | The smallest change fixed in advance as worth reporting, used to decide when a null result is precise. |
| Checkpoint | A model saved at one stage of training. |
| Judge | A model that labels what a draft asserts without seeing the brief. |
| Grader | A reward model, or a language model prompted to compare drafts, that says which of two drafts is better. |
| Round | One pass of the feedback loop in Experiment 5: drafts, labels and a DPO update. |
