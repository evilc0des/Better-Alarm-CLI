---
title: Create, list, and delete one-time alarms
triage: ready-for-agent
---

## Parent

`.scratch/daemon-ipc/01-daemon-lifecycle-ipc-empty-list.md`

## What to build

Alarm data model (dataclasses, status enum, validation), JSON file persistence with atomic rename writes, and CLI commands `alarm create --at <time> --label <text>` and `alarm delete <id>`. `alarm list` now shows real alarm rows with ID, status, type, time, and label. Supports both 24h and 12h time formats.

## Acceptance criteria

- [x] `alarm create --at "2026-06-12 07:00" --label "Test"` creates a one-time alarm and persists it to `alarms.json`.
- [x] `alarm list` displays the alarm with ID, status (`active`), type, time, and label.
- [x] `alarm delete <id>` permanently removes the alarm from the store.
- [x] Atomic write strategy is used (temp → fsync → replace).
- [x] Tests cover model validation, store read/write, and create/delete flow.

## Blocked by

`.scratch/daemon-ipc/01-daemon-lifecycle-ipc-empty-list.md`
