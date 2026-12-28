#!/bin/bash
# Render stills + loops for the Fuji lakeside prototype and publish them to the night folders.
# usage: run.sh <scratch_out> <night_dir> <slug>
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$1"; NIGHT="$2"; SLUG="$3"
FF=/Users/fmava/.hermes/tools/ffmpeg-9.0.1-darwin-arm64/ffmpeg
cd "$HERE"
uv run --with pillow --with numpy python fuji_lakeside.py "$OUT" --loop
uv run --with pillow --with numpy python measure.py "$OUT" > /dev/null
mkdir -p "$NIGHT/renders/$SLUG" "$NIGHT/media"
cp "$OUT/fuji-h12.00-app.png" "$OUT/fuji-h21.00-app.png" "$NIGHT/renders/$SLUG/"
for tod in day night; do
  name="$SLUG-fuji-loop"; [ "$tod" = night ] && name="$SLUG-fuji-loop-night"
  "$FF" -y -loglevel error -framerate 12 -i "$OUT/frames-$tod/%04d.png" -vf scale=iw:ih:flags=neighbor \
    -c:v libx264 -pix_fmt yuv420p -crf 12 "$NIGHT/media/$name.mp4"
  # GIF at x2 (640x410): palette from the indexed frames, no ffmpeg dithering
  "$FF" -y -loglevel error -framerate 12 -i "$OUT/frames-$tod/%04d.png" \
    -vf "scale=640:410:flags=neighbor,split[a][b];[a]palettegen=max_colors=128:stats_mode=full:reserve_transparent=0[p];[b][p]paletteuse=dither=none" \
    -loop 0 "$NIGHT/media/$name.gif"
done
ls -la "$NIGHT/renders/$SLUG" "$NIGHT/media" | grep -i "$SLUG\|fuji"
