#!/bin/bash
# Final refresh of the app's pixel sets (cycle 8): re-export every set from this worktree's scripts, restore the
# app-only additions an export wipes (dawn phases, climber trails), then check every set in Swift vs Python.
# Run from the B-7 worktree AFTER merging the art branch (night/2026-12-27/b-pixel-set):
#   bash prototypes/pixel/export/refresh_all.sh            # all sets
#   bash prototypes/pixel/export/refresh_all.sh teide fuji  # only these
# Then: git status assets/pixel; commit; render.sh + cmp (Colour Block); test.sh; build_app.sh.
# pm10: runs from any cwd (cd's to its own worktree), covers the 15 + hallasan robson mount-batur taranaki cotopaxi
# + drafts sigiriya villarrica diamond-head mount-whitney, and ends with the sky-leak measure (trail px over sky, expect 0).
set -u
WT=$(cd "$(dirname "$0")/../../.." && pwd)
cd $WT
X=${SCRATCH_OUT:-/Users/fmava/.hermes/cache/scratch/summit-night/B-7/refresh-all}
U="nice uv run --with pillow --with numpy python"
E=$WT/prototypes/pixel/export
mkdir -p $X
MARKED="aoraki fuji half-dome kinabalu matterhorn mont-blanc mount-kenya mount-stanley rainier table-mountain teide"
MARKED="$MARKED hallasan robson mount-batur taranaki cotopaxi sigiriya villarrica diamond-head mount-whitney"
# eve c3: the evening sets from night/2026-12-27-eve/b-pixel-set. A NEW set: add it here (MARKED if its script calls
# mark(), else UNMARKED), in REST below, in trails_c7.sh ALL (peak:land:after) and, for pins, masks/<peak>-fit.args.
MARKED="$MARKED huayna-picchu ararat toubkal mount-sinai kazbek victoria-peak"
UNMARKED="ama-dablam denali everest kilimanjaro"
WANT=" $* "
want() { [ "$WANT" = "  " ] || [[ "$WANT" == *" $1 "* ]]; }
cd prototypes/pixel/set
for p in $MARKED; do
  want $p || continue
  [ -f $p.py ] || { echo "$p: no script prototypes/pixel/set/$p.py, set left as is"; continue; }
  $U $p.py --out $X --export $WT/assets/pixel/$p-set --check > $X/$p-export.log 2>&1 || echo "$p: EXPORT FAILED (see $X/$p-export.log)"
  grep -E "differing|^export|Error" $X/$p-export.log | head -3 | cut -c1-160 | sed "s/^/$p: /"
done
for p in $UNMARKED; do
  want $p || continue
  $U $E/export_unmarked.py . $p.py $WT/assets/pixel/$p-set 2>&1 | tail -1 | cut -c1-200 | sed "s/^/$p: /"
done
cd $WT
# dawn keyframes for the dawn and golden-morning phases (an export resets palettes.json phases)
want rainier && python3 $E/set_phases.py assets/pixel/rainier-set dawn=dawn goldenAM=dawn
want teide && python3 $E/set_phases.py assets/pixel/teide-set dawn=dawn goldenAM=dawn
# trails: Fuji (from pixlib Mountain.trail), the c4 four (trails.sh), and the rest (fit_routes.py via trails_c7.sh)
if want fuji; then
  $U $E/fuji_trail.py assets/pixel/fuji-set $E/masks/fuji-trail-mask.png | tail -1
  $U $E/trail.py add assets/pixel/fuji-set --route prototypes/pixel/set/fuji/route.json --after cloud-flank --ahead \
     --mask $E/masks/fuji-trail-mask.png --drop trail | tail -1
fi
M=$E/masks
want rainier && $U $E/trail.py add assets/pixel/rainier-set --route prototypes/pixel/set/rainier/route.json --after water-detail --ahead --hide 56755a,3f5d49,2e4a3b,213a30,172a25 | tail -1
want table-mountain && $U $E/trail.py add assets/pixel/table-mountain-set --route prototypes/pixel/set/table-mountain/route.json --after land --ahead --mask $M/table-mountain-trail-mask.png | tail -1
want everest && $U $E/trail.py add assets/pixel/everest-set --route prototypes/pixel/set/everest/route.json --after top --ahead --mask $M/everest-trail-mask.png | tail -1
want kilimanjaro && $U $E/trail.py add assets/pixel/kilimanjaro-set --route prototypes/pixel/set/kilimanjaro/route.json --after top --ahead --mask $M/kilimanjaro-trail-mask.png | tail -1
REST=""
for p in matterhorn mont-blanc kinabalu half-dome teide mount-kenya mount-stanley ama-dablam aoraki denali \
         hallasan robson mount-batur taranaki cotopaxi sigiriya villarrica diamond-head mount-whitney \
         huayna-picchu ararat toubkal mount-sinai kazbek victoria-peak; do want $p && REST="$REST $p"; done
[ -n "$REST" ] && PREV=$X/prev bash $E/trails_c7.sh $REST 2>&1 | grep -E "mask visible|Error|no set" | cut -c1-120
bash $E/check_sets.sh $X/check
$U $E/skyleak.py | tail -1
echo "previews (0.4 / 0.95, noon): $X/prev/<peak>-0.4.png, -0.95.png"
git status --short assets/pixel | cut -c4- | cut -d/ -f3 | sort | uniq -c
