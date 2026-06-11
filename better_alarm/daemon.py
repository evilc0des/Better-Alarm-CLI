import json
import os
import socket
from pathlib import Path

from .model import Alarm, expand_days
from .store import AlarmStore
from .clock import RealClock
from .scheduler import Scheduler
from .audio import AudioFeedback


def run(data_dir: Path):
    store = AlarmStore(data_dir / "alarms.json")
    clock = RealClock()
    scheduler = Scheduler(clock)
    audio = AudioFeedback()

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    port = server.getsockname()[1]

    data_dir.mkdir(parents=True, exist_ok=True)
    daemon_file = data_dir / "daemon.json"
    daemon_file.write_text(json.dumps({"pid": os.getpid(), "port": port}))

    scheduler_thread = scheduler.start(store, audio)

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
            else:
                conn.sendall(b'{"status":"ok"}\n')
            conn.shutdown(socket.SHUT_WR)

    scheduler_thread.join(timeout=2)
    server.close()
    daemon_file.unlink(missing_ok=True)
