"""Generation is parameterised by target, so v1 and v2 can be generated in one
run without either overwriting the other."""

from scripts.gen_schema import SCHEMA_TARGETS, SchemaTarget


def test_v1_target_keeps_the_existing_paths():
    v1 = next(t for t in SCHEMA_TARGETS if t.name == "v1")
    assert v1.schema_json.as_posix().endswith("schema/schema.json")
    assert v1.schema_out.as_posix().endswith("src/acp/schema.py")
    assert v1.meta_out.as_posix().endswith("src/acp/meta.py")


def test_v2_target_is_isolated_from_v1():
    v2 = next(t for t in SCHEMA_TARGETS if t.name == "v2")
    assert v2.schema_json.as_posix().endswith("schema/v2/schema.json")
    assert v2.schema_out.as_posix().endswith("src/acp/v2/schema.py")
    assert v2.meta_out.as_posix().endswith("src/acp/v2/meta.py")


def test_no_two_targets_share_an_output_path():
    outs = [t.schema_out for t in SCHEMA_TARGETS] + [t.meta_out for t in SCHEMA_TARGETS]
    assert len(outs) == len(set(outs))


def test_targets_are_constructible_standalone(tmp_path):
    t = SchemaTarget(
        name="scratch",
        schema_json=tmp_path / "s.json",
        meta_json=tmp_path / "m.json",
        schema_out=tmp_path / "out.py",
        meta_out=tmp_path / "meta.py",
        version_file=tmp_path / "VERSION",
    )
    assert t.name == "scratch"
