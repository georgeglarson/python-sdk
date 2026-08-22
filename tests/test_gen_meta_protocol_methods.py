"""meta.json grew a third method map in v2; generate_meta must not drop it."""

import json

import pytest

from scripts import gen_meta


@pytest.fixture
def meta_dir(tmp_path, monkeypatch):
    schema_dir = tmp_path / "schema"
    schema_dir.mkdir()
    monkeypatch.setattr(gen_meta, "SCHEMA_DIR", schema_dir)
    monkeypatch.setattr(gen_meta, "VERSION_FILE", schema_dir / "VERSION")
    monkeypatch.setattr(gen_meta, "ROOT", tmp_path)
    (tmp_path / "src" / "acp").mkdir(parents=True)
    return schema_dir


def _write(meta_dir, payload):
    (meta_dir / "meta.json").write_text(json.dumps(payload), encoding="utf-8")


def test_protocol_methods_are_emitted(meta_dir, tmp_path):
    _write(
        meta_dir,
        {
            "version": 2,
            "agentMethods": {"initialize": "initialize"},
            "clientMethods": {"session_update": "session/update"},
            "protocolMethods": {"cancel_request": "$/cancel_request"},
        },
    )
    gen_meta.generate_meta()
    out = (tmp_path / "src" / "acp" / "meta.py").read_text()
    assert "PROTOCOL_METHODS = {'cancel_request': '$/cancel_request'}" in out
    assert "PROTOCOL_VERSION = 2" in out


def test_absent_protocol_methods_emit_an_empty_map(meta_dir, tmp_path):
    _write(
        meta_dir,
        {
            "version": 1,
            "agentMethods": {"initialize": "initialize"},
            "clientMethods": {"session_update": "session/update"},
        },
    )
    gen_meta.generate_meta()
    out = (tmp_path / "src" / "acp" / "meta.py").read_text()
    assert "PROTOCOL_METHODS = {}" in out
    assert "PROTOCOL_VERSION = 1" in out
