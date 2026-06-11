import json
import os
import threading
from pathlib import Path
from typing import List

from .model import Alarm


class AlarmStore:
    def __init__(self, path: Path):
        self.path = path
        self._lock = threading.RLock()

    def load_all(self) -> List[Alarm]:
        with self._lock:
            if not self.path.exists():
                return []
            data = json.loads(self.path.read_text())
            return [Alarm.from_dict(item) for item in data]

    def save(self, alarm: Alarm) -> None:
        with self._lock:
            alarms = self.load_all()
            alarms.append(alarm)
            self._write_all(alarms)

    def delete(self, alarm_id: str) -> None:
        with self._lock:
            alarms = self.load_all()
            if not any(a.id == alarm_id for a in alarms):
                raise ValueError(f"Alarm with ID {alarm_id} not found")
            alarms = [a for a in alarms if a.id != alarm_id]
            self._write_all(alarms)

    def update_all(self, alarms: List[Alarm]) -> None:
        with self._lock:
            self._write_all(alarms)

    def _write_all(self, alarms: List[Alarm]) -> None:
        data = [a.to_dict() for a in alarms]
        tmp_path = self.path.with_suffix(".tmp")
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, self.path)
