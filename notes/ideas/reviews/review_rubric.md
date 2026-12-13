# Review rubric for research plans

This rubric is used to score every research plan from November 26, 2026 onward. It follows the official reviewer guidelines of tier-1 AI and NLP venues:
- [NeurIPS 2026 Reviewing Guidelines](https://neurips.cc/Conferences/2026/ReviewerGuidelines) and [Main Track Handbook](https://neurips.cc/Conferences/2026/MainTrackHandbook);
- [ICML 2026 Reviewer Instructions](https://icml.cc/Conferences/2026/ReviewerInstructions);
- [ICLR 2026 Reviewer Guide](https://iclr.cc/Conferences/2026/ReviewerGuide);
- the [ACL Rolling Review guidelines](https://aclrollingreview.org/reviewerguidelines) and [review form](https://aclrollingreview.org/reviewform) for the October 2026 cycle.

It replaces the earlier two-criterion prompt, which scored only novelty and significance.

## What is scored

The reviewer scores the eventual paper as if the plan were carried out as written. Soundness is judged on what the plan specifies: its claims, theory, identification strategy, experimental design and analysis.

Each criterion is scored from 1 to 5 in half points. This is the scale ACL Rolling Review uses, so the scores stay comparable with the earlier ones. The criteria and their guiding questions come from NeurIPS and ICML, which score the same four dimensions on a 1 to 4 scale.

| Criterion | Guiding questions | Anchors |
|---|---|---|
| **Originality** | Does the work give new insights, deepen understanding, or highlight important properties of existing methods? Is it clear how it differs from earlier work, with citations? If it combines existing techniques, is the reasoning behind the combination well argued? | 5: clearly new, with only distant prior work. 4: clearly new in an important respect, with some close precedent. 3: solid but incremental, or a combination that is not well argued. 2: largely known. 1: already done. |
| **Significance** | Does it address an important problem? Are others likely to use the ideas or build on them? Does it provide unique data, unique conclusions about existing data, or a unique theoretical or experimental approach? Could it open new directions, even if the gains are modest or specific to one domain? | 5: likely to change how the field works or thinks. 4: others will clearly use or build on it. 3: useful to a subcommunity. 2: limited. 1: negligible. |
| **Soundness** (technical soundness) | Are the claims clearly stated and adequately supported? Are the methods appropriate? Are the proofs correct and the assumptions reasonable? Would the planned experiments, controls, power and analysis support the conclusions if they succeed? Are strengths and weaknesses assessed honestly? | 5: excellent. 4: strong. 3: acceptable. 2: poor. 1: major issues. These are ARR's labels. |
| **Clarity** | Is the plan clearly written and well organized? Does it position itself against prior and concurrent work? Does it give an expert enough detail to carry it out? | 5: excellent. 3: adequate. 1: poor. |
| **Reproducibility** | Could others reproduce the main results from what is specified: data, code, parameters, and the protocols for collecting and annotating data? | ARR's scale: 5 means easily reproduced; 1 means not reproducible however hard one tried. |

The reviewer also gives:
- **An overall recommendation on the NeurIPS and ICML scale:**
  - 6, strong accept: technically flawless, with exceptional impact;
  - 5, accept;
  - 4, borderline or weak accept;
  - 3, borderline or weak reject;
  - 2, reject;
  - 1, strong reject.
- **An ARR overall assessment:**
  - 5, consider for an award;
  - 4.5, borderline award;
  - 4, conference;
  - 3.5, borderline conference;
  - 3, Findings;
  - 2.5, borderline Findings;
  - 2 or below, resubmit.
- **Confidence**, from 1 to 5.

## Rules the official guidelines impose

- **Originality need not mean a wholly new method.** A novel combination of existing techniques, with well-argued reasoning, counts (NeurIPS 2026, ICML 2026). So do new insights about existing methods, unique data, and unique conclusions drawn from existing data.
- **State-of-the-art results are neither necessary nor sufficient** for a contribution (ARR guideline H5). Significance "does not necessarily require state-of-the-art results" (ICLR 2026).
- **A claim of prior work needs a reference** (ARR H3). Findings that look obvious in hindsight are not therefore already known (ARR H1).
- **Concurrent work does not lower originality.** For an ARR submission on January 4, 2027, work first made public on or after October 4, 2026 counts as contemporaneous. That date is three months before the deadline, which follows ARR's rule on missing references; ICML and ICLR use two months.
  - The reviewer should list contemporaneous work and may suggest comparisons.
  - The reviewer must not lower originality because of it.
  - The first public version decides. A paper first posted earlier and revised later counts as prior work.
- **Judge the plan as the contribution type it claims:** empirical, theory, dataset or benchmark, or methods (NeurIPS 2026 contribution types). A theory contribution is judged mainly on correctness. A dataset is judged on the data and conclusions it makes possible.
- **Soundness is separate from excitement and impact** (ARR; ICML 2026). Each soundness score must be justified in the text of the review.

## Comparing versions of a plan

When two versions of one plan compete:
1. Each version gets two independent reviews from the same prompt, with neutral file names.
2. The version with the higher mean of originality plus significance plus soundness wins.
3. If they tie, the higher mean ARR overall assessment wins.
4. If they still tie, the version already in the repository is kept.

## Reviewer prompt

> You are a senior area chair for NeurIPS, ICML, ICLR and ACL, and a careful, skeptical reviewer who follows those venues' official reviewer guidelines. Read the research plan at PATH. Review the eventual paper as if the plan were executed as written, judging soundness on the plan's stated claims, theory, identification, design and analysis.
>
> Score each criterion from 1 to 5 in half points:
> - ORIGINALITY: new insights, a clear difference from prior work with citations, or a well-argued novel combination. 5: clearly new, only distant prior work. 4: clearly new in an important respect, some close precedent. 3: incremental. 2: largely known. 1: already done.
> - SIGNIFICANCE: importance; whether others will use or build on it; unique data, conclusions or approach. 5: likely to change how the field works or thinks. 4: others will clearly build on it. 3: useful to a subcommunity. 2: limited. 1: negligible.
> - SOUNDNESS: technical soundness, meaning claims supported, methods appropriate, proofs correct with reasonable assumptions, and design and power adequate. 5: excellent. 4: strong. 3: acceptable. 2: poor. 1: major issues.
> - CLARITY.
> - REPRODUCIBILITY.
>
> Then give OVERALL_NEURIPS_ICML (an integer from 1 to 6), OVERALL_ARR (1 to 5 in half points) and CONFIDENCE (1 to 5).
>
> Follow these rules:
> - Originality does not require an entirely new method.
> - State-of-the-art results are neither necessary nor sufficient.
> - Back every claim that work was already done with a reference.
> - Treat work first made public on or after October 4, 2026 as contemporaneous. List it, but do not lower originality because of it. A paper first posted earlier and revised later counts as prior work.
> - Before scoring, search the literature for the closest prior work and check every novelty claim and every mathematical claim.
>
> Output format: the eight score lines in the order above, one per line, as NAME: value. Then these sections: SUMMARY, STRENGTHS, WEAKNESSES, CLOSEST PRIOR WORK (marking each item prior or contemporaneous, with links), SOUNDNESS ISSUES, WHAT WOULD RAISE EACH SCORE.
