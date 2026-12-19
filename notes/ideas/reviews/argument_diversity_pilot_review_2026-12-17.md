# Argument diversity pilot: review synthesis and January plan (17 December 2026)

This is the synthesis written after three adversarial reviews and three ARR-style judges scored the pilot evidence. The pilot summary is in [argument_diversity_pilot_2026-12-17.md](argument_diversity_pilot_2026-12-17.md). Result numbers refer to the pilot digest; check file names refer to the session scratchpad and to reviewer reruns that may not be kept.

## 1. Recommended framing and expected score

**Pick F1, narrowed (call it F1r).** Working title: "Can diversity metrics see knowledge collapse? Spread, source and partial AI adoption in human argument writing."

The paper is a measurement study for the theme track. Its argument is that the diversity metrics people use to claim or deny homogenization measure how spread out a set of texts is, while knowledge collapse is about where the ideas come from. Under realistic partial adoption, spread barely moves, and whether it rises or falls depends on geometry we can write down in closed form. A brief-conditioned convergence score responds to AI-sourced arguments much more strongly. (For each article, the extractor writes a two-line brief, the issue and the author's position. A reference model lists its top reasons for that brief, and the score is the share of the author's extracted reasons that match one of them.) If the planned checks hold, the score ignores AI polishing and stays at the human level when a model drafts from the writer's own notes. Campus opinion from 2016 to 2026 is the worked example. It supplies real null distributions, a drift-aware bound on AI-sourced arguments, and a cautionary case in which two standard metrics reach opposite verdicts on the same corpus for reasons that have nothing to do with AI.

In the terms of the original request, the new technique is the brief-conditioned convergence score together with the validation protocol around it. The finding is that spread metrics cannot see partial adoption in real human writing, and that the apparent narrowing of the campus idea space is mostly one section change plus a COVID dip.

All three judges reached this pick independently. They scored F1 as written at 3, 3 and 3 overall. The one judge who scored the narrowed version separately gave it 3.5, assuming the must-dos are done, and the other two expected 3 to 3.5 after fixes. F2 got 2 from all three judges, F4 got 2.5 from all three, and F3 got 3, 3 and 2.5. F1r is the only framing whose core claim survived the adversarial reruns, and most of what it needs can be done on cached data or overnight on local hardware.

**On the user's question about a shrinking campus idea space:** the evidence does not support it, either as an AI effect or as a robust narrowing.
- The topic decline is about half one campus. UCSB's within-campus Hill-1 fell from 21.8 in 2022 to 8.7 in 2023 when its feed switched to recurring series and Spanish-language pieces. The other six campuses average -4.8% (corpus_robust_percampus.csv).
- The step comes in 2020, not 2023. km100 reads 54.7 and 56.3 in 2020 and 2021 and is back to 62.0 in 2022, and km200 for 2022 (99.8) is above every pre-2020 year (result 16).
- With writers held fixed and UCSB dropped, the decline is about 3%, it appears in 2020 to 2022, and 2023 to 2026 sits slightly above 2020 to 2022 (result 17, writers.csv).
- Nationalization is +3.5 SD only against the 2019 to 2022 trough, and +0.36 SD against 2013 to 2016 (result 16).
- MPD and Vendi say post-2022 is broader (+1.5 and +1.8 SD). That also contradicts the author's own 2025 MPD-based claim of narrowing (the ACM CI 2025 poster and the November 2025 column), which the paper must cite in the third person and reconcile.

The shrinking story belongs in the paper as a half-page warning, not as the headline.

**Expected ARR overall:**
- **Today:** 2.5, with soundness 2 to 2.5. F1 as written cannot be submitted.
- **After the plan, if the go/no-go on 21 Dec passes:** 3.0 to 3.5, with soundness 3 to 3.5, excitement 3, and originality and significance about 3.5. The most likely outcome is 3.0, a solid Findings paper. It reaches 3.5 (borderline main) if the convergence effect holds in every writer, extractor and reference cell and a second domain is added.
- **If the go/no-go fails:** about 2.5 for a paper on the power table alone. Send it to Findings or a workshop, and do not pivot to F2.

