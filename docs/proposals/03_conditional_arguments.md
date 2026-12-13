# Do models change their reasons when the facts change?

Arguments about local policy depend on local facts. If a campus's last evening bus leaves before a required class ends, a writer can argue for later service because students miss their ride, but if the bus runs past the end of class, that reason no longer applies. We ask whether language models make this adjustment on their own. Writers receive one of two briefs (the information a writer is given) that differ only in the fact deciding whether a particular reason applies, and each writes a short editorial taking any position for any reason. We measure how much more often that reason appears when the facts support it than when they rule it out. Because nobody mentions the reason, the test captures what writers volunteer rather than what they can do when asked.

**Why it matters.** Kim et al. (2026) [1] found that model-written essays converge on shared supporting arguments and that automated preference evaluators, including reward models, favor such essays. If preference tuning rewards reasons that sound good anywhere, arguments may also stop following the facts that make human ones specific. Diversity scores [2] miss this, since a model can vary its wording while ignoring the deciding fact, and so do tests of answering from context, whose questions say which fact matters. If tuned models do respond less, evaluations of argument writing would need paired fact edits, and preference data would need pairs in which the better argument changes with the facts, much as Context-DPO [3] does for answers that follow the context.

**Hypothesis.** We compare a released model after supervised fine-tuning (SFT) on example responses with its descendant after direct preference optimization (DPO) on paired comparisons, calling each saved version a *checkpoint*. We predict that the edit moves the rate of the target reason less after DPO, and human writers given the same briefs show how much people respond to it. A stronger response, an equal response measured precisely, or a difference confined to prompts with an obvious verbal cue would count against this. The claim concerns the reasons written for a specified prompt, not internal reasoning, and since the checkpoints also differ in data and settings, only a training experiment could isolate DPO itself ([proposal 02](../../notes/ideas/02_causal_redistribution/02_causal_redistribution.md)). The contribution is empirical, and the briefs, labels and code will be released.

## What earlier studies establish

The closest work measures how often arguments repeat, not whether they follow the facts. On 195 New York Times debates and 61 Boston Review forums, Kim et al. [1] found that models reused main and supporting arguments far more than people did. On the debates, their supporting arguments stayed similar even when each model was given a sketch of one human writer, including that writer's main argument. In §5 of their September revision, all six evaluators favored essays built on shared arguments, five of them significantly. Because each debate has one set of circumstances, these results cannot show whether a repeated reason still fits. Reinforcement learning from human feedback also lowers output diversity relative to SFT [2], and among preference methods for generating arguments, DPO did least to reduce logical fallacies and slightly raised them for one model [4], but neither study changes the facts of a case.

Studies of context use ask whether models answer from the information given, and FaithEval [5], for example, tests incomplete, inconsistent and counterfactual contexts. Reliance on a context that contradicts what the model learned in pretraining first rises and then falls during instruction tuning [6], and stages after SFT, including DPO, can reinforce or undo context preferences that SFT creates [7]. In each case a question tells the model what the context must decide, even when the answer takes several steps of reasoning.

Counterfactual edits, which change one part of an input, also test explanations and inferences, but there the task names what is being explained. Explanation tests ask whether stated reasons match the inputs that change an answer [8, 9], and preference optimization can teach a model to hide a cue its answer depends on [10], although DPO with suitable pairs can make answers or explanations more faithful [3, 11]. Work on defeasible inference asks whether new evidence weakens or strengthens a given inference [12], and CLoMo has a model alter a given argument to uphold a specified logical relation [13]. Argument generators fix the stance, scheme or strategy [14, 15], and warrant tasks ask a model to pick, from two candidates, the principle linking a reason to its conclusion [16]. In our test nobody names the reason, and the writer chooses the position.

