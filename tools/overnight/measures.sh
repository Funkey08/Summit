#!/bin/bash
# Measure a worktree's scenes: sizes, floating things, drawing order, trail breaks, asset reuse, detail density.
#
#   tools/overnight/measures.sh <worktree> <out.json> [peaks,comma,separated|all]
#
# Builds the worktree's summit-scene-snap (same scratch path and one-build-at-a-time lock as render.sh), dumps
# raw measures with `summit-scene-snap --audit` (Expedition's 1280x820 crop, focus 0.5, noon), then
# tools/overnight/measures.py writes the report keyed by peak id. Run it on a branch and on its base to compare.
set -euo pipefail
WT=$(cd "$1" && pwd)
OUT=$2
PEAKS=${3:-all}
SCRATCH=${SUMMIT_NIGHT_SCRATCH:-$HOME/.hermes/cache/scratch/summit-night}
BUILD="$SCRATCH/build-$(basename "$WT")"
mkdir -p "$SCRATCH" "$(dirname "$OUT")"
LOCK="$SCRATCH/swift-build.lock"
waited=0
until mkdir "$LOCK" 2>/dev/null; do
    if [ -n "$(find "$LOCK" -maxdepth 0 -mmin +20 2>/dev/null)" ]; then rmdir "$LOCK" 2>/dev/null || true; continue; fi
    sleep 5; waited=$((waited + 5))
done
trap 'rmdir "$LOCK" 2>/dev/null || true' EXIT
[ $waited -gt 0 ] && echo "measures.sh: waited ${waited}s for another worker's build" >&2
(cd "$WT/Packages/SummitKit" && nice -n 5 swift build -c release --product summit-scene-snap --scratch-path "$BUILD" 2>&1 | grep -E "error:" || true)
rmdir "$LOCK" 2>/dev/null || true
trap - EXIT
SNAP="$BUILD/release/summit-scene-snap"
[ -x "$SNAP" ] || { echo "measures.sh: build failed in $WT" >&2; exit 1; }
PEAKARGS=()
[ "$PEAKS" != "all" ] && PEAKARGS=(--peaks "$PEAKS")
RAW="${OUT%.json}-raw.json"
"$SNAP" --data "$WT/extension/data" --assets "$WT/assets/scenery" ${PEAKARGS[@]+"${PEAKARGS[@]}"} --audit "$RAW"
python3 "$WT/tools/overnight/audit_assets.py" "$WT" --json "${OUT%.json}-assets.json" >/dev/null
python3 "$WT/tools/overnight/measures.py" "$RAW" "${OUT%.json}-assets.json" "$OUT" "$WT/extension/data/scenes"
