from unittest.mock import patch, MagicMock

import pytest
from better_alarm.notifications import NotificationService


def _make_subprocess_mock(success: bool = True):
    """Return a mock subprocess.run that returns the given success code."""
    mock_result = MagicMock()
    mock_result.returncode = 0 if success else 1
    mock_run = MagicMock(return_value=mock_result)
    return mock_run


def test_windows_burnttoast_notification():
    """On Windows, uses PowerShell BurntToast if available."""
    service = NotificationService()
    mock_run = _make_subprocess_mock(success=True)

    with patch("better_alarm.notifications.subprocess.run", mock_run), patch("better_alarm.notifications.os.name", "nt"):
        service.notify("Wake up")

    calls = mock_run.call_args_list
    assert len(calls) == 1
    args, kwargs = calls[0]
    assert args[0][0] == "powershell"
    assert "New-BurntToastNotification" in args[0][2]
    assert "Wake up" in args[0][2]


def test_windows_fallback_to_msg_when_burnttoast_unavailable():
    """On Windows, falls back to msg * when BurntToast is not available."""
    service = NotificationService()
    mock_run = MagicMock()
    mock_run.side_effect = [
        MagicMock(returncode=1),  # BurntToast fails
        MagicMock(returncode=0),  # msg succeeds
    ]

    with patch("better_alarm.notifications.subprocess.run", mock_run), patch("better_alarm.notifications.os.name", "nt"):
        service.notify("Wake up")

    calls = mock_run.call_args_list
    assert len(calls) == 2
    assert calls[0][0][0][0] == "powershell"
    assert calls[1][0][0][0] == "msg"


def test_macos_osascript_notification():
    """On macOS, uses osascript display notification."""
    service = NotificationService()
    mock_run = _make_subprocess_mock(success=True)

    with patch("better_alarm.notifications.subprocess.run", mock_run), patch("better_alarm.notifications.os.name", "posix"), patch("better_alarm.notifications.sys.platform", "darwin"):
        service.notify("Wake up")

    calls = mock_run.call_args_list
    assert len(calls) == 1
    assert calls[0][0][0][0] == "osascript"
    assert "display notification" in calls[0][0][0][2]
    assert "Wake up" in calls[0][0][0][2]


def test_linux_notify_send_notification():
    """On Linux, uses notify-send."""
    service = NotificationService()
    mock_run = _make_subprocess_mock(success=True)

    with patch("better_alarm.notifications.subprocess.run", mock_run), patch("better_alarm.notifications.os.name", "posix"), patch("better_alarm.notifications.sys.platform", "linux"):
        service.notify("Wake up")

    calls = mock_run.call_args_list
    assert len(calls) == 1
    assert calls[0][0][0][0] == "notify-send"
    assert "Wake up" in calls[0][0][0]


def test_fallback_to_log_when_all_notification_tools_fail(tmp_path):
    """When every notification tool fails, a line is appended to the log file."""
    log_path = tmp_path / "notifications.log"
    service = NotificationService(log_path=log_path)
    mock_run = _make_subprocess_mock(success=False)

    with patch("better_alarm.notifications.subprocess.run", mock_run), patch("better_alarm.notifications.os.name", "nt"):
        service.notify("Wake up")

    assert log_path.exists()
    content = log_path.read_text()
    assert "Wake up" in content
