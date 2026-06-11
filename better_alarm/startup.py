import os
import subprocess
import sys
from pathlib import Path


def register_startup(data_dir: Path) -> bool:
    if os.name == "nt":
        cmd = [
            "schtasks.exe",
            "/create",
            "/tn", "BetterAlarm",
            "/tr", f"{sys.executable} -m better_alarm daemon --data-dir {data_dir}",
            "/sc", "onlogon",
        ]
        result = subprocess.run(cmd, capture_output=True)
        if result.returncode == 0:
            return True
        print("Automatic registration failed. Manual setup:")
        print(f"  schtasks.exe /create /tn BetterAlarm /tr \"{sys.executable} -m better_alarm daemon --data-dir {data_dir}\" /sc onlogon")
        return False
    elif sys.platform == "darwin":
        home = os.path.expanduser("~")
        plist_dir = os.path.join(home, "Library", "LaunchAgents")
        os.makedirs(plist_dir, exist_ok=True)
        plist_path = os.path.join(plist_dir, "com.better-alarm.plist")
        plist_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.better-alarm</string>
    <key>ProgramArguments</key>
    <array>
        <string>{sys.executable}</string>
        <string>-m</string>
        <string>better_alarm</string>
        <string>daemon</string>
        <string>--data-dir</string>
        <string>{data_dir}</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
</dict>
</plist>
"""
        with open(plist_path, "w") as f:
            f.write(plist_content)
        result = subprocess.run(["launchctl", "load", "-w", plist_path], capture_output=True)
        if result.returncode == 0:
            return True
        print("Automatic registration failed. Manual setup:")
        print(f"  1. Create the plist file at {plist_path}")
        print(f"  2. Run: launchctl load -w {plist_path}")
        return False
    elif sys.platform == "linux":
        home = os.path.expanduser("~")
        service_dir = os.path.join(home, ".config", "systemd", "user")
        os.makedirs(service_dir, exist_ok=True)
        service_path = os.path.join(service_dir, "better-alarm.service")
        service_content = f"""[Unit]
Description=Better Alarm Daemon

[Service]
ExecStart={sys.executable} -m better_alarm daemon --data-dir {data_dir}
Restart=on-failure

[Install]
WantedBy=default.target
"""
        with open(service_path, "w") as f:
            f.write(service_content)
        result = subprocess.run(["systemctl", "--user", "enable", "--now", "better-alarm.service"], capture_output=True)
        if result.returncode == 0:
            return True
        print("Automatic registration failed. Manual setup:")
        print(f"  1. Create the service file at {service_path}")
        print(f"  2. Run: systemctl --user enable --now better-alarm.service")
        return False
    return False


def is_startup_registered() -> bool:
    if os.name == "nt":
        result = subprocess.run(["schtasks.exe", "/query", "/tn", "BetterAlarm"], capture_output=True)
        return result.returncode == 0
    elif sys.platform == "darwin":
        home = os.path.expanduser("~")
        plist_path = os.path.join(home, "Library", "LaunchAgents", "com.better-alarm.plist")
        if not os.path.exists(plist_path):
            return False
        result = subprocess.run(["launchctl", "list", "com.better-alarm"], capture_output=True)
        return result.returncode == 0
    elif sys.platform == "linux":
        result = subprocess.run(["systemctl", "--user", "is-enabled", "better-alarm.service"], capture_output=True)
        return result.returncode == 0
    return False


def unregister_startup() -> bool:
    if os.name == "nt":
        result = subprocess.run(["schtasks.exe", "/delete", "/tn", "BetterAlarm", "/f"], capture_output=True)
        return result.returncode == 0
    elif sys.platform == "darwin":
        home = os.path.expanduser("~")
        plist_path = os.path.join(home, "Library", "LaunchAgents", "com.better-alarm.plist")
        result = subprocess.run(["launchctl", "unload", "-w", plist_path], capture_output=True)
        if os.path.exists(plist_path):
            os.remove(plist_path)
        return result.returncode == 0
    elif sys.platform == "linux":
        home = os.path.expanduser("~")
        service_path = os.path.join(home, ".config", "systemd", "user", "better-alarm.service")
        result = subprocess.run(["systemctl", "--user", "disable", "better-alarm.service"], capture_output=True)
        if os.path.exists(service_path):
            os.remove(service_path)
        return result.returncode == 0
    return False
