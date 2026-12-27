# First freeze packet (Dec 23, 2026)

This packet is for the author's review before the first freeze of proposal 09. It lists what the freeze fixes, the evidence behind each choice, what the dry run showed, and the steps that remain. Everything here is aggregate. No article text, title, byline or per-article score appears in it.

The freeze follows the [freeze and run procedure](../09_experiments.md#freeze-and-run-procedure). Novelty is not frozen here. It is committed on Dec 25 and frozen with the final campus pool on Dec 27.

## 1. What the first freeze fixes

| Item | Frozen choice | Where it lives |
|---|---|---|
| Archive inputs | Opinion snapshot `b0fdb7a496654cf8b490f8a0258e16851c7a5ce2595824b2e3ace59682b01b4c`, news snapshot `c5823806ccbf722864b6775e23992340f69d66e94fb0e23fdcb6f3f73d18ee11`. The run stops if either differs. | `frozen_run.py` (`PINNED`), manifest |
| Reference pool | Opinion: Cornell, Dartmouth, Swarthmore, UC Davis, UC Riverside, UCSB, UC San Diego, Oregon, Penn, UT Austin. News: Cornell, Dartmouth, UC San Diego, Penn, UT Austin. A campus collected later is scored against this pool but never joins it. | `grounding.REFERENCE_POOL` |
| Grounding | Version 8: lists by news story (at least 3 stories, ratio at least 4, 550 stories per half-window), campus and town tiers from Qwen3 8B, longest match, quote paragraphs removed, news scored against the other half of the stories, the date-straddle exclusion. | `src/collapse_wild/grounding.py`, `pipeline.py` |
| Scoring unit | The unit rule fired: filler moved the sentence share by 0.017, more than a quarter of each content mode's shift. Primary unit: distinct documented entities per piece, word count as exposure. The sentence unit is reported beside it. | `designs.PRIMARY_SPEC` |
| Design 1 | Calendar event study of opinion minus news, campus-month effects, crisis slope fitted on 2016 to 2019, the remote semesters as free terms, fall 2021 to fall 2022 as the normalization, December 2022 dropped. | `designs.calendar_event_study` |
| Start of the series | Spring 2014 for Dartmouth, Penn and UT Austin (2013 to 2015 coverage at least 0.928 in both sections), spring 2016 for Cornell. | `writers.COVERED_FROM` |
| Decision rule (rule A) | A decline or rise needs the campus-level t-test, the straight-line (M = 0) trend-robust limit beyond zero, the centred placebo gate, and the required-sign variants (no exposure, no flashpoint, no high-crisis semesters, no Dartmouth, news-based reference). | `reading_rule._direction_failures` |
| Reported beside the state | The breakdown value (headline sensitivity), the limit at the registered M, the 90% interval at M. | `frozen_run.decide` |
| Registered M | 0.874 for grounding in the primary unit (bootstrap 0.63 to 1.14). Dartmouth 0.902, Penn 0.776, UT Austin 0.707. | `heldout/m_grounding_v8_distinct.json` |
| No effect | Needs simulated power of at least 0.8 at the smallest effect and both 90% intervals inside it. The rule for the smallest effect is frozen here; its value is fixed at the second freeze. | `reading_rule._no_effect_failures` |
| First stage | Registered reference: the six original modes (content slope 0.93 to 0.95, polish 0.05). The realistic slope (about 0.48) converts a first-stage change into shares only. Qwen3 4B is the reference, with Gemma as a check. | `src/collapse_wild/first_stage.py` |
| Prompts | Templates in `rewrite_columns.py`, unchanged since the Dec 21 tag `93391a1`. The same template hashes were used by every model. | Section 4 |
| Exact tests | `tests/collapse_wild/test_frozen_cornell.py` reproduces the Cornell numbers from `src/` to relative 1e-12. 84 tests pass. | `tests/collapse_wild/` |

## 2. Simulation of rule A in the primary unit

200 simulated worlds per scenario, built from the real pre-2022 held-out series. The share of worlds that reach a decline:

| Scenario | 3 campuses | 5 campuses (stand-ins) |
|---|---|---|
| No effect | 0% | 0% |
| Decline of 0.1 log points | 1% | 3% |
| Decline of 0.2 | 6% | 22% |
| Decline of 0.3 | 6% | 49% |
| Decline of 0.5 | 29% | 79% |
| Decline of 1.0 | 78% | 94% |
| Two-semester crisis | 1% | 6% |
| News-only jump | 10% | 52% |
| Bending trend | 2% | not run |
| Any realistic mode at 10% or 30% adoption | 0 to 1% | 0 to 1% |

What this means, stated plainly:

1. **The test keeps its false-decline rate low** under no effect, a crisis and a bending trend.
2. **It detects only large declines.** With three campuses it needs about 1.0 log point for 80% power, and with five about 0.5.
3. **At the adoption levels the rewrites imply, a field decline in grounding is almost never detectable.** The local models change grounding by only a few percent per word, and in several drafting modes they raise it (table below). Study 3 for grounding should therefore be framed as a test with a known detection limit, and a non-significant result reported as "counts neither way" with its interval.
4. **A news-only jump is the weak point**, and it grows with more campuses (52% with five). This supports the claim table's rule that limits any decline to "relative to news" when news itself changes. A separate news-only check could be added at the second freeze. That is a choice for the author.

### What the three local models do to grounding (primary unit)

Ratio of distinct documented entities per word, rewrite over original, scored Dec 23 on every rewrite. Below 1 means the rewrite carries less documented local knowledge per word than the student's column.

| Mode | Qwen3 4B (200 columns) | Gemma 3 4B (200) | Qwen3 8B (150 held-out) |
|---|---|---|---|
| Draft from notes only | 0.893 | 0.864 | 1.025 |
| Draft with record paragraphs | 0.971 | 1.063 | 1.087 |
| Draft with record and outside paragraphs | 0.989 | 1.085 | 1.012 |
| Partial adoption | 0.838 | 0.726 | 0.863 |
| Light polish | 1.002 | 1.006 | not run |
| Persuasive polish | 0.999 | 1.088 | not run |

Partial adoption lowers grounding in all three models. Drafting from notes alone lowers it in both 4B models but not in the 8B model, and drafting with record paragraphs raises it in Gemma and the 8B model. Polish leaves it nearly unchanged, apart from Gemma's persuasive polish. The registered smallest effect follows the plan's rule (Qwen3 4B, least destructive eligible mode at 10% adoption): 0.003 log points, from drafting with record paragraphs. Drafting with AI help therefore does not reliably remove documented local knowledge. That is a Study 2 finding in its own right, and it means a field decline in grounding is not the expected signature of AI drafting. The paper should say this before Study 3's result is known.

## 3. Dry run on permitted held-out text

`scripts/09_collapse_wild/frozen_run.py dry-run` ran the frozen decision end to end on the Dartmouth, Penn and UT Austin panels, read only to 2021. To exercise the steps that need post-release semesters, every period constant was moved back five years: a pseudo-release in spring 2018, a pseudo period of less search from spring 2018 to spring 2019, and pieces from July 2019 on left out. The pseudo-world says nothing about generative AI. It checks the code.

- The snapshots matched the pinned hashes.
- All three campuses fitted, with 199 bootstrap draws each, in about 27 seconds in all.
- Every variant was computed, including the news-based reference in the primary unit.
- The state was "neither", with the reasons listed, and the claim table returned its first row, as expected when only T1a is read.
- The four panels were rebuilt from the cached parts. Every score column matched the earlier build exactly.

The log is `data/derived/09_collapse_wild/frozen/dry_run_grounding.log`. It is rerun on the freeze commit so that the log records a clean tree.

## 4. Prompt and seed provenance

The realistic Qwen3 4B batch ran on Dec 21 to 22, before the planned prompt freeze. The templates it used are those in the Dec 21 tag `93391a1`, because `rewrite_columns.py` has not changed since that commit. The template hashes match across Qwen3 4B, Gemma and Qwen3 8B (for example `draft_notes_only` `0c00c8814bef`, `draft_record` `c8e346881099`, `partial` `06b989863e4b`). The robustness run adds a second wording (`w2`) and a second seed (`s2`). Samplers: Qwen3 temperature 0.7, top-p 0.8, top-k 20; Gemma temperature 1.0, top-p 0.95, top-k 64.

**Author decision needed:** confirm that these tagged templates and seeds are the registered ones, and say in the registration that the primary batch was generated from the tagged code before the freeze.

## 5. Open points for the author

1. **Approve the packet**, or name changes.
2. **Confirm the prompt provenance** in Section 4.
3. **News-only shock:** keep the "relative to news" qualifier as the only safeguard, or add a news-only check at the second freeze.
4. **Smallest effect:** the interim value in the primary unit is 0.003 log points, which makes no effect unreachable. Confirm that this is acceptable, or register a larger adoption share than 10% for the margin.
5. **Candidate campuses:** UCSB is being tried in place of UC Davis, with Oregon. This changes the plan's list of candidates and must be recorded at the second freeze. They join only if their news validates by Dec 27 under the same collector and rules. Their news goes to its own root so the pinned news snapshot does not move.
6. **Human reference years:** the first-stage human reference covers 2016 to 2021, one year wider than the 2016 to 2019 baseline. State it in the registration.

## 6. Steps to freeze

1. The operator commits the code and plan changes on `feat/09-first-freeze-prep` (the collector config changes from scout are left out of this commit).
2. The operator reruns the dry run and the tests on that commit and writes the manifest: `uv run --frozen --group collapse-wild python scripts/09_collapse_wild/freeze_manifest.py first`.
3. The operator commits the manifest and the dry-run record, and after the author's approval tags it `v8-first-freeze-2026-12-23`.
4. The author uploads the embargoed OSF registration with this packet, the plan documents, the manifest and the tag's commit hash.
5. Anyone can later check the frozen state with `freeze_manifest.py first --check`.
