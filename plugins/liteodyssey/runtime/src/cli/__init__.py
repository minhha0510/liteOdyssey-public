"""Shared JSON output and error helpers for the public CLI tools."""

import json
import sys
from typing import Any, Dict


def write_output(data: Dict[str, Any], pretty: bool = True):
    """Write JSON to stdout."""
    indent = 2 if pretty else None
    json.dump(data, sys.stdout, indent=indent, default=str, ensure_ascii=True)
    sys.stdout.write("\n")
    sys.stdout.flush()


def write_error(message: str, code: int = 1):
    """Write JSON error to stderr and exit."""
    json.dump({"error": message}, sys.stderr, indent=2)
    sys.stderr.write("\n")
    sys.exit(code)
