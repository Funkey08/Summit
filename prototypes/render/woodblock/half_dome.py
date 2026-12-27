"""Half Dome from Glacier Point, as a shin-hanga print.

Run: nice uv run -q --with numpy --with pillow python prototypes/render/woodblock/half_dome.py
Writes half-dome-h12.00-app.png (noon), half-dome-h21.00-app.png (moonlit night) and
wallpaper/half-dome.png (sunset alpenglow on the face) into the night folder.

From the overlook (references/half-dome/notes.md, ref-1): the sheer north-west face seen almost edge-on as the
dome's straight left side, a rounded crown, a long shoulder falling right; dark water streaks down the face;
Clouds Rest and the High Sierra behind, pale granite; Tenaya Canyon a dark conifer gulf below on the left;
the overlook's pale granite apron with exfoliation slabs, a low brown railing and manzanita in front.
"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import woodblock as wb  # noqa: E402

D = wb.load_peak("half-dome")
L0, L1, L2, L3 = (np.array(D["layers"][i]["ridge"], dtype=float) for i in (0, 1, 2, 3))
XS = np.arange(401) * 4.0
SX, SY = 760.0, 314.0

PAL = {
    "noon": dict(wall="#b4b8c0", wall2="#7e8494", sky0="#2a5fae", sky1="#d3e2ee", far0="#c9d3e2", far="#b2bccd", farhi="#dfe4ec", farkey="#8b98b4",
                 dome="#b9b6b0", dome2="#8e8a8a", crown="#dcd8cf", face="#a7a4a4", streak="#6e6a70", key="#565470",
                 ledge="#3e5a44", forest="#2c4434", forest2="#1c2e26", canyon="#4e6a78",
                 apron="#a9a398", apron2="#7c766c", slab="#e0dcd2", rail="#6a4a32", shrub="#3c5a3a", shrub2="#5a7a4a",
                 cloud="#ffffff", cloudsh2="#aab8d0"),
    "night": dict(wall="#3e4878", wall2="#262e54", sky0="#060a24", sky1="#2a3a72", far0="#3a4880", far="#2e3a6c", farhi="#4e5c96", farkey="#24305c",
                  dome="#5a6494", dome2="#283058", crown="#8a96c4", face="#4a5486", streak="#262c50", key="#1e2650",
                  ledge="#18223a", forest="#10182c", forest2="#0a1020", canyon="#141c36",
                  apron="#3a4268", apron2="#262c4c", slab="#5a6490", rail="#1a1420", shrub="#141c30", shrub2="#1e2a40",
                  cloud="#5a6c9e", cloudsh2="#33427a"),
    "dusk": dict(wall="#b896a4", wall2="#7a6480", sky0="#2c3070", sky1="#f4b48a", far0="#b89ab4", far="#9c86a8", farhi="#d8b8c4", farkey="#7a6a96",
                 dome="#c89480", dome2="#8a6672", crown="#f6c4a0", face="#e6a07e", streak="#8a5a62", key="#5a4070",
                 ledge="#3a3a40", forest="#2e3038", forest2="#1e1e2a", canyon="#4a3e5a",
                 apron="#a88a88", apron2="#6e5a64", slab="#e6c2b0", rail="#4a3028", shrub="#3a3a34", shrub2="#5a5440",
                 cloud="#ffdccc", cloudsh2="#b48aa4"),
}


def pts(r, x0=-20, x1=1620):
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
    v.bokashi(full, p["sky0"], v.fy0, p["sky1"], 520, gamma=0.8)
    if mode == "night":
        mx, my = v.fx0 + fw * 0.84, max(170.0, v.fy0 + 85)
        v.radial(full, "#5468a6", mx, my, 20, 180, alpha=0.5)
        sr = np.random.default_rng(5)
        stars = [(sr.uniform(v.fx0, v.fx0 + fw), sr.uniform(v.fy0, 480)) for _ in range(160)]
        sky_top = np.minimum(np.minimum(L0, L1), L2)
        stars = [s for s in stars if math.hypot(s[0] - mx, s[1] - my) > 80 and s[1] < np.interp(s[0], XS, sky_top) - 12]
        v.dots(stars[:105], "#e9ecf8", 0.8, alpha=0.8)
        v.dots(stars[105:], "#f2f2fa", 1.3, alpha=0.95)
        v.fill(v.ellipse_mask([(mx, my, 22, 22)]), "#f6efcf")
    if mode == "dusk":
        v.radial(full, "#ffcf9e", v.fx0 + fw * 0.1, 520, 40, 520, alpha=0.35)
    if mode != "night":
        wb.yoshida_cloud(v, v.fx0 + fw * 0.2, max(205, v.fy0 + 95), 230, 32, 801, p["cloud"], p["cloudsh2"])
        wb.yoshida_cloud(v, v.fx0 + fw * 0.9, max(250, v.fy0 + 140), 170, 26, 802, p["cloud"], p["cloudsh2"])
    # --- the High Sierra and Clouds Rest: pale granite, light striations -----------------------------------
    v.fill(v.mask([pts(L0) + [(1620, 900), (-20, 900)]]), p["far0"])
    m1 = v.mask([pts(L1) + [(1620, 900), (-20, 900)]])
    v.bokashi(m1, p["farhi"], 380, p["far"], 520)
    fr = np.random.default_rng(8)
    st = []
    x = 300.0
    while x < 1300:
        y0 = float(np.interp(x, XS, L1)) + fr.uniform(4, 10)
        L = fr.uniform(14, 50)
        st.append([(x, y0), (x + fr.uniform(-10, 10), y0 + L)])
        x += fr.uniform(14, 40)
    v.keyline(st, p["farkey"], 0.8, var=0.4, seed=9, alpha=0.45, many=True)
    v.keyline(pts(L1, -20, 1620), p["farkey"], 0.9, seed=4)
    # --- the far wall of Tenaya Canyon (North Dome side): granite cliffs above a forested foot -------------
    wr = np.random.default_rng(12)
    wall = []
    for x in np.arange(-20, 621, 10.0):
        t = (x + 20) / 640
        wall.append((x, 478 + 150 * t ** 2.4 + 8 * math.sin(x / 37.0) + wr.uniform(-2, 2)))
    mw = v.mask([wall + [(620, 905), (-20, 905)]])
    v.bokashi(mw, p["wall"], 480, p["wall2"], 760)
    ws = []
    x = -10.0
    while x < 600:
        y0 = float(np.interp(x, [q[0] for q in wall], [q[1] for q in wall])) + wr.uniform(4, 12)
        L = wr.uniform(30, 120)
        ws.append([(x, y0), (x + wr.uniform(-4, 4), y0 + L * 0.5), (x + wr.uniform(-6, 6), y0 + L)])
        x += wr.uniform(18, 60)
    v.keyline(ws, p["streak"], 0.9, var=0.5, seed=13, alpha=0.25, many=True)
    v.keyline(wall, p["key"], 0.9, seed=14, alpha=0.7)
    # --- Half Dome ---------------------------------------------------------------------------------------
    m2 = v.mask([pts(L2) + [(1620, 900), (-20, 900)]])
    v.bokashi(m2, p["dome"], 320, p["dome2"], 700)
    # the sheer north-west face: the band left of a line from the crown's left lip straight down
    fr2 = np.random.default_rng(21)
    face_r = zig((716, 316), (690, 700), 10, 6, fr2)
    face = [(640, 316)] + face_r + [(560, 700), (560, 500)]
    mf = v.mask([face]) * m2
    v.bokashi(mf, p["face"], 330, p["dome2"], 700)
    # the dark water streaks down the face: long thin strokes of very different length
    streaks = []
    x = 676.0
    while x < 716:
        top = float(np.interp(x, XS, L2)) + fr2.uniform(2, 20)
        L = fr2.uniform(60, 260)
        streaks.append([(x, top), (x - 2 + fr2.uniform(-2, 2), top + L * 0.5), (x - 5 + fr2.uniform(-3, 3), top + L)])
        x += fr2.uniform(4, 11)
    v.keyline(streaks, p["streak"], 1.0, var=0.5, seed=22, alpha=0.6, many=True)
    # the crown: the lit rounded top, a lighter block with a curved lower edge
    crown = pts(L2, 712, 900)
    cb = [(x, float(np.interp(x, XS, L2)) + 26 + 30 * ((x - 806) / 94) ** 2) for x in np.arange(900, 711.9, -6.0)]
    v.bokashi(v.mask([crown + cb]) * m2, p["crown"], 312, p["dome"], 380)
    # exfoliation shells on the crown: a few concentric arcs
    arcs = []
    for k, (r0, a0, a1) in enumerate(((70, 0.15, 0.85), (110, 0.25, 0.8), (150, 0.4, 0.75))):
        arcs.append([(806 + r0 * math.cos(math.pi * (1 - a)), 312 + 40 + r0 * 0.55 * (1 - math.sin(math.pi * a)) + k * 8)
                     for a in np.linspace(a0, a1, 18)])
    v.keyline(arcs, p["dome2"], 0.8, var=0.4, seed=23, alpha=0.45, many=True)
    # tree-covered ledges on the shoulder: a few broken dark bands with ragged edges, each its own
    # width, length and tilt (never rows of beads)
    lr = np.random.default_rng(24)
    bands = []
    for (x0, x1, y, th) in ((872, 960, 418, 7), (900, 1010, 470, 10), (780, 930, 548, 9), (1000, 1150, 598, 12),
                            (1080, 1300, 640, 8)):
        top, bot = [], []
        for x in np.arange(x0, x1 + 0.1, 8.0):
            t = (x - x0) / (x1 - x0)
            w = th * math.sin(t * math.pi) ** 0.6 + 1
            yy = y + (x - x0) * 0.28
            top.append((x, yy - w * lr.uniform(0.4, 0.8)))
            bot.append((x, yy + w * lr.uniform(0.4, 0.8)))
        bands.append(top + bot[::-1])
    mbands = v.mask(bands) * m2 * v.mask([[(712, 380), (1620, 380), (1620, 900), (712, 900)]])
    v.fill(mbands, p["ledge"], alpha=0.35)
    # the trees on the ledges: small conifers of varied size standing on the bands, in broken clusters
    trees = []
    for (x0, x1, y, th) in ((872, 960, 418, 7), (900, 1010, 470, 10), (780, 930, 548, 9), (1000, 1150, 598, 12),
                            (1080, 1300, 640, 8)):
        x = x0
        while x < x1:
            if lr.random() < 0.75:
                t = (x - x0) / (x1 - x0)
                yy = y + (x - x0) * 0.28 + lr.uniform(-0.5, 0.6) * th * math.sin(t * math.pi) ** 0.6
                r = lr.uniform(2.5, 5)
                trees.append([(x, yy - r * 2.8), (x + r, yy + 1), (x - r, yy + 1)])
            x += lr.uniform(3, 9)
    v.fill(v.mask(trees) * m2, p["ledge"], alpha=0.95)
    # conifers thicken toward the canyon on the dome's lower flank and the far wall's foot (darker values
    # near the bottom, so the granite above stays the light focus)
    low_t = []
    centers = [(lr.uniform(-20, 740), lr.uniform(640, 880), lr.uniform(25, 60)) for _ in range(9)]
    for cx, cy, cr_ in centers:
        for _ in range(int(cr_ * 0.9)):
            a = lr.uniform(0, 2 * math.pi)
            d = cr_ * math.sqrt(lr.random())
            x, y = cx + d * math.cos(a) * 1.6, cy + d * math.sin(a) * 0.6
            r = lr.uniform(2.5, 5)
            low_t.append([(x, y - r * 2.8), (x + r, y + 1), (x - r, y + 1)])
    v.fill(v.mask(low_t), p["ledge"], alpha=0.85)
    ld = []
    # shade on the left flank below the face (the lower dark ridge) and slab lines
    sl = []
    for k in range(10):
        x = lr.uniform(760, 1180)
        y = float(np.interp(x, XS, L2)) + lr.uniform(80, 260)
        sl.append([(x, y), (x + lr.uniform(20, 60), y + lr.uniform(18, 40))])
    v.keyline(sl, p["dome2"], 0.8, var=0.4, seed=25, alpha=0.5, many=True)
    v.keyline(pts(L2), p["key"], 1.1, seed=1)
    # --- Tenaya Canyon: the dark conifer gulf at the lower left -----------------------------------------
    # the valley floor's conifer forest: its top is a ragged edge of crowns, low in the lower left corner
    gr_ = np.random.default_rng(30)
    gtop = []
    for x in np.arange(-20, 661, 8.0):
        t = (x + 20) / 680
        gtop.append((x, 740 + 160 * t ** 2.2 + 5 * math.sin(x / 13.0) + gr_.uniform(-3, 3)))
    gulf = gtop + [(660, 905), (-20, 905)]
    mg = v.mask([gulf])
    v.bokashi(mg, p["canyon"], 740, p["forest2"], 900)
    tr = np.random.default_rng(31)
    crowns = []
    for _ in range(160):
        x = tr.uniform(-20, 600)
        ytop = float(np.interp(x, [q[0] for q in gtop], [q[1] for q in gtop]))
        y = tr.uniform(ytop + 8, 900)
        r = tr.uniform(3, 6)
        crowns.append([(x, y - r * 2.6), (x + r, y), (x - r, y)])
    v.fill(v.mask(crowns) * mg, p["forest"], alpha=0.9)
    if mode == "night":
        # headlamps on the cables up the shoulder (the hikers' route), a few lights in the valley
        cab = [(905 - k * 9, float(np.interp(905 - k * 9, XS, L2)) + 3) for k in range(5)]
        v.dots(cab[1::2], "#ffe2a0", 1.3)
        v.radial(v.ellipse_mask([(cab[2][0], cab[2][1], 16, 16)]), "#ffd27a", cab[2][0], cab[2][1], 1, 16, alpha=0.35)
        v.dots([(tr.uniform(60, 500), tr.uniform(760, 880)) for _ in range(6)], "#ffc46a", 1.0, alpha=0.9)
    # --- the overlook: pale granite apron, exfoliation slabs, railing, manzanita ----------------------------
    m3 = v.mask([pts(L3) + [(1620, 905), (-20, 905)]])
    v.bokashi(m3, p["apron"], 670, p["apron2"], 900)
    ar = np.random.default_rng(41)
    slabs = []
    for k in range(7):
        x0 = ar.uniform(720, 1500)
        y0 = float(np.interp(x0, XS, L3)) + ar.uniform(14, 150)
        w = ar.uniform(80, 220)
        slabs.append([(x0 + w * t, y0 + 10 * math.sin(t * math.pi) - 18 * t) for t in np.linspace(0, 1, 14)])
    v.keyline(slabs, p["slab"], 1.0, var=0.4, seed=42, alpha=0.7, many=True)
    v.keyline(pts(L3), p["key"], 1.0, seed=43, alpha=0.7)
    # the railing along the lip: a low rail with posts every ~2 m (one scale with the shrubs)
    rail = []
    posts = []
    for x in np.arange(760, 1620, 4.0):
        y = float(np.interp(x, XS, L3)) + 14
        rail.append((x, y - 16))
    for x in np.arange(770, 1620, 46.0):
        y = float(np.interp(x, XS, L3)) + 14
        posts.append([(x, y), (x, y - 17)])
    v.keyline(rail, p["rail"], 1.6, var=0.1, seed=44)
    v.keyline(posts, p["rail"], 1.8, var=0.1, seed=45, many=True)
    # manzanita and huckleberry oak: low rounded clumps rooted on the apron, each its own size
    sh = []
    sh2 = []
    for (x, d, s) in ((1180, 60, 1.0), (1290, 40, 0.7), (1440, 90, 1.3), (1540, 50, 0.9), (880, 120, 0.8)):
        y = float(np.interp(x, XS, L3)) + d
        for k in range(6):
            ox = ar.uniform(-26, 26) * s
            oy = -abs(ar.uniform(0, 14)) * s
            rx = ar.uniform(8, 16) * s
            sh.append((x + ox, y + oy, rx, rx * 0.7))
            sh2.append((x + ox - rx * 0.2, y + oy - rx * 0.2, rx * 0.6, rx * 0.4))
    msh = v.ellipse_mask(sh) * v.mask([[(600, 600), (1700, 600), (1700, 905), (600, 905)]])
    # (boulders tried: at this size they read as holes in the apron; left out)
    v.fill(msh, p["shrub"])
    v.fill(v.ellipse_mask(sh2) * msh, p["shrub2"], alpha=0.8)
    v.paper(0.010 if mode != "night" else 0.007)


def main():
    out = wb.NIGHT
    t0 = time.time()
    fw = 1150.0
    for mode, name in [("noon", "half-dome-h12.00-app.png"), ("night", "half-dome-h21.00-app.png")]:
        v = wb.View(1280, 820, SX - 0.55 * fw, 885 - fw * 820 / 1280, fw, ss=3, seed=7)
        draw(v, mode)
        print(v.save(os.path.join(out, name)), round(time.time() - t0, 1))
    v = wb.wall_view(SX - 0.55 * 1100, 885 - 1100 / 1.6, 1100, ss=2)
    draw(v, "dusk")
    print(v.save(os.path.join(out, "wallpaper", "half-dome.png")), round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
