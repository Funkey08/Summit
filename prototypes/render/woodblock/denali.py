"""Denali from Reflection Pond (Wonder Lake), as a shin-hanga print.

Run: nice uv run -q --with numpy --with pillow python prototypes/render/woodblock/denali.py
Writes denali-h12.00-app.png (noon), denali-h21.00-app.png (moonlit night) and wallpaper/denali.png
(alpenglow at dusk) into the night folder.

From the pond (references/denali/notes.md, ref-1): a broad white wall about three times wider than tall with
two near-equal rounded summit humps slightly right of centre, ridges stepping down gently to the left and
more steeply to the right; almost all snow, rock only as dark ribs low on the faces; brown-grey and rust
foothills with snow in the gullies hide the massif's base; a flat tundra lowland with the pale braided
McKinley River; the still pond mirrors the massif (the mirror axis is the horizon, data horizonY 690);
the near bank is red-gold dwarf birch and willow with a few narrow black spruce.
"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import woodblock as wb  # noqa: E402

D = wb.load_peak("denali")
L2, L3 = (np.array(D["layers"][i]["ridge"], dtype=float) for i in (2, 3))
XS = np.arange(401) * 4.0
SX, SY = 756.0, 262.0
HZ = 690.0          # horizon (mirror axis)
SHORE = 742.0       # the near bank's lip over the water
K = 0.5             # reflection squeeze (poster liberty so the summit's mirror fits the frame)

PAL = {
    "noon": dict(sky0="#2a58a8", sky1="#cfe0ee", snow="#fbfbf7", snowsh="#b4c4e2", snowsh2="#8a9cc8", rock="#7e7486", rock2="#5a5266",
                 key="#5a6896", hill="#8a7464", hill2="#5e5050", hillsh="#6a5a5e", hillkey="#463a40", gully="#e8ecf2",
                 flat="#6e7a4e", flat2="#56603e", river="#c8ccc8", water="#3a5a8a", water2="#1e3460", ripple="#c8d8ec",
                 bank="#806036", bank2="#4a3a26", birch="#c4582e", willow="#d6a63a", spruce="#22301e", sprkey="#141c14",
                 cloud="#ffffff", cloudsh2="#aab8d4"),
    "night": dict(sky0="#060a24", sky1="#2a3a72", snow="#c8d4ee", snowsh="#6a7cb0", snowsh2="#4a5a90", rock="#262c50", rock2="#1a1e3c",
                  key="#28345e", hill="#22284a", hill2="#161a34", hillsh="#1a1e3a", hillkey="#0e1026", gully="#4a5888",
                  flat="#181e38", flat2="#121630", river="#3a4878", water="#16204a", water2="#0a1030", ripple="#5a6aa0",
                  bank="#1e1e34", bank2="#141428", birch="#2a2238", willow="#2e2c40", spruce="#0a0c1c", sprkey="#05060f",
                  cloud="#5a6c9e", cloudsh2="#33427a"),
    "dusk": dict(sky0="#2c2e6c", sky1="#f6b88e", snow="#ffd8c6", snowsh="#b49ac4", snowsh2="#8a7aac", rock="#6a5060", rock2="#4a3a4e",
                 key="#6a4e7a", hill="#7a5a5a", hill2="#4e3a44", hillsh="#5e4650", hillkey="#3a2a34", gully="#e8c8c4",
                 flat="#5a5640", flat2="#3e3a30", river="#d8b8b0", water="#4a4a80", water2="#262a58", ripple="#f0c8b8",
                 bank="#8a5a34", bank2="#5a3a28", birch="#b04a2e", willow="#c89040", spruce="#1e1e1e", sprkey="#101010",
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


def local_peaks(r, win=15, depth=18.0):
    out = []
    for i in range(win, 401 - win):
        seg = r[i - win:i + win + 1]
        if r[i] == seg.min() and max(r[i - win], r[i + win]) - r[i] > depth:
            if not out or i * 4 - out[-1] > 60:
                out.append(i * 4)
    return out


def snow_low(rng):
    """Lower edge of the snow on the massif: ragged, deeper under the summit, with broad rounded gully lobes."""
    d = 150 + 90 * (0.5 + 0.5 * np.cos(np.pi * np.clip(np.abs(XS - SX) / 520, 0, 1)))
    x = rng.uniform(-20, 30)
    while x < 1620:
        L = rng.uniform(10, 45)
        w = rng.uniform(24, 48)
        d = d + L * (0.5 + 0.5 * np.cos(np.pi * np.clip(np.abs(XS - x) / w, 0, 1)))
        x += rng.uniform(50, 120)
    # the front range's dark rock peaks rise into the snow's foot as sharp points of uneven size
    cap = np.full(401, 590.0)
    x = -20.0 + rng.uniform(0, 30)
    while x < 1640:
        w = rng.uniform(22, 110)
        hgt = rng.uniform(18, 100) * (0.5 + w / 110)
        cap = np.minimum(cap, 590 - hgt * np.clip(1 - np.abs(XS - x) / w, 0, 1) ** rng.uniform(0.9, 1.5))
        x += w * rng.uniform(0.6, 1.7)
    return np.minimum(L2 + d, cap)


def draw(v, mode):
    p = PAL[mode]
    fw = v.W / v.s
    full = np.ones((v.H, v.W), dtype=np.float32)
    v.bokashi(full, p["sky0"], v.fy0, p["sky1"], HZ, gamma=0.8)
    mx, my = v.fx0 + fw * 0.86, max(120.0, v.fy0 + 80)
    if mode == "night":
        v.radial(full, "#5468a6", mx, my, 20, 190, alpha=0.5)
        sr = np.random.default_rng(5)
        stars = [(sr.uniform(v.fx0, v.fx0 + fw), sr.uniform(v.fy0, 600)) for _ in range(200)]
        stars = [s for s in stars if math.hypot(s[0] - mx, s[1] - my) > 80 and s[1] < np.interp(s[0], XS, L2) - 14]
        v.dots(stars[:130], "#e9ecf8", 0.8, alpha=0.8)
        v.dots(stars[130:], "#f2f2fa", 1.3, alpha=0.95)
        v.fill(v.ellipse_mask([(mx, my, 22, 22)]), "#f6efcf")
    if mode == "dusk":
        v.radial(full, "#ffcf9e", v.fx0 + fw * 0.95, HZ - 60, 40, 560, alpha=0.35)
    if mode != "night":
        wb.flat_bank(v, v.fx0 + fw * 0.8, max(150, v.fy0 + 110), 230, 30, 901, p["cloud"], wb.mix(p["cloud"], p["cloudsh2"], 0.4), p["cloudsh2"], tiers=2)  # c8: layered bank
    # --- the massif ------------------------------------------------------------------------------------
    m2 = v.mask([pts(L2) + [(1620, HZ + 2), (-20, HZ + 2)]])
    v.bokashi(m2, p["rock"], 470, p["rock2"], 640)
    low = snow_low(np.random.default_rng(14))
    snow_poly = [(x, float(np.interp(x, XS, L2)) - 2) for x in np.arange(-20, 1620.1, 4.0)] + \
                [(x, float(np.interp(x, XS, low))) for x in np.arange(1620, -20.1, -4.0)]
    ms = v.mask([snow_poly]) * m2
    v.bokashi(ms, p["snow"], 260, p["snowsh"], 600, gamma=1.6)
    # shade planes: each summit's east (left) flank turned from the light, between its ragged spine and
    # the saddle on its left; zigzag edges so no plane reads as a beam
    rng = np.random.default_rng(21)
    peaks = local_peaks(L2)
    sh = []
    for px in peaks:
        py = float(np.interp(px, XS, L2))
        lx = max(-20.0, px - 260)
        xs = np.arange(lx, px, 4.0)
        ys = np.interp(xs, XS, L2)
        i = int(np.argmax(ys))
        sx, sy = float(xs[i]), float(ys[i])
        base = 600.0
        drop = base - py
        spine = zig((px + 1, py), (px - drop * rng.uniform(0.45, 0.7), base), 10, min(16, drop * 0.06), rng, bow=0.5)
        edge = zig((sx, sy), (sx - (base - sy) * 0.1, base), 7, 6, rng)
        ridge = [(x, float(np.interp(x, XS, L2)) - 3) for x in np.arange(sx, px, 4.0)]
        sh.append(ridge + spine + edge[::-1])
    msh = v.mask(sh) * m2
    v.bokashi(msh * ms, p["snowsh"], 300, p["snowsh2"], 600, alpha=0.85)
    v.fill(msh * v.mask([[(x, float(np.interp(x, XS, low))) for x in np.arange(-20, 1620.1, 8.0)] + [(1620, 700), (-20, 700)]]),
           p["rock2"], alpha=0.35)
    # the front-range rock peaks: each one's left flank in shade (light from the right), cut to the snow foot
    rock_m = m2 * v.mask([[(x, float(np.interp(x, XS, low))) for x in np.arange(-20, 1620.1, 4.0)] + [(1620, 700), (-20, 700)]])
    rk = np.random.default_rng(23)
    tri = []
    for i in range(3, 398):
        if low[i] < low[i - 1] and low[i] <= low[i + 1] and low[i] < 575:
            ax, ay = XS[i], float(low[i])
            tri.append([(ax, ay)] + zig((ax, ay), (ax - rk.uniform(5, 25), 640), 4, 4, rk)[1:] + [(ax - rk.uniform(50, 90), 640)])
    if tri:
        v.fill(v.mask(tri) * rock_m, p["rock2"], alpha=0.75)
    # flutes in the snow: carved strokes down the fall line, uneven spacing and length
    rr = np.random.default_rng(31)
    fl = []
    x = 380.0
    while x < 1250:
        y0 = float(np.interp(x, XS, L2)) + rr.uniform(6, 14)
        L = rr.uniform(20, 90)
        fl.append([(x, y0), (x + rr.uniform(-6, 2), y0 + L * 0.5), (x + rr.uniform(-12, 2), y0 + L)])
        x += rr.uniform(14, 40)
    v.keyline(fl, p["snowsh2"], 0.8, var=0.4, seed=33, alpha=0.4, many=True)
    v.keyline(pts(L2), p["key"], 1.1, seed=1)
    # --- foothills (layer 3): brown-grey and rust ridges, snow in a few gullies ----------------------------
    m3 = v.mask([pts(L3) + [(1620, HZ + 2), (-20, HZ + 2)]])
    v.bokashi(m3, p["hill"], 600, p["hill2"], HZ)
    hr = np.random.default_rng(41)
    hsh = []
    for px in local_peaks(L3, win=10, depth=8.0):
        py = float(np.interp(px, XS, L3))
        hsh.append([(px, py)] + zig((px, py), (px - hr.uniform(10, 40), HZ), 5, 6, hr)[1:] + [(px - hr.uniform(60, 120), HZ),
                                                                                           (px - hr.uniform(30, 70), py + 14)])
    v.fill(v.mask(hsh) * m3, p["hillsh"], alpha=0.8)
    gul = []
    for _ in range(9):
        x = hr.uniform(-20, 1620)
        y = float(np.interp(x, XS, L3)) + hr.uniform(3, 8)
        L = hr.uniform(6, 16)
        gul.append([(x, y), (x - L * 0.3, y + L)])
    # c9 (own review: short pale gully strokes read as stray scratches at app size): left out (draws kept)
    v.keyline(gul, p["gully"], 0.9, var=0.5, seed=42, alpha=0.0, many=True)
    v.keyline(pts(L3), p["hillkey"], 1.0, seed=2, alpha=0.8)
    # --- the tundra lowland and the braided river: thin flat bands to the horizon ------------------------
    flat_top = lambda x: HZ - 16 + 3 * math.sin(x / 90.0)
    mfl = v.mask([[(x, flat_top(x)) for x in np.arange(-20, 1620.1, 20.0)] + [(1620, HZ + 2), (-20, HZ + 2)]])
    v.bokashi(mfl, p["flat"], HZ - 16, p["flat2"], HZ)
    riv = [(x, HZ - 9 + 2 * math.sin(x / 70.0)) for x in np.arange(-20, 1620.1, 10.0)]
    v.fill(v.mask([riv + [(x, y + 2.5 + 1.2 * math.sin(x / 23.0)) for x, y in riv[::-1]]]), p["river"], alpha=0.8)
    # the pond's far bank: red-gold dwarf birch and willow patches, and loose groups of narrow black spruce
    # (5-25 m: 3-12 px at 1-3 km; one scale per distance)
    br = np.random.default_rng(61)
    bank_top = lambda x: HZ - 7 + 2 * math.sin(x / 47.0)
    pat_r, pat_g = [], []
    x = -20.0
    while x < 1620:
        r = br.uniform(10, 34)
        (pat_r if br.random() < 0.5 else pat_g).append((x, HZ - 1, r, br.uniform(4, 7)))
        x += r * br.uniform(1.2, 2.4)
    v.fill(v.ellipse_mask(pat_r) * v.mask([[(-20, HZ - 12), (1620, HZ - 12), (1620, HZ), (-20, HZ)]]), p["birch"], alpha=0.85)
    v.fill(v.ellipse_mask(pat_g) * v.mask([[(-20, HZ - 12), (1620, HZ - 12), (1620, HZ), (-20, HZ)]]), p["willow"], alpha=0.8)
    spr = []
    for (gx, n, hmax) in ((120, 5, 14), (330, 3, 10), (560, 7, 16), (980, 4, 11), (1180, 6, 15), (1430, 3, 9)):
        for k in range(n):
            x = gx + br.uniform(-40, 40)
            hh = br.uniform(0.4, 1.0) * hmax
            yb = HZ + 0.5
            w = max(1.3, hh * 0.13)
            spr.append([(x, yb - hh - 1.5), (x + w * 0.5, yb - hh * 0.75), (x + w * 0.35, yb - hh * 0.65), (x + w, yb - hh * 0.2),
                        (x + w * 0.6, yb), (x - w * 0.6, yb), (x - w, yb - hh * 0.2), (x - w * 0.35, yb - hh * 0.65),
                        (x - w * 0.5, yb - hh * 0.75)])
    v.fill(v.mask(spr), p["spruce"])
    v.fill(v.mask([[(x, bank_top(x)) for x in np.arange(-20, 1620.1, 10.0)] + [(1620, HZ + 1), (-20, HZ + 1)]]), p["bank2"], alpha=0.5)
    # --- the pond: the mirror of everything above the horizon, squeezed, wiped toward the water colour -----
    rows = np.arange(v.H)
    fy = v.rows_fy
    pond_rows = rows[fy >= HZ]
    src = HZ - (fy[pond_rows] - HZ) / K
    src_rows = np.clip(((src - v.fy0) * v.s).astype(int), 0, v.H - 1)
    refl = v.img[src_rows].copy()
    t = np.clip((fy[pond_rows] - HZ) / (v.fy0 + v.H / v.s - HZ), 0, 1)[:, None, None]
    w0 = wb.hexc(p["water"])
    w1 = wb.hexc(p["water2"])
    wc = w0 * (1 - t) + w1 * t
    v.img[pond_rows] = refl * 0.62 + wc * 0.38
    # ripple lines: a few long thin carved strokes of light, wider apart toward the viewer
    rp = np.random.default_rng(51)
    rip = []
    y = HZ + 30
    while y < v.fy0 + v.H / v.s:
        x0 = rp.uniform(v.fx0 - 40, v.fx0 + fw * 0.7)
        rip.append([(x0, y), (x0 + rp.uniform(60, 260), y)])
        y += rp.uniform(10, 30) * (1 + (y - HZ) / 150)
    v.keyline(rip, p["ripple"], 0.8, var=0.3, seed=52, alpha=0.35, many=True)
    if mode == "night":
        # c11: the moon stands over the pond (frame right): its path on the ruffled water, one continuous column
        wb.moon_column(v, mx, HZ + 6, v.fy0 + v.H / v.s, 4, 130, "#d2cfa8", seed=230, alpha=0.42, core="#efe9c4", fine=True)
    # --- the near bank: a low dark sedge and dwarf-birch lip in the lower-left corner (frames the pond) ----
    bot = v.fy0 + v.H / v.s
    x1 = v.fx0 + fw * 0.46
    nb = lambda x: bot - 62 * max(0.0, 1 - (x - v.fx0) / (x1 - v.fx0)) ** 1.5 + 2 * math.sin(x / 19.0) - 2
    top_ = [(x, nb(x)) for x in np.arange(v.fx0 - 30, x1 + 0.1, 6.0)]
    mb = v.mask([top_ + [(x1, bot + 5), (v.fx0 - 30, bot + 5)]])
    v.bokashi(mb, p["bank"], bot - 62, p["bank2"], bot)
    nr = np.random.default_rng(71)
    tufts = []
    for x in np.arange(v.fx0 - 20, x1 - 20, 7.0):
        y = nb(x) + 1
        hh = nr.uniform(5, 14) * (0.4 + 0.6 * max(0.0, 1 - (x - v.fx0) / (x1 - v.fx0)))
        tufts.append([(x, y), (x + nr.uniform(-3, 3), y - hh)])
    v.keyline(tufts, p["bank2"], 0.9, var=0.3, seed=72, alpha=0.9, many=True)
    if mode == "night":
        # a tent on the near bank lit from inside, its glow on the water beside it
        tx_ = v.fx0 + fw * 0.12
        ty_ = nb(tx_) + 4
        v.fill(v.mask([[(tx_ - 16, ty_), (tx_ + 16, ty_), (tx_ + 1, ty_ - 18)]]), "#ffc46a")
        v.fill(v.mask([[(tx_ - 2, ty_), (tx_ + 4, ty_), (tx_ + 1, ty_ - 12)]]), "#c8843a")
        v.radial(v.ellipse_mask([(tx_, ty_ - 8, 56, 30)]), "#ffcf7a", tx_, ty_ - 8, 4, 56, alpha=0.22)
        v.keyline([(tx_ - 16, ty_), (tx_ + 1, ty_ - 18), (tx_ + 16, ty_)], "#3a2a28", 0.8, seed=64)
    v.paper(0.010 if mode != "night" else 0.007)


def main():
    out = os.environ.get("WB_OUT", wb.NIGHT)
    t0 = time.time()
    fw = 1300.0
    for mode, name in [("noon", "denali-h12.00-app.png"), ("night", "denali-h21.00-app.png")]:
        v = wb.View(1280, 820, SX - 0.55 * fw, SY - 0.2 * fw * 820 / 1280, fw, ss=3, seed=7)
        draw(v, mode)
        print(v.save(os.path.join(out, name)), round(time.time() - t0, 1))
    fw = 1250.0
    v = wb.wall_view(SX - 0.55 * fw, SY - 0.2 * fw / 1.6, fw, ss=2)
    draw(v, "dusk")
    print(v.save(os.path.join(out, "wallpaper", "denali.png")), round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
