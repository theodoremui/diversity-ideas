# Can the student opinion corpus support a main-track finding paper?

*Exploration record, 17 December 2026. All numbers come from the validated archive at `data/archive/opinions_2010_2026/current/` (31,276 articles, 11 papers, 2010 to 2026). Analyses dropped articles under 150 words and stripped trailing author bios. Editorial-board pieces were excluded where noted.*

## The question

Can a paper whose main contribution is a trend found in this corpus, using embeddings, topic models or similar tools, reach the ACL 2027 main track? ACL does accept data-analysis papers, and Computational Social Science and Cultural Analytics is a main-track area. Reviewers still expect three things: a finding the NLP community cares about, measures shown to track what they claim, and evidence that generalizes beyond one corpus. This record tests the most plausible trends against those three standards.

## What the corpus shows

| Question | Measure | Result | Verdict |
|---|---|---|---|
| Did LLM style enter student opinion writing? | Rate of 32 LLM-favored words, em-dashes and "it's not just X" per 1,000 words | Marker words rose from 0.48 (2022) to 0.77 (2024), then fell to 0.59 (2026). Em-dashes rose from 3.1 to 4.7 in 2025. "Not just" doubled after 2023 | Real, but already shown in other domains (Geng and Trotta, Findings of ACL 2025; Sourati et al., Nature Human Behaviour 2026). Echoes of Automation (SBP-BRiMS 2025) already covers college papers |
| Did local knowledge collapse after ChatGPT? | Names found almost only in one paper, per 1,000 words | 2.54 in 2022; between 1.93 and 2.43 in 2023 to 2026; 1.89 in 2019 | No break beyond normal year-to-year swings |
| Did campuses become harder to tell apart? | Accuracy of a classifier that predicts the campus from text with capitalized words masked, balanced at 40 articles per campus | 0.46 in 2022; between 0.47 and 0.51 in 2023 to 2026 | No convergence |
| Did topic diversity fall? | Within-campus mean pairwise distance in a word-based space (TF-IDF and SVD, names removed), 40-article draws | Slow decline from 2010 to 2026, a dip in 2021 (COVID), no break at 2023 | The decline predates ChatGPT, as Chang (Scientometrics 2026) reports for other text |
| Did the within-essay "conceptual diversity" used by Moon et al. fall? | Mean pairwise distance between MiniLM sentence embeddings within each article (1,500 articles) | 0.753 (2010 to 2014), 0.725 (2019 to 2022), 0.732 (2023 to 2026) | No post-ChatGPT drop |
| Do LLM-styled articles carry less local content? | Local names per 1,000 words by quintile of an LLM-style index, 2023 to 2026 | Top quintile 1.85, bottom 2.29. Within the same writer the correlation is -0.01 after ChatGPT and -0.03 before it | The gap reflects which writers and topics use the style, not an effect of using it |

## Do the measures track ideas?

Moon et al. (PsyArXiv, version 8, June 2026; 372,793 admissions essays) report that conceptual diversity fell after ChatGPT. Their within-essay measure is the MiniLM sentence-distance metric above. Their between-essay measure is each essay's minimum distance to the others under OpenAI text-embedding-3-large.

**Sentence packaging moves the within-essay metric with no change in content.** The test used 600 pre-ChatGPT articles. Some adjacent sentences were joined, so the words stayed the same but sentences got longer.

| Change | Mean sentence length | Change in metric |
|---|---|---|
| Join 10% of sentence pairs | +10.5% | -0.13 SD |
| Join 25% | +24.6% | -0.30 SD |
| Join 50% | +48.9% | -0.62 SD |
| Join every pair (1,498 articles) | about +100% | -1.50 SD |
| Split clauses at ", and / but / which" and semicolons | -15.6% | +0.30 SD |

Moon et al. report effects of -0.06 to -0.18 SD in their natural experiments. Their robustness tables control for sentence count, and sentence counts did not change in their data (about 34 per essay in every year). So this test shows the metric is sensitive to packaging, but it does not overturn their result. Changes in how sentence length is spread within an essay (fewer very short sentences) remain a possible explanation that they do not control.

