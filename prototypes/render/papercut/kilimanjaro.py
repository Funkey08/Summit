"""Kilimanjaro (Kibo) over the Amboseli plain as a paper-cut diorama. Usage: python kilimanjaro.py <noon> <night> <wallpaper>"""
import math
import random
import sys
import time

import numpy as np

from paper import (Scene, W, H, band, circle, cloud, crescent, load_peak, rect, resample,
                   ridge_design, wavy)

NOON = dict(
    sky0="#e3e6d8", sky1="#cbdde0", sky2="#b2cfdc", sun="#fae3a0", sun2="#f6d27e",
    cloud="#fbf8ef", cloud2="#eceee9",
    mtn="#7b88a8", mtn_shade="#66739a", snow="#fbfaf4", snow_shade="#d6deea",
    forest="#5d7560", forest2="#4f6853",
    plain_far="#d9c690", plain_mid="#cdb06d", plain_near="#b89552", grass="#9c7c3f", grass2="#86692f",
    marsh="#79a7a6", refl="#a9c6c8", marsh_green="#6f9a57",
    acacia="#55703c", acacia2="#6c8746", bark="#4a3a2e",
    eleph="#7d7472", eleph2="#6a6260", tusk="#f4efe2",
    giraffe="#d49a4a", spots="#8a5a2c", maasai="#c8322b", maasai2="#2b4fa0", skin="#3a2620",
    hut="#9a7650", hut_roof="#7a5a3a", fire="#f5c75a", fire2="#e8822f", lit="#3a2a22",
    egret="#fbfaf4", far_animals="#6f6a5c", zebra="#f4f0e6", zebra2="#2a2a30",
    shadow=(40, 34, 30), shadow_alpha=80,
)
NIGHT = dict(
    sky0="#2f3b69", sky1="#25305a", sky2="#1b2447", sun="#f4e8c2", sun2="#f4e8c2",
    cloud="#5a6694", cloud2="#4c5886",
    mtn="#3b4573", mtn_shade="#2e3762", snow="#c8d3e8", snow_shade="#9aa8c6",
    forest="#1b2633", forest2="#17212c",
    plain_far="#2e3248", plain_mid="#262a3c", plain_near="#1f2230", grass="#1a1c26", grass2="#15171f",
    marsh="#24345a", refl="#4a5c84", marsh_green="#1c2a2c",
    acacia="#141a1e", acacia2="#1a2226", bark="#121214",
    eleph="#2e2f3c", eleph2="#262733", tusk="#9c9a98",
    giraffe="#3a3238", spots="#28222a", maasai="#5a2430", maasai2="#24305a", skin="#141214",
    hut="#2c2626", hut_roof="#221d1e", fire="#f5c75a", fire2="#e8822f", lit="#f5c75a",
    egret="#8a8e9c", far_animals="#1c1e28", zebra="#6a6c7a", zebra2="#17181f",
    shadow=(4, 6, 16), shadow_alpha=120,
)
MOON_X = 1060.0


