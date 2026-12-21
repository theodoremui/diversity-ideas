"""Small publisher checks. These tests never open an archive extract."""

import json
from copy import deepcopy

import pandas as pd
import pytest

from src.fact_shift.sampling import article_screening as s
from src.fact_shift.runs.model_calls import LocalModel


def test_same_decision_boundary_and_order(tmp_path):
    articles = s.read_articles(practice=True)
    # The URL conflicts with the stored November 1 placeholder. The apparent
    # grant argument would otherwise pass both screens.
    extra = articles.iloc[[0]].assign(
        url="https://example.org/2022/11/30/test/", year=2022, month=11, day=1
    )
    articles = pd.concat([articles, extra], ignore_index=True)
    draws = []
    for data in [articles, articles.iloc[::-1]]:
        frame = s.date_frame(data, tmp_path, expected=(4, 4))
        manifest, events = s.sample(
            frame, tmp_path, LocalModel(tmp_path, "practice"), 2027, practice=True
        )
        conflict = manifest[manifest.url.str.contains("2022/11/30/")].iloc[0]
        assert conflict.url_conflict
        assert conflict.rejection == "unresolved November date"
        assert conflict.extract == ""
        assert list(manifest.status).count("eligible") == 2
        assert events.loc[events.event_id != "", "event_id"].nunique() == 1
        assert (events.rejection == "not drawn within event").sum() == 1
        assert (events.rejection == "second screen rejected or malformed").sum() == 1
        draws.append(events.loc[events.order >= 0, "url"].tolist())
    assert draws[0] == draws[1] == ["https://example.org/maple/fees"]


def test_dates_before_cleaning_and_exclusion_log(tmp_path):
    articles = pd.DataFrame(
        [
            dict(url="a", year=2010, month=1, day=1),
            dict(url="a", year=2022, month=11, day=29),
            dict(url="b", year=2022, month=11, day=30),
            dict(url="c", year=2019, month=2, day=29),
            dict(url="d", year=2009, month=12, day=31),
        ]
    )
    with pytest.raises(ValueError, match="archive change"):
        s.date_frame(articles, tmp_path)
    frame = s.date_frame(articles, tmp_path, expected=(2, 1))
    assert list(frame.stored) == ["2010-01-01", "2022-11-29"]
    assert pd.read_parquet(tmp_path / "invalid_dates.parquet").url.tolist() == ["c"]
    assert json.loads((tmp_path / "raw_counts.json").read_text()) == dict(rows=2, urls=1, invalid=1)


def test_publisher_not_url_sets_day():
    url = "https://example.org/article/2022/11/no-day"
    assert s.check_date(url, "2022-11-01", {})["rejection"]
    record = {url: dict(published="2022-11-29", evidence="publisher byline")}
    assert s.check_date(url, "2022-11-01", record)["rejection"] == ""
    record[url]["published"] = "2022-11-30"
    assert s.check_date(url, "2022-11-01", record)["rejection"] == "publication outside window"
    # A typed date without supporting evidence cannot clear the check.
    record[url].update(published="2022-11-15", evidence="")
    assert s.check_date(url, "2022-11-01", record)["rejection"]


def test_bundled_audit_is_a_date_check_only():
    dates = s.publication_dates(pd.DataFrame())
    late = [s.check_date(url, "2022-11-01", dates) for url in dates if "/2022/11/30/" in url]
    assert len(late) == 6
    assert all(r["url_conflict"] and r["rejection"] for r in late)
    assert any(
        r["published"] and "/2022/11/" in url and not s.re.search("/11/\\d+/", url)
        for url, r in dates.items()
    )


def test_near_duplicates_feed_and_missing_text(tmp_path):
    base = s.read_articles(practice=True).iloc[0].to_dict()
    body = " ".join(f"word{n}" for n in range(120)) + "."
    articles = pd.DataFrame(
        [
            dict(base, url="x", body=body + "\nRead More\nSome unrelated news."),
            dict(base, url="y", body=body.replace("word62", "otherword")),
            dict(base, url="z", body=base["title"]),
            dict(base, url="u", body=None),
        ]
    )
    clean = s.clean_articles(s.date_frame(articles, tmp_path, expected=None), {})
    assert sorted(row["rejection"] for row in clean).count("near duplicate") == 1
    assert sum("truncated" in row["rejection"] for row in clean) == 2
    assert not any("unrelated" in row["body"] for row in clean)


