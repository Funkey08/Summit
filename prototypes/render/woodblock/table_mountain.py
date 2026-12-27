"""Table Mountain from Bloubergstrand, as a shin-hanga print.

Run: nice uv run -q --with numpy --with pillow python prototypes/render/woodblock/table_mountain.py
Writes table-mountain-h12.00-app.png (noon), table-mountain-h21.00-app.png (moonlit night) and
wallpaper/table-mountain.png (dusk) into the night folder.

From the beach the massif is low and wide across Table Bay (references/table-mountain/notes.md, ref-2):
Devil's Peak on the left, the dead-flat front table, Lion's Head on the right; the tablecloth cloud lies on
the plateau and spills a little way down the front face; the city is a thin pale ribbon on the waterline;
breakers and black shale rocks in front. The data's vertical stretch (pxPerDegY/pxPerDegX = 1.83) is flattened
to 0.65 so the massif keeps its real width-to-height ratio (about 5.5 to 1 in ref-2).
"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import woodblock as wb  # noqa: E402

D = wb.load_peak("table-mountain")
HZ = 655.0
FLAT = 0.52  # c5: lower again (lead review c4: the massif stood too tall for the Bloubergstrand distance)
L1, L2 = (HZ - (HZ - np.array(D["layers"][i]["ridge"], dtype=float)) * FLAT for i in (1, 2))
XS = np.arange(401) * 4.0
# c7 (lead review c6: cut at the left edge, Lion's Head missing, Devil's Peak a low hump): the DEM ridge has
# neither bookend, so the massif's skyline is traced from ref-1 (Bloubergstrand beach): Devil's Peak a sharp
# tip as high as the table, the dead-flat table, the step down to the Twelve Apostles' back and Kloof Nek, then
# Lion's Head's cone and Signal Hill trailing right. Ref-1 pixels (waterline y 360) map to the frame by S.
REF = [(-200, 360), (150, 360), (172, 354), (196, 344), (220, 328), (244, 308), (264, 293), (280, 283), (291, 277),
       (298, 273), (305, 276), (318, 284), (332, 289), (342, 287), (350, 278), (362, 276), (420, 275.5), (470, 275),
       (530, 276), (575, 277), (588, 283), (602, 291), (622, 304), (648, 313), (684, 317), (716, 321), (732, 324),
       (744, 316), (755, 308), (763, 304), (770, 307), (786, 319), (808, 333), (830, 343), (852, 350), (876, 356),
       (900, 360), (1200, 360)]
# Devil's Peak's long left flank is shortened (foot at ref x 150, not 110) and Signal Hill's tail ends at 900, so
# the whole massif sits inside the frame; the horizontal scale is 0.9 of the vertical (a mild poster liberty).
S_REF, SX_REF, CXR, CXF = 2.25, 1.9, 530.0, 890.0  # c8: S 2.1 -> 2.25 (a little taller, with the tighter frame)


def ref_x(xr):
    return CXF + (xr - CXR) * SX_REF


RX = np.array([ref_x(x) for x, _ in REF])
RY = np.array([HZ - (360 - y) * S_REF for _, y in REF])
XS = np.arange(-120, 1800.1, 4.0)
L1 = np.interp(XS, np.arange(401) * 4.0, L1)
L2 = np.interp(XS, RX, RY)
TAB0, TAB1 = ref_x(352), ref_x(578)  # the table's flat top
DPX, LHX = ref_x(298), ref_x(763)  # Devil's Peak and Lion's Head tips
WY = 661.0

PAL = {
    "noon": dict(sky0="#2a5aa6", sky1="#cfe0ee", far="#b7c6d8", cliff="#9a958f", cliff2="#8d97ad", slope="#66798f",
                 slope2="#4c5e74", key="#46506e", bed="#b4ada4", gully="#6e6c74",
                 cloud="#ffffff", cloudsh="#dde5f0", cloudsh2="#aab8cf",
                 city="#d8dade", city2="#b8bec6", cityk="#9aa0aa", sea0="#2a5f96", sea1="#3f9aa6", crest="#ffffff",
                 sand="#efe6d2", sand2="#d6c8aa", wet="#a89c86", rock="#2c2a2c", rock2="#4a4648", hull="#2a2e36", hullr="#b0402e"),
    "night": dict(sky0="#060a24", sky1="#2a3a72", far="#2a3664", cliff="#6c7aae", cliff2="#56649a", slope="#28325e",
                  slope2="#151c3c", key="#222c58", bed="#7a88bc", gully="#3a4678",
                  cloud="#8a9ac8", cloudsh="#5e6ea4", cloudsh2="#3c4a80",
                  city="#3a4068", city2="#2c3258", cityk="#1e2448", sea0="#0e1638", sea1="#1c2a5a", crest="#8a9ac8",
                  sand="#4a4e6e", sand2="#3a3e5e", wet="#2a2e4c", rock="#0a0c18", rock2="#161a2c", hull="#0a0c18", hullr="#3a2030"),
    "dusk": dict(sky0="#2c3270", sky1="#f6b98c", far="#b69ab0", cliff="#e6a68c", cliff2="#c08890", slope="#6a5470",
                 slope2="#4a3c5a", key="#5a4470", bed="#f2c0a0", gully="#a07888",
                 cloud="#ffe0cc", cloudsh="#e6b0b4", cloudsh2="#b48aa4",
                 city="#f2d6c4", city2="#c8a8b0", cityk="#9a7c90", sea0="#3a3c78", sea1="#c88a8a", crest="#ffe6d6",
                 sand="#f0d6be", sand2="#cfae98", wet="#9a7c78", rock="#2a2028", rock2="#4a3a40", hull="#2a2230", hullr="#a03a2e"),
}


def pts(r, x0=-120, x1=1800):
    return [(x, float(np.interp(x, XS, r))) for x in np.arange(x0, x1 + 0.1, 4.0)]


def zig(p0, p1, n, amp, rng, bow=0.5):
    out = [p0]
    for k in range(1, n):
        t = k / n
        out.append((p0[0] + (p1[0] - p0[0]) * t + (1 if k % 2 else -1) * rng.uniform(0.3, 1.0) * amp * math.sin(t * math.pi) ** bow,
                    p0[1] + (p1[1] - p0[1]) * t))
    out.append(p1)
    return out


def draw(v, mode):
    p = PAL[mode]
    fw = v.W / v.s
    full = np.ones((v.H, v.W), dtype=np.float32)
    # --- sky -------------------------------------------------------------------------------------
    v.bokashi(full, p["sky0"], v.fy0, p["sky1"], WY, gamma=0.8)
    if mode == "night":
        mx, my = v.fx0 + fw * 0.8, max(150.0, v.fy0 + 90)
        v.radial(full, "#5468a6", mx, my, 20, 190, alpha=0.5)
        sr = np.random.default_rng(5)
        stars = [(sr.uniform(v.fx0, v.fx0 + fw), sr.uniform(v.fy0, 400)) for _ in range(150)]
        stars = [s for s in stars if math.hypot(s[0] - mx, s[1] - my) > 80 and s[1] < np.interp(s[0], XS, L2) - 40]
        v.dots(stars[:100], "#e9ecf8", 0.8, alpha=0.8)
        v.dots(stars[100:], "#f2f2fa", 1.3, alpha=0.95)
        v.fill(v.ellipse_mask([(mx, my, 24, 24)]), "#f6efcf")
    if mode == "dusk":
        v.radial(full, "#ffd0a0", v.fx0 + fw * 0.95, 640, 40, 600, alpha=0.4)
    if mode != "night":
        # c7: flat-bottomed layered banks (Yoshida), not puff lenses
        pass  # c14 (lead review c13): open-sky flat cloud loaf removed, it read as a sticker
        pass  # c14 (lead review c13): open-sky flat cloud loaf removed, it read as a sticker
    # --- far hills (layer 1) -------------------------------------------------------------------------
    v.fill(v.mask([pts(L1) + [(1800, WY + 2), (-120, WY + 2)]]), p["far"])
    # --- the massif ----------------------------------------------------------------------------------
    m2 = v.mask([pts(L2) + [(1800, WY + 2), (-120, WY + 2)]])
    v.bokashi(m2, p["cliff"], 440, p["slope"], 600)
    # the cliff band: the top ~45 px below the skyline (sandstone), its foot ragged over the slopes
    cr = np.random.default_rng(11)
    foot = []
    for x in np.arange(-120, 1800.1, 8.0):
        y = float(np.interp(x, XS, L2))
        # the grey cliff band runs from Devil's Peak's summit rocks across the front table
        taper = min(1.0, max(0.0, (x - (DPX - 40)) / 80), max(0.0, (TAB1 + 40 - x) / 80))
        depth = (38 + 9 * math.sin(x / 47.0) + 7 * math.sin(x / 13.0 + 0.7) + cr.uniform(-3, 3)) * taper + 1
        foot.append((x, min(y + depth, WY - 30)))
    band = pts(L2) + foot[::-1]
    mb = v.mask([band]) * m2
    # the cliff wipes down into the slope colour at its ragged foot (one mass, no pale box on a plinth)
    ytop = float(np.min(L2))
    v.bokashi(mb, p["cliff"], ytop + 4, p["slope"], ytop + 64, gamma=0.9)
    # the lower slopes: fynbos and pine below the cliffs, darker toward the city
    low = [(x, y) for x, y in foot] + [(1800, WY + 2), (-120, WY + 2)]
    v.bokashi(v.mask([low]) * m2, p["slope"], ytop + 64, p["slope2"], WY)
    # buttresses and gullies down the cliff: short vertical carved strokes at uneven spacing,
    # Platteklip Gorge as the one deep notch right of centre
    g = []
    x = DPX - 30
    while x < TAB1:
        y0 = float(np.interp(x, XS, L2)) + cr.uniform(3, 8)
        y1 = float(np.interp(x, [f[0] for f in foot], [f[1] for f in foot])) - cr.uniform(0, 10)
        if y1 - y0 > 10:
            g.append([(x, y0), (x + cr.uniform(-2, 2), (y0 + y1) / 2), (x + cr.uniform(-3, 3), y1)])
        x += cr.uniform(14, 42)
    v.keyline(g, p["gully"], 0.9, var=0.4, seed=12, alpha=0.6, many=True)
    gorge_x = ref_x(478)
    gy0 = float(np.interp(gorge_x, XS, L2))
    # c15 (lead review c14: the thin dark slit read as a stray stroke): the gorge is a broad V cleft, wide at the
    # rim and narrowing down the face to the cliff foot, its shaded west wall wiping into the slope colour and the
    # east wall a lighter half-tone, so it reads as a cut in the rock (ref photos: the gorge splits the front face)
    gfoot = float(np.interp(gorge_x, [f[0] for f in foot], [f[1] for f in foot])) + 6
    gr = np.random.default_rng(13)
    gl = zig((gorge_x - 13, gy0 + 1), (gorge_x - 2, gfoot), 7, 1.5, gr)
    gm = zig((gorge_x + 1, gy0 + 1), (gorge_x - 1, gfoot), 7, 1.2, gr)
    grt = zig((gorge_x + 12, gy0 + 1), (gorge_x + 1, gfoot), 7, 1.5, gr)
    v.fill(v.mask([gl + gm[::-1]]) * m2, p["gully"], alpha=0.55)
    v.fill(v.mask([gm + grt[::-1]]) * m2, p["gully"], alpha=0.22)
    v.keyline(gl, p["gully"], 0.8, var=0.3, seed=15, alpha=0.7)
    # faint horizontal bedding on the cliff face (broken, each its own dip)
    beds = []
    for k in range(9):
        x0 = TAB0 + 10 + cr.uniform(0, TAB1 - TAB0 - 120)
        w = cr.uniform(30, 100)
        y = float(np.interp(x0, XS, L2)) + cr.uniform(10, 34)
        beds.append([(x0, y), (x0 + w, y + cr.uniform(-1.5, 1.5))])
    v.keyline(beds, p["bed"], 0.8, var=0.3, seed=14, alpha=0.55, many=True)
    # spurs on the lower slopes: ragged shade flanks (light from the north-west, upper left)
    sp = np.random.default_rng(15)
    flanks = []
    for x0 in (290.0, 445.0, 640.0, 770.0, 990.0, 1120.0):
        ytop = float(np.interp(x0, [f[0] for f in foot], [f[1] for f in foot]))
        a = zig((x0, ytop), (x0 + 40, WY - 6), 6, 6, sp)
        b = zig((x0 + 14, ytop + 4), (x0 + 110, WY - 6), 6, 6, sp)
        flanks.append(a + b[::-1])
    # the shaded right faces of the two bookends: Devil's Peak and Lion's Head (zigzag spine to the foot)
    for px, ex in ((DPX, DPX + 56), (LHX, LHX + 100)):
        py = float(np.interp(px, XS, L2))
        sp_ = zig((px + 1, py + 1), (px + 26, WY - 4), 7, 5, sp)
        right = [(x, float(np.interp(x, XS, L2)) + 0.5) for x in np.arange(px + 2, ex + 0.1, 4.0)]
        flanks.append(sp_ + [(ex + 30, WY - 4)] + right[::-1])
    v.fill(v.mask(flanks) * m2, p["slope2"], alpha=0.45)
    v.keyline(pts(L2), p["key"], 1.1, seed=1)
    # --- the tablecloth: a white cloud lying on the plateau, spilling down the front face ---------------
    t0, t1 = TAB0 + 6, TAB1 - 4
    top = []
    tr = np.random.default_rng(21)
    for x in np.arange(t0, t1 + 0.1, 6.0):
        y = float(np.interp(x, XS, L2))
        e = math.sin((x - t0) / (t1 - t0) * math.pi) ** 0.35
        top.append((x, y + 2 - (12 + 6 * math.sin((x - t0) / (t1 - t0) * math.pi) + 2.5 + 2 * math.sin(x / 23.0) + 1.2 * math.sin(x / 9.7)) * e))
    # a thick layer on the plateau whose lower edge hangs over the cliff in a few broad rounded lobes of
    # different length (it evaporates within the top third of the cliff), never a fringe of teeth
    lxs = np.arange(t0, t1 + 0.1, 4.0)
    drop = np.zeros_like(lxs)
    x = t0 + tr.uniform(10, 30)
    while x < t1 - 10:
        L = tr.uniform(4, 18)
        w = tr.uniform(30, 70)
        drop = np.maximum(drop, L * (0.5 + 0.5 * np.cos(np.pi * np.clip(np.abs(lxs - x) / w, 0, 1))))
        x += tr.uniform(40, 100)
    env = np.sin((lxs - t0) / (t1 - t0) * math.pi) ** 0.4
    spill = [(x, float(np.interp(x, XS, L2)) + 3 + d * e) for x, d, e in zip(lxs[::-1], drop[::-1], env[::-1])]
    mt = v.mask([top + spill])
    # c9 (auditor set01 / lead review c8: the white cap with a scalloped edge read as snow on the table): left
    # out (alpha 0, seeded draws kept); the table shows its grey sandstone cliff band right up to the skyline
    v.bokashi(mt, p["cloud"], top[0][1] - 10, p["cloudsh"], float(np.interp(800, XS, L2)) + 30, alpha=0.0)
    # the shaded underside where it pours over the edge
    under = [(x, float(np.interp(x, XS, L2)) - 2) for x in np.arange(t0, t1 + 0.1, 6.0)]
    under = under + [(x, y + 5) for x, y in under[::-1]]
    # (no extra underside strip: over the white it read as a ruled line)
    # --- the city: a thin pale ribbon on the waterline, towers clustered below left-centre --------------
    cr2 = np.random.default_rng(31)
    blocks = []
    x = 40.0
    while x < 1700:
        dense = math.exp(-((x - 738) / 120) ** 2)
        w = cr2.uniform(5, 12)
        h = cr2.uniform(3, 7) + dense * cr2.uniform(4, 20)
        blocks.append([(x, WY), (x + w, WY), (x + w, WY - h), (x, WY - h)])
        x += w + cr2.uniform(0, 3)
    mc = v.mask(blocks)
    v.fill(mc, p["city"])
    v.fill(mc * v.mask([[(-120, WY - 3), (1800, WY - 3), (1800, WY + 1), (-120, WY + 1)]]), p["city2"])
    # harbour cranes on the left (booms up)
    cranes = []
    for cx in (566.0, 580.0, 596.0):
        cranes.append([(cx, WY - 2), (cx, WY - 16)])
        cranes.append([(cx, WY - 16), (cx - 6, WY - 24)])
    v.keyline(cranes, p["cityk"], 0.8, var=0.1, seed=32, many=True)
    if mode == "night":
        lights = []
        for _ in range(180):
            lx = cr2.uniform(40, 1700)
            dense = math.exp(-((lx - 738) / 120) ** 2)
            lights.append((lx, WY - cr2.uniform(1, 5 + 18 * dense)))
        lights = [q for q in lights if q[1] > WY - 30]
        v.dots(lights, "#ffcf7a", 0.9, alpha=0.95)
        # houses climbing the City Bowl slopes, a few scattered lights
        bowl = [(cr2.uniform(580, 900), WY - cr2.uniform(8, 40)) for _ in range(40)]
        v.dots(bowl, "#ffc46a", 0.7, alpha=0.8)
    # --- Table Bay --------------------------------------------------------------------------------------
    sea = v.mask([[(-120, WY), (1800, WY), (1800, 900), (-120, 900)]])
    v.bokashi(sea, p["sea0"], WY, p["sea1"], 790)
    v.keyline([(-120, WY), (1800, WY)], p["key"], 0.8, seed=40, alpha=0.6)
    wr = np.random.default_rng(41)
    caps = []
    for _ in range(70):
        y = wr.uniform(WY + 6, 780)
        x = wr.uniform(v.fx0 - 10, v.fx0 + fw + 10)
        L = 4 + (y - WY) * wr.uniform(0.05, 0.15)
        caps.append([(x, y), (x + L, y + wr.uniform(-0.5, 0.5))])
    v.keyline(caps, p["crest"], 0.8, var=0.4, seed=42, alpha=0.55, many=True)
    if mode == "night":
        # moon path on the bay; c11: one continuous column (c10's broken dashes still read as a ladder)
        wb.moon_column(v, mx, WY + 3, WY + 134, 5, 70, "#e8dfb8", seed=43, alpha=0.5, core="#f4eccc", fine=True)
    # two ships at anchor, small dark hulls with red bottoms
    for (sx, sl) in ((v.fx0 + fw * 0.2, 22), (v.fx0 + fw * 0.62, 16)):
        sy = WY + 6
        v.fill(v.mask([[(sx, sy), (sx + sl, sy), (sx + sl - 2, sy + 2.2), (sx + 2, sy + 2.2)]]), p["hullr"])
        v.fill(v.mask([[(sx - 1, sy), (sx + sl + 1, sy), (sx + sl + 1, sy - 3), (sx - 1, sy - 3)]]), p["hull"])
        v.fill(v.mask([[(sx + sl - 6, sy - 3), (sx + sl - 1, sy - 3), (sx + sl - 1, sy - 7), (sx + sl - 6, sy - 7)]]), p["hull"])
        if mode == "night":
            v.dots([(sx + sl - 3, sy - 8)], "#ffd27a", 1.0)
    # --- the beach: breaker lines, foam, black shale rocks, sand ----------------------------------------
    br = np.random.default_rng(51)
    for k, y in enumerate((772.0, 795.0, 818.0)):
        segs = []
        x = v.fx0 - 30
        while x < v.fx0 + fw + 30:
            L = br.uniform(60, 200)
            segs.append([(xx, y + 2.5 * math.sin(xx / 30.0 + k)) for xx in np.arange(x, x + L, 8.0)])
            x += L + br.uniform(10, 60)
        v.keyline(segs, p["crest"], 1.4 + k * 0.5, var=0.5, seed=52 + k, alpha=0.85, many=True)
    # wet sand and dry sand
    shore = [(x, 836 + 5 * math.sin(x / 90.0) + br.uniform(-1, 1)) for x in np.arange(v.fx0 - 30, v.fx0 + fw + 31, 10.0)]
    v.fill(v.mask([shore + [(v.fx0 + fw + 30, 905), (v.fx0 - 30, 905)]]), p["wet"])
    dry = [(x, y + 9 + 3 * math.sin(x / 40.0)) for x, y in shore]
    v.bokashi(v.mask([dry + [(v.fx0 + fw + 30, 905), (v.fx0 - 30, 905)]]), p["sand"], 845, p["sand2"], 900)
    foam = [[(x, y), (x + 40, y + 1)] for x, y in shore[::5]]
    v.keyline(foam, p["crest"], 1.2, var=0.5, seed=58, alpha=0.8, many=True)
    # black rocks awash: low irregular blocks, each a lit top and a dark body, foam at the foot
    rocks = [(v.fx0 + fw * 0.06, 812, 70, 16), (v.fx0 + fw * 0.15, 820, 40, 10), (v.fx0 + fw * 0.82, 806, 90, 20),
             (v.fx0 + fw * 0.93, 816, 46, 12)]
    for i, (rx, ry, rw, rh) in enumerate(rocks):
        rr = np.random.default_rng(60 + i)
        poly = [(rx - rw / 2, ry)]
        n = 7
        for k in range(1, n):
            t = k / n
            poly.append((rx - rw / 2 + rw * t, ry - rh * math.sin(t * math.pi) ** 0.6 * rr.uniform(0.75, 1.1)))
        poly.append((rx + rw / 2, ry))
        v.fill(v.mask([poly]), p["rock"])
        lit = [(x - 3, y + 1) for x, y in poly[1:4]] + [(poly[3][0] - 4, poly[3][1] + rh * 0.4), (poly[1][0], poly[1][1] + rh * 0.5)]
        v.fill(v.mask([lit]), p["rock2"], alpha=0.9)
        v.keyline([(rx - rw / 2 - 8, ry + 1), (rx + rw / 2 + 8, ry + 1)], p["crest"], 1.6, var=0.5, seed=70 + i, alpha=0.9)
    v.paper(0.010 if mode != "night" else 0.007)


def main():
    out = os.environ.get("WB_OUT", wb.NIGHT)
    t0 = time.time()
    # c8 (lead review c7: small in a large empty sky): framed tighter (1480 -> 1340) so the massif is larger;
    # the long outer slopes of Devil's Peak and Signal Hill now run off the frame edges, the tips stay inside
    fw = 1340.0
    for mode, name in [("noon", "table-mountain-h12.00-app.png"), ("night", "table-mountain-h21.00-app.png")]:
        v = wb.View(1280, 820, 880 - 0.5 * fw, 862 - fw * 820 / 1280, fw, ss=3, seed=7)
        draw(v, mode)
        print(v.save(os.path.join(out, name)), round(time.time() - t0, 1))
    v = wb.wall_view(880 - 0.5 * fw, 862 - fw / 1.6, fw, ss=2)
    draw(v, "dusk")
    print(v.save(os.path.join(out, "wallpaper", "table-mountain.png")), round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
