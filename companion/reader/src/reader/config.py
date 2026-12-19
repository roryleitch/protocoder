"""Load the reader's settings from ~/.config/protocoder/reader.toml."""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

DEFAULT_PATH = Path.home() / ".config" / "protocoder" / "reader.toml"
MIN_POLL_SECONDS = 180
PEOPLE = ("rory", "luis")


class ConfigError(ValueError):
    """The config file exists but is wrong."""


@dataclass(frozen=True)
class Config:
    relay_url: str | None  # None = print-only mode (Phase 2)
    person: str
    writer_key: str | None
    poll_seconds: int = 300

    def __repr__(self) -> str:
        return (
            f"Config(relay_url={self.relay_url!r}, person={self.person!r}, "
            f"writer_key={'<hidden>' if self.writer_key else None}, poll_seconds={self.poll_seconds})"
        )


def config_path() -> Path:
    override = os.environ.get("PROTOCODER_READER_CONFIG")
    return Path(override).expanduser() if override else DEFAULT_PATH


def load_config(path: Path | None = None) -> Config:
    """Read the config; with no file, return print-only defaults."""
    path = path or config_path()
    if not path.exists():
        return Config(relay_url=None, person="rory", writer_key=None)

    with path.open("rb") as f:
        try:
            data = tomllib.load(f)
        except tomllib.TOMLDecodeError as err:
            raise ConfigError(f"{path}: {err}") from err

    person = data.get("person", "")
    if person not in PEOPLE:
        raise ConfigError(f"{path}: person must be one of {PEOPLE}, got {person!r}")

    relay_url = data.get("relay_url") or None
    writer_key = data.get("writer_key") or None
    if relay_url:
        relay_url = str(relay_url).rstrip("/")
        if not relay_url.startswith(("https://", "http://127.0.0.1", "http://localhost")):
            raise ConfigError(f"{path}: relay_url must be https:// (http only for localhost)")
        if not writer_key or writer_key == "paste-your-writer-key-here":
            raise ConfigError(f"{path}: set writer_key to your real writer key")

    poll = data.get("poll_seconds", 300)
    if not isinstance(poll, int) or poll < MIN_POLL_SECONDS:
        raise ConfigError(f"{path}: poll_seconds must be an integer >= {MIN_POLL_SECONDS}")

    return Config(relay_url=relay_url, person=person, writer_key=writer_key, poll_seconds=poll)
