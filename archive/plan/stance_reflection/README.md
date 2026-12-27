# Can a search index change sides while all its internal distances stay fixed?

**Recommendation.** Study the alignment between a query and its index as a separate source of viewpoint selection. In this pilot, a one-dimensional change more than doubled MPNet's exposure to the other side while its topic precision moved by 0.04 percentage points. The stronger prediction of a reliable reversal failed. A substantial part of the signal overlaps with sentiment.

The [conference manuscript](../../notes/reference/ICHMS2026_Paper.pdf) measures annual mean pairwise cosine distance in Eq. 1 and Fig. 2. The [overview](../../notes/reference/diversity_of_ideas_analysis.pdf) discusses both sentence weighting and article embeddings. I use Eq. 1 for the motivating statistic and the repo’s separate public argument vectors for the experiment. Neither reference independently establishes how many positions or reasons a region contains. The [existing known-change experiment](../idea_diversity/results/known_change.txt) changes which ideas exist. Here every text, label, query, and within-index similarity stays fixed. Only the alignment used to search the index changes.

## Four bets, ranked by potential to change a researcher's view

**1. Retrieval, representation learning and evaluation.** Reflect every document across one plane learned on other debates while freezing the query vectors. I predicted the system would favor the other side even against same-side arguments with a new reason. Ordinary perturbations can weaken the nearest neighbors. To distinguish that explanation, require a gain over the leading within-question principal component, a sentiment reflection and shuffled training labels, with little topic loss. The result would separate exact preservation of corpus geometry from preservation of which viewpoints a user encounters.

