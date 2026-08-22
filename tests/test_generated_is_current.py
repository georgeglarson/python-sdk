"""Committed schema and metadata outputs match isolated fresh generation."""

import subprocess
import sys
from dataclasses import replace

import pytest

from scripts.gen_meta import generate_meta
from scripts.gen_schema import ROOT, SCHEMA_TARGETS, generate_schema


def _formatted_like_committed(content: bytes, filename) -> bytes:
    checked = subprocess.run(  # noqa: S603
        [
            sys.executable,
            "-m",
            "ruff",
            "check",
            "--fix",
            "--exit-zero",
            "--stdin-filename",
            str(filename),
            "-",
        ],
        input=content,
        capture_output=True,
        check=True,
        cwd=ROOT,
    ).stdout
    return subprocess.run(  # noqa: S603
        [
            sys.executable,
            "-m",
            "ruff",
            "format",
            "--stdin-filename",
            str(filename),
            "-",
        ],
        input=checked,
        capture_output=True,
        check=True,
        cwd=ROOT,
    ).stdout


@pytest.mark.parametrize("target", SCHEMA_TARGETS, ids=lambda target: target.name)
def test_generated_outputs_match_committed_without_mutating_the_tree(target, tmp_path):
    isolated = replace(
        target,
        schema_out=tmp_path / target.name / "schema.py",
        meta_out=tmp_path / target.name / "meta.py",
    )
    generate_schema(isolated)
    generate_meta(isolated)
    assert (
        _formatted_like_committed(isolated.schema_out.read_bytes(), target.schema_out) == target.schema_out.read_bytes()
    )
    assert _formatted_like_committed(isolated.meta_out.read_bytes(), target.meta_out) == target.meta_out.read_bytes()
