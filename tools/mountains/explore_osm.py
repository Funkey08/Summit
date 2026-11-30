"""Print the named OSM places and named paths in a peak's route bbox.

Used while writing the per-peak route configs in build.py:
    uv run --with numpy python explore_osm.py fuji [filter-regex]
"""
import re
import sys

import trail
try:
    from build import PEAKS
except Exception:
    PEAKS = {}
BBOX = {
    'table-mountain': (-33.975, 18.390, -33.945, 18.430),
    'half-dome': (37.715, -119.565, 37.752, -119.495),
    'fuji': (35.355, 138.720, 35.400, 138.760),
    'matterhorn': (45.970, 7.650, 45.992, 7.700),
    'rainier': (46.780, -121.780, 46.860, -121.700),
    'robson': (53.030, -119.250, 53.120, -119.130),
    'kilimanjaro': (-3.200, 37.180, -3.050, 37.380),
    'everest': (27.960, 86.830, 28.010, 86.940),
}


def main():
    pid = sys.argv[1]
    pat = re.compile(sys.argv[2], re.I) if len(sys.argv) > 2 else None
    bbox = PEAKS[pid]["route_bbox"] if pid in PEAKS else BBOX[pid]
    osm = trail.fetch_area(bbox)
    print(f"{len(osm['elements'])} elements")
    for p in trail.pois(osm):
        t = p["tags"]
        kind = t.get("tourism") or t.get("natural") or t.get("amenity") or t.get("place") or ""
        line = f"{p['lat']:.5f} {p['lon']:.5f}  {kind:12s} ele={t.get('ele', ''):6s} {p['name']} | {t.get('name:en', '')}"
        if pat is None or pat.search(line):
            print(line)
    names = {}
    for e in osm["elements"]:
        if e["type"] == "way" and "highway" in e.get("tags", {}):
            t = e["tags"]
            key = (t.get("name") or t.get("name:en") or "", t["highway"], t.get("sac_scale", ""))
            names[key] = names.get(key, 0) + 1
    print("--- named ways")
    for (n, hw, sac), c in sorted(names.items(), key=lambda kv: -kv[1]):
        if n and (pat is None or pat.search(n)):
            print(f"  {c:4d}  {hw:12s} {sac:28s} {n}")


if __name__ == "__main__":
    main()
