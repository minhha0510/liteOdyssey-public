#!/usr/bin/env python3
"""Export one phenotype input without opening an answer file."""

import argparse
import json
import sys
from pathlib import Path

from case_data import read_inputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", required=True, type=Path)
    parser.add_argument("--case-id", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        cases = read_inputs(args.inputs)
        if args.case_id not in cases:
            raise ValueError("case-id is not present in the supplied input file")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as handle:
            handle.write(json.dumps(cases[args.case_id], indent=2) + "\n")
    except (OSError, ValueError, TypeError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps({"case_id": args.case_id, "exported": True}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
