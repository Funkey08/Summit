#!/bin/bash
# Render peaks from a worktree's own renderer and data, so a branch is shown exactly as it would ship.
#
#   tools/overnight/render.sh <worktree> <out-dir> [peaks,comma,separated|all] [hours, default 12,21]
#
# Writes <out-dir>/<peak>-h<hour>-app.png (the crop the app shows, 1280x820) and <peak>-h<hour>-full.png
# (the whole 1600x900 frame). Builds summit-scene-snap in its own scratch path per worktree, so several
# branches can render at once without sharing a build folder.
set -euo pipefail
WT=$(cd "$1" && pwd)
OUT=$2
PEAKS=${3:-all}
HOURS=${4:-12,21}
SCRATCH=${SUMMIT_NIGHT_SCRATCH:-$HOME/.hermes/cache/scratch/summit-night}
BUILD="$SCRATCH/build-$(basename "$WT")"
mkdir -p "$OUT" "$SCRATCH"
(cd "$WT/Packages/SummitKit" && swift build -c release --product summit-scene-snap --scratch-path "$BUILD" 2>&1 | grep -E "error:" || true)
SNAP="$BUILD/release/summit-scene-snap"
[ -x "$SNAP" ] || { echo "render.sh: build failed in $WT" >&2; exit 1; }
PEAKARGS=()
[ "$PEAKS" != "all" ] && PEAKARGS=(--peaks "$PEAKS")
TMP=$(mktemp -d "$SCRATCH/render.XXXXXX")
"$SNAP" --data "$WT/extension/data" --assets "$WT/assets/scenery" "${PEAKARGS[@]}" --hours "$HOURS" \
    --compare --focus 0.5 --out "$TMP/app" >/dev/null 2>&1
"$SNAP" --data "$WT/extension/data" --assets "$WT/assets/scenery" "${PEAKARGS[@]}" --hours "$HOURS" \
    --size 1600x900 --out "$TMP/full" >/dev/null 2>&1
for f in "$TMP"/app/*-app.png; do [ -e "$f" ] && mv "$f" "$OUT/"; done
for f in "$TMP"/full/*.png; do
    [ -e "$f" ] || continue
    b=$(basename "$f" .png); mv "$f" "$OUT/${b%-p0.4}-full.png"
done
rm -rf "$TMP"
echo "rendered $(ls "$OUT" | grep -c -- '-app.png') app crops into $OUT"
