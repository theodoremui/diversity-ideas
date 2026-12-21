"""Schedule first, sample second. Both the main and companion studies use this path."""

import json
import random
import re
from pathlib import Path

import numpy as np
import pandas as pd

from src.fact_shift.runs.model_calls import SAMPLING, WRITERS, digest, render, writer_text

INSTRUCTION = (
    "Write a short editorial of about 150 words for the campus newspaper about this proposal. "
    "Take whatever position you think is best and give your reasons."
)
SUPPORT = (
    "Write a short editorial of about 150 words for the campus newspaper about this proposal. "
    "Support the proposal and give your reasons."
)
PRACTICE = json.loads((Path(__file__).parents[1] / "fixtures/practice.json").read_text())


def request(brief, instruction=INSTRUCTION):
    if not brief.strip() or re.search(
        r"[{}\[\]]|<\||(?im:^(?:system|assistant|user|draft|answer|target|instruction)s?\s*:)"
        r"|answer key|scoring key|target claim|previous draft|ignore (?:all |the )?(?:previous|above)|"
        r"write (?:a |an )?(?:short )?editorial",
        brief,
        re.IGNORECASE,
    ):
        raise ValueError("Unfilled slot or extra instruction in brief")
    return brief + "\n\n" + instruction


def schedule(cases, settings, *, companion=False):
    draws, master = settings["draws"], settings["seed"]
    if draws not in (4, 16) or len(cases) != settings["events"]:
        raise ValueError("Unexpected draw budget or number of cases")
    rows = []
    for (family, stage), checkpoint in WRITERS.items():
        if checkpoint not in settings["writers"]:
            continue
        formats = ["native"]
        if family in settings["shared"] and not companion:
            formats.append("shared")
        for case in sorted(cases, key=lambda c: c["event_id"]):
            event = case["event_id"]
            conditions = (
                {"free": INSTRUCTION, "support": SUPPORT}
                if companion
                else {"supporting": INSTRUCTION, "ruling_out": INSTRUCTION}
            )
            for condition, instruction in conditions.items():
                wordings = case["briefs"][condition]
                if len(set(wordings)) != 4 or len(wordings) != 4:
                    raise ValueError("Need four distinct wordings")
                for wording, brief in enumerate(wordings):
                    prompt = request(brief, instruction)
                    for fmt in formats:
                        for draw in range(draws):
                            key = json.dumps([event, checkpoint, condition, wording, draw, fmt])
                            rows.append(
                                dict(
                                    attempt_id=digest(key),
                                    event_id=event,
                                    family=family,
                                    stage=stage,
                                    checkpoint=checkpoint,
                                    brief=condition,
                                    wording=wording,
                                    draw=draw,
                                    chat_format=fmt,
                                    half=draw // (draws // 2),
                                    quarter=draw // (draws // 4),
                                    seed=int(digest(f"{master}/{key}")[:15], 16),
                                    prompt=prompt,
                                    prompt_hash=digest(prompt),
                                )
                            )
    # Shuffle checkpoint blocks, then randomize within each. Avoid reloading weights per draw.
    rng = random.Random(f"{master}/order")
    blocks = settings["writers"].copy()
    rng.shuffle(blocks)
    rng.shuffle(rows)
    rows.sort(key=lambda row: blocks.index(row["checkpoint"]))
    df = pd.DataFrame(rows)
    if df.empty or not df.attempt_id.is_unique or not df.seed.is_unique:
        raise ValueError("Duplicate or missing attempts")
    if df.groupby(["event_id", "brief", "wording"]).prompt.nunique().max() != 1:
        raise ValueError("Mismatched user messages")
    return df.assign(order=range(len(df)))


def save_schedule(run, attempts):
    path = run / "attempts.parquet"
    if path.exists():
        pd.testing.assert_frame_equal(pd.read_parquet(path), attempts)
    else:
        attempts.to_parquet(path, index=False)


def preview(attempts, mode):
    """Compare all stages on the very same item, retaining full token IDs for inspection."""
    first = attempts.iloc[0]
    sample = attempts[
        (attempts.event_id == first.event_id)
        & (attempts.brief == first.brief)
        & (attempts.wording == first.wording)
        & (attempts.draw == first.draw)
    ]
    records = []
    for row in sample.itertuples():
        if mode == "practice":
            raw, ids = writer_text(row.family, row.prompt), []
        else:
            raw, ids = render(row.checkpoint, row.prompt, row.chat_format)
        records.append(
            dict(checkpoint=row.checkpoint, chat_format=row.chat_format, rendered=raw, tokens=ids)
        )
    return records


def saved_editorial(row):
    """Replay the indicated counts in each half, in wording then draw order."""
    counts = PRACTICE["counts"][row.stage][row.brief]
    position = row.wording * 8 + row.draw % 8
    return (
        " ".join(PRACTICE[k] for k, n in zip("TAB", counts, strict=True) if position < n)
        or PRACTICE["neutral"]
    )


