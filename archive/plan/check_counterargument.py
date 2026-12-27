"""CPU-only, read-only pilot. Print aggregates, never article text or individual decisions."""

import json
import pickle
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t

D = Path("data/derived/09_collapse_wild")
SEED = 20261225

# December 17 component check, and the separate corpus_new.py pattern.
# Preserve its final word boundary even after the comma in 'granted,'.
SOME = r"\bsome\s+(?:may|might|will|would|could)\s+(?:argue|say|object|contend|point out|counter)\b"
PILOT = re.compile(
    r"\b(?:critics|opponents|detractors|skeptics)\b|"
    + SOME
    + r"|\b(?:admittedly|to be sure|granted,|it is true that|it's true that|while it is true)\b"
    + r"|\b(?:on the other hand|that said)\b",
    re.IGNORECASE,
)
REVIEW = re.compile(
    r"\b(?:critics|opponents|detractors|skeptics|proponents|supporters)\s+(?:of\s+\w+\s+)?"
    r"(?:argue|say|claim|contend|insist|point out|may|might|will|would)\b|"
    + SOME
    + r"|\b(?:admittedly|to be sure|granted,|that said|on the other hand|it is true that|it's true that|"
    r"while it is true|one could argue|one might argue|counterargument|the other side)\b",
    re.IGNORECASE,
)


def historical():
    # Already published or archived aggregate tables only. Never read holdout articles.
    # Dec 17 local run d28b8ea2, component output oQtMEP (suffix).
    # Equal-campus means for 2013-16, 2017-19, 2020-22 and 2023-26.
    pilot = np.array([16.4, 15.8, 16.3, 11.7])
    print(
        "Pilot (%)",
        pilot,
        "equal early periods, difference (pp)",
        pilot[:3].mean(),
        pilot[-1] - pilot[:3].mean(),
    )
    # Review output nbvbJg splits the last period. Entries in tenths of one percent.
    campuses = ["Dartmouth", "Swarthmore", "UC Davis", "UC Riverside", "UCSB", "UCSD", "UT Austin"]
    print("Review n", [5716, 3668, 2172, 1456, 1593], "campus order", campuses)
    rates = (
        np.array(
            [
                [158, 197, 209, 160, 146],
                [146, 132, 194, 133, 140],
                [132, 127, 116, 156, 96],
                [153, 142, 87, 47, 81],
                [139, 121, 156, 115, 120],
                [121, 135, 180, 265, 39],
                [114, 71, 54, 52, 94],
            ]
        )
        / 10
    )
    print("Review means (%)", rates.mean(0))
    for name, diff in [
        ("late", rates[:, 4] - rates[:, 3]),
        ("early post", rates[:, 3] - rates[:, 2]),
        ("2025-26 vs 2020-22", rates[:, 4] - rates[:, 2]),
    ]:
        print(name, diff.round(2))
        for exclude in [[], [5], [5, 2]]:
            x = np.delete(diff, exclude)
            print(
                "omit",
                exclude,
                round(x.mean(), 3),
                (
                    x.mean() + np.array([-1, 1]) * t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
                ).round(2),
            )
    # Per-campus mean matches per 1,000 words, original component run.
    first = np.array([191, 308, 221, 232, 281, 138, 214, 261, 164, 204, 335])
    last = np.array([154, 226, 165, 177, 200, 97, 115, 247, 89, 211, 114])
    print("declining rates", sum(last < first), "of", len(first))


