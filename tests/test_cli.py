import json
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest


@pytest.fixture
def managed_daemon(tmp_path):
    """Provides an env dict with a temp data dir and cleans up the daemon afterwards."""
    env = {**os.environ, "BETTER_ALARM_DATA_DIR": str(tmp_path)}
    yield env
    # Always attempt to stop the daemon after the test
    subprocess.run(
        [sys.executable, "-m", "better_alarm", "stop"],
        capture_output=True,
        env=env,
    )


def test_start_launches_daemon_and_writes_daemon_json(managed_daemon):
    """alarm start launches the daemon and writes daemon.json with pid and port."""
    env = managed_daemon
    data_dir = Path(env["BETTER_ALARM_DATA_DIR"])

    result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "start"],
        capture_output=True,
        text=True,
        env=env,
    )
    assert result.returncode == 0, f"stderr: {result.stderr}"

    daemon_file = data_dir / "daemon.json"
    assert daemon_file.exists(), "daemon.json should be created"

    data = json.loads(daemon_file.read_text())
    assert "pid" in data
    assert "port" in data
    assert isinstance(data["pid"], int)
    assert isinstance(data["port"], int)

    # Verify the daemon is actually listening on the reported port
    with socket.create_connection(("127.0.0.1", data["port"]), timeout=5) as sock:
        pass


def test_list_returns_empty_alarms(managed_daemon):
    """alarm list connects to the daemon and returns an empty alarm list."""
    env = managed_daemon
    data_dir = Path(env["BETTER_ALARM_DATA_DIR"])

    subprocess.run(
        [sys.executable, "-m", "better_alarm", "start"],
        capture_output=True,
        text=True,
        env=env,
    )

    result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "list"],
        capture_output=True,
        text=True,
        env=env,
    )
    assert result.returncode == 0, f"stderr: {result.stderr}"
    assert "[]" in result.stdout or "alarms" in result.stdout


def test_stop_gracefully_shuts_down_daemon(managed_daemon):
    """alarm stop gracefully shuts down the daemon."""
    env = managed_daemon
    data_dir = Path(env["BETTER_ALARM_DATA_DIR"])

    subprocess.run(
        [sys.executable, "-m", "better_alarm", "start"],
        capture_output=True,
        text=True,
        env=env,
    )

    daemon_file = data_dir / "daemon.json"
    assert daemon_file.exists()
    data = json.loads(daemon_file.read_text())
    port = data["port"]

    # Verify daemon is alive
    with socket.create_connection(("127.0.0.1", port), timeout=5):
        pass

    result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "stop"],
        capture_output=True,
        text=True,
        env=env,
    )
    assert result.returncode == 0, f"stderr: {result.stderr}"

    # daemon.json should be removed
    assert not daemon_file.exists(), "daemon.json should be removed after stop"

    # Daemon should no longer accept connections
    with pytest.raises((ConnectionRefusedError, OSError)):
        socket.create_connection(("127.0.0.1", port), timeout=2)


def test_stale_pid_detected_and_respawned(managed_daemon):
    """If the daemon exits unexpectedly, the next CLI command detects the stale PID and silently restarts it."""
    env = managed_daemon
    data_dir = Path(env["BETTER_ALARM_DATA_DIR"])

    subprocess.run(
        [sys.executable, "-m", "better_alarm", "start"],
        capture_output=True,
        text=True,
        env=env,
    )

    daemon_file = data_dir / "daemon.json"
    assert daemon_file.exists()
    data = json.loads(daemon_file.read_text())
    old_pid = data["pid"]

    # Kill the daemon process
    os.kill(old_pid, signal.SIGTERM)
    time.sleep(0.5)

    # The next CLI command should respawn the daemon
    result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "list"],
        capture_output=True,
        text=True,
        env=env,
    )
    assert result.returncode == 0, f"stderr: {result.stderr}"
    assert "[]" in result.stdout or "alarms" in result.stdout

    # Verify daemon.json was updated with a new pid
    assert daemon_file.exists()
    new_data = json.loads(daemon_file.read_text())
    assert new_data["pid"] != old_pid, "Daemon should have been respawned with a new PID"

    # Verify the new daemon is responding
    with socket.create_connection(("127.0.0.1", new_data["port"]), timeout=5):
        pass
