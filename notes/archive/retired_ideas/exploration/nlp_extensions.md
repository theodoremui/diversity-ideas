# Beyond homogenization: which general NLP directions does the campus opinion corpus open up?

**Decision.** We looked for NLP research that grows out of the [brainstorm](../reference/acl_2027_brainstorm.pdf) and its published version, *Mapping Collective Cynicism* ([Mui and Mui, ACM Collective Intelligence 2025](https://ci.acm.org/2025/wp-content/uploads/91-Mui-.pdf)), but is not about homogenization. The process had five steps:
1. We swept all 29 areas of the [ACL 2027 call for papers](https://2027.aclweb.org/calls/main/).
2. We ran two quick corpus pilots.
3. We wrote 12 one-page pitches outside the homogenization theme.
4. A strict Codex area chair scored each pitch after searching the literature through November 26, 2026. This was the same rubric used for the homogenization pitches, where the best scored 4.0 on novelty and 4.0 on significance.
5. We merged the strongest pitches with what their reviewers asked for, and scored the merges.

Three directions came out on top:

1. **Unpublishing in the age of LLMs** (ethics and privacy; novelty 4.0, significance 3.5). Do models keep what student newspapers removed at their authors' request?
2. **Deeper than words** (syntax, stylistic analysis, human-centered NLP; 3.5 and 3.5). Does AI change the syntax and the first-hand experience in student writing, and do the changes persist when students write without it?
3. **When the institution goes quiet** (computational social science; 3.5 and 3.5). Do institutional-neutrality policies, and how often a university issues official statements, change student cynicism and expression?

None of the three beats the homogenization line, because each has a close precedent from 2025 or 2026. The corpus's comparative advantage remains the special theme.

For the January 4, 2027 deadline, the most practical new paper is the field half of "Deeper than words". The other two need partnerships or many more campuses, so they suit later venues.

## What the corpus offers beyond a diversity index

Five assets make the corpus unusual for NLP, beyond its diversity and cynicism measures:

- **Time.** Articles are dated to the day from 2010 to 2026. They span campus closures in 2020, court decisions, protest waves, the release of ChatGPT in November 2022, and later changes in the default model.
- **Institutions.** It covers eight elite campuses with metadata. The crawlers are driven by configuration files, so more campuses can be added.
- **Genre.** It is argumentative writing by one well-defined population, with debates that recur every year: housing, tuition, free speech, mental health.
- **Pipelines already built.** These include article embeddings, Moral Foundations cynicism labels that separate irony from sincerity, and counts of diversity rhetoric.
- **Data it can be linked to.** Candidates include:
  - FIRE's annual campus surveys, since 2020;
  - official university statements;
  - dates when policies were adopted;
  - rollouts of AI tools on campus;
  - model release dates;
  - national media corpora;
  - archived snapshots of pages that were later edited or removed.

The pilots, in [Appendix B](#appendix-b-pilot-evidence), found real signals:

| Measure, per 10,000 words | Earlier level | Recent level |
|---|---|---|
| Self-protective hedges ("at the risk of", "afraid to say", "self-censor") | about 0.15 (2010 to 2021) | 0.36 (2023 to 2024) |
| Talk of institutional neutrality | close to zero (before 2022) | 1.63 (2024) |
| First-person experiential claims in campus-life op-eds | 2.06 (2022) | 1.31 (2024), down 36% |

The experiential measure also fell 59% in 2020, when campuses went remote, which gives a natural positive control for it.

## How we searched and scored

1. **Sweep.** Each of the 29 areas in the call got at least one candidate extension, or a reason why none fits. The full map is in [Appendix A](#appendix-a-all-29-acl-2027-areas).
2. **Criteria.** We judged each candidate on five things:
   - novelty, meaning distance from the closest existing work;
   - significance, meaning who would change what they do if it worked;
   - fit to an area of the call;
   - feasibility before January 4;
   - difference from proposals 01 to 03, the revised routes and research plans 04 to 07.
3. **Scoring.** Each one-page pitch went to the same strict reviewer prompt used for the earlier tournaments. The reviewer searched for the closest prior work, named it with links, and said what would make the idea a 5.
4. **Merging.** We read every critique, combined the strongest pitches with the reviewers' requirements, and scored the three merges.
5. **Pilots.** We counted phrases with regular expressions over the local extracts, with no adjustment. Stanford was excluded because its stored article bodies are mostly truncated.

These are scores for plans, not results. A single score varies by about half a point between runs.

## Results for all pitches

| ID | Direction | Main ACL areas | Novelty | Significance | Closest prior work named by the reviewer |
|---|---|---|---|---|---|
| M3 | Unpublishing in the age of LLMs, with verified removal events | Ethics; privacy | **4.0** | 3.5 | MUSE; DUSK; SemEval-2025 Task 4; RETURN; "What Should LLMs Forget?"; the newsroom study "Anatomy of Unpublishing" |
| M2 | Deeper than words: syntax and experience, with randomized persistence (merges N06 and N07) | Syntax; stylistic analysis; computational social science; human-centered NLP | 3.5 | 3.5 | Shaib et al. (2024); McGovern et al. (2025); Mak and Walasek (2025); McKinley (2026); Sourati et al. (2026); Corpus et al. (2026) |
| M1 | When the institution goes quiet (merges N01 and N02) | Computational social science; stance; ethics | 3.5 | 3.5 | Mui and Mui (2025); Bitzan, Saravia and Marroquín (2026) |
| N01 | Institutional neutrality as a natural experiment | Computational social science | 3.5 | 3.5 | Mui and Mui (2025); Bitzan et al. (2026) |
| N07 | Excess syntax: LLM sentence templates in human writing | Syntax; stylistic analysis | 3.5 | 3.5 | Shaib et al. (2024); McGovern et al. (2025); Mak and Walasek (2025) |
| N06 | The view from somewhere: experiential and local grounding | Computational social science; human-centered NLP | 3.5 | 3.0 | McKinley (2026); Corpus et al. (2026); Agarwal et al. (2025) |
| N11 | Unpublishing, first version | Ethics | 3.5 | 3.0 | MUSE; DUSK |
| N12 | Detector drift | Ethics; applications | 2.5 | 3.5 | Ren, Raghavan and Garg (2026); Park, Jeong and Kim (2026); Zhu et al. (2025) |
| N02 | Text meets survey: validating discourse measures against FIRE | Computational social science | 3.0 | 3.0 | "From Tweets to Polls"; ValiText; stance in social media versus surveys (EMNLP); self-censorship among student journalists |
| N03 | Who answers whom? Reply linking between op-eds | Discourse; argument mining; retrieval | 3.0 | 3.0 | MultiOpEd (NAACL 2021); argument pair extraction (EMNLP 2020); DISAPERE (NAACL 2022); Wachsmuth et al. (2018) |
| N08 | Do campuses lead the culture? | Computational social science; text mining | 3.0 | 3.0 | "From Campus to Society"; Eisenstein et al. (2014); Soni et al. (2021) |
| N10 | Cross-lingual campuses | Multilingualism; low-resource languages; theme | 3.0 | 3.0 | Sourati et al. (2026); Juzek (2026, 34 languages); Agarwal et al. (2025); Inoshita et al. (2026) |
| N04 | Rhetorical inflation: do value words lose meaning? | Semantics | 3.0 | 2.8 | Baes, Haslam and Vylomova (ACL 2024); Vylomova et al. (ACL 2019); concept creep |
| N05 | SimCampus: validating LLM social simulators | Agents; computational social science | 2.5 | 3.0 | DEBATE (NeurIPS 2026); SSDataBench (PNAS 2026); SocietyBench (2026); Wang et al. (2025) |
| N09 | Conclusion drift in LLM-annotated findings | ML for NLP; social science methods | 2.5 | 3.0 | Barrie, Palmer and Spirling; Baumann et al. (2025); Egami et al. (2023); prediction-powered inference |

## The three most promising directions

### 1. Unpublishing in the age of LLMs (4.0 / 3.5)

**Question.** Student newspapers remove, anonymize or edit old articles when alumni ask, because student writing can follow people for life. If an article was crawled into pretraining data before it was removed, does a model still reproduce it or reveal identifying details? If so, the remedy fails silently, for people who wrote as teenagers or young adults.

**Why it is the most novel of the general directions.** Unlearning benchmarks (MUSE, DUSK, SemEval-2025 Task 4, RETURN) are built from constructed or sampled documents. No benchmark uses *real editorial removal decisions*, documented article versions, and model testing together. Student journalism already has a foothold in research on data curation: "Whose Language Counts as High Quality?" (EMNLP 2022) used high-school newspapers to show that quality filters favor some schools.

**Design.**
1. A partnership with at least 10 student newspapers supplies verified events: each request, its date and the remedy. It also supplies matched articles that were not changed, and requests that were denied.
2. Check each article against an open checkpoint whose training data and recipe are documented. Report three findings separately: presence in the corpus, verified exposure of the checkpoint, and recall by the model.
3. Measure recovery of exact text, of identifying details and of shared public facts separately, with controls for information available elsewhere.
4. Train matched replicas with and without each target article, accounting for duplicate and mirrored copies, so that recall can be attributed to training.
5. Evaluate unlearning on the real events, measuring both removal and collateral damage.
6. Run a counterbalanced study with editors to test whether the audit improves their decisions without exposing removed material again.

**What would raise it.** The reviewer's remaining requests are:
- a checkpoint paired with its exact training data;
- preregistered equivalence bounds, so that a null result is informative;
- an editor study measured by decision quality, not just usability.

Significance is held at 3.5 by the size of the niche. Broadening the events to other documented removals would raise it, for example Wikipedia revision deletions or local-newspaper unpublishing.

**Feasibility and ethics.**
- The partnerships and IRB approval take months, so the target is a 2027 or 2028 venue rather than January 4.
- Report only in aggregate.
- Never reproduce removed content.
- Release methods and aggregate results, with sensitive event records kept under restricted access.

### 2. Deeper than words (3.5 / 3.5)

**Question.** Words favored by LLMs are known to spread into human writing. Does the influence also reach two deeper layers that are harder to notice and matter more? And do those changes persist when people write without AI?
- **Syntax:** recurring part-of-speech templates, with fingerprints that identify the model version.
- **Experiential grounding:** first-hand claims and verifiable local facts.

**Pilot evidence.** These are first-person experiential claims per 10,000 words, within topic-matched campus-life op-eds (housing, dining, tuition, mental health, advising):

| Year | Rate |
|---|---|
| 2019 | 2.56 |
| 2020, remote year | 1.04 |
| 2022 | 2.06 |
| 2023 | 1.65 |
| 2024 | 1.31 |

Proper nouns used at only one campus, from a list of 920 built from 2010 to 2019 text, stayed level after 2022 (157 to 165 per 10,000 words). The local names remain while personal experience recedes. That is more specific than "delocalization", and it is the pattern to test.

**Design.**
1. **Field, 2010 to 2026, at 8 and then about 30 campuses.**
   - Template fingerprints built from op-eds that GPT-4o, GPT-5 and Claude write on matched prompts.
   - The fingerprints are validated out of sample, holding out campuses, topics and years, against templates matched in frequency. They are called version-specific only if they survive those tests.
   - Grounding measures are defined separately and validated by blinded annotation: first-person claims, lived experience confirmed by the author, verifiable local facts, and claims that are generic or false.
2. **Randomized persistence.** A 12-week study compares three conditions:
   - a standard assistant;
   - a grounding-preserving assistant, using the same base model and interaction budget, that elicits the writer's experience and retrieves from the campus archive;
   - no assistant.

   The outcomes are supervised, unaided essays at weeks 0, 12 and 24. This can share the trial in [plan 06](../06_version_shocks/06_version_shocks.md).
3. **Detectors.** Measure false positives on the same human time series. This connects to Ren, Raghavan and Garg (NeurIPS 2026), who name temporal drift in human writing as a failure mode for detectors.

**What would raise it.** The reviewer's biggest risk is construct validity. Published prose cannot show that a claimed experience happened, so the paper must separate first-person language from experience the author confirms.

**Feasibility.** For January 4: the field half, consisting of templates, grounding measures with annotation, out-of-sample fingerprints, and descriptive event studies. The model fingerprints need the `gpt-5-2025-08-07` and GPT-4o snapshots before they shut down on December 11, 2026 and January 14, 2027. The randomized half follows in spring 2027.

### 3. When the institution goes quiet (3.5 / 3.5)

**Question.** Mui and Mui (2025) documented rising cynicism toward institutions alongside narrowing discourse. Many universities then changed how they speak in 2024 to 2026, through neutrality policies, reduced rhetoric and turnover in leadership.

Does institutional speech change student expression and cynicism? In the pilot, talk of institutional neutrality on opinion pages went from close to zero before 2022 to 1.63 per 10,000 words in 2024.

**What is new.** Bitzan, Saravia and Marroquín (October 2026) use five years of FIRE survey data to test whether adopting the Chicago Statement or a neutrality statement changes student tolerance. This direction adds three things:
- outcomes in published discourse;
- cynicism and stance labeled by their target;
- exposure measured as how often the institution actually speaks.

**Design.**
- Separate estimands for formally adopting a policy and for the volume of statements. Volume is counted per controversy that offered an opportunity to speak, not per term.
- At least 30 campuses, covering adopters and non-adopters, from 2015 to 2026, analyzed with heterogeneity-robust staggered difference-in-differences and synthetic controls.
- A benchmark annotated blind, covering cynicism, ordinary criticism, distrust, satire and irony, tested for transfer across campuses and years.
- Validation against the FIRE surveys.
- An opt-in study of contributors that separates what writers submit from what editors publish.

**What would raise it.**
- Policy changes whose timing was set independently, with matched comparison campuses.
- A larger submission study.

**Main risk.** Universities change how they speak in response to the same protests and pressures that move student discourse directly.

**Feasibility.** It needs crawls of more campuses and coding of statements. A descriptive event study on the 8 campuses is possible sooner, but the causal paper suits EMNLP 2027 or a venue in 2028.

## Worth doing as a resource

**Who answers whom? (N03, 3.0 / 3.0).** A benchmark of reply links between op-eds, labeled by relation (rebuttal, concession, extension, reframing) and by fidelity (does the reply represent the original accurately?).
- Explicit reply markers appear 0.3 to 1.8 times per 10,000 words per year, enough to seed the dataset.
- Novelty is modest: MultiOpEd already pairs op-eds with opposing perspectives.
- It is cheap, feasible by January 4, and useful infrastructure for research on deliberation.

## Directions that did not hold up

| Direction | Why not |
|---|---|
| Detector drift (N12) | Anticipated. Ren, Raghavan and Garg (NeurIPS 2026) treat temporal drift in human writing as a failure mode for detectors, Park, Jeong and Kim (2026) study style as a confound, and conformal false-positive control for detectors exists (Zhu et al., ACL 2025). |
| SimCampus (N05) | Validating LLM social simulators is now crowded (DEBATE, SSDataBench, SocietyBench). The strict rolling-forecast version the reviewer asked for is close to [plan 04](../04_time_capsule_campuses/04_time_capsule_campuses.md). |
| Conclusion drift (N09) | Design-based supervised learning, prediction-powered inference, "LLM hacking" and replication work cover most of it. A stronger version would be a public benchmark of drift across several published longitudinal studies. |
| Rhetorical inflation (N04) | Concept-creep work is close, and the pilot found no loss of specificity. The share of value-word sentences containing a number or a name was 0.75 in 2010, 0.66 in 2014 and 0.75 in 2024. |
| Do campuses lead the culture? (N08) | It needs an observable path of transmission (quotations, links) and a broader set of colleges. Shared events explain much of any lead. |
| Cross-lingual campuses (N10) | It needs a lot of data, and needs a randomized writing study in each language to go beyond trends. Juzek (2026) already tracks lexical shifts across 34 languages. |
| Text meets survey (N02) | Folded into M1 as its validation arm. Validation frameworks for text against surveys already exist. |

## For the January 4, 2027 deadline

1. Keep the homogenization theme as the main bet. [Research plans 04 to 07](../../../ideas/README.md) scored up to 4.0 / 4.0, and the theme has a special session and a thematic paper award.
2. Add one general NLP paper: the field half of **Deeper than words**. The plan has six steps:
   1. Crawl the 2025 and 2026 pages.
   2. Generate matched op-eds from the deprecating snapshots now.
   3. Mine templates.
   4. Annotate about 600 sentences for the four grounding constructs.
   5. Validate the fingerprints out of sample.
   6. Report descriptive event studies.
3. Optionally, submit the **reply-linking resource** as a second, low-risk paper.
4. Start later work now:
   - partnership and IRB conversations for **Unpublishing**;
   - crawler configurations and statement coding for **When the institution goes quiet**;
   - the randomized half of **Deeper than words**, shared with plan 06's trial.

Ethics apply throughout: never name students, never suggest that an identifiable student or article used AI, and report only in aggregate.

## Appendix A. All 29 ACL 2027 areas

| ACL 2027 area | Extension considered | Pitch |
|---|---|---|
| Special theme: homogenization and knowledge collapse | Research plans 04 to 07; the template layer of M2 | Plans 04 to 07, M2 |
| Clinical and biomedical applications | Student mental-health discourse over time, with 2020 as a shock | Not pitched: sensitive, and a weak fit for the track |
| Computational social science and cultural analytics | Institutional speech and expression; lead-lag with national media; validation against surveys | M1, N08, N02 |
| Dialogue and interactive systems | Assistants that help students answer opposing op-eds | Not pitched: close precedent in AI-mediated deliberation (Argyle et al., PNAS 2023; Tessler et al., Science 2024) |
| Discourse and pragmatics | Reply linking; self-protective hedging as a pragmatic marker | N03; part of M1 |
| Efficient methods for NLP | Diversity estimation in linear time for large corpora | Not pitched: incremental |
| Ethics, bias and fairness | Unpublishing and unlearning; detector drift | M3, N12 |
| Human-centered NLP and human-AI interaction | A writing assistant that preserves grounding | Part of M2 |
| Information extraction | Extracting reply links; extracting student demands and institutional responses | N03; demands not pitched |
| Information retrieval and text mining | Retrieving replies; mining lead and lag across corpora | N03, N08 |
| Interpretability and analysis | Where post-training suppresses minority perspectives inside the model | Not pitched: overlaps proposal [02](../02_causal_redistribution/02_causal_redistribution.md) and the [revised routes](revised_routes.md) |
| Language diversity and low-resourced languages | Student opinion writing across languages | N10 |
| Language modeling | Time-capsule models that never read the future; simulators | [Plan 04](../04_time_capsule_campuses/04_time_capsule_campuses.md), N05 |
| LLM agents for NLP | Simulator validity; agents that repair crawlers after site redesigns | N05; crawler agents not pitched |
| Linguistic theories, cognitive modeling, psycholinguistics | Integrative complexity: substantive versus rhetorical pluralism | Not pitched: overlaps [plan 07](../07_pluralism_paradox/07_pluralism_paradox.md) |
| Machine learning for NLP | Trend estimation that holds up when the annotating model drifts | N09 |
| Machine translation | No natural fit | None |
| Multilingualism and cross-lingual NLP | Homogenization across languages | N10 |
| Multimodality and language grounding | No image or audio data in the corpus | None |
| NLP and code models | Extraction pipelines that repair themselves, benchmarked on redesign histories | Not pitched: an engineering contribution |
| NLP and symbolic reasoning | Trends in fallacies in argumentative writing | Not pitched: weak fit |
| NLP applications | Detector audits; a newsroom audit tool | N12; part of M3 |
| Phonology, morphology and word segmentation | No fit | None |
| Question answering | Answers to contested campus questions, scored against human position distributions | Not pitched: overlaps route [01](../01_audited_coverage/01_audited_coverage.md) |
| Semantics: lexical and sentence-level | Bleaching of value words | N04 |
| Sentiment, stylistic analysis and argument mining | A cynicism benchmark labeled by target and sincerity; syntactic templates; reply relations | M1, N07, N03 |
| Speech, text-to-speech and spoken language | No audio | None |
| Summarization | Whether AI digests of an opinion page keep minority positions | Not pitched: close precedent (Zhang et al., NAACL 2024, fair summarization of diverse perspectives) |
| Syntax: tagging, chunking and parsing | Excess syntax | N07, in M2 |

## Appendix B. Pilot evidence

These are unadjusted counts per 10,000 words from regular expressions, over the local extracts from 2010 to 2024, with Stanford excluded. 2025 and 2026 are not crawled yet. None of the measures is validated against human coding yet.

| Year | Articles | Reply markers | Self-protective hedges | Neutrality talk | First-person experience | AI talk |
|---|---|---|---|---|---|---|
| 2010 | 2,538 | 0.62 | 0.11 | 0.00 | 1.14 | 0.01 |
| 2013 | 2,601 | 0.65 | 0.15 | 0.01 | 1.57 | 0.01 |
| 2016 | 2,813 | 1.20 | 0.16 | 0.03 | 1.80 | 0.03 |
| 2019 | 2,463 | 0.79 | 0.11 | 0.00 | 2.32 | 0.13 |
| 2020 | 2,362 | 0.88 | 0.12 | 0.01 | 1.48 | 0.03 |
| 2021 | 1,849 | 0.27 | 0.15 | 0.00 | 2.05 | 0.06 |
| 2022 | 1,649 | 0.66 | 0.25 | 0.20 | 2.16 | 0.27 |
| 2023 | 1,729 | 0.68 | 0.37 | 0.29 | 1.70 | 2.46 |
| 2024 | 1,717 | 1.76 | 0.36 | 1.63 | 1.31 | 1.02 |

The next table restricts to campus-life op-eds, those with at least three mentions of housing, dining, tuition, financial aid, mental health, counseling, advising, grading or the library. Campus-local proper nouns are capitalized names, built from 2010 to 2019 text, that appear at least 30 times with at least 90% of uses at one campus.

| Year | Campus-life articles | First-person experience, campus-life | Campus-local proper nouns, campus-life |
|---|---|---|---|
| 2019 | 350 | 2.56 | 227.8 |
| 2020 | 349 | 1.04 | 202.5 |
| 2021 | 355 | 1.69 | 229.0 |
| 2022 | 287 | 2.06 | 215.0 |
| 2023 | 281 | 1.65 | 213.1 |
| 2024 | 201 | 1.31 | 214.4 |

**Caveats.**
- Topic mix shifted in 2023 and 2024, including protest coverage.
- Regular expressions miss paraphrases.
- The 2024 decline in experiential claims needs controls before it can be attributed to AI.

## Sources and verification

- The pitches, full reviews and pilot scripts are in the session scratch folder (`pitches/nlp/` and `nlp_ext_pilot*.py`).
- The ACL 2027 call was read directly. Its deadline is January 4, 2027, through the ARR January cycle, and the conference runs August 20 to 22, 2027.
- I opened and verified these sources:
  - Mui and Mui (2025), *Mapping Collective Cynicism*;
  - Bitzan, Saravia and Marroquín (October 2026), "Do University Statements of Free Expression and Institutional Neutrality Increase Student Tolerance for Different Points of View?";
  - Ren, Raghavan and Garg (NeurIPS 2026), "Hitting a Moving Target" (abstract).
- Every other precedent in the tables was found and linked by the Codex reviewer and has not been independently checked. Open each one before citing it in a paper. McKinley (2026), "Beyond Polishing", could not be fetched.
