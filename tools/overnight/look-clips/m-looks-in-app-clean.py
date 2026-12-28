#!/usr/bin/env python3
"""Track M slot 2 (c5) step 1: media clean-up.
python3 m-looks-in-app-clean.py [--apply]
- bad name: look part not exactly golden-age|terrain, or peak not a folder of that look -> delete (frames were captured
  with a truncated look id, so the app did not show that look; nothing to rename).
- good name: keep only if the latest seam line for that exact look/peak/hour (c4 log, else c3 log) passes
  (last->first <= max ordinary step); else delete. Writes keep.json (clip -> source/seam) for the record.
"""
import os, re, sys, glob, json

NIGHT = "/Users/fmava/overnight-runs/summit/nights/2026-12-28"
WT = "/Users/fmava/Code/summit-night/2026-12-28-M-2"
S5 = "/Users/fmava/.hermes/cache/scratch/M-2-c5"
apply = "--apply" in sys.argv
looks = {l: {os.path.basename(p) for p in glob.glob(f"{WT}/assets/looks/{l}/*") if os.path.isdir(p)}
         for l in ("golden-age", "terrain")}
rx = re.compile(r"^m-looks-in-app-(?P<peak>.+)-(?P<look>golden-age|terrain)(?:-h(?P<h>\d\d))?\.(gif|mp4)$")
srx = re.compile(r"^seam (\S+) (\S+) h(\d+) .*steps median (\d+) max (\d+) min (\d+) seam\(last->first\) (\d+)")

seams = {}
for tag in ("M-2-c3", "M-2-c4"):  # later wins
    p = f"/Users/fmava/.hermes/cache/scratch/{tag}/motion.log"
    if not os.path.exists(p):
        continue
    for line in open(p):
        m = srx.match(line)
        if m:
            L, P, H, med, mx, mn, seam = m.groups()
            seams[(L, P, int(H))] = dict(src=tag[-2:], median=int(med), max=int(mx), seam=int(seam),
                                         ok=int(seam) <= int(mx))
keep, bad, fail = {}, [], []
for f in sorted(os.listdir(f"{NIGHT}/media")):
    if not f.startswith("m-looks-in-app-"):
        continue
    m = rx.match(f)
    if not m or m["peak"] not in looks[m["look"]]:
        bad.append(f)
        continue
    h = int(m["h"] or 12)
    s = seams.get((m["look"], m["peak"], h))
    if s and s["ok"]:
        keep[f] = s
    else:
        fail.append((f, s))
print(f"bad names {len(bad)}; good names failing/no seam {len(fail)}; keep {len(keep)}")
for f in bad:
    print("BAD ", f)
for f, s in fail:
    print("FAIL", f, s)
if apply:
    for f in bad + [x for x, _ in fail]:
        os.remove(f"{NIGHT}/media/{f}")
    json.dump(keep, open(f"{S5}/keep.json", "w"), indent=1)
    print("removed", len(bad) + len(fail))
for f, s in keep.items():
    if f.endswith(".gif"):
        print("KEEP", f, s["src"], s["seam"], "<=", s["max"])
