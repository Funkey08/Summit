#!/bin/bash
# Track M slot 2 (c5): two shareable clip runners over one plan file (mkdir locks per clip). touch $S/pause to stop.
# usage: bash runall5.sh <plan.txt>
S=/Users/fmava/.hermes/cache/scratch/M-2-c5
cd $S
( bash m-looks-in-app-motion5.sh $1 R1 ) > runR1.log 2>&1 &
sleep 15
( bash m-looks-in-app-motion5.sh $1 R2 ) > runR2.log 2>&1 &
wait
echo "RUNALL5_DONE $1 $(date +%T)" >> motion.log