**Why the other framings lose:**
- **F2** collapses under checks on files already on disk, as listed above. Its "AI ruled out" leg has no power: no argument metric at these sizes can tell 0% from 20% adoption, the detector reference is skewed by 2020 to 2021 columns and the campus mix (result 11; without 2020 to 2021 the post mean z goes from -0.27 to about -0.06), and the convergence decline is a topic-wide drift away from a frozen model.
- **F3** adds almost nothing to 08. The pilot's only local-knowledge result (result 8; and 0.00 local claims in AI columns, result 14) is built into the prompts, which strip names and give the model no campus facts. 08 has no results yet.
- **F4** brings every F2 artifact into a paper whose method half rests on 15 columns. Its own method section would also say these metrics cannot support the kind of claim its finding section then makes.

**What has to leave F1 before it is defensible:**
- **The "invert" claim.** Planting the human originals of the same briefs raises MPD by +0.20 to +0.21 SD and Vendi-1 by +0.27 to +0.31, more than the AI columns do. The rise comes from mixing briefs and periods, not from AI text.
- **Volume metrics.** Planting held-out human text alone lowers basis log-det by 0.67 to 0.75 SD, against 1.04 to 1.15 for AI columns, so the effect comes from the PCA basis.
- **kNN coverage.** It is density-dependent and near zero under the plants.
- **The local blind spot.** It is built into the prompts.
- **The 10% prevalence bound.** At the lower 95% bound of the per-column effect (+0.03) it allows about two thirds of columns to be AI-written.
- **"Post-2023 is 1 SD more diverse."** The per-topic MPD placebo spans -1.31 to +3.16 SD, so the observed +1.1 falls inside no-AI variation.

**The arithmetic that sets the paper's scope.** The per-article SD of the cosine-0.7 convergence score is about 0.25 (0.248 in pred_human240.parquet). Each fully AI-written column adds δ, currently +0.20 to +0.30 (result 14), and could be nearer +0.1 for modern models given richer prompts. For a comparison between two periods at 80% power and a two-sided 5% test, the smallest detectable adoption share is roughly 2.8 x 0.25 x sqrt(2/n) / δ:

