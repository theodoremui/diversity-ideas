# Freeze log

This log records every change to a file hashed in a freeze manifest after that freeze, with its date, its reason and whether it can affect a frozen result. Check the first freeze with:

```sh
uv run --frozen --group collapse-wild python scripts/09_collapse_wild/freeze_manifest.py first --check
```

## Changes after the first freeze (tag `v8-first-freeze-2026-12-23`, commit `8b45d49`)

As of Dec 24, 2026, the check reports these files as different from the manifest. None of them is used by the frozen grounding decision (`frozen_run.py`, `designs.py`, `grounding.py`, `reading_rule.py` and the pinned inputs are unchanged).

| File | Changed | Why | Can it affect a frozen result? |
|---|---|---|---|
| `scripts/09_collapse_wild/make_figures.py` | Commit `d583740` (PR #12), after the tag | New explainer figures for the paper and notes (269 lines added, 4 changed). Logged rather than restored, so that later figure fixes are kept (author decision, Dec 24) | No. It only draws SVG figures from saved aggregates |
| `src/collapse_wild/novelty.py` | Dec 24, work in progress | Novelty was left out of the first freeze by plan and is built on Cornell until its commit on Dec 25. Added the same-quantity number rule (`quantities_in`, `changed_quantity`), the `number_rule` switch in `decide` (default unchanged), `NOVELTY_CONFIG` and the Apple GPU encoder (`encoder_device`; features equal to 1.5e-6, no flag changed) | No frozen result. The novelty commit and the second freeze record its final state |
| `tests/collapse_wild/test_novelty.py` | Dec 24, work in progress | Tests for the same-quantity rule and the switch | No |
| `src/collapse_wild/novelty.py`, `tests/collapse_wild/test_novelty.py` | Dec 25, work in progress | Added the remaining rules: the two-entity rule, distinct statements, first-person experience, the B1 calculation and later-news corroboration. A missing date is now an error, and an empty placebo pool widens. Existing thresholds unchanged | No frozen result; part of the novelty commit |
| `scripts/09_collapse_wild/novelty_dev_report.py`, `novelty_placebo_draw.py` | Dec 25, new files | Cornell development checks | No |
| `scripts/09_collapse_wild/rewrite_columns.py` | Dec 25 | A Mistral 7B entry in the model settings, exploratory, not used by any frozen result or by study Q | No |
| `scripts/09_collapse_wild/label_app.py` | Dec 24, new file | Labelling page that replaced the frozen `label_tool.py` page after port conflicts and accidental labels; writes the same CSV format | No. Labels are the author's; the tool only records them |
| `scripts/09_collapse_wild/novelty_fit.py` | Dec 24, new file | Fits novelty's cutoffs on the Cornell development labels | No frozen result; part of the novelty commit |
| `scripts/09_collapse_wild/verifier_cornell.py`, `verifier_eval.py` | Dec 24, new files | The entailment verifier test and its adoption rule | No frozen result; part of the novelty commit |
| `scripts/09_collapse_wild/draw_dev_extra.py` | Dec 24, new file | Draws 40 more Cornell opinion items for development, importing the frozen `draw_labels.py` without changing it | No. Cornell development only |

The second-freeze manifest will hash the then-current versions of every file above.
