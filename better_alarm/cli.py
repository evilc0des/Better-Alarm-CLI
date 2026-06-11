import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from . import networking, platform_utils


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


def list_alarms(data_dir: Path):
    daemon_file = data_dir / "daemon.json"

    def _try_list():
        data = json.loads(daemon_file.read_text())
        response = networking.send_command("127.0.0.1", data["port"], {"command": "list"})
        print(json.dumps(response.get("alarms", [])))

    if not daemon_file.exists():
        start(data_dir, silent=True)
        _try_list()
        return

    try:
        _try_list()
        return
    except Exception:
        pass

    # Connection failed — check for stale PID
    data = json.loads(daemon_file.read_text())
    if not platform_utils.is_process_alive(data["pid"]):
        daemon_file.unlink(missing_ok=True)
        start(data_dir, silent=True)
        _try_list()
    else:
        print("Failed to list alarms: daemon is not responding", file=sys.stderr)
        sys.exit(1)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="alarm")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("start")
    subparsers.add_parser("stop")
    subparsers.add_parser("list")
    daemon_parser = subparsers.add_parser("daemon")
    daemon_parser.add_argument("--data-dir", required=True)

    args = parser.parse_args(argv)
    data_dir = platform_utils.get_data_dir()

    if args.command == "start":
        start(data_dir)
    elif args.command == "stop":
        stop(data_dir)
    elif args.command == "list":
        list_alarms(data_dir)
    elif args.command == "daemon":
        from . import daemon
        daemon.run(Path(args.data_dir))
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