**AI editing removed specifics without moving the metrics.** The pilot used 40 pre-ChatGPT articles from 2015 to 2019, sampled across campuses and between 380 and 620 words long. Each was edited by Qwen2.5-3B-Instruct (4-bit, run locally) under two prompts. The table reports paired change divided by the standard deviation of the originals.

| Metric | Grammar-only | "Improve clarity and flow" |
|---|---|---|
| Length in words | -0.30 SD | -1.20 SD |
| Within-essay sentence distance (MiniLM) | -0.06 | -0.01 |
| Within-essay distance, fixed 40-word windows | -0.06 | -0.28 |
| Word-level DSI (BERT-large, layers 6 and 7) | -0.23 | -0.64 |
| Between-essay minimum distance (MiniLM / MPNet) | +0.05 / +0.05 | +0.11 / -0.06 |
| Capitalized names kept | 92% | 83% |
| Numbers kept | 72% | 65% |
| Content words kept | 96% | 73% |

Local names (exclusive to one paper) were kept at 85% under both prompts. National names were kept at 96% (grammar-only) and 89% (improve). That rests on only 47 local names and is not a usable estimate. The pilot is small, the editor is weak, and number retention is inflated by format changes such as "13" to "thirteen". Still, the direction is clear: this editor removed specifics while the diversity metrics stayed flat or moved the opposite way from Moon et al.'s GPT-4.1 results (+0.79 word level, -0.47 sentence level, -0.98 document level).

## Verdict

A paper built only on a trend in this corpus is unlikely to reach the main track. The style trend is already published for other domains and for college papers. The content trends that would make news (local knowledge loss, campus convergence, conceptual homogenization) do not appear. A careful null in one genre, measured with contested metrics, is a Findings or workshop paper at best. The brainstorm's original claims face the same problems. Its diversity index is the same family of embedding dispersion measures shown above to be sensitive to packaging. Its legacy data has the boilerplate problems documented in `docs/plans/acl2027_embedding_proposal.md`. The year-to-year campus mix also shifts (Cornell has about 28 articles from 2015 to 2019).

The corpus is most valuable as long pre- and post-ChatGPT ground truth for a measurement question that matters to NLP. The exploration points to one: **the metrics used to claim homogenization react to packaging, and they miss the loss of specific knowledge.** That is the measurement gap behind proposal 08.

## Recommendation

Fold this into proposal 08 rather than start a separate paper for January.

1. Add a short validity section to 08. Run the packaging test and the standard diversity metrics on the edits 08 already produces, next to 08's reader-QA retention. The expected result: the edits remove local specifics at a measurable rate, while the diversity metrics barely move or move with packaging. This explains why studies built on these metrics have not reported the loss 08 measures. It costs minutes of GPU time.
2. Use the field numbers above as a descriptive appendix. Style moved sharply after 2023, while local density, campus distinctiveness and sentence-level diversity did not. That fits 08's claim that the loss is targeted and invisible to aggregate measures. It is not causal evidence, and 08 should not present it as such.

A standalone measurement paper is possible for a later cycle but faces two contemporaneous critiques that reviewers will see as close: Liu, "Embedding Cosine Measures Text Length Before It Measures Homogenization" (arXiv 2611.21519), and Qiu, Hu, Ding and Underwood, "Revisiting LLM Homogeneity Through a Multidimensional Lens" (arXiv 2611.01549). Its distinct contribution would be content-locked edits of real human text paired with a direct knowledge-retention measure.

## Reproducing

The scripts were written in the session scratchpad, which may be cleared: `corpus.parquet` build, `explore1.py` (style trends), `local.py` (local and national names), `ident.py` (campus identifiability), `disp.py` (word-based dispersion), `panel.py` (within-writer test), `sentlen.py` and `packaging.py` (packaging tests), `polish.py` (MLX editing) and `pilot2.py` (pilot metrics). Each takes under an hour to rebuild from the descriptions above. The pilot's edited texts are derived from archive text and should stay local.
