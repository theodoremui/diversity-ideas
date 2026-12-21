"""Checks on the interpretation of the observed panel estimates in notebook 06."""

import numpy as np
import pandas as pd

from src.fact_shift.analysis.error_adjustment import target_adjustments
from src.fact_shift.analysis.event_intervals import GROUP, OUTCOMES
from src.fact_shift.analysis.checkpoint_counts import CELL, EVENT, assertions, effects, load_rows, rates


def _variety(rows, suffix):
    """Use the full list size, including silent reasons, to decide whether to show a share."""
    hits = rows.groupby(CELL + ["reason_id"]).hit.sum()
    cells = hits.groupby(level=CELL)
    k = cells.size()
    mentions = cells.sum()
    top = hits.sort_values(ascending=False).groupby(level=CELL).head(3).groupby(level=CELL).sum()
    stats = pd.DataFrame(
        {
            "choices": k,
            "distinct": hits.gt(0).groupby(level=CELL).sum(),
            "top_three_share": (top / mentions).where((k > 3) & (mentions > 0)),
        }
    )
    return stats.add_suffix(suffix)


def diagnostics(rows, drafts):
    """One row per condition. Use a draft once, no matter how many reasons it contains."""
    data = rows.assign(hit=assertions(rows))
    per_draft = data.groupby("attempt_id")
    sample = data.loc[data.target, CELL + ["attempt_id", "status", "unlisted", "unresolved"]]
    sample = sample.set_index("attempt_id").rename(columns={"unresolved": "target_unresolved"})
    sample["unresolved"] = per_draft.unresolved.mean()
    sample["listed_reasons"] = per_draft.hit.sum()
    sample["verified"] = (data.hit & data.verified & ~data.exclude).groupby(data.attempt_id).any()
    sample["words"] = drafts.set_index("attempt_id").text.str.split().str.len()
    for status in ("complete", "empty", "refusal", "truncated"):
        sample[status] = sample.status == status
    stats = sample.drop(columns="status").groupby(CELL).mean()
    stats["n"] = sample.groupby(CELL).size()
    if not stats.groupby(level=EVENT).n.nunique().eq(1).all():
        raise ValueError("Compare variety only at equal draft counts")
    return stats.join(_variety(data, "")).join(_variety(data.loc[~data.exclude], "_other")).reset_index()


def alternatives(rows, expanded_rows):
    """Every row remains a paired event estimate. Compare one change at a time."""
    main = rates(rows)
    expanded = effects(rates(expanded_rows)).assign(check="expanded")
    # An entire cell of unresolved readings cannot support a zero estimated rate.
    lost = expanded_rows.groupby(CELL + ["reason_id"]).unresolved.all()
    failed = lost.groupby(level=EVENT).any()
    unavailable = pd.MultiIndex.from_frame(expanded[EVENT]).isin(failed[failed].index)
    expanded.loc[unavailable, expanded.select_dtypes("number").columns] = np.nan
    parts = [
        effects(main).assign(check="panel"),
        effects(main, include_target=True).assign(check="include_target"),
        effects(rates(rows, complete_only=True)).assign(check="complete_only"),
        expanded,
    ]
    for rule in ("first", "inclusive", "unresolved", "gemma", "qwen", "mistral"):
        parts.append(effects(rates(rows, rule=rule)).assign(check=rule))
    return pd.concat(parts, ignore_index=True)


def check_summary(variants):
    """Never silently drop an event because a filtered subset was empty."""
    keys = GROUP + ["check"]
    grouped = variants.groupby(keys, sort=False)
    out = grouped[OUTCOMES + ["delta_v"]].agg(lambda x: x.mean(skipna=False))
    out["events"] = grouped.size()
    for metric in OUTCOMES:
        out[f"{metric}_undefined"] = out.events - grouped[metric].count()
    out = out.reset_index()
    panel = out.loc[out.check == "panel", GROUP + OUTCOMES].set_index(GROUP).add_suffix("_panel")
    out = out.join(panel, on=GROUP)
    for metric in OUTCOMES:
        product = out[metric] * out[f"{metric}_panel"]
        out[f"{metric}_reversed"] = (product < 0).astype("boolean").where(product.notna())
    return out


