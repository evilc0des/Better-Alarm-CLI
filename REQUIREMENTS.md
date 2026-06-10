# Alarm Clock CLI - Requirements

## Product scope
Build a Python CLI alarm clock that lets someone create, list, snooze, dismiss, and delete alarms from the terminal, with sensible defaults and clear help text.

## Functional requirements
1. The user can create an one-time alarm by specifying a date and a time (e.g., "2023-10-15 7:00 AM") and an optional label (e.g., "Morning Workout").
2. The user can create a recurring alarm by specifying a time and a repeat pattern (e.g., "every weekday at 7:00 AM") and an optional label.
3. The user can list all alarms, showing their status, type, time and label. Status can be "active", "snoozed", or "dismissed".
4. The user can snooze an active alarm, which will temporarily disable it for a specified or a defaultduration (e.g., 10 minutes) before it becomes active again.
5. The user can dismiss an active alarm, which will disable it until the next scheduled time.
6. The user can delete an alarm, which will remove it from the system entirely.
7. The user can view help text that explains how to use the CLI and its commands.


## Non-functional requirements
1. The CLI should handle invalid input gracefully, providing error messages and guidance for correct usage.
2. The CLI should be designed to run on multiple platforms (e.g., Windows, macOS, Linux) without requiring platform-specific modifications.
3. The CLI should be implemented in Python and use standard libraries where possible to minimize dependencies.
4. The CLI should be designed with a modular architecture to facilitate future enhancements and maintenance.
5. The CLI should be developed using TDD to ensure reliability and correctness of functionality.
6. The CLI should have predictable behavior if the app is stopped and restarted, meaning that active alarms should persist across sessions and trigger at the correct times.