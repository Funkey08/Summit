#!/bin/sh
# Render every finished gouache peak: noon + night app crops (1280x820) and the wallpaper (2560x1600).
# Usage: sh render_all.sh <out_dir>   (from this folder)
set -e
O=${1:-/Users/fmava/overnight-runs/summit/nights/2026-12-27-eve/renders/g-gouache}
mkdir -p "$O/wallpaper"
for pair in fuji:fuji matterhorn:matterhorn kilimanjaro:kilimanjaro everest:everest ama_dablam:ama-dablam table_mountain:table-mountain half_dome:half-dome denali:denali rainier:rainier aoraki:aoraki; do
  script=${pair%%:*}; peak=${pair##*:}
  nice uv run --with skia-python --with numpy python "$script.py" noon "$O/$peak-h12.00-app.png" 1280 820
  nice uv run --with skia-python --with numpy python "$script.py" night "$O/$peak-h21.00-app.png" 1280 820
  nice uv run --with skia-python --with numpy python "$script.py" dusk "$O/wallpaper/$peak.png" 2560 1600
done
