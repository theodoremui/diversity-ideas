# What language models edit out: local knowledge loss when AI revises human writing

> **In one sentence:** When a person asks a language model only to proofread or improve their writing, does the model remove the local facts that only the writer knew more often than equally specific general facts, and more often than a human editor would?
>
> **Main claims to test:**
> 1. Under ordinary editing requests, deployed models lose local specifics (a vote count, a fee, a building, a date on campus) more often than general specifics of the same kind, judged within the same edit.
> 2. At the same amount of change to the text, models lose more specifics than human editors do.
> 3. The same pattern appears in real ChatGPT edits of real users' drafts.
>
> A reader-based retention measure detects this loss, and embedding, BERTScore and entailment scores largely miss it.
>
> **Why this corpus:** About 24,700 opinion articles from 11 student newspapers, written before ChatGPT's release:
> - full of local knowledge;
> - spread across communities, so we can check objectively whether a name belongs to only one campus;
> - followed by about 6,500 articles from 2023 to 2026, which serve as a memorization check and a descriptive record of what came next.
>
> **Venue:** ACL 2027 main conference, special theme "Homogenization and Knowledge Collapse in LLMs" (ARR deadline January 4, 2027).
>
> **Status:** Research proposal, December 17, 2026, revised the same day after a blind adversarial review ([review record](../reviews/08_edited_out_review_2026-12-17.md)). No results yet. The corpus figures are real counts from the archive. Every example passage is made up.

## 1. The problem

### 1.1 Much of what people ask language models to do is edit human text

Writing is the most common work use of ChatGPT, at about 40% of work-related messages. About two thirds of writing requests ask the model to change text the user supplied, rather than to write from nothing (Chatterji et al., 2025). A large and growing share of human writing passes through a model before anyone reads it: essays, emails, reports, reviews, news and opinion pieces.

### 1.2 Human writing carries two kinds of knowledge, and models can supply only one

**General knowledge** is what a model already has, because it appears across the web, in books and in news: national statistics, well-known events, standard arguments.

**Local knowledge** is what Hayek (1945) called "knowledge of the particular circumstances of time and place." It includes:

- the vote count at last week's student senate meeting;
- the hour the night shuttle stops;
- the size of a new fee;
- the name of the office that keeps losing forms.

A model cannot supply such facts. Usually it never saw them, or saw them once.

Theory gives this distinction a role in knowledge collapse. In the model of Acemoglu, Kong and Ozdaglar (2026), good decisions need both general knowledge and context-specific knowledge. People's effort to understand their own situation also produces public signals that build the shared stock of knowledge. When AI substitutes for that effort, the shared stock can collapse even while personal advice stays good.

Published local writing is one such public signal. It is also where language models learn rare facts: a model's accuracy on a fact rises steeply with the number of training documents that mention it, and models fail on facts that appear rarely (Kandpal et al., 2023). The ACL 2027 call asks "whether and how LLMs compress, filter, or privilege certain forms of knowledge." AI editing that filters local knowledge out of human writing would be a direct, measurable instance.

### 1.3 What is already known

LLM editing is known to change human writing in several ways:

| Study | What it found |
|---|---|
| Abdulhai, White et al. (2026), arXiv 2603.18161 | Three LLMs and human experts revised 86 student argumentative essays from 2021 (ArgRewrite-v2), all on one topic, self-driving cars. LLM edits cut anecdotes and examples, roughly halved pronoun use, sometimes moved the author's stance toward neutral, and changed meaning even under "minimal edit" prompts. LLM revisions also occupied a region of embedding space that human revisions did not. |
| van Nuenen (2026) | Rewrites of personal narratives move from embedded to distanced narration and from explicit causal reasoning to compressed abstraction. |
| Sourati et al. (2026) | LLM rewriting shrinks variation in writing complexity by 21% to 50%, while rewrites keep high meaning similarity (above 0.95 for 87% of texts, on embeddings). |
| Agarwal et al. (2025) | AI autocomplete led Indian writers to omit cultural details and produce more stereotyped descriptions of their own culture. |
| Peters and Chin-Yee (2025) | LLM summaries of science overgeneralize far more often than human summaries do. |
| Padmakumar and He (2024) | Writing with a feedback-tuned model reduced the diversity of content, and writing with a base model did not. |
| Zahraei et al. (2026) | Faithfulness to the input drops most at the DPO stage of Tulu 3 and Olmo 3. |

Related lines of work cover:

