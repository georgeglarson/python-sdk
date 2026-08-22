"""Schema refs: the documented entry point is `ACP_SCHEMA_VERSION=<tag> make gen-all`,
so every tag the spec repo publishes must resolve to a tag ref, not a branch ref."""

import pytest

from scripts.gen_all import download_schema, resolve_ref, schema_source_paths, target_for_ref
from scripts.gen_schema import V1_TARGET, V2_TARGET


@pytest.mark.parametrize(
    "version",
    ["schema-v1.21.0", "schema-v2.0.0-alpha.3", "schema-v2.0.0-beta.1", "schema-v2.0.0-rc.1"],
)
def test_published_schema_tags_resolve_to_tag_refs(version):
    assert resolve_ref(version) == f"refs/tags/{version}"


def test_branch_names_still_resolve_to_branch_refs():
    assert resolve_ref("main") == "refs/heads/main"
    assert resolve_ref("some-feature") == "refs/heads/some-feature"


def test_explicit_refs_pass_through():
    assert resolve_ref("refs/tags/schema-v1.21.0") == "refs/tags/schema-v1.21.0"


def test_no_version_defaults_to_main():
    assert resolve_ref(None) == "refs/heads/main"


def test_v2_tag_offers_the_v2_schema_directory():
    paths = schema_source_paths("refs/tags/schema-v2.0.0-alpha.3")
    assert paths == (("schema/v2/schema.unstable.json", "schema/v2/meta.unstable.json"),)


def test_v1_tag_still_prefers_the_v1_directory():
    paths = schema_source_paths("refs/tags/schema-v1.21.0")
    assert paths[0] == ("schema/v1/schema.unstable.json", "schema/v1/meta.unstable.json")


def test_schema_tag_selects_its_isolated_target():
    assert target_for_ref("refs/tags/schema-v1.21.0") == V1_TARGET
    assert target_for_ref("refs/tags/schema-v2.0.0-alpha.3") == V2_TARGET


def test_v2_download_never_writes_the_v1_cache(tmp_path, monkeypatch):
    from scripts import gen_all
    from scripts.gen_schema import SchemaTarget

    target = SchemaTarget(
        name="v2",
        schema_json=tmp_path / "v2" / "schema.json",
        meta_json=tmp_path / "v2" / "meta.json",
        schema_out=tmp_path / "out" / "schema.py",
        meta_out=tmp_path / "out" / "meta.py",
        version_file=tmp_path / "v2" / "VERSION",
    )
    monkeypatch.setattr(gen_all, "fetch_schema_pair", lambda repo, ref: ({"v": 2}, {"version": 2}))
    download_schema("example/spec", "refs/tags/schema-v2.0.0-alpha.3", target)
    assert target.schema_json.exists()
    assert target.meta_json.exists()
    assert target.version_file.read_text() == "refs/tags/schema-v2.0.0-alpha.3\n"
