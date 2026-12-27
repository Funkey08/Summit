import json, os, sys
for pid in sys.argv[1:]:
    d = json.load(open(f"" + os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "extension", "data", "mountains") + "/{pid}.json"))
    print(pid, d["projection"], "water" in d and d.get("water"))
    for i, L in enumerate(d["layers"]):
        r = L["ridge"]
        m = min(r)
        print(i, L.get("km"), "min", round(m, 1), "at x", r.index(m) * 4, "max", round(max(r), 1),
              "samples", [round(r[k]) for k in range(0, 401, 25)])
