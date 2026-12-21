"""Private newspaper opinion archive. All network access is opt-in via the CLI."""

from pathlib import Path

PACKAGE = Path(__file__).resolve().parent
PROJECT = PACKAGE.parents[2]
DEFAULT_ROOT = PROJECT / "data/corpus/opinions_2010_2026"
# The news desk reuses the same collector with its own private root.
NEWS_ROOT = PROJECT / "data/corpus/news_2010_2026"
DESKS = ("opinion", "news")
# The 2023 per-campus opinion Parquet files, relative to the project. Git LFS
# still knows them by their original data/<name> paths.
LEGACY = Path("data/legacy_2023/opinion")
LFS_PATH = Path("data")
FIRST, LAST = 2010, 2026
VERSION = "1.4"
# Inventory-only schema changes do not invalidate previously tested layouts.
PILOT_VERSION = "1.1"
