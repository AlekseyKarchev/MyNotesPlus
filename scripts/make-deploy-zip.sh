#!/bin/bash
# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
# Packs the program for a hosting (alwaysdata). Your notes (data/) and your computer's .venv are NOT included.
#   scripts/make-deploy-zip.sh      ->  dist/MyNotesPlus-deploy.tar.gz
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/dist"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

mkdir -p "$STAGE/mynotesplus/scripts" "$OUT"
rsync -a --exclude '__pycache__' --exclude '*.pyc' --exclude '.DS_Store' "$ROOT/backend" "$ROOT/frontend" "$STAGE/mynotesplus/"
cp "$ROOT/scripts/backup.sh" "$STAGE/mynotesplus/scripts/"

COPYFILE_DISABLE=1 tar -czf "$OUT/MyNotesPlus-deploy.tar.gz" -C "$STAGE" mynotesplus
echo "Ready: $OUT/MyNotesPlus-deploy.tar.gz ($(du -h "$OUT/MyNotesPlus-deploy.tar.gz" | cut -f1))"
echo "Inside:"; tar -tzf "$OUT/MyNotesPlus-deploy.tar.gz" | sed 's#/[^/]*$##' | sort -u | sed 's/^/  /'
