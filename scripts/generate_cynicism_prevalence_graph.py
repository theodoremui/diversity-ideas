"""Generate a single readable cynicism-prevalence graph from 2024 notebooks.

The notebooks contain rendered yearly Moral Foundations Theory cynicism tables.
Those tables are the closest persisted artifact to a prevalence-over-time
measure, because the underlying LLM classifications were not saved per article.
"""

from __future__ import annotations

import json
import textwrap
from io import StringIO
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK_DIR = ROOT / "notebooks" / "campus_discourse" / "2024"
OUTPUT_DIR = NOTEBOOK_DIR / "outputs"

# Top-level notebooks only. Harvard section notebooks are intentionally omitted
# because harvard.ipynb already combines op-eds, editorials, and columns.
NOTEBOOK_SOURCES = {
    "Brown": NOTEBOOK_DIR / "embedding_analysis" / "brown.ipynb",
    "Cornell": NOTEBOOK_DIR / "embedding_analysis" / "cornell.ipynb",
    "Dartmouth": NOTEBOOK_DIR / "embedding_analysis" / "dartmouth.ipynb",
    "Harvard": NOTEBOOK_DIR / "embedding_analysis" / "harvard.ipynb",
    "Princeton": NOTEBOOK_DIR / "embedding_analysis" / "princeton.ipynb",
    "Stanford": NOTEBOOK_DIR / "embedding_analysis" / "stanford.ipynb",
    "Yale": NOTEBOOK_DIR / "embedding_analysis" / "yale.ipynb",
}

EXCLUSIONS = (
    "Excluded Harvard section notebooks to avoid double-counting Harvard combined.",
    "Excluded UPenn because its rendered cynicism table matches Cornell's yearly "
    "sizes rather than data/upenn-opinion.parquet.",
    "Excluded UCDavis and utility/technique notebooks because they do not contain "
    "usable yearly cynicism result tables.",
)
MIN_SOURCE_YEAR_ARTICLES = 25


def _flatten_columns(df: pd.DataFrame) -> pd.DataFrame:
    flattened = []
    for column in df.columns:
        if isinstance(column, tuple):
            values = [
                str(value)
                for value in column
                if not str(value).startswith("Unnamed:")
            ]
            flattened.append(values[0] if values else str(column[-1]))
        else:
            flattened.append(str(column))

    out = df.copy()
    out.columns = flattened
    return out


def _html_tables_from_notebook(notebook_path: Path) -> list[pd.DataFrame]:
    notebook = json.loads(notebook_path.read_text())
    tables: list[pd.DataFrame] = []

    for cell in notebook.get("cells", []):
        for output in cell.get("outputs", []):
            html = output.get("data", {}).get("text/html")
            if not html:
                continue
            html_text = "".join(html) if isinstance(html, list) else html
            if "cynicism" not in html_text or "<table" not in html_text:
                continue
            tables.extend(pd.read_html(StringIO(html_text)))

    return tables


def extract_yearly_cynicism(source: str, notebook_path: Path) -> pd.DataFrame:
    candidates = []
    for table in _html_tables_from_notebook(notebook_path):
        table = _flatten_columns(table)
        required_columns = {"year", "size", "cynicism"}
        if not required_columns.issubset(table.columns):
            continue

        yearly = table[["year", "size", "cynicism"]].copy()
        yearly["year"] = pd.to_numeric(yearly["year"], errors="coerce")
        yearly["size"] = pd.to_numeric(yearly["size"], errors="coerce")
        yearly["cynicism"] = pd.to_numeric(yearly["cynicism"], errors="coerce")
        yearly = yearly.dropna(subset=["year", "size", "cynicism"])
        yearly["year"] = yearly["year"].astype(int)
        yearly["size"] = yearly["size"].astype(int)
        yearly["source"] = source
        candidates.append(yearly)

    if not candidates:
        raise ValueError(f"No yearly cynicism table found in {notebook_path}")

    return max(candidates, key=len)


def build_dataset() -> tuple[pd.DataFrame, pd.DataFrame]:
    by_source = pd.concat(
        [
            extract_yearly_cynicism(source, notebook_path)
            for source, notebook_path in NOTEBOOK_SOURCES.items()
        ],
        ignore_index=True,
    )

    aggregate = (
        by_source.assign(weighted_cynicism=by_source["cynicism"] * by_source["size"])
        .groupby("year", as_index=False)
        .agg(
            articles=("size", "sum"),
            active_sources=("source", "nunique"),
            weighted_cynicism=("weighted_cynicism", "sum"),
        )
    )
    aggregate["cynicism"] = aggregate["weighted_cynicism"] / aggregate["articles"]
    aggregate = aggregate.drop(columns=["weighted_cynicism"])
    return by_source, aggregate


def _label_line_ends(ax: plt.Axes, by_source: pd.DataFrame) -> None:
    by_source = by_source[by_source["size"] >= MIN_SOURCE_YEAR_ARTICLES]
    last_points = (
        by_source.sort_values(["source", "year"])
        .groupby("source", as_index=False)
        .tail(1)
        .sort_values("cynicism")
    )

    min_gap = 0.018
    adjusted = []
    for value in last_points["cynicism"]:
        if adjusted and value - adjusted[-1] < min_gap:
            value = adjusted[-1] + min_gap
        adjusted.append(value)
    last_points = last_points.assign(label_y=adjusted)

    for _, row in last_points.iterrows():
        ax.text(
            row["year"] + 0.18,
            row["label_y"],
            row["source"],
            va="center",
            fontsize=9,
            color="#4f5b66",
        )


def plot(by_source: pd.DataFrame, aggregate: pd.DataFrame) -> Path:
    plt.rcParams.update(
        {
            "figure.dpi": 180,
            "savefig.dpi": 240,
            "font.size": 11,
            "axes.titlesize": 21,
            "axes.labelsize": 12,
            "axes.edgecolor": "#c9ced6",
            "axes.linewidth": 0.8,
            "xtick.color": "#3b4450",
            "ytick.color": "#3b4450",
            "axes.labelcolor": "#27313f",
        }
    )

    fig, ax = plt.subplots(figsize=(18, 10.5))

    colors = {
        "Brown": "#5b8def",
        "Cornell": "#c44e52",
        "Dartmouth": "#2a9d8f",
        "Harvard": "#9d4edd",
        "Princeton": "#f4a261",
        "Stanford": "#6c757d",
        "Yale": "#277da1",
    }

    for source, source_df in by_source.groupby("source", sort=False):
        source_df = source_df[source_df["size"] >= MIN_SOURCE_YEAR_ARTICLES]
        source_df = source_df.sort_values("year")
        ax.plot(
            source_df["year"],
            source_df["cynicism"],
            color=colors[source],
            linewidth=1.45,
            alpha=0.58,
        )
        ax.scatter(
            source_df["year"],
            source_df["cynicism"],
            s=(source_df["size"].clip(lower=20, upper=700) / 700) * 95 + 10,
            color=colors[source],
            alpha=0.54,
            edgecolors="white",
            linewidths=0.5,
        )

    ax.plot(
        aggregate["year"],
        aggregate["cynicism"],
        color="#101820",
        linewidth=4.2,
        marker="o",
        markersize=6,
        label="Article-weighted average",
        zorder=10,
    )

    _label_line_ends(ax, by_source)

    fig.text(
        0.5,
        0.91,
        "Cynicism Prevalence Over Time",
        ha="center",
        va="top",
        fontsize=32,
        color="#111827",
        weight="bold",
    )
    ax.set_ylabel("Cynicism prevalence proxy")
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(xmax=1.0))
    ax.set_ylim(0.16, 0.64)
    ax.set_xlim(2008.7, 2025.4)
    ax.grid(axis="y", color="#e7ebf0", linewidth=1.0)
    ax.grid(axis="x", color="#f0f2f5", linewidth=0.7)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=False, loc="upper left")
    ax.set_xlabel("Year")

    note = (
        "Notes: "
        + " ".join(EXCLUSIONS)
        + f" Source-level lines omit source-years with fewer than {MIN_SOURCE_YEAR_ARTICLES} articles. "
        + "The cynicism column is a prevalence-weighted MFT score, not a raw binary article share."
    )
    fig.text(
        0.07,
        0.032,
        textwrap.fill(note, width=190),
        ha="left",
        va="top",
        fontsize=9,
        color="#687385",
    )

    fig.subplots_adjust(left=0.07, right=0.87, top=0.84, bottom=0.13)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / "cynicism_prevalence_over_time.png"
    fig.savefig(output_path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return output_path


def main() -> None:
    by_source, aggregate = build_dataset()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    by_source.to_csv(OUTPUT_DIR / "cynicism_prevalence_by_source.csv", index=False)
    aggregate.to_csv(OUTPUT_DIR / "cynicism_prevalence_aggregate.csv", index=False)

    output_path = plot(by_source, aggregate)
    print(f"Wrote {output_path.relative_to(ROOT)}")
    print(f"Wrote {(OUTPUT_DIR / 'cynicism_prevalence_by_source.csv').relative_to(ROOT)}")
    print(f"Wrote {(OUTPUT_DIR / 'cynicism_prevalence_aggregate.csv').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
