#!/usr/bin/env python3
"""Generate a deterministic HPO ID-to-primary-label map from hp.json."""

from __future__ import annotations

import argparse
import json
import os
import re
import tempfile
from pathlib import Path


HPO_ID = re.compile(r"(?:http://purl\.obolibrary\.org/obo/)?HP[_:](\d{7})$")


def build_mapping(source: Path) -> dict[str, str]:
    payload = json.loads(source.read_text(encoding="utf-8"))
    nodes = []
    for graph in payload.get("graphs", []):
        nodes.extend(graph.get("nodes", []))

    mapping: dict[str, str] = {}
    for node in nodes:
        match = HPO_ID.fullmatch(str(node.get("id", "")))
        label = node.get("lbl")
        if match and isinstance(label, str) and label.strip():
            mapping[f"HP:{match.group(1)}"] = label.strip()

    if len(mapping) < 10000:
        raise ValueError(f"hp.json yielded only {len(mapping)} labeled HPO terms")
    return dict(sorted(mapping.items()))


def atomic_write_json(output: Path, payload: dict[str, str]) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=output.parent, delete=False, prefix=f".{output.name}."
    ) as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=True, sort_keys=True)
        handle.write("\n")
        temp_name = handle.name
    os.replace(temp_name, output)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hp-json", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    mapping = build_mapping(args.hp_json)
    atomic_write_json(args.output, mapping)
    print(json.dumps({"output": str(args.output), "entries": len(mapping)}))


if __name__ == "__main__":
    main()
