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
                 dome="#c2c0ba", dome2="#8e8c8e", crown="#ece8de", face="#9ca0aa", face2="#7a7e8c", streak="#5e6070", key="#565470",
                 shade="#7a8298", shade2="#5a6278",
                 ledge="#3e5a44", forest="#2c4434", forest2="#1c2e26", canyon="#4e6a78",
                 apron="#9a9488", apron2="#6a645c", slab="#e0dcd2", rail="#5a3a28", shrub="#2e4a30", shrub2="#4a6a40",
                 cloud="#ffffff", cloudsh2="#aab8d0"),
    "night": dict(wall="#36406e", wall2="#222a4e", sky0="#060a24", sky1="#2a3a72", far0="#3a4880", far="#2e3a6c", farhi="#4e5c96", farkey="#24305c",
                  dome="#6a76a8", dome2="#2c3460", crown="#aab6e0", face="#323a6a", face2="#1e244a", streak="#161c3a", key="#1e2650",
                  shade="#262e58", shade2="#161c3c",
                  ledge="#18223a", forest="#10182c", forest2="#0a1020", canyon="#141c36",
                  apron="#343c62", apron2="#20264a", slab="#5a6490", rail="#1a1420", shrub="#141c30", shrub2="#1e2a40",
                  cloud="#5a6c9e", cloudsh2="#33427a"),
    "dusk": dict(wall="#b896a4", wall2="#7a6480", sky0="#2c3070", sky1="#f4b48a", far0="#b89ab4", far="#9c86a8", farhi="#d8b8c4", farkey="#7a6a96",
                 dome="#c89480", dome2="#8a6672", crown="#f6c4a0", face="#f0a882", face2="#c47a6a", streak="#8a5a62", key="#5a4070",
                 shade="#7a5a74", shade2="#5a4260",
                 ledge="#3a3a40", forest="#2e3038", forest2="#1e1e2a", canyon="#4a3e5a",
                 apron="#8a6e70", apron2="#584654", slab="#e6c2b0", rail="#4a3028", shrub="#3a3a34", shrub2="#5a5440",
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


def teeth(x0, x1, yf, rng, hmin, hmax, rmin, rmax):
    """A forest mass's crown edge: conifer tips of varied height and spacing along y = yf(x)."""
    out = [(x0, yf(x0) + 2)]
    x = x0
    while x < x1:
        r = rng.uniform(rmin, rmax)
        h = rng.uniform(hmin, hmax)
        out += [(x + r, yf(x + r) - h), (x + 2 * r, yf(x + 2 * r) + rng.uniform(0, 2))]
        x += 2 * r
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
        # summer cumulus builds low over the High Sierra (the upper-left sky stays calm for a title)
        cmid = wb.mix(p["cloud"], p["cloudsh2"], 0.4)  # c8: layered banks instead of lobed puffs
        wb.flat_bank(v, v.fx0 + fw * 0.9, max(300, v.fy0 + 150), 190, 30, 802, p["cloud"], cmid, p["cloudsh2"], tiers=2)
        wb.flat_bank(v, v.fx0 + fw * 0.13, 452, 150, 22, 803, p["cloud"], cmid, p["cloudsh2"], tiers=2)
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
    v.bokashi(m2, p["dome"], 320, p["dome2"], 760)
    fr2 = np.random.default_rng(21)
    # the crown and the rounded back: a lit block whose lower edge curves down the shoulder (no rings)
    crown = pts(L2, 700, 1030)
    cb = [(x, float(np.interp(x, XS, L2)) + 40 + 70 * ((x - 760) / 270) ** 2) for x in np.arange(1030, 699.9, -6.0)]
    if mode == "night":
        # moonlight from the upper right: one graded wipe over the crown and shoulder, no lower edge, so no
        # pale arc runs parallel to the dome's outline (lead review c4: halo)
        v.radial(m2, p["crown"], 930.0, 250.0, 30, 300, alpha=0.6)
    else:
        v.bokashi(v.mask([crown + cb]) * m2, p["crown"], 312, p["dome"], 470)
    # the sheer north-west face and the buttress below it, facing Tenaya Canyon, as ONE shade plane: everything
    # left of a carved edge that drops from the crown's left lip down the buttress (zigzag, not a beam)
    face_r = zig((758, 318), (744, 610), 9, 5, fr2) + zig((744, 610), (905, 905), 11, 14, fr2, bow=0.7)[1:]
    face = [(700, 280)] + face_r + [(-20, 905), (-20, 280)]
    mf = v.mask([face]) * m2
    v.bokashi(mf, p["face"], 330, p["shade"], 640)
    v.bokashi(mf * v.mask([[(-20, 640), (1620, 640), (1620, 905), (-20, 905)]]), p["shade"], 640, p["shade2"], 900)
    # the dark water streaks down the face: long strokes of very different length, a few broad ones
    streaks = []
    x = 700.0
    while x < 752:
        top = float(np.interp(x, XS, L2)) + fr2.uniform(4, 30)
        L = fr2.uniform(50, 230)
        streaks.append([(x, top), (x - 1 + fr2.uniform(-2, 2), top + L * 0.5), (x - 3 + fr2.uniform(-3, 3), top + L)])
        x += fr2.uniform(5, 13)
    v.keyline(streaks, p["streak"], 1.1, var=0.6, seed=22, alpha=0.55, many=True)
    # the conifer forest on the shoulder east of the dome: one dark mass with a ragged crown edge
    # whose left edge steps down the buttress
    top_line = [(770, 690), (820, 640), (880, 600), (950, 588), (1020, 598)] + [(x, float(np.interp(x, XS, L2)) + 10)
                                                                  for x in np.arange(1040, 1621, 20.0)]
    tx = [q[0] for q in top_line]
    ty = [q[1] for q in top_line]
    fy = lambda x: float(np.interp(x, tx, ty)) + 5 * math.sin(x / 41.0)
    fmass = teeth(770, 1620, fy, fr2, 2, 13, 2.5, 6) + [(1620, 905)] + zig((830, 905), (770, 694), 6, 6, fr2)
    mfor = v.mask([fmass]) * m2
    v.bokashi(mfor, p["ledge"], 560, p["forest2"], 860)
    # a second, darker nearer stand inside it (two printed greens, so the forest has depth)
    fy2 = lambda x: fy(x) + 40 + 20 * math.sin(x / 67.0) + max(0.0, 960 - x) * 0.5
    m_in = v.mask([teeth(860, 1620, fy2, fr2, 2, 10, 2.5, 5) + [(1620, 905), (880, 905)]]) * mfor
    v.fill(m_in, p["forest2"], alpha=0.55)
    v.keyline(pts(L2), p["key"], 1.1, seed=1)
    # --- Tenaya Canyon: the dark conifer gulf at the lower left -----------------------------------------
    # the valley forest as two printed blocks: a mid-green mass, then a darker nearer mass, each with a
    # ragged crown edge (crowns of varied size, no stamped triangles)
    gr_ = np.random.default_rng(30)
    g1 = lambda x: 720 + 150 * ((x + 20) / 760) ** 2.0 + 6 * math.sin(x / 31.0)
    mg = v.mask([teeth(-20, 740, g1, gr_, 2, 11, 2.5, 6) + [(740, 905), (-20, 905)]])
    v.bokashi(mg, p["canyon"], 720, p["forest"], 900)
    g2 = lambda x: 800 + 120 * ((x + 20) / 640) ** 2.2 + 9 * math.sin(x / 47.0)
    mg2 = v.mask([teeth(-20, 620, g2, gr_, 3, 15, 3, 7) + [(620, 905), (-20, 905)]])
    v.bokashi(mg2, p["forest"], 800, p["forest2"], 900)
    if mode == "night":
        # headlamps on the cables up the shoulder (the hikers' route), a few lights in the valley
        cab = [(905 - k * 9, float(np.interp(905 - k * 9, XS, L2)) + 3) for k in range(5)]
        v.dots(cab[1::2], "#ffe2a0", 1.3)
        v.radial(v.ellipse_mask([(cab[2][0], cab[2][1], 16, 16)]), "#ffd27a", cab[2][0], cab[2][1], 1, 16, alpha=0.35)
        v.dots([(gr_.uniform(60, 500), gr_.uniform(840, 890)) for _ in range(5)], "#ffc46a", 1.0, alpha=0.9)
    # --- the overlook: pale granite apron, exfoliation slabs, railing, manzanita ----------------------------
    m3 = v.mask([pts(L3) + [(1620, 905), (-20, 905)]])
    v.bokashi(m3, p["apron"], 670, p["apron2"], 900)
    ar = np.random.default_rng(41)
    # one faint exfoliation sheet following the apron's curve, a carved step under it
    for (x0, x1, d0, th) in ((700, 1640, 40, 24),):
        top_ = [(x, float(np.interp(x, XS, L3)) + d0 + 12 * math.sin((x - x0) / 140.0)) for x in np.arange(x0, x1 + 0.1, 10.0)]
        bot_ = [(x, y + th * min(1.0, (x - x0) / 160.0) + 4 * math.sin(x / 53.0)) for x, y in top_[::-1]]
        ms = v.mask([top_ + bot_]) * m3
        v.keyline(bot_[::-1], p["apron2"], 0.8, var=0.4, seed=int(x0), alpha=0.45)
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
    # manzanita and huckleberry oak: knee- to waist-high mats, one big mass framing the lower-right corner
    # and two smaller mats further up the apron (lumpy tops of varied lobe size, lit tops in a second green)
    def mat(x0, x1, ytop, depth, n, rmin, rmax):
        ells, lit = [], []
        for k in range(n):
            t = (k + ar.uniform(0.1, 0.9)) / n
            x = x0 + (x1 - x0) * t
            r = ar.uniform(rmin, rmax) * (0.55 + 0.45 * math.sin(t * math.pi))
            y = ytop + (1 - math.sin(t * math.pi)) * depth
            ells.append((x, y + r * 0.6, r * 1.3, r))
            lit.append((x - r * 0.25, y + r * 0.35, r * 0.85, r * 0.55))
        return ells, lit
    sh, sh2 = [], []
    for args in ((1060, 1320, 806, 60, 9, 14, 30),):
        a, b = mat(*args)
        sh += a
        sh2 += b
    sh.append((1200, 910, 130, 70))
    msh = v.ellipse_mask(sh)
    v.fill(msh, p["shrub"])
    v.fill(v.ellipse_mask(sh2) * msh, p["shrub2"], alpha=0.7)
    v.paper(0.010 if mode != "night" else 0.007)


def main():
    out = os.environ.get("WB_OUT", wb.NIGHT)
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