| Articles per period (n) | δ = 0.25 | δ = 0.10 |
|---|---|---|
| 40 (the pilot's topic cells) | 63% | not detectable |
| 150 | 32% | 81% |
| 500 | 18% | 44% |
| 1,500 | 10% | 26% |
| Whole corpus (about 6,500 post, 11,500 pre) | about 4% | about 11% |

These figures ignore clustering by campus, so the real numbers are larger. Two consequences follow.
- **Nothing in the pilot can see 20% adoption,** including the convergence score. That is why every claim about the field has to be a bound, not a null.
- **The convergence score's real advantage is that it works on every article.** Each article carries its own brief, so the score can use all of the roughly 18,000 articles from 2016 to 2026. Diversity metrics need topic pools and are stuck at tens of articles per cell. At that scale, drift rather than noise becomes the binding limit. In pred270.log, the model's match against other briefs in the same topic falls 0.202, 0.175, 0.138 across early-pre, late-pre and post, which is as large as a 20% adoption effect. So the field result needs an explicit drift model, or it should be reported as not identified.

**The main residual risk** is that reviewers call the power gap obvious, since a score aimed at a known reference should beat a spread statistic (Liang et al. 2024; Pasarkar and Dieng 2023; Hillebrand et al. 2018). The defense has four parts:
1. a closed-form rule that predicts when spread rises or falls, checked against the plants and the corpus;
2. the matched human placebo as a required control, which unmatched plants get wrong;
3. writer, extractor and reference drawn from different model families, plus a "drafted from the student's notes" condition, so the score measures where the arguments came from rather than which model wrote the text;
4. a demonstration that diversity-based designs at published sample sizes cannot tell 0% from 20% adoption.

## 2. Claims: what the paper can say now, and what needs a check first

### Claims supported by existing evidence (state them as pilot results; each lists the check that settles it)

1. **A closed-form rule for mean-distance diversity under mixing.** The claim embeddings are unit vectors, so mean cosine distance is exactly half the mean squared distance. If a share p of the set comes from a second source, MPD falls if and only if tr(S_a) + (1 - p) |mu_h - mu_a|^2 < tr(S_h), where S_h and S_a are the human and AI covariances and mu_h and mu_a their centroids. For small p, the slope is 2(D_ha - D_hh). This is textbook variance decomposition, but used as a stated criterion it turns the per-topic sign flips into predictions. *Check (minutes, cached):* estimate both sides of the inequality per topic from the existing plants (check_abc2.parquet). Show that the predicted sign matches the observed per-topic MPD effects: negative in mental health (AI minus placebo -0.70 SD) and near zero in climate and housing.

2. **Planted-adoption validation needs a matched human placebo.** Planting the human originals of the same briefs through the same pipeline moves MPD and Vendi-1 more than the AI columns do (+0.20 to +0.21 and +0.27 to +0.31 SD). Against that placebo, AI authorship lowers MPD by 0.08 to 0.16 and Vendi-1 by 0.36 to 0.44 (reviewer rerun, check_abc2.py). Any plant that is not matched credits the AI with the effect of swapping in different articles. *Check:* replicate this in the new multi-family plants built from each replaced article's own brief. In that design no brief is swapped, so the placebo is the human original sent through the same extraction path again, in a fresh run. Extraction test-retest agreement is only 41 to 79% (result 5), so this noise has to be present in both arms.

3. **Convergence responds to fully AI-written columns.** Each column adds +0.20 [+0.03, +0.36] against Llama-2 reasons and +0.30 [+0.12, +0.48] against Qwen3 reasons, with 9 wins, 4 ties and 2 losses, and the result survives leaving any one column out (result 14, check_d.py). This must be reported with its weaknesses:
   - one writer family (Llama-2-7b-chat);
   - columns written from the very brief that prompts the reference;
   - Qwen3-4B serving as both extractor and "cross-family" reference;
   - sensitivity to the threshold. With Llama-2 reasons at cosine 0.8, AI columns match *less* than human ones (0.139 against 0.167), while with Qwen3 reasons they match more (0.214 against 0.117).

   *Check:* the go/no-go plant in Section 3.

4. **Almost all of the match is specific to the brief.** At equal reference size (6 reasons from one other brief in the same topic), the cross-brief match is 0.013, against 0.246 for the own brief (check_d.parquet). The pooled cross-brief control in result 7, with 120 references, was inflated by its size, so result 7's statement that "most of what the model predicts is topic-generic" is wrong and must be removed. *Check:* the leakage test. Give the reference the nearest other brief with the same issue and the same side. If that recovers less than about half of the own-brief match, the score is reading article content that leaked through the brief rather than the side's standard arguments.

5. **On the same campus corpus, two standard metric families give opposite verdicts.** Topic Hill-1 is down 10%, while MPD is up 1.5 SD and Vendi 1.8 SD against 2019 to 2022 (result 16). One campus's 2023 section change accounts for roughly half of the Hill decline (UCSB 21.8 to 8.7; the other six average -4.8%). A narrow, distant source, such as Spanish pieces under an English-only encoder, is exactly the case in which rule 1 predicts a rise in MPD while cluster Hill falls. *Check (about 1 hour, cached embeddings):* run language ID, drop UCSB, refit the codebook on a year-balanced sample, and use a block bootstrap over campuses. Then test whether rule 1, estimated on UCSB's post-2023 pieces, predicts the MPD rise.

6. **There is no post-ChatGPT narrowing beyond a COVID-era dip.** This is a negative claim and should be phrased as one. *Check (seconds, writers.csv):* permute periods within campus with blocks of years (judge 1 got p of about 0.02 without blocking, which is optimistic), remove the event clusters (COVID, elections, protest, AI) and renormalize the topic shares.

7. **AI style entered the prose while few columns look fully machine-written.** Marker words went from 0.61 per 1,000 words in 2019 to 2022, to 1.01 in 2024 and 0.72 in 2026 (result 10), and 2.5% of post columns exceed the pre-2023 95th percentile on the detector (result 11). This is descriptive only. *Check (seconds, fdg.parquet):* use campus-specific thresholds with 2020 to 2021 removed from the reference, and bootstrap the share above threshold. If news-section text is available, test whether markers rose more in opinion than in news from the same papers.

### Claims that need a check before they go in (drop any that fail)

- **A. The power table, giving the smallest detectable adoption share for each metric at real cell sizes.** This is the paper's main table. *Decisive check:* plants from three writer families built from each replaced article's own brief, set against the matched human placebo and a campus-stratified permutation null (1,000 permutations), with every metric in one per-topic unit system, for n = 40, 150, 500 and 1,500. *Go criterion:* convergence is at least 1.5 times as sample-efficient as Hill-1 (Chao-Jost, re-clustered) in at least two writer families.

- **B. Convergence measures the source of the arguments, not the prose.** *Decisive checks:*
  - columns a model drafts from the student's own notes (the article's claims and facts) score within ±0.05 of the human level;
  - polish passes an equivalence test with a ±0.05 margin on at least 60 pairs from two polishers, with briefs re-extracted from the polished text.

  One warning from a run the digest does not report: the threshold-free conditional-PMI variant (surprisal.py, surprisal_llama2v.jsonl) gives +0.17 nats for full AI columns (t = 2.9, about 0.55 of the human SD) but -0.19 for polishes (t = -2.2). So polish invariance is not established even in sign under a second scoring rule, and that variant is scored by the writer model itself.

