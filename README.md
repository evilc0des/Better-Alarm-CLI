# Better Alarm CLI

A cross-platform CLI alarm clock with a background daemon, TCP-based IPC, and persistent storage.

## Features

- **Background daemon** — Handles alarm scheduling and triggering. Auto-starts on first use.
- **TCP IPC** — Line-delimited JSON over a local socket for CLI-to-daemon communication.
- **Lazy respawn** — If the daemon crashes, the next CLI command detects the stale PID and silently restarts it.
- **Cross-platform data directory** — Uses `%APPDATA%` on Windows, `~/Library/Application Support` on macOS, and `~/.config` on Linux.
- **TDD-built** — All behaviors are covered by integration tests that exercise real code paths.

## Architecture

```
┌─────────────┐      TCP JSON      ┌─────────────┐
│   CLI       │  ─────────────────► │   Daemon    │
│  (client)   │  ◄───────────────── │  (server)   │
└─────────────┘                    └─────────────┘
                                        │
                                        ▼
                                   ┌─────────────┐
                                   │  alarms.json│
                                   │ daemon.json │
                                   └─────────────┘
```

- **CLI** (`better_alarm/cli.py`) — Parses arguments, sends commands to the daemon, and prints results.
- **Daemon** (`better_alarm/daemon.py`) — TCP server that listens for commands and manages the alarm store.
- **Networking** (`better_alarm/networking.py`) — Line-delimited JSON protocol over TCP.
- **Platform utils** (`better_alarm/platform_utils.py`) — OS-specific data directory and process detection.

## Installation

Requires Python 3.10 or later.

### 1. Create and activate a virtual environment

```bash
# Windows (PowerShell)
python -m venv .venv
.venv\Scripts\Activate.ps1

# Windows (CMD)
python -m venv .venv
.venv\Scripts\activate.bat

# macOS / Linux
python -m venv .venv
source .venv/bin/activate
```

### 2. Install the package

```bash
pip install -e . pytest
```

This creates an `alarm` entrypoint.

## Testing

Run the test suite with pytest:

```bash
pytest tests/ -v
```

The tests are integration-style: they spawn real subprocesses, create temporary data directories, and verify end-to-end behavior through public CLI interfaces.

```
$ pytest tests/ -v

=========================== test session starts ===========================
tests/test_cli.py::test_start_launches_daemon_and_writes_daemon_json PASSED
tests/test_cli.py::test_list_returns_empty_alarms PASSED
tests/test_cli.py::test_stop_gracefully_shuts_down_daemon PASSED
tests/test_cli.py::test_stale_pid_detected_and_respawned PASSED

=========================== 4 passed in 6.5s ============================
```

## Usage

```bash
# Show help
alarm --help
```

### Daemon management

The daemon handles alarm scheduling and triggering. It auto-starts on first use, but you can also control it manually:

```bash
# Start the daemon
alarm start

# Stop the daemon
alarm stop
```

### Alarms

```bash
# List all alarms
alarm list

# Create a one-time alarm
alarm create --at "2026-06-12 7:00 AM" --label "Morning Workout"

# Create a recurring alarm
alarm create --at "7:00 AM" --label "Morning Workout" --recurring "weekdays"

# Delete an alarm
alarm delete <alarm-id>

# Snooze an active alarm (default 10 minutes)
alarm snooze <alarm-id>

# Snooze for a custom duration (in minutes)
alarm snooze <alarm-id> --duration 30

# Dismiss an active alarm
alarm dismiss <alarm-id>
```

### Startup registration

Register the daemon to start automatically on system boot:

```bash
# Register for startup
alarm startup-register

# Unregister from startup
alarm startup-unregister
```

### Setting a custom data directory

Set the `BETTER_ALARM_DATA_DIR` environment variable to override the default location:

```bash
# Windows (PowerShell)
$env:BETTER_ALARM_DATA_DIR = "C:\Temp\alarm-data"
alarm list

# Windows (CMD)
set BETTER_ALARM_DATA_DIR=C:\Temp\alarm-data
alarm list

# macOS / Linux
export BETTER_ALARM_DATA_DIR=/tmp/alarm-data
alarm list
```

## Project Structure

```
├── better_alarm/          # Main package
│   ├── __init__.py
│   ├── __main__.py        # Entry point for python -m better_alarm
│   ├── cli.py             # CLI argument parsing & IPC client
│   ├── daemon.py          # Background daemon server
│   ├── networking.py      # TCP line-delimited JSON protocol
│   └── platform_utils.py  # OS data directory & process detection
├── tests/
│   └── test_cli.py        # Integration tests (subprocess + real IPC)
├── pyproject.toml         # Package & pytest configuration
├── REQUIREMENTS.md        # Functional & non-functional requirements
├── DESIGN.md              # Architecture & design decisions
└── README.md              # This file
```
