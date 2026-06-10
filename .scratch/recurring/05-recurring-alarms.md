---
title: Recurring alarm creation and triggering
triage: ready-for-agent
---

## Parent

`.scratch/triggering/03-triggering-engine-audio.md`

## What to build

CLI `alarm create --recurring <pattern> --at <time>` where pattern supports `weekdays`, `weekends`, and custom day lists (`mon`, `tue`, etc.). Recurring alarms store `time` and `days` instead of `datetime`. The scheduling loop evaluates them against the current day. When dismissed, a recurring alarm returns to `active` for its next scheduled occurrence. Snooze is a temporary offset only; the underlying pattern is unchanged.

## Acceptance criteria

- [ ] `alarm create --recurring weekdays --at "07:00"` creates a recurring alarm.
- [ ] `alarm create --recurring weekends` expands to `sat` and `sun`.
- [ ] Daemon triggers the alarm only on matching days at the stored time.
- [ ] Dismissing a recurring alarm transitions it to `active` for the next scheduled occurrence.
- [ ] Snoozing a recurring alarm does not alter its underlying `days`/`time` pattern.
- [ ] Tests cover recurring pattern evaluation and day matching.

## Blocked by

`.scratch/triggering/03-triggering-engine-audio.md`
