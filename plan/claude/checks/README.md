# Checks behind `plan/claude/idea_expansion.md`

Run every command from the repository root, prefixed by `uv run --frozen --group collapse-wild python`. All scripts print aggregates only. Per-article intermediates go to `plan/claude/local/`, which Git ignores. Nothing here reads held-out text from 2022 on, opens a sealed label file, scores novelty on held-out drafts or edits a frozen file. Seed: 20261225. Snapshots: opinion `b0fdb7a4`, news `c5823806`.

| Study | Script and arguments | Saved output |
|---|---|---|
| Q | `plan/claude/checks/names3.py` | `results/q_names_by_arm.txt` |
| Q | `plan/claude/checks/names4.py` (loose match, influence, sign flips) | `results/q_robustness.txt` |
| Q | `plan/claude/checks/nli.py 8b` (also `4b`, `gemma`; needs the GPU and the external drive) | `results/q_statements_kept.txt` |
| Q | `plan/claude/checks/nli_pool.py` (after all three) | appended to the same file |
| Q | `plan/claude/checks/ledger.py` (word runs traced to notes or passages) | `results/q_word_ledger.txt` |
| Q, earlier | `names.py`, `names2.py` (first versions; `names3.py` replaces them) | none |
| P | `plan/claude/checks/found_raw.py` | `results/p_found_vs_constructed.txt` |
| P | `plan/claude/checks/youden.py` | `results/p_error_rates.txt` |
| P, not completed | `judge.py` (Qwen3 8B needs more free memory than this Mac had) | none |
| R | `plan/claude/checks/witness_ratio.py cornell 2026` (then `dartmouth 2021`, `upenn 2021`, `utaustin 2021`) | `results/r_ratio.txt` |
| R | the same with a third argument `control` (planted effects) | `results/r_controls.txt` |
| R, superseded | `witness.py`, `witness2.py`, `witness3.py`, `witness4.py`, `witness_null.py` (additive model) | `results/r_additive_superseded.txt` |
| Dropped | `lag.py`, `lag2.py`, `kink.py` (year references), `reintro.py`, `reintro2.py` (re-explaining names), `debut.py` (first desk to name an entity), `variants.py` (wording change) | none |
| Figures | `plan/claude/checks/figures.py` | `images/*.svg` |
