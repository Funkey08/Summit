"""Mount Kenya from the upper Mackinder Valley, as a shin-hanga print (after Hiroshi Yoshida's mountain series).

Run: nice uv run -q --with numpy --with pillow python prototypes/render/woodblock/mount_kenya.py
Writes mount-kenya-h12.00-app.png (noon), mount-kenya-h21.00-app.png (moonlit night) and
wallpaper/mount-kenya.png (dusk alpenglow) into the night folder.

Composition from the photographs (references/mount-kenya/notes.md, ref-1 valley view, ref-2 the towers close up):
the U-shaped Mackinder Valley leads the eye to its head, where the central peaks stand as a cluster of rock towers:
Batian (the highest) and Nelion as twin towers split by the Gate of the Mists notch, Point John a thin spike to their
left, Point Lenana a smaller pyramid at the left end. Grey-brown columnar rock, the faces turned to us mostly in
shade, snow only in couloirs and on ledges; pale scree fans below; olive moorland walls pin-cushioned with giant
groundsels; a stream over the flat floor; Shipton's Camp (green iron roof, tents) at the valley head.
Light from the right (afternoon sun in the west; the moon on the right at night).
"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import woodblock as wb  # noqa: E402

PAL = {
    "noon": dict(sky0="#24509c", sky1="#cfe0ec", cloud="#ffffff", cloudsh="#b8c4d6",
                 rock="#8a7462", rock2="#5e4e46", lit="#b0907a", sh="#5a5868", sh2="#44404e", key="#3a3036",
                 snow="#f8f8f2", snowsh="#b4bed6", scree="#c4b8a2", scree2="#9c907e",
                 wall="#8a8450", wall2="#5f5c38", wallsh="#4c4a34", crag="#5a4c40", far="#8c8a7a",
                 floor="#a89c62", floor2="#7a7040", stream="#c8dcea", stream2="#8aa8c0",
                 trunk="#3e3226", skirt="#5e5040", ros="#4e7a36", ros2="#86aa50", lob="#8a9a7a", lob2="#5e6e56",
                 heli="#d4d8cc", heli2="#a4ac9c", roof="#3e7a4a", hut="#d8d0bc", hutsh="#9a9282",
                 tents=["#e8b830", "#d0582c", "#3a70b0"], win="#3a3430"),
    "night": dict(sky0="#050920", sky1="#26366c", cloud="#56669c", cloudsh="#34427a",
                  rock="#3a4270", rock2="#262c54", lit="#7480b0", sh="#1e2448", sh2="#161a3a", key="#0c1030",
                  snow="#d6def4", snowsh="#7a8cc0", scree="#4a5484", scree2="#343c6a",
                  wall="#2a3058", wall2="#1c2244", wallsh="#151a38", crag="#121630", far="#30386a",
                  floor="#283058", floor2="#161c3c", stream="#9aaad8", stream2="#4a5a90",
                  trunk="#0c1026", skirt="#161c38", ros="#1a2848", ros2="#2a3a62", lob="#2e3a64", lob2="#1c2448",
                  heli="#4a5684", heli2="#2a3460", roof="#1a2a3a", hut="#3a4270", hutsh="#262c50",
                  tents=["#ffb84a", "#ff9a40", "#ffc860"], win="#ffd27a"),
    "dusk": dict(sky0="#2c2c6e", sky1="#f4b88c", cloud="#ffd8c0", cloudsh="#c89aac",
                 rock="#9a6a62", rock2="#5e4250", lit="#e89a74", sh="#5a4a6c", sh2="#443a58", key="#3a2638",
                 snow="#ffe0cc", snowsh="#b49ac0", scree="#c8a69a", scree2="#9a7e84",
                 wall="#7a6a50", wall2="#54483e", wallsh="#403646", crag="#4a3a40", far="#8a7480",
                 floor="#8e7a5a", floor2="#5e4e3e", stream="#f0c0a8", stream2="#9a7e98",
                 trunk="#3a2a2a", skirt="#5e4a40", ros="#4a5a34", ros2="#7a8448", lob="#7a7a6a", lob2="#504e4a",
                 heli="#d8c4b8", heli2="#a08c8c", roof="#3a5a40", hut="#d0b4a0", hutsh="#8a7470",
                 tents=["#e8a830", "#d0502c", "#3a60a0"], win="#ffcf80"),
}

# the central peaks' skyline (frame px), traced after ref-1/ref-2: Lenana (560, 250), Point John (684, 226),
# Batian (764, 148), the Gate of the Mists (788, 190), Nelion (806, 168)
KEN = [(300, 440), (360, 410), (420, 372), (470, 336), (508, 302), (538, 272), (560, 250), (580, 262), (602, 282),
       (622, 270), (640, 250), (656, 262), (672, 240), (684, 222), (694, 248), (708, 238), (722, 206), (736, 184),
       (748, 166), (758, 152), (764, 146), (772, 156), (778, 172), (788, 190), (796, 178), (806, 166), (816, 176),
       (826, 198), (840, 218), (856, 212), (872, 230), (900, 256), (936, 284), (974, 312), (1016, 340), (1066, 368),
       (1130, 396), (1220, 420)]
KX = np.array([p[0] for p in KEN], float)
KY = np.array([p[1] for p in KEN], float)
# summits whose left faces lie in shade: (summit x, summit y, left saddle x, spine foot dx)
TOWERS = [(560, 250, 470, -14), (640, 250, 602, -6), (684, 222, 656, -4), (764, 146, 708, -18), (806, 166, 788, -6),
          (856, 212, 840, -4)]
BASE = 430.0
HEAD = 482.0  # the valley head (far end of the flat floor)


def ken(x):
    return float(np.interp(x, KX, KY))


def zig(p0, p1, n, amp, rng, bow=0.5):
    out = [p0]
    for k in range(1, n):
        t = k / n
        out.append((p0[0] + (p1[0] - p0[0]) * t + (1 if k % 2 else -1) * rng.uniform(0.3, 1.0) * amp * math.sin(t * math.pi) ** bow,
                    p0[1] + (p1[1] - p0[1]) * t))
    out.append(p1)
    return out


def groundsel(x, yb, h, rng):
    """A giant groundsel as one printed silhouette: a stout trunk in a skirt of dead leaves, branching into 1-4
    arms, each ending in a cabbage-like rosette. Returns (skirt polys, arm polys, rosette ellipses)."""
    w = h * 0.075
    sk = [(x - w * 1.2, yb), (x - w * 1.15, yb - h * 0.4), (x - w * 0.9, yb - h * 0.6), (x + w * 0.9, yb - h * 0.6),
          (x + w * 1.1, yb - h * 0.38), (x + w * 1.25, yb)]
    arms, ros = [], []
    n = int(rng.integers(2, 5))
    fork = yb - h * rng.uniform(0.55, 0.58)
    for k in range(n):
        dx = (k - (n - 1) / 2) * h * rng.uniform(0.17, 0.22)
        top = yb - h * rng.uniform(0.84, 1.0)
        aw = w * 0.7
        arms.append([(x - aw, fork + 2), (x + dx - aw, top + h * 0.06), (x + dx + aw, top + h * 0.06), (x + aw, fork + 2)])
        r = h * rng.uniform(0.12, 0.15)
        ros.append((x + dx, top, r, r * 0.72))
    if n == 1:
        arms[0] = [(x - w * 0.8, fork + 2), (x - w * 0.6, yb - h * 0.93), (x + w * 0.6, yb - h * 0.93), (x + w * 0.8, fork + 2)]
        ros[0] = (x, yb - h * 0.93, h * 0.1, h * 0.085)
    return sk, arms, ros


def lobelia(x, yb, h):
    w = h * 0.16
    return [(x - w * 0.7, yb), (x - w, yb - h * 0.45), (x - w * 0.6, yb - h * 0.85), (x, yb - h), (x + w * 0.6, yb - h * 0.85),
            (x + w, yb - h * 0.45), (x + w * 0.7, yb)]


def draw(v, mode):
    p = PAL[mode]
    fw = v.W / v.s
    bot = v.fy0 + v.H / v.s
    full = np.ones((v.H, v.W), dtype=np.float32)
    # --- sky: the high-altitude blue wiped pale toward the valley head --------------------------------------
    v.bokashi(full, p["sky0"], v.fy0, p["sky1"], HEAD, gamma=0.8)
    if mode == "night":
        mx, my = 1080.0, max(118.0, v.fy0 + 90)
        v.radial(full, "#4a5c9a", mx, my, 20, 230, alpha=0.5)
        sr = np.random.default_rng(5)
        stars = [(sr.uniform(v.fx0, v.fx0 + fw), sr.uniform(v.fy0, 400)) for _ in range(190)]
        stars = [s for s in stars if math.hypot(s[0] - mx, s[1] - my) > 90 and s[1] < min(ken(s[0]), 300 + abs(s[0] - 640) * 0.1) - 16]
        v.dots(stars[:120], "#e9ecf8", 0.8, alpha=0.8)
        v.dots(stars[120:], "#f2f2fa", 1.3, alpha=0.95)
        v.fill(v.ellipse_mask([(mx, my, 23, 23)]), "#f6efcf")
    if mode == "dusk":
        v.radial(full, "#ffcf9e", v.fx0 + fw * 0.95, HEAD - 60, 40, 600, alpha=0.4)
    # one afternoon cloud mass building behind the towers on the right (the upper left stays open for a title)
    if mode != "night":
        # c9: a layered flat-bottomed bank like every other woodblock sky (the lobed cumulus was the last one)
        wb.flat_bank(v, 1070.0, max(236.0, v.fy0 + 150), 300, 44, 523, p["cloud"], wb.mix(p["cloud"], p["cloudsh"], 0.5),
                     p["cloudsh"], tiers=2)
    # --- the far right ridge (the valley's head wall running away from the peaks) ---------------------------
    fr = [(x, 352 + 70 * ((x - 900) / 420) ** 1.3 + 4 * math.sin(x / 23.0)) for x in np.arange(900, 1310.1, 8.0)]
    v.bokashi(v.mask([fr + [(1310, BASE + 60), (900, BASE + 60)]]), p["far"], 350, p["scree2"], 470)
    # --- the central peaks: grey-brown columnar rock ---------------------------------------------------------
    xs = np.arange(296, 1224.1, 3.0)
    sky_line = [(x, ken(x)) for x in xs]
    mk = v.mask([sky_line + [(1224, BASE + 40), (296, BASE + 40)]])
    v.bokashi(mk, p["lit"], 150, p["rock"], 420, gamma=0.9)
    # the shade faces: left of each summit's zigzag spine, back to the left saddle (long shapes, no blobs)
    zr = np.random.default_rng(21)
    shades = []
    for px, py, sx, fdx in TOWERS:
        spine = zig((px, py), (px + fdx, BASE + 30), 9, 7, zr)
        left = zig((sx - 6, BASE + 30), (sx, ken(sx)), 6, 6, zr)
        top = [(x, ken(x) - 1) for x in np.arange(sx, px + 0.1, 3.0)]
        shades.append(top + spine + left)
    msh = v.mask(shades) * mk
    v.bokashi(msh, p["sh"], 160, p["sh2"], 430, alpha=0.95)
    # organ-pipe columns on the lit faces of Batian and Nelion: a few long carved strokes down the fall line
    cr = np.random.default_rng(33)
    cols = []
    for x0 in (772, 781, 816, 824, 832, 732, 744):
        y0 = ken(x0) + cr.uniform(8, 18)
        L = cr.uniform(60, 140)
        cols.append(zig((x0, y0), (x0 - 2 + cr.uniform(-3, 3), y0 + L), 5, 1.5, cr))
    v.keyline(cols, p["sh"], 1.1, var=0.4, seed=34, alpha=0.55, many=True)
    # snow only in the couloirs and on ledges: tapered streaks from the notches, a small hanging glacier under the Gate
    sn = np.random.default_rng(41)
    streaks = []
    for x0, y0, L, w, lean in ((788, 194, 120, 9, -10), (722, 212, 80, 6, -8), (694, 252, 52, 5, -4), (602, 286, 46, 6, -6),
                               (656, 266, 38, 4, -3), (840, 222, 70, 6, -6), (580, 266, 30, 4, -2)):
        pts_ = zig((x0, y0), (x0 + lean, y0 + L), 5, 2.0, sn)
        left = [(x - w * (1 - k / 5) * 0.5, y) for k, (x, y) in enumerate(pts_)]
        right = [(x + w * (1 - k / 5) * 0.5 + 1, y) for k, (x, y) in enumerate(pts_)]
        streaks.append(left + right[::-1])
    # c8: the short ledge slivers (horizontal white dashes) read as floating flecks at app size: left out
    for x0, y0, w in ():
        streaks.append([(x0, y0), (x0 + w, y0 + w * 0.12), (x0 + w - 4, y0 + w * 0.12 + 4), (x0 + 3, y0 + 3.5)])
    ms = v.mask(streaks) * mk
    v.fill(ms, p["snow"], alpha=0.95)
    v.fill(ms * msh, p["snowsh"], alpha=0.75)
    v.keyline(sky_line, p["key"], 1.1, seed=1)
    # --- scree fans and moraine below the towers -------------------------------------------------------------
    sr2 = np.random.default_rng(51)
    top = []
    for x in np.arange(280, 1240.1, 8.0):
        # pale scree cones under the towers; on the outer shoulders the scree runs up to the skyline itself
        cones = sum(a * max(0.0, 1 - abs(x - cx) / cw) ** 1.3 for cx, cw, a in ((560, 70, 56), (664, 60, 40), (772, 90, 74), (860, 60, 52)))
        flank = min(1.0, max(0.0, (528 - x) / 36) + max(0.0, (x - 884) / 36))
        inner = max(ken(x) + 26, 410 - cones + 3 * math.sin(x / 17.0))
        top.append((x, flank * (ken(x) + 2) + (1 - flank) * inner))
    v.bokashi(v.mask([top + [(1240, HEAD + 4), (280, HEAD + 4)]]), p["scree"], 370, p["scree2"], HEAD)
    # a few long gully lines in the scree (fall lines of the fans)
    gl = []
    for cx in (500, 538, 640, 668, 744, 786, 884, 920):
        y0 = float(np.interp(cx, [q[0] for q in top], [q[1] for q in top])) + 4
        gl.append([(cx, y0), (cx - 6, y0 + 26 + (cx % 7) * 3)])
    v.keyline(gl, p["scree2"], 1.0, var=0.3, seed=52, alpha=0.6, many=True)
    # --- the valley walls: olive moorland with crags, pin-cushioned with groundsels ---------------------------
    wr = np.random.default_rng(61)
    lw = [(-20, 286), (60, 280), (140, 296), (220, 322), (300, 360), (380, 400), (460, 436), (540, 466), (610, HEAD + 2)]
    lw = [(x + wr.uniform(-2, 2), y + wr.uniform(-2, 2)) for x, y in lw]
    rw = [(1300, 236), (1230, 250), (1150, 282), (1070, 330), (990, 380), (910, 424), (830, 458), (740, HEAD + 2)]
    rw = [(x + wr.uniform(-2, 2), y + wr.uniform(-2, 2)) for x, y in rw]
    mlw = v.mask([lw + [(610, bot + 5), (-20, bot + 5)]])
    mrw = v.mask([rw + [(740, bot + 5), (1300, bot + 5)]])
    # the left wall faces the afternoon sun (lit), the right wall faces away (shade)
    v.bokashi(mlw, p["wall"], 290, p["wall2"], 640)
    v.bokashi(mrw, p["wall2"], 240, p["wallsh"], 640)
    # broken crag bands following the slope (strata), short and uneven
    crags = []
    for (x0, y0, x1, y1), m_ in (((40, 330, 380, 430), 0), ((20, 400, 300, 470), 0), ((1240, 300, 960, 420), 1), ((1270, 380, 1000, 470), 1)):
        n = 6
        for k in range(n):
            if wr.random() < 0.35:
                continue
            t0, t1 = k / n, (k + wr.uniform(0.45, 0.8)) / n
            ax, ay = x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0 + wr.uniform(-3, 3)
            bx, by = x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1
            th = wr.uniform(4, 9)
            crags.append([(ax, ay), (bx, by), (bx - 3, by + th * 0.8), (ax + 2, ay + th)])
    mcr = v.mask(crags)
    # c8: the short crag dashes floated on the smooth walls like slashes: left out (alpha 0 keeps the seeds)
    v.fill(mcr * mlw, p["crag"], alpha=0.0)
    v.fill(mcr * mrw, p["crag"], alpha=0.0)
    v.keyline(lw, p["wall2"], 1.2, seed=62)
    v.keyline(rw, p["wallsh"], 1.2, seed=63)
    # --- the flat valley floor (tussock), widening toward us, bounded by the walls' rounded moraine toes --------
    tr = np.random.default_rng(66)
    lb = [(600, HEAD)]
    for x, y in ((530, 496), (470, 514), (400, 534), (330, 566), (250, 596), (170, 628), (80, 662), (-20, 690)):
        lb.append((x + tr.uniform(-6, 6), y + tr.uniform(-4, 4)))
    rb = [(760, HEAD)]
    for x, y in ((830, 498), (900, 518), (970, 544), (1050, 574), (1130, 604), (1210, 640), (1300, 680)):
        rb.append((x + tr.uniform(-6, 6), y + tr.uniform(-4, 4)))

    def smooth(pts_, n=6):
        out = []
        for (x0, y0), (x1, y1) in zip(pts_[:-1], pts_[1:]):
            for k in range(n):
                t = k / n
                out.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + 5 * math.sin(math.pi * t) * (1 + (y0 - HEAD) / 120)))
        return out + [pts_[-1]]

    lbs, rbs = smooth(lb), smooth(rb)
    mfl = v.mask([lbs + [(-20, bot + 5), (1300, bot + 5)] + rbs[::-1]])
    v.bokashi(mfl, p["floor"], HEAD, p["floor2"], bot)
    # tussock texture: a few long calm lenses of darker grass, thinner and shorter with distance
    lens = []
    for k in range(16):
        y = HEAD + 20 + (bot - HEAD) * (k / 16) ** 1.3 + tr.uniform(-4, 4)
        t = (y - HEAD) / (bot - HEAD)
        L = (60 + 260 * t) * tr.uniform(0.6, 1.2)
        x = tr.uniform(-40, 1280 - L * 0.5)
        th = 1.5 + 7 * t
        lens.append([(x, y), (x + L * 0.5, y - th * 0.6), (x + L, y), (x + L * 0.5, y + th * 0.4)])
    v.fill(v.mask(lens) * mfl, p["floor2"], alpha=0.5)
    # the floor's edges where it meets the walls: a darker carved foot line
    v.keyline(lbs, p["floor2"], 1.2, seed=64)
    v.keyline(rbs, p["floor2"], 1.2, seed=65)
    # the stream: one meandering ribbon from the valley head, widening toward us
    left, right = [], []
    for y in np.arange(HEAD + 2, bot + 6, 4.0):
        t = (y - HEAD) / (bot - HEAD)
        cx = 690 - 120 * t + 60 * math.sin(t * 7.5) * t ** 0.6
        w = 1.5 + 26 * t ** 1.4
        left.append((cx - w / 2, y))
        right.append((cx + w / 2, y))
    mst = v.mask([left + right[::-1]])
    v.bokashi(mst, p["stream2"], HEAD, p["stream"], bot)
    # --- Shipton's Camp at the valley head: the stone bunkhouse with its green iron roof, and tents ---------------
    hx, hy = 682.0, HEAD - 1
    v.fill(v.mask([[(hx - 16, hy), (hx - 16, hy - 6), (hx + 16, hy - 6), (hx + 16, hy)]]), p["hut"])
    v.fill(v.mask([[(hx + 4, hy), (hx + 4, hy - 6), (hx + 16, hy - 6), (hx + 16, hy)]]), p["hutsh"])
    v.fill(v.mask([[(hx - 18, hy - 5.5), (hx - 12, hy - 10), (hx + 12, hy - 10), (hx + 18, hy - 5.5)]]), p["roof"])
    v.fill(v.mask([[(hx - 10 + 7 * k, hy - 4), (hx - 8 + 7 * k, hy - 4), (hx - 8 + 7 * k, hy - 2), (hx - 10 + 7 * k, hy - 2)] for k in range(3)]),
           p["win"])
    for k, (tx, c) in enumerate(zip((hx + 26, hx + 36, hx - 30), p["tents"])):
        v.fill(v.mask([[(tx - 4, hy + 1), (tx, hy - 4), (tx + 4, hy + 1)]]), c)
    if mode == "night":
        v.radial(v.ellipse_mask([(hx, hy - 4, 40, 18)]), "#ffcf7a", hx, hy - 4, 2, 40, alpha=0.35)
    # --- giant groundsels: pin-cushion dots on the walls far away, groves at mid distance, a few near ---------------
    gr = np.random.default_rng(71)
    dots_far, dots_lit = [], []
    for _ in range(520):
        side = gr.random() < 0.5
        if side:
            x = gr.uniform(-10, 560)
            ytop = float(np.interp(x, [q[0] for q in lw], [q[1] for q in lw]))
            yb = float(np.interp(x, [q[0] for q in lbs][::-1], [q[1] for q in lbs][::-1]))
        else:
            x = gr.uniform(780, 1290)
            ytop = float(np.interp(x, [q[0] for q in rw][::-1], [q[1] for q in rw][::-1]))
            yb = float(np.interp(x, [q[0] for q in rbs], [q[1] for q in rbs]))
        if yb - ytop < 24:
            continue
        y = gr.uniform(ytop + 14, yb - 4)
        # denser and larger lower down (nearer); thinned near the skyline
        if gr.random() > (y - ytop) / max(1.0, yb - ytop) + 0.15:
            continue
        r = 0.9 + 1.8 * (y - 300) / 400
        dots_far.append((x, y, r))
    for x, y, r in dots_far:
        dots_lit.append((x + r * 0.3, y - r * 0.4, r * 0.55))
    v.fill(v.ellipse_mask([(x, y, r, r * 0.8) for x, y, r in dots_far]), p["ros"], alpha=0.9)
    v.fill(v.ellipse_mask([(x, y, r, r * 0.8) for x, y, r in dots_lit]) * mlw, p["ros2"], alpha=0.8)
    # mid and near plants: sizes by distance (one metre scale per distance band)
    sks, arms, ros, lobs, helis = [], [], [], [], []
    plants = [  # (x, ground y, height px)  groundsels ~4-6 m, lobelias ~2 m
        (150, 650, 46), (182, 656, 34), (224, 646, 40), (1080, 650, 42), (1118, 662, 50), (1160, 652, 32),
        (72, 760, 120), (118, 784, 92), (1176, 776, 132), (1222, 800, 104), (470, 560, 18), (500, 566, 14),
        (930, 566, 16), (966, 560, 20), (380, 600, 24), (1004, 600, 26)]
    for x, yb, h in plants:
        a, b, c = groundsel(x, yb, h, gr)
        sks.append(a)
        arms += b
        ros += c
    for x, yb, h in ((262, 662, 22), (296, 690, 30), (1036, 676, 26), (330, 770, 46), (990, 790, 54)):
        lobs.append(lobelia(x, yb, h))
    hb = np.random.default_rng(73)
    shadows = []
    for x, yb, w in ((380, 800, 70), (850, 812, 90), (240, 730, 40), (1060, 740, 44), (560, 720, 30)):
        # c9 (own review: the silver bushes read as white puffs pasted on the ground): each sits on a flat
        # ground shadow; heads tinted toward the sage of the real plant (below)
        shadows.append((x + w * 0.05, yb + 1, w * 0.62, w * 0.09))
        # a silver everlasting bush: a cluster of small rounded lobes on a flat foot
        for k in range(6):
            lx = x + (k - 2.5) * w * 0.16 + hb.uniform(-3, 3)
            lr_ = w * hb.uniform(0.13, 0.2) * (1 - abs(k - 2.5) * 0.1)
            helis.append((lx, yb - lr_ * 0.8 - (1 - abs(k - 2.5) / 3) * w * 0.12, lr_, lr_ * 0.85))
    v.fill(v.ellipse_mask(shadows), p["floor2"], alpha=0.6)
    v.fill(v.ellipse_mask(helis) * v.mask([[(-40, 0), (1320, 0), (1320, 900), (-40, 900)]]), wb.mix(p["heli2"], p["lob2"], 0.35))
    v.fill(v.ellipse_mask([(x - r * 0.2, y - ry * 0.25, r * 0.72, ry * 0.65) for x, y, r, ry in helis]), wb.mix(p["heli"], p["lob"], 0.3))
    v.fill(v.mask(lobs), p["lob2"])
    v.fill(v.mask([[(q[0], q[1]) for q in l[3:]] + [(l[3][0], l[0][1])] for l in lobs]), p["lob"])
    v.fill(v.mask(sks), p["skirt"])
    # the dead-leaf skirt: short carved ticks (shaggy), only on the plants big enough to show them
    ticks = []
    for (x, yb, h), sk in zip(plants, sks):
        if h < 40:
            continue
        for k in range(int(h / 9)):
            ty = yb - 4 - k * 6.5
            if ty < yb - h * 0.58:
                break
            tx = x + ((k * 37) % 7 - 3) * h * 0.012
            ticks.append([(tx - h * 0.05, ty), (tx + h * 0.04, ty + 3)])
    v.keyline(ticks, p["trunk"], 1.0, var=0.3, seed=74, alpha=0.6, many=True)
    # the arms wear the same dead-leaf skirt up to the rosettes (no bare sticks), carved apart by the trunk ink
    v.fill(v.mask(arms), p["skirt"])
    v.keyline([[a[0], a[1]] for a in arms] + [[a[3], a[2]] for a in arms], p["trunk"], 0.9, var=0.2, seed=75, alpha=0.7, many=True)
    # rosettes: a cabbage head with pointed leaves fanning up and out (not a ball, not a parasol)
    leaves = []
    for x, y, r, ry in ros:
        for k in range(7):
            a = math.radians(-165 + k * 25)
            L = r * (1.25 if 1 <= k <= 5 else 1.05)
            ca, sa = math.cos(a), math.sin(a)
            wd = r * 0.3
            leaves.append([(x - sa * wd, y + ca * wd * 0.6), (x + ca * L, y + sa * L * 0.9), (x + sa * wd, y - ca * wd * 0.6)])
    v.fill(v.mask(leaves), p["ros"])
    v.fill(v.ellipse_mask(ros), p["ros"])
    v.fill(v.ellipse_mask([(x + r * 0.15, y - ry * 0.3, r * 0.7, ry * 0.55) for x, y, r, ry in ros]), p["ros2"])
    # a moraine boulder on the left of the floor, seated in the tussock
    bx, by = 520.0, 760.0
    bould = [(bx - 46, by), (bx - 40, by - 30), (bx - 14, by - 48), (bx + 22, by - 44), (bx + 44, by - 20), (bx + 48, by)]
    v.fill(v.mask([bould]), p["scree2"])
    v.fill(v.mask([[(bx - 40, by - 30), (bx - 14, by - 48), (bx + 22, by - 44), (bx + 6, by - 24), (bx - 30, by - 18)]]), p["scree"])
    v.keyline(bould, p["crag"], 1.2, seed=72)
    v.paper(0.010 if mode != "night" else 0.007)


def main():
    out = os.environ.get("WB_OUT", wb.NIGHT)
    t0 = time.time()
    for mode, name in [("noon", "mount-kenya-h12.00-app.png"), ("night", "mount-kenya-h21.00-app.png")]:
        v = wb.View(1280, 820, 0.0, 0.0, 1280.0, ss=3, seed=7)
        draw(v, mode)
        print(v.save(os.path.join(out, name)), round(time.time() - t0, 1))
    v = wb.wall_view(0.0, 20.0, 1280.0, ss=2)
    draw(v, "dusk")
    print(v.save(os.path.join(out, "wallpaper", "mount-kenya.png")), round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
