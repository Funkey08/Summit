"""Debug helper: print a coarse elevation map around a peak's viewpoint (to place
observers on lake shores) and the DEM height at named places.
    uv run --with numpy --with pillow --with tifffile --with imagecodecs --with pyproj python probe_view.py rainier [radius_m] [step_m]
"""
import sys

import numpy as np

import dem as demmod
from peaks import PEAKS


def main():
    pid = sys.argv[1]
    radius = float(sys.argv[2]) if len(sys.argv) > 2 else 600.0
    step = float(sys.argv[3]) if len(sys.argv) > 3 else 50.0
    cfg = PEAKS[pid]
    v = cfg["view"]
    pad = radius / 111000 + 0.01
    lats = [v["lat"], cfg["lat"]] + [p[0] for p in cfg.get("places", {}).values()]
    lons = [v["lon"], cfg["lon"]] + [p[1] for p in cfg.get("places", {}).values()]
    bbox = (min(lats) - pad, min(lons) - pad * 1.6, max(lats) + pad, max(lons) + pad * 1.6)
    D = demmod.build(cfg["dem"], bbox)
    n = int(radius / step)
    print(f"elevation around {v['name']} ({v['lat']}, {v['lon']}); rows north->south, step {step} m")
    coslat = np.cos(np.radians(v["lat"]))
    for i in range(n, -n - 1, -1):
        la = v["lat"] + i * step / 111195.0
        lo = v["lon"] + np.arange(-n, n + 1) * step / (111195.0 * coslat)
        h = D(np.full(len(lo), la), lo)
        print(f"{la:.5f} " + " ".join(f"{x:6.1f}" for x in h))
    print("lon:      " + " ".join(f"{v['lon'] + k * step / (111195.0 * coslat):6.4f}"[-6:] for k in range(-n, n + 1)))
    for k, p in cfg.get("places", {}).items():
        print(f"  {k:12s} {D(np.array([p[0]]), np.array([p[1]]))[0]:7.1f} m")


if __name__ == "__main__":
    main()
