# Methods

This page describes the completed core experiment. The [frozen rules](protocol.md), [experiment code](experiment.py) and [lock](../../plan/study_optimization/study_q_lock.json) are the authoritative record.

## Inputs

The sample comprises 150 Cornell and 150 UT Austin opinion columns or guest essays, published from 2016 through 2021, with at most one column per recorded writer within each campus. Eligible columns were 400 to 1,200 words. The selection was spread over years, used a fixed random order and excluded columns used in the earlier drafting study.

The researchers reconstructed notes by retaining, in order, sentences with a listed campus name, a number or a date, plus the first sentence of each paragraph. This approximates material a writer might bring to a drafting assistant. The original columns provide source material; no actual writer notes were collected. See the [earlier drafting procedure](history/09_collapse_wild/09_experiments_appendix.md#study-specifications).

Each selected column had at least two qualifying names in its reconstructed notes or headline. A qualifying name appeared on the local-name list but in neither the related nor the unrelated passages shown for that column. This selection is important: results do not describe columns without such names.

## Three drafting conditions

Each of three models received the same headline and notes for each column and generated one draft in each condition:

| Condition | Additional material |
|---|---|
| A: notes only | None |
| C: related passages | Five earlier passages from the same newspaper: three from the prior 24 months and two older, selected using the headline |
| D: unrelated passages | Five passages on other subjects from the same newspaper |

Unrelated passages were matched to related passages as closely as the archive allowed on length, local-name count, newspaper section and recency. They had no content word in common with the headline and were no more similar to the headline and notes than a median candidate paragraph. Both passage conditions used the same neutral introduction. See the [selection rules](protocol.md#material).

The models were Qwen3 4B, Qwen3 8B and Gemma 3 4B, run locally without training. There were 300 × 3 × 3 = 2,700 core drafts. One was cut off by the length limit and included in the analysis.

## Measures and comparisons

**Writer-provided names retained** is the percentage of qualifying names found in the draft. The scorer matches normalized name text; it is not a judgment that a fact was preserved. The headline is part of the input in all three conditions. The name lists are proxies for local relevance, not proof that a name or fact originated with the writer.

**Local-name density** is the number of distinct listed local names per word. For each model, counts and words are summed across columns before the condition ratios are computed. The reported pooled ratios average the three model-specific ratios. They are not the percentage of drafts in which a loss was offset.

The main comparison was C against A: retention had to fall, and the lower end of the 95% interval for the density ratio had to exceed 0.95. Once that test passed, the locked comparison of C against D tested whether related passages were associated with lower retention than the matched unrelated passages. For both, the interval resamples whole columns 10,000 times, separately within each campus, and averages models equally.

The passages differ in topic and content as well as relatedness. The comparison supports a difference between these drafting conditions; it does not establish which feature of the passages caused it. The [overview](README.md#what-remains-open) gives the other limits.
