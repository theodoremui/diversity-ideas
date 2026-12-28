# Which Names Survive Retrieval-Augmented Drafting? Implications for Homogenization and Knowledge Collapse

Anonymous ACL submission

## Abstract

When a language model drafts with background from an archive, does it retain fewer of the writer's references even if local-name density holds up? For each of 300 Cornell and UT Austin opinion columns, three small models drafted from the original column title and source excerpts (sentences drawn from the published column). Each model drafted the same column with source excerpts only, with related passages, and with matched unrelated passages. We tracked listed local names in the writer's material that appeared in neither passage set. With related passages, drafts retained 77.8% of those names, compared with 84.1% with source excerpts only, a difference of −6.3 percentage points (95% interval −8.0 to −4.5). Yet the drafts with related passages contained 1.06 times as many distinct listed local names per word (1.02 to 1.10). Retention was also 3.4 points lower than with matched unrelated passages. In this exploratory comparison, counting local names per word favors adding related passages. Tracking the particular references that writers supplied reverses that judgment.

## 1 Introduction

Consider two fictional students writing about wheelchair access. One documents a broken automatic door at Lang Hall. The other describes being unable to board the West Loop Shuttle. Suppose that after receiving earlier reporting, both drafts focus on the Campus Accessibility Committee and omit the incidents. A reader could identify the committee but would have no way to locate the door that needs repair or tell which route left a passenger behind.

*Retrieval-augmented drafting* means finding relevant passages and adding them to the material a language model sees before it drafts. Earlier coverage might explain who can authorize a repair. The student at the door can supply something the archive may lack, such as the building where the problem persists.

Two broader concerns motivate our experiment. *Homogenization* is increasing similarity across writers' outputs, as when both accounts come to focus on the same committee. *Knowledge collapse* is the narrowing over time of what later readers and writers can find and build on. If editors publish the drafts without restoring the incidents, later searches of the newspaper may keep returning the committee and miss both accounts. A subsequent writer who draws on that coverage can add another searchable mention of the committee without ever learning about the door.