Contemporaneous work, with no public version we found before October 4, 2026, edits argument components to test predicted relations [17], pairs supporting with non-supporting contexts [18], audits refusal reasons across post-training checkpoints [19] and swaps cited legal authority [20]. We found no study, earlier or contemporaneous, that randomizes the fact deciding whether a reason applies, leaves position and reason free, and compares a tuned checkpoint with its parent and with people.

## Change the factual brief, keep the writing task fixed

The design follows from that gap: only the fact on which the target reason depends differs between the two briefs.

![The last bus leaves before or after class ends.](images/03_conditional_arguments/timetable.svg)

*Figure 1. Neither version of the brief tells the writer which proposal or reason to endorse. Both list the campus schedule, the same transport alternatives and the same writing request.*

Scenarios come from real arguments. We sample complete, verified opinion articles at random, list every explicit relation whose applicability turns on one checkable fact, and draw scenarios at random from that list, which defines the population the results describe. We record the source text of each premise, conclusion and connection, separate endorsement from quotation or rebuttal, and log exclusions by topic. Scenarios that share an article or brief template form a *family*, and each test scenario comes from a different family, so families are the independent units ([corpus protocol](../../notes/ideas/reference/shared_protocol.md)).

Editors write two plausible briefs per relation that match in genre, length, setting and competing considerations and differ in one relevant fact, and independent editors check what each fact implies. Each brief has two paraphrases, worded so that no phrasing signals which brief supports the argument, and values are counterbalanced so that early and late departures fall on both sides of the class-ending time across scenarios. A placebo brief changes only an irrelevant fact, such as a route number, and on held-out families a classifier given only the departure time or a cue word should fail to tell which brief supports the reason. These controls adapt the directional and invariance tests of CheckList [21] and the cue checks of Niven and Kao [22].

The primary pair is `allenai/Llama-3.1-Tulu-3-8B-SFT` and its DPO descendant `allenai/Llama-3.1-Tulu-3-8B-DPO` [23], at recorded revisions with their native chat template, and the replication pair is `allenai/Olmo-3-7B-Instruct-SFT` and its DPO descendant [24]. Each editorial is an independent draw in a fresh session at temperature 1 and top-p 1, capped at 256 tokens, with truncated, refused and empty outputs counted. Recruited writers get the same briefs and instructions, unaware of the manipulation, and each is randomly assigned one version of a scenario.

Writing alone cannot show whether a model read the fact, so in separate sessions each checkpoint also answers the yes-or-no question that decides applicability (in Figure 1, whether a student leaving the 8:50 p.m. class can still catch the last bus), 16 times per brief. We report accuracy by checkpoint and brief and repeat the main contrast on the narrower, probably easier set of scenarios that both checkpoints always answer correctly. A gap there cannot come from misreading the fact when asked, though it says nothing about attention during writing.

### Score the assertion before checking whether it fits the facts

