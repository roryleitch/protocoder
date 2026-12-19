"""Per-person bearer keys: a writer key for each reader, a board key for each board."""

from __future__ import annotations

import hmac
import os
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum

PEOPLE = ("rory", "luis")
PLACEHOLDERS = {"", "change-me", "paste-real-key"}
MIN_KEY_LENGTH = 24


class Role(str, Enum):
    WRITER = "writer"
    BOARD = "board"


@dataclass(frozen=True)
class Identity:
    person: str
    role: Role


class KeyConfigError(RuntimeError):
    """A key is missing or still a placeholder."""


def env_name(person: str, role: Role) -> str:
    return f"KEY_{person.upper()}_{role.name}"


def load_keys(env: Mapping[str, str] | None = None) -> dict[str, Identity]:
    """Read all four keys from the environment; refuse to start if any is unusable."""
    env = os.environ if env is None else env
    keys: dict[str, Identity] = {}
    problems = []
    for person in PEOPLE:
        for role in Role:
            name = env_name(person, role)
            value = env.get(name, "").strip()
            if value in PLACEHOLDERS or len(value) < MIN_KEY_LENGTH:
                problems.append(name)
            elif value in keys:
                problems.append(f"{name} (duplicate)")
            else:
                keys[value] = Identity(person, role)
    if problems:
        raise KeyConfigError(
            "Set these to random keys of at least "
            f"{MIN_KEY_LENGTH} characters: {', '.join(problems)}"
        )
    return keys


def identify(token: str, keys: Mapping[str, Identity]) -> Identity | None:
    """Match a presented token against every key in constant time."""
    found = None
    presented = token.encode()
    for key, identity in keys.items():
        if hmac.compare_digest(presented, key.encode()):
            found = identity  # keep looping so timing doesn't depend on position
    return found
