# Homogenization and knowledge collapse in campus opinion writing

This agenda connects seven research proposals built on the student opinion corpus described in the [brainstorm](reference/acl_2027_brainstorm.pdf). The corpus covers opinion pages from eight elite college newspapers since 2010, where diversity rhetoric rose while the measured range of ideas shrank. The November 2026 round adds four new directions, numbered 04 to 07. Each has its own folder in these notes, with its figures in that folder's `images/`. Each asks a different question about how language models could narrow campus discourse, and each names a machine learning contribution that would matter beyond campuses. The earlier proposals, 01 to 03, follow below. Proposal 03 is under active development and lives in [docs](../../docs/README.md); the others are kept here. The [notes index](README.md) lists the shared references, reviews and exploratory notes.

## November 2026: four new directions

| Proposal | The question | Headline ML contribution |
|---|---|---|
| [04 Time-capsule campuses](04_time_capsule_campuses/04_time_capsule_campuses.md) | Can language models that never read the future forecast how students argue, and can their calibrated errors measure what chatbots changed? | A generative synthetic control (lookahead-free simulators as the no-chatbot counterfactual, a finite-sample permutation test, and an AI-equivalent share estimator), plus CollapseCast, a one-step forecast of how much diversity a closed-loop simulated society keeps |
| [05 Whose campus survives the merge?](05_merging_erases_local_voices/05_merging_erases_local_voices.md) | When community models are merged, which campus voices are erased, and can a merge keep them? | A pooling law for weight merges with a measurable remainder, a retention-leakage frontier that only a calibrated hard gate reaches, a rounds law for federated averaging, and a pre-merge audit tested on public Hugging Face merges |
| [06 Version shocks](06_version_shocks/06_version_shocks.md) | When ChatGPT changes its default model, does campus opinion writing change with it? | Natural-experiment identification of how much model style reaches student writing directly and how much students keep, plus a tail pass-through law for what the next model trained on that writing loses |
| [07 Goodhart in people and machines](07_pluralism_paradox/07_pluralism_paradox.md) | Can we forecast, before anyone optimizes an AI's score, whether signals will outgrow substance and writers will converge? | Selection gradients for Goodhart's law: an evaluator's slope and curvature, combined with the optimizer's measured feasible-change covariance (revision menus for people, policy samples for models), forecast signal inflation and convergence before optimization, and design feedback that keeps writers different, tested on unseen evaluator updates in people and models |

### How the four fit together

They cover four channels through which models could narrow what students argue:
- [05](05_merging_erases_local_voices/05_merging_erases_local_voices.md) studies how shared models are built: aggregation can erase local content.
- [06](06_version_shocks/06_version_shocks.md) studies how model updates spread into human writing.
- [07](07_pluralism_paradox/07_pluralism_paradox.md) studies what happens when people or models optimize against an AI evaluator.
- [04](04_time_capsule_campuses/04_time_capsule_campuses.md) measures the net effect against a calibrated counterfactual.

All four share the corpus and the passage rules in the [shared protocol](reference/shared_protocol.md). All four also need two data steps: collecting 2025 and 2026 pages, and re-scraping Stanford, whose stored bodies are mostly truncated.

### Where to start

Each proposal's Section 8 has a month-by-month plan with go and no-go gates.
- **06 is time-sensitive.** Its fingerprints need the `gpt-5-2025-08-07` API snapshot, which the proposal records as shutting down on December 11, 2026. The GPT-4o snapshots follow on January 14, 2027. Collect these first.
- **04:** freeze the corpus manifest, crawl through fall 2026, and run the first rolling backtests to check that the calibration test rejects at its nominal rate.
- **05:** freeze the spans and a Hub snapshot, train the campus experts, and run the forward-pass-only audit of public merges.
- **07:** preregister, file for IRB approval, and validate the instruments (E1) and evaluator gradient audits (E2) on corpus and benchmark data. The ACL submission covers the theory, the audits and the machine arm; the human studies follow from February 2027.

### Beyond homogenization

[General NLP extensions](exploration/nlp_extensions.md) sweeps all 29 areas of the ACL 2027 call for directions outside the special theme. It scores 15 pitches with the same strict reviewer. Three directions come out on top:
- **Unpublishing in the age of LLMs.** Do models keep what student newspapers removed? Novelty 4.0, significance 3.5.
- **Deeper than words.** Does AI change the syntax and the first-hand experience in student writing, and does the change persist? Novelty 3.5, significance 3.5.
- **When the institution goes quiet.** Do neutrality policies and how often a university issues statements change student cynicism? Novelty 3.5, significance 3.5.

The homogenization line remains the strongest bet. The field half of "Deeper than words" is the most practical extra paper for January 4.

### Review status

Every new proposal had:
- Codex adversarial reviews of its figures and research workflow;
- two strengthening passes aimed at novelty and significance;
- independent scoring before and after.

The [review record](reviews/review_record.md) lists the scores, the main changes and what still separates each proposal from a 5. The scores rate the plans, not results.

## Earlier proposals (01 to 03): which arguments do language models leave out?

