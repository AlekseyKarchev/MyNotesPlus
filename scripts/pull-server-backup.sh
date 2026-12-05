#!/bin/bash
# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
# One command from your Mac: make a fresh backup ON the server (alwaysdata) and download it to ~/MyNotesPlus-server-backups.
#
#   scripts/pull-server-backup.sh
#
# It asks for the SSH password (once or twice). To stop typing it, set up an SSH key once:  ssh-copy-id hunkische@ssh-hunkische.alwaysdata.net
# Settings (only if your account is different):  ACCOUNT=name scripts/pull-server-backup.sh
set -euo pipefail

ACCOUNT="${ACCOUNT:-hunkische}"
HOST="ssh-$ACCOUNT.alwaysdata.net"
TARGET="${TARGET:-$HOME/MyNotesPlus-server-backups}"
KEEP="${KEEP:-30}"

mkdir -p "$TARGET"
echo "1/3  Making a backup on the server ..."
NAME="$(ssh "$ACCOUNT@$HOST" 'MYNOTES_DATA_DIR=$HOME/mynotesplus-data $HOME/mynotesplus/scripts/backup.sh $HOME/backups >/dev/null && ls -t $HOME/backups/MyNotesPlus-*.tar.gz | head -1')"
[ -n "$NAME" ] || { echo "The server did not make a backup. Log in with ssh and run the backup there to see the error."; exit 1; }
echo "     $NAME"

echo "2/3  Downloading ..."
scp "$ACCOUNT@$HOST:$NAME" "$TARGET/"
FILE="$TARGET/$(basename "$NAME")"

echo "3/3  Checking the copy ..."
tar -tzf "$FILE" | grep -q '^notes.db$' || { echo "The downloaded file has no notes.db: $FILE"; exit 1; }
SIZE="$(du -h "$FILE" | cut -f1)"
ls -t "$TARGET"/MyNotesPlus-*.tar.gz | tail -n +$((KEEP + 1)) | xargs -I{} rm -f {} 2>/dev/null || true
echo "Done: $FILE ($SIZE). Copies kept in $TARGET: $(ls "$TARGET"/MyNotesPlus-*.tar.gz | wc -l | tr -d ' ')"
