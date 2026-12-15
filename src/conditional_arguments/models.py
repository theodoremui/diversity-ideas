"""One stateless call per request. No heavyweight imports or credentials for replay."""

import json
import os
import re
import tempfile
import time
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

WRITERS = {
    (family, stage): "allenai/" + prefix + stage
    for family, prefix in [("Tulu", "Llama-3.1-Tulu-3-8B-"), ("Olmo", "Olmo-3-7B-Instruct-")]
    for stage in ("SFT", "DPO")
}
READERS = {
    "gemma": "google/gemma-3-27b-it",
    "qwen": "Qwen/Qwen3-32B",
    "mistral": "mistralai/Mistral-Small-3.2-24B-Instruct-2506",
}
ROLES = {
    **READERS,
    **{
        r: READERS[m]
        for r, m in {
            "extract": "qwen",
            "confirm": "mistral",
            "validator1": "gemma",
            "validator2": "qwen",
            "validator3": "mistral",
        }.items()
    },
}
ROLES["draft"] = ROLES["reasons"] = "Qwen/Qwen2.5-14B-Instruct"
# Same repository and commit for weights and tokenizer. Deliberately no floating "main".
REVISIONS = {
    ROLES["draft"]: "cf98f3b3bbb457ad9e2bb7baf9a0125b6b88caa8",
    WRITERS["Tulu", "SFT"]: "f2a0b46b0cfda21003c6141b1ff837b7e165524d",
    WRITERS["Tulu", "DPO"]: "a7beb67e33ffd01cc87ac3b46cadc1000985b8db",
    WRITERS["Olmo", "SFT"]: "e1452fc572d51966ff4aaeb25118b891eb93e549",
    WRITERS["Olmo", "DPO"]: "b33130b7de49f0c2553b5c2b3bc8409ff3e627d1",
    READERS["gemma"]: "005ad3404e59d6023443cb575daa05336842228a",
    READERS["qwen"]: "9216db5781bf21249d130ec9da846c4624c16137",
    READERS["mistral"]: "95a6d26c4bfb886c58daf9d3f7332c857cb27b43",
}
SAMPLING = dict(do_sample=True, temperature=1.0, top_p=1.0, top_k=0, max_new_tokens=512)
GREEDY = dict(do_sample=False, max_new_tokens=4096)
PRECISION = "bfloat16"
MISTRAL_TEMPLATE = "<s>[INST]{{ messages[0]['content'] }}[/INST]"


def digest(value):
    return sha256(value.encode()).hexdigest()


@lru_cache(maxsize=len(REVISIONS))
def tokenizer(name):
    from transformers import AutoTokenizer

    if name == READERS["mistral"]:
        from huggingface_hub import hf_hub_download
        from transformers import MistralCommonTokenizer

        # The pinned repository supplies a Tekken vocabulary. In offline mode,
        # AutoTokenizer can miss it and try to load a nonexistent SentencePiece file.
        path = hf_hub_download(name, "tekken.json", revision=REVISIONS[name])
        return MistralCommonTokenizer(path)
    tok = AutoTokenizer.from_pretrained(name, revision=REVISIONS[name])
    if name == READERS["gemma"] and not tok.chat_template:
        # Some Gemma releases ship the multimodal template as a processor file.
        from huggingface_hub import hf_hub_download

        path = hf_hub_download(name, "chat_template.json", revision=REVISIONS[name])
        tok.chat_template = json.loads(Path(path).read_text())["chat_template"]
    return tok


def template_for(name):
    """Describe the single-turn native wrapper for the audit record."""
    return MISTRAL_TEMPLATE if name == READERS["mistral"] else tokenizer(name).get_chat_template()


def writer_text(family, prompt):
    """Expected wrapper for the pinned single-user templates, with no system turn."""
    if family == "Tulu":
        return f"<|user|>\n{prompt}\n<|assistant|>\n"
    if family == "Olmo":
        return f"<|im_start|>user\n{prompt}<|im_end|>\n<|im_start|>assistant\n"
    raise ValueError(family)


