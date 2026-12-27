# When does a loss of viewpoint balance look like a gain in diversity?

**Decision.** Develop a measurement paper about whether a diversity score responds equally to equal shifts toward either side of a debate. Retire the causal claim about paraphrase training. Keep campus opinion writing as a test of transfer and measurement stability. There is no validated historical estimate of campus stance diversity here.

## Why the question changed

The old quartet task assumes two positions with two arguments each. It tests whether a score groups them. For studying change, the side counts are precisely what is unknown. In our new test, the fraction of pairs on opposite sides goes from 4/6 to 3/6 in both directions. The count of represented sides stays at two. Each argument in a collection represents a different annotated group. No wording is rewritten. The scorer receives no side labels for the four arguments.

![Sensitivity to majority direction](balance.png)

## What we changed

For each eligible question, draw four distinct groups per side, selecting one argument per group. ArgKP groups are matched key points, which are imperfect proxies for reasons. PERSPECTRUM uses claim-specific perspective clusters, preferring an original wording. Hold one group per side aside. Start with two supporters and two opponents. Create two alternatives, each replacing a single text with a new text from the other side. The original three retained texts in each comparison stay identical. This is a controlled intervention on collection membership. The substituted text also changes its content, which prevents a causal interpretation about stance alone.

For a simulated collection, average the four-text scores across 20 different questions with equal weight. Compare before and after, with half credit for ties. Use the same 20 questions and initial arguments for the two directions. The direction is synchronized across questions to expose systematic errors. A separate control independently chooses the new majority on each question. The variation across assignments is a design feature, not evidence that historical shifts are synchronized.

Each cell below gives the percentage of correct decreases with a support majority followed by an opposition majority. The last column independently randomizes majority direction and reports ordinary distance followed by reference scoring. The 5,000 simulations resample 500 draws per question. They do not give 5,000 independent debates.

| Question set | Encoder | Ordinary | Reference | Nearest reference counts | Centroid distance | Mixed directions, ordinary / reference |
|---|---|---:|---:|---:|---:|---:|
| ArgKP, 29 | MiniLM | 66.3 / 47.2 | 59.8 / 63.8 | 52.4 / 50.6 | 53.6 / 65.1 | 56.4 / 61.8 |
| ArgKP, 29 | MPNet | 72.9 / 55.9 | 71.0 / 73.7 | 64.3 / 59.9 | 63.1 / 72.9 | 64.4 / 72.3 |
| PERSPECTRUM test, 30 | MiniLM | 81.9 / 27.6 | 60.7 / 60.2 | 61.4 / 49.2 | 48.4 / 69.4 | 54.4 / 60.9 |
| PERSPECTRUM test, 30 | MPNet | 86.9 / 27.0 | 64.5 / 64.7 | 69.9 / 47.7 | 50.5 / 71.9 | 58.7 / 64.1 |
| Additional claims, 47 | MiniLM | 59.4 / 47.5 | 53.5 / 54.6 | 54.1 / 48.8 | 50.5 / 55.3 | 53.5 / 53.3 |
| Additional claims, 47 | MPNet | 72.6 / 51.2 | 63.6 / 65.2 | 64.8 / 54.0 | 56.3 / 65.8 | 61.0 / 64.7 |

The additional panel consists of 12 development and 35 training claims from PERSPECTRUM. We excluded normalized perspective overlap with any official test claim and among retained claims. Some material from those splits was inspected during other pilots. This is an internal check. The full-vector test uses no fitted direction. The four-group eligibility rule and underlying group sizes select a subset. The two sentence encoders are related. The results cannot be extrapolated directly to all debates.

## What survived the adversarial review

