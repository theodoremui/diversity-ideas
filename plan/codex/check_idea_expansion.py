"""Local, aggregate-only exploratory checks for idea_expansion.md. Run from repo root."""

import hashlib
import itertools
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

D = Path("data/derived/09_collapse_wild")
R = D / "rewrites"
CAMPUSES = ["cornell", "dartmouth", "upenn", "utaustin"]
MODES = ["draft_notes_only", "draft_record", "draft_record_outside"]
SEED = 20261225


def read(path):
    return json.loads(path.read_text())


def interval(x):
    return np.round(np.nanpercentile(x, [2.5, 97.5], axis=0).T, 4)


def resample(x, groups):
    rng = np.random.default_rng(SEED)
    blocks = [np.flatnonzero(groups == k) for k in sorted(set(groups))]
    idx = np.hstack([rng.choice(b, (4000, len(b))) for b in blocks])
    return interval(np.nanmean(x[idx], axis=1))


def auc_direct(new, old):
    x = new.loc[new.label == "new"] if "label" in new else new
    y = old.loc[old.label == "stated"] if "label" in old else old
    return roc_auc_score([1] * len(x) + [0] * len(y), -pd.concat([x.excess, y.excess]))


def novelty():
    sys.path.insert(0, "scripts/09_collapse_wild")
    from verifier_eval import add_scores, labelled

    a = add_scores(labelled())
    saved = read(D / "novelty/verifier_eval_cornell.json")
    for score in ["mpnet_excess", "verifier", "combined"]:
        assert round(roc_auc_score(a.label == "new", a[score]), 3) == saved["scores"][score]["auroc"]
    assert len(a) == 117 and a.index.is_unique
    a["lexical"] = -a.trigram_share
    a["raw"] = -a.sim_record
    cols = ["mpnet_excess", "lexical", "raw", "verifier", "combined"]
    print(cols)

    # Each matrix cell compares the same new and stated items across all methods.
    def auc(x, y):
        delta = (
            x.loc[x.label == "new", cols].to_numpy()[:, None, :] - y.loc[y.label == "stated", cols].to_numpy()
        )
        assert np.isfinite(delta).all()
        z = (delta > 0) + 0.5 * (delta == 0)
        rng = np.random.default_rng(SEED)
        i, j = z.shape[:2]
        boot = z[rng.integers(i, size=(4000, i, 1)), rng.integers(j, size=(4000, 1, j))]
        return z.mean((0, 1)), boot.mean((1, 2))

    b, g = a[a.stratum == "boundary"], a[a.stratum != "boundary"]
    for k, x in [("all", a), ("general", g), *a.groupby("stratum")]:
        means, boot = auc(x, x)
        print(
            k,
            len(x),
            (x.label == "stated").sum(),
            means.round(4),
            interval(boot[:, 0]),
            "MPNet minus lexical",
            interval(boot[:, 0] - boot[:, 1]),
        )
    # An average over the same 99 new items for each of the 18 repetitions.
    neg = a[a.label == "stated"]
    pos = a[a.label == "new"]
    diff = pos[cols].values[:, None, :] - neg[cols].values
    wins = (diff > 0) + 0.5 * (diff == 0)
    left = neg.stratum.values == "boundary"
    for pool in [
        ~left,
        neg.stratum.values == "general_news",
        neg.stratum.values == "general_opinion",
    ]:

        def gap(x, y):
            return wins[:, x].mean((0, 1)) - wins[:, y].mean((0, 1))

        loo = [
            gap(left & (np.arange(len(neg)) != k), pool & (np.arange(len(neg)) != k))
            for k in np.flatnonzero(left | pool)
        ]
        rng = np.random.default_rng(SEED)
        ix = rng.integers(len(pos), size=(4000, len(pos), 1))

        def draw(mask, rng=rng, ix=ix):
            j = rng.choice(np.flatnonzero(mask), (4000, 1, mask.sum()))
            return wins[ix, j].mean((1, 2))

        u, v = draw(left), draw(pool)
        print(
            "negative pool",
            pool.sum(),
            wins[:, left].mean((0, 1)).round(4),
            wins[:, pool].mean((0, 1)).round(4),
            "interval",
            interval(u - v),
            "LOO",
            np.min(loo, 0).round(3),
            np.max(loo, 0).round(3),
        )
    for name, x in neg.groupby("stratum"):
        print(
            name,
            "stated, median record, zero lexical",
            x.record_n.median(),
            (x.lexical == 0).sum(),
        )
    print("follow-up minus general", auc(b, b)[0] - auc(g, g)[0])
    for new, old in itertools.product([b, g], repeat=2):
        print("pair block", len(new), len(old), auc(new, old)[0].round(4))
    for k, x in a.groupby("stratum"):
        print(
            k,
            "record median",
            x.record_n.median(),
            "trigram zero",
            (x.trigram_share == 0).sum(),
        )
    f, p = [
        pd.read_parquet(D / f"novelty/features_{s}_mpnet.parquet") for s in ("first_reports", "paraphrases")
    ]
    from scipy.optimize import linear_sum_assignment
    from sklearn.metrics import average_precision_score
    from verifier_eval import threshold_for_recall

    from src.collapse_wild.novelty import decide

    def report(label, ix, jx):
        print(
            label,
            len(ix),
            len(jx),
            (wins[:, ix].mean((0, 1)) - wins[:, jx].mean((0, 1))).round(4),
        )

    order = np.flatnonzero(left), np.flatnonzero(~left)
    lo, hi = order
    report("no shared trigram", *(k[neg.lexical.values[k] == 0] for k in order))
    r = np.log2(neg.record_n.values)
    distance = np.abs(r[lo, None] - r[hi])
    # Matched differences retain the same average if the entire sample is matched.
    # Their signs and a strict caliper check give additional information.
    for factor in [2, 1.25]:
        limit = np.log2(factor)
        ii, jj = linear_sum_assignment(np.where(distance <= limit, distance, 100.0))
        valid = distance[ii, jj] <= limit
        delta = (wins[:, lo[ii[valid]], 0] - wins[:, hi[jj[valid]], 0]).mean(0)
        print("matched", factor, len(delta), np.sum(delta > 0), delta.mean())
    print(
        "all-news",
        *[
            auc_direct(pos[pos.stratum != "general_opinion"], neg[mask])
            for mask in [left, neg.stratum == "general_news"]
        ],
    )
    print(
        "follow-up weight for .75",
        (0.75 - auc_direct(pos, neg[~left])) / (auc_direct(pos, neg[left]) - auc_direct(pos, neg[~left])),
    )
    for k in [lo, hi]:
        print("ordering on stated", (wins[:, k].mean(0)[:, 0] > 0.5).sum(), len(k))
    keys = pd.concat(
        [
            pd.read_parquet(
                D / f"labels/novelty_{part}_key.parquet",
                columns=["id", "article_id", "date", "stratum", "name"],
            )
            for part in ["dev", "dev_opinion2"]
        ]
    ).set_index("id")
    print(
        "distinct articles",
        keys.article_id.nunique(),
        "distinct entities on repetitions",
        keys.loc[neg.index, "name"].nunique(),
    )
    entities = keys.loc[a.index, "name"]
    deletions = []
    for key in entities.unique():
        keep = a.loc[entities != key]
        deletions.append(
            auc_direct(keep, keep[keep.stratum == "boundary"])
            - auc_direct(keep, keep[keep.stratum != "boundary"])
        )
    print("leave entity out", min(deletions), max(deletions))
    print(
        "usable by year",
        pd.crosstab(a.stratum, keys.loc[a.index, "date"].astype(str).str[:4]),
    )
    cut = {k: threshold_for_recall(a[k].values, (a.label == "new").values, 0.70) for k in cols}
    for name, x in [("all", a), ("general", g), *a.groupby("stratum")]:
        human = x.label == "new"
        flag = x.apply(lambda row: decide(row, 0.145, 0.30, "same_quantity") is not None, axis=1)
        diff = (x.mpnet_excess >= cut["mpnet_excess"]) != (x.verifier >= cut["verifier"])
        print(
            name,
            "flagged, TP, TN, AP, base, MPNet/NLI disagreements, MPNet right",
            flag.sum(),
            (flag & human).sum(),
            (~flag & ~human).sum(),
            round(average_precision_score(human, x.mpnet_excess), 4),
            human.mean().round(4),
            diff.sum(),
            (((x.mpnet_excess >= cut["mpnet_excess"]) == human) & diff).sum(),
        )
    for k, x in [("human", pos), ("first", f)]:
        for tag, y in [
            ("synthetic", p),
            ("boundary", neg[left]),
            ("general", neg[~left]),
        ]:
            print(k, tag, auc_direct(x, y))

    # Keep the text inside this process. Restrict the baseline to the reader's actual display.
    from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

    def terms(sentence):
        return set(re.findall(r"\b\w\w+\b", sentence.lower())) - ENGLISH_STOP_WORDS

    shown = {}
    for part in ("dev", "dev_opinion2"):
        for item in read(D / f"labels/novelty_{part}_items.json")["items"]:
            t = terms(item["target"])
            c = [terms(z) for z in item["context"]]
            overlap = [len(t & u) / max(1, len(t | u)) for u in c]
            shown[item["id"]] = [max(overlap[:8]), max(overlap)]
    for j in [0, 1]:

        def display_auc(x, y, j=j):
            return roc_auc_score(
                [1] * len(x) + [0] * len(y),
                [-shown[k][j] for k in [*x.index, *y.index]],
            )

        print(
            "shown Jaccard",
            j,
            display_auc(pos, neg),
            display_auc(pos, neg[left]),
            display_auc(pos, neg[~left]),
        )
    score = wins[:, :, 0]
    for subset in [
        np.ones(len(pos), bool),
        pos.stratum.values == "boundary",
        pos.stratum.values != "boundary",
    ]:
        print(
            "delete 1 new",
            np.percentile(
                [
                    score[subset & (np.arange(len(pos)) != k)][:, left].mean()
                    - score[subset & (np.arange(len(pos)) != k)][:, ~left].mean()
                    for k in np.flatnonzero(subset)
                ],
                [0, 100],
            ),
        )
    # Resample cases within each class and stratum, preserving dependence across the four cells.
    rng = np.random.default_rng(SEED)

    def draws(mask):
        return rng.choice(np.flatnonzero(mask), (4000, mask.sum()))

    p0, p1 = [draws(mask) for mask in [pos.stratum.values == "boundary", pos.stratum.values != "boundary"]]
    n0, n1 = [draws(mask) for mask in [left, ~left]]
    aa, ab, ba, bb = [
        score[x[:, :, None], y[:, None, :]].mean((1, 2)) for x, y in [(p0, n0), (p0, n1), (p1, n0), (p1, n1)]
    ]
    print(
        "negative and positive terms",
        interval((aa - ab + ba - bb) / 2),
        interval((aa - ba + ab - bb) / 2),
    )
    print("general vs follow-up difference", interval(aa - bb))
    for col in ["excess", "trigram_share", "sim_record", "sim_placebo"]:
        print(
            col,
            len(f),
            len(p),
            roc_auc_score([1] * len(f) + [0] * len(p), -pd.concat([f[col], p[col]])),
        )


