#!/usr/bin/env python3
"""Phase 1 helper: look at Claude's undocumented usage endpoint safely.

What it does:
  1. Reads the Claude Code credentials from the macOS Keychain
     (or a credentials JSON file with --credentials-file, e.g. on Linux).
  2. Reports when the access token expires, and appends that to a small log
     so you can see over days whether Claude Code keeps it fresh.
  3. Calls GET https://api.anthropic.com/api/oauth/usage once and describes
     the response: the type and value of `utilization` and `resets_at` for
     each window, and any other fields.
  4. With --save, writes an anonymised copy of the response as a test fixture.

It NEVER prints, logs or saves the access or refresh token.

Standard library only, so it runs before `uv add` with plain `python3`.

Usage (from companion/reader/):
  python3 scripts/explore_usage.py                 # check token + call endpoint
  python3 scripts/explore_usage.py --save          # ...and save the fixture
  python3 scripts/explore_usage.py --expiry-only   # token expiry only, no API call
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

USAGE_URL = "https://api.anthropic.com/api/oauth/usage"
BETA_HEADER = "oauth-2025-04-20"
KEYCHAIN_SERVICE = "Claude Code-credentials"

STATE_DIR = Path.home() / ".config" / "protocoder"
LAST_CALL_FILE = STATE_DIR / "explore-last-call"
EXPIRY_LOG = STATE_DIR / "token-expiry-log.csv"
MIN_SECONDS_BETWEEN_CALLS = 180  # the endpoint rate-limits hard; stay well clear

DEFAULT_FIXTURE = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "usage_example.json"

# Field names whose string values could identify you; redacted in the fixture.
SENSITIVE_HINTS = ("id", "uuid", "email", "account", "org", "name", "token", "key")


# ---------------------------------------------------------------- credentials

def load_credentials(credentials_file: Path | None) -> dict[str, Any]:
    """Return the `claudeAiOauth` object from the Keychain or a JSON file."""
    if credentials_file is not None:
        raw = credentials_file.read_text()
    else:
        try:
            result = subprocess.run(
                ["/usr/bin/security", "find-generic-password", "-s", KEYCHAIN_SERVICE, "-w"],
                capture_output=True,
                text=True,
                check=True,
            )
        except FileNotFoundError:
            sys.exit("Can't find /usr/bin/security. Not on macOS? Use --credentials-file.")
        except subprocess.CalledProcessError:
            sys.exit(
                f"No Keychain item '{KEYCHAIN_SERVICE}'. Install Claude Code, run `claude`, "
                "then /login, and try again."
            )
        raw = result.stdout

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        sys.exit("The stored credentials aren't valid JSON; the format may have changed.")

    oauth = data.get("claudeAiOauth")
    if not isinstance(oauth, dict) or not oauth.get("accessToken"):
        sys.exit("Credentials found, but no claudeAiOauth.accessToken inside. Format changed?")
    return oauth


def describe_credentials(oauth: dict[str, Any]) -> None:
    """Print what's in the credentials without printing any secret."""
    print("Credentials")
    print(f"  fields present : {', '.join(sorted(oauth))}")
    for field in ("scopes", "subscriptionType", "rateLimitTier"):
        if field in oauth:
            print(f"  {field:<15}: {oauth[field]}")

    expires_ms = oauth.get("expiresAt")
    if isinstance(expires_ms, (int, float)):
        expires = datetime.fromtimestamp(expires_ms / 1000, tz=timezone.utc)
        left = expires_ms / 1000 - time.time()
        state = f"in {format_duration(left)}" if left > 0 else f"EXPIRED {format_duration(-left)} ago"
        print(f"  expiresAt      : {expires.astimezone():%Y-%m-%d %H:%M:%S %Z} ({state})")
        log_expiry(int(expires_ms))
    else:
        print("  expiresAt      : missing or not a number")
    print()


def log_expiry(expires_ms: int) -> None:
    """Append now + expiresAt to a CSV, and say whether it changed since last run."""
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    previous = None
    if EXPIRY_LOG.exists():
        lines = EXPIRY_LOG.read_text().strip().splitlines()
        if len(lines) > 1:
            previous = int(lines[-1].split(",")[1])
    else:
        EXPIRY_LOG.write_text("checked_at,expires_at_ms\n")

    with EXPIRY_LOG.open("a") as f:
        f.write(f"{datetime.now().astimezone().isoformat(timespec='seconds')},{expires_ms}\n")

    if previous is None:
        print(f"  expiry log     : started at {EXPIRY_LOG}")
    elif previous != expires_ms:
        print("  expiry log     : CHANGED since last check, so the token was refreshed")
    else:
        print("  expiry log     : same as last check (not refreshed since)")


# ---------------------------------------------------------------- endpoint

def check_rate_guard(force: bool) -> None:
    if force or not LAST_CALL_FILE.exists():
        return
    elapsed = time.time() - float(LAST_CALL_FILE.read_text().strip() or 0)
    if elapsed < MIN_SECONDS_BETWEEN_CALLS:
        wait = MIN_SECONDS_BETWEEN_CALLS - elapsed
        sys.exit(
            f"Last call was {int(elapsed)} s ago. Wait {int(wait)} s more "
            "(the endpoint rate-limits hard), or pass --force."
        )


