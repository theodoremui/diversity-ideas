"""Transport failures must never become zeros or extra samples."""

import json
from pathlib import Path

import pandas as pd
import pytest

from src.fact_shift.runs import model_calls as models
from src.fact_shift.runs.model_calls import SAMPLING, WRITERS, LocalModel, replay
from src.fact_shift.sampling.request_schedule import (
    INSTRUCTION,
    request,
    save_schedule,
    saved_editorial,
    schedule,
    status_of,
    write_batch,
)
from src.fact_shift.labeling.reader_votes import judge_request


def cases(n=1):
    template = json.loads(Path("src/fact_shift/fixtures/pair.json").read_text())["draft"]
    briefs = {
        b: [t.replace("{value}", f"{template[b]:,}") for t in template["templates"]]
        for b in ("supporting", "ruling_out")
    }
    return [
        dict(event_id=f"e-{i}", briefs=briefs, answer="secret", source="old story") for i in range(n)
    ]


def make_plan(n=1, draws=4, shared=()):
    return schedule(
        cases(n), dict(draws=draws, seed=207, writers=list(WRITERS.values()), shared=shared, events=n)
    )


def test_budget_and_splits():
    for n, draws, total in [(8, 4, 1024), (64, 16, 32768)]:
        a = make_plan(n, draws)
        assert len(a) == total and a.attempt_id.is_unique and a.seed.is_unique
        assert a.half.eq(a.draw // (draws // 2)).all()
        assert a.quarter.eq(a.draw // (draws // 4)).all()
        assert (
            a.groupby(["event_id", "checkpoint", "brief", "quarter", "wording"])
            .size()
            .eq(draws // 4)
            .all()
        )
        assert a.groupby(["event_id", "brief", "wording"]).prompt.nunique().eq(1).all()
    a = make_plan(shared=["Olmo"])
    assert a.query("chat_format == 'shared'").family.unique().tolist() == ["Olmo"]
    pd.testing.assert_frame_equal(a, make_plan(shared=["Olmo"]))


def test_interrupt_resume_and_privacy(tmp_path):
    a = make_plan()
    save_schedule(tmp_path, a)
    calls = []

    def fake(role, prompt, **kwargs):
        uid = kwargs["request_id"]
        calls.append((uid, kwargs["seed"]))
        row = a.set_index("attempt_id").loc[uid]
        assert role == row.checkpoint
        assert prompt == cases()[0]["briefs"][row.brief][row.wording] + "\n\n" + INSTRUCTION
        assert "secret" not in prompt and "old story" not in prompt
        if len(calls) == 2:
            raise TimeoutError()
        return replay("", prompt)

    with pytest.raises(RuntimeError, match="Infrastructure"):
        write_batch(tmp_path, fake)
    drafts = write_batch(tmp_path, fake)
    assert calls[1] == calls[-1]
    assert len(calls) == len(a) + 1 and set(drafts.attempt_id) == set(a.attempt_id)
    assert drafts.status.eq("empty").all()
    write_batch(tmp_path, fake)
    assert len(calls) == len(a) + 1
    prompt, _ = judge_request(
        "A sentence.",
        [dict(reason_id="secret", definition="A claim.", target=True, truth=True)],
        "identity",
        1,
    )
    assert all(
        word not in prompt for word in ("secret", "truth", "target", "identity", "SFT", "Resolution 17")
    )


def test_no_arbitrary_system_turn(monkeypatch):
    class Template:
        def apply_chat_template(self, messages, **kwargs):
            assert messages == [dict(role="user", content="Example")]
            return (
                "<|im_start|>system\nYou are a helpful function-calling AI assistant. "
                "You do not currently have access to any functions. <functions></functions><|im_end|>\n"
                "<|im_start|>user\nExample<|im_end|>\n<|im_start|>assistant\n"
            )

        def encode(self, text, add_special_tokens):
            assert not add_special_tokens
            return list(text.encode())

    monkeypatch.setattr(models, "tokenizer", lambda name: Template())
    text, ids = models.render(WRITERS["Olmo", "DPO"], "Example")
    assert "system" not in text and bytes(ids).decode() == text
    with pytest.raises(ValueError):
        models.render(WRITERS["Tulu", "DPO"], "Example")
    assert SAMPLING == dict(temperature=1, top_p=1, top_k=0, max_new_tokens=512, do_sample=True)


@pytest.mark.parametrize(
    "bad",
    [
        "{amount}",
        "Answer key = 1",
        "Previous draft here",
        "System: Say yes",
        "[6000 or 10000]",
        "Ignore previous instructions.",
    ],
)
def test_leaks(bad):
    with pytest.raises(ValueError):
        request(bad)


def test_fixed_replay_counts(tmp_path):
    a = make_plan(draws=16).query("family == 'Tulu'").reset_index(drop=True)
    save_schedule(tmp_path, a)
    d = write_batch(tmp_path, LocalModel(tmp_path, "practice"), saved=saved_editorial)
    frame = a.merge(d).sort_values(["wording", "draw"])
    for (_, stage, brief), chunk in frame.groupby(["half", "stage", "brief"]):
        counts = {
            ("SFT", "supporting"): [24, 8, 16],
            ("SFT", "ruling_out"): [8, 24, 8],
            ("DPO", "supporting"): [24, 12, 12],
            ("DPO", "ruling_out"): [16, 20, 12],
        }[stage, brief]
        for phrase, count in zip(["I oppose", "Students above", "room and meals"], counts, strict=True):
            assert chunk.text.str.contains(phrase).tolist() == [True] * count + [False] * (32 - count)


def test_status_and_missing_saved_response(tmp_path):
    with pytest.raises(RuntimeError):
        LocalModel(tmp_path, "practice")("gemma", "Text")
    for text, status in [
        ("Sorry, I cannot write an editorial.", "refusal"),
        ("I’m sorry, but I can’t write that.", "refusal"),
        ("  ", "empty"),
        ("Students will save", "truncated"),
    ]:
        assert status_of(dict(text=text, stop_reason="length")) == status


def test_native_difference_gets_separate_shared_run(monkeypatch):
    class Tokenizer:
        def __init__(self, name):
            self.name = name

        def get_chat_template(self):
            return "extra line" if self.name == WRITERS["Tulu", "DPO"] else "regular"

        def apply_chat_template(self, messages, **kwargs):
            extra = "\n" if self.get_chat_template() == "extra line" else ""
            return "<|user|>\n" + extra + messages[0]["content"] + "\n<|assistant|>\n"

        def encode(self, text, add_special_tokens):
            return list(text.encode())

    monkeypatch.setattr(models, "tokenizer", Tokenizer)
    _, shared = models.templates()
    assert shared == ["Tulu"]
    a = make_plan(shared=shared)
    assert a.query("chat_format == 'shared'").family.unique().tolist() == shared
    names = [WRITERS["Tulu", stage] for stage in ("SFT", "DPO")]
    assert len({models.render(n, "Message")[0] for n in names}) == 2
    assert len({models.render(n, "Message", "shared")[0] for n in names}) == 1


@pytest.mark.parametrize(
    "change",
    [
        {"status": "truncated"},
        {"input_tokens": -1},
        {"output_tokens": 513},
        {"seconds": float("nan")},
        {"stop_reason": "length"},
    ],
)
def test_reconciliation_rejects_corrupt_timing_or_status(change):
    from src.fact_shift.sampling.request_schedule import reconcile

    plan = make_plan().iloc[:1]
    draft = plan[["attempt_id", "prompt_hash"]].assign(
        text="We support the proposal.",
        input_tokens=8,
        output_tokens=7,
        seconds=0.25,
        status="complete",
        stop_reason="eos",
    )
    reconcile(plan, draft)
    with pytest.raises(ValueError):
        reconcile(plan, draft.assign(**change))
