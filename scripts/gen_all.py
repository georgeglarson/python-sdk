#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from scripts import gen_meta, gen_schema, gen_signature  # noqa: E402  pylint: disable=wrong-import-position

SCHEMA_DIR = ROOT / "schema"
SCHEMA_JSON = SCHEMA_DIR / "schema.json"
META_JSON = SCHEMA_DIR / "meta.json"
VERSION_FILE = SCHEMA_DIR / "VERSION"

DEFAULT_REPO = "agentclientprotocol/agent-client-protocol"
LEGACY_SCHEMA_PATHS = ("schema/schema.unstable.json", "schema/meta.unstable.json")
V1_SCHEMA_PATHS = ("schema/v1/schema.unstable.json", "schema/v1/meta.unstable.json")
V2_SCHEMA_PATHS = ("schema/v2/schema.unstable.json", "schema/v2/meta.unstable.json")

# Schema releases are SemVer and may carry a prerelease suffix: every ACP v2 tag
# so far is `schema-v2.0.0-alpha.N`.
SCHEMA_TAG_RE = r"schema-v(\d+)\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?"
SCHEMA_TAG_REF_RE = rf"refs/tags/{SCHEMA_TAG_RE}"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Regenerate schema.py and meta.py from the ACP schema.")
    parser.add_argument(
        "--version",
        "-v",
        help=(
            "Git ref (tag/branch) of agentclientprotocol/agent-client-protocol to fetch the schema from. "
            "If omitted, uses the cached schema files or falls back to 'main' when missing."
        ),
    )
    parser.add_argument(
        "--repo",
        default=os.environ.get("ACP_SCHEMA_REPO", DEFAULT_REPO),
        help="Source repository providing schema.json/meta.json (default: %(default)s)",
    )
    parser.add_argument(
        "--no-download",
        action="store_true",
        help="Skip downloading schema files even when a version is provided.",
    )
    parser.set_defaults(format_output=True)
    parser.add_argument(
        "--no-format",
        dest="format_output",
        action="store_false",
        help="Skip formatting generated Python files after regeneration.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force schema download even if the requested ref is already cached locally.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    version = args.version or os.environ.get("ACP_SCHEMA_VERSION")
    repo = args.repo
    ref = resolve_ref(version) if version else _cached_ref(gen_schema.V1_TARGET)
    target = target_for_ref(ref)
    should_download = _should_download(args, version, target)

    if should_download:
        ref = resolve_ref(version)
        target = target_for_ref(ref)
        download_schema(repo, ref, target)

    if not (target.schema_json.exists() and target.meta_json.exists()):
        print(f"{target.schema_json} or {target.meta_json} missing; run with --version to fetch them.", file=sys.stderr)
        sys.exit(1)

    gen_schema.generate_schema(target)
    gen_meta.generate_meta(target)
    if target == gen_schema.V1_TARGET:
        gen_signature.gen_signature(ROOT / "src" / "acp")
    if args.format_output:
        format_generated_files(target)

    if ref:
        print(f"Generated schema using ref: {ref}")
    else:
        print("Generated schema using local schema files")


def format_generated_files(target: gen_schema.SchemaTarget | None = None) -> None:
    target = target or gen_schema.V1_TARGET
    files = [target.schema_out, target.meta_out]
    if target == gen_schema.V1_TARGET:
        files.extend([
            ROOT / "src" / "acp" / "interfaces.py",
            ROOT / "src" / "acp" / "agent" / "connection.py",
            ROOT / "src" / "acp" / "client" / "connection.py",
        ])
    subprocess.check_call(  # noqa: S603
        [sys.executable, "-m", "ruff", "check", "--fix", "--exit-zero", *(str(path) for path in files)]
    )
    subprocess.check_call([sys.executable, "-m", "ruff", "format", *(str(path) for path in files)])  # noqa: S603


def _should_download(
    args: argparse.Namespace, version: str | None, target: gen_schema.SchemaTarget | None = None
) -> bool:
    target = target or gen_schema.V1_TARGET
    env_override = os.environ.get("ACP_SCHEMA_DOWNLOAD")
    if env_override is not None:
        return env_override.lower() in {"1", "true", "yes"}
    if args.no_download:
        return False
    if version:
        if not target.schema_json.exists() or not target.meta_json.exists():
            return True
        cached = _cached_ref(target)
        if args.force:
            return True
        return cached != resolve_ref(version)
    return not (target.schema_json.exists() and target.meta_json.exists())


def resolve_ref(version: str | None) -> str:
    if not version:
        return "refs/heads/main"
    if version.startswith("refs/"):
        return version
    if re.fullmatch(SCHEMA_TAG_RE, version):
        return f"refs/tags/{version}"
    if re.fullmatch(r"v?\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?", version):
        value = version if version.startswith("v") else f"v{version}"
        return f"refs/tags/{value}"
    return f"refs/heads/{version}"


def target_for_ref(ref: str | None) -> gen_schema.SchemaTarget:
    match = re.fullmatch(SCHEMA_TAG_REF_RE, ref or "")
    return gen_schema.V2_TARGET if match and match.group(1) == "2" else gen_schema.V1_TARGET


def download_schema(repo: str, ref: str, target: gen_schema.SchemaTarget | None = None) -> None:
    target = target or target_for_ref(ref)
    target.schema_json.parent.mkdir(parents=True, exist_ok=True)
    try:
        schema_data, meta_data = fetch_schema_pair(repo, ref)
    except RuntimeError as exc:  # pragma: no cover - network error path
        print(exc, file=sys.stderr)
        sys.exit(1)

    target.schema_json.write_text(json.dumps(schema_data, indent=2) + "\n", encoding="utf-8")
    target.meta_json.write_text(json.dumps(meta_data, indent=2) + "\n", encoding="utf-8")
    target.version_file.write_text(ref + "\n", encoding="utf-8")
    print(f"Fetched schema and meta from {repo}@{ref}")


def fetch_schema_pair(repo: str, ref: str) -> tuple[dict, dict]:
    errors = []
    for schema_path, meta_path in schema_source_paths(ref):
        schema_url = f"https://raw.githubusercontent.com/{repo}/{ref}/{schema_path}"
        meta_url = f"https://raw.githubusercontent.com/{repo}/{ref}/{meta_path}"
        try:
            return fetch_json(schema_url), fetch_json(meta_url)
        except RuntimeError as exc:
            errors.append(str(exc))

    attempted = "\n".join(f"- {error}" for error in errors)
    raise RuntimeError(f"Failed to fetch schema and meta from {repo}@{ref}. Attempts:\n{attempted}")


def schema_source_paths(ref: str) -> tuple[tuple[str, str], ...]:
    """Candidate (schema, meta) paths to try, most likely first.

    `fetch_schema_pair` walks these until one resolves, so an extra candidate
    costs at most one failed fetch and never changes an outcome that already
    worked.
    """
    match = re.fullmatch(SCHEMA_TAG_REF_RE, ref)
    if match:
        if match.group(1) == "2":
            return (V2_SCHEMA_PATHS,)
        return (V1_SCHEMA_PATHS, LEGACY_SCHEMA_PATHS)
    return (LEGACY_SCHEMA_PATHS, V1_SCHEMA_PATHS)


def fetch_json(url: str) -> dict:
    try:
        with urllib.request.urlopen(url) as response:  # noqa: S310 - trusted source configured by repo
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Failed to fetch {url}: {exc}") from exc


def _cached_ref(target: gen_schema.SchemaTarget | None = None) -> str | None:
    target = target or gen_schema.V1_TARGET
    if target.version_file.exists():
        return target.version_file.read_text(encoding="utf-8").strip() or None
    return None


if __name__ == "__main__":
    main()
