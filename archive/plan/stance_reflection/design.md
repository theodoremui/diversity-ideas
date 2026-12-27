# Can an unchanged index retrieve the other side?

Exploratory decision rule written before running this pilot. No formal preregistration.
Use the two saved ArgKP matrices and the exact row builder from known_change.py.
Split the sorted 41 topics into two shuffled halves with NumPy seed 20261227. Train on one half and test on the other, then swap. All vectors from a test half share one transformation. Do not fit on held-out text or use its topic for ranking.

Learn one unit vector u per fold by taking the leading right singular vector of the matrix of normalized pro-minus-con topic centroid differences after projecting out the training mean. Swapping pro and con within any training topic leaves the solution unchanged up to sign. Reflect only the indexed documents by subtracting twice their projection onto u. Check the complete within-index Gram matrix and verify that reflecting both sides cancels.

Primary outcome is how often an opposite-side candidate beats a same-side candidate giving a different reason, both on the query's question. Average uniformly over opponents and allies per query, then queries per side, sides per topic and topics. Omit queries without both options. Raw cosine is the reference. A reversal needs raw below 50% and reflected above 50% in both encoders. A shift of less than 2 percentage points or failure to beat a reflection learned from within-topic VADER sentiment or the dominant within-topic PC weakens the claim of specific control. Compare with erasing the same component, whole-key-point shuffles and a supervised pair reranker. Also check top-five topic and opposite-side retrieval over the entire test half, excluding self only. Losing more than 1 percentage point of topical precision fails the selectivity check.

Secondary readout isolates the score change alone. Does the intervention identify opponents even if it cannot outweigh original cosine? Compare with sentiment and supervised pair scores. Sensitivity intervals resample topics, keeping fits fixed. The claim concerns stance, not direct rebuttal or truth.
