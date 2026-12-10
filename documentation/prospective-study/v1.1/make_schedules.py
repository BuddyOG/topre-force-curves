"""Prepare coded practice and scored schedules for proposed protocol v1.1."""

import argparse
import hashlib
import json
import random
import sys
import tempfile
from pathlib import Path

# Reuse v1's read-only mapping, opaque-code and CSV formats.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from generate_schedules import (FIELDS_INTERNAL, FIELDS_PARTICIPANT, FIELDS_PRACTICE,
                                load_or_create_code_key, read_panel, write_csv)

STUDY_ID = "perception-validation-v1.1"


def make_schedules(panel, seed, participants, key_path, output):
    if participants < 1:
        raise ValueError("participants must be positive")
    if output.exists() or key_path.resolve().is_relative_to(output.resolve()):
        raise ValueError("use a new schedule directory and a separate private key path")
    coded = load_or_create_code_key(panel, key_path)
    # Randomly assigned opaque codes impose a private specimen permutation. A
    # public seed can recover the order of codes, even when the key stays private.
    population = sorted(coded, key=lambda row: row["blinded_code"])
    rng = random.Random(seed)
    scored, practice = [], []
    for number in range(1, participants + 1):
        previous = []
        for session in (0, 1, 2):
            order = rng.sample(population, len(population))
            while order == previous:
                order = rng.sample(population, len(population))
            previous = order
            target = scored if session else practice
            for trial, row in enumerate(order, 1):
                target.append(dict(row, participant_id=f"P{number:03d}",
                                   session=session, trial_order=trial))

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        staging = Path(temporary) / "schedules"
        staging.mkdir()
        write_csv(staging / "operator_schedule.csv", FIELDS_INTERNAL, scored)
        write_csv(staging / "participant_schedule.csv", FIELDS_PARTICIPANT, scored)
        write_csv(staging / "practice_schedule.csv", FIELDS_PRACTICE, practice)
        metadata = {"study_id": STUDY_ID, "seed": seed, "participants": participants,
                    "code_key_sha256": hashlib.sha256(key_path.read_bytes()).hexdigest(),
                    "scored_rows": len(scored), "practice_rows": len(practice)}
        (staging / "schedule_metadata.json").write_text(
            json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
        staging.rename(output)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--participants", type=int, default=24)
    cli.add_argument("--seed", type=int, required=True)
    cli.add_argument("--code-key", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("--mapping", type=Path, default=Path(__file__).resolve().parents[2]
                     / "subjective-pilot" / "grid_mapping.json")
    args = cli.parse_args()
    make_schedules(read_panel(args.mapping), args.seed, args.participants,
                   args.code_key, args.output)
