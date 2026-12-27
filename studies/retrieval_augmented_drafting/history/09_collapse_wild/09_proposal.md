# Are student newspapers adding new local information after ChatGPT?

> **Current scope, Dec 25:** Study Q is the paper's main experiment. This proposal describes the earlier plan; its novelty benchmark and held-out field test were dropped before any held-out outcome was computed. See [Study Q's rules](../../../../plan/study_optimization/study_q_rules.md) and the [current work plan](09_analysis_tasks.md).

<a id="09-testing-for-knowledge-collapse-with-entity-grounded-novelty-student-newspapers-before-and-after-chatgpt"></a>

A college can announce emergency rent aid for students at risk of losing their housing. A campus paper can tell readers whether that aid reached the students who qualified. An AI assistant can pull the program’s name and rules from an old story. The details that show how the program worked may only exist in a student’s reporting notes. **Can we measure what student columns add to the campus record, and did that change after ChatGPT became publicly available?**

<a id="a-column-about-counseling"></a>
<a id="when-does-the-last-shuttle-leave"></a>

## Did students get the rent aid?

Imagine a fictional campus paper has already reported that the **Harbor Rent Grant** offers up to **$500** to students who are behind on rent. Now picture two versions of a student column.

- **Version A.** “Students who are behind on rent can get up to $500 through the Harbor Rent Grant.”
- **Version B.** “The Harbor Rent Grant ran out of money in March and turned away 40 students who qualified.”

Both versions name the same local program. Version A repeats the program rules. Version B gives readers a reason to ask whether the college is funding the program adequately. In this example, the paper had never reported that students who qualified were turned away.

![Fictional example. The paper already reported that the Harbor Rent Grant offered up to $500. One version repeats that information. The other reports that the grant ran out of money in March and turned away 40 eligible students.](images/explainer-claims.svg)

- **Local entity** — a named person, office, place, group, program, or event that qualifies for the campus name list.
- **Grounding** — how many distinct listed entities an article mentions, relative to its word count. Mentioning the Harbor Rent Grant twice still counts as one distinct entity.
- **Earlier record** — the same paper’s news and opinion from the two years before the article appeared.
- **Novelty** — how many distinct eligible claims about listed entities the scorer classifies as new to the earlier record, relative to the article’s word count. Concrete first-person experiences are reported separately. The rule for grouping duplicate claims is part of the pending novelty specification.
- **Corroboration** — later independent staff reporting that supports the same claim.

Grounding and novelty can move in different directions. More articles about a protest can raise grounding by naming groups and buildings. Novelty rises if those pieces also report things the earlier record lacks, such as a newly announced agreement. A claim new to the paper could come from a university website or be invented. If a staff reporter independently checks grant records and confirms the March count, that supports Version B’s claim.

<a id="5-measures"></a>
<a id="51-co-primary-outcome-1-grounding-documented-local-reference"></a>
<a id="52-co-primary-outcome-2-entity-grounded-novelty"></a>
<a id="53-other-outcomes-and-covariates"></a>

## How we score an article

The three windows answer different questions. The name list uses campus news from the previous, current, and following calendar years, with adjustments at archive boundaries. A name can qualify through coverage after the column appears. The earlier record stops the day before publication. Independent staff news in the year after publication supplies a separate check on claims already scored for novelty.

![Timeline. Campus news around publication year supplies the name list. Earlier news and opinion determine novelty. Later independent news can corroborate a claim.](images/explainer-windows.svg)

First we remove page material such as author bios and recommendation boxes. We build the name list from names that recur across separate campus news stories and are uncommon in other campus papers from the same years. The primary list leaves out bare names such as “Cornell” and “Ithaca.” A student can describe a local problem without using a listed name, so the human audit tracks that blind spot.

