"""Latest usage per person, kept in memory and saved to data/usage.json."""

from __future__ import annotations

import json
import logging
import os
import tempfile
import threading
from pathlib import Path

from relay.models import UsageRecord

log = logging.getLogger("relay.store")


class UsageStore:
    def __init__(self, data_dir: Path) -> None:
        self.path = Path(data_dir) / "usage.json"
        self._lock = threading.Lock()
        self._records: dict[str, UsageRecord] = {}
        self._load()

    def get(self, person: str) -> UsageRecord | None:
        with self._lock:
            return self._records.get(person)

    def put(self, person: str, record: UsageRecord) -> None:
        with self._lock:
            self._records[person] = record
            self._save()

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            raw = json.loads(self.path.read_text())
            self._records = {p: UsageRecord.model_validate(r) for p, r in raw.items()}
        except (ValueError, TypeError, AttributeError) as err:
            log.error("ignoring unreadable %s: %s", self.path, err)
            self._records = {}

    def _save(self) -> None:
        """Write to a temp file, then rename over the old one (atomic on POSIX)."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = {p: r.model_dump() for p, r in self._records.items()}
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".usage-", suffix=".json")
        try:
            with os.fdopen(fd, "w") as f:
                json.dump(data, f, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise
