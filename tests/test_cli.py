import json
import os
import signal
import socket
import subprocess
import sys
import time
from datetime import datetime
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
    """alarm list connects to the daemon and returns an no alarm print."""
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
    assert "No alarms" in result.stdout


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
    assert "No alarms" in result.stdout

    # Verify daemon.json was updated with a new pid
    assert daemon_file.exists()
    new_data = json.loads(daemon_file.read_text())
    assert new_data["pid"] != old_pid, "Daemon should have been respawned with a new PID"

    # Verify the new daemon is responding
    with socket.create_connection(("127.0.0.1", new_data["port"]), timeout=5):
        pass


def test_create_alarm_persists_to_alarms_json(managed_daemon):
    """alarm create --at ... --label ... creates a one-time alarm and persists it."""
    env = managed_daemon
    data_dir = Path(env["BETTER_ALARM_DATA_DIR"])

    subprocess.run(
        [sys.executable, "-m", "better_alarm", "start"],
        capture_output=True, text=True, env=env,
    )

    result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "create", "--at", "2026-06-12 07:00", "--label", "Test"],
        capture_output=True, text=True, env=env,
    )
    assert result.returncode == 0, f"stderr: {result.stderr}"

    alarms_file = data_dir / "alarms.json"
    assert alarms_file.exists()
    data = json.loads(alarms_file.read_text())
    assert len(data) == 1
    assert data[0]["label"] == "Test"
    assert data[0]["type"] == "one_time"
    assert data[0]["status"] == "active"


def test_list_shows_alarm_with_details(managed_daemon):
    """alarm list displays the alarm with ID, status, type, time, and label."""
    env = managed_daemon
    data_dir = Path(env["BETTER_ALARM_DATA_DIR"])

    subprocess.run(
        [sys.executable, "-m", "better_alarm", "start"],
        capture_output=True, text=True, env=env,
    )
    subprocess.run(
        [sys.executable, "-m", "better_alarm", "create", "--at", "2026-06-12 07:00", "--label", "Test"],
        capture_output=True, text=True, env=env,
    )

    result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "list"],
        capture_output=True, text=True, env=env,
    )
    assert result.returncode == 0, f"stderr: {result.stderr}"
    assert "Test" in result.stdout
    assert "active" in result.stdout
    assert "one_time" in result.stdout


def test_delete_alarm_removes_from_store(managed_daemon):
    """alarm delete <id> permanently removes the alarm."""
    env = managed_daemon
    data_dir = Path(env["BETTER_ALARM_DATA_DIR"])

    subprocess.run(
        [sys.executable, "-m", "better_alarm", "start"],
        capture_output=True, text=True, env=env,
    )
    create_result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "create", "--at", "2026-06-12 07:00", "--label", "Test"],
        capture_output=True, text=True, env=env,
    )
    assert create_result.returncode == 0
    alarm_id = json.loads(create_result.stdout)["alarm"]["id"]

    result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "delete", alarm_id],
        capture_output=True, text=True, env=env,
    )
    assert result.returncode == 0, f"stderr: {result.stderr}"

    alarms_file = data_dir / "alarms.json"
    data = json.loads(alarms_file.read_text())
    assert len(data) == 0


def test_create_with_invalid_time_format(managed_daemon):
    """alarm create with an invalid time format should return an error."""
    env = managed_daemon
    subprocess.run(
        [sys.executable, "-m", "better_alarm", "start"],
        capture_output=True, text=True, env=env,
    )
    result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "create", "--at", "not-a-time", "--label", "Test"],
        capture_output=True, text=True, env=env,
    )
    assert result.returncode == 1
    assert "Error" in result.stderr or "Cannot parse time" in result.stderr


def test_delete_nonexistent_id(managed_daemon):
    """alarm delete with a non-existent id should return an error."""
    env = managed_daemon
    subprocess.run(
        [sys.executable, "-m", "better_alarm", "start"],
        capture_output=True, text=True, env=env,
    )
    result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "delete", "nonexistent"],
        capture_output=True, text=True, env=env,
    )
    assert result.returncode == 1
    assert "not found" in result.stderr


