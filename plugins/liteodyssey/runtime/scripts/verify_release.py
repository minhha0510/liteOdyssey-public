#!/usr/bin/env python3
"""Check the exact release file allowlist and content digests, offline."""

import hashlib
import json
import os
import sys
from pathlib import Path

TOOLS = {"dx-monarch", "dx-omim", "dx-clingen", "dx-gene-evidence", "dx-pubmed"}
POLICY_DIGESTS = {
    "policy/clinical-reasoning.md": "1ff180df21328cc1868e4ebcd854fddc59710771fdb029b2660481728cdd1a0d",
    "policy/tool-selection-guide.md": "7b62c7760c2e00d88e647c4b77004b6ae0e4a45f21d3fa5d9d1431318ecc8ec6",
}


def main():
    root = Path(__file__).resolve().parents[2]
    try:
        if sys.version_info < (3, 10):
            raise ValueError("Python 3.10 or newer is required")
        manifest = json.loads((root / "release-manifest.json").read_text(encoding="utf-8"))
        if manifest["schema_version"] != 1:
            raise ValueError("Unsupported manifest schema")
        expected = manifest["files"]
        actual = set()
        for item in root.rglob("*"):
            relative = item.relative_to(root)
            # Local Git metadata and interpreter bytecode are not release payload.
            if ".git" in relative.parts or "__pycache__" in relative.parts:
                continue
            if item.is_symlink():
                raise ValueError(f"Symlink in release: {relative}")
            if item.is_file() and str(relative) != "release-manifest.json":
                actual.add(relative.as_posix())
        if actual != set(expected):
            raise ValueError(f"File mismatch: unexpected={sorted(actual - set(expected))}, missing={sorted(set(expected) - actual)}")
        for relative, digest in expected.items():
            if hashlib.sha256((root / relative).read_bytes()).hexdigest() != digest:
                raise ValueError(f"Digest mismatch: {relative}")
        for relative, digest in POLICY_DIGESTS.items():
            if expected.get(relative) != digest:
                raise ValueError(f"Reasoning policy changed: {relative}")
        visible = {item.name for item in (root / "runtime/bin").iterdir()}
        if visible != TOOLS or any(not os.access(root / "runtime/bin" / name, os.X_OK) for name in TOOLS):
            raise ValueError("Expected exactly five executable evidence commands")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps({"verified": True, "files": len(expected) + 1, "tools": sorted(TOOLS), "licence": manifest["licence"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
