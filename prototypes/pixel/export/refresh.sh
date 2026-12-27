#!/bin/bash
# Cycle 4: refresh every exported peak from the slot-branch heads, add Teide + Ama Dablam, re-add trails, verify stills.
# Run from the B-7 worktree: bash refresh-c4.sh
set -u
WT=$(pwd)
X=/Users/fmava/.hermes/cache/scratch/summit-night/B-7/c4/refresh
U="nice uv run --with pillow --with numpy python"
S=/Users/fmava/.hermes/cache/scratch/summit-night/build-2026-12-27-B-7/release/summit-scene-snap
C=/Users/fmava/.hermes/cache/scratch/summit-night/B-7/cmp_stills.py
TR=prototypes/pixel/export/trails.sh
mkdir -p $X/py $X/sw
for b in table-mountain everest kilimanjaro ama-dablam; do
  mkdir -p $X/$b && git archive night/2026-12-27/b-px-$b prototypes/pixel/set | tar -x -C $X/$b
  echo "$b head: $(git log -1 --format=%h night/2026-12-27/b-px-$b)"
done
# Rainier (marked export) + phases
(cd $X/table-mountain/prototypes/pixel/set && $U rainier.py --out $X/py --export $WT/assets/pixel/rainier-set --check | grep "^export")
python3 prototypes/pixel/export/set_phases.py assets/pixel/rainier-set dawn=dawn goldenAM=dawn
# Table Mountain + Teide: the builder's own export folders at its head
git checkout night/2026-12-27/b-px-table-mountain -- assets/pixel/table-mountain-set assets/pixel/teide-set
python3 prototypes/pixel/export/set_phases.py assets/pixel/teide-set dawn=dawn goldenAM=dawn
(cd $X/table-mountain/prototypes/pixel/set && $U table-mountain.py --out $X/py >/dev/null 2>&1)
(cd $X/table-mountain/prototypes/pixel/set && $U teide.py --out $X/py --no-loop >/dev/null 2>&1 || $U teide.py --out $X/py >/dev/null 2>&1)
# Everest, Kilimanjaro, Ama Dablam: unmarked exports
for b in everest kilimanjaro ama-dablam; do
  (cd $X/$b/prototypes/pixel/set && $U $WT/prototypes/pixel/export/export_unmarked.py . $b.py $WT/assets/pixel/$b-set | tail -1 | cut -c1-300)
  (cd $X/$b/prototypes/pixel/set && $U $b.py --out $X/py --no-loop >/dev/null 2>&1 || $U $b.py --out $X/py >/dev/null 2>&1)
done
L=""
for p in rainier table-mountain everest kilimanjaro teide ama-dablam; do
  $S --layers assets/pixel/$p-set --peaks $p --hours 12,21 --out $X/sw >/dev/null 2>&1
  L="$L $p-h12.00-app.png $p-h21.00-app.png"
done
$U $C $X/sw $X/py $L
# trails (re-added after every export)
[ -f $TR ] && bash $TR
git status --short assets/pixel | cut -c4- | cut -d/ -f3 | sort | uniq -c
