---
title: Daemon lifecycle, IPC, and empty alarm list
triage: ready-for-agent
---

## What to build

A background daemon process that auto-starts on first CLI use, exposes a TCP socket with line-delimited JSON, writes `daemon.json` for port discovery, and handles stale-PID lazy respawn. CLI commands `alarm start`, `alarm stop`, and `alarm list` (empty) work end-to-end. Cross-platform data directory resolution.

## Acceptance criteria

- [ ] `alarm start` launches the daemon and writes `daemon.json` with `pid` and `port`.
- [ ] `alarm list` connects to the daemon and returns an empty alarm list.
- [ ] `alarm stop` gracefully shuts down the daemon.
- [ ] If the daemon exits unexpectedly, the next CLI command detects the stale PID and silently restarts it.
- [ ] Tests cover networking, IPC protocol, and empty-list flow.

## Blocked by

None — can start immediately.
