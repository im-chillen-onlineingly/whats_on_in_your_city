#!/bin/bash
# Install (or remove) a weekly macOS launchd job for one profile.
#   scripts/install-schedule.sh <profile> [weekday 0-6, 0=Sunday] [hour 0-23] [minute]
#   scripts/install-schedule.sh <profile> --remove
# Defaults: Sunday 08:00. The Mac must be awake (or wake) at that time; launchd
# runs a missed job the next time the Mac wakes.
set -euo pipefail

PROFILE="${1:?usage: install-schedule.sh <profile> [weekday] [hour] [minute] | --remove}"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
LABEL="com.whats-on-in-your-city.$PROFILE"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"

if [ "${2:-}" = "--remove" ]; then
  launchctl bootout "gui/$(id -u)" "$PLIST" 2>/dev/null || true
  rm -f "$PLIST"
  echo "Removed $LABEL"
  exit 0
fi

WEEKDAY="${2:-0}"; HOUR="${3:-8}"; MINUTE="${4:-0}"
mkdir -p "$HOME/Library/LaunchAgents" "$REPO/logs"

cat > "$PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>/bin/bash</string>
    <string>$REPO/scripts/run-digest.sh</string>
    <string>$PROFILE</string>
  </array>
  <key>StartCalendarInterval</key>
  <dict>
    <key>Weekday</key><integer>$WEEKDAY</integer>
    <key>Hour</key><integer>$HOUR</integer>
    <key>Minute</key><integer>$MINUTE</integer>
  </dict>
  <key>StandardOutPath</key><string>$REPO/logs/launchd-$PROFILE.out</string>
  <key>StandardErrorPath</key><string>$REPO/logs/launchd-$PROFILE.err</string>
</dict>
</plist>
PLIST

launchctl bootout "gui/$(id -u)" "$PLIST" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "Installed $LABEL: weekday $WEEKDAY at $(printf '%02d:%02d' "$HOUR" "$MINUTE")."
echo "Test it now with: launchctl kickstart gui/$(id -u)/$LABEL"
