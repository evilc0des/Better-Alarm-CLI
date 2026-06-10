# Better Alarm CLI — Architecture & Design Decisions

This document captures the design decisions derived from grilling the `REQUIREMENTS.md`.  
Everything below is **agreed-upon** and is the source of truth for implementation.

## 1. Core Architecture

| Decision | Choice |
|---|---|
| **Runtime model** | A **background daemon** process handles all alarm scheduling, persistence, and triggering. |
| **Daemon lifecycle** | Auto-starts on first CLI use. `alarm start` and `alarm stop` exist for manual control. |
| **Crash handling** | **Lazy respawn**: if the daemon exits, the next CLI command detects the stale PID file and silently restarts it. No persistent supervisor process. |
| **System startup** | The CLI includes platform-specific helpers to register a startup service (e.g., Task Scheduler on Windows, `launchctl` on macOS, `systemd --user` on Linux). Documented as a manual one-time setup if the automatic helper fails. |

## 2. Inter-Process Communication (IPC)

| Decision | Choice |
|---|---|
| **Mechanism** | **Line-delimited JSON over a TCP socket** on a dynamically assigned free port. |
| **Port discovery** | The daemon writes a `daemon.json` metadata file containing `pid` and `port`. The CLI reads this to connect. Stale files are detected by checking if the PID is alive. |
| **Protocol** | Client opens TCP, sends a single newline-terminated JSON object, reads a single newline-terminated JSON response, then closes. |

## 3. Persistence

| Decision | Choice |
|---|---|
| **Storage format** | **JSON file on disk** (`alarms.json`). |
| **Write strategy** | Atomic rename (`write to temp → fsync → os.replace`). |
| **Directory** | Idiomatic per-OS config/data directories: <br>• **Windows**: `%APPDATA%\better-alarm\` <br>• **macOS**: `~/Library/Application Support/better-alarm/` <br>• **Linux**: `~/.config/better-alarm/` |

## 4. Alarm Data Model

**JSON Schema:**
```json
{
  "alarms": [
    {
      "id": 1,
      "type": "one-time" | "recurring",
      "label": "string (optional)",
      "status": "active" | "triggering" | "snoozed" | "dismissed",
      "datetime": "YYYY-MM-DDTHH:MM:SS",       // one-time only
      "time": "HH:MM",                        // recurring only
      "days": ["mon", "wed", "fri"],         // recurring only
      "snooze_until": "YYYY-MM-DDTHH:MM:SS"   // null when not snoozed
    }
  ],
  "next_id": 2
}
```

### 4.1 Status Lifecycle

| Status | Meaning |
|---|---|
| `active` | Alarm is armed and will fire at its scheduled time. |
| `triggering` | Alarm is currently firing (sound playing). Can be snoozed or dismissed. |
| `snoozed` | Alarm has been snoozed; will re-enter `triggering` at `snooze_until`. |
| `dismissed` | Alarm has been dismissed. One-time alarms stay here permanently. Recurring alarms will return to `active` for their next occurrence. |

### 4.2 Recurring Patterns

Supported `days` keywords: `mon`, `tue`, `wed`, `thu`, `fri`, `sat`, `sun`.  
CLI flags `--recurring weekdays` and `--recurring weekends` expand internally to lists.

### 4.3 Snooze Behavior

* A `snooze_until` field is stored on the alarm itself.
* When the snooze time is reached, the alarm transitions back to `triggering`.
* For recurring alarms, snooze is a **temporary offset only**; the underlying day/time pattern is unchanged. After the snooze fires or dismisses, the alarm returns to `active` for its next real scheduled time.

## 5. CLI Input

### 5.1 Time Formats

*   **One-time**: `YYYY-MM-DD HH:MM` (24h) OR `YYYY-MM-DD H:MM AM/PM` (12h). Examples: `2026-06-11 07:00`, `2026-06-11 7:00 AM`.
*   **Recurring**: `HH:MM` (24h) OR `H:MM AM/PM` (12h). Examples: `07:00`, `7:00 AM`.

### 5.2 Commands

| Command | Args | Behavior |
|---|---|---|
| `alarm create` | `--at <time>` `--label <text>` | Create a one-time alarm. |
| `alarm create` | `--recurring <pattern>` `--at <time>` `--label <text>` | Create a recurring alarm. |
| `alarm list` | None | Show all alarms with ID, status, type, time, and label. |
| `alarm snooze` | `[<id>]` `[--duration <min>]` | Snooze alarm(s). Default duration: 10 minutes. If no ID provided, snoozes **ALL** `triggering` alarms. Requires ID if none are triggering. |
| `alarm dismiss` | `[<id>]` | Dismiss alarm(s). If no ID provided, dismisses **ALL** `triggering` alarms. Requires ID if none are triggering. |
| `alarm delete` | `<id>` | Permanently removes the alarm. |
| `alarm start` | None | Manually ensure the daemon is running. |
| `alarm stop` | None | Gracefully shut down the daemon. |

## 6. Triggering & Notifications

### 6.1 Auto-Dismiss Timeout

* After an alarm enters `triggering`, a 10-minute timer starts.
* If no user action (snooze/dismiss) occurs within 10 minutes:
  * **One-time alarms** → `dismissed`.
  * **Recurring alarms** → `active` (next occurrence scheduled normally).

### 6.2 Audio

* **Continuous sound loop** while an alarm is in `triggering` state.
* Sound stops immediately when all triggering alarms are snoozed or dismissed.
* **Cross-platform implementation** (stdlib only):
  * **Windows**: `winsound.Beep()` in a loop inside a daemon thread.
  * **macOS**: `subprocess.Popen(['osascript', '-e', 'beep'])` in a loop.
  * **Linux**: `subprocess.Popen(['paplay', ...])` or fallback to `print('\a')`.

### 6.3 Native Notifications

* On trigger, the daemon attempts a native desktop notification:
  * **Windows**: PowerShell `New-BurntToastNotification` or `msg *`
  * **macOS**: `osascript -e 'display notification ...'`
  * **Linux**: `notify-send`
* If the native binary is unavailable, falls back to appending a line to `notifications.log`.

## 7. Scheduling Engine

### 7.1 Main Loop

The daemon computes the **next due alarm**, then sleeps exactly until that moment using `threading.Event.wait(timeout=...)`.
* When a socket command mutates alarms, it calls `event.set()`, waking the loop to recompute.
* When the loop wakes naturally, it fires any alarms whose scheduled time is `≤ now`.

### 7.2 Missed Alarms (Sleep/Hibernation)

If the machine sleeps through a scheduled alarm time, the alarm is **silently skipped**. The daemon recalculates the *next future* alarm and sleeps until then.

## 8. Testing Strategy (TDD)

### 8.1 Clock Abstraction

All time-dependent logic uses an injectable `Clock` protocol:
```python
class Clock:
    def now(self) -> datetime: ...
    def sleep(self, seconds: float) -> bool: ...  # returns True if interrupted
