#!/usr/bin/env python3
"""Package and reproduce the fc-3.5.1 maintenance release against the tagged fc-3.5 tree."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

# Verification inventories every file in a clean package, including this directory.
sys.dont_write_bytecode = True
import build_force_curve_release as previous


parts = previous.parts
VERSION = "fc-3.5.1"
BASE_SHA = "9daf857311756d08457ef2a49fbe3be1663796a57948fa7af7e3e2788263938e"
BASE_SUMS = "4e7822179bd5ec73574a20e85392718b84c64a6c2bc070deb4cc1b3a9eb7a3ff"
SITE = previous.SITE_MANIFEST_NAME
SUMS = previous.SHA256SUMS_NAME
BASE_RECORD = "SITE_RELEASE_MANIFEST_PRE_FC351.json"
COMPONENT = f"FORCE_CURVE_BENCH_RELEASE_MANIFEST_{VERSION}.json"
ROOT_VIEWER = previous.ROOT_VIEWER_PATH
GENERATED = previous.GENERATED_MUTABLE
OVERLAY = frozenset("""
README.md
documentation/BROWSER_ACCEPTANCE.md
documentation/CITATION.md
documentation/DATA_PROVENANCE.md
documentation/DATA_UPDATES.md
documentation/PUBLIC_RELEASE.md
documentation/README.md
documentation/RELEASE_NOTES_fc-3.5.1.md
documentation/REPRODUCING.md
documentation/VIEWER_GUIDE.md
documentation/index.html
documentation/research-paper/README.md
documentation/testing-sop/EXCEPTION_CHECKLIST.md
documentation/testing-sop/IMPORTER_GUIDE.md
documentation/testing-sop/NEW_DOME_CHECKLIST.md
documentation/testing-sop/README.md
documentation/testing-sop/SOP.md
documentation/prospective-study/v1.1/README.md
documentation/prospective-study/v1.1/make_schedules.py
documentation/prospective-study/v1.1/primary_analysis.py
documentation/prospective-study/v1.1/AMENDMENT_MANIFEST.json
generator/domelab_pipeline/packs.py
generator/domelab_pipeline/pipeline.py
generator/domelab_pipeline/release_reference/index.release.html
generator/tests/test_force_curve_patch.py
generator/tests/test_prospective_amendment.py
generator/tests/test_viewer_review_build.py
generator/tests/viewer_offline_battery.js
generator/tests/viewer_review_runtime.js
generator/tools/build_force_curve_patch.py
""".split())


def _predecessor(path):
    if parts._sha256(path) != BASE_SHA:
        raise ValueError("Expected the site manifest from the fc-3.5 tag")
    return previous._read_json(path, "fc-3.5 manifest")


def _validate_inventory(files, base, *, patch):
    """A patch may add only declared paths and may never remove a base payload."""
    base_rows = previous._manifest_rows(base, "fc-3.5 inventory")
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
            raise ValueError(f"Changed protected fc-3.5 file: {name}")
    return base_rows


def _generate(root, base):
    """Regenerate from the source actually included in the package."""
    commit = base["tool_builds"]["force_curve_bench"]["data_repo_commit"]
    cache = root / "canonical-evidence" / "raw_cache" / f"repo-{commit}"
    stage = previous._regenerate_release_stage(
        root, cache, commit, previous._read_utf8_exact(root / previous.GENERATED_PARITY_PATH, "parity")
    )
    source_ids = previous._source_identities(root)
    previous._validate_stage_metadata(
        stage, source_identities=source_ids, predecessor_files=None,
        evidence_hash=base["evidence_identity"]["evidence_epoch_hash"], repo_commit=commit,
    )
    source = stage["packs/viewer.staged.html"]
    previous._validate_viewer_publication(source)
    build = previous._extract_json_constant(source, "VIEWER_BUILD")
    expected = {"bench_build": VERSION, "mode": "release", "presentation_role": "public_release",
                "release_eligible": True, "canonical_data_release_eligible": True,
                "repo_commit": commit, "data_identity": base["evidence_identity"]["evidence_epoch_hash"],
                "canonical_evidence_identity": base["evidence_identity"]["evidence_epoch_hash"]}
    if any(build.get(key) != value for key, value in expected.items()):
        raise ValueError("Generated viewer has the wrong release or evidence identity")
    # Every regenerated scientific payload is checked against the previous release.
    old_rows = previous._manifest_rows(base, "fc-3.5 inventory")
    full_paths = {"generated/" + path for path in stage}
    if full_paths != {p for p in old_rows if p.startswith("generated/")}:
        raise ValueError("Generated stage inventory differs from fc-3.5")
    for name in full_paths - GENERATED - {previous.GENERATED_PICKER_PATH}:
        digest = parts._sha256_bytes(stage[name.removeprefix("generated/")].encode("utf-8"))
        if digest != old_rows[name]["sha256"]:
            raise ValueError(f"Scientific stage changed: {name}")
    crosswalk = previous._read_json(root / "generator/domelab_pipeline/config/r8_crosswalk.json",
                                    "component name crosswalk")["records"]
    _check_viewer_data(stage, base, old_rows, crosswalk)
    outputs = {name: stage[name.removeprefix("generated/")].encode("utf-8")
               for name in GENERATED - {previous.GENERATED_MANIFEST_PATH}}
    outputs[ROOT_VIEWER] = outputs[previous.GENERATED_VIEWER_PATH]
    generated_hashes = {name.removeprefix("generated/"):
                        parts._sha256_bytes(outputs[name]) if name in outputs else old_rows[name]["sha256"]
                        for name in full_paths - {previous.GENERATED_MANIFEST_PATH}}
    outputs[previous.GENERATED_MANIFEST_PATH] = parts._json_bytes(generated_hashes)
    return outputs, previous._stage_attestation(stage, source_ids)


def _check_viewer_data(stage, base, old_rows, crosswalk):
    """Only the eight assembly descriptions and generator identity fields may change."""
    attestation = base["generation_attestation"]
    vtests = json.loads(stage["packs/viewer_vtests.json"])
    components = {part["r8_id"]: part["part_name"] for part in crosswalk.values() if part.get("r8_id")}
    parts_by_test = {row["id"]: row for row in json.loads(stage["packs/picker_tests.json"])}
    picker_fields = {"conical_spring": "sp", "dome": "dm", "housing": "h1",
                     "silencing_ring": "rg", "slider": "sl"}
    for row in vtests:
        if row["k"] == "part_assembly":
            picker = parts_by_test[row["id"]]
            expected = {field: components[picker[key]] if picker[key] is not None else None
                        for field, key in picker_fields.items()}
            if row.pop("assembly", None) != expected:
                raise ValueError(f"Assembly description differs from released components for {row['id']}")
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
    publication = {"git_tag": VERSION, "canonical_public_url": previous.CANONICAL_PUBLIC_URL}
    overlay = OVERLAY | GENERATED | {ROOT_VIEWER}
    records = parts._entries({name: files[name] for name in overlay})
    predecessor = {"git_tag": "fc-3.5", "manifest_path": BASE_RECORD, "manifest_sha256": BASE_SHA,
                   "sha256sums_sha256": BASE_SUMS, "package_id": base["package_id"]}
    component = {"manifest_version": 1, "package_id": f"force-curve-bench-{VERSION}",
                 "artifact_role": "public_force_curve_bench_release", "bench_build": VERSION,
                 "release_eligible": True, "publication": publication, "predecessor": predecessor,
                 "evidence_identity": base["evidence_identity"], "generation_attestation": attestation,
                 "files": records}
    component_bytes = parts._json_bytes(component)
    component_hash = parts._sha256_bytes(component_bytes)
    previous_binding = base["component_manifests"]["force_curve_bench"]
    bindings = {**base["component_manifests"], "historical_fc35": previous_binding,
                "force_curve_bench": {"path": COMPONENT, "package_id": component["package_id"],
                                      "bench_build": VERSION, "sha256": component_hash}}
    rows = []
    old = previous._manifest_rows(base, "fc-3.5 inventory")
    for name in sorted(set(files) - {SITE, SUMS} | {COMPONENT}):
        if name == COMPONENT:
            rows.append({"path": name, "component": "force_curve_component_manifest",
                         "bytes": len(component_bytes), "sha256": component_hash})
            continue
        role = old.get(name, {}).get("component", "force_curve_overlay")
        if name == BASE_RECORD:
            role = "predecessor_site_record"
        if name in (previous.COMPONENT_MANIFEST_NAME, previous.PREDECESSOR_SITE_MANIFEST_NAME):
            role = "historical_release_record"
        rows.append({"path": name, "component": role, "bytes": files[name].stat().st_size,
                     "sha256": parts._sha256(files[name])})
    site = {**base, "package_id": f"force-curve-bench-site-{VERSION}",
            "publication": publication, "predecessor_site_release": predecessor,
            "tool_builds": {**base["tool_builds"], "force_curve_bench": force},
            "component_manifests": bindings, "generation_attestation": attestation,
            "overlay": {"policy_name": VERSION, "root_viewer_source": previous.GENERATED_VIEWER_PATH,
                        "predecessor_site_record": BASE_RECORD, "paths": sorted(overlay)},
            "files": rows}
    return component_bytes, parts._json_bytes(site)


def verify(root):
    files = previous._scan_regular_files(root)
    base = _predecessor(files[BASE_RECORD])
    _validate_inventory(files, base, patch=True)
    outputs, attestation = _generate(root, base)
    for name, content in outputs.items():
        if files[name].read_bytes() != content:
            raise ValueError(f"Published bytes differ from regeneration: {name}")
    component, site = _records(root, base, attestation)
    if files[COMPONENT].read_bytes() != component or files[SITE].read_bytes() != site:
        raise ValueError("Published manifest differs from expected contents")
    expected = {name: parts._sha256(path) for name, path in files.items() if name != SUMS}
    if parts._parse_sha256sums(files[SUMS]) != expected:
        raise ValueError("Checksum inventory mismatch")
    return {"status": "PASS", "file_count": len(files), "force_build": VERSION,
            "index_sha256": expected[ROOT_VIEWER], "manifest_sha256": expected[SITE]}


def build(base_root, source, output):
    base = _predecessor(base_root / SITE)
    base_files = previous._scan_regular_files(base_root)
    _validate_inventory(base_files, base, patch=False)
    if parts._sha256(base_files[SUMS]) != BASE_SUMS:
        raise ValueError("Expected the checksum inventory from the fc-3.5 tag")
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"Output already exists: {output}")
    if output.is_relative_to(base_root) or output.is_relative_to(source):
        raise ValueError("Choose an output outside the source and predecessor")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".fc351-") as work:
        root = Path(work) / "package"
        preserved = {name: path for name, path in base_files.items()
                     if name not in OVERLAY | GENERATED | {SITE, SUMS, ROOT_VIEWER}}
        parts._copy_files(preserved, root)
        parts._copy_file(base_files[SITE], root / BASE_RECORD)
        parts._copy_files({name: previous._resolve_file(source / name, name) for name in OVERLAY}, root)
        outputs, attestation = _generate(root, base)
        for name, content in outputs.items():
            parts._write_exclusive(root / name, content)
        component, site = _records(root, base, attestation)
        parts._write_exclusive(root / COMPONENT, component)
        parts._write_exclusive(root / SITE, site)
        parts._write_sha256sums(root)
        result = verify(root)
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
    for option in ("base-release", "release-source", "output"):
        create.add_argument("--" + option, required=True, type=Path)
    commands.add_parser("verify").add_argument("package", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "build":
            result = build(_absolute_path(args.base_release), _absolute_path(args.release_source),
                           _absolute_path(args.output))
        else:
            result = verify(_absolute_path(args.package))
    except (OSError, KeyError, ValueError, RuntimeError) as error:
        print(json.dumps({"status": "FAIL", "error": str(error)}), file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
