import json
import subprocess

import pytest

from reader import keychain
from reader.keychain import NotSignedInError, parse_credentials, read_token

CREDS = {"claudeAiOauth": {"accessToken": "sk-secret", "refreshToken": "rt", "expiresAt": 1797708356000}}


def test_parse_credentials():
    token = parse_credentials(json.dumps(CREDS))
    assert token.access_token == "sk-secret"
    assert token.expires_at_ms == 1797708356000


def test_token_repr_hides_secret():
    assert "sk-secret" not in repr(parse_credentials(json.dumps(CREDS)))


@pytest.mark.parametrize("raw", ["not json", "{}", '{"claudeAiOauth": {}}', "[]"])
def test_bad_credentials(raw):
    with pytest.raises(NotSignedInError):
        parse_credentials(raw)


def test_read_token_uses_security(monkeypatch):
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(CREDS), stderr="")

    monkeypatch.setattr(keychain.subprocess, "run", fake_run)
    assert read_token().access_token == "sk-secret"
    assert calls[0][:2] == ["/usr/bin/security", "find-generic-password"]


def test_read_token_missing_item(monkeypatch):
    def fake_run(cmd, **kwargs):
        raise subprocess.CalledProcessError(44, cmd)

    monkeypatch.setattr(keychain.subprocess, "run", fake_run)
    with pytest.raises(NotSignedInError):
        read_token()
