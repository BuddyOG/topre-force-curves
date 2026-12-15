"""Regression checks for clean extraction verification and patch boundaries."""

import hashlib
import base64
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import build_force_curve_patch as patch


def test_plain_verification_does_not_write_bytecode_to_package(tmp_path):
    tool_dir = tmp_path / "generator" / "tools"
    tool_dir.mkdir(parents=True)
    for name in ("build_public_release.py", "build_parts_library_release.py",
                 "build_force_curve_release.py", "build_force_curve_patch.py"):
        shutil.copyfile(TOOLS / name, tool_dir / name)
    before = sorted(tmp_path.rglob("*"))
    env = {k: v for k, v in os.environ.items()
           if k not in ("PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX")}
    run = subprocess.run([sys.executable, str(tool_dir / "build_force_curve_patch.py"), "verify", "."],
                         cwd=tmp_path, env=env, capture_output=True, text=True)
    assert run.returncode == 1
    assert patch.BASE_RECORD in json.loads(run.stderr)["error"]
    assert sorted(tmp_path.rglob("*")) == before


def test_patch_rejects_a_changed_protected_input(tmp_path):
    raw = tmp_path / "sample.csv"
    raw.write_bytes(b"different")
    old = {"files": [{"path": raw.name, "bytes": 4, "sha256": hashlib.sha256(b"orig").hexdigest()}]}
    names = patch.OVERLAY | {patch.SITE, patch.SUMS, patch.COMPONENT, patch.BASE_RECORD}
    files = {**dict.fromkeys(names, raw), raw.name: raw}
    with pytest.raises(ValueError, match=f"Changed protected {patch.BASE_VERSION} file: sample.csv"):
        patch._validate_inventory(files, old, patch=True)


def test_patch_refuses_an_unknown_predecessor(tmp_path):
    manifest = tmp_path / patch.SITE
    manifest.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match=f"Expected the site manifest from the {patch.BASE_VERSION} tag"):
        patch._predecessor(manifest)


def test_patch_does_not_overlay_science_or_previous_release_records():
    assert not (patch.OVERLAY & {patch.SITE, patch.SUMS, patch.COMPONENT, patch.BASE_RECORD})
    assert {p for p in patch.OVERLAY if p.startswith("documentation/subjective-pilot/")} == {
        "documentation/subjective-pilot/index.html", "documentation/subjective-pilot/SHA256SUMS.json"}
    assert not any(name.startswith(("canonical-evidence/", "generated/",
                                    "documentation/testing-sop/", "documentation/prospective-study/"))
                   or name.endswith(".csv") or "MANIFEST" in name or "dome-lab" in name
                   for name in patch.OVERLAY)
    assert patch.previous.OG_IMAGE_PATH not in patch.OVERLAY
    assert patch.OG_PATH in patch.OVERLAY


@pytest.mark.parametrize("name", sorted(patch.PILOT_DISPLAY))
def test_pilot_presentation_rejects_resealed_changes(tmp_path, name):
    root = TOOLS.parents[1]
    files = {p: root / p for p in patch.PILOT_DISPLAY}
    patch._validate_pilot_display(files)
    item = tmp_path / "altered"
    item.write_bytes(files[name].read_bytes() + b" ")
    files[name] = item
    with pytest.raises(ValueError, match="Unexpected pilot display change"):
        patch._validate_pilot_display(files)


def test_unchanged_pilot_observations_are_mandatory(tmp_path):
    name = "documentation/subjective-pilot/observations.csv"
    obs = tmp_path / "observations.csv"
    obs.write_bytes(b"edited")
    base = {"files": [{"path": name, "bytes": 4, "sha256": hashlib.sha256(b"orig").hexdigest()}]}
    names = patch.OVERLAY | {patch.SITE, patch.SUMS, patch.COMPONENT, patch.BASE_RECORD}
    with pytest.raises(ValueError, match="Changed protected"):
        patch._validate_inventory({**dict.fromkeys(names, obs), name: obs}, base, patch=True)


def test_explorer_policy_accepts_only_pinned_builds():
    old = "b795ee43de2697a52bb9992fd251118124140f7efc931ccaec58ddc32822603f"
    base = {"protection_contract": {"ec_switch_explorer_sha256": old}}
    assert patch._explorer_scope(old, base) == "bench-only"
    assert patch._explorer_scope(patch.EXPLORER_SHA, base) == "combined"
    assert patch._overlay("combined") == patch.OVERLAY
    assert patch._overlay("illustrated") == patch.OVERLAY
    assert patch._overlay("bench-only") == patch.OVERLAY - {"ec-switch-explorer.html"}
    with pytest.raises(ValueError, match="Unrecognized Explorer"):
        patch._explorer_scope("0" * 64, base)


def test_illustrated_selects_only_the_pinned_alternative(monkeypatch, tmp_path):
    source = tmp_path / "source"
    for name in patch.OVERLAY - {patch.EXPLORER}:
        path = source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"shared")
    # No default Explorer is even present: selecting the alternative must not read it.
    art = tmp_path / "illustration.html"
    art.write_bytes(b"illustrated")
    digest = hashlib.sha256(art.read_bytes()).hexdigest()
    base = {"protection_contract": {"ec_switch_explorer_sha256": "a" * 64}}
    monkeypatch.setattr(patch, "ILLUSTRATED_SHA", digest)
    assert patch._explorer_scope(digest, base) == "illustrated"
    inputs = patch._overlay_inputs(source, "illustrated", art, base)
    assert set(inputs) == patch.OVERLAY and inputs[patch.EXPLORER] == art.resolve()
    assert patch.EXPLORER not in patch._overlay_inputs(source, "bench-only", None, base)
    art.write_bytes(b"changed")
    with pytest.raises(ValueError, match="Unrecognized Explorer"):
        patch._overlay_inputs(source, "illustrated", art, base)
    monkeypatch.setattr(patch, "EXPLORER_SHA", hashlib.sha256(art.read_bytes()).hexdigest())
    with pytest.raises(ValueError, match="does not match requested"):
        patch._overlay_inputs(source, "illustrated", art, base)


def test_illustrated_cannot_bypass_scope_or_pin(tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="mutually exclusive"):
        patch.build(tmp_path, tmp_path, tmp_path, bench_only=True, illustrated=tmp_path)
    monkeypatch.setattr(patch, "ILLUSTRATED_SHA", "unpinned")
    with pytest.raises(ValueError, match="has not been pinned"):
        patch.build(tmp_path, tmp_path, tmp_path, illustrated=tmp_path)
    monkeypatch.setattr(sys, "argv", ["packager", "build", "--base-release", ".", "--output", ".",
                                     "--release-source", ".", "--illustrated", "art", "--bench-only"])
    with pytest.raises(SystemExit) as exc:
        patch.main()
    assert exc.value.code == 2


def test_social_preview_requires_the_new_image_and_preserves_publication_rules(tmp_path):
    png = tmp_path / "preview.png"
    png.write_bytes(base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk"
        "+A8AAQUBAScY42YAAAAASUVORK5CYII="))
    root = patch.previous.CANONICAL_PUBLIC_URL
    tag = f'<meta property="og:image" content="{patch.OG_URL}">'
    html = (f'<head><link rel="canonical" href="{root}">'
            f'<meta property="og:url" content="{root}">{tag}'
            '<meta property="og:image:width" content="1">'
            '<meta property="og:image:height" content="1"></head>')
    patch._validate_publication(html, png)
    for bad in (html.replace(patch.OG_URL, patch.previous.OG_IMAGE_URL),
                html.replace('content="1"', 'content="2"', 1),
                html.replace(tag, '<!--' + tag + '-->'),
                html.replace(tag, tag + '<meta property="og:image" content="different">')):
        with pytest.raises(ValueError, match="Open Graph"):
            patch._validate_publication(bad, png)
    for bad in (html.replace('rel="canonical"', 'rel="broken"'),
                html.replace("og:url", "og:broken"),
                html.replace("<head>", "<head>placeholder")):
        with pytest.raises(patch.previous.ForceReleaseError):
            patch._validate_publication(bad, png)
    png.write_bytes(png.read_bytes()[:-2])
    with pytest.raises(ValueError, match="PNG"):
        patch._validate_publication(html, png)


