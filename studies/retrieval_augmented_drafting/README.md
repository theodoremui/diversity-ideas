# Retrieval-Augmented Drafting

*Does retrieval preserve the details a writer supplies? Previously called Study Q. The core experiment was completed and scored on December 26, 2026; its results are exploratory.*

## Learn the experiment

**Retrieval-Augmented Drafting, Homogenization, and Knowledge Collapse in LLMs** follows the experiment from passage selection to paired inference.

- [Written tutorial](tutorial.md) develops the methods and mathematics and explains how to reproduce the analysis.
- [Interactive 3D guide](guide.html) lets you rotate text vectors, test control-passage eligibility, and resample paired drafts. Open it in a browser from this folder.
- [Slideshow](slides.pptx) presents the design and results with technical speaker notes.

The tutorials use fictional text for worked examples and the saved core aggregates for the Matplotlib results. Regenerate the plots with `python3 studies/retrieval_augmented_drafting/make_tutorial_figures.py` from the repository root in an environment with Matplotlib.

## Project files

| Start here | What it contains |
|---|---|
| [Experiment](experiment.py) | Sampling, drafting and scoring code |
| [Notebook](notebook.ipynb) | A from-scratch walkthrough using invented data |
| [Methods](methods.md) and [protocol](protocol.md) | The experiment design and frozen rules |
| [Results](results.json) and [figure](results.svg) | The saved aggregate estimates and their visual summary |
| [Provenance](provenance.md) | The original run, model-level results and reproduction limits |
| [Supporting code](support/) | Shared article cleaning, local-name and data utilities used by the experiment |

The experiment and protocol links point to their original frozen files in `plan/study_optimization/`, so their tag checks continue to work. `support/` links to shared code; it is not a separate study. The notebook and result files live in this folder. See [provenance](provenance.md#file-locations) for the compatibility paths.

## The question

When an AI assistant drafts from a writer's material, does adding related newspaper passages make it less likely to keep the writer's local details? Would a count of local names reveal that loss?

## The result

The experiment used 300 opinion columns from Cornell and UT Austin, published in 2016 to 2021, with at most one column per recorded writer within each campus. For each column, three small models drafted from reconstructed notes under three conditions. The same notes were used in every condition.

![The share of writer-provided local names retained is lower with related passages, while local-name density is higher.](results.svg)

| Drafting condition | Writer-provided names retained | Local-name density relative to notes only |
|---|---:|---:|
| Notes only | 84.1% | 1.00 |
| Notes and unrelated passages | 81.2% | 1.07 |
| Notes and related passages | 77.8% | 1.06 |

Related passages reduced name retention by **6.3 percentage points** compared with notes alone, with a 95% interval of **4.5 to 8.0 points fewer**. Compared with matched unrelated passages, the reduction was **3.4 points**, with an interval of **1.5 to 5.3 points fewer**. The related-to-notes-only density ratio was 1.06, with an interval of 1.02 to 1.10. Each result gives the three models equal weight. Intervals resample whole columns within each campus.

**Why it matters:** A count of local names can look healthy while the draft contains fewer names supplied in the writer's material. The average density and the retention measure answer different questions. The result does not show that each lost name was replaced within the same draft.

For example, imagine notes that name a campus shuttle called the Night Loop and retrieved passages that name a separate transit board. A draft could omit the Night Loop but mention the board, keeping a local name while dropping one from the notes. This example is fictional; the experiment's result is an average across drafts.

## What was measured

The notes were constructed by selecting sentences from existing columns; they were not real notes collected from writers. A writer-provided name is a listed campus or local name in the notes or headline that appears in none of the related or unrelated passages. Retention is a match to that name in the draft. Local-name density counts distinct listed names per word, regardless of their source. See [methods](methods.md) for sampling, passage selection and scoring.

The core includes 2,700 drafts, one for each column, model and condition. One draft was cut off and was included under the locked rules. The models were Qwen3 4B, Qwen3 8B and Gemma 3 4B.

## What remains open

- Names are a proxy for detail. The experiment does not establish whether a missing name meant a meaningful fact or argument was lost.
- The sample was selected to have at least two qualifying names per column, and both newspapers are US campus publications. It is not representative of all writing.
- The pooled effect differs across models: the notes-only comparison is uncertain for Qwen3 4B, and the related-versus-unrelated comparison is uncertain for Gemma 3 4B. See the [model results](provenance.md#model-results).
- Related and unrelated passages were matched on several features but differ in content. The contrast does not identify the mechanism behind the difference.
- The experiment used reconstructed notes and small local models. It does not show what happens in live writing workflows or establish a historical change in student writing.

Human checks of local references, a statement-level follow-up on the core drafts, a larger-model extension and an instruction to preserve every point remained on hold or unfinished when the core experiment was reported.

## Read further

- [Methods](methods.md): how the columns, notes, passages and outcomes were constructed.
- [Provenance and model results](provenance.md): frozen rules, saved aggregates, intervals and reproduction limits.
- [Study map](../../STUDY_MAP.md): related studies, the archive and data tools.
