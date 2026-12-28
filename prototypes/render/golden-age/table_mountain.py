"""Table Mountain from Bloubergstrand, across Table Bay, as a golden-age travel poster.

Run: nice uv run --with numpy --with pillow --with skia-python python table_mountain.py
References: references/table-mountain/notes.md, ref-1/ref-2 (the long flat table, Devil's Peak left, Lion's Head
right, the pale city ribbon at the waterline, breakers on a cream beach).
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, stars, render_all, cumulus, moon_path)

PEAK = load_peak("table-mountain")
HZ = PEAK["projection"]["horizonY"]
SEA = 640.0


def ymap(y):
    # the data frame stretches this low, wide massif ~1.8x vertically (notes: 373 px vs ~205 px true);
    # 0.72 brings the table back to about 1.3x true height, enough to carry the poster but still wide and low
    return SEA + (y - HZ) * 0.72


PAL = {
    "noon": dict(
        sky=[(0, "#1f56b0"), (0.6, "#4d8bd2"), (1, "#bcd6ea")],
        rock="#8f9cc0", rock_lit="#a9b4d2", rock_dark="#6e7aa4", slope="#5c6a86", slope2="#4c5a76",
        cloth="#fbfaf4", cloth_under="#d6dcee", city="#e8e2d4", city2="#c8c0b0", tower="#d8d4cc",
        sea=[(0, "#1d4f9a"), (0.5, "#2d74a8"), (1, "#3aa3a8")], cap="#ffffff", sand="#efe3c8", sand2="#d9c6a0",
        wet="#b8a888", rockb="#2a2a34", dune="#8a8a62", restio="#5a5a3a", win=None, light="right"),
    "night": dict(
        sky=[(0, "#070a26"), (0.6, "#1a1c56"), (1, "#34347a")],
        rock="#3c4282", rock_lit="#8d93c6", rock_dark="#2c306a", slope="#1c1e46", slope2="#16183c",
        cloth="#5a5e9c", cloth_under="#3a3c78", city="#2a2a56", city2="#20204a", tower="#2c2c5a",
        sea=[(0, "#121648"), (0.5, "#16205a"), (1, "#1a2a66")], cap="#7880c0", sand="#3a3868", sand2="#2c2a58",
        wet="#22204a", rockb="#0c0c22", dune="#1c1c40", restio="#121232", win="#ffcf6a", light="right"),
    "dusk": dict(
        sky=[(0, "#2a3282"), (0.45, "#7a62a4"), (0.8, "#e8a090"), (1, "#f6cc94")],
        rock="#c88a98", rock_lit="#e8aab0", rock_dark="#8c6a8c", slope="#5a4a6e", slope2="#4a3e60",
        cloth="#ffe4d0", cloth_under="#d8a8b8", city="#f0d0b8", city2="#c8a0a0", tower="#e8c4b0",
        sea=[(0, "#4a4a8c"), (0.5, "#6a5a98"), (1, "#8a74a4")], cap="#ffe8dc", sand="#f0d0b0", sand2="#d0a88c",
        wet="#a8888c", rockb="#2a2030", dune="#6a5a5a", restio="#4a3a40", win="#ffd27a", light="right"),
}


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    s.rect(0, 0, W, SEA + 2, s.vgrad(c["sky"], 0, SEA))
    if mode == "night":
        moon = (1240, 150)
        stars(s, random.Random(16), 280, 500, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        s.circle(*moon, 120, s.rgrad([(0, "#c9c3ef", 0.35), (1, "#c9c3ef", 0)], *moon, 120))
        s.circle(*moon, 44, "#fbf3d6")
    # (c12: the two small fair-weather clouds over the bay were removed: as lobed cumulus they read as cartoon
    # puffs and as smooth outlines as floating lenses; the sky stays open around the tablecloth)

    # ---- the massif (layer 2): Devil's Peak, the front table, Kloof Nek, Lion's Head
    ridge = PEAK["layers"][2]["ridge"]
    pts = ridge_pts(ridge, ymap, tol=1.5)
    md = path(pts + [(1600, SEA + 4), (0, SEA + 4)])
    s.p(md, c["rock"])
    mc = s.clip(md)
    s.add(f'<g clip-path="url(#{mc})">')
    top = min(y for _, y in pts)
    # front-table cliff band: pale sandstone, with horizontal bedding bands and vertical buttresses
    cliff_lo = top + 62
    # the cliff band follows the skyline (offset down), its foot ragged where the talus starts
    cr_ = random.Random(3)
    band_top = [(x, y - 5) for x, y in pts if 360 <= x <= 1150]
    band_bot = []
    for x, y in band_top[::-1]:
        e = min(1.0, (x - 360) / 90, (1150 - x) / 90)
        band_bot.append((x, y + 5 + max(0.0, e) * (cliff_lo - top) * cr_.uniform(0.8, 1.15)))
    s.p(path(band_top + band_bot), c["rock_lit"])
    br = random.Random(5)
    # buttresses: a few broad shaded gullies of uneven width and depth (not a ruled grid)
    x = 400
    while x < 1110:
        w = br.uniform(10, 26)
        d = br.uniform(0.5, 1.0) * (cliff_lo - top)
        s.p(path([(x, top + 4), (x + w * 0.4, top + 2), (x + w, top + d), (x + w * 0.3, top + d + 6)]), c["rock"])
        x += br.uniform(50, 110)
    # one bedding ledge across the face
    pass  # (bedding ledge dropped: a ruled line across the face read as a draft mark)
    # Platteklip Gorge: the notch in the centre-right of the face
    s.p(path([(905, top - 2), (918, top - 2), (930, cliff_lo + 20), (898, cliff_lo + 20)]), c["rock_dark"])
    # Devil's Peak's shaded west flank and Lion's Head's shaded east flank (light from the north-west, right)
    s.p(path([(0, SEA), (250, top + 40), (270, top + 40), (330, SEA)]), c["rock_dark"])
    s.p(path([(1440, SEA), (1500, ymap(426) - 2), (1520, ymap(426) + 12), (1470, SEA)]), c["rock_dark"])
    # lower slopes: fynbos and pine, darker, with a scalloped top line
    sl = [(x, cliff_lo + 70 - 0.012 * abs(x - 760) * 2 + 7 * math.sin(x / 31.0) + 4 * math.sin(x / 9.0)) for x in range(-20, 1641, 14)]
    s.p(path(sl + [(1640, SEA + 4), (-20, SEA + 4)]), c["slope"])
    sl2 = [(x, SEA - 28 + 4 * math.sin(x / 17.0)) for x in range(-20, 1641, 14)]
    s.p(path(sl2 + [(1640, SEA + 4), (-20, SEA + 4)]), c["slope2"])
    if mode == "night":
        # the floodlit front face: a pale wash on the cliffs
        s.p(path(band_top + band_bot), s.vgrad([(0, "#c8ccf0"), (1, "#5a5e9c")], top, cliff_lo + 40), 'fill-opacity="0.75"')
    s.add("</g>")

    # ---- the tablecloth (noon and dusk): a flat white sheet on the plateau spilling over the front edge in
    # lobes that thin out halfway down the cliffs
    if mode != "night":
        x0, x1 = 470, 1090
        g = random.Random(9)

        def ry(x):
            for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
                if xa <= x <= xb:
                    return ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
            return pts[-1][1]
        # the sheet hugs the true skyline: a low mound over the plateau, tapering to nothing at both ends,
        # and a spill of broad rounded tongues down the face that also taper at the ends (no cut edges)
        xs = [x0 + (x1 - x0) * k / 40 for k in range(41)]
        env = [math.sin(math.pi * k / 40) ** 0.5 for k in range(41)]
        sheet = [(x, ry(x) + 2 - 16 * e) for x, e in zip(xs, env)]
        for depth, op in [(1.0, 0.45), (0.55, 1.0)]:
            lob = []
            ph = g.uniform(0, 6)
            for x, e in list(zip(xs, env))[::-1]:
                wave = 0.55 + 0.45 * math.cos((x - x0) / 34.0 + ph) + 0.15 * math.sin((x - x0) / 11.0)
                lob.append((x, ry(x) + 3 + 52 * depth * e * max(0.15, wave)))
            s.p(smooth_path(sheet + lob), c["cloth"], f'fill-opacity="{op}"')

    # ---- the city ribbon at the waterline: harbour cranes left, the CBD towers, Green Point stadium right
    s.p(path([(80, SEA - 6)] + [(x, SEA - 8 - 2 * math.sin(x / 11.0)) for x in range(100, 1560, 20)] + [(1580, SEA - 4), (1580, SEA + 2), (80, SEA + 2)]), c["city2"])
    tr = random.Random(12)
    for k in range(40):  # (eve c4: the old speckle boxes keep their draws so later items stay put, drawn nowhere)
        x = tr.uniform(120, 1540)
        h = tr.uniform(3, 7)
        w = tr.uniform(5, 12)
    # CBD: 60-139 m towers at ~13 km -> ~0.3-0.6 deg -> 23-47 px at this scale (x0.72); eve c4: a little taller and
    # standing behind the waterfront row, so the city reads as a city at app size
    for k in range(14):
        x = 700 + k * 11 + tr.uniform(-3, 3)
        h = tr.uniform(14, 34) * (1 - abs(k - 7) / 12) * 1.35
        w = tr.uniform(6, 10)
        s.rect(x, SEA - 4 - h, w, h + 4, c["tower"])
        s.rect(x + w * 0.62, SEA - 4 - h, w * 0.38, h + 4, c["city2"])
        if c["win"]:
            for r_ in range(int(h // 4)):
                if tr.random() < 0.6:
                    s.rect(x + 1.5, SEA - h + r_ * 4, w - 3, 1.4, c["win"])
    # eve c4 (lead: the city was a thin pale speckle line): one calm band of flat facades along the whole shore, a
    # few tones, rising gently into the City Bowl behind the CBD; shade sides one step darker
    fr_ = random.Random(44)
    x = 96.0
    while x < 1560:
        w = fr_.uniform(10, 24)
        h = 7 + 6 * fr_.random() + (9 * math.exp(-((x - 760) / 220.0) ** 2))
        col = fr_.choice([c["city"], c["city"], c["tower"]])
        s.rect(x, SEA - 6 - h, w, h + 8, col)
        s.rect(x + w * 0.7, SEA - 6 - h, w * 0.3, h + 8, c["city2"])
        if c["win"] and fr_.random() < 0.7:
            s.rect(x + 2, SEA - 6 - h * 0.6, w * 0.5, 1.4, c["win"])
        x += w + (fr_.uniform(0, 8) if fr_.random() < 0.3 else 0)
    # harbour cranes (booms up)
    for k in range(3):
        x = 420 + k * 22
        s.add(f'<path d="M{x},{SEA - 2} L{x},{SEA - 26} L{x + 8},{SEA - 40} M{x - 4},{SEA - 24} L{x + 10},{SEA - 24}" '
              f'stroke="{c["city2"] if mode != "night" else c["tower"]}" stroke-width="1.6" fill="none"/>')
    # Cape Town Stadium: a pale lantern bowl
    s.p(smooth_path([(1230, SEA - 2), (1236, SEA - 14), (1262, SEA - 17), (1288, SEA - 14), (1294, SEA - 2)]), c["tower"])
    if c["win"]:
        # the lit city: a band of warm points along the shore and up the City Bowl
        lr = random.Random(21)
        for k in range(260):
            x = lr.uniform(100, 1560)
            y = SEA - lr.uniform(1, 12) - (lr.uniform(0, 26) if 560 < x < 1100 else 0)
            s.circle(x, y, lr.choice([0.8, 1.0, 1.3]), c["win"], f'fill-opacity="{lr.uniform(0.6, 1):.2f}"')

    # ---- Table Bay: deep blue to turquoise, flat bars of chop, whitecaps; anchored ships on the horizon
    s.rect(0, SEA, W, H - SEA, s.vgrad(c["sea"], SEA, 900))
    sr = random.Random(7)
    for i in range(26):
        y = SEA + 8 + (i ** 1.4) * 2.4
        x0 = sr.uniform(-40, 1560)
        w = sr.uniform(30, 160) * (1 + i / 14)
        s.rect(x0, y, w, 1.2 + i * 0.07, c["cap"], 'fill-opacity="0.22"')
    for k in range(3):  # bulk carriers at anchor
        x = [260, 1080, 1420][k]
        s.p(path([(x, SEA + 9), (x + 44, SEA + 9), (x + 40, SEA + 14), (x + 4, SEA + 14)]), c["rockb"])
        s.rect(x + 34, SEA + 3, 7, 6, c["rockb"])
    if mode == "night":
        moon_path(s, 1240, SEA + 6, SEA + 186, 26, 84, "#f3e3ae", 0.6, random.Random(93))
        for i in range(30):  # city lights trembling in the bay
            xw = sr.uniform(120, 1540)
            s.rect(xw, SEA + 3 + sr.uniform(0, 14), sr.uniform(2, 5), 1.3, c["win"], 'fill-opacity="0.5"')

    # ---- breakers: three crisp white lines of surf, each a wave crest with a foam skirt
    # eve c4 (a travel poster is full of life): Blouberg's kitesurfers on the bay -- a crescent kite (thick arc, not
    # a dome) on two fine lines over a small rider on a board, bigger nearer
    if mode != "night":
        for (kx, ky, sc_, kc) in [(330, 800, 1.5, "#d8402e"), (660, 772, 1.1, "#f2b632"), (1020, 806, 1.6, "#1f8a8a"),
                                  (1340, 780, 1.2, "#e0702a")]:
            ax, ay = kx + 30 * sc_, ky - 72 * sc_
            s.add(f'<path d="M{ax - 28 * sc_:.1f},{ay + 10 * sc_:.1f} Q{ax:.1f},{ay - 20 * sc_:.1f} {ax + 28 * sc_:.1f},{ay + 10 * sc_:.1f}" '
                  f'stroke="{kc}" stroke-width="{7 * sc_:.1f}" fill="none" stroke-linecap="round"/>')
            for ex in (-26, 26):
                s.add(f'<path d="M{ax + ex * sc_:.1f},{ay + 12 * sc_:.1f} L{kx + 2:.1f},{ky - 14 * sc_:.1f}" '
                      f'stroke="#2a2a3a" stroke-width="0.7" stroke-opacity="0.6"/>')
            s.p(path([(kx - 10 * sc_, ky), (kx + 12 * sc_, ky), (kx + 9 * sc_, ky + 3 * sc_), (kx - 8 * sc_, ky + 3 * sc_)]), "#2a2a3a")
            s.p(path([(kx - 3 * sc_, ky), (kx - 2 * sc_, ky - 16 * sc_), (kx + 4 * sc_, ky - 16 * sc_), (kx + 4 * sc_, ky)]), "#1e2030")
            s.circle(kx + 1 * sc_, ky - 19 * sc_, 3 * sc_, "#1e2030")
            s.p(smooth_path([(kx - 18 * sc_, ky + 3 * sc_), (kx - 4 * sc_, ky + 1), (kx + 6 * sc_, ky + 4 * sc_), (kx - 6 * sc_, ky + 6 * sc_)]),
                c["cap"], 'fill-opacity="0.8"')  # spray off the board's tail
    for k, (yb, amp, a) in enumerate([(820, 5, 0.9), (865, 7, 0.95), (905, 6, 1.0)]):
        g = random.Random(30 + k)
        topl = [(x, yb + amp * math.sin(x / 70.0 + k) + g.uniform(-2, 2)) for x in range(-20, 1641, 40)]
        botl = [(x, y + 6 + g.uniform(0, 6)) for x, y in topl][::-1]
        s.p(smooth_path(topl + botl), c["cap"], f'fill-opacity="{a}"')

    # ---- the beach: wet sand, cream dry sand, black shale rocks in the foam, a dune with restios at left
    s.p(smooth_path([(-10, 935), (500, 942), (1000, 948), (1610, 940)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["wet"])
    s.p(smooth_path([(-10, 950), (500, 958), (1000, 966), (1610, 958)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["sand"])
    s.p(smooth_path([(-10, 1000), (700, 1006), (1610, 990)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["sand2"])
    for (bx, by, r) in [(1180, 930, 26), (1222, 936, 16), (1150, 938, 12)]:
        s.p(path([(bx - r * 1.3, by + 4), (bx - r * 0.8, by - r * 0.6), (bx, by - r * 0.8), (bx + r * 0.9, by - r * 0.3),
                  (bx + r * 1.3, by + 4)]), c["rockb"])
        s.p(smooth_path([(bx - r * 1.6, by + 4), (bx, by - 1), (bx + r * 1.6, by + 4), (bx, by + 8)]), c["cap"], 'fill-opacity="0.9"')
    s.p(smooth_path([(-10, 900), (120, 912), (260, 950), (330, H + 10)], close=False) + f" L-10,{H + 10} Z", c["dune"])
    rg = random.Random(41)
    for k in range(40):
        x = rg.uniform(-10, 240)
        yb = 930 + (x + 10) * 0.12 + rg.uniform(10, 90)
        h = rg.uniform(20, 46)
        lean = rg.uniform(-6, 6)
        s.p(path([(x - 1.4, yb), (x + lean, yb - h), (x + 1.4, yb)]), c["restio"])
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "table-mountain", "dusk")
    print("mean s", sum(t) / len(t))
