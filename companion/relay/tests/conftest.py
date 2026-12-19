import pytest
from fastapi.testclient import TestClient

from relay.auth import Identity, Role
from relay.main import create_app

KEYS = {
    "rory-writer-key-0123456789abcdef": Identity("rory", Role.WRITER),
    "rory-board-key-0123456789abcdefg": Identity("rory", Role.BOARD),
    "luis-writer-key-0123456789abcdef": Identity("luis", Role.WRITER),
    "luis-board-key-0123456789abcdefg": Identity("luis", Role.BOARD),
}
RORY_WRITER, RORY_BOARD, LUIS_WRITER, LUIS_BOARD = KEYS


def bearer(key: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {key}"}


@pytest.fixture
def make_client(tmp_path):
    def make(production: bool = False) -> TestClient:
        return TestClient(create_app(keys=KEYS, data_dir=tmp_path, production=production))

    return make


@pytest.fixture
def client(make_client):
    with make_client() as c:
        yield c
