# Time-capsule campuses: can language models that never read the future forecast how students argue, and can their calibrated errors measure what chatbots changed?

> **In one sentence:** We train language models that never read anything written after a chosen year, test them on past campus opinion pages, and compare what they write for 2023 onward with what students actually wrote, to measure how chatbots changed student arguments.
>
> **The ML contribution:**
> - **Generative synthetic control.** Models that cannot have read the future stand in for "no chatbots" when every campus got ChatGPT on the same day. A permutation test (it compares the real result with many reshuffled versions of the data) judges the gap; it is valid under one stated assumption that checks can probe but not prove, so we also report how large a non-AI shift would overturn it. A rejection shows a departure; attributing it to chatbots needs more evidence (Section 5.5).
> - **Recipe-equivalent share.** An effect size in plain units: the share of articles our planted AI editing recipes would have to edit to produce the observed change in ideas (a dose equivalent, not the share students wrote with AI), with a bias bound that allows for the simulator itself drifting and an interval whose coverage is tested on planted AI editing.
> - **Rollouts as a natural experiment.** Campuses gave every student an AI account on different dates, which they chose. Comparing their change with that of campuses not yet given accounts (a difference-in-differences design) estimates the effect of *access* under stated assumptions, and a prediction rule for Cornell's 2027 rollout, fixed from pre-2027 data, is checked on the realized 2027 slots.
> - **CollapseCast.** From one short training run, forecast how much variety a simulated society keeps when it learns from its own writing, for each share of real text mixed in. Forecasts are registered in advance and tested over six to nine simulated years on three model families and two domains.
> - **TimeCapsule-Bench.** A public benchmark that scores simulators on years they could not have read: seven campuses and eight arXiv fields, 2010 to 2027.
>
> **How this differs from earlier routes:** Proposals [01](../01_audited_coverage/01_audited_coverage.md) to [03](../03_conditional_arguments/03_conditional_arguments.md) and the [revised routes](../exploration/revised_routes.md) compare what models write with human arguments; this route asks models to forecast the human corpus itself and uses their calibrated forecast error as the yardstick.
>
> **Primary claim:** the calibrated counterfactual and its validation; CollapseCast and the benchmark are secondary contributions with their own tests.
>
> **Status:** Research proposal. No results yet. Figures marked "illustrative" show hypothetical patterns.

## 1. A concrete puzzle from campus opinion pages

In 2023, a simple word-based program could tell which campus wrote an opinion piece less often than in any other year since 2017. Does each campus still sound like itself? Take one year of opinion pages from Brown, Cornell, Dartmouth, Harvard, Princeton, Penn and Yale, delete capitalized words so that names cannot give the answer away, train a bag-of-words classifier (a program that guesses from which words appear, ignoring their order), and ask it to name the campus of each piece published the next year. Guessing is right 14% of the time.

| Test year | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|---|---|
| Campus named correctly (%) | 76.6 | 75.6 | 74.5 | 69.8 | 70.1 | 70.9 | 65.0 | 73.2 |

*Unadjusted pilot: TF-IDF logistic regression (word counts weighted by rarity, fed to a linear classifier) trained on year t-1 (120 articles per campus), tested on year t (80 per campus), five draws (standard deviation 1.0 to 2.9 points); Stanford excluded (truncated bodies).*

ChatGPT was released on November 30, 2022 [1], and in 2023 the campus signature hit its low. But three stories fit these numbers.

- **Slow drift.** The signature was fading long before ChatGPT, from 77% in 2017 to 71% in 2022. The project brainstorm found flat or declining idea diversity at every institution from 2010 to 2024 [2].
- **Shared news.** In 2020, 46% of pieces mentioned COVID, and the signature dropped to 70%. In 2023 came the affirmative-action ruling [3] and the Gaza war. Yet dropping the affirmative-action pieces leaves 2023 at 65%, and 2024, with as much Gaza coverage, rebounded to 73%.
- **Chatbots.** The em-dash rate sat at 40 to 44 per 10,000 words from 2016 to 2023, then rose to 55 in 2024, at six of seven campuses. But punctuation is not ideas.

A before-and-after comparison cannot separate them. Every campus got ChatGPT on the same day, so a synthetic control (a weighted blend of similar units that were never exposed, used as a stand-in for the exposed one) built from untreated "donor" units [4] has no donors. The question is counterfactual: **with the same news and the same topics, what would the 2023 to 2027 opinion pages have looked like if no student had used a chatbot?**

Campuses did differ in one way: when they gave students a licensed AI assistant. Yale announced its Clarity chatbot for all students, faculty and staff in August 2024 [5], Dartmouth a campus-wide Claude partnership in December 2025 [6], Penn a PennChat pilot in July 2026 [7], and Cornell will let undergraduates opt in to ChatGPT, Claude and Gemini accounts in early 2027 [8]. These staggered dates are a second source of variation, though not a random one, since campuses chose them; and Cornell's lies in the future, so a prediction for it can be registered before it happens.

