#!/bin/sh
# usage: sh run.sh <peak> [wall_tod]
set -e
cd "$(dirname "$0")"
R=/Users/fmava/overnight-runs/summit/nights/2026-12-27-eve/renders/g-screenprint
mkdir -p "$R/wallpaper"
UV="nice uv run -q --with numpy --with pillow python"
$UV "$1.py" "$R/$1-h12.00-app.png" 1280 820 noon
$UV "$1.py" "$R/$1-h21.00-app.png" 1280 820 night
$UV "$1.py" "$R/wallpaper/$1.png" 2560 1600 "${2:-noon}"
