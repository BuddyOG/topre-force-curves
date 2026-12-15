#!/usr/bin/env python3
"""Package and reproduce fc-3.5.2 against the tagged fc-3.5.1 tree."""

from __future__ import annotations

import argparse
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

# Verification inventories every file in a clean package, including this directory.
sys.dont_write_bytecode = True
import build_force_curve_release as previous


parts = previous.parts
VERSION = "fc-3.5.2"
BASE_VERSION = "fc-3.5.1"
BASE_SHA = "0865792ce03e24f0765f832ace81e2e85c2676f4aeefdb112458d5ea78b128d8"
BASE_SUMS = "dc67f2bbb02dcabeb79645a6e04cecf134aa1f18d37d873a5c2d515bf3b6e62e"
SITE = previous.SITE_MANIFEST_NAME
SUMS = previous.SHA256SUMS_NAME
BASE_RECORD = "SITE_RELEASE_MANIFEST_PRE_FC352.json"
COMPONENT = f"FORCE_CURVE_BENCH_RELEASE_MANIFEST_{VERSION}.json"
ROOT_VIEWER = previous.ROOT_VIEWER_PATH
GENERATED = previous.GENERATED_MUTABLE
EXPLORER = "ec-switch-explorer.html"
# Authentic display model, with front and side sections on the switch centerline.
EXPLORER_SHA = "9c859d45c6b85c5e0be48e0324dbbe424740fe63f36a39b72e0e19f916945c03"
ILLUSTRATED_SHA = "182d7455f1dd1e942fd316ae918b30454c867e921654454b128ac9987a8b7dda"
OG_PATH = "assets/force-curve-library-fc-3.5.2.png"
OG_URL = previous.CANONICAL_PUBLIC_URL + OG_PATH
# Two exact presentation bytestrings, not a wildcard exception for pilot data.
PILOT_DISPLAY = {
    "documentation/subjective-pilot/index.html":
        "5b340e13412400de311d8203e9f9b34e94e56d0f7271d000f9a63df7285519d4",
    "documentation/subjective-pilot/SHA256SUMS.json":
        "779c2fe9ced142d4e960ce8ac4ae17a7f078c9c9cd86f40db2abf9be12d2e31d",
}
OVERLAY = frozenset("""
README.md
documentation/BROWSER_ACCEPTANCE.md
documentation/CITATION.md
documentation/DATA_PROVENANCE.md
documentation/METHOD.md
documentation/PUBLIC_RELEASE.md
documentation/README.md
documentation/RELEASE_NOTES_fc-3.5.2.md
documentation/REPRODUCING.md
documentation/VIEWER_GUIDE.md
documentation/index.html
documentation/research-paper/README.md
documentation/research-paper/AUDIT_2026-12-12.md
generator/domelab_pipeline/packs.py
generator/domelab_pipeline/release_reference/index.release.html
generator/tests/test_force_curve_patch.py
generator/tests/test_viewer_review_build.py
generator/tests/viewer_review_runtime.js
generator/tools/build_force_curve_patch.py
""".split()) | {EXPLORER, OG_PATH} | set(PILOT_DISPLAY)


def _predecessor(path):
    if parts._sha256(path) != BASE_SHA:
        raise ValueError(f"Expected the site manifest from the {BASE_VERSION} tag")
    return previous._read_json(path, f"{BASE_VERSION} manifest")


def _explorer_scope(digest, base):
    """Reject unknown Explorer bytes even with freshly minted site checksums."""
    if digest == EXPLORER_SHA:
        return "combined"
    if digest == base["protection_contract"]["ec_switch_explorer_sha256"]:
        return "bench-only"
    if digest == ILLUSTRATED_SHA and re.fullmatch("[0-9a-f]{64}", ILLUSTRATED_SHA):
        return "illustrated"
    raise ValueError("Unrecognized Explorer: expected a pinned build or the protected predecessor")


def _overlay(scope):
    return OVERLAY - {EXPLORER} if scope == "bench-only" else OVERLAY


def _overlay_inputs(source, scope, illustrated, base):
    """Resolve only declared files. Never stage the CAD file for an alternate build."""
    inputs = {name: previous._resolve_file(source / name, name)
              for name in _overlay(scope) if name != EXPLORER}
    if scope != "bench-only":
        path = illustrated if scope == "illustrated" else source / EXPLORER
        inputs[EXPLORER] = previous._resolve_file(path, EXPLORER)
        if _explorer_scope(parts._sha256(inputs[EXPLORER]), base) != scope:
            raise ValueError(f"Explorer does not match requested package: {scope}")
    return inputs


