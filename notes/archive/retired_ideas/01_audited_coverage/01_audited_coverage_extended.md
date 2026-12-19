# Does an automatic matcher misstate how many more published arguments a model recovers when it is sampled more often?

> **In one sentence:** Coverage studies ask what share of human arguments a language model reaches as it writes more responses, letting an automatic matcher decide every match; we have people judge the event these curves count (does any of $k$ responses express this argument?) on the same responses, to measure whether the matcher misstates how much more a preference-tuned model gains from extra attempts than its parent.
>
> **The ML contribution, in one claim:** Human verdicts on the "any of $k$" event give an unbiased estimate of how much a matcher distorts a budget-dependent comparison between checkpoints, whatever the pattern of its errors, and a planning comparison built on measured reading times shows which way of reading (every response, a random subset, or up to the first verified match) buys the most precision per reader-hour.
>
> **What is already known:** Generated text has been compared with human ideas and viewpoints, people have judged whether a whole set of outputs covers references, and checker errors are known to move scores such as pass@k (Section 3). New here is the signed error that judging *meaning* adds to a comparison between checkpoints across budgets, estimated with a probability audit, and what reading for it costs.
>
> **How this differs from earlier routes:** This is the complete plan behind the [short report](01_audited_coverage.md). [Proposal 02](../02_causal_redistribution/02_causal_redistribution.md) trains models so that a DPO effect can be called causal, and [proposal 03](../03_conditional_arguments/03_conditional_arguments.md) borrows this audit for its labels. Because a coverage curve alone would restate known collapse results ([revised routes](../exploration/revised_routes.md)), this plan studies the matcher's distortion of a reported comparison, a concern plan [07](../07_pluralism_paradox/07_pluralism_paradox.md) shares.
>
> **Status:** Research proposal. No results yet. Numbers and figures marked "illustrative" are hypothetical, and every precision, power and cost figure comes from a planning script named where the figure appears, to be released with the analysis code.

## 1. A concrete puzzle from campus opinion pages

Campus opinion pages return to the same decisions year after year, such as whether to keep summer housing open. Between 2010 and 2024, 53 distinct articles in the seven campus extracts with full text mention summer housing or summer storage, and a rough keyword screen, which over-counts, finds storage or moving costs near the mention in 37 of them and cost or financial aid in 21. Writers who agree on such a policy often disagree on why it matters. One student may want summer rooms kept open because term-time financial aid ends before summer rent comes due, and another because private apartments are expensive. Only the first explains the policy through the timing of aid, and in this plan the two count as different arguments.

Suppose a researcher asks a language model for a hundred op-eds on the same decision and wants to know what share of the published arguments it reaches. The usual tool is a *coverage curve*: for each budget of $k$ sampled responses, the share of human arguments that at least one of the $k$ responses expresses. Nobody can read every response against every argument, so an automatic *matcher*, such as an embedding similarity threshold or a language-model judge, decides each match. Figure 1 shows why this is hard: the response a retriever ranks closest to the aid-timing argument shares its conclusion but gives the apartment-cost reason.

![Two illustrative housing responses ranked by retrieval. The first shares the conclusion, while the fifth also recovers the reason.](images/nearest-match.svg)
*Figure 1. The closest response can give a different reason (illustrative). A matcher that accepts the rank-1 response credits the model with an argument it did not make.*

Small errors of this kind grow with the budget, and they can grow differently for different models. Imagine that no response gives the aid-timing argument, our *target*, but the matcher accepts the apartment-cost reason whenever it appears. If that near miss appears in 5% of responses, the target is falsely credited 5% of the time with one attempt and 56% of the time with sixteen, so the matcher invents a gain of 51 percentage points from extra attempts. If it appears in 80% of responses, the target is credited from the start and the invented gain is only 20 points. Saved model versions, or *checkpoints*, can produce near misses at very different rates, because post-training narrows output diversity unevenly across stages and lineages (Karouzos et al., 2026) [1]. With the near miss in 80% of one checkpoint's responses and 5% of another's, one fixed matcher would misstate the difference between their gains by 31 points, although neither checkpoint ever expresses the target.

Published work assumes otherwise. PluralEval, which measures how well models cover viewpoints from Reddit discussions, checked its matcher on 100 class-balanced pairs, found 80% agreement with two annotators and mostly lenient disagreements, and concluded that because the leniency applies uniformly across models, relative comparisons remain unaffected (Mundada et al., 2026, Appendix A.5) [2]. The housing example shows how a fixed rule can fail to be uniform in effect, and this plan asks whether it does in practice and how cheaply that can be checked. Our setting differs from PluralEval's in corpus, models and matcher, so the main study tests the reasoning behind that conclusion rather than the published comparison itself, which only the optional re-audit in E7 could check.

## 2. Research question and hypotheses

The puzzle in Section 1 turns on one comparison that post-training studies often report: how much more coverage a model gains from extra attempts at one training stage than at another. We study that comparison in one released model family, Tülu 3 8B, whose supervised fine-tuning (SFT) checkpoint was trained on demonstrations and whose direct preference optimization (DPO) checkpoint was then trained on pairs of preferred and rejected responses (Lambert et al., 2024) [3].

### Primary question

For published arguments from campus opinion pages, does an automatic matcher misstate, by more than 5 percentage points, how much more coverage the Tülu 3 8B DPO checkpoint gains from 1 to 16 attempts than its SFT parent, compared with what blinded human readers find in the same responses?

### Sub-questions

1. How large is each checkpoint's own gain error, and do the two errors cancel?
2. Do accepted near misses or missed paraphrases drive the distortion?
3. Which way of reading (every response, a random 16 of them, or up to the first verified match) gives the most precision per reader-hour, and does stopping change what readers decide?
4. How much does the answer depend on which readers read?
5. Does the same reading correct other matchers, and does the result hold for another lineage (Olmo 3) and another genre (Reddit discussions)?

### Hypotheses and what would falsify them