- **C. A drift-aware bound on AI-sourced arguments in campus opinion from 2023 to 2026.** *Decisive checks:*
  - make Llama-2-7b base, prompted few-shot, the primary reference (Llama-2-chat's tuning data run to July 2023), with Llama-2-chat as a robustness check and a post-2023 model as a contrast;
  - run a Min-K% membership probe on 100 pre-2023 and 100 post-2025 columns;
  - adjust for drift with the 2016 to 2022 pre-trend, quarterly placebo cutoffs from 2018 to 2025, a drift control (equal-size cross-brief match or human typicality), campus fixed effects, and issues that appear in every period.

  The bound is the upper limit of the post change divided by the lower limit of δ from the new plant. Today the 270-article estimate is -0.032 [-0.103, +0.038] (pred270.log). If drift swamps the estimate, say the bound is not identified.

- **D. Cluster Hill numbers are moderately sensitive and stable under polish.** At present the effect comes mostly from mental health: at a fixed claim count Hill-1 moves -0.99, against -0.10 in each of the other two topics. *Decisive check:* Chao-Jost Hill with re-clustering, per topic, a bootstrap over columns, and two polishers (the Qwen2.5 and Llama-2 polishes are already on disk).

- **E. The matcher works equally well on AI and human claims.** *Decisive check:* two annotators label 200 claim-reason pairs, stratified by cosine bin and by source. Report kappa against Argument Collapse's 0.61 and 0.80, show that recall does not differ by source, and choose the threshold from these labels before the field run. Also fix matcher.py so it uses true mutual entailment; it currently takes the larger of the two directions.

- **F. "Fewer voices"** (result 17) is outside F1r's scope for January. It needs the archive-completeness audit in Section 4 first, and it is the best lead for a later CSS paper.

### Drop now

Drop the "invert" claim, the volume metrics (or keep them only with a basis fit on held-out years, as a footnote), kNN coverage and the turnover claim, nationalization, the rising between-campus share, the local blind spot, the 10% bound based on a point estimate, "post is 1 SD more diverse", and the topic-narrowing headline. The dose-response null (result 12) goes to the appendix, if anywhere, and only with power measured by injecting known AI columns.

Keep the concession-marker lead out of January. A quick check tonight found that the share of columns with any concession marker falls from 0.133 in 2023 to 2024 to 0.102 in 2025 to 2026 in the 7-campus balanced panel, and it survives dropping UCSB (0.135 to 0.099). But it rests on two years, comes mostly from UCSD (0.265 to 0.039) and UC Davis (0.156 to 0.096), and is measured with a lexicon. Evidence markers fell mostly between 2017 to 2019 and 2020 to 2022 (2.6 to 1.8 per 1,000 words in the same panel), before ChatGPT.

## 3. Day-by-day plan to 4 January

**Ground rules.**
- Archive text and anything derived from it (briefs, claims, notes) stays on machines the author controls: local MLX, or the author's own GPU allocation. No outside APIs for anything built from archive text.
- Freeze a one-page analysis plan before any field result is seen. It should fix the primary outcomes, the drop-UCSB and language-ID rules, the flagged event years (2016, 2020 to 2021, 2023 to 2024), the baselines, the permutation scheme and the go/no-go criteria.

**Model roles.** Keep model families apart across roles, so that at least one cell shares no family at all:

| Role | Models |
|---|---|
| Writers | gpt-oss-20b (open weights and the closest to ChatGPT style), Llama-3.1-8B-Instruct, Mistral-7B-Instruct |
| Extractors | Qwen3-4B (primary); Gemma-3-4B as the second extractor |
| References | Llama-2-7b base, few-shot (primary); OPT-6.7B or a ChronoGPT checkpoint with a 2022 cutoff (third family); Llama-2-chat (robustness); Qwen3-4B (post-2023 contrast) |

The headline cell is gpt-oss, Gemma and OPT (or Chrono), which shares no family across the three roles.

**Go/no-go (end of Mon 21 Dec).** All four must hold:
1. The per-column effect on the brief-specific score (own-brief minus one-other-brief at equal size, with briefs re-extracted from the planted text) has a lower 95% bound above zero for every writer family against the primary reference, and in the headline cell.
2. Columns drafted from the student's notes, and polishes, stay within about ±0.05 of the human level, or at least well below the full-AI effect.
3. Convergence is at least 1.5 times as sample-efficient as Hill-1 in at least two writer families.
4. The nearest same-issue, same-side brief recovers at least half of the own-brief match.

If any of these fails, write the power table alone (spread metrics, the mixture rule, the matched-placebo lesson) for Findings or a workshop.

**Schedule.**

- **Thu 17 Dec (tonight), local overnight.** Start plant generation. For each writer family, write 40 columns per topic (120 per family), each from the replaced post article's own brief with a student-style prompt (headline plus a paraphrase in a student's voice). Add a drafted-from-notes condition for the same articles with two of the families, and polishes of the human originals by two polishers. That is about 850 generations, roughly 6 to 8 hours on the Mac, or under an hour on a GPU.

