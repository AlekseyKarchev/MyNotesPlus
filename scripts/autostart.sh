#!/bin/bash
# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
# Starts MyNotesPlus by itself when you log in to this Mac, and restarts it if it stops.
#
#   scripts/autostart.sh install        only this computer can open it (use this with Tailscale)  [default]
#   scripts/autostart.sh install lan    also reachable from the phone on the same Wi-Fi
#   scripts/autostart.sh status         is it running?
#   scripts/autostart.sh remove         stop and turn autostart off
#   scripts/autostart.sh print          show the launch file, change nothing
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LABEL="${LABEL:-com.mynotesplus}"
PORT="${PORT:-5443}"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
LOG="${LOG:-$HOME/Library/Logs/MyNotesPlus.log}"
DATA_ENV=""
[ -n "${MYNOTES_DATA_DIR:-}" ] && DATA_ENV="<key>MYNOTES_DATA_DIR</key><string>$MYNOTES_DATA_DIR</string>"
PYTHON="$ROOT/.venv/bin/python"
ACTION="${1:-status}"
MODE="${2:-private}"

if [ "$MODE" = "lan" ]; then HOST_ADDR="0.0.0.0"; else HOST_ADDR="127.0.0.1"; fi

make_plist() {
cat <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>/usr/bin/caffeinate</string>
    <string>-i</string>
    <string>$PYTHON</string>
    <string>-B</string>
    <string>$ROOT/backend/app.py</string>
  </array>
  <key>WorkingDirectory</key><string>$ROOT/backend</string>
  <key>EnvironmentVariables</key>
  <dict>
    <key>HOST</key><string>$HOST_ADDR</string>
    <key>PORT</key><string>$PORT</string>
    $DATA_ENV
  </dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>ThrottleInterval</key><integer>10</integer>
  <key>StandardOutPath</key><string>$LOG</string>
  <key>StandardErrorPath</key><string>$LOG</string>
</dict>
</plist>
PLIST
}

case "$ACTION" in
  print)
    make_plist ;;
  install)
    [ -x "$PYTHON" ] || { echo "Cannot find $PYTHON. Create it first:  cd $ROOT && python3 -m venv .venv && .venv/bin/pip install -r backend/requirements.txt"; exit 1; }
    mkdir -p "$HOME/Library/LaunchAgents" "$HOME/Library/Logs"
    make_plist > "$PLIST"
    plutil -lint "$PLIST" >/dev/null
    launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
    launchctl bootstrap "gui/$(id -u)" "$PLIST"
    sleep 3
    echo "Autostart is ON ($MODE mode, port $PORT). Log: $LOG"
    curl -sk -m 5 -o /dev/null -w "Check: https://localhost:$PORT answers HTTP %{http_code}\n" "https://localhost:$PORT/" || echo "It did not answer yet. Look at the log: $LOG" ;;
  status)
    if launchctl print "gui/$(id -u)/$LABEL" >/dev/null 2>&1; then
      echo "Autostart: ON ($LABEL)"
      launchctl print "gui/$(id -u)/$LABEL" | grep -E "^\s*(state|pid|last exit code) " | head -3 | sed 's/^\s*/  /' || true
    else
      echo "Autostart: OFF"
    fi
    curl -sk -m 5 -o /dev/null -w "https://localhost:$PORT answers HTTP %{http_code}\n" "https://localhost:$PORT/" || echo "https://localhost:$PORT does not answer" ;;
  remove)
    launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
    rm -f "$PLIST"
    echo "Autostart is OFF. The notes are untouched." ;;
  *)
    echo "Usage: $0 install [lan] | status | remove | print"; exit 1 ;;
esac
