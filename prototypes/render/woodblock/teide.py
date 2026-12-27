"""Pico del Teide from El Portillo, as a shin-hanga print (after Hiroshi Yoshida's mountain series).

Run: nice uv run -q --with numpy --with pillow python prototypes/render/woodblock/teide.py
Writes teide-h12.00-app.png (noon), teide-h21.00-app.png (moonlit night) and wallpaper/teide.png (dusk
alpenglow) into the night folder.

Composition from the photographs (references/teide/notes.md, ref-1): the great cone with straight flanks and a
two-step top (the La Rambleta shoulder and the small pale Piton cap), striped in winter by snow lying in the
gullies between dark lava ridges (ribbons of uneven length, width and spacing, thickest on the right face);
the pale pumice dome of Montana Blanca at its left foot; a dark lumpy band of lava flows with rusty tops; the
ochre lapilli floor of Las Canadas dotted with grey-green retama domes sized by distance, rust lava blocks and
dry tajinaste spikes; the El Portillo visitor centre low on the floor (lit at night). Light from the right.
"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import woodblock as wb  # noqa: E402

PAL = {
    "noon": dict(sky0="#1c4a9c", sky1="#c4daec", lit="#8e6e5a", lit2="#6a5048", sh="#514c66", sh2="#3c384e", key="#3a2e3a",
                 snow="#fafaf4", snowsh="#b2bcd8", cap="#ece2c6", blanca="#dccca8", blanca2="#b8a484", lava="#3e2c2a",
                 lava2="#7a4a36", floor="#cfa264", floor2="#a8743e", ret="#a4b08a", ret2="#6f7c5e", block="#7a3e2a",
                 block2="#a85a3a", spike="#5a3e2c", hut="#d8ccb4", hutsh="#9a8c78", roof="#6a5a4e", win="#3a3430"),
    "night": dict(sky0="#040818", sky1="#22306a", lit="#4a5288", lit2="#363e70", sh="#20244a", sh2="#181a3a", key="#0a0c26",
                  snow="#d8e0f6", snowsh="#7486bc", cap="#9aa4cc", blanca="#4a5484", blanca2="#343c68", lava="#0e1028",
                  lava2="#20244a", floor="#2c3260", floor2="#1a1e44", ret="#3a4a6a", ret2="#263250", block="#2a2a4c",
                  block2="#3a3a62", spike="#141834", hut="#3c4470", hutsh="#282e54", roof="#1c2040", win="#ffd27a"),
    "dusk": dict(sky0="#2a2c6c", sky1="#f4b488", lit="#c27a5e", lit2="#8a5250", sh="#5a4a6c", sh2="#443a58", key="#3a2438",
                 snow="#ffdcc8", snowsh="#b49ac4", cap="#ffd6b0", blanca="#e8b898", blanca2="#b08a84", lava="#3a2630",
                 lava2="#7a4a44", floor="#c08a5c", floor2="#8a5a44", ret="#9a9a7c", ret2="#666652", block="#6a3a32",
                 block2="#9a5440", spike="#4a3030", hut="#d0b4a0", hutsh="#8a7470", roof="#5a4444", win="#ffcf80"),
}

SKY = [(-20, 372), (60, 360), (140, 346), (220, 336), (290, 332), (360, 336), (430, 326), (500, 296), (570, 262),
       (630, 230), (672, 206), (700, 192), (718, 186), (734, 176), (746, 160), (756, 150), (764, 148), (774, 154),
       (786, 168), (798, 178), (820, 184), (846, 194), (900, 222), (980, 262), (1060, 302), (1140, 344), (1220, 384),
       (1300, 420)]
TX = np.array([p[0] for p in SKY], float)
TY = np.array([p[1] for p in SKY], float)
SX, SY = 764.0, 148.0
# c6: the cone printed larger (one factor in x and y about the summit keeps the true shape), so the mountain
# fills more of the frame and the plain below is shorter; everything on the ground moves down by DROP
KS = 1.22
DROP = (KS - 1) * (430 - SY)


def T(pts_):
    return [(SX + (x - SX) * KS, SY + (y - SY) * KS) for x, y in pts_]


_T = T(SKY)
_xs = np.arange(-20, 1300.1, 2.0)
SKY = list(zip(_xs, np.interp(_xs, [q[0] for q in _T], [q[1] for q in _T])))
TX = np.array([p[0] for p in SKY], float)
TY = np.array([p[1] for p in SKY], float)
FOOT = 430.0 + DROP


def sky(x):
    return float(np.interp(x, TX, TY))


def zig(p0, p1, n, amp, rng, bow=0.5):
    out = [p0]
    for k in range(1, n):
        t = k / n
        out.append((p0[0] + (p1[0] - p0[0]) * t + (1 if k % 2 else -1) * rng.uniform(0.3, 1.0) * amp * math.sin(t * math.pi) ** bow,
                    p0[1] + (p1[1] - p0[1]) * t))
    out.append(p1)
    return out


def ribbon(x0, y0, ang, L, w, rng):
    """A snow ribbon lying in a gully: runs down the fall line (radial from the summit), wavers, tapers,
    and sometimes breaks into two pieces."""
    pts_ = []
    n = 8
    for k in range(n + 1):
        t = k / n
        pts_.append((x0 + math.cos(ang) * L * t + 3.5 * math.sin(t * 5.0 + x0) * (k > 0), y0 + math.sin(ang) * L * t))
    nx, ny = -math.sin(ang), math.cos(ang)
    wid = [w * (0.55 + 0.45 * math.sin(math.pi * min(1.0, t * 1.4))) * (1 - 0.7 * t) * rng.uniform(0.8, 1.2)
           for t in np.linspace(0, 1, n + 1)]
    left = [(x + nx * wv / 2, y + ny * wv / 2) for (x, y), wv in zip(pts_, wid)]
    right = [(x - nx * wv / 2, y - ny * wv / 2) for (x, y), wv in zip(pts_, wid)]
    return left + right[::-1]


def draw(v, mode):
    p = PAL[mode]
    fw = v.W / v.s
    bot = v.fy0 + v.H / v.s
    full = np.ones((v.H, v.W), dtype=np.float32)
    v.bokashi(full, p["sky0"], v.fy0, p["sky1"], 430 + DROP, gamma=0.8)
    if mode == "night":
        mx, my = 1070.0, max(112.0, v.fy0 + 90)
        v.radial(full, "#46589a", mx, my, 20, 220, alpha=0.5)
        sr = np.random.default_rng(5)
        stars = [(sr.uniform(v.fx0, v.fx0 + fw), sr.uniform(v.fy0, 400)) for _ in range(240)]
        stars = [s for s in stars if math.hypot(s[0] - mx, s[1] - my) > 90 and s[1] < sky(s[0]) - 16]
        v.dots(stars[:160], "#e9ecf8", 0.8, alpha=0.8)
        v.dots(stars[160:], "#f2f2fa", 1.3, alpha=0.95)
        v.fill(v.ellipse_mask([(mx, my, 23, 23)]), "#f6efcf")
    if mode == "dusk":
        v.radial(full, "#ffcf9e", v.fx0 + fw * 0.08, 400, 40, 620, alpha=0.4)
    # --- the cone ------------------------------------------------------------------------------------------
    xs = np.arange(-20, 1300.1, 3.0)
    line = [(x, sky(x)) for x in xs]
    mc = v.mask([line + [(1300, FOOT + 60), (-20, FOOT + 60)]])
    v.bokashi(mc, p["lit"], 150, p["lit2"], FOOT, gamma=0.9)
    # the shade face: left of a zigzag spine from the summit, a long shape down the cone
    zr = np.random.default_rng(21)
    spine = zig((SX - 2, SY + 2), (660, FOOT + 40), 12, 9, zr)
    shade = [(x, sky(x) - 1) for x in np.arange(-20, SX + 0.1, 3.0)] + spine + [(-20, FOOT + 40)]
    msh = v.mask([shade]) * mc
    v.bokashi(msh, p["sh"], 170, p["sh2"], FOOT, alpha=0.95)
    # winter snow in the gullies: ribbons radial from the summit, uneven in length, width and spacing,
    # thickest on the right (north-east) face, few and short on the shaded left face
    sr2 = np.random.default_rng(31)
    ribs = []
    a = math.radians(160)
    while a > math.radians(22):
        dx, dy = math.cos(a), math.sin(a)
        # where this fall line leaves the skyline (start a little below the Rambleta shoulder)
        r0 = (sr2.uniform(26, 60) + (sr2.uniform(0, 110) if sr2.random() < 0.55 else 0.0)) * KS
        x0, y0 = SX + dx * r0, SY + dy * r0
        if y0 < sky(x0) + 6:
            y0 = sky(x0) + 6
        right = dx > 0
        L = sr2.uniform(70, 260) * (1.0 if right else 0.55) * KS
        w = sr2.uniform(5, 17) * (1.0 if right else 0.6) * 1.1
        if sr2.random() < (0.85 if right else 0.45):
            # gullies do not all aim at the summit: shift each start along the flank and turn it a little
            x0 += sr2.uniform(-22, 22)
            y0 = max(y0, sky(x0) + 6)
            a_g = a + sr2.uniform(-0.09, 0.09)
            ribs.append(ribbon(x0, y0, a_g, L, w, sr2))
            if sr2.random() < 0.3:  # a lower, broken piece further down the same gully
                L2 = L * sr2.uniform(0.3, 0.6)
                ribs.append(ribbon(x0 + math.cos(a_g) * (L + 14), y0 + math.sin(a_g) * (L + 14), a_g, L2, w * 0.7, sr2))
        a -= math.radians(sr2.uniform(3.5, 11.0))
    msn = v.mask(ribs) * mc
    v.fill(msn, p["snow"], alpha=0.95)
    v.fill(msn * msh, p["snowsh"], alpha=0.8)
    # the Piton: the small, steeper summit cone, pale sulphur-stained pumice with snow
    cap = T([(734, 176), (746, 160), (756, 150), (764, 148), (774, 154), (786, 168), (798, 178), (786, 184), (770, 178),
             (756, 182), (744, 180)])
    v.fill(v.mask([cap]), p["cap"])
    v.fill(v.mask([T([(734, 176), (746, 160), (756, 150), (764, 148), (760, 166), (754, 180), (744, 180)])]), p["snowsh"], alpha=0.55)
    v.keyline(line, p["key"], 1.1, seed=1)
    # --- Montana Blanca: the pale pumice dome at the cone's left foot ------------------------------------------
    mb = T([(x, 404 - 86 * max(0.0, 1 - ((x - 280) / 330) ** 2) ** 0.7 + 2 * math.sin(x / 19.0)) for x in np.arange(140, 700.1, 6.0)])
    mb = [(-20, mb[0][1])] + [q for q in mb if q[0] > -20]
    mmb = v.mask([mb + [(mb[-1][0], FOOT + 40), (-20, FOOT + 40)]])
    v.bokashi(mmb, p["blanca"], 320 + DROP * 0.6, p["blanca2"], FOOT)
    br = np.random.default_rng(41)
    streaks = []
    for x0 in (120, 190, 260, 330, 380, 440):
        y0 = float(np.interp(x0, [q[0] for q in mb], [q[1] for q in mb])) + 4
        L = br.uniform(20, 46)
        streaks.append([(x0, y0), (x0 + 4, y0), (x0 + 10 + L * 0.3, y0 + L), (x0 + 6 + L * 0.3, y0 + L)])
    v.fill(v.mask(streaks) * mmb, p["blanca2"], alpha=0.55)
    v.keyline(mb, p["blanca2"], 1.0, seed=42)
    # --- the lava band: angular blocks with rusty tops (malpais) ------------------------------------------------
    lr = np.random.default_rng(51)
    lt = []
    x = -20.0
    while x < 1310:
        w = lr.uniform(26, 90)
        h = lr.uniform(4, 16)
        base = 414 + DROP + 8 * math.sin(x / 140.0)
        lt += [(x, base), (x + w * 0.25, base - h), (x + w * 0.6, base - h * lr.uniform(0.6, 1.0)), (x + w, base - lr.uniform(0, 6))]
        x += w
    ml = v.mask([lt + [(1310, bot + 5), (-20, bot + 5)]])
    v.bokashi(ml, p["lava"], 390, p["lava"], 480)
    tops = []
    for (x0, y0), (x1, y1) in zip(lt[1::4], lt[2::4]):
        tops.append([(x0, y0), (x1, y1), (x1 - 2, y1 + 5), (x0 + 3, y0 + 6)])
    v.fill(v.mask(tops) * ml, p["lava2"], alpha=0.85)
    v.keyline(lt, p["lava"], 1.0, seed=52)
    # --- the caldera floor: ochre lapilli in calm rolling bands -------------------------------------------------
    fl = [(x, 452 + DROP + 10 * math.sin(x / 160.0 + 0.7) + 5 * math.sin(x / 47.0)) for x in np.arange(-20, 1310.1, 8.0)]
    mf = v.mask([fl + [(1310, bot + 5), (-20, bot + 5)]])
    v.bokashi(mf, p["floor"], 460 + DROP, p["floor2"], bot)
    fr = np.random.default_rng(61)
    bands = []
    for k in range(9):
        y = 500 + DROP + k * 30 + fr.uniform(-8, 8)
        L = fr.uniform(200, 520)
        x0 = fr.uniform(-80, 1180)
        th = 3 + k * 1.2
        bands.append([(x0, y), (x0 + L * 0.5, y - th * 0.5), (x0 + L, y), (x0 + L * 0.5, y + th * 0.5)])
    v.fill(v.mask(bands) * mf, p["floor2"], alpha=0.4)
    v.keyline(fl, p["floor2"], 1.0, seed=62)
    # the El Portillo visitor centre: a low stone building on the far floor (lit windows at night)
    hx, hy = 1010.0, 484.0 + DROP
    v.fill(v.mask([[(hx - 30, hy), (hx - 30, hy - 8), (hx + 30, hy - 8), (hx + 30, hy)]]), p["hut"])
    v.fill(v.mask([[(hx + 8, hy), (hx + 8, hy - 8), (hx + 30, hy - 8), (hx + 30, hy)]]), p["hutsh"])
    v.fill(v.mask([[(hx - 32, hy - 7.5), (hx - 28, hy - 11), (hx + 28, hy - 11), (hx + 32, hy - 7.5)]]), p["roof"])
    v.fill(v.mask([[(hx - 24 + 9 * k, hy - 5.5), (hx - 21 + 9 * k, hy - 5.5), (hx - 21 + 9 * k, hy - 2.5), (hx - 24 + 9 * k, hy - 2.5)]
                   for k in range(6)]), p["win"])
    if mode == "night":
        v.radial(v.ellipse_mask([(hx, hy - 5, 60, 22)]), "#ffcf7a", hx, hy - 5, 2, 60, alpha=0.3)
        v.dots(T([(782, 186)]), "#ffe0a0", 1.4)  # the cable-car upper station at La Rambleta
    # --- retama domes, lava blocks and dry tajinaste spikes, sized by distance ------------------------------------
    # c9 (thumbnail review: an even scatter of same-shaped bubbles read as repeated clip-art): retama grow in
    # loose stands; fewer domes, each broader than tall (broom hemispheres), clustered 1-6 per stand with
    # open floor between, each seated on its own flat ground shadow
    rr = np.random.default_rng(71)
    domes = []
    for _ in range(26):
        y0 = 470 + DROP + (bot + 20 - 470 - DROP) * rr.random() ** 1.1
        s0 = 3 + 46 * ((y0 - 455 - DROP) / (bot - 455 - DROP)) ** 1.6
        x0 = rr.uniform(-10, 1290)
        for _k in range(int(rr.integers(1, 7))):
            y = y0 + rr.normal(0, 0.18 * s0)
            s = 3 + 46 * (max(0.0, y - 455 - DROP) / (bot - 455 - DROP)) ** 1.6  # px per 3 m dome at this distance
            w = s * rr.uniform(0.6, 1.35)
            x = x0 + rr.normal(0, 1.6 * s0)
            if y - w * 0.5 < 466 + DROP or x < -w or x > 1280 + w:
                continue
            domes.append((x, y, w))
    domes.sort(key=lambda d: d[1])
    for x, y, w in domes:
        # a retama dome: a broad bushy mound, lit cap on the right, flat foot on its own shadow
        v.fill(v.ellipse_mask([(x - w * 0.1, y - w * 0.02, w * 0.95, w * 0.12)]), p["floor2"], alpha=0.55)
        cut = v.mask([[(x - w, y - w * 1.2), (x + w, y - w * 1.2), (x + w, y), (x - w, y)]])
        lobes = [(x, y - w * 0.22, w * 0.62, w * 0.42), (x - w * 0.32, y - w * 0.16, w * 0.34, w * 0.3),
                 (x + w * 0.3, y - w * 0.18, w * 0.36, w * 0.34)]
        v.fill(v.ellipse_mask(lobes) * cut, p["ret2"])
        v.fill(v.ellipse_mask([(x + w * 0.12, y - w * 0.38, w * 0.4, w * 0.24), (x + w * 0.36, y - w * 0.28, w * 0.22, w * 0.18)]) * cut,
               p["ret"])
    blocks = []
    for x, y, s in ((140, 600, 24), (420, 670, 38), (880, 630, 28), (1120, 720, 56), (230, 770, 64), (660, 585, 14)):
        blocks.append([(x - s, y), (x - s * 0.7, y - s * 0.55), (x - s * 0.1, y - s * 0.75), (x + s * 0.6, y - s * 0.5),
                       (x + s, y)])
    v.fill(v.mask(blocks), p["block"])
    v.fill(v.mask([[b[1], b[2], b[3], (b[3][0] - 4, b[3][1] + 6), (b[1][0] + 4, b[1][1] + 6)] for b in blocks]), p["block2"])
    spikes = []
    for x, y, h in ((330, 630, 42), (352, 636, 30), (960, 690, 62), (760, 570, 16), (1190, 620, 36)):
        spikes.append([(x - h * 0.05, y), (x - h * 0.06, y - h * 0.6), (x, y - h), (x + h * 0.06, y - h * 0.6), (x + h * 0.05, y)])
    v.fill(v.mask(spikes), p["spike"])
    v.paper(0.010 if mode != "night" else 0.007)


def main():
    out = os.environ.get("WB_OUT", wb.NIGHT)
    t0 = time.time()
    for mode, name in [("noon", "teide-h12.00-app.png"), ("night", "teide-h21.00-app.png")]:
        v = wb.View(1280, 820, 0.0, 0.0, 1280.0, ss=3, seed=7)
        draw(v, mode)
        print(v.save(os.path.join(out, name)), round(time.time() - t0, 1))
    v = wb.wall_view(0.0, 20.0, 1280.0, ss=2)
    draw(v, "dusk")
    print(v.save(os.path.join(out, "wallpaper", "teide.png")), round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
