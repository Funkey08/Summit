#!/usr/bin/env python3
"""Asset reuse across peaks: which scenery assets each scene uses, and which peaks look copied from each other.

    python3 tools/overnight/audit_assets.py <repo> [--json out.json]

Reads every extension/data/scenes/*.json (species tables, asset fields, foreground items) and reports, per pair
of peaks, the Jaccard overlap of their asset sets; pairs above 0.5 are listed as likely copies (Mount Kenya,
Rainier and Robson sharing one kit, say). Counts only named assets and species tables, not procedural art.
"""
import itertools, json, os, sys

repo = sys.argv[1]
SC = os.path.join(repo, "extension/data/scenes")


def assets_in(v, out):
    if isinstance(v, dict):
        for k, x in v.items():
            if k in ("asset",) and isinstance(x, str):
                out.add(x.split("|")[0])
            assets_in(x, out)
    elif isinstance(v, list):
        if len(v) >= 1 and isinstance(v[0], str) and "/" in v[0] and len(v) <= 3:
            out.add(v[0])        # a species row [asset-prefix, tint, weight]
        for x in v:
            assets_in(x, out)
    elif isinstance(v, str) and "/" in v and not v.startswith("http") and v.count("/") == 1 and " " not in v:
        out.add(v)


sets = {}
for f in sorted(os.listdir(SC)):
    if f.endswith(".json"):
        d = json.load(open(os.path.join(SC, f)))
        s = set()
        assets_in({k: v for k, v in d.items() if k != "note"}, s)
        sets[f[:-5]] = {a for a in s if a.split("/")[0] in ("tree", "shrub", "plant", "rock", "structure", "animal", "boat", "flower", "tent")}

pairs = []
for a, b in itertools.combinations(sets, 2):
    if sets[a] and sets[b]:
        j = len(sets[a] & sets[b]) / len(sets[a] | sets[b])
        pairs.append((round(j, 2), a, b, sorted(sets[a] & sets[b])))
pairs.sort(reverse=True)
use = {}
for p, s in sets.items():
    for x in s:
        use.setdefault(x, []).append(p)
report = {"likely_copies": [p for p in pairs if p[0] >= 0.5], "most_shared_assets": sorted(((len(v), k, v) for k, v in use.items()), reverse=True)[:25],
          "per_peak": {k: sorted(v) for k, v in sets.items()}}
if "--json" in sys.argv:
    json.dump(report, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)
print(f"{len(report['likely_copies'])} peak pairs share at least half their assets:")
for j, a, b, common in report["likely_copies"][:30]:
    print(f"  {j:.2f}  {a} ~ {b}: {', '.join(common)}")
print("most used assets:")
for n, k, v in report["most_shared_assets"][:15]:
    print(f"  {n:2d} peaks  {k}")
