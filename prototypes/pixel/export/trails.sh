#!/bin/bash
# Re-add every pixel trail after an export (run from the B-7 worktree). Masks: c4/masks (from c4_map_routes.py).
U="nice uv run --with pillow --with numpy python"
M=prototypes/pixel/export/masks
$U prototypes/pixel/export/trail.py add assets/pixel/rainier-set --route prototypes/pixel/set/rainier/route.json --after water-detail --ahead --hide 56755a,3f5d49,2e4a3b,213a30,172a25 | tail -1
$U prototypes/pixel/export/trail.py add assets/pixel/table-mountain-set --route prototypes/pixel/set/table-mountain/route.json --after land --ahead --mask $M/table-mountain-trail-mask.png | tail -1
$U prototypes/pixel/export/trail.py add assets/pixel/everest-set --route prototypes/pixel/set/everest/route.json --after top --ahead --mask $M/everest-trail-mask.png | tail -1
$U prototypes/pixel/export/trail.py add assets/pixel/kilimanjaro-set --route prototypes/pixel/set/kilimanjaro/route.json --after top --ahead --mask $M/kilimanjaro-trail-mask.png | tail -1
