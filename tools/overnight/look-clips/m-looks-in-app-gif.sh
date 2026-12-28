#!/bin/bash
# Track M slot 2 (c3): frames -> GIF (960 wide, one palette, 90 ms) + MP4 (H.264 yuv420p, 1280 wide).
#   bash m-looks-in-app-gif.sh <look> <peak> <hour>   (frames dir from capture.py frames <look> <peak> <spec> <hour>)
#   output: media/m-looks-in-app-<peak>-<look>.gif (hour 12) or -h<hour>.gif (others)
set -eu
L=$1; P=$2; H=$3
# c5: -nostdin, or ffmpeg's interactive prompt eats the runner's plan lines from stdin (the c4 "den-age" naming bug)
FF="$HOME/.hermes/tools/ffmpeg-9.0.1-darwin-arm64/ffmpeg -nostdin"
case "$L" in golden-age|terrain) ;; *) echo "gif.sh: bad look '$L'" >&2; exit 2;; esac
D=/Users/fmava/.hermes/cache/scratch/M-2-c5/snap/frames-$L-$P-h$H/frames
M=/Users/fmava/overnight-runs/summit/nights/2026-12-28/media
mkdir -p $M
SUF=""; [ "$H" != "12" ] && SUF="-h$H"
G=$M/m-looks-in-app-$P-$L$SUF.gif; V=$M/m-looks-in-app-$P-$L$SUF.mp4
PAL=/Users/fmava/.hermes/cache/scratch/M-2-c5/pal-$L-$P$SUF.png
$FF -y -loglevel error -framerate 100/9 -i $D/f%04d.png -vf "scale=960:-1:flags=lanczos,palettegen=stats_mode=full" $PAL
$FF -y -loglevel error -framerate 100/9 -i $D/f%04d.png -i $PAL -lavfi "scale=960:-1:flags=lanczos[x];[x][1:v]paletteuse=dither=sierra2_4a" -loop 0 $G
$FF -y -loglevel error -framerate 100/9 -i $D/f%04d.png -vf "scale=1280:-2:flags=lanczos,format=yuv420p" -c:v libx264 -crf 20 -movflags +faststart $V
ls -l $G $V | awk '{print $5, $9}'
