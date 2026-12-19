import httpx
import respx

from reader.app import Reader, backoff_delay
from reader.config import Config
from reader.keychain import NotSignedInError, Token
from reader.usage import USAGE_URL

RELAY = "https://relay.example"
CONFIG = Config(relay_url=RELAY, person="rory", writer_key="wk", poll_seconds=300)
USAGE = {"five_hour": {"utilization": 12.5, "resets_at": 1797714000}, "seven_day": None}


def token():
    return Token(access_token="tok", expires_at_ms=None)


def make(config=CONFIG, token_source=token):
    return Reader(config, httpx.Client(), token_source=token_source, clock=lambda: 1_766_160_000)


def test_backoff_grows_and_caps():
    no_jitter = lambda: 0.0  # noqa: E731
    assert [backoff_delay(n, None, no_jitter) for n in (1, 2, 3, 4, 9)] == [300, 600, 1200, 1800, 1800]
    assert backoff_delay(1, 2400, no_jitter) == 2400
    assert 300 <= backoff_delay(1, None) <= 330


@respx.mock
def test_round_sends_payload_to_relay():
    respx.get(USAGE_URL).mock(return_value=httpx.Response(200, json=USAGE))
    post = respx.post(f"{RELAY}/v1/usage/rory").mock(return_value=httpx.Response(204))
    assert make().run_once() == 300
    request = post.calls.last.request
    assert request.headers["Authorization"] == "Bearer wk"
    assert b'"five_hour":12.5' in request.content


@respx.mock
def test_print_only_mode_never_posts():
    respx.get(USAGE_URL).mock(return_value=httpx.Response(200, json=USAGE))
    reader = make(Config(relay_url=None, person="rory", writer_key=None))
    assert reader.run_once() == 300  # respx would fail on an unmocked POST


@respx.mock
def test_429_backs_off_then_resets():
    route = respx.get(USAGE_URL)
    route.side_effect = [httpx.Response(429), httpx.Response(429), httpx.Response(200, json=USAGE)]
    respx.post(f"{RELAY}/v1/usage/rory").mock(return_value=httpx.Response(204))
    reader = make()
    assert 300 <= reader.run_once() <= 330
    assert 600 <= reader.run_once() <= 630
    assert reader.run_once() == 300
    assert reader.strikes == 0


@respx.mock
def test_relay_down_does_not_crash():
    respx.get(USAGE_URL).mock(return_value=httpx.Response(200, json=USAGE))
    respx.post(f"{RELAY}/v1/usage/rory").mock(side_effect=httpx.ConnectError("down"))
    assert make().run_once() == 300


def test_not_signed_in_waits_normally():
    def missing():
        raise NotSignedInError("nope")

    assert make(token_source=missing).run_once() == 300


@respx.mock
def test_token_never_logged(caplog):
    caplog.set_level("DEBUG")
    respx.get(USAGE_URL).mock(return_value=httpx.Response(401))
    make().run_once()
    assert "tok" not in caplog.text.replace("token", "")
