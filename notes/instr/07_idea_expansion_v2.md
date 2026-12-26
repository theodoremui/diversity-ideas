# Measuring campus discourse with embeddings and multi-agent systems

## Objective

Act as an empirical NLP and computational social science researcher. Develop a novel, testable extension of my ICHMS 2026 study of discourse in U.S. college newspapers. Use whole-article cosine dispersion as the historical baseline. Ask whether a change in dispersion reflects a shift in the issues newspapers cover, the positions writers endorse on the same question, or the reasons writers give for the same position. Investigate whether frontier multi-agent systems can help measure distinctions that document embeddings miss.

Use these paths, relative to the repository root, to understand the existing study.

- **Reference documents.** `notes/reference/ICHMS2026_Paper.pdf` and `notes/reference/diversity_of_ideas_analysis.pdf`.
- **Notebooks.** Start with `notebooks/campus_discourse/2024/embedding_analysis/stanford.ipynb` for the article embeddings and yearly dispersion calculation. Use the other campus notebooks in `notebooks/campus_discourse/2024/embedding_analysis/` for comparison.
- **Source code.** Read `src/campus_discourse/analysis/topic_modeling_general.py` for the earlier yearly analysis, and `notebooks/campus_discourse/2024/util/ourembeddings.py` and `notebooks/campus_discourse/2024/util/textutil.py` for the archived embedding and dispersion utilities.

Limit local review to these materials. Use public primary literature for external research and keep local article text out of web searches and hosted tools. If an input is unavailable, state which conclusion it limits and continue with the available evidence.

## Research instructions

**Ultrathink where the decision could change.** Spend extra effort on the closest prior work, the weakest assumption in the leading design, and evidence that could reverse the ranking. When you find a consequential gap, run a targeted search or propose the smallest check that would resolve it.

### Survey the wider multi-agent field

Start with classic work on distributed coordination, information sharing, and cooperative learning. Then check what recent work on language-model agents adds. Use these active research areas as starting points and refresh them against the literature at the time of review.

- **Team design and scaling.** Compare supervisor-led and decentralized teams, fixed roles and adaptive task assignment, and same-model teams and mixed specialists. Ask when a larger team pays for its coordination cost. [Adaptive task graphs](https://arxiv.org/abs/2605.06320)
- **Communication, memory, and interoperability.** Study which observations agents should share, how they preserve source provenance and correct stale beliefs, and when standards such as A2A matter for handoffs between independent systems. [COLLABMEM](https://aclanthology.org/2026.emnlp-main.1194/) · [A2A specification](https://a2a-protocol.org/v1.0.0/)
- **Collective reasoning and failure.** Compare independent judgments, voting, debate, and evidence-based adjudication. Look for correlated errors, premature consensus, and failures to surface evidence that only one agent finds. [Collective reasoning under distributed information](https://proceedings.mlr.press/v306/li26ej.html)
- **Learning to collaborate.** Review multi-agent reinforcement learning, learned communication, and credit assignment, meaning how a team identifies which action or message contributed to its result. Look for ideas that can be tested with fixed models. [LangMARL](https://arxiv.org/abs/2604.00722)
- **Evaluation and human oversight.** Look at long-running tasks, partial information, recovery from failed handoffs, and human review of disagreements. Compare end-to-end quality, cost, and failure rates against strong simpler baselines. [Open-ended coordination benchmark](https://arxiv.org/abs/2606.08340) · [Patterns and problems in multiagent systems](https://www.anthropic.com/research/multiagent-systems)

Choose the two or three mechanisms most relevant to the embedding study. For each, name the measurement problem it could solve and the result that would show whether it transfers.

### Apply the research to the study

1. **Search three lines of work independently.** Cover stance and argument measurement, agents that adaptively retrieve or verify evidence, and evaluations that test when coordination fails or adds cost. Use parallel researchers if available, or make separate search passes. Give each pass a distinct question and have it return the closest papers, usable findings, and limitations before comparing recommendations. Search by task and claim as well as method name. Follow citations from the closest matches and seek negative results.
2. **Verify the evidence that could change the recommendation.** Open the primary papers. For pivotal claims, record the link and section or table, what was measured, the baseline and budget, and what may transfer to this study. Distinguish a result on article-level stance from evidence about argument diversity or longitudinal trends. Check the strongest novelty and performance claims in a second pass using the original sources before consulting the first pass’s verdict. Resolve disagreements with evidence or carry the uncertainty into the plan.
3. **Synthesize across fields.** Develop two or three testable applications by connecting findings from the separate searches. For each, show how a known failure in discourse measurement and a demonstrated agent capability yield a new prediction. Consider separating issue attention from within-issue argument diversity, finding rare reasons missed by embedding retrieval, or distinguishing an author’s position from a quoted objection. Give a concrete example, the closest precedent, the quantity to estimate, and a result that would disconfirm the proposed advantage. Choose the design most likely to change a substantive conclusion about published campus discourse.
4. **Design the smallest experiment that isolates agency.** Specify the agents’ inputs, tools, evidence requirements, and decisions to retry, abstain, or escalate. Show one worked example from embedding retrieval through an evidence-dependent action, such as seeking a later rebuttal after finding an ambiguous quote. Compare an embedding or fixed-retrieval baseline, a strong single model, independent judgments with fixed aggregation, and the proposed workflow. Compare on the same cases and at comparable inference and review budgets. Disable the key action to test its value. Where adaptive retrieval changes the available evidence, also compare judgments on identical passages to isolate the effect of coordination.
5. **Connect the audit to the historical claim.** Test paraphrases, opposing positions on the same question, and different reasons for the same position. Use independent human judgments on a sample that includes retrieval misses, disagreement, and cases where agents concur. Keep a probability sample for estimating errors and use difficult examples to diagnose failures. Show how false merges, false splits, and abstentions could alter the estimated trend. Compare the raw trend with one that holds issue mix fixed.

## Write the plan

Write the research plan to `plan/idea_space_agents/idea_expansion.md`. Lead with one recommendation, the strongest alternative, and the smallest experiment that would decide between them. Use a compact table to compare candidates by novelty, evidence, and feasibility. For the lead, specify the primary quantity to estimate, the workflow and its controls, the audit, and the expected review time and compute.

**Red-team the recommendation.** Make the strongest case for the simpler method and identify a rival explanation that could produce the same result. State which observation would favor each account, then revise the plan if the proposed controls cannot distinguish them. Set an explicit criterion for scaling, simplifying, or stopping. Explain what remains learnable if the trend is flat or the agents add little. Before handing off, verify that primary sources support the claims driving the recommendation and mark unresolved dependencies clearly.
