#!/usr/bin/env python3
"""Remove clips that do not move at all (seams.tsv median 0 and max 0) from media. python3 cleanstatic.py"""
import os
S5 = "/Users/fmava/.hermes/cache/scratch/M-2-c5"
M = "/Users/fmava/overnight-runs/summit/nights/2026-12-28/media"
for line in open(f"{S5}/seams.tsv"):
    L, P, H, kind, spec, r = line.rstrip("\n").split("\t")[:6]
    if "median 0 max 0" in r:
        suf = "" if H == "12" else f"-h{H}"
        for x in ("gif", "mp4"):
            f = f"{M}/m-looks-in-app-{P}-{L}{suf}.{x}"
            if os.path.exists(f):
                os.remove(f)
                print("removed static", os.path.basename(f))