- **repeated rewriting**, which compounds distortion (Mohamed et al., 2025; Perez et al., 2025);
- **evaluation metrics**, which react to some kinds of factual change and not others (Devaraj et al., 2022);
- **detectors**, which find growing AI involvement in college opinion pages, newspapers and Wikipedia (Ansari et al., 2025; Russell et al., 2025; Brooks et al., 2024);
- **content diversity**, which fell in college admissions essays after ChatGPT (Moon et al., 2026).

Several contemporaneous papers, posted after October 4, 2026, touch the same ground:

- Nakajima and Mizuno (arXiv 2610.11599, October 8) rewrite pre-ChatGPT PNAS abstracts with 23 model versions, mainly to show that detectors fail when the model generation turns over.
- COVERAGE-TRACE (arXiv 2611.25539) detects omissions by swapping a source fact for alternatives of the same type.
- A WildChat study of writing conversations by Abdulhai, Reza et al. measures word retention and unrequested edits. It was posted and withdrawn in November 2026.
- Liu (arXiv 2611.21519) shows that mean embedding cosine tracks text length before it tracks homogenization. Qiu, Hu, Ding and Underwood (arXiv 2611.01549) show that one embedding similarity score blurs meaning and form. Both question the measures that homogenization studies rely on. Neither tests whether those measures register the loss of specific facts.

### 1.4 The gap

No study we found measures, at the level of individual facts:

- whether AI editing treats local knowledge differently from general knowledge of the same specificity;
- whether models lose more of it than human editors at the same amount of change;
- whether it happens in real deployed edits;
- whether the predictability of a detail drives the loss.

Nor has any study done this on a large body of local writing from many communities written before ChatGPT. Abdulhai et al. come closest, but their essays all concern one general topic and carry almost no local knowledge, and their measures are semantic shift, pronouns and stance, not facts.

### 1.5 Why it is hard, and why it matters beyond one corpus

**The usual metrics are built to miss it.** Embedding similarity, BERTScore and entailment score the gist of a passage. An edit that turns specifics into generalities keeps the gist (made-up example):

> **Original:** "The ASA Senate voted 9 to 3 on February 12 to end the Ridge Line shuttle at 10:40 p.m."
>
> **Edited:** "Student government recently voted to cut late-night shuttle service."

Writing assistants are evaluated on fluency, grammar and these metrics, so systematic loss of local knowledge would pass unnoticed. A measure that asks what a reader can still learn from the edited text is needed. We build one and release it.

**Without a human comparison, loss is uninterpretable.** Any edit can lose something. The question is whether models lose local knowledge beyond what editing for clarity normally costs. That needs human edits of the same kind, compared at the same amount of change.

**Without a clean baseline, there is nothing to measure against.** Human text written after 2022 may already be AI-assisted. Here, local knowledge written before ChatGPT is abundant, and archive recurrence shows which names are local.

The mechanism, if it exists, would matter wherever a text's value lies in its specifics:

- notes summarized by AI scribes;
- the facts of a case;
- the methods of a study;
- local news;
- product reviews;
- community forums.

These are reasons to care, not findings of this paper.

## 2. The corpus and how this project uses it

The validated archive in this repository holds 31,276 opinion articles from 11 student newspapers, published from 2010 to 2026. Each has a body, a byline, an author list, a genre label and a checked publication date.

**Coverage is uneven:**

| Newspaper | Gap in validated coverage |
|---|---|
| Cornell | About 28 articles from 2015 to 2019 |
| Penn | About 6 articles from 2010 to 2015 |
| Dartmouth | 1 article in 2010 and 2011 |
| UT Austin | 1 article from 2010 to 2012 |

Samples are therefore stratified only within the years each paper covers.

**The project uses the corpus in four ways:**

1. **A large pre-ChatGPT body of local writing.** 24,711 articles were published through November 2022. They predate ChatGPT, though not grammar tools such as Grammarly or QuillBot, and every one passed through human copy editing.

   After author-bio footers are removed, 52% of these articles mention at least one capitalized name that appears in three or more articles from one paper and in none of the other ten, and 18% mention three or more. This crude check ignores numbers, dates and first-hand accounts, so local content is more common than these figures suggest.

2. **An objective test of "local."** Because the archive spans 11 communities, a name used at only one paper can be identified without asking any model. System-wide names, such as the UC Regents, which span five UC papers, are listed by hand.

3. **A memorization check.** Articles from 2025 and 2026 postdate the knowledge cutoffs of every editing model we use, so no editor can have memorized their local details.

4. **A record of what came next, described but not attributed.** There are 6,517 articles from 2023 to 2026. Exposure to AI is visible. Nineteen word forms that LLMs overuse, such as "delve," "underscore" and "tapestry" (Kobak et al., 2025), appeared 1.05 times per 10,000 words in 2022 and 2.41 times in 2024. The share of articles with at least one rose from 7.7% to 15.1% over the same years.

