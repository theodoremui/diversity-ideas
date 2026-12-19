# Archived 2023 scripts

These scripts built the original per-campus Parquet files in `data/` and ran
early analyses. They are kept for reference. The current collector is
[`src/ingest/opinions`](../ingest/opinions/README.md).

| Folder | What it holds |
|---|---|
| `scrapers/` | One `<school>2parquet.py` scraper per newspaper; `json_config_scraper.py`, which reads a college's selectors from a JSON file such as `ccny_scraper_config.json` or `juilliard_scraper_config.json`; `berkeley_listing_prewarm.py`, which prefetches Daily Californian listing pages |
| `political_bias/` | Yearly Bipartisan Press bias scores: `liberty_bipartisan_scores.py`, `harvard_bipartisan_scores.py`, and `berkeley_bias_reader.py` to read stored results |
| `analysis/` | `topic_modeling_general.py` (topic embeddings and dispersion); `parquet_year_counts.py` (articles per year) |
| `demos/` | One-off experiments: `gpt2_embedding_demo.py`, `bipartisan_api_demo.py`, `threading_demo.py` |
| `superseded_util/` | Earlier copies of modules now in `src/util`: `ouraws_previous.py`, `ourrequests_previous.py`, `ourembeddings_previous.py`, `ourgraphs_previous.py` and `textutil_copy.py` (the last three are identical to the current versions) |

The scrapers and analyses import `ouraws`, `ourrequests`, `textutil` and
similar helpers as top-level modules, and the bias scripts import them from
`util`. Those helpers live in `src/util`.
