"""Primary analysis for proposed protocol v1.1. Write the JSON report to stdout."""

import argparse
import csv
import json
import math
import random
import statistics
from collections import defaultdict
from pathlib import Path

STUDY_ID = "perception-validation-v1.1"
OUTCOMES = ("weight", "tactility")


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def centered_ranks(values):
    """Doubled, centered midranks keep an exactly zero association at zero."""
    return [2 * sum(x < value for x in values) + values.count(value) - len(values)
            for value in values]


def spearman(x, y):
    a, b = centered_ranks(x), centered_ranks(y)
    numerator = sum(i*j for i, j in zip(a, b))
    denominator = math.sqrt(sum(i*i for i in a) * sum(j*j for j in b))
    return numerator / denominator if denominator else None


def correlations(ratings, predictors, schedule):
    panel = {}
    for row in predictors:
        code = row["blinded_code"]
        values = [float(row[outcome + "_index"]) for outcome in OUTCOMES]
        if not code or code in panel or not all(0 <= value <= 100 for value in values):
            raise ValueError("invalid or duplicate predictor")
        panel[code] = dict(zip(OUTCOMES, values))
    if len(panel) != 25:
        raise ValueError("predictors must contain 25 unique panel codes")

    planned = {}
    scheduled_groups = defaultdict(set)
    for row in schedule:
        person, session, trial = row["participant_id"], int(row["session"]), int(row["trial_order"])
        code = row["blinded_code"]
        key = person, session, trial
        codes = scheduled_groups[person, session]
        if (not person or session not in (1, 2) or not 1 <= trial <= 25 or code not in panel
                or key in planned or code in codes):
            raise ValueError("invalid or duplicate scheduled trial")
        planned[key] = code
        codes.add(code)
    if (not planned or any(scheduled_groups.get((person, session)) != panel.keys()
                           for person, _, _ in planned for session in (1, 2))):
        raise ValueError("incomplete schedule")

    valid = defaultdict(lambda: {1: {}, 2: {}})
    seen = set()
    for row in ratings:
        person, session, trial = row["participant_id"], int(row["session"]), int(row["trial_order"])
        code = row["blinded_code"]
        key = person, session, trial
        if (row["study_id"] != STUDY_ID or key in seen or planned.get(key) != code
                or row["valid_trial"] not in ("true", "false")):
            raise ValueError("unexpected study, duplicate, unscheduled trial, or invalid flag")
        seen.add(key)
        session_rows = valid[person][session]
        if row["valid_trial"] == "true":
            scores = {outcome: int(row[outcome + "_rating"]) for outcome in OUTCOMES}
            if not all(1 <= score <= 10 for score in scores.values()):
                raise ValueError("valid ratings must be integers in 1..10")
            session_rows[code] = scores

    result = {}
    for person, sessions in sorted(valid.items()):
        first, second = sessions[1], sessions[2]
        pairs = sorted(first.keys() & second.keys())
        complete = min(len(first), len(second)) >= 23
        row = {"valid_counts": [len(first), len(second)], "paired_domes": len(pairs),
               "protocol_complete": complete}
        for outcome in OUTCOMES:
            row[outcome] = (spearman([panel[k][outcome] for k in pairs],
                                     [(first[k][outcome] + second[k][outcome])/2 for k in pairs])
                            if complete else None)
        result[person] = row
    return result


def summarize(values):
    n = len(values)
    if n == 0:
        return {"n": 0, "median_rho": None, "ci95": None, "mean_fisher_z": None, "p_raw": None}
    rng = random.Random(20261210)
    medians = [statistics.median(rng.choices(values, k=n)) for _ in range(10000)]
    quantiles = statistics.quantiles(medians, n=1000, method="inclusive")
    positives = sum(value > 0 for value in values)
    tail = sum(math.comb(n, k) for k in range(positives, n + 1)) / 2**n
    mean_z = (statistics.mean(math.atanh(value) for value in values)
              if all(abs(value) < 1 for value in values) else None)
    return {"n": n, "positive": positives, "median_rho": statistics.median(values),
            "ci95": [quantiles[24], quantiles[974]], "mean_fisher_z": mean_z, "p_raw": tail}


def analyze(ratings, predictors, schedule):
    people = correlations(ratings, predictors, schedule)
    outcomes = {name: summarize([row[name] for row in people.values() if row[name] is not None])
                for name in OUTCOMES}
    complete = sum(row["protocol_complete"] for row in people.values())
    adjusted = 0.0
    for i, name in enumerate(sorted(OUTCOMES, key=lambda name: outcomes[name]["p_raw"]
                                    if outcomes[name]["p_raw"] is not None else 1.0)):
        row = outcomes[name]
        p = row["p_raw"]
        if p is None:
            row["p_holm"] = None
        else:
            adjusted = max(adjusted, min(1.0, (2-i)*p))
            row["p_holm"] = adjusted
        row["meets_confirmatory_count"] = row["n"] >= 20
    return {"study_id": STUDY_ID, "participants_in_file": len(people),
            "protocol_complete": complete, "participants": people, "outcomes": outcomes}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--ratings", required=True)
    cli.add_argument("--predictors", required=True)
    cli.add_argument("--schedule", required=True)
    args = cli.parse_args()
    print(json.dumps(analyze(read_csv(args.ratings), read_csv(args.predictors),
                             read_csv(args.schedule)), indent=2, allow_nan=False))
