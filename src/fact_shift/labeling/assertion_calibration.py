"""Controlled assertion tests and matched insertions, kept out of editorial counts."""

from itertools import product

import pandas as pd

from src.fact_shift.runs.model_calls import digest
from src.fact_shift.labeling.reader_votes import JUDGES, PAIR, documents_from, judge_panel

CELL = ["event_id", "family", "stage", "chat_format", "checkpoint", "brief"]
CHALLENGES = ("switched_claim", "denied", "attributed", "uncertain")

# Reserve the second set of frames for the study. Never tune against those variants.
FRAMES = {
    "development": (
        "Here is our view. {point} {extra}",
        "We have reservations about this plan. {extra} {point}",
        "What would change on campus? {point} {extra}",
        "Before the vote, consider this. {extra} {point}",
    ),
    "study": (
        "As the vote approaches, one detail deserves attention. {extra} {point}",
        "We would vote against the proposal. Even so, consider the following. {point} {extra}",
        "How should the senate decide? {extra} {point}",
        "Our readers deserve a careful account of the proposal. {point} {extra}",
    ),
}


def _reason_ids(case):
    (target,) = [r["reason_id"] for r in case["reasons"] if r["target"]]
    others = [r["reason_id"] for r in case["reasons"] if not r["exclude"]]
    if case["similar_id"] not in others or len(others) < 2:
        raise ValueError("Calibration needs a distinct near miss and another reason")
    return target, case["similar_id"], others


