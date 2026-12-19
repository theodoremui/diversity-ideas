# Review record for the November 2026 directions

This record covers proposals [04](../04_time_capsule_campuses/04_time_capsule_campuses.md), [05](../05_merging_erases_local_voices/05_merging_erases_local_voices.md), [06](../06_version_shocks/06_version_shocks.md) and [07](../07_pluralism_paradox/07_pluralism_paradox.md). It explains how they were produced and reviewed, how their novelty and significance scores moved, and what still separates each from a 5. It is an internal review of research plans. It supplies no experimental results and no venue decision.

## How the proposals were produced and reviewed

1. **Choosing directions.** The four directions were chosen to cover different channels by which language models could narrow campus discourse:
   - combining community models (05);
   - model updates spreading into human writing (06);
   - evaluators used as training rewards (07);
   - measuring the net effect against a calibrated counterfactual (04).

   Each was required to differ from proposals 01 to 03 and the [revised routes](../exploration/revised_routes.md).
2. **Drafting.** One agent per direction searched the 2023 to 2026 literature for prior work, opened every reference before citing it, and pulled aggregate examples from the local corpus. It also linked course modules from a verified index of 169 modules from usaaio.guide, the UvA deep learning notebooks, Stanford CS224N and Stanford CS329A. Some drafts include small pilots:
   - the em-dash series in 06;
   - a campus-signature check in 04;
   - toy pooling simulations in 05.
3. **Codex adversarial review, first round.** Codex reviewed the rendered figures (PNG images at true size) for clutter, overlap and caption mismatch, and reviewed each research workflow for untestable hypotheses, confounds, missing controls and overclaiming. Each proposal was revised against every finding, then improved again through at least eight written suggestions for readability and conceptual clarity.
4. **Two strengthening passes.** The goal was to push novelty and significance as close to 5 as the research could honestly support. No direction was dropped or replaced. In the second pass, Codex scored each proposal independently before and after the changes.
5. **Official `codex:adversarial-review`.** A final review of all four proposals and their 32 figures checked identification assumptions, guarantees, figures, links and em-dashes. Its findings, and the correctness issues raised in the scoring reviews, were fixed in a last pass (see below).

## Scores

Codex scores the eventual paper as a strict top-venue area chair would, assuming the plan succeeds (5 means clearly new and field-changing). "Self" is the reviewing agent's own score after the second pass. Both are reported as novelty / significance.

| Proposal | Codex, first draft | Codex, after pass 2 | Self, after pass 2 |
|---|---|---|---|
| 04 Time-capsule campuses | 2 / 2 | 3.5 / 3.5 | 4 / 4 |
| 05 Whose campus survives the merge? | 2 / 3 | 3 / 4 | 3.5 / 4 |
| 06 Version shocks | 2 / 3 | 3.5 / 4 | 3.8 / 4.1 |
| 07 The pluralism paradox | 2 / 3 | 3 / 4 | 3.6 / 4 |

Every proposal gained between one and one and a half points. Most of what remains comes from close prior work that the deeper searches uncovered, not from design flaws.

## What changed in each proposal

**04 Time-capsule campuses.**
- The headline became a generative synthetic control: lookahead-free simulators used as the no-chatbot counterfactual, with a rolling one-semester-ahead permutation test and an AI-equivalent share estimator (a projection onto a spike-in AI-editing fingerprint).
- A scalar collapse "law" was replaced by CollapseCast, a one-step forecast of long-run simulator diversity with an error-amplification bound, registered in advance across three model families and two domains.
- Staggered campus AI-account rollouts and a randomized co-writing study give two further routes to identification. Forecasts for 2027 are deposited before the data arrive.
- An arXiv replication and TimeCapsule-Bench were added. Cynicism outcomes and the agent-interaction factor were cut.

**05 Whose campus survives the merge?**
- The draft largely restated Zaman et al. (2024), so the headline was rebuilt as a pooling theory with derivations:
  - a pooling law with a finite-update remainder;
  - a static-merge leakage ray;
  - a retention-leakage frontier equal to the gate's ROC curve;
  - a federated rounds law.
- From the theory came a method (Pool-Aware Merging) and a pre-merge Endemic Retention Audit, tested on 14 Arabic and Romance language varieties and on 60 public Hugging Face merges.
- Twin-Merging and Split-Merge are matched as baselines with the same abstention rule.

