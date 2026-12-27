# What the stance direction changes, and where it fails

**Recommendation.** Treat the direction as a way to change exposure. Its score alone fails when a favorable consequence of refusing a policy is evidence against adoption. The strongest research question is whether retrieval evaluations distinguish disagreement about the policy from different evaluations of the same action. All follow-ups are exploratory. No college data or new human labels were used.

## 1. Improve retrieval without concentrating it on a few documents

In the original two-fold ArgKP protocol each of 5,668 arguments queries the entire held-out fold, excluding itself. The label is whether another argument addresses that topic from the other side. We average equally across sides and questions. Opposing exposure and topical precision are fractions of the five slots. Reach is the fraction of distinct documents on a topic appearing at least once in the results for queries on that topic, averaged over topics. Reasons counts distinct opposing key points per list. These are measures of the retrieval system, not human opinion or persuasiveness.

| Model and policy | Opposing exposure | Topical precision | Reach | Reasons |
|---|---:|---:|---:|---:|
| MPNet cosine | 12.43% | 96.92% | 86.38% | 0.428 |
| MPNet reflection | 27.29% | 96.88% | 83.34% | 0.892 |
| MPNet mean query, score change | 40.03% | 96.98% | 60.19% | 1.127 |
| MPNet opposite sign first | 34.53% | 96.52% | 82.95% | 1.047 |
| MiniLM cosine | 20.04% | 96.04% | 85.20% | 0.703 |
| MiniLM reflection | 27.49% | 95.98% | 83.27% | 0.933 |
| MiniLM mean query, score change | 43.76% | 96.24% | 61.31% | 1.228 |
| MiniLM opposite sign first | 33.81% | 95.43% | 82.42% | 1.061 |

**Why the trade-off occurs.** The score change from reflection is −2(q·u)(d·u). For a fixed nonzero query projection, ranking by it depends only on the sign of the query projection and the order of candidate projections. Every query of the same sign gets the same preferences over any shared candidate set. The highest magnitudes repeatedly win. In the mean-query procedure we retrieve 20 candidates with the mean of the query and its five nearest neighbors, then sort by the change using the original query. This gains 12.74 and 16.27 points over reflection while losing 23.16 and 21.96 points of reach. Even taking the five least similar documents in these 20 returns at least one opponent more often than sorting by score change. Counting slots alone can be misleading.

**A simpler compromise.** After seeing that concentration, we took the raw cosine top 20, prioritized candidates whose projection signs oppose the query's and kept cosine order within each group. No test labels enter either method. This gained 7.24 [4.54, 9.80] and 6.32 [4.21, 8.53] points of exposure over reflection. Compared with the same sign rule using a sentiment direction the margins were 4.83 [1.89, 7.91] and 2.99 [−0.03, 6.13]. MiniLM reverse relevance on the raw shortlist got 36.56% exposure at 94.08% topical precision, below our relevance tolerance. Selection of the sign rule is post hoc. This needs fresh replication. Both policies leave the original vectors intact and change the search rule. Neither is a pure orthogonal reflection. See [all policies](rerank.txt).

## 2. Does the original direction transfer?