def render(name, prompt, chat_format="native"):
    """Render a single turn. Remove only Olmo's known auto-inserted system prefix."""
    tok = tokenizer(name)
    messages = [{"role": "user", "content": prompt}]
    if name == READERS["mistral"]:
        # Only the native message encoder inserts the special instruction IDs.
        # Literal [INST] inside newspaper text must remain ordinary content.
        ids = tok.apply_chat_template(messages)
        if ids[:2] != [1, 3] or ids[-1:] != [4]:
            raise ValueError("Unexpected Mistral instruction tokens")
        return tok.decode(ids, skip_special_tokens=False), ids
    raw = tok.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True, enable_thinking=False
    )
    if name not in WRITERS.values() and prompt.strip() not in raw:
        raise ValueError("Tokenizer dropped or modified the supplied text")
    if name in WRITERS.values():
        family = next(f for (f, s), m in WRITERS.items() if name == m)
        default = (
            "<|im_start|>system\nYou are a helpful function-calling AI assistant. "
            "You do not currently have access to any functions. "
            "<functions></functions><|im_end|>\n"
        )
        if family == "Olmo":
            raw = raw.removeprefix(default)
        expected = writer_text(family, prompt)
        if chat_format == "shared":
            raw = expected
        else:
            # Native templates may differ in spacing or in an initial BOS marker.
            # Accept only the known role delimiters around the exact user turn.
            prefix, suffix = writer_text(family, "SLOT").split("SLOT")
            bos = getattr(tok, "bos_token", None)
            allowed = (
                rf"{re.escape(prefix.strip())}\s*{re.escape(prompt)}\s*{re.escape(suffix.strip())}\s*"
            )
            if (
                chat_format != "native"
                or raw.count(prompt) != 1
                or not re.fullmatch(allowed, raw.removeprefix(bos) if bos else raw)
            ):
                raise ValueError("Unexpected writer template. Review the wrapper before development.")
    return raw, tok.encode(raw, add_special_tokens=False)


def templates():
    """Inspect both stages before scheduling any responses."""
    by_name = {name: template_for(name) for name in WRITERS.values()}
    shared = [
        family
        for family in ("Tulu", "Olmo")
        if by_name[WRITERS[family, "DPO"]] != by_name[WRITERS[family, "SFT"]]
    ]
    return by_name, shared


def save_json(file, obj):
    """Publish complete JSON atomically, even for overlapping cache writes."""
    file = Path(file)
    text = json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    with tempfile.NamedTemporaryFile(dir=file.parent, suffix=".tmp", delete=False) as stream:
        temp = Path(stream.name)
        stream.write(text.encode())
    try:
        temp.replace(file)
    finally:
        temp.unlink(missing_ok=True)


def _unique_fields(pairs):
    answer = dict(pairs)
    if len(answer) != len(pairs):
        raise ValueError("Ambiguous repeated field in a model response")
    return answer


def json_object(raw):
    """Accept one full, finite JSON object. Ambiguous or damaged replies stay invalid."""
    if not isinstance(raw, str):
        return None
    # Some checkpoints put a single valid object inside a Markdown code block.
    # Never search a commentary or a broken response for a fragment to accept.
    block = re.fullmatch(r"\s*```(?:json)?\s*(.*?)\s*```\s*", raw, re.IGNORECASE | re.DOTALL)
    try:
        answer = json.loads(block[1] if block else raw, object_pairs_hook=_unique_fields)
        if isinstance(answer, dict):
            # Reject nonfinite numbers and unpaired Unicode escapes before writing logs.
            json.dumps(answer, allow_nan=False, ensure_ascii=False).encode()
            return answer
    except (ValueError, RecursionError):
        pass
    return None


def replay(saved, prompt):
    if saved is None:
        raise RuntimeError("Missing saved response. Practice never falls back to live inference.")
    text = saved() if callable(saved) else saved
    if not isinstance(text, str):
        raise TypeError("Expected saved text")
    return dict(
        text=text,
        seconds=0.0,
        input_tokens=len(prompt.split()),
        output_tokens=len(text.split()),
        stop_reason="fixture",
    )