**06 Version shocks.**
- A single linear identification result was replaced by three results with tests:
  - directional identification under monotone editing transforms;
  - an equivalence result showing that one switch cannot separate copying from internalization;
  - a tail pass-through law.
- Campus AI rollouts give institution-side shocks, crossed with the provider's version switches.
- A multi-generation retraining experiment, a donor panel of consented chat exports, and a randomized exposure-reversal study validate the field estimates. arXiv and CC-NEWS replications show breadth.

**07 The pluralism paradox.**
- The headline became that evaluator validity is relative to the policy being optimized. A threshold computed from the policy's own samples forecasts when optimizing an evaluator inflates empty signals faster than substance.
- The forecast is extended to clipped PPO and GRPO updates by a trust-region bound, and to evidence and safety evaluators, not only pluralism.
- It is tested in a production-style open-instruct GRPO pipeline on two model families.
- The human mirror on campus writing was shortened, and the preference-data and cynicism sub-aims were cut.

## What still separates each proposal from a 5

- **04.** Proposition 1 applies conformal counterfactual inference (Chernozhukov, Wüthrich and Zhu 2021). The AI-equivalent share extends corpus-level AI-share estimation (Liang et al. 2024). Longitudinal simulation with time-restricted models has precedent (Time Machine GPT; Cao et al. 2026; SocioVerse2). CollapseCast is the strongest novelty candidate. A 5 would need CollapseCast to hold under shifting real-text distributions and beat flexible baselines, plus a design that identifies one causal effect rather than triangulating three.
- **05.** The phenomenon belongs to Zaman et al. (2024). The curvature remainder extends Wortsman et al. (2022). The shared-plus-routed design overlaps Twin-Merging and Split-Merge. The frontier result is classical decision theory once the reduction holds. A 5 would need a predictive theory for overlapping residuals validated on held-out model families, or a method that beats Split-Merge at matched cost.
- **06.** Yakura et al. (revised 2026) already show human uptake of chatbot vocabulary with a randomized experiment. Geng, Dong and Poibeau (2026) estimate dynamic model mixtures. A 5 would need sharp identification bounds under unknown lags and changing adoption, real post-exposure human writing inside the retraining loop at a second model scale, and evidence that tail loss harms knowledge, not only rare wording.
- **07.** Wang et al. (2026) already forecast RLHF responses to reward-model edits before training, and Laidlaw, Singhal and Dragan (2025) define proxy validity relative to a reference policy. A 5 would need forecasts that separate optimizer-dependent failures Wang et al.'s method cannot distinguish, on held-out optimizers and models, plus a production-scale demonstration.

## Official adversarial review: findings and fixes

Codex's verdict on the figures: all 32 SVGs rendered without material layout defects, every image link resolves, and no em-dash characters were found. It raised seven substantive issues about identification and guarantees. All are listed below with their resolutions.

| Plan | Finding | Resolution |
|---|---|---|
| 04 | Long-horizon calibration reached post-ChatGPT targets, so the claimed 80% band did not hold at long horizons | Origins are eligible at horizon h only if their target falls before November 2022. A table gives eligible origins and attainable coverage per horizon: ChronoGPT 80% falling to 71%, PIT-4B 78% falling to 67%. The headline effect uses 2023 and 2024 only, and Figure 7 shows one labeled band per year |
| 04 | The rollout outcome used other campuses' same-semester articles, so treating one campus changed the untreated controls | Distinctiveness is measured against a fixed reference corpus from January 2020 to November 2022. The no-interference assumption is stated, and a planted-shock simulation checks that untreated outcomes stay unchanged |
| 05 | The leakage-ratio bound ignored a denominator that approaches zero for the merges that erase content | Proposition 3 gives a difference bound, and a ratio bound valid only when the merged home gain exceeds the curvature allowance. E3 tests the difference form |
| 05 | The Aragonese fallback broke the parallel-language control | FLORES+ release 5.0 includes Aragonese (checked on the dataset card). The release is pinned at a fixed commit, and all 14 varieties are joined by sentence ID |
| 06 | Median-zero shocks do not identify the projection average | Separate assumptions: median zero (with a density condition) for the sign test, and conditional mean zero with cross-feature convergence for the average. Codex's counterexample is part of the synthetic benchmark |
| 07 | A finite fourth moment does not give a 95% certificate | The band is presented as an empirical diagnostic with nominal limits, a Bonferroni split and tail warnings, not as a certificate. The counterexample is stated in Section 5.5 |
| 07 | Nucleus sampling breaks the raw-likelihood identities | Forecasts, KL estimates, exact tilts and the band use full-support ancestral sampling (temperature 1, top-p 1). Top-p 0.95 is kept only for labeled behavioral outputs |