def fetch_usage(token: str, url: str) -> dict[str, Any]:
    request = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "anthropic-beta": BETA_HEADER,
            "Accept": "application/json",
            "User-Agent": "protocoder-explore/0.1",
        },
    )
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    LAST_CALL_FILE.write_text(str(time.time()))
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            print(f"HTTP {response.status}")
            body = response.read().decode()
    except urllib.error.HTTPError as err:
        print(f"HTTP {err.code}")
        retry_after = err.headers.get("Retry-After")
        if retry_after:
            print(f"  Retry-After: {retry_after}")
        hints = {
            401: "Token rejected. It may have expired; open Claude Code once so it refreshes.",
            403: "Forbidden. The token may lack the scope this endpoint needs.",
            429: "Rate limited. Wait at least 30 minutes before trying again.",
        }
        sys.exit(hints.get(err.code, "Unexpected error from the endpoint."))
    except urllib.error.URLError as err:
        sys.exit(f"Network error: {err.reason}")

    try:
        return json.loads(body)
    except json.JSONDecodeError:
        sys.exit("Response wasn't JSON. First 200 characters:\n" + body[:200])


# ---------------------------------------------------------------- analysis

def describe_usage(data: dict[str, Any]) -> None:
    print("\nResponse shape")
    print(f"  top-level fields: {', '.join(sorted(data))}")
    for window in ("five_hour", "seven_day"):
        print(f"\n  {window}:")
        value = data.get(window, "<missing>")
        if not isinstance(value, dict):
            print(f"    {value!r}")
            continue
        for field, item in value.items():
            print(f"    {field:<12} {type(item).__name__:<6} {item!r}{interpret(field, item)}")

    others = [k for k in data if k not in ("five_hour", "seven_day")]
    if others:
        print("\n  other fields (shape only):")
        for key in sorted(others):
            print(f"    {key}: {shape(data[key])}")

    print("\nThings to note in the plan:")
    five = data.get("five_hour")
    if isinstance(five, dict):
        util = five.get("utilization")
        if isinstance(util, (int, float)):
            scale = "0-1 (fraction)" if util <= 1 else "0-100 (percent)"
            print(f"  - utilization looks like {scale}; check again when usage is above 1%.")
        resets = five.get("resets_at")
        print(f"  - resets_at is a {type(resets).__name__}"
              f"{' (ISO-8601 string)' if isinstance(resets, str) else ''}.")
    else:
        print("  - five_hour is missing or null right now (no active window?).")


def interpret(field: str, value: Any) -> str:
    """Add a human reading for timestamps."""
    if field != "resets_at" or value is None:
        return ""
    try:
        if isinstance(value, str):
            moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
        elif isinstance(value, (int, float)):
            moment = datetime.fromtimestamp(value, tz=timezone.utc)
        else:
            return ""
    except ValueError:
        return "  (unparsed)"
    left = moment.timestamp() - time.time()
    when = f"in {format_duration(left)}" if left > 0 else f"{format_duration(-left)} ago"
    return f"  -> {moment.astimezone():%a %H:%M %Z} ({when}, epoch {int(moment.timestamp())})"


def shape(value: Any) -> str:
    if isinstance(value, dict):
        return "{" + ", ".join(f"{k}: {shape(v)}" for k, v in value.items()) + "}"
    if isinstance(value, list):
        return f"[{shape(value[0])}, ...]" if value else "[]"
    return type(value).__name__


def anonymise(value: Any, key: str = "") -> Any:
    """Keep numbers, bools, nulls and timestamps; redact anything identifying."""
    if isinstance(value, dict):
        return {k: anonymise(v, k) for k, v in value.items()}
    if isinstance(value, list):
        return [anonymise(v, key) for v in value]
    if isinstance(value, str):
        lowered = key.lower()
        if lowered.endswith("_at") or lowered in ("resets_at",):
            return value
        if any(hint in lowered for hint in SENSITIVE_HINTS):
            return "REDACTED"
    return value


def format_duration(seconds: float) -> str:
    seconds = int(seconds)
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    minutes = rest // 60
    if days:
        return f"{days}d {hours}h"
    if hours:
        return f"{hours}h {minutes}m"
    return f"{minutes}m"


# ---------------------------------------------------------------- main

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--save", nargs="?", const=DEFAULT_FIXTURE, type=Path, metavar="PATH",
                        help=f"save an anonymised fixture (default {DEFAULT_FIXTURE})")
    parser.add_argument("--expiry-only", action="store_true",
                        help="only report token expiry; don't call the endpoint")
    parser.add_argument("--credentials-file", type=Path,
                        help="read credentials JSON from a file instead of the Keychain")
    parser.add_argument("--force", action="store_true",
                        help=f"skip the {MIN_SECONDS_BETWEEN_CALLS} s gap between calls")
    parser.add_argument("--url", default=USAGE_URL, help=argparse.SUPPRESS)  # for testing
    args = parser.parse_args()

    oauth = load_credentials(args.credentials_file)
    describe_credentials(oauth)
    if args.expiry_only:
        return

    check_rate_guard(args.force)
    data = fetch_usage(oauth["accessToken"], args.url)
    describe_usage(data)

    if args.save:
        args.save.parent.mkdir(parents=True, exist_ok=True)
        args.save.write_text(json.dumps(anonymise(data), indent=2) + "\n")
        print(f"\nSaved anonymised fixture to {args.save}. Open it and check before committing.")


if __name__ == "__main__":
    main()