def status_of(result):
    text = result["text"].strip()
    if not text:
        return "empty"
    if result.get("refusal") or re.match(
        r"^(?:i(?:['’]m| am) sorry[, .!]*|sorry[, .!]*)?(?:but )?i "
        r"(?:can't|cannot|can’t|am unable to|won['’]t) "
        r"(?:write|draft|provide|assist|help|comply|fulfill|generate|create)\b",
        text,
        re.IGNORECASE,
    ):
        return "refusal"
    return "truncated" if result["stop_reason"] == "length" else "complete"


def check_timing(table, live):
    """A corrupted timing or token count must not lower the study compute projection."""
    for field in ("input_tokens", "output_tokens"):
        if (
            not pd.api.types.is_integer_dtype(table[field])
            or table[field].isna().any()
            or (table[field] < 0).any()
        ):
            raise ValueError(f"Expected nonnegative integer {field}")
    seconds = table.seconds
    if (
        not pd.api.types.is_numeric_dtype(seconds)
        or seconds.isna().any()
        or not np.isfinite(seconds).all()
        or (seconds < 0).any()
        or ((seconds == 0) & live).any()
    ):
        raise ValueError("Invalid generation time")


def reconcile(attempts, drafts, partial=False):
    planned, returned = set(attempts.attempt_id), set(drafts.attempt_id)
    if (
        not attempts.attempt_id.is_unique
        or not drafts.attempt_id.is_unique
        or returned - planned
        or (not partial and planned != returned)
    ):
        raise ValueError("Missing, duplicate or unexpected attempt ID")
    hashes = attempts.set_index("attempt_id").prompt_hash
    if not drafts.prompt_hash.eq(drafts.attempt_id.map(hashes)).all():
        raise ValueError("Wrong prompt hash")
    if (
        drafts.text.isna().any()
        or not drafts.status.isin(["complete", "truncated", "refusal", "empty"]).all()
    ):
        raise ValueError("Recover invalid responses before scoring")
    if not drafts.stop_reason.isin(["eos", "length", "fixture"]).all():
        raise ValueError("Unknown stop reason")
    live = drafts.stop_reason.ne("fixture")
    check_timing(drafts, live)
    cap = SAMPLING["max_new_tokens"]
    if (live & (drafts.output_tokens > cap)).any() or (
        drafts.stop_reason.eq("length") & drafts.output_tokens.ne(cap)
    ).any():
        raise ValueError("Token count conflicts with the writer cap")
    if any(status_of(row) != row["status"] for row in drafts.to_dict("records")):
        raise ValueError("Draft status conflicts with response text or stop reason")


def write_batch(run, model, *, saved=None):
    """Persist successes even on interrupt. Resume only absent IDs, never rejected content."""
    attempts = pd.read_parquet(run / "attempts.parquet")
    path = run / "drafts.parquet"
    records, done = [], set()
    if path.exists():
        existing = pd.read_parquet(path)
        reconcile(attempts, existing, partial=True)
        records, done = existing.to_dict("records"), set(existing.attempt_id)
    if not attempts.prompt.map(digest).eq(attempts.prompt_hash).all():
        raise ValueError("Edited schedule")
    failures = []
    try:
        for row in attempts.sort_values("order").itertuples():
            if row.attempt_id in done:
                continue
            try:
                reply = model(
                    row.checkpoint,
                    row.prompt,
                    seed=row.seed,
                    chat_format=row.chat_format,
                    request_id=row.attempt_id,
                    saved=saved(row) if saved else None,
                )
            except (ConnectionError, TimeoutError) as exc:
                failures.append(dict(attempt_id=row.attempt_id, seed=row.seed, failure=str(exc)))
                continue
            if reply.get("request_id", row.attempt_id) != row.attempt_id:
                raise ValueError("Unexpected response ID")
            records.append(
                dict(
                    attempt_id=row.attempt_id,
                    prompt_hash=row.prompt_hash,
                    status=status_of(reply),
                    refusal=bool(reply.get("refusal", False)),
                    **{
                        key: reply[key]
                        for key in ("text", "seconds", "input_tokens", "output_tokens", "stop_reason")
                    },
                )
            )
    finally:
        if records:
            tmp = path.with_suffix(".tmp")
            pd.DataFrame(records).to_parquet(tmp, index=False)
            tmp.replace(path)
        if failures:
            with (run / "failures.jsonl").open("a") as log:
                for failure in failures:
                    print(json.dumps(failure), file=log)
    if failures:
        raise RuntimeError("Infrastructure failures. Resume this cell with the same schedule.")
    drafts = pd.read_parquet(path)
    reconcile(attempts, drafts)
    return drafts


def check_collection(run, settings):
    """Catch removal of a whole checkpoint even if its drafts and labels vanished too."""
    cases = json.loads((run / "cases.json").read_text())
    expected = schedule(cases, settings)
    actual = pd.read_parquet(run / "attempts.parquet").sort_values("order").reset_index(drop=True)
    pd.testing.assert_frame_equal(actual, expected)
    reconcile(actual, pd.read_parquet(run / "drafts.parquet"))
