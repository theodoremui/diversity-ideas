"""Private newspaper opinion archive. All network access is opt-in via the CLI."""

from pathlib import Path

PROJECT = Path(__file__).resolve().parents[3]
DEFAULT_ROOT = PROJECT / "data/archive/opinions_2010_2026"
FIRST, LAST = 2010, 2026
VERSION = "1.0"