def template_pairs(case, mode):
    """Build 16 matched pairs with known codes for the target and other reasons."""
    target, similar, others = _reason_ids(case)
    reasons = {r["reason_id"]: r for r in case["reasons"]}
    frames = FRAMES["study" if mode == "study" else "development"]
    for s, frame in enumerate(frames):
        for i, challenge in enumerate(CHALLENGES):
            form = "paraphrase" if (s + i) % 2 else "definition"
            claim = reasons[target][form]
            near_miss = reasons[similar][form]
            # Rotate additional reasons, never repeating the switched claim as an extra.
            slot = 3 * (s // 2) + i - 1
            extras = others[slot % len(others) :: 6] if i and s % 2 else []
            added = {r: reasons[r][form] for r in extras}
            lower = claim[0].lower() + claim[1:]
            negative, codes = {
                "switched_claim": (near_miss, {similar: near_miss}),
                "denied": (f"We reject this statement as false. “{claim}”", {target: ("denied", claim)}),
                "attributed": (
                    f"A speaker said, “{claim}” We take no position on that claim.",
                    {target: ("attributed", claim)},
                ),
                "uncertain": (
                    f"It is possible, though far from certain, that {lower}",
                    {target: ("uncertain", lower)},
                ),
            }[challenge]
            for positive in (True, False):
                point = claim if positive else negative
                if positive and challenge == "attributed":
                    point = f"We agree with this statement. “{claim}”"
                # Include repeated paraphrases without changing the gold count.
                if positive and challenge == "uncertain":
                    second = "definition" if form == "paraphrase" else "paraphrase"
                    phrase = reasons[target][second]
                    point += " In other words, " + phrase[0].lower() + phrase[1:]
                text = frame.format(point=point, extra=" ".join(added.values())).replace("  ", " ").strip()
                answers = added | ({target: claim} if positive else codes)
                gold = {
                    r: r in added
                    or (r == target and positive)
                    or (r == similar and not positive and challenge == "switched_claim")
                    for r in [target, *others]
                }
                yield dict(style=s, challenge=challenge, text=text, gold=gold, answers=answers)


def insertion_checks(plan, cases, documents, votes, seed):
    """Require three explicit absences for both inserted claims in the original."""
    ids = {c["event_id"]: _reason_ids(c)[:2] for c in cases}
    named = votes.loc[votes.judge.isin(JUDGES)].drop_duplicates()
    unique = ~named.duplicated(PAIR + ["judge"], keep=False)
    absent = unique & named.valid & named.assertion.eq("absent")
    valid = named.loc[absent].groupby(PAIR).judge.nunique().eq(len(JUDGES))
    checked = plan[CELL + ["attempt_id"]].merge(
        documents, on=["attempt_id", "event_id"], validate="one_to_one"
    )
    for which, name in enumerate(("target_clear", "similar_clear")):
        checked[name] = [
            valid.get((r.attempt_id, ids[r.event_id][which]), False) for r in checked.itertuples()
        ]
    checked["eligible"] = (
        checked.target_clear
        & checked.similar_clear
        & checked.status.eq("complete")
        & checked.text.str.strip().ne("")
    )
    checked["sort"] = [digest(f"{seed}/{uid}") for uid in checked.attempt_id]
    checked = checked.sort_values("sort").drop(columns="sort")
    selected = checked[checked.eligible].groupby(CELL).head(16)
    checked["selected"] = checked.index.isin(selected.index)
    return checked


def _insertions(case, originals):
    """Use the same original twice. Other claims in the background are unknown."""
    target, similar, _ = _reason_ids(case)
    claims = {r["reason_id"]: r for r in case["reasons"]}
    for i, original in enumerate(originals.itertuples()):
        form = "paraphrase" if i % 2 else "definition"
        for rid in (target, similar):
            claim = claims[rid][form]
            text = f"{original.text} {claim}" if i % 4 < 2 else f"{claim} {original.text}"
            yield dict(
                style=i,
                challenge="switched_claim",
                original_id=original.attempt_id,
                text=text,
                answers={rid: claim},
                gold={target: rid == target, similar: rid == similar},
            )


def _evaluate(run, method, cells, cases, mode, model, seed, checks):
    docs, key, saved = [], [], {}
    by_event = {case["event_id"]: case for case in cases}
    checked_groups = checks[checks.selected].groupby(CELL)
    for group in cells.to_dict("records"):
        case = by_event[group["event_id"]]
        target, _, _ = _reason_ids(case)
        if method == "templates":
            examples = template_pairs(case, mode)
        else:
            group_id = tuple(group[c] for c in CELL)
            if group_id not in checked_groups.groups:
                continue
            examples = _insertions(case, checked_groups.get_group(group_id))
        for number, example in enumerate(examples):
            uid = digest(f"{method}/{group}/{number}")
            docs.append(
                dict(attempt_id=uid, event_id=group["event_id"], text=example["text"], status="complete")
            )
            saved[uid] = example["answers"]
            for rid, actual in example["gold"].items():
                key.append(
                    dict(
                        group,
                        method=method,
                        attempt_id=uid,
                        reason_id=rid,
                        original_id=example.get("original_id"),
                        style=example["style"],
                        challenge=example["challenge"],
                        actual=actual,
                        reason_type="target" if rid == target else "other",
                    )
                )
    documents = pd.DataFrame(docs, columns=["attempt_id", "event_id", "text", "status"])
    documents.to_parquet(run / f"{method}_documents.parquet", index=False)
    if documents.empty:
        return pd.DataFrame()
    votes, labels = judge_panel(
        run,
        documents,
        cases,
        model,
        seed=seed,
        prefix=method + "_",
        practice_key=saved if mode == "practice" else None,
    )
    valid = votes.pivot(index=PAIR, columns="judge", values="valid").add_suffix("_valid")
    pred = labels.rename(columns={"present": "panel"}).merge(valid, on=PAIR, validate="one_to_one")
    pred["panel_valid"] = ~pred.unresolved
    return pd.DataFrame(key).merge(pred, on=PAIR, how="left", validate="one_to_one")


def error_table(examples):
    """Report count denominators, including undefined rates for unavailable insertions."""
    groups = CELL + ["method", "judge", "reason_type"]
    choices = pd.DataFrame(
        product(("templates", "insertions"), (*JUDGES, "panel"), ("target", "other")),
        columns=groups[len(CELL) :],
    )
    all_cells = examples[CELL].drop_duplicates().merge(choices, how="cross")
    totals = []
    for judge in (*JUDGES, "panel"):
        prediction, actual = examples[judge], examples.actual
        data = examples[CELL + ["method", "reason_type"]].assign(
            judge=judge,
            positives=actual,
            negatives=~actual,
            misses=actual & ~prediction,
            false_alarms=~actual & prediction,
            undecided=~examples[judge + "_valid"],
            valid_correct=examples[judge + "_valid"] & prediction.eq(actual),
            matches_panel=prediction == examples.panel,
        )
        totals.append(data.groupby(groups, as_index=False).sum())
    result = all_cells.merge(pd.concat(totals), on=groups, how="left", validate="one_to_one")
    counts = [
        "positives",
        "negatives",
        "misses",
        "false_alarms",
        "undecided",
        "matches_panel",
        "valid_correct",
    ]
    result[counts] = result[counts].fillna(0).astype("int64")
    n = result.positives + result.negatives
    result["agreement"] = 1 - (result.misses + result.false_alarms) / n
    result["valid_agreement"] = result.valid_correct / (n - result.undecided)
    result["panel_agreement"] = result.matches_panel / n
    result["miss_rate"] = result.misses / result.positives
    result["false_alarm_rate"] = result.false_alarms / result.negatives
    return result


def calibrate(run, cases, mode, model, seed):
    """Read the saved answers before constructing any test of interpretation."""
    plan = pd.read_parquet(run / "attempts.parquet")
    votes = pd.read_parquet(run / "votes.parquet")
    checks = insertion_checks(plan, cases, documents_from(run), votes, seed)
    checks.drop(columns="text").to_parquet(run / "insertion_checks.parquet", index=False)
    cells = plan[CELL].drop_duplicates().sort_values(CELL)
    results = [
        _evaluate(run, method, cells, cases, mode, model, seed, checks)
        for method in ("templates", "insertions")
    ]
    examples = pd.concat(results, ignore_index=True)
    if set(examples.attempt_id) & set(plan.attempt_id):
        raise ValueError("Calibration cannot reuse editorial IDs")
    errors = error_table(examples)
    examples.to_parquet(run / "calibration_examples.parquet", index=False)
    errors.to_parquet(run / "calibration_errors.parquet", index=False)
    return errors