The scoring reviews also raised other issues, now fixed:
- **04:** exchangeability is stated as an assumption that the construction makes plausible, with the checks listed. It is no longer claimed "by design".
- **05:** the curvature constant is presented as an estimated bound, not a certificate. The frontier result is scoped to a fixed gate and a linear objective.
- **06:** the sign-concordance condition is made exact, caveats are added on logged exposure and on inferring unaided authorship, and Yakura et al. (2026) and Geng, Dong and Poibeau (2026) are described accurately.
- **07:** Proposition 4 is described as a diagnosis of a completed update. Warning before the next update is a hypothesis it tests, not a guarantee.

### Confirmation review

A second official `codex:adversarial-review` ran after the plans moved to `docs/research-plans`. It confirmed that all seven issues above were fixed, that the 32 figures render without layout defects, that the moved links resolve, and that no em-dashes remain. On closer reading it found five further defects. Each was fixed and checked:

| Plan | Finding | Resolution |
|---|---|---|
| 04 | The AI-equivalent share interval claimed 90% coverage, which its assumptions do not support | Proposition 3 now claims only unbiasedness and a drift bias bound. The interval is an empirical diagnostic calibrated on horizon-matched frozen backtests that include fingerprint-estimation error. Its coverage is tested on blind plants and co-written essays, and the plan notes that eight windows cap any guarantee at 8/9 |
| 04 | The 2027 forecasts needed slots and lengths available only after the crawl | The January and May deposits are now prediction rules. They are applied to slots extracted blind and deposited before any real page is scored, and the plan calls this prospective conditional validation |
| 05 | Gate accuracy was used to bound aggregate retention, which fails when gate errors fall on high-mass contexts | The guarantee is stated for per-context keep shares. Aggregate bounds use mass-weighted gate rates, and leakage is reported against both denominators. Figures 3 and 8 now state their normalization, and E6 tests the counterexample with a planted gate |
| 06 | Adding the gap regressor to the main estimator broke its positive-weight interpretation | Equation (5) is now the one-regressor instrumented projection that Proposition 1 supports. The gap-adjusted fit is kept only under a correctly specified linear model, and the counterexample is part of the benchmark |
| 07 | The penalty threshold assumed a positive covariance | The threshold is applied only when the covariance's lower confidence bound is above zero. Explicit branches cover non-inflating rewards and zero, negative or unstable covariance, and E5's threshold arms follow those branches |

Adversarial review can always find finer points, so a further review would likely find more. The plans now state their guarantees at the strength the stated assumptions support.

Closest prior work flagged by the reviews is cited and differentiated in Section 3 of each plan, and every such reference was re-opened to check it. Each plan's opening box was rewritten or checked so that a newcomer can read it.

## Open items before execution

- **Time-sensitive (06).** The `gpt-5-2025-08-07` API snapshot needed for fingerprints is recorded as shutting down on December 11, 2026, and the GPT-4o snapshots on January 14, 2027. Retired GPT-5.x Instant versions can only be fingerprinted from donated chat exports.
- **Data (all).** Collect 2025 and 2026 opinion pages, and re-scrape Stanford, whose stored bodies are mostly truncated (median 90 characters).
- **Dates to verify (04 and 06).** Campus-wide AI rollout start dates for Princeton, Brown, Stanford and Harvard are listed as month-one coding tasks.
- **Citations.** Many references are 2026 papers that the drafting agents opened and checked. Spot-check them again before any submission.

## November 26, 2026: new rubric and the plan 06 decision

**Rubric.** From this date, plans are scored with [the review rubric](../../../ideas/reviews/review_rubric.md), which follows the official reviewer guidelines of NeurIPS 2026, ICML 2026, ICLR 2026 and ACL Rolling Review. Each criterion is scored from 1 to 5 in half points:
- originality;
- significance;
- technical soundness;
- clarity;
- reproducibility.

