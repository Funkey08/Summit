#!/bin/bash
# Render the board port with the snap and compare it to the prototype, art pixel by art pixel.
# usage: compare_port.sh <worktree> <scratch> [frames]
set -e
WT="$1"; S="$2"; NFR="${3:-0}"
SNAP=$HOME/.hermes/cache/scratch/summit-night/test-B-1/debug/summit-scene-snap
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$WT"
mkdir -p "$S/port"
"$SNAP" --pixel --direction board --peaks fuji --hours 12,21 --out "$S/port" > /dev/null
for h in 12.00 21.00; do
  echo "still h$h:"; (cd "$HERE" && uv run -q --with pillow python ../b-dir-craft/compare.py "$S/proto/fuji-h$h-app.png" "$S/port/fuji-h$h-app.png")
done
if [ "$NFR" != 0 ]; then
  "$SNAP" --pixel-frames "$NFR" --fps 12 --direction board --peaks fuji --hours 12,21 --out "$S/port" > /dev/null
  (cd "$HERE" && uv run -q --with pillow python compare_frames_board.py "$S/proto" "$S/port" "$NFR")
fi