- **A real aggregate failure on the selected panels.** In PERSPECTRUM test with MPNet, one debate gave 59.5% versus 46.1%, while pooling 20 gave 86.9% versus 27.0%. Omitting any one question gave ranges of 81.9–90.5% and 21.8–33.1%. Randomly choosing the majority direction within the same simulation gave 58.7%. A single grand average conceals the directional sensitivity.
- **Weaker evidence for a general reversal.** On those 30 questions, resampling whole questions gave a descriptive 95% range of −0.0209 to +0.0015 for the mean MPNet cosine-distance drop toward opposition. It includes zero. In the additional panel both encoders again favored support but MPNet reached 51.2% toward opposition. The large below-chance reversal failed to transfer. Support labels depend on the wording and selection of the claim. Reversing a claim's orientation would exchange the labels. No ideological bias is established.
- **A partial remedy with an explicit cost.** A known pair containing one example per side improved the lower of the two direction-specific rates in all six rows, including against nearest-reference counts and centroid distance. On the additional questions that improvement over ordinary distance was 6.0 points for MiniLM and 12.4 points for MPNet. The 10-point requirement failed for MiniLM. The correction can reduce performance for the easier direction. It needs balanced references for each question and cannot simply be deployed on the campus corpus.
- **The one-dimensional story failed its strongest control.** On the original two panels a sentiment-based coordinate with the same reference correction gave 73.5/75.5 and 86.7/87.0 on ArgKP, 77.2/76.4 and 80.5/81.4 on PERSPECTRUM, in MiniLM then MPNet order. These are competitive with the paraphrase coordinate. Removing linear directions associated with VADER, negation and length is diagnostic only. It can remove genuine stance information too. High accuracy could reflect how these datasets elicit evaluations. The earlier linear alignment experiment also failed to improve reason matching consistently.
- **No reliable per-question forecast.** Using disjoint reasons and another encoder to predict which majority is harder produced only 0.73–2.65 points difference in the direct test on 11 and 15 questions. The larger two-group-per-side plug-in test estimates a different quantity and cannot rescue it.

## Derivation and limits

Use half squared Euclidean distance. This is cosine distance on unit vectors. Let u and v be expected distances between distinct groups on the support and opposition sides and b the expected across-side distance. Assume exchangeable draws of groups within each side. Enumerating the six pairs gives

    D22 = (u + v + 4b)/6
    D31 = (3u + 3b)/6
    D13 = (3v + 3b)/6
    D22 − D31 = (b − 2u + v)/6
    D22 − D13 = (b − 2v + u)/6

Thus, if v exceeds u, a shift toward opposition is harder to see in the mean. It reverses the expected sign exactly when 2v > b + u. This identity does not predict which side is more variable, nor how often the sign flips in a sample. Nor does ordinary distance malfunction as a measure of total textual dispersion. The failure arises when it is interpreted as balance.

Let c be the midpoint of one held-out reference vector per side. Use the negative mean of (xᵢ−c)·(xⱼ−c) over distinct pairs in each collection, keeping c fixed across the comparison. Up to a constant, this is the negative off-diagonal linear-kernel MMD² statistic against the reference pair. This equivalence is algebraic. The sampling here is stratified, so a conventional independent two-sample null distribution would not apply.

Let A and B denote expected products of distinct same-side vectors and C the expected product across sides. By exchangeability, the expected centered score of a same-side pair is C − E||c||² on either side. For a cross-side pair it is (A+B)/2 − E||c||². Thus the expected drop in either direction is (A+B−2C)/12. This holds even with sampling without replacement when reference and evaluation slots are exchangeable within sides, extending the initial design note. For independent draws within each side it reduces to the squared distance between side means divided by 12. For finite groups it can be negative. The guarantee concerns equal expectations, not positivity, equal detection rates, perfect recovery or stable behavior under a handpicked reference. Three exhaustive tests over 576 permutations each check the identity and MMD equivalence in [verify.py](verify.py).

## What the college corpus established

We sampled one article per byline within year, 20 per year at Cornell in 2010–2024 and 12 per year at each additional paper in 2016–2021. Each piece had one recorded author and at least 200 words. We used verified articles and review records with restricted metadata flags listed in [material.py](material.py). Our sample is not representative of all writers or all genres. All processing was local with a frozen MiniLM model. No articles were used for training. Only aggregate statistics were saved.

