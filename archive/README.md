# Archive

*Moved here December 26, 2026, at the author's request. Nothing was deleted or edited in the move.*

This folder holds the work that is not part of the embedding study (the ICHMS paper) or the idea-diversity study. Don't build on it, run it or update it unless the author asks. Folders keep the layout they had at the top level, so most links between archived files still work.

| Work | Where |
|---|---|
| Study Q, scored December 26 before the move (main test passed; related articles cost more) | `plan/study_optimization/`, `plan/study_q/`, `notebooks/retrieval_effects/` |
| Proposal 09, its plan, evidence, task list and freeze records | `notes/ideas/09_collapse_wild/`, `src/`, `scripts/09_collapse_wild/`, `tests/collapse_wild/` |
| Proposal 08 | `notes/ideas/08_edited_out/` |
| Other plans: crowding out, repetition detectors, answering objections, embedding agents, stance reflection | `plan/` |
| Earlier embedding proposal about website recommendations | `docs/plans/` |
| Guides for proposal 03 | `notebooks/fact_shift/` |
| Task instructions for the work above | `notes/instr/` |
| The project rules and study map as they stood before the move | `CLAUDE_2026-12-26.md`, `STUDY_MAP_2026-12-26.md` |

Proposals 01 to 07 were archived earlier, in [notes/archive](../notes/archive/README.md).

## Running archived code

The code expects its old paths, so it does not run from here, and the freeze and lock checks fail. To run it, check out a tag in a separate folder and give that folder access to `data/`:

- `v8-first-freeze-2026-12-23`: proposal 09 at its first freeze
- `study-q-rules-2026-12-v2`: Study Q's rules and code
- `study-q-followups-2026-12`: Study Q's follow-ups

Its data was not moved: `data/derived/09_collapse_wild/` and `data/derived/study_q/`. The idea-diversity checks still read saved embeddings from the first of these.
