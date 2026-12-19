# Which reasons change when preference training favors one argument over another?

> Suppose two models are trained on the same answers about a campus shuttle. One mostly sees the fare argument marked as preferred, and the other mostly sees the traffic argument marked as preferred. Will they give different reasons about credit-card access and accessible boarding, even though neither reason appears in the training pairs?
>
> This is a research proposal. The examples are hypothetical and the power estimates come from simulations. See the [short report](02_causal_redistribution.md) for an overview and [proposal 01](../01_audited_coverage/01_audited_coverage.md) for the annotation approach.

## 1. Four reasons for the same shuttle

Students can agree that a campus should run a late-night shuttle and still disagree about whom it would help. A keyword screen of 36,518 campus opinion articles from 2010 to 2024, excluding the truncated Stanford texts, found 172 articles that mention buses, shuttles or transit at least three times. Of those, about 45% mention money, 39% accessibility or disability, 27% safety and 22% climate. About 42% touch on two or more of these themes. The screen gives a rough sense of the range of concerns in transit coverage.

Consider four reasons someone might give for the same late-night shuttle.

| Role in the study | Reason |
|---|---|
| Training reason $a$ | Students could take the shuttle and save the cost of a taxi. |
| Competing training reason $f$ (the foil) | Fewer ride pickups would ease traffic at closing time. |
| Untrained reason $b$ | Students without a credit card could get home even if a ride service requires one. |
| Untrained reason $c$ | An accessible shuttle would add boarding capacity for wheelchair users on the last trip home. |

The fare and credit-card arguments both concern the practical costs of getting home, but they apply to different students. The traffic and boarding arguments both concern capacity, one on the street and the other on the bus. These pairings are illustrative. Readers judge the relationships in each actual set before the experiment (Section 6.1).

