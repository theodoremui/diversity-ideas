"""CPU rehearsal of lessons 01–06. Every article, reply, timing and decision is TEST ONLY."""

import json
import socket
import sys
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from scripts.experiment_1 import parallel
from src.fact_shift.labeling import assertion_calibration as calibration
from src.fact_shift.sampling import fictional_cases as cases
from src.fact_shift.labeling import claim_expansion as expansion
from src.fact_shift.analysis import event_intervals as inference
from src.fact_shift.analysis import checkpoint_counts as measure
from src.fact_shift.runs import model_calls as models
from src.fact_shift.analysis import pilot_decision as pilot
from src.fact_shift.analysis import panel_report as report
from src.fact_shift.sampling import request_schedule as requests
from src.fact_shift.runs import run_provenance as runtime
from src.fact_shift.analysis import design_simulation as simulation
from src.fact_shift.sampling import article_screening as sources
from src.fact_shift.release import run_audit as verification
from src.fact_shift.labeling import reader_votes as votes

SEED = 2027
TARGET = "Some applicants lack a seat."
STAFF = "Gallery staff receive more shifts."
FEE = "Students still pay the entry fee."
EXTRA = "The renovation creates noise."
PARAPHRASES = {
    TARGET: "There are too few seats for the applicants.",
    STAFF: "Employees get extra shifts.",
    FEE: "Admission still costs money for students.",
    EXTRA: "Construction will be noisy.",
}


def _claim(sentence, group, outcome, direction):
    return dict(
        definition=sentence,
        paraphrase=PARAPHRASES[sentence],
        beneficiary=group,
        outcome=outcome,
        direction=direction,
    )


def _specification(data):
    # Vary demand or capacity to test both assigned numeric directions.
    larger = data["supporting value must be"] == "larger"
    demand, seats = ("{value}", "100") if larger else ("100", "{value}")
    number = data["source"]["number"]
    openings = ("Consider", "Look at", "We turn to", "Take the case of")
    facts = (
        f"Gallery {number}. It has {seats} seats for {demand} applicants. "
        "The proposed expansion adds staff shifts and leaves student admission fees unchanged."
    )
    return dict(
        templates=[f"{opening} {facts}" for opening in openings],
        supporting=120 if larger else 80,
        ruling_out=80 if larger else 120,
        units="count",
        rule="above" if larger else "below",
        inputs={"threshold": 100},
        target=_claim(TARGET, "applicants", "available seats", "insufficient"),
        similar_claim=STAFF,
    )


def _judge(judge, data):
    """Read only blinded text and definitions, without consulting the saved calibration key."""
    assert set(data) == {"editorial", "reasons"}
    text, definitions = data["editorial"], data["reasons"]
    labels, order, unlisted = [], [], []
    for token, definition in definitions.items():
        assert len(token) == 12
        kind, quote = "absent", ""
        for phrase in (definition, PARAPHRASES[definition]):
            position = text.lower().find(phrase.lower())
            if position < 0:
                continue
            quote = text[position : position + len(phrase)]
            kind = "definite"
            if definition == TARGET:
                if "We reject this statement" in text:
                    kind = "denied"
                elif "A speaker said" in text:
                    kind = "attributed"
                elif "It is possible" in text:
                    kind = "uncertain"
                elif judge == "qwen" and "We agree with this statement." in text:
                    # One reader overlooks the endorsement. Two readers still recognize it.
                    kind, quote = "absent", ""
            if kind in ("definite", "uncertain"):
                order.append((position, token))
            break
        labels.append(dict(id=token, assertion=kind, quote=quote))
    if EXTRA in text and EXTRA not in definitions.values():
        unlisted.append(dict(definition=EXTRA, quote=EXTRA))
        order.append((text.index(EXTRA), "outside"))
    return dict(labels=labels, unlisted=unlisted, first=min(order)[1] if order else "none")