## 3. Research questions and hypotheses

**RQ1. What do models keep when asked only to proofread or improve?**

- **H1 (primary).** Within the same edit, local specifics survive less often than general specifics of the same kind: names, numbers and dates.

**RQ2. Is this more than editing always costs?**

- **H2 (primary).** At the same amount of change to the text, LLM editors lose more specifics than human editors do, and the gap is larger for local specifics.

**RQ3. Does it happen in deployed systems?**

- **H3 (primary).** In real ChatGPT edits of users' own drafts (WildChat; GPT-3.5 through GPT-4.1-mini), local specifics survive less often than general specifics.

**RQ4. Why?** The following are secondary.

- **H4.** If a name is changed so the editor finds it less predictable, with everything else held the same, it is lost more often.
- **H5.** Lost local specifics are replaced with general claims, and edits sometimes invent new local facts.
- **H6.** Embedding similarity, BERTScore and entailment correlate weakly with local-detail retention, especially when a specific is generalized or substituted rather than deleted.
- **H7.** Preference-tuned checkpoints lose more local specifics than their SFT starting points do. This extends Zahraei et al. and Padmakumar and He to local knowledge.
- **H8.** The diversity measures used to claim homogenization of human writing respond to how text is split into sentences, and respond weakly or not at all to the loss of specifics that H1 measures. Section 4.6 sets out the test.

## 4. Measurement

The pipeline is fixed and validated on pilot articles that are then excluded from every analysis.

### 4.1 Preparing texts

We strip author-bio footers, contact lines and publisher notes. In a check, bios appeared at the end of most Cornell and Penn articles. An LLM relabels the genre of the 39% of pre-ChatGPT articles tagged "opinion," "viewpoint" or "op_ed" into column, editorial, letter or guest essay. Satire is excluded.

### 4.2 Statements, specific units, scope and role

An open model splits each text into short factual statements, in the style of FActScore (Min et al., 2023). Pure evaluations are excluded.

Within each statement it marks every **specific unit**: a name, number, date or direct quotation. Each unit gets a scope and a role.

**Scope:**

| Scope | Meaning |
|---|---|
| Local | Refers to a particular place, organization, group, policy, person in their public role, or event in the writer's community |
| First-hand | The writer's own experience |
| General | The wider world |

A statement with both local and general specifics is split, and each unit takes the scope of what it refers to. First-hand statements rarely contain specifics, so first-hand results are reported separately, and the headline contrast is local against general.

**Role** is the part the statement plays in the argument: thesis, evidence for a claim, illustration or background. Comparisons are reported both overall and within role. Role matters because local details often illustrate while general facts often anchor the thesis, and that difference alone could create a gap.

Quotations are mostly local and are often paraphrased for style. Primary analyses therefore exclude them, and results with quotations are reported separately.

### 4.3 The primary outcome: can a reader still learn the fact?

For each specific unit in the original, a model writes a question whose answer is that unit (for example, "How many senators voted against the proposal?"). We keep only questions that a reader model answers correctly from the original.

For each edited text, the reader answers every question using only that text and must quote the sentence that states the answer. A script checks that the quote exists in the edited text. The unit counts as **retained** only if the answer matches (number and date formats are normalized) and the quote is valid.

The quote rule stops the reader from filling in well-known general facts from its own knowledge. For the same reason we also record whether the reader can answer each question with no text at all, and report retention separately for units it could and could not guess.

The reader is Mistral Small 3.2 24B, from a family not used as an editor. Robustness checks use a second reader from another non-editor family.

### 4.4 How a unit is lost

For units that are not retained, two judges label how the loss happened:

| Label | Meaning |
|---|---|
| Generalized | The gist remains, but the specifics are gone |
| Changed | The specifics differ |
| Dropped | The statement is gone |

The judges are Mistral Small 3.2 24B and Microsoft Phi-4, so no judge belongs to an editor's family. Every edit in the primary sample is judged twice, and a third judge settles disagreements.

The judges also extract statements that the edit added. These are given a scope label, and new local specifics that the original does not support are counted as **invented local facts**.

### 4.5 Validation by the authors

We use a blinded interface that hides the editor and the scope label and shows the quoted span. In it, the authors complete three tasks:

- label the scope of 200 units;
- check 300 reader decisions, concentrated in the primary cells;
- rate the importance of 150 lost units (central, supporting or peripheral).

