# Fewer topics or fewer ideas?

*Plan drafted December 26, 2026, after the author made this the main project. First target: ACL 2027, January 4. Fallback: ICML 2027 (abstract January 14, paper January 22). Not yet locked. All results below are exploratory.*

**Open for the author:** whether the study may read text after 2021 from papers other than Cornell once its rules are locked, and whether it may use all 11 papers. Until then, post-2021 text is read for Cornell only, and only Cornell, Dartmouth, Penn and UT Austin are used.

## The paper in three sentences

Studies of whether AI is narrowing what people write often measure how far apart texts are, on average, in an embedding space. In our pilot the mean barely moved when we removed sides independently across debates, but the effect depended on which sides disappeared together. We plan to evaluate a measure that compares pieces on the same question against human labels before applying it to opinion writing within the approved scope.

**Question:** when a diversity score falls, which narrowed: the topics, the positions, or the reasons? And did positions or reasons narrow after ChatGPT?

## What today's checks show

**1. The usual score missed most random losses of arguments.** 72 ideas from public debates, labelled by people. We removed half of them in three ways and kept the number of arguments the same (400 made-up corpora, MPNet embeddings).

| What disappeared | Usual score | How often it was noticed |
|---|---:|---:|
| Half the questions | -3.0% | 94% |
| One side of every question | -0.2% | 15% |
| Half the reasons on every side | 0.0% | 10% |
| Everything but one argument a question | -0.4% | 26% |

"Noticed" means below the 5th percentile of full corpora, so 5% is chance. MiniLM gives the same picture. The Vendi score reacts more (-26%, -6%, -3%, -11%) and always notices the full collapse, but one number cannot say whether questions or arguments went, and a shift of attention with no idea lost moves it by -8%. The earlier estimates of 0.4% for 18 questions and about 0.1% for 100 cover only the same-question contribution. Removing arguments can also move the distances between questions.

**Follow-up on public data.** In a separate 38-question ArgKP experiment, removing one side per question reduced mean MPNet distance by 0.00046 under fair assignment and 0.00892 when MiniLM coordinated the assignments across questions. One coordinate fitted to differences within 424 paraphrase pairs recovered the two sides from four distinct reasons on 79.2% of ArgKP trials with MPNet, versus 67.1% using full similarity and 80.4% with a sentiment-based coordinate. The sentiment result limits interpretation. See the [exploratory checks, failures and controls](checks/geometry/README.md). No change to article permissions or study locks.

**Adversarial review of viewpoint balance.** For a shift from two arguments per side to three on one side and one on the other, the share of opposing pairs falls from 4/6 to 3/6 either way. In simulated collections of 20 PERSPECTRUM test debates, mean within-question MPNet cosine distance detected the drop 86.9% of the time toward support and 27.0% toward opposition. With a separate balanced reference pair the rates were 64.5% and 64.7%. On 47 additional claims the corresponding rates were 72.6% and 51.2%, then 63.6% and 65.2%. The extreme reversal did not replicate consistently. A 516-article window check across the four permitted campuses provided no independent stance labels. See the [review, proof, figure and negative results](checks/geometry/review/README.md). No historical stance or training-effect claim is supported.

**2. A same-question measure sees it.** Comparing only pairs on the same question, a perfect reader reports drops of 33%, 33% and 100% for lost sides, lost reasons and full collapse, and -4% for lost questions. A reader that is wrong 20% of the time still notices all three losses every time.

**3. The same fall can mean different things.** Saved MiniLM embeddings, opinion pieces of 200 words or more without letters and editorials, 20 broad topics from clustering.

| Paper | Years compared | Change in score | From topic mix | At the same topic mix |
|---|---|---:|---:|---:|
| Cornell | 2016-18 to 2023-25 | -0.051 | -0.042 | -0.009 (-0.018 to +0.001) |
| Penn | 2014-16 to 2019-21 | -0.029 | +0.003 | -0.032 (-0.043 to -0.023) |
| UT Austin | 2014-16 to 2019-21 | -0.027 | +0.001 | -0.028 (-0.038 to -0.018) |
| Dartmouth | 2014-16 to 2019-21 | +0.004 | +0.010 | -0.006 (-0.017 to +0.004) |

Cornell's fall is mostly broad topics. Penn's and UT Austin's are not explained by broad topics (the same holds with 10 or 40). The score cannot say whether those pieces share narrower questions, arguments or only wording. Cornell's score fell by 2021 and has been level since, so its fall came before ChatGPT. Headline format and length look steady and do not explain it. Text after 2021 was read for Cornell only.