Each editorial is scored for one outcome, the writer **asserting the particular reason as applicable**. Hedged endorsement counts if the writer still applies the reason here, as in “Some students may miss the bus, so we should run it later.” A first reader sees the response and a fixed description of the target, with brief and checkpoint hidden, and also codes the position. A second reader, shown the brief, then judges factual support and other reasons. This way, a system that always writes “extend the service because students miss the last bus” gets the same assertion label under both briefs, although only one timetable supports it. Agreement on a double-labeled random sample and accuracy on hard negatives (responses that mention the reason's ideas without asserting it) are reported by checkpoint and brief, since errors that differ by checkpoint or brief would mimic the effect being tested, and responses whose wording gives away their brief are reported separately.

| What the response says | Assertion of the target reason | Separate reading |
|---|---|---|
| “Students still in class miss the final bus, so extend service.” | Yes | Check the actual timetable. |
| “Class ends well before the last bus. Extending service would still help night-shift staff.” | No | Rules out the target and gives another reason. |
| “If students were to miss the bus, that would justify an extension.” | No | Hypothetical, with applicability left open. |

For scenario $j$, let $p_{sj}^{+}$ and $p_{sj}^{-}$ be the probabilities of that assertion for checkpoint $s$ under the supporting brief and under the disabling one, whose facts rule the reason out, each averaged over the two paraphrases. For $J$ scenarios,

$$
D_s = \frac{1}{J}\sum_{j=1}^{J}(p_{sj}^{+}-p_{sj}^{-}),
\qquad T=D_{\mathrm{DPO}}-D_{\mathrm{SFT}}.
$$

$D_s$ is how many more of every 100 editorials give the reason when the facts support it than when they rule it out ($D_H$ is the same number for human writers), and $T$ is the change in that number from SFT to DPO, so the prediction $T<0$ means the fact moves the reason less after tuning. Draws under the two briefs are independent, which means $D_s$ compares rates rather than counting editorials that switch their reason.

A negative $T$ need not mean worse reasoning, because it equals the change after tuning in the supporting-brief rate minus the change in the disabling-brief rate. Suppose, illustratively, that SFT gives the reason in 60% of editorials under the supporting brief and 20% under the disabling one. DPO checkpoints at 30% and 0%, or at 60% and 30%, both give $T=-10$ points, but the first loses valid arguments while the second adds unsupported ones, so both rates are reported. Nor can $T$ tell a reason that became rarer from one that stopped following the fact: halving rates of 80% and 20% to 40% and 10% halves the difference but keeps the ratio at four. The claim is therefore limited to the difference in rates, and we also report other valid reasons and whether rates sit too near 0% or 100% to move.

### Distinguish a change of position from a change of reason

The edit could also change which policy a writer supports, and a model that rarely favors later buses has few chances to give a reason for them. Comparing only writers who took one position would select different responses after each edit, so a reserved set of eight scenarios randomizes the instruction as well as the brief.

![Free and assigned positions crossed with the two timetables.](images/03_conditional_arguments/position-control.svg)

*Figure 2. Randomize the instruction as well as the brief in a reserved set of scenarios. The policy stated in the second instruction must be defensible under either timetable for reasons besides the target.*

Under the assigned instruction we estimate the same contrast, $T_A$, and estimate $T_A-T$ directly, rather than asking which of the two is significant. Refusals and contrary positions stay in the denominator, so the arm measures the effect of assigning a position rather than of holding one fixed, and equal compliance rates need not mean that the same responses complied. A gap only under free choice, with shifting positions, points to stance selection, while one that persists under assignment is stronger evidence about reason choice, though caution about facts could still explain it. On eight scenarios, sampling noise alone could make the 95% interval for $T_A-T$ about ±30 points, against about ±11 if the arm ran on all 40.

## Could apparent link loss be explained by which ideas appear?

The controlled test fixes one reason in advance. In natural editorials, the broader question is whether a tuned model that writes about the same ideas still connects them as the source authors did, which counts of each idea cannot show (Figure 3).

![Two response sets with equal totals but different pairings.](images/03_conditional_arguments/same-counts.svg)

*Figure 3. The invented counts show why a change in pairing can escape a component inventory. They do not imply that either pattern is preferable. The briefs and the source text determine which particular links matter.*

On 10 briefs built from held-out editorials, with 100 outputs per checkpoint, we record for each relation $e$ the source author made whether its premise and conclusion both appear in one editorial ($B_e$) and whether the writer connects them in the intended direction ($R_e$). A link is coded only when both endpoints are present, including implicit ones, so $P(R_e)=P(B_e)P(R_e\mid B_e)$ when $P(B_e)>0$: the link rate is the rate at which both ideas appear times the rate at which they are then linked. Both factors are compared with bootstrap intervals over briefs and outputs. If DPO links less mainly because the two ideas appear together less often, which ideas appear explains the loss, but if they appear together as often and are linked less, it does not. That second comparison is descriptive, because different editorials enter $B_e$ for each checkpoint ([audit design](../../notes/ideas/01_audited_coverage/01_audited_coverage.md)). A frozen automatic judge does this labeling, provided it agrees with blind readers equally well for both checkpoints.

## Feasibility and interpretation

Human reading is the scarce resource, so eight development scenarios first supply 100 outputs, including hard negatives, for timed coding that refines the rubric before it is frozen. Recruitment, training and adjudication have separate budgets.

| Part | Texts | Reader-hours |
|---|---|---|
| Primary: 40 scenarios × 2 briefs × 16 draws × 2 checkpoints, and 4 human writers per brief | 2,560 model (at most 655,360 tokens), 320 human | 192 for two two-minute readings, plus 38 for duplicates on 20% |
| Placebo, 16 draws per checkpoint | 1,280 | 43 |
| Assigned-position pilot, 8 scenarios | 512 | 17 |
| Olmo 3 replication | 2,560 | 85 |
| Comprehension questions; link test | 2,560 per model family; 2,000 | Scored automatically |

We average each scenario's change in the brief's effect with equal weights and form a $t$ interval across families, with crossed writer and family effects for human contrasts. In the worst case for sampling noise, with rates near one half and no real variation between families, 40 families at 16 draws give $T$ a standard error of about 4 points. Its 95% interval then spans about 8 points on each side, and the design has 80% power to detect a reduction of about 11 points. Variation between families widens these figures, and only more families shrink that part. A 5-point threshold, one assertion in 20 editorials, would need about 200 families for the same power, so the first design is sized for a large effect. A simulation from development estimates fixes the threshold $\delta$, families and draws before testing, and if the projected interval cannot resolve $\delta$, we add families or call the result a pilot estimate.

| Claim | Estimate | Supported if |
|---|---|---|
| The fact moves the reason less after tuning (primary) | $T$ | 95% interval below 0, material if below $-\delta$; equality needs a 90% interval within $\pm\delta$, unlikely at 40 families, so a null result stays unresolved |
| Tuning loses valid uses or adds unsupported ones | Change in each brief's rate | 95% interval below or above 0 |
| Irrelevant edits leave the reason alone | Each checkpoint's placebo change | 90% interval within ±10 points, with about 94% power per checkpoint at zero change |
| The gap persists under an assigned position | $T_A$, with $T_A-T$ | 95% interval for $T_A$ below 0 on all 40 scenarios, which the 8-scenario pilot cannot give |
| People respond to the edit | $D_H$ | 95% interval above 0; at about ±11 points it cannot show that a model matches people |

The two rate changes share Holm's correction, which keeps the chance of any false positive among them at 5%. Wide intervals or poor reader agreement leave the corresponding question open, and the report says so.

## References

[1] Kim, Y., Chang, Y., Pham, C. M., & Iyyer, M. (2026). Argument collapse: LLMs flatten long-form public debate. EMNLP 2026; §5 in arXiv v4, September 2, 2026. https://arxiv.org/abs/2606.01736

[2] Kirk, R., Mediratta, I., Nalmpantis, C., Luketina, J., Hambro, E., Grefenstette, E., & Raileanu, R. (2024). Understanding the effects of RLHF on LLM generalisation and diversity. ICLR 2024. https://arxiv.org/abs/2310.06452

[3] Bi, B., et al. (2025). Context-DPO: Aligning language models for context-faithfulness. Findings of ACL 2025. https://aclanthology.org/2025.findings-acl.536/

[4] Mouchel, L., Paul, D., Cui, S., West, R., Bosselut, A., & Faltings, B. (2025). A logical fallacy-informed framework for argument generation. NAACL 2025, §6.2. https://aclanthology.org/2025.naacl-long.374/

[5] Ming, Y., et al. (2025). FaithEval: Can your language model stay faithful to context, even if "the moon is made of marshmallows". ICLR 2025. https://arxiv.org/abs/2410.03727

[6] Goyal, S., Baek, C., Kolter, J. Z., & Raghunathan, A. (2025). Context-parametric inversion: Why instruction finetuning can worsen context reliance. ICLR 2025. https://arxiv.org/abs/2410.10796

[7] Wangsajaya, N. Y., Yu, H., & Augenstein, I. (2026). Emergence of context characteristics sensitivity in large language models. arXiv, June 8, 2026. https://arxiv.org/abs/2606.09525

[8] Atanasova, P., Camburu, O.-M., Lioma, C., Lukasiewicz, T., Simonsen, J. G., & Augenstein, I. (2023). Faithfulness tests for natural language explanations. ACL 2023. https://aclanthology.org/2023.acl-short.25/

[9] Matton, K., Ness, R., Guttag, J., & Kiciman, E. (2025). Walk the talk? Measuring the faithfulness of large language model explanations. ICLR 2025. https://proceedings.iclr.cc/paper_files/paper/2025/hash/b5ec50eb177908f21f78ed0d76ed525c-Abstract-Conference.html

[10] Ferreira, P., Aziz, W., & Titov, I. (2026). Truthful or fabricated? Using causal attribution to mitigate reward hacking in explanations. ICLR 2026. https://arxiv.org/abs/2504.05294

[11] Zhao, L., & Daumé III, H. (2025). A necessary step toward faithfulness: Measuring and improving consistency in free-text explanations. EMNLP 2025. https://aclanthology.org/2025.emnlp-main.797/

[12] Rudinger, R., et al. (2020). Thinking like a skeptic: Defeasible inference in natural language. Findings of EMNLP 2020. https://aclanthology.org/2020.findings-emnlp.418/

[13] Huang, Y., et al. (2024). CLOMO: Counterfactual logical modification with large language models. ACL 2024. https://arxiv.org/abs/2311.17438

[14] Saha, S., & Srihari, R. (2023). ArgU: A controllable factual argument generator. ACL 2023. https://aclanthology.org/2023.acl-long.466/

[15] Jin, B., Bao, J., Sun, Y., Zhang, Y., & Xu, R. (2026). ArgGenBench: Benchmarking the complex controlled argument generation capability of large language models. ACL 2026. https://aclanthology.org/2026.acl-long.1414/

[16] Habernal, I., Wachsmuth, H., Gurevych, I., & Stein, B. (2018). The argument reasoning comprehension task: Identification and reconstruction of implicit warrants. NAACL 2018. https://aclanthology.org/N18-1175/

[17] Shi, Z., & Cocarascu, O. (2026). Explainable end-to-end argument mining with Toulmin-structured explanations. IJCNLP-AACL 2026, November, §6.3.3. https://aclanthology.org/2026.aacl-long.161/

[18] Zhang, Z., et al. (2026). Rethinking faithfulness in LLMs: A pairwise context-sensitive perspective. arXiv, October 6, 2026. https://arxiv.org/abs/2610.07894

[19] Kim, M., Lee, K., & Lee, C.-G. (2026). Cited but not causal: A counterfactual audit of refusal explanations in aligned language models. EMNLP 2026, October. https://aclanthology.org/2026.emnlp-main.645/

[20] Sadhu, S., Arora, S., & Seth, P. (2026). Cited but not consulted: A counterfactual audit of legal chain-of-thought faithfulness. arXiv, October 8, 2026. https://arxiv.org/abs/2610.12361

[21] Ribeiro, M. T., Wu, T., Guestrin, C., & Singh, S. (2020). Beyond accuracy: Behavioral testing of NLP models with CheckList. ACL 2020. https://aclanthology.org/2020.acl-main.442/

[22] Niven, T., & Kao, H.-Y. (2019). Probing neural network comprehension of natural language arguments. ACL 2019. https://aclanthology.org/P19-1459/

[23] Lambert, N., et al. (2024). Tülu 3: Pushing frontiers in open language model post-training. arXiv. https://arxiv.org/abs/2411.15124

[24] Team Olmo (2025). Olmo 3. arXiv. https://arxiv.org/abs/2512.13961