- **Fri 18 Dec, local CPU on cached data, no generation.**
  - Write and timestamp the analysis plan.
  - Run the campus-stratified permutation nulls and campus-matched draws with a 2016 to 2019 baseline for result 15; put everything in per-topic units.
  - Compute the equal-size cross-brief control and human typicality by period.
  - Do the per-topic trace decomposition for rule 1.
  - Score the existing packaging run (pack30.jsonl) for the appendix. Score the enrich run (reasons_llama2enrich.jsonl) too, but keep that result out of F1r; it belongs to 08 (see Section 5).
  - Compute campus-specific detector thresholds.
  - Run the permutation with year blocks on writers.csv.
  - Overnight: extract all planted texts and their originals (about 1,000) with Qwen3-4B. This also re-extracts every brief, since the extractor returns the issue and position. Run Gemma-3-4B on the full-AI columns and the originals only.

- **Sat 19 Dec, local.**
  - Generate reasons for every re-extracted brief from the primary and third-family references (about 6 hours). Generate reasons from Llama-2-chat and Qwen3 for the full-AI columns and the originals overnight.
  - Run the Min-K% probe on Llama-2 base and on the detector's scorer (about 30 minutes).
  - Friday night and Saturday together come to about 15 to 20 hours of local compute. If the GPU is free before 22 Dec, the same work takes 2 to 3 hours there.

