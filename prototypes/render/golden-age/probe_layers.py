"""Print each ridge layer's extent for a peak (pick a relief factor and framing before drawing).

Run: python3 probe_layers.py ama-dablam table-mountain
"""
import json
import os
import sys

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "extension", "data", "mountains")
for pid in sys.argv[1:]:
    with open(os.path.join(DATA, pid + ".json")) as f:
        d = json.load(f)
    print(pid, d["projection"], d.get("water"))
    for i, L in enumerate(d["layers"]):
        r = L["ridge"]
        m = min(r)
        print(i, L.get("km"), "min", round(m, 1), "at x", r.index(m) * 4, "max", round(max(r), 1),
              "samples", [round(r[k]) for k in range(0, 401, 25)])
