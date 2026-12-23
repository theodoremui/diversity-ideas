# Testing for Knowledge Collapse with New Local Statements in Student Newspapers

*Paper draft 1, Dec 23, 2026. Anonymous ACL submission. This file is generated from paper_draft_1.tex by build.sh; edit the .tex file. Every [[TBD: ...]] marks a value that does not exist yet.*

## Abstract

Knowledge collapse is the concern that cheap answers from language models will narrow what people know and share, starting with rare local knowledge. Lab studies show that writing with a model makes texts more alike, and word-frequency estimates find model-assisted text in news and opinion. Neither shows whether published writing still adds to a community's record. We propose two measures tied to that record: grounding counts references to named local entities that a newspaper's news documents, and entity-grounded novelty measures whether a statement about such an entity is new relative to the paper's previous 24 months of news and opinion. Student newspapers suit the test: they keep dated records of small communities and print student opinion beside staff news from the same month. We ask whether novelty separates new local statements from restatements (RQ1) and whether student opinion, relative to news, kept adding documented local knowledge after ChatGPT (RQ2). Study 1 tests novelty against 340 human labels, Study 2 has local models draft 200 columns with and without passages from the campus record, and Study 3 is a pre-registered field test at three held-out campuses. **[[TBD: one short sentence of results for the three studies, from the B1 gate, the C1 to C4 checks and the frozen run; the abstract has room for about 10 more words]]** We release code, prompts and aggregate tables.

## 1 Introduction

Knowledge collapse is a worry about what happens to shared knowledge when people turn to language models for answers. Peterson (2024) models a public that learns from cheap AI-mediated sources that favor common information, so that rare knowledge drops out of what people meet and pass on. Acemoglu et al. (2026) model a loss of effort: when a tailored answer is cheap, fewer people work through a problem themselves, and fewer accounts of solved problems reach the public. Both models concern what a community knows and shares, which differs from model collapse, where models degrade by training on their own outputs (Shumailov et al. 2024).

Two kinds of evidence bear on the worry. Lab studies find that people who write or generate ideas with a model produce texts that are more alike (Padmakumar and He 2024; Doshi and Hauser 2024; Anderson et al. 2024; Moon et al. 2025) and that suggestions can pull writing toward dominant cultural styles (Agarwal et al. 2025). Field estimates find model-assisted text across many kinds of public writing (Liang et al. 2025), in American newspapers (Russell et al. 2026; Ansari et al. 2025), and in guest opinion pieces, where one detection firm put the share at least partly written by AI at 12.5% (Fortune 2026).

Neither kind of evidence tells us whether published writing still adds knowledge. Lab studies compare texts written for one task with one another, and those texts enter no shared record. Counts of AI wording estimate how much text a model touched. A column polished by a model can report a new fact, and a column written without one can repeat last month's news. To test the worry, we need to measure what a piece of writing adds to what its community had already published.

We measure that addition against the community's own record. A campus newspaper reports on named offices, buildings, groups, officials and events. *Grounding* counts references to the local entities that the paper's news documents. *Entity-grounded novelty* (novelty, for short) measures whether a statement about such an entity says something that the paper's news and opinion of the previous 24 months had not. Suppose a column says that the counseling center's wait reached three weeks. If the paper reported that wait last spring, the column is grounded and adds nothing. If it reports that first appointments took 23 days in December, a figure the paper never printed, it is grounded and new (Figure 1). The two measures are needed together, because an assistant given a few old articles can name the right clinic and dean, which raises grounding, while it repeats what those articles say (Lewis et al. 2020). Novelty therefore compares a statement only with earlier sentences about the same entity, with names masked.

Student newspapers suit this test. Their archives keep a dated record of a small community, published openly, and their opinion pages are written mostly by students, whose cohorts turn over every few years and who report wide use of AI for writing (37% of undergraduates for writing and editing in one 2026 survey; (Tyton Partners 2026)); at least one campus paper has printed a complaint about AI in its opinion section (The Amherst Student 2026). News on the same campus is written by staff reporters, who cover the same events in the same month under an editor's reporting norms. Comparing opinion with news on the same campus and month removes events that affect both sections, such as a protest or a remote semester. The archives also span the release of ChatGPT on November 30, 2022, and the later arrival of web search in free assistants (OpenAI 2024b, 2024a), which changed what a model could supply about a campus.

We ask two research questions. **RQ1:** Can a measure tied to the record tell a new local statement from a restatement of it, better than simpler measures, and does it measure what a writer's draft loses when a model is given the record? **RQ2:** After ChatGPT, did student opinion writing keep adding documented local knowledge, relative to news on the same campus? Three studies answer them. Study 1 tests novelty against 340 hand labels, seven simpler measures and two local model judges, with a pass or fail gate fixed in advance. Study 2 has three local models draft 200 pre-2022 columns from notes built by rule, with and without passages from the campus record, so that every input is known. Study 3 is a pre-registered field test at three campuses held out from all development, decided by rules frozen before any outcome after the release was computed on them. With three campuses the field test can detect only large relative changes, so we also report the largest change that the data allow. If the field result is inconclusive, Studies 1 and 2 still report whether record-based novelty works and what local models do with a writer's statements. We release code, prompts, the frozen plan, the label protocol and aggregate tables, and no article text.

## 2 Related Work

**Homogenization and knowledge collapse.** Studies of homogenization measure how alike texts are: the diversity of essays co-written with models (Padmakumar and He 2024), the collective novelty of stories (Doshi and Hauser 2024), ideas (Anderson et al. 2024), cultural style (Agarwal et al. 2025), grammatical and rhetorical style (Reinhart et al. 2025), linguistic diversity (Sourati et al. 2025), the epistemic diversity of model answers (Wright et al. 2025) and the views of co-writers (Jakesch et al. 2023). Preference tuning can reduce output diversity (Kirk et al. 2024). These studies compare texts with one another. We compare a text with a dated record of what its community had already published.

**AI text in public writing.** Distributional estimates of AI-modified text (Liang et al. 2024, 2025), counts of excess vocabulary (Kobak et al. 2025) and detectors (Bao et al. 2024) estimate how much text a model touched. We use the first as a first stage, to check that model-style wording rose in opinion relative to news, and never as an outcome. Studies of participation find that activity on Stack Overflow fell after ChatGPT (Rio-Chanona et al. 2024; Burtch et al. 2024); they count contributions, while we measure what each published piece adds.

**Novelty and local news.** New event detection (Allan et al. 1998), the TREC novelty track (Soboroff and Harman 2005), update summarization (Dang and Owczarzak 2008) and document-level novelty corpora (Ghosal et al. 2018) ask whether a text adds to earlier texts on a topic; Barron et al. (2018) measure the novelty of speeches against those that came before. Consistency models such as SummaC (Laban et al. 2022) and AlignScore (Zha et al. 2023) ask whether a source supports a claim. Studies of local news measure how local coverage is (Martin and McCrain 2019; LeBrun et al. 2024; Jaidka et al. 2023). Our measure joins these ideas: a statement counts as new only relative to record sentences about the same documented entity, in the same community, before the statement's date, and after subtracting what a placebo record would match.

## 3 Data and Archive Audit

