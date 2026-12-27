#!/bin/bash
# Turn a pixel frame sequence (summit-scene-snap --pixel-frames N --fps F) into a looping MP4 and GIF.
#
#   tools/overnight/pixel_anim.sh <frames-dir with 0000.png ...> <out-base, no extension> [fps, default 12] [scale, default 1]
#
# Writes <out-base>.mp4 (H.264, yuv420p, crf 12) and <out-base>.gif. Scaling is nearest neighbour only
# (an extra integer factor if asked); the GIF palette comes from the frames themselves (they are indexed
# already, so it holds every colour) and ffmpeg's dithering is off, so no pixel changes colour.
set -euo pipefail
FRAMES=$1
OUT=$2
FPS=${3:-12}
SCALE=${4:-1}
FFMPEG=${FFMPEG:-$HOME/.hermes/tools/ffmpeg-9.0.1-darwin-arm64/ffmpeg}
[ -x "$FFMPEG" ] || FFMPEG=$(command -v ffmpeg)
mkdir -p "$(dirname "$OUT")"
SCALEVF="scale=iw*$SCALE:ih*$SCALE:flags=neighbor"
"$FFMPEG" -y -loglevel error -framerate "$FPS" -i "$FRAMES/%04d.png" -vf "$SCALEVF" \
    -c:v libx264 -pix_fmt yuv420p -crf 12 -movflags +faststart "$OUT.mp4"
"$FFMPEG" -y -loglevel error -framerate "$FPS" -i "$FRAMES/%04d.png" \
    -vf "$SCALEVF,split[a][b];[a]palettegen=max_colors=256:stats_mode=full:reserve_transparent=0[p];[b][p]paletteuse=dither=none" \
    -loop 0 "$OUT.gif"
echo "wrote $OUT.mp4 ($(du -h "$OUT.mp4" | cut -f1)) and $OUT.gif ($(du -h "$OUT.gif" | cut -f1))"