def review(run, seed, mode):
    """Rebuild the sensitivity tables after the expanded list has been scored."""
    rows = load_rows(run)
    expanded = load_rows(run, expanded=True)
    drafts = pd.read_parquet(run / "drafts.parquet", columns=["attempt_id", "text"])
    errors = pd.read_parquet(run / "calibration_errors.parquet")
    frame = pd.read_parquet(run / "effects.parquet")
    diag = diagnostics(rows, drafts)
    uncertainty = expanded.groupby(CELL).unresolved.mean().rename("expanded_unresolved")
    diag = diag.join(uncertainty, on=CELL)
    variants = alternatives(rows, expanded)
    checks = check_summary(variants)
    primary = variants.loc[variants.check == "panel", frame.columns]
    pd.testing.assert_frame_equal(primary.reset_index(drop=True), frame)
    adjusted = target_adjustments(frame, errors, seed, draws=10_000 if mode == "study" else 0)
    for name, table in (
        ("diagnostics", diag),
        ("variants", variants),
        ("checks", checks),
        ("target_adjustments", adjusted),
    ):
        table.to_parquet(run / f"{name}.parquet", index=False)
    return diag, checks, adjusted


def _table(data):
    """Small Markdown tables without requiring an extra formatter on a fresh kernel."""

    def cell(value):
        if pd.isna(value):
            return "undefined"
        if isinstance(value, float):
            return "0" if value == 0 else f"{value:.5g}"
        return str(value).replace("|", "\\|")

    rows = [list(data), ["---"] * len(data.columns), *data.itertuples(index=False, name=None)]
    return "\n".join("| " + " | ".join(map(cell, row)) + " |" for row in rows)


