#!/bin/bash
# Cycle 7: add climber trails to the hand-drawn sets (fit_routes.py + trail.py add), and preview them at 0.4 / 0.95.
# Run from the B-7 worktree: bash prototypes/pixel/export/trails_c7.sh [peak ...]
U="nice uv run --with pillow --with numpy python"
E=prototypes/pixel/export
P=/Users/fmava/.hermes/cache/scratch/summit-night/B-7/c7/prev
mkdir -p $P
# peak:land-layer-for-fit:after-item[:extra fit args]
ALL="matterhorn:hero:hero mont-blanc:hero:hero kinabalu:land:land half-dome:land:land teide:land:land mount-kenya:-:top mount-stanley:-:top ama-dablam:-:top aoraki:-:land denali:-:top"
WANT="$*"
for spec in $ALL; do
  IFS=: read peak land after extra <<< "$spec"
  if [ -n "$WANT" ] && ! [[ " $WANT " == *" $peak "* ]]; then continue; fi
  [ -d assets/pixel/$peak-set ] || { echo "$peak: no set"; continue; }
  la=""; [ "$land" != "-" ] && la="--land $land"
  $U $E/fit_routes.py $peak $la $extra $(cat $E/masks/$peak-fit.args 2>/dev/null) | tail -4
  $U $E/trail.py add assets/pixel/$peak-set --route prototypes/pixel/set/$peak/route.json --after $after --ahead --mask $E/masks/$peak-trail-mask.png | tail -1
  for pr in 0.4 0.95; do $U $E/trail.py render assets/pixel/$peak-set --hour-set noon --progress $pr --out $P/$peak-$pr.png > /dev/null; done
done