def grams(texts, n):
    out = set()
    for text in texts:
        tok = re.findall(r"\w+", text.lower())
        out.update(zip(*(tok[i:] for i in range(n))))
    return out


def drafts():
    sample = pd.read_parquet(R / "sample.parquet").set_index("article_id")
    sample = sample[sample.campus.isin(CAMPUSES)]
    assert len(sample) == 200 and sample.year.between(2016, 2021).all()
    passages = read(R / "draft_passages.json")["columns"]
    data = {}
    for model in ("4b", "gemma", "8b"):
        with (R / f"rewrites_{model}.jsonl").open() as stream:
            rows = {
                (r["article_id"], r["mode"]): r
                for r in map(json.loads, stream)
                if r.get("base_mode") in MODES and r["article_id"] in sample.index
            }
        data[model] = rows
    scores = pd.read_parquet(R / "rewrite_scores_v8.parquet")
    scores = scores[scores["mode"].str.split("|", regex=False).str[0].isin(MODES)].set_index(
        ["model_key", "article_id", "mode"]
    )
    rows, source_counts = [], []
    for aid, col in sample.iterrows():
        src = passages[aid]
        rec, old = src["record"], src["outside"]
        source_counts.append(
            [
                col.campus,
                int(col.year < 2020),
                *[sum(p["desk"] == "news" for p in group) for group in (rec, old)],
                len(rec),
                len(old),
            ]
        )
        ref = data["4b"][aid, MODES[0]]
        notes = [re.sub(r"\s+", " ", col.kept_paragraphs[i][a:b]) for i, a, b, _ in ref["notes"]]
        sig = hashlib.sha1("\n".join("- " + s for s in notes).encode()).hexdigest()[:12]
        for model, output in data.items():
            if model == "8b" and col.campus == "cornell":
                continue
            variants = ["", "|s2", "|w2"] if (aid, MODES[0] + "|s2") in output else [""]
            for variant in variants:
                drafts = [output[aid, mode + variant] for mode in MODES]
                for r, shown in zip(drafts, [[], rec, rec + old]):
                    assert sig == r["notes_sha"] and r["key"] == scores.loc[(model, aid, r["mode"]), "key"]
                    assert [(p["article_id"], p["i"]) for p in r["passages"]] == [
                        (p["article_id"], p["i"]) for p in shown
                    ]
                for n in (1, 4, 8):
                    inputs = [
                        grams(txt, n)
                        for txt in (
                            notes,
                            [p["text"] for p in rec],
                            [p["text"] for p in old],
                        )
                    ]
                    outputs = [grams([r["text"]], n) for r in drafts]
                    for i, source in enumerate(inputs):
                        exclusive = source.difference(
                            grams([src["query"]], n),
                            *[x for j, x in enumerate(inputs) if i != j],
                        )
                        v = [
                            len(exclusive & out) / len(exclusive) if exclusive else np.nan for out in outputs
                        ]
                        rows.append(
                            [
                                aid,
                                col.campus,
                                model + variant,
                                n,
                                i,
                                *v,
                                len(exclusive),
                                *[len(r["text"].split()) for r in drafts],
                                any(r["tokens_out"] >= r["max_tokens"] for r in drafts[:2]),
                            ]
                        )
    print(
        pd.DataFrame(source_counts, columns=["site", "yr", "rec_news", "old_news", "rec", "old"])
        .groupby(["site", "yr"])
        .agg(
            {
                "rec_news": "sum",
                "old_news": "sum",
                "rec": ["sum", "size", "min"],
                "old": "sum",
            }
        )
    )
    a = pd.DataFrame(
        rows,
        columns=[
            "id",
            "site",
            "model",
            "n",
            "src",
            "A",
            "B",
            "C",
            "size",
            "wA",
            "wB",
            "wC",
            "cap",
        ],
    )
    a["BA"], a["CB"] = a.B - a.A, a.C - a.B
    for model, x in a[a.n == 4].groupby("model"):
        if "|" not in model:
            x = x[x.site != "cornell"]
        t = x[x.src == 0].set_index("id")
        h = x[x.src == 1].set_index("id")
        print(
            model,
            len(t),
            "caps",
            t.cap.sum(),
            "note and record BA",
            t.BA.mean(),
            h.BA.mean(),
        )
        if "|" in model:
            continue
        z = pd.DataFrame(
            {
                "loss": -t.BA,
                "gain": h.BA,
                "base": t.A,
                "slen": t["size"],
                "rlen": h["size"],
                "length": t.wB - t.wA,
                "site": t.site,
                "cap": t.cap,
            }
        ).dropna()
        for tag, y in [
            ("all", z),
            ("within10", z[(z.length.abs() <= 0.1 * t.loc[z.index, "wA"]) & ~z.cap]),
        ]:
            print(
                tag,
                len(y),
                y.loss.mean().round(4),
                y.gain.mean().round(4),
                y.loss.corr(y.gain).round(3),
            )
            rng = np.random.default_rng(SEED)
            idx = np.hstack(
                [
                    rng.choice(np.flatnonzero(y.site == c), (4000, (y.site == c).sum()))
                    for c in sorted(y.site.unique())
                ]
            )

            def center(v):
                return v - v.mean(1, keepdims=True)

            l, g = center(y.loss.values[idx]), center(y.gain.values[idx])
            print(
                "correlation interval",
                interval((l * g).sum(1) / np.sqrt((l * l).sum(1) * (g * g).sum(1))),
            )
            mat = np.column_stack(
                (
                    np.ones(len(y)),
                    y[["gain", "base", "slen", "rlen", "length"]],
                    pd.get_dummies(y.site, drop_first=True).astype(float),
                )
            )
            print("partial slope", np.linalg.lstsq(mat, y.loss, rcond=None)[0][1])
    a = a[~a.model.str.contains("[|]")]
    q = a[(a.n == 4) & (a.site != "cornell")].pivot(
        index=["site", "id"], columns=["model", "src"], values="BA"
    )
    pair = np.column_stack([q["gemma", j] - q["8b", j] for j in [0, 1]])
    print(
        "Gemma minus 8B, notes and record",
        np.nanmean(pair, 0),
        resample(pair, q.index.get_level_values(0).values),
    )
    complete = q.dropna()
    print(
        "149 note gain contrast",
        (complete["gemma", 0] - complete["8b", 0]).mean(),
        resample(
            (complete["gemma", 0] - complete["8b", 0]).values,
            complete.index.get_level_values(0).values,
        ),
    )
    for (n, i), x in a[a.site != "cornell"].groupby(["n", "src"]):
        z = x.groupby(["site", "id"])[["A", "B", "C", "BA", "CB"]].mean().dropna()
        print(
            n,
            i,
            len(z),
            z.mean().round(4).values,
            resample(z[["BA", "CB"]].values, z.index.get_level_values(0).values),
        )
        if n == 4:
            print("model", x.groupby("model")[["BA", "CB"]].mean().round(4).T.to_string())
            print("site", x.groupby("site")[["BA", "CB"]].mean().round(4).T.to_string())
    originals = pd.read_parquet(
        R / "rewrite_scores_v8.parquet", filters=[("mode", "=", "original")]
    ).set_index("article_id")
    summary = pd.read_csv(R / "mode_summary_v8.csv").set_index(["model", "mode"])
    for (model, mode), x in scores.reset_index().groupby(["model_key", "mode"]):
        base = originals.loc[x.article_id]
        ratio = (x.qd.mean() / x.words.mean()) / (base.qd.mean() / base.words.mean())
        assert round(ratio, 3) == summary.loc[(model, mode), "distinct_ratio"]
        print(model, mode, len(x), x.qd.mean().round(3), x.words.mean().round(1))


