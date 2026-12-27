"""Compatibility import for the original frozen research code."""

from importlib import import_module
import sys

sys.modules[__name__] = import_module(f"{__package__}.field_study_designs")