For novelty, the computer finds earlier sentences about the same entity and checks both wording and meaning. It represents sentences as vectors and uses cosine similarity, the dot product divided by the product of the vector lengths. It hides the name “Harbor Rent Grant” so that the shared name alone cannot decide whether two sentences make the same claim. It also checks numbers and dates. A follow-up can use almost the same words as an older article and still report that more applicants were turned away. The details include a comparison with similar stories from another campus to estimate how closely unrelated passages can match. [Full scoring and cleaning rules](09_proposal_appendix.md#measurement-rules)

<a id="24-retrieval-a-route-that-can-hide-both-kinds-of-loss"></a>

## How AI assistance could change the record

A student might ask the grant office for its March figures and put the answer in their notes. The detail could disappear when an assistant turns the notes into a draft. Or students may have fewer reasons to investigate in the first place if an instant answer feels sufficient. Either could reduce what reaches the opinion page. A third possibility is that the assistant simply improves the prose and the claims survive. Previous writing experiments show that suggestions can shift which details people express. The longer-run theory asks what happens when successive classes leave fewer details for others to build on. This study follows the early years of that process. [Prior work and theory](09_proposal_appendix.md#knowledge-collapse-and-homogenization)

**Retrieval** means giving the assistant passages it can use while writing. Supplying the earlier story gives the assistant the grant name and the rules. The drafting experiment asks whether adding that story makes the assistant more or less likely to keep the March finding from the student’s notes. The newspaper study also compares periods when assistant search was less and more widely available. Changes in models, students, and campus events overlap that timing. [Search periods and sources](09_experiments_appendix.md#eligibility-and-periods), [CS224N on retrieval](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture10-rag-agents.pdf)

## Three studies, three questions

![Three questions. Can the score recognize a new claim? What does AI keep from the same notes? What changed in published opinion relative to news?](images/explainer-studies.svg)

1. **Check the measure.** A person reads a candidate claim and earlier passages, then judges whether the claim was already made. We test the scorer on examples set aside during development and compare it with simpler methods, a standard consistency model and a local model judge. Novelty must pass this check before it can support a planned field conclusion.
2. **Change one thing about the drafts.** We build notes from real columns published before ChatGPT. The same notes go into two AI drafts, and one also receives old campus articles. We track whether each draft keeps the writer’s claims and whether added claims appear in the passages. We also test edits meant just to polish the writing.
3. **Compare published opinion with staff news.** We compare the two sections on the same campus in the same month, before and after ChatGPT. Both cover many of the same events. We use Cornell to develop the method and reserve other campuses for the field test. We plot both sections, check pre-release trends, and rerun the comparison with major flashpoint stories removed. [Experiment guide](09_experiments.md)

## What the comparison can tell us

If novelty falls in opinion relative to news, opinion is adding less *compared with news*. The gap can change because either section moves. A protest can make staff news richer while opinion stays about the same. Examining both series and the flashpoint rerun helps diagnose that possibility. Comparing the same campus and month also helps with events that affect both sections similarly. A causal interpretation needs evidence that AI-associated wording rose more in opinion and a credible account of how the sections would have moved without ChatGPT. The archive leaves individual AI use, students’ effort, and the long-term effects on what students know open.

A typical column can also add fewer claims while the opinion section as a whole adds more, if more columns are published. The study reports the total number of distinct new claims alongside the rate. With only a few campuses, even many articles may leave a small change hard to detect. The paper can still report how well the measure works and what happened in the controlled drafts.

<a id="4-evidence-available-before-the-freezes"></a>

## Where the project stands

The old Cornell notebook measured mentions and showed how much author bios, the choice of names, and a jump in news can affect the comparison. Controlled drafts have been scored for grounding. The human novelty checks and the post-release field test are still pending in the project records. [Evidence so far](09_evidence.md), [Work plan](09_analysis_tasks.md)

## Learn the tools as you go

- For the math vocabulary behind the score, start with the Round 1 mathematics and probability material, then see how an NLP model represents text as vectors. [USAAIO Guide](https://usaaio.guide/round1/), [CS224N Word Vectors](https://web.stanford.edu/class/cs224n/slides_w26/cs224n-2026-lecture02-wordvecs.pdf)
- Finding a close earlier sentence is a nearest-neighbor search. CS231n walks through that idea and why tuning and evaluation need separate examples. CS224N then covers benchmarking language systems. [CS231n nearest neighbors and validation sets](https://cs231n.github.io/classification/), [CS224N, Week 6](https://web.stanford.edu/class/cs224n/index.html#schedule)
- For the difference between finding a passage and checking what it supports, start with the retrieval system and then read the verification lesson. [CS329Z retrieval lecture](https://web.stanford.edu/class/cs329z/slides/lecture03.pdf), [CS329A Robust Verification](https://cs329a.stanford.edu/#schedule)

<a id="54-validation-and-the-human-benchmark-study-1"></a>
<a id="55-two-threats-from-the-archive-itself-and-how-the-study-handles-them"></a>
<a id="field-inference-and-reading-the-result"></a>
<a id="author-review-unresolved-source-conflicts"></a>
<a id="references"></a>

[Measurement appendix and references](09_proposal_appendix.md) · [Detailed experiment protocol](09_experiments_appendix.md) · [First-freeze record](freeze/first_freeze_packet.md)
