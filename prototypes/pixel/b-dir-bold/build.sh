#!/bin/bash
# Render the two app frames, the 8 s noon loop (mp4 + gif) and the measures.
# Usage: prototypes/pixel/b-dir-bold/build.sh [NIGHT_DIR]
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
NIGHT="${1:-/Users/fmava/overnight-runs/summit/nights/2026-12-26}"
SLUG=b-dir-bold
FF=/Users/fmava/.hermes/tools/ffmpeg-9.0.1-darwin-arm64/ffmpeg
SCR=/Users/fmava/.hermes/cache/scratch/summit-night/$SLUG
OUT="$NIGHT/renders/$SLUG"
FR="$SCR/frames"
mkdir -p "$OUT" "$NIGHT/media" "$FR"
uv run --with pillow --with numpy python "$HERE/scene.py" "$OUT" --loop "$FR"
"$FF" -y -loglevel error -framerate 12 -i "$FR/%04d.png" -vf scale=iw:ih:flags=neighbor \
  -c:v libx264 -pix_fmt yuv420p -crf 12 "$NIGHT/media/$SLUG-fuji-loop.mp4"
# gif at native x2 (512x328): palette from the indexed frames, no ffmpeg dithering
"$FF" -y -loglevel error -framerate 12 -i "$FR/%04d.png" -filter_complex \
  "scale=512:328:flags=neighbor,split[a][b];[a]palettegen=max_colors=32:reserve_transparent=0[p];[b][p]paletteuse=dither=none" \
  -loop 0 "$NIGHT/media/$SLUG-fuji-loop.gif"
uv run --with pillow --with numpy python "$HERE/measure.py" "$OUT" "$FR" > "$SCR/measures.json"
# bonus: the same loop at night (palette swap + stars, moon glitter, lit windows)
FN="$SCR/frames-night"
mkdir -p "$FN"
uv run --with pillow --with numpy python "$HERE/scene.py" "$SCR/night-tmp" --loop "$FN" --night
"$FF" -y -loglevel error -framerate 12 -i "$FN/%04d.png" -vf scale=iw:ih:flags=neighbor \
  -c:v libx264 -pix_fmt yuv420p -crf 12 "$NIGHT/media/$SLUG-fuji-loop-night.mp4"
cat "$SCR/measures.json"
