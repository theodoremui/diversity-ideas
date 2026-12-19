# When ChatGPT changes its default model, does campus opinion writing change with it?

> **In one sentence:** We use the dates when ChatGPT changes its default model, and when campuses give students new AI tools, to measure how much student writing copies each model, how much of that style students keep, and how many rare words and ideas future models could lose.
>
> **The ML contribution:**
> - **A test that an update reached human writing.** If students use the chatbot at all, most writing features (counts such as semicolons or a favorite word) should move the same way the model's own writing moved. We state exactly when this sign test is valid, and the extra conditions (shocks that cancel on average, adoption unchanged at the switch) under which the average size of the move can also be read off.
> - **A way to tell copying from lasting change.** One model update cannot separate students who still paste chatbot text from students who absorbed its style. A later update that undoes the change, or randomly assigned assistant use, can.
> - **A formula for what the next model loses.** The share of a rare word or idea that the next model loses is the product of three measurable numbers: how much recent web text it trains on, how much of a model's style passes into published writing, and how much the model already underuses that item. We test the formula by retraining small models for three generations.
> - **Reusable tools.** An archive of each ChatGPT version's writing habits (its "fingerprint"), a synthetic test set with known answers, and a weekly monitor for future updates.
>
> **How this differs from earlier routes:** Proposals [01](../01_audited_coverage/01_audited_coverage.md), [02](../02_causal_redistribution/02_causal_redistribution.md) and [03](../03_conditional_arguments/03_conditional_arguments.md) and the [revised routes](../exploration/revised_routes.md) probe models in controlled experiments; this route uses the provider's own model updates and campus AI rollouts as treatments and human writing as the outcome.
>
> **Status:** Research proposal. No results yet. Figures marked "illustrative" show hypothetical patterns.

## 1. A concrete puzzle from campus opinion pages

