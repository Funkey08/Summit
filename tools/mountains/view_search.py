"""Viewpoint search: score candidate observer positions for a peak by how much of
its trail is in line of sight and inside the design frame under the schema's
layout limits (horizon >= 600, summit <= 320, exaggeration >= 1).

    uv run --with numpy --with pillow --with tifffile --with imagecodecs --with pyproj \
        python view_search.py half-dome 37.70 -119.64 37.78 -119.50 24
"""
import math
import sys

import numpy as np

import dem as demmod
import scene
import trail
from build import build_trail_geometry
from geo import elevation_angle, inverse
from peaks import PEAKS


def main():
    pid = sys.argv[1]
    S, W, N, E = (float(v) for v in sys.argv[2:6])
    n = int(sys.argv[6]) if len(sys.argv) > 6 else 20
    cfg = PEAKS[pid]
    D = demmod.build(cfg["dem"], (S - 0.05, W - 0.07, N + 0.05, E + 0.07), log=lambda *a: None)
    lat, lon, kinds, _ = build_trail_geometry(cfg, cfg.get("places", {}))
    lat, lon = trail.densify(lat, lon, 25.0)
    h = D(lat, lon)
    _, seg = inverse(lat[:-1], lon[:-1], lat[1:], lon[1:])
    w = np.concatenate([[0], seg])
    w = w / w.sum()
    s_h = cfg["elevation"]
    rows = []
    for la in np.linspace(S, N, n):
        for lo in np.linspace(W, E, n):
            g = float(D(np.array([la]), np.array([lo]))[0])
            h0 = g + 2.0
            az_s, d_s = inverse(la, lo, cfg["lat"], cfg["lon"])
            if d_s < 2500 or d_s > 25000:
                continue
            a_s = float(elevation_angle(s_h, d_s, h0))
            if a_s < 3 or a_s > 22:
                continue
            vis_s = scene.visibility(D, la, lo, h0, np.array([cfg["lat"]]), np.array([cfg["lon"]]), np.array([s_h]))[0]
            if not vis_s:
                continue
            ppy = (600 - 320) / a_s                  # smallest vertical scale the layout allows
            az, d = inverse(la, lo, lat, lon)
            ang = elevation_angle(h, d, h0)
            rel = (az - float(az_s) + 180) % 360 - 180
            span = float(np.percentile(rel, 98) - np.percentile(rel, 2))
            # wide enough for the trail, within exaggeration 1.0 .. 2.2
            fov = min(max(span * 1.15, 1600 / ppy * 1.0), 1600 / ppy * 2.2, 90.0)
            # centre the frame on the trail's azimuth span, summit inside 560..1040
            lo_r, hi_r = np.percentile(rel, 2), np.percentile(rel, 98)
            c = (lo_r + hi_r) / 2
            c = min(max(c, -(1040 - 800) / (1600 / fov)), (800 - 560) / (1600 / fov))
            x = 800 + (rel - c) * 1600 / fov
            y = 600 - ang * ppy
            inside = (x >= 0) & (x <= 1600) & (y >= 0) & (y <= 900)
            vis = scene.visibility(D, la, lo, h0, lat, lon, h)
            score_vis = float(np.sum(w * vis))
            score_in = float(np.sum(w * inside))
            rows.append((score_vis * score_in, score_vis, score_in, la, lo, g, d_s / 1000, a_s, fov))
    rows.sort(reverse=True)
    print("score  visible  inframe   lat       lon        ground  dist  angle  fov")
    for r in rows[:25]:
        print(f"{r[0]:.2f}   {r[1]:.2f}     {r[2]:.2f}   {r[3]:.5f} {r[4]:.5f}  {r[5]:6.0f}  {r[6]:4.1f}  {r[7]:4.1f}  {r[8]:4.0f}")


if __name__ == "__main__":
    main()