| Hypothesis | Prediction | Result that would falsify it |
|---|---|---|
| **H1 (primary).** The matcher materially misstates the DPO-minus-SFT gain from 1 to 16 attempts. | The 95% interval for the mean distortion over the sampling frame (machine minus human) lies wholly beyond +5 or wholly beyond −5 points. | An interval wholly inside ±5 points (adequacy); one crossing a limit leaves H1 undecided. |
| **H2.** The matcher misstates at least one checkpoint's own gain, even where the errors partly cancel. | With a Bonferroni split, the 97.5% interval for the DPO or the SFT gain error lies wholly beyond ±5 points. | Both lie wholly inside ±5 points. |
| **H3.** Accepted near misses, not missed paraphrases, cause most of the distortion. | Correcting only false matches changes the mean contrast by more, in absolute size, than correcting only missed matches, whichever is corrected first. | The missed-match change is at least as large in either order. |
| **H4.** Stopping does not pay for this contrast. | With illustrative values the design rule of Section 6.5 ranks stopping with re-reading below a random 16 however much the distortion varies between events, and stopping without re-reading above it only if that spread exceeds about 13 points. | Replays at measured reader times (E5) rank stopping with re-reading above a random 16. |
| **H5.** Stopping does not shift the primary contrast. | Reading the same positions with stopping rather than completely changes the contrast by an amount whose 95% interval lies inside ±2 points. | That interval lies wholly beyond ±2 points; one crossing a limit leaves H5 undecided. |

H1 is the confirmatory test and H2 to H5 are secondary. The main study always reads completely, either every response or a random 16 of each pool, as the rule of Section 6.5 chooses, so H4 and H5 only say whether later audits could save time by stopping. If H1 holds, coverage studies of post-training need to audit the event they report.

## 3. What is known and what is missing

The hypotheses sit where two well-developed lines of work meet, so the gap is narrow and needs stating precisely.

**Coverage of human references.** Terwiesch et al. (2026) [4] measured how close growing generated pools came to 200 human product ideas (§4.3), and Yang et al. (2026) [5] compared model and human coverage at matched budgets, auditing 600 nearest-neighbor pairs (Appendices C.3 and F). Hu et al. (2026) [6] counted human solution strategies among sampled mathematics solutions (§4.4), Hayati et al. (2024) [7] asked how many distinct perspectives prompting can extract, and OvertonBench (Poole-Dayan et al., 2025) [8] validated a viewpoint-coverage score against 1,208 people. Argument mining credits a reference key point when any candidate matches it (Khosravani et al., 2024) [9] and compares such scores with human judgments in which annotators count how many references a whole set of generated summaries covers (Altemeyer et al., 2025, §3.5) [10]. These checks validate a matcher on pairs, single responses or one set at a time, but none asks how its errors change the gain between budgets.

**Checker errors in repeated sampling.** Minerva's authors judged about 30% of pass@256 successes resting on a single correct answer to be false (Lewkowycz et al., 2022, §4.2 and Appendix I.3) [11]. Stronger tests in EvalPlus lowered pass@k on code by up to 28.9% and changed the ranking of models (Liu et al., 2023) [12]. Checking the reasoning rather than the final answer changed comparisons between base and reinforcement-trained models (Wen et al., 2026, §3) [13], though such judges accept corrupted reasoning almost as often as clean (Taşaltı et al., 2026) [14], and RepliBench notes that a judge with a 5% false-positive rate gives an agent that never succeeds a pass@10 of about 40% (Black et al., 2025, Appendix D) [15]. People have also judged the set-level event across checkpoints: reading the answer-correct outputs of a base and a reinforcement-trained model on the hardest problems each solved, Yue et al. (2025, §3.1) [16] found a valid chain of reasoning for 24 of 25 GSM8K problems with the base model and 23 of 25 with the trained one. The mechanism in Section 1 is therefore known, and we do not claim it.

**Statistical tools.** The formula that turns a count of correct samples into an unbiased estimate of pass@k (Chen et al., 2021, §2 and Appendix A) [17] is the sample-based rarefaction formula of ecology (Colwell et al., 2004, eqs. 5 and 6) [18]. Inverse-probability weighting [19] and prediction-powered inference, which corrects an estimate built from automatic labels with a small human-labeled sample [20], in its stratified [21], active [22] and adaptive [23] forms, are the standard ways to combine cheap and expensive labels. Close precedents for parts of the audit are sampling content units for summary evaluation (Shapira et al., 2019) [24], unbiased comparisons from sampled judgments (Schnabel et al., 2016) [25] and reading costly inputs one at a time to settle a yes-or-no formula (Allen et al., 2013) [26].

**What is missing.** In code and mathematics a test or a final answer anchors the check, and the errors studied are mostly false successes. Argument matching is a judgment about meaning that errs in both directions, at rates that depend on what each checkpoint writes. We found no study that estimates the signed error such judgments add to a budget-dependent comparison between checkpoints, using a probability design whose unbiasedness does not depend on how the errors are related, and none that compares ways of reading for it at equal reader time.

**Contemporaneous work.** Three close papers made public on or after October 4, 2026 are listed without conceding novelty: Fetanat (2026) [27] finds that a judge-based Pass@32 barely moves while most code attempts become invalid, Lin et al. (2026) [28] audit the labels that most affect a downstream score, and Gao et al. (2026) [29] audit LLM annotations adaptively with bounds valid at any stopping time.

## 4. The machine learning contribution

Given that gap, the paper would contribute a measurement, a method with its precision worked out, and a resource:

- **A measurement of evaluator distortion.** How far a frozen claim-and-reason matcher moves the DPO-minus-SFT gain from 1 to 16 attempts, with a decision fixed in advance and each checkpoint's error reported.
- **An audit of the "any of $k$" event.** Readers judge the event the curve counts, on the responses the matcher judged, so the estimate is unbiased for the readers' protocol however the matcher's errors are related, and the same reading corrects any matcher that labels responses one at a time.
- **A rule for choosing how to read.** Counting every response gives each pool's value exactly, counting a random 16 buys more events, and stopping at the first verified match settles larger budgets at once but adds the noise of one random order; we give a rule for choosing among them at a fixed budget and check it with measured reading times.
- **A resource.** Frozen reference passages, adjudicated pools with natural near misses, witness quotations, reading times, and fully judged pools that serve as a pair-level test set for new matchers.

**Why it is niche.** The study concerns one comparison, one model family and one kind of reference (endorsed claims with reasons from campus opinion pages), and adequacy would not certify coverage levels, other budgets, single events or other matchers.

**Why it is broad.** Any evaluation that credits a system when one of $k$ outputs passes a fallible check (pass@k with a judge, viewpoint or idea coverage) has the same structure, so the audit, the design rule and the main warning all apply: a matcher's accuracy on single pairs does not show whether it preserves a comparison between models across budgets.

## 5. Key ideas in plain language

The contributions in Section 4 rest on six simple ideas, stated here with the least mathematics needed and then traced through one example.