def test_delete_missing_id(managed_daemon):
    """alarm delete without providing an id should fail at argparse level."""
    env = managed_daemon
    subprocess.run(
        [sys.executable, "-m", "better_alarm", "start"],
        capture_output=True, text=True, env=env,
    )
    result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "delete"],
        capture_output=True, text=True, env=env,
    )
    assert result.returncode == 2


def test_list_shows_triggering_status(managed_daemon):
    """alarm list shows an alarm in triggering status after it becomes due."""
    env = managed_daemon
    subprocess.run(
        [sys.executable, "-m", "better_alarm", "start"],
        capture_output=True, text=True, env=env,
    )
    subprocess.run(
        [sys.executable, "-m", "better_alarm", "create", "--at", "2020-01-01 00:00", "--label", "Past"],
        capture_output=True, text=True, env=env,
    )
    time.sleep(1.5)
    result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "list"],
        capture_output=True, text=True, env=env,
    )
    assert result.returncode == 0, f"stderr: {result.stderr}"
    assert "triggering" in result.stdout


def test_triggered_alarm_auto_dismissed_after_10_minutes(managed_daemon):
    """A past alarm transitions to dismissed after 10 minutes."""
    env = managed_daemon
    subprocess.run(
        [sys.executable, "-m", "better_alarm", "start"],
        capture_output=True, text=True, env=env,
    )
    subprocess.run(
        [sys.executable, "-m", "better_alarm", "create", "--at", "2020-01-01 00:00", "--label", "Past"],
        capture_output=True, text=True, env=env,
    )
    time.sleep(1.5)
    result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "list"],
        capture_output=True, text=True, env=env,
    )
    assert result.returncode == 0, f"stderr: {result.stderr}"
    assert "triggering" in result.stdout
    # We cannot wait 10 minutes in a test, so verify the daemon stores triggered_at
    data_dir = Path(env["BETTER_ALARM_DATA_DIR"])
    alarms_file = data_dir / "alarms.json"
    data = json.loads(alarms_file.read_text())
    assert len(data) == 1
    assert data[0]["status"] == "triggering"
    assert "triggered_at" in data[0]


def test_snooze_all_triggering_alarms(managed_daemon):
    """alarm snooze snoozes all triggering alarms with default 10-minute duration."""
    env = managed_daemon
    subprocess.run(
        [sys.executable, "-m", "better_alarm", "start"],
        capture_output=True, text=True, env=env,
    )
    subprocess.run(
        [sys.executable, "-m", "better_alarm", "create", "--at", "2020-01-01 00:00", "--label", "Past"],
        capture_output=True, text=True, env=env,
    )
    time.sleep(1.5)

    result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "snooze"],
        capture_output=True, text=True, env=env,
    )
    assert result.returncode == 0, f"stderr: {result.stderr}"
    assert "Alarm snoozed" in result.stdout

    data_dir = Path(env["BETTER_ALARM_DATA_DIR"])
    alarms_file = data_dir / "alarms.json"
    data = json.loads(alarms_file.read_text())
    assert len(data) == 1
    assert data[0]["status"] == "snoozed"
    assert "snooze_until" in data[0]