Fit on all ArgKP, test on the official [PERSPECTRUM](https://aclanthology.org/N19-1053/) test split. Of 227 claims, 104 had at least two distinct groups on each side, yielding 872 reason slots. Use one wording per group, preferring the first original. For each query, ask how often a different-reason ally loses to an opponent on the same claim. Average equally by side then claim and bootstrap 99 components linked by shared wording. This measures within-claim ranking. A random ranking gives 50%. The small pools cannot validate full-index top-five retrieval. No normalized training argument text matched the external pool, although subject overlap is possible.

| Opponent wins | MPNet | MiniLM |
|---|---:|---:|
| Original cosine | 41.58% | 45.79% |
| Full reflection | 47.43% | 48.50% |
| VADER-based reflection | 46.20% | 47.74% |
| Reverse cosine | 58.42% | 54.21% |
| Score change alone | 65.96% | 61.69% |
| Sentiment score change | 64.56% | 59.51% |
| DeBERTa NLI with claim | 68.61% | 68.61% |
| Equal-rank fusion with NLI | 69.24% | 66.82% |

The original direction transferred relative to cosine (+5.84 [3.78, 8.16] and +2.70 [1.22, 4.37] points). Its gains over sentiment (+1.23 [−0.04, 2.53] and +0.76 [−0.12, 1.66]) fail our stronger criterion. NLI uses extra information and computation. Each argument is the premise and the claim the hypothesis. Rank by negative product of entailment minus contradiction logit margins. Fusion failed to give consistent gains. The corrected axis uses the average of topic-level outer products of side-mean differences among key-point centroids, minus each side's sample covariance divided by the number of reasons, after excluding topics lacking two reasons per side. Its changes were small (+0.40 and +0.32 points). [Design](transfer_design.md) · [Results and alternative wordings](transfer.txt)

**Natural sensitivity check.** In 519 queries on 78 claims where VADER gives both correct and incorrect orderings, compare these conditions within query. The gain from reflection fell from 6.94 to 3.58 points on MPNet and 3.30 to 0.99 on MiniLM when VADER favored the wrong answer. These differences are exploratory. Different candidates can differ in difficulty and this lexicon is an imperfect proxy. [Results](natural.txt)

## 3. Where one score fails

For binary choices and a single stipulated consequence, the sign of the argument is the product of which option is evaluated and whether the consequence is desirable. For a fixed query supporting adoption, compare two candidates about adopting a policy, one reporting a benefit, one a harm. The harm argues against adoption. Change both candidates to discuss rejecting that policy. Now the benefit argues against adoption. An opponent ranker needs to reverse its ordering. No new label is needed under this controlled rule.

Let p be a scalar such as the projection on u. Define g₊ as p(positive outcome) minus p(negative outcome) for adoption, and g₋ as the same difference for rejection. For a fixed query, any score strictly monotone in p with a common orientation for both options, including the isolated reflection change for nonzero query projection, can get both orderings strictly right only if g₊g₋ < 0. If the readout is additive in option and outcome, these gaps are equal and the paired success rate must be zero. This is a necessary condition, not a general impossibility result for embeddings or the full reflected cosine score.

[Initial crossover](crossover.txt) used 576 generated statements. With MPNet, the isolated change achieved 96.88% for same-option comparisons but 3.12% for other-option comparisons. The full reflected score got 71.01% and 25.59%. We then tried to separate option and outcome using two ridge regressions and multiplied their predictions. The [held-out test](factor_test.txt) used 1,152 statements across 12 new policies, four new frame pairs and six new consequence pairs. It has 5,760 paired comparisons sharing these sentences. They are not independent observations. The second test followed inspection of the first.

| Held-out method | Balanced wins | Both variants correct |
|---|---:|---:|
| MPNet original score change | 50.00% | 0.00% |
| MPNet direct stance ridge | 55.71% | 32.27% |
| MPNet product of two ridge outputs | 62.24% | 35.50% |
| MiniLM original score change | 50.02% | 0.36% |
| MiniLM direct stance ridge | 50.09% | 3.04% |
| MiniLM product | 52.27% | 15.47% |
| Claim-aware DeBERTa NLI | 89.41% | 89.41% |

The learned MPNet axis reversed the gap sign on 0 of 288 policy/frame/reason blocks and MiniLM on 2. NLI reversed on all 288, yet sometimes failed to orient the query. The product had extra synthetic factor supervision. NLI used the claim and different pretraining. Template wording, shallow lexical strategies and model family remain confounds. These are controlled consequences, not representative samples of natural dialogue. [Independent checks](verification.txt)

## 4. What would improve a submission

[Kobbe et al.](https://aclanthology.org/2020.emnlp-main.4/) already infer stance from consequences. [SURE](https://aclanthology.org/2026.acl-long.2127/) examines semantic understanding in dense retrieval across model sizes. Focus on whether apparent exposure gains survive the paired option switch and preserve collection reach. For a fresh confirmation, fix the two shortlist policies and paired test, add a modern open retrieval model with a different training objective, and compare against a claim-aware model with the claim masked or shuffled at inference. Use natural arguments from consequences as a separate test of external validity. No claim about all language models or causal mechanisms inside the encoder is warranted.

## Reproduction

Run from the repo root with the existing environment and model snapshots. The original ArgKP matrices and local VADER lexicon are required. The new cache lives in data/derived/stance_reflection. The encoder script checks sampled ArgKP alignment against the local snapshots. Runs use CPU and offline public assets.

```sh
export OPENBLAS_NUM_THREADS=1
for script in encode_transfer nli_transfer transfer natural_check crossover factor_test check_followup rerank
do
  .venv/bin/python "plan/stance_reflection/$script.py" || break
done
```

All intervals are descriptive 95% percentile intervals from 10,000 resamples of whole topics or linked claims, conditional on the fitted models and without multiple-comparison adjustment. Numbers in the text are from unrounded paired differences.