### 5.1 Coverage counts an "any" event

Fix an event (one campus decision, such as summer housing at one school in one year) and a checkpoint $s$. Each published argument occurrence $j$ in the event's reference is a *target* with weight $w_j$, and the weights sum to one (on average, if targets are sampled; Section 6.1). Let $q_{sj}$ be the chance that one response from checkpoint $s$, under a fixed prompt and decoder, faithfully expresses target $j$. With $k$ independent attempts, the expected share of the reference recovered at least once is

$$
C_s(k)=\sum_j w_j\big[1-(1-q_{sj})^k\big].
$$

In words, each target contributes its weight times its chance of appearing at least once in $k$ tries; one response may express several targets, and a refused or truncated response still uses up an attempt. The plan studies the *gain* from extra attempts, $G_s=C_s(16)-C_s(1)$, and the *contrast* $\Gamma=G_{\text{DPO}}-G_{\text{SFT}}$: how much more DPO gains from attempts 2 to 16 than SFT.

### 5.2 Why small errors grow, and why a gain can move either way

A matcher that wrongly accepts a fraction $\alpha_{sj}$ of the responses that do not express target $j$, and misses a fraction $\beta_{sj}$ of those that do, behaves for that target as if its rate were

$$
\tilde q_{sj}=(1-\beta_{sj})\,q_{sj}+\alpha_{sj}\,(1-q_{sj}).
$$

In words, the matcher's curve is the true curve with each target's rate replaced by the rate at which the matcher says yes, so false acceptances raise coverage *levels* and missed paraphrases lower them. Their effect on a *gain* is not, because the gain for one target, $(1-q)-(1-q)^{16}$, rises with $q$ until about 0.17 and then falls. A rate of 0.8 gives a gain of 20 points and a rate of 0.2 gives 77, so a matcher that misses enough paraphrases to turn 0.8 into 0.2 inflates the gain by 57 points. Accuracy averaged over pairs cannot settle the question either. If the near miss of Section 1 appears in 80% of DPO responses and 5% of SFT responses, the matcher's accuracy over all pairs is 57.5%, as it is when the two rates are swapped, yet the first case misstates the contrast by −31 points and the second by +31. Measuring every target's rates means reading the pool, which is what the audit does.

### 5.3 A frozen pool and the subset formula

Generate $n=64$ responses per event and checkpoint and freeze them as a *pool*. If $c$ of them truly express a target, the chance that $k$ responses drawn at random from it include at least one is

$$
g_k(c)=1-\binom{n-c}{k}\Big/\binom{n}{k},\qquad 1\le k\le n,
$$

where the fraction is zero when $n-c<k$. The fixed-pool curve $U_s(k)=\sum_j w_j\,g_k(c_{sj})$ is the exact average over every subset of size $k$, and when the 64 responses are independent draws it is an unbiased estimate of $C_s(k)$ [17, 18]. The matcher's curve $\widetilde U_s(k)$ is the same formula with the matcher's count $\tilde c_{sj}$. This requires a matcher that labels each target and response on its own, because only then does a subset's verdict depend on nothing but which responses it contains.

### 5.4 Reading in random order, and stopping

The first $k$ responses of a uniformly random order are a uniformly random subset of size $k$, so a reader who checks them in order observes the event that $g_k$ averages. If the reader stops at the first response that expresses the target, the *witness*, every budget at or beyond its position is settled as "yes" (Figure 2). Reading to the witness or to position 16 saves the most on common targets and nothing on absent ones: on average a reader judges 16 responses for an absent target, 14.1 for one present once among 64 and 3.8 for one present sixteen times (`checks_identities.py`, part B).

![A witness at position 3 of a random order settles the verdicts for budgets 1, 4 and 8.](images/prefix-audit.svg)
*Figure 2. One verified match settles several budgets (illustrative). The witness at position 3 makes the budget-1 verdict "no" and the budget-4 and budget-8 verdicts "yes", and positions 4 to 8 need no judgment for this target.*

### 5.5 Estimating the distortion on the same responses

On frozen pools, the *distortion* $\Delta$ is the matcher's contrast minus the readers' contrast, both computed from the fixed-pool curves $U$. We write $\delta$ for its average over fresh pools, which is the same difference computed from the curves $C$. A *complete count*, in which readers judge every response in both pools for every target, gives $\Delta$ exactly for the selected targets under the readers' adjudicated verdicts. A cheaper route draws a uniformly random 16 of the 64 responses and has readers judge all of them. If $c$ of the 16 express a target, then

$$
\widehat G=\mathbf 1\{c>0\}-c/16
$$

is unbiased for that target's fixed-pool gain $g_{16}(c_{sj})-g_1(c_{sj})$, because the first term is the budget-16 event itself and the second averages the budget-1 event over all 16 positions (`interval_checks.py`, part A). Weighting these gains as the contrast weights coverage gives the readers' estimate $h$, and the matcher's verdicts on the same 16 responses give $m$. Then $\widehat\Delta=m-h$ is unbiased however the matcher's errors are related, provided a reader's verdict on a response does not depend on which others were drawn with it. Using the matcher's verdicts on the same responses, rather than its exact curve, cancels the luck of the draw wherever the two agree, the simplest form of prediction-powered inference [20].

### 5.6 The price of a random draw

A complete count gives the exact fixed-pool value, while a random 16 or a stopped reading gives a single draw around it. For a target present once among 64 DPO responses that the matcher misses, a complete count gives the exact budget-16 correction (readers minus matcher) of 0.25, while a random 16 gives 1 with probability 0.25 and 0 otherwise, adding a variance of 0.1875 (times the squared weight) in exchange for reading a quarter of the pool. Summed over an event's targets, this noise has a standard deviation of about 10 points for a random 16 and 12 for one stopped reading in the illustrative model of Section 6.5, against a 4-point spread of the true distortion between events, so a cheaper design wins only if it buys enough extra events to outweigh its noise.

### 5.7 A worked example

Take the aid-timing target with weight $1/15$ in its event (all numbers illustrative, `worked_example.py`). Among 64 DPO responses readers find 2 that express it, and the matcher accepts those 2 plus 4 apartment-cost near misses; among 64 SFT responses readers find 4, and the matcher accepts 3 of them. The readers' gains are $g_{16}(2)-g_1(2)=0.41$ for DPO and $0.63$ for SFT, so DPO gains 22 points *less* on this target, while the matcher's gains of 0.74 and 0.54 have DPO gaining 20 points *more*. The target's distortion of +43 points adds 2.8 points to the event's distortion.

