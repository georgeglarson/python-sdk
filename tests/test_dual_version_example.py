"""The dual-version example keeps both protocol surfaces importable."""

import importlib


def test_example_imports_and_builds_both_agents():
    module = importlib.import_module("examples.dual_version_agent")
    assert module.build_v1_agent() is not None
    assert module.build_v2_agent() is not None
