# Experiments: checking the measure, the drafts, and the newspaper record

> **Since Dec 26** the main project is the [idea-diversity study](../../../plan/idea_diversity/plan.md). The note below is the scope before that.
>
> **Current scope, Dec 25:** Study Q is the paper's main experiment. The earlier novelty benchmark, second freeze and held-out field test described below were dropped before any held-out outcome was computed. See [Study Q's rules](../../../../plan/study_optimization/study_q_rules.md) and the [current work plan](09_analysis_tasks.md).

<a id="09-testing-for-knowledge-collapse-with-entity-grounded-novelty-student-newspapers-before-and-after-chatgpt-experiments"></a>

The [proposal](09_proposal.md) uses a column on emergency rent aid to separate **grounding** (which local entities the article names) from **novelty** (which eligible claims it adds to the earlier record). The experiments ask whether we can recognize those claims, what an AI assistant does with them under controlled conditions, and how published writing changed. Each experiment answers a different question.

<a id="61-study-1-the-measure-against-people-and-simpler-measures"></a>

## Can the scorer recognize a new claim?

Start with a sentence and possible matches from earlier articles. A human reader sees the same task without the computer’s scores. The labels distinguish old claims, first reports, and follow-ups that add a real detail. A phrase like “a fortnight” can repeat “two weeks.” A new date can matter even when most words stay the same.

