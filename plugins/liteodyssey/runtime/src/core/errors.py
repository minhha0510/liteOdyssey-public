"""Structured exceptions for public API clients."""

from datetime import datetime, timezone
from typing import Any, Dict, Optional


class APIError(Exception):
    """Base exception for a remote biomedical service failure."""

    def __init__(self, message: str, context: Optional[Dict[str, Any]] = None):
        self.message = message
        self.context = context or {}
        self.timestamp = datetime.now(timezone.utc)
        super().__init__(message)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "error_type": self.__class__.__name__,
            "message": self.message,
            "context": self.context,
            "timestamp": self.timestamp.isoformat(),
        }


class APITimeoutError(APIError):
    """A remote service did not respond within the configured timeout."""


class APIRateLimitError(APIError):
    """A remote service rejected the request because of rate limiting."""


class APIResponseError(APIError):
    """A remote service returned an unsuccessful or invalid response."""
