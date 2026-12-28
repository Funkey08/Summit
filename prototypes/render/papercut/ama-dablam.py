"""Ama Dablam from Tengboche as a paper-cut diorama. Usage: python ama-dablam.py <noon> <night> <wallpaper>

Skyline hand-traced from references/ama-dablam/ref-1.jpg (ref px mapped by the summit point and one scale),
foreground = the Tengboche saddle: gompa with its painted gate, chorten, lodges with tin roofs, prayer flags,
yaks, gold birches, firs and rhododendron.
"""
import math
import random
import sys
import time

import numpy as np

from paper import Scene, W, H, band, circle, crescent, rect, scallop, wavy
from everest import flag_string, lodge, runs, slope_shade, smooth, stupa, yak

NOON = dict(
    sky0="#e2e9ea", sky1="#bed6e4", sky2="#9cc1dc", sun="#fae3a0", sun2="#f6d27e",
    far="#b9c6d6", far_snow="#eef2f6",
    rock="#959cab", rock_sh="#7f8697", rock2="#b1b7c2", snow="#fbfbf8", snow_sh="#d5deea", flute="#e6ecf3", ice="#dfe9f1",
    spur="#6b5a45", spur2="#7f6a4c", spur_sh="#56483a", lspur="#5d5a58", lspur_sh="#4a4746", scrub="#4e4a36",
    fir="#2f4a3a", fir2="#3b5a45",
    meadow="#b89a5c", meadow2="#a68a50", meadow3="#8f7642", trail="#cdb684",
    gompa="#f2ede2", frieze="#6e2a2a", gold="#d9a83a", maroon="#7a2e2e", window="#3a2a2a", roof_r="#a8402f",
    lodge="#d8cfbf", roof_b="#3d6fa8", roof_g="#4f8a5a", wall="#8a8378",
    stupa="#f4f1e8", stupa_gold="#d9a83a", eye="#2a2a35",
    yak="#3a302c", yak2="#efe9de", load="#b8402e",
    birch="#e0b23c", birch2="#c9962e", bark="#efe9de", rhodo="#5a6b3c", rhodo2="#c84a4a",
    f1="#2f63b8", f2="#f2f0ea", f3="#c8372d", f4="#3f9a55", f5="#f0c43a", string="#4c4540", pole="#5a4a3c",
    person="#2f3440", jacket="#d0452f",
    shadow=(22, 26, 48), shadow_alpha=85,
)
NIGHT = dict(NOON,
    sky0="#2f3b69", sky1="#25305a", sky2="#1b2447", sun="#f4e8c2", sun2="#f4e8c2",
    far="#2d3963", far_snow="#7d8db2",
    rock="#3b4570", rock_sh="#2f3860", rock2="#46507c", snow="#c3cfe6", snow_sh="#94a3c6", flute="#aebbd8", ice="#a6b4d2",
    spur="#1e1d28", spur2="#24222c", spur_sh="#18171f", lspur="#1c1d2a", lspur_sh="#16161f", scrub="#1a1a22",
    fir="#121820", fir2="#161d26",
    meadow="#2a2a36", meadow2="#24242f", meadow3="#1d1d27", trail="#34343f",
    gompa="#9fa3b4", frieze="#3a2030", gold="#8a7444", maroon="#3a2030", window="#f5c75a", roof_r="#4a2228",
    lodge="#3a3a46", roof_b="#22304a", roof_g="#23352c", wall="#2a2a33",
    stupa="#9fa3b4", stupa_gold="#8a7444", eye="#15151c",
    yak="#141214", yak2="#55535a", load="#4a2228",
    birch="#5c5232", birch2="#4a4228", bark="#8a8a94", rhodo="#1e2620", rhodo2="#4a2228",
    f1="#24386a", f2="#8c8c94", f3="#5c2530", f4="#244034", f5="#7a6a34", string="#121216", pole="#121216",
    person="#0f1014", jacket="#5c2530",
    shadow=(4, 6, 16), shadow_alpha=120,
)
DAWN = dict(NOON,
    sky0="#f6d7b8", sky1="#d8b1c0", sky2="#9c9fcc", sun="#fff0cf", sun2="#ffe1a6",
    far="#c7b8c8", far_snow="#fbe0cf",
    rock="#b99aa0", rock_sh="#94788a", rock2="#cfb0b0", snow="#ffe1cc", snow_sh="#e6b9b6", flute="#f6cfc0", ice="#f0d2cc",
    spur="#6e5446", spur2="#82634c", meadow="#bf955c", meadow2="#ab824f", shadow=(40, 22, 48), dawn=True)

