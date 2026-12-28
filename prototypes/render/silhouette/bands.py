"""Ray-cast many distance bands (Firewatch-style depth layers) from the cached DEM.

    cd prototypes/render/silhouette
    nice uv run --with numpy --with pillow --with tifffile --with imagecodecs --with pyproj python bands.py fuji

Uses the peak's app projection (extension/data/mountains/<id>.json) so the bands line up with the
app's ridges, and tools/mountains (dem, scene.raycast) for the elevation model. For every band it
writes the ridge (401 samples, far to near) and, per screen pixel of that band's visible ground
(1 frame px wide, 0.5 frame px tall), the ground normal and a snow flag. Snow follows the terrain:
an altitude line lowered in gullies (concave ground) and raised on ribs (convex ground), and never on
rock steeper than slope_max. Output: SCRATCH/<id>-bands.json + <id>-bands.npz.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools", "mountains"))

import dem as demmod  # noqa: E402
import scene  # noqa: E402
from build import fan_bbox, find_summit  # noqa: E402
from geo import destination, elevation_angle, inverse  # noqa: E402
from peaks import PEAKS  # noqa: E402

SCRATCH = "/Users/fmava/.hermes/cache/scratch/summit-night/F-silhouette"
RY = 2                              # map rows per frame px

# distance bands (km, near to far); the summit's band is wide enough to hold the whole massif
CFG = {
    "fuji": dict(bands=[0.3, 1.2, 2.5, 4.5, 7.0, 10.0, 30.0, 38.0, 48.0, 62.0, 80.0, 110.0],
                 snow=dict(line=2650, amp=60, wl=900, curv_m=55.0, slope_max=42, slope_m=20)),
    "matterhorn": dict(bands=[0.1, 1.4, 3.2, 5.0, 13.0, 17.0, 22.0, 30.0, 42.0, 60.0],
                       snow=dict(line=3250, amp=120, wl=900, curv_m=45.0, slope_max=52, slope_m=22)),
    # cycle 5: view turned east (azimuth 6) so Mawenzi stands in frame right of Kibo, and the data's
    # vertical stretch (pxPerDegY/X 1.32) cut to 1.1 so Kibo reads as the broad flat dome seen from Moshi
    "kilimanjaro": dict(bands=[0.2, 1.0, 2.5, 5.0, 9.0, 15.0, 45.0, 60.0, 80.0, 100.0],
                        proj=dict(azimuth=6.0, pxPerDegY=31.43),
                        snow=dict(line=5300, amp=90, wl=1200, curv_m=60.0, slope_max=45, slope_m=15)),
    "everest": dict(bands=[0.1, 0.8, 2.0, 3.5, 5.5, 8.0, 16.0, 25.0, 40.0, 70.0, 100.0],
                    snow=dict(line=5500, amp=0, wl=1200, curv_m=6.0, slope_max=43, slope_m=14,
                              slope_sc=400.0, curv_clip=60.0)),
    "ama-dablam": dict(bands=[0.1, 0.6, 1.5, 3.0, 5.0, 7.5, 13.5, 20.0, 35.0, 60.0, 90.0],
                       snow=dict(line=5000, amp=0, wl=1200, curv_m=6.0, slope_max=55, slope_m=6,
                                 slope_sc=300.0, curv_clip=60.0)),
    # cycle 5: Table Mountain from Bloubergstrand across Table Bay; the data's 1.83 vertical stretch cut to 1.18
    "table-mountain": dict(bands=[0.1, 3.0, 8.0, 12.0, 14.5, 24.0, 35.0, 50.0, 80.0],
                           proj=dict(pxPerDegY=70.0),
                           snow=dict(line=9000, amp=0, wl=1200, curv_m=0.0, slope_max=90, slope_m=0)),
    # eve c3: Half Dome from Glacier Point (4 km), summer: no snow; Clouds Rest in the band behind
    "half-dome": dict(bands=[0.05, 0.4, 1.0, 2.0, 3.0, 5.5, 9.0, 15.0, 30.0, 60.0],
                      snow=dict(line=9000, amp=0, wl=1200, curv_m=0.0, slope_max=90, slope_m=0)),
    # eve c3: Denali from Reflection Pond (46 km): a broad snow wall over brown foothills, late-August snow line
    "denali": dict(bands=[0.05, 0.5, 2.0, 5.0, 9.0, 15.0, 25.0, 36.0, 55.0, 75.0, 100.0],
                   snow=dict(line=2300, amp=120, wl=1500, curv_m=6.0, slope_max=60, slope_m=6,
                             slope_sc=400.0, curv_clip=60.0)),
    # eve c3: Rainier from Reflection Lakes (9.6 km): glaciers to about 2000 m, the lake mirrors the south side
    "rainier": dict(bands=[0.05, 0.3, 1.0, 2.5, 4.5, 7.0, 13.0, 20.0, 35.0, 60.0],
                    snow=dict(line=2150, amp=120, wl=1200, curv_m=6.0, slope_max=52, slope_m=6,
                              slope_sc=300.0, curv_clip=60.0)),
}


def main(pid):
    pk = PEAKS[pid]
    cf = CFG[pid]
    with open(os.path.join(REPO, "extension", "data", "mountains", f"{pid}.json")) as f:
        data = json.load(f)
    pj = {**data["projection"], **cf.get("proj", {})}
    view = dict(pk["view"])
    bands_m = [b * 1000.0 for b in cf["bands"]]
    az_s0, d_s0 = inverse(view["lat"], view["lon"], pk["lat"], pk["lon"])
    bbox = fan_bbox(view, float(az_s0), pj["fov"] + 8, bands_m[-1])
    D = demmod.build(pk["dem"], bbox, log=print)
    s_lat, s_lon, s_h = find_summit(D, pk["lat"], pk["lon"], pk.get("summit_search_m", 180.0))
    deficit = pk["elevation"] - s_h
    if abs(deficit) > 8.0 and pk.get("lift", True):
        lift = demmod.Lift(s_lat, s_lon, deficit, pk.get("lift_sigma", 90.0))
        D.lifts.append(lift)
        for _ in range(6):
            s_lat, s_lon, s_h = find_summit(D, s_lat, s_lon, 150.0, 3.0)
            if abs(pk["elevation"] - s_h) < 1.0:
                break
            lift.amount += pk["elevation"] - s_h
    g0 = float(D(np.array([view["lat"]]), np.array([view["lon"]]))[0])
    w = pk.get("water")
    if w is not None:
        wp = w.get("probe") or (view["lat"], view["lon"])
        g0 = max(g0, float(D(np.array([wp[0]]), np.array([wp[1]]))[0]))
    h0 = view.get("ground", g0) + view.get("eye", 2.0)
    proj = scene.Projection(pj["azimuth"], pj["fov"], pj["pxPerDegY"], pj["horizonY"])
    _, d_s = inverse(view["lat"], view["lon"], s_lat, s_lon)
    pb = int(np.searchsorted(bands_m, float(d_s)) - 1)
    print(f"{pid}: summit {s_h:.0f} m at {float(d_s) / 1000:.1f} km, band {pb}, eye {h0:.0f} m")
    fine = (max(bands_m[pb], float(d_s) - 4000), min(bands_m[pb + 1], float(d_s) + 3000), 10.0)
    rc = scene.raycast(D, view["lat"], view["lon"], h0, proj, bands_m, step_min=10.0, step_frac=0.0015,
                       fine=fine, soft=0.2, split_mode="global", peak_band=None, log=print)
    nb = len(bands_m) - 1
    ang, hh, d, splits = rc["ang"], rc["h"], rc["d"], rc["splits"]
    nc = ang.shape[0]
    xs = np.arange(nc) - 1.5
    az = proj.az_of_x(xs)
    nrow = int(scene.FRAME_H * RY)
    ry = (np.arange(nrow) + 0.5) / RY
    sn = cf["snow"]
    rng = np.random.default_rng(5)
    th = rng.uniform(0, 2 * math.pi, 5)
    kk = 2 * math.pi / (sn["wl"] * rng.uniform(0.6, 1.6, 5))
    ph = rng.uniform(0, 2 * math.pi, 5)
    from geo import local_xy
    N = np.zeros((nb, 3, nrow, nc), np.int8)
    SN = np.zeros((nb, nrow, nc), np.uint8)
    layers = []
    for b in range(nb):
        ysub = proj.y(rc["best"][b])
        layers.append({"km": [cf["bands"][b], cf["bands"][b + 1]],
                       "ridge": [round(float(v), 1) for v in np.clip(scene.pool_ridge(ysub), 0, scene.FRAME_H)]})
        cols, sams = [], []
        for c in range(nc):
            j0, j1 = int(splits[b][c]), int(splits[b + 1][c])
            ap = ang[c, j0:j1]
            if len(ap) == 0:
                continue
            runmax = np.maximum.accumulate(ap)
            vis = np.nonzero(ap >= runmax - 1e-6)[0]
            cols.append(np.full(len(vis), c))
            sams.append(j0 + vis)
        cols = np.concatenate(cols)
        sams = np.concatenate(sams)
        la, lo = destination(view["lat"], view["lon"], az[cols], d[sams])
        hp = hh[cols, sams].astype(np.float64)
        sc = max(25.0, 0.0012 * float(np.median(d[sams])))        # normal scale grows with distance
        dl = sc / 111195.0
        dn = dl / np.cos(np.radians(la))
        he, hw = D(la, lo + dn), D(la, lo - dn)
        hn, hs = D(la + dl, lo), D(la - dl, lo)
        gx, gy = (he - hw) / (2 * sc), (hn - hs) / (2 * sc)
        nz = 1.0 / np.sqrt(1 + gx * gx + gy * gy)
        nx, ny = -gx * nz, -gy * nz                                 # east, north, up
        slope = np.degrees(np.arctan(np.hypot(gx, gy)))
        # curvature at a wider scale: positive in gullies (neighbours higher than the point)
        s2 = 3 * sc
        d2 = s2 / 111195.0
        n2 = d2 / np.cos(np.radians(la))
        curv = (D(la, lo + n2) + D(la, lo - n2) + D(la + d2, lo) + D(la - d2, lo)) / 4 - hp
        if sn.get("slope_sc"):
            # snow decided on terrain smoothed over a few hundred metres: one slope per face, not per pixel
            # (per-pixel slope gave a camouflage pattern on Everest's nearer range)
            s3 = float(sn["slope_sc"])
            d3 = s3 / 111195.0
            n3 = d3 / np.cos(np.radians(la))
            hE, hW, hN, hS = D(la, lo + n3), D(la, lo - n3), D(la + d3, lo), D(la - d3, lo)
            slope = np.degrees(np.arctan(np.hypot((hE - hW) / (2 * s3), (hN - hS) / (2 * s3))))
            curv = (hE + hW + hN + hS) / 4 - hp
            curv = curv * (8.0 / sn.get("curv_clip", 8.0))      # rescale so the +-8 clip below stays meaningful
            del hE, hW, hN, hS
        x, y = local_xy(la, lo, s_lat, s_lon)
        noise = sum(np.sin(k * (x * math.cos(t) + y * math.sin(t)) + p) for t, k, p in zip(th, kk, ph)) / 1.58
        line = sn["line"] + sn["amp"] * noise - sn["curv_m"] * np.clip(curv, -8, 8) \
            + np.clip(slope - 28, 0, None) * sn["slope_m"]
        snow = (hp > line) & (slope < sn["slope_max"])
        yv = proj.y(ang[cols, sams])
        bounds = np.searchsorted(cols, np.arange(nc + 1))
        for c in range(nc):
            a0, a1 = bounds[c], bounds[c + 1]
            if a1 <= a0:
                continue
            yy = yv[a0:a1][::-1]                    # increasing y (far/top first)
            k = np.searchsorted(yy, ry, side="right") - 1     # last sample at or above the row
            ok = k >= 0
            src = a1 - 1 - k[ok]
            N[b, 0, ok, c] = np.round(nx[src] * 127).astype(np.int8)
            N[b, 1, ok, c] = np.round(ny[src] * 127).astype(np.int8)
            N[b, 2, ok, c] = np.round(nz[src] * 127).astype(np.int8)
            SN[b, ok, c] = 1 + snow[src]
        print(f"  band {b} {cf['bands'][b]}-{cf['bands'][b + 1]} km: {len(cols)} visible samples, "
              f"snow {snow.mean():.2f}")
    os.makedirs(SCRATCH, exist_ok=True)
    out = {"id": pid, "projection": pj, "peakLayer": nb - 1 - pb, "layers": layers[::-1],
           "summit": {"x": float(proj.x(az_s0)), "y": float(proj.y(elevation_angle(s_h, float(d_s), h0)))},
           "rows_per_px": RY}
    if cf.get("proj"):
        out["proj_override"] = True
    with open(os.path.join(SCRATCH, f"{pid}-bands.json"), "w") as f:
        json.dump(out, f)
    np.savez_compressed(os.path.join(SCRATCH, f"{pid}-bands.npz"), N=N[::-1], SN=SN[::-1])
    print("wrote", os.path.join(SCRATCH, f"{pid}-bands.json"))


if __name__ == "__main__":
    for p in sys.argv[1:]:
        main(p)