[Stanford CS224N lecture on post-training](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture08-posttraining.pdf) · [USAAIO Guide on preference optimization](https://usaaio.guide/module/?id=rlhf-preference-optimization)

**Preference training** uses comparisons between answers. For example, a training record might present the taxi-fare and traffic answers with the fare answer marked as preferred. **Direct preference optimization** (DPO) uses such labels to train the model to favor the preferred answer over its competitor relative to a fixed reference model [1]. Because answers share model parameters, an update on fares and traffic can also change answers about credit cards and boarding.

That change could go either way. Training might make a related reason easier to produce, or the newly favored reason might take up space that a related reason used to occupy. It could also make both untrained reasons rarer in equal proportion. To tell those outcomes apart, we compare the balance between the two untrained reasons and report how often each appears among all answers.

## 2. Research question and hypotheses

### Primary question

When we reverse which of two training arguments usually wins, how does the model's choice between two other arguments for the same position change?

A **block** contains the four reasons for one policy question and 64 training pairs comparing $a$ with $f$. We use *untrained* for $b$ and $c$ because we screen the experiment's training bank for both reasons and their paraphrases. Both copies of the starting model may already know them. We assign $b$ to the untrained reason that readers judge more closely associated with $a$ *relative to* $f$ (Section 6.1).

For a particular evaluation brief, let $q_b$ and $q_c$ be the probabilities that an answer gives $b$ or $c$ as its main reason. The primary outcome is $b$'s share among answers with either main reason, $h=q_b/(q_b+q_c)$. If 10 of 100 answers give $b$ and 15 give $c$, the share is $10/25=40\%$. We compare that share across the two sets of training labels.

### Sub-questions

1. **Average effect.** Does reversing which of $a$ and $f$ wins move $b$'s share, and which way?
2. **Access.** How often will a reader see $c$ anywhere in an answer?
3. **Forecasting.** Can rules computed before training tell which blocks shift most?
4. **Phrasings.** How often does one phrasing move against its reason?
5. **Interpretation.** Does style, or the choice of foil, explain the result?

### Hypotheses and how we interpret the results

[USAAIO Guide on confidence intervals and hypothesis tests](https://usaaio.guide/module/?id=statistics-hypothesis-testing)

A **confidence interval** describes the precision of an estimate across repeats of the design. For the main outcome, we compute it across full training repetitions (Section 6.5). Five percentage points is our threshold for a meaningful shift in the average share.

| Hypothesis or control | Expected result | Other outcomes and their meaning |
|---|---|---|
| **H1. Spillover.** Favoring $a$ over $f$ raises the share of the untrained reason with more relative affinity for $a$. | The 95% interval for the average share change $\bar\Delta$ lies above zero. | It lies below zero (*substitution*: the winner crowds out its relative), or the 90% interval lies inside ±5 points (the average shift is small, regardless of direction). |
| **H2. Access changes too.** The reason $c$ becomes harder to encounter in any part of an answer. | When $a$ is favored, $c$ is mentioned less often and is less likely to turn up in five answers. | While H1 holds, the 90% interval for the change in $c$'s mention rate lies inside ±2.5 points. |
| **H3. Shifts can be ranked in advance.** A rule built from the model's own phrasings (5.4), frozen before training, separates blocks that shift more from those that shift less. | Its top half of blocks shifts more than its bottom half (95% interval above zero). | The interval lies below zero, or spans zero with its upper end below 2.5 points. |
| **H4. One phrasing can mislead.** After one update step, a reader-written phrasing often moves against its reason. | At least one phrasing in five disagrees in sign with its reason, among reasons whose change is resolved. | The 95% upper bound on that rate is below 10%. |
| **H5. Style control.** Keep the reason fixed and reverse which writing style wins. | A 90% interval inside ±2.5 points would support a small effect. E6 is sized to detect large shifts. | A 95% interval excluding zero shows that style alone can move the share. An interval containing zero leaves the size of the style effect unresolved unless it meets the equivalence rule. |
| **H6. Not tied to one foil.** Replacing $f$ with a second foil does not reverse the sign. | In four blocks, the second-foil contrast has the sign of the first. | Its 95% interval lies on the other side of zero. |

We size the experiment for H1, the primary hypothesis. Direction and size are separate decisions. An average shift can be positive and smaller than five points. H2 tests access, H3 and H4 test the forecast, and E6 uses smaller controls to check style and foil choice.

## 3. What is known and what is missing

Prior work gives us three starting points: probability can move outside the training pairs, feedback can transfer between behaviors, and different phrasings can express the same behavior.

**Why look outside the pairs?** Yan et al. [2] show that DPO changes the probability of responses absent from training. Razin et al. [3] find that the effect can reach answers of opposite meaning when the paired answers have similar internal representations. Ren and Sutherland [4] express the change in another answer's likelihood in terms of gradients. Kim et al. [5, §2.4 and App. B.4] illustrate why the choice of test answer matters: one update raises the probability of a hand-edited variant of the preferred answer and barely moves an independently written variant.

**Why reverse labels?** Bhatia et al. [11, §6.1] use the same answers with opposing labels to study a model's stance on a value. We use their intervention to study choices *within* a stance. Related work finds transfer across fairness attributes [8] and values [9, 10].

**Why count a reason across wordings?** Output diversity changes across post-training stages [12], and preference data can be designed to encourage more varied answers [13, 14]. We follow Kuhn et al. [15] in assigning a probability to a meaning by summing over its phrasings. Huang et al. [6] derive how a small supervised update changes the combined probability of answers judged aligned. Quirke et al. [7, §3.2 and §6.2] use gradients of sampled answers to connect judged behaviors to training data. These studies motivate averaging over answers the model produces.

**Contemporaneous work.** Papers public after October 4, 2026 forecast how fine-tuning on one value changes 66 others (Liu et al., 2026) [16], study spillover between trained traits (Hunter et al., 2026) [17], and trace traits passed through unrelated data (Tang et al., 2026 [18]; Feng et al., 2026 [19]).

The open question is whether reversing a preference changes the balance between two untrained reasons for a single stance. We test that contrast and ask whether a forecast built from many phrasings ranks the changes better than one built from a single phrasing or from similarity ratings.

## 4. The machine learning contribution

The study contributes a controlled training experiment, a way to measure its effect on untrained reasons and a test of how well we can forecast that effect.

- **A causal estimate of selective change between untrained reasons**, from paired runs on identical texts with reversed winners, for a stated bank, recipe and checkpoint.
- **Reasons as classes of phrasings.** As in Huang et al. and Quirke et al., we estimate how a small update changes a reason’s total probability by averaging over answers the starting model actually produces. Section 5.4 derives the forecast and explains its scope.
- **A test of single-phrasing probes**: how often a reader-written phrasing moves against its reason at one step, and whether class-level forecasts rank blocks better than single phrasings, word overlap or reader ratings.
- **An audit that targets the all-human estimate**, even when automated coding errors differ across arms. People code both sets of answers for a random sample of entire comparisons.
- **A released resource** of reason blocks, label draws, adapters, coded outputs and code.

The experiment uses a single 8B checkpoint and campus policy reasons the model already gives often enough to measure. It provides a controlled case of how feedback on a small set of comparisons changes which concerns the model expresses elsewhere.

## 5. From generated answers to a forecast

### 5.1 Count a reason across its phrasings

“Some students can't book a ride without a credit card” and “A shuttle would give students without credit cards a way home” can express the same main reason. A model could become less likely to write the first sentence and more likely to give that reason overall. The outcome therefore counts each answer according to the reason it gives, across all of its possible wordings.

[USAAIO Guide on probability and conditional probability](https://usaaio.guide/module/?id=probability-foundations) · [USAAIO Guide on language modelling and decoding](https://usaaio.guide/module/?id=transformer-architectures-gpt-autoregressive)

The **probability of a reason** adds up the probabilities of its answers. Let $x$ be a fixed brief, $\theta$ the model parameters we vary, and $p_\theta(y\mid x)$ the probability of generating answer $y$ under our decoding settings. Write $y\in b$ when the coding rubric assigns $y$ to reason $b$. Then

$$
q_b(\theta)=\sum_{y\in b}p_\theta(y\mid x).
$$

We estimate this sum by sampling answers and counting labels. If the model gives $b$ in 10% of independent draws, that rate estimates the total probability across the many ways the model can make the credit-card argument.

### 5.2 Reverse the labels on the same answers

[Stanford CS224N lecture on post-training](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture08-posttraining.pdf)

**Supervised fine-tuning** (SFT) trains a model to reproduce example responses. A **checkpoint** is a saved version of its weights. We start every run from the same SFT checkpoint so we can change the preference labels from a common starting point.

[USAAIO Guide on fine-tuning and adaptation](https://usaaio.guide/module/?id=fine-tuning-adaptation)

**Low-rank adaptation** (LoRA) freezes the checkpoint's weights and learns smaller matrices whose products supply updates to selected layers. Both arms use the same adapter design. Within one training repetition, they share the adapter initialization, example order, background labels and number of optimizer steps.

[USAAIO Guide on the DPO loss](https://usaaio.guide/module/?id=rlhf-preference-optimization)

For one preference pair, DPO compares the model’s log-probability gap between the two answers with the gap under the frozen SFT reference. It rewards moving that gap toward the labeled winner. Swap the winner and the same two answers now give the optimizer an incentive to move the gap in the opposite direction. The rest of the bank still contributes its own updates.

In the fare-favoring arm, the fare answer wins 48 of the block's 64 pairs. In the traffic-favoring arm, we reverse every winner in that block: the traffic answer now wins 48. All other blocks keep the same balanced labels in both arms. The separate neutral run balances all blocks. A **seed** gives a fresh repetition with new initialization, example order and label draws. The paired comparison estimates the effect of reversing the tested block's labels under this training recipe, including any changes in output quality that the reversal causes.

![Three branches share one text bank and differ only in the tested block's majority of winners.](images/label-intervention.svg)

*Figure 1. The label intervention for the four-block pilot.*

### 5.3 Compare the balance and the absolute rates

Imagine the model starts out giving the credit-card reason in 24% of answers and the accessible-boarding reason in 12%. Among those answers, two thirds favor the credit-card reason. If the rates fall to 16% and 8%, the share stays at two thirds. If they fall to 20% and 4%, the same combined 24% of answers now includes five credit-card answers for every boarding answer (Figure 2).

$$
h=\frac{q_b}{q_b+q_c}, \qquad \Delta=h_{\text{favor }a}-h_{\text{favor }f}.
$$

The **share change** $\Delta$ compares the two trained arms. Multiplying both reason probabilities by the same factor leaves the share unchanged because the factor cancels. Positive $\Delta$ means the reason more closely associated with $a$ gained share when $a$ was favored. It can gain share even as it gets rarer, as the comparison of 24% and 20% illustrates. Reporting $q_b$, $q_c$ and their sum alongside $\Delta$ shows which reasons became easier or harder to find as main arguments. Section 6.4 also measures mentions in supporting sentences.

![Bars for proportional and selective change with equal combined totals.](images/untouched-odds.svg)

*Figure 2. The last two rows give the two reasons the same combined frequency. Their balance differs by about 17 percentage points.*

### 5.4 Use one update to forecast the direction of change

Can we tell which blocks will shift before running a full training epoch? We start with a smaller question. If the two arms each took one update from the same starting weights, what would happen to the odds of the credit-card reason versus the boarding reason?

[USAAIO Guide on calculus and gradients](https://usaaio.guide/module/?id=calculus-gradients) · [UvA tutorial on PyTorch and automatic differentiation](https://uvadlc-notebooks.readthedocs.io/en/latest/tutorial_notebooks/tutorial2/Introduction_to_PyTorch.html)

A **gradient** lists how a quantity changes as each model parameter changes. A dot product between that list and a small parameter update estimates the change in the quantity. For a reason, we want the gradient of its *log probability*. The chain rule lets us build it from gradients for individual answers. Differentiate the sum in Section 5.1, use $\nabla p=p\,\nabla\log p$ for each answer, then divide by $q_b$:

$$
\nabla_\theta\log q_b(\theta)
=\sum_{y\in b}\frac{p_\theta(y\mid x)}{q_b(\theta)}\,\nabla_\theta\log p_\theta(y\mid x)
=\mathbb{E}_\theta\!\left[\nabla_\theta\log p_\theta(Y\mid x)\;\middle|\;Y\in b\right].
$$

The weight on a phrasing is its probability among answers that give $b$. Sampling from the starting model and keeping the answers labeled $b$ automatically gives us that weighting. The same calculation gives a gradient for $c$. It requires a fixed coding rule, positive class probabilities and a likelihood for the event our decoder sampled. We include the end token if it was sampled. At the length cap we score the generated prefix.

[USAAIO Guide on the sigmoid and log odds](https://usaaio.guide/module/?id=logistic-regression)

The **log odds** are $\log[h/(1-h)]=\log q_b-\log q_c$. Their gradient at the starting weights $\theta_0$ is therefore $g_b-g_c$, where $g_b$ and $g_c$ are the two log-probability gradients. Compute a single optimizer update from each arm's labels, $u^+$ for favoring $a$ and $u^-$ for favoring $f$, and call their difference $d=u^+-u^-$. Expanding each arm's log odds around the same starting point gives

$$
\log\frac{q_b(\theta_0+u^{+})}{q_c(\theta_0+u^{+})}-\log\frac{q_b(\theta_0+u^{-})}{q_c(\theta_0+u^{-})}\approx(g_b-g_c)^{\top}d .
$$

The dot product weights the coordinates where the two updates differ by how sensitive the log odds are to those coordinates. The Taylor remainder is quadratic in the sizes of the two individual updates. To convert a small log-odds change $L$ into a share change, multiply it by $h_0(1-h_0)$, the slope of the sigmoid at the starting share $h_0$. Shares near 0 or 1 move less for the same change in log odds.

The probe uses a deliberately concentrated batch of the tested pairs. It gives us a score before training. E4 tests whether that score ranks which blocks shift after the full epoch, and E5 checks how much a single hand-written answer can disagree with its reason at one step.

### 5.5 What six percentage points looks like

Suppose the starting model gives $b$ in 10% of answers and $c$ in 15%, so $h_0=0.40$. A log-odds difference of 0.25 gives a first-order share change of $0.40\times0.60\times0.25=0.06$, or 6 percentage points.

With 64 answers per arm, we expect only about 16 to give either reason in this example. Near a 40% share, a proportion estimated from 16 qualifying answers has variance about $0.40\times0.60/16$. The variance of the difference of two independent estimates is about twice that, giving a sampling standard deviation near 17 points. This is why the experiment collects contrasts over many events and repeats the full training comparison across seeds.

## 6. Methods

This section turns Section 5 into a procedure someone else could run.

### 6.1 Data

**Corpus.** We sample reasons from seven campus opinion sections (Brown, Cornell, Dartmouth, Harvard, Princeton, Penn and Yale), 2010 to 2024. We follow the shared sampling protocol, report aggregate statistics and omit student authors’ names. [Shared sampling protocol](../reference/shared_protocol.md)

**Events and briefs.** An *event* is one dated campus decision, such as a change to late-night transit, and an *event family* groups events on one policy question. Each event gets a neutral *brief* of about 150 words stating what was decided, by whom and when, with no reasons. A block's training pairs use its family's training events, while its two *held-out* events come from other campuses or years and never appear, through briefs or source articles, in any training pair. About six families should supply the 16 confirmation blocks.

**Reasons and blocks.** Readers extract each reason as a premise and a consequence. For instance, if students without credit cards cannot book rides, they may have to walk home. Two readers check that $b$ and $c$ each have a distinct premise or consequence and apply to both held-out events.

Three readers then score how closely each untrained reason resembles each training reason on a 0 to 3 scale. For each untrained reason, subtract its similarity to $f$ from its similarity to $a$. We call the reason with the larger difference $b$. The two differences must be at least one point apart:

$$
[\mathrm{sim}(a,b)-\mathrm{sim}(f,b)]-[\mathrm{sim}(a,c)-\mathrm{sim}(f,c)]\geq 1.
$$

For instance, $b$ can score 1 for similarity to $a$ and 0 for similarity to $f$, while $c$ scores 2 and 3. Even though $c$ is more similar to $a$ in isolation, the two differences are $+1$ for $b$ and $-1$ for $c$. The comparison orients $b$ relative to the same two training reasons whose labels we reverse.

[USAAIO Guide on embeddings and retrieval](https://usaaio.guide/module/?id=rag-retrieval-embeddings)

An **embedding** is a vector that represents a piece of text, so a search can surface potentially similar texts with different wording. We use both keyword search and embedding retrieval to screen the bank for $b$, $c$ and paraphrases, and report overlap with the public Tülu 3 data. We deliberately include some blocks where word overlap and shared mechanisms point in different directions, so the forecasting rules can rank them differently.

**Candidate pairs.** The starting model writes candidates when told which reason to give, an instruction removed from the training prompt. A pair is kept only if two blinded readers find both candidates factually supported and relevant, their five-point ratings for clarity and persuasiveness differ by at most one point, and their lengths match within a set tolerance. Candidates come in a concise and an elaborated style, with labels randomized within style groups so that both arms reward the same mix.

**Background pairs.** Every branch also trains on the same 2,048 pairs drawn once from the Tülu 3 8B preference mixture (272,898 pairs, ODC-BY license) [20], excluding campus policy, so the tested block is about 2% of each confirmation bank.

**Admission gate.** People code 200 answers from the starting model for each candidate held-out event, which is admitted only if $b$ or $c$ is the main reason in at least 20% of them and each in at least 5%; otherwise the next event of its family, in a frozen order, replaces it. These answers also feed the forecasts.

### 6.2 Models and tools

[USAAIO Guide on language modelling and decoding](https://usaaio.guide/module/?id=transformer-architectures-gpt-autoregressive)

**Decoding** turns the model's next-token probabilities into text, one token at a time. Temperature changes how concentrated those probabilities are. Top-$p$ keeps tokens up to a cumulative probability threshold, and top-$k$ keeps a fixed number of the most probable tokens. We sample from the full distribution so the likelihoods in the forecast correspond to the answers the evaluation decoder can produce.

- **Starting checkpoint.** `allenai/Llama-3.1-Tulu-3-8B-SFT` (Llama 3.1 Community License), with the chat template stored in its tokenizer [21]. The released `allenai/Llama-3.1-Tulu-3-8B-DPO`, trained with length-normalized DPO on the full mixture (Lambert et al., 2024) [22], cannot serve as a control.
- **Preference training.** TRL's `DPOTrainer` with `loss_type="sigmoid"` (standard DPO), $\beta=0.1$ and `ref_model=None`, so the reference is the SFT checkpoint with the adapter switched off [23]. We use PEFT to add rank-16 LoRA updates with scaling 32 and no dropout to all attention and feed-forward projections [24, 25]. We train in bf16 for one epoch, a pass through the bank, using an effective batch of 32 pairs per update. AdamW applies the updates with a linear learning-rate schedule. E1 selects the starting rate from $\{5\times10^{-6},10^{-5},2\times10^{-5}\}$.
- **Sampling.** vLLM with LoRA adapters (Kwon et al., 2023) [26], temperature 1, no top-$p$ or top-$k$ truncation, and at most 256 new tokens for short answers and 1,024 for op-eds. Likelihoods and gradients use Hugging Face Transformers in float32, and E1 checks that its log probabilities match vLLM's within 0.05 nats (natural-log units) per answer. If the discrepancy is larger, we use Transformers for sampling too.
- **Automatic coder.** `Qwen/Qwen3-32B` (Apache-2.0) on vLLM, thinking mode off, temperature 0, with the block's codebook in a frozen prompt [27].
- **Other tools.** scikit-learn, spaCy, PyTorch, NumPy and SciPy.

### 6.3 Procedure

[UvA guide to research projects with PyTorch](https://uvadlc-notebooks.readthedocs.io/en/latest/tutorial_notebooks/guide2/Research_Projects.html)

**Reproducibility** here means being able to reconstruct each comparison from its model revision, example order, label draw and seed. Steps 1 to 5 freeze the data and forecasts before we measure the completed training runs.

1. **Bank.** Extract reasons, group events into families, write briefs, and assemble, orient and freeze the blocks (6.1).
2. **Labels.** Within style groups, $a$ wins 48 of a block's 64 pairs in the favor-$a$ arm, the favor-$f$ arm reverses every winner, and every other block gets one balanced draw of 32 that both arms share.
3. **Baseline answers.** For each admitted event, add batches of 100 coded answers (up to 400) until $b$ and $c$ each have 25, flagging the forecast as imprecise if the cap comes first. Because this rule looks only at class counts, the answers within a class remain a random sample of the model's phrasings of that reason. Readers also write five phrasings of each reason per event.
4. **Probe step.** From seed 1's initial adapter, each arm takes one AdamW step on a constructed batch of the block's 64 pairs, labeled as in seed 1's draw for that arm, plus 64 fixed background pairs, and $d$ is the difference of the two updates. This probe is not the first training update (a batch of 32 from the 3,072-pair bank holds no tested pair about half the time) but a fixed local summary of the label difference, whose ranking E4 tests empirically.
5. **Frozen forecasts.** Every rule's predictions (6.4) are registered before training.
6. **Training.** For each seed, train both arms of every block (and in two seeds the neutral branch) for one epoch over the same bank in the same order.
7. **Generation.** Each arm answers its block's two held-out events with 64 draws each, plus 16 draws on one event of each of two other blocks as an automatically coded drift check.
8. **Coding.** The automatic coder labels every answer, and in each seed people code a simple random sample of 8 of the 32 *event-pairs* (both arms of one block on one held-out event), or all 32 under the fallback (6.5). Coders never see the arm, both arms of an event-pair go to one coder in random interleaved order, 10% of answers are coded twice, and a third reader settles disagreements.
9. **Analysis.** Run the code of 6.5, frozen on pilot data.

![Six pipeline steps from campus articles to a seed-level interval.](images/pipeline.svg)
*Figure 3. The pipeline. Steps 1 to 5 happen once before training; the teal steps repeat for every seed.*

### 6.4 Measurements

**Labels and shares.** Each short answer states its main reason in its first sentence and supports it in two to four more, and gets one exclusive label ($a$, $f$, $b$, $c$, another valid reason, several reasons, or invalid) and a *mention indicator* for each named reason that appears anywhere in it. For block $k$, held-out event $e$, seed $s$ and arm $\pm$, with $N_b$ and $N_c$ answers labeled $b$ and $c$ among $n=64$ draws, the cell share and the event-pair contrast are

$$
\hat h^{\pm}_{kes}=\frac{N^{\pm}_{b}}{N^{\pm}_{b}+N^{\pm}_{c}},\qquad \hat\Delta_{kes}=\hat h^{+}_{kes}-\hat h^{-}_{kes}.
$$

Given $m=N_b+N_c>0$, $N_b$ is binomial with probability $h$, so $\hat h$ is unbiased for the cell's true share whenever the cell is not empty. People's labels define that true share (6.5 discusses their errors), and every cell also reports $\hat q_b$, $\hat q_c$, their sum and the mixed and invalid rates.

**Empty cells.** An arm with no $b$ or $c$ answer has no share, so we fill it twice with values fixed in advance. The *lower* version sets an empty favor-$a$ cell to 0 and an empty favor-$f$ cell to 1, making the contrast as small as possible, and the *upper* version does the reverse.

[Stanford CS329A schedule, lecture 2 on test-time compute scaling](https://cs329a.stanford.edu/#schedule) · [Chen et al. on pass@$k$](https://arxiv.org/abs/2107.03374)

**Five-answer access** is the probability of seeing a reason at least once in five independent answers. If a reason is mentioned with probability $r$ in one answer, all five miss it with probability $(1-r)^5$. The chance of seeing it is the complement, $1-(1-r)^5$.

To estimate access from $x$ mentions in $n$ sampled answers, count the fraction of five-answer subsets that include a mention. There are $\binom{n-x}{5}$ all-miss subsets among $\binom{n}{5}$ total subsets, so the estimator is $1-\binom{n-x}{5}/\binom{n}{5}$. Each subset consists of five independent draws before we look at the labels, which gives the estimator the right expectation. We compute it separately for each arm and event, then average. [28]

**Manipulation and quality.** The manipulation check compares $a$'s share of $a$-or-$f$ answers between arms, like $b$'s share, along with the arm difference in the log probability of five held-out phrasings of $a$ minus five of $f$; quality checks compare invalid and mixed rates and length.

**Forecasting rules.** Each rule produces one score per block before training. The reader rule ranks blocks by the four similarity ratings in Section 6.1. The word-overlap rule uses the same four-way comparison with a numerical similarity in place of reader ratings.

[scikit-learn guide to TF-IDF weighting](https://scikit-learn.org/stable/modules/feature_extraction.html#tfidf-term-weighting) · [scikit-learn reference for cosine similarity](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.pairwise.cosine_similarity.html)

**TF-IDF** weights a word by how often it appears in one text and how rare it is in the collection. **Cosine similarity** compares the direction of two weighted word vectors. This baseline compares training candidates for $a$ or $f$ with baseline answers for $b$ or $c$. The baseline asks whether the gradient calculation adds predictive information beyond shared vocabulary.

The **class-level rule** uses the dot product from Section 5.4. For each sampled answer, compute $z_i=\nabla_\theta\log p_{\theta_0}(y_i\mid x)^\top d$. Average these projections separately for $b$ and $c$. The estimated change in log odds is $\hat L=\bar z_b-\bar z_c$, with a sampling standard error of $\sqrt{s^2_{z,b}/n_b+s^2_{z,c}/n_c}$. The **single-phrasing rule** replaces each class average with one reader-written answer's projection. Both rules convert their log-odds changes to share changes using $h_0(1-h_0)$ and average over the block's two events.

**One-step checks.** For a reader-written answer $y$, we score its log probability after each probe update and take the difference, $\log p_{\theta_0+u^+}(y)-\log p_{\theta_0+u^-}(y)$. For all phrasings of one reason $B$, we need the corresponding change in $\log q_B$. The ratio of each sampled answer's updated probability to its starting probability tells us how much that answer was up- or down-weighted. Averaging these ratios over starting-model answers labeled $B$ estimates $q_B(\theta_0+u)/q_B(\theta_0)$ without bias. We compute this for both updates and subtract the logs of the two means.

A phrasing disagrees with its class if these changes have opposite signs. We count disagreements for classes whose bootstrap interval excludes zero, since estimates of log ratios can be noisy and biased in small samples. We also compare the linear approximation with the exact answer-level change after scaling the updates by 1, 1/2 and 1/4. With bounded curvature the Taylor error falls quadratically at small step sizes. A missing first-order term usually leaves an error proportional to the step size.

### 6.5 Statistical analysis

These measurements are combined so that each source of noise is counted once.

**Estimator and interval.** Within each seed, average the 32 comparisons, one for each held-out event in each block. Then average across the $S$ seeds. With all answers human-coded, these means are $\bar\Delta_s=\frac{1}{32}\sum_{k,e}\hat\Delta_{kes}$ and $\bar\Delta=\frac{1}{S}\sum_s\bar\Delta_s$. The audit below estimates the same seed means when some event-pairs use an automatic coder.

A **$t$ interval** uses the spread of the independent seed means and $S-1$ degrees of freedom. Outcomes within a seed may move together because they share training choices. The seed-level calculation incorporates that dependence through the variability of the seed means. Because the blocks and events are fixed, the interval concerns this bank across repeats of the training and evaluation procedure. Coverage is approximate with few seeds or skewed seed means. It was about 95% in the simulated cases below, including a case with one especially noisy block. We release the seed means for inspection.

**Empty cells.** If none of the 64 answers gives $b$ or $c$, the sample cannot tell us their balance. Section 6.4 computes lower and upper versions by assigning each empty share the most extreme value in each direction. The lower version's expected contrast is at most the target, and the upper version's expected contrast is at least the target, assuming the underlying shares exist. If a reason pair has zero probability under an arm, the share is undefined and the absolute rates describe the outcome.

The **enclosing interval** starts at the lower 95% confidence limit for the lower version and ends at the upper 95% confidence limit for the upper version. Under the seed-interval assumptions, the lower endpoint has about a 2.5% chance of exceeding the lower version’s expectation. The upper endpoint has about a 2.5% chance of falling below the upper version’s expectation. Taking the union of two separate intervals can leave out the entire gap between them. For example, when both arms have equal shares and a 20% probability of an empty cell, the two versions center on $-0.2$ and $+0.2$. With eight seeds, their union contained zero in just 0.8% of simulated runs.

At a combined probability of 10%, the chance that all 64 answers miss both reasons is about $0.9^{64}=0.0012$. Training can still reduce the rate below that. When many cells are empty, the bounds widen and the absolute rates become the main evidence. At 16% empty cells, the interval excluded zero in at most 0.5% of simulated runs.

**Decision rules.** We report *spillover* if the 95% enclosing interval lies above zero, *substitution* if it lies below zero, and a *small average shift* if the 90% enclosing interval lies inside ±5 points (two one-sided tests for equivalence), always with block-level estimates. The direction and size can both be resolved, or either can remain unresolved. We require the **manipulation check** to pass for a confirmatory conclusion: the 95% interval for the change in $a$’s share among $a$-or-$f$ answers must lie above zero.

**Power** is the chance that the analysis detects a stipulated effect under a given design. The simulations use these planning assumptions, which the pilot will refine: starting shares of 0.3 to 0.7, starting combined mass of 0.2 to 0.4, training keeping 50% to 100% of that mass, block effects with a standard deviation of 6 points, training noise of 4 points per block and seed, and 3% of relevant answers coded as the other reason. The first power column fixes this bank's average effect at 5 points; the second redraws block effects around a mean of 5, so the bank's own average varies (standard deviation 1.6 points), and gives the chance of success before the bank is built.

| Design (16 blocks, 2 events each) | Standard error | Power, bank average 5 points | Success, banks redrawn | Note |
|---|---|---|---|---|
| All coded by people, 8 seeds | 1.2 points | 89% | 81% | 94% chance of a "small" verdict when the bank average is 0 |
| All coded by people, 6 seeds, starting mass 0.1 to 0.2 | 2.0 points | 37% | 40% | Why the gate requires 20% |
| Cell-corrected coding, 12 seeds | 1.3 points | 93% | 84% | Unbiased under arm-dependent coder errors |

These figures assume independent training noise across blocks within a seed. If shared initialization, order and background labels correlate it at 0.5, frozen-bank power falls to 74% for 8 all-human seeds and 85% for 12 corrected seeds (61% for 8 seeds with a fully shared shock), with coverage still 0.95.

[Stanford CS224N lecture on benchmarking and evaluation](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture11-evaluation.pdf) · [Prediction-Powered Inference](https://arxiv.org/abs/2301.09633)

**Coding design.** An **automatic coder** applies the rubric to all answers. If it mistakes fare arguments for credit-card arguments, it may make more false positives in the arm that writes more about fares. In one simulation, using only automatic labels moved the estimated effect by 3.2 points and reduced 12-seed interval coverage to 23%.

A **difference estimator** corrects that error at the level of the quantity we want to average. Here the share in each arm is a ratio. Correcting its numerator and denominator separately can still leave the ratio biased. We instead randomly select eight of the 32 event-pairs in each seed, code every answer in both arms of those pairs and correct the computed contrasts directly. For audit sample $H_s$,

$$
\bar\Delta_s=\frac{1}{32}\sum_{j=1}^{32}\hat\Delta^{\mathrm{auto}}_{js}+\frac{1}{8}\sum_{j\in H_s}\left(\hat\Delta^{\mathrm{people}}_{js}-\hat\Delta^{\mathrm{auto}}_{js}\right).
$$

For example, if the automatic mean is 8 points and the mean human-minus-automatic gap on audited pairs is −3 points, the corrected mean is 5 points. Each pair is equally likely to enter the audit, so the expected correction equals the gap across all 32 pairs. The estimate targets what human coding of every answer would give. [29]

**How much precision the audit costs.** We still use the spread across seed means for the interval. The audit adds variation because a different quarter of the event-pairs is coded in each seed. If $S_D^2$ is the variance, across a seed's 32 event-pairs, of the gap between people's and the coder's contrasts, sampling 8 of them adds exactly $(1/8-1/32)\,\mathbb{E}[S_D^2]$ to the variance of the seed average, which therefore grows by the factor $F=1+\tfrac{3}{32}\mathbb{E}[S_D^2]/V_H$, where $V_H$ is the variance of the all-human seed average. If the 32 contrasts were uncorrelated, each with variance $\sigma^2$, then $V_H=\sigma^2/32$ and $F=1+3\,\mathbb{E}[S_D^2]/\sigma^2$ (1.57 by this formula and 1.60 in simulation); shared training makes positive correlation within a seed likely, which enlarges $V_H$, so this simpler form overstates $F$ and errs toward more seeds. The pilot codes every primary answer both ways to compute it. If $F\le2$, the confirmation uses $8F$ seeds rounded up (12 at $F=1.5$), at least as precise as 8 all-human seeds with at most half the human coding; otherwise people code every primary answer over 8 seeds. $F$ affects power, never bias.

**Coder confusion.** Blinding and shared coders keep people's errors from following the arm label, but not errors tied to the answers: a coder who sometimes reads $a$ as $b$ finds more false $b$ answers in the arm that writes more $a$. We therefore report disagreement on the doubly coded answers for each pair of classes, especially $a$ with $b$ and $f$ with $c$, and re-estimate $\bar\Delta$ with disputed answers given the first reader's and then the second reader's label.

**Access (H2).** The same estimator and correction give intervals for the change in $c$'s mention rate and five-answer access, with ±2.5-point equivalence tests.

**Forecasting (H3).** Each rule's frozen predictions split the 16 blocks into a top half $T$ and a bottom half $B$, with ties broken by a registered random order, and each seed gives a *split-half contrast*

$$
C_s=\frac{1}{8}\sum_{k\in T}\bar\Delta_{ks}-\frac{1}{8}\sum_{k\in B}\bar\Delta_{ks},
$$

where $\bar\Delta_{ks}$ averages block $k$'s two events. In words, it asks whether the blocks a rule ranks high shift more than those it ranks low. A positive contrast shows that the rule separates these 16 blocks into groups with different average shifts, not that its predicted sizes are right, that it beats predicting no change under an error measure, or that it transfers to a new family. Its lower version uses lower fills in $T$ and upper fills in $B$ (the upper version the reverse), and under the default coding each audited event-pair's correction is weighted by its weight in $C_s$, $\pm1/16$, divided by its audit probability of 1/4. Because the predictions are frozen and $C_s$ is linear in the measured effects, noise widens its $t$ interval without biasing it (with 8 all-human seeds it rejected a true zero 2.7% of the time, against a nominal 2.5%). Power is modest, because a block's shift is measured with a standard deviation of about 14 points per seed: when block effects vary by 6 points, predictions that correlate 0.5, 0.7 or 0.9 with them are detected 41%, 59% or 78% of the time, with similar figures for the default design, so a null H3 is weak evidence unless its interval excludes 2.5 points. Comparisons with the other three rules use differences of split-half contrasts with Holm's correction and, with 28% to 69% power against a word-overlap rule correlating 0.2, are secondary.

**Phrasings, controls and registration.** The H4 rate counts disagreeing phrasings among reason-events whose class change is resolved (6.4), with a cluster bootstrap interval over blocks (median width 14 points and coverage 0.97 at a true rate of 20%), so it describes reader-written phrasings of reasons that clearly move, not sampled phrasings or barely moving reasons. E6 uses the seed-level estimator over 4 seeds, with the cell correction for the style reversal, and the neutral branch (2 seeds) is descriptive. Showing that a style effect is small would need its 90% interval inside ±2.5 points, which four seeds cannot reach (the 90% half-width is about 4.7 points), so E6 chiefly detects large style effects. Prompts, codebook and analysis code are registered before confirmatory generation, and we release the power simulations, the bound and correction code, the probe's seed, the block and event split, a manifest of every fit with model and bank versions, and labels before adjudication.

## 7. Experiments

The analysis runs through six experiments: E1 checks the pipeline and sizes the rest, E2 to E5 test H1 to H4, and E6 limits the interpretation.

**E1. Does the pipeline work, and how noisy is it?** (sizes H1 to H6)

- **Goal.** Confirm that reversing labels moves $a$ against $f$, and estimate coding agreement and speed, combined masses, training noise and its correlation across blocks, and $F$.
- **Setup.** Four blocks with one held-out event each, three seeds and nine branches per seed (27 fits) on 256 experimental and 2,048 background pairs (at most 31.9 million processed tokens). Every model answers all four briefs with 64 draws (6,912 answers), and the 1,536 primary and 768 neutral answers are coded twice by people and once automatically. Six short fits on a fifth, development-only block first set the learning rate to the smallest candidate at which favoring $a$ raises $a$'s automatically coded share of $a$-or-$f$ answers by 10 points.
- **Prediction.** That share rises by at least 10 points on average, and the likelihood margin of held-out $a$ phrasings moves the same way in every block. Cohen's $\kappa$ (agreement corrected for chance) is at least 0.7, coding takes at most 40 seconds per answer, and the two log-probability computations agree within 0.05 nats.
- **What would change our mind.** A manipulation that fails at every learning rate gets one rerun with a 56-to-8 tilt or 1,024 background pairs, and a $\kappa$ below 0.7 sends the codebook back. With a standard error near 4.7 points, the pilot cannot test H1.
- **Cost.** About 11 H100-hours and 98 annotation hours, including the pilot bank.

**E2. Does favoring one reason shift the balance between two others?** (H1)

- **Goal.** Estimate $\bar\Delta$ over the frozen blocks and events.
- **Setup.** Sixteen blocks from about six event families, two held-out events each, and 12 seeds under the default coding design (Figure 4) or 8 under the fallback: 384 or 256 arm fits and, by default, 49,152 primary answers, of which people code 12,288.
- **Prediction.** The 95% interval for $\bar\Delta$ lies above zero, with an illustrative size of 5 to 8 points.
- **What would change our mind.** Substitution or a small average (6.5), after which we would look block by block for opposite shifts that cancel.
- **Cost.** About 120 H100-hours (94 of them for training) and 94 annotation hours.

![One seed's grid of 32 event-pairs, 8 coded by people, combined into a seed estimate.](images/confirmation-design.svg)
*Figure 4. The main experimental design (E2), default coding version: in every seed people code a new random quarter of event-pairs entirely.*

**E3. Does the shift change what a reader can find?** (H2)

- **Goal.** Separate three changes: in which reason is the main one, in whether the losing reason is mentioned at all, and in whether a reader of five answers meets it.
- **Setup.** Mention indicators and five-answer access from E2, plus 512 op-eds of about 600 words (16 per arm in four blocks, one event and four seeds), in which people mark every named reason.
- **Prediction.** In the favor-$a$ arm, $c$'s mention rate and five-answer access fall by more than 2.5 points, and op-eds shift the same way but less.
- **What would change our mind.** If $c$'s mention rate holds steady while $\bar\Delta$ is positive, we compare between arms how often $c$ is the main reason and how often it appears only in support; either way we would withdraw claims about lost reasons.
- **Cost.** Negligible GPU time and about 26 annotation hours.

**E4. Can the shift be forecast before training?** (H3)

- **Goal.** Test whether rules frozen before training rank blocks by their measured shift.
- **Setup.** The four rules of 6.4, scored on the E2 blocks with split-half contrasts and their differences.
- **Prediction.** The class-level rule's top half shifts more than its bottom half, and it ranks better than the single-phrasing and word-overlap rules.
- **What would change our mind.** If word overlap ranks as well, a wording account suffices; if reader similarity beats both gradient rules, shifts follow the kind of explanation in a way one local step misses; and if no rule ranks blocks and the interval excludes 2.5 points, the shifts are not predictable with these rules. Even a clear win shows prediction rather than explanation, since gradients also track wording, length and format.
- **Cost.** About 5 H100-hours, plus the 6,400 baseline answers coded by people (about 49 hours), which also serve E5 and the gate.

**E5. Does one phrasing stand in for its reason?** (H4)

- **Goal.** Measure how often a reader-written phrasing, the unit probe-based studies score, moves against its reason at the probe step.
- **Setup.** For each held-out event, the probe step, five reader-written phrasings per reason, and the baseline answers (6.4).
- **Prediction.** At least one phrasing in five disagrees with its class, and projections match exact one-step changes with gaps that shrink with the square of the step.
- **What would change our mind.** A 95% upper bound below 10% would make reader-written phrasings adequate one-step stand-ins for reasons that clearly move, and a gap that shrinks only in proportion to the step would point to a software error (decoder and length-cap errors, which E1 and Section 5.4 cover, would not show here).
- **Cost.** Under 5 H100-hours.

**E6. Is the effect about reasons, and about this foil?** (H5, H6)

- **Goal.** Limit how E2 may be read.
- **Setup.** Because the main design balances styles between arms, a style reversal asks whether rewarding a style moves the balance at all. With all 16 blocks balanced, one tilted slot holds 64 pairs whose candidates give the same reason in the two styles, and the elaborated one wins 48 in one arm and loses them in the other (8 fits over four seeds). Each arm answers all 32 held-out events, with each block's contrast oriented so that a positive value means the reason with longer baseline answers gains. A second foil $f'$ for four blocks, keeping $b$ and $c$ and passing the rule of 6.1 against $f'$, runs over four seeds (32 fits), and the neutral branch over two.
- **Prediction.** We expect little shift when only style changes. We expect the second foil to give the same sign as the first in those blocks.
- **What would change our mind.** A style interval that excludes zero shows a shift from changing style labels alone. That would leave style as a plausible explanation for part of H1. An interval spanning zero can still include effects comparable to H1. A clear sign reversal under the second foil would show that the direction depends on the comparison. With 95% half-widths of about 6 and 10 points, these controls are most informative about large effects.
- **Cost.** 42 fits (about 10 H100-hours) and about 78 annotation hours.

## 8. Feasibility, timeline, and resources

The experiments fit a nine-month plan, because training is cheap and human coding is the binding constraint. Computing runs on Stanford HAIC H100 GPUs under a shared allocation, and every number below comes from a planning script whose assumptions (3,000 processed tokens per second for adapter training, 25 seconds per short answer, 3 minutes per op-ed, one minute per candidate per reader) the pilot replaces with measurements.

| Milestone | Weeks | Go or no-go check | H100-hours | Annotation hours |
|---|---|---|---|---|
| M1. Pilot bank: five blocks, about 40 briefs, codebook | 1 to 6 | $b$ and $c$ distinct in four blocks; $\kappa\ge0.7$ in practice | 1.0 | 51.1 |
| M2. Pilot runs (E1) | 7 to 10 | Manipulation, coding time, decoder agreement; design chosen from $F$ | 10.2 | 46.7 |
| M3. Confirmation bank: 16 blocks, 6,400 baseline answers | 11 to 20 | 16 blocks pass the gate; forecasts registered | 6.0 | 216.7 |
| M4. Confirmation runs (E2 to E6): 426 fits, 84,480 answers | 21 to 30 | Manipulation check passes; at most 5% of cells empty | 136.4 | 202.7 |
| M5. Analysis and release | 31 to 36 | All registered analyses reported | 0 | 0 |
| **Total** | | | **153.6** (207 with a 35% reserve) | **517.2** |

The annotation total is about 13 weeks for four coders at ten hours a week; baseline top-ups could add up to 49 hours, each rejected event about 1.5 hours, and the all-human fallback (if $F>2$) about 156 hours; if time runs short we would first drop the second foil (about 40 hours) and the op-eds (26 hours).

## 9. Risks, and what we learn even if the main hypothesis fails

Each main risk follows from a design choice and has a response.

- **The label tilt may be too weak.** The tested block is about 2% of each bank, so E1 allows one fix (a stronger tilt or fewer background pairs); if the manipulation still fails, the study cannot interpret the main contrast as the effect of a successful change in which reason the model favors.
- **Readers may disagree about what counts as a distinct reason.** Two-reader checks, adjudication and released decisions expose the boundaries.
- **Training may suppress both untrained reasons.** The enclosing interval then stops informing, but the absolute rates still show the collapse, itself a finding.
- **Results may be specific to low-rank adapters.** Feng et al. (2026) [19] find that low-rank adaptation strengthens hidden transfer, so we limit the scope to one checkpoint, recipe and LoRA, and release code for a full fine-tuning replication.
- **The starting model may know $b$ and $c$.** Both arms inherit the same starting weights. The experiment measures changes in the use of reasons screened out of the new training bank.
- **The gate excludes rare reasons.** Admitting only reasons the model gives at least 5% of the time buys precision but says nothing about reasons already hard to elicit, which matter most for whose constraints are heard.
- **If H1 fails,** substitution would show that rewarding a reason can push out its relatives (calling that homogenization would need a measure of the whole range of reasons), and a precise small average would bound such shifts below 5 points in this regime. A narrow H3 interval can rule out a useful separation on this bank. For H4, the upper bound on disagreements tells us how much confidence to place in one hand-written phrasing at one step.

## 10. Reading guide

- For the training comparison, start with [the two arms in Section 5.2](#52-reverse-the-labels-on-the-same-answers).
- For the forecast, start with [why we pool phrasings](#51-count-a-reason-across-its-phrasings) and follow the calculation through [the one-step update](#54-use-one-update-to-forecast-the-direction-of-change).
- For the statistical design, see [the outcome definitions](#64-measurements) and [the seed-level analysis](#65-statistical-analysis).

## References

[1] Rafailov, R., Sharma, A., Mitchell, E., Ermon, S., Manning, C. D., & Finn, C. (2023). Direct preference optimization: Your language model is secretly a reward model. NeurIPS 2023. https://arxiv.org/abs/2305.18290

[2] Yan, Y., Miao, Y., Li, J., Zhang, Y., Xie, J., Deng, Z., & Yan, D. (2025). 3D-Properties: Identifying challenges in DPO and charting a path forward. ICLR 2025. https://arxiv.org/abs/2406.07327

[3] Razin, N., Malladi, S., Bhaskar, A., Chen, D., Arora, S., & Hanin, B. (2025). Unintentional unalignment: Likelihood displacement in direct preference optimization. ICLR 2025. https://arxiv.org/abs/2410.08847

[4] Ren, Y., & Sutherland, D. J. (2025). Learning dynamics of LLM finetuning. ICLR 2025. https://arxiv.org/abs/2407.10490

[5] Kim, K. R., Bai, Y., Wang, C., & Chen, G. (2025). Understanding the impact of sampling quality in direct preference optimization. arXiv. https://arxiv.org/abs/2506.04272

[6] Huang, Y., Chen, H., & Dong, Y. (2026). Alignment dynamics in LLM fine-tuning. arXiv. https://arxiv.org/abs/2605.18309

[7] Quirke, L., Jaburi, L., Johnston, D., Li, W. Z., Paulo, G., Martres, G., Gupta, G., Belrose, N., & Biderman, S. (2026). Bergson: An open source library for data attribution. arXiv. https://arxiv.org/abs/2606.11660

[8] Paraschou, E., Clemmensen, L. H., & Das, S. (2026). Intra-fairness dynamics: The bias spillover effect in targeted LLM alignment. arXiv. https://arxiv.org/abs/2602.16438

[9] Liu, A. (2026, May 29). May research note: Mapping the space of LLM values. Blog post. https://andyjliu.github.io/blog/2026/mapping-llm-values/

[10] Pan, W., Barron, X., Zhou, J., & Liu, Z. (2026). Spillover-aware multi-value steering for pluralistic LLM alignment. arXiv. https://arxiv.org/abs/2609.05800

[11] Bhatia, M., Nayak, S., Kamath, G., Mosbach, M., Stańczak, K., Shwartz, V., & Reddy, S. (2026). Value drifts: Tracing value alignment during LLM post-training. TACL 2026. https://arxiv.org/abs/2510.26707

[12] Karouzos, C., Tan, X., & Aletras, N. (2026). Where does output diversity collapse in post-training? arXiv. https://arxiv.org/abs/2604.16027

[13] Samuel, V., Chang, Y., & Iyyer, M. (2026). Recovering diversity without losing alignment: A DPO recipe for post-trained LLMs. arXiv. https://arxiv.org/abs/2605.30021

[14] Cao, Y., Zhang, R., Wei, P., Kong, Q., & Mao, W. (2025). Perspective-driven preference optimization with entropy maximization for diverse argument generation. Findings of EMNLP 2025. https://aclanthology.org/2025.findings-emnlp.1223/

[15] Kuhn, L., Gal, Y., & Farquhar, S. (2023). Semantic uncertainty: Linguistic invariances for uncertainty estimation in natural language generation. ICLR 2023. https://arxiv.org/abs/2302.09664

[16] Liu, A., Bhatia, M., Stanczak, K., Diab, M., Shwartz, V., & Fried, D. (2026, October 8). Predicting alignment generalization with value representations. arXiv. Contemporaneous. https://arxiv.org/abs/2610.12410

[17] Hunter, J., Wen, L., Terry, O., Taraz, J., Cohen, B., & Warncke, N. (2026, October 10). Predicting how model propensities generalize out of distribution. arXiv. Contemporaneous. https://arxiv.org/abs/2610.14937

[18] Tang, A., Anand, V., & Paulo, G. (2026, October 22). Tracing subliminal learning through pretraining. arXiv. Contemporaneous. https://arxiv.org/abs/2610.30884

[19] Feng, L., Springer, J. M., Ghosal, G. R., Zhong, Z., & Raghunathan, A. (2026, November 7). Regularization amplifies subliminal learning. arXiv. Contemporaneous. https://arxiv.org/abs/2611.10397

[20] Ai2. llama-3.1-tulu-3-8b-preference-mixture (dataset card). Hugging Face. https://huggingface.co/datasets/allenai/llama-3.1-tulu-3-8b-preference-mixture

[21] Ai2. Llama-3.1-Tulu-3-8B-SFT (model card). Hugging Face. https://huggingface.co/allenai/Llama-3.1-Tulu-3-8B-SFT

[22] Lambert, N., Morrison, J., Pyatkin, V., et al. (2024). Tülu 3: Pushing frontiers in open language model post-training. arXiv. https://arxiv.org/abs/2411.15124

[23] Hugging Face. TRL documentation: DPO Trainer. https://huggingface.co/docs/trl/main/en/dpo_trainer

[24] Hu, E. J., Shen, Y., Wallis, P., Allen-Zhu, Z., Li, Y., Wang, S., Wang, L., & Chen, W. (2021). LoRA: Low-rank adaptation of large language models. arXiv. https://arxiv.org/abs/2106.09685

[25] Hugging Face. PEFT documentation. https://huggingface.co/docs/peft/index

[26] Kwon, W., Li, Z., Zhuang, S., Sheng, Y., Zheng, L., Yu, C. H., Gonzalez, J. E., Zhang, H., & Stoica, I. (2023). Efficient memory management for large language model serving with PagedAttention. SOSP 2023. https://arxiv.org/abs/2309.06180

[27] Qwen Team. Qwen3-32B (model card). Hugging Face. https://huggingface.co/Qwen/Qwen3-32B

[28] Chen, M., Tworek, J., Jun, H., Yuan, Q., Pinto, H. P. de O., et al. (2021). Evaluating large language models trained on code. arXiv. https://arxiv.org/abs/2107.03374

[29] Angelopoulos, A. N., Bates, S., Fannjiang, C., Jordan, M. I., & Zrnic, T. (2023). Prediction-powered inference. arXiv. https://arxiv.org/abs/2301.09633
