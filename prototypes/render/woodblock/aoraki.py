"""Aoraki / Mount Cook and Mount Tasman from Lake Matheson, as a shin-hanga print (after Kawase Hasui's
still-water mirror prints and Hiroshi Yoshida's mountain series).

Run: nice uv run -q --with numpy --with pillow python prototypes/render/woodblock/aoraki.py
Writes aoraki-h12.00-app.png (noon), aoraki-h21.00-app.png (moonlit night) and wallpaper/aoraki.png
(dawn alpenglow) into the night folder.

Composition from the photographs (references/aoraki/notes.md, ref-1, ref-2, ref-4), drawn in a 1280x820 frame:
the Main Divide as a white ridge cluster in a dark V: Tasman a sharp pyramid (left), Aoraki a long summit ridge
whose high point is at its right end; snow only on the top third, then blue-grey greywacke rock ribs and
bush-clad foothills; a dark foothill mass on the left and a podocarp forest wall rising on the right; a low
forest line with narrow kahikatea spires on the far shore; the still, tannin-dark lake mirrors all of it
(unsqueezed: the lake is as tall as the mountains above it). Light from the left (morning sun in the east).
"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import woodblock as wb  # noqa: E402

HZ = 480.0  # far shore / mirror axis

PAL = {
    "noon": dict(sky0="#2b62b0", sky1="#d6e6f2", far="#9fb0cc", snow="#fbfbf6", snowsh="#a9b8d8", snowsh2="#8193c0",
                 rock="#5d6a86", rock2="#47526e", key="#3e4a72", hill="#4c6a78", hill2="#36505e", foot="#223c40",
                 foot2="#172c30", forest="#1e3a2c", forest2="#2e5238", forestlt="#4a7040", spire="#14281e",
                 mist="#e8eef4", water="#1c3440", water2="#0e1e26", ripple="#c8d8e6", flax="#2c4a26", flax2="#46683a",
                 stalk="#2a1e18", cloud="#ffffff", cloudsh="#b4c2d8"),
    "night": dict(sky0="#060a24", sky1="#24356c", far="#2c3a6c", snow="#c8d2ee", snowsh="#6a7cb0", snowsh2="#4c5c92",
                  rock="#26305a", rock2="#1c2448", key="#1a2250", hill="#1a2548", hill2="#141c3c", foot="#0e1630",
                  foot2="#0a1026", forest="#0c1428", forest2="#121c36", forestlt="#1c2a4a", spire="#070c1c",
                  mist="#4a5a8e", water="#0c1430", water2="#060a1c", ripple="#6a7cb0", flax="#0e1630", flax2="#18243e",
                  stalk="#080c18", cloud="#6a7cb0", cloudsh="#3c4a80"),
    "dawn": dict(sky0="#2a3274", sky1="#f4c49a", far="#b49ab4", snow="#ffd9c4", snowsh="#b096b8", snowsh2="#8a78a6",
                 rock="#6a5a7c", rock2="#4e4466", key="#4a3a68", hill="#4a5070", hill2="#363c5a", foot="#232a40",
                 foot2="#181e32", forest="#1c2a2c", forest2="#2a3c38", forestlt="#46564a", spire="#121c1c",
                 mist="#f6d6c8", water="#2a2a44", water2="#141628", ripple="#f0c8b4", flax="#22301e", flax2="#3a4a2e",
                 stalk="#1c1414", cloud="#ffe0cc", cloudsh="#d8a8b4"),
}

# the Main Divide skyline (frame px), traced after ref-1: Tasman (380, 222) and Aoraki (668, 148).
# c7 (lead review c6: two near-identical pyramids): Aoraki raised 40 px and Tasman lowered 24 px so Aoraki is
# the one focal summit (a poster liberty; from Lake Matheson Tasman is nearer and looks almost as high).
# c9 (lead review c8 / auditor set03: one central pyramid, not the Tasman/Aoraki pair): re-traced after ref-1 and
# notes.md: Tasman (410, 170) a sharp pyramid nearly as high (8.5 vs 9.1 deg -> 0.94 of Aoraki's height above the
# shore), and Aoraki a long summit ridge tilting up from Low Peak (566, 198) to High Peak at its right end
# (694, 150), with the steep drop to the right.
DIVIDE = [(-20, 352), (60, 336), (120, 318), (170, 300), (214, 288), (252, 290), (290, 262), (330, 236), (362, 212),
          (390, 186), (410, 170), (430, 184), (454, 206), (482, 226), (510, 242), (532, 236), (550, 216), (566, 198),
          (590, 192), (614, 184), (638, 177), (660, 168), (680, 158), (694, 150), (708, 168), (726, 196), (748, 226),
          (772, 240), (800, 252), (832, 264),
          (866, 256), (900, 270), (940, 266), (980, 284), (1030, 280), (1080, 300), (1140, 312), (1200, 318), (1300, 330)]
DX = np.array([p[0] for p in DIVIDE], float)
DY = np.array([p[1] for p in DIVIDE], float)
PEAKS = [(410, 170, 500), (694, 150, 772), (214, 288, 250), (866, 256, 900), (1030, 280, 1060)]


def ridge(x):
    return float(np.interp(x, DX, DY))


def zig(p0, p1, n, amp, rng, bow=0.5):
    out = [p0]
    for k in range(1, n):
        t = k / n
        out.append((p0[0] + (p1[0] - p0[0]) * t + (1 if k % 2 else -1) * rng.uniform(0.3, 1.0) * amp * math.sin(t * math.pi) ** bow,
                    p0[1] + (p1[1] - p0[1]) * t))
    out.append(p1)
    return out


def crowns(x0, x1, yf, rng, rmin, rmax, step=0.8):
    """A forest top edge: rounded podocarp crowns of varied size along y = yf(x) (one silhouette)."""
    ells = []
    x = x0
    while x < x1:
        r = rng.uniform(rmin, rmax)
        ells.append((x, yf(x) - r * 0.4 + rng.uniform(-2, 2), r, r * 0.75))
        x += r * rng.uniform(step, step + 0.6)
    return ells


def kahikatea(x, yb, h, rng):
    """A tall narrow kahikatea as ONE silhouette: a short bare trunk, then a narrow columnar crown of
    tufted tiers whose sides step in and out, and a small rounded top (no balls on sticks)."""
    w = max(1.6, h * 0.03)
    cw = h * 0.085
    left, right = [], []
    n = 7
    for k in range(n + 1):
        t = k / n
        y = yb - h * (0.3 + 0.66 * t)
        half = cw * (1.0 - 0.45 * t) * rng.uniform(0.7, 1.15) * (0.75 if k % 2 else 1.0)
        left.append((x - half + rng.uniform(-1, 1), y))
        right.append((x + half + rng.uniform(-1, 1), y))
    top = (x + rng.uniform(-1.5, 1.5), yb - h)
    poly = [(x - w, yb), (x - w * 0.7, yb - h * 0.3)] + left + [top] + right[::-1] + [(x + w * 0.7, yb - h * 0.3), (x + w, yb)]
    return poly, []


def draw(v, mode):
    p = PAL[mode]
    fw = v.W / v.s
    bot = v.fy0 + v.H / v.s
    full = np.ones((v.H, v.W), dtype=np.float32)
    # --- sky ----------------------------------------------------------------------------------------------
    v.bokashi(full, p["sky0"], v.fy0, p["sky1"], HZ - 40, gamma=0.8)
    if mode == "night":
        mx, my = 190.0, max(120.0, v.fy0 + 90)
        v.radial(full, "#4a5c9a", mx, my, 20, 200, alpha=0.5)
        sr = np.random.default_rng(5)
        stars = [(sr.uniform(v.fx0, v.fx0 + fw), sr.uniform(v.fy0, 330)) for _ in range(170)]
        stars = [s for s in stars if math.hypot(s[0] - mx, s[1] - my) > 80 and s[1] < ridge(s[0]) - 16]
        v.dots(stars[:110], "#e9ecf8", 0.8, alpha=0.8)
        v.dots(stars[110:], "#f2f2fa", 1.3, alpha=0.95)
        v.fill(v.ellipse_mask([(mx, my, 22, 22)]), "#f6efcf")
    if mode == "dawn":
        v.radial(full, "#ffd2a8", 60.0, HZ - 60, 40, 620, alpha=0.45)
    if mode != "night":
        # a lenticular cloud over the Divide, upper right (room for a title stays upper left)
        wb.flat_bank(v, 1010.0, max(130.0, v.fy0 + 110), 230, 34, 811, p["cloud"], wb.mix(p["cloud"], p["cloudsh"], 0.5), p["cloudsh"], tiers=2)
    # --- the Main Divide: snow over blue-grey rock ------------------------------------------------------
    xs = np.arange(-20, 1300.1, 4.0)
    sky_line = [(x, ridge(x)) for x in xs]
    md = v.mask([sky_line + [(1300, HZ + 2), (-20, HZ + 2)]])
    v.bokashi(md, p["rock"], 260, p["rock2"], 430)
    # the snow: a band that follows the skyline, deeper under the two summits, its foot broken into tongues
    sr = np.random.default_rng(14)
    low = []
    for x in xs[::-1]:
        y = ridge(x)
        deep = 0.0
        for k, (px, py, _) in enumerate(PEAKS[:2]):
            # c7: Aoraki's snow reaches further down (it stands higher), so no dark rock peak echoes it
            # c9: both summits carry deep snow; Aoraki's centred under its long summit ridge
            cx = px - 30 * k
            deep += (100, 150)[k] * max(0.0, 1 - abs(x - cx) / (170, 260)[k]) ** 1.2
        tongue = 22 * max(0.0, math.sin(x / 23.0 + 0.4)) ** 2 + 10 * max(0.0, math.sin(x / 9.7)) ** 2
        low.append((x, y + 30 + deep + tongue + sr.uniform(-2, 2)))
    ms = v.mask([sky_line + low]) * md
    v.bokashi(ms, p["snow"], 190, p["snowsh"], 400, gamma=1.5)
    # shade: the right (west/south) flank of each peak, zigzag edges down from the summit
    zr = np.random.default_rng(21)
    shades = []
    for px, py, rx in PEAKS:
        drop = 150 if py < 180 else 90
        ex, ey = px + (rx - px) * 0.25 - 6, py + drop
        edge = zig((px + 1, py + 2), (ex, ey), 8, 7, zr)
        right = [(x, ridge(x) + 1) for x in np.arange(px, rx + 0.1, 4.0)]
        # the lower edge runs from the spine's foot up to the saddle (no vertical cut)
        shades.append(edge + [(ex + (rx - ex) * 0.5, ey - (ey - ridge(rx)) * 0.4 + 6)] + right[::-1])
    msh = v.mask(shades) * md
    v.bokashi(msh * ms, p["snowsh"], 200, p["snowsh2"], 380, alpha=0.9)
    v.bokashi(msh, p["rock2"], 260, p["rock2"], 430, alpha=0.3)
    # rock ribs breaking the snow: a few dark buttresses rising into the snow from the rock below
    rr = np.random.default_rng(31)
    ribs = []
    for x0 in ():  # rock ribs into the snow read as fangs at app size: the snow foot's tongues carry it
        yl = float(np.interp(x0, [q[0] for q in low[::-1]], [q[1] for q in low[::-1]]))
        top = ridge(x0) + rr.uniform(22, 40)
        if yl - top < 14:
            continue
        w = rr.uniform(7, 14)
        ribs.append([(x0, top), (x0 + w * 0.4, top + 6), (x0 + w + 4, yl + 4), (x0 - w * 0.7, yl + 4)])
    v.fill(v.mask(ribs) * md, p["rock"], alpha=0.85)
    v.keyline(sky_line, p["key"], 1.0, seed=1)
    # --- middle hills: bush-clad moraine ranges in front of the Divide, the floor of the V -----------------
    hr = np.random.default_rng(41)
    hill = [(x, 400 - 50 * max(0.0, (x - 520) / 700) ** 1.1 + 6 * math.sin(x / 37.0) + hr.uniform(-1, 1))
            for x in np.arange(300, 1300.1, 8.0)]
    mh = v.mask([hill + [(1300, HZ + 2), (300, HZ + 2)]])
    v.bokashi(mh, p["hill"], 360, p["hill2"], HZ)
    # a wisp of low cloud lying in the valley below the snow line, partly hiding the hills
    wisp = []
    for x in np.arange(380, 980.1, 6.0):
        t = (x - 380) / 600
        th = 9 * math.sin(math.pi * t) ** 0.8 * (0.8 + 0.2 * math.sin(x / 31.0))
        wisp.append((x, 418 - 10 * t - th))
    wisp += [(x, 418 - 10 * (x - 380) / 600 + 4 * math.sin(math.pi * (x - 380) / 600)) for x in np.arange(980, 379.9, -6.0)]
    # (a valley mist wisp read as a second lake at app size: left out)
    # --- the dark foothill mass on the left of the V ----------------------------------------------------
    fr = np.random.default_rng(51)
    fx = np.arange(-20, 660.1, 6.0)

    def foot_y(x):
        u = min(1.0, max(0.0, (x - 120) / 520))
        return 296 + (HZ - 2 - 296) * u * u * (3 - 2 * u) + 5 * math.sin(x / 29.0) * (1 - u)

    foot = [(x, foot_y(x) + fr.uniform(-1.0, 1.0)) for x in fx]
    mf = v.mask([foot + [(660, HZ + 2), (-20, HZ + 2)]])
    v.bokashi(mf, p["foot"], 300, p["foot2"], HZ)
    # its lit (left-facing) spur planes: long ragged wedges in a value close to the mass (form, not ghosts)
    spurs = []
    for x0, ln in ((70.0, 150), (200.0, 150), (330.0, 120), (450.0, 70)):
        y0 = foot_y(x0) + 3
        a = zig((x0, y0), (x0 - 50, y0 + ln), 7, 6, fr)
        b = zig((x0 + 6, y0 + 4), (x0 + 26, y0 + ln), 7, 6, fr)
        spurs.append(a + b[::-1])
    v.fill(v.mask(spurs) * mf, p["hill2"], alpha=0.0)  # c6: the faint wedges read as ghost columns; left out
    v.keyline(foot, p["foot2"], 1.0, seed=52, alpha=0.8)
    # --- the podocarp forest wall rising on the right ---------------------------------------------------
    wr = np.random.default_rng(61)
    wall_y = lambda x: HZ - 8 - 250 * max(0.0, (x - 760) / 520) ** 1.35
    ells = crowns(720, 1310, wall_y, wr, 16, 30)
    mwb = v.mask([[(x, wall_y(x)) for x in np.arange(720, 1300.1, 10.0)] + [(1300, HZ + 2), (720, HZ + 2)]])
    # lit rims on the sunward (upper-left) side of the skyline crowns: print the crowns in the lit green,
    # then the same crowns shifted down-right in the dark green, leaving a crescent on each
    v.fill(v.ellipse_mask(ells), p["forest2"])
    v.fill(v.ellipse_mask(ells, dx=3.5, dy=5.0), p["forest"])
    v.fill(mwb, p["forest"])
    # a second, lower row of crowns inside the wall, its rims fainter (depth in the canopy, not dots)
    inner = crowns(780, 1300, lambda x: wall_y(x) + 70 + 24 * math.sin(x / 53.0), wr, 18, 30, step=0.9)
    v.fill(v.ellipse_mask(inner) * mwb, p["forest2"], alpha=0.5)
    v.fill(v.ellipse_mask(inner, dx=3.5, dy=5.0) * mwb, p["forest"])
    # --- the far-shore forest line with kahikatea spires --------------------------------------------------
    sr2 = np.random.default_rng(71)
    shore_y = lambda x: HZ - 14 + 3 * math.sin(x / 41.0)
    # c6: the shore line runs on under the forest wall to the frame edge (it ended in a vertical cut at x 800)
    sh = crowns(-20, 1310, shore_y, sr2, 7, 13, step=0.7)
    v.fill(v.ellipse_mask(sh), p["spire"])
    v.fill(v.mask([[(x, shore_y(x)) for x in np.arange(-20, 1300.1, 10.0)] + [(1300, HZ + 1), (-20, HZ + 1)]]), p["spire"])
    trunks, clumps = [], []
    # c6: spires of clearly varied height (tall emergents, young ones, a few in small groups), not one size
    for x, h in ((26, 104), (44, 46), (96, 122), (118, 52), (178, 40), (236, 88), (262, 58), (342, 72), (360, 34),
                 (470, 62), (520, 112), (538, 48), (604, 70), (648, 98), (668, 42), (700, 80)):
        t, c = kahikatea(x + sr2.uniform(-4, 4), HZ - 6, h * sr2.uniform(0.92, 1.08), sr2)
        trunks.append(t)
        clumps += c
    v.fill(v.mask(trunks), p["spire"])
    v.fill(v.ellipse_mask(clumps), p["spire"])
    # --- the lake: the mirror of everything above the shore, unsqueezed, wiped toward the dark water ----------
    rows = np.arange(v.H)
    fy = v.rows_fy
    pond_rows = rows[fy >= HZ]
    src = HZ - (fy[pond_rows] - HZ)
    src_rows = np.clip(((src - v.fy0) * v.s).astype(int), 0, v.H - 1)
    refl = v.img[src_rows].copy()
    t = np.clip((fy[pond_rows] - HZ) / max(1.0, bot - HZ), 0, 1)[:, None, None]
    wc = wb.hexc(p["water"]) * (1 - t) + wb.hexc(p["water2"]) * t
    v.img[pond_rows] = refl * 0.66 + wc * 0.34
    # a thin pale line of still water at the shore foot, then a few long ripple breaks
    v.fill(v.mask([[(-20, HZ), (1300, HZ), (1300, HZ + 1.6), (-20, HZ + 1.6)]]), p["ripple"], alpha=0.35)
    rp = np.random.default_rng(81)
    rip = []
    y = HZ + 40
    while y < bot:
        x0 = rp.uniform(v.fx0 - 40, v.fx0 + fw * 0.8)
        rip.append([(x0, y), (x0 + rp.uniform(80, 280), y)])
        y += rp.uniform(14, 36) * (1 + (y - HZ) / 200)
    v.keyline(rip, p["ripple"], 0.8, var=0.3, seed=82, alpha=0.3, many=True)
    # --- harakeke (flax) in the lower-left corner: fans of long blades and dark flower stalks --------------
    fl = np.random.default_rng(91)
    blades, blades_lt, stalks = [], [], []
    for cx, cy, hh in ((40, bot + 6, 170), (130, bot + 10, 130), (-14, bot + 4, 140), (205, bot + 14, 90)):
        for k in range(13):
            ang = math.radians(-90 + (k - 6) * 8 + fl.uniform(-3, 3))
            L = hh * fl.uniform(0.7, 1.05) * (1 - abs(k - 6) * 0.045)
            bend = 0.16 * (k - 6)
            tx, ty = cx + L * math.cos(ang) + bend * L * 0.3, cy + L * math.sin(ang) + abs(bend) * L * 0.2
            mx_, my_ = cx + L * 0.5 * math.cos(ang), cy + L * 0.5 * math.sin(ang)
            w = 5.5
            poly = [(cx - w, cy), (mx_ - w * 0.8, my_), (tx, ty), (mx_ + w * 0.8, my_), (cx + w, cy)]
            (blades_lt if k % 3 == 0 else blades).append(poly)
        # (flower stalks read as posts standing in the water: left out)
    v.fill(v.mask(blades), p["flax"])
    v.fill(v.mask(blades_lt), p["flax2"])
    v.paper(0.010 if mode != "night" else 0.007)


def main():
    out = os.environ.get("WB_OUT", wb.NIGHT)
    t0 = time.time()
    for mode, name in [("noon", "aoraki-h12.00-app.png"), ("night", "aoraki-h21.00-app.png")]:
        v = wb.View(1280, 820, 0.0, 0.0, 1280.0, ss=3, seed=7)
        draw(v, mode)
        print(v.save(os.path.join(out, name)), round(time.time() - t0, 1))
    v = wb.wall_view(0.0, 20.0, 1280.0, ss=2)
    draw(v, "dawn")
    print(v.save(os.path.join(out, "wallpaper", "aoraki.png")), round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
