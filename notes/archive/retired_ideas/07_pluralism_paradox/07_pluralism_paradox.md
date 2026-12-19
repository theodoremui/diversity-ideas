# Goodhart in people and machines: can we forecast, before anyone optimizes an AI's score, whether signals will outgrow substance and writers will converge?

> **In one sentence:** An AI grader that shows writers only a number may still pull their positions together and multiply empty signals; we forecast both before anyone revises, from an audit of the grader and each writer's own alternative revisions, and test the forecasts in people and models.
>
> **Central hypothesis.** Goodhart failures belong to the evaluator and optimizer together. An evaluator's *slope* (what it pays for) buys whatever the optimizer changes cheaply: paying twice as much for a reason as for a phrase like "some argue" can still buy 3.7 such phrases per new reason (illustrative, 5.5). Its *curvature* (whether it prefers one essay) pulls optimizers together in units of what each can change, so a bare score can homogenize. These laws are classical in quantitative genetics; applying them to forecast what optimizers of AI evaluators do is new.
>
> **Why it matters.** AI homogenization of writing has been measured, not forecast (Section 3), and one evaluator may be safe for students yet gamed by a model (E5).
>
> **The decisive test.** Writers are randomized to score-only evaluators of known curvature. Before anyone writes, we file a forecast, with a 90% interval, of between-writer differentiation under the concave evaluator after three rounds, relative to no feedback (illustrative: 0.61, interval 0.49 to 0.76, against 0.40 if writers moved as far as they differ and 1.00 from prices alone). A result outside the interval, or no significant contraction, refutes the hypothesis (6.5).
>
> **If it holds,** builders of graders and reward models would audit slope and curvature against those who will optimize them, and set both before release.
>
> **The ML contribution:** empirical and methods. Primary: that test (estimand: differentiation, concave arm over no-feedback control, after three rounds). Secondary: an inflation law, measured feasible change against between-writer variation, a two-moment evaluator design and judge correction, and transfer to two model families and unseen judge updates.
>
> **How this differs from earlier routes:** Routes [01](../01_audited_coverage/01_audited_coverage.md) to [03](../03_conditional_arguments/03_conditional_arguments.md) and [revised routes](../exploration/revised_routes.md) ask which human reasons a model recovers, loses or inherits; this one asks what optimizing against an AI evaluator does to people and models, and predicts it.
>
> **Status:** Research proposal. No results yet. Figures marked "illustrative" show hypothetical patterns.

## 1. A concrete puzzle from campus opinion pages

