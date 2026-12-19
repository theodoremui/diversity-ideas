# Argument and idea diversity pilot (17 December 2026)

**Bottom line.** We looked for a loss of argument or idea diversity in campus opinion writing after ChatGPT and did not find one. The pilot did produce a method result with main-track potential. The diversity metrics that published homogenization studies rely on cannot detect realistic partial AI adoption at the sample sizes those studies use. A brief-conditioned convergence score can, because it works on every article separately. Three independent judges scored a paper built on that result at 3 to 3.5 overall, provided a go/no-go experiment passes by 21 December. The "shrinking space of ideas on campus" story did not survive review. What narrowing there is comes mostly from one campus's section change and a COVID dip in 2020 to 2021.

The companion file [argument_diversity_pilot_review_2026-12-17.md](argument_diversity_pilot_review_2026-12-17.md) holds the full review synthesis, the day-by-day plan and the data asks.

## 1. What we set out to test

Earlier work measures homogenization with embedding spread: mean pairwise distance, minimum distance and the Vendi score (Moon et al. on admissions essays; Qian et al. on grant proposals). Kim et al. ("Argument Collapse", EMNLP 2026) show that LLM essays cover few human arguments, but only in a cross-sectional comparison. Wright et al. show that claim-based and cosine-based trends can disagree, but only across model releases. Nobody had asked, with real human writing over time, whether the arguments people make move toward what a model would say, or whether the usual metrics could even see that if it happened. We tested three things:

1. Did argument repertoires in student opinion narrow after ChatGPT?
2. Did students' reasons converge toward the reasons a model gives for the same issue and side?
3. Which diversity metrics can detect a planted, realistic amount of AI adoption, and which ones move when nothing but the prose changes?

## 2. Data and pipeline

- **Corpus.** The validated archive: 30,849 usable articles from 11 campus papers, 2010 to 2026.
- **Argument sample.** 270 articles on three recurring topics: mental health, housing and climate. Of these, 240 were drawn at random from 2016 to 2026 and 30 were the most machine-like post-2023 articles.
- **Extraction.** Qwen3-4B, run locally, extracted each article's issue, position, 2 to 5 reasons (claims), and local, personal-experience and counterargument flags.
- **Reference models.**
  - Llama-2-7b-chat (pretraining data to September 2022) listed its top reasons for each issue and position.
  - Qwen3-4B served as a second reference.
  - We call Llama-2-chat "safe from contamination by the corpus", not "pre-ChatGPT", because its tuning data run to July 2023.
- **AI-written test texts.** Llama-2 wrote 15 columns from pre-2023 briefs and polished 15 others. Qwen2.5-3B polished 40 more.
- **Detector.** Fast-DetectGPT with Qwen2.5-3B as the scorer, run on 605 texts.
- **Topic level.** MiniLM embeddings of title plus first 200 words for every article.

All of this ran locally. No archive text left the machine, and nothing was crawled.

## 3. What holds up

**Extraction is reliable under changes that should not matter.** Joining half of the adjacent sentence pairs leaves 75% of claims matched at cosine 0.7 (92% at 0.6). The flags barely move: personal-experience agreement is 1.00, counterargument 0.93 and local r = 0.90. AI polish changes more: 55% of claims match, and counterargument agreement is 0.82.

**No sign of argument convergence or narrowing after ChatGPT, within the limits of the sample.**
- Llama-2 predictability changed from late pre-ChatGPT (2019 to 2022) to post (2023 to 2026) by +0.003 (95% CI -0.064 to +0.066) on the NLI measure and -0.032 (-0.103 to +0.038) on the cosine measure, the latter with the enrichment set included.
- Repertoire richness, the rate of new argument types and typicality are flat or higher after 2023.
- The pilot cannot tell 0% from about 20% adoption on any measure, so this is a bound, not a null.

**The convergence score responds to AI-written arguments and largely ignores polish.**
- Claims from Llama-2-written columns match the reference reasons more often than claims from their human originals: 0.51 vs 0.31 against Llama-2 and 0.50 vs 0.21 against Qwen3.
- At equal reference size, almost all of the match is specific to the article's own brief: 0.246 for the own brief vs 0.013 for another brief in the same topic.
- Polish leaves the score unchanged: 0.19 vs 0.19.
- Caveats: one writer family, Qwen3 doubling as extractor and reference, and only 15 columns.

**Few columns look fully machine-written.** The detector separates Llama-2-written columns from human ones well (AUC 0.94) but light polish poorly (AUC 0.71 to 0.75). Only 2.5% of 395 post-2023 columns exceed the pre-2023 95th percentile. That figure needs campus-specific thresholds before anyone quotes it. AI style did enter the prose: marker words rose from 0.61 per 1,000 words (2019 to 2022) to 1.01 in 2024, then fell to 0.72 in 2026.

