"""Call Anthropic's (undocumented) usage endpoint and normalise the answer.

All knowledge of Anthropic's response format lives in `to_payload`, so if the
format changes, that is the only function to fix.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import httpx

USAGE_URL = "https://api.anthropic.com/api/oauth/usage"
BETA_HEADER = "oauth-2025-04-20"


class UsageError(RuntimeError):
    """The endpoint answered with something we can't use."""


class TokenExpired(UsageError):
    """401: the access token is no longer valid."""


class RateLimited(UsageError):
    """429: we are polling too often."""

    def __init__(self, retry_after: float | None) -> None:
        super().__init__(f"rate limited (Retry-After: {retry_after})")
        self.retry_after = retry_after


def fetch_usage(client: httpx.Client, access_token: str, url: str = USAGE_URL) -> dict[str, Any]:
    """GET the usage endpoint once and return the decoded JSON."""
    try:
        response = client.get(
            url,
            headers={
                "Authorization": f"Bearer {access_token}",
                "anthropic-beta": BETA_HEADER,
                "Accept": "application/json",
            },
        )
    except httpx.HTTPError as err:
        raise UsageError(f"network error: {type(err).__name__}") from err

    if response.status_code == 401:
        raise TokenExpired("access token rejected (401)")
    if response.status_code == 429:
        raise RateLimited(_parse_retry_after(response.headers.get("Retry-After")))
    if response.status_code != 200:
        raise UsageError(f"unexpected HTTP {response.status_code}")

    try:
        data = response.json()
    except ValueError as err:
        raise UsageError("response was not JSON") from err
    if not isinstance(data, dict):
        raise UsageError("response JSON was not an object")
    return data


def to_payload(raw: dict[str, Any], now: int) -> dict[str, Any]:
    """Turn Anthropic's response into the relay's payload (see companion/API.md).

    Percentages are 0-100 floats; times are integer epoch seconds or None.
    A window that is missing or null counts as 0 % with no reset time.
    """
    five, five_resets = _window(raw.get("five_hour"))
    seven, seven_resets = _window(raw.get("seven_day"))
    return {
        "five_hour": five,
        "five_hour_resets_at": five_resets,
        "seven_day": seven,
        "seven_day_resets_at": seven_resets,
        "read_at": int(now),
    }


def _window(window: Any) -> tuple[float, int | None]:
    if not isinstance(window, dict):
        return 0.0, None
    utilization = window.get("utilization_precise")  # e.g. 14.7 where utilization says 15.0
    if not isinstance(utilization, (int, float)) or isinstance(utilization, bool):
        utilization = window.get("utilization")
    percent = float(utilization) if isinstance(utilization, (int, float)) else 0.0
    percent = min(max(percent, 0.0), 100.0)
    return percent, _to_epoch(window.get("resets_at"))


def _to_epoch(value: Any) -> int | None:
    """Accept an ISO-8601 string or epoch seconds/milliseconds."""
    if value is None:
        return None
    if isinstance(value, bool):
        raise UsageError(f"unexpected resets_at value: {value!r}")
    if isinstance(value, (int, float)):
        return int(value / 1000) if value > 10_000_000_000 else int(value)
    if isinstance(value, str):
        try:
            return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp())
        except ValueError as err:
            raise UsageError(f"unparseable resets_at: {value!r}") from err
    raise UsageError(f"unexpected resets_at type: {type(value).__name__}")


def _parse_retry_after(value: str | None) -> float | None:
    if value is None:
        return None
    try:
        return max(float(value), 0.0)
    except ValueError:
        return None  # an HTTP date; rare enough to ignore and use our own backoff
