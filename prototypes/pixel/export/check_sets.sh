#!/bin/bash
# Cycle 7: every pixel set loads in Swift (summit-scene-snap --layers) and draws the same pixels as the Python
# reference (trail.py render) with the trail at progress 0.4 and 0.95, noon (12:00) and night (21:00).
# Run from the B-7 worktree: bash prototypes/pixel/export/check_sets.sh [OUTDIR]
set -u
S=${SNAP:-/Users/fmava/.hermes/cache/scratch/summit-night/build-2026-12-27-B-7/release/summit-scene-snap}
D=${1:-/Users/fmava/.hermes/cache/scratch/summit-night/B-7/c7/check}
U="nice uv run --with pillow --with numpy python"
C=prototypes/pixel/export/cmp_stills.py
for dir in assets/pixel/*-set; do
  set_=$(basename $dir); peak=${set_%-set}
  trail=$(grep -l '"type":"trail"' $dir/*/motion.json 2>/dev/null | wc -l | tr -d ' ')
  mkdir -p $D/still
  # night is checked at 00:00: in the app 21:00 can still be a day phase (Denali in its June climb season)
  $S --layers $dir --peaks $peak --hours 12,0 --out $D/still >/dev/null 2>&1
  ok=0; [ -s $D/still/$peak-h12.00-app.png ] && [ -s $D/still/$peak-h00.00-app.png ] && ok=1
  res=""
  for p in 0.4 0.95; do
    mkdir -p $D/sw$p $D/py$p
    $S --layers $dir --peaks $peak --hours 12,0 --progress $p --out $D/sw$p >/dev/null 2>&1
    $U prototypes/pixel/export/trail.py render $dir --hour-set noon --progress $p --out $D/py$p/$peak-h12.00-app.png >/dev/null
    $U prototypes/pixel/export/trail.py render $dir --hour-set night --progress $p --out $D/py$p/$peak-h00.00-app.png >/dev/null
    res="$res p$p:$($U $C $D/sw$p $D/py$p $peak-h12.00-app.png $peak-h00.00-app.png | tail -1)"
  done
  echo "$peak loads=$ok trail_sets=$trail$res"
done
