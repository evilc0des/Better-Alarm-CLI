import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class AlarmStatus(Enum):
    ACTIVE = "active"
    TRIGGERING = "triggering"
    SNOOZED = "snoozed"
    DISMISSED = "dismissed"
    TRIGGERED = "triggered"
    CANCELLED = "cancelled"


class AlarmType(Enum):
    ONE_TIME = "one_time"


@dataclass
class Alarm:
    id: str
    status: AlarmStatus
    alarm_type: AlarmType
    time: datetime
    label: str
    triggered_at: datetime | None = None
    snooze_until: datetime | None = None

    @classmethod
    def create(cls, at: str, label: str) -> "Alarm":
        return cls(
            id=uuid.uuid4().hex[:8],
            status=AlarmStatus.ACTIVE,
            alarm_type=AlarmType.ONE_TIME,
            time=parse_alarm_time(at),
            label=label,
            triggered_at=None,
            snooze_until=None,
        )

    def to_dict(self) -> dict:
        d = {
            "id": self.id,
            "status": self.status.value,
            "type": self.alarm_type.value,
            "time": self.time.isoformat(),
            "label": self.label,
        }
        if self.triggered_at is not None:
            d["triggered_at"] = self.triggered_at.isoformat()
        if self.snooze_until is not None:
            d["snooze_until"] = self.snooze_until.isoformat()
        return d

    @classmethod
    def from_dict(cls, data: dict) -> "Alarm":
        return cls(
            id=data["id"],
            status=AlarmStatus(data["status"]),
            alarm_type=AlarmType(data["type"]),
            time=datetime.fromisoformat(data["time"]),
            label=data["label"],
            triggered_at=datetime.fromisoformat(data["triggered_at"]) if data.get("triggered_at") else None,
            snooze_until=datetime.fromisoformat(data["snooze_until"]) if data.get("snooze_until") else None,
        )


def parse_alarm_time(value: str) -> datetime:
    formats = [
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d %I:%M %p",
        "%Y-%m-%d %I:%M%p",
        "%H:%M",
        "%I:%M %p",
        "%I:%M%p",
    ]
    now = datetime.now()
    for fmt in formats:
        try:
            parsed = datetime.strptime(value, fmt)
            if "%Y" not in fmt:
                parsed = parsed.replace(year=now.year, month=now.month, day=now.day)
            return parsed
        except ValueError:
            continue
    raise ValueError(f"Cannot parse time: {value}")
