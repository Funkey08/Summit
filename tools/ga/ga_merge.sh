#!/bin/bash
# Merge a finished peak branch into the run's integration branch (its worktree: ${GA_SET_WT:-$HOME/Code/summit-night/ga-set}),
# one merge at a time across all leads. usage: bash tools/ga/ga_merge.sh <branch>
# Exit 1 on a conflict (the merge is aborted and nothing changes).
B="$1"; W="${GA_SET_WT:-$HOME/Code/summit-night/ga-set}"
L="${GA_LOCKS:-$HOME/overnight-runs/summit/locks}/merge"
mkdir -p "$(dirname "$L")"
for i in $(seq 1 120); do mkdir "$L" 2>/dev/null && break; sleep 5; done
trap 'rmdir "$L" 2>/dev/null' EXIT
if git -C "$W" merge --no-edit "$B"; then
  git -C "$W" log --oneline -1 | cat
else
  git -C "$W" merge --abort
  echo "ga_merge.sh: conflict merging $B; aborted" >&2
  exit 1
fi
