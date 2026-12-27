#!/bin/bash
# Snapshot a demo app with the wall clock frozen, so two runs (or two builds) can be compared
# with cmp. Without it, app snapshots are not reproducible: "Real schedule" follows the current
# time (scene hour, set-off/top times, dates) and clouds drift with it, so even two runs of one
# app differ by thousands of pixels.
#
# usage: tools/overnight/snap_frozen.sh <app> <outdir> [SUMMIT_SNAPSHOT_ONLY list]
#   FROZEN_EPOCH=<unix seconds> (default 1798390800 = 2026-12-27 12:00 EST)
# Example (a UI branch must leave every screen but Settings identical):
#   snap_frozen.sh "apps/Summit C-base.app" /tmp/a; snap_frozen.sh "apps/Summit C-4.app" /tmp/b
#   for f in /tmp/a/*.png; do cmp -s "$f" "/tmp/b/${f##*/}" || echo "DIFF ${f##*/}"; done
# Known: 29-atlas-live-time-b-mid is captured mid-animation and differs between runs anyway.
set -u
here="$(cd "$(dirname "$0")" && pwd)"
APP="$1"; OUT="$2"; ONLY="${3:-}"
mkdir -p "$OUT"
LIB="${TMPDIR:-/tmp}/summit-frozenclock.dylib"
if [ ! -f "$LIB" ] || [ "$here/frozenclock.c" -nt "$LIB" ]; then
  clang -dynamiclib -O1 -framework CoreFoundation -o "$LIB" "$here/frozenclock.c" || exit 1
fi
if [ -n "$ONLY" ]; then export SUMMIT_SNAPSHOT_ONLY="$ONLY"; fi
DYLD_INSERT_LIBRARIES="$LIB" FROZEN_EPOCH="${FROZEN_EPOCH:-1798390800}" \
  "$APP/Contents/MacOS/Summit" --snapshot "$OUT" > "$OUT/snapshot-log.txt" 2>&1
echo "exit $? -> $OUT"
