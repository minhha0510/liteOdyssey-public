"""Base client with retry, caching, and rate limiting for public APIs."""

import hashlib
import json
import time
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, Optional

import requests

from src.core.errors import APIError, APITimeoutError, APIRateLimitError, APIResponseError
from src.core.logger import PipelineLogger


class BaseAPIClient(ABC):
    """Abstract base class for API clients with retry and caching."""

    api_name: str = "base"
    base_url: str = ""

    def __init__(
        self,
        cache_dir: Optional[str] = None,
        rate_limit_per_sec: float = 3.0,
        max_retries: int = 3,
        timeout_sec: int = 30,
        logger: Optional[PipelineLogger] = None
    ):
        self.cache_dir = Path(cache_dir) if cache_dir else None
        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

        self.rate_limit_per_sec = rate_limit_per_sec
        self.min_request_interval = 1.0 / rate_limit_per_sec
        self.max_retries = max_retries
        self.timeout = timeout_sec
        self.logger = logger
        self._last_request_time = 0.0

    def _make_cache_key(self, endpoint: str, params: Dict[str, Any]) -> str:
        """Generate cache key from endpoint and params."""
        key_data = f"{endpoint}:{json.dumps(params, sort_keys=True)}"
        return hashlib.md5(key_data.encode()).hexdigest()

    def _get_cached(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """Get cached response if exists and not expired."""
        if not self.cache_dir:
            return None

        cache_file = self.cache_dir / f"{cache_key}.json"
        if not cache_file.exists():
            return None

        try:
            with open(cache_file) as f:
                cached = json.load(f)

            # Check expiry (24 hours default)
            cached_at = datetime.fromisoformat(cached.get("_cached_at", "2000-01-01"))
            if datetime.now() - cached_at > timedelta(hours=24):
                return None

            return cached.get("data")
        except (json.JSONDecodeError, KeyError):
            return None

    def _set_cached(self, cache_key: str, data: Any):
        """Cache response data."""
        if not self.cache_dir:
            return

        cache_file = self.cache_dir / f"{cache_key}.json"
        with open(cache_file, "w") as f:
            json.dump({
                "data": data,
                "_cached_at": datetime.now().isoformat()
            }, f)

    def _rate_limit(self):
        """Enforce rate limiting."""
        elapsed = time.time() - self._last_request_time
        if elapsed < self.min_request_interval:
            time.sleep(self.min_request_interval - elapsed)
        self._last_request_time = time.time()

    def query(self, endpoint: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Query API with caching, retry, and rate limiting.

        Returns:
            API response data

        Raises:
            APITimeoutError: If request times out after all retries
            APIRateLimitError: If rate limit is hit and backoff fails
            APIResponseError: If response is invalid
        """
        params = params or {}
        cache_key = self._make_cache_key(endpoint, params)

        # Check cache first
        cached = self._get_cached(cache_key)
        if cached is not None:
            return cached

        # Make request with retry
        last_error = None
        for attempt in range(self.max_retries):
            try:
                self._rate_limit()

                if self.logger:
                    self.logger.announcer.api_call(self.api_name, endpoint, params)

                start_time = time.time()
                response = self._make_request(endpoint, params)
                elapsed_ms = int((time.time() - start_time) * 1000)

                if self.logger:
                    self.logger.structured.api_call(
                        self.api_name, endpoint, elapsed_ms
                    )

                # Validate and cache
                validated = self._validate_response(response)
                self._set_cached(cache_key, validated)
                return validated

            except requests.Timeout:
                last_error = APITimeoutError(
                    f"{self.api_name} timeout on attempt {attempt + 1}",
                    context={"endpoint": endpoint, "timeout": self.timeout}
                )
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff

            except requests.HTTPError as e:
                if e.response.status_code == 429:
                    retry_after = int(e.response.headers.get("Retry-After", 60))
                    if attempt < self.max_retries - 1:
                        time.sleep(retry_after)
                    else:
                        raise APIRateLimitError(
                            f"{self.api_name} rate limit exceeded",
                            context={"retry_after": retry_after}
                        )
                else:
                    raise APIResponseError(
                        f"{self.api_name} HTTP error: {e.response.status_code}",
                        context={"status_code": e.response.status_code}
                    )

            except requests.RequestException as e:
                last_error = APIError(
                    f"{self.api_name} request failed: {str(e)}",
                    context={"endpoint": endpoint}
                )
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)

        raise last_error or APIError(f"{self.api_name} failed after {self.max_retries} retries")

    @abstractmethod
    def _make_request(self, endpoint: str, params: Dict[str, Any]) -> Any:
        """Subclass implements actual HTTP call."""
        pass

    def _validate_response(self, response: Any) -> Any:
        """Validate response - override in subclass if needed."""
        return response
