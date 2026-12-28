#!/usr/bin/env python3
"""Track M slot 2 (c5): write plan files for the clips still missing (layered look/peak/hour without a kept clip).
python3 m-looks-in-app-plan5.py [hours=12,21] [prefix=plan5] [--all]
 --all: also re-plan clips that exist (after a merge changed the art: pass the changed peaks as PEAKS=a,b env)
Priority: Terrain fuji/matterhorn/kilimanjaro/everest, then everything else, alternating looks.
"""
import os, sys, glob, json, subprocess
S5 = "/Users/fmava/.hermes/cache/scratch/M-2-c5"
WT = "/Users/fmava/Code/summit-night/2026-12-28-M-2"
NIGHT = "/Users/fmava/overnight-runs/summit/nights/2026-12-28"
sys.path.insert(0, S5)
import importlib.util
spec_ = importlib.util.spec_from_file_location("plan", f"{S5}/plan.py")
plan = importlib.util.module_from_spec(spec_); spec_.loader.exec_module(plan)

args = [a for a in sys.argv[1:] if not a.startswith("--")]
hours = [int(h) for h in (args[0] if args else "12,21").split(",")]
prefix = args[1] if len(args) > 1 else "plan5"
only = [p for p in os.environ.get("PEAKS", "").split(",") if p]
redo = "--all" in sys.argv
first = ["fuji", "matterhorn", "kilimanjaro", "everest"]
lines, skipped = [], []
for look in ("terrain", "golden-age"):
    peaks = sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(f"{WT}/assets/looks/{look}/*/layers.json"))
    for p in first:
        if p not in peaks:
            skipped.append(f"{look} {p}: no layers.json (still image, no motion)")
    peaks = [p for p in first if p in peaks] + [p for p in peaks if p not in first]
    for p in peaks:
        if only and p not in only:
            continue
        for h in hours:
            suf = "" if h == 12 else f"-h{h}"
            have = os.path.exists(f"{NIGHT}/media/m-looks-in-app-{p}-{look}{suf}.gif")
            if have and not redo:
                continue
            s = plan.spec(look, p, h)
            if s is None:
                skipped.append(f"{look} {p} h{h}: no phase")
                continue
            pri = 0 if (look == "terrain" and p in first) else 1
            lines.append((pri, len(lines), f"{look}:{p}:{h}:{s[0]}:{s[1]}"))
lines.sort()
out = [l for _, _, l in lines]
open(f"{S5}/{prefix}.txt", "w").write("\n".join(out) + "\n")
print(len(out), "clips ->", f"{prefix}.txt")
print("\n".join(out))
print("\n".join(skipped))
