"""Denali from Reflection Pond (Wonder Lake), as a golden-age travel poster.

Run: nice uv run --with numpy --with pillow --with skia-python python denali.py
References: references/denali/notes.md; ref-1 (the broad white massif with two near-equal summit humps right of
centre, brown-violet foothills streaked with snow, a dark tundra band, a green sedge edge, the pond mirroring it all).
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, mirror, stars, render_all, cloud_mass)
from everest import facets

PEAK = load_peak("denali")
HZ = PEAK["projection"]["horizonY"]


def ymap(y):
    return 590 + (y - HZ) * 0.6


PAL = {
    "noon": dict(
        sky=[(0, "#2a5ea8"), (0.6, "#73a6d6"), (1, "#d4e4ec")],
        snow="#fbfbf6", snow_shade="#b9c6e2", rib="#6c7086", hill="#8a7286", hill2="#6e5a72", hill_snow="#e8ecf4",
        tundra="#5a5a34", tundra2="#6e4a2c", spruce="#2a3a2c", sedge="#a2b04e", bank="#7a5a30", bank2="#5e4426",
        red="#b8462c", gold="#d6a23a", lake=[(0, "#3a74b4"), (1, "#1c4a86")], tint="#1f4f8a", tint_a=0.4,
        streak="#a8cbe8", cloud="#fcfbf6", cloud_under="#cad4e6", tent="#d8662e", lamp=None, light="right"),
    "night": dict(
        sky=[(0, "#070a28"), (0.6, "#1b1e58"), (1, "#3c3c7e")],
        snow="#d6dcf6", snow_shade="#8a92c8", rib="#3c4078", hill="#2e2e62", hill2="#232352", hill_snow="#7c84bc",
        tundra="#191a3e", tundra2="#121334", spruce="#0b0c26", sedge="#2c3058", bank="#16142e", bank2="#100e26",
        red="#3a1c3a", gold="#4a3a40", lake=[(0, "#1a1f56"), (1, "#0a0d30")], tint="#0b0e30", tint_a=0.45,
        streak="#f2e2ac", cloud="#a4aadc", cloud_under="#6c72ae", tent="#ffb45a", lamp="#ffcf6a", light="right"),
    "dawn": dict(
        sky=[(0, "#2c3482"), (0.45, "#7c5ea2"), (0.8, "#eaa08a"), (1, "#f8cc90")],
        snow="#ffd8c6", snow_shade="#a99ad0", rib="#6a5078", hill="#6e5078", hill2="#54406a", hill_snow="#e8b8c0",
        tundra="#4a3a40", tundra2="#5a3432", spruce="#241e30", sedge="#8a7a4a", bank="#5e3a30", bank2="#462a28",
        red="#b0402c", gold="#d09038", lake=[(0, "#8a72aa"), (1, "#3c3e82")], tint="#3a3c7e", tint_a=0.38,
        streak="#ffd8aa", cloud="#ffd8b8", cloud_under="#c890a6", tent="#d8662e", lamp=None, light="right"),
}


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    WATER = 720.0
    s.rect(0, 0, W, WATER + 2, s.vgrad(c["sky"], 0, WATER))
    if mode == "night":
        moon = (1250, 150)
        stars(s, random.Random(23), 260, 520, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        s.circle(*moon, 120, s.rgrad([(0, "#c9c3ef", 0.35), (1, "#c9c3ef", 0)], *moon, 120))
        s.circle(*moon, 44, "#fbf3d6")
    lt = c["light"]
    mark = s.mark()

    # ---- the massif (layer 2, 28-70 km): one broad white wall, the summit humps right of centre
    raw = PEAK["layers"][2]["ridge"]
    pts = ridge_pts(raw, ymap, tol=2.0)
    base = 600
    md = path(pts + [(1600, base), (0, base)])
    s.p(md, c["snow"])
    mc = s.clip(md)
    s.add(f'<g clip-path="url(#{mc})">')
    facets(s, ridge_pts(raw, ymap, tol=9.0), base, c["snow_shade"], lt, lean=0.22)
    # shadowed basins (blue-grey) and thin dark rock ribs on the steep faces (notes: almost all white)
    rr = random.Random(4)
    sx, sy = min(pts, key=lambda p: p[1])
    for k in range(8):
        x0 = rr.uniform(sx - 260, sx + 240)
        i = min(400, max(0, int(round(x0 / 4))))
        y0 = ymap(raw[i]) + rr.uniform(14, 50)
        ln = rr.uniform(30, 110) * (1.0 if abs(x0 - sx) < 350 else 0.6)
        w = rr.uniform(2, 5)
        lean = (x0 - sx) * 0.04
        s.p(path([(x0 - w / 2, y0), (x0 + w / 2, y0), (x0 + lean + 1, y0 + ln), (x0 + lean - 1, y0 + ln * 0.92)]), c["rib"],
            'fill-opacity="0.75"')
    s.add("</g>")
    # a low cloud belt on the massif's foot, the summit clear (notes: late August)
    lc_ = 1 if lt == "right" else -1
    cloud_mass(s, 330, 474, 260, 20, 5, c["cloud"], c["cloud_under"], light=lc_, aspect=1.6)
    cloud_mass(s, 1250, 470, 200, 16, 9, c["cloud"], c["cloud_under"], light=lc_, aspect=1.6)

    # ---- foothills (layer 3): brown-violet rounded ridges streaked with snow in the gullies
    fh = ridge_pts(PEAK["layers"][3]["ridge"], ymap, tol=2.0)
    fh = [(x, y) for x, y in fh]
    fd = path(fh + [(1600, WATER + 2), (0, WATER + 2)])
    s.p(fd, c["hill"])
    fc = s.clip(fd)
    s.add(f'<g clip-path="url(#{fc})">')
    facets(s, fh, WATER, c["hill2"], lt, lean=0.5)
    hr = random.Random(7)
    for k in range(6):
        x0 = hr.uniform(40, 1560)
        i = min(len(fh) - 1, max(0, min(range(len(fh)), key=lambda j: abs(fh[j][0] - x0))))
        y0 = fh[i][1] + hr.uniform(3, 10)
        ln = hr.uniform(10, 26)
        s.p(path([(x0 - 2.5, y0), (x0 + 2.5, y0), (x0 + 0.5, y0 + ln)]), c["hill_snow"], 'fill-opacity="0.85"')
    s.add("</g>")
    # the McKinley River bar: a pale thin band seen edge-on
    s.p(path([(0, 584), (1600, 580), (1600, 587), (0, 591)]), c["hill_snow"], 'fill-opacity="0.45"')
    # ---- tundra: a dark band of dwarf birch and willow, loose groups of thin black spruce
    # (the pond mirrors only the massif and foothills, lifted so the reflection starts at the waterline, as the
    # ref-1 photograph shows it from the low bank; a plain mirror about the waterline would show mostly tundra)
    far_svg = s.since(mark)
    s.p(smooth_path([(-10, 590), (300, 586), (700, 592), (1100, 584), (1610, 590)], close=False)
        + f" L1610,{WATER + 2} L-10,{WATER + 2} Z", c["tundra"])
    s.p(smooth_path([(-10, 646), (400, 640), (900, 650), (1300, 642), (1610, 648)], close=False)
        + f" L1610,{WATER + 2} L-10,{WATER + 2} Z", c["tundra2"])
    sp = random.Random(13)
    for (x0, x1, n, yb) in [(80, 360, 9, 640), (560, 700, 5, 638), (980, 1260, 8, 642), (1400, 1560, 5, 640)]:
        for _ in range(n):
            x = sp.uniform(x0, x1)
            h = sp.uniform(14, 30)  # ~6-12 m spruce at ~3-5 km: thin spires
            y = yb + sp.uniform(-4, 8)
            s.p(path([(x - h * 0.12, y), (x, y - h), (x + h * 0.12, y)]), c["spruce"])
    # (late-August colour comes from the rust-brown near tundra band itself; separate swells read as a row of loaves)
    # the bright green sedge edge at the water (ref-1)
    s.p(path([(-10, WATER - 5)] + [(x, WATER - 6 + 1.5 * math.sin(x / 23.0)) for x in range(0, 1601, 40)]
             + [(1610, WATER - 5), (1610, WATER + 2), (-10, WATER + 2)]), c["sedge"])
    if c["lamp"]:
        # a lit tent at the Wonder Lake campground shore (designed night light)
        tx, ty = 470, WATER - 4
        s.circle(tx, ty - 10, 40, s.rgrad([(0, c["lamp"], 0.35), (1, c["lamp"], 0)], tx, ty - 10, 40))
    tx, ty = 470, WATER - 4
    s.p(path([(tx - 16, ty), (tx, ty - 18), (tx + 16, ty)]), c["tent"])
    s.p(path([(tx - 3, ty), (tx, ty - 8), (tx + 3, ty)]), c["tundra2"] if not c["lamp"] else "#fff0c0")

    # ---- the pond: the whole massif mirrored
    s.rect(0, WATER, W, H - WATER, s.vgrad(c["lake"], WATER, H))
    L = (594 + WATER + 6) / 2
    wc = s.clip(f"M0,{WATER} H{W} V{H} H0 Z")
    s.add(f'<g clip-path="url(#{wc})"><g transform="translate(0,{2 * L}) scale(1,-1)">{far_svg}</g>'
          f'<rect x="0" y="{WATER}" width="{W}" height="{H - WATER}" fill="{c["tint"]}" fill-opacity="{c["tint_a"]}"/></g>')
    s.rect(0, WATER, W, 8, c["tundra2"], 'fill-opacity="0.55"')  # the bank's own dark reflection at the edge
    rp = random.Random(9)
    for i in range(16):
        y = WATER + 14 + (i ** 1.35) * 3.2
        x0 = rp.uniform(0, 1500)
        w = rp.uniform(50, 240)
        s.rect(x0, y, w, 1.3 + i * 0.07, c["streak"], 'fill-opacity="0.3"')
    if mode == "night":
        for i in range(14):
            y = WATER + 12 + i * 10
            w = 56 - i * 1.6 + rp.uniform(-10, 10)
            s.rect(1250 - w / 2 + rp.uniform(-6, 6), y, w, 2.4, c["streak"], 'fill-opacity="0.7"')
        s.rect(466, WATER + 6, 8, 1.6, c["lamp"], 'fill-opacity="0.7"')
    # ---- near bank: a low tussocky sedge shore in the bottom-left corner with fireweed gone to seed
    bk = [(-10, 930), (180, 950), (360, 985), (470, H + 10)]
    s.p(smooth_path(bk, close=False) + f" L-10,{H + 10} Z", c["bank"])
    s.p(smooth_path([(-10, 975), (200, 990), (330, H + 10)], close=False) + f" L-10,{H + 10} Z", c["bank2"])
    gr = random.Random(31)
    for _ in range(46):
        x = gr.uniform(0, 400)
        yb = 940 + x * 0.22 + gr.uniform(4, 40)
        if yb > H:
            continue
        h = gr.uniform(16, 40)
        lean = gr.uniform(-6, 8)
        col = c["sedge"] if gr.random() < 0.6 else c["gold"]
        s.p(path([(x - 1.3, yb), (x + lean, yb - h), (x + 1.3, yb)]), col)
    for _ in range(6):  # fireweed stems with red tops (late August)
        x = gr.uniform(30, 330)
        yb = 950 + x * 0.22 + gr.uniform(10, 30)
        h = gr.uniform(50, 80)
        s.rect(x - 1, yb - h, 2, h, c["bank2"])
        s.p(smooth_path([(x - 4, yb - h + 18), (x, yb - h - 4), (x + 4, yb - h + 18)]), c["red"])
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "denali", "dawn")
    print("mean s", sum(t) / len(t))
