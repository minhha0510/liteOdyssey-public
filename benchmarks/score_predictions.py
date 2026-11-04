#!/usr/bin/env python3
"""Score complete prediction arrays against exact primary disease identifiers."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

from case_data import normalize_identifier, read_inputs, read_records, read_truth, require_same_cases


def score(inputs, truth, predictions, ranks=(1, 5), allow_missing=False):
    require_same_cases(inputs, truth)
    unknown = predictions.keys() - inputs.keys()
    missing = inputs.keys() - predictions.keys()
    if unknown:
        raise ValueError(f"Unexpected prediction case IDs: {sorted(unknown)}")
    if missing and not allow_missing:
        raise ValueError(f"Missing predictions for {len(missing)} cases; use --allow-missing to count them as misses")
    if not ranks or any(type(k) is not int or k < 1 for k in ranks):
        raise ValueError("Ranks must be positive integers")
    ranks = sorted(set(ranks))
    counts = {k: 0 for k in ranks}
    errors = 0
    per_case = []
    for case_id in inputs:
        row = predictions.get(case_id)
        diseases = []
        error = None
        if row is not None:
            if set(row) - {"case_id", "ranked_diseases", "error"}:
                raise ValueError(f"{case_id}: unsupported prediction fields")
            if not isinstance(row.get("ranked_diseases"), list):
                raise ValueError(f"{case_id}: ranked_diseases must be an array")
            diseases = [normalize_identifier(v) for v in row["ranked_diseases"]]
            if len(diseases) != len(set(diseases)):
                raise ValueError(f"{case_id}: duplicate ranked disease identifiers")
            error = row.get("error")
            if error is not None and (not isinstance(error, str) or not error.strip()):
                raise ValueError(f"{case_id}: error must be a nonempty string or null")
            if error and diseases:
                raise ValueError(f"{case_id}: failed predictions must have an empty ranked_diseases array")
        errors += int(bool(error))
        target = truth[case_id]["disease_id"]
        rank = diseases.index(target) + 1 if target in diseases else None
        for k in ranks:
            counts[k] += int(rank is not None and rank <= k)
        per_case.append({"case_id": case_id, "correct_rank": rank, "missing": row is None, "error": error})
    denominator = len(inputs)
    return {
        "metric": "exact_primary_disease_identifier",
        "denominator": denominator,
        "predictions_received": len(predictions),
        "missing_predictions": len(missing),
        "error_predictions": errors,
        "recall_at_k": {
            str(k): {"correct": counts[k], "total": denominator, "value": counts[k] / denominator}
            for k in ranks
        },
        "per_case": per_case,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--truth", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--k", type=int, nargs="+", default=[1, 5])
    parser.add_argument("--allow-missing", action="store_true")
    args = parser.parse_args()
    try:
        # Read all three files into immutable bytes before checking and scoring.
        # File digests identify exactly which records this assessment consumed.
        payloads = {key: filename.read_bytes() for key, filename in (
            ("inputs", args.inputs), ("truth", args.truth), ("predictions", args.predictions)
        )}
        result = score(
            read_inputs(args.inputs), read_truth(args.truth), read_records(args.predictions, allow_empty=True),
            args.k, args.allow_missing,
        )
        if any(filename.read_bytes() != payloads[key] for key, filename in (
            ("inputs", args.inputs), ("truth", args.truth), ("predictions", args.predictions)
        )):
            raise ValueError("A scoring input changed while it was being read")
        result["sha256"] = {key: hashlib.sha256(data).hexdigest() for key, data in payloads.items()}
    except (OSError, ValueError, TypeError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
