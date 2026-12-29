#!/usr/bin/env python3
"""Download OneDrive placeholders before reading them, and publish a night's review to OneDrive.

    python3 tools/overnight/onedrive.py hydrate <file-or-dir> [...]
    python3 tools/overnight/onedrive.py publish <night-dir> <onedrive-nights-dir>

On this Mac, OneDrive leaves files as cloud-only ("dataless") placeholders that a process cannot read until it
opts into materializing them. `hydrate` turns that on for this process (setiopolicy_np) and reads each file
through, so the next reader finds it on disk; it prints each path and its size, and exits 1 if one cannot be read.
`publish` copies what the morning page needs (morning.html, state.json, records/, renders/) into
<onedrive-nights-dir>/<night name>/, so the review opens on any machine; the apps and working files stay local.
"""
import ctypes, os, shutil, sys

IOPOL_TYPE_VFS_MATERIALIZE_DATALESS_FILES, IOPOL_SCOPE_PROCESS, IOPOL_MATERIALIZE_DATALESS_FILES_ON = 3, 0, 2


def allow_materialize():
    if sys.platform != "darwin":   # Windows OneDrive downloads a cloud-only file when it is opened
        return
    try:
        libc = ctypes.CDLL("/usr/lib/libc.dylib")
        libc.setiopolicy_np(IOPOL_TYPE_VFS_MATERIALIZE_DATALESS_FILES, IOPOL_SCOPE_PROCESS, IOPOL_MATERIALIZE_DATALESS_FILES_ON)
    except Exception as e:  # not fatal: plain reads still work for files already on disk
        print(f"warning: could not set the materialize policy: {e}", file=sys.stderr)


def hydrate(paths):
    allow_materialize()
    bad = 0
    for p in paths:
        files = [os.path.join(r, f) for r, _, fs in os.walk(p) for f in fs] if os.path.isdir(p) else [p]
        for f in files:
            try:
                with open(f, "rb") as fh:
                    n = 0
                    while chunk := fh.read(1 << 20):
                        n += len(chunk)
                print(f"ok {n:>9} {f}")
            except OSError as e:
                bad += 1
                print(f"FAILED {f}: {e}", file=sys.stderr)
    return 1 if bad else 0


def publish(night, dest_root):
    allow_materialize()
    name = os.path.basename(os.path.normpath(night))
    dest = os.path.join(dest_root, name)
    os.makedirs(dest, exist_ok=True)
    for item in ("morning.html", "state.json", "log.md"):
        src = os.path.join(night, item)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(dest, item))
    for sub in ("records", "renders", "media"):
        src = os.path.join(night, sub)
        if os.path.isdir(src):
            # the page shows the app crops; the full frames stay on the Mac
            shutil.copytree(src, os.path.join(dest, sub), dirs_exist_ok=True, ignore=shutil.ignore_patterns("*-full.png"))
    print(os.path.join(dest, "morning.html"))
    return 0


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "hydrate":
        sys.exit(hydrate(sys.argv[2:]))
    if len(sys.argv) == 4 and sys.argv[1] == "publish":
        sys.exit(publish(sys.argv[2], sys.argv[3]))
    print(__doc__)
    sys.exit(2)
