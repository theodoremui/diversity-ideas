# Which human reasons does a model inherit from its teachers?

**Decision.** After two rounds of adversarial review, the strongest machine learning contribution in this collection is a study of *inheritance*. Post-training data for open models is written and ranked by a small number of teacher models. The proposed paper asks whether the human reasons a student model loses on unseen topics are predicted by its teachers, rather than by a generic sharpening of its own distribution. It combines a revised [Route 01](../01_audited_coverage/01_audited_coverage.md) (observational, released checkpoints) with the causal machinery of [Route 02](../02_causal_redistribution/02_causal_redistribution.md). [Route 03](../03_conditional_arguments/03_conditional_arguments.md) becomes a secondary outcome.

**Headline claim to test.** On topics absent from post-training data, which human reasons a DPO-trained student loses is predicted by the chosen-minus-rejected log-likelihood ratio of the models that generated its preference pairs, and not by sharpening of the starting checkpoint.

## What the review changed

Each revised route was first reviewed on its own, then the revisions were reviewed together. The table records assumptions that did not survive.

| Assumption in the first revision | Finding |
|---|---|
| Preference tuning acts as a power transform of the reference model, and a wording bias at the sequence level shrinks reasons without stock phrasings. | The power-transform account is derived in Verbalized Sampling. The class-level extension is algebraically correct but unusable for long texts: length and per-token entropy dominate it and its Monte Carlo estimator is heavy-tailed. [Zhang et al., §3](https://arxiv.org/abs/2510.01171) |
| Under sharpening, log-odds sensitivity to a changed fact scales by the sharpening exponent. | False at the class level. Differences in how many ways a reason is phrased enter with either sign. |
| A reward model that prefers generic reasons lowers sensitivity to facts. | A preference that ignores the fact shifts both factual conditions equally and cancels from the contrast. |
| Within-context diversity versus responsiveness across contexts is a new distinction. | It is made by maximum-mutual-information decoding and by Kirk et al. Kirk et al. found that RLHF reduced across-input diversity much less than per-input diversity. [Li et al., 2016](https://aclanthology.org/N16-1014/) · [Kirk et al., ICLR 2024](https://arxiv.org/abs/2310.06452) |
| Flattening the tuned model tests whether lost reasons are recoverable. | Under exact sharpening this succeeds by construction. Token temperature is not a sequence-level power, and power samplers mix poorly. [Talwar et al.](https://arxiv.org/html/2610.13653) |
| Tülu 3 is a clean testbed. | Its DPO is length-normalized (reported β = 5, Table 20), so no closed-form optimum applies. GPT-4o *judged* its preference pairs and wrote none of them, so it has no single teacher. Closed APIs cannot score fixed text. [Tülu 3 report](https://arxiv.org/abs/2411.15124) |
| Post-training moves each reason toward the teacher's rate. | DPO follows the chosen-minus-rejected log-ratio. Reasons the strong and weak generators share receive no push. |

## Closest prior work

The mechanism is partly established for a single trait. Blank et al. report that, in the Olmo 3 DPO pipeline, student sycophancy tracks the log-ratio of the chosen and rejected generators' rates across teacher pairs from three families, and that filtering fails because the signal is spread through the data. Tang and Yen report that a teacher's dispositions transfer into students with different base models through neutral distillation data and survive later preference optimization. Karouzos et al. trace diversity loss stage by stage through Olmo 3 and attribute part of it to teacher homogeneity, but state that they cannot determine which perspectives are lost. [Blank et al., 2026](https://arxiv.org/abs/2608.31079) · [Tang and Yen, 2026](https://arxiv.org/abs/2610.18517) · [Karouzos et al., 2026](https://arxiv.org/abs/2604.16027)

Two results argue the opposite. Feuer et al. found that SFT inherits a data generator's style but not its benchmark strengths, and that responses are similar even across models that share no data. Kim et al. found that a shared provider, a shared architecture and higher accuracy each predict correlated errors, which offers a capability-convergence account of homogeneity. [Feuer et al., WildChat-50m](https://arxiv.org/abs/2501.18511) · [Kim et al., ICML 2025](https://arxiv.org/abs/2506.07962) · [Gudibande et al.](https://arxiv.org/abs/2305.15717)

The open question is therefore narrower than "do students inherit from teachers." It is whether inheritance determines *which human perspectives* survive on topics the training data never covered, whether it removes reasons the starting model readily produced, and whether mixing generators restores them.

## Provenance that constrains the design

- **Olmo 3 Think DPO.** Chosen responses come from Qwen3-32B and rejected responses from Qwen3-0.6B. This is the cleanest attribution available.
- **Olmo 3 Instruct DPO.** About 125K pairs follow the same Qwen3 contrast with thinking disabled. About 125K are GPT-4.1-judged best-versus-worst pairs from a pool of roughly 24 models. About 10K are multi-turn. Chosen and rejected lengths differ by at most 100 tokens.
- **Olmo 3 SFT.** Think traces come from QwQ-32B and DeepSeek-R1. Instruct responses were regenerated with GPT-4.1, which cannot score fixed text.
- **Olmo 3 base.** Midtraining already includes instruction data and thinking traces, so the "base" has seen teacher-style text.

Teacher likelihood is therefore measurable for the Qwen3, QwQ and R1 portions only. The observational study uses the Think lineage, or the Qwen3 portion of the Instruct lineage, and the controlled study chooses open teachers.

## Study design

### Step 1. Likelihood pilot on released checkpoints

This step needs no generation and no annotation.

1. Freeze about 40 human reasons from verified op-eds on topics absent from the post-training data. Check absence by searching the open SFT and DPO data for the reason and its paraphrases.
2. For each reason, write several validated, length-matched paraphrases and a **matched null text** for the same brief: a valid argument of the same length and register that gives a different, generic reason. Likelihoods of fixed texts mostly measure fluency and style fit, and likelihood displacement lowers all fixed texts. The within-prompt contrast between a reason and its null removes both effects.
3. Score every contrast under Olmo 3 SFT and DPO, Qwen3-32B and Qwen3-0.6B. Report per-token means, since Olmo 3 DPO is reportedly length-normalized.
4. Regress the student's change, $\Delta_j = [\log\pi_{\mathrm{DPO}} - \log\pi_{\mathrm{SFT}}]$ on the reason-minus-null contrast, on two predictors. The first is the generator contrast $\delta_j = [\log p_{32\mathrm{B}} - \log p_{0.6\mathrm{B}}]$ on the same texts. The second is the sharpening predictor $\log\pi_{\mathrm{SFT}}$.
5. Validate against behavior by checking the rank agreement of $\Delta_j$ with sampled reason frequencies on the common reasons before relying on likelihoods for rare ones.

Assign reasons to "high" and "low" groups using one set of paraphrases and briefs, and measure change on an independent set. Otherwise regression to the mean will move the extreme groups by itself.

**Go/no-go.** Continue if $\delta_j$ predicts $\Delta_j$ beyond $\log\pi_{\mathrm{SFT}}$ on held-out reasons, and if enough reasons fall where the starting model favors a reason that the generator contrast disfavors. These are the cases in which a student would lose a reason it already produced.

### Step 2. Controlled teacher swap

Start every branch from one Olmo 3 7B SFT checkpoint. Train DPO on identical prompts with pairs from two open generator pairs, for example Qwen3-32B/0.6B and gpt-oss-120b/20b. Match quality and length within each pair. Add three controls:

- **Mixed-generator branch.** Half the pairs from each generator pair, at matched divergence from SFT. This is the remedy test: does coverage of human reasons exceed either single-generator branch? Hodel and West report that diversity across models mitigates collapse under recursive training. This branch asks the analogous question for preference data.
- **Random-label branch.** The same texts with randomized winners. It separates the effect of the preference signal from exposure to the texts.
- **Continued SFT on chosen responses only.** Olmo 3 reports a related comparison. Repeating it on the held-out reasons separates the DPO contrast from imitation of the chosen texts.

Compare branches at matched KL divergence from SFT, not at matched step count. Exclude reasons that appear in the training pairs and their close paraphrases from evaluation, because likelihood displacement acts on them directly.

**Sharpening baselines.** Each branch's held-out reason distribution must beat predictions built from the SFT model alone:

- SFT sampled at a token temperature chosen to match the branch's KL;
- SFT reweighted toward high-likelihood text;
- SFT's greedy reason.

A teacher effect is claimed only if the teacher × reason interaction survives these baselines out of sample.

**Falsifier.** A null teacher × reason interaction at matched KL, after the sharpening baselines, falsifies the headline claim.

### Step 3. Cross-base replication

Test whether models with *different* base models that share a generator pair share omissions more than capability-matched models that do not. Ai2 reports that SmolLM3 used a similar Qwen3-32B/0.6B DPO recipe. This has not been checked against SmolLM3's documentation. Compare against capability-matched pairs to address the convergence account of Kim et al.

## Measurement

- **Behavioral coding.** Use the audit design of [Route 01](../01_audited_coverage/01_audited_coverage.md) for sampled outputs. A latent sensitivity/specificity model is identified only with at least three conditionally independent coders or a gold-labelled subsample, so budget one of these.
- **Style confound.** Rewrite outputs into one neutral style before coding reasons. Run a placebo check that restyled SFT outputs receive the same codes.
- **Reasons per answer.** Code any occurrence as well as single-reason answers, since tuned models often pack several considerations into one response. [Lake et al.](https://aclanthology.org/2025.naacl-long.346/)

## What happens to each original route

| Route | Role now | Reason |
|---|---|---|
| [01 · Audited coverage](../01_audited_coverage/01_audited_coverage.md) | Measurement instrument for behavioral claims | As a standalone contribution, the likely result restates Argument Collapse, Artificial Hivemind and Karouzos et al. Likelihood contrasts replace the matcher in the pilot. |
| [02 · Preference training](../02_causal_redistribution/02_causal_redistribution.md) | Causal core, with the generator of the pairs as the main factor | Reversing which reason wins is the expected result. A style-only arm is new as a design, but its likely outcome is "the branch behaves like SFT at a different temperature." It is kept only as a secondary arm. |
| [03 · Conditional arguments](../03_conditional_arguments/03_conditional_arguments.md) | Optional secondary outcome | The framing is covered by MMI, Kirk et al. and the context-reliance literature. The proposed regression of DPO likelihood on SFT's fact-dependent and fact-independent terms produces a spurious "prior override" through attenuation, because the fact-dependent term is the noisier one. It needs independent paraphrase sets as instruments and a non-argument fact control. [Context-parametric inversion](https://arxiv.org/abs/2410.10796) · [Context-DPO](https://aclanthology.org/2025.findings-acl.536/) |

## Risks

- **Novelty.** Blank et al. establish the delta-ratio mechanism for sycophancy. The contribution depends on showing that it determines which perspectives survive on unseen topics, that it removes reasons the student already produced, and that mixing generators restores them. A result confined to topics inside the training data would restate distillation.
- **Overlap of predictors.** The generator contrast and SFT likelihood may be strongly correlated, leaving few reasons where they disagree. The pilot measures this before any training.
- **Off-distribution transfer may be weak.** Transfer across different base models appears weak for subliminal traits. [Cross-base transfer](https://arxiv.org/abs/2609.01091)
- **Human effort.** Validating paraphrases and nulls and gold-labelling outputs remain the binding costs. GPU time is not: the pilot is forward passes, and each 7B DPO branch takes hours.

## Not verified

The reviewers read several 2026 sources only in part:

- Blank et al. and Tang and Yen: findings as summarized by the review.
- Karouzos et al.: final sections not read.
- Springer et al.: body not read.
- arXiv 2609.00925: full text not read.

The following facts were not confirmed:

- Olmo 3's DPO loss and β, which come from a community model card.
- Tülu 3's exact generator pool.
- SmolLM3's recipe.

A reason-level crossing of starting-model and generator preferences was not found in indexed venues. That is not proof that none exists.