```
* **Production**: `RealClock` using `datetime.now()` and `threading.Event.wait()`.
* **Tests**: `FakeClock` where `advance(minutes=...)` moves time forward deterministically.

### 8.2 Module Structure

```
better_alarm/
├── __init__.py
├── __main__.py           # Entry point for `python -m better_alarm`
├── cli.py                # CLI argument parsing & client socket code
├── daemon.py             # Main daemon loop, alarm evaluation, trigger logic
├── models.py             # Alarm dataclasses, status enum, validation
├── store.py              # JSON read/write, atomic updates
├── networking.py          # TCP server/client, line-delimited JSON protocol
├── audio.py             # Cross-platform sound loop, start/stop sound threads
├── notifications.py       # Cross-platform native notification fallback logic
├── platform_utils.py     # OS detection, data directory paths
├── clock.py              # Clock protocol, RealClock, FakeClock
└── startup.py            # OS-specific startup registration helpers

pyproject.toml            # For `pip install -e .`
tests/
├── test_models.py
├── test_store.py
├── test_daemon.py         # Heavy use of FakeClock
├── test_cli.py            # Uses a temp directory for store/daemon metadata
└── test_networking.py
```

## 9. Unresolved / Out of Scope

* No timezone support (naive local time only).
* No alarm history/log database beyond `notifications.log`.
* No complex recurrence (monthly, yearly, "every other week"); only weekly day-sets.
* No GUI or web interface.

---
*Last updated: 2026-06-10*