For eight years, one punctuation mark held still on campus opinion pages. Across nine local opinion extracts from seven institutions (Brown, Cornell, Dartmouth, Harvard, Princeton, Penn and Yale; Stanford's stored bodies are truncated), the pooled em-dash rate sat between 38 and 45 per 10,000 words in every term from spring 2016 to fall 2023. It was 50.0 in spring 2024 and 60.5 in fall 2024 (95% bootstrap interval 57.2 to 63.5, a range found by resampling articles many times; Figure 1).

![Term-by-term em-dash rate, 2016 to 2024: flat between 38 and 45 per 10,000 words until fall 2023, then 50 in spring 2024 and 60.5 in fall 2024.](images/emdash_terms.svg)

*Figure 1. Em-dashes per 10,000 words in campus opinion pieces, by academic term (real local data; descriptive and unadjusted; Stanford excluded). Points pool words across campuses; the band spans 2016 to 2023 terms; error bars are 95% bootstrap intervals over articles.*

Eight chatbot-linked words ("underscore," "delve" and others) moved on a different schedule: 2.0 to 3.2 per 10,000 words through spring 2023, 3.7 in fall 2023, when the em-dash did not move, and 4.4 in fall 2024 (descriptive counts).

The timing is suggestive but not clean. Fall 2024 was the first full term after GPT-4o entered ChatGPT's free tier on May 13, 2024 [1] and GPT-4o mini replaced GPT-3.5 on July 18, 2024 [2], yet the rise began earlier. Students may draft or polish with a chatbot (**direct use**), or write like it unaided after reading a lot of chatbot prose (**internalization**); or an editor, a site redesign or a new cohort changed things. One before-and-after comparison cannot separate these.

But the chatbot did not stand still. OpenAI changed ChatGPT's default model again and again, each time on a public date (Figure 2): GPT-5 became "the new default for all logged-in users" on August 7, 2025 [3, 4], GPT-5.1 arrived on November 12, 2025, GPT-5.2 Instant became the free default on December 11, 2025, GPT-5.3 Instant followed on March 3, 2026, and GPT-6 reached free users as GPT-6 Luna on October 8, 2026 [4]. Some updates targeted style directly. On November 14, 2025, OpenAI said ChatGPT would obey instructions to avoid em-dashes [5]; the March 3, 2026 notes say GPT-5.3 Instant "reduces unnecessary dead ends, caveats, and overly declarative phrasing" [4].

Campuses switch too, on their own dates. Dartmouth announced campus-wide Claude access on December 3, 2025 [6]; Harvard's Faculty of Arts and Sciences replaced ChatGPT Edu with Claude in spring 2026, as reported by The Daily Princetonian [7]; Penn opened its PennChat pilot on July 7, 2026 [8]; and every Princeton student can request ChatGPT Plus from January 2027 [9].

![Timeline 2022 to 2027 of ChatGPT's free default model against academic terms, with a row showing where each version's fingerprint comes from and a row showing the campus corpus in hand.](images/version_timeline.svg)

*Figure 2. ChatGPT's free-tier default model by academic term (simplified from the release notes [4]) and where each version's fingerprint comes from (API pages checked November 26, 2026 [10, 11]). Selected fingerprint sources are shown (API snapshots are in Table 1); retired GPT-5.x Instant outputs must come from donated chat logs (Section 6.1). "Today" is November 26, 2026; GPT-6's solid segment is observed and the dashed part assumed.*

Each switch is a dated push in a measurable direction: a version switch along the change in the model's style, a campus rollout toward the licensed model, with other campuses as controls. A style guide or a new cohort predicts neither pattern across hundreds of features.

A company whose routine update moves how thousands of people write holds what Hardt, Jagadeesan and Mendler-Dünner (2022) [12] call performative power. And public text trains future models: if people pass a model's habits on, rare words and minority arguments thin out in the next model's data. We measure that human link, then test in controlled retraining how much tail loss it causes.

## 2. Research question and hypotheses

### Primary question

**When a model provider switches the default model behind its chatbot, how much of the change in the model's writing passes into human writing at once (direct use), how much do people keep after the model moves on (internalization), and how much does this pass-through erode the rare content of the next model trained on public text?**

### Sub-questions

- **SQ1, tracking.** Does writing move along the fingerprint change at each switch, and toward the licensed model at each campus rollout?
- **SQ2, internalization.** Does unaided writing keep a residue after a reversing switch or after randomized exposure ends, in proportion to exposure (randomized in the crossover study, logged in the field)?
- **SQ3, depth.** Does tracking reach arguments, and does a pluralistic assistant protect minority reasons in what students later write alone?
- **SQ4, tails.** Does measured pass-through predict the next model's loss of rare-feature mass?

### Hypotheses and what would falsify them

Symbols (Section 5): $\Delta\mu$ is the fingerprint change, $\alpha_d$ direct use, $\kappa_d$ internalization, $G$ pass-through. **Sign concordance** is the share of features whose human jump has the same sign as the model's change; $\hat\alpha_d$ is the slope of human jumps on model changes; **placebo dates** are dates with no switch, used to see what the statistics look like by chance.

| Hypothesis | Prediction | Result that would falsify it |
|---|---|---|
| **H1. Two-sided tracking** | At the 2024 switch, sign concordance with $\Delta\mu$ exceeds one half and $\hat\alpha_d > 0$; rollout campuses move along their gap to the licensed model relative to other campuses. | Concordance and $\hat\alpha_d$ inside the central 95% of placebo-date and wrong-model distributions, or wrong-sign rollout contrasts. |
| **H2. Internalization** | A residue after reversing switches; unaided crossover writing follows the assigned style, more so with more randomized exposure ($\kappa_d > 0$). | Residue and crossover shift both with 95% intervals containing zero at adequate power. |
| **H3. Durability** | Part of the crossover shift persists 3 months after withdrawal and in an unpracticed genre. | No shift at 1 month, or none in the transfer genre. |
| **H4. Depth** | $\alpha_d$ falls from punctuation to arguments; the pluralistic style raises later minority-reason coverage. | Argument $\alpha$ at least lexical $\alpha$, or no coverage difference. |
| **H5. Tail law** | Retraining tail loss is linear in $G$ with slope $w(1-r_j)$ from measured $r_j$, compounding as Equation (4). | Slopes outside a factor of 1.5 of prediction for most tail features. |
| **H6. Replication** | Field $\kappa_d$ has the crossover estimate's sign and lies within a factor of 3 of it. | Opposite signs, or a ratio outside 1/3 to 3 with both intervals excluding the other. |

## 3. What is known and what is missing

**LLM text is measurable in real corpora.** Mixture estimates (fitting a corpus's word frequencies as a blend of human and model frequencies) found AI-modified peer reviews [13], up to 17.5% LLM-modified content in computer science papers [14] and rising shares in press releases [15]. Excess vocabulary shows that at least 13.5% of 2024 biomedical abstracts were processed with LLMs [16], rising to 89% of papers by the end of 2025 [17]. Opinion pieces in national newspapers are 6.4 times more likely than news to contain AI-generated text [18], with the steepest rise at local and college outlets [19].

**Human uptake of model language is established, in the field and in a randomized experiment.** Yakura et al. (2024; version 4, July 2026) [20] used synthetic control (comparing chatbot-linked words with a weighted blend of similar words that chatbots do not favor) on 737,083 hours of podcast speech. In a preregistered experiment, 496 participants randomly assigned to hear one variant of each word pair from a GPT-4o chatbot adopted that variant, and kept it after a 3-minute distractor task. So uptake after use has already been separated from direct use, over minutes. Similar shifts appear in unscripted speech [21], and flagged words fell in arXiv abstracts after publicity [22]. Geng, Dong and Poibeau (2026) [23] fit arXiv word frequencies as a blend of a trend-based human baseline and the outputs of about ten models under two rewriting prompts, with the blend weights re-estimated over time. That is the closest estimator to Equation (1) and our fingerprints, but release dates there only label the plots: they are not used as treatments, and the blend does not separate human internalization from direct use. Zhu, Rzeszotarski and Mimno (2026) [24] study 140,000 chatbot sessions from 7,955 users and report that how users express themselves shifts in response to model-version updates; the outcome is behavior inside the chat, not writing published outside it. LLM revision changes the stance of essays [25]; one study randomized LLM access for 24 students writing one essay [26]; Kosmyna et al. (2025) [27] ran four essay sessions with a final crossover between LLM and unaided writing (18 of 54 participants) without manipulating the assistant's style. What is new here is narrower than "uptake": within-person reversals of an assistant's style, persistence measured months later, outcomes at the level of arguments as well as words, and a quantitative split of field pass-through into direct use and internalization.

**Model versions write differently** [28, 29, 30]; chatbot families can be told apart with 97.1% accuracy [31].

**Performative power** [12, 32] has been measured for online search [33], not for generative models.

**Model collapse is studied with synthetic fractions set by hand.** Recursive training erodes distribution tails [34]; synthetic data changes scaling laws and unlearns rare skills [35]; accumulating rather than replacing real data bounds the damage [36]; Guo, Wu and Yiu (2026) [37] use iterated-learning theory from cultural evolution to predict which linguistic structures degrade first when 7-billion-parameter models self-train for ten generations; humans enter only as a comparison, not as a link in the loop. Writing with feedback-tuned models reduces content diversity [38, 39, 40] and shifts views [41], and cheap AI content can narrow public knowledge [42]. In the collapse work, the share of model-shaped text in the next training set is a knob; no work measures it from human behavior or separates text a model wrote from human text a model reshaped.

**The precise gap.** No study states what dated model switches and campus rollouts can and cannot identify about human uptake, separates delayed copying from internalization with reversals and randomized exposure, or carries a measured human pass-through into a tested prediction of tail loss. Our earlier routes ([01](../01_audited_coverage/01_audited_coverage.md), [02](../02_causal_redistribution/02_causal_redistribution.md), [03](../03_conditional_arguments/03_conditional_arguments.md), the [revised routes](../exploration/revised_routes.md)) measure what models say in the lab; this one measures what updates do to people.

## 4. The machine learning contribution

- **Two-sided directional identification (Proposition 1).** Identification means stating what the data can pin down in principle. For any editing transform that is monotone in the model's style (more model style in means more in the output), version switches move writing along the fingerprint change and rollouts along the model-human gap. Sign concordance (the share of features that move the model's way) then tests direct use without assuming linearity, provided the non-AI shocks have median zero and some probability on each side of zero arbitrarily near it (A1). Only if those shocks also have mean zero (A2), and adoption is unchanged at the switch, is the one-regressor slope a positively weighted average of feature-level pass-through; a median-zero but skewed counterexample shows the mean-zero condition cannot be dropped. Feature families can also be ranked by how heavily they are edited.
- **Observational equivalence and its cure (Proposition 2).** Observational equivalence means two stories that fit the data equally well. With one switch and aggregate data, delayed copying reproduces any monotone internalization path exactly; a reversing pair of switches identifies internalization through a residue copying cannot leave, a testable bound on lags gives a lower bound on it, and randomized exposure identifies it without lag assumptions; logged but self-chosen exposure does so only under an as-good-as-random condition that we check.
- **A tail pass-through law (Proposition 3), tested by retraining.** The next model's loss of rare-feature mass equals training weight times human pass-through times the model's tail shortfall, with closed-form compounding; three-generation retraining on synthetic "future web" corpora tests it with no fitted parameters.
- **Estimators, field estimates and resources.** An instrumented projection (one fingerprint measurement scales another so measurement noise does not bias it), concordance, rollout and hysteresis tests (hysteresis is a residue that stays after its cause is undone), validated on a synthetic benchmark and applied to four corpora; plus a fingerprint archive, a weekly monitor and preregistered prospective tests (Princeton's January 2027 rollout, every 2027 switch).

**Why it is niche.** It needs performative-prediction theory, causal time-series methods, dated-corpus text measurement and controlled pretraining at once; few treat version histories as treatments, and none links them to collapse.

**Why it is broad.** Every deployed model that people imitate changes versions every few months. The identification results transfer to code assistants, AI search and news; the tail law applies to any pipeline that crawls text written alongside models.

## 5. Key ideas in plain language

Sections 5.3, 5.4 and 5.6 hold the three results.

### 5.1 Each model version has a fingerprint

Each version gets new post-training, which changes the words, punctuation and moves it favors. A **fingerprint** makes this concrete. Fix a battery of writing tasks. For version $v$ and feature $j$, let $\mu_{j,v}$ be the feature's rate in the version's outputs, for example semicolons per 10,000 words. A switch $e$ from version $v$ to $v'$ moves the fingerprint by $\Delta\mu_{j,e} = \mu_{j,v'} - \mu_{j,v}$. In words, the fingerprint change says how much more or less the new default uses each feature.

### 5.2 Two channels from a model to a writer

In the **direct channel**, part of the published text passed through the chatbot, so it carries the style of the version used. In the **internalization channel**, a writer who has read and edited a lot of chatbot prose writes more like it unaided. We group features into families $d$ (punctuation, words, templates, rhetoric, arguments) because editing touches families differently: a "fix grammar" request changes punctuation but rarely the argument. The linear version of the model is

$$y_{j,t} = (1-\alpha_{d,t})\,b_{j,t} + \alpha_{d,t}\,m_{j,t} + \varepsilon_{j,t}, \qquad m_{j,t} = \sum_{v} K_t(v)\,\mu_{j,v}. \tag{1}$$

Here $y_{j,t}$ is the observed rate of feature $j$ in month $t$, $b_{j,t}$ the unaided rate, $\alpha_{d,t}$ the direct-use share, and $m_{j,t}$ the style of the model text actually used, a mix over versions with weights $K_t(v)$ (mostly the current default, plus old drafts and legacy versions). In words, what we see blends what people write alone with what their models write.

$$b_{j,t+1} - b_{j,t} = \tau_j + \kappa_d\,\alpha_{d,t}\bigl(m_{j,t} - b_{j,t}\bigr) - \lambda_d\bigl(b_{j,t} - b^{0}_{j,t}\bigr) + \eta_{j,t} \tag{2}$$

In words, each month the unaided rate follows its own trend $\tau_j$, moves a fraction $\kappa_d\alpha_{d,t}$ of the way toward the model, and is pulled back toward the no-AI norm $b^0_{j,t}$ at the forgetting rate $\lambda_d$. Salient features such as the em-dash, a known "AI tell," are kept out of the primary tests.

Illustrative values used below: $\alpha_d = 0.2$, $\kappa_d = 0.05$ and $\lambda_d = 0.01$ per month.

### 5.3 Result 1: what a switch identifies, for any monotone editing

Real editing is not a linear blend: "remove the em-dashes" saturates, "make it persuasive" may amplify. So we replace Equation (1) by a general **editing transform** $y_j = \Phi_d(b_j, m_j, a)$, with $a$ the adoption intensity, and assume only (M1) $\Phi_d(b, m, 0) = b$, and (M2) $\Phi_d$ increases in $m$ when $a > 0$ and moves toward $m$ as $a$ grows. At a version switch, $b$ and $a$ stay put, so the jump is $\Delta y_j = \Phi_d(b_j, m_j + \Delta\mu_j, a) - \Phi_d(b_j, m_j, a) + u_j$. At a campus rollout, the model is fixed and $a$ rises, so the jump points along the old gap $g_j = m_j - b_j$.

**Proposition 1 (two-sided directional identification).** Assume M1 and M2, with $\Phi_d$ strictly increasing in $m$ when $a > 0$. Write $s_j$ for the noise-free jump and $u_j$ for the non-AI shock, so $\Delta y_j = s_j + u_j$. Two separate assumptions on the shocks support different parts.

- (A1, for the sign test) Conditional on all fingerprint changes $\Delta\mu$ and gaps $g$, the shocks are independent across features, and each $u_j$ has median zero, no point mass at zero, and positive probability on $(-c, 0)$ and on $(0, c)$ for every $c > 0$.
- (A2, for the average) Conditional on $\Delta\mu$ and $g$, each $u_j$ has mean zero and variance below a common bound, the shocks are independent (or weakly dependent) across features, the $\Delta\mu_j$ are bounded, and $\frac{1}{J}\sum_j \Delta\mu_j^2$ stays above a positive constant as the number of features $J$ grows.

In words, A1 says nothing else at the switch date pushes features in the model's direction more often than against it; A2 says the non-AI shocks also cancel on average. Then:

- (a) *Sign, under A1.* Each feature with $\Delta\mu_j \ne 0$ has a jump with the sign of $\Delta\mu_j$ with probability above one half if $a > 0$, and exactly one half if $a = 0$, so the expected concordance share exceeds one half if and only if $a > 0$. At a rollout, the same holds for agreement with $g_j$ if and only if adoption rose. When the direction is an estimate $\Delta\mu^{(2)}_j$, independent of the human shocks and with the correct sign with probability $p_j > 1/2$, the probability of agreement is $\tfrac12 + 2(p_j - \tfrac12)(q_j - \tfrac12)$, where $q_j$ is the probability under the true sign, so the conclusion still holds.
- (b) *Average, under A2.* If $\Phi_d$ is differentiable in $m$, the difference between the projection $\sum_j \Delta\mu_j \Delta y_j / \sum_j \Delta\mu_j^2$ and $\sum_j \omega_j \phi_j$ goes to zero in probability as $J$ grows, with weights $\omega_j = \Delta\mu_j^2/\sum_k \Delta\mu_k^2 \ge 0$ and $\phi_j \ge 0$ the feature's marginal pass-through $\partial\Phi_d/\partial m$ at an intermediate point. In the linear case every $\phi_j = \alpha$.
- (c) *Order.* If families share one transform up to intensity, $\Phi_d = \Phi(\cdot,\cdot,a_d)$, with increasing differences ($\partial^2\Phi/\partial m\,\partial a > 0$: more use makes a model change matter more), then among features matched on $(b_j, m_j, \Delta\mu_j)$, the family with the larger expected jump has the larger $a_d$.

*Proof sketch.* (a) By M2 and strict monotonicity, $s_j$ has the sign of $\Delta\mu_j$ (or $g_j$) and is nonzero when $a > 0$, and $s_j = 0$ when $a = 0$. For $s_j > 0$, $P(u_j > -s_j) = P(u_j > 0) + P(-s_j < u_j \le 0) > \tfrac12$, because $P(u_j > 0) = \tfrac12$ (median zero, no point mass) and the second term is positive by A1; $s_j < 0$ is symmetric. The estimated-direction formula follows by conditioning on whether the sign of $\Delta\mu^{(2)}_j$ is correct. (b) The mean value theorem writes each $s_j$ as $\phi_j\Delta\mu_j$; the remainder $\sum_j \Delta\mu_j u_j / \sum_j \Delta\mu_j^2$ has mean zero and variance of order $1/J$ under A2. (c) Increasing differences make the jump increase in $a$. $\square$

**Why A1 alone is not enough for (b).** Let the shocks be independent draws of $u = E - \log 2$, with $E$ exponential with mean 1. Then $u$ has median zero and positive density around zero, so A1 holds, but its mean is $1 - \log 2 \approx 0.307$. With no adoption ($a = 0$) and every $\Delta\mu_j = +10$, the projection converges to $0.307 \times 10 / 100 \approx 0.031$, a spurious "direct-use share," while concordance stays at exactly one half, as (a) requires. This case is part of the synthetic benchmark (Section 6.3, step 4).

In words, we need not know how people edit: if they edit at all, and nothing else pushes features toward the model more often than away, more than half of the features move the model's way. If the other shocks also cancel on average, the one-regressor slope is a positively weighted average of feature-level pass-through; otherwise only the sign test is justified. One shared $\alpha$ per family becomes a testable special case (the misfit test of Section 6.5). And a confound must now fool two tests: a style guide aligned with $\Delta\mu$ at a switch would also have to align with each campus's gap $g$ on its rollout date.

**Worked example (illustrative).** Take semicolons, "not X but Y" contrasts and parentheses, with $\Delta\mu = (+40, -20, +10)$ per 10,000 words. With $\alpha = 0.2$, the jumps are $(+8, -4, +2)$: one line through the origin, all signs agreeing (Figure 3, teal). A style guide that adds 8 semicolons gives jumps $(+8, 0, 0)$ and a plausible-looking projection $\hat\alpha = (40 \cdot 8)/(40^2 + 20^2 + 10^2) = 0.152$, but a misfit $Q = 1.90^2 + 3.05^2 + 1.52^2 = 15.2$ (standard error 1 per feature), far above the 5% value near 6.0 (Figure 3, brown). With hundreds of features, one cannot fake a proportional move of all.

![Scatter of human jump against model fingerprint change for three features: teal direct-use points lie on a line through the origin with slope 0.2; brown style-guide points miss the fitted line, misfit 15.2.](images/shared_dose_example.svg)

*Figure 3. Projecting the human jump on the model's change across features (illustrative numbers from Section 5.3). Direct use puts features on one line through the origin; a one-feature style guide gives slope 0.152 but large residuals (brown segments), misfit 15.2 against a 5% threshold near 6.0.*

### 5.4 Result 2: copying versus internalization, and why reversals decide

After a switch, writing can keep drifting toward the new model because old drafts and legacy versions phase out gradually (**delayed copying**, a slow shift of $K_t$) or because writers absorb the new style (**internalization**). Both move writing along $\Delta\mu$ and pass the tests of Result 1.

**Proposition 2 (observational equivalence and the reversal cure).** In the linear model with adoption fixed, let $f(s)$ be the projection of the human path on $\Delta\mu_e$ at $s$ months after switch $e$, over a window $[0, H]$. The **lag kernel** $K(s)$ is the share of copied text, $s$ months after the switch, that still comes from the old version (old drafts, legacy settings).

- (a) *Equivalence.* For any $\kappa_d \ge 0$ that makes $f$ nondecreasing, the model with $\kappa_d = 0$, direct-use share $\tilde\alpha = f(H)/\lVert\Delta\mu_e\rVert$ and lag kernel $\tilde K(s) = 1 - f(s)/f(H)$ (for $f(H) > 0$) reproduces $f$ exactly on $[0, H]$ whenever $\tilde\alpha \le 1$. So one switch identifies the cumulative pass-through $f(H)$, not its split, unless the lag kernel's length is known.
- (b) *Reversal.* Let a later switch $e'$ reverse the change, $\Delta\mu_{e'} = -\Delta\mu_e$, at a spacing $D$ longer than the kernel. Under copying alone, the projection returns to its pre-switch trend once the kernel has run. Under internalization it leaves a residue $R(s) = (1-\alpha) R_0 e^{-(\kappa_d\alpha + \lambda_d) s}$, with $R_0 \approx \kappa_d \alpha D \lVert\Delta\mu_e\rVert$ for small $\kappa_d \alpha D$ and $\lambda_d D$: continued use of the restored model and forgetting both pull it back. A residue is positive if and only if $\kappa_d > 0$.
- (c) *Randomized or logged exposure.* If logs show which text each writer took from which version, $\alpha$ and $K$ are observed, and the movement of pieces that are truly unaided identifies $\kappa_d$ with no kernel assumption, under two further conditions: exposure is independent of the writer's own drift, and the pieces really are unaided. Both hold by design in E5 (randomized intensity, supervised timed sessions). In the donor panel neither is guaranteed: writers choose how much to use the chatbot, so heavy users may be writers whose style was already changing, and a piece with no text overlap with the logs can still contain paraphrased chatbot text or output from another tool or account. There the estimate is a weaker, observational one, checked as described in Section 6.5.
- (d) *Bounds when lags are only bounded.* If copying lags are at most $\bar L$ months (testable: donor logs give the gap between a piece's last assistant output and its publication, and the share of legacy versions), copying alone makes $f$ flat after $\bar L$, for any editing transform satisfying M1 and M2. So $f(H) > f(\bar L)$ implies $\kappa_d > 0$, and to first order $\kappa_d \ge [f(H)-f(\bar L)] / [(H-\bar L)\,\max_{\alpha \le \bar a}(1-\alpha)\alpha\,\lVert\Delta\mu_e\rVert]$ with $\bar a = f(\bar L)/\lVert\Delta\mu_e\rVert$. With $\bar L$ unrestricted, only $f(H)$ is identified, as in (a).

*Proof sketch.* (a) Substitution gives $\tilde\alpha(1-\tilde K(s))\lVert\Delta\mu_e\rVert = f(s)$, and $\tilde K$ is a valid kernel because $f$ is nondecreasing. (b) After the reversal $m$ returns, so the copied part returns; by Equation (2) the internalized part of $b$ is pulled toward the restored model at $\kappa_d\alpha$ and toward the norm at $\lambda_d$. (c) Truly unaided pieces have $\alpha = 0$, so their path is Equation (2) with known exposure; independence of exposure from the drift term $\eta$ makes the exposure coefficient $\kappa_d$. (d) After $\bar L$, $m$ and $a$ are constant, so without internalization $b$ and hence $f$ stay put; the bound divides the rise by the largest slope factor consistent with $\bar a$. $\square$

In words, a slow drift after one switch cannot tell copying from change; a switch that undoes the change can (Figure 4). Reading internalization off the bend after a single switch needs a known lag window; Proposition 2 shows that this assumption carries the whole result, replaces it with a testable bound that yields an interval rather than a point, and is why the design includes reversals, logs and, above all, randomized intensity. The same algebra bounds a smaller problem: internalization during a one-month window inflates the jump by at most $(1-\alpha)\kappa_d\alpha$ per month, 0.008 at the illustrative values, 4% of $\alpha = 0.2$.

Candidate reversals exist: GPT-5.3 Instant was tuned to reduce "overly declarative phrasing" [4], and from November 2025 ChatGPT would drop em-dashes on request [5]. Which features truly reversed is an empirical question that donor fingerprints answer (E1), and every 2027 switch is measured by our monitor.

![Top: the model's feature rate steps up at switch 1 and back down at switch 2. Bottom: after switch 1, delayed copying and internalization follow the same rising path; after switch 2, the copying path returns to baseline while the internalization path drops but leaves a slowly decaying residue.](images/reversal_hysteresis.svg)

*Figure 4. Proposition 2 (illustrative). After one switch, delayed copying and internalization can produce the same path; after a reversing switch, copying returns to the pre-switch baseline (dotted) once its lag ends, while internalized style leaves a residue that decays at rate $\kappa\alpha + \lambda$.*

### 5.5 Pass-through: what public text carries

Equation (2) has an equilibrium. If a version stayed the default, the unaided rate would settle a fraction $\phi_d$ of the way from the no-AI norm to the model, and published text a fraction $G_d$:

$$\phi_d = \frac{\kappa_d\alpha_d}{\kappa_d\alpha_d + \lambda_d}, \qquad G_d = \alpha_d + (1-\alpha_d)\,\phi_d. \tag{3}$$

In words, $G_d$ is the **pass-through** of the model's style into public text, and $(1-\alpha_d)\phi_d / G_d$ is the part that would survive if everyone stopped using the model. For example (illustrative), $\alpha = 0.2$, $\kappa\alpha = 0.01$ and $\lambda = 0.01$ per month give $\phi = 0.5$ and $G = 0.6$. 

### 5.6 Result 3: pass-through and the tails of the next model

Public text feeds the next model's training (Figure 5). Models tend to under-produce rare features (an uncommon word, a minority reason type). Write $r_j$ for the ratio of a model's rate of rare feature $j$ to its rate in the model's training text; $r_j < 1$ is a tail shortfall.

**Proposition 3 (tail pass-through).** Suppose each generation reproduces rare feature $j$ at $r_j$ times its training rate, public text has pass-through $G$ (Equation 3), and the next training set weights post-deployment public text by $w$ and older human text by $1-w$. Then, relative to a model trained on human text alone, generation $k+1$ has lost a share

$$L_k = wG(1-r_j)\,\frac{1-(wGr_j)^{k}}{1-wGr_j} \tag{4}$$

of the feature's mass. The first feedback cycle (generation 2) loses $L_1 = wG(1-r_j)$, and the loss never exceeds $wG(1-r_j)/(1-wGr_j)$.

*Proof sketch.* Let $x_k$ be the rate in generation $k$'s training text, with $x_1 = b^0$ (generation 1 sees human text only). Public text has rate $(1-G)b^0 + G r_j x_k$, so $x_{k+1} = (1 - wG)b^0 + wGr_j x_k$. Writing $z_k = 1 - x_k/b^0$ gives $z_{k+1} = wG(1-r_j) + wGr_j z_k$, a geometric series. $\square$

In words, the next model's tail loss is the product of three measurable numbers: the weight of recent web text in training ($w$), human pass-through ($G$), and the model's shortfall on the feature ($1-r_j$). For example (illustrative), $w = 0.5$, $G = 0.2$ and $r_j = 0.4$ give a first-cycle loss of $0.5 \times 0.2 \times 0.6 = 6\%$; with $w = 1$ and $G = 0.4$, 24%, with a limit of 29% (Figure 6). Internalized style keeps $G$ above $\alpha$ after people stop using a model, so tail loss outlives the version. At equal $G$, model-written and model-reshaped human text should erode tails equally; E7 tests this. The law is simple; what is new is that its inputs are measured from people, not set by hand as in the collapse literature [34, 35, 36].

![Loop from model version v through people's writing and public web text to training data and model version v plus 1; the model-to-text links are estimated in the field and the crawl-to-training links are tested in controlled retraining.](images/feedback_loop.svg)

*Figure 5. The loop this study measures and tests, one generation shown. The model-to-text links are estimated in the field ($\alpha$, $\kappa$, hence $G$); the crawl-to-training links are tested in controlled retraining (E7) with training weight $w$.*

![Line chart of predicted rare-feature mass lost, relative to a human-only model, against pass-through G from 0 to 0.4: three rising lines for w equal 1 in the long run, w equal 1 in the first cycle, and w equal 0.5 in the first cycle.](images/tail_loss.svg)

*Figure 6. Predicted tail loss from Proposition 3, relative to a model trained on human text only (illustrative, $r_j = 0.4$). Cycle 1 is generation 2, the first model trained on post-deployment text. E7 tests cycle-1 slopes and compounding over two cycles; the long-run curve is the limit.*

### 5.7 A lower bound on performative power

Hardt et al. (2022) [12] define performative power as the largest average change in a population's outcomes that any feasible action of a firm could cause, so any one action's effect is a lower bound. With published pieces as the population and a default switch as the action, we report $P \ge \underline{\alpha}^{+}_e\,\lVert \Delta\mu_e\rVert_W$: the lower 95% confidence limit of the projection times the fingerprint change, measured in typical article-to-article differences ($\lVert x\rVert_W = (x^\top \Sigma_0^{-1} x)^{1/2}$ with $\Sigma_0$ the 2016 to 2021 between-article covariance). The bound uses the projection, so it needs the mean-zero assumption A2; if only A1 is credible, we report the sign from concordance and no size. It is an application of their framework, not new theory.

## 6. Methods

### 6.1 Data

**Campus corpus.** Ten Parquet extracts from eight institutions; Stanford bodies (median 90 characters) await a re-scrape. In 2023 and 2024 the seven usable institutions contributed 3,448 pieces, about 181 pieces and 172,000 words per term-time month. Dates are month-level at most campuses (day 1, from URLs). The crawler's GPT-4o fallback leaves a recognizable signature that no stored body has; re-crawls disable it, keep raw HTML, and extend coverage to the present with exact timestamps, sections and hashed bylines (used only as fixed effects, a separate baseline per writer, and deleted after analysis).

**Campus rollouts (institution-side shocks).** Table 2 lists verified rollouts. We will ask each IT office for exact start dates and aggregate monthly active-account counts, which make a rollout a known exposure for a known population.

*Table 2. AI access rollouts at corpus institutions (sources opened November 26, 2026).*

| Institution | Change | Date | Role |
|---|---|---|---|
| Dartmouth | Campus-wide Claude for Education, nonexclusive [6] | Announced Dec 3, 2025 | Second provider; retrospective |
| Harvard (FAS) | Claude made available, ChatGPT Edu phased out [7] | Spring 2026 (exact date to confirm) | Provider switch at one campus |
| Penn | PennChat pilot with Claude and ChatGPT [8] | From Jul 7, 2026 | Partial exposure |
| Princeton | ChatGPT Plus requestable by all students [9] | January 2027 | **Prospective, known population** |

**arXiv abstracts.** Between 17,451 and 42,152 new submissions a month from 2024 to October 2026 [43], with timestamps and no term breaks; at an assumed 150 words per abstract, over 3 million words a month, about 20 times a campus month.

**News opinion pages.** CC-NEWS has released WARC files (the standard web-archive format) daily since 2016 [44]; we keep pages whose URL path contains an opinion marker.

**In-the-wild model outputs.** WildChat-4.8M: 3,199,860 conversations from April 2023 to July 2025 with a model field, including gpt-3.5-turbo (688,900) and gpt-4o (1,539,780) [45].

**Donor panel (logged exposure).** 300 consenting students across corpus campuses donate their ChatGPT data export, which ChatGPT provides from Settings, Data controls, Export data, including conversations in JSON format [46], plus up to eight of their own dated pieces of writing from 2024 to 2026. Processing stays on a secure university server; only features and overlap statistics leave it. This yields measured direct use (text overlap between each piece and the donor's chat outputs), pieces with no overlap and known exposure (only a proxy for unaided writing: overlap misses paraphrase and cannot see other tools; the supervised pieces of E5 are the clean test of Proposition 2c), and product-side outputs of retired versions (GPT-5.1 to 5.3 Instant, GPT-5.6 Luna), which make unsigned switches signed and close the gap between API and product. Whether exports name the model per message is undocumented; a 10-export pilot checks, and otherwise versions are assigned by date and tier.

*Table 1. Dated changes to ChatGPT and fingerprint sources (release notes [1, 2, 3, 4, 47]; API status as of November 26, 2026 [10, 11]).*

| Date | Change for free users | Old side | New side | Role |
|---|---|---|---|---|
| May 13 and Jul 18, 2024 | GPT-4o, then GPT-4o mini replace GPT-3.5 | WildChat gpt-3.5-turbo | WildChat gpt-4o; API `gpt-4o-2024-08-06`, `gpt-4o-mini-2024-07-18` | **Primary, signed** |
| Apr 25 to 29, 2025 | GPT-4o update released, then reverted | n/a | n/a | Placebo-like |
| Aug 7, 2025 | GPT-5 becomes the default | WildChat gpt-4o; API GPT-4o | `gpt-5-2025-08-07` snapshot (to Dec 11, 2026); donor outputs | Secondary |
| Nov 12, 2025 to Mar 3, 2026 | GPT-5.1, 5.2 Instant, 5.3 Instant | Donor outputs (endpoints retired) | Donor outputs | Signed if donations suffice; **reversals** |
| Oct 8, 2026 | GPT-6 Luna reaches free users | Donor outputs (GPT-5.6 Luna) | API `gpt-6-luna` | Retrospective holdout |
| 2027 | Future switches | Standing monitor | Standing monitor | **Primary, prospective** |

### 6.2 Models and tools

- **Fingerprinted models.** OpenAI API snapshots served on November 26, 2026 [10]: `gpt-5-2025-08-07` (shuts down December 11, 2026); `gpt-4o-2024-08-06`, `gpt-4o-2024-11-20`, `gpt-4o-mini-2024-07-18` and `gpt-4.1-mini-2025-04-14` (January 14, 2027); `gpt-5.1-2025-11-13` (April 1, 2027); `gpt-6-luna`. For the Claude rollouts, the Claude models served through Anthropic's API at collection time. Wrong-model controls: `Qwen/Qwen3-32B` and `meta-llama/Llama-3.3-70B-Instruct`.
- **Features and tagging.** spaCy 3.8 (`en_core_web_trf`); the `diversity` toolkit [48]; Kobak et al.'s word list [16]; `Qwen/Qwen3-32B` with vLLM as a zero-shot rhetoric and argument tagger (non-OpenAI, so it does not share the treated model's preferences); `Qwen/Qwen3-Embedding-8B` for reason clustering.
- **Retraining (E7).** A 125-million-parameter decoder in the GPT-2 small configuration with the GPT-2 tokenizer, trained from scratch in PyTorch; vLLM for sampling.
- **Statistics.** `pyfixest` (fixed effects, wild cluster bootstrap), `scikit-learn` (Ledoit-Wolf shrinkage), `NumPyro` and `ArviZ` (state-space model).

### 6.3 Procedure

1. **Preregister** (publicly record the analysis plan before seeing outcomes) on OSF (the Open Science Framework) in December 2026 (features, estimators, windows, decision rules) before opening any 2025 or 2026 text; freeze Princeton predictions.
2. **Archive fingerprints before shutdowns** (E1) and start the weekly monitor.
3. **Select features on model-side data only**: same sign in both prompt halves with $|z| \ge 3$.
4. **Validate on a synthetic benchmark**: pre-2022 text mixed with known shares of rewrites, nonlinear editing transforms, lag kernels, reversals, topic shifts and fake style-guide shocks. It includes the case of Section 5.3 (no adoption, positive fingerprint changes, shocks $E - \log 2$ with $E$ exponential): concordance must stay at its null and the projection must show its predicted bias of about 0.031. It also includes the two-feature case of Section 6.5 (positive pass-throughs, gap regressor added), repeated across many features: the gap-adjusted estimate must show its predicted value of $-0.7$ and Equation (5) $+0.26$; and a version with self-selected exposure and paraphrased "unaided" pieces for the donor-panel checks.
5. **Build panels** by corpus, section and month, keeping raw dash code points and flagging template changes.
6. **Pilot the 2024 switch** (go or no-go).
7. **Run the donor panel and crossover study** (E4, E5) from February 2027, and **retraining** (E7) from January.
8. **Estimate** E2 to E6, then the bound and forecasts.
9. **Prospective tests**: within a week of each 2027 switch, publish predicted jump signs before crawling the outcome.

Figure 7 shows how these steps fit together.

![Flowchart from model-side inputs, human corpora with rollouts, and the crossover study, through fingerprints and feature panels, to projection and reversal tests and their outputs, ending in the retraining tail-loss test.](images/pipeline.svg)

*Figure 7. The pipeline. Model-side data (API, monitor, WildChat, donated logs) give fingerprints; human corpora and rollout dates give feature panels; projection and reversal tests give $\alpha$, $\kappa$ and $\lambda$ and the power bound; the crossover study validates $\kappa$ and $\lambda$; pass-through $G$ feeds the retraining tail-loss test.*

### 6.4 Measurements

**Feature rates.** $y_{j,c,s,t} = 10^4 \times N_{j,c,s,t}/W_{c,s,t}$: occurrences of feature $j$ per 10,000 words in corpus $c$, section $s$, month $t$.

**Five feature families,** frozen in step 3: punctuation and format (about 10; the em-dash reported separately as salient); version-specific words (about 150); syntactic templates (about 50 part-of-speech 4-grams [48]); rhetorical moves (12, such as "not X but Y" reframes, hedges and balanced conclusions); and arguments (shares of seven debate-independent reason types, acknowledged counterarguments, and clear-side pieces).

**Argument diversity and minority reasons.** For six preregistered recurring campus debates (AI in coursework, speech and protest rules, grade inflation, legacy admissions, divestment, mental-health policy), we extract claim-reason units, cluster them into reason types, and measure the effective number of reason types, $N_{\text{eff}} = \exp(H)$ with $H$ the entropy of reason-type shares. In words, $N_{\text{eff}}$ counts how many distinct kinds of reasons a debate really uses. **Minority-reason coverage** is the share of pieces using a reason type found in under 10% of 2016 to 2021 pieces, adjudicated on samples by two annotators blind to condition and date.

**Tail mass.** For retraining, the tail set $R$ holds features in the bottom decile of rate in held-out pre-2022 human text: rare words, rare templates and minority reason types. Tail mass is the summed rate over $R$; $r_j$ is a generation's rate over its training text's rate. We also report the mean pairwise cosine distance of document embeddings, the diversity measure of the original corpus analysis.

**Fingerprints.** $\mu_{j,v} = \sum_k \pi_k \mu_{j,v,k}$ over task types $k$ (write, improve, make persuasive, fix grammar), with $\pi_k$ the request mix in WildChat or donor logs. Two prompt halves give $\Delta\mu^{(1)}$ and $\Delta\mu^{(2)}$.

**Tagger validity.** Precision, recall and prevalence bias against adjudicated labels, separately for pre-2022, post-2022 and model text; a tag whose bias shifts by period more than its estimated effect is dropped.

### 6.5 Statistical analysis

**Primary estimator.** For each switch and family, stack features and estimate the jump along the model's direction by weighted least squares, with $\Delta\mu^{(2)}$ as an instrument for $\Delta\mu^{(1)}$:

$$\hat\alpha^{+}_{d,e} = \bigl(Z^\top \hat\Sigma^{-1} X\bigr)^{-1} Z^\top \hat\Sigma^{-1}\Delta y, \qquad X = \Delta\mu^{(1)}, \quad Z = \Delta\mu^{(2)}. \tag{5}$$

In words, we measure how far writing moved along the model's direction, using one prompt half to define the direction and the other (an **instrument**, an independent second measurement) to scale it, so fingerprint noise does not shrink the estimate toward zero. $\hat\Sigma$ is estimated by resampling articles and month blocks, with Ledoit-Wolf shrinkage (pulling a noisy covariance estimate toward a simpler one so it can be inverted); the diagonal-weight version is the one Proposition 1(b) interprets, and only under the mean-zero assumption A2 and with adoption unchanged at the switch. A **gap-adjusted variant** adds the old gap $g$ to $X$ and $Z$ to absorb adoption changes; its $\Delta\mu$ coefficient is $\alpha$ only in a correctly specified homogeneous linear model, $\Delta y_j = \alpha\,\Delta\mu_j + \beta\,g_j + u_j$. With feature-varying pass-through it is not a positively weighted average and can flip sign: with noiseless fingerprints and equal weights, for $\Delta\mu = (1, 2)$, $g = (1, 1)$ and pass-throughs $(0.9, 0.1)$, $\Delta y = (0.9, 0.2)$; the gap-adjusted fit returns $-0.7$ (with $1.6$ on $g$), while Equation (5) returns $+0.26$, and repeating the pair keeps both values as $J$ grows. We report it as a robustness check: disagreement with Equation (5) flags an adoption change or uneven pass-through, and the sign is still decided by concordance. The benchmark includes this case and the skewed, median-zero shocks of Section 5.3, to show how far each estimate drifts when its conditions fail.

**Concordance test.** The share of features whose jump agrees in sign with $\Delta\mu^{(2)}$, weighted by $|\Delta\mu^{(2)}_j|$, against its placebo distribution (the same statistic computed at dates with no switch). It is valid for any monotone transform under A1 (Proposition 1a), even when the shocks have a nonzero mean, so it is the estimate we rely on if A2 is in doubt.

**Rollout design.** For each campus rollout $c^*$, a triple difference across campuses, features and months. A **difference-in-differences** compares a treated group's change over time with a control group's change over the same period; a triple difference adds a third comparison, here across features: $\tilde y_{j,c,t} = \lambda_{j,c} + \delta_{c,t} + \gamma_{j,t} + \beta\,g_{j,c}\,\mathbb 1[c = c^*, t \ge T_{c^*}] + \varepsilon_{j,c,t}$. Feature-by-month effects absorb anything that hits all campuses, including version switches. In words, $\beta$ asks whether the treated campus moved toward its licensed model on exactly the features where that model differs from its students, relative to other campuses. An interaction asks whether later version jumps are larger there.

**Hysteresis test.** For a reversing pair, the projection on $\Delta\mu_e$ at preregistered lags after the reversal, beyond the kernel length estimated from donor logs; a positive residue is evidence for $\kappa > 0$ (Proposition 2b). At single switches, the post-lag rise $f(H) - f(\bar L)$, with $\bar L$ from donor logs, gives the lower bound of Proposition 2(d).

**Donor-panel exposure and authorship checks.** Logged exposure is chosen by the writer, so the exposure coefficient of E4(ii) can mix internalization with whatever makes some writers use the chatbot more. We use four checks. (i) *Leads:* future exposure must not predict today's unaided drift. (ii) *Direction:* a writer's drift must follow the fingerprint of the version actually used that month, and change direction at the switch date; a writer's own trend has no reason to. (iii) *Outside shifts in exposure:* the change in a donor's exposure caused by a campus rollout or a switch serves as an instrument for exposure. (iv) *Calibration:* the observational $\kappa$ is compared with the randomized E5 estimate (H6). For authorship, "no overlap" is widened to paraphrase-aware matching (sentence-embedding similarity with `Qwen/Qwen3-Embedding-8B` as well as shared word sequences); donors report for each piece any other AI tool or account used, and such pieces are excluded; and the matcher's miss rate is measured on E5's assisted pieces, where every kept span is logged. If a share $c$ of "unaided" pieces is in fact aided, the shift attributed to internalization is inflated by about $c\,\alpha$ along $\Delta\mu$; we report $\kappa$ for $c$ from zero to the measured miss rate.

**Misfit test.** $Q_e = \hat r^\top \hat\Sigma^{-1}\hat r$, with $\hat r$ the residual of the linear jump, calibrated by resampling and on the benchmark rather than by a $\chi^2$ (chi-squared) table. It tests shared dose, which Proposition 1 no longer requires.

**Inference and decision rules.** H1 is the single primary test: one-sided at 5%, on the 2024 switch, concordance and $\hat\alpha$ pooled across arXiv and campus by inverse variance, against placebo estimates (the same estimate at fake switch dates) at all 2016 to 2021 months in the same season (shifting the whole feature vector together to keep dependence). It must also beat the wrong-model contrasts and hold under topic-balanced reweighting. Because only concordance is justified without A2, the sign of the effect is decided by concordance; $\hat\alpha$ from Equation (5) gives its size under A2 and unchanged adoption. Campus-level inference uses the wild cluster bootstrap with Webb weights (a resampling method that stays reliable with few campuses). H2 to H6 are secondary, with Holm correction (a step-down adjustment that keeps the chance of any false positive at 5%).

**State-space model.** Counts follow a negative binomial (a count distribution that allows more spread than Poisson) with mean from Equation (1); $\alpha_{d,t}$ follows a logit random walk (it drifts a little each month, kept between 0 and 1); $\kappa_d$ and $\lambda_d$ have Beta priors (prior distributions on 0 to 1) with mass near zero. We compare no AI, copying with a lag kernel, internalization only, and both, by leave-future-out cross-validation [49] (fit on earlier months, score the prediction of later ones), and check recovery on simulated panels.

**Power, from local data.** An article-clustered bootstrap gives a monthly standard error of about 2.9 em-dashes per 10,000 words on campus, twice the Poisson value because writers differ. A two-month jump then has a standard error near 4.1. Table 3 turns these into detectable effects; the go or no-go gate uses the real fingerprint contrasts from E1.

*Table 3. Detectable effects at one switch (illustrative; 80% power, two-sided 5%; features with fingerprint changes of 40 per 10,000 words and independent errors after whitening, a rescaling that makes errors uncorrelated with equal variance; arXiv errors assumed $\sqrt{20}$ times smaller; the kink is the extra bend after a switch that internalization adds).*

| Corpus | Strong features | SE of $\hat\alpha$ | Detectable $\alpha$ | Kink z-score at $\kappa = 0.05$, $\alpha = 0.2$ |
|---|---|---|---|---|
| Campus | 5 | 0.046 | 0.13 | 0.7 |
| Campus | 20 | 0.023 | 0.06 | 1.5 |
| arXiv | 20 | 0.005 | 0.014 | 6.5 |

In words, campus data can detect a direct-use share of a few percent, but not a realistic kink; arXiv can; the crossover study measures internalization directly, and the donor panel observationally. Each campus rollout has the campus row's power, so we treat it as a sign test plus a bound.

## 7. Experiments

### E1. Fingerprints, archive, donated outputs and monitor

- **Goal.** Measure $\Delta\mu_{j,e}$ with uncertainty for every version in Table 1, and make future switches measurable.
- **Setup.** 300 campus topics (2010 to 2021, names removed) and 300 arXiv abstracts; four tasks (write, improve, make persuasive, fix grammar only); five samples per prompt, about 6,000 outputs per version and 50,000 in all, with a 7-day retest on 10%. The monitor reruns 500 prompts weekly. Donor exports supply product outputs for retired versions, restricted to writing requests.
- **Prediction.** Consecutive versions differ strongly on punctuation and dozens of words, and some features reverse sign across versions.
- **What would change our mind.** Test-retest correlation of $\Delta\mu$ below 0.7, or API and product contrasts disagreeing in sign for over a third of features: we would then use product-side fingerprints only.
- **Cost.** About 90 million API tokens under a preregistered dollar ceiling; 5 H100-hours; 10 person-hours.

### E2. Tracking at the 2024 switch, with controls

- **Goal.** Test H1 on the provider side and probe A1 and A2.
- **Setup.** GPT-3.5 to the GPT-4o family. Pre-period September 2023 to April 2024; post-period September to December 2024 on campus and August to December 2024 on arXiv and news. Equation (5), its gap-adjusted variant (adoption may have risen with free GPT-4o), the concordance test and within-writer variants. Controls: wrong-model contrasts, topic reweighting, re-scraped versus stored bodies, first-time versus returning writers, news sections, and other providers' contrasts as competing directions.
- **Prediction.** Concordance above one half and $\hat\alpha > 0$ for punctuation and words in all three corpora, largest in arXiv. The performative-power bound (Section 5.7) is positive in arXiv and news.
- **What would change our mind.** Estimates inside the placebo or wrong-model distributions (we then report an upper bound on $\alpha$); a near-zero within-writer estimate would point to changes in who writes.
- **Cost.** Two weeks of crawling and cleaning; under 20 CPU-hours.

### E3. Two-sided test with campus rollouts

- **Goal.** Test the institution side of H1, and whether version jumps are larger where access is institutional.
- **Setup.** The triple difference of Section 6.5 for Dartmouth (Claude), Harvard (ChatGPT Edu to Claude, a provider switch at one campus whose direction is $\mu_{\text{Claude}} - \mu_{\text{ChatGPT}}$) and Penn (partial), with the other campuses as controls. Princeton's January 2027 rollout is the prospective test: predictions frozen in December 2026, spring 2027 outcome text, and monitor fingerprints of the models open to Plus users as the direction. Aggregate account counts, if granted, give a per-user effect.
- **Prediction.** Treated campuses move toward the licensed model's style; Harvard moves along the Claude-minus-ChatGPT direction while other campuses do not.
- **What would change our mind.** Wrong-sign or null concordance at all four rollouts would mean institutional access adds little to existing personal use.
- **Cost.** Included in the crawl; 5 H100-hours for Claude fingerprints; 3 person-hours of correspondence.

### E4. Internalization in the field: reversals and the donor panel

- **Goal.** Estimate $\kappa_d$ and $\lambda_d$ (H2, H6) in ways Proposition 2 says are valid.
- **Setup.** (i) Hysteresis tests at reversing features across the GPT-5.x switches in arXiv, news and campus, with fingerprints from donor outputs. (ii) In the donor panel, the within-person shift of unaided pieces (no overlap with logs) along each switch's $\Delta\mu$, regressed on logged exposure (words of model output read per week). This is an observational estimate of $\kappa_d$ (Proposition 2c), checked with the exposure and authorship diagnostics of Section 6.5 and compared with E5 (H6). (iii) The post-lag bound of Proposition 2(d) at the 2024 switch in arXiv, with $\bar L$ measured from donor logs. (iv) The state-space comparison over 2016 to 2026, and the GPT-6 Luna switch as a preregistered retrospective holdout.
- **Prediction.** A positive residue for word features; unaided shifts that grow with logged exposure.
- **What would change our mind.** Zero residue with copying kernels that run out within two months would mean model influence is real but reversible, which weakens the strongest collapse worries.
- **Cost.** 300 donors at 30 US dollars (9,000); approval by the IRB (institutional review board, the university's research ethics committee); about 60 H100-hours for fits and recovery checks; 10 hours of pipeline audits.

### E5. Exposure-reversal crossover study (the decisive experiment)

- **Goal.** Measure internalization, forgetting, durability and transfer under randomized exposure (H2, H3), and test whether a pluralistic assistant protects minority reasons (H4).
- **Setup.** 180 consenting undergraduates in three arms of 60 (Figure 8). Week 0: two unaided baseline pieces. Weeks 1 to 6: each week one opinion piece with an assistant and one 400-word unaided piece in a timed session without access. The assistant is `Qwen/Qwen3-32B` with two preregistered, quality-matched styles that differ in opposite directions on about 20 non-salient features and on arguments: A is *pluralistic* (counterarguments, less common reasons, hedges), B is *decisive* (one stance, contrastive reframes). Arm 1 uses A then B (switching after week 3), arm 2 B then A, arm 3 no assistant. Weeks 7 and 8 are unaided; supervised follow-ups 1 and 3 months later add a transfer genre (a short science explainer). Within arms 1 and 2, half the students are randomized to two assisted pieces a week instead of one, so exposure intensity is randomized as well as logged. Every suggestion shown and span kept is logged. Primary outcome: the within-person shift of unaided pieces along the A minus B contrast between weeks 3 and 6, relative to arm 3.
- **Prediction.** Unaided pieces drift toward the current style, bend back after the reversal, keep part of the shift at 3 months and in the transfer genre, and grow with randomized and logged exposure. Minority-reason coverage in unaided pieces is higher after style A phases.
- **What would change our mind.** No drift toward the assigned style relative to arm 3: weeks of exposure do not change unaided writing, and field persistence must come from copying or selection.
- **Power and cost.** With three unaided pieces per phase, a within-person difference has a standard deviation near 0.8 between-article units, so pooling arms 1 and 2 (120 students), a single-feature shift of 0.2 units is detectable at 80% power (illustrative, to be confirmed by simulation). Payments of about 100 US dollars each (18,000, including follow-ups) need funding; IRB review; 10 H100-hours; 15 annotation hours for argument tags and 40 for blinded minority-reason adjudication.

![Three arms over time: week 0 baseline; arm 1 uses pluralistic style A in weeks 1 to 3 then decisive style B in weeks 4 to 6; arm 2 the reverse; arm 3 no assistant; weeks 7 and 8 have no assistant for anyone; follow-ups at 1 and 3 months.](images/crossover_design.svg)

*Figure 8. The proposed exposure-reversal crossover study. Arms 1 and 2 write one or two (randomized) assisted pieces a week in weeks 1 to 6; everyone writes unaided pieces (two at week 0, then one a week). Reversing the assistant's style within person tests whether unaided writing follows it; the no-assistant arm controls for practice; the washout and the follow-ups 1 and 3 months after week 8 estimate forgetting and durability.*

### E6. Depth: rhetoric, arguments and diversity in the field

- **Goal.** Test H4 in the field: do model updates move what people argue, not only how they punctuate?
- **Setup.** Tag rhetoric and arguments in every campus piece (about 24,000), a 50,000-piece news sample and all fingerprint outputs; two annotators label 600 paragraphs (Cohen's kappa, agreement beyond chance, at least 0.7 per move) and claim-reason units in 300 pieces. Estimate $\alpha_d$ by family and the ordering of Proposition 1(c). For the six debates, Equation (1) predicts the post-switch reason mix $(1-\alpha)p_{\text{human}} + \alpha\,p_{\text{model}}$, hence $N_{\text{eff}}$ and minority-reason coverage, compared with what is observed.
- **Prediction.** $\alpha$ falls with depth; diversity changes only as much as argument tracking predicts.
- **What would change our mind.** Argument $\alpha$ as large as lexical $\alpha$ would be a much stronger homogenization result; diversity loss without argument tracking points to another cause, such as topic convergence.
- **Cost.** About 60 H100-hours; about 95 annotation hours.

### E7. Controlled retraining: does pass-through erode the next model's tails?

- **Goal.** Test Proposition 3 (H5) and forecast tail loss from the field estimates of $G$.
- **Setup.** A human base corpus of about 200 million tokens (pre-2022 campus pieces, news opinion pages and arXiv abstracts). Generation 1 trains on human text only. Generation $k+1$ trains on a "future web" mix: fresh human text plus, at weight $w$, public text in which a share $G$ of documents is model-shaped through one of two channels: *direct* (generation $k$ continues a human document's first 64 tokens) or *internalized-like* (human documents resampled by exponential tilting (weighting each document in proportion to $e^{\theta^\top x}$, with $x$ its features and $\theta$ chosen to hit a target mean) so their mean features move toward generation $k$'s). Grid: $G \in \{0, 0.05, 0.1, 0.2, 0.4\}$, both channels, $w \in \{0.5, 1\}$, three generations, two seeds: 68 runs. Outcomes: tail mass over $R$, $r_j$, minority-reason coverage, embedding diversity.
- **Prediction.** First-cycle (generation 2) tail loss is linear in $G$ with slope $w(1-r_j)$ from generation 1's measured $r_j$; losses compound as Equation (4); the channels agree at equal $G$. The field's posterior estimate of $G$ by family (from the state-space model, with its uncertainty) then forecasts tail loss for 2027 crawls over a sweep of $w$, including the part that remains after a version retires.
- **What would change our mind.** Slopes far from prediction would mean the multiplicative model fails and field $G$ cannot be carried into collapse forecasts. An internalized-like channel that erodes tails more at equal $G$ would make reshaped human writing the more dangerous channel, a finding in itself.
- **Cost.** About 1.5 H100-hours per run (training on 200 million tokens plus sampling), about 100 H100-hours, plus 20 for tagging.

## 8. Feasibility, timeline, and resources

| Milestone | Dates | Output | Decision |
|---|---|---|---|
| M1. Preregistration; GPT-5 battery; monitor; IRB for E4 and E5 | Dec 1 to 10, 2026 | OSF record; GPT-5 fingerprints | Must finish before the December 11 shutdown |
| M2. GPT-4o and GPT-4.1 batteries; WildChat; benchmark; 2024 pilot; Princeton predictions frozen | Dec 11, 2026 to Jan 13, 2027 | Fingerprint archive; pilot $\hat\alpha$ | Go if detectable campus $\alpha \le 0.15$ and nominal benchmark coverage |
| M3. Crawls; donor pilot (10 exports); retraining generation 1 | January 2027 | Panels; export format check | Use date-based versions if exports lack model names |
| M4. E2, E3; donor recruitment; crossover starts | February 2027 | Tracking and rollout estimates | Proceed to E4 if H1 is supported or bounded |
| M5. E4, E6; retraining generations 2 and 3 | March to April 2027 | Residues, depth gradient, tail slopes | |
| M6. E5 analysis; E7 forecast; follow-ups at 1 and 3 months | April to June 2027 | Internalization, durability, tail law | |
| M7. Princeton spring outcome; paper; release of archive, benchmark, code | July 2027 | Paper and resources | |

**In total:** about 300 H100-hours on the Stanford HAIC allocation (65 tagging and embeddings, 20 WildChat classifier, 60 fits and recovery checks, 10 crossover assistant, 5 Claude fingerprints, 120 retraining and its tagging, 20 contingency), 90 million API tokens, about 175 annotation hours (argument units 60, minority-reason adjudication 40, paragraphs 20, crossover argument tags 15, rubric calibration 15, adjudication 15, donor-pipeline audits 10), 27,000 US dollars in participant payments (crossover 18,000; donors 9,000), and eight months.

**The window is closing.** `gpt-5-2025-08-07` shuts down on December 11, 2026, and the GPT-4o family on January 14, 2027 [10]; for the retired Instant models, donated logs are the only route left.

## 9. Risks, and what we learn even if the main hypothesis fails

- **Few clean retrospective switches.** The 2024 switch is mid-stream in two dense corpora; donors add the GPT-5.x switches; rollouts, 2027 switches and the crossover study add independent evidence.
- **Donations fall short.** If exports lack model names or donors are few, GPT-5.x switches stay date-only sign tests and $\kappa$ rests on the crossover study and arXiv.
- **Confounds aligned with the fingerprint.** A1 and A2 are probed by wrong-model contrasts, topic balancing, within-writer estimates, the misfit test and the rollout side; they cannot be proven, which is why the sign test needs only A1.
- **Self-selected exposure in the donor panel.** Heavy chatbot users may differ in ways that also change their writing, and no-overlap pieces may hide paraphrased or other-tool use. The checks of Section 6.5 bound both; if they fail, the field $\kappa$ is reported as descriptive and the causal estimate rests on E5.
- **Weak rollouts.** Students already had free ChatGPT, so rollouts may change exposure little; they are sign tests with bounds.
- **Small models.** E7 tests the form of the law, not frontier $r_j$. Frontier $r_j$ needs a training-text rate that fingerprints alone do not give; we approximate it against pre-2022 human text and say so.
- **Ethics.** All results are aggregate; we never label an article or writer as AI-assisted. Bylines are hashed and deleted. Donated logs stay on a secure server, are reduced to features and overlap statistics, and can be withdrawn; participants consent and are debriefed. We release derived features, code and fingerprint outputs, not newspaper text or logs.

**What we learn if H1 fails.** A clean null bounds the direct-use share, which matters for governance, and the archive, monitor and estimators remain useful. If H2 fails, model influence is real but reversible, and Proposition 3 says tail loss stops when use stops.

## 10. Learn more: course modules

| Topic | Course | Module | Supports | What you will learn |
|---|---|---|---|---|
| Why versions write differently | Stanford CS224N | [Post-training (RLHF, SFT, DPO)](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture08-posttraining.pdf) | 5.1, E1 | How instruction tuning and preference optimization reshape a model's outputs |
| Feedback that shapes style | Stanford CS329A | [Learning from feedback with tools/code](https://cs329a.stanford.edu/#schedule) (Oct 3; reading: Constitutional AI) | 5.1, E5 | How AI feedback, not only human feedback, steers model behavior |
| Training a small language model | USAAIO | [GPT and Causal Language Modeling](https://usaaio.guide/module/?id=gpt-causal-lm) | 5.6, E7 | Next-token prediction, the causal mask and generation, the pieces of the retraining loop |
| LLM taggers and judges | Stanford CS224N | [Benchmarking and Evaluation](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture11-evaluation.pdf) | 6.4, E6 | How to use and validate LLM-as-judge labels |
| Time-ordered data | USAAIO | [Time Series](https://usaaio.guide/module/?id=time-series) | 6.5, E4 | Windows, time-ordered evaluation and forecasting without leakage |
| Tests and uncertainty | USAAIO | [Statistical Inference](https://usaaio.guide/module/?id=statistics-hypothesis-testing) | 5.3, 6.5 | Estimates, confidence and hypothesis tests behind the concordance, misfit and power calculations |
| Bayesian inference in code | UvA DL2 | [Tutorial 1: Bayesian Neural Networks with Pyro](https://uvadlc-notebooks.readthedocs.io/en/latest/tutorial_notebooks/DL2/Bayesian_Neural_Networks/dl2_bnn_tut1_students_with_answers.html) | E4 | Priors, posteriors and sampling in Pyro, the parent of NumPyro |
| Models of change over time | UvA DL2 | [DS - Dynamical Systems & Neural ODEs](https://uvadlc-notebooks.readthedocs.io/en/latest/tutorial_notebooks/DL2/Dynamical_systems/dynamical_systems_neural_odes.html) | 5.2, 5.4, 5.6 | How to write and analyze a system whose state evolves over time, including its equilibrium and recursions |

## References

[1] OpenAI. (2024, May 13). Hello GPT-4o. https://openai.com/index/hello-gpt-4o/

[2] OpenAI. (2024, July 18). GPT-4o mini: advancing cost-efficient intelligence. https://openai.com/index/gpt-4o-mini-advancing-cost-efficient-intelligence/

[3] OpenAI. (2025, August 7). Introducing GPT-5. https://openai.com/index/introducing-gpt-5/

[4] OpenAI. (2026). ChatGPT release notes. OpenAI Help Center, accessed November 26, 2026. https://help.openai.com/en/articles/6825453-chatgpt-release-notes

[5] Perez, S. (2025, November 14). OpenAI says it's fixed ChatGPT's em dash problem. TechCrunch. https://techcrunch.com/2025/11/14/openai-says-its-fixed-chatgpts-em-dash-problem/

[6] Dartmouth College. (2025, December 3). Dartmouth announces AI partnership with Anthropic and AWS. Dartmouth News. https://home.dartmouth.edu/news/2025/12/dartmouth-announces-ai-partnership-anthropic-and-aws

[7] The Daily Princetonian. (2026, October 29). Princeton students, faculty divided over access to University ChatGPT accounts. https://www.dailyprincetonian.com/article/2026/10/princeton-news-students-faculty-divided-over-access-to-chatgpt-accounts

[8] University of Pennsylvania, Weitzman School of Design IT. (2026, July 1). Introducing PennChat: AI pilot launching July 7. https://www.design.upenn.edu/it/announcement/introducing-pennchat-ai-pilot-launching-july-7

[9] The Daily Princetonian. (2026, October 28). Princeton to provide ChatGPT accounts for all students, faculty, staff. https://www.dailyprincetonian.com/article/2026/10/princeton-news-breaking-adpol-princeton-to-provide-chatgpt-accounts-all-students-faculty-staff

[10] OpenAI. (2026). Deprecations. OpenAI API documentation, accessed November 26, 2026. https://developers.openai.com/api/docs/deprecations

[11] OpenAI. (2026). Models. OpenAI API documentation, accessed November 26, 2026. https://developers.openai.com/api/docs/models

[12] Hardt, M., Jagadeesan, M., & Mendler-Dünner, C. (2022). Performative power. NeurIPS 2022. https://arxiv.org/abs/2203.17232

[13] Liang, W., Izzo, Z., Zhang, Y., Lepp, H., Cao, H., Zhao, X., Chen, L., Ye, H., Liu, S., Huang, Z., McFarland, D. A., & Zou, J. Y. (2024). Monitoring AI-modified content at scale: A case study on the impact of ChatGPT on AI conference peer reviews. ICML 2024. https://arxiv.org/abs/2403.07183

[14] Liang, W., Zhang, Y., Wu, Z., Lepp, H., Ji, W., Zhao, X., Cao, H., Liu, S., He, S., Huang, Z., Yang, D., Potts, C., Manning, C. D., & Zou, J. (2025). Quantifying large language model usage in scientific papers. Nature Human Behaviour, 9, 2599-2609. https://doi.org/10.1038/s41562-025-02273-8 (preprint: Mapping the increasing use of LLMs in scientific papers, https://arxiv.org/abs/2404.01268)

[15] Liang, W., Zhang, Y., Codreanu, M., Wang, J., Cao, H., & Zou, J. (2025). The widespread adoption of large language model-assisted writing across society. Patterns, 6(12), 101366. https://arxiv.org/abs/2502.09747

[16] Kobak, D., González-Márquez, R., Horvát, E.-Á., & Lause, J. (2025). Delving into LLM-assisted writing in biomedical publications through excess vocabulary. Science Advances, 11(27), eadt3813. https://arxiv.org/abs/2406.07016 (code and word list: https://github.com/berenslab/llm-excess-vocab)

[17] Holzwarth, L., González-Márquez, R., & Kobak, D. (2026). Most biomedical publications show signs of LLM-assisted writing. arXiv:2608.10715. https://arxiv.org/abs/2608.10715

[18] Russell, J., Karpinska, M., Akinode, D., Zhou, J., Thai, K., Emi, B., Spero, M., & Iyyer, M. (2026). AI use in American newspapers is widespread, uneven, and rarely disclosed. Proceedings of ACL 2026 (Volume 1: Long Papers), 14554-14580. https://aclanthology.org/2026.acl-long.663/

[19] Ansari, A., Zhang, D. C., Tripto, N. I., & Lee, D. (2025). Echoes of automation: The increasing use of LLMs in newsmaking. SBP-BRiMS 2025. https://arxiv.org/abs/2508.06445

[20] Yakura, H., Lopez-Lopez, E., Brinkmann, L., de la Serna, I., Kirfel, L., Gupta, P., Soraperra, I., Eisenmann, T. F., Wulff, D. U., & Rahwan, I. (2024; version 4, 2026). Empirical evidence of large language model's influence on human spoken communication. arXiv:2409.01754. https://arxiv.org/abs/2409.01754

[21] Anderson, B., Galpin, R., & Juzek, T. S. (2025). Model misalignment and language change: Traces of AI-associated language in unscripted spoken English. AIES 2025. https://arxiv.org/abs/2508.00238

[22] Geng, M., & Trotta, R. (2025). Human-LLM coevolution: Evidence from academic writing. arXiv:2502.09606. https://arxiv.org/abs/2502.09606

[23] Geng, M., Dong, Y., & Poibeau, T. (2026). Beyond Via: Analysis and estimation of the impact of large language models in academic papers. arXiv:2603.25638. https://arxiv.org/abs/2603.25638

[24] Zhu, S., Rzeszotarski, J. M., & Mimno, D. (2026). Priming, path-dependence, and plasticity: Understanding the molding of user-LLM interaction and its implications from (many) chat logs in the wild. arXiv:2605.05767. https://arxiv.org/abs/2605.05767

[25] Abdulhai, M., White, I., Wan, Y., Qureshi, I., Leibo, J. Z., Kleiman-Weiner, M., & Jaques, N. (2026). How LLMs distort our written language. arXiv:2603.18161. https://arxiv.org/abs/2603.18161

[26] Christenson, J., de Langis, K., Hayati, S. A., & Kang, D. (2026). Effects of varying LLM access on essay writing behavior. BEA Workshop 2026. https://arxiv.org/abs/2606.00250

[27] Kosmyna, N., Hauptmann, E., Yuan, Y. T., et al. (2025). Your brain on ChatGPT: Accumulation of cognitive debt when using an AI assistant for essay writing task. arXiv:2506.08872. https://arxiv.org/abs/2506.08872

[28] Chen, L., Zaharia, M., & Zou, J. (2024). How is ChatGPT's behavior changing over time? Harvard Data Science Review, 6(2). https://arxiv.org/abs/2307.09009

[29] Juzek, T. S., & Ward, Z. B. (2025). Why does ChatGPT "delve" so much? Exploring the sources of lexical overrepresentation in large language models. COLING 2025. https://arxiv.org/abs/2412.11385

[30] Reinhart, A., Markey, B., Laudenbach, M., Pantusen, K., Yurko, R., Weinberg, G., & Brown, D. W. (2025). Do LLMs write like humans? Variation in grammatical and rhetorical styles. PNAS, 122(8), e2422455122. https://arxiv.org/abs/2410.16107

[31] Sun, M., Yin, Y., Xu, Z., Kolter, J. Z., & Liu, Z. (2025). Idiosyncrasies in large language models. ICML 2025. https://arxiv.org/abs/2502.12150

[32] Perdomo, J. C., Zrnic, T., Mendler-Dünner, C., & Hardt, M. (2020). Performative prediction. ICML 2020. https://arxiv.org/abs/2002.06673

[33] Mendler-Dünner, C., Carovano, G., & Hardt, M. (2024). An engine not a camera: Measuring performative power of online search. NeurIPS 2024. https://arxiv.org/abs/2405.19073

[34] Shumailov, I., Shumaylov, Z., Zhao, Y., Papernot, N., Anderson, R., & Gal, Y. (2024). AI models collapse when trained on recursively generated data. Nature, 631, 755-759. https://doi.org/10.1038/s41586-024-07566-y

[35] Dohmatob, E., Feng, Y., Yang, P., Charton, F., & Kempe, J. (2024). A tale of tails: Model collapse as a change of scaling laws. ICML 2024. https://arxiv.org/abs/2402.07043

[36] Gerstgrasser, M., Schaeffer, R., Dey, A., Rafailov, R., Sleight, H., Hughes, J., Korbak, T., Agrawal, R., Pai, D., Gromov, A., Roberts, D. A., Yang, D., Donoho, D. L., & Koyejo, S. (2024). Is model collapse inevitable? Breaking the curse of recursion by accumulating real and synthetic data. arXiv:2404.01413. https://arxiv.org/abs/2404.01413

[37] Guo, D., Wu, J., & Yiu, S. M. (2026). Model collapse as cultural evolution. CoNLL 2026. https://arxiv.org/abs/2605.23054

[38] Padmakumar, V., & He, H. (2024). Does writing with language models reduce content diversity? ICLR 2024. https://arxiv.org/abs/2309.05196

[39] Doshi, A. R., & Hauser, O. P. (2024). Generative AI enhances individual creativity but reduces the collective diversity of novel content. Science Advances, 10(28), eadn5290. https://doi.org/10.1126/sciadv.adn5290

[40] Sourati, Z., Karimi-Malekabadi, F., Ozcan, M., McDaniel, C., Ziabari, A., Trager, J., Tak, A., Chen, M., Morstatter, F., & Dehghani, M. (2026). The shrinking landscape of linguistic diversity in the age of large language models. Nature Human Behaviour, 10(10), 1925-1942. https://arxiv.org/abs/2502.11266

[41] Jakesch, M., Bhat, A., Buschek, D., Zalmanson, L., & Naaman, M. (2023). Co-writing with opinionated language models affects users' views. CHI 2023. https://arxiv.org/abs/2302.00560

[42] Peterson, A. J. (2025). AI and the problem of knowledge collapse. AI & Society, 40(5), 3249-3269. https://arxiv.org/abs/2404.03502

[43] arXiv. (2026). Monthly submissions. arXiv statistics, accessed November 26, 2026. https://arxiv.org/stats/monthly_submissions

[44] Nagel, S. (2016, October 4). News dataset available. Common Crawl blog. https://commoncrawl.org/blog/news-dataset-available

[45] Zhao, W., Ren, X., Hessel, J., Cardie, C., Choi, Y., & Deng, Y. (2024). WildChat: 1M ChatGPT interaction logs in the wild. ICLR 2024. https://arxiv.org/abs/2405.01470 (WildChat-4.8M dataset card: https://huggingface.co/datasets/allenai/WildChat-4.8M)

[46] OpenAI. (2026). How do I export my ChatGPT history and data? OpenAI Help Center, accessed November 26, 2026. https://help.openai.com/en/articles/7260999-how-do-i-export-my-chatgpt-history-and-data

[47] OpenAI. (2025, April 29). Sycophancy in GPT-4o: What happened and what we're doing about it. https://openai.com/index/sycophancy-in-gpt-4o/

[48] Shaib, C., Elazar, Y., Li, J. J., & Wallace, B. C. (2024). Detection and measurement of syntactic templates in generated text. EMNLP 2024. https://arxiv.org/abs/2407.00211 (toolkit: https://pypi.org/project/diversity/)

[49] Bürkner, P.-C., Gabry, J., & Vehtari, A. (2020). Approximate leave-future-out cross-validation for Bayesian time series models. Journal of Statistical Computation and Simulation. https://arxiv.org/abs/1902.06281