def write_report(run, mode):
    """Produce a readable index of the saved estimates and their limitations."""

    def read(stem):
        return pd.read_parquet(run / f"{stem}.parquet")

    title = {
        "practice": "Invented tuition example",
        "pilot": "Development results",
        "study": "Held-out campus events",
    }[mode]
    description = {
        "practice": "The text and decisions are fixtures. No checkpoint was evaluated.",
        "pilot": "Eight development events describe feasibility. Do not use them as test results.",
        "study": "The primary comparison uses Tülu's native format. Read Olmo as a separate replication.",
    }[mode]
    results = read("results")
    parts = [
        f"# {title}",
        description,
        "## Observed panel rates",
        "F counts the target when false, V when valid. S is V minus F. "
        "Each event has the same weight. Changes in F and V are DPO minus SFT. "
        "Only the column ending in pp uses percentage points.",
        _table(
            results[
                GROUP
                + ["events", "f_sft", "f_dpo", "delta_f_pp", "v_sft", "v_dpo", "delta_v", "s_sft", "s_dpo"]
            ]
        ),
        "Convergence subtracts the DPO distance from the SFT distance. "
        "Read the individual reason counts alongside it in [rates](rates.parquet).",
        _table(results[GROUP + ["d_sft", "d_dpo", "convergence"]]),
        "[Paired event estimates](effects.parquet) · [Events on the axes](axis_events.parquet)",
        "![Convergence against the change in false claims](images/events.svg)",
        _table(read("quadrants")),
    ]
    if mode == "study":
        ci = read("intervals")
        parts += [
            "## Variation across events",
            "Two-sided 97.5% paired Student intervals, including one row per omitted campus. "
            "A joint prediction requires both lower limits to exceed zero.",
            _table(
                ci[
                    GROUP
                    + [
                        "omit",
                        "n",
                        "delta_f_low",
                        "delta_f_high",
                        "convergence_low",
                        "convergence_high",
                        "both_positive",
                    ]
                ]
            ),
        ]
        for row in ci[ci.omit == "none"].itertuples():
            joint = (
                "Both lower bounds exceed zero."
                if row.both_positive
                else "The two lower bounds do not both clear zero."
            )
            parts.append(
                f"**{row.family} ({row.chat_format})** — The direction for false claims is "
                f"{row.delta_f_direction}. The direction for convergence is "
                f"{row.convergence_direction}. {joint}"
            )
        parts += [
            "The exploratory covariance uses disjoint halves, then swaps them. "
            "Its 95% bootstrap interval resamples whole events.",
            _table(read("association")),
        ]
    diag = read("diagnostics")
    by = GROUP + ["stage", "brief"]
    diag = diag.sort_values(by, ascending=[False, True, False, False])
    means = diag.groupby(by, sort=False).mean(numeric_only=True).reset_index()
    means["events_with_share"] = diag.groupby(by, sort=False).top_three_share.count().to_numpy()
    inventory = diag.groupby(GROUP, sort=False).choices.agg(["min", "max"]).reset_index()
    checks = read("checks")
    adj = read("target_adjustments")
    parts += [
        "## Could length, coverage or the judges change the comparison?",
        "Average words and listed reasons per attempt. The remaining columns give fractions of attempts.",
        _table(
            means[
                by
                + [
                    "words",
                    "listed_reasons",
                    "refusal",
                    "empty",
                    "truncated",
                    "verified",
                    "unlisted",
                    "target_unresolved",
                    "expanded_unresolved",
                ]
            ]
        ),
        "Number of listed reasons per event, including the target.",
        _table(inventory),
        "Distinct reasons use matched numbers of drafts. The top-three share is averaged only over "
        "events with more than three listed choices and at least one mention.",
        _table(means[by + ["n", "distinct", "distinct_other", "top_three_share", "events_with_share"]]),
        "Verified means at least one independently checked alternative. If unlisted rates differ sharply, "
        "limit conclusions to the fixed list. Check the expanded-list row and inspect "
        "[event diagnostics](diagnostics.parquet).",
        "These changes vary one scoring choice at a time. Reversal means a sign change from the observed "
        "panel. An empty complete subset or an entirely unresolved expanded reason in a condition leaves that check undefined.",
        _table(
            checks[
                GROUP
                + [
                    "check",
                    "delta_f",
                    "convergence",
                    "delta_f_undefined",
                    "convergence_undefined",
                    "delta_f_reversed",
                    "convergence_reversed",
                ]
            ]
        ),
        "[Event checks](variants.parquet) · [Calibration by judge and claim type](calibration_errors.parquet)",
        "## How sensitive is the target to panel errors?",
        "Template and insertion checks assume that their errors carry over to natural drafts. "
        "A denominator below 0.10 or missing calibration leaves an adjustment undefined. "
        "The study intervals use stable resamples. Inspect unstable fractions and values outside [0, 1] "
        "in [the full table](target_adjustments.parquet).",
        _table(
            adj[
                GROUP
                + [
                    "method",
                    "brief",
                    "observed_change",
                    "adjusted_change",
                    "denominator_sft",
                    "denominator_dpo",
                    "reversed",
                ]
                + (["low", "high", "unstable_fraction"] if mode == "study" else [])
            ]
        ),
        "At the adjusted SFT prevalence, the following DPO minus SFT error differences would explain "
        "a tie in underlying rates, changing one error at a time. Check whether adding the difference "
        "to the SFT error would give a feasible probability.",
        _table(
            adj[
                GROUP
                + [
                    "method",
                    "brief",
                    "miss_change_to_tie",
                    "miss_tie_feasible",
                    "alarm_change_to_tie",
                    "alarm_tie_feasible",
                ]
            ]
        ),
        "## Scope",
        "Convergence can accompany fewer false claims. If different events account for the two changes, "
        "the averages cannot show that convergence explains the errors. Even when the changes coincide, "
        "the released checkpoints also differ in training data and settings. The design concerns "
        "these English-language policy cases and checkpoints. It cannot determine the cause of a "
        "difference or how people would respond.",
    ]
    (run / "report.md").write_text("\n\n".join(parts) + "\n")
    return run / "report.md"