The idea is a **time capsule**: a language model that stopped reading the web before the year it must write, tuned on the campus pages it may see. Give it one slot per real article (campus, section, month, topic, length and a brief of that month's news), let it write the article each slot "would have" held, and score simulated and real pages the same way; the gap is a candidate chatbot effect (Figure 1).

We run the same recipe in every semester from 2014 to 2022, where the answer is known. These **backtests** say how wrong the capsule usually is. A post-2022 gap larger than those shows only that something changed. It becomes evidence that chatbots changed what students argue if it also has the pattern that planted AI edits produce and grows on campuses after they hand out AI accounts; a randomized co-writing study checks that the method recovers a known effect.

A second payoff: language models are increasingly used as "silicon samples" (models answering surveys in place of people) and as simulated societies [9, 10, 11]. Letting the capsule learn from its own output shows how fast a simulated society drifts, which we forecast from one training step (Section 5.7).

![Observed articles give a slot blueprint; a time capsule fills every slot; both corpora are scored and the gap is judged against the backtest band.](images/core_idea.svg)

*Figure 1. The core idea. Real articles from the target year supply the slots. A model that never read that year writes one simulated article per slot. Both corpora get one score per outcome, and the gap is judged against the gaps seen in pre-ChatGPT backtests.*

## 2. Research question and hypotheses

### Primary question

**Can language models that never read anything written after a chosen date stand in for a world without chatbots, with error bars we can trust, and, measured that way, how much did AI assistance change what campus writers argue?**

Precisely: can lookahead-free simulators (generators whose training text all predates the period they write), calibrated on 2014 to 2022 backtests, serve as a statistically valid counterfactual for a shock that reached every community at once; how large is the departure from it, given the realized topics and lengths; and how much of that departure can planted AI edits and the dates campuses handed out AI accounts attribute to AI?

### Sub-questions

- **SQ1, fidelity.** How biased is a one-semester-ahead capsule, is the bias stable enough to calibrate, and does it beat the best forecaster that writes no text?
- **SQ2, CollapseCast.** When a simulator learns from its own output, does one training step forecast its long-run diversity for each real-text share, in model families and domains it was not developed on?
- **SQ3, the counterfactual break and its size.** Does content distinctiveness in 2023 to 2026 fall below the calibrated band, and what share of articles edited by our planted AI recipes would produce the change in ideas?
- **SQ4, exogenous exposure.** Do campus residuals fall further after a campus gives every student an AI account, compared with campuses not yet treated, and does a prediction rule fixed from pre-2027 data hold on Cornell's realized 2027 slots?
- **SQ5, generality.** Do the method and the forecast replicate on arXiv abstracts, where independent estimates already rank fields by LLM use?

### Hypotheses and what would falsify them

Each test ends in support, contradiction (estimate in the falsifying region) or inconclusive. $\rho$ is the simulated score divided by the real score (Section 5.3); margins are fixed in the registered plan. Terms used in the table, defined in Section 5: an *open loop* simulator always learns from real pages, a closed loop learns partly from its own output, $\lambda$ is the share of real text it keeps, $\Delta$ is the part of closed-loop collapse that the one-step forecast misses, and the *lexical dose* is the estimated share of AI-modified wording (Section 6.4).

| | Hypothesis | Prediction | Result that would falsify it |
|---|---|---|---|
| H1 | Over-convergence | Open-loop $\rho<1$ for distinctiveness, lower for instruction-tuned capsules. | 90% interval for $\rho$ inside $[0.97, 1.03]$, or instruct above base. |
| H2 | CollapseCast | Registered forecasts of the diversity ratio, year by year (and $\rho^*(\lambda)$ where loops converge), and of tail mass fall within 0.05 of the observed values in at least 5 of 6 family-by-domain cells; observed errors stay inside the Corollary bound plus seed noise and grow with its amplification factor. | Error above 0.05 in 2 or more cells, errors outside the bound, or no rise in error as $\lambda$ falls. |
| H3 | Feedback excess | $\Delta\approx 0$ for base capsules, $\Delta<0$ for instruction-tuned capsules. | $\Delta$ for instruct cells inside $[-0.02, 0.02]$ per year, or positive. |
| H4 | Calibratability | False alarms at most 5%; the recipe-equivalent share recovers planted shares, including co-written essays. | Null rejection above 7.5%, or intervals for the share covering the planted share in under 80% of blind trials. |
| H5 | Chatbot-era break | The rolling test rejects for content distinctiveness, and the recipe-equivalent share is positive with fingerprint misfit inside its null range (an AI-consistent departure, Section 5.5). | No rejection despite 80% power at 20% AI drafts (then an equivalence bound), or a better match to a non-AI fingerprint. |
| H6 | Rollout effect | After campus-wide access (an access effect), the lexical dose rises and campus residuals fall relative to not-yet-treated campuses; on Cornell's 2027 slots the registered rule with the rollout shift outscores the rule without it. | Flat pre-trends but a post-rollout estimate inside the equivalence margin. The Cornell check is reported with its error rates (Section 6.5) and cannot decide H6 alone. |
| H7 | Generality | On arXiv, the method detects the rise of LLM marker words, and category effects rank with dose. | Marker rise missed, or a rank correlation with dose below zero. |

## 3. What is known and what is missing

**Time-capsule models.** A point-in-time model is trained only on text from before a cutoff: yearly Time Machine GPT models [12]; ChronoGPT, a 1.55-billion-parameter checkpoint for each year from 1999 to 2024 that completed none of 76 tests of post-cutoff events (He et al., 2025) [13]; about 4-billion-parameter PIT models on dated FineWeb snapshots (Kelly et al., 2026) [14]; and TiC-LM for continual pretraining [15]. Uses are mostly finance and forecasting, where lookahead bias (a forecast that looks good only because the model already saw the answer) is a known trap [16, 17], and future-text likelihood [18]. We found no study that simulates a community's writing year by year with time capsules.

**Social simulators are validated on snapshots.** Silicon samples reproduce survey distributions [9], but simulations compress variance [19], drift toward consensus [20], flatten identity groups [21] and compress heterogeneity [22, 23]; agent interaction shrinks idea diversity [24]. Validation over time is rare but growing: 30-day forum simulations [25], and SocioVerse2, which runs longitudinal simulations, forks counterfactual branches through interventions and nowcasts macroeconomic indices beyond its response model's knowledge cutoff using point-in-time data [26]; its intervention effects are differences between simulated branches, not real outcomes judged against a calibrated forecast band. Closest to us, Cao et al. (2026) compare the writing trajectories of 412 human authors (2012 to 2024) with text from three LLMs and find "temporal flattening": LLM text drifts much less in meaning over time, even with access to each author's history [27]. They establish the phenomenon; their generators are 2024 commercial models (for example GPT-4o mini) rather than models restricted to text before each target year, and the simulations are not used as a counterfactual for an outside shock. Models pretrained only on period text avoid anachronism [28].

**AI influence is measured before versus after.** Liang et al. (2024) estimate the corpus-level share of AI-modified text by fitting a mixture of human and AI reference word distributions, and find fast adoption in peer reviews [29]; the same estimator tracks adoption across society [30]. Our recipe-equivalent share (Section 5.6) carries that idea from word frequencies to argument-level outcomes and adjusts for competing non-AI shocks, but it measures an equivalent dose of planted editing, not the share of AI-modified text; the LLM-modified share of arXiv computer-science abstracts reached 17.5% by February 2024, with mathematics among the lowest [31]; excess vocabulary tells a similar story for biomedicine [32]. ChatGPT-favored words rose in speech [33]; writing-complexity variance fell on Reddit, in news and on arXiv [34]; admissions essays show more varied words but less varied ideas [35]. Kim and Desaire (2024) already examined ChatGPT use in university newspapers: a stylistic classifier trained on human and ChatGPT text found no appreciable ChatGPT revision in 2023 news articles at the schools they studied [36]. We differ in genre (opinion, not news), span (2023 to 2027, not one year), target (arguments and campus distinctiveness, not whether a text looks machine-written) and unit (corpus aggregates only; no article is ever classified). In a randomized experiment, AI ideas made individual stories more creative but the set of stories more alike (Doshi and Hauser, 2024) [37]. Observational studies cannot separate an effect from trend or shared news, the experiment does not reach a real community over years, and most studies measure words, not ideas.

**Counterfactual inference and staggered adoption.** Chernozhukov, Wüthrich and Zhu (2021) recast synthetic control as counterfactual prediction plus a permutation test, exact when residuals are exchangeable under the null, and they allow any predictor [38]. Residuals are *exchangeable* when every ordering of them is equally likely, so their order carries no information. This style of inference is called *conformal*: it turns the rank of a new prediction error among past errors into an error bar that needs no model of the error distribution, only exchangeability. This is the closest methodological predecessor: our Proposition 1 applies their logic with a text generator as the predictor, so it is not a new identification principle and it inherits their exchangeability assumption. Computer-model calibration treats simulator error as a discrepancy term [39]. When units adopt a treatment on different dates, difference-in-differences estimators (which compare how much treated units changed with how much untreated units changed over the same months) by Callaway and Sant'Anna (2021) [40] and Sun and Abraham (2021) [41] avoid the bias of the usual two-way regression, and Rambachan and Roth (2023) give intervals that stay honest when pre-trends are only approximately parallel [42]. These estimators need an outcome whose trend is comparable across units; raw campus text is not, because each campus has its own news and topics.

**Model collapse.** Models retrained on their own output lose the tails [43, 44] unless real data accumulate [45]; retraining is stable when enough real data enter each round [46]; iterated transmission drifts to attractors [47]; and shared assistants can narrow what a public knows [48, 49, 50]. These give sufficient conditions or after-the-fact curves, not a tested forecast of how much diversity a given simulator will keep.

| Work | Real multi-year ground truth | Generator could not see target years | Calibrated, valid inference | Identification of an AI effect | Collapse forecast from one step |
|---|---|---|---|---|---|
| Temporal flattening [27] | Yes (authors) | No | No | No | No |
| SocioVerse2 [26] | Macroeconomic indices | Partly (point-in-time data) | No | Simulated branches compared with each other | No |
| Doshi and Hauser [37] | No (one session) | Not applicable | Yes | Randomized, online | No |
| Conformal counterfactual inference [38] | Panels | Not applicable | Yes | Any predictor; none for text | No |
| **This proposal** | 7 campuses and 8 arXiv fields | Yes | Permutation test valid under a stated assumption (A1); drift bias bound; interval coverage tested on blind plants | Band break, staggered rollouts, randomized validation | Registered, 3 families and 2 domains |

**The precise gap.** The parts exist: chronological models [12, 13], longitudinal simulation [26, 27], conformal counterfactual inference [38] and corpus-level AI shares [29]. What we did not find is their combination. (1) We know of no work that uses lookahead-free text generators as the predictor in a counterfactual test for a shock without donors, paired with an interpretable effect size and validation against an experimentally known effect. (2) We found no study that uses simulator residuals as the outcome of a staggered-adoption design. (3) We found no study that forecasts the long-run diversity of a closed-loop simulated society from one training step, registered in advance and tested across model families and domains; the stability results above [45, 46] give conditions, not tested forecasts. (4) We know of no public benchmark that scores simulators on years they could not have read. Proposals 01 to 03 and the [revised routes](../exploration/revised_routes.md) measure which human arguments models reproduce; this route models the human corpus.

## 4. The machine learning contribution

1. **Generative synthetic control (GSC) with an effect-size estimator.** The conformal counterfactual test of Chernozhukov et al. [38] with a lookahead-free text generator as the predictor (Proposition 1). It is valid in finite samples under assumption A1, that rolling residuals are exchangeable; building residuals identically before and after the shock makes A1 plausible but does not guarantee it, so A1 is probed with null simulations, placebo launches, a known-shock check and pre-period trend and break tests, and a sensitivity analysis reports the non-AI shift that would overturn a rejection (Section 5.4, E3). The *recipe-equivalent share* (Proposition 3) carries corpus-level AI-share estimation [29] from word frequencies to argument-level outcomes with competing-shock adjustment, stating the change as "the share of articles our planted AI recipes would have to edit to produce it", with a bias bound under bounded simulator drift; its interval is an empirical diagnostic whose coverage is measured on blind plants and randomized co-written essays.
2. **Simulator residuals as outcomes for staggered adoption.** Residuals remove what the capsule predicts from each campus's own news and topics and are scored against a fixed pre-2023 reference corpus, so AI-account rollouts can be analyzed with modern staggered difference-in-differences [40, 41, 42] as an access effect under stated assumptions; a prediction rule fixed from pre-2027 data gives one out-of-sample check on Cornell's 2027 rollout, conditional on the realized slots.
3. **CollapseCast.** From one training step, a transfer map on dispersion, centroid drift (from an exact mixing identity) and rare-argument tail mass forecasts the long-run diversity a closed loop keeps for each real-text share and the smallest real share that keeps a target (Proposition 2), with a bound on how one-step error grows that holds in every simulated year (Corollary), registered before long runs in three model families, two domains and a held-out training protocol.
4. **TimeCapsule-Bench.** Seven campuses and eight arXiv categories, 2010 to 2027: slots, archived briefs, rolling splits, baselines, scoring code and three leaderboard numbers (skill, calibration coverage, closed-loop forecast error).
5. **Findings.** A calibrated estimate or equivalence bound of the chatbot-era departure in campus distinctiveness and novelty at seven selective US campuses, given the realized slots; its recipe-equivalent share and "ideas per AI word" (idea share over lexical share); and an arXiv replication. Contribution 1 is the primary claim; CollapseCast and the benchmark stand on their own tests and appear in a separate paper (Section 8).

**Why it is niche.** It needs a dated multi-community panel spanning ChatGPT's release and chronologically consistent generators, which exist at useful scale only since 2025 [13, 14]; simulation groups rarely use them, and causal-inference groups rarely generate text.

**Why it is broad.** The GSC applies to any dated corpus and any AI deployment shock (news, science, forums, classrooms, code); CollapseCast is a cheap pre-flight check for anyone running long simulations or training on synthetic data.

## 5. Key ideas in plain language

### 5.1 A time capsule is a model that cannot have read the future

A model whose training text contains a 2019 op-ed may simply remember it when asked to "predict" 2019. A point-in-time model is pretrained only on web text dated before its cutoff; `Diamegs/PIT-4B-201712` has read web text up to December 2017 [14]. Tuned on campus pages from 2015 to 2018 with LoRA, which trains a small add-on instead of all weights [51], it becomes the time capsule that writes 2019.

The counterfactual capsules use `PIT-4B-202112` and `chrono-gpt-v1-20211231`, tuned on campus pages through November 30, 2022, so neither reads a page written after ChatGPT's release. Moving the origin forward period by period is a **rolling forecasting origin** [52] (Figure 2).

![Timeline, 2010 to 2026: three backtest rows tune on four years and simulate 2016, 2019 and 2022; the counterfactual row simulates 2023 to 2026 after the ChatGPT release line.](images/rolling_origin.svg)

*Figure 2. Rolling-origin design, shown at yearly resolution for the frozen capsules. Each row tunes a capsule on four years of real pages and simulates what follows; December 2022 is excluded everywhere. The primary test rolls the same construction forward every semester, with a five-year base lag (Section 5.4).*

### 5.2 A slot blueprint copies everything except the writing

For each real article we record a slot (campus, section, month, topic label, length bin) and attach a brief of that month's national news. The capsule writes one article per slot, so the simulated corpus has the real one's size, campuses, months and topic mix. A topic label (one of about 40) says "admissions", not what the writer argued.

We thus compare real pages with what a pre-ChatGPT writer would produce *for the same slots*: a **slot-conditional discrepancy**. Chatbots could also change topics, lengths and how many pieces appear, so the slots are themselves outcomes: every effect we estimate holds the realized slots fixed and is not the total effect on what gets published. Slot composition is scored separately against registered forecasts (Section 6.3, step 10).

### 5.3 Outcomes and residuals

We score whole corpora. Let $m(\cdot)$ be a corpus score, write $Y_u$ for the real pages of period $u$ and $\tilde Y_u$ for the simulated pages. The **residual** is

$$e_u = m(Y_u) - m(\tilde Y_u).$$

*Plain reading: how much higher the real score is than the simulated one.* The over-convergence ratio is $\rho = m(\tilde Y)/m(Y)$; values below 1 mean the simulator writes too alike.

### 5.4 The generative synthetic control test

The **rolling test** builds every semester $u$ from 2014 to 2026 identically: a capsule tuned on the four real years ending the semester before $u$, a base model whose pretraining ends five years before $u$ (ChronoGPT's yearly checkpoints make this possible back to 2014 [13]), and a one-semester forecast. No unit's own text enters its simulator and nothing is fitted to residuals.

Let $\mathcal P$ be the $U_1 = 8$ post semesters (2023 to 2026) among $U = 26$, and

$$S(e) = -\frac{1}{U_1}\sum_{u\in\mathcal P} e_u .$$

*Plain reading: $S$ is large when real pages after ChatGPT are less distinct than the capsules predict.*

**Proposition 1 (finite-sample validity).** Let $\Pi$ be either all $\binom{U}{U_1}$ ways to label $U_1$ units "post" or the $U$ cyclic shifts of the time index, and let $p = \frac{1}{|\Pi|}\sum_{\pi\in\Pi}\mathbf 1\{S(e_\pi)\ge S(e)\}$. If, under the null of no chatbot effect, the distribution of $(e_1,\dots,e_U)$ is invariant to the rearrangements in $\Pi$ (assumption A1: in plain words, shuffling the semesters would not change how likely the observed residuals are), then $\Pr(p\le\alpha)\le\alpha$ for every $\alpha$, in finite samples. Without A1 nothing holds in finite samples: for stationary, weakly dependent errors and a consistent or stable predictor, [38] bound the cyclic-shift test's size error (the all-assignment test needs independent errors) by a term that vanishes only as the pre-period grows with the post period fixed, and its leading factor, $(U_1/U_0)^{1/4}\log U\approx 2.7$ here, is not small.

*Why it holds:* under A1 the observed arrangement is one of $|\Pi|$ equally likely ones, so its rank is uniform [38]. *What the design buys, and what it does not:* building every residual the same way before and after the shock removes two mechanical threats to A1 (in-sample fits, different horizons before and after). That makes A1 plausible but does not guarantee it, because A1 also needs a substantive claim: absent chatbots, nothing else changed simulator error after 2022 (no other shock to campus writing, no trend, no change in measurement noise; Section 6.1 fixes subsample sizes and campuses for this reason). The null is therefore joint, no chatbot effect *and* A1, and a rejection rejects the pair. Overlapping tuning windows (consecutive capsules share seven of eight semesters) make serial dependence likely; it breaks the all-assignment form of A1 before the cyclic one, and requiring both $p$-values below 0.05 keeps the rule valid if either form holds. E3 checks A1 with null simulations, placebo launches inside the pre-period, a known non-AI shock (2020), and tests for trend, autocorrelation and a break in the 18 pre-period residuals; these can reveal a failure of A1 but cannot prove it holds.

*Sensitivity analysis.* Adding a constant $c$ to every post residual (removing an assumed non-AI drop the capsule missed) can only raise both $p$-values, so the rule rejects exactly when $c<c^*$, and $c^*$ is a one-sided 95% confidence bound for a constant post-period shift. We report $c^*$ in residual spreads and as a multiple of the largest shift among pre-period placebo launches; a rejection is called robust only if explaining it away would need a larger non-AI shift than any seen in 2014 to 2022.

*Two estimands, kept apart.* After 2022, rolling capsules tune on real pages that may already carry AI editing. Under the null there is no such editing, so validity is untouched; under the alternative the rolling residual measures only each semester's *new* change, so power drops. Spike-ins measure that loss because they also contaminate later tuning windows (Section 5.6). The *cumulative* effect against a pre-ChatGPT baseline comes from frozen capsules (Section 5.5).

**Worked example.** With 26 units and 8 post, there are $\binom{26}{8} = 1{,}562{,}275$ assignments and 26 cyclic shifts. If the eight post semesters have the eight most negative residuals, $p = 1/1{,}562{,}275$ over assignments and $1/26 \approx 0.038$ over shifts. Since $2/26>0.05$, the cyclic test rejects only when the observed arrangement is the most extreme of all 26, which costs power (Section 6.5). There is **one primary endpoint**, content distinctiveness, so no multiplicity correction is needed.

### 5.5 A calibrated band, and an effect size

For the effect *size*, a frozen capsule (base checkpoint from December 2021, tuned through November 2022) writes all of 2023 to 2026, and matched frozen backtests give residuals at the same horizons $h$ (semesters ahead). Conformal prediction turns $n$ past residuals into a band [53]. Sort them, $z_{(1)}\le\dots\le z_{(n)}$. If a new residual is exchangeable with them, then for $k=\lfloor (n+1)\alpha/2\rfloor \ge 1$,

$$\Pr\bigl(z_{(k)} \le z_{\text{new}} \le z_{(n+1-k)}\bigr) \ge 1-\frac{2k}{n+1}.$$

*Plain reading: with nine backtest origins ($k=1$), a new gap lands between the lowest and highest past gap with probability at least 8 in 10.* In general this lowest-to-highest band covers with probability $(n-1)/(n+1)$, so its coverage falls quickly as $n$ falls. These levels are *nominal*. Frozen backtests from origins a year apart share three of four tuning years, so their errors are dependent and may drift; in simulation, autocorrelation 0.5 across origins or a drift of 0.15 spreads per origin lowers a nominal 80% band to 76% or 74%. Coverage is therefore also measured at each horizon on held-out origins and blind plants (E3), and a band is called calibrated only where that measured coverage reaches its nominal level.

**Which backtests count at each horizon.** A backtest is a valid "no chatbot" comparison only if its target ends by November 2022. A year-end origin $Y$ forecasts semester $h$ in year $Y+\lceil h/2\rceil$, so it is eligible at horizon $h$ only if $Y+\lceil h/2\rceil\le 2022$. Long horizons therefore have fewer origins:

| Horizon $h$ (semesters) | Matching post year | ChronoGPT origins (n) | Nominal coverage | PIT-4B origins (n) | Nominal coverage |
|---|---|---|---|---|---|
| 1 to 2 | 2023 | 2013 to 2021 (9) | 80% | 2014 to 2021 (8) | 78% |
| 3 to 4 | 2024 | 2013 to 2020 (8) | 78% | 2014 to 2020 (7) | 75% |
| 5 to 6 | 2025 | 2013 to 2019 (7) | 75% | 2014 to 2019 (6) | 71% |
| 7 to 8 | 2026 | 2013 to 2018 (6) | 71% | 2014 to 2018 (5) | 67% |

*Plain reading: the further ahead the forecast, the fewer pre-ChatGPT years we can check it on, so the band is less certain.* We report each horizon at the nominal coverage its sample allows and never call a long-horizon band an 80% band. The headline effect size uses 2023 and 2024 (nominal ChronoGPT coverage at least 78%); 2025 and 2026 are reported at 75% and 71%, and PIT-4B serves as a replication at its lower levels. Later origins are never added to fill the gap, because their targets would include chatbot-era pages. The effect at horizon $h$ is $\hat\tau_u = e_u - \hat\beta^{(h)}$, the residual minus the usual residual at that horizon; this adds the assumption that each horizon's bias is stable, which E3 checks (Figure 7). *Worked example (illustrative):* if backtests at horizon 2 put real distinctiveness above simulated by $\hat\beta = 0.008$ (spread 0.003) and autumn 2023 gives $e=-0.001$, then $\hat\tau=-0.009$, three spreads below the usual gap.

**A departure is not yet an AI effect.** A rejection, or a year outside its band, shows a *departure*: real pages moved away from the capsule by more than pre-2023 error allows. Any change the capsule misses, such as a new campus climate or a different pool of writers, would do the same. We call a departure *AI-consistent* only if its pattern across outcomes matches the planted AI fingerprint rather than the composition, topic or genre ones (Section 5.6), it tracks the lexical dose across campuses and, on arXiv, the published ranking of fields by LLM use [31], and it survives the sensitivity analysis of Section 5.4. Evidence that AI access caused part of it comes only from the rollouts (Section 5.8), under their own assumptions. Every claim is labeled with the strongest of these steps it reaches.

### 5.6 The AI-equivalent share: from a test to an estimate

A break does not name its cause, and "distinctiveness fell by 0.009" is hard to interpret. So we *plant* AI editing and ask how much of it would produce what we see. In backtest semesters we replace a share $a$ of real articles with AI-drafted or AI-polished versions, in the scored text and in later tuning windows, and rerun everything. Across five standardized outcomes (content distinctiveness, content dispersion, argument novelty, full-text dispersion, within-year signature; marker words left out), the average change per unit of planted share is the **AI fingerprint** $f_{\text{AI}}$. Competing fingerprints $F_0$ come from *composition* (sections, lengths and campus volumes reweighted to the post-2022 mix), *topic concentration* (a COVID-like shock) and *genre* (more board editorials). The share detected 80% of the time is the **minimum detectable replacement share** (Figure 6).

Let $\bar r$ be the mean of frozen-capsule effects $\hat\tau$ over the headline horizons 1 to 4 (2023 and 2024; 2025 and 2026 are reported the same way) across the five outcomes, $\Sigma$ their backtest covariance, and $M_0$ the matrix that removes the part of a vector explained by $F_0$ (in the $\Sigma^{-1}$ metric). The AI-equivalent share is the generalized least-squares coefficient on $f_{\text{AI}}$ (a regression that down-weights noisy, correlated outcomes):

$$\hat a = \frac{f_{\text{AI}}^\top M_0^\top\Sigma^{-1}M_0\,\bar r}{f_{\text{AI}}^\top M_0^\top\Sigma^{-1}M_0\,f_{\text{AI}}}.$$

*Plain reading: after setting aside what composition, topic and genre changes could explain, $\hat a$ is the share of AI-edited articles that would produce the rest.*

**Proposition 3 (bias bound under drift).** Treat $f_{\text{AI}}$ and $F_0$ as known and suppose (V1) planted effects are linear in share, $\mathbb E\,\bar r = a f_{\text{AI}} + F_0 w + b$, (V2) the real AI effect lies along the span of the planted recipes, and (V3) the simulator's bias drifts by a vector $b$ with $\lVert b\rVert_{\Sigma^{-1}}\le B$. Then $\hat a$ is unbiased when $b=0$ and its bias is at most $B\,\lVert M_0 f_{\text{AI}}\rVert_{\Sigma^{-1}}^{-1}$.

*Why it holds:* $\hat a$ is linear in $\bar r$, the projection removes $F_0$ exactly, and Cauchy-Schwarz bounds what a drift of size $B$ can add. *What it buys:* $B$ is set from the largest drift seen across backtests (in the spirit of Rambachan and Roth [42]), so the estimate is honest about drift rather than assuming none. V1 is checked at 10, 20 and 30%; V2 by a misfit statistic (what remains of $\bar r$ after the fit) against its permutation null.

**The drift-robust interval is an empirical diagnostic, not a theorem.** We report $\{a: \lvert \hat a - a\rvert \le q + B\lVert M_0 f_{\text{AI}}\rVert_{\Sigma^{-1}}^{-1}\}$, where $q$ is the largest $\lvert\hat a\rvert$ over horizon-matched frozen backtest windows (each eligible origin's horizons 1 to 4, with leave-one-origin-out $\hat\beta^{(h)}$), each recomputed with fingerprints refitted on a bootstrap resample of spike-in blocks so that their estimation error enters $q$. No coverage level follows from V1 to V3 or A1: those constrain means and rolling one-semester residuals, whereas coverage depends on the spread of frozen multi-semester errors and on that spread being unchanged under a nonzero effect. One-step errors can be stationary while frozen errors grow (if the corpus takes independent one-semester steps away from a frozen capsule, horizon-$h$ errors have $h$ times the one-step variance). Even exact exchangeability of the eight eligible ChronoGPT windows would guarantee only $8/9\approx 89\%$. Coverage is therefore measured on blind plants and co-written essays (E3), and H4 fails below 80%.

**Worked example (illustrative).** If the fingerprint says 10% AI drafts lower standardized distinctiveness by 0.5 spreads, the observed post-period effect is 1.0 spreads after removing composition and topic, and backtest drift contributes at most 0.2 spreads, then $\hat a = 20\%$ with a diagnostic interval of roughly 12% to 28% (if $q$ is 0.2 spreads, or 4 points). A lexical estimate of 30% would then give **0.67 ideas per AI word**: AI touched more wording than ideas.

### 5.7 Closed loops and CollapseCast

In an **open loop**, each year's capsule learns from real pages, so its error resets. In a **replace** loop it learns only from its own previous pages, so errors can compound, as for an imitation-learning policy fed its own outputs [54]. An **anchored** loop mixes a share $\lambda$ of real pages with $1-\lambda$ of its own (Figure 3).

![Three panels: open loop learns from real pages, anchored mixes a share lambda of real pages with its own, replace learns only from its own pages.](images/open_closed_loop.svg)

*Figure 3. Open, anchored and replace loops. Arrows show what each simulated year is tuned on; every mode uses the same number of training articles.*

**What the mix looks like.** Let $d_k$ be the dispersion of the simulated corpus after $k$ simulated years, $r$ the real dispersion, and $g_k$ the distance between the simulated and real average embeddings (the simulator's *centroid drift*). For unit vectors, dispersion is $D(P)=1-\lVert\mu_P\rVert^2$, which gives an exact identity for a mix:

$$D\bigl(\lambda P+(1-\lambda)Q\bigr)=\lambda D(P)+(1-\lambda)D(Q)+\lambda(1-\lambda)\lVert\mu_P-\mu_Q\rVert^2 .$$

*Plain reading: mixing two corpora that sit in different places looks more diverse than either one, so a drifting simulator can hide its own collapse when mixed with real text.* One number is therefore not enough; the state is the pair $(d_k, g_k)$.

**One-step maps.** In single training steps with inputs whose dispersion and centroid offset we vary on purpose, we measure two curves: $T$, the output dispersion as a function of input dispersion, and $H$, the output centroid drift as a function of input offset. The loop is then

$$g_{k+1}=H\bigl((1-\lambda)g_k\bigr),\qquad d_{k+1}=T\bigl(\lambda r+(1-\lambda)d_k+\lambda(1-\lambda)g_k^2\bigr).$$

**Proposition 2 (CollapseCast fixed point).** Suppose $r$ is constant, $T$ and $H$ are increasing with slopes at most $L$ and $\kappa$, and $(1-\lambda)\max(L,\kappa)<1$. Then $g_k$ converges to the unique $g^*$ with $g^*=H((1-\lambda)g^*)$, and $d_k$ converges to the unique $d^*(\lambda)$ with $d^*=T(\lambda r+(1-\lambda)d^*+\lambda(1-\lambda)g^{*2})$, both geometrically at rate $(1-\lambda)\max(L,\kappa)$.

*Why it holds:* each map shrinks distances by a factor below one (Banach fixed-point theorem); $g_k$ does not depend on $d_k$, so it settles first and enters $d$ as a constant.

*Plain reading: a simulated society settles at a diversity level set by how much real text it keeps reading and how far it drifts, and one-step measurements give both.* Known results are no-drift special cases: with $T(x)=s\,x$ and $\lambda=0$, $d_k=s^k d_0$, the shrinkage of recursive training [43]; with $L\le 1$, any $\lambda>0$ keeps the loop away from zero [46]; with $T(x)=c+s\,x$ and $\lambda=0$, the loop settles at its own attractor $c/(1-s)$ [47]. Without drift and with proportional $T$, the fixed-point ratio and the smallest real share that keeps a target ratio $\rho_0$ are

$$\rho^*(\lambda) = \frac{s\lambda}{1-s(1-\lambda)}, \qquad \lambda_{\min}(\rho_0) = \frac{\rho_0(1-s)}{s(1-\rho_0)}.$$

**Worked example (illustrative).** If one step keeps $s = 0.90$ of distinctiveness, then $\lambda=0.5$ settles at $\rho^* = 0.45/0.55 \approx 0.82$; replace mode reaches $0.9^9 \approx 0.39$ after nine years; and keeping 80% of real distinctiveness requires $\lambda_{\min} = 0.08/0.18 \approx 0.44$.

**Corollary (how one-step error grows).** Suppose the fitted maps are off by at most $\varepsilon_T$ and $\varepsilon_H$, the true loop departs from the two-number recursion by at most $\eta$ per step (the *sufficiency gap*, measured below), and both drifts stay below $\bar g$. Then

$$\lvert \hat d^* - d^*\rvert \le \frac{\varepsilon_T + \eta + 2L\lambda(1-\lambda)\bar g\,\varepsilon_H/\bigl(1-(1-\lambda)\kappa\bigr)}{1-(1-\lambda)L}.$$

*Why it holds:* the fixed-point equations differ by at most the numerator, and the contraction divides by one minus its factor. *Plain reading: one-step error is amplified by $1/(1-(1-\lambda)L)$, so forecasts are hardest exactly where little real text is kept.* This is a falsifiable prediction about *which* forecasts fail, not only whether they do (H2).

**CollapseCast as a tool.** About ten one-step runs give $T$, $H$, $d^*(\lambda)$, $\lambda_{\min}$, the convergence rate and the error bound before any long simulation. Dispersion depends only on the centroid norm, so it cannot see rare arguments; we therefore add a third coordinate, the **tail mass** $\tau_k$ (share of claims in topic clusters below 1% frequency in the real seed corpus), with its own one-step map. A *sufficient-state test* estimates $\eta$: inputs matched on $(d, g, \tau)$ but differing in topic structure must give the same outputs within seed noise. A *law-guided schedule* picks each year the smallest $\lambda_k$ whose forecast keeps $\rho\ge\rho_0$. The **feedback excess** $\Delta(k) = \log d_k^{\text{obs}} - \log d_k^{\text{law}}$ is what the forecast misses; negative means self-reinforcing collapse.

### 5.8 Rollouts: simulator residuals as the outcome of a staggered design

Campus $c$ gives every student a licensed AI account in semester $G_c$ (for some, never within the panel). Let $e_{c,u}$ be the frozen-capsule residual of campus $c$ in semester $u$ for a campus-level outcome (Section 6.4). The group-time effect of Callaway and Sant'Anna [40] compares campuses that adopted in $g$ with those not yet treated at $u$:

$$\mathrm{ATT}(g,u)=\mathbb E[e_{c,u}-e_{c,g-1}\mid G_c=g]-\mathbb E[e_{c,u}-e_{c,g-1}\mid G_c>u].$$

*Plain reading: how much more a campus's real pages departed from its capsule after it handed out AI accounts, compared with campuses that had not yet done so, over the same months.* The design needs *parallel trends* (without rollouts, treated and untreated campuses would have changed alike) and *no interference* (one campus's rollout does not move another campus's outcome); the measurement cannot create interference, because campus outcomes are scored against a fixed pre-2023 reference corpus, not against other campuses' current pages (Section 6.4), and E5 checks this by simulation. Real spillovers (writers reading other campuses' pages) remain possible and would tend to shrink the estimated effect toward zero. Because the capsule already writes each campus's own news and topics, parallel trends are needed only for what the capsule misses; this is a different assumption from parallel trends in raw text, checked by pre-rollout effects. Every campus had free ChatGPT, so this measures *institutional provision* on top of it. The first stage, whether the lexical dose $\hat\ell_{c,u}$ rises at $G_c$, says whether provision changed use; the ratio of idea to lexical effects is a Wald estimate (the standard instrumental-variable ratio: effect on the outcome divided by effect on use) of ideas per AI word (Figure 8).

## 6. Methods

### 6.1 Data

**Campus extracts.** Ten Parquet files in `data/` hold 41,631 rows (41,569 distinct URLs) for 2010 to 2024; the brainstorm reports 37,272 articles [2], so the first task is a reconciled manifest.

| Campus | First year with 100+ articles | Articles, 2010 to 2024 | 2023 plus 2024 | Median body (characters) |
|---|---|---|---|---|
| Brown | 2010 | 4,469 | 295 | 4,865 |
| Cornell | 2015 | 3,574 | 556 | 5,038 |
| Dartmouth | 2010 | 4,022 | 387 | 4,683 |
| Harvard (columns, editorials, op-eds) | 2010 | 8,162 | 861 | 4,854 |
| Princeton | 2010 | 5,913 | 447 | 6,982 |
| Penn | 2011 | 4,116 | 523 | 5,203 |
| Yale | 2010 | 6,262 | 379 | 4,800 |
| Stanford (bodies truncated) | 2010 | 5,113 | 198 | 90 |

The primary panel is the seven full-text campuses (Cornell from 2016; Stanford only if a re-scrape recovers full bodies). Some campus-semesters are small (Brown had 89 and 40 pieces in the two halves of 2024), so distinctiveness uses equal subsamples of $n_{\min}$ = min(campus counts, 120), requires $n_{\min}\ge 40$, and falls back to yearly resolution otherwise.

**New collection and periods.** The configuration-driven crawlers (`config/*.yaml`, `src/crawl2parquet.py`) are extended to 2025 and 2026 with frozen extraction rules and 100 sampled pages per campus checked by hand. **2027 pages are not crawled until the prospective prediction rules are registered** (Section 6.3, step 10). Seeds 2010 to 2013; backtests 2014 to 2022; post 2023 to 2026; prospective spring and fall 2027. December 2022 is excluded everywhere.

**AI-access rollout dates.** For each campus, the first semester in which all undergraduates could use a university-licensed general chatbot. Verified so far: Yale announced Clarity on August 28, 2024 [5]; Dartmouth announced its Anthropic and AWS partnership on December 3, 2025, without a start date [6]; Penn's PennChat pilot opened July 7, 2026, with a later full launch to all students [7]; Cornell opens accounts to undergraduates in early 2027 [8]; Harvard's Faculty of Arts and Sciences paid for OpenAI enterprise accounts for all affiliates in a pilot and moved to request-only access after June 2026 [55], start date to be found. Princeton, Brown and Stanford are unverified. In Month 1, two people code every campus from official IT pages and archived snapshots before any residual is seen; Penn and Harvard are also run with an alternative coding.

**Randomized co-writing study.** About 200 US undergraduates, recruited online with IRB approval and paid about USD 15 each, write a 600 to 800 word op-ed for a real 2019 slot (campus, topic, month, brief), randomized to no assistance or a logged chat assistant (`Llama-3.1-70B-Instruct`). The essays give a *human* AI fingerprint and known-share plants for E3.

**Briefs, topics and sections.** Each month's brief keeps the first sentence of up to 12 items (160 tokens) from the Wikipedia "Portal:Current events" revision saved by the end of the following month, so later edits cannot leak. Topics: BERTopic [56] on 2010 to 2013 claim summaries, merged by hand into about 40, then a frozen labeler checked on 400 human-labeled articles. Harvard's files give sections; elsewhere, titles beginning "Editorial" mark board editorials.

**arXiv (second corpus).** The arXiv metadata snapshot [57], **single-version papers only** (the snapshot stores the latest abstract, which could carry post-2022 editing into an earlier date). In each of eight top-level archives, the largest category with at least 1,000 single-version papers in every year from 2010. Units are quarters; slots are (category, month, topic, length bin); no briefs.

**Ethics.** Aggregates only; no author is named, and no article or paper is ever classified as AI-assisted.

### 6.2 Models and tools

| Role | Checkpoint or tool | Notes |
|---|---|---|
| Rolling test and frozen capsules (primary) | `manelalab/chrono-gpt-v1-YYYY1231`, 2009 to 2021 [13] | 1.55B parameters, 1,792-token context, MIT license; five-year lag for the rolling test, one-year lag for frozen capsules |
| Replication and stronger generator | `Diamegs/PIT-4B-YYYY12` base, `201312` to `202112` [14] | About 4B parameters, 2,048-token context; date-filtering rule not stated on the model card, so checked by audit |
| Post-training factor (E2) | `Diamegs/PIT-4B-FT-YYYY12` | Instruction data written by recent models; never used for the counterfactual |
| Held-out family for CollapseCast (E2) | `Qwen/Qwen3-1.7B-Base` [58] | 1.7B, pretraining only, Apache 2.0; closed loops only, where lookahead does not matter |
| Spike-in editors and co-writing assistant | `meta-llama/Llama-3.1-70B-Instruct` [59], `Qwen/Qwen3-32B`, `gpt-4o-mini-2024-07-18` [60] | Instructions sampled from WildChat-1M editing requests [61] |
| Claim summarizer | `Qwen/Qwen3-8B`, non-thinking, greedy | JSON: main claim, up to three reasons, requested action |
| Embeddings | `Qwen/Qwen3-Embedding-8B` [62] on claim summaries; `text-embedding-3-large` at 1,024 dimensions [63] on full text | Content view and the brainstorm's full-text view |
| Libraries | `transformers`, `peft`, vLLM [64], `vendi-score` [65], `mauve-text` [66], Min-K% Prob [67], `statsmodels`, scikit-learn | |

### 6.3 Procedure

Figure 4 shows one origin and target period.

![Numbered flowchart: past pages tune a capsule, an audit checks it, target-year slots drive generation, real and simulated pages are scored, and residuals enter a calibrated test with backtests.](images/pipeline.svg)

*Figure 4. Method pipeline for one target period. Past real pages tune the capsule (steps 1 to 3); the target year's real pages supply slots (4) and are scored beside the simulated pages (5, 6); residuals (7) enter the calibrated test (8) together with the backtest residuals.*

1. **Manifest.** Deduplicate URLs and near-duplicates (MinHash on word 5-grams, Jaccard above 0.8), strip navigation, assign sections, log exclusions.
2. **Blueprints.** For every real article, record campus, section, month, topic and length quintile, and attach the month's brief.
3. **Capsules.** For each unit, load the base checkpoint at the stated lag and train LoRA (rank 16, scaling 32, dropout 0.05, attention and MLP projections) for two epochs on all campuses' articles in the four-year window, loss on article tokens only; hyperparameters tuned on 2013 alone and frozen. A control header looks like:

   ```text
   <campus=yale> <section=column> <date=2019-03> <topic=housing> <len=3>
   <news> first sentences of March 2019 items </news>
   <title>
   ```

4. **Lookahead audit (diagnostic, not a certificate).** Membership tests (which guess whether a text was in a model's training data) often fail and can mistake time shift for memorization [68], so Min-K% Prob [67] is first validated on tuning-window articles against 10% of same-year articles held out of tuning; only then is it applied to target articles. Agreement between the independently built ChronoGPT and PIT families is a second check.
5. **Generation.** $R=3$ articles per slot by ancestral sampling (each next token drawn from the model's full probabilities; temperature 1.0, at most 1,400 new tokens); outputs with any word 4-gram repeated more than five times are resampled up to three times, then flagged.
6. **Length matching.** Each simulated article and its slot's real article are cut to the shorter length.
7. **Scoring** of all outcomes of Section 6.4 for real and simulated corpora.
8. **Residuals** per unit, with Monte Carlo standard errors across replicates.
9. **Baselines** with the same information set: persistence; linear trend; reweighted past; a **direct predictor** (ridge regression of each outcome on its lags, topic shares and brief keywords); an untuned time-sliced generator.
10. **Register** timestamped deposits: (a) the E4 and E5 plan and coded rollout dates, before any post-2022 simulation; (b) CollapseCast forecasts, before any long run is scored; (c) 2027 prediction rules before any 2027 page is crawled, each a function from a 2027 slot blueprint to an interval: in January 2027, the no-AI rule (hashed capsule weights, seeds, generation, length-matching and scoring code, calibration residuals); in May 2027, the AI-adjusted rule (counterfactual plus $\hat a$ times the fingerprint, Cornell's shifted by the rollout effect). Slots, topics, lengths and briefs come from the 2027 pages and news, so these are not numerical forecasts: after each crawl a team member outside the analysis extracts slots and lengths blind, the rules are run on them, and the resulting intervals are deposited before any real 2027 page is scored (prospective conditional validation).
11. **Release** code, manifests, slots, brief revision IDs, simulated corpora, residuals and the deposits as TimeCapsule-Bench.

### 6.4 Measurements

Let $\phi(x)$ be a unit-length embedding: the *content* view embeds the claim summary, the *full-text* view embeds the article.

**Dispersion.** $D(Y)=\frac{2}{n(n-1)}\sum_{i<j}\bigl(1-\phi(x_i)^\top\phi(x_j)\bigr)$. *Plain reading: the average distance between two articles picked at random.* For unit vectors it equals $\frac{n}{n-1}\bigl(1-\lVert\bar\phi\rVert^2\bigr)$, the sample version of $D(P)$ in Section 5.7.

**Distinctiveness (primary).** Pool equal-size campus subsamples into $Y_{\cdot,u}$ and compute

$$\mathrm{Dist}_u = 1-\frac{\frac{1}{C}\sum_{c=1}^{C} D(Y_{c,u})}{D(Y_{\cdot,u})}.$$

*Plain reading: the extra distance between articles from different campuses, as a share of all distance; zero means the campuses are interchangeable.* It is a between-campus counterpart of similarity-sensitive diversity in ecology [69].

**Campus-level distinctiveness (for rollouts).** $\mathrm{Dist}_{c,u}=1-D(Y_{c,u})/D(Y_{c,u},\mathcal R_{-c})$, where the denominator is the average distance between an article from campus $c$ in semester $u$ and one from a **fixed pre-treatment reference corpus** $\mathcal R_{-c}$: 120 articles from each other campus, sampled once from January 2020 to November 2022 and never changed. *Plain reading: how much closer a campus's articles are to each other than to what the other campuses wrote before chatbots.* A contemporaneous comparison (other campuses' articles from the same semester) would let one campus's rollout move every other campus's outcome, which breaks the no-interference assumption of the rollout design; with the fixed reference, $\mathrm{Dist}_{c,u}$ depends only on campus $c$'s own pages, and the frozen capsule that writes its simulated twin was tuned only on pages before December 2022. Simulated pages are scored against the same $\mathcal R_{-c}$, so the residual removes any slow drift away from the reference.

**Within-year signature.** Cross-validated campus classification accuracy on content embeddings within one year.

**Argument novelty.** Each summary yields claim units (main claim and reasons). A unit is novel if no unit in a **fixed-size reference set**, 1,500 claims sampled from the same campus's previous three years, is a paraphrase of it:

$$N_{c,u}=\frac{1}{\lvert U_{c,u}\rvert}\sum_{v\in U_{c,u}}\mathbf 1\Bigl\{\max_{w\in \mathcal R_{c,u}}\phi(v)^\top\phi(w)<\theta\Bigr\}.$$

*Plain reading: the share of this period's claims the campus had not recently made.* $\theta$ gives 90% precision on 600 human-labeled nearest-neighbor pairs. For rollouts, the reference set is instead fixed at 1,500 claims from the same campus's 2020 to November 2022 pages, so a campus's earlier treated semesters never enter its own reference.

**Lexical-marker rate.** Occurrences per 10,000 words of a fixed list of words that rose sharply in LLM-era text, chosen from pre-2023 polisher outputs only.

**Fidelity summaries.** Vendi score [65] (the effective number of distinct articles in a corpus); MAUVE [66] (how close the simulated and real text distributions are); classifier two-sample accuracy [70] (how well a trained classifier tells real from simulated; 50% means indistinguishable); blind human discrimination of slot-matched pairs.

**Summarizer validation.** 120 articles get four human-checked edits each (style-only paraphrase, changed conclusion, added reason, reversed stance); the content view must move little for paraphrases and clearly for the rest.

**Lexical dose.** A campus-semester share of AI-modified wording $\hat\ell_{c,t}$ from the distributional estimator of Liang et al. [29]: fit $P=(1-a)P_{\text{human}}+aP_{\text{AI}}$ by maximum likelihood on word frequencies, with $P_{\text{human}}$ from 2016 to 2021 text and $P_{\text{AI}}$ from the same text after polishing; it must return near zero on held-out 2022 text and recover planted shares. It is never computed for a single article; with rollouts it becomes the first stage (Section 5.8).

### 6.5 Statistical analysis

**Primary test.** Proposition 1 on content distinctiveness, 18 backtest and 8 post semesters, ChronoGPT capsules at a constant five-year lag; significant only if both the all-assignment and the cyclic-shift $p$ are below 0.05. A secondary test uses 2025 to 2026 alone, which no one has inspected. A PIT-4B replication starts in 2018 (10 backtest semesters).

**Effect size and AI-equivalent share.** $\hat\tau$ by horizon from the frozen capsules, using only the eligible origins of Section 5.5 (ChronoGPT: 9, 8, 7 and 6 origins for 2023, 2024, 2025 and 2026; PIT-4B: 8, 7, 6 and 5), each horizon's band reported at its attainable coverage (80% down to 71% for ChronoGPT, 78% down to 67% for PIT-4B). $\hat a$ follows Proposition 3, with $B$ the largest drift across leave-one-origin-out backtests; *ideas per AI word*, $\hat a/\hat\ell$, gets an interval from joint permutation and bootstrap, a diagnostic like that for $\hat a$.

**Rollouts.** Callaway and Sant'Anna group-time effects [40] on campus-level residuals of distinctiveness and novelty, both scored against the fixed pre-treatment references of Section 6.4 so that a control campus's outcome cannot move when another campus is treated (no interference), with not-yet-treated campuses as controls, aggregated by event time; Sun and Abraham's interaction-weighted estimator [41] as a check. With seven campuses, cluster standard errors are unreliable, so the main $p$-value permutes coded adoption semesters across campuses ($7! = 5{,}040$ assignments), which assumes that, given the capsule, which campus adopted when is unrelated to its residual path; a wild cluster bootstrap is reported beside it. Rambachan and Roth bounds [42] allow post-rollout departures from parallel trends up to $\bar M$ times the largest pre-rollout one, reported for $\bar M\in\{0, 0.5, 1\}$. The first stage is the same estimator on $\hat\ell_{c,u}$; the Wald ratio is reported only with an Anderson-Rubin interval, which stays valid if the first stage is weak. Power is measured by planting 20% AI drafts in one campus from a placebo adoption date.

**Prospective conditional scoring.** For each campus, 2027 semester and outcome: coverage of the intervals the registered rules give on the blind-extracted slots, judged against the coverage their calibration sample allows (Section 5.5), and the log-score difference between the AI-adjusted and no-AI rules; Cornell's change relative to not-yet-treated campuses against its interval.

**Equivalence.** If the primary test does not reject, two one-sided tests against a registered margin of one fifth of the 2014 to 2022 decline in real distinctiveness decide between "bounded" and "inconclusive".

**CollapseCast (E2).** $T$, $H$ and the tail-mass map are fitted by isotonic regression (a curve constrained to only rise); $\varepsilon_T$, $\varepsilon_H$ come from bootstrap refits and $\eta$ from the sufficient-state pairs. The recipe is fixed on the ChronoGPT campus cell alone, then applied unchanged to the other cells. The observed fixed point comes from fitting $d_k = d^* + (d_0-d^*)\theta^k$ to each trajectory; a cell counts as converged only if the 90% interval for $\theta$ lies below 1 and the last step moves less than seed noise, and unconverged cells are scored year by year against the forecast trajectory. $\Delta(k)$ uses a cell-by-year mixed model.

**Power.** With independent semesters, a one-sided 5% test has 80% power for a mean shift of about $2.487\sqrt{1/8+1/18}\approx 1.06$ residual spreads; E3 replaces this approximation with spike-in power.

**Blinding.** Post-2022 simulations are generated only after registration, and the analyst who tunes on backtests does not see post-period residuals before then.

## 7. Experiments

| Experiment | Question | Hypotheses | Figure |
|---|---|---|---|
| E1 Open-loop backtests | SQ1 | H1, H4 | 2 |
| E2 CollapseCast | SQ2 | H1, H2, H3 | 3, 5 |
| E3 Calibration and known-truth validation | gate for SQ3 and SQ4 | H4 | 6 |
| E4 Campus counterfactual | SQ3 | H5 | 7 |
| E5 Rollouts and the 2027 prospective check | SQ4 | H6 | 8 |
| E6 arXiv replication | SQ5 | H7 | |

### E1. Open-loop backtests and baselines (SQ1, H1, H4)

- **Setup.** Rolling ChronoGPT capsules for 2014 to 2022 (18 semesters) and PIT-4B for 2018 to 2022; frozen backtests from year-end origins 2013 to 2021 (ChronoGPT) and 2014 to 2021 (PIT-4B) at horizons 1 to 8 semesters, keeping only origin-target pairs whose target ends by November 2022 (the table in Section 5.5); $R=3$. Fidelity: MAUVE, two-sample classifier, 600 blind slot-matched pairs. Lag ablation at 1, 3 and 5 years.
- **Prediction (illustrative).** $\rho$ of 0.80 to 0.95 for distinctiveness; positive skill against the direct predictor in semesters with topic shifts; raters pick the real article 60% to 70% of the time.
- **What would change our mind.** Skill no better than the direct predictor (generating text is not needed for SQ3), or a residual spread as large as the 2017 to 2022 real change.
- **Cost.** About 90 GPU-hours (LoRA about 31, generation about 44, scoring about 15).

### E2. CollapseCast across families and domains (SQ2, H1, H2, H3)

- **Setup.** Six cells: on campus pages, ChronoGPT (`chrono-gpt-v1-20131231`), PIT-4B base, `PIT-4B-FT` and the held-out `Qwen3-1.7B-Base`; on arXiv, ChronoGPT and Qwen3-1.7B-Base. Every run tunes on 2,000 articles from a fixed base, so only the origin of the text differs.
  1. *One-step maps.* Inputs from real 2014 to 2016 text at five dispersion levels (sampling 2, 5, 10, 20 or 40 topic clusters) and two centroid offsets, two seeds; plus three sufficient-state pairs matched on $(d, g)$.
  2. *Registered forecasts* of $\hat\rho^*(\lambda)$, $\hat\lambda_{\min}(0.8)$ and the convergence rate for every cell.
  3. *Closed loops* seeded on real 2013 text, $\lambda\in\{0, 0.25, 0.5\}$, two seeds, six simulated years (nine for the ChronoGPT campus cell). A seventh, held-out *protocol* cell repeats the Qwen campus cell with full fine-tuning instead of LoRA.
  4. *Schedules.* In two cells, the law-guided schedule against fixed $\lambda=0.5$ and against accumulating all past data [45], at the same number of real articles; outcomes are $\rho$ and the tail mass of rare arguments.
- **Prediction (illustrative).** Errors under 0.05 in at least five cells (Figure 5); two numbers beat one where the centroid drifts; $\Delta<0$ for `PIT-4B-FT`; the law-guided schedule keeps $\rho\ge 0.8$ with about a third less real text.
- **What would change our mind.** Large errors in the held-out family or domain, or a sufficient-state test that fails for every small set of coordinates.
- **Cost.** About 520 short runs (about 70 GPU-hours), about 540 million generated tokens (about 60) and scoring (about 25): about 155. A rare-argument audit (150 claims from long runs checked against the real rare set) takes 5 annotation hours.

![Illustrative scatter: registered one-step forecasts of the long-run diversity ratio against observed values for six family-by-domain cells and three real-text shares, close to the diagonal, with one held-out cell slightly off.](images/collapsecast.svg)

*Figure 5. What CollapseCast passing H2 would look like (illustrative, hypothetical values). Each point is one cell and one real-text share $\lambda$: the long-run ratio $\rho^*$ (simulated over real diversity) forecast from one training step (x) against the value observed after six to nine simulated years (y). The band marks absolute errors under 0.05, a tolerance, not an uncertainty interval. Open points are the held-out family; one misses by 0.06, which H2 allows (5 of 6 cells).*

### E3. Calibration and known-truth validation (H4; the gate for E4 and E5)

- **Setup.** (i) *Null simulations*: 1,000 block-resampled residual series (blocks of two semesters), each with a random placebo launch, plus tests for linear trend and lag-1 autocorrelation in the 18 pre-period residuals (checks of A1). (ii) *Placebo launches* each semester from spring 2017 to spring 2019, each with eight pseudo-post semesters ending by 2022. (iii) *Spike-ins*: polish every 2014 to 2022 article once per editor (about 22,600 articles) and write drafts from title and slot; after two placebo dates, replace $a\in\{10, 20, 30\}\%$ of articles in scored text and later tuning windows, retune, rerun. (iv) *Fingerprints* from (iii) and from reweighted real semesters. (v) *Blind recovery*: 60 blocks with secret shares from 0 to 30%. (vi) *Co-writing plants*: 20 matched block pairs with real articles replaced at a secret share by assisted or by unassisted essays; the difference in $\hat a$ must recover the effect measured directly on the randomized essays.
- **Prediction (illustrative).** Null rejection near 5%; 80% power near $a=20\%$ for drafts and $30\%$ for polishing (Figure 6); AI and non-AI fingerprints more than 45 degrees apart; intervals cover the secret share in at least 80% of blind blocks.
- **What would change our mind.** Null rejection above 7.5%; 30% drafts undetected (E4 then reports a negative power result); or a co-writing fingerprint outside the span of the machine recipes (it then becomes a recipe, and V2 is re-examined).
- **Cost.** About 30 device-hours of polishing, 35 for spiked retuning and generation, 25 for rescoring: about 90. The co-writing study costs about USD 3,000.

![Illustrative power curves: AI-drafted replacements reach 80 percent detection near 20 percent replaced, AI-polished originals near 30 percent.](images/power_curve.svg)

*Figure 6. Spike-in power (illustrative, hypothetical curves). At zero replacement the detection rate is the 5% false-alarm rate; the share where a curve crosses 80% is the minimum detectable replacement share for that editing recipe.*

### E4. The campus counterfactual, 2023 to 2026 (SQ3, H5)

- **Setup.** Collect 2025 and 2026; run the registered rolling test (ChronoGPT, 26 semesters), the PIT replication, the frozen runs (`chrono-gpt-v1-20211231` and `PIT-4B-202112`, LoRA on December 2018 to November 2022), $\hat a$ with its drift-robust interval, the misfit statistic and ideas per AI word. Secondary: dispersion, novelty, full-text dispersion, board editorials versus signed pieces.
- **Prediction (illustrative).** Distinctiveness and novelty below the band from 2024, widening through 2026 (Figure 7); $\hat a$ positive but below $\hat\ell$, so fewer than one idea per AI word.
- **What would change our mind.** No rejection with 80% power at 20% drafts: the result is then an equivalence bound. A misfit outside its null range, or a better match to composition or topic: a calibrated break *not* attributable to AI editing.
- **Cost.** About 15 GPU-hours and 10 human hours of crawl checks.

![Illustrative standardized gaps by year: nine year-ahead backtest gaps before the ChatGPT line; after it, each year has its own band with coverage 80, 78, 75 and 71 percent; 2023 is inside its band and 2024 to 2026 fall below.](images/calibration_band.svg)

*Figure 7. What a chatbot-era departure would look like (illustrative, hypothetical values). Zero is the simulator's usual gap at each horizon. Each post-release year has its own band: the range of the backtest gaps at that horizon whose targets end by November 2022. With 9, 8, 7 and 6 eligible ChronoGPT origins, the bands cover 80%, 78%, 75% and 71% (Section 5.5). Departures here begin in 2024.*

### E5. Campus rollouts and the registered 2027 prediction rule (SQ4, H6)

- **Setup.** Coded adoption semesters; campus-level frozen-capsule residuals for distinctiveness and novelty, 2014 to 2026; the estimators of Section 6.5. *Interference check:* in backtest data, replace 20% of one campus's articles with AI drafts from a placebo date and rescore; under the fixed-reference outcomes the other six campuses' outcomes and residuals must stay exactly unchanged and their estimated effects zero, while the contemporaneous version of $\mathrm{Dist}_{c,u}$ is computed beside it to show the spillover it would have created. Deposit the 2027 prediction rules in January and May 2027; crawl spring 2027 in June and fall 2027 in January 2028; run the rules on the blind-extracted slots, deposit the intervals, then score.
- **Prediction (illustrative).** Flat pre-rollout effects; the lexical dose rises at adoption; campus residuals fall by about one backtest SD within two semesters (Figure 8); on the 2027 slots the AI-adjusted rule beats the no-AI one, and Cornell's spring 2027 change lies in the interval its registered rule gives.
- **What would change our mind.** Pre-rollout effects outside the honest bounds (adoption followed trends), a flat first stage (provision did not change use beyond free tools), or a missed prospective interval.
- **Cost.** About 10 GPU-hours; 8 human hours to code rollout dates.

![Illustrative event study: effect of campus-wide AI access on campus residuals by semester relative to adoption, near zero before and falling to about minus one spread after, with intervals.](images/rollout_event_study.svg)

*Figure 8. What a rollout effect would look like (illustrative, hypothetical values). Each filled point is the estimated effect on campus-level distinctiveness residuals, in backtest standard deviations, at a given number of semesters before or after a campus gave every student an AI account, relative to semester -1 (open point, fixed at zero) and to campuses not yet treated. Bars are 90% intervals; zero means no rollout-associated change.*

### E6. arXiv replication and positive control (SQ5, H7)

- **Setup.** Eight categories; quarters from 2014 to 2026 (2022 Q4 excluded): 35 backtest and up to 15 post units; 500 slots per category-quarter, $R=2$; rolling ChronoGPT capsules. Positive control: the lexical-marker rate must break upward. Outcomes: between-category distinctiveness and within-category dispersion, with $\hat a$ and $\hat\ell$ by category compared with the published ordering (computer science high, mathematics low) [31].
- **Prediction (illustrative).** A marker break in every category, largest in computer science; distinctiveness effects ranked with dose.
- **What would change our mind.** A missed marker break would show the instrument is too blunt even where the effect is known.
- **Cost.** About 45 GPU-hours.

**Robustness (about 25 GPU-hours).** Full-text view; a second summarizer (`Llama-3.1-8B-Instruct`); briefs removed; real headlines added; section and length reweighting; pieces about AI dropped; temperatures 0.8 and 1.2; expanding windows.

## 8. Feasibility, timeline, and resources

| Month | Milestone | Output | Gate before moving on |
|---|---|---|---|
| 1 (Dec 2026) | Manifest, crawl through fall 2026, briefs, topics, arXiv selection, rollout coding, IRB submission, profiling | Data v0 | 95% of sampled pages pass extraction checks; rollout codes agree |
| 2 (Jan 2027) | E1 rolling ChronoGPT; audit and metric validation; first 2027 deposit; co-writing study | First residuals | Membership test separates the known contrast |
| 3 | E1 PIT; E3 | Calibration report | Null rejection at or below 7.5%; blind coverage at least 80% |
| 4 | E2 one-step maps; register CollapseCast forecasts and the E4 and E5 plan | Paper 1 draft (CollapseCast and benchmark) | Forecasts deposited before closed loops are scored |
| 5 | E4, E5 retrospective, E6; E2 closed loops | Counterfactual, rollouts, replication | |
| 6 (May 2027) | Robustness; human realism study; second 2027 deposit | Robustness tables | AI-adjusted rule deposited before the crawl |
| 7 (Jun 2027) | Spring 2027 crawl, blind slot extraction and scoring; writing; TimeCapsule-Bench release | Paper 2; benchmark | Fall 2027 scored in January 2028 as an addendum |

**GPU budget (Stanford HAIC H100 device-hours; planning estimates, about 2,500 generated tokens per second for the 4B model, replaced by profiling in Month 1).** E1 about 90, E2 about 155, E3 about 90, E4 about 15, E5 about 10, E6 about 45, robustness about 25: about 430, or **about 540 with 25% for restarts**.

**Annotation budget (the scarce resource).**

| Task | Size | Hours |
|---|---|---|
| Real-versus-simulated discrimination | 600 pairs, 1.5 minutes each, 20% double-coded | 18 |
| Paraphrase labels for $\theta$ (retrieved nearest neighbors) | 600 pairs, two raters, 0.6 minutes each | 12 |
| Claim-summary fidelity | 200 articles, 3 minutes each | 10 |
| Summarizer sensitivity edits (check four edits per article) | 120 articles, 8 minutes each | 16 |
| Topic labels | 400 articles, two raters, 0.5 minutes each | 7 |
| Crawl checks for 2025 to 2027 | 900 pages | 8 |
| Rollout-date coding (two coders, eight campuses) | | 8 |
| Rare-argument audit (E2) | 150 claims, 2 minutes each | 5 |
| Adjudication | | 10 |
| **Total** | | **about 94** |

The co-writing study uses participants, not annotators: about 200 writers at about USD 15 each (about USD 3,000), with IRB review in Month 1. API use is limited to `text-embedding-3-large` on real and simulated subsets and `gpt-4o-mini` as one of three editors.

## 9. Risks, and what we learn even if the main hypothesis fails

- **A1 may fail** (editorial turnover, a changing pool of writers, the 2020 shock). Null simulations and placebos test it; the drift bias bound for $\hat a$ states how much simulator drift a conclusion survives; the rollout design does not rely on A1 at all; arXiv shows the instrument on a shock of known sign.
- **Rollouts may be weak or endogenous.** Every student already had free ChatGPT, so provision may change little (the first stage says so); campuses may have adopted because use was rising (pre-trends and honest bounds say so). With seven campuses power is modest, so we report the measured minimum detectable effect.
- **Co-writers are not campus columnists.** The study validates recovery of a known effect, not the campus effect's size; matched unassisted essays separate writer population from assistance.
- **Prospective leakage.** 2027 pages are public; the team does not crawl them before the rules are deposited, and analysts see only blind-extracted slots until the resulting intervals are deposited. The check is conditional on realized slots, so it does not test forecasts of topic mix or length.
- **Slot conditioning hides channels.** Effects through topic choice or length are not counted; we report them descriptively.
- **Time capsules may write poorly.** Stable bias is calibrated away; unstable bias makes E4 inconclusive but leaves CollapseCast and the benchmark intact.
- **Hidden lookahead and style-sensitive measures.** The validated membership diagnostic, two independent families and lag ablations; the summarizer sensitivity set and a second summarizer.
- **Ethics.** Public texts only; we publish aggregates, synthetic text and IDs, never attributing AI use to a person, article or paper.

**What we learn if hypotheses fail.** H5 failing with good power gives the first calibrated equivalence bound on chatbot-era convergence in this genre. H4 failing shows that even lookahead-free simulators cannot be calibrated on discourse, a warning for social simulation. H2 failing in the held-out family means collapse cannot be forecast from one step, so long runs must be monitored directly. H3 failing means post-training changes the per-step loss but not its compounding. H6 failing with a strong first stage says institutional provision changed wording but not ideas. Every outcome leaves TimeCapsule-Bench.

## 10. Learn more: course modules

| Topic | Course | Module | Supports | What you will learn |
|---|---|---|---|---|
| Pretraining corpora and cutoffs | Stanford CS224N | [Pretraining (Scaling, Systems, Data)](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture07-pretraining.pdf) | 5.1, 6.2 | How pretraining data are assembled, and why their dates decide what a model can know |
| LoRA campus tuning | Stanford CS224N | [Efficient Adaptation (Prompting + PEFT)](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture09-peft.pdf) | 6.3, step 3 | How LoRA adapts a large model by training small low-rank matrices |
| Rolling-origin evaluation | USAAIO | [Time Series](https://usaaio.guide/module/?id=time-series) | 5.1, 5.4 | Time-ordered evaluation that never peeks at the future |
| Tests and power | USAAIO | [Statistical Inference](https://usaaio.guide/module/?id=statistics-hypothesis-testing) | 5.4, 5.8, 6.5 | Hypothesis tests, p-values and how much data a test needs |
| Fidelity and diversity metrics | USAAIO | [Evaluating Generative Models](https://usaaio.guide/module/?id=evaluating-generative-models) | 6.4 | Why a generator needs several measurements tied to its intended use |
| Calibrated uncertainty | UvA Deep Learning | [Tutorial 2: Comparison to other methods of uncertainty quantification](https://uvadlc-notebooks.readthedocs.io/en/latest/tutorial_notebooks/DL2/Bayesian_Neural_Networks/dl2_bnn_tut2_student_with_answers.html) | 5.5 | What it means for an uncertainty estimate to be calibrated |
| Fixed points and dynamics | UvA Deep Learning | [DS - Dynamical Systems & Neural ODEs](https://uvadlc-notebooks.readthedocs.io/en/latest/tutorial_notebooks/DL2/Dynamical_systems/dynamical_systems_neural_odes.html) | 5.7 | How a state evolves under a dynamical system, the setting for fixed points and stability |
| Long horizons and agents | Stanford CS329A | [Agentic Evaluations & Long-Horizon Tasks](https://cs329a.stanford.edu/#schedule) | 5.7; E2 | How errors accumulate over long horizons and how agents are evaluated |

## References

[1] OpenAI (2022). Introducing ChatGPT. Blog post, November 30, 2022. https://openai.com/index/chatgpt/

[2] Project brainstorm (2026). Special theme: Homogenization and knowledge collapse in LLMs (research overview and ACL 2027 project ideas). Internal document in this repository. [../reference/acl_2027_brainstorm.pdf](../reference/acl_2027_brainstorm.pdf)

[3] Supreme Court of the United States (2023). Students for Fair Admissions, Inc. v. President and Fellows of Harvard College, No. 20-1199, decided June 29, 2023 (slip opinion). https://www.supremecourt.gov/opinions/22pdf/20-1199_hgdj.pdf

[4] Abadie, A., Diamond, A., & Hainmueller, J. (2010). Synthetic control methods for comparative case studies: Estimating the effect of California's tobacco control program. Journal of the American Statistical Association, 105, 493–505. https://doi.org/10.1198/jasa.2009.ap08746

[5] Yale University, Office of the Provost (2024). Advancing Yale's leadership in artificial intelligence: Support for faculty, students, and staff. Announcement, August 28, 2024. https://provost.yale.edu/news/advancing-yales-leadership-artificial-intelligence-support-faculty-students-and-staff

[6] Dartmouth College (2025). Dartmouth announces AI partnership with Anthropic and AWS. News release, December 3, 2025. https://home.dartmouth.edu/news/2025/12/dartmouth-announces-ai-partnership-anthropic-and-aws

[7] University of Pennsylvania, Weitzman School of Design IT (2026). Introducing PennChat: AI pilot launching July 7. Announcement, July 1, 2026. https://www.design.upenn.edu/it/announcement/introducing-pennchat-ai-pilot-launching-july-7

[8] Cornell University (2026). New AI tools coming to faculty, students, and staff. University statement, October 26, 2026. https://statements.cornell.edu/2026/20261026-new-ai-tools.cfm

[9] Argyle, L. P., Busby, E. C., Fulda, N., Gubler, J. R., Rytting, C., et al. (2023). Out of one, many: Using language models to simulate human samples. Political Analysis, 31, 337–351. https://arxiv.org/abs/2209.06899

[10] Park, J. S., O'Brien, J. C., Cai, C. J., Morris, M. R., et al. (2023). Generative agents: Interactive simulacra of human behavior. arXiv:2304.03442. https://arxiv.org/abs/2304.03442

[11] Anthis, J. R., Liu, R., Richardson, S. M., Kozlowski, A. C., Koch, B., Brynjolfsson, E., Evans, J., & Bernstein, M. S. (2025). Position: LLM social simulations are a promising research method. ICML 2025, PMLR 267, 81005–81034. https://arxiv.org/abs/2504.02234

[12] Drinkall, F., Rahimikia, E., Pierrehumbert, J. B., & Zohren, S. (2024). Time Machine GPT. Findings of NAACL 2024. https://aclanthology.org/2024.findings-naacl.208/

[13] He, S., Lv, L., Manela, A., & Wu, J. (2025). Chronologically consistent large language models. arXiv:2502.21206. https://arxiv.org/abs/2502.21206 (checkpoints: https://huggingface.co/manelalab)

[14] Kelly, B., Malamud, S., Schwab, J., & Xu, T. A. (2026). Scaling point-in-time language models: Enabling economic evaluation of embeddings. arXiv:2607.11889; also NBER Working Paper 35247. https://arxiv.org/abs/2607.11889 (checkpoints: https://huggingface.co/Diamegs)

[15] Li, J., Armandpour, M., Mirzadeh, I., Mehta, S., et al. (2025). TiC-LM: A web-scale benchmark for time-continual LLM pretraining. ACL 2025. https://aclanthology.org/2025.acl-long.1551/

[16] Gao, Z., Jiang, W., & Yan, Y. (2025). Detecting lookahead bias in LLM forecasts. arXiv:2512.23847. https://arxiv.org/abs/2512.23847

[17] Ye, X., Dineen, J., Zhu, E., Lu, S., Song, K., & Zhou, B. (2026). Hindcast: Replaying prediction markets to evaluate LLM forecasters. arXiv:2607.14051. https://arxiv.org/abs/2607.14051

[18] Li, C., & Flanigan, J. (2024). Future language modeling from temporal document history. ICLR 2024. https://arxiv.org/abs/2404.10297

[19] Park, J. S., Zou, C. Q., Kamphorst, J., Egan, N., et al. (2024, revised 2026). AI simulations grounded in rich self-reports increase accuracy and reduce distortion (first posted as "Generative agent simulations of 1,000 people"). arXiv:2411.10109. https://arxiv.org/abs/2411.10109

[20] Chuang, Y.-S., Goyal, A., Harlalka, N., Suresh, S., et al. (2023). Simulating opinion dynamics with networks of LLM-based agents. arXiv:2311.09618. https://arxiv.org/abs/2311.09618

[21] Wang, A., Morgenstern, J., & Dickerson, J. P. (2024). Large language models that replace human participants can harmfully misportray and flatten identity groups. Accepted at Nature Machine Intelligence. arXiv:2402.01908. https://arxiv.org/abs/2402.01908

[22] Xie, Y., Liang, L., Li, S., Lu, Y., Xiao, Z., et al. (2026). Evaluating the statistical realism of LLM-generated social science data. Proceedings of the National Academy of Sciences, 123. https://doi.org/10.1073/pnas.2538145123

[23] Ziaei, R. (2026). The limits of simulated societies: How post-training and survey fine-tuning erase cross-cultural variance. arXiv:2609.25760. https://arxiv.org/abs/2609.25760

[24] Chen, N., Tong, Y., Yang, Y., He, Y., Zhang, X., Zou, Q., Wang, Q., & He, B. (2026). Diversity collapse in multi-agent LLM systems: Structural coupling and collective failure in open-ended idea generation. Findings of ACL 2026, 251–306. https://aclanthology.org/2026.findings-acl.13/

[25] Tomašević, A., Cvetković, D., Major, S., Maletić, S., et al. (2025). Towards operational validation of LLM-agent social simulations: A replicated study of a Reddit-like technology forum. arXiv:2508.21740. https://arxiv.org/abs/2508.21740

[26] Zhang, X., Lin, J., et al. (2026). SocioVerse2: A longitudinal dynamic social simulation framework under a human-AI co-evolutionary paradigm. arXiv:2609.24911. https://arxiv.org/abs/2609.24911

[27] Cao, Z., Go, Y., Hu, Y., & Sushmita, S. (2026). Temporal flattening in LLM-generated text: Comparing human and LLM writing trajectories. Findings of ACL 2026 (to appear). arXiv:2604.12097. https://arxiv.org/abs/2604.12097

[28] Underwood, T., Nelson, L. K., & Wilkens, M. (2025). Can language models represent the past without anachronism? arXiv:2505.00030. https://arxiv.org/abs/2505.00030

[29] Liang, W., Izzo, Z., Zhang, Y., Lepp, H., et al. (2024). Monitoring AI-modified content at scale: A case study on the impact of ChatGPT on AI conference peer reviews. ICML 2024. https://arxiv.org/abs/2403.07183

[30] Liang, W., Zhang, Y., Codreanu, M., Wang, J., et al. (2025). The widespread adoption of large language model-assisted writing across society. arXiv:2502.09747. https://arxiv.org/abs/2502.09747

[31] Liang, W., Zhang, Y., Wu, Z., Lepp, H., et al. (2024). Mapping the increasing use of LLMs in scientific papers. arXiv:2404.01268 (later published in Nature Human Behaviour as "Quantifying large language model usage in scientific papers"). https://arxiv.org/abs/2404.01268

[32] Kobak, D., González-Márquez, R., Horvát, E.-Á., & Lause, J. (2025). Delving into LLM-assisted writing in biomedical publications through excess vocabulary. Science Advances, 11. https://doi.org/10.1126/sciadv.adt3813 (arXiv:2406.07016)

[33] Yakura, H., Lopez-Lopez, E., Brinkmann, L., de la Serna, I., et al. (2024). Empirical evidence of large language model's influence on human spoken communication. arXiv:2409.01754. https://arxiv.org/abs/2409.01754

[34] Sourati, Z., Karimi-Malekabadi, F., Ozcan, M., McDaniel, C., Ziabari, A., et al. (2026). The shrinking landscape of linguistic diversity in the age of large language models. Nature Human Behaviour, 10, 1925–1942. https://doi.org/10.1038/s41562-026-02550-0 (arXiv:2502.11266)

[35] Moon, K., Kushlev, K., Bank, A., Lira Luttges, B., Viskontas, I., Kaufman, J. C., Johnson, D. R., Duckworth, A., & Green, A. (2026). The link between diverse words and original ideas is weakening in the AI-era college admissions. PsyArXiv preprint, version 6. https://osf.io/preprints/psyarxiv/jsz58_v6

[36] Kim, M.-G., & Desaire, H. (2024). Detecting the use of ChatGPT in university newspapers by analyzing stylistic differences with machine learning. Information, 15(6), 307. https://doi.org/10.3390/info15060307

[37] Doshi, A. R., & Hauser, O. P. (2024). Generative AI enhances individual creativity but reduces the collective diversity of novel content. Science Advances, 10(28). https://doi.org/10.1126/sciadv.adn5290

[38] Chernozhukov, V., Wüthrich, K., & Zhu, Y. (2021). An exact and robust conformal inference method for counterfactual and synthetic controls. Journal of the American Statistical Association, 116, 1849–1864. https://arxiv.org/abs/1712.09089

[39] Kennedy, M. C., & O'Hagan, A. (2001). Bayesian calibration of computer models. Journal of the Royal Statistical Society: Series B, 63, 425–464. https://doi.org/10.1111/1467-9868.00294

[40] Callaway, B., & Sant'Anna, P. H. C. (2021). Difference-in-differences with multiple time periods. Journal of Econometrics, 225, 200–230. https://arxiv.org/abs/1803.09015

[41] Sun, L., & Abraham, S. (2021). Estimating dynamic treatment effects in event studies with heterogeneous treatment effects. Journal of Econometrics, 225, 175–199. https://arxiv.org/abs/1804.05785

[42] Rambachan, A., & Roth, J. (2023). A more credible approach to parallel trends. Review of Economic Studies, 90, 2555–2591. https://doi.org/10.1093/restud/rdad018

[43] Shumailov, I., Shumaylov, Z., Zhao, Y., Papernot, N., Anderson, R., et al. (2024). AI models collapse when trained on recursively generated data. Nature, 631, 755–759. https://doi.org/10.1038/s41586-024-07566-y

[44] Alemohammad, S., Casco-Rodriguez, J., Luzi, L., Humayun, A. I., et al. (2024). Self-consuming generative models go MAD. ICLR 2024. https://arxiv.org/abs/2307.01850

[45] Gerstgrasser, M., Schaeffer, R., Dey, A., Rafailov, R., et al. (2024). Is model collapse inevitable? Breaking the curse of recursion by accumulating real and synthetic data. arXiv:2404.01413. https://arxiv.org/abs/2404.01413

[46] Bertrand, Q., Bose, A. J., Duplessis, A., Jiralerspong, M., & Gidel, G. (2024). On the stability of iterative retraining of generative models on their own data. ICLR 2024. https://arxiv.org/abs/2310.00429

[47] Perez, J., Kovač, G., Léger, C., Colas, C., et al. (2025). When LLMs play the telephone game: Cultural attractors as conceptual tools to evaluate LLMs in multi-turn settings. ICLR 2025. https://arxiv.org/abs/2407.04503

[48] Peterson, A. J. (2025). AI and the problem of knowledge collapse. AI & Society, 40, 3249–3269. https://arxiv.org/abs/2404.03502

[49] Jiang, L., Chai, Y., Li, M., Liu, M., et al. (2025). Artificial Hivemind: The open-ended homogeneity of language models (and beyond). NeurIPS 2025 Datasets and Benchmarks Track. https://arxiv.org/abs/2510.22954

[50] Kleinberg, J., & Raghavan, M. (2021). Algorithmic monoculture and social welfare. Proceedings of the National Academy of Sciences, 118. https://doi.org/10.1073/pnas.2018340118

[51] Hu, E. J., Shen, Y., Wallis, P., Allen-Zhu, Z., et al. (2021). LoRA: Low-rank adaptation of large language models. arXiv:2106.09685. https://arxiv.org/abs/2106.09685

[52] Hyndman, R. J., & Athanasopoulos, G. Forecasting: Principles and Practice (3rd ed.), Section 5.10: Time series cross-validation. OTexts. https://otexts.com/fpp3/tscv.html

[53] Angelopoulos, A. N., & Bates, S. (2021). A gentle introduction to conformal prediction and distribution-free uncertainty quantification. arXiv:2107.07511. https://arxiv.org/abs/2107.07511

[54] Ross, S., Gordon, G. J., & Bagnell, J. A. (2011). A reduction of imitation learning and structured prediction to no-regret online learning. AISTATS 2011. https://arxiv.org/abs/1011.0686

[55] The Harvard Crimson (2026). FAS plans to grant access to Anthropic's Claude, phase out ChatGPT Edu. News article, April 2026. https://www.thecrimson.com/article/2026/4/28/fas-anthropic-claude/

[56] Grootendorst, M. (2022). BERTopic: Neural topic modeling with a class-based TF-IDF procedure. arXiv:2203.05794. https://arxiv.org/abs/2203.05794

[57] Clement, C. B., Bierbaum, M., O'Keeffe, K. P., & Alemi, A. A. (2019). On the use of arXiv as a dataset. arXiv:1905.00075. https://arxiv.org/abs/1905.00075

[58] Yang, A., Li, A., Yang, B., et al. (2025). Qwen3 technical report. arXiv:2505.09388. https://arxiv.org/abs/2505.09388

[59] Grattafiori, A., Dubey, A., Jauhri, A., et al. (2024). The Llama 3 herd of models. arXiv:2407.21783. https://arxiv.org/abs/2407.21783

[60] OpenAI (2024). GPT-4o mini: Advancing cost-efficient intelligence. Blog post, July 18, 2024. https://openai.com/index/gpt-4o-mini-advancing-cost-efficient-intelligence/

[61] Zhao, W., Ren, X., Hessel, J., Cardie, C., et al. (2024). WildChat: 1M ChatGPT interaction logs in the wild. ICLR 2024. https://arxiv.org/abs/2405.01470

[62] Zhang, Y., Li, M., Long, D., et al. (2025). Qwen3 Embedding: Advancing text embedding and reranking through foundation models. arXiv:2506.05176. https://arxiv.org/abs/2506.05176

[63] OpenAI (2024). New embedding models and API updates. Blog post, January 25, 2024. https://openai.com/index/new-embedding-models-and-api-updates/

[64] Kwon, W., Li, Z., Zhuang, S., et al. (2023). Efficient memory management for large language model serving with PagedAttention. SOSP 2023. https://arxiv.org/abs/2309.06180

[65] Friedman, D., & Dieng, A. B. (2022). The Vendi Score: A diversity evaluation metric for machine learning. arXiv:2210.02410. https://arxiv.org/abs/2210.02410

[66] Pillutla, K., Swayamdipta, S., Zellers, R., Thickstun, J., et al. (2021). MAUVE: Measuring the gap between neural text and human text using divergence frontiers. NeurIPS 2021. https://arxiv.org/abs/2102.01454

[67] Shi, W., Ajith, A., Xia, M., Huang, Y., et al. (2023). Detecting pretraining data from large language models. arXiv:2310.16789. https://arxiv.org/abs/2310.16789

[68] Duan, M., Suri, A., Mireshghallah, N., Min, S., Shi, W., Zettlemoyer, L., Tsvetkov, Y., Choi, Y., Evans, D., & Hajishirzi, H. (2024). Do membership inference attacks work on large language models? COLM 2024. https://arxiv.org/abs/2402.07841

[69] Leinster, T., & Cobbold, C. A. (2012). Measuring diversity: The importance of species similarity. Ecology, 93, 477–489. https://doi.org/10.1890/10-2402.1

[70] Lopez-Paz, D., & Oquab, M. (2016). Revisiting classifier two-sample tests. arXiv:1610.06545. https://arxiv.org/abs/1610.06545
