# First draft of the ACL 2027 paper for proposal 09

**Role.** You are an NLP research scientist who has served as an ACL area chair for computational social science, and a scientific writer who explains methods through concrete examples.

**Venue.** The paper goes to ACL 2027 through ACL Rolling Review. The deadline is Jan 4, 2027, 11:59 pm anywhere on earth. Read the [ACL 2027 main call](https://2027.aclweb.org/calls/main/) and the [ARR call for papers](https://aclrollingreview.org/cfp) before you write. The call has a special theme track, "Homogenization and knowledge collapse in LLMs", which invites metrics and methods for assessing knowledge collapse, the mechanisms behind it, and comparisons of human and model diversity. That track is the first choice for this paper, and Computational Social Science and Cultural Analytics is the fallback area. A long paper has 8 pages plus unlimited references and appendices. A Limitations section is required, and papers without one are rejected without review. Review is double-blind, and reviewers need not read appendices, so anything a claim depends on belongs in the main text. Fill in the responsible NLP research checklist as you go.

**Where the project stands.** Today is Dec 23. The first freeze happens today, novelty is committed on Dec 25, the second freeze is on Dec 27, and the single held-out run takes place Dec 27 to 29. So this draft is written before Study 3 has any result and before most of the labels for Study 1 and the human checks for Study 2 exist. Its job is to be a complete paper that the results can drop into, so that the last week goes to reading results rather than to writing methods.

**Sources.** Read these and treat them as read-only:

- the four plan documents in `notes/ideas/09_collapse_wild/` (proposal, experiments, evidence, analysis tasks) and the freeze packet in `freeze/`
- the code and markdown cells of `notebooks/retrieval_effects/archive/01_cornell_development.ipynb`, the reference implementation in `src/retrieval_effects/`, the task scripts in `scripts/09_collapse_wild/` and their docstrings
- aggregate logs and summary files under `data/derived/09_collapse_wild/` (run logs, `audit/data_audit.json`, simulation outputs, rewrite scoring summaries)
- the figures in `notes/ideas/09_collapse_wild/images/` and `scripts/09_collapse_wild/make_figures.py`

Do not open article text, per-article derived files or the notebook's saved outputs. The paper needs only aggregates, and article text must never reach a hosted model, which includes you. Ignore everything CLAUDE.md lists as archived. If a number you need exists only at the article level, write down the aggregate you need and ask me to produce it.

---

## Part 1. A companion explainer with the contributions and how they fit the theme

Write `notes/ideas/09_collapse_wild/paper/09_explainer.md`, a step-by-step tutorial that a researcher new to the project can follow from the question to the decision rule. It also serves as the honest case for why the paper belongs in the theme track.

- **Contributions and their fit.** For each candidate contribution, say what it is, what evidence exists today, and which topic in the theme call it addresses. Then judge the fit plainly, and say where it is weak. The likely candidates are the novelty measure and its human benchmark (Study 1), the controlled drafting study that compares notes alone with notes plus the campus record (Study 2), the pre-registered field test with two freezes and one held-out run (Study 3), and the archive audit that shows how page layout and missing coverage can imitate a change in writing. Be clear about what the paper cannot claim. It studies no model training, its drafting models are small local models, the field test is observational and says nothing about any person's AI use, and a null or inconclusive result is a real possibility.
- **What we have learned so far.** Collect the findings that a reader in this area would not expect, and give each one its numbers, its sample, its date and its status. Check candidates such as these against `09_evidence.md` and the logs: why UC San Diego was dropped, what Cornell's removal of author bios in 2025 and 2026 does to a naive score, why the unit rule fired and the primary unit became distinct documented entities with word-count exposure, how much grounding survives when a model drafts from notes alone compared with notes plus record passages, and what the planted-decline simulations say about the smallest effect the design can see. Label every number as Cornell development, pre-release held-out, simulation or rewrite diagnostic. None of these is a held-out outcome, and the text must not read as if it were.
- **Methods as a tutorial.** Walk through one paraphrased pre-2022 column, naming no student, from cleaning to entity extraction, the local name lists, grounding, the novelty record and the corroboration window, before giving any formula. Then give the formulas, the thresholds and the decision table, each with a short note on why the study needs it and where it tends to go wrong. Use the three time windows (the list window, the 24-month record and the later corroborating news) consistently.
- **Figures.** Reuse the existing SVG figures where they explain a step, and check each caption against the current plan, since some were drawn for earlier versions. Add new figures to `make_figures.py` so they can be redrawn, run it, and fix every overflow or overlap warning it prints. Labels inside SVGs follow the writing rules below.

## Part 2. The paper draft

Write `notes/ideas/09_collapse_wild/paper/paper_draft_1.md` and a LaTeX version, `paper_draft_1.tex`, on the official ACL template (acl-org/acl-style-files). Build the PDF with `tectonic`, which is installed. SVG figures need converting to PDF for LaTeX. If no converter is installed, tell me which one you need rather than installing it yourself.

**Title.** Think hard about a short title, about twelve words at most, that names the subject of both the theme and this paper: knowledge collapse, local knowledge in human writing, and student newspapers. The current working title is "Testing for Knowledge Collapse with Entity-Grounded Novelty: Student Newspapers before and after ChatGPT". Because the field result is unknown, the title must not state or hint at an outcome. Prefer one clause to a stack of colons. Put your choice in the draft and give me three alternatives, each with a sentence on what it gains and loses. I choose the final title by Dec 30.

**Abstract and introduction.** Rewrite both to give the background and motivation for measuring knowledge collapse in published human writing against a documented record of what was already known. Build the argument in this order, citing only works already in the proposal's reference list unless you have checked that a new one exists:

1. Knowledge collapse theory predicts that cheap access to model-generated text narrows what people learn and write. Lab studies find that writing with an assistant homogenizes content, and counts of AI-style text show that assistants are now common in news and opinion writing.
2. Neither line of evidence can tell whether published writing still adds knowledge. Lexical diversity and AI-detection rates describe the surface of a text, and a column can name many local people and offices while saying nothing that the paper has not already published.
3. A measure is needed that is tied to a record. Named local entities give the anchor (grounding asks whether a column refers to things the campus record documents), and the paper's own recent news and opinion give the record against which a statement counts as new (entity-grounded novelty asks whether it adds something).
4. Student newspapers suit this test. Each campus has a dense, dated local record, the news section of the same campus and month gives a comparison for opinion writing, and student writers were among the first to adopt assistants.
5. State the two research questions, one about the measure and one about the field, then the three studies and what each would establish even if the field test is inconclusive, and close with the release of code, prompts, the frozen plan and the label protocol.

**Rest of the paper.** Related work, data and the archive audit, the two measures, then Studies 1, 2 and 3, discussion, Limitations and an Ethics statement that agrees with Section 12 of `09_experiments.md`. Use "grounding" and "novelty" for the two outcomes and keep "contribution" as the theory term only. Keep implementation detail and the full test inventory in appendices, but leave the decision rule and the validation gates in the main text.

**Results that do not exist yet.** Write the result sections as shells. Mark every missing value as `[[TBD: what it is, which script and output produces it]]`, and never put a guessed or illustrative number where a result will go. In `paper/results_by_state.md`, draft the paragraph the paper would use for each of the six decision states in the experiments document, including a passed and a failed novelty gate, so that the final wording is chosen by the registered rule rather than written after seeing the result. Report development and simulation numbers where they are useful, labelled as such.

**Anonymity and ethics.** Remove author names, institutions, the repository name, any GitHub link and any unblinded OSF link. Cite the registrations as anonymized. Report only aggregates, quote no article, use only paraphrased pre-2022 examples that name no student, and keep the frontier anchor out of every claim except a clearly labelled exploratory note. Put campus-specific numbers in a small number of tables, since Dartmouth or Penn may still leave the study and their results would then be recomputed without them.

## Part 3. Style pass on both documents

When both drafts are complete, revise them line by line against the rules below until they read plainly to a first-time reader.

---

## Writing rules

Follow the writing rules in CLAUDE.md: plain, connected English, no jargon, no rare words and never an em-dash (U+2014). Beyond that, avoid the habits that make text read as machine-written:

- **Drumbeat rhythm.** Runs of short sentences, and an aphorism at the end of every paragraph or section. Let paragraphs end on their content.
- **The correction reflex.** "It is not X, it is Y" and its variants. Say what something is, and mention what it is not only when a reader is likely to think so.
- **Recycled pivots.** The same transition or framing sentence used again a few paragraphs later, such as "tells the same story from a different angle". Reread each section for repeated phrasing.
- **Intensifiers without content.** "Actually", "exactly", "notably", "crucially", "importantly", "clearly". Let the number carry the weight.
- **Anthropomorphism.** Measures and models do not see, know, want or recognize. Write "the scorer counts", "the model output contains".
- **Groomed triads.** Lists of three parallel phrases written for cadence. Use a list only when the items are really separate, and give it however many items there are.
- **Avoiding ordinary words on purpose.** Use a common technical word when it is the precise one. "Robustness" is the name of a rewrite set in this project and should be called that.

## Review

Read both drafts as a skeptical ARR reviewer for the theme track. After the abstract, can you state both research questions? After the introduction, can you say why a record-based measure is needed and why student newspapers are the right test? Trace every number to its source file, sample and date, and check that development, simulation and rewrite numbers are never presented as held-out results. Check that every citation appears in the proposal's reference list or has been verified. Search both drafts for em-dashes, author or institution names, student names and quoted article text. Check that each figure caption matches the plan and that the PDF builds without overfull pages beyond the limit.

## Output

- `notes/ideas/09_collapse_wild/paper/09_explainer.md`
- `notes/ideas/09_collapse_wild/paper/paper_draft_1.md`, `paper_draft_1.tex` and `paper_draft_1.pdf`, with figures in `paper/figures/`
- `notes/ideas/09_collapse_wild/paper/results_by_state.md`
- a new line in `09_analysis_tasks.md` recording the draft and the open placeholders

Do not change the plan documents otherwise. Work on a new branch and do not commit or push unless I ask. When you finish, send me a short message with the title and its three alternatives, the list of `[[TBD]]` placeholders grouped by the stage that fills them, any aggregate you need me to produce, and any conflict you found between the sources.
