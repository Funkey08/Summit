"""Pico del Teide from El Portillo (Las Canadas), as a golden-age travel poster.

Run: nice uv run --with numpy --with pillow --with skia-python python teide.py
References: references/teide/notes.md; ref-1 (December: the cone striped with radial snow ribbons, thickest on the
right-hand north-east face, Montana Blanca's pale low dome at its left foot, a rust lava band and grey-green retama
domes on an ochre floor), ref-3 (the bare cone: the La Rambleta shoulder with the small pale Piton tip), ref-4
(rust lava blocks in the foreground), ref-2 (the long straight right flank).
The cone is hand-drawn from the photos (about 3:1 wide at its foot, flanks ~30 deg, summit at ~62% width); the
sun is off-frame left at noon in December (notes fault 5), so the north-east face on the right is in shade.
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from poster import (Svg, path, smooth_path, stars, render_all)

PAL = {
    "noon": dict(
        sky=[(0, "#1f4f9e"), (0.55, "#4f88c8"), (1, "#bcd6e6")],
        cone="#6a4a3e", cone_sh="#45323a", lava="#33262a", snow="#f7f5ee", snow_sh="#aeb8d4", piton="#dccaa0",
        blanca="#d6bc8c", blanca_sh="#b59a72", band="#3a2b28", band2="#2c2224", rust="#80482f", floor="#c99f62",
        floor2="#b08450", floor3="#94673c", ret="#8e9c7a", ret_sh="#687a5c", ret_lit="#aab496", block="#8c4a30",
        block_sh="#5e3024", spike="#6e4c3a", house="#c8b8a0", roof="#7a5a48", lamp=None, moon=None),
    "night": dict(
        sky=[(0, "#060924"), (0.6, "#171a50"), (1, "#383874")],
        cone="#2c2850", cone_sh="#1e1c3e", lava="#17152e", snow="#c8d0f0", snow_sh="#7e86bc", piton="#8a88b4",
        blanca="#6a6a9c", blanca_sh="#52527e", band="#141228", band2="#0e0d20", rust="#2c2240", floor="#3e3a62",
        floor2="#322e54", floor3="#262246", ret="#2e3458", ret_sh="#22274a", ret_lit="#40487a", block="#3a2a48",
        block_sh="#241a32", spike="#1e1a34", house="#4a4870", roof="#2a2846", lamp="#ffcf6a", moon=(1350, 125)),  # eve c4: app (1080, 100)
    "dawn": dict(
        sky=[(0, "#2c3482"), (0.45, "#7c5ea2"), (0.8, "#eaa08a"), (1, "#f8cc90")],
        cone="#8a5248", cone_sh="#523844", lava="#3a2632", snow="#ffd6c2", snow_sh="#a696c8", piton="#f2c49a",
        blanca="#e8b48e", blanca_sh="#b88a78", band="#3e2a30", band2="#2e2028", rust="#8a4a36", floor="#b88a68",
        floor2="#9a6e56", floor3="#7e5646", ret="#7e8070", ret_sh="#5e6056", ret_lit="#a8a088", block="#8e4a36",
        block_sh="#5a3028", spike="#5a3e3a", house="#c8a890", roof="#6a4a44", lamp=None, moon=None),
}

SUM = (1000.0, 226.0)


def cone_outline():
    """Left foot to right foot over the two-step top: La Rambleta shoulder, then El Piton's small steep tip."""
    return [(-10, 640), (180, 610), (330, 588), (470, 560), (600, 506), (720, 440), (820, 376), (900, 322),
            (946, 290), (962, 280), (978, 262), (994, 230), (1000, 226), (1008, 230), (1024, 263), (1044, 276),
            (1070, 290), (1150, 336), (1260, 400), (1380, 468), (1500, 532), (1610, 590)]


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    s.rect(0, 0, W, H, s.vgrad(c["sky"], 0, 640))
    if c["moon"]:
        moon = c["moon"]
        stars(s, random.Random(43), 300, 460, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        s.circle(*moon, 120, s.rgrad([(0, "#c9c3ef", 0.35), (1, "#c9c3ef", 0)], *moon, 120))
        s.circle(*moon, 42, "#fbf3d6")

    # ---- the cone: chocolate lava, the shaded north-east face, radial lava ribs and winter snow ribbons
    co = cone_outline()
    cd = path(co + [(1610, 700), (-10, 700)])
    s.p(cd, c["cone"])
    cc = s.clip(cd)
    s.add(f'<g clip-path="url(#{cc})">')
    sx, sy = SUM
    # the shade side: bounded by a stepped radial ridge falling right of the summit (never a ruler line)
    rs = random.Random(5)
    bnd = [(sx + 2, sy - 4)]
    for k in range(1, 8):
        t = k / 7
        y = sy + (700 - sy) * t
        x = sx + 12 + (y - sy) * 0.3 + rs.uniform(-6, 6)
        bnd.append((x, y))
        if k < 7:
            bnd.append((x + rs.uniform(6, 14), y + rs.uniform(14, 26)))
    s.p(path(bnd + [(1700, 700), (1700, 0), (sx + 2, 0)]), c["cone_sh"])

    # radial ribbons fan out from the shoulder: dark lava ribs and white snow in the gullies between them
    def ribbon(ang, r0, r1, w0, w1, col, wob):
        ca, sa = math.cos(ang), math.sin(ang)
        nx, ny = -sa, ca
        L, R = [], []
        n = 6
        for k in range(n + 1):
            t = k / n
            r = r0 + (r1 - r0) * t
            w = w0 + (w1 - w0) * t
            off = wob * math.sin(t * 3.1 + ang * 7)
            px, py = sx + ca * r + nx * off, sy + sa * r + ny * off
            L.append((px - nx * w / 2, py - ny * w / 2))
            R.append((px + nx * w / 2, py + ny * w / 2))
        tip = (sx + ca * (r1 + w1 * 0.8), sy + sa * (r1 + w1 * 0.8))
        s.p(path(L + [tip] + R[::-1]), col)

    rr = random.Random(11)
    # c5: snow as in ref-1/ref-2: a ragged cap round the shoulder whose lower edge breaks into many long fingers
    # running straight down the flanks in the gullies (spread over the whole cone, longer and denser on the right),
    # with a few dark lava ribs between them; each finger tapers to a point and wavers slightly.
    def finger(ang, r0, ln, w, col, bend=0.0, blunt=False):
        ca, sa = math.cos(ang), math.sin(ang)
        nx, ny = -sa, ca
        L, R = [], []
        n = 12
        tin = r0 > 155   # a streak that starts below the cap grows out of a point, never a square top
        for k in range(n + 1):
            t = k / n
            r = r0 + ln * t
            # c6: uneven widths along the gully (gentle pinches and swells), not one clean taper
            ww = w * (1 - 0.8 * t ** 1.5) * (0.85 + 0.3 * math.sin(t * 4.1 + r0))
            if tin:
                ww *= min(1.0, 0.15 + t * 3.5)
            off = bend * ln * t * t + rr.uniform(-1.0, 1.0)
            px, py = sx + ca * r + nx * off, sy + sa * r + ny * off
            L.append((px - nx * ww / 2, py - ny * ww / 2))
            R.append((px + nx * ww / 2, py + ny * ww / 2))
        if blunt:  # streak whose lower end is a ragged blunt patch, as in ref-1
            tipr = r0 + ln * 1.02
        else:
            tipr = r0 + ln * 1.08
        offt = bend * ln
        s.p(path(L + [(sx + ca * tipr + nx * offt, sy + sa * tipr + ny * offt)] + R[::-1]), col)

    # c6 (lead: "very regular radial spikes"): ref-1/ref-2 show snow lying in the gullies in uneven clusters:
    # wide merged bands and hairline streaks side by side, gaps of bare lava between groups, streaks that start
    # well below the cap, heavier on the centre-right face. Angles from +x, downward positive: the right flank runs
    # at ~31 deg, the left at ~146 deg.
    a = 34.0
    while a < 145:
        n_cl = rr.choice([1, 1, 2, 2, 3])          # gullies come in groups
        for j in range(n_cl):
            ang_d = a + j * rr.uniform(1.4, 2.6)
            if ang_d > 145:
                break
            ang = math.radians(ang_d)
            right = ang_d < 90
            shade = ang_d < 84
            edge_k = min(1.0, min(abs(ang_d - 31), abs(146 - ang_d)) / 9 + 0.55)
            heavy = 1.25 if 50 < ang_d < 95 else 0.85
            ln = rr.choice([rr.uniform(50, 120), rr.uniform(130, 230), rr.uniform(220, 340)]) * heavy * edge_k
            w = rr.choice([rr.uniform(5, 9), rr.uniform(10, 18), rr.uniform(20, 34)]) * (1.0 if right else 0.8)
            r0 = rr.uniform(100, 145) if rr.random() < 0.75 else rr.uniform(170, 250)   # some start low
            bend = rr.uniform(-0.05, 0.05)
            col = c["snow_sh"] if shade else c["snow"]
            if rr.random() < 0.14:
                finger(ang, rr.uniform(150, 200), ln * 0.55, rr.uniform(8, 12), c["lava"], bend)
            else:
                finger(ang, r0, ln, w, col, bend, blunt=rr.random() < 0.4)
                if w > 18 and rr.random() < 0.5:   # a wide band splits into a thin branch below
                    finger(ang + math.radians(rr.choice([-1, 1]) * rr.uniform(1.5, 3)), r0 + ln * 0.45,
                           ln * rr.uniform(0.4, 0.8), w * 0.35, col, bend)
        a += rr.choice([rr.uniform(3.0, 5.0), rr.uniform(6.0, 10.0), rr.uniform(10.0, 15.0)])
    # the cap: a ragged ring of snow round the shoulder, joining the fingers' roots
    cap = []
    for k in range(29):
        ang = math.radians(29 + 120 * k / 28)
        r = rr.uniform(110, 175) * rr.choice([1.0, 0.9, 0.8, 1.05])   # c6: no regular zigzag
        cap.append((sx + math.cos(ang) * r, sy + math.sin(ang) * r))
    s.p(path([(sx + 160, sy + 90)] + cap + [(sx - 160, sy + 100), (sx, sy - 40)]), c["snow"])
    s.p(path([(sx + 2, sy - 4)] + [p for p in cap if p[0] > sx + 22] + [(sx + 160, sy + 90)]), c["snow_sh"])
    # the snow-filled shoulder under the Piton and the Piton's pale sulphur-stained cap (ref-3)
    s.p(path([(938, 296), (962, 280), (978, 262), (1024, 263), (1044, 276), (1072, 292), (1040, 300), (1010, 290),
              (980, 300)]), c["snow"])
    s.p(path([(978, 262), (994, 230), (1000, 226), (1008, 230), (1024, 263), (1006, 268), (990, 266)]), c["piton"])
    s.p(path([(1000, 226), (1008, 230), (1024, 263), (1006, 268)]), c["blanca_sh"])
    if c["lamp"]:
        # one light at the Altavista refuge (3270 m) on the north-east flank, nothing more (notes fault 6)
        ax, ay = 1112, 352
        s.circle(ax, ay, 12, s.rgrad([(0, c["lamp"], 0.45), (1, c["lamp"], 0)], ax, ay, 12))
        s.rect(ax - 2, ay - 2, 4, 3, c["lamp"])
    s.add("</g>")

    # ---- Montana Blanca: a low, broad, pale pumice dome at the cone's left foot, streaked by the pumice slopes
    mb = [(330, 620), (400, 580), (480, 548), (560, 534), (640, 540), (720, 566), (790, 610)]
    md = smooth_path(mb, close=False) + " L790,700 L330,700 Z"
    s.p(md, c["blanca"])
    mc = s.clip(md)
    s.add(f'<g clip-path="url(#{mc})">')
    s.p(smooth_path([(600, 530), (660, 544), (730, 572), (800, 620), (800, 700), (640, 700), (630, 600)]), c["blanca_sh"])
    for (x0, x1) in [(470, 430), (540, 520), (690, 720)]:  # pale trail-7 pumice streaks
        s.p(path([(x0 - 4, 546), (x0 + 4, 546), (x1 + 10, 640), (x1 - 6, 640)]), c["piton"], 'fill-opacity="0.6"')
    s.add("</g>")

    # ---- the middle lava band: lumpy dark malpais with rusty tops (ref-1), two depths
    for (y0, amp, col, seed, step) in [(600, 22, "band", 3, 34), (636, 26, "band2", 4, 44)]:
        g = random.Random(seed)
        top = []
        x = -20.0
        while x < 1640:
            top.append((x, y0 - g.uniform(0, amp) - (8 if g.random() < 0.2 else 0)))
            x += g.uniform(step * 0.6, step * 1.4)
        s.p(smooth_path(top, close=False) + f" L1640,{H + 10} L-20,{H + 10} Z", c[col])
        g2 = random.Random(seed + 10)
        for (xa, ya), (xb, yb) in zip(top, top[1:]):  # rust caps on some of the lumps
            if g2.random() < 0.3 and xb - xa > 30:
                mx = (xa + xb) / 2
                my = min(ya, yb)
                w = (xb - xa) * 0.55
                s.p(smooth_path([(mx - w, my + 9), (mx - w * 0.4, my + 1), (mx + w * 0.3, my), (mx + w, my + 10),
                                 (mx, my + 7)]), c["rust"], 'fill-opacity="0.85"')

    # ---- the caldera floor: rolling ochre lapilli in three tones (far to near)
    s.p(smooth_path([(-10, 668), (300, 660), (700, 672), (1100, 662), (1610, 670)], close=False)
        + f" L1610,{H + 10} L-10,{H + 10} Z", c["floor"])
    s.p(smooth_path([(-10, 770), (400, 752), (820, 776), (1250, 756), (1610, 772)], close=False)
        + f" L1610,{H + 10} L-10,{H + 10} Z", c["floor2"])
    s.p(smooth_path([(-10, 900), (500, 880), (1000, 906), (1610, 884)], close=False)
        + f" L1610,{H + 10} L-10,{H + 10} Z", c["floor3"])

    # El Portillo's low stone visitor centre on the left of the floor (scaled with the retama at its depth)
    hx, hy = 210, 676
    s.rect(hx, hy - 12, 84, 12, c["house"])
    s.p(path([(hx - 4, hy - 12), (hx + 6, hy - 18), (hx + 78, hy - 18), (hx + 88, hy - 12)]), c["roof"])
    if c["lamp"]:
        for wx in (hx + 12, hx + 34, hx + 58):
            s.circle(wx + 3, hy - 6, 10, s.rgrad([(0, c["lamp"], 0.4), (1, c["lamp"], 0)], wx + 3, hy - 6, 10))
            s.rect(wx, hy - 8, 6, 4, c["lamp"])

    rg = random.Random(19)

    def retama(x, yb, w):
        """A dense dome of broom twigs: a lumpy dome of 1-3 merged mounds, a darker lower half; only the big near
        ones get a small lit cap (small ones repeated with a highlight read as clip-art hats)."""
        h = w * rg.uniform(0.45, 0.62)
        lobes = 1 if w < 30 else rg.choice([2, 2, 3])
        top = [(x - w / 2, yb)]
        n = 9
        for k in range(1, n):
            t = k / n
            a = math.pi * (1 - t)
            bump = 1 + (0.06 * math.sin(t * math.pi * lobes * 2 + w) if lobes > 1 else 0) + rg.uniform(-0.03, 0.03)
            top.append((x + math.cos(a) * w / 2, yb - math.sin(a) * h * bump))
        top.append((x + w / 2, yb))
        s.p(smooth_path(top, close=False) + " Z", c["ret"])
        s.p(smooth_path([(x - w * 0.47, yb), (x - w * 0.2, yb - h * 0.3), (x + w * 0.25, yb - h * 0.38),
                         (x + w * 0.5, yb)], close=False) + " Z", c["ret_sh"])
        if w > 90:
            s.p(smooth_path([(x - w * 0.3, yb - h * 0.62), (x - w * 0.16, yb - h * 0.84), (x - w * 0.02, yb - h * 0.88),
                             (x - w * 0.1, yb - h * 0.72)]), c["ret_lit"])

    def block(x, yb, w):
        """A rust-red scoria block with sharp edges and one shaded facet (ref-4)."""
        h = w * rg.uniform(0.45, 0.8)
        p = [(x - w / 2, yb), (x - w * 0.42, yb - h * 0.6), (x - w * 0.1, yb - h), (x + w * 0.2, yb - h * 0.9),
             (x + w / 2, yb - h * 0.35), (x + w * 0.46, yb)]
        s.p(path(p), c["block"])
        s.p(path([(x + w * 0.2, yb - h * 0.9), (x + w / 2, yb - h * 0.35), (x + w * 0.46, yb), (x + w * 0.05, yb),
                  (x + w * 0.1, yb - h * 0.5)]), c["block_sh"])

    # far floor: small domes in loose groups (2-5 px tall at 1 km grows to ~20 px at 200 m)
    for (gx, n) in [(120, 6), (420, 9), (760, 7), (1080, 10), (1420, 8)]:
        for _ in range(n):
            x = gx + rg.uniform(-120, 120)
            y = rg.uniform(680, 740)
            retama(x, y, (10 + (y - 670) * 0.35) * rg.uniform(0.6, 1.4))
    for _ in range(26):  # mid floor
        x = rg.uniform(0, 1600)
        y = rg.uniform(770, 880)
        if rg.random() < 0.3:
            block(x, y, (14 + (y - 760) * 0.25) * rg.uniform(0.6, 1.3))
        else:
            retama(x, y, (28 + (y - 760) * 0.5) * rg.uniform(0.6, 1.4))
    # tajinaste: dry brown flower spikes (2-3 m) standing among the retama in December
    for (x, yb, h) in [(560, 826, 70), (600, 836, 52), (1310, 812, 64), (930, 780, 36)]:
        w = h * 0.09
        s.p(smooth_path([(x - w, yb), (x - w * 0.9, yb - h * 0.5), (x, yb - h), (x + w * 0.9, yb - h * 0.5), (x + w, yb)]),
            c["spike"])
    # near: rust lava blocks bottom-left, a big framing retama bottom-right (cut by the frame bottom only)
    for (x, yb, w) in [(90, 990, 190), (240, 1010, 120), (380, 1000, 70), (30, 900, 90)]:
        block(x, yb, w)
    retama(1440, H + 30, 330)
    retama(1180, 990, 150)
    retama(760, 1000, 110)
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "teide", "dawn")
    print("mean s", sum(t) / len(t))