- **Sun 20 Dec, local analysis.**
  - Per-cell effects with a bootstrap over columns, the matched placebo and the leakage test.
  - Hill-1 with Chao-Jost re-clustering, and the table of smallest detectable shares.
  - Draft the annotation sample: 200 claim-reason pairs, stratified by cosine bin and source.

- **Mon 21 Dec.** Make the go/no-go decision. Line up a second annotator. The author labels the first 100 pairs (about 1.5 hours).

- **Tue 22 to Wed 23 Dec, GPU (about 10 to 15 H100-hours).**
  - Extract all roughly 18,000 articles from 2016 to 2026 with Qwen3-4B.
  - Generate primary-reference reasons for every brief, plus the post-2023 contrast.
  - Run Gemma-3-4B on a stratified subset of 300 articles.
  - Locally: run language ID over the whole corpus, flag UCSB and its section change, and refit the year-balanced codebook for the cautionary case.
  - The author finishes the 200 labels. Fix the matcher threshold from the labels before opening the field results.

- **Thu 24 to Sat 26 Dec, light days.**
  - The second annotator labels at least 100 overlapping pairs.
  - Write the introduction and related work. Engage Chang 2026, Liang 2024, Pasarkar and Dieng, Hillebrand, Argument Collapse, Wright et al., Padmakumar and He, and Jo and Raghavan. Cite Gusev, EmbDivBench, Liu and Shu, Qiu et al. and Bekkerman et al. as contemporaneous.
  - Write the method section with rule 1 and the placebo design.

- **Sun 27 to Tue 29 Dec, local analysis.**
  - The field bound: per-article convergence, campus fixed effects, pre-trend, placebo cutoffs and the drift control.
  - The cautionary corpus case: topic Hill against MPD with UCSB and non-English text removed, and rule 1 applied to UCSB.
  - The marker difference-in-differences between opinion and news, if news data arrive.
  - Stretch, only if the go was clean on 21 Dec: a second domain (see Section 4).

- **Wed 30 to Thu 31 Dec.** Write the full draft. Four figures: power curves by metric and n; the per-cell plant table; the field bound with its drift model; the corpus case where the metrics disagree.

- **Fri 1 Jan.** Buffer.

- **Sat 2 Jan.** Run a blind internal review against the rubric and make a fix list.

- **Sun 3 Jan.** Revise. Write the limitations, the ethics statement (student authors; archive text kept local) and the appendix. Fill in the Responsible NLP checklist. Anonymize: describe the corpus generically and cite the 2025 poster in the third person.

- **Mon 4 Jan.** Final pass and submit. AoE is about 4 a.m. Pacific on 5 January, but aim to submit on the evening of the 4th.

**Cut order if time runs short** (cut the first item first):
1. the second domain;
2. full-corpus extraction, falling back to a campus-balanced sample of about 3,000 articles (the convergence score still works per article);
3. the detector and dose-response analyses, which move to the appendix;
4. the cautionary corpus case, reduced to one paragraph and one figure;
5. the second extractor, limited to the planted columns and their originals;
6. annotation, reduced to 120 pairs with 50 double-labeled.

Never cut the matched human placebo, the re-extracted briefs, the base-model reference, the permutation-based table of smallest detectable shares, the drafted-from-notes condition, or some human labels.

## 4. Extra data from the author that would most raise the score

These are ordered by how much each would move soundness.

1. **An archive coverage audit.** For Swarthmore, UT Austin, UCSB, UCSD and Cornell (2019 to 2020), count opinion articles on the outlet's own sitemap or archive pages for three months in each of three eras: about 12 to 15 campus-years in all. This settles whether drops like UT Austin's from 334 articles and 106 writers in 2023 to 203 and 48 in 2024, or Cornell's jump from 22 articles in 2019 to 395 in 2020, are real. It decides whether "fewer voices" can ever be claimed, and whether the field bound's campus weights are trustworthy.

