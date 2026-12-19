# Review record: proposal 08, December 17, 2026

A blind reviewer agent, acting as an ACL area chair, reviewed the first draft of [proposal 08](../08_edited_out/08_edited_out.md). The reviewer:

- followed the [review rubric](review_rubric.md);
- searched the literature, about 40 queries;
- spot-checked the corpus counts against the archive, read-only.

This record keeps the scores and the main objections, and notes how the revised proposal answers each one. It is a dated record and is not updated when the proposal changes.

## Scores on the first draft

| Criterion | Score |
|---|---|
| Originality | 3.5 |
| Significance | 3.5 |
| Soundness | 2.5 |
| Clarity | 3.5 |
| Reproducibility | 3.0 |
| Overall (NeurIPS/ICML scale) | 3 |
| Overall (ARR) | 3.0, Findings level |
| ARR soundness | 2.5 |
| ARR excitement | 3.5 |
| Confidence | 4 |

On novelty, the reviewer judged that the core decomposition appears new: fact-level loss of local and first-hand specifics compared with equally specific general facts, on writing from before ChatGPT. Several surrounding pieces were already known or contemporaneous:

- that meaning metrics miss some kinds of change;
- that faithfulness drops at the alignment stage;
- that detectors can be calibrated on writing from before ChatGPT;
- that repeated rewriting compounds distortion.

## Main objections and responses

| Objection | Response in the revision |
|---|---|
| The closest prior work was missing: Abdulhai, White et al. 2026 (arXiv 2603.18161), on LLM revisions of student essays with a human-expert comparison. Zahraei et al. was listed but never discussed. Acemoglu et al. and Agarwal et al. were mischaracterized. | Section 1.3 was rewritten around this work. The gap is now stated narrowly. Acemoglu, Kong and Ozdaglar became the theoretical anchor, and the training-stage result is framed as an extension of Zahraei et al. |
| The comparison of local and general content was confounded by role, form, number of specifics and how recoverable each kind is. | Units are analyzed one by one, inside a conditional model with a fixed effect for each edit and a covariate for role. Quotations are excluded from the primary test. The outcome is a reader-based measure with a checked quote, plus a closed-book guess check. |
| Human validation was unblinded, single-annotator and too thin. | A blinded interface, a second author double-labeling 100 items, agreement reported by scope, and labels concentrated in the primary cells. |
| The detector-based field design cannot identify even the sign of an effect. | The field record is demoted to a descriptive appendix that makes no attribution claim and states the reasons. |
| No human-editor baseline. | Study 2: LLMs and humans compared at matched edit size on IteraTeR and ArgRewrite-v2. This is primary test P3. |
| The models were dated, and the primary test gave weight to SFT and DPO checkpoints. | gpt-oss-120b and gpt-oss-20b were added, and WildChat-4.8M (GPT-4o, GPT-4.1-mini). P1 now uses deployed final models only, and the Olmo stages move to an appendix. |
| The familiarity test manipulated surface form (rounding) and randomized between articles. | Names only, matched in token count, paired within articles, with each editor's own surprisal as the manipulation check. It is framed as predictability, not knowledge. |
| Instruction compliance: a request to be concise or formal removes detail by design. | The primary requests are content-neutral (proofread, improve). The other request types are secondary. |
| Memorization of pre-2023 articles by the editors. | Study 5 uses articles from 2025 and 2026, after every editor's cutoff, and Min-K% enters as a covariate. |
| Scope sprawl, and compute and author time underestimated. | Graders, repeated editing and the Tulu stages are cut. Studies 1 to 3 form the paper. Compute is re-estimated at 100 to 130 H100-hours and author time at about 15 hours. |
| The pilot inspected outcomes before the pre-registration. | Pilot articles are excluded from every analysis, and the pilot is disclosed. |
| Factual errors. | All fixed. The bio-footer check lowered the local-name figure from 61% to 52%. Other fixes: "predates ChatGPT" now replaces "guaranteed human"; articles from December 2022 are excluded; the coverage gaps are stated; the Princeton example is removed, because Princeton is not in the validated archive; the ACL call wording and the Chatterji and Kandpal phrasing are corrected; the judges are named, and the judging rules are made consistent. |

## Risks that remain

- **Novelty on the measurement side.** Contemporaneous work (Nakajima and Mizuno; COVERAGE-TRACE) covers nearby measurement ideas, so originality likely tops out near 4. The scope split, the human comparison and the use of local writing from many communities are what carry it.
- **The human baseline comes from a different genre** (Wikipedia, arXiv, Wikinews, and one-topic student essays), and its local content is thinner than the student corpus's.
- **The likely "shrug" result:** a gap of 5 to 10 points, mostly under the secondary request types, mostly fixed by asking. The pre-registered framing table and the lead on content-neutral requests are the protection.

**Our estimate after revision:** soundness 3.5 to 4, excitement 3.5, ARR overall 3.5. It rises to 4 if P3 shows that models lose more local detail than human editors at the same amount of change.
