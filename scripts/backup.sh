#!/bin/bash
# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
# Makes a safe copy of your notes (database + pictures) as one file:  ~/MyNotesPlus-backups/MyNotesPlus-<date>.tar.gz
# It is safe to run while the app is running. The newest 30 copies are kept.
#
#   scripts/backup.sh                 copy into ~/MyNotesPlus-backups
#   scripts/backup.sh /some/folder    copy into another folder (for example a cloud drive folder)
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DATA="${MYNOTES_DATA_DIR:-$ROOT/data}"
TARGET="${1:-$HOME/MyNotesPlus-backups}"
STAMP="$(date +%Y-%m-%d_%H%M)"
PYTHON="$ROOT/.venv/bin/python"; [ -x "$PYTHON" ] || PYTHON="python3"

[ -f "$DATA/notes.db" ] || { echo "No database found at $DATA/notes.db"; exit 1; }
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

# sqlite's own backup call gives a consistent copy even if the app is writing at this moment
"$PYTHON" - "$DATA/notes.db" "$WORK/notes.db" <<'PY'
import sqlite3, sys
source = sqlite3.connect(sys.argv[1]); copy = sqlite3.connect(sys.argv[2])
source.backup(copy); copy.close(); source.close()
PY
if [ -d "$DATA/uploads" ]; then cp -R "$DATA/uploads" "$WORK/uploads"; else mkdir "$WORK/uploads"; fi

mkdir -p "$TARGET"
FILE="$TARGET/MyNotesPlus-$STAMP.tar.gz"
tar -czf "$FILE" -C "$WORK" notes.db uploads
ls -1t "$TARGET"/MyNotesPlus-*.tar.gz 2>/dev/null | tail -n +31 | while read -r old; do rm -f -- "$old"; done

echo "Backup saved: $FILE ($(du -h "$FILE" | cut -f1))"
echo "Copies kept in $TARGET: $(ls -1 "$TARGET"/MyNotesPlus-*.tar.gz | wc -l | tr -d ' ')"