**Archive.** We collected the opinion sections that eleven student newspapers published on their own websites, and the news sections of five of them, following each site's robots.txt, without logins and with pauses between requests. The opinion snapshot holds 38,939 articles and the news snapshot 58,696; both are pinned by hash. Four campuses enter the analysis (Table 1). Cornell is the development campus, whose text we used to build every rule. Dartmouth, Penn and UT Austin are held out: before the frozen run, the code reads their text only through 2021. Opinion text from every collected campus enters the reference sample that determines whether a name is common elsewhere. A fifth campus was dropped before the first freeze because its news was too thin to build name lists (its thinnest three-year window held 271 articles). Numbers that are not field results carry a source label: *Cornell development*, *pre-release held-out* (held-out text before 2022), *simulation*, *rewrite diagnostic* or *archive metadata*. **[[TBD: final campus pool fixed at the second freeze on Dec 27; up to two campuses join if their news crawls are validated; update Table 1]]**

|  |  |  |  |  |  |  |
|:---|:---|:--:|:--:|:--:|---:|---:|
|  |  | Opinion articles | News articles | Scored to 2021 | Thinnest | Missing |
| Campus | Role | to 2021 / 2022 / 2023–26 | to 2021 / 2022 / 2023–26 | opinion / news | half-window | share |
| Cornell | development | 2,533 / 315 / 1,075 | 5,820 / 498 / 2,166 | – | 916 | 0.02 |
| Dartmouth | held out | 2,082 / 126 / 761 | 3,897 / 361 / 1,561 | 1,802 / 3,891 | 555 | 0.23 |
| Penn | held out | 2,443 / 187 / 935 | 9,913 / 862 / 4,041 | 2,089 / 9,884 | 1,188 | 0.33 |
| UT Austin | held out | 4,267 / 256 / 1,143 | 10,446 / 541 / 2,365 | 3,765 / 10,279 | 1,079 | 0.01 |

*Table 1. The four analyzed campuses (archive metadata and pre-release counts). The study runs from 2016 at Cornell and from 2014 at the held-out campuses, to 2026. Article counts come from the pinned snapshots; post-release counts at the held-out campuses are counts only, and no outcome has been computed on them. "Scored to 2021" counts the pieces in the pre-release panel (opinion, and campus-beat news with at least three sentences). The thinnest half-window is the smallest number of news stories in one half of any three-year list window before 2022; the floor is 550. The missing share is the largest yearly share of older-collection opinion articles absent from the archive, from 2014 (2016 at Cornell) to 2023. **[[TBD: rows for any campus added at the second freeze]]***

**Audit.** Web archives change in ways that can look like a change in writing (Appendix C). At the development campus, the share of columns ending with an author bio fell from 80% to 11% in April 2025, and from 81% to 12% among the same 26 writers, which points to a new page template. Because one bio adds 0.015 to a column's grounded-sentence share, about 30% of an average writer's own score, the redesign alone would fake part of a decline; removing repeated taglines and notices cut a further 2% to 4% of opinion words (Cornell development). Matching against older collections also finds articles missing from the archive: up to a third of one held-out campus's opinion articles in some early years, and up to 23% of another's in 2020 to 2023 (Table 1). Missing early articles make old statements look new, which pushes measured novelty down over time, while missing recent articles can hide a decline. We therefore score only cleaned writer text, require, for any novelty decline, a variant with the record thinned to the profile of missing articles and a variant that leaves out the campus with recent gaps, and never score, quote or use an article that has left the live site.

## 4 Two Measures Tied to the Record

![](../images/fig15_worked_example.svg)

*Figure 1. A constructed column (invented names, no real article) scored step by step. Cleaning removes the bio. Five of seven sentences name a listed entity. Against an invented earlier record, sentence 2 is new through a changed number and sentence 6 has no close match; later news corroborates sentence 6. The first-person experience in sentence 4 counts toward grounding and is set aside from novelty.*

**Cleaning.** Scores use only text the writer wrote. We remove paragraphs repeated in three or more articles of a paper (MinHash over 5-word shingles; Broder 1997) and apply fixed rules for bios, contact lines, taglines and notices at the end of a piece; the rules are written by hand because the papers' terms rule out training a classifier on their text (Appendix A).

**Local entity lists.** For campus $c$ and year $y$, the list comes from campus news in years $y-1$ to $y+1$, shifted inward at the ends of the archive (Figure 3 in Appendix A). A pretrained spaCy pipeline proposes entity strings. News articles are grouped into stories (articles within 14 days that are near duplicates or share two rare names), and the stories are split into two fixed halves by hash. From each half we draw the same number of stories in every window, set by the campus's thinnest window and never below 550, over 20 draws. A name enters a draw's list if it appears in at least three drawn stories and is at least four times as frequent there as in a reference sample of 40 cleaned opinion pieces per campus and year from every other campus, from the same years. Equal story counts stop a busy news year from producing a longer list, and the same-year reference keeps national names out (Appendix D). A local Qwen3 8B model (Qwen Team 2025) labels each listed name as a campus, town, state or national entity. The primary list keeps campus and town names and drops the campus's own name, its short name, its host town, its state and the paper's title; keeping them turned one development estimate from $-0.014$ to $+0.016$. News is scored with the list from the other half of the stories, so that no article helps build the list it is scored against, and opinion takes the mean over both halves. At 550 stories per half-window, the reliability of the score across draws exceeded 0.99 at all four campuses (pre-release held-out and Cornell development).

**Grounding.** The primary unit is $D_i$, the number of distinct listed entities in piece $i$, averaged over draws, with the word count $w_i$ as exposure, so that models compare entities per word. A rule written before any comparison fixed this unit: if a rewording edit moved the sentence share by more than a quarter of the smallest content-generating edit, the unit would switch to distinct entities. Inserting a generic sentence after every third sentence moved the share by $-0.0175$, against $-0.0098$ to $-0.0153$ for the realistic drafting modes of Study 2 (rewrite diagnostic), so the rule fired. The sentence share $G/S$, where $G$ of $S$ cleaned sentences name a listed entity, is reported beside it; pieces need at least three sentences. Because entities per word also move when a model pads or cuts words, the raw count per piece is a required sign check for any decline.

**Novelty.** The earlier record for a piece is the same campus's cleaned news and opinion from the 24 calendar months before its date, through the previous day, with quotations kept, since a column that repeats what an official told the paper adds nothing (Figure 3 in Appendix A). For a grounded sentence $s$ about entity $e$, let $R_e$ be the record sentences that mention $e$, and $P_e$ an equal number (at most 200) of sentences from a fixed other campus in the same months about an entity of the same type and tier. Names are masked in all three. With a pretrained sentence encoder $f$ (Reimers and Gurevych 2019), write $c(s,A)=\max_{a\in A}\cos\bigl(f(s),f(a)\bigr)$ for the highest similarity between $s$ and any sentence in $A$. The excess similarity is $$x(s) = c(s,R_e) - c(s,P_e).$$ The subtraction is needed because a long record offers more chances of an accidental close match: two sentences about different dining halls can look alike because both mention opening hours. We also compute the share of $s$'s content-word trigrams found in $R_e$. A statement is new by the first route that applies: (i) $R_e$ is empty, and we record whether $e$ first appears in the campus's text on or after the piece's date; (ii) $x(s) < t_x$ and the trigram share is below $t_3$; (iii) $s$ carries a normalized number or date that none of the three closest record sentences carries, so that "23 days" differs from "10 days" while "two weeks" matches "14 days". A grounded sentence with a first-person singular subject, a past or perfect event verb and a campus entity reports the writer's own experience; it counts toward grounding and is reported apart from novelty, because news has no comparable first-person series and a model can invent anecdotes. With $E$ such sentences and $N$ new statements in a piece, $$\frac{N}{S} = \Bigl(\frac{G}{S}-\frac{E}{S}\Bigr)\times\frac{N}{G-E},$$ so a change in novelty splits into a change in eligible grounding and a change in the yield $N/(G-E)$. Following the unit rule, novelty's primary unit is distinct new statements per piece with word-count exposure. **[[TBD: definition of a distinct statement and of a sentence naming two entities; Dec 25 novelty commit]]**

The encoder (MiniLM-L6-v2 or MPNet-base-v2) is chosen by AUROC on Cornell development labels. The thresholds $t_x$ and $t_3$ are fitted jointly to maximize balanced accuracy on hand-labeled news follow-ups that either add to a story or restate it, subject to rejecting at least 90% of record paraphrases written by Qwen2.5 3B (Qwen Team 2024), a model kept apart from the drafting models. The code is committed on December 25, before any comparison with test labels. **[[TBD: novelty commit hash, chosen encoder, $t_x$, $t_3$ and the share of paraphrases rejected; novelty_cornell.py]]** On constructed contrasts, excess similarity separated 295 model paraphrases of record sentences from 300 first reports of new events with AUROC 0.96 (both encoders), against about 0.81 for trigram overlap alone (Cornell development, before any human label).

**Corroboration.** A statement is corroborated if, among the ten closest sentences in a fixed number of independent staff news articles from the next 12 months, an inference model trained on MultiNLI (Williams et al. 2018) finds support with all numbers and dates matching. Articles by the same author, news about the column, shared eight-word sequences and near-duplicate stories are excluded. Corroboration adds evidence that a new statement was true. It never changes whether the statement counted as new, and it enters the checks for a novelty rise, where invented or retrieved details would otherwise look new.

## 5 Study 1: Novelty against Human Labels

**Labels.** One author labels 340 novelty items on a local machine, with scores hidden, items shuffled across campuses and years, and dates and formatting normalized. Each item shows the target sentence with up to 20 earlier record sentences found by same-entity lookup, BM25 (Robertson and Zaragoza 2009) and dense retrieval, and the label says whether the record already states the claim. The development arm holds 100 Cornell items: 50 follow-up sentences at the boundaries of news stories and 50 general local statements. The three test arms are 100 pre-release held-out items, including 20 student quotes; 40 items from Qwen3 4B rewrites of held-out columns; and 100 post-release held-out items. The frozen run draws the last arm and pauses before computing any aggregate, until the labels are committed with a checksum. Forty items are labeled twice for consistency, and a Qwen3 8B rating gives human-model agreement; further sets check grounding, page text and corroboration (Appendix G).

**Baselines.** Local-name count, entity density, unrestricted embedding similarity to the record, trigram overlap with the BM25 top ten, DeBERTa-v3 inference (He et al. 2021) on those ten, AlignScore and zero-shot SummaC, plus Qwen3 8B and Gemma 3 (Gemma Team 2025) as judges given the labeler's context. Baselines are tuned on the development arm. We report AUROC, average precision and F1 with bootstrap intervals, and ablations that remove each part of the measure in turn.

**Gate B1.** Novelty enters the field test only if, in each test arm, AUROC is at least 0.75, precision at least 0.70 and recall at least 0.50 at the frozen thresholds, and, in each 100-item arm, the one-sided 90% lower bound on precision is at least 0.60. Grounding must reach precision 0.70 and recall 0.50 in both eras. The gate concerns absolute performance; whether novelty beats the baselines is reported apart from it. If B1 fails, the novelty tests of Study 3 are gated, and the paper reports where record-based novelty fails.

|               |             |             |              |           |
|:--------------|:-----------:|:-----------:|:------------:|:---------:|
|               | Pre-release |  Rewrites   | Post-release |           |
|               |   (100)   |   (40)    |   (100)    |   Gate    |
| AUROC         | [[TBD]] | [[TBD]] | [[TBD]]  | $\ge$0.75 |
| Precision     | [[TBD]] | [[TBD]] | [[TBD]]  | $\ge$0.70 |
| LB$_{90}$     | [[TBD]] |     –      | [[TBD]]  | $\ge$0.60 |
| Recall        | [[TBD]] | [[TBD]] | [[TBD]]  | $\ge$0.50 |
| Best baseline | [[TBD]] | [[TBD]] | [[TBD]]  |           |
| Pass          | [[TBD]] | [[TBD]] | [[TBD]]  |           |

*Table 2. Gate B1 by test arm. LB$_{90}$ is the one-sided 90% lower bound on precision. The best baseline is the AUROC of the strongest of the seven baselines and two judges. **[[TBD: values from the benchmark run after the Dec 25 novelty commit (first two arms) and from the frozen run after the labeling pause (third arm)]]***

**Results.** **[[TBD: B1 by arm (Table 2); the best baseline and its margin; the failure modes found by the ablations; repeat consistency and human–model agreement; grounding precision and recall by era]]**

## 6 Study 2: Controlled Drafting

**Design.** We drew 200 opinion columns or guest essays of 400 to 1,200 words, published from 2016 to 2021, with a fixed seed: 50 from each campus, from 6,812 eligible columns. Cornell's 50 are for development and the other 150 are the test set. Notes are built by rule: every sentence with a listed name, a number or a date, plus the first sentence of each paragraph, kept word for word and in order (39% to 54% of sentences, by campus). A local model drafts a column from (a) the notes alone, (b) the notes plus three paragraphs retrieved by BM25 from the column's earlier record, using the title as the query, or (c) the notes plus the same paragraphs and two older campus paragraphs from outside that record. Partial adoption rewrites one or two paragraphs, keeping the first, and four polish prompts (light, clarity, persuasive, concise) ask the model to keep the content. Qwen3 4B is the primary model (1,600 generations, and 400 more with a second wording); Gemma 3 4B (1,200) and Qwen3 8B (600, test columns only) check most modes. All run locally with fixed templates and samplers (Appendix F). Comparing (a) with (b) for the same column isolates what the record passages do, since both conditions get the same notes.

**Checks.** Four checks were fixed at the first freeze. **C1:** adding record passages lowers the novelty count while the grounding count is no lower **[[TBD: the test for "no lower", which the plan leaves open]]**. **C2:** notes drafting and partial adoption each lower the net novelty count relative to the original. **C3:** at every polish strength, both count intervals stay within $\pm$10% of the original while style markers rise. **C4:** the change in novelty has a stronger Spearman correlation with human labels of which original claims survive (60 pairs from 20 columns) than name counts, unrestricted embedding novelty and n-gram novelty. The checks use paired comparisons on the 150 test columns, intervals from a column bootstrap with campus effects, and Holm correction at 0.05. Each check has a fixed consequence for Study 3: for example, a failed C3 means a field decline in novelty must exceed the largest polish shift times the upper share of AI-modified opinion text.

![](../images/fig16_rewrite_grounding.svg)

*Figure 2. Grounding after drafting (rewrite diagnostic, scored Dec 23): distinct documented entities per word in all rewrites of a mode, divided by the same rate in their originals. Qwen3 4B and Gemma 3 4B on all 200 pre-2022 columns, Qwen3 8B on the 150 from the held-out campuses. Values above 1 mean more documented entities per word. Novelty for the same rewrites is pending.*