def acacia(sc, x, y, h, p, seed, sh=3):
    """Umbrella thorn: thin forked trunk, wide flat-topped canopy in two cut tones."""
    rnd = random.Random(seed)
    w = h * rnd.uniform(1.5, 1.9)
    t = h * 0.035 + 0.8
    ty = y - h * 0.72
    trunk = [
        [(x - t, y), (x - t * 0.6, y - h * 0.4), (x - w * 0.22, ty), (x - w * 0.22 + t * 1.2, ty), (x + t * 0.4, y - h * 0.42), (x + t, y)],
        [(x - t * 0.3, y - h * 0.38), (x + w * 0.24, ty), (x + w * 0.24 + t * 1.2, ty), (x + t * 0.8, y - h * 0.4)],
        [(x - t * 0.3, y - h * 0.38), (x + w * 0.02, ty), (x + w * 0.02 + t, ty), (x + t * 0.7, y - h * 0.4)],
    ]
    sc.add(trunk, p["bark"], sh=sh * 0.7)
    can = []
    xs = np.linspace(x - w / 2, x + w / 2, 160)
    top = ty - h * 0.24 * np.sqrt(np.clip(1 - ((xs - x) / (w / 2)) ** 2, 0, 1)) ** 0.5 \
        - h * 0.035 * np.abs(np.sin((xs - x) / (w / 9.0) * math.pi + seed)) * np.sqrt(np.clip(1 - ((xs - x) / (w / 2)) ** 2, 0, 1))
    bot = ty + h * 0.05 * np.sqrt(np.clip(1 - ((xs - x) / (w / 2)) ** 2, 0, 1))
    sc.add(band(xs, top, bot), p["acacia"], sh=sh)
    xs2 = np.linspace(x - w * 0.42, x + w * 0.3, 40)
    top2 = ty - h * 0.24 * np.sqrt(np.clip(1 - ((xs2 - x + w * 0.06) / (w * 0.36)) ** 2, 0, 1)) ** 0.5 - 1.5
    sc.add(band(xs2, top2, top2 + h * 0.07 * np.sqrt(np.clip(1 - ((xs2 - x + w * 0.06) / (w * 0.36)) ** 2, 0, 1))), p["acacia2"])


def elephant(sc, x, y, s, p, facing=1, tusks=True):
    f = facing
    body = circle(x, y - 26 * s, 24 * s, n=40, ry=17 * s)
    rump = circle(x - f * 12 * s, y - 28 * s, 14 * s, n=30, ry=14 * s)
    head = circle(x + f * 22 * s, y - 32 * s, 11 * s, n=30, ry=12 * s)
    trunk = [(x + f * 28 * s, y - 32 * s), (x + f * 33 * s, y - 20 * s), (x + f * 33 * s, y - 6 * s), (x + f * 36 * s, y - 3 * s),
             (x + f * 30 * s, y - 3 * s), (x + f * 28 * s, y - 18 * s), (x + f * 22 * s, y - 26 * s)]
    legs = [rect(x + f * dx * s - 4.5 * s, y - 18 * s, x + f * dx * s + 4.5 * s, y) for dx in (-14, -4, 8, 17)]
    sc.add([body, rump, head, trunk] + legs, p["eleph"], sh=3)
    ear = [(x + f * 14 * s, y - 42 * s), (x + f * 22 * s, y - 40 * s), (x + f * 20 * s, y - 22 * s), (x + f * 12 * s, y - 26 * s)]
    sc.add(ear, p["eleph2"], sh=1.5)
    if tusks:
        sc.add([(x + f * 28 * s, y - 24 * s), (x + f * 36 * s, y - 20 * s), (x + f * 40 * s, y - 24 * s), (x + f * 35 * s, y - 18 * s),
                (x + f * 28 * s, y - 21 * s)], p["tusk"])


def giraffe(sc, x, y, s, p, facing=1):
    f = facing
    legs = [rect(x + f * dx * s - 1.6 * s, y - 40 * s, x + f * dx * s + 1.6 * s, y) for dx in (-12, -8, 8, 12)]
    body = [(x - f * 15 * s, y - 38 * s), (x + f * 14 * s, y - 46 * s), (x + f * 15 * s, y - 36 * s), (x - f * 14 * s, y - 32 * s)]
    neck = [(x + f * 8 * s, y - 44 * s), (x + f * 24 * s, y - 92 * s), (x + f * 29 * s, y - 91 * s), (x + f * 16 * s, y - 40 * s)]
    head = [(x + f * 23 * s, y - 94 * s), (x + f * 36 * s, y - 92 * s), (x + f * 36 * s, y - 88 * s), (x + f * 27 * s, y - 87 * s)]
    ossi = [rect(x + f * 25 * s - 0.8 * s, y - 99 * s, x + f * 25 * s + 0.8 * s, y - 93 * s)]
    tail = [rect(x - f * 15 * s - 0.6 * s, y - 37 * s, x - f * 15 * s + 0.6 * s, y - 24 * s)]
    sc.add(legs + [body, neck, head] + ossi + tail, p["giraffe"], sh=3)
    spots = []
    rnd = random.Random(int(x))
    for i in range(9):
        px = x + f * rnd.uniform(-11, 11) * s
        py = y - rnd.uniform(35, 42) * s
        spots.append(circle(px, py, 1.8 * s, n=6))
    for i in range(6):
        t = (i + 0.5) / 6
        px = x + f * (12 + 13 * t) * s
        py = y - (46 + 44 * t) * s
        spots.append(circle(px, py, 1.4 * s, n=6))
    sc.add(spots, p["spots"])


