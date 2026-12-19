import json
from pathlib import Path

import httpx
import pytest
import respx

from reader.usage import (
    USAGE_URL,
    RateLimited,
    TokenExpired,
    UsageError,
    fetch_usage,
    to_payload,
)

FIXTURES = Path(__file__).parent / "fixtures"
NOW = 1_766_160_000


def load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


def test_to_payload_from_sample():
    payload = to_payload(load("usage_sample.json"), now=NOW)
    assert payload == {
        "five_hour": 23.0,
        "five_hour_resets_at": 1797714000,
        "seven_day": 41.0,
        "seven_day_resets_at": 1798106400,
        "read_at": NOW,
    }


@pytest.mark.skipif(not (FIXTURES / "usage_example.json").exists(), reason="run Phase 1 --save first")
def test_to_payload_from_real_fixture():
    payload = to_payload(load("usage_example.json"), now=NOW)
    assert 0 <= payload["five_hour"] <= 100
    assert 0 <= payload["seven_day"] <= 100


def test_prefers_utilization_precise():
    raw = {"seven_day": {"utilization": 15.0, "utilization_precise": 14.7, "resets_at": None}}
    assert to_payload(raw, now=NOW)["seven_day"] == 14.7


def test_missing_and_null_windows_count_as_zero():
    payload = to_payload({"five_hour": None}, now=NOW)
    assert payload["five_hour"] == 0.0
    assert payload["five_hour_resets_at"] is None
    assert payload["seven_day"] == 0.0


def test_epoch_seconds_and_milliseconds_accepted():
    raw = {
        "five_hour": {"utilization": 10, "resets_at": 1797714000},
        "seven_day": {"utilization": 20, "resets_at": 1798106400000},
    }
    payload = to_payload(raw, now=NOW)
    assert payload["five_hour_resets_at"] == 1797714000
    assert payload["seven_day_resets_at"] == 1798106400


def test_utilization_is_clamped():
    payload = to_payload({"five_hour": {"utilization": 130}}, now=NOW)
    assert payload["five_hour"] == 100.0


def test_bad_resets_at_raises():
    with pytest.raises(UsageError):
        to_payload({"five_hour": {"utilization": 1, "resets_at": "soon"}}, now=NOW)


@respx.mock
def test_fetch_sends_auth_and_beta_headers():
    route = respx.get(USAGE_URL).mock(return_value=httpx.Response(200, json={"five_hour": None}))
    with httpx.Client() as client:
        assert fetch_usage(client, "tok") == {"five_hour": None}
    request = route.calls.last.request
    assert request.headers["Authorization"] == "Bearer tok"
    assert request.headers["anthropic-beta"] == "oauth-2025-04-20"


@respx.mock
def test_fetch_401_is_token_expired():
    respx.get(USAGE_URL).mock(return_value=httpx.Response(401))
    with httpx.Client() as client, pytest.raises(TokenExpired):
        fetch_usage(client, "tok")


@respx.mock
def test_fetch_429_carries_retry_after():
    respx.get(USAGE_URL).mock(return_value=httpx.Response(429, headers={"Retry-After": "900"}))
    with httpx.Client() as client, pytest.raises(RateLimited) as info:
        fetch_usage(client, "tok")
    assert info.value.retry_after == 900


@respx.mock
def test_fetch_network_error_is_usage_error():
    respx.get(USAGE_URL).mock(side_effect=httpx.ConnectError("down"))
    with httpx.Client() as client, pytest.raises(UsageError):
        fetch_usage(client, "tok")