class _SocialImage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fields = {}

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        key = values.get("property")
        if tag == "meta" and key in ("og:image", "og:image:width", "og:image:height"):
            if key in self.fields or len(values) != len(attrs):
                raise ValueError(f"Ambiguous Open Graph metadata: {key}")
            self.fields[key] = values.get("content")


def _validate_publication(source, asset):
    """Check the real head and PNG first. Adapt only the old validator's literal."""
    head, end, _ = source.partition("</head>")
    tag = f'<meta property="og:image" content="{OG_URL}">'
    if not end or head.count(tag) != 1 or previous.OG_IMAGE_URL in head:
        raise ValueError("Missing or stale Force Curve Library Open Graph image")
    image = asset.read_bytes()
    if (image[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" or b"IDAT" not in image
            or not image.endswith(b"\x00\x00\x00\x00IEND\xaeB\x60\x82") or len(image) < 57):
        raise ValueError("Invalid Open Graph PNG")
    width, height = struct.unpack_from(">II", image, 16)
    parser = _SocialImage()
    parser.feed(head)
    parser.close()
    if not width or not height or parser.fields != {
            "og:image": OG_URL, "og:image:width": str(width), "og:image:height": str(height)}:
        raise ValueError("Open Graph image metadata differs from packaged PNG")
    # Keep the historical checker (including canonical, og:url and placeholder
    # rules) intact; no file, generated output or hash uses the adapted string.
    previous._validate_viewer_publication(
        head.replace(tag, tag.replace(OG_URL, previous.OG_IMAGE_URL)) + end
    )


def _validate_pilot_display(files):
    for name, expected in PILOT_DISPLAY.items():
        if parts._sha256(files[name]) != expected:
            raise ValueError(f"Unexpected pilot display change: {name}")


def _validate_inventory(files, base, *, patch):
    """A patch may add only declared paths and may never remove a base payload."""
    base_rows = previous._manifest_rows(base, f"{BASE_VERSION} inventory")
    expected = set(base_rows) | {SITE, SUMS}
    mutable = set()
    if patch:
        expected |= OVERLAY | {BASE_RECORD, COMPONENT}
        mutable = OVERLAY | GENERATED | {ROOT_VIEWER}
    if set(files) != expected:
        raise ValueError(f"Inventory differs: missing {sorted(expected - set(files))}, "
                         f"extra {sorted(set(files) - expected)}")
    for name in base_rows.keys() - mutable:
        if parts._sha256(files[name]) != base_rows[name]["sha256"]:
            raise ValueError(f"Changed protected {BASE_VERSION} file: {name}")
    if patch:
        _validate_pilot_display(files)
        _explorer_scope(parts._sha256(files[EXPLORER]), base)
    return base_rows


def _regenerate_with_js(root, cache, commit):
    """Run the packaged generator, including its analyzer against every raw binding."""
    with tempfile.TemporaryDirectory(prefix="fc352-js-") as parent:
        stage = Path(parent) / "stage"
        run = subprocess.run(
            [sys.executable, "-B", "-m", "domelab_pipeline.cli", "--cache", os.fspath(cache),
             "--commit", commit, "--out", os.fspath(stage), "--viewer-profile", "release", "--write"],
            cwd=root / "generator", env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"},
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if run.returncode:
            raise RuntimeError(f"Full JavaScript parity regeneration failed: {run.stderr[-2000:]}")
        return {name: previous._read_utf8_exact(path, name)
                for name, path in previous._scan_regular_files(stage).items()}


def _generate(root, base, *, full):
    """Regenerate from the source actually included in the package."""
    commit = base["tool_builds"]["force_curve_bench"]["data_repo_commit"]
    cache = root / "canonical-evidence" / "raw_cache" / f"repo-{commit}"
    # Only the default offline verifier may reuse the SHA-pinned parity proof.
    # The builder and verify --full must reproduce it with Node and jsdom.
    if full:
        stage = _regenerate_with_js(root, cache, commit)
    else:
        stage = previous._regenerate_release_stage(
            root, cache, commit, previous._read_utf8_exact(root / previous.GENERATED_PARITY_PATH, "parity")
        )
    source_ids = previous._source_identities(root)
    previous._validate_stage_metadata(
        stage, source_identities=source_ids, predecessor_files=None,
        evidence_hash=base["evidence_identity"]["evidence_epoch_hash"], repo_commit=commit,
    )
    source = stage["packs/viewer.staged.html"]
    _validate_publication(source, root / OG_PATH)
    build = previous._extract_json_constant(source, "VIEWER_BUILD")
    expected = {"bench_build": VERSION, "mode": "release", "presentation_role": "public_release",
                "release_eligible": True, "canonical_data_release_eligible": True,
                "repo_commit": commit, "data_identity": base["evidence_identity"]["evidence_epoch_hash"],
                "canonical_evidence_identity": base["evidence_identity"]["evidence_epoch_hash"]}
    if any(build.get(key) != value for key, value in expected.items()):
        raise ValueError("Generated viewer has the wrong release or evidence identity")
    # Every regenerated scientific payload is checked against the previous release.
    old_rows = previous._manifest_rows(base, f"{BASE_VERSION} inventory")
    full_paths = {"generated/" + path for path in stage}
    if full_paths != {p for p in old_rows if p.startswith("generated/")}:
        raise ValueError(f"Generated stage inventory differs from {BASE_VERSION}")
    for name in full_paths - GENERATED - {previous.GENERATED_PICKER_PATH}:
        digest = parts._sha256_bytes(stage[name.removeprefix("generated/")].encode("utf-8"))
        if digest != old_rows[name]["sha256"]:
            raise ValueError(f"Scientific stage changed: {name}")
    _check_viewer_data(stage, base, old_rows)
    outputs = {name: stage[name.removeprefix("generated/")].encode("utf-8")
               for name in GENERATED - {previous.GENERATED_MANIFEST_PATH}}
    outputs[ROOT_VIEWER] = outputs[previous.GENERATED_VIEWER_PATH]
    generated_hashes = {name.removeprefix("generated/"):
                        parts._sha256_bytes(outputs[name]) if name in outputs else old_rows[name]["sha256"]
                        for name in full_paths - {previous.GENERATED_MANIFEST_PATH}}
    outputs[previous.GENERATED_MANIFEST_PATH] = parts._json_bytes(generated_hashes)
    return outputs, previous._stage_attestation(stage, source_ids)


def _check_metadata(vtests, records):
    """Validate the new display fields, then remove only those fields for the predecessor check."""
    by_id = {record["test_id"]: record for record in records}
    if len(by_id) != len(records) or len(vtests) != len(records):
        raise ValueError("Missing or duplicate canonical record")
    for row in vtests:
        record = by_id.pop(row["id"], None)
        if not record or row["set"] != record["set"]:
            raise ValueError(f"Incorrect viewer record binding: {row['id']}")
        status = record["status"]
        note = record.get("notes") if status == "pending_review" else None
        if ("metadata_note" not in row or row.pop("metadata_status", None) != status
                or row.pop("metadata_note") != note):
            raise ValueError(f"Viewer metadata differs from canonical record: {row['id']}")


def _check_viewer_data(stage, base, old_rows):
    """Only the two metadata fields and generator identity fields may change."""
    attestation = base["generation_attestation"]
    vtests = json.loads(stage["packs/viewer_vtests.json"])
    records = json.loads(stage["bench_tests.staged.json"])
    _check_metadata(vtests, records)
    expected_runs = {r["set"]: [p.rsplit("/", 1)[-1] for p in r["provenance"]["raw_paths"]]
                     for r in records}
    if previous._extract_json_constant(stage["packs/viewer.staged.html"], "CANONICAL_RUNS") != expected_runs:
        raise ValueError("Viewer CSV bindings differ from canonical records")
    schema = json.loads(stage["schema_meta.staged.json"])
    exclusion = json.loads(stage["exclusion_manifest.json"])
    schema["config_hash"] = exclusion["config_hash"] = attestation["config_hash"]
    schema["provenance_hashes"].update({
        "bundle_hash": attestation["config_hash"],
        "generator_source_hash": attestation["generator_source_hash"],
        "release_reference_hash": attestation["release_reference_hash"],
    })
    historical = {
        previous.GENERATED_VTESTS_PATH: json.dumps(vtests, sort_keys=True, separators=(",", ":"),
                                                  ensure_ascii=False),
        previous.GENERATED_SCHEMA_PATH: json.dumps(schema, sort_keys=True, indent=1, ensure_ascii=False),
        previous.GENERATED_EXCLUSION_PATH: json.dumps(exclusion, sort_keys=True, indent=1, ensure_ascii=False),
    }
    for name, original in historical.items():
        if parts._sha256_bytes((original + "\n").encode("utf-8")) != old_rows[name]["sha256"]:
            raise ValueError(f"Unexpected change to predecessor data in {name}")


def _records(root, base, attestation):
    files = previous._scan_regular_files(root)
    old_force = base["tool_builds"]["force_curve_bench"]
    force = {**old_force, "build": VERSION, "sha256": parts._sha256(files[ROOT_VIEWER])}
    digest = parts._sha256(files[EXPLORER])
    scope = _explorer_scope(digest, base)
    explorer = base["tool_builds"]["ec_switch_explorer"]
    if scope != "bench-only":
        version = "illustrated-01" if scope == "illustrated" else "cad-04.2"
        explorer = {"path": EXPLORER, "sha256": digest, "build": version,
                    "status": "updated", "predecessor_sha256": explorer["sha256"]}
    publication = {"git_tag": VERSION, "canonical_public_url": previous.CANONICAL_PUBLIC_URL,
                   "og_image_url": OG_URL}
    overlay = _overlay(scope) | GENERATED | {ROOT_VIEWER}
    records = parts._entries({name: files[name] for name in overlay})
    predecessor = {"git_tag": BASE_VERSION, "manifest_path": BASE_RECORD, "manifest_sha256": BASE_SHA,
                   "sha256sums_sha256": BASE_SUMS, "package_id": base["package_id"]}
    component = {"manifest_version": 1, "package_id": f"force-curve-bench-{VERSION}",
                 "artifact_role": "public_force_curve_bench_release", "bench_build": VERSION,
                 "release_eligible": True, "publication": publication, "predecessor": predecessor,
                 "evidence_identity": base["evidence_identity"], "generation_attestation": attestation,
                 "scope": scope, "files": records}
    component_bytes = parts._json_bytes(component)
    component_hash = parts._sha256_bytes(component_bytes)
    previous_binding = base["component_manifests"]["force_curve_bench"]
    bindings = {**base["component_manifests"], "historical_fc351": previous_binding,
                "force_curve_bench": {"path": COMPONENT, "package_id": component["package_id"],
                                      "bench_build": VERSION, "sha256": component_hash}}
    rows = []
    old = previous._manifest_rows(base, f"{BASE_VERSION} inventory")
    for name in sorted(set(files) - {SITE, SUMS} | {COMPONENT}):
        if name == COMPONENT:
            rows.append({"path": name, "component": "force_curve_component_manifest",
                         "bytes": len(component_bytes), "sha256": component_hash})
            continue
        role = old.get(name, {}).get("component", "force_curve_overlay")
        if name == EXPLORER and scope != "bench-only":
            role = "ec_switch_explorer_entrypoint"
        if name == BASE_RECORD:
            role = "predecessor_site_record"
        if name in (previous_binding["path"], base["predecessor_site_release"]["manifest_path"]):
            role = "historical_release_record"
        rows.append({"path": name, "component": role, "bytes": files[name].stat().st_size,
                     "sha256": parts._sha256(files[name])})
    site = {**base, "package_id": f"force-curve-bench-site-{VERSION}-{scope}",
            "publication": publication, "predecessor_site_release": predecessor,
            "tool_builds": {**base["tool_builds"], "force_curve_bench": force,
                            "ec_switch_explorer": explorer},
            "protection_contract": {**base["protection_contract"], "ec_switch_explorer_sha256": digest},
            "component_manifests": bindings, "generation_attestation": attestation,
            "overlay": {"policy_name": VERSION, "root_viewer_source": previous.GENERATED_VIEWER_PATH,
                        "predecessor_site_record": BASE_RECORD, "paths": sorted(overlay)},
            "files": rows}
    return component_bytes, parts._json_bytes(site)


def _checked_hashes(files):
    """Reject an incomplete or modified extraction before running its generator."""
    expected = {name: parts._sha256(path) for name, path in files.items() if name != SUMS}
    canonical = "".join(f"{expected[name]}  {name}\n" for name in sorted(expected)).encode("utf-8")
    if files[SUMS].read_bytes() != canonical:
        raise ValueError("Checksum inventory mismatch")
    return expected


def verify(root, *, full=False):
    files = previous._scan_regular_files(root)
    base = _predecessor(files[BASE_RECORD])
    _validate_inventory(files, base, patch=True)
    expected = _checked_hashes(files)
    previous._validate_subjective_pilot_inventory(root)
    outputs, attestation = _generate(root, base, full=full)
    for name, content in outputs.items():
        if files[name].read_bytes() != content:
            raise ValueError(f"Published bytes differ from regeneration: {name}")
    component, site = _records(root, base, attestation)
    if files[COMPONENT].read_bytes() != component or files[SITE].read_bytes() != site:
        raise ValueError("Published manifest differs from expected contents")
    if previous._scan_regular_files(root) != files or _checked_hashes(files) != expected:
        raise ValueError("Package changed during verification")
    return {"status": "PASS", "file_count": len(files), "force_build": VERSION,
            "scope": _explorer_scope(expected[EXPLORER], base), "explorer_sha256": expected[EXPLORER],
            "og_image_sha256": expected[OG_PATH],
            "js_parity": "recomputed" if full else "verified_sealed_report",
            "index_sha256": expected[ROOT_VIEWER], "manifest_sha256": expected[SITE]}


def build(base_root, source, output, *, bench_only=False, illustrated=None):
    if bench_only and illustrated is not None:
        raise ValueError("--bench-only and --illustrated are mutually exclusive")
    if illustrated is not None and not re.fullmatch("[0-9a-f]{64}", ILLUSTRATED_SHA):
        raise ValueError("Illustrated Explorer SHA-256 has not been pinned")
    base = _predecessor(base_root / SITE)
    base_files = previous._scan_regular_files(base_root)
    _validate_inventory(base_files, base, patch=False)
    if parts._sha256(base_files[SUMS]) != BASE_SUMS:
        raise ValueError(f"Expected the checksum inventory from the {BASE_VERSION} tag")
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"Output already exists: {output}")
    if output.is_relative_to(base_root) or output.is_relative_to(source):
        raise ValueError("Choose an output outside the source and predecessor")
    scope = "illustrated" if illustrated is not None else "bench-only" if bench_only else "combined"
    overlay = _overlay(scope)
    inputs = _overlay_inputs(source, scope, illustrated, base)
    _validate_pilot_display(inputs)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".fc352-") as work:
        root = Path(work) / "package"
        preserved = {name: path for name, path in base_files.items()
                     if name not in overlay | GENERATED | {SITE, SUMS, ROOT_VIEWER}}
        parts._copy_files(preserved, root)
        parts._copy_file(base_files[SITE], root / BASE_RECORD)
        parts._copy_files(inputs, root)
        if _explorer_scope(parts._sha256(root / EXPLORER), base) != scope:
            raise ValueError(f"Staged Explorer does not match requested package: {scope}")
        outputs, attestation = _generate(root, base, full=True)
        for name, content in outputs.items():
            parts._write_exclusive(root / name, content)
        component, site = _records(root, base, attestation)
        parts._write_exclusive(root / COMPONENT, component)
        parts._write_exclusive(root / SITE, site)
        parts._write_sha256sums(root)
        result = verify(root)
        result["js_parity"] = "recomputed"
        root.rename(output)
        return result