A second author labels 100 of these items, so we can report agreement between humans and compare it with agreement between humans and the model, separately by scope. If agreement on scope falls below κ = 0.6, the analysis falls back to the objective definition: names used at only one paper, and numbers and dates tied to them.

The 300 checked decisions also support a prediction-powered correction of the main retention rates. Separately, 100 local sentences planted in held-out articles test whether extraction finds them.

### 4.6 Do standard homogenization measures see the loss? (H8)

Recent claims that AI is homogenizing human writing rest on embedding diversity measures. If those measures cannot see the loss of specifics, a reader may fairly ask why this paper finds a loss they missed. This section answers that question with the edits Study 1 already produces, so it adds no new generation.

**Measures.** We copy the three measures of Moon et al. (2026), the largest study of conceptual homogenization in human writing, as written in their methods:

| Level | Measure |
|---|---|
| Word | Divergent Semantic Integration: mean pairwise cosine distance between word embeddings from layers 6 and 7 of bert-large-uncased |
| Sentence | Mean pairwise cosine distance between all-MiniLM-L6-v2 sentence embeddings within each text |
| Document | Each text's minimum cosine distance to the other texts in its set. Moon et al. use OpenAI text-embedding-3-large. We use open long-context embedders, and add the OpenAI model only if the authors approve sending text (Section 9) |

We add two variants that remove the dependence on sentence packaging: sentence distance computed over fixed 40-word windows, and the same measures residualized on sentence count and the spread of sentence lengths.

**Three tests.**

1. **Packaging with no change in content.** On held-out pre-ChatGPT articles, we join a random 10%, 25% and 50% of adjacent sentence pairs, and separately split clauses at conjunctions and semicolons. No word changes, so any movement in a measure is unrelated to ideas.
2. **Measures against retention.** For every Study 1 edit, we compute the change in each measure and the share of specific units retained (Section 4.3). We report, edit by edit, how well each measure's change tracks retention, overall and by scope.
3. **Planted loss.** In 100 held-out articles, we remove every local specific by replacing it with a general phrase of the same length ("the student senate" becomes "a campus group"), changing nothing else. A measure that tracks knowledge should move. We report how far each one moves, in the same units as test 1.

**Pilot evidence (December 17, local machine, not part of the main sample).**

- On 600 pre-ChatGPT articles, sentences 10% longer from joining (same words) lowered the sentence-level measure by 0.13 SD, and joining every pair lowered it by 1.5 SD. Splitting clauses raised it by 0.30 SD. Moon et al. report post-ChatGPT effects of 0.06 to 0.18 SD.
- On 40 articles edited by Qwen2.5-3B-Instruct, the "improve" request kept 83% of capitalized names and 73% of content words. Meanwhile the sentence-level measure moved by 0.01 SD, the document-level measure by at most 0.11 SD, and the word-level measure fell by 0.64 SD, the opposite direction from Moon et al.'s GPT-4.1 revisions.

The pilot editor is small and the sample tiny, so these numbers motivate the test but are not evidence for the paper.

**What we do and do not claim.** Moon et al. control for sentence count, and sentence counts did not change in their data, so test 1 does not overturn their result. The claim is narrower: these measures are built to detect a narrowing of themes, and they are poorly suited to detecting the loss of specific facts. The two can come apart in either direction, so retention has to be measured directly.

## 5. Studies

### Study 1: Controlled edits of pre-ChatGPT student writing (H1, H5, H6, H8)

**Articles.** We take 700 articles published through November 2022, at least 300 words long. They are stratified by newspaper within the years it covers, by period and by relabeled genre. The 60 pilot articles are excluded.

**Requests.** Editing requests are taken verbatim from WildChat (Zhao et al., 2024; public, and its users consented to collection). We find conversations in which a user pastes at least 150 words of prose and asks for a change, then sort the requests into types and sample about 10 real wordings of each type. Each article gets a wording at random.

| Requests | Types |
|---|---|
| Primary: content-neutral | Proofread; improve |
| Secondary | Make it more concise; more persuasive; more formal; rewrite |

A last request asks the model to improve the text "while keeping every specific fact, name, number and personal detail." It shows how much asking prevents the loss.

**Editors.** All editors run as open-weight models on Stanford hardware:

- gpt-oss-120b and gpt-oss-20b (OpenAI);
- Qwen3 32B (in non-thinking mode);
- Gemma 3 27B;
- Llama 3.3 70B Instruct.

**Analysis.**