Use Cornell examples to pick the scorer and its cutoffs. Then evaluate it on separate sets from before ChatGPT, model rewrites, and the post-release archive. This separation keeps examples used to tune the scorer out of the evaluation. The simpler comparisons check what can be learned from counting names, matching words, or comparing sentence vectors. Report the mistakes as well as average performance. Missing earlier passages and disagreements about borderline claims limit what a human benchmark can resolve. [Evaluation samples and comparisons](09_experiments_appendix.md#61-study-1-the-measure-against-people-and-simpler-measures), [Accuracy requirements](09_proposal_appendix.md#54-validation-and-the-human-benchmark-study-1)

If the scorer fails the required checks, the paper reports the errors and uses the preset fallback where one exists. A failed novelty check blocks a planned field conclusion using that score. [Decision rules](09_experiments_appendix.md#decision-rules)

<a id="62-study-2-a-controlled-drafting-study"></a>

## What happens to the writer’s claims during drafting?

![A single set of writer notes supplies two drafts. Only the second receives earlier newspaper passages. Both are checked for which claims survive and what they add.](images/explainer-drafts.svg)

We take pre-ChatGPT columns and reconstruct notes by rule. The notes keep sentences with listed names, numbers, or dates, plus the first sentence of each paragraph. The original column gives us a reference for what the notes and the draft may lose. These notes approximate what a writer could bring to a draft.

For each column and model, compare the two drafts in the figure. Giving both drafts the same notes allows a paired comparison of what adding passages does. Check old passages outside the earlier record in a separate condition. Also try replacing part of a column and polishing the whole text. Those versions help distinguish drafting from lighter editing. [Sample, prompts and model coverage](09_experiments_appendix.md#62-study-2-a-controlled-drafting-study)

A draft can add a new claim and lose a different one. A net count could stay flat in that case, so readers also track original claims and look for possible sources of additions in the supplied text. Repeating the grant rules while dropping the count of students turned away would support the idea that the added passages displaced the writer's contribution. More names alone would establish a change in grounding. Results apply to the tested models and inputs. [Claim tracking and decision checks](09_experiments_appendix.md#drafting-checks-and-consequences)

<a id="63-study-3-the-pre-registered-field-test"></a>
<a id="eligibility-and-periods"></a>
<a id="primary-design-and-estimand"></a>

## What changed in published writing?

The **field test** compares opinion columns and guest essays with staff news on campus-related beats. Match sections within the same campus and month, then compare changes around ChatGPT’s public release. The main post-release period is the earlier period, when search was less widely available in assistants. Report the full post-release average alongside it. The study keeps Cornell for development. It sets the remaining campuses aside for testing and determines the final pool from coverage, archive quality, and rights checks. [Campus eligibility and dates](09_experiments_appendix.md#eligibility-and-periods)

![Schematic lines before and after release. Opinion stays flat while news rises, so opinion falls relative to news. These are illustrative lines.](images/explainer-gap.svg)

The statistic compares each section’s **proportional** change. A count model uses article length to compare counts on the same basis. For an intuition, divide the post-release opinion-to-news rate ratio by its pre-release counterpart. A value below one indicates a fall in opinion relative to news. For example, if opinion stays flat and news doubles, the ratio falls by half. The actual model accounts for campus, month, and the specified crisis adjustment. It then combines campus estimates, giving each campus equal weight in the main comparison. Articles from the same campus can share shocks and editorial changes. Thousands of articles give more detail within campuses, while the number of campuses limits how much independent evidence the study has. [Model and inference](09_experiments_appendix.md#primary-design-and-estimand)

A fair comparison also needs a credible pre-release trend. The protocol checks the result against a continuing straight-line trend and examines how much bending the trend could tolerate. It applies the comparison to earlier dates as a placebo check and reruns it after removing flashpoint topics. These checks help diagnose sensitivity to events and assumptions. They leave open shocks that affect opinion and news differently. The study examines AI-associated wording in aggregate as exposure evidence and reports how the news section itself changed. [Trend, exposure, and robustness rules](09_experiments_appendix.md#inference)

<a id="secondary-and-descriptive-analyses"></a>

### What was left out

On December 23 the study dropped its side analyses so that the work goes into the measure, the drafting study and the main field comparison. The dropped analyses looked at returning writers and newcomers, at student quotes in news, and at whether campuses became more alike once names were hidden. With three to five campuses they had almost no chance of a clear result. The remaining field tests are the two co-primary comparisons, the change in novelty yield between the periods of less and more search, and the check that AI-style wording rose. [Scope decision](09_experiments_appendix.md#scope-decision-dec-23)

<a id="decision-rules"></a>
<a id="state-rules"></a>
<a id="7-reading-the-result"></a>

## How to read the outcome

The protocol distinguishes an observed direction, evidence strong enough for a directional claim, a result precise enough to rule out changes beyond a stated margin, and an inconclusive result. An uncertain estimate leaves room for a real change. When novelty rises, the analysis also checks corroboration and sensitivity to claims that an assistant could have supplied. For a decline, the comparison can remain relative to news and the wording can stay descriptive even when the measured change is clear. [Exact decision and wording rules](09_experiments_appendix.md#decision-rules)

<a id="freeze-and-run-procedure"></a>

## When the rules are fixed

The first freeze pins the grounding analysis and checked inputs. The novelty scorer is committed before it sees test labels. The second freeze fixes the final campus pool and the rules for either result of the last benchmark check. The held-out run pauses for local labeling before it computes field aggregates, then resumes with the same frozen rules. [Full freeze and run procedure](09_experiments_appendix.md#freeze-and-run-procedure), [Current tasks](09_analysis_tasks.md)

**Study Q (exploratory, Dec 25).** The main experiment asks whether adding related articles makes a draft keep less of the writer's own local names while the count of local names holds. It uses 300 columns and is tagged `study-q-rules-2026-12-v2`. **Status, Dec 26, 17:19:** all 2,700 core drafts are written. They were scored at 17:30: the main test passes, and the cause test reads "related articles cost more". Numbers are in the [current work plan](09_analysis_tasks.md). The idea-diversity study is now the main project. [Rules](../../../../plan/study_optimization/study_q_rules.md)

<a id="inference"></a>
<a id="8-why-this-is-new-and-significant"></a>
<a id="9-concerns-raised-in-review-and-how-this-version-fixes-them"></a>
<a id="protocol-discrepancies-for-the-author"></a>
<a id="12-ethics-rights-and-release"></a>

## Protocol and prerequisites

The [protocol appendix](09_experiments_appendix.md) contains test IDs, sample sizes, exact thresholds, [open discrepancies](09_experiments_appendix.md#protocol-discrepancies-for-the-author), and the [rights and release procedure](09_experiments_appendix.md#12-ethics-rights-and-release). The [first-freeze packet](freeze/first_freeze_packet.md) records the decisions made after the original protocol draft.

For background, first review the [proposal’s worked example and glossary](09_proposal.md#did-students-get-the-rent-aid). Then use the CS231n validation notes to see why tuning and testing use different examples, and the CS224N evaluation module to see how language benchmarks are designed. [CS231n validation sets](https://cs231n.github.io/classification/), [CS224N, Week 6](https://web.stanford.edu/class/cs224n/index.html#schedule)
