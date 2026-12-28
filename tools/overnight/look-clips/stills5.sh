#!/bin/bash
# Track M slot 2 (c5) step 4: stills (climb + ticket, noon + night), one lane per argument, lanes run in parallel.
# usage: bash stills5.sh "golden-age=a,b terrain=c,d" "golden-age=e,f" ...   (each arg = one lane, items in order)
S=/Users/fmava/.hermes/cache/scratch/M-2-c5
for LANE in "$@"; do
  ( for item in $LANE; do
      L=${item%%=*}; PS=${item#*=}
      [ -e $S/pause-stills ] && break
      python3 $S/m-looks-in-app-capture.py stills $L 12,21 $PS both >> $S/stills.log 2>&1 </dev/null
    done ) &
  sleep 3
done
wait
echo "STILLS_DONE $(date +%T)" >> $S/stills.log
