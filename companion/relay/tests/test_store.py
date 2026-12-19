import json

from relay.models import UsageRecord
from relay.store import UsageStore

RECORD = UsageRecord(
    five_hour=1.0, five_hour_resets_at=None, seven_day=2.0,
    seven_day_resets_at=None, read_at=100, updated_at=101,
)


def test_put_saves_and_reloads(tmp_path):
    UsageStore(tmp_path).put("rory", RECORD)
    assert json.loads((tmp_path / "usage.json").read_text())["rory"]["updated_at"] == 101
    assert UsageStore(tmp_path).get("rory") == RECORD


def test_no_temp_files_left(tmp_path):
    UsageStore(tmp_path).put("rory", RECORD)
    assert [p.name for p in tmp_path.iterdir()] == ["usage.json"]


def test_corrupt_file_is_ignored(tmp_path):
    (tmp_path / "usage.json").write_text("{not json")
    assert UsageStore(tmp_path).get("rory") is None