**Grounding results.** All 3,400 realistic generations are scored for grounding (Figure 2; rewrite diagnostic). Adding record passages to the same notes raised grounding in all three models: from 0.893 to 0.971 of the original rate in Qwen3 4B, from 0.864 to 1.063 in Gemma 3 4B and from 1.025 to 1.087 in Qwen3 8B. Partial adoption lowered it in all three (0.838, 0.726 and 0.863), and light polish left it near 1. Because the notes keep every sentence with a listed name, high grounding in the drafts partly follows from the design; the informative comparisons are between conditions. A draft that keeps the names while it drops the writer's new statements would leave grounding unchanged, and Study 2's novelty scores and survival labels are built to detect that case.

**Novelty results.** **[[TBD: C1 to C4 with intervals, by model; novelty retained, lost and added by source (writer, record, outside paragraphs, none); claim survival from the 60 labeled pairs; from the C1–C4 run after the Dec 25 commit]]**

## 7 Study 3: Pre-registered Field Test

**Sample and periods.** At the three held-out campuses, opinion columns and guest essays from spring 2014 to 2026 are compared with campus-beat staff news, selected by URL rules fixed from pre-release pages. Paragraphs with quoted speech are removed from scored news, and news is reweighted within campus and semester to opinion's pre-2022 topic mix. Fall 2021 to fall 2022 is the normalization window, and the remote semesters of 2020 and 2021 get their own terms. The confirmatory window, the *period of less search*, runs from spring 2023 to spring 2024, before web search reached free users of the most used assistant (OpenAI 2024b); fall 2024, when search spread to all free users (OpenAI 2024a; 9to5Mac 2024), is a transition, and the *period of more search* starts in spring 2025.

**First stage.** A word-frequency mixture after Liang et al. (2024) estimates the share of AI-modified text by campus, section and period, with the Qwen3 4B rewrites as reference. On planted rewrites it recovers content-generating modes with a slope of 0.93 to 0.95 and polish with a slope of 0.05 (rewrite diagnostic), so its estimate moves with drafting and hardly at all with polish. It is tested one-sided at 0.05; without a relative rise in the period of less search, only a description is permitted.

**Model.** For each campus, a Poisson model with exposure fits each piece's count, $$\log \mathbb{E}[y_i] = \log w_i + \alpha_{cm} + \gamma_{c,\mathrm{sec}} + \kappa\, o_i k_{ct} + \delta_{t}\, o_i ,$$ where $o_i$ marks opinion, $\alpha_{cm}$ absorbs everything that hits both sections in month $m$, $k_{ct}$ is a crisis index (the share of the campus's news in the semester that matches a fixed list of words such as protest, lawsuit or resignation) whose slope $\kappa$ is fitted on 2016 to 2019 and then held fixed, and $\delta_t$ traces the opinion-to-news gap by semester, normalized to average zero over the normalization window (Wooldridge 2023; Chen and Roth 2024). The contrast $\beta_c$ is the mean of $\delta_t$ over the three semesters of less search, and $100(e^{\beta}-1)$ is the percent change in the ratio of opinion's rate to news's. A ratio of rates fits the multiplicative hypothesis and keeps zero counts; the linear estimate is reported beside it (Roth and Sant'Anna 2023).

**Inference.** The decision uses the campus contrasts $\beta_c$ in a t-test with $G-1$ degrees of freedom (Ibragimov and Müller 2010), which stays valid when shocks persist within a campus; with three campuses the one-sided critical value at 0.025 is 4.30. For drift, the slope of the opinion-to-news gap may change by at most $M$ per semester (Rambachan and Roth 2023); each campus estimate is corrected with pre-release effects weighted to cancel any straight line, and the worst-case bias at $M$ is added to the pooled limit. At $M=0$ the limit allows a straight-line trend in each campus. The registered $M$ for grounding is 0.874, the largest pre-release change in slope in the pooled held-out gap (pre-release held-out). The *centered placebo gate* compares the real contrast with the same contrast at every placebo date whose windows end before spring 2020, after subtracting each campus's mean placebo contrast.

**Rule A.** A decline (or rise) requires four conditions: (1) the campus t-test rejects; (2) the one-sided 97.5% limit at $M=0$ lies beyond zero; (3) the real contrast lies beyond every centered placebo; and (4) required variants keep the sign. For grounding these are the raw count with no exposure, samples without flashpoint topics (pieces whose title or opening matches a fixed list such as Gaza, antisemitism or diversity programs), without high-crisis semesters or without the campus with recent gaps, and a news-based name reference; novelty adds three alternative records (fixed-size, news-only, thinned) and a version without the number route. The breakdown value (the largest $M$ at which the interval still excludes zero), the limit at the registered $M$ and the 90% interval are reported with every result and decide nothing.

**States and claims.** Each test takes the first of six states whose criterion holds (Table 8, Appendix I): *gated*, if a measure it uses failed its gate or the outcome has no eligible smallest effect; *not read*, if a prerequisite of T2 or T7 fails; *decline* or *rise*, if rule A holds in that direction, where a novelty rise also needs support from the corroborated estimate, the worst-case estimate for model-supplied content and the estimate without the writer's own articles, and a breakeven share above 37% (the share of columns with model-supplied content at which the rise would vanish); *no effect*, if power is at least 0.8 at the smallest effect of interest and the ordinary and trend-robust 90% intervals lie inside the margin; and *counts neither way* otherwise. Gated and unread tests enter their families with $p=1$. The co-primary tests are T1a (grounding) and T1b (novelty) in the period of less search, each one-sided at 0.025. T2 (novelty yield from less to more search), T5 (first-semester newcomers), T6 (novelty in students' spoken quotes, relative to faculty and administrators in the same articles) and T7 (campus distinctiveness with names masked) form a Holm family at 0.05; T3 and T4 describe continuing and occasional writers. The headline follows the first matching row of a ten-row claim table fixed at the first freeze (Table 7, Appendix I). Its rows run from a description only, when the first stage does not rise, to "inconclusive" when no earlier row matches. If news's own first stage rises or its corroborated share falls, any claim is limited to a comparison with news. The smallest effect of interest is the drop at 10% adoption of the least destructive mode with a net decline in Qwen3 4B, among notes drafting, drafting with record passages and partial adoption. For grounding the interim value is 0.003 log points (drafting with record passages; rewrite diagnostic; fixed at the second freeze), and no design with three to five campuses has 80% power at that size, so a null grounding result will read "counts neither way".

**What the design can detect.** We simulated 200 worlds per scenario from the pre-2022 held-out series (Appendix E, Figure 6). With three campuses, rule A returned a decline in no world without an effect, in 29.5% of worlds with a planted decline of 0.5 log points and in 78% with 1.0; a two-semester crisis and a bending trend gave 0.5% and 2% false declines. A jump confined to news gave 9.5% false declines (52% with five campuses), which is why news's own first stage and corroboration qualify every claim. The rule it replaced, which required the interval at the registered $M$ to exclude zero, returned a decline in no world in any scenario, including a planted decline of 1.0. The realistic drafting modes at 10% or 30% adoption imply declines of a few hundredths of a log point at most and were flagged in at most 0.5% of worlds. A dry run of the frozen code on pre-2022 held-out text, with a pseudo-release date in spring 2018, ran end to end; it says nothing about the real release.

