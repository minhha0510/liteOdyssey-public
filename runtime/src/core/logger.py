"""Minimal optional logging hooks for public API clients."""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional


class Announcer:
    """Human-readable API activity notices."""

    def __init__(self, verbose: bool = True):
        self.verbose = verbose

    def api_call(self, api: str, endpoint: str, params: Optional[Dict[str, Any]] = None):
        if self.verbose:
            print(f"[API] {api}: {endpoint}")


class StructuredLogger:
    """Optional JSON-lines event logger."""

    def __init__(self, log_file: Optional[str] = None):
        self.log_file = Path(log_file) if log_file else None
        if self.log_file:
            self.log_file.parent.mkdir(parents=True, exist_ok=True)

    def api_call(self, api: str, endpoint: str, response_time_ms: Optional[int] = None):
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": "api_call",
            "api": api,
            "endpoint": endpoint,
            "response_time_ms": response_time_ms,
        }
        if self.log_file:
            with self.log_file.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry) + "\n")
        return entry


class PipelineLogger:
    """Compatibility wrapper used by the shared API client."""

    def __init__(self, log_file: Optional[str] = None, verbose: bool = True):
        self.announcer = Announcer(verbose=verbose)
        self.structured = StructuredLogger(log_file=log_file)