# skyline traced from ref-1 (960x720): (ref x, ref y)
REF = [(-260, 640), (-40, 530), (0, 495), (60, 452), (110, 410), (150, 372), (190, 330), (222, 290), (248, 262), (268, 250),
       (296, 247), (318, 258), (346, 272), (372, 288), (400, 293), (428, 288), (448, 276), (458, 260), (476, 249),
       (500, 236), (522, 214), (548, 182), (574, 152), (600, 132), (620, 122), (634, 114), (650, 122), (666, 132), (678, 150),
       (690, 182), (704, 212), (722, 246), (746, 284), (772, 318), (800, 344), (830, 360), (870, 372), (930, 380),
       (1010, 392)]
SUM_REF = (634, 116)
SUM = (790.0, 112.0)
K = 1.08   # across
KY = 1.32  # up: poster licence, the tooth drawn a little steeper than the photo
MOON = (1170.0, 96.0)


def ref2d(rx, ry):
    return SUM[0] + (rx - SUM_REF[0]) * K, SUM[1] + (ry - SUM_REF[1]) * KY


def skyline(n=900):
    pts = [ref2d(x, y) for x, y in REF]
    xs = np.array([p[0] for p in pts])
    ys = np.array([p[1] for p in pts])
    nx = np.linspace(-20, W + 20, n)
    return nx, np.interp(nx, xs, ys)


def fir(sc, x, y, h, p, tone="fir"):
    w = h * 0.36
    tiers = []
    for i in range(4):
        t0 = y - h * (0.18 + i * 0.2)
        ww = w * (1 - i * 0.2)
        tiers.append([(x - ww, t0 + h * 0.12), (x, t0 - h * 0.2), (x + ww, t0 + h * 0.12)])
    tiers.append(rect(x - h * 0.03, y - h * 0.2, x + h * 0.03, y))
    sc.add(tiers, p[tone], sh=2)


def birch(sc, x, y, h, p, seed=0):
    sc.add([(x - h * 0.035, y), (x - h * 0.02, y - h * 0.7), (x + h * 0.02, y - h * 0.7), (x + h * 0.035, y)], p["bark"], sh=2)
    rnd = random.Random(seed)
    crowns = [scallop(x + rnd.uniform(-0.12, 0.12) * h, y - h * (0.62 + 0.16 * i), h * (0.26 - 0.04 * i), h * (0.17 - 0.02 * i),
                      lobes=7, phase=rnd.random() * 3, depth=0.12) for i in range(3)]
    sc.add(crowns[:2], p["birch2"], sh=2.5)
    sc.add(crowns[1:], p["birch"], sh=1.5)


