"""Synthetic pre-enrollment checks. These tests never open actual ratings or keys."""

import csv
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
AMENDMENT = ROOT / "documentation/prospective-study/v1.1"


def load(name):
    spec = importlib.util.spec_from_file_location(name, AMENDMENT / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


schedule = load("make_schedules")
analysis = load("primary_analysis")


def test_private_code_assignment_controls_identity_order(tmp_path):
    panel = [dict(position=str(i), test_id=f"T{i}", canonical_set=f"S{i}", dome_label=f"D{i}")
             for i in range(25)]
    codes = [f"D{800000 + i}" for i in range(25)]
    for label, offset in (("a", 0), ("b", 3)):
        key = tmp_path / f"{label}-key.csv"
        rows = [dict(row, blinded_code=codes[(i + offset) % 25]) for i, row in enumerate(panel)]
        with key.open("w", newline="", encoding="utf-8") as out:
            writer = csv.DictWriter(out, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        schedule.make_schedules(panel, 451, 2, key, tmp_path / label)
    schedule.make_schedules(panel, 451, 2, tmp_path / "a-key.csv", tmp_path / "a-again")
    for file in (tmp_path / "a").iterdir():
        assert file.read_bytes() == (tmp_path / "a-again" / file.name).read_bytes()
    for filename in ("participant_schedule.csv", "practice_schedule.csv"):
        private_a = tmp_path / "a" / filename
        assert private_a.read_bytes() == (tmp_path / "b" / filename).read_bytes()
        rows = analysis.read_csv(private_a)
        assert set(rows[0]) <= {"participant_id", "session", "trial_order", "blinded_code"}
        assert {r["blinded_code"] for r in rows} == set(codes)
    order_a, order_b = (analysis.read_csv(tmp_path / label / "operator_schedule.csv")
                        for label in ("a", "b"))
    assert len(order_a) == len(order_b) == 100
    assert all(a["test_id"] != b["test_id"] for a, b in zip(order_a, order_b))


def mock_panel():
    codes = [f"D{i:06d}" for i in range(25)]
    predictors = [dict(blinded_code=code, weight_index=i, tactility_index=24-i)
                  for i, code in enumerate(codes)]
    planned = [dict(participant_id="P001", session=session, trial_order=i + 1, blinded_code=code)
               for session in (1, 2) for i, code in enumerate(codes)]
    rows = [dict(row, study_id=analysis.STUDY_ID, weight_rating=(row["trial_order"] + 2)//3,
                 tactility_rating=6, valid_trial="true") for row in planned]
    return rows, predictors, planned


def test_missing_pairs_and_constant_ratings():
    rows, predictors, planned = mock_panel()
    for i in (0, 1, 27, 28):
        rows[i]["valid_trial"] = "false"
    result = analysis.analyze(rows, predictors, planned)
    person = result["participants"]["P001"]
    assert person["valid_counts"] == [23, 23] and person["paired_domes"] == 21
    assert person["protocol_complete"] and person["weight"] > 0.98
    assert person["tactility"] is None
    assert result["outcomes"]["weight"]["p_holm"] == 1
    assert result["outcomes"]["tactility"]["p_raw"] is None
    assert not result["outcomes"]["weight"]["meets_confirmatory_count"]
    rows[2]["valid_trial"] = "false"
    assert analysis.analyze(rows, predictors, planned)["protocol_complete"] == 0


def test_sign_counts_include_zero_and_preserve_perfect_rho():
    result = analysis.summarize([1, 1, 1, 0])
    assert result["median_rho"] == 1 and result["mean_fisher_z"] is None
    assert result["p_raw"] == 5/16 and result["positive"] == 3
    assert result["ci95"] == [0, 1]


def test_holm_with_two_endpoints_and_minimum_count():
    rows, predictors, planned = mock_panel()
    people = [f"P{i:03d}" for i in range(20)]
    all_rows = [dict(row, participant_id=p, tactility_rating=10-row["weight_rating"])
                for p in people for row in rows]
    all_planned = [dict(row, participant_id=p) for p in people for row in planned]
    report = analysis.analyze(all_rows, predictors, all_planned)
    for outcome in report["outcomes"].values():
        assert outcome["n"] == 20 and outcome["meets_confirmatory_count"]
        assert outcome["p_raw"] == 1/2**20 and outcome["p_holm"] == 2/2**20


def test_schedule_or_rating_error_is_rejected():
    rows, predictors, planned = mock_panel()
    with pytest.raises(ValueError):
        analysis.correlations(rows * 2, predictors, planned)
    rows[0]["weight_rating"] = 11
    with pytest.raises(ValueError):
        analysis.correlations(rows, predictors, planned)
    with pytest.raises(ValueError):
        analysis.correlations([], predictors, planned[:-1])


def test_proposal_hashes():
    manifest = json.loads((AMENDMENT / "AMENDMENT_MANIFEST.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "proposed"
    for path, digest in manifest["sha256"].items():
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest, path
