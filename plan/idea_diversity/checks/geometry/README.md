# Can learning to ignore wording hide disagreement?

**Exploratory result.** A coordinate identified from variation within paraphrase pairs was surprisingly useful for grouping different reasons by stance. Two rival explanations remain competitive. Selecting texts from the same debate may already isolate a shared direction, and a coordinate learned from sentiment also works. I would pursue a predictive test of when invariance training impairs stance comparisons. These pilots do not establish a general tradeoff.

This was a sequence of follow-ups on previously inspected datasets. Each design file records the criterion used at that stage. The 200 repeated draws reuse the same questions. There are no independent replications across draws. No new labels, private article text or new embeddings were used.

## How to read the main experiment

Start with 212 PERSPECTRUM training claims. On each, take one labeled reason on each side with two distinct wordings both marked as paraphrases. This gives 424 pairs. Matching and balancing use the dataset annotations. The direction fitting algorithm never receives a sign for support or opposition. For unit text vectors x and y compute d = (x − y) / ||x − y|| for each pair. The leading eigenvector w of the sum of d dᵀ maximizes the sum of squared differences along w after normalizing the differences. Its sign is immaterial. Each encoder gets its own axis.

Test on 38 ArgKP questions and 58 PERSPECTRUM test questions with at least three eligible reasons per side, withholding two per side for each trial. Represent an ArgKP reason by the mean of two normalized text vectors and a PERSPECTRUM reason by one text vector. Use all three possible partitions of four reasons into two pairs. Choose the partition with largest sum of similarities within pairs. All four reasons enter each partition exactly once, so any similarity term of the form bᵢ + bⱼ cancels. For the coordinate alone the similarity of two reason vectors is (wᵀx)(wᵀy). This is equivalent to sorting on the scalar and pairing adjacent entries. No target labels are needed to score a partition. A random partition succeeds 1/3 of the time. This is a balanced grouping task with known group sizes. It does not predict which side supports the claim.

For the ablation, decompose each original dot product into that scalar product plus the dot product of the perpendicular remainders. No renormalization, so the terms add exactly. The accuracy changes need not add. The sentiment baseline uses the unit direction of the sum of (VADER(x) − VADER(y))(x − y) on the same 424 pairs. The opposing baseline matches the same sentences across opposite sides within each training claim. Random re-pairing breaks topic matching as well as paraphrase matching.

| Corpus and encoder | Full | Coordinate | Remaining dimensions | Sentiment direction | Opposing pairs | Ordinary first PC |
|---|---:|---:|---:|---:|---:|---:|
| ArgKP MiniLM | 50.26 | 56.76 | 46.13 | 63.45 | 59.87 | 35.92 |
| ArgKP MPNet | 67.11 | 79.21 | 55.38 | 80.39 | 85.00 | 41.26 |
| PERSPECTRUM MiniLM | 44.06 | 54.92 | 39.95 | 54.40 | 55.60 | 35.98 |
| PERSPECTRUM MPNet | 47.28 | 58.86 | 40.66 | 54.84 | 58.88 | 37.73 |

Percent correct, equal weight per question. For ArgKP MPNet, the paired question bootstrap range for the coordinate advantage over full similarity is +7.14 to +16.66 percentage points. Versus sentiment it runs from −4.43 to +1.92. These are descriptive 2.5th and 97.5th percentiles, conditional on the training sample and chosen analysis. See [all controls](ablation.txt). The same training source produced the 424 pairs in every comparison. Two encoders from one family give limited evidence of transfer.

## How the idea could fail

1. **Dependence on which wordings we test.** In a second panel we enumerated all 16 ways to choose one of two paraphrases for each of four reasons. On 31 eligible test questions the coordinate beat full similarity by only 3.02 points for MiniLM and 2.62 for MPNet. On 20 dev questions it lost by 8.44 and 1.26 points. The panels differ in question composition. No consistent advantage or loss in robustness follows. [Variant results](variants.txt)
2. **General degradation from changing the geometry.** A regularized linear adapter minimized the squared Frobenius distance from identity plus the sum of squared transformed unit differences. Its unique solution is A = (I + Σ d dᵀ)⁻¹. We normalized the transformed text vectors. The fit is invertible, so only accessibility by cosine is tested. In ArgKP MPNet, grouping accuracy went from 67.11% to 52.83%. Restoring the leading direction's gain to one yielded 74.59%, restoring only the second yielded 53.17%. But a shuffled basis with the same spectrum also hurt accuracy (55.61%). Matching two arguments by reason within a stance fell from 66.72% to 65.95% with the fit. On 31 PERSPECTRUM test questions it went from 89.72% to 89.92%. No consistent gain in reason matching. [Fit results](fit.txt) list stance accuracy, reason accuracy and positive-pair cosine times 100 where available.
3. **Failure to predict harm.** Use one encoder to separate the two training pairs per question by squared alignment with the paraphrase coordinate. Fit the other encoder on each half separately. Low minus high alignment grouping accuracy was +1.79 and −0.40 points for MiniLM, +3.08 and +1.49 for MPNet on ArgKP and PERSPECTRUM respectively. All were below the 5-point screen. [Transfer results](transfer.txt)

