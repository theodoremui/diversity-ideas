"""Secondary coverage check (06). Never edit the primary inventory or labels."""

import json
from copy import deepcopy

import pandas as pd

from src.fact_shift.runs.model_calls import digest, save_json
from src.fact_shift.labeling.reader_votes import JUDGES, decode, editorial_panel

GROUP = """Compare claims by meaning. Keep the group affected, consequence and
direction together. A charge remaining and a charge preventing attendance
are different reasons. For each ID in compare, list all IDs in against that
make the same claim and those that directly deny it. Ignore the ID itself.
Use empty lists for no matches. Return only a JSON array inside this object.
{"matches":[{"id":"...", "same":[], "opposite":[]}]}
"""


def _chunks(items, size=16):
    keys = sorted(items)
    for start in range(0, len(keys), size):
        yield {k: items[k] for k in keys[start : start + size]}


def _relations(reply, compare, against):
    """An omitted row does not establish that a claim is new."""
    items = decode(reply).get("matches")
    if not isinstance(items, list):
        return {}
    result = {}
    for uid in compare:
        rows = [r for r in items if isinstance(r, dict) and r.get("id") == uid]
        if len(rows) != 1:
            continue
        same, opposite = rows[0].get("same"), rows[0].get("opposite")
        if not (isinstance(same, list) and isinstance(opposite, list)):
            continue
        if any(not isinstance(k, str) or k not in against for k in same + opposite):
            continue
        if set(same) & set(opposite):
            continue
        result[uid] = (set(same), set(opposite))
    return result


def _pool(run, seed):
    ids = pd.read_parquet(run / "attempts.parquet", columns=["attempt_id", "event_id"])
    drafts = pd.read_parquet(run / "drafts.parquet", columns=["attempt_id", "status"])
    proposed = pd.read_parquet(run / "unlisted.parquet")
    valid = proposed.loc[proposed.valid, ["attempt_id", "definition"]].merge(
        ids, on="attempt_id", validate="many_to_one"
    )
    eligible = drafts.status.isin(["complete", "truncated"])
    valid = valid[valid.attempt_id.isin(drafts.loc[eligible, "attempt_id"])]
    # A single source can suggest an addition. Only the independent votes below merge meanings.
    return {
        event: {digest(f"{seed}/proposal/{text}")[:12]: text for text in group.definition}
        for event, group in valid.groupby("event_id")
    }


def group_claims(cases, pool, model, seed):
    """All three readers see the same pools, with no draft or condition attached."""
    original, earlier, logs = {}, {}, []
    for case in cases:
        event = case["event_id"]
        original[event] = {digest(f"{seed}/listed/{r['reason_id']}")[:12]: r for r in case["reasons"]}
        earlier[event] = {k: r["definition"] for k, r in original[event].items()}
    # Compare in small blocks so a long inventory never has to fit in one prompt.
    choices = {}
    for judge in JUDGES:
        for event, additions in sorted(pool.items()):
            previous = earlier[event].copy()
            for block in _chunks(additions):
                previous.update(block)
                for against in _chunks(previous):
                    request = {"compare": block, "against": against}
                    prompt = GROUP + json.dumps(request, ensure_ascii=False)
                    answer = model(judge, prompt, seed=seed)
                    logs.append(
                        dict(
                            event_id=event,
                            judge=judge,
                            prompt=prompt,
                            raw_response=answer["text"],
                            seconds=answer["seconds"],
                        )
                    )
                    votes = _relations(answer["text"], block, against)
                    # Store only exceptions to a valid "distinct" vote. In a large
                    # event a full table of pairs would consume most of the memory.
                    for uid in block:
                        same, opposite = votes.get(uid, (set(), set()))
                        for ref in same | opposite if uid in votes else against:
                            if ref in original[event] or ref < uid:
                                counts = choices.setdefault((event, uid, ref), [0, 0, 0])
                                counts[0] += ref in same
                                counts[1] += ref in opposite
                                counts[2] += uid not in votes

    expanded, decisions = deepcopy(cases), []
    for case in expanded:
        event = case["event_id"]
        groups = {k: r["reason_id"] for k, r in original[event].items()}
        (target,) = [r["reason_id"] for r in case["reasons"] if r["target"]]
        for uid, definition in sorted(pool.get(event, {}).items()):
            matches, distinct = set(), set()
            ambiguous, denial = False, False
            for ref, group in groups.items():
                same, opposite, missing = choices.get((event, uid, ref), (0, 0, 0))
                if same >= 2:
                    matches.add(group)
                elif len(JUDGES) - missing - same < 2:
                    ambiguous = True
                else:
                    distinct.add(group)
                if group == target:
                    if opposite >= 2:
                        denial = True
                    elif len(JUDGES) - missing - opposite < 2:
                        ambiguous = True
            # Do not force non-transitive judgments into an apparently clean cluster.
            ordinary = {r["reason_id"] for r in case["reasons"] if not r["exclude"]}
            conflict = bool(matches & distinct) or (denial and bool(matches & (ordinary | {target})))
            if ambiguous or len(matches) > 1 or conflict:
                action, group = "unresolved", None
            elif matches:
                action, group = "merged", matches.pop()
            else:
                action, group = ("denial" if denial else "added"), "new-" + uid
                case["reasons"].append(
                    dict(
                        reason_id=group, definition=definition, verified=False, target=False, exclude=denial
                    )
                )
            if group is not None:
                groups[uid] = group
            decisions.append(
                dict(event_id=event, candidate=uid, definition=definition, action=action, reason_id=group)
            )
    return expanded, logs, decisions


def expand(run, mode, model, seed):
    """Freeze before rescoring all drafts, including those with no unlisted vote."""
    cases = json.loads((run / "cases.json").read_text())
    expanded, logs, decisions = group_claims(cases, _pool(run, seed), model, seed)
    path = run / "expanded_cases.json"
    if path.exists() and json.loads(path.read_text()) != expanded:
        raise ValueError("Expanded inventory differs from the frozen file")
    pd.DataFrame(logs, columns=["event_id", "judge", "prompt", "raw_response", "seconds"]).to_parquet(
        run / "grouping_votes.parquet", index=False
    )
    pd.DataFrame(
        decisions, columns=["event_id", "candidate", "definition", "action", "reason_id"]
    ).to_parquet(run / "grouping_decisions.parquet", index=False)
    save_json(path, expanded)
    _, labels = editorial_panel(run, expanded, mode, model, seed, prefix="expanded_")
    return expanded, labels
