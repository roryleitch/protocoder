import time

import pytest

from conftest import LUIS_BOARD, LUIS_WRITER, RORY_BOARD, RORY_WRITER, bearer

NOW = int(time.time())
PAYLOAD = {
    "five_hour": 23.5,
    "five_hour_resets_at": NOW + 3600,
    "seven_day": 41.2,
    "seven_day_resets_at": NOW + 86400,
    "read_at": NOW,
}


def test_healthz_needs_no_key(client):
    assert client.get("/healthz").json() == {"ok": True}


def test_post_then_get_round_trip(client):
    assert client.post("/v1/usage/rory", json=PAYLOAD, headers=bearer(RORY_WRITER)).status_code == 204
    response = client.get("/v1/usage/rory", headers=bearer(RORY_BOARD))
    assert response.status_code == 200
    body = response.json()
    assert {k: body[k] for k in PAYLOAD} == PAYLOAD
    assert abs(body["updated_at"] - NOW) < 5


def test_get_before_any_data_is_404(client):
    assert client.get("/v1/usage/rory", headers=bearer(RORY_BOARD)).status_code == 404


def test_unknown_person_is_404(client):
    assert client.get("/v1/usage/bob", headers=bearer(RORY_BOARD)).status_code == 404


@pytest.mark.parametrize("headers", [{}, bearer("wrong-key"), {"Authorization": "Basic abc"}])
def test_missing_or_wrong_key_is_401(client, headers):
    response = client.get("/v1/usage/rory", headers=headers)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize(
    ("method", "path", "key"),
    [
        ("get", "/v1/usage/luis", RORY_BOARD),  # Rory's board reading Luis
        ("get", "/v1/usage/rory", RORY_WRITER),  # a writer key reading
        ("post", "/v1/usage/rory", RORY_BOARD),  # a board key writing
        ("post", "/v1/usage/rory", LUIS_WRITER),  # Luis writing Rory's usage
    ],
)
def test_wrong_person_or_role_is_403(client, method, path, key):
    kwargs = {"json": PAYLOAD} if method == "post" else {}
    assert getattr(client, method)(path, headers=bearer(key), **kwargs).status_code == 403


@pytest.mark.parametrize(
    "change",
    [
        {"five_hour": 150},
        {"seven_day": -1},
        {"read_at": NOW + 3600},
        {"five_hour_resets_at": NOW + 30 * 86400},
        {"surprise": 1},
    ],
)
def test_bad_payload_is_422(client, change):
    response = client.post("/v1/usage/rory", json=PAYLOAD | change, headers=bearer(RORY_WRITER))
    assert response.status_code == 422


def test_null_reset_times_allowed(client):
    payload = PAYLOAD | {"five_hour_resets_at": None, "five_hour": 0}
    assert client.post("/v1/usage/rory", json=payload, headers=bearer(RORY_WRITER)).status_code == 204


def test_people_are_kept_apart(client):
    client.post("/v1/usage/rory", json=PAYLOAD, headers=bearer(RORY_WRITER))
    client.post("/v1/usage/luis", json=PAYLOAD | {"five_hour": 1.0}, headers=bearer(LUIS_WRITER))
    assert client.get("/v1/usage/rory", headers=bearer(RORY_BOARD)).json()["five_hour"] == 23.5
    assert client.get("/v1/usage/luis", headers=bearer(LUIS_BOARD)).json()["five_hour"] == 1.0


def test_data_survives_restart(make_client):
    with make_client() as first:
        first.post("/v1/usage/rory", json=PAYLOAD, headers=bearer(RORY_WRITER))
    with make_client() as second:
        assert second.get("/v1/usage/rory", headers=bearer(RORY_BOARD)).json()["five_hour"] == 23.5


def test_docs_hidden_in_production(make_client):
    with make_client(production=True) as prod:
        assert prod.get("/docs").status_code == 404
        assert prod.get("/openapi.json").status_code == 404
    with make_client() as dev:
        assert dev.get("/docs").status_code == 200


def test_access_log_uses_cloudflare_ip_and_hides_keys(client, caplog):
    caplog.set_level("INFO", logger="relay")
    client.get("/v1/usage/rory", headers=bearer(RORY_BOARD) | {"CF-Connecting-IP": "203.0.113.7"})
    assert "203.0.113.7" in caplog.text
    assert RORY_BOARD not in caplog.text