## Related tests of the original diversity question

For N unit vectors, the mean distinct-pair cosine distance equals N/(N−1) times (1 − squared norm of their mean). An equivalent decomposition is p times within-question distance plus (1 − p) times across-question distance. Small p alone cannot bound a change in the total. An edit can change both terms.

* **Same losses, different aggregate score.** Put one side of every debate into one collection and its opposite into another. Compare policies for assigning sides across questions. The two collections together use every selected text exactly once and the average within-question score is invariant across policies. Relative to a balanced two-reason reference on ArgKP, MPNet distance fell 0.00046 in expectation under independent fair signs and 0.00892 using signs learned from MiniLM on different reasons. The excess squared centroid shift failed the planned criterion on PERSPECTRUM. [Derivation](design.md) and [results](results.txt)
* **Selection.** Adding a candidate x to unit vectors with sum S maximizes mean pairwise distance when Sᵀx is smallest among the candidates. Hold a focal argument and two candidates fixed, one agreeing for another reason and one opposing. Coordinating the sides included on all other questions changed the opposition choice by 9.45 to 27.06 points in the predicted direction. Removing three directions associated with valence, length and negation reduced the gaps to 1.51 to 6.10. [Choice results](choice.txt)
* **Fixed coverage.** Replace only the background wordings using the 424 paraphrase pairs. For the stance-based rule learn a direction from separate reasons in one encoder. Choose higher and lower projected versions of each pair to form two backgrounds. Orient the comparison by the focal anchor's side and the projection of the training side difference. The same two backgrounds are used for all anchors within a draw. The other encoder scores selection. The signed difference is forward switches minus reverse switches, averaged over both anchor sides. The gaps were 6.81 and 8.97 points for ArgKP and 4.18 and 6.77 for PERSPECTRUM (MiniLM then MPNet). All exceeded the central 95% ranges under 399 random swaps, but one missed the 5-point screen. This is a deliberately coordinated interaction. It gives no estimate of average bias in a deployed system. [Wording results](wording.txt)

## What would move the research forward

1. **Post-training.** Predict which of two equally effective paraphrase training runs will reduce stance accuracy on fresh questions. Match the runs on improvement in reason retrieval, optimization budget and update norm. Separate true pairs from same-topic controls. Require prediction across encoder families and rescue with a protected direction, beating sentiment, negation, length and a generic first-component correction. Discard the claim if generic degradation or cue-based selection does as well.
2. **Context selection.** Test whether the signed cross-question intervention survives a relevance-weighted selector and ordinary editorial pools. Draw uncoordinated, sentiment-matched substitutions with identical coverage and compare their signed changes. Discard the application if it requires selecting on diversity alone.
3. **Evaluation.** Test whether the pattern of agreement changes for identical evidence under two different claims. An evidence ID can be linked to several perspectives, so require a unique reason link for each claim and verify what the label actually measures. A successful model should reverse only when the relation changes. Compare against a claim-only predictor on balanced cases. This tests relational meaning, independent of the first two mechanisms.
4. **Corpus measurement.** Predict the sign and size of aggregate error for new collections using cross-question interactions estimated elsewhere. Hold question counts, losses, and sentiment composition fixed. Reject this if a simple sentiment or support-count rule forecasts equally well.

## Prior work and boundaries

[Earlier work on lexical paraphrases](https://aclanthology.org/W17-4903/) already uses paraphrases to find style dimensions. [Same-side classification](https://aclanthology.org/2021.emnlp-main.795/) has already exposed sampling sensitivity, and [sentiment-based stance models](https://aclanthology.org/2022.coling-1.621/) exploit sentiment transfer. [Embeddings for Preferences](https://arxiv.org/abs/2605.08360) directly studies nuisance correlations and preference geometry. [LESS](https://arxiv.org/abs/2402.04333) selects influential training data using gradients. The distinct proposed contribution would be a reproducible, cross-model prediction and prevention of collateral loss from otherwise useful invariance training. No firstness claim.

[Max-sum diversification](https://arxiv.org/abs/1203.6397) and [exposure fairness in argument retrieval](https://arxiv.org/abs/2108.10442) precede the selection experiments. The precise question here is whether a wording-only change on other claims predictably changes stance coverage at a fixed focal choice. [PERSPECTRUM](https://aclanthology.org/N19-1053/) supplies the grouping and stance annotations. Different claim IDs need not mean independent or unrelated topics.

## Reproduction

From the repo root, using the local environment with VADER and the cached public embeddings used by the existing checks, run each script separately. Inputs and outputs are named in the scripts. The design notes precede each corresponding exploratory step.

```sh
for script in test_geometry choice wording ablation variants fit transfer
do
  OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 .venv/bin/python "plan/idea_diversity/checks/geometry/$script.py"
done
```