def _absolute_path(path):
    absolute = path.resolve()
    if os.name != "nt":
        return absolute
    # The frozen raw cache includes deeply nested acquisition names. Support
    # extraction even with Windows' system-wide long-path policy disabled.
    value = str(absolute)
    prefix = "\\\\?\\"
    if value.startswith(prefix):
        return absolute
    return Path(prefix + ("UNC\\" + value[2:] if value.startswith("\\\\") else value))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("build")
    variants = create.add_mutually_exclusive_group()
    variants.add_argument("--bench-only", action="store_true",
                          help="keep the fc-3.5.1 Explorer without copying a new one")
    variants.add_argument("--illustrated", metavar="PATH", type=Path,
                          help="include only this pinned illustrative Explorer instead of the CAD edition")
    for option in ("base-release", "release-source", "output"):
        create.add_argument("--" + option, required=True, type=Path)
    check = commands.add_parser("verify")
    check.add_argument("package", type=Path)
    check.add_argument("--full", action="store_true", help="recompute the parity report with Node/jsdom")
    args = parser.parse_args()
    try:
        if args.command == "build":
            result = build(_absolute_path(args.base_release), _absolute_path(args.release_source),
                           _absolute_path(args.output), bench_only=args.bench_only,
                           illustrated=_absolute_path(args.illustrated) if args.illustrated else None)
        else:
            result = verify(_absolute_path(args.package), full=args.full)
    except (OSError, KeyError, ValueError, RuntimeError) as error:
        print(json.dumps({"status": "FAIL", "error": str(error)}), file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
