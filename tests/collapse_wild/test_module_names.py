"""The frozen study's imports must keep sharing state with the renamed modules."""

from importlib import import_module

import pytest


MODULE_NAMES = [
    ("cleaning", "article_cleaning"),
    ("corpus", "archive_corpus"),
    ("coverage", "archive_coverage"),
    ("designs", "field_study_designs"),
    ("first_stage", "ai_exposure"),
    ("grounding", "local_grounding"),
    ("novelty", "entity_novelty"),
    ("perturb", "rewording_checks"),
    ("pipeline", "campus_pipeline"),
    ("reading_rule", "claim_decisions"),
    ("settings", "study_settings"),
    ("topics", "topic_reweighting"),
    ("writers", "writer_cohorts"),
]


@pytest.mark.parametrize("package", ["src.collapse_wild", "src.retrieval_effects"])
@pytest.mark.parametrize("old,new", MODULE_NAMES)
def test_legacy_and_descriptive_imports_share_module(package, old, new):
    assert import_module(f"{package}.{old}") is import_module(f"{package}.{new}")