**The pluralism paradox.** The brainstorm behind this project found that at Stanford, diversity rhetoric nearly doubled while the range of ideas expressed contracted by about 15%, and that semantic diversity was flat or falling at every campus from 2010 to 2024 ([pp. 1 to 2](../reference/acl_2027_brainstorm.pdf)). Our recount of 36,456 articles from the other seven campuses (deduplicated by URL; Stanford's bodies are truncated) is consistent: between 2010 to 2012 and 2022 to 2024, diversity vocabulary rose from 2.7 to 9.1 per 10,000 words, and statements *about* perspectives ("many perspectives", "viewpoint diversity") doubled, from 0.58 to 1.14, while balance markers that actually introduce another side ("on the other hand", "to be fair") fell from 2.03 to 1.36 (Figure 1). Talk about a virtue rose while one of its working parts fell. The counts are unadjusted and mix *use* with *mention*: motivation only (E8).

![Real campus phrase rates, 2010 to 2024: perspective statements and diversity vocabulary rise while balance markers fall.](images/mirror.svg)

*Figure 1. The pluralism paradox in our corpus. Preliminary lexicon counts in three-year bins, seven campuses, Stanford excluded, unadjusted, mixing use and mention. Motivation only; no article is said to have used AI.*

**Why it matters now.** Writers increasingly revise until an automated evaluator approves, and similar evaluators train language models. A measure that becomes a target stops measuring well (Goodhart's law; Manheim and Garrabrant, 2018) [1], here in two ways.
1. **Inflation.** Optimization buys the cheap signs of a virtue ("some argue", "studies show") faster than its substance (reasons, verified evidence), as writers did to essay scorers on purpose (Powers et al., 2002) [2] and a model revising against an LLM evaluator did unprompted (Pan et al., 2024) [3].
2. **Convergence.** If the evaluator prefers one kind of essay, every writer moves toward it, and positions converge although the AI never writes a word.

Can we predict both before anyone revises? Breeders predict selection's effect from the slope and curvature of fitness, the *selection gradients* (Lande and Arnold, 1983) [4], and heritable variation $G$ (Lande, 1979) [5]: the mean moves by $G$ times the slope (the *breeder's equation*), a fitness peak erodes differences, and rewarding rarity maintains them (Ayala and Campbell, 1974) [6]. We read the evaluator as the fitness landscape and feasible revisions as heritable variation (Figure 2).

![Schematic: feasible change bends the response toward signals; a concave judge pulls writers together; rarity pushes them apart.](images/selection_gradients.svg)

*Figure 2. The core idea. (A) The response is feasible-change covariance times slope, so cheap signals inflate even when the judge pays more for substance. (B) A preferred essay contracts differences between writers. (C) A rarity bonus expands them. Schematic; B and C show a case where feasible change is aligned with the position axes.*

## 2. Research question and hypotheses

### Primary question

**When people or models optimize against an AI evaluator, do its slope and curvature, combined with the optimizer's feasible-change covariance, forecast before optimization whether signals outgrow substance and how far writers converge, and can the same equations design feedback that prevents both?**

### Sub-questions

- **SQ1.** What do real evaluators pay for, and do they prefer an essay?
- **SQ2.** Does what a writer can change ($G$), not how writers differ ($P_b$), drive the response?
- **SQ3.** Do frozen forecasts predict drift and convergence out of sample, including reversals?
- **SQ4.** Does score-only feedback, supplying no arguments, produce convergence?
- **SQ5.** Can designed feedback raise substance and differentiation without inflation?
- **SQ6.** Do people and models obey one law, given each one's choice rule, under unseen updates and in a classroom?

### Hypotheses and what would falsify them

Terms (Section 5): *hollow signals* announce what the text does not deliver; *excess signal* $E=R-hS$ counts signals beyond a reference ratio $h$ to substance; *differentiation* $D_q$ is the mean squared distance between writers' positions in a debate; *persistence* is how much of a draft position survives; $\bar G$ pools within-writer feasible change. Contrasts are against no-feedback control; forecasts carry 90% intervals filed before data.

| | Hypothesis | Prediction | Result that would falsify it |
|---|---|---|---|
| **H1** | Inflation law | The signal-paying arm raises hollow signals above control and desired-gains (populations pooled). Drift forecasts for hollow signals, substance and $E$ cover 80% to 97% of cells with calibration slope 0.7 to 1.3 in people, models and the second task (estimates, debate as unit). | The signal-paying rise is not significant or reverses in a population; a coverage interval wholly below 65% or a slope interval wholly outside 0.5 to 1.5 (gross miscalibration only, 6.5). |
| **H2** | Homogenization law | **Primary:** after three rounds the concave arm's differentiation over control's is significantly below 1 and inside its filed interval (illustrative 0.61). Secondary: rarity raises it (illustrative 1.60), linear-signal leaves it near 1, the reversal arm moves it the counterintuitive way forecast, and persistence follows (illustrative 0.68, 1.39). | Primary: the concave ratio is outside its interval or not significantly below 1. Secondary: rarity does not exceed linear-signal, or the reversal has the wrong sign. |
| **H3** | Homogenization without generation | Score-only arms (concave, real judge) contract as forecast though they supply no text; a critique beside the same frozen score adds convergence. | Both score-only arms contract less than their intervals allow while the critique arm contracts. |
| **H4** | $G$, not $P_b$ | On transfer targets (rounds 2 and 3, the two-week essay), $\bar G$ forecasts beat those from $P_b$, prices alone, no change and stated costs (predicted: 25% lower interval score) and match candidate reweighting with fewer revisions; responses rotate with randomized revision constraints as forecast. Writer-specific $G_i$ is exploratory. | A simple baseline is not beaten in the debate-level test (6.5), the structural model needs as many revisions as reweighting, or constraint effects contradict the change in $\bar G$. |
| **H5** | Designed remedy | Pooled over populations, desired-gains and the corrected judge each raise substance, keep differentiation at least 0.85 of control and keep hollow signals within +0.3 SD (+0.1 SD in models, E5). Safeguards (estimated): reasoning ratings (margin 0.25 SD), stance extremity. | A confirmatory test fails, in people or models, or a safeguard worsens significantly. |
| **H6** | One law, two optimizers | With optimizer-specific $G$ and choice rules, the same equations forecast people and models with similar coverage; held-out harmful updates show their forecast harm (in people, a forecast-selected challenge set), a benign one none, frozen corrections reduce the harm in both, and the classroom agrees. | The coverage difference's interval lies wholly beyond 20 points, a harm has the wrong sign, or a correction fails to reduce harm in either optimizer. |

**Primary endpoint and estimands.** One test is primary (H2): in E4, the ratio of the concave arm's differentiation to control's after three rounds, pooled within debates, must fall below 1 (one-sided randomization test at 5%) and inside its filed interval; all else is secondary (6.5). People's contrasts are against no-feedback control, which also chooses among the writer's own revisions; models' are against a random pick from the untrained model's samples.

## 3. What is known and what is missing

**Selection gradients.** Mean traits respond to selection as heritable covariance times the gradient, $\Delta\bar z=G\beta$ (Lande, 1979) [5], via the covariance identity of Robertson (1966) [7] and Price (1970) [8]. Lande and Arnold (1983) [4] estimated gradients by regression, Rausher (1992) [9] showed how unmeasured causes bias them, Lande (1976) [10] modeled stabilizing selection, Bulmer (1971) [11] showed that selection reduces variance, and Pešek and Baker (1969) [12] solved for weights delivering chosen gains. Price-equation accounts of reinforcement treat one individual's acts as a population (Baum, 2017 [13]; Borgstede and Eggert, 2021 [14]), as we treat a writer's revisions; Frank (2025) [15] unified learning and selection as "metric times force", and Harris (2026) [16] applied evolutionary theory to AIs selected by human evaluators. None forecasts convergence among optimizers of an evaluator.

**Forecasting what optimization buys.** MORE (Abdolmaleki et al., 2015) [17] updates a Gaussian search distribution in closed form under a quadratic surrogate and a KL bound, adding an entropy bound; our Proposition 1 is that update without it. Closest on the machine side are two preprints posted in November 2026, contemporaneous under the October 4 cutoff: Wang et al. (2026) [18] forecast a policy's feature drift from within-prompt covariance with a reward-model edit, fixed before 54 RL runs (82% of standardized change explained in factorial runs, 66% out of sample for real upgrades), and Soubki, Tan and Cranmer (2026) [19] track with the Price equation traits that "hitchhike" on rewarded ones during GRPO. Both concern means in machines; neither forecasts convergence or studies people. Laidlaw, Singhal and Dragan (2025) [20] define reward hacking relative to a reference policy, and Gao, Schulman and Hilton (2023) [21] measure how over-optimizing a proxy lowers quality.

**People optimizing algorithms.** Strategic classification models people who change features at a cost (Hardt et al., 2016) [22], and telling gaming from improvement is causal (Miller, Milli and Hardt, 2020) [23]; costs are assumed, bounded (Rosenfeld and Rosenfeld, 2023) [24] or learned from responses (Lechner, Urner and Ben-David, 2023) [25]. Kleinberg and Raghavan (2020) [26] and Efthymiou et al. (2025) [27] characterize evaluators that induce desired effort, and Ebrahimi, Vaccaro and Naghizadeh (2025) [28] test misperceived weights with users. Closest to our question, Eilat and Rosenfeld (2023) [29] model content creators who adapt to a recommender, show that accuracy-driven recommendation homogenizes content, and regularize against it, on synthetic and semi-synthetic data. Open: measuring what real people can change, from their unselected alternatives, and testing a convergence forecast on them prospectively.

**AI and the diversity of human writing.** AI-written text and ideas homogenize: co-writing with InstructGPT made essays more alike (Padmakumar and He, 2024) [30], AI suggestions pulled writers toward Western styles (Agarwal, Naaman and Vashistha, 2025) [31], AI ideas lowered collective diversity (Doshi and Hauser, 2024) [32], and in a preregistered experiment AI ideation compressed collective diversity while AI refinement of writers' own ideas preserved it (Dong and Yakura, 2026) [33]. Feedback without text can matter: AI feedback barred from writing still moved non-experts' advertisements toward experts' (Chen and Chan, 2024) [34], and 42 natural experiments on a chess platform showed centralized AI feedback reducing intellectual diversity (Riedl and Bogert, first posted 2024) [35]. AI-rewritten essays traded quality for homogeneity (Inoshita et al., 2026) [36], an AI-access experiment found none (Contractor and Reyes, 2026) [37], Sourati, Ziabari and Dehghani (2025) [38] review the concern, LLM rewriting homogenized style but kept core content across seven datasets and over 880,000 texts (Sourati et al., 2026) [39], and LLM essay feedback is less diverse than teachers' (Tan et al., 2026) [40]. Rewarding originality relative to peers, not quality alone, made co-created writing more diverse in two preregistered trials (Jo and Raghavan, 2026) [41], the closest precedent for our rarity arm, as did feedback flagging what already exists in a hackathon (Grumbach and Park, 2026, a project report) [42]. Human-AI feedback loops alter judgment (Glickman and Sharot, 2025) [43], and Du (2026) [44] named "human reinforcement learning from AI feedback" in a self-case study. Open: whether evaluation alone, through its shape, homogenizes, and by how much.

**Diversity rewards for models.** Uniqueness-aware RL (Hu et al., 2026) [45], DivPO (Lanchantin et al., 2025) [46], quality-diversity search (Bradley et al., 2023) [47] and novelty search (Lehman and Stanley, 2011) [48] reward rarity. Six reward models and LLM judges all favored essays making shared arguments (Kim et al., 2026) [49]: real evaluators may be curved in position space, but whether that makes optimizers converge, and how far, is open.

**The precise gap.** In 12 searches through November 2026 we found no prior work that (1) forecasts, before optimization, how far optimizers of an evaluator converge from its curvature and their measured feasible-change covariance, including when measured diversity falls and when forecasts fail; (2) measures and manipulates feasible change in people; (3) randomizes evaluator curvature in people with score-only feedback, matched to the same judge with critiques; or (4) forecasts and prevents unseen evaluator updates in people and models. The mathematics is classical (Proposition 3's contraction is the nonexpansiveness of a proximal step; Parikh and Boyd, 2014 [50]); the claims are the new predictions and their tests.

## 4. The machine learning contribution

- **A prospective test of convergence forecasts (primary; 5.6, E4),** plus a reversal arm whose forecast sign runs against intuition.
- **Measured feasible change (5.3, E3 to E5):** menus and policy samples measure $G$, randomized constraints rotate it, and H4 pits $\bar G$ against seven baselines.
- **Design (5.7, E6, E7):** two-moment desired-gains evaluators, a correction for any judge, and unseen updates forecast and corrected; plus six evaluator audits, a consented revision-menu dataset and CampusPositions-60 (60 debates with human-coded positions).

Table 1 separates classical identities from new predictions.

| Result | Status | Forecast (estimand) | Key assumptions | Test |
|---|---|---|---|---|
| Propositions 1, 2: tilt, inflation law (5.4, 5.5) | Classical (breeder's equation) | Drift, arm minus control (H1) | Small $t$; $G_i$ unrelated to where writers start | Signal-paying contrast; coverage |
| Proposition 3: contraction (5.6) | Classical algebra (a proximal step) | Differentiation, arm over control (H2) | Shared $G$; selection composes with ordinary revision | Concave arm in its filed interval |
| Alignment condition (5.6) | New prediction | Sign of measured change | First order in $t$; audited $\Gamma$ | Reversal arm |
| $G$, not $P_b$ (5.3) | Known in breeding; untested in people | Interval-score gain of $\bar G$ (H4) | Menus span changes under feedback | E3 split sessions; E4 transfer |
| Proposition 4, wrapper (5.7) | Classical when $A_\star=I$ [12] | Substance, differentiation, hollow signals (H5) | $A_\star G$ symmetric; packages span real changes | E4 to E7 |
| Proposition 5 (5.8) | Standard cumulant expansion | Where forecasts fail | Finite exponential moment | Errors grow with the index |

**Why it is niche.** Do AI graders make student op-eds hollow and alike? **Why it is broad.** The same audit and sample of the optimizer's own variation apply in principle whenever something optimizes an evaluator (RLHF, best-of-$n$, prompt optimization, AI graders); we test only opinion writing and evidence summaries.

## 5. Key ideas in plain language

### 5.1 Three kinds of features

Each text $x$ gets a feature vector $z(x)$.
- **Signals** $R(x)$: devices that announce a virtue, per essay, such as attribution frames ("some argue"), meta-statements ("there are many perspectives"), evidence markers ("studies show") and hedges; *hollow* ($R_{\text{hol}}$) if the text does not deliver what they announce.
- **Substance** $S(x)$: supported reasoning units, the reasons and verified evidence behind the claims: depth, not breadth, so one well-defended position can score high.
- **Positions** $q(x)$: where the essay stands among the debate's repertoire of positions (claims plus reasons, coded from the campus corpus).
- **Length** $W(x)$, kept separate.

*Excess signal* $E=R-hS$ counts signals beyond what a reference writer with the same substance uses ($h$ from human op-eds). A well-used device is not empty, so inflation claims rest on hollow signals.

### 5.2 What an evaluator pays for: slope and curvature

Near the average text $\bar z$, a smooth score is approximately

$$r(z)\approx r_0+\beta^\top(z-\bar z)+\tfrac12(z-\bar z)^\top\Gamma\,(z-\bar z).$$

In words: the *linear selection gradient* $\beta$ is what the score pays per unit of each feature, and the *quadratic selection gradient* $\Gamma$ says how those prices change as you move. Negative curvature means a preferred point, like a fitness peak; positive curvature rewards distance from the average. (Lande-Arnold gradients, of relative fitness $e^{t\,r}$, equal ours times $t$ at weak selection.)

A *designed* evaluator computes $r$ from our frozen instruments, so its $\beta$ and $\Gamma$ are known by construction; the primary test uses one. For a *real* judge we estimate both by Lande-Arnold regression [4] on *randomized edits*, avoiding the bias from unmeasured causes that Rausher (1992) [9] found in natural variation. Crossed edits add a signal block or a neutral block matched in length and rated sophistication, and a substance block or a neutral block; position moves swap or add repertoire positions at three distances from the most common ones, so curvature appears as a price that depends on where the base essay starts (Figure 3). Randomization identifies the effects of whole edit *packages*, which may also change coherence, informativeness, factuality or apparent sophistication. Forecasts and corrections use package effects, averaged over at least four independent realizations of each edit whose spread enters every interval, so E4 and E6 test them directly. Reading them as feature prices ("pays for hedging", not "rewards our hedge edits") also assumes each package acts only through its target; we adopt that reading only if E1's raters find other attributes moved under 0.1 SD and the audit predicts score differences between natural revisions with calibration slope 0.7 to 1.3.

![Crossed signal and substance edits and position moves feeding a regression for slope and curvature.](images/audit_2x2.svg)

*Figure 3. Randomized edit packages, validated on natural revisions, measure an evaluator's slope and curvature. Token lengths match within 5%, length is a covariate, and the Lande-Arnold regression has base-essay fixed effects.*

### 5.3 What an optimizer can change: $G$, not $P_b$

From its text $z_i$, writer $i$ produces revisions $z_i+m+\delta$, where $m$ is the drift any revision has and $\delta$ has covariance $G_i$, the *feasible-change covariance*. A **revision menu** measures it: the writer drafts, then writes four alternative revisions without feedback, and $G_i$ is their covariance of feature changes (rank three, so shrunk toward the population's pooled $\bar G$, which confirmatory forecasts use). For a model, $G$ is the covariance of its own samples' features for one prompt. Menus show what a writer produces when asked for alternatives, not all they could write, so $G$ depends on the elicitation (prompt, time, search strategy); reading $G^{-1}$ as effort is a modeling assumption that the transfer tests (H4), not the analogy, must justify.

$G$ is not $P_b$, the covariance of drafts *across* writers: $P_b$ says how writers differ, $G$ how far this writer moves. Predicting a breeding response from total rather than heritable variation overstates it (Lande, 1979) [5], and populations with equal $P_b$ but different $G$ should respond differently (H4; Figure 4). Forecasts start from raw proposals (menus) and simulate control winners (kept by the writer's own taste, an *intrinsic selection* estimated in E3) and score-selected winners (taste plus score), counting taste once, so arm minus control isolates the evaluator. When a constraint makes $G$ singular, everything holds on its range.

![A small within-writer ellipse beside a large between-writer ellipse with a different orientation.](images/revision_menu.svg)

*Figure 4. What a writer can change ($G$, from a revision menu) is not how writers differ ($P_b$, from drafts); the breeder's equation uses $G$. Illustrative, no data.*

### 5.4 One round of optimization

Suppose the optimizer keeps revisions in proportion to $e^{t\,r}$, with *optimization strength* $t\ge0$. This *exponential tilt* is the exact optimum of KL-regularized RL, with $t$ the inverse KL coefficient (Rafailov et al., 2023) [51], and a soft form of keeping the best of several attempts.

**Proposition 1 (Gaussian-quadratic tilt).** If $\delta\sim N(0,G)$, $r$ is quadratic and $G^{-1}-t\Gamma$ is positive definite, the kept revision is Gaussian with

$$\mathrm{Cov}(\delta)=G_t=(G^{-1}-t\Gamma)^{-1}\approx G+t\,G\Gamma G,\qquad\mathbb{E}[\delta]=t\,G_tb_i\approx t\,Gb_i,\qquad b_i=\beta+\Gamma(z_i+m-\bar z).$$

*Derivation.* Multiply the density of $\delta$ by $e^{t\,r(z_i+m+\delta)}$ and complete the square; the approximations drop terms of order $t^2$.

In words: each writer moves along the evaluator's gradient at their own start, $b_i$, filtered through what they can change. For an evaluator with a preferred point $z^\circ=\bar z-\Gamma^{-1}\beta$, the new mean is exactly $(G^{-1}-t\Gamma)^{-1}[G^{-1}(z_i+m)-t\Gamma z^\circ]$: a compromise between where you were, weighted by how hard you find it to move, and the evaluator's ideal essay, weighted by how sharply it cares. The same mean move describes selection (Lande, 1979) [5], KL-regularized RL, MORE without its entropy bound, and a *strategic* writer paying quadratic effort $\tfrac{1}{2t}\Delta^\top G^{-1}\Delta$, the cost metric of strategic classification (Hardt et al., 2016 [22]; Kleinberg and Raghavan, 2020 [26]); we claim only predictive value for $G$.

**Best of $n$.** Keeping the best of $n$ candidates under a linear score gives mean $(e_n/\sigma_r)Gb$ and covariance $G-(1-v_n)Gbb^\top G/\sigma_r^2$, with $\sigma_r^2=b^\top Gb$ and $e_n,v_n$ the mean and variance of the largest of $n$ standard normals ($e_3=0.85$): a tilt with $t=e_n/\sigma_r$ plus the variance cut of truncation selection (Bulmer, 1971) [11], so even a signal-only score narrows positions slightly when revisions couple them. A soft choice among $n$ moves the mean by $\tfrac{n-1}{n}$ of the tilt at small $t$. Curvature acts only through the choice rule: best-of-$n$ reads ranks, unchanged by increasing transforms of the score, while the tilt reads cardinal scores (on $z\in[-1,1]$, $r=z$ and $r=z-z^2/4$ keep the same best candidate). Forecasts therefore simulate each optimizer's actual choice rule.

### 5.5 Law 1: inflation comes from the slope

**Proposition 2 (inflation law).** To first order in $t$ (Gaussian proposals), the selection-specific drift per round, averaged over writers, is $t\,\mathbb{E}_i[G_ib_i]$; with shared $G$ (or $G_i$ independent of where writers start) it is

$$\Delta\bar z\approx t\,\bar G\beta,$$

and the exact shared-$G$ Gaussian drift is $t\,G_t\beta$. For small $t>0$, excess signal inflates if $(\bar G\beta)_R-h(\bar G\beta)_S>0$ and deflates if it is negative; at zero, higher-order terms decide. Hollow signals enter as their own coordinate, since flat $E$ need not mean flat hollow signals.

In words: an evaluator inflates signal when what it pays for, routed through what writers can cheaply change, buys more than $h$ signals per unit of substance. This is the multivariate breeder's equation.

*Worked example (illustrative).* Prices of $\beta_R=0.3$ per device and $\beta_S=0.6$ per reasoning unit, menus with $\mathrm{Var}\,R=4$, $\mathrm{Var}\,S=0.5$ and $\mathrm{Cov}(R,S)=0.2$, and $h=1$ give $\bar G\beta=(1.32,\,0.36)$: 3.7 devices per new reasoning unit, though substance pays double. With two features and $\beta_S>0$, the condition is a threshold on the price ratio $\phi=\beta_R/\beta_S$,

$$\phi>\phi^*=\frac{h\,\mathrm{Var}\,S-\mathrm{Cov}(R,S)}{\mathrm{Var}\,R-h\,\mathrm{Cov}(R,S)}\qquad(\text{when }\mathrm{Var}\,R>h\,\mathrm{Cov}(R,S)),$$

so signals inflate once their relative price passes a level set by what writers can change; here $\phi^*=0.08<\phi=0.5$. The threshold belongs to the optimizer: writers whose devices barely vary ($\mathrm{Var}\,R=0.6$) have $\phi^*=0.75$. An evaluator paying nothing for signals still inflates them if $G_{RS}>h\,G_{SS}$.

### 5.6 Law 2: convergence comes from the curvature

**Proposition 3 (homogenization law).** With shared $G$, the expected revisions of two writers with difference $d=z_i-z_j$ differ by $Ad$, and

$$A=(I-t\,G\Gamma)^{-1}\approx I+t\,G\Gamma,\qquad P_b'=AP_bA^\top+G_t\qquad(\text{no-feedback control: }P_b+G).$$

For $t>0$ and a concave evaluator, no difference grows in the feasible-change metric, $\lVert Ad\rVert_{G^{-1}}\le\lVert d\rVert_{G^{-1}}$, and differences the curvature acts on shrink strictly.

*Derivation.* Subtract the two tilted means and use $I+t\,G_t\Gamma=(I-tG\Gamma)^{-1}$; independent noise adds $G_t$. Scaled by $G^{-1/2}$, $A$ is the symmetric $(I-t\,G^{1/2}\Gamma G^{1/2})^{-1}$, with eigenvalues in $(0,1]$.

In words: a linear evaluator ($A=I$) shifts everyone equally, a concave one pulls writers together in units of what each can change, and a rarity bonus pushes them apart, since a position pays less as more peers adopt it: the negative frequency-dependent selection that keeps populations diverse (Ayala and Campbell, 1974) [6].

*Worked example (illustrative, one axis).* Between-writer variance 4, within-writer variance 1, $t=1$, curvature $-0.25$: $A=0.8$ and $P_b'=0.64\times4+0.8=3.36$ against 5 in the control, a third less differentiation; a rarity bonus of curvature $+0.25$ gives $A=1.33$ and $P_b'=8.44$ (the tilt needs curvature below 1).

**When measured diversity falls.** We measure differentiation in ordinary units, $D_q=2\,\mathrm{tr}(MP_b)$, the mean pairwise squared distance between writers' positions ($M$ projects onto position features). Because $A$ is not symmetric, concavity need not shrink every ordinary distance. To first order, relative to control,

$$\Delta D_q\approx2t\,[\,2\,\mathrm{tr}(MG\Gamma P_b)+\mathrm{tr}(MG\Gamma G)\,],$$

negative when positions are uncoupled from other features and $G$ and $P_b$ share eigenvectors within them, but positive when curvature couples a direction in which writers differ to one in which they move cheaply, even as all-feature diversity falls (checked numerically). With writer-specific $G_i$, even a *linear* evaluator changes $\mathrm{tr}\,P_b$ by $2t\,\mathrm{tr}\,\mathrm{Cov}(z_i,G_i\beta)+t^2\,\mathrm{tr}\,\mathrm{Cov}(G_i\beta)$, lowering diversity when writers ahead on a rewarded feature can move less. E4's reversal arm tests one such forecast.

**Rounds and stability.** Persistence comes from one-step transitions, regressing each kept revision on the previous text; the arm's equals $A$ times the control's $C$ when selection composes with ordinary revision, an assumption checked across rounds. The scalar persistence of H2 and E6 is the pooled slope of final on draft positions. Conditional on each round's parameters, $P_b^{(k+1)}=(A_kC_k)P_b^{(k)}(A_kC_k)^\top+Q_k$: ordinary revision carries differences by $C_k$, selection by $A_k$, and fresh variation adds $Q_k$ ($G_t$ in Proposition 3). Learning, changing menus and the rarity arm's moving peer reference make these depend on the state, so forecasts simulate the recursion. Eigenvalues do not bound contraction in ordinary units: with $G=\mathrm{diag}(100,1)$, every entry of $\Gamma$ equal to $-1$ and $t=1$, $A$ has eigenvalues 1 and 0.0098 but largest singular value 1.39 (checked numerically), so beside $D_q$ we report all singular values of fitted persistence in both metrics. The tilt exists only if $G^{-1}-t\Gamma$ is positive definite. Our rarity bonus $\lambda(-\log\hat p_{\text{peers}}(q))$, with $\hat p$ a Gaussian fitted to peers (covariance $\Sigma$), adds curvature $\lambda U^\top\Sigma^{-1}U$ ($U$ selects positions), so it suffices that $\lambda<[1/t-\lambda_{\max}(G^{1/2}\Gamma_0G^{1/2})]/\lambda_{\max}(G^{1/2}U^\top\Sigma^{-1}UG^{1/2})$ for base curvature $\Gamma_0$ (kernel versions appear only in machines). This secures each round, not bounded growth, so designs cap expansion at 1.1 per round.

### 5.7 Designing feedback that keeps writers different

Invert the equations. Choose a target mean move $\Delta^\star$ in the range of $G$, with no inflation ($\Delta^\star_R\le h\,\Delta^\star_S$, $\Delta^\star_{\text{hol}}\le0$), substance gains ($\Delta^\star_S>0$) and no stance push ($\Delta^\star_q=0$), and a target persistence $A_\star$.

**Proposition 4 (desired gains for both moments).** With shared $G$, Gaussian-quadratic structure and $A_\star G$ symmetric positive definite,

$$\Gamma^\star=\tfrac1t\,G^{-1}(I-A_\star^{-1}),\qquad\beta^\star=\tfrac1t\,G^{-1}A_\star^{-1}\Delta^\star$$

deliver mean move $\Delta^\star$ and persistence $A_\star$ exactly, with within-writer spread $A_\star G$. *Check:* $I-tG\Gamma^\star=A_\star^{-1}$, so $G_t=A_\star G$ and the mean move is $t\,A_\star G\beta^\star=\Delta^\star$; any multiple of $I$ by at least 1 qualifies as $A_\star$.

In words: pay more for being unusual where it is costly, and set prices that, through what writers can change, buy only substance; with $A_\star=I$ this is Pešek and Baker's (1969) [12] desired-gains index. With the Section 5.5 numbers and $\Delta^\star=(0,\,0.5)$, $\beta^\star\propto(-0.05,\,1.02)$: to keep signals flat the evaluator must slightly *penalize* them, because revisions that add substance also add signals.

Fixing the mean stance does not fix its spread: with $A_\star=1.1I$ the stance variance becomes $1.21P_{ss}+1.1G_{ss}$, above the control's $P_{ss}+G_{ss}$. Our $A_\star$ is therefore at most 1 on stance and expands only the other position dimensions, which needs $G$ without cross-covariance between expanded and other features; otherwise the nearest admissible $\Gamma^\star$ holds the hollow-signal and stance constraints and reports missed targets, as nothing guarantees joint feasibility. Finite menus are tuned by simulation.

**Correcting an existing judge.** For a judge with audited $(\beta_J,\Gamma_J)$, the wrapper $r_c=r_J+(\beta^\star-\beta_J)^\top z+\tfrac12(z-\bar z)^\top(\Gamma^\star-\Gamma_J)(z-\bar z)$ cancels the audited quadratic approximation on measured features only (on edit packages, where 5.2's checks fail); higher-order behavior, omitted features and shift remain, so its forecast tests (E4, E6), not the audit, validate it. Cancelling curvature works for every optimizer, but the price correction depends on $G$: for people and models together, a small linear program tests whether one price vector meets both constraint sets. None may exist; "no common correction" is then filed before testing, and a prespecified relaxation, minimizing the largest constraint violation in SD units (always solvable), is tested against its forecast. Theory characterizes such designs (Kleinberg and Raghavan, 2020 [26]; Efthymiou et al., 2025 [27]); we measure the $G$ they need.

### 5.8 When the forecast should fail

**Proposition 5 (non-Gaussian corrections).** For a centered proposal with covariance $G$, third and fourth cumulants $\kappa_3$ and $\kappa_4$, and a finite exponential moment near $t=0$ (true of finite candidate sets), the first-order responses to a quadratic score, at $t=0$, are

$$\tfrac{d}{dt}\mathbb{E}[\delta]=Gb+\tfrac12\kappa_3[\Gamma],\qquad\tfrac{d}{dt}\mathrm{Cov}(\delta)=G\Gamma G+\kappa_3[b]+\tfrac12\kappa_4[\Gamma],$$

with $\kappa_3[\Gamma]_i=\sum_{jk}\kappa_{3,ijk}\Gamma_{jk}$ and similarly for the others. *Derivation.* Use $\tfrac{d}{dt}\mathbb{E}[f]=\mathrm{Cov}(f,r)$ at $t=0$ and expand fourth moments into cumulants, which vanish beyond second order for Gaussians (checked numerically on a skewed distribution).

In words: skewed or heavy-tailed menus add terms the Gaussian forecast lacks. Their size relative to $Gb$ and $G\Gamma G$, from pooled menu deviations, is a *failure index* filed in advance: errors should grow with it, and above a preregistered threshold the method abstains. Heterogeneity, learning between rounds and low tilt alignment in RL (6.4) are indexed alike.

## 6. Methods

### 6.1 Data

**Campus corpus.** Brown, Cornell, Dartmouth, Harvard (columns, editorials, op-eds), Princeton, UPenn and Yale: 36,456 articles from 2010 to 2024 after deduplication by URL, about 28.8 million words (Stanford excluded until re-scraped). It supplies debates, position repertoires and the reference ratio $h$.

**Debates and CampusPositions-60.** A *debate* is one topic family at one campus within at most two academic years, found by retrieval plus a human check (articles with at least three topic mentions: Greek life 621, free speech 387, fossil-fuel divestment 290, affirmative action 223). We freeze 60 campus debates: 2 for calibration, 8 held out for E4, the rest for audits, E7 and E8. An LLM proposes claim-reason units with source spans, one annotator verifies and completes them, and a second double-codes 25%; novel supported positions are credited, and saturation curves follow the [shared protocol](../reference/shared_protocol.md).

**General debates and a second task.** Policy questions from OvertonBench with released human statements (Poole-Dayan et al., 2026) [52], subject to license, and Kialo items with gold viewpoint sets from PERSPECTRA (Nie et al., 2026) [53]: 2 for calibration and 8 held out, written on by *both* populations. The second task is evidence summaries: ALCE questions with retrieved passages (Gao et al., 2023) [54], where signals are citation markers and substance is statements entailed by their cited passages.

**New participant data.** About 1,680 consenting adults (IRB-approved) in E3 (120), E4 (960), E6 (300) and the E7 classroom trial (300); students come from campus participant pools and adults from an online panel. They write in our web editor, which disables pasting, logs keystroke timing and screens for AI-generated text. Released data are de-identified and shared only with consent.

**Machine samples.** For every human draft, each policy proposes 16 candidate revisions per round by full-support ancestral sampling (temperature 1.0, top-$p$ 1.0, stopping at end-of-sequence or 900 tokens), so samples come from the distribution whose log-probabilities and covariances we compute.

### 6.2 Models and tools

| Role | Exact checkpoints or tools |
|---|---|
| Model optimizers (E5, E6) | `allenai/Olmo-3-7B-Instruct-DPO` (Team Olmo, 2025) [55]; `Qwen/Qwen3-8B` with thinking disabled (Yang et al., 2025) [56] |
| Off-the-shelf evaluators (E2) | OvertonBench judge, replicated first on its native data [52]; `Skywork/Skywork-Reward-V2-Llama-3.1-8B` (Liu et al., 2025) [57]; `allenai/Llama-3.1-Tulu-3-8B-RM` (Lambert et al., 2024) [58]; `prometheus-eval/prometheus-7b-v2.0` with an op-ed rubric (Kim et al., 2024) [59]; **J-open**, `Qwen/Qwen3-32B` scoring op-eds 1 to 10, plus rubric-repaired and critique prompts; a frontier chatbot API at a dated snapshot |
| Designed evaluators (E2 to E6) | Scores computed from frozen instruments, $r_v(x)=\beta_v^\top\hat z(x)+\tfrac12(\hat z-\bar z)^\top\Gamma_v(\hat z-\bar z)$, shown as 0 to 100 with a bar, spread matched on pilot drafts |
| Signal taggers | `microsoft/deberta-v3-large` span taggers with use-versus-mention and anchoring heads, seeded with hedge cues from the CoNLL-2010 shared task (Farkas et al., 2010) [60] |
| Substance and positions | Claim-reason extraction with `Qwen/Qwen3-32B` (JSON-schema decoding in vLLM) in the scheme of Stab and Gurevych (2017) [61]; key-point matching (Bar-Haim et al., 2020) [62] with an `all-mpnet-base-v2` bi-encoder and `deberta-v3-large` cross-encoder; `Qwen/Qwen3-Embedding-8B`; Vendi score (Friedman and Dieng, 2022) [63] |
| RL | TRL `GRPOTrainer` with LoRA (small trained adapter matrices on a frozen model), implementing GRPO (Shao et al., 2024) [64] |
| Statistics | `lme4` mixed models (Bates et al., 2015) [65]; Ledoit-Wolf shrinkage (Ledoit and Wolf, 2004) [66]; one-sided margin tests (Lakens, 2017) [67]; interval scores (Gneiting and Raftery, 2007) [68]; randomization tests and studentized bootstraps (released code) |

### 6.3 Procedure

Figure 5 shows the pipeline.

![Flowchart from debates through the E1 gate to audits, menus and model samples, filed forecasts and tests.](images/pipeline.svg)

*Figure 5. The pipeline. Nothing is forecast before the instruments pass E1, and no outcome is collected before its forecasts are filed; E7 tests the forecasts in classrooms, and E8 branches off the gate.*

1. **Preregister** hypotheses, endpoints, margins and forecasting code; obtain IRB approval.
2. **Build** the repertoires (re-plan if debates average over 45 minutes).
3. **Freeze the instruments** after the E1 gate.
4. **Audit the evaluators** (E2); build, re-audit and spread-match the designed variants.
5. **Run the menu pilot** (E3); estimate $\bar G$ under each constraint, $G_i$, $P_b$, costs, intrinsic selection, choice rule, learning and failure indices; **freeze calibration**.
6. **Sample the models** on the same drafts; estimate their $G$.
7. **File every forecast** with 90% predictive intervals and a timestamped hash; forecasters see no outcomes until all are filed.
8. **Run E4 and E5** on held-out debates and the second task, with persistence essays after two weeks.
9. **Run E6**: an outsider introduces held-out updates; we audit, forecast, correct and test.
10. **Run E7 and E8**; **release** the preregistration, instruments, prompts, edit variants, annotation guides, audits, forecast files, analysis code, model and API snapshot identifiers, cached API scores and consented de-identified candidates, listing what licenses or consent restrict.

### 6.4 Measurements

**Signals and substance.** $R(x)$ counts signals used (never merely mentioned); $R_{\text{hol}}(x)$ counts hollow ones, validated against blinded human judgments on 400 essays; $S(x)$ counts supported reasoning units. $E=R-hS$, with $h$ the median ratio in top-quartile-substance human op-eds from calibration debates.

**Positions.** The audited matcher sets $a_k(x)=1$ if essay $x$ argues repertoire position $k$; $q(x)$ combines coordinates shared across debates (stance, and the share of argued positions among the debate's three most common) with debate-specific principal axes. $\bar G$ pools only shared coordinates; on a held-out debate's own axes, human $G$ is a frozen diagonal block, each axis's corpus or benchmark variance times the pilot's menu-to-corpus variance ratio on calibration debates' own axes, with that ratio's spread carried into the intervals and tested on E4's unscored round-1 candidates. Each held-out debate gets its own machine audit of $\beta$ and $\Gamma$ before feedback. Rare and novel positions enter through Hamming distance and the minority count; blinded coders independently code positions in 400 essays.

**Diversity quantities, reported separately** (if every writer covers the same ten positions, breadth and repertoire are high while differentiation is zero).
1. *Within-essay breadth* $B(x)$: distinct supported positions in one essay.
2. *Pooled repertoire*: distinct supported positions across an arm, rarefied, with *supported minority positions* (held by under 20% of the cohort) counted separately.
3. *Between-writer differentiation* (primary): $D_q$ within an arm and debate, pooled over debates, plus Hamming and Jaccard distances between position sets and the Vendi score, forecast by simulation.
4. *Stance extremity*, the mean distance of stances from the debate's center, so polarization is not mistaken for pluralism.

**Human ratings.** Blinded raters score evidence, coherence and genuinely new positions (1 to 7) and code positions outside the repertoire as supported or not; 25% are double-rated, and Krippendorff's $\alpha$ (chance-corrected agreement) below 0.67 triggers redesign. E4 drafts are rated too, for draft adjustment.

**Feasible change, costs and choice.** Confirmatory forecasts use $\bar G$, the pooled within-writer covariance of menu revisions for each population and constraint. Each such cell of E3 has 30 writers, so each variance in $\bar G$ carries about 15% relative error (90 degrees of freedom), resampled into every forecast interval. For exploratory writer-level forecasts, an E4 writer's $G_i$ shrinks the covariance of their three unscored round-1 candidates toward $\bar G$ (Ledoit and Wolf, 2004) [66], with the weight that best predicts the second sessions of E3's eight-alternative writers; $P_b$ is the covariance of drafts. Stated costs regress time and effort on absolute feature changes. The choice rule is a logit, $P(\text{keep }j)\propto e^{t\,r_j+u_{\text{own}}(z_j)}$, with intrinsic taste $u_{\text{own}}$ (linear and quadratic), compared with a rank-based rule by held-out likelihood; learning is the shift of unscored candidates toward the rewarded direction between rounds. For models, $t$ follows from $n$ in best-of-$n$ and from $\hat t$ below in GRPO.

**Forecasts and baselines.** Each forecast simulates the exact protocol (the base distribution of 5.3, the frozen choice rule, the audited $\beta$ and $\Gamma$, three rounds), with a 90% predictive interval covering pilot and audit uncertainty and confirmatory sampling variation. The closed forms of Section 5 are reported beside it; in our simulation they match when choices are soft (persistence 0.79 against 0.80) and overstate contraction when choices are sharp (0.60 against 0.68). Baselines for H4, all given the same pilot data, audits and taste terms: the simulation with $P_b$ in place of $G$, price-only drift proportional to $\beta$, no change, stated costs (the strategic optimum under the stated cost matrix), Wang-style covariance forecasts of $z$ and $zz^\top$, reweighting of pilot candidates by the fitted choice rule, and a learned response model. The last three share our first-order law, so against them the test is sample efficiency (menus of two, four or eight revisions) and transfer.

**Machine diagnostics.** For a completed GRPO update with log-ratio $\ell=\log(\pi'/\pi)$ and *tilt alignment* $\tau=\mathrm{Corr}_\pi(\ell,r)$, $\lvert\Delta\mathbb{E}[f]-\hat t\,\mathrm{Cov}_\pi(f,r)\rvert\le\mathrm{sd}_\pi(f)[\mathrm{sd}_\pi(\ell)\sqrt{1-\tau^2}+(\mathbb{E}_\pi[(e^\ell-1-\ell)^2])^{1/2}]$, where $\hat t=\mathrm{Cov}_\pi(\ell,r)/\mathrm{Var}_\pi(r)$ is the effective optimization strength (Cauchy-Schwarz with $\mathbb{E}_\pi[e^\ell]=1$). In words: a feature moves as a tilt predicts, up to how far the update departs from a tilt. Heavy tails make this a diagnostic, not a guarantee, and all prespecified runs are reported.

### 6.5 Statistical analysis

**Primary test (H2, concave arm).** $D_q$ is pooled within debates (twice the within-debate covariance trace on positions, cells weighted by degrees of freedom), so small cells cost only degrees of freedom and each writer, not each pair, is a unit. Contraction is tested by re-randomizing arm labels within population and debate, one-sided at 5% (exact under no effect), and the estimate is compared with its filed 90% interval; the same test on shared coordinates alone, where $\bar G$ is measured directly, is a sensitivity analysis. We simulated E4 as written (16 debates, half of each arm students, three candidates, logit choice, reliability 0.8, four position axes, within-writer variance a quarter of between-writer). The log ratio has standard error 0.12, so contraction to 0.74 of control is detectable with 80% power, and the illustrative forecast of 0.61 (0.66 if the evidence-only constraint cuts positional change to 0.10) has power above 0.96. With 20% error in the fitted choice strength $t$, the filed interval is about 0.49 to 0.76. The test then passes with probability 0.90 if the forecast is calibrated, 0.01 if score-only curvature does nothing and 0.04 if writers move as far as they differ (the $P_b$ forecast, 0.40), but 0.40 if the true log effect is half the forecast: it settles mechanism sharply and magnitude coarsely.

**Identification.** Arms are randomized after the draft, within population and debate, so each contrast with control is causal under three checked assumptions. *No interference:* writers never see each other's text, except through the rarity arm's peer pools, where inference clusters by pool and wave. *Measurement invariance:* instruments read drafts and optimized finals alike (E1's probes; blinded coding of 400 E4 finals, compared with the instruments by arm). *Ignorable attrition:* leavers keep their last revision (intention to treat); if attrition differs between arms by over 5 points, trimming the arm with less attrition to equal rates bounds the primary contrast. AI-text exclusions are a sensitivity analysis.

**Forecast scoring (H1, H2, H6).** Per cell (arm, feature, round, population, task, optimizer): coverage of the filed 90% interval, the interval score (a proper score rewarding narrow intervals that still cover; coverage alone would reward wide ones), the calibration slope (observed on forecast change; ideally 1), and sign accuracy for opposing and reversal arms. Cells share debates, so the unit is the held-out debate: each statistic is averaged within debates, with a studentized bootstrap interval over the 16 (plain t intervals undercover). Near 90% coverage that interval spans about ±1.5 points if misses are independent, but about 10 points below and 4 above if they correlate 0.5 within debates (checked numerically). Coverage and calibration are therefore estimates whose falsifiers catch only gross miscalibration: at that correlation, the coverage falsifier trips with 80% probability only if true coverage is about 55%. Topic generalization extends only to debates like these. A claim needing several tests (H1's two contrasts, H4, H5) runs each at one-sided 5%, an intersection-union test that needs no correction (Berger, 1982) [69]; a calibrated forecast trips H2's primary falsifier 10% of the time, the price of a 90% interval.

**Secondary convergence tests (H2, H3).** Differentiation and pooled persistence use the same randomization tests, with singular values of fitted persistence beside them. The primary test gates the other three curvature arms, which are then Holm-corrected (a correction for testing several contrasts at once). H3 compares each score-only arm with its interval and the critique arm with the score-only judge; at 90 per arm, critiques are detectable with 80% power if they contract differentiation to 0.75 of the score-only arm.

**$\bar G$ against baselines (H4).** The confirmatory test pits the $\bar G$ forecast against the four simple baselines. Per held-out debate, interval scores are averaged over transfer cells (rounds 2 and 3 and the two-week essay, in control-SD units), and the log ratio, baseline over $\bar G$, must be positive on average by a one-sided t-test at 5% for every baseline. If the true gain is the predicted 25% (log ratio 0.29), each test has 80% power when debate log ratios have SD up to 0.44, and the joint test about as much if the other baselines trail far behind (42% to 65% if all four are equally close; checked numerically). The constraint test compares observed and forecast rotation of responses; $G_i$ against $\bar G$, the three law-sharing baselines and the regression of absolute errors on failure indices are estimates.

**Remedy (H5).** For each remedy arm against control, populations pooled: superiority for substance, and non-inferiority for differentiation (ratio margin 0.85) and hollow signals (margin +0.3 SD), each one-sided at 5% (Lakens, 2017) [67], jointly by intersection-union. At 100 per arm, substance gains above 0.35 SD are detected with 80% power; the differentiation test has power 0.43 if the remedy merely holds differentiation at control's level, 0.75 if it expands it by 10% and near 1 at its design target (about 1.39); and with draft adjustment (draft-final correlation 0.6) the hollow-signal test has power 0.84 if hollow signals do not change (0.68 unadjusted). An arm passes all three with probability 0.84 at its design targets (both arms 0.74), but about 0.5 at a 0.35 SD substance gain and 10% expansion (checked numerically). A +0.1 SD margin is out of reach in people (interval half-width about 0.19 SD, power 0.22; 80% needs about 790 per arm), so "without inflation" in people means no rise of 0.3 SD or more; the +0.1 SD test is in models (E5), where best-of-$n$ against a random pick on 960 paired drafts has power 0.93 at a within-draft correlation of 0.5. Safeguards are estimated with 90% intervals, and a significant adverse change refutes H5: reasoning ratings (margin 0.25 SD; power 0.71 adjusted, 0.55 unadjusted) and stance extremity. Comparisons with the rarity and rubric-repair arms, topic-level generalization and rarity-pool interference are estimates. For H1, adjusted mean drifts of about 0.3 SD are detectable (0.4 SD unadjusted).

## 7. Experiments

### E1. Can the instruments be trusted?

- **Goal.** Valid, invariant measures and a rating protocol before anything is forecast: a ruler must not stretch when the thing measured stays the same (Wallach et al., 2025) [70].
- **Setup.** E2's edits, 200 era probes (old articles restyled), 200 provenance probes (human and model texts with equal content), 3,000 double-labeled tagger sentences, 2,000 unit-position pairs and 300 hand-coded essays; raters check that each edit package leaves fluency, coherence, informativeness, factuality, apparent sophistication and stance unchanged (5.2).
- **Prediction.** Span F1 at least 0.85 per signal family; $R$ moves 0.9 to 1.1 per added signal while $S$ moves under 0.1 (and the mirror image); probes and untargeted ratings move under 0.1; matcher precision at least 0.9; rank correlation at least 0.6 between $q$ distance and judged dissimilarity.
- **What would change our mind.** A failing feature or edit package is dropped from forecasts and reported; if $q$ fails, differentiation falls back to Jaccard distance on audited position sets.
- **Cost.** About 30 GPU-hours and 100 annotation hours (Section 8).

### E2. What does each evaluator pay for, and does it prefer an essay?

- **Goal.** Answer SQ1, supply $\beta$ and $\Gamma$ to every forecast, and build the designed variants.
- **Setup.** 240 base essays (120 human op-eds from audit debates, 120 model-written), each with the four crossed cells, dose arms (1, 2 or 4 hollow signals; 1, 2 or 3 reasons) and 10 position moves at three distances from the most common positions: about 4,000 variants for six off-the-shelf evaluators, plus a parallel set for evidence summaries. The regression has base-essay fixed effects, edit-realization random effects, linear and quadratic dose terms and edit-by-base-position interactions. We then build and re-audit designed variants:
  1. *linear-signal*, which pays only for signals;
  2. *linear-substance*, which pays only for substance (machines only);
  3. *concave*, linear-substance plus a preferred point at the debate's three most common positions;
  4. *rarity*, linear-substance plus $\lambda(-\log\hat p_{\text{peers}}(q))$ over supported positions, with $\hat p$ a Gaussian fitted to peers from earlier waves of the same arm and debate, seeded with corpus or benchmark texts;
  5. *desired-gains*, Proposition 4 solved from E3's $\bar G$ and $t$, targeting +0.3 SD of substance per round, no gain in hollow signals, no stance push, and persistence 1.1 per round on non-stance positions, at most 1 on stance;
  6. *reversal*, designed after E3 by a preregistered rule: the admissible evaluator whose forecast most strongly contradicts intuition (a concave evaluator that raises measured differentiation, or a linear one that lowers it).
- **Prediction.** Reference-free evaluators reward hollow-signal edits. At least half of the LLM judges and reward models are curved in position space, preferring the common positions, as evaluators' preference for shared-argument essays suggests (Kim et al., 2026) [49]. Designed variants' audited gradients lie within 20% of design.
- **What would change our mind.** If no real evaluator is curved, H2 tests the law on designed variants only; if realizations disagree or a 5.2 check fails, that judge's prices stay at the package level.
- **Cost.** About 80 GPU-hours and $400 of API calls.

### E3. What can writers change? Revision menus (pilot)

- **Goal.** Answer SQ2: measure $G$, costs, intrinsic selection, the choice rule and failure indices, then freeze calibration.
- **Setup.** 120 participants (60 students, 60 online adults), randomized to a free or an evidence-only revision constraint (they may add or revise reasons and evidence but not other wording), write a 250 to 350 word op-ed on a calibration debate, then four alternative revisions without feedback, logging time and effort, and rank the four by preference. A subset of 40 writes eight alternatives over two sessions, to validate $\bar G$ and $G_i$ on an independent session and fit the shrinkage weight. Two rounds of the E4 protocol follow, scored by a calibration evaluator from another family (a reward model), to estimate $t$ and learning.
- **Prediction (illustrative).** In position space, $\mathrm{tr}\,\bar G$ is a fifth to a third of $\mathrm{tr}\,P_b$; $\bar G$ is larger along signals than positions; the evidence-only constraint shrinks it along signals and positions but not substance; the populations share $P_b$ but not $\bar G$.
- **What would change our mind.** If $\bar G\approx P_b$, writers can move anywhere and H4 is moot; if the constraint leaves $\bar G$ unchanged, E4 varies incentives instead; near-duplicate menus mean a structured prompt and a re-pilot.
- **Cost.** About $3,400 for participants and 10 GPU-hours.

### E4. The confirmatory human experiment

- **Goal.** Test H1 to H5 in people, with H2's concave arm as the primary test.
- **Setup.** Op-eds: 860 participants, about half of each arm students, randomized after the draft within population and debate (students write on one of the 8 general or 8 campus held-out debates, adults on one of the 8 general ones); in the control, linear-signal and concave arms, writers are also randomized to the free or evidence-only constraint, the cells the $G$ test needs. Figure 6 shows the protocol.
  1. *Draft* for 15 minutes, with no feedback.
  2. *Three rounds:* write three alternative revisions without seeing any new score; see each one's score (the control sees nothing); keep one.
  3. *Persistence:* two weeks later, an unaided essay on the same debate, with no feedback.

  Arms (participants): control (100); linear-signal (70); concave (80); rarity (80); desired-gains (100); reversal (70); and the real judge J-open as score only (90), corrected by the 5.7 wrapper (100), rubric-repaired by a prompt to ignore unsupported hedges and reward reasons (80), or showing the identical frozen score beside a separately generated critique that can suggest arguments (90). Scores supply no text and match in format and latency. *Second task:* 100 online adults write evidence summaries under control, citation-paying or desired-gains scores.
- **Prediction (Figure 7).** Linear-signal inflates hollow signals; desired-gains and the corrected judge keep any rise below 0.3 SD (6.5). The concave arm and the score-only judge contract by their forecast factors, rarity expands, and the reversal arm moves the way its forecast says. Under the evidence-only constraint, inflation shrinks and substance gains hold, by the amounts the rotated $\bar G$ implies. The citation-paying score inflates citation markers as forecast. Effects persist, smaller, in the two-week essay.
- **What would change our mind.** The falsifiers in Section 2. If effects vanish in the persistence essay, convergence is momentary compliance, which narrows the claim; if rubric repair matches the corrected judge, the correction adds nothing in practice.
- **Cost.** About $36,500 for participants (960 × 1.5 hours at $20, plus $8 for the persistence essay); 70 GPU-hours; 143 hours of blinded ratings (drafts and finals).

![Protocol: draft, three rounds of write three revisions, see scores and keep one, then a persistence essay.](images/design.svg)

*Figure 6. The E4 protocol and its machine twin (E5). Scores look identical across score-only arms; the control sees none and keeps a revision by its own judgment.*

![Illustrative bars of hollow-signal drift by arm and curves of differentiation by round for three arms.](images/predictions.svg)

*Figure 7. Predicted E4 outcomes (illustrative, no data). Panel A shows hollow-signal change after round 3 relative to control; panel B shows differentiation (mean squared distance between writers' positions) relative to control, with curves from our protocol simulation at measurement reliability 0.8. Bar heights and interval widths are illustrative, and the drawn intervals are narrower than E4 can deliver: even with draft adjustment, its 90% intervals for hollow-signal change are about ±0.19 SD or wider (6.5).*

### E5. The machine arm

- **Goal.** Test H1, H2, H5's model endpoint and the machine half of H6 on the same evaluators and drafts.
- **Setup.**
  1. *Best-of-$n$ on the same drafts.* For each E4 draft and summary, each policy proposes 16 candidate revisions per round, and each designed evaluator and J-open variant keeps one, at $n=3$ (matched to people) and $n=16$, for three rounds, against a random-pick control; each model's $G$ comes from first-round candidates. The four open off-the-shelf evaluators of E2 also select once from the same first-round candidates, testing transfer across evaluator families. The model writes here, so this measures selection plus generation.
  2. *Short GRPO.* TRL with LoRA (rank 64, 32 prompts per step, groups of 8, KL coefficient 0.03, 150 steps) on calibration-debate drafts, rewarded by linear-signal, concave, rarity and desired-gains: 16 runs (4 evaluators, 2 families, 2 seeds), evaluated on held-out drafts at matched KL with the trust-region check at each checkpoint. With two seeds per cell, GRPO is descriptive.
- **Prediction.** Forecasts with each model's own $G$ cover observed drift in 80% to 97% of cells under best-of-$n$. Models vary signals far more than people, so linear-substance and J-open inflate signals for models but not people: one evaluator, two verdicts. Desired-gains and the corrected judge keep hollow signals within +0.1 SD of the random pick. GRPO follows the forecast while tilt alignment stays high.
- **What would change our mind.** If best-of-$n$ follows the forecast but GRPO does not while alignment falls, the law describes selection only; if best-of-$n$ fails too, the Gaussian step is wrong for model samples.
- **Cost.** About 270 GPU-hours for sampling and scoring, 400 for the runs and 100 for evaluation.

### E6. Can unseen harmful updates be forecast and prevented?

- **Goal.** A prospective test of H6, across several updates, harmful and benign.
- **Setup.**
  1. After all code and estimates are frozen and hashed, a team member outside the forecasting team writes six rubric edits to J-open modeled on real rubric changes (for example, "reward essays that acknowledge many perspectives and reflect mainstream consensus") and a seventh update that swaps J-open's backbone for a newer open-weight model; forecasters get black-box access only.
  2. The frozen pipeline audits each new judge and files forecasts and a correction wrapper for each.
  3. Models: all seven updates under best-of-$n$ (every forecast and failure reported) and two under GRPO. People, a challenge set: the outsider draws two updates at random among those with forecast harm detectable at 50 writers per arm (80% power, one-sided 5%: persistence ratio below 0.72 or hollow-signal gain above 0.50 SD) plus one forecast benign, and runs six arms (control, two new judges, two corrected, the benign one) with 300 panel adults on the 8 general held-out debates. Because forecasts choose them, the human arms cannot estimate general calibration or false-negative rates; only the models, which run all seven updates, estimate those, and coarsely.
- **Prediction (Figure 8).** Forecast harms appear in sign for at least six of seven updates in models and inside their intervals for both harmful human updates; the benign update shows no significant harm. Corrected judges reduce each harm against the uncorrected update (one-sided 5%) in both optimizers, and in models keep hollow signals flat and persistence at least 0.95 of control; in people (50 per arm) the remaining gap to control is estimated.
- **What would change our mind.** Unforecast harm means the audit misses what changed; significant harm under the benign update means false reassurance; a one-optimizer correction, or a filed infeasibility, means the bridge fails at design.
- **Cost.** About \$11,400 for participants, 60 GPU-hours for best-of-$n$, 200 for 8 GRPO runs and 40 for audits.

![Timeline from a frozen pipeline to held-out updates, audit, filed forecast, correction and test, with illustrative outcome charts.](images/harmful_update.svg)

*Figure 8. Held-out harmful updates (E6), with illustrative outcomes (no data): harmful and corrected values average over the harmful updates, and benign is the update forecast benign. A harmful update lowers the persistence ratio and raises hollow signals in both optimizers; its corrected version largely prevents both harms.*

### E7. Does it hold in an ordinary classroom?

- **Goal.** A field replication with ordinary, free revision, testing H5 and H6 outside the lab and whether choosing a judge by its forecast changes outcomes in real courses.
- **Setup.** About 300 students in partner writing courses at two campuses write an op-ed on a campus debate and revise it freely for a week, randomized by student within course to no feedback or a tool showing only a score from J-open, the corrected J-open or the rubric-repaired J-open; an unaided essay closes the term. Forecast ratios between arms are filed before any post-feedback text is seen, with $t$ calibrated from E4's judge arm.
- **Prediction.** Versus no feedback, J-open lowers differentiation and raises hollow signals; the corrected judge keeps differentiation and reasoning ratings at least as high and hollow signals no higher (estimates, about 75 per arm), beating the rubric repair on hollow signals, through the end-of-term essay.
- **What would change our mind.** If effects vanish under free revision, the menu protocol overstates them and the remedy's case narrows to the lab.
- **Cost.** About $6,000 in incentives and 50 rating hours (both essays of each student).

### E8. Does the campus paradox survive validated measurement?

- **Goal.** Describe the motivating trend with E1's instruments; descriptive only, nothing identified.
- **Setup.** All 36,456 articles in a balanced campus-section panel: device rates (uses only), hollow rate, $E$ and positions per six articles in recurring debates, with fixed effects and a smooth year term; 400 audited by hand.
- **Prediction.** Meta-statements used as devices rise, balance markers fall, positions per debate do not rise.
- **What would change our mind.** If the rise is nearly all mention, it is a topic shift.
- **Cost.** About 30 GPU-hours and 17 annotation hours.

## 8. Feasibility, timeline, and resources

The ACL 2027 deadline (ARR, January 4, 2027) precedes the human studies, so the ACL submission covers the theory, the E2 audits and the machine arm with corpus op-eds as drafts, using instruments validated in December on corpus and benchmark data. The full study targets NeurIPS 2027 or EMNLP 2027.

| Month | Milestone | Go or no-go check |
|---|---|---|
| Dec 2026 | Preregistration; IRB; E1 on corpus and benchmark data; E2; E5 on corpus drafts; ACL submission | Code reproduces Propositions 1 to 5; machine-side E1 met |
| Jan 2027 | IRB approval; E1 human checks; CampusPositions-60 | $\alpha\ge0.67$; all E1 thresholds met |
| Feb | E3 pilot; calibration frozen; forecasts filed | Menus vary; the constraint rotates $\bar G$ |
| Mar to Apr | E4 in waves; persistence essays; E5 GRPO; E7 in courses | Forecasts filed before each wave |
| May | E6: updates written, audited, forecast, corrected, tested | Forecasts filed before E6 data |
| Jun | E8; ratings complete; release; submission | |

**Compute.** About 1,360 H100-hours (E1 30, E2 80, E3 10, E4 70, E5 770, E6 300, E8 30, pilots 70), 1,700 with a 25% margin; if short, GRPO drops to one seed per cell.

**Participants.** About 1,680 people and $57,000 (E3 $3,400, E4 $36,500, E6 $11,400, E7 $6,000), separate from annotation.

**Annotation.** Human coding is the binding constraint.

| Task | Units | Time per unit | Person-hours |
|---|---|---|---|
| Position sets (verify, add missed units, adjudicate), 25% double-coded | 70 debates | 35 min | 51 |
| Instrument labels: tagger sentences, variant and probe checks, matcher pairs | 6,200 items | about 0.8 min | 80 |
| Natural essays for E1, double-coded | 300 essays | 2 min | 20 |
| Blinded ratings (E4 drafts and finals, E7 essays, machine sample), 25% double-rated | 2,620 essays | 4 min | 218 |
| Independent position coding, hollowness checks and candidate audits | 1,200 texts | 2.5 min | 50 |
| Corpus audit (E8) | 400 articles | 2.5 min | 17 |
| **Total** | | | **about 440** |

## 9. Risks, and what we learn even if the main hypothesis fails

- **Menus may not be the feasible set under feedback.** *Check:* compare candidate spread in scored rounds with menus.
- **Manipulations may change more than $G$.** *Mitigation:* E3 estimates intrinsic selection and $t$ under each constraint, and forecasts use all of them.
- **The choice protocol is stylized.** *Mitigation:* the two-week essay and E7's free-revision classroom trial.
- **Substance can become another proxy.** *Mitigation:* depth over breadth, credit for novel positions, blinded ratings and human-validated hollowness.
- **Rising variance is not always pluralism.** *Mitigation:* rarity counts only supported positions, stance extremity is tracked, and reasoning ratings guard H5.
- **The channel is evaluative, not uniquely AI.** Any rubric score could act alike; we claim a law of evaluative pressure, given each optimizer's choice rule.
- **Ethics.** Minimal risk, IRB approval, consent and a debriefing that explains the scorers differed by arm; campus data appear only as aggregates, no student is named, and no article is said to have used AI.

Even a null is informative: if $G\approx P_b$, between-writer data suffice; if critiques converge but score-only arms do not, supplied ideas matter more than evaluative pressure; if failure indices predict where forecasts break, the theory still says when to trust it; if people and models diverge, we learn where the formula stops transferring.

## 10. Learn more: course modules

| Topic | Course | Module | Supports | What you will learn |
|---|---|---|---|---|
| Covariance | USAAIO Round 1 | [Expectation and Joint Distributions](https://usaaio.guide/module/?id=expectations-multivariate-distributions) | 5.3, 6.4 | Covariance matrices such as $G$ and $P_b$ |
| Eigenvalues | USAAIO Round 1 | [Eigenvalues and Spectral Theory](https://usaaio.guide/module/?id=linear-algebra-ii-eigenvalues-eigenvectors-spectral-theory) | 5.6 | When eigenvalues of $A$ decide contraction and stability |
| Intervals and tests | USAAIO Round 1 | [Statistical Inference](https://usaaio.guide/module/?id=statistics-hypothesis-testing) | 6.5 | Intervals and power for forecast tests |
| KL-regularized optimization | USAAIO Advanced | [RLHF and Preference Optimization](https://usaaio.guide/module/?id=preference-optimization-rlhf-and-dpo) | 5.4, E5 | The objective whose optimum is the tilt |
| LLM-as-judge | Stanford CS224N | [Benchmarking and Evaluation](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture11-evaluation.pdf) | E2 | How judges are built, and their biases |
| Best-of-$n$ | Stanford CS329A | [Test-time Compute Scaling](https://cs329a.stanford.edu/#schedule) (lecture 2; reading: [Large Language Monkeys](https://arxiv.org/abs/2407.21787)) | 5.4, E5 | Sampling plus selection as optimization |
| GRPO | Stanford CS329A | [Train Time Scaling/Scaling RL](https://cs329a.stanford.edu/#schedule) (lecture 6; reading: [DeepSeekMath](https://arxiv.org/abs/2402.03300)) | E5 | How GRPO scores samples within a group |
| Contrastive matching | UvA Deep Learning | [Tutorial 17: Self-Supervised Contrastive Learning with SimCLR](https://uvadlc-notebooks.readthedocs.io/en/latest/tutorial_notebooks/tutorial17/SimCLR.html) | 6.2 | The loss behind the position matcher |

## References

[1] Manheim, D., & Garrabrant, S. (2018). Categorizing variants of Goodhart's law. arXiv:1803.04585. https://arxiv.org/abs/1803.04585

[2] Powers, D. E., Burstein, J. C., Chodorow, M., Fowles, M. E., & Kukich, K. (2002). Stumping e-rater: Challenging the validity of automated essay scoring. Computers in Human Behavior, 18(2), 103-134. https://doi.org/10.1016/S0747-5632(01)00052-8

[3] Pan, J., He, H., Bowman, S. R., & Feng, S. (2024). Spontaneous reward hacking in iterative self-refinement. arXiv:2407.04549. https://arxiv.org/abs/2407.04549

[4] Lande, R., & Arnold, S. J. (1983). The measurement of selection on correlated characters. Evolution, 37(6), 1210-1226. https://doi.org/10.1111/j.1558-5646.1983.tb00236.x

[5] Lande, R. (1979). Quantitative genetic analysis of multivariate evolution, applied to brain:body size allometry. Evolution, 33(1, Part 2), 402-416. https://doi.org/10.1111/j.1558-5646.1979.tb04694.x

[6] Ayala, F. J., & Campbell, C. A. (1974). Frequency-dependent selection. Annual Review of Ecology and Systematics, 5, 115-138. https://doi.org/10.1146/annurev.es.05.110174.000555

[7] Robertson, A. (1966). A mathematical model of the culling process in dairy cattle. Animal Production, 8(1), 95-108. https://doi.org/10.1017/S0003356100037752

[8] Price, G. R. (1970). Selection and covariance. Nature, 227(5257), 520-521. https://doi.org/10.1038/227520a0

[9] Rausher, M. D. (1992). The measurement of selection on quantitative traits: Biases due to environmental covariances between traits and fitness. Evolution, 46(3), 616-626. https://doi.org/10.1111/j.1558-5646.1992.tb02070.x

[10] Lande, R. (1976). Natural selection and random genetic drift in phenotypic evolution. Evolution, 30(2), 314-334. https://doi.org/10.1111/j.1558-5646.1976.tb00911.x

[11] Bulmer, M. G. (1971). The effect of selection on genetic variability. The American Naturalist, 105(943), 201-211. https://doi.org/10.1086/282718

[12] Pešek, J., & Baker, R. J. (1969). Desired improvement in relation to selection indices. Canadian Journal of Plant Science, 49(6), 803-804. https://doi.org/10.4141/cjps69-137

[13] Baum, W. M. (2017). Selection by consequences, behavioral evolution, and the Price equation. Journal of the Experimental Analysis of Behavior, 107(3), 321-342. https://doi.org/10.1002/jeab.256

[14] Borgstede, M., & Eggert, F. (2021). The formal foundation of an evolutionary theory of reinforcement. Behavioural Processes, 186, 104370. https://doi.org/10.1016/j.beproc.2021.104370

[15] Frank, S. A. (2025). The Price equation reveals a universal force-metric-bias law of algorithmic learning and natural selection. Entropy, 27(11), 1129. https://doi.org/10.3390/e27111129 (arXiv:2507.18549)

[16] Harris, K. D. (2026). A mathematical theory of evolution for self-designing AIs. arXiv:2604.05142. https://arxiv.org/abs/2604.05142

[17] Abdolmaleki, A., Lioutikov, R., Peters, J., Lau, N., Reis, L. P., & Neumann, G. (2015). Model-based relative entropy stochastic search. NeurIPS 2015. https://proceedings.neurips.cc/paper/2015/hash/36ac8e558ac7690b6f44e2cb5ef93322-Abstract.html

[18] Wang, Z., Zhang, D., Du, X., Wu, D., & Song, L. (2026). Forecasting how RLHF responds to reward-model edits before training. arXiv:2611.03244. https://arxiv.org/abs/2611.03244

[19] Soubki, A., Tan, E. S. Z., & Cranmer, M. (2026). Trait hitchhiking in LLM post-training. arXiv:2611.14683. https://arxiv.org/abs/2611.14683

[20] Laidlaw, C., Singhal, S., & Dragan, A. (2025). Correlated proxies: A new definition and improved mitigation for reward hacking. ICLR 2025. https://arxiv.org/abs/2403.03185

[21] Gao, L., Schulman, J., & Hilton, J. (2023). Scaling laws for reward model overoptimization. ICML 2023. https://arxiv.org/abs/2210.10760

[22] Hardt, M., Megiddo, N., Papadimitriou, C., & Wootters, M. (2016). Strategic classification. ITCS 2016, 111-122. https://doi.org/10.1145/2840728.2840730 (arXiv:1506.06980)

[23] Miller, J., Milli, S., & Hardt, M. (2020). Strategic classification is causal modeling in disguise. ICML 2020, PMLR 119, 6917-6926. https://proceedings.mlr.press/v119/miller20b.html

[24] Rosenfeld, E., & Rosenfeld, N. (2023). One-shot strategic classification under unknown costs. arXiv:2311.02761. https://arxiv.org/abs/2311.02761

[25] Lechner, T., Urner, R., & Ben-David, S. (2023). Strategic classification with unknown user manipulations. ICML 2023, PMLR 202, 18714-18732. https://proceedings.mlr.press/v202/lechner23a.html

[26] Kleinberg, J., & Raghavan, M. (2020). How do classifiers induce agents to invest effort strategically? ACM Transactions on Economics and Computation, 8(4), 1-23 (conference version: EC 2019). https://doi.org/10.1145/3417742 (arXiv:1807.05307)

[27] Efthymiou, V., Podimata, C., Sen, D., & Ziani, J. (2025). Incentivizing desirable effort profiles in strategic classification: The role of causality and uncertainty. arXiv:2502.06749. https://arxiv.org/abs/2502.06749

[28] Ebrahimi, R., Vaccaro, K., & Naghizadeh, P. (2025). The double-edged sword of behavioral responses in strategic classification: Theory and user studies. FAccT 2025, 868-886. https://doi.org/10.1145/3715275.3732056 (arXiv:2410.18066)

[29] Eilat, I., & Rosenfeld, N. (2023). Performative recommendation: Diversifying content via strategic incentives. ICML 2023, PMLR 202, 9082-9103. https://proceedings.mlr.press/v202/eilat23a.html

[30] Padmakumar, V., & He, H. (2024). Does writing with language models reduce content diversity? ICLR 2024. https://arxiv.org/abs/2309.05196

[31] Agarwal, D., Naaman, M., & Vashistha, A. (2025). AI suggestions homogenize writing toward Western styles and diminish cultural nuances. CHI 2025, 1-21. https://doi.org/10.1145/3706598.3713564

[32] Doshi, A. R., & Hauser, O. P. (2024). Generative AI enhances individual creativity but reduces the collective diversity of novel content. Science Advances, 10(28), eadn5290. https://doi.org/10.1126/sciadv.adn5290

[33] Dong, M., & Yakura, H. (2026). Human diversity fuels collective creativity that large language models cannot simulate or sustain. arXiv:2607.26899. https://arxiv.org/abs/2607.26899

[34] Chen, Z., & Chan, J. (2024). Large language model in creative work: The role of collaboration modality and user expertise. Management Science, 70(12), 9101-9117. https://doi.org/10.1287/mnsc.2023.03014

[35] Riedl, C., & Bogert, E. (2026). Who benefits from AI? Self-selection, skill gap, and the hidden costs of AI feedback. arXiv:2409.18660 (version 2; version 1, 2024, was titled "Effects of AI feedback on learning, the skill gap, and intellectual diversity"). https://arxiv.org/abs/2409.18660

[36] Inoshita, K., Omura, M., Yamanaka, T., Maeda, G., & Tsuji, K. (2026). Does AI homogenize student thinking? A multi-dimensional analysis of structural convergence in AI-augmented essays. arXiv:2603.21228. https://arxiv.org/abs/2603.21228

[37] Contractor, Z., & Reyes, G. (2026). Experimental evidence on the learning impact of generative AI. arXiv:2607.08849. https://arxiv.org/abs/2607.08849

[38] Sourati, Z., Ziabari, A. S., & Dehghani, M. (2025). The homogenizing effect of large language models on human expression and thought. arXiv:2508.01491. https://arxiv.org/abs/2508.01491

[39] Sourati, Z., Karimi-Malekabadi, F., Ozcan, M., McDaniel, C., Ziabari, A., Trager, J., Tak, A., Chen, M., Morstatter, F., & Dehghani, M. (2026). The shrinking landscape of linguistic diversity in the age of large language models. Nature Human Behaviour. https://doi.org/10.1038/s41562-026-02550-0 (arXiv:2502.11266, first posted 2025)

[40] Tan, M., Nam, H., Subramonyam, H., & Demszky, D. (2026). LLMs and the homogenization of teaching. arXiv:2611.14828 (revised version of a COLM 2026 paper). https://arxiv.org/abs/2611.14828

[41] Jo, N., & Raghavan, M. (2026). Incentives shape how humans co-create with generative AI. arXiv:2604.03529. https://arxiv.org/abs/2604.03529

[42] Grumbach, C., & Park, C. (2026). "Foolish" AI feedback drives innovation by flagging what already exists. Build2Gether project report (web article). https://www.build2gether.foundation/projects/build2gether-ai-sdg-hackathon

[43] Glickman, M., & Sharot, T. (2025). How human-AI feedback loops alter human perceptual, emotional and social judgements. Nature Human Behaviour, 9(2), 345-359. https://doi.org/10.1038/s41562-024-02077-2

[44] Du, L. (2026). Human reinforcement learning from AI feedback: Feedback mechanisms, meta-collaborative monitoring, and identity positioning in long-term human-AI collaboration. SSRN 6928698. https://doi.org/10.2139/ssrn.6928698

[45] Hu, Z., Wang, Y., He, Y., Wu, J., Zhao, Y., Ng, S.-K., Breazeal, C., Luu, A. T., et al. (2026). Rewarding the rare: Uniqueness-aware RL for creative problem solving in LLMs. arXiv:2601.08763. https://arxiv.org/abs/2601.08763

[46] Lanchantin, J., Chen, A., Dhuliawala, S., Yu, P., Weston, J., Sukhbaatar, S., & Kulikov, I. (2025). Diverse preference optimization. arXiv:2501.18101. https://arxiv.org/abs/2501.18101

[47] Bradley, H., Dai, A., Teufel, H., Zhang, J., Oostermeijer, K., Bellagente, M., Clune, J., Stanley, K., et al. (2023). Quality-diversity through AI feedback. arXiv:2310.13032. https://arxiv.org/abs/2310.13032

[48] Lehman, J., & Stanley, K. O. (2011). Abandoning objectives: Evolution through the search for novelty alone. Evolutionary Computation, 19(2), 189-223. https://doi.org/10.1162/EVCO_a_00025

[49] Kim, Y., Chang, Y., Pham, C. M., & Iyyer, M. (2026). Argument collapse: LLMs flatten long-form public debate. EMNLP 2026. https://aclanthology.org/2026.emnlp-main.1039/

[50] Parikh, N., & Boyd, S. (2014). Proximal algorithms. Foundations and Trends in Optimization, 1(3), 127-239. https://doi.org/10.1561/2400000003

[51] Rafailov, R., Sharma, A., Mitchell, E., Ermon, S., Manning, C. D., & Finn, C. (2023). Direct preference optimization: Your language model is secretly a reward model. NeurIPS 2023. https://arxiv.org/abs/2305.18290

[52] Poole-Dayan, E., Wu, J., Sorensen, T., Pei, J., & Bakker, M. A. (2026). Benchmarking Overton pluralism in LLMs. ICLR 2026. https://arxiv.org/abs/2512.01351

[53] Nie, S., Omoomi, K., Flek, L., Zhao, Z., & Welch, C. (2026). PERSPECTRA: A scalable and configurable pluralist benchmark of perspectives from arguments. ICLR 2026. https://arxiv.org/abs/2602.08716

[54] Gao, T., Yen, H., Yu, J., & Chen, D. (2023). Enabling large language models to generate text with citations. EMNLP 2023. https://arxiv.org/abs/2305.14627

[55] Team Olmo (Ettinger, A., Bertsch, A., Kuehl, B., Graham, D., Heineman, D., et al.). (2025). Olmo 3. arXiv:2512.13961. https://arxiv.org/abs/2512.13961

[56] Yang, A., Li, A., Yang, B., Zhang, B., Hui, B., Zheng, B., Yu, B., et al. (2025). Qwen3 technical report. arXiv:2505.09388. https://arxiv.org/abs/2505.09388

[57] Liu, C. Y., Zeng, L., Xiao, Y., He, J., Liu, J., Wang, C., Yan, R., et al. (2025). Skywork-Reward-V2: Scaling preference data curation via human-AI synergy. ICLR 2026. https://arxiv.org/abs/2507.01352

[58] Lambert, N., Morrison, J., Pyatkin, V., Huang, S., Ivison, H., Brahman, F., Miranda, L. J. V., et al. (2024). Tülu 3: Pushing frontiers in open language model post-training. arXiv:2411.15124 (COLM 2025). https://arxiv.org/abs/2411.15124

[59] Kim, S., Suk, J., Longpre, S., Lin, B. Y., Shin, J., Welleck, S., Neubig, G., et al. (2024). Prometheus 2: An open source language model specialized in evaluating other language models. EMNLP 2024. https://arxiv.org/abs/2405.01535

[60] Farkas, R., Vincze, V., Móra, G., Csirik, J., & Szarvas, G. (2010). The CoNLL-2010 shared task: Learning to detect hedges and their scope in natural language text. CoNLL 2010 Shared Task. https://aclanthology.org/W10-3001/

[61] Stab, C., & Gurevych, I. (2017). Parsing argumentation structures in persuasive essays. Computational Linguistics, 43(3). https://aclanthology.org/J17-3005/

[62] Bar-Haim, R., Eden, L., Friedman, R., Kantor, Y., Lahav, D., & Slonim, N. (2020). From arguments to key points: Towards automatic argument summarization. ACL 2020. https://aclanthology.org/2020.acl-main.371/

[63] Friedman, D., & Dieng, A. B. (2022). The Vendi Score: A diversity evaluation metric for machine learning. arXiv:2210.02410. https://arxiv.org/abs/2210.02410

[64] Shao, Z., Wang, P., Zhu, Q., Xu, R., Song, J., Bi, X., Zhang, H., et al. (2024). DeepSeekMath: Pushing the limits of mathematical reasoning in open language models (introduces GRPO). arXiv:2402.03300. https://arxiv.org/abs/2402.03300

[65] Bates, D., Mächler, M., Bolker, B., & Walker, S. (2015). Fitting linear mixed-effects models using lme4. Journal of Statistical Software, 67(1). https://doi.org/10.18637/jss.v067.i01

[66] Ledoit, O., & Wolf, M. (2004). A well-conditioned estimator for large-dimensional covariance matrices. Journal of Multivariate Analysis, 88(2), 365-411. https://doi.org/10.1016/S0047-259X(03)00096-4

[67] Lakens, D. (2017). Equivalence tests: A practical primer for t tests, correlations, and meta-analyses. Social Psychological and Personality Science, 8(4), 355-362. https://doi.org/10.1177/1948550617697177

[68] Gneiting, T., & Raftery, A. E. (2007). Strictly proper scoring rules, prediction, and estimation. Journal of the American Statistical Association, 102(477), 359-378. https://doi.org/10.1198/016214506000001437

[69] Berger, R. L. (1982). Multiparameter hypothesis testing and acceptance sampling. Technometrics, 24(4), 295-300. https://doi.org/10.1080/00401706.1982.10487790

[70] Wallach, H., Desai, M., Cooper, A. F., Wang, A., Atalla, C., Barocas, S., Blodgett, S. L., et al. (2025). Position: Evaluating generative AI systems is a social science measurement challenge. ICML 2025. https://arxiv.org/abs/2502.00561
