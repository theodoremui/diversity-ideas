"""Event-level intervals and the exploratory comparison across disjoint drafts."""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t

from src.fact_shift.analysis.checkpoint_counts import EVENT, effects, rates

GROUP = ["family", "chat_format"]
OUTCOMES = ["delta_f", "convergence"]


def t_interval(differences):
    """Two-sided 97.5% Student interval for paired event differences."""
    x = np.asarray(differences, float)
    if x.ndim != 1 or len(x) < 2 or not np.isfinite(x).all():
        raise ValueError("Use at least two finite event differences")
    n = len(x)
    margin = t.ppf(0.9875, n - 1) * x.std(ddof=1) / np.sqrt(n)
    return float(x.mean()), float(x.mean() - margin), float(x.mean() + margin)


def _unique_events(frame):
    if frame.empty or frame.duplicated(["event_id", *GROUP]).any():
        raise ValueError("Expected one paired difference per event, family and format")


def intervals(frame):
    """Equal event weights, repeated after omitting each campus in turn."""
    _unique_events(frame)
    records = []
    for (family, fmt), part in frame.groupby(GROUP, sort=False):
        for omit in [None, *sorted(part.campus.unique())]:
            use = part if omit is None else part[part.campus != omit]
            row = dict(family=family, chat_format=fmt, omit=omit or "none", n=len(use))
            for metric in OUTCOMES:
                if len(use) < 2:
                    row[f"{metric}_direction"] = "undefined"
                    continue
                mean, low, high = t_interval(use[metric])
                row[metric] = mean
                row[f"{metric}_low"] = low
                row[f"{metric}_high"] = high
                row[f"{metric}_direction"] = (
                    "positive" if low > 0 else "negative" if high < 0 else "uncertain"
                )
            row["both_positive"] = all(row[f"{m}_direction"] == "positive" for m in OUTCOMES)
            records.append(row)
    return pd.DataFrame(records)


def half_effects(rows):
    """Build a paired table for each half. Its two quarters supply the distance."""
    if not (rows.half == rows.quarter // 2).all():
        raise ValueError("An attempt cannot belong to two halves")
    quarter_rates = rates(rows, split="quarter")
    halves = []
    for h in (0, 1):
        table = quarter_rates.loc[quarter_rates.quarter // 2 == h].copy()
        table["half"] = table.quarter % 2
        part = effects(table)[EVENT + OUTCOMES]
        halves.append(part.set_index(EVENT).add_suffix(f"_{h}"))
    both = pd.concat(halves, axis=1)
    if both.isna().any().any():
        raise ValueError("Need complete pairs of within-half estimates")
    return both.reset_index()


def covariance_directions(frame, indices):
    """Each row of indices names the same resampled events for both orientations."""

    def sample_cov(a, b):
        x = frame[a].to_numpy()[indices]
        y = frame[b].to_numpy()[indices]
        products = (x - x.mean(axis=-1, keepdims=True)) * (y - y.mean(axis=-1, keepdims=True))
        return products.sum(axis=-1) / (len(frame) - 1)

    return sample_cov("convergence_0", "delta_f_1"), sample_cov("convergence_1", "delta_f_0")


def association(frame, seed, draws=10_000):
    """Average the two sample covariances before computing the bootstrap percentiles."""
    _unique_events(frame)
    results = []
    for (family, fmt), part in frame.groupby(GROUP, sort=False):
        part = part.sort_values("event_id")
        n = len(part)
        if n < 2:
            raise ValueError("A covariance needs at least two independent events")
        a, b = covariance_directions(part, np.arange(n))
        indices = np.random.default_rng(seed).integers(n, size=(draws, n))
        a_boot, b_boot = covariance_directions(part, indices)
        low, high = np.percentile((a_boot + b_boot) / 2, [2.5, 97.5])
        results.append(
            dict(
                family=family,
                chat_format=fmt,
                n=n,
                first=a,
                second=b,
                covariance=(a + b) / 2,
                low=low,
                high=high,
                draws=draws,
                seed=seed,
            )
        )
    return pd.DataFrame(results)


def quadrants(frame):
    """Count strict signs and keep exact zeros in a separate list."""
    _unique_events(frame)
    records = []
    for (family, fmt), part in frame.groupby(GROUP, sort=False):
        x, y = part.delta_f, part.convergence
        records.append(
            dict(
                family=family,
                chat_format=fmt,
                fewer_converge=int(((x < 0) & (y > 0)).sum()),
                more_converge=int(((x > 0) & (y > 0)).sum()),
                fewer_diverge=int(((x < 0) & (y < 0)).sum()),
                more_diverge=int(((x > 0) & (y < 0)).sum()),
                on_axis=int(((x == 0) | (y == 0)).sum()),
            )
        )
    axes = frame.loc[(frame.delta_f == 0) | (frame.convergence == 0), EVENT + OUTCOMES]
    return pd.DataFrame(records), axes.reset_index(drop=True)


def scatterplot(frame, path, mode):
    """Use identical scales across panels. Counts include any coincident points."""
    import matplotlib as mpl
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MaxNLocator

    counts, _ = quadrants(frame)
    groups = list(frame.groupby(GROUP, sort=False))
    xmax = 1.35 * max(1, abs(frame.delta_f * 100).max())
    ymax = 1.35 * max(0.001, abs(frame.convergence).max())
    titles = {"practice": "Invented tuition event", "pilot": "Development events", "study": "Study events"}
    with mpl.rc_context({"svg.hashsalt": "E1", "font.size": 10}):
        fig, panels = plt.subplots(
            1, len(groups), figsize=(5.4 * len(groups), 4.6), squeeze=False, layout="constrained"
        )
        for ax, ((family, fmt), part), rec in zip(panels[0], groups, counts.to_dict("records")):
            title = "Tülu 3 8B" if family == "Tulu" else "Olmo 3 7B"
            ax.set_title(f"{title} · {fmt}  |  {rec['on_axis']} on axes", pad=10)
            ax.set(
                xlim=(-xmax, xmax),
                ylim=(-ymax, ymax),
                xlabel="Change in false claims (percentage points)",
                ylabel="Convergence",
            )
            ax.xaxis.set_major_locator(MaxNLocator(5))
            ax.yaxis.set_major_locator(MaxNLocator(5))
            ax.axhline(0, lw=1, color="#697686")
            ax.axvline(0, lw=1, color="#697686")
            ax.spines[["right", "top"]].set_visible(False)
            ax.scatter(
                part.delta_f * 100,
                part.convergence,
                color="#006d6a",
                s=52,
                alpha=0.78,
                zorder=3,
                edgecolor="white",
            )
            for x, y, field in [
                (0.04, 0.94, "fewer_converge"),
                (0.96, 0.94, "more_converge"),
                (0.04, 0.06, "fewer_diverge"),
                (0.96, 0.06, "more_diverge"),
            ]:
                ax.text(
                    x,
                    y,
                    f"n = {rec[field]}",
                    ha="left" if x < 0.5 else "right",
                    va="center",
                    color="#314b61",
                    transform=ax.transAxes,
                )
        fig.suptitle(titles[mode] + "   /   One dot per event", fontsize=13)
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(path, metadata={"Date": None})
        plt.close(fig)


def compare_events(run, mode, seed, rows, frame):
    """Save descriptive figures in all modes. Only the study gets research intervals."""
    run = Path(run)
    expected = {"practice": 1, "pilot": 8, "study": 64}[mode]
    _unique_events(frame)
    if (
        frame.event_id.nunique() != expected
        or not frame.groupby(GROUP, sort=False).size().eq(expected).all()
    ):
        raise ValueError(f"Expected {expected} events in every {mode} comparison")
    counts, axes = quadrants(frame)
    counts.to_parquet(run / "quadrants.parquet", index=False)
    axes.to_parquet(run / "axis_events.parquet", index=False)
    scatterplot(frame, run / "images" / "events.svg", mode)
    if mode == "study":
        halves = half_effects(rows)
        halves.to_parquet(run / "half_effects.parquet", index=False)
        intervals(frame).to_parquet(run / "intervals.parquet", index=False)
        association(halves, seed).to_parquet(run / "association.parquet", index=False)
    return counts, axes
