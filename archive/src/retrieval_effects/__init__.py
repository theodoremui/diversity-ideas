"""Archive and analysis methods for the retrieval effects study."""

from pathlib import Path

# Older imports within this package still resolve through the frozen module paths.
__path__.append(str(Path(__file__).resolve().parent.with_name("collapse_wild")))
