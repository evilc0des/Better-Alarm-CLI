---
title: Snooze and dismiss commands
triage: ready-for-agent
---

## Parent

`.scratch/triggering/03-triggering-engine-audio.md`

## What to build

CLI commands `alarm snooze [<id>] [--duration <min>]` and `alarm dismiss [<id>]`. If no ID is provided, acts on ALL currently `triggering` alarms (requires ID if none are triggering). Snooze stores `snooze_until` on the alarm, stops audio, and the scheduling loop re-transitions to `triggering` at that time. Dismiss stops audio and transitions to `dismissed`.

## Acceptance criteria

- [ ] `alarm snooze` snoozes all triggering alarms with a default 10-minute duration.
- [ ] `alarm snooze --duration 5` snoozes for 5 minutes.
- [ ] `alarm dismiss` dismisses all triggering alarms.
- [ ] `alarm snooze <id>` and `alarm dismiss <id>` target a specific alarm.
- [ ] If no triggering alarms exist and no ID is provided, the CLI returns an error requesting an ID.
- [ ] Audio stops immediately when all triggering alarms are snoozed or dismissed.
- [ ] Tests verify snooze/dismiss state transitions and audio lifecycle.

## Blocked by

`.scratch/triggering/03-triggering-engine-audio.md`