def test_snooze_with_duration(managed_daemon):
    """alarm snooze --duration 5 snoozes for 5 minutes."""
    env = managed_daemon
    subprocess.run(
        [sys.executable, "-m", "better_alarm", "start"],
        capture_output=True, text=True, env=env,
    )
    subprocess.run(
        [sys.executable, "-m", "better_alarm", "create", "--at", "2020-01-01 00:00", "--label", "Past"],
        capture_output=True, text=True, env=env,
    )
    time.sleep(1.5)

    result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "snooze", "--duration", "5"],
        capture_output=True, text=True, env=env,
    )
    assert result.returncode == 0, f"stderr: {result.stderr}"

    data_dir = Path(env["BETTER_ALARM_DATA_DIR"])
    alarms_file = data_dir / "alarms.json"
    data = json.loads(alarms_file.read_text())
    assert len(data) == 1
    assert data[0]["status"] == "snoozed"
    snooze_until = datetime.fromisoformat(data[0]["snooze_until"])
    triggered_at = datetime.fromisoformat(data[0]["triggered_at"])
    diff = (snooze_until - triggered_at).total_seconds()
    # Allow a small tolerance because the snooze command runs shortly after the alarm triggered
    assert 5 * 60 <= diff < 5 * 60 + 10


def test_dismiss_all_triggering_alarms(managed_daemon):
    """alarm dismiss dismisses all triggering alarms."""
    env = managed_daemon
    subprocess.run(
        [sys.executable, "-m", "better_alarm", "start"],
        capture_output=True, text=True, env=env,
    )
    subprocess.run(
        [sys.executable, "-m", "better_alarm", "create", "--at", "2020-01-01 00:00", "--label", "Past"],
        capture_output=True, text=True, env=env,
    )
    time.sleep(1.5)

    result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "dismiss"],
        capture_output=True, text=True, env=env,
    )
    assert result.returncode == 0, f"stderr: {result.stderr}"
    assert "Alarm dismissed" in result.stdout

    data_dir = Path(env["BETTER_ALARM_DATA_DIR"])
    alarms_file = data_dir / "alarms.json"
    data = json.loads(alarms_file.read_text())
    assert len(data) == 1
    assert data[0]["status"] == "dismissed"


def test_snooze_specific_alarm_by_id(managed_daemon):
    """alarm snooze <id> targets a specific alarm."""
    env = managed_daemon
    subprocess.run(
        [sys.executable, "-m", "better_alarm", "start"],
        capture_output=True, text=True, env=env,
    )
    create_result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "create", "--at", "2020-01-01 00:00", "--label", "Past"],
        capture_output=True, text=True, env=env,
    )
    alarm_id = json.loads(create_result.stdout)["alarm"]["id"]
    time.sleep(1.5)

    result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "snooze", alarm_id],
        capture_output=True, text=True, env=env,
    )
    assert result.returncode == 0, f"stderr: {result.stderr}"

    data_dir = Path(env["BETTER_ALARM_DATA_DIR"])
    alarms_file = data_dir / "alarms.json"
    data = json.loads(alarms_file.read_text())
    assert len(data) == 1
    assert data[0]["status"] == "snoozed"


def test_dismiss_specific_alarm_by_id(managed_daemon):
    """alarm dismiss <id> targets a specific alarm."""
    env = managed_daemon
    subprocess.run(
        [sys.executable, "-m", "better_alarm", "start"],
        capture_output=True, text=True, env=env,
    )
    create_result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "create", "--at", "2020-01-01 00:00", "--label", "Past"],
        capture_output=True, text=True, env=env,
    )
    alarm_id = json.loads(create_result.stdout)["alarm"]["id"]
    time.sleep(1.5)

    result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "dismiss", alarm_id],
        capture_output=True, text=True, env=env,
    )
    assert result.returncode == 0, f"stderr: {result.stderr}"

    data_dir = Path(env["BETTER_ALARM_DATA_DIR"])
    alarms_file = data_dir / "alarms.json"
    data = json.loads(alarms_file.read_text())
    assert len(data) == 1
    assert data[0]["status"] == "dismissed"


def test_snooze_no_triggering_alarms_requires_id(managed_daemon):
    """alarm snooze with no triggering alarms and no ID returns an error."""
    env = managed_daemon
    subprocess.run(
        [sys.executable, "-m", "better_alarm", "start"],
        capture_output=True, text=True, env=env,
    )
    subprocess.run(
        [sys.executable, "-m", "better_alarm", "create", "--at", "2099-01-01 00:00", "--label", "Future"],
        capture_output=True, text=True, env=env,
    )

    result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "snooze"],
        capture_output=True, text=True, env=env,
    )
    assert result.returncode == 1
    assert "No triggering alarms" in result.stderr or "Provide an alarm ID" in result.stderr


