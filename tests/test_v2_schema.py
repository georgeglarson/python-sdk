"""The committed ACP v2 draft bindings preserve the schema's critical identities."""

import json
import re

import pytest
from pydantic import ValidationError

from acp.v2.schema import OtherContentBlock
from scripts.gen_schema import V2_TARGET, _policy_for_target, _preprocess_schema_for_codegen
from scripts.gen_schema_v2_variants import UNION_VARIANT_MODELS_V2


def test_every_named_union_matches_the_preprocessed_schema():
    schema = json.loads(V2_TARGET.schema_json.read_text(encoding="utf-8"))
    prepared = _preprocess_schema_for_codegen(schema, _policy_for_target(V2_TARGET))
    for union_name, names in UNION_VARIANT_MODELS_V2.items():
        definition = prepared["$defs"][union_name]
        members = definition.get("anyOf") or definition.get("oneOf") or []
        assert len(members) == len(names), union_name


def test_equal_arity_v1_traps_have_v2_names():
    assert UNION_VARIANT_MODELS_V2["McpServer"][:3] == (
        "HttpMcpServer",
        "AcpMcpServer",
        "StdioMcpServer",
    )
    assert UNION_VARIANT_MODELS_V2["AuthMethod"][:2] == (
        "TerminalAuthMethod",
        "AgentAuthMethod",
    )


def test_generated_public_classes_are_never_numbered():
    source = V2_TARGET.schema_out.read_text(encoding="utf-8")
    assert re.findall(r"^class ([A-Za-z]+\d+)\b", source, re.MULTILINE) == []


def test_catchall_rejects_a_malformed_known_variant():
    with pytest.raises(ValidationError):
        OtherContentBlock(type="text")
    custom = OtherContentBlock.model_validate({"type": "_custom", "payload": True})
    assert custom.model_extra == {"payload": True}
