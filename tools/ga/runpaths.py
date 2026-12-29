"""Paths shared by the Golden Age run helpers, the same on the Mac and on Windows.

The current run directory comes from the environment variable GA_NIGHT, else from the one-line file
~/overnight-runs/summit/current-run.txt that tools/ga/setup_run.py writes (cron sessions do not inherit env vars).
"""
import os
import sys

HOME = os.path.expanduser("~")
SUMMIT = os.path.join(HOME, "overnight-runs", "summit")
CURRENT = os.path.join(SUMMIT, "current-run.txt")


def night():
    n = os.environ.get("GA_NIGHT")
    if not n and os.path.exists(CURRENT):
        n = open(CURRENT).read().strip()
    if not n:
        sys.exit("no run directory: set GA_NIGHT or run tools/ga/setup_run.py first")
    return n


def onedrive():
    """The Summit Overnight folder in Harvard OneDrive on this machine (None if not found)."""
    tail = os.path.join("Coding Projects for Fun", "Summit Overnight")
    for base in (os.path.join(HOME, "Library", "CloudStorage", "OneDrive-HarvardUniversity"),   # macOS
                 os.path.join(HOME, "OneDrive - Harvard University")):                           # Windows
        if os.path.isdir(os.path.join(base, tail)):
            return os.path.join(base, tail)
    return None