**Detector score does not predict argument content any differently after ChatGPT than before it.** With 269 articles, the change in slope is +0.006 (-0.054 to +0.059) for Llama-2 predictability, and near zero for typicality, local claims and personal experience. The test has little power, so this result belongs in an appendix at most.

**COVID is a natural positive control.** Every topic-level measure detects the 2020 to 2021 narrowing:
- the effective number of topics fell from about 67 to 55;
- novelty against the previous 12 months fell from about 0.48 to 0.45;
- mean pairwise distance, Vendi score and effective rank all dipped.

None of these shows narrowing after ChatGPT. Novelty and the share of novel articles that later resonate are back at or above pre-2020 levels in 2023 to 2025. This answers "your measures have no power in this corpus" at the topic level. It does not answer it at the argument level, where cells are small.

## 4. What did not survive review

An adversarial review (three reviewers, three judges, one synthesis) reran parts of the analysis on cached files. It removed several claims I had made earlier in the evening:

- **"Mean-distance metrics rise under partial AI adoption."** Planting the human originals of the same briefs raises mean pairwise distance and Vendi just as much. The rise comes from mixing briefs, not from AI text. What survives is a closed-form rule for when spread rises or falls under mixing, and the lesson that planted tests need a matched human placebo.
- **"Volume metrics are the most sensitive."** Most of that sensitivity comes from fitting the PCA basis on the very data being measured.
- **"Local claims are the model's blind spot."** Both the extractor and the reason prompt strip names and give the model no campus facts, so the gap is built into the pipeline.
- **"Wholesale AI-written arguments in more than 10% of columns are unlikely."** At the lower bound of the per-column effect, the data allow about two thirds.
- **"Post-2023 argument sets are 1 SD more diverse."** The no-AI placebo varies from -1.3 to +3.2 SD across topics.
- **Corpus "shrinking space of ideas."** The effective number of topics fell about 10% in the pooled 7-campus panel, but:
  - UCSB's 2023 switch to recurring series and Spanish-language pieces explains about half of it;
  - the other six campuses average -4.8%;
  - the step comes in 2020, not 2023;
  - with writers held fixed and UCSB dropped, the decline is about 3%.
- **"Nationalization."** It is +3.5 SD only against the 2019 to 2022 trough, and +0.36 SD against 2013 to 2016.
- **"Fewer voices."** Writer counts track how much the archive captured, so this needs a coverage audit first.
- **"Evidence citation fell 40%."** This is mostly an AP style artifact (the switch from "percent" to "%").

## 5. New angles tried, and what they showed

- **Dialogic engagement.** The share of columns with any concession phrase ("critics argue", "to be sure", "on the other hand") was 16% from 2013 to 2022 and 11.7% in 2023 to 2026. It fell at 9 of 11 campuses. AI-written text goes the other way: Llama-2 columns use these phrases about seven times as often as their human originals. This is a lead, not a claim: it rests on a lexicon, most of the drop is in 2025 to 2026, and two campuses drive it. Full-corpus extraction of the counterargument flag would test it properly.
- **Moral framing.** Harm and safety language spiked in 2020 to 2021 and returned to baseline, which points to COVID rather than a lasting rise of "safetyism". Free-speech language rose in 2024 to 2025. The overall range of framing is flat.
- **Concept creep.** We measured the spread of usage contexts for "harm", "trauma", "violence" and "safe". It is flat from 2010 to 2026.
- **Conformity to the house view.** Columns became more similar to their own paper's editorials relative to other campuses' editorials: the gap was about 0.03 before 2019 and 0.05 to 0.07 after. This is suggestive, but it has the same ratio and composition problems as the between-campus share.
- **Conditional idea surprisal.** This is a threshold-free alternative to generate-and-match: the pointwise mutual information of a claim given its issue and side. AI-written columns score +0.17 nats per token above their human originals (about 0.55 SD), but polish moves the score -0.19. It is weaker than generate-and-match and not robust to polish, so we dropped it.

## 6. Novelty against the literature (checked by web search)

- **Detector score as a dose, measured against the pre-ChatGPT slope.** Partly anticipated in design: Knight and Bart 2023 (reviews); Yan and Ni, arXiv 2604.14126 (citations). New only when the outcome is argument content.
- **A frozen pre-cutoff model as the reference.** Partly anticipated at the token level: Chang, Scientometrics 2026, with GPT-2 and OPT, 2014 to 2024. New when the unit is a claim, conditioned on the issue and side.
- **Planted partial adoption showing which diversity metrics can see it.** The gap holds, though it is narrow. Precedents in spirit: Hillebrand et al. 2018 (richness misses turnover), Pasarkar and Dieng 2023, and Tevet and Berant 2021.
- **Contemporaneous work** (first public after 4 October 2026, so cite it but it does not count against novelty): Gusev 2611.26286, Schindler et al. 2612.18410, Liu and Shu 2611.21519, Qiu et al. 2611.01549.

