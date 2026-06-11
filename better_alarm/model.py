import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class AlarmStatus(Enum):
    ACTIVE = "active"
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

    @classmethod
    def create(cls, at: str, label: str) -> "Alarm":
        return cls(
            id=uuid.uuid4().hex[:8],
            status=AlarmStatus.ACTIVE,
            alarm_type=AlarmType.ONE_TIME,
            time=parse_alarm_time(at),
            label=label,
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "status": self.status.value,
            "type": self.alarm_type.value,
            "time": self.time.isoformat(),
            "label": self.label,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Alarm":
        return cls(
            id=data["id"],
            status=AlarmStatus(data["status"]),
            alarm_type=AlarmType(data["type"]),
            time=datetime.fromisoformat(data["time"]),
            label=data["label"],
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
