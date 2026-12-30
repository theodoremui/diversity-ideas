"""Private newspaper opinion archive. All network access is opt-in via the CLI."""

from pathlib import Path
from datetime import date

PACKAGE = Path(__file__).resolve().parent
PROJECT = PACKAGE.parents[2]
DEFAULT_ROOT = PROJECT / "data/corpus/opinions_2010_2026"
# The news desk reuses the same collector with its own private root.
NEWS_ROOT = PROJECT / "data/corpus/news_2010_2026"
DESKS = ("opinion", "news")
FIRST, LAST = 1700, max(2026, date.today().year)
