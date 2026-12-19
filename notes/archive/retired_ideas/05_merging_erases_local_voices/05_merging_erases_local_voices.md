# Whose campus survives the merge? Can a pooling theory predict which community voices model merging erases, and derive a merge that keeps them?

> **In one sentence:** When campus newspapers combine their own AI writing models into one, the shared model tends to forget what only one campus talks about; we predict that loss before combining and test a way to keep local voices without spreading them to other campuses.
>
> **The ML contribution:**
> - **A loss formula.** If only some communities use a word or fact (say one of seven), averaging their models keeps about that share (one seventh) of the boost their own models gave it, give or take a curvature term (how much the model's output bends as its weights change) that we estimate from the models.
> - **A leak rule measured in advance.** Any fixed merge carries a community's content into other communities in a set proportion to what it keeps at home, give or take the same curvature term; that proportion is read off the community's own model before any merge is built.
> - **Keeping a voice is a recognition problem.** If a combined model may use only a classifier's guess of whose text it is (a *gate*), the best keep-versus-leak trade-off, scored context by context, uses a community's private part when the gate is confident and otherwise falls back to the shared model (an *abstaining gate*). Sweeping the confidence bar traces the gate's ROC curve, its rate of correct detections against false alarms.
> - **A pre-merge audit.** The Endemic Retention Audit ("endemic" content is found in only one or a few communities) predicts each merge's loss and leakage before the merge is scored, tested on campus papers, 14 Arabic and Romance language varieties, and 60 public merges on Hugging Face.
>
> **What is already known:** Zaman et al. (2024) found that merging forgets unshared knowledge; Wortsman et al. (2022) wrote the exact gap between averaging weights and averaging outputs; Twin-Merging and Split-Merge already pair a shared model with routed private parts; the confidence threshold is classical decision theory (Neyman and Pearson; Chow). New here are the predictive audit and the proof that choosing a merge reduces to that classical problem.
>
> **How this differs from earlier routes:** Proposals [01](../01_audited_coverage/01_audited_coverage.md), [02](../02_causal_redistribution/02_causal_redistribution.md) and [03](../03_conditional_arguments/03_conditional_arguments.md) and the [revised routes](../exploration/revised_routes.md) study what one model covers or inherits; this route studies what is lost when community models are combined.
>
> **Status:** Research proposal. No language-model results yet. Toy simulations are labeled, and figures marked "illustrative" show hypothetical patterns.

## 1. A concrete puzzle from campus opinion pages

Suppose seven campus newspapers each train a writing model on their own archive, then average the models into one. Will the shared model still write about Princeton's eating clubs, which almost no other campus mentions? Every campus argues about its own institutions. In the 2010 to 2021 opinion archive of *The Daily Princetonian* in this repository, 8.2% of 5,236 articles mention eating clubs, Princeton's private dining and social clubs; at the six other campuses with full text, the highest rate is 0.12%. Climate change appears in 2.3% to 4.4% of articles everywhere (Table 1).

**Table 1.** Local institutions in campus opinion archives, 2010 to 2021 (deduplicated by URL; Princeton's appended related-stories feed removed; Stanford excluded because its bodies are truncated).

| Campus | Local institution | Home rate | Highest rate elsewhere | Share of mentions at home |
|---|---|---:|---:|---:|
| Princeton | eating clubs | 8.2% | 0.12% | 96% |
| Brown | Open Curriculum | 5.0% | 0.06% | 99% |
| Cornell | Collegetown | 6.9% | 0.01% | 99% |
| Penn | Locust Walk | 6.0% | 0.00% | 100% |
| Harvard | final clubs | 3.8% | 0.11% | 94% |
| Dartmouth | D-Plan | 2.0% | 0.02% | 99% |
| Yale | residential colleges (shared with Princeton) | 7.8% | 6.5% (Princeton) | 52% |

Concretely, each newspaper fine-tunes a "campus voice" *adapter* (a small add-on set of weights) on its archive, and the papers average the adapters into one model. This *model merging* is cheap, needs no shared data, and is routine: on 2026-11-26 the Hugging Face Hub listed 38,886 models tagged as built with MergeKit (Goddard et al., 2024) [1], 693 of them also tagged Japanese and 47 Arabic (our query of the public Hub API; tags are self-declared). Or a consortium trains one model by *federated learning*, because no paper may share its archive (McMahan et al., 2017) [2]. Asked for a Princeton op-ed about social life, does the shared model still mention eating clubs?

Averaging gives every campus a 1/7 vote on every word, so a word only Princeton favors is outvoted six to one; a *router*, which lets the Princeton model write, is not (Figure 1). Rules such as TIES that keep each private update at full size create a second failure: eating clubs appear in Cornell op-eds. We show that, for a given classifier of whose context it is, this trade-off is a classification problem, and derive the merge that solves it as well as that classifier allows.

![Left: a router lets the Princeton expert write, so "eating" keeps odds of about 5. Right: a uniform merge gives seven experts weight 1/7, and the odds fall to 0.0034.](images/fig1_mixture_vs_merge.svg)
*Figure 1. Two ways to combine seven campus models (illustrative numbers from Section 5.2). A router lets the context pick the Princeton expert. A uniform merge, approximately a geometric pool, gives every campus a fixed vote on every word, so the odds of "eating" against a generic token fall about 1,500-fold.*

The same rule governs merged language models, federated keyboards, and "soups" (weight averages) of preference policies proposed for pluralistic alignment (Jang et al., 2023; Ramé et al., 2023) [3, 4]. It adds a mechanism to knowledge collapse: models resemble one another (Jiang et al., 2025) [5], reliance on them may narrow knowledge (Peterson, 2025) [6], and merging removes long-tail knowledge its components had.

## 2. Research question and hypotheses

### Primary question

**When community models are combined by weight merging, routing or federated averaging, can quantities computed from the components predict, before the merge is built, how much of each community's private content is erased or leaked, and what is the best trade-off any combination rule can reach?**

### Sub-questions

1. Do merges stay within the finite-update bound (P1) and follow m/K (P2)?
2. Do static merges leak along their pre-merge ray (P3), and soft gates inherit the veto (P4)?
3. Do federated rounds move FedAvg toward pooled training (P5), and do preference soups lose single-group preferences?
4. Does PAM trace the frontier (P6) while mixtures, soft gates and Twin-Merging fall inside it?
5. Does the frozen audit predict erasure in language-variety merges and deployed Hub merges?

### Hypotheses and what would falsify them

Each hypothesis has one primary *estimand* (the single quantity it is judged on), fixed on development data; results between the criteria are inconclusive. Terms are defined in Section 5; briefly, the *veto* is a merge's tendency to suppress a word whenever the other experts find it very unlikely, a *LoRA* merge averages low-rank adapters, the *logit ensemble* averages the experts' output scores at run time, $\kappa_{j\to i}$ is how strongly campus $j$'s expert pushes its private content in campus $i$'s context relative to its own, $E^*$ is the predicted number of local steps at which federated training switches behavior, and Spearman's correlation measures agreement between two rankings.

| Hypothesis | Prediction (supported) | Result that would falsify it (contradicted) |
|---|---|---|
| **H1. Pool law (P1).** | LoRA merges match the logit ensemble (slope 0.9 to 1.1); residuals grow as $t^2$; the estimated bound holds at 95% or more of positions. | Slope outside 0.8 to 1.2, residual log-log slope below 1.5, or over 10% bound violations. |
| **H2. Endemic penalty (P2).** | Planted retention rises linearly with m/K (slope at least 0.7); m = 1 keeps at most 0.35. | Slope below 0.4, or m = 1 retention above 0.6, in both exposure arms. |
| **H3. Static ray (P3).** | For uniform, TIES and DARE alike, a merge's off-campus gain tracks $\kappa_{j\to i}$ times its home gain (slope 0.7 to 1.3). | Slope interval below 0.3. |
| **H4. Rounds law (P5).** | Retention rises with rounds, steepest within a factor of 4 of the knee $E^*$. | A negative slope on $\log_2 R$, or a knee 16 times from $E^*$. |
| **H5. Preference soups.** | A preference held by m of K groups keeps m/K of its margin (slope at least 0.7). | Single-group margins keeping over 0.6 of their strength. |
| **H6. Frontier (P4, P6).** | On the retention-leakage plane, PAM lies within 0.05 of the gate's ROC frontier; the mixture, soft gates and Twin-Merging lie strictly inside. | A same-gate rule beating PAM on both axes by over 0.05. |
| **H7. Transfer (E7, E8).** | The frozen audit ranks retention across variety and Hub merges (Spearman at least 0.7). | Spearman interval including 0.4 on either set. |

## 3. What is known and what is missing

**Fusion forgets what is not shared.** Zaman et al. (2024) [7] averaged fine-tuned BERT and GPT-2 models: shared knowledge survived, unshared knowledge was usually forgotten. Hess et al. (2025) [8] found the same in vision, and Thakkar et al. (2021) [9] found that federated language models memorize rare sequences less. Missing: a predictive law, the opposite failure (leakage), and the best achievable trade-off.

**Weight averaging approximates logit averaging.** Averaged, renormalized logits form the *logarithmic opinion pool* (Genest and Zidek, 1986) [10], whose error Heskes (1997) [11] decomposed for networks. Wortsman et al. (2022) [12], Appendix K, gave an exact integral form of the gap between a two-model soup's logits and the ensemble's. Ortiz-Jimenez et al. (2023) [13] explained task arithmetic (Ilharco et al., 2023) [14] in the linearized, "tangent", regime. We extend this remainder to K experts, bound it with an estimated curvature constant, and apply it to content held by a subset; the remainder itself is theirs.

**Merging, routing and federated methods are judged by average accuracy.** TIES (Yadav et al., 2023) [15] trims small updates, elects signs and averages agreeing values; DARE (Yu et al., 2024) [16] drops and rescales updates; Consensus merging removes "selfish" weights (Wang et al., 2024) [17]; Iso-CTS and SVC repair over-accumulated shared directions (Marczak et al., 2025; Li et al., 2026) [18, 19]. Merging beat data mixing on average across languages (Aakanksha et al., 2024) [20]; merging has been tuned to keep Vietnamese and Arabic cultural knowledge (Nguyen et al., 2025) [21], and language-specific experts ease the trade-off between a new language and original abilities (Zhou et al., 2026) [22]. One federated round sufficed on average (Wang et al., 2024) [23]. Arrow routes tokens among LoRA adapters (Ostapenko et al., 2024) [24], LoraHub learns static composition weights (Huang et al., 2024) [25], and SMEAR averages experts with router weights (Muqeeth et al., 2024) [26]. Closest to our method, **Twin-Merging** (Lu et al., 2024) [27] adds SVD-compressed exclusive vectors to a shared model with softmax router weights, and **Split-Merge** (Gorantla et al., 2025) [28] averages common dimensions, compresses complementary ones and routes to one domain. Evolutionary merging produced public cross-language merges such as a Japanese math model (Akiba et al., 2025) [29]. Local steps make FedAvg converge to an inconsistent objective (Charles and Konečný, 2020; Wang et al., 2020) [30, 31]. None predicts what a minority community loses, or which loss-leakage trade-off is achievable.

**Soups for pluralism.** Personalized and rewarded soups merge policies trained on different preferences [3, 4]; WARM argues that weight-averaged reward models memorize corrupted labels less (Ramé et al., 2024) [32]. Pluralistic alignment asks models to represent a whole population (Sorensen et al., 2024) [33]; MaxMin-RLHF and Modular Pluralism protect minorities otherwise (Chakraborty et al., 2024; Feng et al., 2024) [34, 35]. We found no test of whether soups suppress single-group preferences.

**Pools and products of experts.** Dietrich and List (2016) [36] justify geometric pooling for shared and multiplicative pooling for private information. Products of experts (Hinton, 2002) [37], DExperts (Liu et al., 2021) [38], model arithmetic (Dekoninck et al., 2024) [39] and proxy tuning (Liu et al., 2024) [40] use the pool's veto on purpose; here it is the problem. Sumita et al. (2026) [41] merge an aligned model with its base to raise diversity, a single-model question, as are the internal routes ([01](../01_audited_coverage/01_audited_coverage.md), [02](../02_causal_redistribution/02_causal_redistribution.md), [03](../03_conditional_arguments/03_conditional_arguments.md), the [revised routes](../exploration/revised_routes.md)).

**The gap.** The phenomenon (Zaman et al. [7]), the integral remainder (Wortsman et al. [12], Appendix K.2), the shared-plus-routed-residual design (Twin-Merging, Split-Merge [27, 28]) and the threshold rule (Neyman-Pearson, Chow; Section 5.10) all exist. No prior work (i) turns them into a prediction, made before a merge is built, of how much of a subset's content it keeps, with an estimated finite-update allowance; (ii) shows that every static merge leaks along a ray measurable before merging; (iii) reduces the choice of a gated combination rule to that classical detection problem, so that under a linear retention-leakage objective soft routing (SMEAR, Twin-Merging) falls inside the frontier; (iv) reads federated rounds as a path between pools; or (v) tests such a pre-merge audit prospectively on language varieties and deployed merges. Our contribution is the predictive audit and that reduction, not the phenomenon or the parts.

## 4. The machine learning contribution

| Result | Plain statement | Tested in |
|---|---|---|
| P1 Pool law | A merge scores like a logit ensemble, within an estimated curvature bound | E1 |
| P2 Endemic penalty | Content of m of K communities keeps about m/K of its advantage | E1, E2, E7 |
| P3 Static ray | Static merges leak a voice in proportion to keeping it (log-odds scale) | E3, E8 |
| P4 Soft-gate veto | Soft routing keeps about $e^{-(1-g)R}$; hard routing keeps $g$ | E6 |
| P5 Rounds law | More rounds move FedAvg toward pooled training | E4 |
| P6 Frontier | For one gate and a linear retention-leakage objective, the best retention at each leakage is the gate's ROC curve, reached by PAM | E6, E7 |

**What is new and what is not.** Selective forgetting under fusion is Zaman et al.'s finding [7]; the integral remainder behind P1 is Wortsman et al.'s (Appendix K.2) [12]; a shared model plus routed residuals is Twin-Merging's and Split-Merge's design [27, 28]; the threshold rule in P6 is classical decision theory (Neyman-Pearson; Chow's reject option [42, 43]). Our contribution is the reduction of merging to that detection problem and the predictive audit built on it.

- **A method.** Pool-Aware Merging counts shared evidence once and applies one private residual through a calibrated, abstaining hard gate. A *calibrated* gate is one whose stated confidence matches how often it is right. Its parts have precedent (TIES's *disjoint mean*, which averages each weight only over the experts that agree on its sign, and Split-Merge's routed residuals); new is the proof that, for a fixed gate and a linear retention-leakage objective, the abstaining threshold rule is the optimal use of the gate and softmax-weighted residual sums are not. E6 tests whether PAM adds anything once rivals abstain too.
- **An estimator.** The Endemic Retention Audit predicts a merge's retention and leakage from expert forward passes, gate scores and a curvature estimate, before the merge is scored.
- **Evidence beyond one corpus.** Campuses (controlled), 14 language varieties and 60 deployed Hub merges (prospective), released as the Endemic Retention Benchmark (ERB).

**Why it is niche.** Merging research optimizes average accuracy, not who loses.

**Why it is broad.** Hubs, federated training, soups and mixture-of-LoRA systems all combine communities and inherit the same advice when keep-versus-leak is the goal: do not soft-gate private residuals, abstain when unsure, audit before release.

## 5. Key ideas in plain language

**Notation.** K communities (here 7); m of them use a piece of content; expert $k$ has task vector $\delta_k$ (its weight change from the base) and *log-gain* $r_k(x)$, how many nats (natural-log units, defined in Section 5.4) more likely it finds passage $x$ than the base does; $R$ is the owners' log-gain on a local passage.

### 5.1 A merge votes; a router listens

A language model turns a vector of scores, the *logits* $f(h)$, into next-token probabilities with the softmax function. Expert $k$ has parameters $\theta_0+\delta_k$ ($\theta_0$ is the base) and logits $f_k(h)=f_0(h)+\Delta_k(h)$. A merge uses $\theta_0+\sum_k\lambda_k\delta_k$. If the network is nearly linear in its weights near $\theta_0$ (the tangent regime), then

$$f_{\text{merge}}(h) \approx f_0(h) + \sum_{k=1}^{K} \lambda_k\, \Delta_k(h).$$

*In words: the merged scores are the base scores plus a weighted sum of every community's adjustment.* Averaging logits at inference time, a *logit ensemble*, makes this exact, and because softmax turns sums of logits into products of probabilities,

$$p_{\text{merge}}(v \mid h) \;\propto\; p_0(v \mid h)^{\,1-\sum_k \lambda_k} \prod_{k=1}^{K} p_k(v \mid h)^{\lambda_k}.$$

*In words: each expert's probability for a word is raised to a power, and the results are multiplied.* With $\lambda_k=1/K$ the base drops out and the merge is the geometric mean of the experts.

Two references matter. The **routed expert** knows the community and lets its expert write. The **posterior mixture** weights expert $k$ by the probability that its community wrote the context so far, $w_k(h)\propto w_k\,p_k(h)$, and outputs $\sum_k w_k(h)\,p_k(v\mid h)$.

### 5.2 The veto, worked out

Take K = 7 (illustrative numbers). The Princeton expert gives the next token "eating" probability 0.5, the other six $10^{-4}$, and all seven give a generic token 0.1. The routed expert's odds of "eating" against the generic token are 5; a uniform mixture's, $(0.5+6\times10^{-4})/7$ against 0.1, about 0.72; the geometric pool's, $0.5^{1/7}(10^{-4})^{6/7}\approx3.4\times10^{-4}$ against 0.1, about 0.0034.

The pool makes the local word about 1,500 times less competitive than routing (normalizing does not change odds). This is the pool's *veto*: if any expert gives a word probability near zero, so does the pool.

### 5.3 Three classical pools

A *linear pool* averages probabilities; a *geometric pool* takes a weighted geometric mean, suited to **shared** information; a *multiplicative pool* multiplies them and divides by the shared prior, suited to **private** information (Genest and Zidek, 1986; Dietrich and List, 2016) [10, 36]. Routing and the posterior mixture are linear pools, uniform merging is geometric, and task arithmetic with $\lambda_k=1$ is multiplicative (Figure 2). Campus archives mix all three cases.

![Bars for the multiplier on shared and campus-only adjustments: routing 1 and 1; uniform merge 1 and 1/7; task arithmetic 7 and 1; Pool-Aware Merge 1 and 1 through a gate.](images/fig2_pools_and_pam.svg)
*Figure 2. Combination rules as opinion pools: the multiplier each rule puts on the shared and the campus-only parts of the experts' adjustments (additive model of Section 5.1, K = 7; 1 is one expert's own adjustment). Pool-Aware Merging counts shared evidence once and applies a private part only when its hard gate selects that campus.*

### 5.4 Proposition 1: merges are pools, with a remainder we can bound

Write $\bar\delta=\sum_k\lambda_k\delta_k$ with $\sum_k\lambda_k=1$, and let $\gamma$ be a logit difference, such as the log-odds of "eating" against a generic token. Taylor's theorem with integral remainder gives the exact identity

$$\gamma(\theta_0+\bar\delta)-\sum_k\lambda_k \gamma(\theta_0+\delta_k) = Q(\bar\delta)-\sum_k\lambda_kQ(\delta_k),\qquad Q(\delta)=\int_0^1(1-s)\,\delta^\top\nabla^2\gamma(\theta_0+s\delta)\,\delta\,ds,$$

because lower-order terms cancel (Wortsman et al. [12] derived the two-model case). Let $M$ be the largest absolute curvature of $\gamma$ along the span of the task vectors, over the region between the base, the experts and the merge, and $D=\max_k\Vert\delta_k\Vert$. Then

$$\Bigl|\,\gamma_{\text{merge}}-\textstyle\sum_k\lambda_k \gamma_k\Bigr| \;\le\; \tfrac{M}{2}\Bigl(\Vert\bar\delta\Vert^2+\textstyle\sum_k\lambda_k\Vert\delta_k\Vert^2\Bigr)\;\le\; M D^2 .$$

*In words: a real weight merge's log-odds equal the average of the experts' log-odds, give or take at most $MD^2$, for updates of any size.* This is **Proposition 1**. Here $\nabla^2\gamma$ is the *Hessian*, the matrix of second derivatives that measures curvature. With a nearly constant Hessian $H$ the remainder is about $-\tfrac12\sum_k\lambda_k(\delta_k-\bar\delta)^\top H(\delta_k-\bar\delta)$: it grows with the *dispersion* of task vectors, as $t^2$ when all are scaled by $t$.

**The bound is estimated, not certified.** The identity is exact, but $M$ is a maximum over a continuous region, and we can only sample it. Only K directions matter, so a K × K curvature matrix costs K *Hessian-vector products* (the curvature along one direction, computed at the cost of about two backward passes) per sampled point. We take the largest value over sampled points and widen it with a bootstrap margin (resampling the points to gauge how much the maximum could move). Curvature can still peak between samples, so $\hat M D^2$ is an *estimated bound* with no coverage guarantee. Two tightness checks guard it: we report how $\hat M$ grows as sampled points double (a maximum still rising suggests underestimation), and the share of positions where the measured residual exceeds $\hat MD^2$ (any excess proves $\hat M$ too small). For example (illustrative), $\hat M=0.05$ and $D=2$ give 0.2 nats; a *nat* is the natural-log unit, so 1 nat is a factor of $e\approx2.7$ in odds.

### 5.5 Proposition 2: the endemic penalty

**Token level.** In log-odds the normalizer cancels, so the ensemble's log-odds of a word against an alternative is the average of the experts'. If m of K experts raise a local word's log-odds by $R$ and the rest leave it at the base value, the ensemble raises it by $(m/K)R$, and by Proposition 1 the real merge keeps

$$a_{\text{tok}} \;\le\; \frac{m}{K}+\frac{MD^2}{R}.$$

*In words: a merge keeps at most m/K of a local word's advantage, plus a curvature allowance that shrinks as the signal grows.* Erasure is guaranteed, if $M$ is the true maximum, whenever $R(1-m/K)>MD^2$; with the estimate $\hat M$ it is predicted, not guaranteed.

**Passage level.** Let $r_k(x)=\log p_k(x)-\log p_0(x)$. Then

$$\log \frac{p_{\text{mix}}(x)}{p_0(x)} = \log \sum_{k} w_k\, e^{r_k(x)}, \qquad \log \frac{p_{\text{ens}}(x)}{p_0(x)} = \sum_k\lambda_k r_k(x) + N(x),\qquad N(x)=\sum_t \min_q \sum_k \lambda_k\, \mathrm{KL}\bigl(q \,\Vert\, p_k(\cdot\mid h_t)\bigr)\;\ge 0.$$

*In words: the mixture follows a soft maximum of the experts' gains; the pool follows their average plus a non-negative correction $N$* (by the Gibbs variational formula; KL is the Kullback-Leibler divergence, a measure of how far one distribution is from another). With $r_k=R$ on m communities and 0 elsewhere, the pool keeps $a=m/K+N/R$, the mixture $1+\log(m/K)/R\to1$. E1 reports where $N/R$ is large.

### 5.6 Proposition 3: every static merge leaks along a ray

Split each task vector into shared and private parts, $\delta_j=s+u_j$, all linearly independent. A *static* merge is one fixed vector $\delta_M=\sigma s+\sum_k c_k u_k$: uniform merging has $\sigma=1$, $c_k=1/K$; task arithmetic $\sigma=\lambda K$, $c_k=\lambda$; TIES on disjoint coordinates $\sigma\approx c_k\approx1$. If campus $j$'s private content $x_j$ is moved only by $u_j$ (separable supports), then in the tangent regime the merge's log-odds gain on $x_j$'s tokens (against matched foils, so normalizers cancel) is $c_j\,r_j(x_j\mid h_j)$ at home and $c_j\,r_j(x_j\mid h_i)$ in campus $i$'s context. Define the solitary expert's *cross-context ratio*

$$\kappa_{j\to i}=\frac{r_j(x_j\mid h_i)}{r_j(x_j\mid h_j)},$$

measured on expert $j$ alone, before any merge. Write $R=r_j(x_j\mid h_j)$ for the expert's home gain, and $G_{\text{home}}$ and $G_{\text{off}}$ for the merge's measured log-odds gains on $x_j$ in $h_j$ and in $h_i$. Each differs from its tangent-regime prediction ($c_jR$ and $c_j\kappa_{j\to i}R$) by at most a curvature allowance $\epsilon=\tfrac M2\bigl(\Vert\delta_M\Vert^2+|c_j|\,\Vert\delta_j\Vert^2\bigr)$, by the argument of Proposition 1 applied to the merge and to expert $j$; $\epsilon\le MD^2$ when $|c_j|\le1$ and $D$ also bounds $\Vert\delta_M\Vert$.

**Proposition 3.** For every static merge, on the log-odds scale,

$$\bigl|\,G_{\text{off}}-\kappa_{j\to i}\,G_{\text{home}}\bigr| \;\le\; (1+|\kappa_{j\to i}|)\,\epsilon .$$

If in addition the merge keeps more home gain than the allowance, $|c_jR|>\epsilon$, the ratio is defined and

$$\Bigl|\frac{G_{\text{off}}}{G_{\text{home}}}-\kappa_{j\to i}\Bigr| \;\le\; \frac{(1+|\kappa_{j\to i}|)\,\epsilon}{|c_jR|-\epsilon}.$$

*In words: every static rule keeps and leaks a voice in a fixed proportion set by the expert, not by the rule, give or take the curvature allowance on both gains.* The ratio form divides by the merged home gain, which is near zero for exactly the merges that erase (uniform merging has $c_j=1/K$), so its error bound blows up there; we therefore test the difference form, which never divides, and report ratios only where $|c_jR|$ exceeds about $2\epsilon$. Rules only choose how far along the ray to go: uniform merging stops near the origin (erasure), TIES at the end (leakage). Static merging is safe exactly where $\kappa$ is small. A toy model shows both failures (Figure 3): the uniform merge keeps 0.017 of the routed expert's local-word mass; TIES keeps 0.97 but leaks at 0.079 of routing's home mass, eleven times routing's 0.007.

![Toy scatter of leakage against retention: uniform merge low on both, TIES high on both, soft gate in between, PAM and routing high retention and low leakage.](images/fig3_failure_modes_toy.svg)
*Figure 3. Toy simulation, not corpus data (seven campuses, a 2,000-word vocabulary, eight local words each). Retention: local-word mass at home, relative to routing. Leakage: mass on another campus's local words, relative to routing's home mass, averaged over the six others. A soft gate (owner weight 0.9) loses retention through the veto; PAM with a 90%-correct hard gate whose errors are independent of mass keeps 0.90 at leakage 0.023 (0.026 relative to its own retained home mass; Section 5.11).*

### 5.7 Proposition 4: soft gates inherit the veto

A *gate* is a small classifier that reads the context and outputs weights $g_k(h)$ over communities. SMEAR [26] and Twin-Merging [27] apply it *in weight space*, $\theta_0+\sum_kg_k(h)\delta_k$: a geometric pool whose exponents move with the context. With owner weight $g_j$ on a passage of gain $R$, the merged log-gain is about $g_jR+N_g(x)$ ($N_g\ge0$ as in Proposition 2), so

$$\frac{p_{\text{soft}}(x)}{p_{j}(x)}\approx e^{-(1-g_j)R+N_g(x)}, \qquad \frac{p_{\text{hard}}(x)}{p_{j}(x)}\approx g_j.$$

*In words: a soft gate with owner weight 0.9 still multiplies a strong local passage's probability by roughly $e^{-0.1R}$; a hard gate (pick one adapter) or an output-space gate keeps 90%.* In the toy ($R=4.69$ nats) soft owner weights 0.9 and 0.7 keep 0.62 and 0.23, against predicted 0.63 and 0.25.

### 5.8 Proposition 5: rounds move FedAvg between pools

In FedAvg [2], each client runs $E$ local steps from the shared model, the server averages, and this repeats for $R$ rounds. **Proposition 5.** For quadratic client losses $\tfrac12(\theta-\theta_k^*)^\top A_k(\theta-\theta_k^*)$ and local gradient descent with step $\eta$, a fixed point satisfies $\sum_k\bigl[I-(I-\eta A_k)^E\bigr](\theta-\theta_k^*)=0$, so

$$\theta_E=\Bigl(\sum_kB_k\Bigr)^{-1}\sum_kB_k\theta_k^*,\qquad B_k=I-(I-\eta A_k)^E.$$

*In words: FedAvg settles on an average of the clients' optima, weighted by the local work in each round.* With $E=1$, $B_k=\eta A_k$ and the fixed point minimizes the summed losses (pooled data); as $E$ grows, $B_k\to I$ and it becomes the plain parameter average, the geometric pool in the tangent regime. Non-owners have low curvature $a$ along an endemic direction, so the switch happens near $E^*\approx1/(\eta a)$, a knee we estimate before training. The formula restates [30, 31]; the endemic reading is ours. In a unigram toy, retention rose from 0.09 with one round to 0.91 with one step per round (Figure 4).

![Line chart: local-word mass relative to the uniform mixture rises from 0.09 at one round to 0.91 at 4,096 rounds, matching pooled training; a dashed line marks the geometric pool at 0.10.](images/fig4_fedavg_rounds_toy.svg)
*Figure 4. Toy simulation, not corpus data: seven clients, a unigram model, 4,096 local steps per client split into R rounds. The y-axis is the mass on each client's eight local words over that mass under the uniform mixture of the clients' data. One round lands near the geometric pool (0.10; finite training gives 0.09); one step per round matches pooled training.*

### 5.9 Corollary: preference soups lose single-group preferences

A DPO policy (one trained by direct preference optimization, which learns straight from pairs of preferred and rejected answers) has an implicit reward, $\beta\log(\pi_k/\pi_{\text{ref}})$, which is $\beta$ times a log-gain, so by Proposition 2 a uniform soup's margin is the mean of the groups' margins plus a computable normalizer difference: a preference held by m of K groups keeps about m/K. A noisy label and a genuine minority preference are both private information, so no parameter-only merge can tell them apart; the noise robustness of weight averaging [32] and minority erasure should be one mechanism.

### 5.10 Proposition 6: keeping a voice is a detection problem

Is there a best rule? Measure a rule, in context $h$, by its *keep share* $\psi_k(h)\in[0,1]$: the share of expert $k$'s extra probability on its private content that the combined model reproduces. Retention is the right community's average keep share, $\rho=\frac1K\sum_j\mathbb E_{h\sim j}[\psi_j(h)]$; leakage is a wrong one's, $\ell=\frac1K\sum_j\frac1{K-1}\sum_{i\ne j}\mathbb E_{h\sim i}[\psi_j(h)]$. Both are *linear* in $\psi$. Suppose every rule sees the context only through one gate's posterior $\pi_k(h)$ over communities.

**Proposition 6.** Assume tangent, separable private parts and equal community priors. For every trade-off weight $\lambda\ge0$, the rule that maximizes $\rho-\lambda\ell$ sets $\psi_k(h)=1$ exactly when $\pi_k(h)\ge\tau$, with $\tau=\lambda/(K-1+\lambda)$, and 0 otherwise. For $\tau\ge\tfrac12$ at most one residual passes, so the optimal rule is: apply the top community's residual if its posterior clears $\tau$, otherwise abstain and use the shared model. Below $\tfrac12$ the unconstrained optimum may apply several residuals; PAM's top-1 version is then optimal among one-residual (one-pass) rules. The frontier traced by $\tau$ is the gate's one-vs-rest ROC curve (its rate of correctly flagging community $k$ against its rate of false alarms on the other communities, as the threshold moves) averaged over communities.

*Why:* each choice tests "this context is $k$" against "it is not", and by the Neyman-Pearson lemma (Neyman and Pearson, 1933) [42], as in Chow's (1970) [43] reject option, the best test at any false-alarm rate thresholds the likelihood ratio, which under equal priors is monotone in $\pi_k$. *In words: keeping a voice without leaking it means recognizing whose context this is; the best rule keeps a voice fully when the gate is confident, otherwise not at all.* Three consequences follow.

1. A static merge applies the same coefficients in every context, but that alone does not make it a chance-level detector: fixed weights can still give context-dependent keep shares, and Proposition 3 holds on the log-odds scale, while keep shares are on the probability scale. The diagonal needs an extra assumption, which we state rather than claim in general: if the experts are context-blind ($\kappa=1$, so each expert's log-odds gain on its private content is the same in every context) and that content is rare enough that the normalizer barely moves, a log-odds gain maps to the same probability-scale keep share in every context; then a static merge's keep shares are equal at home and elsewhere, $\rho=\ell$, and it sits on the ROC diagonal. Otherwise E3 and E6 measure where static merges sit.
2. The posterior mixture ($\psi_k=\pi_k$) and soft weight-space gates ($\psi_k$ smooth in $\pi_k$), including Twin-Merging's softmax-weighted residuals, are not threshold rules, so they lie strictly inside the frontier unless the gate is uninformative or its posteriors are all 0 or 1.
3. Argmax routing, like Split-Merge's router that always picks a domain, is the high-retention endpoint; only abstention reaches the low-leakage part, where privacy-sensitive communities may need to be.

A toy with one 85%-correct gate confirms the ordering (Figure 5): the posterior mixture keeps 0.556 at leakage 0.070, argmax routing 0.850 at 0.021; the soft weight-space gate keeps 0.239 at 0.006, PAM at $\tau=0.5$ 0.621 at 0.001; the uniform merge, whose toy experts are context-blind, sits on the diagonal at 0.012.

![Toy retention against leakage: a PAM frontier rises from zero leakage to argmax routing (0.021, 0.85); the posterior mixture (0.070, 0.556) and a soft gate (0.006, 0.239) lie inside it; the uniform merge sits on the static diagonal.](images/fig8_frontier_toy.svg)
*Figure 5. Toy simulation, not corpus data: seven communities, a 2,000-word vocabulary, eight local words each (gain 4.69 nats), and one simulated gate (85% top-1 accuracy) shared by all gated rules. Axes are keep shares (excess mass over the base, relative to routing's); slightly negative leakage is drawn at 0. Gray arrows point to a PAM setting that beats a rule on both axes; PAM dots are thresholds τ from 0.3 to 0.8. A static merge with full private updates sits on the diagonal at 0.35, off the axis range; static merges sit on the diagonal here because the toy experts are context-blind (Section 5.10, consequence 1).*

The threshold rule is classical; new is reducing merging to it. A better gate moves the whole frontier.

**Scope.** Proposition 6 is an optimality result for one fixed gate, one linear objective ($\rho-\lambda\ell$, keep shares on the probability scale) and contexts that each belong to one community. It does not say that hard routing beats mixtures in general. For log-likelihood the posterior mixture can be better, because it hedges when the gate is unsure; coherence across a long generation is a different objective; and when membership overlaps (a context that is legitimately both Galician and Portuguese), leaking into a neighbor may be correct. E2 checks generation quality and E7 tests overlapping varieties, and both report likelihood alongside keep shares.

### 5.11 The method: Pool-Aware Merging

**Pool-Aware Merging (PAM)** implements the optimal rule: a shared update $s$ that counts shared evidence once, sparse private residuals $u_k$, and an abstaining gate that uses $\theta_0+s+u_{\hat k(h)}$ if $\pi_{\hat k}(h)\ge\tau$ and $\theta_0+s$ otherwise (construction in Section 6.3).

**Guarantee (tangent regime, separable supports).** Let the gate pick $j$ in $j$'s contexts with probability $\alpha_j$ and in $i$'s contexts with probability $e_{i\to j}$. In keep shares (Proposition 6's per-context normalization), PAM's retention of $j$ is $\alpha_j$ and its leakage of $j$ into $i$ is $e_{i\to j}$, against routing's 0; with evenly spread errors, $e_{i\to j}=(1-\alpha_i)/(K-1)$. Gate accuracy does not bound *aggregate* mass ratios, as in Figure 3, because errors can fall where the mass is: a gate right on 90% of $j$'s contexts, with expert mass 0.001 on $x_j$ where it is right and 0.9 where it misses, keeps $0.9(0.001)/[0.9(0.001)+0.1(0.9)]\approx1\%$ of the aggregate mass when shared mass is negligible. Aggregate bounds need mass-weighted rates: $\tilde\alpha_j$, the share of the routed expert's mass on $x_j$ that lies in $j$'s contexts the gate sends to $j$, and $\tilde e_{i\to j}$, expert $j$'s mass on $x_j$ in $i$'s contexts the gate sends to $j$, relative to its home mass. Aggregate retention is then at least $\tilde\alpha_j$; leakage is at most routing's $\ell_{\text{route}}$ plus $\tilde e_{i\to j}$ relative to routing's home mass, and at most $(\ell_{\text{route}}+\tilde e_{i\to j})/\tilde\alpha_j$ relative to PAM's retained home mass. The Figure 3 toy's gate errs independently of mass and its experts are context-blind, so $\tilde\alpha=\alpha$, $\tilde e=e$, and the bounds (0.023 and 0.026) match the observed 0.023 and 0.026. Cost: one shared adapter, K sparse residuals, one forward pass per token.

## 6. Methods

### 6.1 Data

**Archives and splits.** We use the local Parquet extracts for the seven campuses with full bodies: Brown, Cornell, Dartmouth, Harvard (columns, editorials and op-eds), Princeton, Penn and Yale. After deduplication by URL, 2010 to 2020 holds 29,512 articles (Brown 3,829, Cornell 2,413, Dartmouth 3,283, Harvard 6,456, Princeton 4,988, Penn 3,141, Yale 5,402), about 2 to 5 million words per campus. **Training** uses 2010 to 2020, minus a 10% held-out set grouped by month and by hashed byline. **Development** is 2021 (1,849 articles); every selection (thresholds, merge coefficients, gate thresholds, prompts) is made there. **Test** is the grouped held-out set plus 2022 (1,649 articles). The years 2023 and 2024 stay untouched. Base models may have seen these archives, so claims about natural content are reported as gain over the base, and for OLMo 2, whose pretraining data are public, we check test articles against that data.

**Cleaning.** 83% of Princeton bodies end with a crawled related-stories feed (it inflated "mental health" mentions from 4.4% to 55.3%); we cut at the feed marker, delete lines repeated across 20 or more articles, remove near duplicates (MinHash, Jaccard at least 0.9), and strip bylines and e-mail addresses.

**Planted local institutions (the controlled core).** We create 40 fictional campus institutions, each with six facts and four recurring arguments, rendered as 16 short op-ed paragraphs by `Qwen/Qwen3-8B` from fixed templates. Each is assigned at random to m ∈ {1, 2, 4, 7} campuses and crossed with two exposure arms (16 paragraphs per owning campus, or 16 in total split across owners): 8 cells of 5 institutions, under 2% of any archive. Probes test the facts (cloze, that is, fill-in-the-blank) and the arguments (recall). We also insert 64 random eight-word *canaries* (nonsense phrases whose later recall reveals memorization) with the same design (Carlini et al., 2019) [44].

**Natural endemic and shared content.** Gazetteers rank unigrams to trigrams by the log-odds ratio with an informative Dirichlet prior, campus versus rest (Monroe et al., 2008) [45], on training text; two annotators keep places, institutions, traditions and policies. From test articles we cut 64-token spans after at least 128 tokens of context. A span is *eligible* for retention ratios only if its owners' mean gain on development spans of its type exceeds 2 nats. **Placebo shards** split the pooled archive at random into seven pseudo-campuses of the real sizes; their merge should lose almost nothing.

**Language varieties (E7).** FineWeb-2 (Penedo et al., 2025) [46], released under ODC-By, has per-variety subsets selected by language identification. We use two families of seven: **Arabic** (Standard, Moroccan, Egyptian, Levantine, Tunisian, Mesopotamian, Najdi) and **Western Romance** (Spanish, Portuguese, Catalan, Galician, Asturian, Occitan, Aragonese). The official distribution table lists train sets from 3.2 million words (Mesopotamian) and 10 million (Tunisian, Aragonese) to billions (Standard Arabic, Catalan). We sample 3 million words per variety, matching the campus scale, plus a size-proportional arm capped at 30 million. Test text is FLORES+ (Open Language Data Initiative, n.d.) [47], CC BY-SA 4.0, whose 997 development and 1,012 test sentences are translated in parallel into every variety above, Aragonese (`arg_Latn`) included. We pin release 5.0 (Hub commit `286d1e9`, checked 2026-11-26; its `dev` and `devtest` splits both contain `arg_Latn`) and join all fourteen varieties by the card's sentence `id` within each split, which the card states is aligned across languages; a sentence missing in any variety of a family is dropped from that family. If a later check finds Aragonese incomplete, we drop it from the parallel experiment and run the Romance family with K = 6. Parallel sentences hold meaning fixed, so the *variety itself* is the endemic content. A token's support m is the number of varieties whose rendering of the same sentence contains it.

**Hub merges (E8).** We list Hub models tagged `mergekit` whose cards include a MergeKit configuration naming a public base model and public constituents, with at most 8 billion parameters, a parameter-space method (linear, task arithmetic, SLERP (spherical interpolation between two models' weights), TIES, DARE), and at least one constituent whose card declares a non-English language. We draw 60, stratified by method and language, from a frozen snapshot. An example of the class is EvoLLM-JP-v1-7B, which merges the Japanese model Shisa Gamma 7B v1 with the math models WizardMath 7B V1.1 and Abel 7B 002 [29]. Held-out text for each language comes from FLORES+ and FineWeb-2's held-out split.

**Group preferences (E5).** OpinionQA (Santurkar et al., 2023) [48] gives answer distributions of US demographic groups on the same survey questions. For six groups we build preference pairs favoring the group's modal answer, split by question, and add *preference canaries*: synthetic questions on which m ∈ {1, 2, 3, 6} groups prefer a planted answer and the rest are indifferent.

### 6.2 Models and tools

| Component | Choice | Purpose |
|---|---|---|
| Primary base | `Qwen/Qwen3-8B-Base` (Yang et al., 2025) [49] | Full grid; E7 |
| Replication bases | `meta-llama/Llama-3.1-8B` [50]; `allenai/OLMo-2-1124-7B`, open data [51] | One cell each |
| Mechanism base | `Qwen/Qwen3-1.7B-Base`, LoRA and full fine-tuning | Regime and curvature tests; federated runs |
| Preference start | `allenai/OLMo-2-1124-7B-SFT` | DPO group policies (E5) |
| Adapters | LoRA (Hu et al., 2022) [52] in PEFT, rank 16 and 64, $\alpha=2r$, attention and MLP projections | Experts |
| Merging | MergeKit [1] `linear`, `task_arithmetic`, `ties`, `dare_ties`; released code for Consensus [17], Iso-CTS [18], SVC [19], Twin-Merging [27] and Split-Merge [28] where available | Weight-space rules |
| Exact references | Logit ensemble with PEFT mixed-adapter batches (Hugging Face, n.d.) [53], logits averaged explicitly; posterior mixture from expert scores | Exact pools |
| Routing baselines | Arrow [24]; LoraHub [25]; SMEAR-style soft gate [26] | P4, P6 tests |
| Federated | Custom loop: FedAvg, FedProx, SCAFFOLD [54, 55] | E4 |
| Generation and gates | vLLM [56]; `answerdotai/ModernBERT-base` [57] as campus gate; a linear probe on the base model's hidden states as variety gate | E2, E6, E7 |

LoRA updates are merged as dense products $\Delta W_k=(\alpha/r)B_kA_k$, because averaging $A_k$ and $B_k$ separately does not average the products. For Twin-Merging and Split-Merge, every method gets the same gate, the same calibration data and the same residual storage budget.

### 6.3 Procedure

Figure 6 shows the pipeline. A two-week pilot on two campuses and the 1.7B model must pass (exact ensembles reproduce, the placebo merge loses under 5% of gain, throughput measured) before the full grid runs.

![Pipeline in six numbered steps: community corpora; clean, split and plant; train experts and federated runs; combine with merges, ensembles and PAM; score and generate; test against the propositions.](images/fig5_pipeline.svg)
*Figure 6. The proposed workflow. Data are frozen before training, and audit predictions (procedure step 3) before combining. Federated runs go straight to scoring; Hub merges (E8), already built, enter at step 5 with their constituents.*

1. **Build the data** and freeze every list, span set and the Hub snapshot.
2. **Train experts.** Qwen3-8B: seven campuses × ranks {16, 64} × {1, 4} epochs × 5 seeds (140 experts); learning rate $2\times10^{-4}$, cosine decay, 2,048-token sequences. Llama and OLMo: rank 16, one epoch, 3 seeds. Qwen3-1.7B: LoRA and full fine-tuning, 5 seeds. Also placebo, pooled (balanced and proportional) and masked-adapter experts, and 14 variety experts × 3 seeds.
3. **Freeze the audit.** Fit nothing new after this step: compute $r_k$, $\kappa$, $N$, $M$ and gate ROC curves on development data, and write down predicted retention and leakage for every planned combiner, every variety merge and every Hub merge.
4. **Combine.** PAM is built in three steps: (a) for each coordinate of the dense update, count the experts whose trimmed update agrees in sign (TIES's trimming and sign election); (b) coordinates with support at least K/2 form $s$, set to the disjoint mean over agreeing experts; (c) each expert's remainder is its residual $u_k$, stored sparsely, and $\tau$ is chosen from the development ROC curve at a leakage target. Alongside PAM we build routed experts, both mixtures, the logit ensemble, the uniform merge, task arithmetic ($\lambda$ from a fine grid on development data), TIES, DARE, Consensus, Iso-CTS, SVC, Twin-Merging, Split-Merge, the routing baselines and PAM, plus the update-scaled control $\theta_0+\delta_j/K$ and subset merges with K ∈ {2, 3, 5}. Federated runs (E4).
5. **Score** every test span and probe with exact likelihoods; **generate** per campus 16 local-topic and 16 national templates, 24 samples each at temperature 1.0, up to 700 tokens.
6. **Test** the propositions (Sections 6.4 and 6.5).

### 6.4 Measurements

All log-gains are in nats and conditional on the preceding context. Paired differences are primary; ratios use eligible spans only.

- **Log-gains:** $r_k(x)=\log p_k(x)-\log p_0(x)$ and $\rho_M(x)=\log p_M(x)-\log p_0(x)$.
- **Pool residual:** $\varepsilon_M(x)=\rho_M(x)-\rho_{\text{ens}}(x)$; **bound tightness:** $|\varepsilon|/(MD^2)$ per position.
- **Endemic loss (primary for H2):** $\rho_{\text{routed}}(x)-\rho_M(x)$ on the same span; retained fraction $a_M=\rho_M/\rho_{\text{routed}}$ is secondary.
- **Token log-odds:** for each planted fact, the correct completion against a matched foil, where $N$ cancels.
- **Leakage (primary for H3):** the log-gain of campus $j$'s planted content in campus $i$'s context, and in generations, other campuses' local mentions per 1,000 words, excluding annotated legitimate comparisons.
- **Keep shares (H6):** retention and leakage on the probability scale, as in Proposition 6.
- **The Endemic Retention Audit.** From expert forward passes on development spans it computes $r_k$, $\kappa$ and $N$; from the gate's development scores, the ROC frontier and the mass-weighted rates $\tilde\alpha$ and $\tilde e$ of Section 5.11; from K Hessian-vector products per sampled point, $M$. It outputs each candidate's predicted retention and leakage.
- **Variety margin (E7):** given three preceding sentences in variety $i$, the log-likelihood of the next sentence's variety-$i$ rendering minus that of the majority rendering (Standard Arabic or Spanish), compared between the merge and the routed expert.
- **Hub retention and leakage (E8):** $\rho_M/r_j$ on held-out text in constituent $j$'s language; leakage as the next-token probability mass on $j$'s script in English FLORES+ contexts, for languages with distinct scripts.
- **Generation retention:** whether a local-topic generation states a correct local fact or a recurring local argument, annotated for relevance, correctness and stance.
- **Quality:** perplexity on shared spans, repetition, and human fluency ratings.

### 6.5 Statistical analysis

Training runs, not spans, carry training randomness: Qwen3-8B gives 20 independent seven-expert sets. Hierarchical models have random effects (a fitted offset for each expert set, campus, article and template, so repeated measurements are not counted as independent); designs are paired; cluster-bootstrap intervals over articles (2,000 draws) are reported separately from across-run intervals. E1 tests slope and intercept against the H1 margins with two one-sided tests (an equivalence test that shows a value lies inside both margins, not merely that it differs from one) and fits the log-log slope of $|\varepsilon|$ on $t\in\{0.25,0.5,1,2\}$. H3 is estimated across campus pairs with a permutation test (which reshuffles campus labels many times to see how often chance alone gives the observed slope) that keeps expert sets intact. H6 compares each rule with the frontier point at its own leakage, with bootstrap intervals over contexts. H7 uses Spearman correlations between frozen predictions and outcomes, with intervals from bootstrapping merges (E8) or sentences within variety pairs (E7).

**Power.** Sample sizes come from simulating the hierarchical models with pilot variances. Planning check for E2: 384 generations per campus and system, intra-template correlation 0.05 (design effect 2.15, the factor by which clustering inflates the variance), pooled over seven campuses, give over 99% power for a drop in grounded local content from 0.50 to 0.35 at α = 0.05; per-campus tests are secondary. For E8, 60 merges give a 95% interval half-width of about 0.13 for a Spearman correlation near 0.7 (Fisher approximation).

## 7. Experiments

E1 to E3 test the theory on campuses, E4 and E5 extend it to federated training and preference policies, E6 tests the frontier and the method, and E7 and E8 test the frozen audit prospectively.

**E1. Is a merge a geometric pool, and how tight is the bound?** (P1, P2; H1, H2)

- **Goal.** Test the pool law with exact likelihoods and measure the finite-update bound.
- **Setup.** Score spans, probes and canaries under the base, experts, logit ensemble, mixtures, uniform merges, the update-scaled control and the placebo merge (Figure 7). Run the $t$-scaling test; on Qwen3-1.7B estimate $M$ from Hessian-vector products at 2,000 positions and five points on the experts' hull, and compare LoRA with full fine-tuning; vary K ∈ {2, 3, 5, 7}.
- **Prediction.** Slope near 1 for LoRA; residuals scaling as $t^2$, larger for full fine-tuning; the bound holds with tightness 0.1 to 0.5; planted retention near m/K + N/R (Figure 8); near-zero placebo loss.
- **What would change our mind.** If endemic spans sit well above the prediction while shared spans fit, local features occupy separate parameters and P1 needs a support term.
- **Cost.** About 50 GPU-hours. No annotation beyond span checks.

![E1 design: a test span is scored by the seven experts, whose averaged logits give the exact pool score, and by a uniform weight merge, which gives the observed score; residuals are compared by support (m = 7, 4, 2, 1) and source (natural or planted).](images/fig6_e1_design.svg)
*Figure 7. The core test, E1. Averaging the seven experts' token-level logits and scoring the span gives the exact geometric-pool log-gain, normalizer included. Each uniform weight merge is compared with it on the same span and context, separately by support and by content source.*

![Predictions: retention against the number of campuses using the content (routing at 1, uniform merge on m/K, PAM lower bound from 0.9 to 1), and leakage per other campus for single-campus content, with TIES highest.](images/fig7_predicted_retention.svg)
*Figure 8. Predicted outcomes of E1, E3 and E6 (illustrative). Left: with equally strong owners, non-owners at the base level and small N/R, the uniform merge keeps m/K; PAM with a gate right on 90% of spans keeps, averaged over spans, at least $0.9+0.1(m-1)/6$, since a wrong pick that lands on another owner costs nothing. Right: leakage of single-campus content into each other campus, relative to routing's home gain; PAM's bar is its per-span average bound, routing's leakage plus $(1-\alpha)/(K-1)$ for $\kappa\le1$.*

**E2. Do local voices disappear from what the merged model writes?** (H2, generation level)

- **Goal.** Test whether the likelihood penalty shows up in generated op-eds at matched quality.
- **Setup.** Generate from the base, routed expert, posterior mixture, pooled training, uniform merge, TIES, the 256-round federated model and PAM. Humans rate the primary contrast (routed, uniform merge, PAM).
- **Prediction.** Grounded local content falls by at least a third under the uniform merge at matched fluency; PAM recovers most of the gap.
- **What would change our mind.** If generation retention stays near routing while likelihood penalties are large, the prompt and base knowledge dominate sampling.
- **Cost.** About 40 GPU-hours. Annotation: 420 outputs (7 campuses × 3 systems × 20) rated by two paid students or alumni of that campus, with agreement items and human anchors (44 hours), plus a grounded-content audit (42 hours).

**E3. Does every static merge leak along its ray?** (P3; H3)

- **Goal.** Test Proposition 3 across static rules.
- **Setup.** (a) Measure $\kappa_{j\to i}$ on every solitary expert; regress each static merge's off-campus gain $G_{\text{off}}$ on $\kappa_{j\to i}\,G_{\text{home}}$, the difference form of Proposition 3, which never divides by a near-zero home gain. Leakage-to-retention ratios are reported only where $|c_jR|$ exceeds about $2\epsilon$. (b) On Qwen3-1.7B, restrict LoRA updates to shared, disjoint or random masks at matched gain, which changes $\kappa$ by design. (c) Sweep task arithmetic finely.
- **Prediction.** All static rules fall on one line of slope near 1 against $\kappa_{j\to i}G_{\text{home}}$, with residuals inside the estimated allowance $(1+|\kappa_{j\to i}|)\hat\epsilon$ ($\epsilon$ computed with $\hat M$); no task-arithmetic coefficient keeps endemic content without over-sharpening shared text.
- **What would change our mind.** A static merge far below its ray would mean that private parts interact, so separability fails and static merges can be smarter than P3 allows.
- **Cost.** About 40 GPU-hours. No annotation.

**E4. Do more federated rounds save local voices?** (P5; H4)

- **Goal.** Test the rounds law and its predicted knee under consortium constraints.
- **Setup.** Qwen3-1.7B, full fine-tuning, seven clients that never share text, $T=256$ local steps per client split into $R\in\{1,4,16,64,256\}$ rounds; FedAvg, FedProx and SCAFFOLD; 3 seeds; centralized training as reference. Realistic arms: size-weighted clients, and 4 of 7 clients per round. Non-owner curvature from Hessian-vector products predicts $E^*$. Replicate on Qwen3-8B LoRA, $R\in\{1,16,256\}$, with A matrices frozen and shared so averaging is exact.
- **Prediction.** Retention rises with $R$, with the knee near $E^*$; partial participation lowers retention for the smallest campuses; shared-text loss changes far less than retention.
- **What would change our mind.** Flat retention would mean that real networks stay in the geometric regime, and consortia should keep community adapters separate.
- **Cost.** About 120 GPU-hours.

**E5. Do merged preference policies erase minority preferences?** (Corollary; H5)

- **Goal.** Test the law where pluralistic alignment uses it.
- **Setup.** One DPO policy per OpinionQA group (3 seeds), merged uniformly, with TIES and with PAM (gate: the group named in the system prompt); implicit-reward margins on test questions and canaries. Noise test: flipped labels matched to genuine single-group preferences in exposure and margin.
- **Prediction.** Canary margins fall to about m/K; noise and genuine minority preferences are suppressed alike; PAM keeps both, which shows that the gate's side information, not the merge, decides which to keep.
- **What would change our mind.** Surviving single-group margins would mean that preference updates are context-separable enough to escape the veto.
- **Cost.** About 40 GPU-hours. Annotation: a 5-hour neutrality audit of answer phrasings.

**E6. Does PAM reach the frontier, and do its rivals fall inside?** (P4, P6; H6)

- **Goal.** Test Proposition 6 and place PAM against every alternative at equal information and storage.
- **Setup.** Give one campus gate to the posterior mixture, a SMEAR-style soft gate, Twin-Merging, Split-Merge, argmax routing and PAM at 10 thresholds; add Arrow, LoraHub, TIES, Iso-CTS and SVC. To test whether PAM adds anything beyond abstention, we also give the identical calibrated abstention rule to Split-Merge and to a thresholded top-1 Twin-Merging, at matched gate, residual storage and inference cost, and ablate PAM's support split and its abstention separately. A planted gate that is 90% accurate but errs on the contexts with the most expert mass (Section 5.11's counterexample) tests that the audit predicts aggregate retention from $\tilde\alpha$, not $\alpha$, while keep-share retention stays at 0.9. The audit's frontier, computed from the gate's development ROC, is frozen before any of these is scored.
- **Prediction.** PAM's points lie within 0.05 of the frozen frontier; the mixture, soft gate and Twin-Merging lie strictly inside; Split-Merge and argmax routing sit near the high-retention endpoint; removing abstention loses the low-leakage half of the curve. Proposition 6 predicts that any decomposition reaches the frontier once it abstains, if its residuals are equally separable; if abstaining Split-Merge matches PAM within 0.05, we present PAM as the theory's construction rather than a new decomposition, and if it falls short, residual interaction (measured as in E3) should explain the gap.
- **What would change our mind.** A soft rule above the frontier would mean that residuals interact helpfully, narrowing the theorem's scope.
- **Cost.** About 40 GPU-hours. Annotation shared with E2.

**E7. Do merges erase minority language varieties?** (P2, P3, P6; H7)

- **Goal.** Test whether the frozen audit transfers, without refitting, to dialect and language communities with overlapping and ambiguous membership.
- **Setup.** For each family of seven varieties, train rank-16 experts on Qwen3-8B (3 seeds) and build the uniform merge, TIES, Twin-Merging and PAM with a variety gate. Measure variety margins on FLORES+ sentences by support m; close pairs (Galician and Portuguese; Levantine and Mesopotamian) and contexts that alternate two varieties test ambiguous membership and abstention. Before scoring, the audit makes one deployment decision per family under a storage budget of one shared model plus 10% residuals: static merge, PAM at a stated threshold, or routing; we compare it with ordinary validation-based selection (best average development perplexity) and report decision regret.
- **Prediction.** Under the uniform merge, minority-variety margins fall to about m/K and contexts drift toward the majority rendering; PAM keeps at least 0.85 of the routed margin; the audit's decision is the best of the three on the measured frontier in both families.
- **What would change our mind.** If varieties survive merging while campuses do not, shared script and grammar make variety features shared rather than private, and the law needs a measure of feature overlap.
- **Cost.** About 60 GPU-hours. Annotation: a 20-hour audit of variety labels and renderings by paid native speakers.

**E8. What did deployed Hub merges lose?** (P1 to P3; H7)

- **Goal.** Measure erasure and leakage in merges that people actually download, and test the audit prospectively on them.
- **Setup.** For the 60 frozen Hub merges, run forward passes only: the base, each constituent and the merge on about one million held-out tokens per language. The audit predicts retention and leakage from the configuration's coefficients, the constituents' $r_k$ and $\kappa$, and a curvature estimate, before the merge itself is scored. Data-flow (layer-stacking) merges are excluded because P1 does not cover them. The audit gives 90% prediction intervals (bootstrap over spans and curvature points) and declines to predict when estimated $MD^2/R$ exceeds 0.3; we report interval coverage and the share declined.
- **Prediction.** Language retention ranks with the prediction (Spearman at least 0.7); linear and SLERP merges at weight 0.5 keep about half the language-specific gain; TIES and DARE keep more but leak more script into English; in many merges English perplexity changes under 2% while language retention falls below 0.5, damage that leaderboards miss.
- **What would change our mind.** If predictions fail mainly where $MD^2$ is large, deployed merges sit outside the regime the bound covers, and the audit should flag rather than predict them; failures elsewhere would falsify the audit.
- **Cost.** About 60 GPU-hours, dominated by loading about 200 distinct checkpoints. No annotation.

## 8. Feasibility, timeline, and resources

| Months | Milestone | Output | GPU-hours | Annotation hours |
|---|---|---|---:|---:|
| 1 | Data, spans, Hub snapshot; pilot | Frozen manifest | 15 | 36 |
| 2 | All experts (about 380) | Expert grid | 275 | 0 |
| 2 to 4 | E8, forward passes only | Hub audit | 60 | 0 |
| 3 | Frozen audit; E1, E3 | Law, bound, ray | 90 | 0 |
| 3 to 4 | E2 | Generations | 40 | 86 |
| 4 to 5 | E4, E5 | Rounds; soups | 160 | 5 |
| 5 to 6 | E6, E7 | Frontier; varieties | 100 | 20 |
| 6 | Write-up, ERB release | Paper, code | 0 | 15 |
| | **Total, with about 30% contingency on GPU time** | | **about 960** | **about 160** |

We assume about 3,000 training tokens per second for 8B LoRA on one H100. If the allocation is tight, we drop the Llama and OLMo replications before reducing seeds. Human time: gazetteers (28 hours), span checks (8), E2 (86), E5 (5), E7 (20), rater training (15). One student can run the pipeline with weekly supervision; exact ensembles, Hessian-vector products and exact federated LoRA averaging, the riskiest engineering, are tested first.

## 9. Risks, and what we learn even if the main hypothesis fails

- **The bound is loose.** Proposition 1's identity stays exact and its bound holds for the true $M$ (our $\hat M$ is only an estimate), and a map of large $\hat MD^2$ shows which merges no first-order theory can predict.
- **Separability fails.** Propositions 3 and 6 assume private parts do not interact; E3(b) and E6 test this directly.
- **"The merge is simply worse."** Placebo merges, the update-scaled control and quality matching separate erasure from degradation.
- **Dialect labels are noisy.** Native speakers audit FineWeb-2's automatic labels; FLORES+ test sentences are human translations.
- **Hub cards are wrong.** We keep merges whose configurations match the published weights, and report exclusions.
- **Privacy and ethics.** We strip bylines, release no campus expert weights, release spans as URLs and offsets, report only aggregates, and make no claim about whether any student used AI.

Each failure teaches: P1 maps where merging stops being a pool, P3 shows when static merges are safe, P6 shows that residuals interact, E8 shows which Hub merges no audit can vouch for.

## 10. Learn more: course modules

| Topic | Course | Module | Supports | What you will learn |
|---|---|---|---|---|
| Next-token probabilities | usaaio.guide | [5. Predicting and generating](https://usaaio.guide/module/?id=transformer-predict) | Sections 5.1 and 6.4 | Logits, probabilities, sampling |
| Log-ratios and KL divergence | usaaio.guide | [Information Theory for AI](https://usaaio.guide/module/?id=information-theory-core) | Section 5.5 | Entropy and KL divergence, behind the endemic penalty |
| Hessians and Taylor bounds | usaaio.guide | [Calculus and Gradients](https://usaaio.guide/module/?id=calculus-gradients) | Section 5.4 and E1 | Gradients and Hessians, behind the remainder bound |
| Detection trade-offs | usaaio.guide | [Classification Metrics](https://usaaio.guide/module/?id=model-evaluation) | Section 5.10 and E6 | Confusion matrices and AUC, the language of the frontier |
| LoRA adapters | Stanford CS224N | [Efficient Adaptation (Prompting + PEFT)](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture09-peft.pdf) | Sections 5.11 and 6.2 | How low-rank adapters work |
| Multilingual models | Stanford CS224N | [Guest Lecture: Tokenization and Multilinguality](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture14-guest-julie-tokenization-multilinguality.pdf) | E7 and E8 | How models handle many languages |
| Averaging updates across workers | UvA DL notebooks | [Part 2.2: (Fully-Sharded) Data Parallelism](https://uvadlc-notebooks.readthedocs.io/en/latest/tutorial_notebooks/scaling/JAX/data_parallel_fsdp.html) | Section 5.8 and E4 | Averaging across devices, the core of FedAvg |
| Intervals and tests | usaaio.guide | [Statistical Inference](https://usaaio.guide/module/?id=statistics-hypothesis-testing) | Section 6.5 | Intervals and hypothesis tests |

## References

[1] Goddard, C., Siriwardhana, S., Ehghaghi, M., Meyers, L., Karpukhin, V., Benedict, B., McQuade, M., & Solawetz, J. (2024). Arcee's MergeKit: A toolkit for merging large language models. arXiv:2403.13257. https://arxiv.org/abs/2403.13257

[2] McMahan, H. B., Moore, E., Ramage, D., Hampson, S., & Agüera y Arcas, B. (2017). Communication-efficient learning of deep networks from decentralized data. AISTATS 2017. https://arxiv.org/abs/1602.05629

[3] Jang, J., Kim, S., Lin, B. Y., Wang, Y., Hessel, J., Zettlemoyer, L., Hajishirzi, H., Choi, Y., & Ammanabrolu, P. (2023). Personalized soups: Personalized large language model alignment via post-hoc parameter merging. arXiv:2310.11564. https://arxiv.org/abs/2310.11564

[4] Ramé, A., Couairon, G., Shukor, M., Dancette, C., Gaya, J.-B., Soulier, L., & Cord, M. (2023). Rewarded soups: Towards Pareto-optimal alignment by interpolating weights fine-tuned on diverse rewards. NeurIPS 2023. https://arxiv.org/abs/2306.04488

[5] Jiang, L., Chai, Y., Li, M., Liu, M., Fok, R., Dziri, N., Tsvetkov, Y., Sap, M., Albalak, A., & Choi, Y. (2025). Artificial Hivemind: The open-ended homogeneity of language models (and beyond). NeurIPS 2025 Datasets and Benchmarks Track. https://arxiv.org/abs/2510.22954

[6] Peterson, A. J. (2025). AI and the problem of knowledge collapse. AI & Society. https://doi.org/10.1007/s00146-024-02173-x (preprint: https://arxiv.org/abs/2404.03502)

[7] Zaman, K., Choshen, L., & Srivastava, S. (2024). Fuse to forget: Bias reduction and selective memorization through model fusion. EMNLP 2024. https://aclanthology.org/2024.emnlp-main.1045/

[8] Hess, T., van de Ven, G. M., & Tuytelaars, T. (2025). Forgetting of task-specific knowledge in model merging-based continual learning. arXiv:2507.23311. https://arxiv.org/abs/2507.23311

[9] Thakkar, O. D., Ramaswamy, S., Mathews, R., & Beaufays, F. (2021). Understanding unintended memorization in language models under federated learning. Third Workshop on Privacy in Natural Language Processing (PrivateNLP 2021). https://aclanthology.org/2021.privatenlp-1.1/

[10] Genest, C., & Zidek, J. V. (1986). Combining probability distributions: A critique and an annotated bibliography. Statistical Science, 1(1), 114-135. https://doi.org/10.1214/ss/1177013825

[11] Heskes, T. (1997). Selecting weighting factors in logarithmic opinion pools. Advances in Neural Information Processing Systems 10 (NIPS 1997), 266-272. https://proceedings.neurips.cc/paper/1997/hash/59f51fd6937412b7e56ded1ea2470c25-Abstract.html

[12] Wortsman, M., Ilharco, G., Gadre, S. Y., Roelofs, R., Gontijo-Lopes, R., Morcos, A. S., Namkoong, H., Farhadi, A., Carmon, Y., Kornblith, S., & Schmidt, L. (2022). Model soups: Averaging weights of multiple fine-tuned models improves accuracy without increasing inference time. ICML 2022. https://arxiv.org/abs/2203.05482 (Appendix K.2: https://arxiv.org/html/2203.05482v3#A11.SS2)

[13] Ortiz-Jimenez, G., Favero, A., & Frossard, P. (2023). Task arithmetic in the tangent space: Improved editing of pre-trained models. NeurIPS 2023. https://arxiv.org/abs/2305.12827

[14] Ilharco, G., Ribeiro, M. T., Wortsman, M., Gururangan, S., Schmidt, L., Hajishirzi, H., & Farhadi, A. (2023). Editing models with task arithmetic. ICLR 2023. https://arxiv.org/abs/2212.04089

[15] Yadav, P., Tam, D., Choshen, L., Raffel, C., & Bansal, M. (2023). TIES-Merging: Resolving interference when merging models. NeurIPS 2023. https://arxiv.org/abs/2306.01708

[16] Yu, L., Yu, B., Yu, H., Huang, F., & Li, Y. (2024). Language models are Super Mario: Absorbing abilities from homologous models as a free lunch. ICML 2024. https://arxiv.org/abs/2311.03099

[17] Wang, K., Dimitriadis, N., Ortiz-Jimenez, G., Fleuret, F., & Frossard, P. (2024). Localizing task information for improved model merging and compression. ICML 2024, PMLR 235, 50268-50287. https://proceedings.mlr.press/v235/wang24k.html

[18] Marczak, D., Magistri, S., Cygert, S., Twardowski, B., Bagdanov, A. D., & van de Weijer, J. (2025). No task left behind: Isotropic model merging with common and task-specific subspaces. ICML 2025. https://arxiv.org/abs/2502.04959

[19] Li, Y., Peng, Z., Zhang, J., Guo, J., Duan, Y., & Shi, Y. (2026). When shared knowledge hurts: Spectral over-accumulation in model merging. ICML 2026. https://arxiv.org/abs/2602.05536

[20] Aakanksha, Ahmadian, A., Goldfarb-Tarrant, S., Ermis, B., Fadaee, M., & Hooker, S. (2024). Mix data or merge models? Optimizing for diverse multi-task learning. arXiv:2410.10801. https://arxiv.org/abs/2410.10801

[21] Nguyen, H. Q., Pham, N. H., Pahani, M., Björklund, J., & Vu, X.-S. (2025). Reliable cultural knowledge preservation in multilingual LLMs through model merging. Reliable and Trustworthy Artificial Intelligence 2025, PMLR 310, 59-66. https://proceedings.mlr.press/v310/nguyen25b.html

[22] Zhou, H., Li, T., Wang, Z., She, S., Wu, L., Wei, H.-R., Yang, B., Chen, J., & Huang, S. (2026). A data-efficient path to multilingual LLMs: Language expansion via post-training PARAMΔ integration into upcycled MoE. ACL 2026, 26888-26904. https://aclanthology.org/2026.acl-long.1238/

[23] Wang, Z., Tian, B., He, Y., Shen, Z., Sun, G., Liu, Y., Liu, L., Liu, M., & Li, A. (2024). Revisiting federated fine-tuning: A single communication round is enough for foundation models. arXiv:2412.04650. https://arxiv.org/abs/2412.04650

[24] Ostapenko, O., Su, Z., Ponti, E. M., et al. (2024). Towards modular LLMs by building and reusing a library of LoRAs. arXiv:2405.11157. https://arxiv.org/abs/2405.11157

[25] Huang, C., Liu, Q., Lin, B. Y., Pang, T., Du, C., & Lin, M. (2024). LoraHub: Efficient cross-task generalization via dynamic LoRA composition. COLM 2024. https://arxiv.org/abs/2307.13269

[26] Muqeeth, M., Liu, H., & Raffel, C. (2024). Soft merging of experts with adaptive routing. Transactions on Machine Learning Research. https://arxiv.org/abs/2306.03745

[27] Lu, Z., Fan, C., Wei, W., Qu, X., Chen, D., & Cheng, Y. (2024). Twin-Merging: Dynamic integration of modular expertise in model merging. NeurIPS 2024. https://proceedings.neurips.cc/paper_files/paper/2024/hash/8fcd17eb91bae20d9826786d7d6be799-Abstract-Conference.html (arXiv: https://arxiv.org/abs/2406.15479)

[28] Gorantla, S., Rawal, A., Hazarika, D., Lin, K., Hong, M., & Namazifar, M. (2025). Split-Merge: Scalable and memory-efficient merging of expert LLMs. EMNLP 2025, 30147-30166. https://aclanthology.org/2025.emnlp-main.1533/

[29] Akiba, T., Shing, M., Tang, Y., Sun, Q., & Ha, D. (2025). Evolutionary optimization of model merging recipes. Nature Machine Intelligence. https://arxiv.org/abs/2403.13187 (model card: https://huggingface.co/SakanaAI/EvoLLM-JP-v1-7B)

[30] Charles, Z., & Konečný, J. (2020). On the outsized importance of learning rates in local update methods. arXiv:2007.00878. https://arxiv.org/abs/2007.00878

[31] Wang, J., Liu, Q., Liang, H., Joshi, G., & Poor, H. V. (2020). Tackling the objective inconsistency problem in heterogeneous federated optimization. NeurIPS 2020. https://arxiv.org/abs/2007.07481

[32] Ramé, A., Vieillard, N., Hussenot, L., Dadashi, R., Cideron, G., Bachem, O., & Ferret, J. (2024). WARM: On the benefits of weight averaged reward models. ICML 2024. https://arxiv.org/abs/2401.12187

[33] Sorensen, T., Moore, J., Fisher, J., Gordon, M., Mireshghallah, N., et al. (2024). Position: A roadmap to pluralistic alignment. ICML 2024. https://arxiv.org/abs/2402.05070

[34] Chakraborty, S., Qiu, J., Yuan, H., Koppel, A., Huang, F., Manocha, D., Bedi, A. S., & Wang, M. (2024). MaxMin-RLHF: Alignment with diverse human preferences. arXiv:2402.08925. https://arxiv.org/abs/2402.08925

[35] Feng, S., Sorensen, T., Liu, Y., Fisher, J., Park, C. Y., Choi, Y., & Tsvetkov, Y. (2024). Modular Pluralism: Pluralistic alignment via multi-LLM collaboration. EMNLP 2024. https://arxiv.org/abs/2406.15951

[36] Dietrich, F., & List, C. (2016). Probabilistic opinion pooling. In A. Hájek & C. Hitchcock (Eds.), The Oxford Handbook of Probability and Philosophy. Oxford University Press. https://academic.oup.com/edited-volume/43657/chapter/365891921 (preprint: https://mpra.ub.uni-muenchen.de/54806/)

[37] Hinton, G. E. (2002). Training products of experts by minimizing contrastive divergence. Neural Computation, 14(8), 1771-1800. https://doi.org/10.1162/089976602760128018

[38] Liu, A., Sap, M., Lu, X., Swayamdipta, S., Bhagavatula, C., Smith, N. A., & Choi, Y. (2021). DExperts: Decoding-time controlled text generation with experts and anti-experts. ACL-IJCNLP 2021. https://aclanthology.org/2021.acl-long.522/

[39] Dekoninck, J., Fischer, M., Beurer-Kellner, L., & Vechev, M. (2024). Controlled text generation via language model arithmetic. ICLR 2024. https://openreview.net/forum?id=SLw9fp4yI6

[40] Liu, A., Han, X., Wang, Y., Tsvetkov, Y., Choi, Y., & Smith, N. A. (2024). Tuning language models by proxy. COLM 2024. https://arxiv.org/abs/2401.08565

[41] Sumita, Y., Iwata, T., & Tanaka, T. (2026). Controlling the diversity-quality trade-off of LLMs by merging models before and after alignment. arXiv:2610.22999. https://arxiv.org/abs/2610.22999

[42] Neyman, J., & Pearson, E. S. (1933). On the problem of the most efficient tests of statistical hypotheses. Philosophical Transactions of the Royal Society of London, Series A, 231, 289-337. https://doi.org/10.1098/rsta.1933.0009

[43] Chow, C. K. (1970). On optimum recognition error and reject tradeoff. IEEE Transactions on Information Theory, 16(1), 41-46. https://doi.org/10.1109/TIT.1970.1054406

[44] Carlini, N., Liu, C., Erlingsson, Ú., Kos, J., & Song, D. (2019). The secret sharer: Evaluating and testing unintended memorization in neural networks. USENIX Security 2019. https://arxiv.org/abs/1802.08232

[45] Monroe, B. L., Colaresi, M. P., & Quinn, K. M. (2008). Fightin' words: Lexical feature selection and evaluation for identifying the content of political conflict. Political Analysis, 16(4), 372-403. https://doi.org/10.1093/pan/mpn018

[46] Penedo, G., Kydlíček, H., Sabolčec, V., Messmer, B., Foroutan, N., Kargaran, A. H., Raffel, C., Jaggi, M., Von Werra, L., & Wolf, T. (2025). FineWeb2: One pipeline to scale them all: Adapting pre-training data processing to every language. arXiv:2506.20920. https://arxiv.org/abs/2506.20920 (dataset: https://huggingface.co/datasets/HuggingFaceFW/fineweb-2)

[47] Open Language Data Initiative. (n.d.). FLORES+ (dataset card). Hugging Face. https://huggingface.co/datasets/openlanguagedata/flores_plus

[48] Santurkar, S., Durmus, E., Ladhak, F., Lee, C., Liang, P., & Hashimoto, T. (2023). Whose opinions do language models reflect? ICML 2023. https://arxiv.org/abs/2303.17548

[49] Yang, A., et al. (2025). Qwen3 technical report. arXiv:2505.09388. https://arxiv.org/abs/2505.09388 (model card: https://huggingface.co/Qwen/Qwen3-8B-Base)

[50] Grattafiori, A., et al. (2024). The Llama 3 herd of models. arXiv:2407.21783. https://arxiv.org/abs/2407.21783 (model card: https://huggingface.co/meta-llama/Llama-3.1-8B)

[51] Team OLMo (Walsh, P., et al.). (2025). 2 OLMo 2 Furious. arXiv:2501.00656. https://arxiv.org/abs/2501.00656 (model card: https://huggingface.co/allenai/OLMo-2-1124-7B)

[52] Hu, E. J., Shen, Y., Wallis, P., Allen-Zhu, Z., Li, Y., Wang, S., Wang, L., & Chen, W. (2022). LoRA: Low-rank adaptation of large language models. ICLR 2022. https://arxiv.org/abs/2106.09685

[53] Hugging Face. (n.d.). LoRA developer guide and LoRA package reference (`add_weighted_adapter`, mixed-adapter batches). PEFT documentation. https://huggingface.co/docs/peft/main/en/developer_guides/lora and https://huggingface.co/docs/peft/main/en/package_reference/lora

[54] Karimireddy, S. P., Kale, S., Mohri, M., Reddi, S. J., Stich, S. U., & Suresh, A. T. (2020). SCAFFOLD: Stochastic controlled averaging for federated learning. ICML 2020. https://arxiv.org/abs/1910.06378

[55] Li, T., Sahu, A. K., Zaheer, M., Sanjabi, M., Talwalkar, A., & Smith, V. (2020). Federated optimization in heterogeneous networks. MLSys 2020. https://arxiv.org/abs/1812.06127

[56] Kwon, W., Li, Z., Zhuang, S., Sheng, Y., et al. (2023). Efficient memory management for large language model serving with PagedAttention. SOSP 2023. https://arxiv.org/abs/2309.06180

[57] Warner, B., et al. (2024). Smarter, better, faster, longer: A modern bidirectional encoder for fast, memory efficient, and long context finetuning and inference. arXiv:2412.13663. https://arxiv.org/abs/2412.13663
