#!/bin/bash
# Build a branch's Mac app as a separate comparison app that runs in demo mode.
#
#   tools/overnight/build_app.sh <worktree> <label> <out-dir>
#
# The copy gets the bundle id com.summit.compare.<label> and the name "Summit <label>", which switches the app
# into demo mode (its own state file under ~/Library/Application Support/Summit Demo/<label>/, no blocking, the
# website helper untouched; see Demo in app/Summit/App/SummitApp.swift). Several such apps run side by side.
# Each label gets its own DerivedData, so builds never share a folder.
set -euo pipefail
WT=$(cd "$1" && pwd)
LABEL=$(echo "$2" | tr -c 'A-Za-z0-9-\n' '-')
OUT=$3
SCRATCH=${SUMMIT_NIGHT_SCRATCH:-$HOME/.hermes/cache/scratch/summit-night}
DD=${SUMMIT_APP_DD:-"$SCRATCH/dd-$LABEL"}   # a shared DerivedData (one worktree, branches built in turn) builds incrementally
mkdir -p "$OUT" "$SCRATCH"
# One xcodebuild at a time across all agents (8 GB Mac); separate from render.sh's Swift-build lock.
XLOCK="$SCRATCH/xcode-build.lock"
waited=0
until mkdir "$XLOCK" 2>/dev/null; do
    if [ -n "$(find "$XLOCK" -maxdepth 0 -mmin +25 2>/dev/null)" ]; then rmdir "$XLOCK" 2>/dev/null || true; continue; fi
    sleep 5; waited=$((waited + 5))
done
trap 'rmdir "$XLOCK" 2>/dev/null || true' EXIT
[ $waited -gt 0 ] && echo "build_app.sh: waited ${waited}s for another app build" >&2
nice -n 5 xcodebuild -project "$WT/app/Summit.xcodeproj" -scheme Summit -configuration Debug -derivedDataPath "$DD" \
    CODE_SIGN_IDENTITY=- CODE_SIGNING_REQUIRED=NO build >"$SCRATCH/xcodebuild-$LABEL.log" 2>&1 \
    || { echo "build_app.sh: xcodebuild failed, see $SCRATCH/xcodebuild-$LABEL.log" >&2; tail -20 "$SCRATCH/xcodebuild-$LABEL.log" >&2; exit 1; }
SRC="$DD/Build/Products/Debug/Summit.app"
DST="$OUT/Summit $LABEL.app"
rm -rf "$DST"
cp -R "$SRC" "$DST"
PL="$DST/Contents/Info.plist"
/usr/libexec/PlistBuddy -c "Set :CFBundleIdentifier com.summit.compare.$LABEL" "$PL"
/usr/libexec/PlistBuddy -c "Set :CFBundleName $LABEL" "$PL" 2>/dev/null || /usr/libexec/PlistBuddy -c "Add :CFBundleName string $LABEL" "$PL"
/usr/libexec/PlistBuddy -c "Set :CFBundleDisplayName Summit $LABEL" "$PL" 2>/dev/null || /usr/libexec/PlistBuddy -c "Add :CFBundleDisplayName string Summit $LABEL" "$PL"
# the Safari extension and helper are not needed in a comparison build (and their ids no longer match)
rm -rf "$DST/Contents/PlugIns" "$DST/Contents/Library/LaunchDaemons" 2>/dev/null || true
codesign --force --deep --sign - "$DST" >/dev/null 2>&1
echo "$DST"