def maasai(sc, x, y, s, p, cloth="maasai", staff=True):
    sc.add([rect(x - 2.2 * s, y - 12 * s, x - 0.6 * s, y), rect(x + 0.6 * s, y - 12 * s, x + 2.2 * s, y),
            circle(x, y - 35 * s, 3.2 * s, n=16)], p["skin"], sh=2)
    sc.add([(x - 4.5 * s, y - 30 * s), (x + 4.5 * s, y - 30 * s), (x + 5.5 * s, y - 11 * s), (x - 5.5 * s, y - 11 * s)], p[cloth], sh=2)
    if staff:
        sc.add([(x + 7 * s, y - 42 * s), (x + 8.2 * s, y - 42 * s), (x + 8.2 * s, y), (x + 7 * s, y)], p["bark"], sh=2)


def hut(sc, x, y, w, p, lit=False):
    h = w * 0.5
    sc.add(rect(x - w / 2, y - h, x + w / 2, y), p["hut"], sh=2)
    xs = np.linspace(x - w / 2 - 2, x + w / 2 + 2, 30)
    top = y - h - w * 0.28 * np.sqrt(np.clip(1 - ((xs - x) / (w / 2 + 2)) ** 2, 0, 1))
    sc.add(band(xs, top, np.full_like(xs, y - h + 2)), p["hut_roof"], sh=2)
    sc.add(rect(x - w * 0.1, y - h * 0.6, x + w * 0.1, y), p["lit"])


def zebra(sc, x, y, s, p, facing=1):
    """Plains zebra: barrel body, arched neck with an upright mane, long head angled down with ears and a dark
    muzzle, legs, and bold stripes (body bands, neck chevrons, leg rings)."""
    f = facing

    def T(pts):
        return [(x + f * px * s, y + py * s) for px, py in pts]
    body = T([(-12, -12), (-13, -18), (-9, -21), (0, -21), (7, -20), (11, -17), (11, -12), (6, -10), (-8, -10)])
    neck = T([(7, -20), (11, -29), (14, -31), (16, -28), (12, -17)])
    head = T([(12, -31), (15, -33), (20, -27), (22, -22), (20, -21), (16, -25), (13, -27)])
    ears = T([(13, -32), (13.5, -36), (15, -32.5)])
    legs = [T([(dx - 1.2, -11), (dx + 1.2, -11), (dx + 1.0, 0), (dx - 1.0, 0)]) for dx in (-10, -7, 6, 9)]
    tail = T([(-12, -17), (-14.5, -11), (-13.5, -11), (-11.5, -16)])
    sc.add([body, neck, head, ears, tail] + legs, p["zebra"], sh=2)
    st = [T([(dx - 0.9, -20.6), (dx + 0.9, -20.6), (dx + 1.6, -13), (dx + 0.2, -11), (dx - 0.4, -13)])
          for dx in (-8.5, -5, -1.5, 2, 5.5)]
    st += [T([(-12.5, -17 + k * 2.2), (-8, -16.2 + k * 2.2), (-8, -15.2 + k * 2.2), (-12.6, -15.8 + k * 2.2)]) for k in range(2)]
    st += [T([(8 + k * 1.6, -22 - k * 2.6), (12 + k * 1.2, -24 - k * 2.6), (12.4 + k * 1.2, -23 - k * 2.6),
              (8.6 + k * 1.6, -21 - k * 2.6)]) for k in range(3)]
    st += [T([(11.2, -31.5), (14.6, -33.6), (14, -34.6), (10.8, -32.6)])]
    st += [T([(19.4, -24), (22, -22), (20, -21), (18.6, -22.4)])]
    st += [T([(dx - 1.2, -6), (dx + 1.2, -6), (dx + 1.2, -4.8), (dx - 1.2, -4.8)]) for dx in (-10, -7, 6, 9)]
    sc.add(st, p["zebra2"])


