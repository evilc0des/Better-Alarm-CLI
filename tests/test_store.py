import json

import pytest

from better_alarm.model import Alarm, AlarmStatus
from better_alarm.store import AlarmStore


def test_store_load_all_empty(tmp_path):
    store = AlarmStore(tmp_path / "alarms.json")
    assert store.load_all() == []


def test_store_save_and_load(tmp_path):
    store = AlarmStore(tmp_path / "alarms.json")
    alarm = Alarm.create(at="2026-06-12 07:00", label="Test")
    store.save(alarm)
    loaded = store.load_all()
    assert len(loaded) == 1
    assert loaded[0].id == alarm.id
    assert loaded[0].label == "Test"


def test_store_delete(tmp_path):
    store = AlarmStore(tmp_path / "alarms.json")
    alarm = Alarm.create(at="2026-06-12 07:00", label="Test")
    store.save(alarm)
    store.delete(alarm.id)
    assert store.load_all() == []


def test_store_atomic_write(tmp_path):
    store = AlarmStore(tmp_path / "alarms.json")
    alarm = Alarm.create(at="2026-06-12 07:00", label="Test")
    store.save(alarm)
    data = json.loads((tmp_path / "alarms.json").read_text())
    assert len(data) == 1
    assert data[0]["label"] == "Test"
    assert not (tmp_path / "alarms.json.tmp").exists()


def test_store_delete_nonexistent_id(tmp_path):
    store = AlarmStore(tmp_path / "alarms.json")
    alarm = Alarm.create(at="2026-06-12 07:00", label="Test")
    store.save(alarm)
    with pytest.raises(ValueError, match="Alarm with ID nonexistent not found"):
        store.delete("nonexistent")
    loaded = store.load_all()
    assert len(loaded) == 1
    assert loaded[0].id == alarm.id


def test_store_load_corrupted_json(tmp_path):
    alarms_file = tmp_path / "alarms.json"
    alarms_file.write_text("not json")
    store = AlarmStore(alarms_file)
    with pytest.raises(json.JSONDecodeError):
        store.load_all()


def test_store_load_empty_file(tmp_path):
    alarms_file = tmp_path / "alarms.json"
    alarms_file.write_text("")
    store = AlarmStore(alarms_file)
    with pytest.raises(json.JSONDecodeError):
        store.load_all()


def test_store_update_all_persists_changes(tmp_path):
    store = AlarmStore(tmp_path / "alarms.json")
    alarm = Alarm.create(at="2026-06-12 07:00", label="Test")
    store.save(alarm)
    alarm.status = AlarmStatus.TRIGGERING
    store.update_all([alarm])
    loaded = store.load_all()
    assert len(loaded) == 1
    assert loaded[0].status == AlarmStatus.TRIGGERING
