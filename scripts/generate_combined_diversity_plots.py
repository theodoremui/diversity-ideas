import json
import re
from io import StringIO
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from scipy.stats import linregress


ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK_DIR = ROOT / "notebooks" / "2024"
DATA_DIR = ROOT / "data"
LEGACY_OPINION_DIR = DATA_DIR / "legacy_2023" / "opinion"

SCHOOLS = {
    "brown": "Brown",
    "cornell": "Cornell",
    "dartmouth": "Dartmouth",
    "harvard": "Harvard",
    "princeton": "Princeton",
    "stanford": "Stanford",
    "upenn": "Upenn",
    "yale": "Yale",
}


def _html_outputs(notebook):
    for cell in notebook["cells"]:
        for output in cell.get("outputs", []):
            data = output.get("data", {})
            html = data.get("text/html")
            if not html:
                continue
            yield "".join(html) if isinstance(html, list) else html


def _stream_outputs(notebook):
    for cell in notebook["cells"]:
        for output in cell.get("outputs", []):
            text = output.get("text")
            if text:
                yield "".join(text) if isinstance(text, list) else text


def _load_dataframe_from_html(slug, notebook):
    for html in _html_outputs(notebook):
        if "mentions-norm" not in html or "pairwise" not in html:
            continue
        df = pd.read_html(StringIO(html))[0]
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [
                parts[1] if str(parts[0]).startswith("Unnamed") else parts[0]
                for parts in df.columns
            ]
        df = df.rename(columns={df.columns[0]: "year"})
        df["year"] = pd.to_numeric(df["year"], errors="coerce")
        df = df.dropna(subset=["year"])
        df["year"] = df["year"].astype(int)
        df["college"] = SCHOOLS[slug]
        return df
    raise ValueError(f"No results dataframe output found for {slug}")


def _load_dataframe_from_printed_results(slug, notebook):
    rows = []
    pattern = re.compile(
        r"^(20\d{2})\s+(\d+)\s+[-+]?\d+\.\d+\s+([-+]?\d+\.\d+)",
        re.MULTILINE,
    )

    for text in _stream_outputs(notebook):
        if "year" not in text or "pairwise" not in text:
            continue
        for year, size, pairwise in pattern.findall(text):
            rows.append(
                {
                    "year": int(year),
                    "size": int(size),
                    "pairwise": float(pairwise),
                }
            )
        if rows:
            break

    if not rows:
        raise ValueError(f"No printed yearly results found for {slug}")

    df = pd.DataFrame(rows)

    parquet_map = {
        "upenn": "upenn-opinion.parquet",
    }
    source = LEGACY_OPINION_DIR / parquet_map[slug]
    raw = pd.read_parquet(source)
    diversity_words = [
        "diversity",
        "equity",
        "inclusion",
        "inclusive",
        "inclusivity",
        "equality",
        "equal opportunity",
        "social justice",
        "racial justice",
        "multi-cultural",
        "multicultural",
        "intercultural",
        "intersectional",
        "intersectionality",
        "anti-discrimination",
    ]
    lemmatizer = WordNetLemmatizer()
    english_stopwords = set(stopwords.words("english"))
    diversity_pattern = "|".join(lemmatizer.lemmatize(w) for w in diversity_words)

    def count_diversity_words(text):
        cleaned = " ".join(
            lemmatizer.lemmatize(word.lower())
            for word in str(text).split()
            if word not in english_stopwords
        )
        if len(cleaned) <= 100:
            return None
        return len(re.findall(diversity_pattern, cleaned))

    counts = raw.assign(diversity_words=raw["body"].apply(count_diversity_words))
    counts = (
        counts.dropna(subset=["diversity_words"])
        .groupby("year")["diversity_words"]
        .sum()
        .reset_index()
    )
    df = df.merge(counts, on="year", how="left")
    df["mentions-norm"] = df["diversity_words"] / df["size"]
    df["college"] = SCHOOLS[slug]
    return df


def load_results():
    frames = []
    for slug in SCHOOLS:
        notebook = json.loads((NOTEBOOK_DIR / f"{slug}.ipynb").read_text())
        if slug == "upenn":
            frame = _load_dataframe_from_printed_results(slug, notebook)
        else:
            frame = _load_dataframe_from_html(slug, notebook)
        frames.append(frame[["college", "year", "mentions-norm", "pairwise"]])
    return pd.concat(frames, ignore_index=True).sort_values(["college", "year"])


def plot_metric(df, metric, ylabel, title, output_path):
    fig, ax = plt.subplots(figsize=(12, 7))
    colors = plt.cm.tab10.colors

    for idx, (college, group) in enumerate(df.groupby("college", sort=True)):
        group = group.sort_values("year")
        color = colors[idx % len(colors)]
        ax.scatter(
            group["year"],
            group[metric],
            color=color,
            alpha=0.45,
            s=22,
        )
        if len(group) >= 2:
            fit = linregress(group["year"], group[metric])
            years = pd.Series([group["year"].min(), group["year"].max()])
            ax.plot(
                years,
                fit.intercept + fit.slope * years,
                color=color,
                linewidth=2.2,
                label=college,
            )

    ax.set_title(title)
    ax.set_xlabel("Year")
    ax.set_ylabel(ylabel)
    ax.grid(True, alpha=0.25)
    ax.legend(title="College", bbox_to_anchor=(1.02, 1), loc="upper left")
    fig.tight_layout()
    fig.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def main():
    DATA_DIR.mkdir(exist_ok=True)
    combined = load_results()
    combined.to_csv(DATA_DIR / "combined_diversity_metrics.csv", index=False)

    plot_metric(
        combined,
        "mentions-norm",
        "Diversity mentions per article",
        "Explicit Diversity Mentions by College",
        DATA_DIR / "combined_diversity_mentions_trends.png",
    )
    plot_metric(
        combined,
        "pairwise",
        "Normalized pairwise cosine dispersion",
        "Normalized Pairwise Cosine Dispersion by College",
        DATA_DIR / "combined_pairwise_dispersion_trends.png",
    )


if __name__ == "__main__":
    main()
