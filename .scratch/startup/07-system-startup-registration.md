---
title: System startup registration
triage: ready-for-human
---

## Parent

`.scratch/daemon-ipc/01-daemon-lifecycle-ipc-empty-list.md`

## What to build

Platform-specific helpers in `startup.py` to register a startup service: Windows Task Scheduler, macOS `launchctl`, Linux `systemd --user`. Documented as a manual one-time setup if the automatic helper fails. This slice needs a human design review because it touches system-level configuration and the exact helper UX may need discussion.

## Acceptance criteria

- [ ] A helper exists for each platform to register the daemon for auto-start.
- [ ] If the automatic helper fails, manual setup steps are documented.
- [ ] The code is reviewed and approved before merge.

## Blocked by

`.scratch/daemon-ipc/01-daemon-lifecycle-ipc-empty-list.md`
