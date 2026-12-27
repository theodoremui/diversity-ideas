"""Shared methods for Retrieval-Augmented Drafting and its earlier pilot.

The legacy imports preserve the module names used by frozen research code.
"""

from pathlib import Path

__path__.append(str(Path(__file__).resolve().parent.with_name("collapse_wild") / "legacy_imports"))