def headlines():
    from sklearn.feature_extraction.text import TfidfVectorizer

    for c in CAMPUSES:
        stop = 2026 if c == "cornell" else 2021
        path = D / f"grounding_v8/{c}_to{stop}_panel.parquet"
        x = pd.read_parquet(
            path,
            columns=["year", "beat", "date", "desk", "article_id"],
            filters=[("year", ">=", 2016), ("year", "<=", 2021), ("beat", "=", True)],
        )
        print(c, x.groupby([x.year >= 2020, "desk"]).size().to_dict())
        # Only the Cornell development period contributes headline content.
        if c == "cornell":
            d = pd.read_parquet(
                path,
                columns=["date", "desk", "article_id", "title"],
                filters=[
                    ("year", ">=", 2016),
                    ("year", "<=", 2019),
                    ("beat", "=", True),
                ],
            )
        for start, end in [(2016, 2019), (2020, 2021)]:
            p = x[x.year.between(start, end)]
            print("eligible anchor counts", c, start, len(calendar(p)))
    d = d.sort_values(["date", "article_id"]).reset_index(drop=True)
    titles = d.title.str.replace(r"^[^|]{1,40}\|\s*", "", regex=True)
    for binary in (False, True):
        matrix = TfidfVectorizer(stop_words="english", binary=binary, use_idf=not binary).fit_transform(
            titles
        )
        scores = (matrix @ matrix.T).toarray().astype("float32")
        for offset in [0, -28, 28]:
            rows = []
            for i, control, prev, post in calendar(d, offset):
                anchors = [i, *control]
                pre = scores[np.ix_(anchors, prev)].max(axis=1)
                after = scores[np.ix_(anchors, post)].max(axis=1)
                rows.append(
                    [
                        str(d.date[i])[:7],
                        pre[0],
                        after[0],
                        pre[1:].mean(),
                        after[1:].mean(),
                    ]
                )
            r = pd.DataFrame(
                rows,
                columns=["month", "past", "future", "control_past", "control_future"],
            )
            r["net"] = r.past - r.future - r.control_past + r.control_future
            blocks = r.groupby("month").net.agg(["sum", "size"]).values
            rng = np.random.default_rng(SEED)
            boot = blocks[rng.integers(len(blocks), size=(4000, len(blocks)))].sum(axis=1)
            print(
                "binary",
                binary,
                offset,
                len(r),
                len(blocks),
                r.mean(numeric_only=True).round(5).values,
                interval(boot[:, 0] / boot[:, 1]),
            )


