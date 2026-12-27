#!/bin/bash
# Render stills + loops, run checks, encode media. Usage: build.sh SCRATCH NIGHTDIR
set -e
S="$1"; N="$2"
FF=/Users/fmava/.hermes/tools/ffmpeg-9.0.1-darwin-arm64/ffmpeg
cd "$(dirname "$0")"
uv run -q --with pillow python fuji_pixel.py "$S/out" --loop "$S/frames"
uv run -q --with pillow python fuji_pixel.py "$S/outn" --loop "$S/framesn" --night
uv run -q --with pillow python check.py "$S/out" "$S/frames" > "$S/check.json"
mkdir -p "$N/renders/b-dir-craft" "$N/media"
cp "$S/out/fuji-h12.00-app.png" "$S/out/fuji-h21.00-app.png" "$N/renders/b-dir-craft/"
"$FF" -y -loglevel error -framerate 12 -i "$S/frames/%04d.png" -vf scale=iw:ih:flags=neighbor -c:v libx264 -pix_fmt yuv420p -crf 12 "$N/media/b-dir-craft-fuji-loop.mp4"
"$FF" -y -loglevel error -framerate 12 -i "$S/framesn/%04d.png" -vf scale=iw:ih:flags=neighbor -c:v libx264 -pix_fmt yuv420p -crf 12 "$N/media/b-dir-craft-fuji-loop-night.mp4"
"$FF" -y -loglevel error -framerate 12 -i "$S/frames/%04d.png" -vf "scale=640:410:flags=neighbor,split[a][b];[a]palettegen=max_colors=64:reserve_transparent=0:stats_mode=full[p];[b][p]paletteuse=dither=none" -loop 0 "$N/media/b-dir-craft-fuji-loop.gif"
cat "$S/check.json"