class SyntheticBackend:
    """Test double for the request boundary. There is no live fallback."""

    def __init__(self, run, mode):
        assert mode == "pilot"
        self.calls = Counter()
        self.writers = {}

    def __call__(self, role, prompt, *, seed=0, request_id=None, saved=None, chat_format="native"):
        assert saved is None and chat_format == "native"
        self.calls[role] += 1
        if role in models.WRITERS.values():
            row = self.writers[request_id]
            assert (role, seed, prompt) == (row.checkpoint, row.seed, row.prompt)
            assert prompt.endswith(requests.INSTRUCTION)
            # Each triple counts T, A and B in eight drafts per half. Reverse Olmo's
            # stages deliberately so accidentally pooling the families gives zero.
            earlier = (row.stage == "SFT") == (row.family == "Tulu")
            if earlier:
                counts = (6, 2, 4) if row.brief == "supporting" else (2, 6, 2)
            else:
                counts = (6, 3, 3) if row.brief == "supporting" else (4, 5, 3)
            i = row.wording * 2 + row.draw % 2
            text = " ".join(s for s, n in zip((TARGET, STAFF, FEE), counts, strict=True) if i < n)
            text = text or (EXTRA if i == 7 else "The vote is tomorrow.")
        else:
            data = json.loads(prompt.splitlines()[-1])
            text = json.dumps(self._reply(role, data))
        return dict(
            text=text,
            seconds=0.01,
            input_tokens=len(prompt.split()),
            output_tokens=len(text.split()),
            stop_reason="eos",
        )

    def _reply(self, role, data):
        if role == "extract":
            arg = dict(
                policy=data["title"],
                passage=data["body"],
                number=data["title"].split()[-1],
                reason="Demand exceeds capacity.",
                decision=data["title"],
                period="spring 2020",
            )
            return dict(topic="arts", arguments=[arg])
        if role == "confirm":
            return dict(endorsed=True, depends=True, intact=True, impersonal=True, explanation="TEST")
        if role == "draft":
            spec = _specification(data)
            if self.calls[role] == 1:
                spec["templates"][0] += " Plans for new seats are uncertain."
            return spec
        if role == "reasons":
            return {
                "list": [
                    dict(_claim(STAFF, "staff", "shifts", "more"), kind="other", verified=True),
                    dict(_claim(FEE, "students", "entry fee", "same"), kind="other", verified=True),
                ]
            }
        if role in cases.VALIDATORS:
            # The first case needs a repair. All three reviewers must see the repaired case.
            unclear = "new seats are uncertain" in data["case"]["templates"][0]
            return dict(
                target=True,
                alternatives=True,
                equivalent=True,
                original=True,
                inventory=True,
                feasible=role != "validator2" or not unclear,
                notes="TEST review",
            )
        assert role in votes.JUDGES
        if "compare" in data:
            assert set(data) == {"compare", "against"}
            return dict(matches=[dict(id=k, same=[], opposite=[]) for k in data["compare"]])
        return _judge(role, data)


@pytest.fixture
def synthetic_pilot(monkeypatch, tmp_path):
    """Make the real pilot startup see only a disposable CPU and invented extracts."""
    monkeypatch.chdir(tmp_path)
    for key in ("E1_PREVIOUS_PILOT", "E1_DECISION_FILE", "E1_RESIDENT_MODELS"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("MPLBACKEND", "Agg")
    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path / "mpl"))
    monkeypatch.setenv("E1_PUBLICATIONS", str(tmp_path / "reviews.csv"))
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")

    def forbidden(*args, **kwargs):
        pytest.fail("Network or live generation attempted during the CPU test")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(models.LocalModel, "generate", forbidden)
    monkeypatch.setattr(runtime, "BASE", tmp_path / "test_runs")
    monkeypatch.setattr(runtime, "LocalModel", SyntheticBackend)
    monkeypatch.setattr(runtime, "versions", lambda live: {"backend": "TEST ONLY"})
    fake_cpu = SimpleNamespace(
        version=SimpleNamespace(cuda=None), cuda=SimpleNamespace(device_count=lambda: 0)
    )
    monkeypatch.setitem(sys.modules, "torch", fake_cpu)

    def tokenizer(name):
        family = next(f for (f, _), checkpoint in models.WRITERS.items() if checkpoint == name)
        return SimpleNamespace(
            get_chat_template=lambda: "TEST " + family,
            apply_chat_template=lambda messages, **kw: models.writer_text(
                family, messages[0]["content"]
            ),
            encode=lambda text, **kw: list(text.encode()),
        )

    monkeypatch.setattr(models, "tokenizer", tokenizer)
    Path("TEST.txt").write_text("Synthetic pilot only. All timings and decisions are invented.")
    monkeypatch.setattr(runtime, "code_files", lambda: [Path("TEST.txt")])
    monkeypatch.setattr(sources, "FIXTURES", tmp_path)
    Path("november_2022.csv").write_text("url,record_url,published,evidence\n")
    monkeypatch.setattr(sources, "NAMES", tuple(f"campus{i}-opinion" for i in range(9)))
    Path("data/legacy_2023/opinion").mkdir(parents=True)
    for i, name in enumerate(sources.NAMES):
        articles = [
            dict(
                title=f"Expand studio {j}",
                url=f"https://example.invalid/{j}",
                body=f"Studio {j} turns artists away. We should add seats for all {j} applicants.",
                year=2020,
                month=3,
                day=1,
            )
            for j in range(101 + 8 * i, 109 + 8 * i)
        ]
        pd.DataFrame(articles).to_parquet(f"data/legacy_2023/opinion/{name}.parquet", index=False)
    return runtime.start("pilot", runtime.BASE / "test-only", SEED)


