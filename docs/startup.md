# Manual Startup Setup

If the automatic `alarm startup-register` command fails, follow these platform-specific manual steps.

## Windows

Run the following command in an elevated PowerShell or Command Prompt:

```cmd
schtasks.exe /create /tn BetterAlarm /tr "python -m better_alarm daemon --data-dir <DATA_DIR>" /sc onlogon
```

Replace `<DATA_DIR>` with your Better Alarm data directory (usually `%APPDATA%\better-alarm`).

## macOS

1. Create the LaunchAgent plist file at `~/Library/LaunchAgents/com.better-alarm.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.better-alarm</string>
    <key>ProgramArguments</key>
    <array>
        <string>python</string>
        <string>-m</string>
        <string>better_alarm</string>
        <string>daemon</string>
        <string>--data-dir</string>
        <string>/Users/<USER>/Library/Application Support/better-alarm</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
</dict>
</plist>
```

2. Load the service:

```bash
launchctl load -w ~/Library/LaunchAgents/com.better-alarm.plist
```

## Linux

1. Create the systemd user service file at `~/.config/systemd/user/better-alarm.service`:

```ini
[Unit]
Description=Better Alarm Daemon

[Service]
ExecStart=python -m better_alarm daemon --data-dir /home/<USER>/.config/better-alarm
Restart=on-failure

[Install]
WantedBy=default.target
```

2. Enable and start the service:

```bash
systemctl --user enable --now better-alarm.service
```

## Unregister

To remove the startup registration manually:

- **Windows**: `schtasks.exe /delete /tn BetterAlarm /f`
- **macOS**: `launchctl unload -w ~/Library/LaunchAgents/com.better-alarm.plist` then delete the plist file.
- **Linux**: `systemctl --user disable better-alarm.service` then delete the service file.