## 6. Methods

The ideas in Section 5 become a study once we fix which arguments count, which models write, how readers and matchers judge, and how estimates become a decision.

### 6.1 Data

**Corpus.** Excluding Stanford, whose stored bodies are mostly truncated, the opinion-section extracts from seven campuses hold 36,518 articles from 2010 to 2024, and sampled bodies are checked against the live page, as the [shared protocol](../reference/shared_protocol.md) requires.

**Events and partitions.** An *event* is one institution, issue, decision and time window, such as a change to summer housing at one school in one academic year. An event enters the *frame*, frozen in month 1, if keyword and title searches find at least three eligible articles, each giving an endorsed claim with an explicit reason. Three *development* events, chosen for variety, train readers and tune the matcher. Four *pilot* events are then drawn at random, and the *main* events are a simple random sample of the rest. Inference is to that remainder, the frame without its development and pilot events.

**References and weights.** For each event, two readers independently extract every endorsed claim with its reason, and any condition the reason needs, from up to five randomly chosen eligible articles, and then adjudicate. Articles get equal weight within an event and arguments equal weight within an article. If an event has more arguments than the $J$ targets set in the pilot, $J$ are drawn with known probabilities and each weight is divided by its probability, so the drawn weights sum to one only on average and the event's value is an unbiased estimate of the value for all its arguments. A factual brief from news coverage, checked to state no target's reason, goes with each event.

**Privacy.** We release no bylines and only aggregate statistics about writers, and nothing in the study suggests that any identifiable student or article used AI.

### 6.2 Models and tools

**Checkpoints.** The Tülu 3 8B model card lists the base model `meta-llama/Llama-3.1-8B`, `allenai/Llama-3.1-Tulu-3-8B-SFT`, `allenai/Llama-3.1-Tulu-3-8B-DPO` (trained from that SFT checkpoint) and the final `allenai/Llama-3.1-Tulu-3-8B` [3]. SFT and DPO form the primary contrast, and the base and final pools get machine-only curves. The replication lineage is `allenai/Olmo-3-7B-Instruct-SFT` and `allenai/Olmo-3-7B-Instruct-DPO` (Team Olmo, 2025) [30]. All are pinned by commit.

**Generation.** vLLM on Stanford HAIC H100 GPUs samples at temperature 1.0 and top-p 1.0, with a 500-token cap and recorded seeds. The prompt gives the brief and asks for a campus op-ed of about 350 words, naming no position or reason, in each checkpoint's chat template. Each attempt is a separate call, because responses planned together are not independent draws (Wu et al., 2026) [31].

**Matchers.** The primary matcher, `Qwen/Qwen3-32B` with thinking disabled and temperature 0 (Yang et al., 2025) [32], reads the target's passage, a summary of its claim, reason and condition, the response and a rubric, and returns yes or no with a quotation; its prompt is frozen after tuning on development events. Three more matchers need no new reading (E6): `google/gemma-3-27b-it` with the same prompt (Gemma Team, 2025) [33], a threshold on the `Qwen/Qwen3-Embedding-8B` similarity between the target passage and a response's closest sentence (Zhang et al., 2025) [34], and a pipeline that retrieves the five responses in a subset closest to the target and passes them to the primary judge. The first three label each response on its own, as Section 5.3 requires. The pipeline's verdict depends on the rest of the subset, so its curve is estimated by rerunning it on random subsets.

**Reading.** Paid student readers use a web interface that shows one response at a time, hides the checkpoint and matcher verdicts, and logs verdicts, quotations and times.

### 6.3 Procedure

The study runs in the order of Figure 3, and every choice that could be tuned to the result is frozen before readers see main-study responses.

![Six steps from sampling events and freezing references to comparing the interval with the 5-point margin.](images/pipeline.svg)
*Figure 3. The method pipeline. References are frozen before any response is generated, and the matcher is frozen before any main-study response is read.*

1. **Prepare.** Freeze the frame, references and briefs; generate 64 independent responses per event and checkpoint, counting refusals and truncations as attempts; freeze the matcher on development events and store all four matchers' verdicts.
2. **Pilot and register.** Train and time readers on development pools, run E1 and E2, register the design (every response or a random 16), $T$ and $J$ (Section 6.5), and draw the main sample.
3. **Read (E3 and E4)** blind to checkpoint and in random order, finishing every event once started so that running out of time cannot decide which events count.
4. **Analyze and release** the estimates, the replays of E5, the pools, verdicts and logs, and the code, with the frame queries, inclusion probabilities, drawn subsets and orders, reader assignments, adjudication records and one command that rebuilds the primary interval from them.

### 6.4 Measurements

The measurements follow Section 5, computed per event $e$ and averaged over events with equal weight.

- **Curves and distortion.** The readers' and the matcher's curves for $k\in\{1,2,4,8,16\}$ (from a random 16, by the subset formula with $n=16$, which stays unbiased; `interval_checks.py`, part A), gains, contrasts and the distortion $\Delta_e$ of each event's frozen pools. The primary quantity is $\bar\delta$, its frame mean for fresh pools (Section 6.5). Each checkpoint's error $\varepsilon_{es}=\widetilde G_{es}-G_{es}$ is reported too, so that $\Delta_e=\varepsilon_{e,\text{DPO}}-\varepsilon_{e,\text{SFT}}$ and cancellation stays visible.
- **Error types (H3).** On the judged responses of every main event, correcting only the matcher's false matches changes the mean contrast by one amount and correcting only its missed matches by another. The two changes depend on which is corrected first, so H3 counts as supported only if the false-match change is larger in absolute size in both orders, and we report all four changes with intervals over events.
- **Cost and agreement.** Minutes per judgment, response and event, agreement before adjudication, confusions by type, and the shares adjudicated and left disputed.

### 6.5 Statistical analysis

One estimate per event and one interval over events turn these measurements into a decision.

**What is estimated.** Two quantities must be kept apart.

| Quantity | What varies | Assumptions | What it cannot show |
|---|---|---|---|
| **The study's pools:** $\bar\Delta$, the mean $\Delta_e$ over the $T$ frozen pools | Nothing with complete counts; otherwise the drawn 16 | Selected targets and adjudicated verdicts stand for the readers' protocol | Other pools, events, targets or readers |
| **The frame:** $\bar\delta$, the mean over frame events of the $\Delta_e$ expected for fresh pools | Also which events, articles, targets and responses are drawn | A random sample of events, independent attempts, a matcher that labels responses one at a time, a normal approximation over $T$ events | Events outside the frame, such as later years, or other reader panels |