def load():
    pins = json.loads(Path("notes/ideas/09_collapse_wild/freeze/first_freeze_manifest.json").read_text())[
        "snapshots"
    ]
    meta = json.loads((D / "grounding_v8/cornell_to2026_panel_meta.json").read_text())
    assert all(meta[desk + "_snapshot"] == key for desk, key in pins.items())
    with (D / "cache/cornell_to2026_v8.pkl").open("rb") as f:
        parts = pickle.load(f)
    panel = pd.read_parquet(
        D / "grounding_v8/cornell_to2026_panel.parquet",
        filters=[("desk", "=", "opinion")],
        columns=["article_id", "campus", "topic", "words", "year"],
    )
    assert set(panel.campus) == {"cornell"} and len(panel) == 3252
    a = parts["df"].copy()
    a["idx"] = a.index
    a = a.merge(panel, on=["article_id", "words", "campus", "year"], validate="1:1")
    assert len(a) == len(panel) and (a.tier == "column").all()
    text = a.kept_paragraphs.map(lambda ps: " ".join(ps))
    for k, rx in [
        ("pilot", PILOT),
        ("review", REVIEW),
        ("two", re.compile(r"\b(?:to be sure|on the other hand)\b", re.IGNORECASE)),
    ]:
        a[k] = text.str.count(rx).gt(0).astype(int)
    a["rate"] = text.str.count(PILOT) * 1000 / a.words
    a["noquote"] = [int(bool(PILOT.search(" ".join(parts["sents_opq"][i])))) for i in a.idx]
    a["single"] = a.writer.notna() & a.authors.map(len).eq(1)
    a["who"] = a.writer.where(a.single, a.article_id)
    a["length"] = ((a.words - 300) // 200).clip(0, 5)
    a["stable"] = ~a.review_flags.map(
        lambda z: bool(set(z) & {"conflicting_dates", "possible_syndication", "possible_boilerplate"})
    )
    a["sentences"] = [parts["sents"][i] for i in a.idx]
    return a


def effect(d, cells, outcome="pilot", cutoff=2023, equal=False):
    # Exact strata. Weight by effective sample size, or equally for returning writers.
    z = d.copy()
    z["post"] = (z.year >= cutoff).astype(int)
    z["cell"] = z.groupby(cells, observed=True).ngroup() if cells else 0
    z = z[z.groupby("cell").post.transform("nunique") == 2].copy()
    if z.empty:
        print("no support")
        return
    g = z.groupby(["cell", "post"])[outcome]
    z["mu"] = g.transform("mean")
    z["n"] = g.transform("size")
    size = z.groupby("cell").post.agg(["size", "sum"])
    weight = (size["size"] - size["sum"]) * size["sum"] / size["size"]
    if equal:
        weight[:] = 1.0
    z["w"] = z.cell.map(weight / weight.sum()) / z.n
    means = (z[outcome] * z.w).groupby(z.post).sum().values
    change = means[1] - means[0]
    influence = z.w * (2 * z.post - 1) * (z[outcome] - z.mu)
    if equal:
        # With writer fixed effects use the dispersion of paired changes, not residual sums.
        delta = z.groupby(["cell", "post"])[outcome].mean().unstack().diff(axis=1)[1]
        pieces = delta.reindex(z.cell).to_numpy()
        sums = ((pieces - change) * z.w / 2).groupby(z.who).sum()
        N = len(sums)
        margin = t.ppf(0.975, N - 1) * np.sqrt((sums**2).sum() * N / (N - 1))
        print(
            cells,
            len(delta),
            N,
            "writers",
            z.post.value_counts().sort_index().to_dict(),
            np.round(100 * means, 2),
            round(100 * change, 2),
            np.round(100 * np.array([change - margin, change + margin]), 2),
        )
        return

    def ci(by):
        sums = influence.groupby(z[by]).sum()
        N = len(sums)
        se = np.sqrt((sums**2).sum() * N / (N - 1))
        return np.round(100 * (change + t.ppf(0.975, N - 1) * np.array([-se, se])), 2)

    print(
        cutoff,
        outcome,
        "+".join(cells) or "raw",
        list(z.post.value_counts().sort_index().astype(int)),
        "cells",
        len(size),
        "rates",
        np.round(100 * means, 2),
        "delta",
        round(100 * change, 2),
        "writer CI",
        ci("who"),
        "semester CI",
        ci("semester"),
    )


def fixed_mix(d, cols):
    # Hold overlap AND the target distribution fixed across the baseline checks.
    z = d.copy()
    z["era"] = pd.cut(z.year, [2015, 2019, 2022, 2024, 2026], labels=False)
    z["cell"] = z.groupby(cols).ngroup()
    n = z.groupby(["cell", "era"]).size().unstack().dropna()
    z = z[z.cell.isin(n.index)].copy()
    w = 1 / (1 / n).sum(axis=1)
    z["w"] = z.cell.map(w / w.sum()) / z.groupby(["cell", "era"]).pilot.transform("size")
    print("fixed mix", len(n), z.groupby("era").size().values)
    for outcome in ["pilot", "review", "two"]:
        mu = z.groupby(["cell", "era"])[outcome].transform("mean")
        mean = (z.w * z[outcome]).groupby(z.era).sum()
        print(outcome, "means", np.round(100 * mean.values, 2))
        for i, j in [(0, 1), (1, 2), (1, 3), (2, 3)]:
            v = (z[outcome] - mu) * z.w * ((z.era == j).astype(int) - (z.era == i).astype(int))
            sums = v.groupby(z.who).sum()
            m = len(sums)
            se = np.sqrt((sums**2).sum() * m / (m - 1))
            delta = mean[j] - mean[i]
            # Small cells with one article in an era have zero within-cell variance.
            # Also allow the composition of the matched cells to vary.
            rates = z.groupby(["cell", "era"])[outcome].mean().unstack()
            leave_out = (delta * w.sum() - w * (rates[j] - rates[i])) / (w.sum() - w)
            jack = np.sqrt((len(w) - 1) * leave_out.var(ddof=0))
            print(
                i,
                j,
                round(100 * delta, 2),
                np.round(100 * (delta + t.ppf(0.975, m - 1) * np.array([-se, se])), 2),
                "cell jackknife",
                np.round(100 * (delta + t.ppf(0.975, len(w) - 1) * np.array([-jack, jack])), 2),
            )


def trends(a):
    d = a[a.words.between(300, 1500)].copy()
    print("year n hits alternate two mean hits/1000 words average words")
    print(
        d.groupby("year")
        .agg(
            n=("pilot", "size"),
            hits=("pilot", "sum"),
            alternate=("review", "sum"),
            two=("two", "sum"),
            rate=("rate", "mean"),
            words=("words", "mean"),
        )
        .round(3)
    )
    print(
        d.groupby(d.year >= 2023).agg(
            n=("pilot", "size"),
            hits=("pilot", "sum"),
            alt=("review", "sum"),
            two=("two", "sum"),
            rate=("rate", "mean"),
            words=("words", "mean"),
        )
    )
    base = ["campus", "topic", "genre"]
    full = base + ["length"]
    for cols in [[], base, full]:
        effect(d, cols)
    for col in ["two", "review", "noquote"]:
        effect(d, full, col)
    print("no length restriction")
    effect(a, base)
    print("without date or page flags")
    effect(d[d.stable], full)
    print("regular columns only")
    effect(d[d.genre == "column"], full)
    for last in [2024, 2025]:
        print("through", last)
        effect(d[d.year <= last], full)
    print("recent baseline")
    effect(d[d.year >= 2020], full)
    print("early vs late post")
    effect(d[d.year >= 2023], full, cutoff=2025)
    print("single-author subset, then repeat writers")
    single = d[d.single].copy()
    effect(single, full)
    single["output"] = pd.cut(
        single.groupby(["who", "year"]).pilot.transform("size"),
        [0, 1, 4, np.inf],
        labels=["one", "2-4", "5+"],
    )
    print("articles by annual byline volume", pd.crosstab(single.year >= 2023, single.output))
    effect(single, full + ["output"])
    effect(single, ["who"], equal=True)
    effect(single, ["who", "topic", "genre"], equal=True)
    print("late change in the two named phrases, single authors")
    late = single[single.year >= 2023]
    effect(late, full, "two", cutoff=2025)
    effect(late, full + ["output"], "two", cutoff=2025)
    effect(late, ["who"], "two", cutoff=2025, equal=True)
    effect(late, ["who", "topic", "genre"], "two", cutoff=2025, equal=True)
    fixed_mix(d, full)
    print("exclude 2022 and restrict 2019-21")
    effect(d[d.year.between(2019, 2021) | d.year.ge(2023)], full)
    print("equal focus on columns, excluding all attribution nouns")
    d["discourse"] = d.kept_paragraphs.map(
        lambda ps: int(
            bool(
                re.search(
                    r"\b(?:admittedly|to be sure|granted,|it is true that|it's true that|while it is true|on the other hand|that said)\b",
                    " ".join(ps),
                    re.IGNORECASE,
                )
            )
        )
    )
    effect(d, full, "discourse")
    effect(d[d.year >= 2020], full, "discourse")
    return d


# Constructed controls only. Each tuple has a reason to oppose a proposal, a response,
# and an on-topic continuation that leaves the reason unanswered.
CONTROLS = [
    (
        "the proposed bus route will not stop at the hospital",
        "The route does stop at the hospital. The published schedule lists it as stop seven.",
        "The bus route will start in September. The proposal was announced last week.",
    ),
    (
        "the new meal plan excludes part-time students",
        "Part-time students are eligible. Section four explicitly includes everyone enrolled in one course.",
        "There are other meal plans. The dining committee meets next month.",
    ),
    (
        "the fee increase will apply to scholarship recipients",
        "Scholarship recipients are exempt because their awards cover the entire increase.",
        "The fee proposal has generated discussion. Students can attend a meeting on Friday.",
    ),
    (
        "the new dorm will eliminate the garden",
        "The garden will remain because the new site plan puts the building across the street.",
        "The dorm will open next year. The garden committee met last week.",
    ),
    (
        "the change will close the clinic on Saturdays",
        "The clinic will stay open on Saturdays. The new contract guarantees Saturday shifts.",
        "The clinic has a long history. The change follows a year of hearings.",
    ),
    (
        "the proposal makes attendance mandatory",
        "Attendance remains optional because the proposed rule explicitly permits students to opt out.",
        "The proposal has been discussed for months. The vote is on Monday.",
    ),
    (
        "the extra shuttle costs money",
        "The cost is real. It is worth paying because night riders would avoid an unsafe walk home.",
        "The shuttle has been on the agenda since May. A vote is expected soon.",
    ),
    (
        "the building work will be noisy",
        "It will be noisy. Scheduling the work during the break will spare students most of the disruption.",
        "The building project is controversial. Several departments submitted comments.",
    ),
    (
        "the pilot program serves only one residence hall",
        "A single hall is enough to test demand before spending money on a campus-wide launch.",
        "The pilot was announced in April. A campus-wide survey is also planned.",
    ),
    (
        "the new application takes longer to complete",
        "The extra time is justified because the same form now covers three scholarships.",
        "The application is available online. The scholarship office will hold a meeting.",
    ),
    (
        "the library extension would remove parking spaces",
        "The loss of parking is acceptable because nearby lots routinely have more vacancies than the spaces lost.",
        "The library and parking offices have published statements. The proposal has attracted attention.",
    ),
    (
        "the proposal adds an extra exam",
        "An extra exam is a reasonable price for reducing the weight of the final from half the grade to a quarter.",
        "The exam proposal is on the department agenda. The department will vote next term.",
    ),
]


def windows(d):
    # Deliberately enrich for plausible objections without one of the stock phrases.
    other = re.compile(
        r"\b(?:argues?|claims?|contends?|worr(?:y|ies)|object(?:s|ed)?|fear(?:s|ed)?|believes?) (?:that )?",
        re.IGNORECASE,
    )
    pool = {True: [], False: []}
    for sents in d[d.year.le(2021)].sort_values("article_id").sentences:
        choices = []
        for i, s in enumerate(sents[:-1]):
            following = " ".join(sents[i + 1 : i + 3])
            if not (8 <= len(s.split()) <= 55 and 9 <= len(following.split()) <= 95):
                continue
            if PILOT.search(s):
                choices.append((True, s, following))
            elif other.search(s) and not PILOT.search(following) and not REVIEW.search(s):
                choices.append((False, s, following))
        if choices:
            flag, s, y = max(choices, key=lambda v: v[0])
            pool[flag].append((s, y))
    rng = np.random.default_rng(SEED)
    for flag, pairs in pool.items():
        print("candidate articles", flag, len(pairs))
        yield flag, [pairs[i] for i in rng.choice(len(pairs), 30, replace=False)]


def engagement(d):
    import os

    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    torch.set_num_threads(3)
    path = Path(
        "/Volumes/TheodoreMui/hf_cache/hub/models--cross-encoder--nli-deberta-v3-base/snapshots/6c749ce3425cd33b46d187e45b92bbf96ee12ec7"
    )
    tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(path, local_files_only=True).to("cpu").eval()
    label = model.config.label2id["contradiction"]

    def score(pairs):
        results = []
        for start in range(0, len(pairs), 8):
            batch = pairs[start : start + 8]
            # Compare the reply (premise) to the objection (hypothesis).
            x = tok(
                [b for a, b in batch],
                [a for a, b in batch],
                padding=True,
                truncation=True,
                max_length=320,
                return_tensors="pt",
            )
            with torch.inference_mode():
                results.extend(model(**x).logits.softmax(-1)[:, label].tolist())
        return np.array(results)

    for name, lead, answer in [
        ("marked reply", "Critics argue that ", 1),
        ("mention only", "Critics argue that ", 2),
        ("unmarked reply", "", 1),
        ("denial only", "Critics argue that ", 3),
    ]:
        pairs = [
            (
                (lead + q[0] + "." if lead else "“" + q[0].capitalize() + ".”"),
                q[answer] if answer != 3 else "That is simply false.",
            )
            for q in CONTROLS
        ]
        prob = score(pairs)
        stripped = score([(q[0].capitalize() + ".", b) for q, (_, b) in zip(CONTROLS, pairs)])
        print(
            name,
            "n, phrase hits, contradiction hits (first & last 6), stripped",
            len(pairs),
            sum(bool(PILOT.search(a + " " + b)) for a, b in pairs),
            (prob[:6] > 0.5).sum(),
            (prob[6:] > 0.5).sum(),
            (stripped[:6] > 0.5).sum(),
            (stripped[6:] > 0.5).sum(),
        )
    for group, pairs in windows(d):
        prob = score(pairs)
        shifted = score([(a, pairs[(i + 1) % len(pairs)][1]) for i, (a, _) in enumerate(pairs)])
        print(
            "natural marked?",
            group,
            "n, phrase hits, contradiction hits, shifted, medians",
            len(prob),
            sum(bool(PILOT.search(a + " " + b)) for a, b in pairs),
            (prob > 0.5).sum(),
            (shifted > 0.5).sum(),
            np.median(prob),
            np.median(shifted),
        )


if __name__ == "__main__":
    historical()
    data = trends(load())
    if "--cpu" in sys.argv:
        engagement(data)