def gompa(sc, x, y, s, p, night):
    """Tengboche gompa: white three-storey hall, maroon frieze, dark roof with gilded finial, rows of windows."""
    w, h = 120 * s, 62 * s
    sc.add(rect(x - w / 2 - 8 * s, y - 8 * s, x + w / 2 + 8 * s, y), p["wall"], sh=3)
    sc.add(rect(x - w / 2, y - h, x + w / 2, y - 6 * s), p["gompa"], sh=4)
    sc.add(rect(x - w / 2, y - h, x + w / 2, y - h + 8 * s), p["frieze"])
    sc.add([(x - w / 2 - 8 * s, y - h + 1), (x - w / 2 + 10 * s, y - h - 14 * s), (x + w / 2 - 10 * s, y - h - 14 * s),
            (x + w / 2 + 8 * s, y - h + 1)], p["roof_r"] if not night else p["frieze"], sh=3)
    # upper shrine tier: maroon walls with a gilded roof (Tibetan style), the finial on top
    uw, uh = w * 0.42, 18 * s
    sc.add(rect(x - uw / 2, y - h - 14 * s - uh, x + uw / 2, y - h - 12 * s), p["maroon"], sh=2)
    sc.add([rect(x - uw / 2 + 6 * s + i * (uw - 18 * s) / 2, y - h - 14 * s - uh + 5 * s,
                 x - uw / 2 + 12 * s + i * (uw - 18 * s) / 2, y - h - 14 * s - uh + 12 * s) for i in range(3)],
           p["window"])
    sc.add([(x - uw / 2 - 7 * s, y - h - 14 * s - uh + 1), (x - uw / 2 + 4 * s, y - h - 14 * s - uh - 9 * s),
            (x + uw / 2 - 4 * s, y - h - 14 * s - uh - 9 * s), (x + uw / 2 + 7 * s, y - h - 14 * s - uh + 1)], p["gold"], sh=2)
    fy = y - h - 14 * s - uh - 9 * s
    sc.add([rect(x - 3.5 * s, fy - 10 * s, x + 3.5 * s, fy), [(x - 5 * s, fy - 10 * s), (x, fy - 19 * s), (x + 5 * s, fy - 10 * s)]],
           p["gold"], sh=1.5)
    wins = []
    for row in range(2):
        yy = y - h + 18 * s + row * 20 * s
        for i in range(5):
            xx = x - w / 2 + 14 * s + i * (w - 28 * s) / 4
            # Tibetan window: dark frame wider at the bottom
            wins.append([(xx - 4 * s, yy), (xx + 4 * s, yy), (xx + 5.5 * s, yy + 11 * s), (xx - 5.5 * s, yy + 11 * s)])
    sc.add(wins, p["window"])
    # painted gate (kani) in front, left
    gx = x - w / 2 - 46 * s
    sc.add([rect(gx - 16 * s, y - 34 * s, gx - 11 * s, y), rect(gx + 11 * s, y - 34 * s, gx + 16 * s, y)], p["maroon"], sh=2)
    sc.add(rect(gx - 20 * s, y - 42 * s, gx + 20 * s, y - 33 * s), p["frieze"], sh=2)
    sc.add([(gx - 24 * s, y - 41 * s), (gx, y - 54 * s), (gx + 24 * s, y - 41 * s)], p["gold"], sh=2)


