#!/bin/bash
# Cycle 7: add climber trails to the hand-drawn sets (fit_routes.py + trail.py add), and preview them at 0.4 / 0.95.
# Run from the B-7 worktree: bash prototypes/pixel/export/trails_c7.sh [peak ...]
U="nice uv run --with pillow --with numpy python"
E=prototypes/pixel/export
P=${PREV:-/Users/fmava/.hermes/cache/scratch/summit-night/B-7/c7/prev}
mkdir -p $P
# peak:land-layer-for-fit:after-item[:extra fit args]; per-peak pins in masks/<peak>-fit.args (none = skyline fit)
ALL="matterhorn:hero:hero mont-blanc:hero:hero kinabalu:land:land half-dome:land:land teide:land:land mount-kenya:-:top mount-stanley:-:top ama-dablam:-:top aoraki:-:land denali:-:top"
# pm10: the sets added from b-pixel-set (finished/close) and the drafts that fit trivially
ALL="$ALL hallasan:hero:hero robson:hero:hero mount-batur:land:land taranaki:hero:hero cotopaxi:hero:hero"
ALL="$ALL sigiriya:land:land villarrica:hero:hero diamond-head:hero:hero mount-whitney:hero:hero"
# eve c3: the evening sets (route after the hero layer, under nearer ground/foreground)
ALL="$ALL huayna-picchu:hero:hero ararat:hero:hero toubkal:hero:hero mount-sinai:hero:hero"
ALL="$ALL kazbek:hero:hero victoria-peak:hero:hero"
WANT="$*"
for spec in $ALL; do
  IFS=: read peak land after extra <<< "$spec"
  if [ -n "$WANT" ] && ! [[ " $WANT " == *" $peak "* ]]; then continue; fi
  [ -d assets/pixel/$peak-set ] || { echo "$peak: no set"; continue; }
  la=""; [ "$land" != "-" ] && la="--land $land"
  $U $E/fit_routes.py $peak $la $extra $(cat $E/masks/$peak-fit.args 2>/dev/null) | tail -4
  # --drop trail: a set script's own baked climber stage named 'trail' (Mount Whitney) gives way to the app's trail
  $U $E/trail.py add assets/pixel/$peak-set --route prototypes/pixel/set/$peak/route.json --after $after --ahead --mask $E/masks/$peak-trail-mask.png --drop trail | tail -1
  for pr in 0.4 0.95; do $U $E/trail.py render assets/pixel/$peak-set --hour-set noon --progress $pr --out $P/$peak-$pr.png > /dev/null; done
done