The decision concerns the frame. For the study's pools we report $\bar\Delta$, exact under complete counts and unbiased under a random 16, but claim no interval, because intervals built from rare corrections can fail for fixed pools (below).

**Estimate per event.** With complete counts the estimate is $\Delta_e$ itself. With a random 16, each pool's 16 responses are drawn once for all of the event's targets, two readers judge every target in every drawn response and an adjudicator settles differences. The estimate $m_e-h_e$ of Section 5.5 is then unbiased for $\Delta_e$, and so for the fresh-pool value, when (i) the 16 are drawn uniformly and independently of the text, (ii) a reader's verdict on a response does not depend on its position or on the other responses drawn, and (iii) the matcher labels responses one at a time. Errors that all readers share remain, so the result is coverage under the readers' protocol.

**The interval.** With $\bar D$ the mean of the $T$ event estimates and $s$ their standard deviation, the 95% interval for $\bar\delta$ is $\bar D\pm t_{T-1,0.975}\,s/\sqrt T$. This is the usual interval for a simple random sample, and since each event has its own targets, pools and drawn responses, $s$ contains all those sources of variation. Event estimates are treated as independent, and a reader's lasting habits count as part of the protocol. The interval rests on a normal approximation; Hoeffding's inequality would avoid it, but even for complete counts, whose event distortions lie within ±160 points, its half-width is 105 points at 17 events (`interval_checks.py`, part B).

**When the interval fails.** The approximation is weakest when large corrections are rare, and two cases show how it can fail. The first is why the main study never relies on stopping. Suppose every event's DPO pool holds one response expressing targets worth a third of the event's weight, which the matcher and stopped readers miss but complete reading finds, so the true distortion is −7.8 points in every event. A stopping audit re-read in a random quarter of events sees this response only when the event is re-read and the response falls in positions 2 to 16, so with 24 events every estimate is zero 23.5% of the time and the interval collapses to $[0,0]$, wrongly declaring adequacy (`interval_checks.py`, part C). Complete counts give exactly −7.8 in every event, and a random 16 sees the response in each event with probability 1/4, so at 17 to 54 events it wrongly declares adequacy less than 1% of the time and covers the truth 93% to 95% of the time (part D). No design repairs the second case: if a tenth of events carried a 60-point distortion and the rest none, with 8 points of noise per event, the interval would cover the frame mean 86% of the time at 17 events and 93% at 54 (part E). Before reading, we rerun both cases with pilot values at the registered $T$ and report their simulated coverage, and the distribution of event estimates, beside the interval.

**The decision.** The margin of ±5 points is fixed in advance: 10 points is the smallest DPO-minus-SFT gain worth reporting, and a distortion under 5 can neither reverse such a contrast nor misstate it by more than half. An interval wholly inside ±5 shows adequacy for this comparison, one wholly beyond either limit shows material distortion, and one crossing a limit leaves the question undecided; non-significance alone never counts as adequacy. The sign of the distortion is reported but plays no part in the decision. The two checkpoint errors get 97.5% intervals, a Bonferroni split for H2, since the contrast can be adequate while both levels are wrong.

**Disputed verdicts.** Verdicts still disputed after adjudication keep a strict reading ("no") and a permissive one ("yes"). Every term of the estimate can only rise when a "no" becomes "yes", and each enters with a known sign, so for the interval's lower end each disputed verdict takes, term by term, the reading that makes the estimate smaller, and for the upper end the one that makes it larger. (One reading applied everywhere would bound nothing, because a gain is not monotone in the count; Section 5.2.) Each end is a one-sided 97.5% $t$ bound computed under its readings, so the interval has about 95% coverage, under the same normal approximation, whenever the true verdicts lie between the two readings.

**Precision and sizing.** An 80% chance of declaring adequacy when there is no distortion needs a standard error of at most 1.54 points, and an 80% chance of declaring distortion when it is 10 points needs 1.79 (`checks_identities.py`, part H). With the planning values below and a cap of 450 reader-hours, complete counts buy 17 events and a random 16 buys 54. In a normal model (`interval_checks.py`, part F), with spreads of 5, 8 and 12 points between events, the chance of declaring adequacy when there is no distortion is 89%, 32% and 2% with complete counts and 77%, 58% and 26% with a random 16, and the chance of declaring distortion when it is 10 points is 95%, 65% and 35% against 89%, 79% and 63%. The study may therefore end undecided, which we register in advance. Four pilot events estimate the spread poorly (the one-sided 80% upper bound is 1.73 times the observed value), so we plan from that bound, draw all events at once and never add events after seeing an interval.

**Which reading design.** For a design costing $\kappa$ reader-hours per event, with within-event variance $S$ (reading and sampling noise) and a spread $\sigma_b$ of the true distortion between events, the standard error at a budget of $B$ hours is approximately

$$
\mathrm{SE}\approx\sqrt{\kappa\,(\sigma_b^2+S)/B}.
$$

In words, a cheaper design buys more events, which helps only if events differ more than the design's own noise hurts. With illustrative values (`design_rule_r16.py`), complete counts cost 25.8 hours per event with 2.1 points of within-event noise, a random 16 costs 8.3 hours with 10.3 points, and stopping re-read in a random quarter of events costs 8.7 hours with 17.7 points. A random 16 then beats complete counts once $\sigma_b$ exceeds 6.6 points, and at 450 hours and $\sigma_b=8$ the predicted standard errors are 1.98 for complete counts, 1.77 for a random 16 and 2.71 for stopping (Figure 4). Stopping with re-reading is never best, and stopping without it, which is safe only if H5 holds, beats a random 16 only beyond 12.9 points. Assuming costs that add across events and a frame large enough to supply the events, we register whichever complete design the pilot values predict to be more precise.

**Secondary analyses.** Curves at other budgets get Bonferroni intervals and secondary matchers Holm's adjustment, and campus-balanced weights and equal weights for reason types are sensitivity analyses.

## 7. Experiments

E1 and E2 check the instrument and set the design, E3 is the confirmatory test, E4 and E5 test the stopping shortcut, and E6 and E7 test how far the result travels.

**E1. Do readers behave as designed when the answers are known?** (H5, software)