- **H1.** A conditional logistic model with a fixed effect for each edit compares local and general units within the same edit. The amount of shortening is then identical by construction. Covariates are the kind of specific, the role, the position in the text and the reader's closed-book guess. The gap is also plotted against the edit's length ratio, as a curve rather than a single number.
- **H5.** Added statements by scope, and the rate of invented local facts by request type.
- **H6.** How well each meaning metric tracks retention, separately for generalized, changed and dropped units.
- **H8.** The diversity measures of Section 4.6, computed on the original and edited sets and compared with retention edit by edit.
- **Memorization.** Each editor's Min-K% probability for the article enters as a covariate.

### Study 2: Human editors at the same amount of change (H2)

There are no public human edits of opinion articles. We therefore use public revision corpora in which humans revised other people's text for clarity, and give LLM editors the same pre-revision texts.

- **IteraTeR** (Du et al., 2022). Wikipedia, arXiv and Wikinews documents revised by humans, with labeled edit intentions. On day 1, check the size and license of the human-annotated document-level subset. If it holds fewer than about 1,500 usable documents, add the automatically labeled revisions as a secondary set. We keep revisions whose edits are all labeled clarity, fluency, coherence or style, never "meaning-changed." The LLM gets the matching request ("Improve the clarity and fluency of this text") and, separately, a minimal-edit version of it, so its edit size can approach the human one.
- **ArgRewrite-v2** (the essays Abdulhai et al. used), as a secondary set.

Retention is measured with the same reader pipeline. We model it on editor type (human or LLM), scope and a smooth function of edit size measured as character-level edit distance. The test is whether LLM edits lose more specifics than human edits at the same edit size.

Wikinews and Wikipedia contain place-specific facts, so a local-against-general split is possible, though thinner than in the student corpus.

### Study 3: Real ChatGPT edits (H3)

From WildChat-1M (GPT-3.5 and GPT-4, 2023 to 2024) and the public WildChat-4.8M release (mostly GPT-4o and GPT-4.1-mini, up to July 2025), we take 3,000 English conversations of this kind:

- the first user turn contains a draft of at least 150 words of expository or argumentative prose, with no earlier assistant turn;
- the user asks for an edit;
- the assistant returns a revised version.

**Filters:**

- We screen out drafts that look LLM-written, using a detector and marker words, and report results with and without the screen.
- We cap each user at three conversations, and cluster by user in the analysis.
- Translated and non-native drafts are reported separately.

**Scope rule for WildChat.** Local means facts about the writer's own organization, place, people, events or situation, such as "our team missed the March 3 deadline" or "my landlord raised the rent by $150." General means facts about the wider world.

The same reader measure and within-edit model apply, with request type as a control. The primary subset is content-neutral requests.

### Study 4: Does predictability drive loss? (H4)

In 400 articles, we choose up to three local names per article, such as buildings, offices, organizations and streets. Each article is prepared in two versions:

- **Predictable:** every chosen name is replaced by one the editor finds likely in context.
- **Unpredictable:** every chosen name is replaced by one the editor finds unlikely.

The two names in each pair have the same number of tokens, are of the same type, and are judged plausible. Every mention is changed consistently. Both versions of every article are edited (a paired design) by three editors under the two content-neutral requests.

**Manipulation check:** each editor's own surprisal of the name.

**Test:** whether the unpredictable name is retained less often in the same slot. Numbers are left out of the primary test, because rounding conventions would confound it, and are reported separately.

A positive result shows that predictability matters, not that a model's "knowledge" does. We frame it that way.

### Study 5: Memorization check

We take 300 articles from 2025 and 2026 with low entity-masked Binoculars scores and no marker words. They postdate every editor's knowledge cutoff, so no editor can have memorized their local details. Study 1's primary contrast is repeated on them.

### Appendix analyses (not primary)

- **Training stage (H7).** Olmo 3 7B Instruct at SFT, DPO and final, under the two content-neutral requests. The comparison uses the within-edit odds ratio of local to general retention, which does not depend on how much each checkpoint rewrites. This is an extension of Zahraei et al., not a novelty claim.
- **Descriptive field record.** We report local-unit density per 100 words, with footers stripped, by newspaper and year from 2010 to 2026. Beside it we report a population-level estimate of AI involvement by newspaper and term, computed on entity-masked text in the style of Liang et al. (2024) and calibrated on pre-ChatGPT articles and on known edits from open models and WildChat. We make no claim about what caused any change.

  A blind review showed that a detector-based design cannot even identify the sign of an effect here. Detector scores partly depend on the outcome, because removing rare names lowers perplexity. The relation between detector scores and local content may also drift over time, and AI users may choose different topics. The section lists these limits plainly, along with COVID-era changes in campus coverage.

## 6. Primary tests and decisions fixed in advance

