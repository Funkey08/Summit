"""Mount Rainier from Reflection Lakes, as a golden-age travel poster.

Run: nice uv run --with numpy --with pillow --with skia-python python rainier.py
References: references/rainier/notes.md; ref-1/ref-2 (the broad flat-topped dome above a wall of narrow conifer
spires, Gibraltar Rock and Little Tahoma the darkest masses, glaciers between rock cleavers, the lake mirroring it).
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, mirror, stars, render_all, cloud_mass)
from everest import facets

PEAK = load_peak("rainier")
HZ = PEAK["projection"]["horizonY"]


def ymap(y):
    return 600 + (y - HZ) * 0.8


# c4 (lead review: "a small band over a large forest and lake"): the dome is drawn 1.2x larger about the summit
# (same 0.96 = 0.8 x 1.2 vertical-to-horizontal ratio as before, so the true broad shape is kept), the summit moved
# to ~60% width, and the forest wall pressed down so the glaciated flanks show to the tree line.
XS, X0, DX, Y0, YS = 1.2, 880.0, 820.0, 185.0, 0.96


def dxm(x):
    return X0 + (x - DX) * XS


def dym(y):
    return Y0 + (y - 228.0) * YS


def dome_pts(raw, tol):
    return [(dxm(x), y) for x, y in ridge_pts(raw, dym, tol=tol)]


PAL = {
    "noon": dict(
        sky=[(0, "#285ca8"), (0.6, "#70a4d6"), (1, "#d6e6ee")],
        snow="#fbfbf6", snow_shade="#b8c4e0", rock="#7e7486", rock2="#5e5468", far="#8a9ac0",
        fir="#24402e", fir2="#1a3024", snag="#d8d2c2", meadow="#8a9a4a", lake=[(0, "#2e6aa8"), (1, "#163e74")],
        tint="#173f78", tint_a=0.42, streak="#a6c8e6", bank="#6e7a36", bank2="#566028", berry="#c0442c",
        lupine="#7a62b0", cloud="#fcfbf6", cloud_under="#cad4e6", lamp=None, light="right"),
    "night": dict(
        sky=[(0, "#070a28"), (0.6, "#1b1e58"), (1, "#3c3c7e")],
        snow="#d4daf6", snow_shade="#8890c6", rock="#3a3a70", rock2="#2a2a5a", far="#2e3266",
        fir="#0c0e2a", fir2="#080a20", snag="#4a4c80", meadow="#1c1e46", lake=[(0, "#181d52"), (1, "#090c2c")],
        tint="#0a0d2e", tint_a=0.45, streak="#f2e2ac", bank="#14163a", bank2="#0e1030", berry="#3a1c3a",
        lupine="#2c2856", cloud="#a2a8da", cloud_under="#6a70ac", lamp="#ffcf6a", light="right"),
    "dawn": dict(
        sky=[(0, "#2c3482"), (0.45, "#7c5ea2"), (0.8, "#eaa08a"), (1, "#f8cc90")],
        snow="#ffd6c4", snow_shade="#a898cc", rock="#8a5a6e", rock2="#64425a", far="#7c6a9e",
        fir="#241e36", fir2="#1a162a", snag="#c8a0a0", meadow="#6a5a48", lake=[(0, "#8a72aa"), (1, "#3a3c80")],
        tint="#3a3c7e", tint_a=0.38, streak="#ffd8aa", bank="#5a4438", bank2="#44322e", berry="#c8482e",
        lupine="#6a4e8a", cloud="#ffd8b8", cloud_under="#c890a6", lamp=None, light="right"),
}


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    WATER = 640.0
    s.rect(0, 0, W, WATER + 2, s.vgrad(c["sky"], 0, WATER))
    if mode == "night":
        moon = (1330, 130)
        stars(s, random.Random(29), 240, 420, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        s.circle(*moon, 120, s.rgrad([(0, "#c9c3ef", 0.35), (1, "#c9c3ef", 0)], *moon, 120))
        s.circle(*moon, 42, "#fbf3d6")
    lt = c["light"]
    mark = s.mark()

    # ---- far Tatoosh/Cascade ridges low behind the shore (layer 1)
    far = ridge_pts(PEAK["layers"][1]["ridge"], lambda y: 470 + (y - HZ) * 0.8, tol=3.0)
    s.p(path(far + [(1600, WATER + 2), (0, WATER + 2)]), c["far"])

    # ---- the dome (layer 2): snow over grey-purple andesite, glaciers tonguing down between rock cleavers
    raw = PEAK["layers"][2]["ridge"]
    pts = dome_pts(raw, 2.0)
    base = 600
    dd = path(pts + [(1910, base), (-40, base)])
    s.p(dd, c["rock"])
    dc = s.clip(dd)
    s.add(f'<g clip-path="url(#{dc})">')
    sx, sy = min(pts, key=lambda p: p[1])
    # snow above a ragged line: long glacier tongues (Nisqually, Wilson, Kautz) with rock ribs between
    r2 = random.Random(6)
    edge = []
    x = 1610.0
    while x >= -10:
        i = min(400, max(0, int(round((DX + (x - X0) / XS) / 4))))
        crest = dym(raw[i])
        line = crest + 84 + 48 * max(0.0, 1 - abs(x - sx) / 600)
        edge.append((x, line))
        gap = r2.uniform(48, 132)
        fx = x - gap * r2.uniform(0.35, 0.65)
        if r2.random() < 0.5:
            fw = r2.uniform(12, 29)
            depth = r2.uniform(48, 144) * max(0.35, 1 - abs(fx - sx) / 840)
            lean = (fx - sx) * 0.08
            edge += [(fx + fw, line + 2), (fx + fw * 0.4 + lean * 0.5, line + depth * 0.6), (fx + lean, line + depth),
                     (fx - fw * 0.4 + lean * 0.4, line + depth * 0.5), (fx - fw, line + 3)]
        else:
            fw = r2.uniform(8, 15)
            edge += [(fx + fw, line), (fx, line - r2.uniform(17, 36)), (fx - fw, line + 1)]
        x -= gap
    snow = path([(1620, -10)] + edge + [(-20, -10)])
    s.p(snow, c["snow"])
    sc = s.clip(snow)
    s.add(f'<g clip-path="url(#{sc})">')
    facets(s, dome_pts(raw, 8.0), base, c["snow_shade"], lt, lean=0.25)  # c4: shade only the snow, not the rock band
    s.add("</g>")
    # Gibraltar Rock: the dark wedge right of the summit dome; cleavers as long dark ribs
    gx = dxm(875)
    gy = dym(raw[int(round(875 / 4))])
    s.p(path([(gx - 10, gy - 5), (gx + 31, gy - 5), (gx + 55, gy + 72), (gx + 24, gy + 89), (gx - 5, gy + 48)]), c["rock2"])
    # (separate cleaver strokes read as ruler-straight scratches at this size; the snow line's rock ribs carry them)
    # Little Tahoma: the sharp dark pyramid on the right shoulder
    li = dxm(1327)
    ly = dym(raw[int(round(1327 / 4))])
    s.p(path([(li - 48, ly + 60), (li - 5, ly - 2), (li + 7, ly - 2), (li + 53, ly + 67)]), c["rock2"])
    if c["lamp"]:
        # Camp Muir's huts lit high on the snowfield left of Gibraltar Rock (~3,100 m)
        mx, my = gx - 35, gy + 132
        for dx in (0, 7, 15):
            s.circle(mx + dx, my, 8, s.rgrad([(0, c["lamp"], 0.4), (1, c["lamp"], 0)], mx + dx, my, 8))
            s.rect(mx + dx - 1.5, my - 1.5, 3, 3, c["lamp"])
    s.add("</g>")
    # a thin cloud lying on the lower flank at its real altitude (notes: a cloud on the flank)
    lc_ = 1 if lt == "right" else -1
    cloud_mass(s, 330, 452, 300, 22, 3, c["cloud"], c["cloud_under"], light=lc_, aspect=1.7)

    # ---- the forested ridge across the water (layer 3): a wall of narrow subalpine fir spires, pressed low
    near = ridge_pts(PEAK["layers"][3]["ridge"], lambda y: 486 + (y - 432) * 0.55, tol=2.0)

    def near_y(x):
        for (xa, ya), (xb, yb) in zip(near, near[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
        return near[-1][1]

    for (shift, col, hmin, hmax, seed) in [(0, "fir", 12, 34, 41), (46, "fir2", 18, 52, 42)]:
        fr = random.Random(seed)
        top = []
        x = -10.0
        while x < 1620:
            y = near_y(x) + shift + (WATER - 30 - near_y(x) - shift) * (0.0 if shift == 0 else 0.6)
            step = fr.uniform(6, 15)
            top.append((x, y - fr.uniform(0, 4)))
            top.append((x + step * 0.5, y - fr.uniform(hmin, hmax)))
            x += step
        s.p(path(top + [(1620, WATER + 2), (-10, WATER + 2)]), c[col])
    # (white snags were dropped: at this size they read as stray vertical lines)
    # the thin far-shore meadow at the water
    s.p(path([(-10, WATER - 6)] + [(x, WATER - 7 + 1.5 * math.sin(x / 31.0)) for x in range(0, 1601, 40)]
             + [(1610, WATER - 6), (1610, WATER + 2), (-10, WATER + 2)]), c["meadow"])

    # ---- the lake mirrors the forest and the mountain
    s.rect(0, WATER, W, H - WATER, s.vgrad(c["lake"], WATER, H))
    mirror(s, mark, WATER, c["tint"], c["tint_a"])
    rp = random.Random(9)
    for i in range(18):
        y = WATER + 12 + (i ** 1.35) * 3.4
        x0 = rp.uniform(0, 1500)
        w = rp.uniform(50, 240)
        s.rect(x0, y, w, 1.3 + i * 0.07, c["streak"], 'fill-opacity="0.3"')
    if mode == "night":
        for i in range(16):
            y = WATER + 12 + i * 10
            w = 56 - i * 1.5 + rp.uniform(-10, 10)
            s.rect(1300 - w / 2 + rp.uniform(-6, 6), y, w, 2.4, c["streak"], 'fill-opacity="0.7"')

    # ---- near bank: a meadow strip with huckleberry turning red, lupine, and one small subalpine fir
    bk = [(-10, 948), (400, 962), (900, 972), (1300, 962), (1610, 948)]
    s.p(smooth_path(bk, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["bank"])
    s.p(smooth_path([(-10, 985), (600, 996), (1200, 992), (1610, 980)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z",
        c["bank2"])
    hb = random.Random(33)

    def bank_y(x):
        for (xa, ya), (xb, yb) in zip(bk, bk[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / (xb - xa)
        return bk[-1][1]
    for (x0, x1) in [(60, 330), (1010, 1150), (1380, 1560)]:  # huckleberry thickets in three patches
        x = x0
        while x < x1:
            w = hb.uniform(30, 80)
            y = bank_y(x) + hb.uniform(8, 22)
            h = w * hb.uniform(0.3, 0.55)
            s.p(smooth_path([(x - w / 2, y), (x - w * 0.3, y - h * 0.8), (x, y - h), (x + w * 0.3, y - h * 0.75), (x + w / 2, y)]),
                c["berry"])
            x += w * hb.uniform(0.35, 0.6)
    for _ in range(26):  # lupine spikes
        x = hb.uniform(420, 940)
        y = bank_y(x) + hb.uniform(6, 30)
        h = hb.uniform(16, 30)
        s.p(smooth_path([(x - 3, y), (x - 2.5, y - h * 0.7), (x, y - h), (x + 2.5, y - h * 0.7), (x + 3, y)]), c["lupine"])
    # one young subalpine fir on the bank at the right (a narrow spire, ~4 m at ~25 m away)
    fx, fy = 1480, bank_y(1480) + 8
    s.p(path([(fx - 34, fy), (fx - 6, fy - 120), (fx, fy - 150), (fx + 6, fy - 120), (fx + 34, fy)]), c["fir2"])
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "rainier", "dawn")
    print("mean s", sum(t) / len(t))