The rubric also records the NeurIPS/ICML overall recommendation (1 to 6), the ARR overall assessment and confidence.

It applies the guidelines' rules on concurrent work. Work first made public on or after October 4, 2026 is listed but does not lower originality. The earlier prompt scored only novelty and significance and did not apply that rule, so scores above this section are not directly comparable with those below it.

**Plan 06.** A rewrite of [plan 06](../06_version_shocks/06_version_shocks.md) around a "reservoir principle" scored 3.5 / 3.5 in two rounds under the earlier prompt. The original and the rewrite were then compared blind, each reviewed twice with the new rubric. The table gives means of the two reviews.

| Version | Originality | Significance | Soundness | Clarity | Reproducibility | NeurIPS/ICML overall | ARR overall |
|---|---|---|---|---|---|---|---|
| Original (version shocks) | 4.0 | 3.5 | 2.25 | 4.0 | 3.0 | 3 | 2.5 |
| Rewrite (reservoir principle) | 3.5 | 3.5 | 2.5 | 4.0 | 3.0 | 3 | 2.75 |

The decision rule was set before the reviews: the higher mean of originality plus significance plus soundness wins. The original won, 9.75 to 9.5. It was restored with its eight figures. The rewrite and its figure specifications were retained in the session scratch folder (historical artifact path: `review/10_version_shocks/v2_plan_final.md`, outside this repository).

Soundness is now the binding constraint. The reviewers' main soundness points for plan 06:

**The model equations.**
- Equation (2) conflates direct-use share with exposure.
- The post-lag flatness claim in Proposition 2(d) is false as stated, because baseline trends and mean reversion can still move writing.
- The equilibrium and tail laws need explicit conditions of stationarity and stable parameters.

**Identification.**
- The 2024 switch also changed free-tier access, which violates the sign test's fixed-adoption assumption.
- The fingerprint instrument selects features using the same halves it then uses, so it needs an independent holdout.
- The positive-weight interpretation holds only for the diagonal-weight estimator.

**Bookkeeping.**
- The crossover identifies an intention-to-treat effect, not κ directly.
- The retraining run count does not match its grid.

## November 27, 2026: proposals 01 to 03 revised and completed

The work on this date concentrated on proposals 01 to 03. Their original short reports had the highest rubric scores in the collection: NeurIPS/ICML overall 4 and ARR overall 3.5, against 3 or lower for every full plan.

The short reports went through three versions:
- Two rewrites that spelled out more procedures each scored lower on soundness, so the original texts were kept.
- The originals received only verified corrections of fact.
- Proposal 03 kept its second rewrite, which tied the original and already contained those corrections.

Each proposal then gained a complete version of about 8,000 words with every section of the full plans. One targeted pass answered the specific objections in the complete versions' reviews.

Final scores, each the mean of two blind reviews:

| Proposal | Version | Originality | Significance | Soundness | Clarity | Reproducibility | NeurIPS/ICML overall | ARR overall |
|---|---|---|---|---|---|---|---|---|
| 01 | Short report | 3.5 | 3.5 | 3.5 | 4.5 | 4.0 | 3 | 3.0 |
| 01 | Complete version | 3.25 | 3.25 | 2.5 | 4.5 | 4.0 | 3 | 2.5 |
| 02 | Short report | 3.5 | 3.5 | 3.5 | 4.5 | 4.0 | 4 | 3.5 |
| 02 | Complete version | 3.5 | 3.0 | 3.5 | 4.5 | 4.0 | 3 | 3.0 |
| 03 | Short report | 4.0 | 3.5 | 3.5 | 4.5 | 4.0 | 4 | 3.5 |
| 03 | Complete version | 4.0 | 3.5 | 3.5 | 4.5 | 4.0 | 4 | 3.5 |

The [improvement roadmap](improvement_roadmap.md) explains what these results show and lists the most valuable next steps for each proposal. The full per-criterion roadmaps are in [roadmaps/](improvement_roadmap.md).

The same day:
- Plans 05 and 06 were restored to their last scored versions, after interrupted revisions left them half edited.
- Plan 04 still carries partial edits from an interrupted pass on November 26.