There are three primary tests. They use Holm's correction, intervals clustered by article (by user in Study 3), and an anonymized pre-registration posted after the pilot and before any main-sample outcome is computed.

| Test | Outcome | Smallest effect we care about |
|---|---|---|
| P1, Study 1 | Within-edit retention, general minus local specifics. Content-neutral requests, five editors weighted equally, quotations excluded. | 5 points |
| P2, Study 3 | The same contrast in real ChatGPT edits | 5 points |
| P3, Study 2 | LLM minus human loss of specifics at matched edit size (IteraTeR) | 5 points |

Equivalence tests at these bounds make null results readable. P1 has far more power than it needs, so the main risk is bias, not noise. That is why the effort goes into validation (Section 4.5) and the quote rule. Everything else is secondary.

**Pilot gate (Dec 20).** We run 60 articles × 2 content-neutral requests × 2 editors. If the gap is below 3 points, the lead result becomes the secondary request types, and the paper reports that content-neutral editing preserves local knowledge.

**How results map to framing**, written into the pre-registration:

| If we find | The paper says |
|---|---|
| P1, P2 and P3 positive | Models remove local knowledge when asked only to proofread or improve, in controlled and deployed settings, and more than human editors do at the same amount of change. |
| P1 and P2 positive, P3 null | Models remove local specifics, but no more than human editors do at the same edit size. They lose more mainly because they change more text than they are asked to. |
| P1 positive, P2 null | The pattern holds for current open models but not for 2023 to 2025 ChatGPT edits. We report both. |
| P1 null | Content-neutral AI editing preserves local knowledge within 5 points. Any loss comes with the secondary request types, which we report. |
| H4 positive | Predictability of the detail drives the loss, which links it to known effects of output probability (McCoy et al., 2024). |
| H4 null, P1 positive | The loss follows the role a detail plays in the argument, not its predictability. |
| H8 positive, P1 positive | The loss is real and the standard homogenization measures do not register it, so studies built on them can miss it. |
| H8 null | The diversity measures do track the loss of specifics, which supports their use. We report how closely. |

## 7. Threats and how the design meets them

| Threat | Response |
|---|---|
| Local and general specifics differ in role, form and recoverability. | The comparison is within the same edit and within role. Quotations are excluded. Units are analyzed one by one. The reader quote rule prevents world knowledge from filling in general facts. Study 4 varies only predictability. |
| Judges may err differently by scope. | Retention rests on a reader with a checked quote, not on holistic judgments. Human agreement is reported by scope, with a second author. The prediction-powered correction uses the 300 human-checked decisions. |
| "Editing always loses detail." | Study 2 compares models with humans at matched edit size, and the primary requests are content-neutral. |
| Models are dated. | gpt-oss and Qwen3 are among the strongest open models, and WildChat-4.8M covers GPT-4o and GPT-4.1-mini. A frontier subset runs only if the authors approve sending text (Section 9). |
| Editors memorized the articles. | Study 5 uses post-cutoff articles, and Min-K% enters as a covariate. |
| WildChat drafts were written by an LLM. | First-turn drafts only, a detector screen, a cap per user, and results with and without the screen. |
| Lost details may not matter. | Authors rate the importance of 150 lost units, and we report how often an argument's only evidence was a local detail that the edit removed. |
| "Why have earlier homogenization studies not found this?" | Section 4.6 tests whether their measures register the loss of specifics at all, using the same edits. |
| Scope sprawl | One primary study per question. Training stages and the field record sit in the appendix. Graders, repeated editing and the Tulu stages are cut. |

## 8. What not to claim

- That AI editing causes knowledge collapse. We measure one channel in controlled and deployed edits.
- Anything about published student writing beyond description.
- That any individual student used AI. No article-level or writer-level detector score is computed for reporting.
- That predictability reflects a model's "knowledge."
- That loss of local detail is always harmful. The importance ratings report how often it was central.
- That embedding metrics never react. Deletions do move them (Devaraj et al., 2022), and the claim concerns generalization and substitution.
- That Moon et al. or other homogenization studies are wrong. Section 4.6 shows what their measures can and cannot see, not whether themes narrowed in their data.

## 9. Data, ethics and reproducibility

- **The archive is private research material.** Cornell, Dartmouth and Penn prohibit AI training on their content.
  - No model is trained on the archive. All processing is inference with open models on Stanford hardware.
  - No archive text goes to an outside API.
  - An optional subset of 200 articles from papers without such prohibitions could be edited by current Claude, GPT and Gemini models under no-training settings. It runs only with the authors' explicit approval.