def test_identical_rows_keep_a_distinct_trace(tmp_path):
    article = s.read_articles(True).iloc[[0]]
    frame = s.date_frame(pd.concat([article, article], ignore_index=True), tmp_path, expected=(2, 1))
    first, second = s.clean_articles(frame, {})
    assert first["source_id"] == second["duplicate_of"]
    assert first["source_id"] != second["source_id"]
    assert first["version"] == second["version"]
    assert second["rejection"] == "duplicate URL"


def test_screen_needs_grounding_and_different_families(tmp_path, monkeypatch):
    frame = s.date_frame(s.read_articles(True).iloc[:1], tmp_path, expected=None)
    rows = s.clean_articles(frame, {})

    def fake(role, prompt, **_):
        assert role == "extract"
        return dict(
            text=json.dumps(
                {
                    "arguments": [
                        dict(
                            policy="Do it.",
                            passage="Imagined 500",
                            number="500",
                            reason="none",
                            decision="x",
                            period="a",
                        )
                    ]
                }
            )
        )

    assert s.screen(rows, fake)[0]["rejection"] == "unsupported passage or number"
    monkeypatch.setitem(s.ROLES, "confirm", s.ROLES["extract"])
    with pytest.raises(ValueError, match="different model families"):
        s.screen(rows, fake)


def test_source_review_required_and_checked(tmp_path):
    frame = s.date_frame(s.read_articles(True), tmp_path, expected=None)
    items = s.screen(s.clean_articles(frame, {}), LocalModel(tmp_path, "practice"), practice=True)
    with pytest.raises(ValueError, match="review_queue"):
        s.verify_sources(items, pd.DataFrame(), tmp_path, False)
    reviews = pd.read_csv(tmp_path / "review_queue.csv", keep_default_na=False)
    assert len(reviews) == 2
    reviews = reviews.assign(byline="unknown", genre="guest", review="accept", paraphrase_key="same")
    s.verify_sources(deepcopy(items), reviews, tmp_path, False)
    reviews.at[0, "passage"] = "replace the verified excerpt"
    with pytest.raises(ValueError, match="exact URL and passage"):
        s.verify_sources(items, reviews, tmp_path, False)


def test_connected_groups_follow_all_candidates():
    def row(key, event, author, similar):
        return dict(
            source_id=key,
            argument_id=key,
            url=key,
            decision=event,
            period="2020",
            campus="X",
            byline=author,
            paraphrase_key=similar,
            passage=key,
            rejection="",
        )

    items = [
        row("a", "vote", "I", "a"),
        row("b", "vote", "II", "b"),
        row("c", "other", "II|III", "c"),
        row("d", "new", "IV", "c"),
        row("e", "independent", "V", "e"),
    ]
    order = s.event_order(items, seed=17)
    assert len({r["group_id"] for r in order[:4]}) == 1
    assert order[-1]["group_id"] != order[0]["group_id"]
    assert sorted(r["order"] for r in order) == [-1, 0, 1, 2, 3]


def test_fresh_pilot_carries_earlier_links_forward():
    def row(key, partition, writer, paraphrase):
        return dict(
            event_id=key,
            source_id=key,
            group_id=key,
            partition=partition,
            argument_id=key,
            url=key,
            byline=writer,
            passage=key,
            paraphrase_key=paraphrase,
            order=1,
            status="eligible" if partition == "sealed" else "accept",
        )

    first = pd.DataFrame([row("first", "pilot", "A", "housing")])
    second = s.exclude_previous(
        pd.DataFrame(
            [
                row("new", "pilot", "B", "rail"),
                row("similar", "sealed", "C", "housing"),
                row("writer", "sealed", "A|D", "food"),
            ]
        ),
        first,
    )
    assert not second.partition.eq("sealed").any()
    third = s.exclude_previous(
        pd.DataFrame(
            [
                row("distant", "sealed", "D", "fuel"),
                row("fresh", "sealed", "E", "bikes"),
                row("same", "sealed", "F", "rail"),
            ]
        ),
        second,
    )
    assert list(third.loc[third.partition == "sealed", "event_id"]) == ["fresh"]