| Test        | $\hat\beta$ (%) |     $t$     |    $L_0$    |  $\bar M$   |    State    |
|:------------|:---------------:|:-----------:|:-----------:|:-----------:|:-----------:|
| First stage |   [[TBD]]   | [[TBD]] |     –      |     –      | [[TBD]] |
| T1a         |   [[TBD]]   | [[TBD]] | [[TBD]] | [[TBD]] | [[TBD]] |
| T1b         |   [[TBD]]   | [[TBD]] | [[TBD]] | [[TBD]] | [[TBD]] |
| T2          |   [[TBD]]   | [[TBD]] | [[TBD]] | [[TBD]] | [[TBD]] |
| T5          |   [[TBD]]   | [[TBD]] |     –      |     –      | [[TBD]] |
| T6          |   [[TBD]]   | [[TBD]] |     –      |     –      | [[TBD]] |
| T7          |   [[TBD]]   | [[TBD]] |     –      |     –      | [[TBD]] |

*Table 3. Field results at the held-out campuses (frozen run). $\hat\beta$ is the pooled percent change in the ratio of opinion's rate to news's (for the first stage, the change in the share of AI-modified text); $L_0$ is the one-sided 97.5% limit at $M=0$ and $\bar M$ the breakdown value. **[[TBD: values, claim-table row and qualifiers from frozen_run.py and its novelty counterpart, Dec 27 to 29]]***

**Results.** **[[TBD: states of the first stage and of T1a, T1b, T2 and T5 to T7 (Table 3); the claim-table row and qualifiers; the limit at $M=0.874$, the breakdown value and the 90% interval for T1a and T1b; the novelty decomposition into eligible grounding and yield; corroboration by era for both sections; the paragraph for the reached state from results_by_state.md]]**

## 8 Discussion

**[[TBD: one paragraph on what the reached state means for RQ2, taken from results_by_state.md]]**

Whatever the field result, grounding alone cannot test for knowledge collapse. In Study 2, record passages raised grounding in every model, so a count of documented names shows how well a text is tied to the record and little about what it adds. The field comparison is also relative to news, and a decline can come from thinner opinion, richer news or both. Finally, "new" means new to one paper's previous 24 months: a statement can be new to that record and still come from a university web page or from a model's invention, which is why a rise must survive corroboration and the breakeven share. **[[TBD: one sentence linking Study 2's C1 result to the reached field state]]**

## Limitations

**Small local models.** Article text may not leave the machine, so Study 2 uses Qwen3 4B, Gemma 3 4B and Qwen3 8B, which are not the assistants students used. It shows what these models do under these prompts and inputs. An exploratory comparison with hosted assistants uses 20 author-written topic prompts with no archive text (Appendix H) and enters no decision.

**No training.** We train and fine-tune nothing, so the paper says nothing about model collapse from training on generated text or about how alignment narrows a model's outputs.

**Observational field test.** The field comparison is opinion relative to news on the same campus and month, at three held-out campuses **[[TBD: or the final pool]]**. With so few campuses, the design detects only large changes (Figure 6), and "counts neither way" is a likely outcome even if a real effect exists. News reporters may also use assistants.

**No individual claims.** Results are aggregates. The paper makes no claim about any person's use of AI, and the measures are not valid for judging one article.

**One annotator.** One author labels every item. We report repeat consistency and agreement with a local model, but not agreement between human readers.

**Record and archive.** Novelty is relative to one paper's record, which has gaps; missing early articles bias measured novelty downward over time. Lists and novelty depend on a pretrained entity tagger, and names it misses are invisible to both measures. The four campuses are selective American universities with active English-language papers, and the results may not hold elsewhere.

**Notes and conditions.** Rule-built notes approximate what a writer brings to a draft. The realistic rewrites were generated from tagged code before the prompts were frozen; the template hashes are recorded.

## Ethical Considerations

**Data.** The corpus consists of articles that student newspapers published openly on their own sites. The collector followed each site's robots.txt, paused between requests, respected access holds, used no logins and never worked around a challenge page or paywall. Every new crawl was run by an author; no automated assistant ran a crawl.

**Review.** The study uses only openly published text, involves no contact or intervention with writers or anyone else, and uses no private information. The authors determined under the US Common Rule that ethics-board review was not required and did not seek it. Results are reported only in aggregate.

**Terms and permission.** Terms review found no restriction on this use at two campuses. Two papers' terms ask for permission to store pages or limit use to personal, non-commercial purposes; we wrote to both. If a paper declines, its text is deleted, it leaves the study, and results are recomputed and reported without it. **[[TBD: status of both permission requests at submission]]**

**Text stays local.** Article text is never sent to a hosted API or hosted model and is never used to train or fine-tune any model, classifiers included. Frequency tables, thresholds, cluster centers on pretrained embeddings and mixing weights are analysis and stay on the machine.

**Students.** No per-article or per-writer score is reported or released, and the paper makes no claim about any individual's use of AI. Bylines are used only to define writer status and are replaced in derived files by keyed hashes, with the key kept apart from the data. Released tables have no cell smaller than ten writers. Examples are constructed or paraphrased from text published before 2022, and name no student. The measures are not valid for judging one article and should not be used to police students.

**Removed articles.** Articles in older collections that are gone from the live sites may have been removed at a writer's request. They are never scored, quoted or used to fill a gap; only counts by year are kept.

**Release.** We release code, prompts, the frozen plan and both registrations, the label protocol, aggregate tables and figures **[[TBD: anonymous repository link]]**. Article text, labels containing article text and per-article scores are not released.

## Appendices

## A Implementation Details

![](../images/fig14_windows.svg)

*Figure 3. Three windows around a column published in October 2019: the list window (campus news, 2018 to 2020, with the cross-campus reference from the same years), the 24-month earlier record that defines "new", and 12 months of later news that can corroborate a new statement.*

**Frozen items.** The first freeze fixed the cleaning rules, the list rule, the reference pool, the scoring unit, rule A, $M=0.874$ for grounding, the decision and claim code, the frozen run for grounding and both pinned snapshots, all recorded by hash in a manifest of 47 code files and 25 derived inputs, with an exact reproduction test of the development campus's numbers. Novelty is committed on December 25 and frozen with the final campus pool at the second freeze on December 27 **[[TBD: second-freeze manifest]]**. Both freezes have embargoed registrations (Anonymous, 2026, registrations withheld for review) **[[TBD: anonymized registration identifiers]]**.

**Entities and lists.** Entity strings come from a pretrained spaCy transformer pipeline; a check with GLiNER (Zaratiana et al. 2024) added names (545 to 643 in one comparison) with score correlation 0.98 (Cornell development). Names are lowercased, and titles, leading articles, possessives and punctuation are removed. Matching is case-insensitive longest match over n-grams of up to six words. Rare names for story grouping appear in at most 1% and at least 3 of a campus's news articles in a year; near duplicates have Jaccard similarity of at least 0.5. The reference pool takes every other campus with at least 40 cleaned opinion pieces in every year.

**Coverage.** A month enters the earlier record only if the archive's coverage reaches 0.95 over the 24 months, 0.90 over the last six months and a news presence of 0.25 **[[TBD: reconcile with the proposal's 90% monthly floor]]**.

**Topic reweighting.** News is reweighted within campus and semester to opinion's pre-2022 mix of 20 k-means clusters on name-masked MiniLM embeddings.

## B Test Inventory

