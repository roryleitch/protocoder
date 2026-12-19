import pytest

from relay.auth import Identity, KeyConfigError, Role, identify, load_keys

GOOD = {
    "KEY_RORY_WRITER": "a" * 32,
    "KEY_RORY_BOARD": "b" * 32,
    "KEY_LUIS_WRITER": "c" * 32,
    "KEY_LUIS_BOARD": "d" * 32,
}


def test_load_keys():
    keys = load_keys(GOOD)
    assert keys["a" * 32] == Identity("rory", Role.WRITER)
    assert keys["d" * 32] == Identity("luis", Role.BOARD)


@pytest.mark.parametrize(
    "change",
    [
        {"KEY_LUIS_BOARD": ""},
        {"KEY_LUIS_BOARD": "change-me"},
        {"KEY_LUIS_BOARD": "short"},
        {"KEY_LUIS_BOARD": "a" * 32},  # duplicate of Rory's writer key
    ],
)
def test_bad_keys_refuse_to_start(change):
    with pytest.raises(KeyConfigError):
        load_keys(GOOD | change)


def test_missing_key_refuses_to_start():
    env = dict(GOOD)
    del env["KEY_RORY_BOARD"]
    with pytest.raises(KeyConfigError, match="KEY_RORY_BOARD"):
        load_keys(env)


def test_identify():
    keys = load_keys(GOOD)
    assert identify("b" * 32, keys) == Identity("rory", Role.BOARD)
    assert identify("nope", keys) is None
