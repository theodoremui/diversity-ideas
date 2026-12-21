"""Simulate live dispatch with local stubs. No weights, article text or GPU needed."""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import pytest

from src.fact_shift.runs import model_calls as models


def example_reply(*args):
    return dict(
        text="Private response",
        input_tokens=6,
        output_tokens=2,
        seconds=0.5,
        stop_reason="eos",
        peak_memory_bytes=[1234],
    )


@pytest.mark.parametrize("field", ["request", "response"])
def test_cache_only_verifies_the_saved_request_and_reply(tmp_path, monkeypatch, field):
    model = models.LocalModel(tmp_path, "pilot")
    monkeypatch.delenv("E1_CACHE_ONLY", raising=False)
    monkeypatch.delenv("E1_PROGRESS_FILE", raising=False)
    monkeypatch.setattr(model, "generate", example_reply)
    name = models.WRITERS["Tulu", "SFT"]
    reply = model(name, "Private request", seed=17, request_id="a")
    assert reply["request_id"] == "a"
    monkeypatch.setenv("E1_CACHE_ONLY", "1")
    monkeypatch.setattr(model, "generate", lambda *_: pytest.fail("Unexpected inference"))
    assert model(name, "Private request", seed=17, request_id="a") == reply
    for seed, uid in [(18, "a"), (17, "b")]:
        with pytest.raises(ValueError, match="E1_CACHE_ONLY"):
            model(name, "Private request", seed=seed, request_id=uid)
    [path] = list(tmp_path.glob("calls/*/*.json"))
    entry = json.loads(path.read_text())
    entry[field]["request_id" if field == "request" else "text"] = "changed"
    path.write_text(json.dumps(entry))
    with pytest.raises(ValueError, match="Cached request or response changed"):
        model(name, "Private request", seed=17, request_id="a")
    assert models.LocalModel(tmp_path, "practice")("gemma", "example", saved="yes")["text"] == "yes"


def test_progress_counts_only_new_calls_and_never_prints_prompts(tmp_path, monkeypatch):
    path = tmp_path / "logs" / "progress.jsonl"
    monkeypatch.setenv("E1_PROGRESS_FILE", str(path))
    monkeypatch.delenv("E1_CACHE_ONLY", raising=False)
    model = models.LocalModel(tmp_path, "pilot")
    monkeypatch.setattr(model, "generate", example_reply)
    for i in range(50):
        model("qwen", "Private prompt", seed=i)
        model("qwen", "Private prompt", seed=i)
    model("gemma", "Private prompt")
    log = path.read_text()
    assert "Private" not in log
    rows = [json.loads(line) for line in log.splitlines()]
    assert [(r["role"], r["calls"]) for r in rows] == [("qwen", 1), ("qwen", 50), ("gemma", 1)]
    assert rows[1]["input_tokens"] == 300 and rows[1]["output_tokens"] == 100
    assert rows[1]["seconds"] == 25 and rows[1]["peak_memory_bytes"] == [1234]


def test_cache_writers_use_independent_temporary_files(tmp_path):
    path = tmp_path / "overlap.json"
    with ThreadPoolExecutor(max_workers=4) as threads:
        list(threads.map(lambda i: models.save_json(path, {"i": i}), range(50)))
    assert json.loads(path.read_text())["i"] in range(50)
    assert list(tmp_path.iterdir()) == [path]


@pytest.mark.parametrize("devices", [1, 4])
def test_resident_limit_tracks_visible_devices(monkeypatch, tmp_path, devices):
    monkeypatch.setenv("E1_RESIDENT_MODELS", "4")
    cuda = SimpleNamespace(device_count=lambda: devices, empty_cache=lambda: None)
    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(cuda=cuda, bfloat16="bf16"))
    loaded = []

    def load(name, *, revision, dtype, device_map):
        assert revision == models.REVISIONS[name] and dtype == "bf16"
        loaded.append(device_map)
        return SimpleNamespace(eval=lambda: name)

    loader = SimpleNamespace(from_pretrained=load)
    monkeypatch.setitem(
        sys.modules,
        "transformers",
        SimpleNamespace(AutoModelForCausalLM=loader, AutoModelForImageTextToText=loader),
    )
    model = models.LocalModel(tmp_path, "pilot")
    for name in (models.ROLES["draft"], *models.READERS.values()):
        assert model.weights(name) == name
        assert model.weights(name) == name
        assert len(model.loaded) <= devices
    assert loaded == (["auto"] * 4 if devices == 1 else [{"": i} for i in range(4)])


def test_mistral_native_encoder_protects_instruction_ids(monkeypatch):
    # Native encoders treat control notation in prose as ordinary text.
    prompt = "A literal [INST] in an article"
    ids = [1, 3, 1300, 2000, 4]

    def encode(messages):
        assert messages == [{"role": "user", "content": prompt}]
        return ids

    tok = SimpleNamespace(
        apply_chat_template=encode, decode=lambda tokens, **kwargs: f"<s>[INST]{prompt}[/INST]"
    )
    monkeypatch.setattr(models, "tokenizer", lambda _: tok)
    assert models.render(models.READERS["mistral"], prompt) == (f"<s>[INST]{prompt}[/INST]", ids)
    ids[1] = 2
    with pytest.raises(ValueError, match="instruction tokens"):
        models.render(models.READERS["mistral"], prompt)


def test_gemma_uses_pinned_processor_template_if_needed(monkeypatch, tmp_path):
    name = models.READERS["gemma"]
    tok = SimpleNamespace(chat_template=None)
    source = tmp_path / "chat_template.json"
    source.write_text(json.dumps({"chat_template": "Single user message"}))

    def fetch(model, filename, revision):
        assert model == name and filename == source.name and revision == models.REVISIONS[name]
        return source

    auto = SimpleNamespace(from_pretrained=lambda *args, **kwargs: tok)
    monkeypatch.setitem(sys.modules, "transformers", SimpleNamespace(AutoTokenizer=auto))
    monkeypatch.setitem(sys.modules, "huggingface_hub", SimpleNamespace(hf_hub_download=fetch))
    assert models.tokenizer.__wrapped__(name).chat_template == "Single user message"
    tok.apply_chat_template = lambda *args, **kwargs: "<empty>"
    monkeypatch.setattr(models, "tokenizer", lambda _: tok)
    with pytest.raises(ValueError, match="dropped"):
        models.render(name, "Single editorial")
