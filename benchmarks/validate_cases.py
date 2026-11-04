#!/usr/bin/env python3
"""Validate the included benchmark inputs and their separate answer sets."""

import json
import sys
from pathlib import Path

from case_data import read_inputs, read_truth, require_same_cases


def main():
    root = Path(__file__).resolve().parent
    try:
        manifest = json.loads((root / "datasets.json").read_text(encoding="utf-8"))
        summary = []
        all_ids = set()
        for name, item in manifest["datasets"].items():
            inputs = read_inputs(root / item["inputs"])
            truth = read_truth(root / item["truth"])
            require_same_cases(inputs, truth)
            if len(inputs) != item["cases"] or all_ids.intersection(inputs):
                raise ValueError(f"{name}: wrong count or case IDs shared across datasets")
            all_ids.update(inputs)
            summary.append({"dataset": name, "cases": len(inputs), "unique_ids": len(inputs), "exact_join": True})
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps({"verified": True, "datasets": summary, "total": len(all_ids)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
