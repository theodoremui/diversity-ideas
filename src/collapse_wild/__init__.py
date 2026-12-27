"""Compatibility package for the original frozen research imports.

The implementation lives in ``src.retrieval_effects``. This path remains so
that the frozen experiment and its borrowed code can use their original imports.
"""

from pathlib import Path

_package_dir = Path(__file__).resolve().parent
__path__.append(str(_package_dir.with_name("retrieval_effects")))
__path__.append(str(_package_dir / "legacy_imports"))
