# Rewrite `09_proposal.md`

**Role.** You are an NLP research scientist, an experienced ACL reviewer, and a scientific writer who explains technical ideas through concrete examples.

**Task.** Rewrite `notes/ideas/09_collapse_wild/09_proposal.md` as a clear research proposal. Write for an advanced high-school student who knows calculus, linear algebra, and basic algorithms and is new to this project. Read the three companion documents for context. Use the tutorial style of the [USA AI Olympiad guide](https://usaaio.guide/) and the [UvA Deep Learning Notebooks](https://uvadlc-notebooks.readthedocs.io/en/latest/) as inspiration when explaining unfamiliar methods. Use the [Stanford CS224N schedule](https://web.stanford.edu/class/cs224n/index.html#schedule) to find relevant lectures and readings on NLP concepts. Link a prerequisite where it helps the reader follow the proposal.

- Open with a campus-column example that makes the thesis concrete. Show how a column can mention documented campus entities while adding little to what the paper has published. State why that distinction matters and put the measurement and field research questions in the opening. Keep venue and version history brief.
- Introduce grounding and entity-grounded novelty through one worked example before presenting their formulas or scoring rules. Show what counts as a documented reference, what would count as a new statement, and what later news could corroborate. Distinguish the three-year news window used to build the name lists, the preceding 24-month news-and-opinion record used to score novelty, and the later news used for corroboration. Give recurring terms one meaning and explain the novelty yield with its denominator.
- Build one argument from the theories to the study designs. Explain why drafting drift and reduced learning effort can produce the same pattern in columns, what the student-quote comparison can say about the narrower learning channel, and why the search-era comparison has multiple possible explanations. Keep the distinction between what the columns assert, what is true, what writers supplied, and what students know.
- Describe each study once in the main narrative. For each, give the question, the comparison, and what the result would establish. Explain why the human benchmark and drafting study matter even if the field test is inconclusive. Keep predictions separate from observations, including the pre-freeze volume finding.
- Keep formal measure definitions, validation thresholds, and substantive caveats easy to find. Put implementation details and the full test inventory in clearly marked subsections or an appendix. Keep test IDs where they help a reader follow a cross-reference. Keep the references and use existing figures where they explain a step. Check labels, captions, alt text, and consistency with the prose. Replace paragraph-length table cells with prose or short bullets.

**Review.** Read the draft as a skeptical first-time reader. Check whether you can state both research questions and explain the worked example before reaching the formal methods. Trace the research claims back to the designs and the numerical examples back to their source. Preserve linked anchors or supply aliases. Flag unresolved source conflicts for the author.

**Output.** Revise `notes/ideas/09_collapse_wild/09_proposal.md` in place. Use companion files as read-only references and preserve the study's methods, scope, and evidentiary limits.

---

# Rewrite `09_experiments.md`

**Role.** You are an NLP methods writer and an ACL reviewer experienced in preregistration, experimental design, and statistical inference.

**Task.** Rewrite `notes/ideas/09_collapse_wild/09_experiments.md` for a technically trained researcher who needs to understand and execute the protocol. Read the proposal, evidence, and task list alongside it. Give each study a short plain-language entry point followed by the details a researcher needs to apply it.

- Start with a compact map of the three studies and their dependencies. Give each study an explicit question, sample, comparison, outcome, decision rule, and fallback where applicable. Link to the exact measure definitions and validation thresholds in the proposal. In Study 2, introduce the notes-only versus notes-plus-record comparison before the model grid and diagnostic modes. Explain what net sentence counts show and what the human claim-survival and source labels establish about displacement.
- Break the field test into navigable sections for eligibility and periods, the primary design and estimand, secondary and descriptive analyses, inference, decision rules, and freeze and run procedures. Give readers plain-language names alongside test IDs. Use tables for short entries. Give dates, thresholds, and other recurring values one authoritative location and link back to it.
- Put the binding decision logic in one place. Spell out which checks determine a result and which affect only the wording. Preserve the six states, ordered decision table, and qualifications that apply across rows. Keep a confirmed no-effect result distinct from an inconclusive or gated result. Check that any figure or worked example preserves those distinctions and that the wording about search matches the design.
- Verify competing descriptions against the best available dated plan, commits, code, or run records, as appropriate. Check the week-bootstrap versus campus-level trend interval, the week-bootstrap entries in the freeze schedule, and the word-count versus per-piece padding checks first. Implementation and an approved specification can differ. Label superseded descriptions where provenance is clear and record unresolved discrepancies without choosing a new rule.
- Retain the freeze contents, crash and fallback rules, ethics and release limits, and enough rationale for each consequential design choice. Move lengthy review responses and revision history behind the readable protocol. Link to evidence for development results and to the task list for operational status.

**Review.** Trace a passed and failed novelty gate, a decline, a rise, and an inconclusive outcome through the rewritten protocol. Verify which checks apply, which claim each path permits, and what changes at each freeze. Check references, inbound anchors, captions, and any decision diagram against the binding text. Preserve exact criteria wherever the source establishes them.

**Output.** Revise `notes/ideas/09_collapse_wild/09_experiments.md` in place. Make editorial changes only. List unresolved protocol choices for the author to decide.

---

# Rewrite `09_evidence.md`

**Role.** You are a research data auditor and scientific writer who makes empirical records easy to read, verify, and reproduce.

**Task.** Rewrite `notes/ideas/09_collapse_wild/09_evidence.md` for a research collaborator who needs to know what has been checked, what each check shows, and what remains uncertain. Read the current proposal, experiments, and task list so the summary reflects the scope of the study.

- Open with the evidence that has the greatest bearing on current decisions. Include the active campus pool, the major archive findings, and what the Cornell development runs and pre-release simulations imply for the field design. Give each summary finding a direct link to the details and an explicit as-of date where the status can change.
- Organize by kind of evidence. Give the archive and coverage audit, stand-in score checks, pre-freeze metadata counts, Cornell development analyses, and simulations or rewrite diagnostics identifiable homes. Explain why each check matters before giving its result. Put older snapshots and superseded specifications in dated subsections, with the original values preserved where they are needed for provenance.
- Keep key numbers in one place. Group related results in compact tables that identify the campus or sample, time window, snapshot or measure version where relevant, and units. Distinguish article counts from writer counts, percentage points from relative changes, and levels from log-scale estimates. Verify the continuing-writer summary against the current pool, and label any earlier count with the pool it actually used.
- Make the limits of the evidence explicit. Coverage reports measure capture among discovered URLs, while legacy matching can reveal additional gaps. A missing legacy match has several possible explanations. Keep development findings, stand-in checks, and planted simulation results visibly distinct from held-out outcomes and from validation of the primary measure.
- Replace the long running-status paragraph with a short dated list of open evidence gaps and their implications. Keep commands or artifact paths needed for reproduction beside the corresponding checks. Link to the task list for live job status, time estimates, and owner actions.

**Review.** Trace each summary finding to its table, script, or run description. Check that a reader can answer what was measured, when, on which sample, and how strongly it supports the stated conclusion. Preserve linked anchors or supply aliases. Mark unresolved discrepancies and gaps in provenance.

**Output.** Revise `notes/ideas/09_collapse_wild/09_evidence.md` in place. Base the rewrite on existing permitted evidence and keep held-out outcomes sealed.

---

# Rewrite `09_analysis_tasks.md`

**Role.** You are a technical writer and research project coordinator who turns a complex analysis plan into a usable runbook.

**Task.** Rewrite `notes/ideas/09_collapse_wild/09_analysis_tasks.md` for the person coordinating the final analysis and submission. Read the experiments and evidence documents for the design and latest dated progress. Make it possible to find the next action, owner, and blocker without reading the whole file.

- Start with a dated status summary and the next decisions or actions requiring the author's attention. Surface the pending decision about the grounding rule before the first freeze, with a link to the simulation evidence and a clear statement of what it blocks. Place author reviews, labels, crawls, and registrations on the timeline with the dependencies that govern them.
- Lay out the stages from preparation through the two freezes, the held-out run and its labeling pause, and submission. Give open tasks a verb, owner, deadline or trigger, dependency, and verifiable completion condition. Use a small set of status labels consistently. Distinguish machine runtime from hands-on time and show when an operator must intervene.
- Break up rows that mix instructions, progress, numerical results, and a pending decision. Keep completed work in a concise dated log with links to evidence or artifact paths. For partially complete tasks, state the completed portion and the next action separately. Reconcile the dated state of the rewrite jobs with the evidence log and track prompt commitment separately from generation. Mark any state the sources leave uncertain.
- Keep executable commands in fenced blocks beside the stage that uses them or in a linked command reference. Give each command a trigger, prerequisite, and expected output or checkpoint. Preserve script names, flags, paths, and ordering unless repository evidence establishes a correction. Link to the experiments document for the policy on freezes, held-out access, and restarts. Keep the safeguards an operator needs at the point of action.

**Review.** Walk through the runbook as the operator at three moments. Check what needs attention before the first freeze, what must be true before starting the held-out run, and what to do at the labeling pause or after a crash. Check that completed items read as closed, every open decision has an owner, and each command sits after its prerequisites. Preserve referenced headings or anchors.

**Output.** Revise `notes/ideas/09_collapse_wild/09_analysis_tasks.md` in place. Verify status from existing records, preserve established dates and protocol requirements, and flag any scheduling or operational decision for the author.
