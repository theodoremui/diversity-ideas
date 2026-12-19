# Idea 03: Conditional arguments

[Start with the latest proposal](writeups/v2/03_conditional_arguments_computational.md). When a college considers free tuition, does an AI writer promise savings to students whose grants already cover the entire charge? The study asks whether training makes arguments more alike across different circumstances and what that costs in accuracy.

## Brainstorm

These early drafts explore different versions of the study.

| Document | What it is |
|---|---|
| [Short report](03_conditional_arguments.md) | The idea, why it matters and how it will be tested, in about 2,200 words |
| [Complete version](03_conditional_arguments_extended.md) | The full research plan, including the comparison with human writers |
| [Computational version](03_conditional_arguments_computational.md) | A version that runs entirely on models and code, with no human writers or readers |
| [Roadmap](03_conditional_arguments_roadmap.md) | Rubric scores for the complete version and the changes that would raise each one |

The [original figures](images) accompany these drafts.

## Plans

The [ACL 2027 rewrite plan](plans/03_conditional_arguments_acl2027_rewrite.md) proposes a new introduction and experiments to test whether models reuse familiar arguments when the facts rule them out.

## Writeups

| Document | What it covers |
|---|---|
| [V2 · When different facts lead to the same arguments](writeups/v2/03_conditional_arguments_computational.md) | Tuition case study, four experiments and illustrated tutorials |
| [V2 · Study protocol](writeups/v2/03_conditional_arguments_computational.md#study-protocol) | Methods, sample sizes and a runnable simulation for the two main outcomes |
| [V2 · Same argument, different facts](writeups/v2/03_conditional_arguments_technical.md) | The reviewer-hardened technical proposal: conditional homogenization, five experiments including a feedback loop, human-anchored measurement and the decision on frontier APIs |
| [V2 · Adversarial review record](writeups/v2/03_conditional_arguments_review.md) | Three rounds of simulated ACL 2027 reviews, how each concern was addressed, and what remains open |
| [V1 · Computational proposal](writeups/v1/03_conditional_arguments_computational.md) | Earlier study of how one argument responds to a change in the facts |
| [V1 · Technical appendix](writeups/v1/03_conditional_arguments_computational_appendix.md) | Earlier protocol, statistical analysis and budget |

The [original simulation script](../../../../scripts/proposal03_computational_power.py) covers the single-claim design in V1.

The other proposals and shared research material are listed in the [idea notes](../../../ideas/README.md).