## What is already known, and what is left

| Paper | What it did | What it leaves open |
|---|---|---|
| [Embedding Cosine Measures Text Length](https://arxiv.org/abs/2611.21519) (Nov 2026) | Length can fake a trend. A shared news agenda also raises similarity | Says it does not resolve shared topic against shared voice. **The closest paper** |
| [EmbDivBench](https://arxiv.org/abs/2610.24888) (Oct 2026) | Tests 21 measures on known changes in Wikipedia topics | Only topics. No sides or reasons |
| [Argument Collapse](https://arxiv.org/abs/2606.01736) (June 2026) | Model essays repeat arguments far more than people do on a given debate | Whether this has reached real opinion pages |
| [Embeddings for Preferences](https://arxiv.org/abs/2605.08360) (May 2026) | Embeddings miss agreement and disagreement between two texts | What that does to a corpus score over time |
| [What and Whose Knowledge?](https://arxiv.org/abs/2510.04226) (Oct 2025) | Claim diversity in model answers | Human writing over time |

So we cannot claim to be first to question embedding diversity. We can claim, if a full reading of these papers agrees: the blind spot for arguments and its size, a measure that splits topics from positions and reasons, and the first look at argument diversity in real opinion pages across the arrival of ChatGPT.

## Design

**Part 1. Known changes (public data, no campus text).** ArgKP and PERSPECTRUM. All 21 EmbDivBench measures with their own code, four or more encoders, and the same tests with text length and wording changed while the ideas stay. This part stands whatever the newspapers show.

**Part 2. The measure.** A local model reads each piece alone and writes down the question, the side and the main reason. It then judges pairs without seeing any other judgment. We report three numbers: how often two pieces share a question, how often pieces on one question take different sides, and how often pieces on one side give different reasons. Reader mistakes are measured on human labels, checked for change over time, and carried into the intervals.

**Part 3. Eleven newspapers.** A fixed random sample from each paper and year, 2016 to 2026.
- **Main test:** the share of same-question pairs that differ in side or reason, after ChatGPT against before, each paper weighted equally.
- **"Arguments narrowed"** if the 95% interval is below zero. **"No narrowing larger than 5 points"** if it lies wholly above -5. Anything else is open.
- Cornell is for building. The rules are locked with a Git tag before text after 2021 from any other paper is read.
- **What could we have seen?** Replace a known share of real columns with ones a local model writes on the same question, and report the share at which the test would notice.
- It cannot show that AI caused anything, and it says nothing about any writer.

**Human check.** 120 pairs labelled by the author, about 60 to 90 minutes. Agent readers do the rest. Without this check, reviewers can say that the readers only agree with each other.

## What would stop us

| When | Check | If it fails |
|---|---|---|
| Dec 26, night | Reader against human labels on public arguments: balanced accuracy of at least 80% for side and 70% for reason | Try the larger local model, then drop reasons and keep sides |
| Dec 27, midday | Cornell gives enough same-question pairs, and two different models agree | Fewer, wider periods, or parts 1 and 2 with a smaller part 3 |
| Jan 2 | All results scored and stable | Send it to ICML and do not rush |

## Schedule

| Date | Work | Author |
|---|---|---|
| Dec 26, evening | Reader test and timing once Study Q frees the Mac. Cornell reading overnight | |
| Dec 27 | Part 1 in full. Cornell results. Lock the rules. Start the main reading at night | Approve the rules. Label 120 pairs |
| Dec 28 to 30 | Reading runs. Draft the first half | Away. Mac on and plugged in |
| Dec 31 to Jan 2 | Results, planted-column test, full draft | Read, question, revise |
| Jan 3 to 4 | Anonymize, check numbers, submit | Final say |

The reading is about 13,000 pieces. At 5 seconds each that is 18 hours, but this has not been timed.

## Limits to state in the paper

Student newspapers in one country. Two of them (Dartmouth and Penn) have not answered the permission request, so the main result is also given without them. Local 4 to 8 billion parameter readers, because article text stays on this machine. Topics in the third table above come from the same embeddings as the score, so they are a first look and the reader replaces them.

## Files

`checks/known_change.py`, `checks/better_measure.py`, `checks/mix_check.py`, `checks/cornell_first_look.py`, `checks/boring_causes.py`, with their output in `results/`.