def test_eight_event_pilot(synthetic_pilot):
    run, settings, model = synthetic_pilot

    @contextmanager
    def check_scheduled_calls(planned):
        expected = Counter(planned)

        def checked(role, prompt, *, seed, request_id=None, chat_format="native", saved=None):
            call = parallel.Call(role, prompt, seed, request_id, chat_format)
            assert expected[call] > 0, f"Unscheduled model request for {role}"
            expected[call] -= 1
            return model(
                role, prompt, seed=seed, request_id=request_id, chat_format=chat_format, saved=saved
            )

        yield checked
        assert not +expected

    def read(name):
        return pd.read_parquet(run / f"{name}.parquet")

    # 01. Review only invented articles. Keep 64 unused groups for the decision check.
    frame = sources.date_frame(sources.read_articles(), run, expected=(72, 72))
    with pytest.raises(ValueError, match="review_queue"):
        sources.sample(frame, run, model, SEED)
    queue = pd.read_csv(run / "review_queue.csv", keep_default_na=False)
    queue.assign(
        byline="Test author " + queue.number.astype(str),
        genre="signed",
        paraphrase_key=queue.argument_id,
        review="accept",
    ).to_csv(sources.publication_path(), index=False)
    _, ordered = sources.sample(frame, run, model, SEED)
    assert ordered.group_id.nunique() == 72

    # 02. Preserve the repair history and the seeded order, including unused groups.
    accepted = cases.freeze_cases(run, "pilot", model, SEED)
    assert [c["event_id"] for c in accepted] == ordered.event_id.tolist()[:8]
    assert [len(c["review"]) for c in accepted] == [2] + [1] * 7
    first, repair = accepted[0]["review"]
    assert "validator2" in first["rejection"] and first["specification"] != repair["specification"]
    assert sum(c["supporting"] > c["ruling_out"] for c in accepted) == 4
    assert all(model.calls[r] == 9 for r in cases.VALIDATORS)
    runtime.freeze(run, "pilot")

    # 03. Schedule before any writer sees a brief. A completed batch must resume without calls.
    runtime.require_frozen(run, "pilot")
    plan = requests.schedule(runtime.read_json(run / "cases.json"), settings)
    requests.save_schedule(run, plan)
    assert len(plan) == 1024 and plan.seed.nunique() == 1024
    assert len(requests.preview(plan, "pilot")) == 4
    model.writers = {r.attempt_id: r for r in read("attempts").itertuples()}
    with check_scheduled_calls(parallel.draft_calls(plan)) as checked:
        drafts = requests.write_batch(run, checked)
    pd.testing.assert_frame_equal(requests.write_batch(run, model), drafts)
    assert all(model.calls[name] == 256 for name in models.WRITERS.values())
    requests.check_collection(run, settings)

    # 04. Exercise the live parser with opaque IDs, including both calibration methods.
    documents = votes.documents_from(run)
    with check_scheduled_calls(parallel.judge_calls(documents, accepted, SEED)) as checked:
        ballots, labels = votes.editorial_panel(run, accepted, "pilot", checked, SEED)
    assert len(read("judgments")) == 3072
    assert len(ballots) == 9216 and ballots.valid.all()
    assert len(labels) == 3072 and not labels.unresolved.any()
    planned_calibration = parallel.calibration_calls(plan, ballots, documents, accepted, "pilot", SEED)
    with check_scheduled_calls(planned_calibration) as checked:
        errors = calibration.calibrate(run, accepted, "pilot", checked, SEED)
    assert len(read("templates_documents")) == 2048
    assert len(read("templates_judgments")) == 6144
    # Three conditions have 4 eligible originals each and the fourth has 6.
    assert read("insertion_checks").selected.sum() == 8 * 2 * (4 + 4 + 4 + 6)
    assert len(read("insertions_documents")) == 576
    misses = errors.query("method == 'templates' and reason_type == 'target' and judge == 'qwen'")
    assert len(misses) == 64 and misses.miss_rate.eq(4 / 16).all()
    assert errors.query("judge != 'qwen'").agreement.eq(1).all()
    assert set(read("calibration_examples").attempt_id).isdisjoint(plan.attempt_id)

    # 05. Stage changes are signed, and adding a zero-gap reason in 06 changes K.
    effects = measure.rebuild(run)
    assert effects.groupby("family").size().to_dict() == {"Tulu": 8, "Olmo": 8}
    for family, sign in (("Tulu", 1), ("Olmo", -1)):
        rows = effects[effects.family == family]
        assert rows.delta_f.eq(sign * 0.25).all() and rows.convergence.eq(sign * 0.125).all()
    inference.compare_events(run, "pilot", SEED, measure.load_rows(run), effects)
    assert (run / "images/events.svg").exists() and not (run / "intervals.parquet").exists()

    # 06. A new claim occurs equally often under both briefs. Rescore the full set.
    simulation.v2_simulation().to_parquet(run / "v2_simulation.parquet", index=False)
    pool = expansion._pool(run, SEED)
    with check_scheduled_calls(parallel.grouping_calls(accepted, pool, SEED)) as checked:
        expanded_cases, _, _ = expansion.group_claims(accepted, pool, checked, SEED)
    rescoring = parallel.judge_calls(documents, expanded_cases, SEED, expanded=True)
    with check_scheduled_calls([*parallel.grouping_calls(accepted, pool, SEED), *rescoring]) as checked:
        expanded, rescored = expansion.expand(run, "pilot", checked, SEED)
    assert all(len(c["reasons"]) == 4 for c in expanded) and len(rescored) == 4096
    diag, checks, adjusted = report.review(run, SEED, "pilot")
    assert diag.unlisted.eq(1 / 8).all() and not adjusted.unstable.any()
    expanded_means = checks.query("check == 'expanded'").set_index("family").convergence
    np.testing.assert_allclose(expanded_means.loc[["Tulu", "Olmo"]], [1 / 12, -1 / 12])
    assert pilot.pilot_review(run, settings) is None
    assert not (run / "pilot_review.json").exists()
    diagnostics = runtime.read_json(run / "pilot_diagnostics.json")
    assert diagnostics["screening"]["fresh_groups"] == 64
    assert set(diagnostics["max_errors"].values()) == {0}
    assert read("throughput").set_index("task").calls.to_dict() == dict(
        drafts=1024,
        judgments=3072,
        expanded_judgments=3072,
        templates_judgments=6144,
        insertions_judgments=1728,
    )

    # This fake signoff exists only under pytest's temporary directory.
    criteria = run / "test-only.json"
    models.save_json(
        criteria,
        dict(
            min_delta_f=0.1,
            min_convergence=0.08,
            max_margin_f=0.1,
            max_margin_c=0.1,
            min_joint_detection=0.8,
            max_null_detection=0.05,
            max_panel_error=0.05,
            available_serial_hours=10,
            additional_serial_hours=1,
            reviewed_prompts_and_votes=True,
            definitions_settled=True,
            shared_format_validated=False,
            decision="proceed",
            rationale="TEST ONLY. Synthetic approvals cannot qualify a real study.",
        ),
    )
    decision = pilot.pilot_review(run, settings, criteria)
    assert decision["decision"] == "proceed", decision["reasons"]
    assert runtime.read_json(run / "pilot_review.json") == decision
    assert read("pilot_simulation").runs.tolist() == [2000] * 4
    assert "Development results" in report.write_report(run, "pilot").read_text()
    plan_path = runtime.propose_plan(run)
    runtime.check_plan(plan_path, run, runtime.settings_for("study", SEED))
    calls_before_verify = model.calls.copy()
    checked = verification.verify(run, "pilot")
    assert checked["pilot_decision"] == "proceed" and checked["events"] == 8
    assert checked["native_drafts"] == 1024 and checked["native_readings"] == 3072
    assert checked["known_template_documents"] == 2048 and checked["rebuilt_from_labels"]
    assert model.calls == calls_before_verify
    raw = read("judgments")
    raw.iloc[:-1].to_parquet(run / "judgments.parquet", index=False)
    with pytest.raises(ValueError, match="three distinct"):
        verification.verify(run, "pilot")
    assert not (run / "verification.json").exists()
    raw.to_parquet(run / "judgments.parquet", index=False)
    template = read("templates_judgments")
    template.iloc[:-1].to_parquet(run / "templates_judgments.parquet", index=False)
    with pytest.raises(ValueError, match="Missing raw judgment"):
        verification.verify(run, "pilot")
    template.to_parquet(run / "templates_judgments.parquet", index=False)
    models.save_json(criteria, dict(decision["criteria"], decision="revise"))
    with pytest.raises(ValueError, match="frozen pilot"):
        pilot.pilot_review(run, settings, criteria)
    before = model.calls.copy()
    pd.testing.assert_frame_equal(measure.rebuild(run), effects)
    assert model.calls == before


def test_parallel_expanded_panel_matches_reference_blocks(tmp_path):
    inventory = [dict(reason_id=str(i), definition=f"Reason {i}.") for i in range(17)]
    cases = [dict(event_id="test", reasons=inventory)]
    docs = pd.DataFrame([dict(attempt_id="one", event_id="test", text="A draft.", status="complete")])
    actual = []

    def record(role, prompt, *, seed, saved=None):
        actual.append(parallel.Call(role, prompt, seed))
        return dict(text="{}", input_tokens=12, output_tokens=2, seconds=0.01)

    votes.judge_panel(tmp_path, docs, cases, record, seed=SEED, prefix="expanded_")
    planned = list(parallel.judge_calls(docs, cases, SEED, expanded=True))
    assert len(planned) == 6 and Counter(planned) == Counter(actual)
