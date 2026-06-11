from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest
from better_alarm import cli
from better_alarm.startup import register_startup, is_startup_registered, unregister_startup


def test_register_startup_windows_success():
    """register_startup returns True when Windows Task Scheduler command succeeds."""
    mock_run = MagicMock(return_value=MagicMock(returncode=0))
    with patch("better_alarm.startup.subprocess.run", mock_run), \
         patch("better_alarm.startup.os.name", "nt"), \
         patch("better_alarm.startup.sys.platform", "win32"):
        result = register_startup(Path("C:/fake/data"))
    assert result is True


def test_register_startup_windows_failure(capsys):
    """register_startup returns False and prints manual fallback when Windows command fails."""
    mock_run = MagicMock(return_value=MagicMock(returncode=1))
    with patch("better_alarm.startup.subprocess.run", mock_run), \
         patch("better_alarm.startup.os.name", "nt"), \
         patch("better_alarm.startup.sys.platform", "win32"):
        result = register_startup(Path("C:/fake/data"))
    assert result is False
    captured = capsys.readouterr()
    assert "manual" in captured.out.lower() or "schtasks" in captured.out.lower()


def test_is_startup_registered_windows_true():
    """is_startup_registered returns True when Windows Task Scheduler task exists."""
    mock_run = MagicMock(return_value=MagicMock(returncode=0))
    with patch("better_alarm.startup.subprocess.run", mock_run), \
         patch("better_alarm.startup.os.name", "nt"):
        result = is_startup_registered()
    assert result is True


def test_unregister_startup_windows_success():
    """unregister_startup returns True when Windows Task Scheduler task is removed."""
    mock_run = MagicMock(return_value=MagicMock(returncode=0))
    with patch("better_alarm.startup.subprocess.run", mock_run), \
         patch("better_alarm.startup.os.name", "nt"):
        result = unregister_startup()
    assert result is True


def test_cli_startup_register_success(capsys):
    """alarm startup-register calls register_startup and reports success."""
    with patch("better_alarm.cli.platform_utils.get_data_dir", return_value=Path("C:/fake/data")), \
         patch("better_alarm.cli.startup.register_startup", return_value=True):
        cli.main(["startup-register"])
    captured = capsys.readouterr()
    assert "registered" in captured.out.lower()


def test_cli_startup_unregister_success(capsys):
    """alarm startup-unregister calls unregister_startup and reports success."""
    with patch("better_alarm.cli.platform_utils.get_data_dir", return_value=Path("C:/fake/data")), \
         patch("better_alarm.cli.startup.unregister_startup", return_value=True):
        cli.main(["startup-unregister"])
    captured = capsys.readouterr()
    assert "unregistered" in captured.out.lower()


def test_register_startup_macos_success():
    """register_startup returns True when macOS launchctl registration succeeds."""
    mock_run = MagicMock(return_value=MagicMock(returncode=0))
    with patch("better_alarm.startup.subprocess.run", mock_run), \
         patch("better_alarm.startup.os.name", "posix"), \
         patch("better_alarm.startup.sys.platform", "darwin"), \
         patch("better_alarm.startup.os.path.expanduser", return_value="/Users/fake"):
        result = register_startup(Path("/fake/data"))
    assert result is True


def test_register_startup_macos_failure(capsys):
    """register_startup returns False and prints manual fallback when macOS command fails."""
    mock_run = MagicMock(return_value=MagicMock(returncode=1))
    with patch("better_alarm.startup.subprocess.run", mock_run), \
         patch("better_alarm.startup.os.name", "posix"), \
         patch("better_alarm.startup.sys.platform", "darwin"), \
         patch("better_alarm.startup.os.path.expanduser", return_value="/Users/fake"):
        result = register_startup(Path("/fake/data"))
    assert result is False
    captured = capsys.readouterr()
    assert "manual" in captured.out.lower()


def test_register_startup_linux_success():
    """register_startup returns True when Linux systemd registration succeeds."""
    mock_run = MagicMock(return_value=MagicMock(returncode=0))
    with patch("better_alarm.startup.subprocess.run", mock_run), \
         patch("better_alarm.startup.os.name", "posix"), \
         patch("better_alarm.startup.sys.platform", "linux"), \
         patch("better_alarm.startup.os.path.expanduser", return_value="/home/fake"):
        result = register_startup(Path("/fake/data"))
    assert result is True


def test_register_startup_linux_failure(capsys):
    """register_startup returns False and prints manual fallback when Linux command fails."""
    mock_run = MagicMock(return_value=MagicMock(returncode=1))
    with patch("better_alarm.startup.subprocess.run", mock_run), \
         patch("better_alarm.startup.os.name", "posix"), \
         patch("better_alarm.startup.sys.platform", "linux"), \
         patch("better_alarm.startup.os.path.expanduser", return_value="/home/fake"):
        result = register_startup(Path("/fake/data"))
    assert result is False
    captured = capsys.readouterr()
    assert "manual" in captured.out.lower()


def test_is_startup_registered_macos_true():
    """is_startup_registered returns True when macOS launchctl plist exists and is loaded."""
    mock_run = MagicMock(return_value=MagicMock(returncode=0))
    with patch("better_alarm.startup.subprocess.run", mock_run), \
         patch("better_alarm.startup.os.name", "posix"), \
         patch("better_alarm.startup.sys.platform", "darwin"), \
         patch("better_alarm.startup.os.path.exists", return_value=True):
        result = is_startup_registered()
    assert result is True


def test_unregister_startup_macos_success():
    """unregister_startup returns True when macOS launchctl task is unloaded."""
    mock_run = MagicMock(return_value=MagicMock(returncode=0))
    with patch("better_alarm.startup.subprocess.run", mock_run), \
         patch("better_alarm.startup.os.name", "posix"), \
         patch("better_alarm.startup.sys.platform", "darwin"), \
         patch("better_alarm.startup.os.path.expanduser", return_value="/Users/fake"):
        result = unregister_startup()
    assert result is True


def test_is_startup_registered_linux_true():
    """is_startup_registered returns True when Linux systemd service is enabled."""
    mock_run = MagicMock(return_value=MagicMock(returncode=0))
    with patch("better_alarm.startup.subprocess.run", mock_run), \
         patch("better_alarm.startup.os.name", "posix"), \
         patch("better_alarm.startup.sys.platform", "linux"):
        result = is_startup_registered()
    assert result is True


def test_unregister_startup_linux_success():
    """unregister_startup returns True when Linux systemd service is disabled."""
    mock_run = MagicMock(return_value=MagicMock(returncode=0))
    with patch("better_alarm.startup.subprocess.run", mock_run), \
         patch("better_alarm.startup.os.name", "posix"), \
         patch("better_alarm.startup.sys.platform", "linux"), \
         patch("better_alarm.startup.os.path.expanduser", return_value="/home/fake"):
        result = unregister_startup()
    assert result is True
