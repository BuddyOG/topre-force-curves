"""Regression checks for clean extraction verification and patch boundaries."""

import hashlib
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
    with pytest.raises(ValueError, match="Changed protected fc-3.5 file: sample.csv"):
        patch._validate_inventory(files, old, patch=True)


def test_patch_refuses_an_unknown_predecessor(tmp_path):
    manifest = tmp_path / patch.SITE
    manifest.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="Expected the site manifest from the fc-3.5 tag"):
        patch._predecessor(manifest)
