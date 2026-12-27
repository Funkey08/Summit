"""List grid towns whose horizon is off the projection's horizon, and flat-based skylines near the horizon.
Usage: python3 town_horizon_audit.py <repo>"""
import json, os, sys

repo = sys.argv[1]
SC = os.path.join(repo, "extension/data/scenes")
MT = os.path.join(repo, "extension/data/mountains")
for fn in sorted(os.listdir(SC)):
    if not fn.endswith(".json"):
        continue
    pid = fn[:-5]
    try:
        proj = json.load(open(os.path.join(MT, fn)))["projection"]
    except Exception:
        continue
    hy = proj["horizonY"]
    d = json.load(open(os.path.join(SC, fn)))
    for e in d.get("elements", []):
        if e.get("type") == "town" and e.get("layout") == "grid":
            h = e.get("horizon", 650)
            # the far row's size relative to what the true horizon would give
            r0 = (e.get("rows") or [h + 20])[0]
            infl = (r0 - h) / max(0.5, r0 - hy) if r0 > hy else float("inf")
            print(f"{pid:22s} grid town on {e.get('on')}: horizon {h} vs projection {hy} (d {h - hy:+.1f}); "
                  f"first row {r0}: far houses x{infl:.2f} vs true-horizon scale")
        if e.get("type") == "skyline":
            flat = [L for L in e.get("layers", []) if "on" not in L and "on" not in e]
            if flat and "y" in e:
                print(f"{pid:22s} skyline {e.get('name')}: {len(flat)} flat layer(s) on base y {e['y']} "
                      f"({e['y'] - hy:+.1f} from horizon)")
