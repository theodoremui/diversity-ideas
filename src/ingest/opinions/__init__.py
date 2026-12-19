"""Private newspaper opinion archive. All network access is opt-in via the CLI."""

from pathlib import Path

PACKAGE = Path(__file__).resolve().parent
PROJECT = PACKAGE.parents[2]
DEFAULT_ROOT = PROJECT / "data/archive/opinions_2010_2026"
FIRST, LAST = 2010, 2026
VERSION = "1.4"
# Inventory-only schema changes do not invalidate previously tested layouts.
PILOT_VERSION = "1.1"