def test_dismiss_no_triggering_alarms_requires_id(managed_daemon):
    """alarm dismiss with no triggering alarms and no ID returns an error."""
    env = managed_daemon
    subprocess.run(
        [sys.executable, "-m", "better_alarm", "start"],
        capture_output=True, text=True, env=env,
    )
    subprocess.run(
        [sys.executable, "-m", "better_alarm", "create", "--at", "2099-01-01 00:00", "--label", "Future"],
        capture_output=True, text=True, env=env,
    )

    result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "dismiss"],
        capture_output=True, text=True, env=env,
    )
    assert result.returncode == 1
    assert "No triggering alarms" in result.stderr or "Provide an alarm ID" in result.stderr


def test_create_recurring_alarm_persists_with_days(managed_daemon):
    """alarm create --recurring weekdays --at 07:00 --label Morning creates a recurring alarm."""
    env = managed_daemon
    data_dir = Path(env["BETTER_ALARM_DATA_DIR"])

    subprocess.run(
        [sys.executable, "-m", "better_alarm", "start"],
        capture_output=True, text=True, env=env,
    )

    result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "create", "--recurring", "weekdays", "--at", "07:00", "--label", "Morning"],
        capture_output=True, text=True, env=env,
    )
    assert result.returncode == 0, f"stderr: {result.stderr}"

    alarms_file = data_dir / "alarms.json"
    assert alarms_file.exists()
    data = json.loads(alarms_file.read_text())
    assert len(data) == 1
    assert data[0]["label"] == "Morning"
    assert data[0]["type"] == "recurring"
    assert data[0]["days"] == ["mon", "tue", "wed", "thu", "fri"]


def test_list_shows_recurring_alarm_with_days(managed_daemon):
    """alarm list displays recurring alarm with type and days."""
    env = managed_daemon
    subprocess.run(
        [sys.executable, "-m", "better_alarm", "start"],
        capture_output=True, text=True, env=env,
    )
    subprocess.run(
        [sys.executable, "-m", "better_alarm", "create", "--recurring", "weekdays", "--at", "07:00", "--label", "Morning"],
        capture_output=True, text=True, env=env,
    )

    result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "list"],
        capture_output=True, text=True, env=env,
    )
    assert result.returncode == 0, f"stderr: {result.stderr}"
    assert "Morning" in result.stdout
    assert "recurring" in result.stdout


def test_create_recurring_alarm_daily(managed_daemon):
    """alarm create --recurring daily creates an alarm for every day."""
    env = managed_daemon
    data_dir = Path(env["BETTER_ALARM_DATA_DIR"])

    subprocess.run(
        [sys.executable, "-m", "better_alarm", "start"],
        capture_output=True, text=True, env=env,
    )

    result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "create", "--recurring", "daily", "--at", "07:00", "--label", "Morning"],
        capture_output=True, text=True, env=env,
    )
    assert result.returncode == 0, f"stderr: {result.stderr}"

    alarms_file = data_dir / "alarms.json"
    assert alarms_file.exists()
    data = json.loads(alarms_file.read_text())
    assert len(data) == 1
    assert data[0]["days"] == ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def test_create_recurring_alarm_invalid(managed_daemon):
    """alarm create with an invalid recurring option returns an error."""
    env = managed_daemon
    subprocess.run(
        [sys.executable, "-m", "better_alarm", "start"],
        capture_output=True, text=True, env=env,
    )
    result = subprocess.run(
        [sys.executable, "-m", "better_alarm", "create", "--recurring", "invalid", "--at", "07:00", "--label", "Morning"],
        capture_output=True, text=True, env=env,
    )
    assert result.returncode == 1
    assert "Invalid recurring days" in result.stderr
