---
title: Native desktop notifications
triage: ready-for-agent
---

## Parent

`.scratch/triggering/03-triggering-engine-audio.md`

## What to build

On trigger, the daemon attempts a native desktop notification. Platform implementations: Windows (PowerShell `New-BurntToastNotification` or `msg *`), macOS (`osascript display notification`), Linux (`notify-send`). If the native binary is unavailable, falls back to appending a line to `notifications.log`.

## Acceptance criteria

- [ ] A notification is attempted when an alarm transitions to `triggering`.
- [ ] If the platform-specific notification tool is missing, a line is appended to `notifications.log`.
- [ ] Tests mock subprocess calls and verify notification vs fallback logic.
- [ ] No GUI or web interface is built (out of scope per design).

## Blocked by

`.scratch/triggering/03-triggering-engine-audio.md`