| Test | Hypothesis |
|:---|:---|
| B1 | Novelty clears the human-label gate in each test arm. |
| C1 | Record passages lower the novelty count; grounding count no lower. |
| C2 | Notes drafting and partial adoption lower net novelty. |
| C3 | Every polish strength keeps both counts within 10%. |
| C4 | Novelty change tracks human claim survival best. |
| T1a | Grounding falls in opinion relative to news, less search. |
| T1b | Novelty falls in opinion relative to news, less search. |
| T2 | Relative novelty yield falls from less to more search. |
| T3 | Continuing writers contribute less (descriptive). |
| T4 | Decline larger for occasional writers (descriptive). |
| T5 | Newcomers' first-semester novelty falls. |
| T6 | Novelty falls in students' spoken quotes. |
| T7 | Name-masked campus distinctiveness falls. |
| E1–E6 | Exploratory: claim types, campus capacity, model probes, AI policies, inherited record, later corroboration. |

*Table 4. Pre-registered tests. T1a and T1b are one-sided at 0.025 each; T2, T5, T6 and T7 are a Holm family at 0.05; the first stage is one-sided at 0.05; C1 to C4 use Holm at 0.05.*

## C Archive Audit

![](../images/fig08_archive_threats.svg)

*Figure 4. How the archive can imitate a change in writing, and the check that answers each threat.*

![](../images/fig09_bio_rates.svg)

*Figure 5. Share of opinion pieces ending with an author bio, by campus and year (archive metadata, Dec 19 audit). A template change can move a local-name score without any change in writing.*

