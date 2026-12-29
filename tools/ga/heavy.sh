#!/bin/bash
# Run a heavy job (look export, 4K stills, look video) holding one of GA_HEAVY_SLOTS machine-wide slots (default 2),
# waiting up to 60 min for a free one. usage: bash tools/ga/heavy.sh <command> [args...]
# Locks live in ${GA_LOCKS:-$HOME/overnight-runs/summit/locks}. Works in macOS bash and Windows git-bash.
L="${GA_LOCKS:-$HOME/overnight-runs/summit/locks}"
N="${GA_HEAVY_SLOTS:-2}"
mkdir -p "$L"
got=""
for i in $(seq 1 360); do
  for s in $(seq 1 "$N"); do
    d="$L/heavy-$s"
    if [ -d "$d" ] && [ -f "$d/pid" ] && ! kill -0 "$(cat "$d/pid")" 2>/dev/null; then rm -f "$d/pid"; rmdir "$d" 2>/dev/null; fi
    if mkdir "$d" 2>/dev/null; then echo $$ > "$d/pid"; got="$d"; break 2; fi
  done
  sleep 10
done
if [ -z "$got" ]; then echo "heavy.sh: no slot after 60 min" >&2; exit 75; fi
trap 'rm -f "$got/pid"; rmdir "$got" 2>/dev/null' EXIT
if command -v nice >/dev/null 2>&1; then nice "$@"; else "$@"; fi
