import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from . import networking, platform_utils, startup


def _is_daemon_alive(port: int) -> bool:
    try:
        networking.send_command("127.0.0.1", port, {"command": "ping"})
        return True
    except Exception:
        return False


def start(data_dir: Path, silent: bool = False):
    daemon_file = data_dir / "daemon.json"
    if daemon_file.exists():
        try:
            data = json.loads(daemon_file.read_text())
            if _is_daemon_alive(data["port"]):
                if not silent:
                    print("Daemon is already running.")
                return
        except Exception:
            pass
        daemon_file.unlink(missing_ok=True)

    subprocess.Popen(
        [sys.executable, "-m", "better_alarm", "daemon", "--data-dir", str(data_dir)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    for _ in range(50):
        if daemon_file.exists():
            print("Daemon started.")
            break
        time.sleep(0.1)
    else:
        print("Daemon failed to start.", file=sys.stderr)
        sys.exit(1)


def stop(data_dir: Path):
    daemon_file = data_dir / "daemon.json"
    if not daemon_file.exists():
        print("Daemon is not running.")
        return
    data = json.loads(daemon_file.read_text())
    try:
        networking.send_command("127.0.0.1", data["port"], {"command": "stop"})
        print("Daemon stopped.")
    except Exception as e:
        print(f"Failed to stop daemon: {e}", file=sys.stderr)
        sys.exit(1)


def _ensure_daemon_and_send(data_dir: Path, command: dict) -> dict:
    daemon_file = data_dir / "daemon.json"

    def _try_send():
        data = json.loads(daemon_file.read_text())
        return networking.send_command("127.0.0.1", data["port"], command)

    if not daemon_file.exists():
        start(data_dir, silent=True)
        return _try_send()

    try:
        return _try_send()
    except Exception:
        pass

    # Connection failed — check for stale PID
    data = json.loads(daemon_file.read_text())
    if not platform_utils.is_process_alive(data["pid"]):
        daemon_file.unlink(missing_ok=True)
        start(data_dir, silent=True)
        return _try_send()
    else:
        print("Failed to communicate with daemon", file=sys.stderr)
        sys.exit(1)


def list_alarms(data_dir: Path):
    response = _ensure_daemon_and_send(data_dir, {"command": "list"})
    alarms = response.get("alarms", [])
    if not alarms:
        print("No alarms.")
        return
    print(f"{'ID':<10} {'Status':<10} {'Type':<12} {'Time':<20} {'Label'}")
    print("-" * 60)
    for a in alarms:
        time_str = a["time"].replace("T", " ")
        print(f"{a['id']:<10} {a['status']:<10} {a['type']:<12} {time_str:<20} {a['label']}")


def create_alarm(data_dir: Path, at: str, label: str, recurring: str | None = None):
    cmd = {"command": "create", "at": at, "label": label}
    if recurring is not None:
        cmd["recurring"] = recurring
    response = _ensure_daemon_and_send(data_dir, cmd)
    if response.get("status") == "error":
        print(f"Error: {response.get('message')}", file=sys.stderr)
        sys.exit(1)
    print(json.dumps(response))


def delete_alarm(data_dir: Path, alarm_id: str):
    response = _ensure_daemon_and_send(data_dir, {"command": "delete", "id": alarm_id})
    if response.get("status") == "error":
        print(f"Error: {response.get('message')}", file=sys.stderr)
        sys.exit(1)
    print("Alarm deleted.")


def snooze_alarm(data_dir: Path, alarm_id: str | None, duration: int):
    command = {"command": "snooze", "duration": duration}
    if alarm_id:
        command["id"] = alarm_id
    response = _ensure_daemon_and_send(data_dir, command)
    if response.get("status") == "error":
        print(f"Error: {response.get('message')}", file=sys.stderr)
        sys.exit(1)
    print("Alarm snoozed.")


def dismiss_alarm(data_dir: Path, alarm_id: str | None):
    command = {"command": "dismiss"}
    if alarm_id:
        command["id"] = alarm_id
    response = _ensure_daemon_and_send(data_dir, command)
    if response.get("status") == "error":
        print(f"Error: {response.get('message')}", file=sys.stderr)
        sys.exit(1)
    print("Alarm dismissed.")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="alarm")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("start")
    subparsers.add_parser("stop")
    subparsers.add_parser("list")

    create_parser = subparsers.add_parser("create")
    create_parser.add_argument("--at", required=True)
    create_parser.add_argument("--label", required=True)
    create_parser.add_argument("--recurring", default=None)

    delete_parser = subparsers.add_parser("delete")
    delete_parser.add_argument("id")

    snooze_parser = subparsers.add_parser("snooze")
    snooze_parser.add_argument("id", nargs="?")
    snooze_parser.add_argument("--duration", type=int, default=10)

    dismiss_parser = subparsers.add_parser("dismiss")
    dismiss_parser.add_argument("id", nargs="?")

    daemon_parser = subparsers.add_parser("daemon")
    daemon_parser.add_argument("--data-dir", required=True)

    subparsers.add_parser("startup-register")
    subparsers.add_parser("startup-unregister")

    args = parser.parse_args(argv)
    data_dir = platform_utils.get_data_dir()

    if args.command == "start":
        start(data_dir)
    elif args.command == "stop":
        stop(data_dir)
    elif args.command == "list":
        list_alarms(data_dir)
    elif args.command == "create":
        create_alarm(data_dir, args.at, args.label, args.recurring)
    elif args.command == "delete":
        delete_alarm(data_dir, args.id)
    elif args.command == "snooze":
        snooze_alarm(data_dir, args.id, args.duration)
    elif args.command == "dismiss":
        dismiss_alarm(data_dir, args.id)
    elif args.command == "daemon":
        from . import daemon
        daemon.run(data_dir)
    elif args.command == "startup-register":
        if startup.register_startup(data_dir):
            print("Startup registered.")
        else:
            print("Startup registration failed.", file=sys.stderr)
            sys.exit(1)
    elif args.command == "startup-unregister":
        if startup.unregister_startup():
            print("Startup unregistered.")
        else:
            print("Startup unregistration failed.", file=sys.stderr)
            sys.exit(1)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