2. **News-section articles from the same papers and years,** even 200 per campus-year. News is a lower-exposure comparison group within the same campus and year, which gives a difference-in-differences for marker words and for convergence. Reviewers in this area expect it: Russell et al. (ACL 2026) found national op-eds 6.4 times more likely than news from the same paper to be flagged.

3. **Stable author IDs and roles:**
   - bylines normalized across years;
   - each piece tagged as staff column, guest op-ed, letter or editorial;
   - class year where printed.

   With these, the strongest available design becomes possible: writers with at least two columns before December 2022 and at least two after (the 2021 to 2024 cohort), compared with themselves. It is immune to campus mix. Concrete ask: how many such bridging writers exist per campus?

4. **A dated log for each paper of site and section changes and events:** CMS migrations, redesigns, new recurring series, language sections, and any AI-use policy or disclosure rule with its adoption date. Section changes like UCSB's could then be flagged before analysis rather than found afterwards. Policy dates also give a second, paper-specific event.

5. **More campuses with continuous coverage from 2016 to 2026.** Post-2023 volume is the binding limit (about 6,500 post articles across all topics). Three to five more high-volume papers with full coverage and separate guest op-ed sections would each add 150 to 400 post articles and more campus clusters for inference.

6. **The data behind the 2025 poster's MPD series,** so it can be rerun on the cleaned archive. The repo notes truncated legacy Stanford bodies and Princeton "Read More" feeds, either of which could have produced that series. The paper has to reconcile its results with that public claim.

7. **For a second domain,** check within an hour whether the Argument Collapse LLM essays (frontier models, op-ed-like genre) are released under a usable license. If they are, they provide frontier-model positives for the plant battery with no generation. ICLR reviews from 2018 to 2026 would be a real-world positive control with documented adoption, but they need a new pipeline. Leave them for camera-ready or the next cycle.

## 5. Relation to proposal 08, and whether it should stay the main submission

F1r and 08 share one thesis: aggregate diversity metrics miss targeted changes. F1r shows this for partial adoption in field data, and 08 for the loss of local facts under editing in controlled experiments. They should stay separate papers.

Folding the pilot into 08 (F3) adds nothing 08 can use. The pilot's local-knowledge numbers come from the prompts. Its field record has the same problem 08's reviewer already raised: it cannot identify even the sign of an effect. Its convergence measure is a different construct from fact retention. To keep the two submissions clearly distinct under ARR's rules on overlapping papers:
- keep every local-claim result (results 8 and 14, and the enrich run) out of F1r;
- keep 08's editing-retention experiments out of F1r;
- if both go in, describe each corpus without author-identifying details.

On whether 08 should remain the main January submission: 08 has the higher ceiling. Its own estimate after revision is 3.5, rising to 4 if models lose more local detail than human editors at the same amount of change. But it has the least done. It has no results, it needs 100 to 130 H100-hours, a human-editor baseline from other genres, WildChat filtering and blinded double annotation, and all of that has to fit inside 18 days over the holidays. F1r already has its core evidence, a cheap go/no-go by 21 December and about 10 to 15 GPU hours of scaling.

My recommendation:
- **F1r is the January paper from this line of work.**
- **08 should stay the main January submission only if** it is already staffed: GPU time secured without taking the 22 to 23 December extraction slot or starving proposal 03, a second annotator lined up, and Study 1 showing a local-versus-general retention gap on a pilot by about 23 December.
- **Otherwise, move 08 to the next ARR cycle** and run Studies 1 to 3 properly in January to March.
- **If proposal 03 also goes in this January,** three papers in 18 days is not realistic, and 08 is the one to defer.
- **If F1r fails its go/no-go,** the January slot goes to 03 (or to 08, if its Study 1 is running by 27 December), not to F2.
