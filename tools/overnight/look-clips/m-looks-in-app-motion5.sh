#!/bin/bash
# Track M slot 2 (c5): motion clips from plan lines look:peak:hour:spec:kind (plan.py), shareable between runners
# (mkdir lock per clip). FIX vs c4: the plan is read on fd 3 and every child gets </dev/null, so ffmpeg can no longer
# swallow plan lines from stdin (c4 produced looks like "den-age", "-age", "e"); the look is validated; a clip that
# fails the seam test (last->first > max ordinary step) is removed from media at once.
# usage: bash m-looks-in-app-motion5.sh <planfile> [runner-name]
S=/Users/fmava/.hermes/cache/scratch/M-2-c5
LOG=$S/motion.log
M=/Users/fmava/overnight-runs/summit/nights/2026-12-28/media
mkdir -p $S/locks $S/done
while IFS=: read -u 3 L P H SPEC KIND; do
  case "$L" in ''|\#*) continue;; esac
  case "$L" in golden-age|terrain) ;; *) echo "BADLINE look='$L' peak='$P'" >> $LOG; continue;; esac
  [ -e "$S/pause" ] && { echo "PAUSED ${2:-} $(date +%T)" >> $LOG; break; }
  SUF=""; [ "$H" != "12" ] && SUF="-h$H"
  [ -f "$S/done/$L-$P-$H" ] && continue
  mkdir "$S/locks/$L-$P-$H" 2>/dev/null || continue
  python3 $S/m-looks-in-app-capture.py frames $L $P $SPEC $H >> $LOG 2>&1 </dev/null
  bash $S/m-looks-in-app-gif.sh $L $P $H >> $LOG 2>&1 </dev/null
  R=$(uv run -q --with pillow --with numpy python $S/m-looks-in-app-seam.py $S/snap/frames-$L-$P-h$H/frames 2>&1 </dev/null)
  echo "seam $L $P h$H $KIND $SPEC $R" >> $LOG
  echo "$L	$P	$H	$KIND	$SPEC	$R" >> $S/seams.tsv
  # whole-loop clips: on a near-miss retry once with the start shifted half a loop (the seam step lands elsewhere)
  N=$(echo "$SPEC" | cut -d, -f1); F=$(echo "$SPEC" | cut -d, -f2); SPAN=$(echo "$SPEC" | cut -d, -f4)
  case "$R" in *FAIL*) if [ -n "$SPAN" ]; then
      SPEC2="$N,$F,$(python3 $S/half.py $SPAN),$SPAN"
      python3 $S/m-looks-in-app-capture.py frames $L $P $SPEC2 $H >> $LOG 2>&1 </dev/null
      bash $S/m-looks-in-app-gif.sh $L $P $H >> $LOG 2>&1 </dev/null
      R=$(uv run -q --with pillow --with numpy python $S/m-looks-in-app-seam.py $S/snap/frames-$L-$P-h$H/frames 2>&1 </dev/null)
      echo "seam $L $P h$H $KIND $SPEC2 $R" >> $LOG
      echo "$L	$P	$H	$KIND	$SPEC2	$R" >> $S/seams.tsv
    fi;; esac
  case "$R" in
    *PASS*) ;;
    *) for x in gif mp4; do [ -f "$M/m-looks-in-app-$P-$L$SUF.$x" ] && rm "$M/m-looks-in-app-$P-$L$SUF.$x"; done
       echo "REMOVED (seam fail) $L $P h$H" >> $LOG;;
  esac
  touch $S/done/$L-$P-$H
done 3< "$1"
echo "MOTION5_DONE ${2:-} $(date +%H:%M:%S)" >> $LOG