def build(p, night):
    sc = Scene(shadow=p["shadow"], shadow_alpha=p["shadow_alpha"])
    peak = load_peak("kilimanjaro")
    sc.add(rect(-10, -60, W + 10, H + 10), p["sky0"])
    xs, ys = wavy(-20, W + 20, 300, 6, 1.2, seed=3)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky1"], sh=4, sha=34)
    xs, ys = wavy(-20, W + 20, 150, 7, 1.6, phase=1.0, seed=5)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky2"], sh=4, sha=34)
    if night:
        sc.add(crescent(MOON_X, 110, 38, off=0.35), p["sun"], sh=3.5)
        rnd = random.Random(23)
        stars = []
        for i in range(56):
            sx, sy = rnd.uniform(20, W - 20), rnd.uniform(15, 330)
            if sx < 600 and sy < 250 and rnd.random() < 0.6:
                continue
            if abs(sx - MOON_X) < 60 and abs(sy - 110) < 60:
                continue
            r = rnd.uniform(1.6, 3.4)
            stars.append([(sx, sy - r * 1.8), (sx + r * 0.45, sy - r * 0.45), (sx + r * 1.8, sy), (sx + r * 0.45, sy + r * 0.45),
                          (sx, sy + r * 1.8), (sx - r * 0.45, sy + r * 0.45), (sx - r * 1.8, sy), (sx - r * 0.45, sy - r * 0.45)])
        sc.add(stars, p["sun"], sh=1.5)
    elif p.get("dawn"):
        sc.add(circle(1225, 480, 90, n=90), p["sky0"])
        sc.add(circle(1225, 480, 46, n=72), p["sun2"], sh=2)
        sc.add(circle(1225, 480, 33, n=60), p["sun"])
    else:
        sc.add(circle(1090, 118, 42), p["sun"], sh=3.5)
        sc.add(circle(1090, 118, 28), p["sun2"], sh=1.5)
    # Kibo: broad flat-topped dome from the DEM ridge, enlarged (the hero)
    kx, ky = ridge_design(peak, 2, xshift=-170.0, stretch=1.35, base=520.0)
    kx, ky = resample(kx, ky, n=700)
    i0 = int(np.argmin(ky))
    kx = kx[i0] + (kx - kx[i0]) * 1.7
    kx, ky = resample(kx, ky, n=700)
    ky = np.maximum(ky, ky.min() + 12)
    ky = np.minimum(ky, 540.0)
    sc.add(band(kx, ky, 620.0), p["mtn"], sh=4)
    it = int(np.argmin(ky))
    cx, ytop = kx[it], ky[it]
    flat = np.where(ky <= ytop + 0.5)[0]
    cx = float(kx[flat].mean())
    yline = ytop + (kx - (cx + 60)) * 1.1
    m = (kx > cx + 60) & (yline > ky)
    sc.add(band(kx[m], ky[m], np.minimum(620.0, yline[m])), p["mtn_shade"])
    # snow: summit icefields as a flat cap plus separate glacier strips below the rim (gentle, rounded)
    cap = ytop + 40 + 9 * np.sin((kx - cx) / 23.0) + 12 * np.clip(np.cos((kx - cx) / 14.0), 0, 1) ** 2 + 26 * np.exp(-((kx - cx + 150) / 15) ** 2) + 36 * np.exp(-((kx - cx + 60) / 17) ** 2) + 22 * np.exp(-((kx - cx - 30) / 13) ** 2)
    ms = cap > ky + 1
    idx = np.where(ms)[0]
    if len(idx):
        a, b = idx.min(), idx.max() + 1
        sx_, st, sb = kx[a:b], ky[a:b], np.maximum(cap[a:b], ky[a:b])
        sc.add(band(sx_, st, sb), p["snow"], sh=2.5)
        mm = (sx_ > cx + 60)
        sb2 = np.minimum(sb, yline[a:b])
        mm = mm & (sb2 > st)
        if mm.any():
            sc.add(band(sx_[mm], st[mm], sb2[mm]), p["snow_shade"])
    strips = []
    rnd = random.Random(4)
    for gx0, L, lean in ((cx - 150, 46, -0.35), (cx - 60, 60, -0.25), (cx + 30, 40, 0.1)):
        gtop = float(np.interp(gx0, kx, np.maximum(cap, ky))) - 3
        w0 = rnd.uniform(9, 13)
        strips.append([(gx0 - w0 / 2, gtop), (gx0 + w0 / 2, gtop), (gx0 + lean * L + w0 * 0.15, gtop + L),
                       (gx0 + lean * L - w0 * 0.25, gtop + L - 3)])
    pass
    # forest belt and the cloud belt floating across Kibo's lower slopes
    fx_ = np.linspace(-20, W + 20, 300)
    fy_ = np.minimum(510.0, 520 + 8 * np.sin(fx_ / 47.0) + 4 * np.sin(fx_ / 13.0) - 30 * np.exp(-((fx_ - cx) / 380) ** 2))
    sc.add(band(fx_, fy_, 640.0), p["forest"], sh=3)
    cl = [cloud(640, 494, 1440, 54, seed=1, n=17)]
    pass
    sc.add(cl, p["cloud2"], sh=4)
    sc.add([cloud(470, 514, 860, 40, seed=5, n=11), cloud(1090, 514, 600, 36, seed=6, n=8)], p["cloud"], sh=4)
    # far plain with tiny acacias and a line of far elephants
    px = np.linspace(-20, W + 20, 300)
    py = 568 + 3 * np.sin(px / 61.0) + 2 * np.sin(px / 17.0)
    sc.add(band(px, py, H + 20), p["plain_far"], sh=3)
    rnd = random.Random(8)
    for i in range(14):
        ax = rnd.uniform(10, W - 10)
        acacia(sc, ax, 572 + rnd.uniform(-2, 4), rnd.uniform(14, 22), p, seed=i, sh=1.5)
    for i in range(7):
        elephant(sc, 330 + i * 19 + rnd.uniform(-3, 3), 579, 0.28, p, facing=1, tusks=False)
    # Amboseli marsh with a partial cut reflection of the snow cap and egrets
    mx_ = np.linspace(420, 1020, 200)
    mtop = 594 + 4 * np.sin(mx_ / 21.0)
    mbot = 620 + 5 * np.sin(mx_ / 31.0) - 28 * np.clip((np.abs(mx_ - 720) - 200) / 100, 0, 1)
    sc.add(band(mx_, mtop, mbot), p["marsh"], sh=0)
    if len(idx):
        k = 0.22
        sel = (sx_ > 440) & (sx_ < 1000)
        rt = 600 + (sb[sel] - st[sel]) * 0 + (st[sel] - ytop) * k
        rb = 600 + (sb[sel] - ytop) * k
        sc.add(band(sx_[sel], rt, np.minimum(rb, 614)), p["refl"])
    sc.add([rect(500 + i * 37, 597 + (i % 3) * 5, 516 + i * 37, 598.6 + (i % 3) * 5) for i in range(12)], p["marsh"])
    sc.add([circle(560, 608, 2.2, n=10), circle(600, 604, 2.2, n=10), circle(860, 610, 2.2, n=10)], p["egret"], sh=1)
    _gx = np.linspace(400, 1040, 160); sc.add(band(_gx, 642 - 26 * np.sqrt(np.clip(1 - ((_gx - 720) / 320) ** 2, 0, 1)) + 2 * np.sin(_gx / 9.0) * np.sqrt(np.clip(1 - ((_gx - 720) / 320) ** 2, 0, 1)), 642.0), p["marsh_green"], sh=2)
    # mid plain: elephant family, giraffes, a manyatta
    qx = np.linspace(-20, W + 20, 300)
    qy = 636 + 4 * np.sin(qx / 41.0) + 2 * np.sin(qx / 11.0)
    sc.add(band(qx, qy, H + 20), p["plain_mid"], sh=4)
    acacia(sc, 960, 642, 70, p, seed=31)
    for i, (zx, zf) in enumerate(((800, 1), (856, 1), (918, -1))):
        zebra(sc, zx, 664 + i, 1.7, p, facing=zf)
    elephant(sc, 560, 668, 1.5, p, facing=1)
    elephant(sc, 640, 672, 0.9, p, facing=1, tusks=False)
    elephant(sc, 720, 670, 1.65, p, facing=-1)
    for i, hx in enumerate((210, 246, 282)):
        hut(sc, hx, 646 + i * 1.5, 26, p, lit=night)
    if night:
        sc.add([(318, 650), (322, 632), (326, 642), (330, 628), (334, 650)], p["fire2"], sh=0)
        sc.add([(322, 650), (326, 638), (330, 650)], p["fire"])
    # foreground: big acacia left, Maasai herders, grass bank
    gx = np.linspace(-20, W + 20, 400)
    gy = 738 + 5 * np.sin(gx / 37.0) + 3 * np.sin(gx / 12.0) - np.clip((260 - gx) / 260, 0, 1) * 34 \
        - np.clip((gx - 1040) / 240, 0, 1) * 24
    sc.add(band(gx, gy, H + 20), p["plain_near"], sh=5)
    acacia(sc, 120, 712, 250, p, seed=41, sh=5)
    acacia(sc, 1215, 718, 150, p, seed=42, sh=5)
    giraffe(sc, 1080, 742, 1.75, p, facing=-1)
    giraffe(sc, 1150, 738, 1.45, p, facing=1)
    maasai(sc, 360, 745, 1.5, p)
    maasai(sc, 392, 747, 1.4, p, cloth="maasai2", staff=False)
    maasai(sc, 870, 744, 1.45, p)
    tufts = []
    rnd = random.Random(12)
    for i in range(40):
        tx = rnd.uniform(0, W)
        ty = float(np.interp(tx, gx, gy)) + 3
        hh = rnd.uniform(8, 18)
        tufts.append([(tx - 4, ty), (tx - 2, ty - hh), (tx, ty - 2), (tx + 2, ty - hh * 0.9), (tx + 5, ty)])
    sc.add(tufts, p["grass"], sh=2)
    gy2 = 788 + 4 * np.sin(gx / 50.0) - np.clip((180 - gx) / 180, 0, 1) * 20
    sc.add(band(gx, gy2, H + 20), p["grass2"], sh=5)
    return sc


DAWN = dict(NOON, sky0="#f7d9a8", sky1="#efc09a", sky2="#b9a6c4", sun="#fff0cf", sun2="#ffd99a",
            cloud="#fde9d2", cloud2="#efcfc0", mtn="#8a7fa6", mtn_shade="#6f6490", snow="#ffe6cf", snow_shade="#e7bdb5",
            plain_far="#e2b97c", plain_mid="#d6a360", marsh="#b39fb6", refl="#d6b8bf", shadow=(52, 34, 40), dawn=True)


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
