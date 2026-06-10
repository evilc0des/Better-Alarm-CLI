---
title: Triggering engine with audio feedback
triage: ready-for-agent
---

## Parent

`.scratch/alarms-crud/02-create-list-delete-one-time-alarms.md`

## What to build

The daemon's main scheduling loop computes the next due alarm and sleeps until it. On wake, it transitions due one-time alarms to `triggering` status and starts a cross-platform audio loop (Windows `winsound.Beep`, macOS `osascript beep`, Linux `paplay` or `print('\a')`). A 10-minute auto-dismiss timer fires if no user action occurs; one-time alarms become `dismissed`. Uses injectable `Clock` protocol (`RealClock` / `FakeClock`) for TDD.

## Acceptance criteria

- [ ] Daemon transitions a due one-time alarm to `triggering` automatically.
- [ ] `alarm list` shows the alarm in `triggering` status.
- [ ] Audio loop starts when the alarm is `triggering` and stops when all triggering alarms are gone.
- [ ] If no user action occurs within 10 minutes, a one-time alarm auto-transitions to `dismissed`.
- [ ] `FakeClock` tests deterministically advance time and verify state transitions.

## Blocked by

`.scratch/alarms-crud/02-create-list-delete-one-time-alarms.md`