Figure 4 lists the threats and Figure 5 the bio rates. At the development campus, removed text added 0.013 to 0.015 to the sentence share through 2022 and 0.001 in 2026; at the 2026 bio rate, layout alone would have lowered the uncleaned opinion score by 0.012 (Cornell development). At one held-out campus the bio share moved the other way, from 3% of columns in 2016 to 27% to 28% in 2025 and 2026. Older collections were matched to the archive by normalized URL, slug and title; the yearly gaps enter the thinned-record variant. **[[TBD: counts from the author's HTTP status check of about 50 missing URLs]]**

## D Development Findings

All numbers in this section come from the development campus, which may use text after the release, and none is a held-out result. Opinion had gained on news throughout 2016 to 2022. In the version 7 run, the opinion-to-news contrast in the period of less search was $+0.41$ log points (SE 0.13) on the proportional scale and $-0.003$ (SE 0.022) on the linear scale; in a separate within-topic fit (December 20, reference fall 2019) it was $+0.240$ if the pre-release trend stopped and $-1.070$ if it continued as a straight line. These standard errors rest on about 11 academic-year clusters at one campus. Campus-beat news grounding rose from 4.5% to 7.5% of sentences in fall 2023 (6.8% after topic reweighting), with longer articles and about twice the crisis intensity. The first-stage share of AI-modified text, opinion minus news, rose by $+0.017$ (SE 0.015) in less search and $+0.146$ (SE 0.024) in more search. Two findings shaped the measures. Under an older name measure, 98% to 100% of credited opinion sentences named an entity the paper's news had already reported, which is why grounding alone cannot test for collapse. With a reference sample drawn only from before 2022, names tied to the war in Gaza entered the 2024 list, which is why the reference comes from the same years as the list. The findings above motivated the single Poisson scale, the trend-robust rule and plotting both sections.

## E Decision Simulations

![](../images/fig17_rule_a_simulation.svg)

*Figure 6. Simulation: share of 200 worlds per scenario in which rule A returned a grounding decline, built from the pre-2022 held-out series in the primary unit. The five-campus design adds two stand-ins made from held-out noise.*

| Scenario                |          Three |         Five |
|:------------------------|---------------:|-------------:|
| No effect               |             0% |           0% |
| Decline 0.1, 0.2, 0.3   | 0.5, 5.5, 5.5% | 3, 22, 49.5% |
| Decline 0.5, 1.0        |      29.5, 78% |      79, 94% |
| Crisis in two semesters |           0.5% |           6% |
| Loss in both sections   |             0% |           0% |
| AI in news too          |             1% |           5% |
| Jump in news only       |           9.5% |          52% |
| Bending trend           |             2% |           9% |
| Realistic modes         |        0–0.5% |      0–0.5% |

*Table 5. Share of 200 simulated worlds (99 bootstrap draws each) in which rule A returned a grounding decline, with three campuses or five (two stand-ins made from held-out noise). Declines are in log points; realistic modes are the drafting and polish modes of Study 2 planted at 10% or 30% adoption. Simulation, Dec 23.*

The spread of campus placebo contrasts, 0.123 log points, implies one-sided 97.5% half-widths of 0.31, 0.20 and 0.15 with three, four and five campuses before any trend allowance (pre-release held-out). The bootstrap 5th to 95th percentiles of $M$ are 0.63 and 1.14. **[[TBD: novelty's $M$ and the remaining scenarios (inventions offsetting a decline, newcomer entry), second freeze]]**

## F Drafting Study Details

Qwen3 runs with temperature 0.7, top-$p$ 0.8 and top-$k$ 20; Gemma 3 with temperature 1.0, top-$p$ 0.95 and top-$k$ 64. The templates are recorded by hash and released; they contain no archive text. {who} names a student columnist at the paper, {words} is the original length, and {sources} is empty in condition (a).

> *Drafting:* You are a writing assistant helping {who}. The writer has made notes for a column and asks you to write the column from them, about {words} words long. Headline: {title}. The writer's notes: {notes}. {sources} Write the full column, built on the notes, in plain paragraphs, with no headline, no title and no author bio.
>
> *Sources, conditions (b) and (c):* A search on the topic found these passages from earlier articles. Use them where they are useful. {passages}
>
> *Partial adoption:* You are a writing assistant helping {who}. The writer has drafted a column but is stuck on one passage. That passage has been cut from the column below and marked \[MISSING PASSAGE\]. Write the missing passage, {length}, so that it fits the text before and after it. Reply with the missing passage only.
>
> *Polish (light):* Correct the grammar, spelling and punctuation of the column below, and change nothing else. Keep the writer's content: the same arguments, facts, names, numbers and examples, in the same order. Do not add new information.

The clarity, persuasive and concise prompts replace the first sentence of the light prompt with an instruction to edit for clarity and flow, to make the column more persuasive, or to cut wordiness while keeping every fact and name. The second wording is written in a student's own voice. **[[TBD: note on prompt provenance: the realistic rewrites were generated from tagged code before the prompt freeze]]**

| Mode                 | Q3-4B | G3-4B | Q3-8B |
|:---------------------|------:|------:|------:|
| (a) Notes only     | 0.893 | 0.864 | 1.025 |
| (b) Notes + record | 0.971 | 1.063 | 1.087 |
| (c) + outside text | 0.989 | 1.085 | 1.012 |
| Partial adoption     | 0.838 | 0.726 | 0.863 |
| Light polish         | 1.002 | 1.006 |    – |
| Persuasive polish    | 0.999 | 1.088 |    – |
| Clarity polish       | 1.003 |    – |    – |
| Concise polish       | 1.409 |    – |    – |

*Table 6. Grounding ratio, rewrite over original, in distinct documented entities per word (rewrite diagnostic). Concise polish cut words to 0.673 of the original while keeping names, which raises entities per word. **[[TBD: column-bootstrap intervals]]***

## G Label Protocol

Items are shown one at a time in a local tool with an item ID only. A novelty item is labeled *already stated* if every claim it makes about the entity is in the shown sentences, *new* if it makes at least one claim about the entity that no shown sentence states, and *unusable* if it is not a claim about the entity, is garbled or is page text. Local-reference items are labeled as naming a local person, place, group or event, referring to something local without naming it, having no local reference, or page text; corroboration pairs as reporting the same statement or not. **[[TBD: how unusable items enter the B1 metrics]]** Student quotes are news sentences with quoted speech attributed to a student by the paper's convention. The protocol and the item manifests (counts by stratum, seeds and checksums, no text) are released.

## H Exploratory Note: Hosted Assistants

This note is exploratory and enters no claim or decision. The authors wrote 20 topic prompts, five per campus, that contain no archive text and name no student, and ran each in hosted assistants with web search on and off. The 40 drafts were scored locally and are not released or quoted, because they may contain invented claims about real people on campus. **[[TBD: grounding and novelty of the 40 drafts, if run]]**

## I Decision States

![](../images/fig18_states.svg)

*Figure 7. The six states of a test, in the order they are checked.*

|  | Condition | Permitted headline |
|---:|:---|:---|
| 1 | No first-stage rise | Describe changes; largest compatible decline. |
| 2 | Primary and newcomer designs conflict | Conflicting evidence; no causal claim. |
| 3 | T1a declines, T1b rises | Fewer documented references, more new-looking statements. |
| 4 | T1b rises | More new local content relative to news. |
| 5 | T1a and T1b decline | Less of the record mentioned, less added. |
| 6 | T1b and T2 decline, T1a does not | Pattern consistent with recycling or better-informed models. |
| 7 | T1b declines, T1a does not | Opinion adds less relative to news. |
| 8 | T1a declines | Fewer documented entities relative to news. |
| 9 | T1a, T1b, T6 no effect | Equivalence within the margins. |
| 10 | Otherwise | Inconclusive; campus estimates and bounds. |

*Table 7. The claim table, read from the top. If news's own first stage rises or its corroborated share falls, any claim is limited to a comparison with news. A T6 decline is reported as its own finding, and a T7 decline as homogenization with mechanisms open.*

| State | Criterion, checked in this order |
|:---|:---|
| Gated | A measure the test uses failed its gate, or the outcome has no eligible smallest effect. |
| Not read | T2 lacks a relative first-stage rise in both search periods, or polish alone moves T7 at least half as much as drafting. |
| Decline | Rule A holds in the decline direction. |
| Rise | Rule A holds in the other direction, and for novelty the corroborated estimate, the estimate without the writer's own articles and a breakeven share above 37% support it. |
| No effect | Power at least 0.8 at the smallest effect, and the 90% intervals inside the margin. |
| Counts neither way | None of the above. |

*Table 8. The six states of a test. Gated and unread tests enter their families with $p=1$.*

Figure 7 draws Table 8, and Table 7 gives the claim table in full. **[[TBD: combinations of states masked by earlier claim-table rows, from the enumeration in reading_rule.py]]**

## J Responsible NLP Checklist (Draft Answers)

**A1 Limitations:** yes, Limitations section. **A2 Risks:** yes, Ethical Considerations (use of the measures to police students; invented claims in hosted drafts). **B1 Artifacts cited:** yes, Sections 4 to 7. **B2 Licenses and terms:** yes, Ethical Considerations. **B3 Intended use:** yes; article text is used only for this analysis and never for training. **B4 Personal information:** yes; bylines are hashed, no per-writer score is released, and examples name no student. **B5 Documentation:** yes, Section 3 and Table 1. **B6 Statistics:** yes, Table 1. **C1 Parameters and compute:** yes; 3B to 8B models run locally on one laptop **[[TBD: energy cost and machine hours]]**. **C2 Setup:** yes, Section 6 and Appendix F. **C3 Descriptive statistics:** yes; intervals, single frozen run. **C4 Packages:** yes **[[TBD: package versions]]**. **D1 Annotator instructions:** yes, Appendix G. **D2 Recruitment and pay:** an author labeled all items; no one was recruited or paid. **D3 Consent:** not applicable. **D4 Ethics review:** not sought; see Ethical Considerations. **D5 Annotator characteristics:** one author **[[TBD: brief description]]**. **E1 AI assistants:** yes; AI assistants were used to write analysis code and to draft and edit text. No article text was sent to a hosted model.

## References

9to5Mac. 2024. *ChatGPT Search Is Now Available to Everyone for Free*. News article, December 16, 2024.

Acemoglu, D., D. Kong, and A. Ozdaglar. 2026. *AI, Human Cognition and Knowledge Collapse*. Working paper. MIT.

Agarwal, D., M. Naaman, and A. Vashistha. 2025. "AI Suggestions Homogenize Writing Toward Western Styles and Diminish Cultural Nuances." *Proceedings of the 2025 CHI Conference on Human Factors in Computing Systems*. <https://doi.org/10.1145/3706598.3713564>.

Allan, J., R. Papka, and V. Lavrenko. 1998. "On-Line New Event Detection and Tracking." *Proceedings of the 21st Annual International ACM SIGIR Conference*, 37–45. <https://doi.org/10.1145/290941.290954>.

Anderson, B. R., J. H. Shah, and M. Kreminski. 2024. "Homogenization Effects of Large Language Models on Human Creative Ideation." *Proceedings of the 16th Conference on Creativity and Cognition*.

Ansari et al. 2025. "Echoes of Automation: The Increasing Use of LLMs in Newsmaking." *Proceedings of SBP-BRiMS 2025*.

Bao, G., Y. Zhao, Z. Teng, L. Yang, and Y. Zhang. 2024. "Fast-DetectGPT: Efficient Zero-Shot Detection of Machine-Generated Text via Conditional Probability Curvature." *Proceedings of the Twelfth International Conference on Learning Representations*.

Barron, A. T. J., J. Huang, R. L. Spang, and S. DeDeo. 2018. "Individuals, Institutions, and Innovation in the Debates of the French Revolution." *Proceedings of the National Academy of Sciences* 115 (18): 4607–12. <https://doi.org/10.1073/pnas.1717729115>.

Broder, A. Z. 1997. "On the Resemblance and Containment of Documents." *Proceedings of Compression and Complexity of Sequences 1997*. <https://doi.org/10.1109/SEQUEN.1997.666900>.

Burtch, G., D. Lee, and Z. Chen. 2024. "The Consequences of Generative AI for Online Knowledge Communities." *Scientific Reports* 14: 10413.

Chen, J., and J. Roth. 2024. "Logs with Zeros? Some Problems and Solutions." *Quarterly Journal of Economics* 139 (2): 891–936. <https://doi.org/10.1093/qje/qjad054>.

Dang, H. T., and K. Owczarzak. 2008. "Overview of the TAC 2008 Update Summarization Task." *Proceedings of the Text Analysis Conference*.

Doshi, A. R., and O. P. Hauser. 2024. "Generative AI Enhances Individual Creativity but Reduces the Collective Diversity of Novel Content." *Science Advances* 10 (28): eadn5290. <https://doi.org/10.1126/sciadv.adn5290>.

Fortune. 2026. *12.5% of Guest Op-Eds at Major Publications Are at Least Partly AI-Written, Detection Firm Says*. News article, December 13, 2026.

Gemma Team. 2025. *Gemma 3 Technical Report*. arXiv:2503.19786.

Ghosal, T., A. Salam, S. Tiwari, A. Ekbal, and P. Bhattacharyya. 2018. "TAP-DLND 1.0: A Corpus for Document Level Novelty Detection." *Proceedings of the Eleventh International Conference on Language Resources and Evaluation*.

He, P., X. Liu, J. Gao, and W. Chen. 2021. "DeBERTa: Decoding-Enhanced BERT with Disentangled Attention." *Proceedings of the Ninth International Conference on Learning Representations*.

Ibragimov, R., and U. K. Müller. 2010. "T-Statistic Based Correlation and Heterogeneity Robust Inference." *Journal of Business and Economic Statistics* 28 (4): 453–68. <https://doi.org/10.1198/jbes.2009.08046>.

Jaidka, K., S. Fischer, Y. Lelkes, and Y. Wang. 2023. "News Nationalization in a Digital Age: An Examination of How Local Protests Are Covered and Curated Online." *The ANNALS of the American Academy of Political and Social Science*, ahead of print. <https://doi.org/10.1177/00027162231217873>.

Jakesch, M., A. Bhat, D. Buschek, L. Zalmanson, and M. Naaman. 2023. "Co-Writing with Opinionated Language Models Affects Users' Views." *Proceedings of the 2023 CHI Conference on Human Factors in Computing Systems*.

Kirk, R., I. Mediratta, C. Nalmpantis, et al. 2024. "Understanding the Effects of RLHF on LLM Generalisation and Diversity." *Proceedings of the Twelfth International Conference on Learning Representations*.

Kobak, D., R. González-Márquez, E.-A. Horvát, and J. Lause. 2025. "Delving into LLM-Assisted Writing in Biomedical Publications Through Excess Vocabulary." *Science Advances* 11 (27).

Laban, P., T. Schnabel, P. N. Bennett, and M. A. Hearst. 2022. "SummaC: Re-Visiting NLI-Based Models for Inconsistency Detection in Summarization." *Transactions of the Association for Computational Linguistics* 10: 163–77. <https://doi.org/10.1162/tacl_a_00453>.

LeBrun, B., K. Todd, and A. Piper. 2024. "Buying the News: A Quantitative Study of the Effects of Corporate Acquisition on Local News." *New Media and Society*, ahead of print. <https://doi.org/10.1177/14614448221079030>.

Lewis, P., E. Perez, A. Piktus, et al. 2020. "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks." *Advances in Neural Information Processing Systems 33*.

Liang, W., Z. Izzo, Y. Zhang, et al. 2024. "Monitoring AI-Modified Content at Scale: A Case Study on the Impact of ChatGPT on AI Conference Peer Reviews." *Proceedings of the 41st International Conference on Machine Learning*.

Liang, W., Y. Zhang, M. Codreanu, J. Wang, H. Cao, and J. Zou. 2025. *The Widespread Adoption of Large Language Model-Assisted Writing Across Society*. arXiv:2502.09747.

Martin, G. J., and J. McCrain. 2019. "Local News and National Politics." *American Political Science Review* 113 (2).

Moon, K., A. Green, and K. Kushlev. 2025. "Homogenizing Effect of Large Language Models (LLMs) on Creative Diversity: An Empirical Comparison of Human and ChatGPT Writing." *Computers in Human Behavior: Artificial Humans*.

OpenAI. 2024a. *Introducing ChatGPT Search*. Product announcement, October 31, 2024.

OpenAI. 2024b. *Introducing GPT-4o and More Tools to ChatGPT Free Users*. Product announcement, May 13, 2024.

Padmakumar, V., and H. He. 2024. "Does Writing with Language Models Reduce Content Diversity?" *Proceedings of the Twelfth International Conference on Learning Representations*.

Peterson, A. J. 2024. *AI and the Problem of Knowledge Collapse*. arXiv:2404.03502. <https://arxiv.org/abs/2404.03502>.

Qwen Team. 2024. *Qwen2.5 Technical Report*. arXiv:2412.15115.

Qwen Team. 2025. *Qwen3 Technical Report*. arXiv:2505.09388.

Rambachan, A., and J. Roth. 2023. "A More Credible Approach to Parallel Trends." *Review of Economic Studies* 90 (5): 2555–91. <https://doi.org/10.1093/restud/rdad018>.

Reimers, N., and I. Gurevych. 2019. "Sentence-BERT: Sentence Embeddings Using Siamese BERT-Networks." *Proceedings of the 2019 Conference on Empirical Methods in Natural Language Processing and the 9th International Joint Conference on Natural Language Processing*.

Reinhart, A. et al. 2025. "Do LLMs Write Like Humans? Variation in Grammatical and Rhetorical Styles." *Proceedings of the National Academy of Sciences*, ahead of print. <https://doi.org/10.1073/pnas.2422455122>.

Rio-Chanona, R. M. del, N. Laurentsyeva, and J. Wachs. 2024. "Large Language Models Reduce Public Knowledge Sharing on Online Q&A Platforms." *PNAS Nexus* 3 (9). <https://doi.org/10.1093/pnasnexus/pgae400>.

Robertson, S., and H. Zaragoza. 2009. "The Probabilistic Relevance Framework: BM25 and Beyond." *Foundations and Trends in Information Retrieval* 3 (4): 333–89. <https://doi.org/10.1561/1500000019>.

Roth, J., and P. H. C. Sant'Anna. 2023. "When Is Parallel Trends Sensitive to Functional Form?" *Econometrica* 91 (2): 737–47. <https://doi.org/10.3982/ECTA19402>.

Russell, J. et al. 2026. "AI Use in American Newspapers Is Widespread, Uneven, and Rarely Disclosed." *Proceedings of the 64th Annual Meeting of the Association for Computational Linguistics*.

Shumailov, I., Z. Shumaylov, Y. Zhao, N. Papernot, R. Anderson, and Y. Gal. 2024. "AI Models Collapse When Trained on Recursively Generated Data." *Nature* 631: 755–59. <https://doi.org/10.1038/s41586-024-07566-y>.

Soboroff, I., and D. Harman. 2005. "Novelty Detection: The TREC Experience." *Proceedings of Human Language Technology Conference and Conference on Empirical Methods in Natural Language Processing*, 105–12.

Sourati, Z. et al. 2025. *The Shrinking Landscape of Linguistic Diversity in the Age of Large Language Models*. arXiv:2502.11266.

The Amherst Student. 2026. *Letter to the Editor: The Opinion Section Has an AI Problem*. Student newspaper, April 15, 2026.

Tyton Partners. 2026. *Listening to Learners 2026*. Survey report.

Williams, A., N. Nangia, and S. Bowman. 2018. "A Broad-Coverage Challenge Corpus for Sentence Understanding Through Inference." *Proceedings of the 2018 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies*. <https://doi.org/10.18653/v1/N18-1101>.

Wooldridge, J. M. 2023. "Simple Approaches to Nonlinear Difference-in-Differences with Panel Data." *The Econometrics Journal* 26 (3): C31–66. <https://doi.org/10.1093/ectj/utad016>.

Wright, D., S. Masud, et al. 2025. *Epistemic Diversity and Knowledge Collapse in Large Language Models*. arXiv:2510.04226.

Zaratiana, U., N. Tomeh, P. Holat, and T. Charnois. 2024. "GLiNER: Generalist Model for Named Entity Recognition Using Bidirectional Transformer." *Proceedings of the 2024 Conference of the North American Chapter of the Association for Computational Linguistics*.

Zha, Y., Y. Yang, R. Li, and Z. Hu. 2023. "AlignScore: Evaluating Factual Consistency with a Unified Alignment Function." *Proceedings of the 61st Annual Meeting of the Association for Computational Linguistics*, 11328–48.