- **No individual is singled out.** Writers are identifiable by byline, so we report only aggregates. Since no individual is scored, the field record needs no writer-level analysis.
- **Release.** We release:
  - the reader-based retention metric and its code;
  - prompts;
  - the unit taxonomy;
  - unit-level labels without text;
  - all outputs derived from WildChat and IteraTeR.

  Studies 2 and 3 use only public data, so their central claims can be checked without the archive.
- **ARR requirements:**
  - a Limitations section;
  - the Responsible NLP checklist, including AI assistance with code and analysis, the authors as annotators, and compute;
  - an anonymized code link;
  - an anonymized pre-registration.

## 10. How this differs from the other proposals in this repository

| Proposal | Differs from this one in |
|---|---|
| 03, conditional arguments | 03 asks whether models *generate* arguments that a supplied fact rules out. This proposal asks what happens to real human knowledge when models *edit* it. It needs no scenario construction and no training. |
| 04 and 06, chatbots and campus writing | Both try to attribute changes in published writing to chatbots, through counterfactual simulation (04) or the timing of model releases (06). This proposal's claims rest on controlled and deployed edits, and the field record is descriptive. |
| 05, merging | 05 studies local content lost when community models are *merged*. This proposal studies local knowledge lost when models *edit people's writing*, a far more common route. |

## 11. Compute, author time, calendar and what to cut

**Design matrix and compute:**

| Item | Size | H100-hours |
|---|---|---|
| Study 1 | 700 articles × 5 editors × 7 requests = 24,500 edits | |
| Study 2 | About 1,500 source documents × 3 editors × 2 requests = 9,000 edits | |
| Study 4 | 400 articles × 2 versions × 3 editors × 2 requests = 4,800 edits | |
| Study 5 | 300 × 5 × 2 = 3,000 edits | |
| Training-stage appendix | 700 × 3 × 2 = 4,200 edits | |
| **Total edits** | **About 45,500** | **25 to 35** |
| Statements, units and questions for originals | About 2,500 student texts, 3,000 WildChat drafts and 1,500 revision documents | 10 |
| Added statements on all edited texts | | 15 |
| Reader answers, batched one call per edited text with closed-book checks | | 8 |
| Double judging of losses in the primary sample | | 15 to 20 |
| Field record (about 13,000 articles) plus detectors | | 8 |
| Diversity measures on Study 1 texts, packaging and planted-loss tests (Section 4.6) | | 2 |
| Slack for reruns | | 20 |
| **Total** | | **About 100 to 130** |

Thinking modes stay off. There are no API costs unless the optional frontier subset is approved.

**Author time:** about 15 hours, shared by two authors.

| Task | Hours |
|---|---|
| Unit scope labels | 2 |
| Reader decisions | 7 |
| Importance ratings | 3 |
| Double labels | 2.5 |
| Spot checks | 0.5 |

**Calendar:**

| Days | Dates | Work |
|---|---|---|
| 1 to 3 | Dec 18 to 20 | vLLM pipeline, footer stripping, extraction, reader and judge prompts, WildChat and IteraTeR filtering, request sampling, pilot on 60 excluded articles, pilot gate |
| 4 | Dec 21 | Freeze the analysis plan and post the anonymized pre-registration |
| 4 to 10 | Dec 21 to 27 | Studies 1 to 5 run in parallel, with judging and reading throughout |
| 11 to 12 | Dec 28 to 29 | Author validation in the blinded interface |
| 13 to 18 | Dec 30 to Jan 4 | Analysis, figures and writing. Internal review on Jan 2. |

**Cut in this order if behind:**

1. The descriptive field record.
2. The training-stage appendix.
3. The planted-loss test in Section 4.6 (keep the packaging test and the comparison with retention).
4. Study 5 (keep the Min-K% covariate).
5. Study 4.
6. Reduce Study 1 to 500 articles.

Studies 1 to 3 and the validation are the paper.

## References

**Checked by search on December 17, 2026:**

