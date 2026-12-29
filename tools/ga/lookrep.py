import json, sys
r = json.load(open(sys.argv[1]))
print("frame", r["frame"], "loop", r["loop"])
print("seam", r.get("vehicle_visible_px_at_seam"))
print("mad", r.get("still_vs_render_mad"))
v = r["validate"]; print("valid", v["ok"], v["errors"], v["bytes"], v.get("seams"))
print("vwarn", v.get("warnings")); print("warn", r["warnings"])
for ph, n in r["phases"].items(): print(ph, len(n), n)