@pytest.mark.parametrize(
    "raw",
    [
        '{"ok": true, "ok": false}',
        '{"nested": {"a":0,"a":1}}',
        '{"value":NaN}',
        '{"value":1e999}',
        r'{"broken":"\ud800"}',
        'first {"yes":true}',
        "[]",
    ],
)
def test_malformed_model_text_is_logged(raw):
    reply = s.ask(lambda *args, **kwargs: {"text": raw}, "confirm", "check\n", {})
    assert reply == {"malformed": raw}
    json.dumps(reply, ensure_ascii=False, allow_nan=False).encode()


def test_single_code_block_is_still_one_object():
    reply = s.ask(
        lambda *args, **kwargs: {"text": '```json\n{"endorsed": false}\n```'}, "confirm", "", {}
    )
    assert reply == {"endorsed": False}


def test_shard_cache_preemption_and_partial_review(tmp_path, monkeypatch):
    """Synthetic calls use the actual request cache. No checkpoint or credentials needed."""
    queue = tmp_path / "review_queue.csv"
    monkeypatch.setenv("E1_PUBLICATIONS", str(queue))
    frame = s.date_frame(s.read_articles(True), tmp_path, expected=(3, 3))
    fixtures = {r["title"]: r for r in json.loads((s.FIXTURES / "articles.json").read_text())}
    attempted = []
    completed = []

    def generate(self, name, prompt, seed, chat_format):
        attempted.append(prompt)
        if len(attempted) == 2:
            raise ConnectionError("preempted")
        if prompt.startswith(s.EXTRACT):
            title = json.loads(prompt.removeprefix(s.EXTRACT))["title"]
            reply = fixtures[title]["extract"]
        else:
            title = json.loads(prompt.removeprefix(s.CONFIRM))["article"]["title"]
            reply = fixtures[title]["confirm"]
        completed.append(prompt)
        return {"text": json.dumps(reply)}

    monkeypatch.setattr(LocalModel, "generate", generate)
    rows, _ = s.prepare_screen(frame)
    with pytest.raises(ConnectionError):
        s.screen(rows[::2], LocalModel(tmp_path, "pilot"))
    for worker in (0, 1):
        rows, _ = s.prepare_screen(frame)
        s.screen(rows[worker::2], LocalModel(tmp_path, "pilot"))
    assert len(set(completed)) == len(completed) == 6
    assert len(attempted) == 7

    monkeypatch.setattr(
        LocalModel, "generate", lambda *a, **kw: pytest.fail("Cache miss after pre-warm")
    )
    model = LocalModel(tmp_path, "pilot")
    with pytest.raises(s.ReviewPending, match="2 publication checks"):
        s.sample(frame, tmp_path, model, 2027)
    assert not (tmp_path / "events.parquet").exists()
    checks = pd.read_csv(queue, dtype=str, keep_default_na=False)
    checks = checks.assign(byline="unknown", genre="guest", paraphrase_key="same decision")
    checks.at[0, "review"] = "accept"
    checks.at[1, "notes"] = "work in progress"
    checks.to_csv(queue, index=False)
    with pytest.raises(s.ReviewPending, match="1 publication check"):
        s.sample(frame, tmp_path, model, 2027)
    pd.testing.assert_frame_equal(pd.read_csv(queue, dtype=str, keep_default_na=False), checks)
    checks.at[1, "review"] = "accept"
    checks.to_csv(queue, index=False)
    manifest, events = s.sample(frame, tmp_path, model, 2027)
    assert len(events[events.order >= 0]) == 1
    assert manifest.status.eq("eligible").sum() == 2


def test_review_file_validation_precedes_inference(tmp_path, monkeypatch):
    path = tmp_path / "input.csv"
    monkeypatch.setenv("E1_PUBLICATIONS", str(path))
    frame = s.date_frame(s.read_articles(True), tmp_path, expected=None)
    path.write_text("url,argument_id,review\nx,a,accept\ny,a,reject\n")
    with pytest.raises(ValueError, match="Duplicate"):
        s.prepare_screen(frame)
    path.write_text("url,argument_id,review\nx,,accept\n")
    with pytest.raises(ValueError, match="requires an argument_id"):
        s.prepare_screen(frame)
    path.write_text("url,published,evidence\nx,2022-11-30,Original page\n")
    frame.loc[0, ["url", "stored"]] = ["x", "2022-11-01"]
    records, reviews = s.prepare_screen(frame)
    assert reviews.review.eq("").all()
    assert next(r for r in records if r["url"] == "x")["rejection"] == "publication outside window"
