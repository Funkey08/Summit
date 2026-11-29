"""Builds extension/data/world-dots.json: a dot-matrix world map for the
mountain picker, rasterised from Natural Earth 1:110m land polygons
(public domain).

Run: python3 tools/worldmap/build_dots.py   (stdlib only)
"""
import json
import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
URL = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_land.geojson"
CACHE = os.path.join(HERE, ".cache", "ne_110m_land.geojson")
OUT = os.path.join(ROOT, "extension", "data", "world-dots.json")

STEP = 2.0          # degrees between dots
LAT_MAX = 82.0      # drop the high Arctic
LAT_MIN = -58.0     # and Antarctica, which would dominate the bottom edge


def load():
    if not os.path.exists(CACHE):
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        req = urllib.request.Request(URL, headers={"User-Agent": "Summit worldmap builder"})
        with urllib.request.urlopen(req, timeout=60) as r, open(CACHE, "wb") as f:
            f.write(r.read())
    with open(CACHE) as f:
        return json.load(f)


def rings(geom):
    if geom["type"] == "Polygon":
        yield geom["coordinates"]
    elif geom["type"] == "MultiPolygon":
        for poly in geom["coordinates"]:
            yield poly


def inside(x, y, ring):
    c = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi:
            c = not c
        j = i
    return c


def main():
    data = load()
    polys = []
    for feat in data["features"]:
        for poly in rings(feat["geometry"]):
            outer = poly[0]
            xs = [p[0] for p in outer]
            ys = [p[1] for p in outer]
            polys.append((min(xs), max(xs), min(ys), max(ys), poly))
    rows = []
    lat = LAT_MAX
    while lat >= LAT_MIN - 1e-9:
        row = []
        lon = -180 + STEP / 2
        while lon < 180:
            land = False
            for x0, x1, y0, y1, poly in polys:
                if x0 <= lon <= x1 and y0 <= lat <= y1 and inside(lon, lat, poly[0]):
                    if not any(inside(lon, lat, hole) for hole in poly[1:]):
                        land = True
                        break
            row.append("1" if land else "0")
            lon += STEP
        rows.append("".join(row))
        lat -= STEP
    out = {"step": STEP, "latMax": LAT_MAX, "lonMin": -180 + STEP / 2, "rows": rows,
           "source": "Natural Earth 1:110m land (public domain)"}
    with open(OUT, "w") as f:
        json.dump(out, f, separators=(",", ":"))
    dots = sum(r.count("1") for r in rows)
    print(f"wrote {OUT}: {len(rows)} rows x {len(rows[0])} cols, {dots} land dots, {os.path.getsize(OUT)} bytes")


if __name__ == "__main__":
    main()