A Princeton editorial in 2014 asked the university to let summer residents stay through the start of term. Some students could scarcely afford to travel home during the gap. Moving out also meant paying for short-term storage. An AI assistant could endorse continuous housing in every answer and still never give the second reason. A reader using that assistant to prepare for a housing meeting would hear a familiar conclusion and miss a cost that mattered to its authors. [Original editorial, *The Daily Princetonian*, 21 September 2014](https://www.dailyprincetonian.com/article/2014/09/editorial-campus-summer-housing-improvements)

![Two reasons in the editorial support continuous housing. A hypothetical answer giving only the travel reason recovers one of them.](images/agenda/housing-reasons.svg)

The [brainstorm, pp. 3–4](reference/acl_2027_brainstorm.pdf) asks how many arguments models recover as they generate more essays and progress through training. The reference is what people chose to publish about a particular event. It gives us a reason to care about a missing argument and a passage against which to check a purported match. “Reachable” has a concrete meaning here. It is the chance that a specified prompt, decoder and budget will produce a passage that expresses the reason. A sound new argument can fall outside the reference. An often-published argument can rest on a mistaken premise.

### What the literature changes

Human-reference comparisons already reach much of the proposed territory. Terwiesch and colleagues asked how close a growing pool of product ideas comes to each human idea. Yang and colleagues measured the fraction of human responses covered at matched sampling budgets in ideation and fiction. Mundada and colleagues extracted opinions from real online discussions and evaluated which ones models express. Kim and colleagues compared human and generated debate essays down to their supporting arguments. A new genre offers a meaningful replication, but a claim to have invented open-ended human coverage would miss these results. [Terwiesch et al., Study 3c](https://journals.sagepub.com/doi/10.1177/10591478261474243) · [Yang et al., App. C.3 and F](https://arxiv.org/html/2608.05576v2) · [Mundada et al., ACL 2026, §§4–6](https://aclanthology.org/2026.acl-long.1957/) · [Kim et al., EMNLP 2026, §§3–5](https://aclanthology.org/2026.emnlp-main.1039/)

A training checkpoint is a saved version of a model. Comparisons across checkpoints already show that changes in diversity vary with task, stage and measurement. Studies of preference optimization also track how a training update changes the probabilities of other responses. The unresolved questions concern how reliably we can detect a particular human reason, which *other* reasons an intervention displaces, and whether a model still uses a reason in the circumstances that justify it. [Karouzos et al., Olmo 3 study](https://arxiv.org/abs/2604.16027) · [Ren and Sutherland, ICLR 2025](https://proceedings.iclr.cc/paper_files/paper/2025/hash/afe1aa79e5eea7955f553c61a307273e-Abstract-Conference.html)

### Three studies with different possible answers

| Study and primary question | Evidence that would matter | Result that would change the interpretation |
|---|---|---|
| **[01 · Audited coverage](01_audited_coverage/01_audited_coverage.md)**. How much of the apparent gain from sampling more answers survives a human check of the reasons recovered? | Check complete discovery events at several budgets. Compare automated and corrected estimates on the same generated pools, at equal human annotation cost. | If an ordinary stratified audit yields equally precise answers and the corrected comparison barely moves, use the simpler audit as shared infrastructure. |
| **[02 · Preference training](02_causal_redistribution/02_causal_redistribution.md)**. When feedback favors one reason over another, which reasons outside the comparison change in relative frequency? | Train from the same checkpoint with the same paired texts. Reverse which reason the labels favor. Test the relative odds of two untreated reasons in held-out events against a normalization model and a gradient-based prediction. | If the untreated odds remain stable, a shift toward the rewarded reason can explain the pattern. If a first-order training calculation predicts the changes, it sets the explanatory benchmark. |
| **[03 · Conditional arguments](../../docs/brainstorm/03_conditional_arguments.md)**. Does a preference-tuned model change its reasons less than its instruction-tuned parent when a relevant fact changes? | Randomly vary a fact in otherwise equivalent briefs. Compare the shift in *spontaneous* use of the reason across versions of the model and with writers given the same task. | If the difference disappears when both models are assigned the same stance, the free-writing result may reflect a change in policy choice. If it persists and irrelevant edits have little effect, reason choice warrants closer examination. |

These questions can come apart. Suppose repeated sampling recovers the storage argument by the sixteenth attempt at both checkpoints. Training might nevertheless have increased its odds relative to an unrelated financial-aid argument. The model might also recommend paying for storage even in a scenario where students can stay in their rooms. The answers concern measurement error, the effect of feedback, and sensitivity to a premise, respectively. Each requires its own comparison.

### What the archive makes possible

The brainstorm reports 37,272 pieces from eight institutions spanning 2010–2024. The extracts in this checkout support a passage-level pilot, subject to selection. For example, the Princeton piece above contains the argument and its local context. The Stanford extract has a median of 90 characters in its body field during this period. The corpus manifest underlying the reported total still needs reconciliation. School, section, archive quality, and repeated authors can all change the apparent distribution of reasons. The [shared protocol](reference/shared_protocol.md) records the local checks and defines the reference population.

Within a dated event, compare newly sampled responses with held-out writers and, where appropriate, with a private, newly elicited set of responses to identical factual briefs. The first comparison preserves what authors found worth saying in public. The second gives humans and models comparable information and limits the possibility that a public article entered pretraining. Neither design estimates what every student privately believes. The historical associations between rhetoric, dispersion and cynicism motivate the choice of sources. The proposed comparisons supply the evidence about model behavior. [Brainstorm, pp. 1–3](reference/acl_2027_brainstorm.pdf)

### Which study to start

Start by asking two readers to check a small number of target arguments against an entire, randomly ordered output pool. Time how long it takes to find a genuine match and how long it takes to rule one out. This work can expose a bad reference set, an overly permissive definition of agreement, or a reading budget that makes the planned comparisons impossible. A stable estimate that puts a useful upper bound on measurement error has value even if training stages rank exactly as expected.

Choose the preference-training study if a controlled change in feedback can be measured on reasons outside the training comparison. Choose the factual-intervention study if independent human writers respond to the fact edit and raters can distinguish use of the reason from mention of the same words. H100 access makes repeated runs feasible to pilot. The strength of either study will depend on replication across independently trained runs or scenarios and on the quality of human judgments. The [literature map](reference/literature_map.md) documents the closest comparison for each decision, and the [review record](reviews/adversarial_review.md) tracks the objections that changed the designs.