Studies of co-writing have found greater similarity across argumentative essays written with InstructGPT ([Padmakumar and He, 2024](https://proceedings.iclr.cc/paper_files/paper/2024/hash/02dec8877fb7c6aa9a79f81661baca7c-Abstract-Conference.html)) and across stories whose writers had access to AI-generated ideas ([Doshi and Hauser, 2024](https://doi.org/10.1126/sciadv.adn5290)). In a model of knowledge collapse, [Peterson (2025)](https://doi.org/10.1007/s00146-024-02173-x) traces how repeatedly choosing a cheaper source of information can narrow a community's knowledge.

Editors evaluating retrieval-assisted Wikipedia-style articles, meanwhile, found that searching from multiple perspectives could broaden an article's coverage ([Shao et al., 2024](https://aclanthology.org/2024.naacl-long.347/)). In historical question answering, [Mahadeshwar et al. (2026)](https://aclanthology.org/2026.lrec-1.53/) found that changing the archival sources shifted the perspectives expressed in answers, even where similarity scores were high. A writer who brings an account of their own poses a further evaluation problem. Holding that account fixed, does adding related coverage change which of its references reach the draft?

We test that step by tracking names that enter the prompt only through the writer's material. Each column supplies the input for drafts with and without archive passages. The paired drafts yield opposite rankings. Adding related passages raises the density of local names, yet fewer of the references specific to the writer's input survive. Testing convergence would require comparing outputs across writers. Testing cumulative loss would require following details through publication into later search results.

## 2 From columns to paired drafts

### 2.1 Reconstructing the writer's input

We selected 150 opinion columns or guest essays each from *The Cornell Daily Sun* and UT Austin's *The Daily Texan*, published in 2016–2021. Eligible pieces had a single recorded author and 400–1,200 words. We excluded house bylines, pieces flagged as satire, and columns used in an earlier drafting study. Within each campus we considered columns in a fixed random order by year, aiming for equal year counts and reallocating unfilled places. We took at most one column per recorded writer per campus so prolific columnists would not dominate the sample.

The writers' working notes were unavailable. We constructed *source excerpts* by taking each paragraph's opening sentence and any sentence containing a listed local name, a number, or a date cue. Each selected sentence appeared once, in its original order. Paragraph openings preserve some of the argument's structure, while the other sentences give the model concrete details to carry forward. After removing recurring column or author prefixes, we used the column title as the archive search query. Every prompt included both the column title and the source excerpts.

### 2.2 Selecting passages and names

We searched earlier news and opinion paragraphs of at least 25 words from the same newspaper. BM25 ranks paragraphs by overlap with the column title, giving more weight to distinctive query terms and adjusting for paragraph length ([Robertson and Zaragoza, 2009](https://doi.org/10.1561/1500000019)). We took the three highest positive scores from the preceding 24 months and the two highest from the older archive. This supplied both recent coverage and historical background. We excluded the target column's own paragraphs and older copies of text in the recent window.

For each related paragraph, we selected one unrelated paragraph from the same newspaper section and time window. Candidates shared no content word with the column title. Their similarity to the title and source excerpts, measured by cosine similarity between word-count vectors weighted by inverse document frequency, had to be at or below the window's median. Matching on length and number of listed local names kept the amount of added text and the opportunities to pick up names comparable. Matching on section and recency reduced differences in editorial context and the age of the reporting. The five controls came from distinct articles outside the related set.

A *qualifying name* is a listed local name in the column title or source excerpts that appears in neither passage set. The lists identify names that recur in campus reporting and refer to the campus or surrounding town (Appendix A). We dropped shorter names contained in another detected input name, then excluded names found in the related passages and barred controls containing any remaining name. Otherwise, a draft could mention Lang Hall simply by copying its name from the background. With this rule, a match identifies a reference the writer supplied even if the model already knows the name. We required five matched pairs of passages and at least two qualifying names. This gives each column multiple references to track and restricts the sample to accounts with local names sufficiently distinct from those in the retrieved coverage.

### 2.3 Three prompts for each model

For the fictional Lang Hall column, a model given *source excerpts only* sees the column title and selected sentences about the door. The prompt for *source excerpts with related passages* adds earlier accessibility coverage, which might describe the committee. The prompt for *source excerpts with matched unrelated passages* pairs the same account of the door with reporting on other subjects, such as student elections. Both passage conditions present the background after the excerpts and invite the model to use it where useful. All three prompts request a full column of about the original length.

Each column serves as its own comparison. Its writer, subject, wording, and qualifying names stay fixed. Comparing the first two prompts captures the change from adding related passages. Comparing the two passage sets asks whether the choice of background matters when both prompts add text. Qwen3 4B, Qwen3 8B, and Gemma 3 4B each produced one draft per condition, giving nine drafts per column. We scored all 2,700 drafts, including the one cut off at the output limit.

## 3 Measuring what survives

**Retention** asks which qualifying names carried forward. Each column has its own list. A name counts once if its words appear consecutively in the draft after normalizing case, accents, punctuation, and possessives. For each model and condition, we sum the number retained across columns and divide by the sum of the column list sizes. A column with five qualifying names contributes five opportunities to the denominator.

**Density** asks how many distinct listed local names appear per word, whatever their source. We count a name once within each draft, averaging the count over local-name lists for that campus and year. For each model and condition, we sum those counts across drafts and divide by the total number of draft body words. Longer drafts contribute more words to this denominator. We divide each model's density with passages by its density with source excerpts only.

Suppose the fictional door account names both Lang Hall and Elm Court, its entrance plaza. Both names qualify. In a 500-word draft that names only these places, retention is two out of two. Suppose another 500-word draft retains Elm Court, drops Lang Hall, and adds the Campus Accessibility Committee and the Facilities Office from the background. If all four names occur on every scoring list and no other names appear, retention falls to one out of two while density rises from two to three distinct names per 500 words.

**Uncertainty and decision rule.** We average model-specific retention rates, differences, and density ratios with equal weight, so a model generating longer drafts has no extra influence on the comparison. In each of 10,000 bootstrap samples we draw 150 columns with replacement within each campus and carry along all nine drafts of each selected column. This preserves the paired comparisons and the campus balance. The 2.5th and 97.5th percentiles of each recomputed statistic give its 95% interval.

Before drafting, we fixed two requirements for concluding that retention fell while density held up. For related passages versus source excerpts only, the retention difference had to have a 95% interval wholly below zero, and the density ratio an interval wholly above 0.95. This floor allows a small decline but requires the interval to exclude a decrease of 5% or more. Only if both criteria held would we interpret the related-versus-unrelated retention contrast. Fixing the margin and order in advance kept the observed results from determining what counted as a divergence.

## 4 Results

| **Drafting condition** | **Retention (%)** | **Retention gap (pp)** | **Density ratio** |
| --- | ---: | ---: | ---: |
| Source excerpts only | 84.1 [82.2, 85.9] | −6.3 [−8.0, −4.5] | 1.00 (reference) |
| Source excerpts with matched unrelated passages | 81.2 [79.3, 83.1] | −3.4 [−5.3, −1.5] | 1.07 [1.04, 1.10] |
| Source excerpts with related passages | 77.8 [75.8, 79.8] | — | 1.06 [1.02, 1.10] |

**Table 1.** Empirical results for 300 columns and three equally weighted models. Every prompt includes the column title. The gap subtracts each comparison condition's retention from retention with related passages, in percentage points (pp). Density ratios use source excerpts only as the reference. Brackets give paired 95% bootstrap intervals.

Adding related passages reduced retention from 84.1% to 77.8% (Table 1). A difference of −6.3 percentage points corresponds to about six fewer names retained for every 100 qualifying names, counting each name separately for each column where it qualifies. The paired interval ranges from 4.5 to 8.0 fewer. Over the same drafts, the density ratio of 1.06 means about 6% more distinct listed names per word. Its interval (1.02 to 1.10) clears both the prespecified floor and 1.00, supporting an increase in pooled density.

With matched unrelated passages, drafts retained 81.2% of qualifying names. Retention with related passages was 3.4 points lower (95% interval −5.3 to −1.5). This second interval also lies below zero. Holding the number of added paragraphs fixed therefore left a measurable retention gap. The aggregate scores leave open whether any particular name replaced another in a given draft. An increase in density in one column and an omission in another can contribute to the same pooled result.

Against source excerpts only, the retention differences were −2.5 points for Qwen3 4B, −8.1 for Qwen3 8B, and −8.3 for Gemma 3 4B. The Qwen3 4B interval included zero (−5.5 to +0.5). Against matched unrelated passages, Gemma's interval also included zero (−4.5 to +2.1). Qwen3 8B had a density ratio of 0.97 (0.93 to 1.01), so the pooled increase did not characterize every model.

## 5 Conclusion

An evaluator scoring these drafting conditions by local names per word would favor adding related passages. An evaluator asking how much of the writer's named material reached the draft would favor source excerpts only. A drafting evaluation can report both scores and identify the source references missing from a draft. An editor could then ask the student whether omitting Lang Hall was deliberate, and whether a reader can still locate the door.

## Limitations

A draft can omit a name yet describe the same place unambiguously, or retain the name while misreporting what happened there. A name familiar to the model can also appear independently of the input. Neither measure establishes factual fidelity, preservation of the writer's argument, or writing quality. Lists derived from recurring news coverage can miss precisely the unfamiliar places or groups a writer introduces. The requirement for two qualifying names further restricts which accounts we can evaluate.

The source excerpts come from edited, published prose. Selecting sentences with names favors details the scorer can detect, and the column title can cue a reference on its own. Working notes and conversations with a writing assistant may supply different information. These exploratory estimates describe two US campus newspapers, three small quantized models, and a single drafting instruction. With one generation per condition for each model and column, we could not estimate variability across repeated generations of the same prompt. The intervals reflect resampling columns within the two campuses, with the models fixed.

The matched passages can still differ in narrative structure, how readily a paragraph fits the writer's argument, or which institutions it names. Word overlap is an imperfect measure of topical relevance. The comparison leaves open why the passages affected the drafts. No writers edited the generated text for this study, and no drafts entered a subsequent round of publication or retrieval.

## Ethical considerations

The newspaper authors wrote for their readers. Attributing a generated omission to a named student would misrepresent who made it. Drafting and scoring used local copies without training models on the articles. We report aggregates and use invented examples throughout. Original articles, source excerpts, individual drafts, and writer-level scores remain local.

OpenAI Codex assisted with literature search, drafted the manuscript from the study materials, and prepared its table and typesetting. Numerical claims were checked against the saved aggregates and methodological descriptions against the frozen protocol and implementation.

## References

Anil R. Doshi and Oliver P. Hauser. 2024. [Generative AI enhances individual creativity but reduces the collective diversity of novel content](https://doi.org/10.1126/sciadv.adn5290). *Science Advances*, 10(28):eadn5290.

Google. 2025. [Model card for Gemma 3, 4B instruction-tuned](https://huggingface.co/google/gemma-3-4b-it).

Ruhi Mahadeshwar, Andreas van Cranenburgh, Tommaso Caselli, and Malvina Nissim. 2026. [Evaluating the impact of source diversity for RAG in historical research](https://aclanthology.org/2026.lrec-1.53/). In *Proceedings of the Fifteenth Language Resources and Evaluation Conference*, pages 716–734, Palma de Mallorca, Spain. ELRA Language Resource Association.

Vishakh Padmakumar and He He. 2024. [Does writing with language models reduce content diversity?](https://proceedings.iclr.cc/paper_files/paper/2024/hash/02dec8877fb7c6aa9a79f81661baca7c-Abstract-Conference.html) In *The Twelfth International Conference on Learning Representations*.

Andrew J. Peterson. 2025. [AI and the problem of knowledge collapse](https://doi.org/10.1007/s00146-024-02173-x). *AI & Society*, 40(5):3249–3269.

Qwen Team. 2025a. [Qwen3-4B-Instruct-2507 model card](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507).

Qwen Team. 2025b. [Qwen3-8B model card](https://huggingface.co/Qwen/Qwen3-8B).

Stephen Robertson and Hugo Zaragoza. 2009. [The probabilistic relevance framework: BM25 and beyond](https://doi.org/10.1561/1500000019). *Foundations and Trends in Information Retrieval*, 3(4):333–389.

Yijia Shao, Yucheng Jiang, Theodore Kanell, Peter Xu, Omar Khattab, and Monica Lam. 2024. [Assisting in writing Wikipedia-like articles from scratch with large language models](https://aclanthology.org/2024.naacl-long.347/). In *Proceedings of the 2024 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies (Volume 1: Long Papers)*, pages 6252–6278, Mexico City, Mexico. Association for Computational Linguistics.

## Appendix A. Replication details

**Local-name lists.** For each campus and year, 40 lists were built from samples of news stories within a three-year window. A candidate had to appear in at least three sampled stories and at least four times as frequently, by document share, as in a smoothed reference collection of opinion pieces from other campuses. A local Qwen3 8B classifier assigned geographic categories. The scorer used campus and town names. Names appearing on at least half the lists formed a yearly consensus list. Sentence selection used the column year's consensus, while passage matching and retention used the union of a campus's consensus lists across years. Density used the 40 lists for the column year individually. It counted normalized sequences of up to six words within scored sentences, excluding headings, tagged end matter, and sentences shorter than three words. Its denominator counted whitespace-delimited words in draft paragraphs after heading removal.

**Matching.** For each related paragraph, we sampled uniformly from the first nonempty pool satisfying the section, recency, lexical, and name-exclusion rules. The successive tolerances for absolute difference in name count and relative difference in word count were (0, 15%), (0, 30%), (1, 30%), and (1, 50%). We excluded columns without a complete set of matches.

**Generation.** We used four-bit MLX versions of Qwen3 4B Instruct 2507, Qwen3 8B with thinking disabled, and Gemma 3 4B instruction-tuned ([Qwen Team, 2025a](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507); [Qwen Team, 2025b](https://huggingface.co/Qwen/Qwen3-8B); [Google, 2025](https://huggingface.co/google/gemma-3-4b-it)). Each single-turn prompt identified the newspaper, gave the original word count rounded to the nearest ten as the target, and requested plain paragraphs without a heading or author biography. Both passage prompts numbered the paragraphs, placed recent coverage first, and instructed the model to use the earlier reporting where useful. Both Qwen models used temperature 0.7, top-*p* 0.80, and top-*k* 20. Gemma used 1.0, 0.95, and 64, respectively. Each model–column–condition combination had a fixed sampling seed. Exact regeneration requires the original archive snapshots, derived name lists, and model checkpoints.
