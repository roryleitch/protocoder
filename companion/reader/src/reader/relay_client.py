"""Send the latest usage to the relay."""

from __future__ import annotations

from typing import Any

import httpx

from reader.config import Config


class RelayError(RuntimeError):
    """The relay couldn't be reached or refused the update."""


def post_usage(client: httpx.Client, config: Config, payload: dict[str, Any]) -> None:
    """POST the payload to /v1/usage/{person}; raise RelayError on failure."""
    if not config.relay_url or not config.writer_key:
        raise RelayError("no relay configured")
    url = f"{config.relay_url}/v1/usage/{config.person}"
    try:
        response = client.post(
            url, json=payload, headers={"Authorization": f"Bearer {config.writer_key}"}
        )
    except httpx.HTTPError as err:
        raise RelayError(f"network error: {type(err).__name__}") from err
    if response.status_code != 204:
        raise RelayError(f"relay answered HTTP {response.status_code}")