## 7. Framings and recommendation

Scores from three independent ARR-style judges (overall, 1 to 5):

| Framing | Overall | Note |
|---|---|---|
| F1r: "Can diversity metrics see knowledge collapse?" A power study under planted partial adoption, with the convergence score and campus opinion as a worked example | 3 to 3.5 | Unanimous pick; 3.5 needs the go/no-go to pass in every writer, extractor and reference cell |
| F1 as first written | 3 | Contained the claims listed in Section 4 |
| F3: fold into proposal 08 | 2.5 to 3 | Adds little to 08; its local results are built into the prompts |
| F4: method plus campus trends | 2.5 | Takes on every weakness of the campus claims |
| F2: "Narrowing without machines" (campus trend paper) | 2 | Falls apart on files already on disk |

**Recommendation.** If any of this line goes to January, it should be F1r. The headline is not "we found collapse". It is that the metrics the field uses to claim or deny homogenization cannot see partial adoption in real human writing, and that a per-article, brief-conditioned convergence score can, with a validated protocol around it. Its real advantage is scale: every article carries its own brief, so the score can use all of the roughly 18,000 articles from 2016 to 2026. Diversity metrics are stuck at tens of articles per topic cell.

**Go/no-go by Monday 21 December.** All four must hold:
1. The per-column convergence effect stays above zero at its lower 95% bound for every writer family. Writers: gpt-oss-20b, Llama-3.1-8B, Mistral-7B. Primary reference: Llama-2-7b base, prompted few-shot. Briefs are re-extracted from each planted text.
2. Columns drafted from the student's own notes, and AI polishes, stay near the human level.
3. Convergence is at least 1.5 times as sample-efficient as Hill-1 in two writer families.
4. The nearest same-issue, same-side brief recovers at least half of the own-brief match, which rules out leakage through the brief.

The plant generation takes 6 to 8 hours locally or under an hour on a GPU. If the go/no-go fails, the power table alone is a Findings or workshop paper.

## 8. Relation to proposals 08 and 03

F1r and 08 share a thesis: aggregate diversity metrics miss targeted changes. They should stay separate papers. 08 has the higher ceiling but no results yet, and needs about 100 to 130 H100-hours plus annotation. F1r has its core evidence and needs about 10 to 15 H100-hours to scale. Three submissions in 18 days is not realistic. If 03 also goes in this January, 08 is the one to defer. If F1r fails its go/no-go, the slot goes to 03 or 08, not to a campus-trend paper.

One reconciliation is needed. The 2025 ACM Collective Intelligence paper (Mui and Mui) reported narrowing discourse. In this archive, mean pairwise distance and Vendi say post-2022 writing is broader, while topic Hill numbers say slightly narrower. The new paper must cite the 2025 result in the third person and explain the difference. Metric choice, the years compared and the legacy-data problems (truncated Stanford bodies, Princeton "Read More" feeds) are the likely reasons.

## 9. Data that would help (no crawling was done)

In order of value:
1. **An archive coverage audit** for about 12 to 15 campus-years: Swarthmore, UT Austin, UCSB, UCSD, and Cornell 2019 to 2020.
2. **News-section articles from the same papers and years.** News gives a lower-exposure comparison group within each paper.
3. **Normalized author IDs and roles.** These allow a within-writer design on writers who published both before and after December 2022.
4. **A dated log of section, CMS and AI-policy changes** for each paper.
5. **Three to five more campuses with continuous coverage from 2016 to 2026.**
6. **The data behind the 2025 MPD series**, so it can be rerun on the cleaned archive.

## 10. Files

The scripts and outputs are in the session scratchpad at /private/tmp/claude-501/s/686124080348/scratchpad/argdiv. The scratchpad is temporary, so copy anything worth keeping. Key files:
- `digest.md`: all 25 numbered results;
- `metrics.py`: the metric battery;
- `predictability.py`, `planted.py`, `planted2.py`: the convergence score and plants;
- `fastdet.py`, `dose.py`: detector and dose response;
- `corpus_space.py`, `corpus_robust.py`, `writers.py`, `corpus_new.py`, `resonance.py`: topic-level and corpus-wide analyses;
- `surprisal.py`: the PMI variant;
- `novelty.json`, `review_framing.json`: the literature and review outputs.

Models are cached on the external drive at /Volumes/TheodoreMui/hf_cache. Pilot texts derived from the archive stay local.