- **Goal.** Check readers and the analysis code against known labels.
- **Setup.** The six development pools, labeled in training, with 8 responses per pool replaced by constructed paraphrases, near misses, quotations for rebuttal and reversals, each label checked by a second person. Readers new to each pool read it once completely and once with stopping, and the analysis code is run on these labels.
- **Prediction.** Stopped and complete verdicts match the labels equally often, with no trend by position, and the code recovers the known distortion.
- **What would change our mind.** More false early stops, or more lenient verdicts late in a session, would show that stopped readings need re-reading.
- **Cost.** About 47 reader-hours, no extra GPU time.

**E2. What do reading and its noise cost?** (pilot; sets the design)

- **Goal.** Measure what the design rule needs: hours per event, design noise, the spread between events and reader agreement.
- **Setup.** Four pilot events, four Tülu checkpoints and 64 responses per pool. Two reader pairs read the SFT and DPO pools, one completely and one with stopping, and swap designs after two events, so that a pair's speed is not mistaken for an effect of the design. The complete counts give the noise of a random 16 and of stopping by replay, and their unit times give its cost.
- **Prediction.** About 26 reader-hours per event for complete counts, 8 for a random 16 and 9 for stopping with re-reading, with the choice between the two complete designs turning on whether the spread exceeds about 7 points.
- **What would change our mind.** Slower reading would cut $T$ and narrow the claim in advance. Agreement below 80% would send the rubric back to development and repeat the pilot on two new events.
- **Cost.** About 2 GPU-hours. About 121 reader-hours.

**E3. Does the matcher misstate DPO's extra gain?** (H1 to H3; confirmatory)

- **Goal.** Make the primary decision and report each checkpoint's error and the error types.
- **Setup.** The $T$ registered main events (about 17 with complete counts or 54 with a random 16 under illustrative values), SFT and DPO pools, and the analysis of Section 6.5; base and final curves come from the matcher alone, labeled uncorrected.
- **Prediction.** Material distortion, more likely negative, because a near miss that DPO's narrower outputs repeat adds less gain than a rare one (Section 1); missed paraphrases of common arguments push the other way (Section 5.2), so the sign is a weak prediction that the decision ignores.
- **What would change our mind.** An interval inside ±5 points would show the matcher adequate for this comparison, and H2 and H3 would show whether its errors are small or cancel.
- **Cost.** About 30 GPU-hours for 54 events, or 9 for 17. At most 450 reader-hours.

**E4. Does stopping change verdicts, and does the answer depend on who reads?** (H5)

- **Goal.** Measure whether stopping shifts the contrast and how reproducible the protocol is.
- **Setup.** In eight main events drawn before reading, a second pair reads 16 positions per pool that the first pair judged completely, judging a random half of the targets against all 16 positions and the other half with stopping. For each target we take the second pair's contribution to the 1-to-16 contrast minus the first pair's. Twice the sum of these differences over the stopped half, minus twice the sum over the complete half, estimates how far stopping shifts the event's contrast (H5), and twice the sum over the complete half estimates how far a change of readers moves it. Since one pair uses both procedures on the same positions, the comparison of procedures does not depend on which pair reads. Eight events make both estimates imprecise, so H5 may end undecided.
- **Prediction.** Stopping shifts the contrast by less than 2 points, and swapping reader pairs moves it by less than 2 points.
- **What would change our mind.** A shift beyond 2 points would mean that stopped verdicts always need re-reading, which makes stopping unattractive here (Figure 4). A large shift between pairs would mean that the reference protocol, more than the matcher, limits coverage studies.
- **Cost.** About 42 reader-hours, no GPU time.

**E5. When does stopping pay?** (H4)

- **Goal.** Measure precision per reader-hour across designs and test the design rule.
- **Setup.** On the main and pilot pools we replay each design over the readers' labels, with reader slips at the rates measured in E1, E2 and E4: complete counts, a random 16, stopping without re-reading, and stopping re-read completely in a random share $\rho$ of events. The last estimate, $m_e-[h_e+(B_e/\rho)(h^*_e-h_e)]$, with $h_e$ and $h^*_e$ the stopped and re-read contrasts and $B_e$ an independent draw that marks re-read events, is unbiased under the conditions of Section 6.5 when $\rho$ is known (`design_rule_r16.py`). Costs use unit times measured in E2 and E4, and a bootstrap over events gives the uncertainty. Because the precisions are replayed rather than observed, the result is a planning calculation for later audits, not a threshold that transfers to other settings.
- **Prediction.** Figure 4: a random 16 beats stopping with re-reading at every spread, and complete counts win only when events differ little.
- **What would change our mind.** A reversed ranking would mean that costs do not add across events, for example because reading speeds up as readers learn an event.
- **Cost.** CPU only.

![Predicted standard error against between-event spread for three reading designs. A random 16 drops below complete counts near 6.6 points, and stopping with re-reading stays above a random 16.](images/design-choice.svg)
*Figure 4. The design rule of Section 6.5 with illustrative values: a cheaper design buys more events but adds the noise of a random draw, so it wins only when events differ widely. The dashed line marks the standard error needed for an 80% chance of declaring adequacy.*

**E6. Do other matchers and another lineage tell the same story?** (sub-question 5)

- **Goal.** Test whether the distortion depends on matcher and lineage.
- **Setup.** The same human verdicts correct the Gemma judge, the embedding threshold and the retrieval pipeline (through 200 random subsets per target, pool and budget). The Olmo 3 SFT and DPO checkpoints write pools for four random main events, counted completely, so this result is descriptive.
- **Prediction.** The embedding threshold distorts most, because it scores topical closeness and so accepts near misses (Figure 1); the two judges differ by less than the margin; and the Olmo distortion has the same sign.
- **What would change our mind.** All four matchers within 2 points of each other would make the reference definition the main source of error.
- **Cost.** About 17 GPU-hours. About 93 reader-hours.

**E7. Does the protocol travel to Reddit discussions?** (sub-question 5)

- **Goal.** Test portability to another genre and, where possible, to a published comparison.
- **Setup.** (a) Four held-out WildScope threads from PluralEval [2] whose comments permit reannotation, with ten-target references from endorsed reasons and 64 independent Tülu SFT and DPO attempts per thread, counted completely. (b) If PluralEval's saved outputs are available, readers re-audit one published comparison in its own unit of ten responses per call.
- **Prediction.** Lower agreement than on op-eds, since comments state reasons briefly, and a distortion of the same sign.
- **What would change our mind.** Agreement below 80% after training would mean that the protocol is specific to essays.
- **Cost.** About 1 GPU-hour. About 79 reader-hours for (a); (b) is dropped if materials or hours are lacking.