For each opening, compare its distance to the actual ending with its distance to another writer's ending in the same year. Repeat on the next 48 words inward from each edge. Accuracy in percent is averaged by year. Random pairing gives a 50% reference.

| Paper | Articles | Full, edges | Paraphrase axis, edges | Full, interior | Axis, interior |
|---|---:|---:|---:|---:|---:|
| Cornell | 300 | 81.42 | 51.32 | 85.32 | 54.88 |
| Dartmouth | 72 | 90.66 | 54.55 | 91.67 | 53.91 |
| Penn | 72 | 80.68 | 53.54 | 83.21 | 58.96 |
| UT Austin | 72 | 92.68 | 49.62 | 92.42 | 53.54 |

This measures article identity across windows. Topic, genre and style can all help. A good stance coordinate could fail if the opening presents a counterargument. It would be incorrect to call this stance accuracy. In Cornell, the projected mean squared distance changed by +0.00343 for openings and −0.00106 for endings between 2010–14 and 2020–24. The interior versions changed by −0.00088 and +0.00161. Three of those four year-resampling intervals included zero. There is no robust stance trend.

We also appended random Cornell openings to labeled public arguments. On a fixed eight-text panel per question with 400 assignments, the paraphrase coordinate's MiniLM detection of 2+2 versus 3+1 fell from 53.22% to 50.91% on ArgKP and from 57.24% to 50.95% on PERSPECTRUM under varying backgrounds. No inputs were truncated. The target was the stance of the public component only. These unnatural inputs test context sensitivity. They are not proxy labels for student opinions.

## Prior work and the claim worth testing

[Same-side classification](https://aclanthology.org/2021.emnlp-main.795/) addresses agreement and sensitivity to sampling. [Sentiment Is Not Stance](https://www.cambridge.org/core/journals/political-analysis/article/sentiment-is-not-stance-targetaware-opinion-classification-for-political-text-analysis/743A9DD62DF3F2F448E199BDD1C37C8D) explains the target-dependence problem. [Quantification](https://arxiv.org/abs/2011.08091) already distinguishes classification from estimating proportions. [Gretton et al.](https://jmlr.org/papers/v13/gretton12a.html) and [Iyer et al.](https://proceedings.mlr.press/v32/iyer14.html) establish MMD and its application to class proportions. Neither a new distance nor the observation that classification and quantification differ is a credible novelty claim.

The candidate contribution is a directional stress test for opinion diversity under equal known losses, the empirical extent to which aggregating debates can magnify asymmetric errors, and the conditions under which minimal balanced references reduce worst-direction error. A new benchmark must test this before any broad claim.

**Decisive next study.** Freeze the metrics before inspecting a fresh source with natural arguments and multiple claim framings. Balance issue families, compare unrelated encoder families and a target-conditioned stance model, and test both common-majority and mixed shifts at several panel sizes. Compare against sentiment with references, nearest-anchor counts, centroid distance and a conventional quantifier. Make the lower direction-specific detection rate the primary outcome. Hold out reference writers and reasons. Sweep random versus selected references, then replace one reference with a mislabeled example. Require at least a ten-point gain over ordinary distance and a positive gain against the best equally supervised control on fresh sources, with uncertainty clustered by issue family. If only the curated claim convention predicts the gap, narrow the conclusion to that benchmark. If references are unavailable or unstable, drop the deployment claim. A campus application needs independently established question membership, positions and representative references across periods. Without such labels the campus result remains a sensitivity audit.

## Reproduce

From the repository root, run the following with the existing public caches, local MiniLM snapshot, VADER and opinion archive. Each script prints aggregates. Existing outputs are in the corresponding text files. The staged [design log](design.md) records which follow-ups came after seeing earlier outcomes. This is exploratory work, without multiplicity adjustment or a preregistered holdout.

```sh
g=plan/idea_diversity/checks/geometry/review
for script in public college predict asymmetry windows pooled verify transport
do
  VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 .venv/bin/python "$g/$script.py" > "$g/$script.txt" || break
done
.venv/bin/python "$g/plot.py"
```
