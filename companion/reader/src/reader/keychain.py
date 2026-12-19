"""Read the Claude Code OAuth access token from the macOS Keychain.

The reader never refreshes the token itself: Claude Code owns it, and a
refresh here could rotate the refresh token and log Claude Code out.
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass

KEYCHAIN_SERVICE = "Claude Code-credentials"
SECURITY = "/usr/bin/security"  # absolute: launchd gives agents a minimal PATH


class NotSignedInError(RuntimeError):
    """No usable Claude Code credentials were found."""


@dataclass(frozen=True)
class Token:
    access_token: str
    expires_at_ms: int | None

    def __repr__(self) -> str:  # never show the secret, even in tracebacks
        return f"Token(access_token=<hidden>, expires_at_ms={self.expires_at_ms})"


def read_token() -> Token:
    """Return the current access token stored by Claude Code."""
    try:
        result = subprocess.run(
            [SECURITY, "find-generic-password", "-s", KEYCHAIN_SERVICE, "-w"],
            capture_output=True,
            text=True,
            check=True,
        )
    except FileNotFoundError as err:
        raise NotSignedInError(f"{SECURITY} not found; the reader only runs on macOS") from err
    except subprocess.CalledProcessError as err:
        raise NotSignedInError(
            f"No Keychain item {KEYCHAIN_SERVICE!r}. Run `claude` and /login once."
        ) from err
    return parse_credentials(result.stdout)


def parse_credentials(raw: str) -> Token:
    """Pull the access token out of Claude Code's credentials JSON."""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as err:
        raise NotSignedInError("Stored credentials are not valid JSON") from err

    oauth = data.get("claudeAiOauth") if isinstance(data, dict) else None
    if not isinstance(oauth, dict) or not oauth.get("accessToken"):
        raise NotSignedInError("Credentials have no claudeAiOauth.accessToken")

    expires = oauth.get("expiresAt")
    return Token(
        access_token=str(oauth["accessToken"]),
        expires_at_ms=int(expires) if isinstance(expires, (int, float)) else None,
    )