def calendar(d, offset=0):
    d = d.sort_values(["date", "article_id"]).reset_index(drop=True)
    dates = pd.to_datetime(d.date).values.astype("datetime64[D]").astype(int)
    n = np.flatnonzero(d.desk == "news")
    result = []
    for i in np.flatnonzero(d.desk == "opinion"):
        t = dates[i]
        same = n[dates[n] == t]
        delta = dates[n] - (t + offset)
        prev = n[(delta >= -14) & (delta < 0)][-5:]
        post = n[(delta > 0) & (delta <= 14)][:5]
        if len(same) and len(prev) == len(post) == 5:
            result.append((i, same, prev, post))
    return result


if __name__ == "__main__":
    pins = read(Path("notes/ideas/09_collapse_wild/freeze/first_freeze_manifest.json"))["snapshots"]
    assert pins == read(R / "draft_passages.json")["snapshots"]
    for desk, folder in [("news", "news"), ("opinion", "opinions")]:
        path = Path(f"data/corpus/{folder}_2010_2026")
        assert read(path / "current/metadata/manifest.json")["snapshot_id"] == pins[desk]
        counts = pd.read_csv(path / "reports/coverage.csv").groupby("institution").articles.sum()
        print(desk, counts.sum(), (counts > 0).sum())
        for site in CAMPUSES:
            last = 2026 if site == "cornell" else 2021
            assert read(D / f"grounding_v8/{site}_to{last}_panel_meta.json")[desk + "_snapshot"] == pins[desk]
    coverage = pd.read_csv(D / "record_coverage.csv")
    print(
        "eligible months",
        coverage[coverage.campus.isin(CAMPUSES) & coverage.month.between("2016-01", "2021-12")]
        .groupby("campus")
        .eligible.sum(),
    )
    sim = read(D / "heldout/simulation_rules_v8_distinct.json")
    print("simulation", sim["runs"], {k: v["decline_rate"]["headline"] for k, v in sim["scenarios"].items()})
    vintage = Path("notebooks/campus_discourse/2024/outputs")
    yearly = pd.read_csv(vintage / "cynicism_prevalence_by_source.csv")
    for year in (2023, 2024):
        x = yearly[yearly.year == year]
        print(year, len(x), x["size"].sum(), np.average(x.cynicism, weights=x["size"]))
    novelty()
    drafts()
    headlines()
