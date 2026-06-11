from datetime import datetime

import pytest

from datetime import datetime

from better_alarm.model import Alarm, AlarmStatus, AlarmType, parse_alarm_time, expand_days


def test_parse_alarm_time_24h_with_date():
    dt = parse_alarm_time("2026-06-12 07:00")
    assert dt == datetime(2026, 6, 12, 7, 0)


def test_parse_alarm_time_12h_with_date():
    dt = parse_alarm_time("2026-06-12 07:30 PM")
    assert dt == datetime(2026, 6, 12, 19, 30)


def test_parse_alarm_time_12h_no_space():
    dt = parse_alarm_time("2026-06-12 07:30AM")
    assert dt == datetime(2026, 6, 12, 7, 30)


def test_parse_alarm_time_time_only_24h():
    dt = parse_alarm_time("14:30")
    now = datetime.now()
    assert dt.year == now.year
    assert dt.month == now.month
    assert dt.day == now.day
    assert dt.hour == 14
    assert dt.minute == 30


def test_parse_alarm_time_time_only_12h():
    dt = parse_alarm_time("2:30 PM")
    now = datetime.now()
    assert dt.year == now.year
    assert dt.month == now.month
    assert dt.day == now.day
    assert dt.hour == 14
    assert dt.minute == 30


def test_parse_alarm_time_invalid():
    with pytest.raises(ValueError):
        parse_alarm_time("not a time")


def test_parse_alarm_time_empty_string():
    with pytest.raises(ValueError):
        parse_alarm_time("")


def test_parse_alarm_time_invalid_hour():
    with pytest.raises(ValueError):
        parse_alarm_time("25:00")


def test_parse_alarm_time_invalid_12h_pm():
    with pytest.raises(ValueError):
        parse_alarm_time("13:30 PM")


def test_alarm_create_recurring():
    alarm = Alarm.create_recurring(at="07:00", label="Morning", days=["mon", "tue", "wed"])
    assert alarm.status == AlarmStatus.ACTIVE
    assert alarm.alarm_type == AlarmType.RECURRING
    assert alarm.label == "Morning"
    assert alarm.time.hour == 7
    assert alarm.time.minute == 0
    assert alarm.days == ["mon", "tue", "wed"]
    assert len(alarm.id) == 8


def test_expand_days_weekdays():
    assert expand_days("weekdays") == ["mon", "tue", "wed", "thu", "fri"]


def test_expand_days_weekends():
    assert expand_days("weekends") == ["sat", "sun"]


def test_expand_days_custom():
    assert expand_days("mon,wed,fri") == ["mon", "wed", "fri"]


def test_expand_days_daily():
    assert expand_days("daily") == ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def test_expand_days_invalid_keyword():
    with pytest.raises(ValueError, match="Invalid recurring days"):
        expand_days("invalid")


def test_expand_days_invalid_day():
    with pytest.raises(ValueError, match="Invalid recurring days"):
        expand_days("mon,invalid")


def test_expand_days_invalid_mixed():
    with pytest.raises(ValueError, match="Invalid recurring days"):
        expand_days("mon,foo,bar")


def test_alarm_create():
    alarm = Alarm.create(at="2026-06-12 07:00", label="Test")
    assert alarm.status == AlarmStatus.ACTIVE
    assert alarm.alarm_type == AlarmType.ONE_TIME
    assert alarm.label == "Test"
    assert alarm.time == datetime(2026, 6, 12, 7, 0)
    assert len(alarm.id) == 8


def test_alarm_to_dict():
    alarm = Alarm.create(at="2026-06-12 07:00", label="Test")
    d = alarm.to_dict()
    assert d["status"] == "active"
    assert d["type"] == "one_time"
    assert d["label"] == "Test"
    assert "id" in d
    assert "time" in d


def test_alarm_from_dict():
    alarm = Alarm.create(at="2026-06-12 07:00", label="Test")
    d = alarm.to_dict()
    restored = Alarm.from_dict(d)
    assert restored == alarm


def test_alarm_to_dict_with_triggered_at():
    alarm = Alarm.create(at="2026-06-12 07:00", label="Test")
    alarm.status = AlarmStatus.TRIGGERING
    alarm.triggered_at = datetime(2026, 6, 12, 7, 0)
    d = alarm.to_dict()
    assert d["status"] == "triggering"
    assert d["triggered_at"] == "2026-06-12T07:00:00"


def test_alarm_from_dict_with_triggered_at():
    d = {
        "id": "abc123",
        "status": "triggering",
        "type": "one_time",
        "time": "2026-06-12T07:00:00",
        "label": "Test",
        "triggered_at": "2026-06-12T07:00:00",
    }
    alarm = Alarm.from_dict(d)
    assert alarm.status == AlarmStatus.TRIGGERING
    assert alarm.triggered_at == datetime(2026, 6, 12, 7, 0)


def test_alarm_to_dict_with_snooze_until():
    alarm = Alarm.create(at="2026-06-12 07:00", label="Test")
    alarm.status = AlarmStatus.SNOOZED
    alarm.snooze_until = datetime(2026, 6, 12, 7, 10)
    d = alarm.to_dict()
    assert d["status"] == "snoozed"
    assert d["snooze_until"] == "2026-06-12T07:10:00"


def test_alarm_from_dict_with_snooze_until():
    d = {
        "id": "abc123",
        "status": "snoozed",
        "type": "one_time",
        "time": "2026-06-12T07:00:00",
        "label": "Test",
        "snooze_until": "2026-06-12T07:10:00",
    }
    alarm = Alarm.from_dict(d)
    assert alarm.status == AlarmStatus.SNOOZED
    assert alarm.snooze_until == datetime(2026, 6, 12, 7, 10)
    
def test_recurring_alarm_to_dict_includes_days():
    alarm = Alarm.create_recurring(at="07:00", label="Morning", days=["mon", "tue"])
    d = alarm.to_dict()
    assert d["type"] == "recurring"
    assert d["days"] == ["mon", "tue"]


def test_recurring_alarm_from_dict_restores_days():
    d = {
        "id": "abc123",
        "status": "active",
        "type": "recurring",
        "time": "2026-06-12T07:00:00",
        "label": "Morning",
        "days": ["mon", "tue"],
    }
    alarm = Alarm.from_dict(d)
    assert alarm.alarm_type == AlarmType.RECURRING
    assert alarm.days == ["mon", "tue"]