## 8. Feasibility, timeline, and resources

The experiments in Section 7 need little computation and much careful reading, so the schedule is built around reader-hours.

| Months | Milestone | Go or no-go check | GPU-hours | Reader-hours |
|---|---|---|---:|---:|
| 1 | Screen the frame; development references | At least 61 eligible events (24 for complete counts), or read every event and limit the claim | 0 | 33 |
| 1 to 2 | Development pools; reader training and timing; freeze the matcher | Agreement before adjudication at least 80% | 8 | 80 |
| 2 | E1 known-answer check | Analysis code recovers the known distortion | 0 | 47 |
| 3 | E2 pilot; register the design and $T$ | $T$ fits the 450-hour cap, or a narrower claim is registered | 2 | 121 |
| 4 to 6 | E3 main reading; E4 on eight main events | Every selected event finished | 30 | 492 |
| 6 to 7 | E6 and E7 | E7(b) only if PluralEval's materials are available | 18 | 172 |
| 7 to 8 | E5 replays, analysis, write-up and release | No byline or identifying detail in the release | 0 | 0 |
| | **Total, with 25% contingency on GPU time** | | **about 73** | **about 945** |

With conservative H100 throughputs, generation is minor (8.3 million tokens even with 54 main events) and the judges use nearly all of the 58 GPU-hours before contingency, so reader time is the binding cost. Under the planning values, a complete count costs 25.8 reader-hours per event: 2.5 hours for the reference, two readers each reading 128 responses at 1.25 minutes with 15 judgments of 15 seconds per response, and adjudication. Four readers at ten hours a week cover the 945 hours in about 24 weeks, for roughly 19,000 dollars at 20 dollars an hour, with a team member adjudicating. If hours run short we cut E7 and then E6's Olmo reading, keeping E1 to E5 (`feasibility.py`).

## 9. Risks, and what we learn even if the main hypothesis fails

The budget in Section 8 assumes the pilot goes roughly as planned, and each way it might not has a response fixed in advance.

- **Readers cannot agree on endorsed reasons.** If agreement stays below 80% after a rubric revision, we report that the reference protocol itself is the limit, since a coverage curve is no more exact than the judgment behind it.
- **Events differ more, reading is slower, or the frame is smaller than planned.** We read what the cap or frame allows and call an interval that crosses a limit undecided.
- **Readers react to position or neighbors.** The random-16 estimate and the stopping replays assume they do not; E1 and E4 look for trends by position, but neither rules out every such effect.
- **The result is over-read.** A difference between the released checkpoints describes those packages, not the effect of DPO, which only a training experiment such as [proposal 02](../02_causal_redistribution/02_causal_redistribution.md) can isolate.

If H1 fails, the study still teaches something: an interval inside ±5 points would show that this matcher can stand in for people in the 1-to-16 comparison on campus op-eds, a direct test in one setting of the reasoning PluralEval relied on, and H2 would show whether its errors are small or cancel. Whatever the outcome, the measured costs and noise let later audits choose a design in advance, and the fully judged pools become a pair-level test set for new matchers, which stopped readings cannot provide.

## 10. Learn more: course modules

These modules give a student the background for each part of the plan.

| Topic | Course | Module | Supports | What you will learn |
|---|---|---|---|---|
| SFT and DPO checkpoints | Stanford CS224N | [Post-training (RLHF, SFT, DPO)](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture08-posttraining.pdf) | Sections 2, 6.2 | What each checkpoint is |
| Repeated sampling | Stanford CS329A | [Test-time Compute Scaling](https://cs329a.stanford.edu/#schedule) (lecture 2) | Sections 3, 5.1 | Coverage under repeated sampling |
| Checkers that err | Stanford CS329A | [Robust Verification](https://cs329a.stanford.edu/#schedule) (lecture 3) | Sections 3, 5.2 | Imperfect verifiers |
| Judges and evaluation | Stanford CS224N | [Benchmarking and Evaluation](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture11-evaluation.pdf) | Section 6.2 | Language-model judges |
| False positives and negatives | usaaio.guide | [Classification Metrics](https://usaaio.guide/module/?id=model-evaluation) | Sections 5.2, 6.4 | Two error rates behind one accuracy |
| Expectation and variance | usaaio.guide | [Expectation and Joint Distributions](https://usaaio.guide/module/?id=expectations-multivariate-distributions) | Sections 5.3 to 5.6 | Why one random order is unbiased but noisy |
| Intervals and power | usaaio.guide | [Statistical Inference](https://usaaio.guide/module/?id=statistics-hypothesis-testing) | Section 6.5 | Confidence intervals, tests and sample size |
| Reproducible research code | UvA DL notebooks | [Guide 2: Research projects with PyTorch](https://uvadlc-notebooks.readthedocs.io/en/latest/tutorial_notebooks/guide2/Research_Projects.html) | Sections 6.3, 8 | Experiments others can rerun |

## References

[1] Karouzos, C., Tan, X., & Aletras, N. (2026). Where does output diversity collapse in post-training? arXiv, April 17, 2026. https://arxiv.org/abs/2604.16027

[2] Mundada, G., Surana, R., Swaminathan, N., Majumder, B. P., Wu, J., McAuley, J., & Xie, Z. (2026). Evaluating language model pluralism through in-the-wild crowd discussions. ACL 2026, §§3–4 and Appendix A.5. https://aclanthology.org/2026.acl-long.1957/

[3] Lambert, N., et al. (2024). Tülu 3: Pushing frontiers in open language model post-training. arXiv. https://arxiv.org/abs/2411.15124 (model family card: https://huggingface.co/allenai/Llama-3.1-Tulu-3-8B)

[4] Terwiesch, C., et al. (2026). Artificial intelligence and its impact on creativity and diversity. *Production and Operations Management*, §4.3. https://journals.sagepub.com/doi/10.1177/10591478261474243

[5] Yang, Z., Wenger, E., & So, R. (2026). Where models converge and humans diverge: A coverage framework for distributional pluralism in open-ended generation. arXiv, Appendices C.3 and F. https://arxiv.org/abs/2608.05576

[6] Hu, Z., et al. (2026). Rewarding the rare: Uniqueness-aware RL for creative problem solving in LLMs. Findings of ACL 2026, §4.4. https://aclanthology.org/2026.findings-acl.1982/

[7] Hayati, S. A., Lee, M., Rajagopal, D., & Kang, D. (2024). How far can we extract diverse perspectives from large language models? EMNLP 2024. https://aclanthology.org/2024.emnlp-main.306/

[8] Poole-Dayan, E., Wu, J., Sorensen, T., Pei, J., & Bakker, M. A. (2025). Benchmarking Overton pluralism in LLMs. arXiv. https://arxiv.org/abs/2512.01351

[9] Khosravani, M., Huang, C., & Trabelsi, A. (2024). Enhancing argument summarization: Prioritizing exhaustiveness in key point generation and introducing an automatic coverage evaluation metric. NAACL 2024. https://aclanthology.org/2024.naacl-long.454/

[10] Altemeyer, M., Eger, S., Daxenberger, J., Chen, Y., Altendorf, T., Cimiano, P., & Schiller, B. (2025). Argument summarization and its evaluation in the era of large language models. EMNLP 2025. https://aclanthology.org/2025.emnlp-main.1797/

[11] Lewkowycz, A., et al. (2022). Solving quantitative reasoning problems with language models. NeurIPS 2022, §4.2 and Appendix I.3. https://arxiv.org/abs/2206.14858

[12] Liu, J., Xia, C. S., Wang, Y., & Zhang, L. (2023). Is your code generated by ChatGPT really correct? Rigorous evaluation of large language models for code generation. NeurIPS 2023. https://arxiv.org/abs/2305.01210

[13] Wen, X., et al. (2026). Reinforcement learning with verifiable rewards implicitly incentivizes correct reasoning in base LLMs. ICLR 2026, §3. https://proceedings.iclr.cc/paper_files/paper/2026/hash/517f9b9c227b9dd51dba4560f37165ed-Abstract-Conference.html

[14] Taşaltı, T. T., Hüdaverdi, B., & Semedo, D. (2026). Does CoT-Pass@k really check the CoT? A multilingual mathematical audit. arXiv. https://arxiv.org/abs/2609.32622

[15] Black, S., et al. (2025). RepliBench: Evaluating the autonomous replication capabilities of language model agents. arXiv, Appendix D. https://arxiv.org/abs/2504.18565

[16] Yue, Y., Chen, Z., Lu, R., Zhao, A., Wang, Z., Yue, Y., Song, S., & Huang, G. (2025). Does reinforcement learning really incentivize reasoning capacity in LLMs beyond the base model? NeurIPS 2025, §3.1. https://arxiv.org/abs/2504.13837

[17] Chen, M., et al. (2021). Evaluating large language models trained on code. arXiv, §2 and Appendix A. https://arxiv.org/abs/2107.03374

[18] Colwell, R. K., Mao, C. X., & Chang, J. (2004). Interpolating, extrapolating, and comparing incidence-based species accumulation curves. *Ecology*, 85(10), 2717–2727, eqs. 5 and 6. https://spaces-cdn.owlstown.com/blobs/dyqlen148temh3r997npvkm0rl44

[19] Horvitz, D. G., & Thompson, D. J. (1952). A generalization of sampling without replacement from a finite universe. *Journal of the American Statistical Association*, 47(260), 663–685. https://ww2.arb.ca.gov/sites/default/files/2025-09/Horvitz-GeneralizationSamplingWithout-1952.pdf

[20] Angelopoulos, A. N., Bates, S., Fannjiang, C., Jordan, M. I., & Zrnic, T. (2023). Prediction-powered inference. *Science*, 382(6671), 669–674. https://arxiv.org/abs/2301.09633

[21] Fisch, A., et al. (2024). Stratified prediction-powered inference for effective hybrid evaluation of language models. NeurIPS 2024. https://papers.neurips.cc/paper_files/paper/2024/file/c9fcd02e6445c7dfbad6986abee53d0d-Paper-Conference.pdf

[22] Zrnic, T., & Candès, E. J. (2024). Active statistical inference. ICML 2024. https://proceedings.mlr.press/v235/zrnic24a.html

[23] Park, S., Zecchin, M., & Simeone, O. (2025). Adaptive prediction-powered AutoEval with reliability and efficiency guarantees. NeurIPS 2025. https://arxiv.org/abs/2505.18659

[24] Shapira, O., Gabay, D., Gao, Y., Ronen, H., Pasunuru, R., Bansal, M., Amsterdamer, Y., & Dagan, I. (2019). Crowdsourcing lightweight pyramids for manual summary evaluation. NAACL 2019. https://aclanthology.org/N19-1072/

[25] Schnabel, T., Swaminathan, A., Frazier, P., & Joachims, T. (2016). Unbiased comparative evaluation of ranking functions. ICTIR 2016. https://arxiv.org/abs/1604.07209

[26] Allen, S. R., Hellerstein, L., Kletenik, D., & Ünlüyurt, T. (2013). Evaluation of DNF formulas. arXiv. https://arxiv.org/abs/1310.3673

[27] Fetanat, M. (2026). Impossible code, barely changed score: A replay study of judge-based evaluation. arXiv, November 1, 2026. https://arxiv.org/abs/2611.01572

[28] Lin, F., Krever, N., Černý, J., & Xu, L. (2026). Not all mislabels are equal: Efficient task-aware auditing with confidence sequences. arXiv, October 23, 2026. https://arxiv.org/abs/2610.33262

[29] Gao, H., Hu, J., Liu, P., & Zhou, W. (2026). Anytime-valid empirical likelihood inference from LLM annotations with adaptive human auditing. arXiv, November 11, 2026. https://arxiv.org/abs/2611.15197

[30] Team Olmo (2025). Olmo 3. arXiv. https://arxiv.org/abs/2512.13961

[31] Wu, X., Bai, L., Bansal, H., Kung, P.-N., Li, S., Liu, H., Peng, N., & Chang, K.-W. (2026). Planned test-time scaling with coordinated reasoning paths. arXiv, September 23, 2026. https://arxiv.org/abs/2609.27374

[32] Yang, A., et al. (2025). Qwen3 technical report. arXiv. https://arxiv.org/abs/2505.09388

[33] Gemma Team (2025). Gemma 3 technical report. arXiv. https://arxiv.org/abs/2503.19786

[34] Zhang, Y., Li, M., Long, D., et al. (2025). Qwen3 Embedding: Advancing text embedding and reranking through foundation models. arXiv. https://arxiv.org/abs/2506.05176