def test_canonical_notes_are_annotated_only_when_pending():
    records = [{"test_id": "p", "set": "red", "status": "pending_review", "notes": "Unverified rig"},
               {"test_id": "v", "set": "blue", "status": "verified", "notes": "Internal notes"}]
    rows = [{"id": "v", "set": "blue", "metadata_status": "verified", "metadata_note": None},
            {"id": "p", "set": "red", "metadata_status": "pending_review", "metadata_note": "Unverified rig"}]
    patch._check_metadata(rows, records)
    assert rows == [{"id": "v", "set": "blue"}, {"id": "p", "set": "red"}]


@pytest.mark.parametrize("change", [
    {"metadata_note": "Different assumption"}, {"metadata_status": "verified"},
    {"set": "other"}, {"id": "other"}, {"metadata_note": None},
])
def test_patch_rejects_changed_notes_or_record_binding(change):
    record = {"test_id": "p", "set": "red", "status": "pending_review", "notes": "Unverified rig"}
    row = {"id": "p", "set": "red", "metadata_status": "pending_review", "metadata_note": record["notes"]}
    with pytest.raises(ValueError, match="record"):
        patch._check_metadata([{**row, **change}], [record])


def test_full_regeneration_fails_instead_of_reusing_a_report(monkeypatch, tmp_path):
    def unavailable(argv, **kwargs):
        assert "--no-parity" not in argv
        assert kwargs["cwd"] == tmp_path / "generator"
        return subprocess.CompletedProcess(argv, 1, stderr="jsdom not installed")

    monkeypatch.setattr(subprocess, "run", unavailable)
    with pytest.raises(RuntimeError, match="jsdom not installed"):
        patch._regenerate_with_js(tmp_path, tmp_path / "raw", "0" * 40)


def test_canonical_checksums_preserve_exact_line_endings_and_payload(tmp_path):
    item = tmp_path / "data.json"
    item.write_bytes(b"{}\n")
    sums = tmp_path / patch.SUMS
    patch.parts._write_sha256sums(tmp_path)
    files = {item.name: item, sums.name: sums}
    expected = sums.read_bytes()
    assert patch._checked_hashes(files) == {item.name: hashlib.sha256(b"{}\n").hexdigest()}
    sums.write_bytes(expected.replace(b"\n", b"\r\n"))
    with pytest.raises(ValueError, match="Checksum inventory"):
        patch._checked_hashes(files)
    sums.write_bytes(expected)
    item.write_bytes(b"[]\n")
    with pytest.raises(ValueError, match="Checksum inventory"):
        patch._checked_hashes(files)


def test_rejects_a_viewer_that_requests_the_wrong_raw_file():
    record = {"test_id": "v", "set": "blue", "status": "verified",
              "provenance": {"raw_paths": ["blue/DataLog_1.csv"]}}
    viewer_record = {"id": "v", "set": "blue", "metadata_status": "verified", "metadata_note": None}
    stage = {"packs/viewer_vtests.json": json.dumps([viewer_record]),
             "bench_tests.staged.json": json.dumps([record]),
             "packs/viewer.staged.html": 'const CANONICAL_RUNS = {"blue":["DataLog_2.csv"]};'}
    with pytest.raises(ValueError, match="Viewer CSV bindings"):
        patch._check_viewer_data(stage, {"generation_attestation": {}}, {})