**2. Synthetic post-training data.** Give a model a request for an argument supporting a specified side. Create equal-size pools of valid and invalid completions from ArgKP. Within each prompt, pair each winner exactly once with a loser using either maximum total cosine or a random bijection. The surprising prediction is that close pairs improve coverage of rare reasons on unseen questions even when both response pools and the first full-batch gradient are identical. For standard [DPO](https://arxiv.org/abs/2305.18290) initialized at its reference, the initial logistic multiplier is constant, so the sum of winner gradients minus loser gradients ignores the pairing. Later multipliers depend on the pair. Test a frozen-embedding log-linear policy over candidates first. Match the distributions of lengths and initial reference likelihood gaps. If divergence vanishes with constant pair weights, that implicates evolving margins over response quality or sample order. [What Matters in Data for DPO?](https://arxiv.org/abs/2508.18312) emphasizes chosen quality and [Finding the Sweet Spot](https://arxiv.org/abs/2502.16825) varies reward ranks. The clean contrast here is rewiring alone. I rank it second because an effect on candidate probabilities still needs translation to open generation.

**3. Test-time search.** In a small executable logic task, keep two near-identical partial proofs that currently reach the same answer through different premises. Predict that preserving these two can beat keeping the most distant pair when a later clue invalidates a premise. Cross the late invalidation with a redundant clue. At fixed expansions, lengths, current answer and verifier score, the gain should appear specifically when one route breaks and the other survives. That distinguishes independent premise use from generic diversity. [Chopping Trees](https://arxiv.org/abs/2511.08595) merges similar steps and [answer probing](https://arxiv.org/abs/2608.30345) already looks beyond surface similarity. The sharper question is whether *identical current answers* hide different dependencies on evidence.

**4. Agent memory.** Give an agent the same two valid rules under different scopes, such as weekday and holiday reimbursements. Update just one rule using either a close paraphrase or a lexically distant equivalent. Predict that making the update sound more like the untouched rule reduces accuracy on that rule, even as update recall improves. Replay the identical final query with both original records forcibly supplied. If only restoring the pre-merge record fixes the error after ordinary retrieval of the full surviving store fails, the write operation destroyed the distinction. If supplying the surviving store suffices, blame read-time retrieval. [TEPA](https://arxiv.org/abs/2608.07429) studies same-key revocation and [Useful Memories Become Faulty](https://arxiv.org/abs/2605.12978) studies consolidation failures. The target is collateral loss across independently valid scopes. This is the most incremental bet.

## What the winning experiment adds

[Chang and de Leeuw](https://escholarship.org/uc/item/56j610vg) looked for concentrated linear structure in paired arguments and counterarguments, then learned nonlinear mappings. [Reflection-based Word Attribute Transfer](https://aclanthology.org/2020.acl-srw.8/) already uses reflections for lexical attributes. [Embedding Models for Stance-Aware Argument Retrieval](https://arxiv.org/abs/2608.28283) studies the polarity and relevance tradeoff during contrastive training. [Embeddings for Preferences](https://arxiv.org/abs/2605.08360) distinguishes agreement from semantics. The open empirical question in this comparison is how far **one shared direction learned from other debates** can shift exposure in frozen retrieval while the entire document cosine matrix is invariant and topical relevance stays high. Stance labels identify sides, not which text directly rebuts another. The pilot does not refute the earlier result on paired rebuttals.

### Smallest test and falsifier

Use the cached MPNet and MiniLM matrices in the exact row order of [known_change.load](../idea_diversity/checks/known_change.py). The local combined [ArgKP](https://aclanthology.org/2020.acl-main.371/) [data](https://aclanthology.org/2023.emnlp-industry.46/) give 5,668 unique arguments with one matched key point, 384 key points and 41 debate questions. No new labels, generated text, model calls or campus articles. Two disjoint folds of 20 and 21 questions trade roles. Each test index contains its entire fold. Use each argument as a query and mask only itself for ordinary retrieval.

For each training question take the difference of the two side means, remove the component along the training grand mean and normalize. Take the leading right singular vector u of the stacked contrasts. Reversing the sign of any contrast leaves the fitted axis unchanged. For each index document d use d′ = d − 2u(uᵀd). With unit u this is orthogonal. Reflecting both documents and queries cancels, but changing only the index adds −2(qᵀu)(dᵀu) to each query score. Maximum measured within-index dot-product change was 1.12 × 10⁻¹⁵ or less. That invariance is algebra. Transfer to unseen questions and selective movement of stance are empirical.

The [decision rule](design.md) was written before scoring. For each query compare every opponent against every ally giving a different key point on its question. Average the fraction of opponent wins with ties worth half, first per query, then side, then question. Require both sides to qualify. This leaves 5,570 queries across 40 questions because the nuclear-weapons debate has a single key point on one side. Exposure uses all 5,668 across 41. Intervals resample whole questions 10,000 times with fits held fixed. They describe sensitivity to question mix. The encoders share data.

| Outcome in percent | MPNet | MiniLM |
|---|---:|---:|
| Opponent wins, original → reflected | 40.44 → 50.20 | 45.04 → 48.94 |
| Paired gain in points, 95% interval | +9.76 [7.90, 11.66] | +3.90 [2.84, 5.06] |
| Remove the component without sign reversal, dot score | 44.95 | 46.86 |
| Reflect the leading within-question component | 42.55 | 44.97 |
| Reflect a direction fitted to within-question VADER sentiment | 47.82 | 48.05 |
| Reflect after shuffling side labels by intact key point, 100 draws | 47.01 | 46.62 |
| Same question and opposite side among first five, original → reflected | 12.43 → 27.29 | 20.04 → 27.49 |
| Paired exposure gain in points, 95% interval | +14.86 [12.04, 17.92] | +7.45 [5.95, 9.07] |
| Same question among first five, original → reflected | 96.92 → 96.88 | 96.04 → 95.98 |
| Opposite exposure using the better of PC and sentiment reflections | 22.71 (PC) | 25.15 (sentiment) |

**Verdict.** A reversal required crossing 50% in both encoders. MiniLM missed and MPNet's interval spans 50% [48.75, 51.60]. Retire that prediction. The narrower exposure result clears the 2-point shift and 1-point topic-loss checks. The strongest cheap matched comparison on the primary measure is sentiment. The additional gains over it were +2.38 [1.09, 3.73] and +0.89 [−0.08, 1.89] points. A reliable advantage over sentiment in both encoders remains unproven.

**Secondary readout.** Using only the change in score to rank opponents within a question gave 76.27% and 63.09%. A logistic pair classifier on absolute coordinate differences, cosine and sentiment features gave 69.12% and 57.53%. The analogous score change from the sentiment direction alone gave 72.80% and 61.59%. The paired advantages over that stronger baseline both include zero. The score change is exactly a product of two scalar projections. It does not require two searches or establish a superior general-purpose retriever.

**Exploratory checks.** Removing every same-key-point candidate before search still produced 33.41 → 53.55% and 44.92 → 53.88% opposing exposure. This filter uses gold labels only for diagnosis. Projecting the learned direction off the training directions associated with VADER, explicit negation and log length, then renormalizing, shrank the primary gains to 1.22 and 0.84 points. This can remove genuine stance information too. A clean sentiment-independent stance axis is unsupported. A natural follow-up is a separate benchmark where expression of positive or negative affect is crossed with policy support. The experiment establishes a controlled possibility, not how often natural model updates cause it.

### Reproduce from the repo root

Use the existing environment, local NLTK VADER lexicon and cached matrices. The original matrices have no row identifiers, so reuse of the original loader and ordering is essential. The audit checks the same scores by multiplying the reflected vectors directly.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python plan/stance_reflection/pilot.py
OPENBLAS_NUM_THREADS=1 .venv/bin/python plan/stance_reflection/controls.py
OPENBLAS_NUM_THREADS=1 .venv/bin/python plan/stance_reflection/audit.py
```

[Primary output](run.txt) · [Controls](controls.txt) · [Exposure audit](audit.txt) · [MPNet topic and side rows](mpnet.csv) · [MiniLM topic and side rows](minilm.csv)