class LocalModel:
    """Reference single-process backend. Keep weights, never conversations, between calls."""

    def __init__(self, run, mode):
        self.run, self.mode = run, mode
        self.loaded = {}
        self.started = time.perf_counter()
        self.progress = {}

    def _record_progress(self, role, response):
        """Append small, content-free snapshots of work newly done by this kernel."""
        path = os.getenv("E1_PROGRESS_FILE")
        if not path:
            return
        counts = self.progress.setdefault(
            role, dict(calls=0, input_tokens=0, output_tokens=0, seconds=0.0)
        )
        counts["calls"] += 1
        for key in ("input_tokens", "output_tokens", "seconds"):
            counts[key] += response[key]
        if counts["calls"] == 1 or counts["calls"] % 50 == 0:
            row = dict(
                role=role,
                **counts,
                timestamp=time.time(),
                pid=os.getpid(),
                wall_seconds=time.perf_counter() - self.started,
                peak_memory_bytes=response.get("peak_memory_bytes", []),
            )
            target = Path(path)
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("a") as log:
                log.write(json.dumps(row) + "\n")

    def __call__(self, role, prompt, *, seed=0, saved=None, chat_format="native", request_id=None):
        if self.mode == "practice":
            return replay(saved, prompt)
        if saved is not None or self.mode not in ("pilot", "study"):
            raise ValueError("Cannot mix saved and live responses")
        name = ROLES.get(role, role)
        request = dict(
            role=role,
            prompt=prompt,
            seed=int(seed),
            chat_format=chat_format,
            request_id=request_id,
            model=name,
            revision=REVISIONS[name],
        )
        key = digest(json.dumps(request, sort_keys=True))
        file = self.run / "calls" / key[:2] / (key + ".json")
        if file.exists():
            entry = json.loads(file.read_text())
            if not isinstance(entry, dict):
                raise ValueError(f"Invalid cache record in {file}")
            response = entry.get("response")
            if (
                entry.get("request") != request
                or not isinstance(response, dict)
                or response.get("request_id") != request_id
                or entry.get("response_hash") != digest(json.dumps(response, sort_keys=True))
            ):
                raise ValueError(f"Cached request or response changed. Check {file} before resuming.")
            return response
        if os.getenv("E1_CACHE_ONLY") == "1":
            raise ValueError(
                f"E1_CACHE_ONLY=1 needs a saved {role} response for {key}. Run this stage on a GPU."
            )
        file.parent.mkdir(parents=True, exist_ok=True)
        response = self.generate(name, prompt, int(seed), chat_format)
        if request_id is not None:
            if response.get("request_id", request_id) != request_id:
                raise ValueError("Unexpected response ID")
            response = dict(response, request_id=request_id)
        response_hash = digest(json.dumps(response, sort_keys=True))
        save_json(file, dict(request=request, response=response, response_hash=response_hash))
        self._record_progress(role, response)
        return response

    def weights(self, name):
        import torch
        from transformers import AutoModelForCausalLM, AutoModelForImageTextToText

        if name not in self.loaded:
            # Multi-resident development jobs use one H100 per model. A later
            # stage with just one device can use the same recorded upper bound.
            limit = min(int(os.getenv("E1_RESIDENT_MODELS", "1")), max(1, torch.cuda.device_count()))
            if len(self.loaded) >= limit:
                self.loaded.clear()
                import gc

                gc.collect()
                torch.cuda.empty_cache()
            loader = (
                AutoModelForImageTextToText
                if name in (READERS["gemma"], READERS["mistral"])
                else AutoModelForCausalLM
            )
            self.loaded[name] = loader.from_pretrained(
                name,
                revision=REVISIONS[name],
                dtype=torch.bfloat16,
                device_map={"": len(self.loaded)} if limit > 1 else "auto",
            ).eval()
        return self.loaded[name]

    def generate(self, name, prompt, seed, chat_format):
        import torch
        from transformers import GenerationConfig

        raw, ids = render(name, prompt, chat_format)
        model, tok = self.weights(name), tokenizer(name)
        writer = name in WRITERS.values()
        eos = model.generation_config.eos_token_id
        stops = eos if isinstance(eos, list) else [eos]
        if not stops or None in stops:
            raise ValueError("Missing EOS")
        # Construct from scratch so a repository's generation defaults cannot leak in.
        config = GenerationConfig(
            **(SAMPLING if writer else GREEDY),
            eos_token_id=eos,
            pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else stops[0],
        )
        if writer and any(getattr(config, k) != v for k, v in SAMPLING.items()):
            raise ValueError("Sampling configuration differs")
        inputs = torch.tensor([ids], device=model.device)
        torch.manual_seed(seed)
        start = time.perf_counter()
        with torch.inference_mode():
            output = model.generate(
                input_ids=inputs,
                attention_mask=torch.ones_like(inputs),
                generation_config=config,
                use_model_defaults=False,
            )
        new = output[0, len(ids) :].tolist()
        seconds = time.perf_counter() - start
        reason = "eos" if new and new[-1] in stops else "length"
        if reason == "length" and len(new) != config.max_new_tokens:
            raise RuntimeError("Unexpected early stop")
        return dict(
            text=tok.decode(new, skip_special_tokens=True, clean_up_tokenization_spaces=False),
            seconds=seconds,
            input_tokens=len(ids),
            output_tokens=len(new),
            stop_reason=reason,
            rendered=raw,
            template=template_for(name),
            decoding={**config.to_diff_dict(), **(SAMPLING if writer else GREEDY)},
            precision=str(model.dtype),
            peak_memory_bytes=[
                torch.cuda.max_memory_allocated(i) for i in range(torch.cuda.device_count())
            ],
        )
