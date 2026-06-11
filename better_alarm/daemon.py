import json
import os
import socket
from pathlib import Path

from datetime import datetime, timedelta

from .model import Alarm, AlarmStatus, expand_days
from .store import AlarmStore
from .clock import RealClock
from .scheduler import Scheduler
from .audio import AudioFeedback
from .notifications import NotificationService

DEFAULT_SNOOZE_MINUTES = 10


def run(data_dir: Path):
    store = AlarmStore(data_dir / "alarms.json")
    clock = RealClock()
    scheduler = Scheduler(clock)
    audio = AudioFeedback()
    notifications = NotificationService(log_path=data_dir / "notifications.log")

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    port = server.getsockname()[1]

    data_dir.mkdir(parents=True, exist_ok=True)
    daemon_file = data_dir / "daemon.json"
    daemon_file.write_text(json.dumps({"pid": os.getpid(), "port": port}))

    scheduler_thread = scheduler.start(store, audio, notifications)

    running = True
    while running:
        conn, _ = server.accept()
        with conn:
            data = conn.recv(4096)
            if not data:
                continue
            command = json.loads(data.decode().strip())
            if command.get("command") == "stop":
                running = False
                scheduler.stop()
                audio.stop()
                conn.sendall(b'{"status":"ok"}\n')
            elif command.get("command") == "list":
                alarms = store.load_all()
                conn.sendall((json.dumps({"alarms": [a.to_dict() for a in alarms]}) + "\n").encode())
            elif command.get("command") == "create":
                try:
                    if "recurring" in command:
                        days = expand_days(command["recurring"])
                        alarm = Alarm.create_recurring(at=command["at"], label=command["label"], days=days)
                    else:
                        alarm = Alarm.create(at=command["at"], label=command["label"])
                    store.save(alarm)
                    scheduler.wake()
                    conn.sendall((json.dumps({"status": "ok", "alarm": alarm.to_dict()}) + "\n").encode())
                except ValueError as e:
                    conn.sendall((json.dumps({"status": "error", "message": str(e)}) + "\n").encode())
            elif command.get("command") == "delete":
                try:
                    store.delete(command["id"])
                    scheduler.wake()
                    conn.sendall(b'{"status":"ok"}\n')
                except KeyError:
                    conn.sendall(b'{"status":"error","message":"Missing id"}\n')
                except ValueError as e:
                    conn.sendall((json.dumps({"status": "error", "message": str(e)}) + "\n").encode())
            elif command.get("command") == "snooze":
                alarms = store.load_all()
                alarm_id = command.get("id")
                duration = command.get("duration", DEFAULT_SNOOZE_MINUTES)
                try:
                    duration = int(duration)
                except (ValueError, TypeError):
                    conn.sendall((json.dumps({"status": "error", "message": "Invalid duration"}) + "\n").encode())
                    conn.shutdown(socket.SHUT_WR)
                    continue
                targets = [a for a in alarms if a.status == AlarmStatus.TRIGGERING]
                if alarm_id:
                    targets = [a for a in targets if a.id == alarm_id]
                if not targets and not alarm_id:
                    conn.sendall((json.dumps({"status": "error", "message": "No triggering alarms. Provide an alarm ID."}) + "\n").encode())
                elif alarm_id and not targets:
                    conn.sendall((json.dumps({"status": "error", "message": f"Triggering alarm {alarm_id} not found"}) + "\n").encode())
                else:
                    now = clock.now()
                    for alarm in targets:
                        alarm.status = AlarmStatus.SNOOZED
                        alarm.snooze_until = now + timedelta(minutes=duration)
                    store.update_all(alarms)
                    scheduler.wake()
                    conn.sendall(b'{"status":"ok"}\n')
            elif command.get("command") == "dismiss":
                alarms = store.load_all()
                alarm_id = command.get("id")
                targets = [a for a in alarms if a.status == AlarmStatus.TRIGGERING]
                if alarm_id:
                    targets = [a for a in targets if a.id == alarm_id]
                if not targets and not alarm_id:
                    conn.sendall((json.dumps({"status": "error", "message": "No triggering alarms. Provide an alarm ID."}) + "\n").encode())
                elif alarm_id and not targets:
                    conn.sendall((json.dumps({"status": "error", "message": f"Triggering alarm {alarm_id} not found"}) + "\n").encode())
                else:
                    for alarm in targets:
                        alarm.status = AlarmStatus.DISMISSED
                    store.update_all(alarms)
                    scheduler.wake()
                    conn.sendall(b'{"status":"ok"}\n')
            elif command.get("command") == "ping":
                conn.sendall(b'{"status":"ok"}\n')
            else:
                conn.sendall(b'{"status":"ok"}\n')
            conn.shutdown(socket.SHUT_WR)

    scheduler_thread.join(timeout=2)
    server.close()
    daemon_file.unlink(missing_ok=True)
