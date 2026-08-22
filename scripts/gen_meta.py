#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from scripts.gen_schema import SchemaTarget

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "schema"
VERSION_FILE = SCHEMA_DIR / "VERSION"


def main() -> None:
    generate_meta()


def generate_meta(target: SchemaTarget | None = None) -> None:
    """Emit the method constants for one schema target.

    Omitting `target` keeps the v1 paths, which is what every existing caller
    expects. The import is deferred to type-checking time so this module stays
    free of the code generator's heavy imports.
    """
    if target is None:
        meta_json = SCHEMA_DIR / "meta.json"
        out_py = ROOT / "src" / "acp" / "meta.py"
        version_file = VERSION_FILE
    else:
        meta_json = target.meta_json
        out_py = target.meta_out
        version_file = target.version_file
    if not meta_json.exists():
        raise SystemExit(f"{meta_json} not found. Run gen_schema.py first.")

    data = json.loads(meta_json.read_text("utf-8"))
    agent_methods = data.get("agentMethods", {})
    client_methods = data.get("clientMethods", {})
    protocol_methods = data.get("protocolMethods", {})
    version = data.get("version", 1)
    try:
        source = meta_json.relative_to(ROOT).as_posix()
    except ValueError:  # target outside the repo root (tests use tmp dirs)
        source = meta_json.name
    header_lines = [f"# Generated from {source}. Do not edit by hand."]
    if version_file.exists():
        ref = version_file.read_text("utf-8").strip()
        if ref:
            header_lines.append(f"# Schema ref: {ref}")

    out_py.parent.mkdir(parents=True, exist_ok=True)
    out_py.write_text(
        "\n".join(header_lines)
        + "\n"
        + f"AGENT_METHODS = {agent_methods!r}\n"
        + f"CLIENT_METHODS = {client_methods!r}\n"
        + f"PROTOCOL_METHODS = {protocol_methods!r}\n"
        + f"PROTOCOL_VERSION = {int(version)}\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
