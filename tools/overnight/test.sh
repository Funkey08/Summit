#!/bin/bash
# Run SummitKit's tests in a worktree, one test build at a time across all overnight agents.
#
#   tools/overnight/test.sh <worktree> <scratch-name> [swift test args, e.g. --filter Scene]
#
# Shares render.sh's lock: this Mac has 6 cores and 8 GB, and overlapping Swift builds push it into swap.
# The scratch path is ~/.hermes/cache/scratch/summit-night/<scratch-name>; keep one name per agent slot so
# its builds stay incremental. Prints the test summary lines; exits with swift test's status.
set -uo pipefail
WT=$(cd "$1" && pwd)
NAME=$2
shift 2
SCRATCH=${SUMMIT_NIGHT_SCRATCH:-$HOME/.hermes/cache/scratch/summit-night}
mkdir -p "$SCRATCH"
LOCK="$SCRATCH/swift-build.lock"
waited=0
until mkdir "$LOCK" 2>/dev/null; do
    if [ -n "$(find "$LOCK" -maxdepth 0 -mmin +20 2>/dev/null)" ]; then rmdir "$LOCK" 2>/dev/null || true; continue; fi
    sleep 5; waited=$((waited + 5))
done
trap 'rmdir "$LOCK" 2>/dev/null || true' EXIT
[ $waited -gt 0 ] && echo "test.sh: waited ${waited}s for another agent's build" >&2
LOG="$SCRATCH/$NAME-test.log"
(cd "$WT/Packages/SummitKit" && nice -n 5 swift test --scratch-path "$SCRATCH/$NAME" "$@" >"$LOG" 2>&1)
status=$?
grep -E "✘|Test run with|error:" "$LOG" | tail -15
# the measures' own tests (Python, no build)
if [ -f "$WT/tools/overnight/test_measures.py" ]; then
    python3 "$WT/tools/overnight/test_measures.py" >>"$LOG" 2>&1
    pystatus=$?
    grep -E "^Ran [0-9]+ tests|^OK|^FAILED" "$LOG" | tail -2 | sed 's/^/test_measures.py: /'
    [ $status -eq 0 ] && status=$pystatus
fi
echo "full log: $LOG"
exit $status