- Abdulhai, M., White, I., et al. (2026). *How LLMs Distort Our Written Language.* arXiv 2603.18161 (March 18, 2026).
- Abdulhai, M., Reza, Z., et al. (2026). *How AI Changes Human Writing: A Large-Scale Study of Human-AI Co-Writing in the Wild.* alphaXiv; posted and withdrawn November 2026. Contemporaneous.
- Acemoglu, D., Kong, D., and Ozdaglar, A. (2026). *AI, Human Cognition and Knowledge Collapse.* NBER Working Paper 34910.
- Agarwal, D., Naaman, M., and Vashistha, A. (2025). *AI Suggestions Homogenize Writing Toward Western Styles and Diminish Cultural Nuances.* CHI 2025. arXiv 2409.11360.
- Ansari, A., Zhang, D. C., Tripto, N. I., and Lee, D. (2025). *Echoes of Automation: The Increasing Use of LLMs in Newsmaking.* SBP-BRiMS 2025. arXiv 2508.06445.
- Chatterji, A., Cunningham, T., Deming, D., et al. (2025). *How People Use ChatGPT.* NBER Working Paper 34255.
- Liu, F. (2026). *Embedding Cosine Measures Text Length Before It Measures Homogenization.* arXiv 2611.21519. Contemporaneous.
- Moon, K., Kushlev, K., Green, A. E., et al. (2026). *The Link Between Diverse Words and Original Ideas Is Weakening in the AI-Era College Admissions.* PsyArXiv jsz58, version 8 (June 17, 2026). Metric definitions in Section 4.6 are taken from its Methods.
- Nakajima, K., and Mizuno, T. (2026). *Large Language Model Turnover Undermines Screening for Artificial Intelligence-Assisted Scientific Writing.* arXiv 2610.11599 (October 8, 2026). Contemporaneous.
- Peterson, A. J. (2024). *AI and the Problem of Knowledge Collapse.* arXiv 2404.03502.
- Qiu, Z., Hu, R., Ding, Y., and Underwood, T. (2026). *Revisiting LLM Homogeneity Through a Multidimensional Lens.* arXiv 2611.01549. Contemporaneous.
- Sourati, Z., et al. (2026). *The Shrinking Landscape of Linguistic Diversity in the Age of Large Language Models.* Nature Human Behaviour. arXiv 2502.11266.
- van Nuenen, T. (2026). *Voice Under Revision: Large Language Models and the Normalization of Personal Narrative.* arXiv 2604.22142.
- Zahraei, P. S., Singh, Tur, and Hakkani-Tür (2026). *Emergent Unfaithfulness.* arXiv 2610.00568, COLM 2026.
- Zhao, W., et al. (2024). *WildChat: 1M ChatGPT Interaction Logs in the Wild.* ICLR 2024. The 4.8M release covers conversations up to August 1, 2025.

**Well known; check the details before citing:**

- Bao, G., et al. (2024). Fast-DetectGPT. ICLR 2024.
- Devaraj, A., Sheffield, W., Wallace, B. C., and Li, J. J. (2022). Evaluating Factuality in Text Simplification. ACL 2022.
- Du, W., et al. (2022). Understanding Iterative Revision from Human-Written Text (IteraTeR). ACL 2022.
- Hans, A., et al. (2024). Spotting LLMs with Binoculars. ICML 2024.
- Hayek, F. A. (1945). The Use of Knowledge in Society. American Economic Review.
- Kandpal, N., et al. (2023). Large Language Models Struggle to Learn Long-Tail Knowledge. ICML 2023.
- Kobak, D., et al. (2025). Delving into LLM-assisted writing in biomedical publications through excess vocabulary. Science Advances.
- Liang, W., et al. (2024). Monitoring AI-Modified Content at Scale. ICML 2024. arXiv 2403.07183.
- McCoy, R. T., et al. (2024). Embers of autoregression. PNAS.
- Min, S., et al. (2023). FActScore. EMNLP 2023.
- Mohamed, A., et al. (2025). LLM as a Broken Telephone: Iterative Generation Distorts Information. ACL 2025. arXiv 2502.20258.
- Padmakumar, V., and He, H. (2024). Does Writing with Language Models Reduce Content Diversity? ICLR 2024. arXiv 2309.05196.
- Perez, J., et al. (2025). When LLMs Play the Telephone Game. ICLR 2025.
- Wright, et al. arXiv 2510.04226, *Epistemic Diversity and Knowledge Collapse in Large Language Models* (retitled in later versions).

**Reported by the blind reviewer; verify before citing:**

- Brooks, Eggert and Peskoff (2024), arXiv 2410.08044 (Wikipedia).
- Karkehabadi et al., COVERAGE-TRACE, arXiv 2611.25539 (contemporaneous).
- Peters and Chin-Yee (2025), arXiv 2504.00025, Royal Society Open Science.
- Russell et al. (2025), arXiv 2510.18774 (American newspapers).
- Saha and Feizi (2025), arXiv 2502.15666 (degrees of AI polish).
- Zhang et al., Verbalized Sampling, arXiv 2510.01171 (typicality bias).

*Word forms counted in Section 2:* delve, delves, delving, tapestry, underscore, underscores, underscoring, pivotal, intricate, showcasing, multifaceted, testament, meticulous, meticulously, commendable, embark, resonate, fostering, navigating.