def build(p, night):
    sc = Scene(shadow=p["shadow"], shadow_alpha=p["shadow_alpha"])
    sc.add(rect(-10, -60, W + 10, H + 10), p["sky0"])
    xs, ys = wavy(-20, W + 20, 330, 6, 1.2, seed=7)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky1"], sh=4, sha=34)
    xs, ys = wavy(-20, W + 20, 170, 7, 1.6, phase=2.0, seed=9)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky2"], sh=4, sha=34)
    if night:
        sc.add(crescent(MOON[0], MOON[1], 34, off=0.35), p["sun"], sh=3.5)
        rnd = random.Random(31)
        stars = []
        for i in range(70):
            sx, sy = rnd.uniform(20, W - 20), rnd.uniform(15, 330)
            if sx < 600 and sy < 250 and rnd.random() < 0.6:
                continue
            if math.hypot(sx - MOON[0], sy - MOON[1]) < 60 or (abs(sx - SUM[0]) < 260 and sy > SUM[1] + (abs(sx - SUM[0])) * 1.0 - 20):
                continue
            r = rnd.uniform(1.5, 3.2)
            stars.append([(sx, sy - r * 1.8), (sx + r * 0.45, sy - r * 0.45), (sx + r * 1.8, sy), (sx + r * 0.45, sy + r * 0.45),
                          (sx, sy + r * 1.8), (sx - r * 0.45, sy + r * 0.45), (sx - r * 1.8, sy), (sx - r * 0.45, sy - r * 0.45)])
        sc.add(stars, p["sun"], sh=1.5)
    elif p.get("dawn"):
        sc.add(circle(1140, 340, 88, n=90), p["sky0"])
        sc.add(circle(1140, 340, 46, n=72), p["sun2"], sh=2)
        sc.add(circle(1140, 340, 33, n=60), p["sun"])
    else:
        sc.add(circle(1190, 88, 32), p["sun"], sh=3.5)
        sc.add(circle(1190, 88, 21), p["sun2"], sh=1.5)
    # far range low behind the massif's left arm and right foot
    fx_, fy_ = wavy(-20, W + 20, 520, 26, 2.3, seed=12)
    sc.add(band(fx_, fy_, 720.0), p["far"], sh=2.5)
    sc.add(band(fx_, fy_, fy_ + 9 + 3 * np.sin(fx_ / 8.0)), p["far_snow"], sh=1.2)

    # Ama Dablam massif
    ax, ay = skyline()
    sc.add(band(ax, ay, 720.0), p["rock"], sh=4.5)
    cx, ytop = SUM
    # snow mantle: deep on the main tooth, thin crust along the left arm; edge parallel to the skyline with broad tongues
    dist = np.abs(ax - cx)
    depth = np.where(ax > 470, 40 + 230 * np.clip(1 - dist / 280, 0, 1) ** 1.3, 14 + 8 * np.clip((ax - 160) / 300, 0, 1))
    depth = depth + 26 * np.sin(ax / 19.0) ** 2 * (ax > 470) * np.clip(1 - dist / 300, 0, 1)
    depth = smooth(depth, 31)
    bot = np.minimum(smooth(ay + depth, 25), 700.0)
    bot = np.maximum(bot, ay + 8)
    # lit rock facets on the lower massif: straight-edged planes under the snow crust on the sun side (left of each
    # ridge line), cut as one card each
    for x0, x1, fx0, fx1 in ((170, 420, 150, 480), (560, 700, 520, 640)):
        m = (ax >= x0) & (ax <= x1)
        sc.add(list(zip(ax[m], bot[m] - 2)) + [(fx1, 660.0), (fx0, 660.0)], p["rock2"])
    sc.add(band(ax, bot - 1, np.minimum(bot + 8, 700)), p["rock_sh"], sh=0)
    sc.add(band(ax, ay, bot), p["snow"], sh=2)
    # face shade: the right flank of the tooth, cut along its ridge (pale blue), and the left arm's rock towers
    rgt = ax > cx + 4
    sline = ytop + (ax - cx) * 2.2
    m = rgt & (sline > ay)
    for r in runs(m):
        sc.add(band(ax[r], ay[r], np.minimum(np.minimum(sline[r], bot[r]), ay[r] + 260)), p["snow_sh"])
    # (no separate flutes or glacier lens: both read as posts/UFOs/strips at app size)
    # lower buttresses: a stacked card ridge in front of the massif's foot, one value darker
    t2 = smooth(ay, 121) + 250 + 16 * np.sin(ax / 53.0 + 1.3)
    t2 = np.maximum(t2, bot + 40)
    sc.add(band(ax, t2, 720.0), p["rock_sh"], sh=3)
    # rock towers on the left arm: keep the crest bare grey with a thin snow crust only
    # near spurs: the left grey spur and the big right brown spur crossing to the meadow
    lx = np.linspace(-20, 560, 300)
    ly = 560 + (lx + 20) * 0.16 + 6 * np.sin(lx / 27.0) + 3 * np.sin(lx / 9.0)
    sc.add(band(lx, ly, 760.0), p["lspur"], sh=4)
    slope_shade(sc, lx, ly, 30, p["lspur_sh"], thresh=0.1)
    rx = np.linspace(380, W + 20, 400)
    ry = 690 - (rx - 380) * 0.43 + 8 * np.sin(rx / 31.0) + 3 * np.sin(rx / 9.0)
    ry = np.maximum(ry, 360 + 6 * np.sin(rx / 17.0))
    sc.add(band(rx, ry, 760.0), p["spur"], sh=5)
    # grass on the upper spur: a lighter card patch following the crest
    sc.add(band(rx, ry + 10, ry + 46 + 14 * np.sin(rx / 40.0)), p["spur2"])
    # scrub dots and fir forest low on the spur
    rnd = random.Random(8)
    dots = []
    for i in range(60):
        x = rnd.uniform(420, 1270)
        yb = float(np.interp(x, rx, ry))
        y = yb + rnd.uniform(60, 180)
        r = rnd.uniform(3, 6)
        dots.append(circle(x, y, r, n=12, ry=r * 0.7))
    sc.add(dots, p["scrub"])
    rnd = random.Random(15)
    for i in range(26):
        x = 420 + i * 33 + rnd.uniform(-10, 10)
        y = 700 - (x - 380) * 0.12 + rnd.uniform(-10, 10)
        fir(sc, x, y, rnd.uniform(38, 60), p, tone="fir" if i % 3 else "fir2")
    # Tengboche meadow (foreground)
    mx = np.linspace(-20, W + 20, 400)
    my = 712 - 10 * np.sin(mx / 180.0) + 3 * np.sin(mx / 23.0)
    sc.add(band(mx, my, H + 20), p["meadow"], sh=5)
    tx = np.linspace(380, W + 20, 120)
    ty = np.interp(tx, mx, my) + 22 + (tx - 380) * 0.06
    sc.add(band(tx, ty, ty + 10 + (tx - 380) * 0.02), p["trail"])
    # gompa and chorten at the left, lodges at the right, flags, yaks, trees at the meadow edges
    fir(sc, 40, 735, 120, p)
    fir(sc, 84, 730, 96, p, tone="fir2")
    gompa(sc, 250, 730, 1.15, p, night)
    stupa(sc, 420, 738, 1.25, p)
    rhod = [scallop(470 + i * 26, 728 - (i % 2) * 4, 18, 11, lobes=6, phase=i, depth=0.14) for i in range(3)]
    sc.add(rhod, p["rhodo"], sh=2)
    sc.add([circle(462 + i * 13, 722 - (i % 3) * 3, 2.6, n=10) for i in range(6)], p["rhodo2"])
    for i, (lx_, roof) in enumerate(((930, "roof_b"), (1000, "roof_g"), (1070, "roof_r"), (1140, "roof_b"))):
        lodge(sc, lx_, 728 + (i % 2) * 3, 58, p, roof=roof)
    birch(sc, 1225, 742, 130, p, seed=3)
    birch(sc, 880, 734, 92, p, seed=5)
    # prayer flags from tall poles to the gompa roof and over the lodges
    sc.add([rect(560, 610, 564, 742), rect(1188, 610, 1192, 736)], p["pole"], sh=2)
    flag_string(sc, 562, 612, 300, 652, 16, p, size=11)
    flag_string(sc, 562, 612, 760, 700, 14, p, size=11)
    flag_string(sc, 1190, 612, 980, 690, 16, p, size=11)
    flag_string(sc, 1190, 612, 1290, 660, 8, p, size=11)
    for i, x in enumerate((640, 720)):
        yak(sc, x, 752 + i * 2, 2.1, p, facing=1 if i else -1, loaded=bool(i))
    # a monk in maroon and a trekker on the trail
    for px_, col in ((800, "maroon"), (836, "jacket")):
        py_ = 748
        k = 1.7
        sc.add([rect(px_ - 2.6 * k, py_ - 12 * k, px_ - 0.6 * k, py_), rect(px_ + 0.6 * k, py_ - 12 * k, px_ + 2.6 * k, py_),
                circle(px_, py_ - 27 * k, 3.6 * k, n=16)], p["person"], sh=2)
        sc.add([(px_ - 5 * k, py_ - 23 * k), (px_ + 5 * k, py_ - 23 * k), (px_ + 6.5 * k, py_ - 6 * k), (px_ - 6.5 * k, py_ - 6 * k)],
               p[col], sh=2)
    # calm foot strip
    gy2 = 792 + 3 * np.sin(mx / 50.0)
    sc.add(band(mx, gy2, H + 20), p["meadow3"], sh=4)
    return sc


def main():
    outs = sys.argv[1:4]
    t0 = time.time()
    build(NOON, False).render(outs[0], (W, H), ss=3)
    t1 = time.time()
    build(NIGHT, True).render(outs[1], (W, H), ss=3)
    build(DAWN, False).render(outs[2], (2560, 1600), ss=2, crop_top=20)
    print("noon %.1fs total %.1fs" % (t1 - t0, time.time() - t0))


if __name__ == "__main__":
    main()
