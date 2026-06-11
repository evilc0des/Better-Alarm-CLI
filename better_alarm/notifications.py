import os
import subprocess
import sys
from pathlib import Path
from datetime import datetime


class NoOpNotifications:
    def notify(self, label: str) -> None:
        pass


class NotificationService:
    """Attempts native desktop notifications. Falls back to a log file."""

    def __init__(self, log_path=None):
        self._log_path = log_path

    def notify(self, label: str) -> None:
        if os.name == "nt":
            self._notify_windows(label)
        elif sys.platform == "darwin":
            self._notify_macos(label)
        else:
            self._notify_linux(label)

    def _notify_windows(self, label: str) -> None:
        script = f"Import-Module BurntToast; New-BurntToastNotification -Text '{label}' -SnoozeAndDismiss"
        result = subprocess.run(
            ["powershell", "-Command", script],
            capture_output=True,
        )
        if result.returncode == 0:
            return
        result = subprocess.run(
            ["msg", "*", label],
            capture_output=True,
        )
        if result.returncode == 0:
            return
        self._fallback_to_log(label)

    def _notify_macos(self, label: str) -> None:
        try:
            subprocess.run(
                ["terminal-notifier", "-title", "Better Alarm", "-message", label, "-actions", "Snooze", "-closeLabel", "Dismiss"],
                capture_output=True,
            )
            return
        except FileNotFoundError:
            pass
        script = f'display notification "{label}" with title "Better Alarm"'
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
        )
        if result.returncode == 0:
            return
        self._fallback_to_log(label)

    def _notify_linux(self, label: str) -> None:
        try:
            subprocess.run(
                ["dunstify", "--action=snooze,Snooze", "--action=dismiss,Dismiss", "Better Alarm", label],
                capture_output=True,
            )
            return
        except FileNotFoundError:
            pass
        result = subprocess.run(
            ["notify-send", "Better Alarm", label],
            capture_output=True,
        )
        if result.returncode == 0:
            return
        self._fallback_to_log(label)

    def _fallback_to_log(self, label: str) -> None:
        if self._log_path is None:
            return
        line = f"{datetime.now().isoformat()} - {label}\n"
        with open(self._log_path, "a", encoding="utf-8") as f:
            f.write(line)
