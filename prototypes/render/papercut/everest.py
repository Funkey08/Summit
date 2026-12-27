"""Everest from Kala Patthar as a paper-cut diorama. Usage: python everest.py <noon> <night> <wallpaper>"""
import math
import random
import sys
import time

import numpy as np

from paper import (Scene, W, H, band, circle, cloud, crescent, load_peak, rect, resample,
                   ridge_design, wavy)

NOON = dict(
    sky0="#dfe7ea", sky1="#bcd4e2", sky2="#9cc0db", sun="#fae3a0", sun2="#f6d27e",
    cloud="#fbf8ef", cloud2="#eceee9",
    far="#aebdd0", far_snow="#eef2f6",
    ev="#4f5a73", ev_shade="#3f4860", ev_snow="#fbfaf4", ev_snow_sh="#d3dce9", plume="#f4f4ef",
    nup="#6c7690", nup_shade="#596280", nup_snow="#f4f6f6", nup_snow_sh="#cdd7e4",
    glacier="#9a958c", serac="#f2f4f4", moraine="#857c70",
    hill="#8c7c66", hill2="#7a6b58", rock="#5e5650", rock2="#4c4540",
    lodge="#c9c0b0", roof_b="#3d6fa8", roof_g="#4f8a5a", window="#3a3430",
    stupa="#f4f1e8", stupa_gold="#d9a83a", eye="#2a2a35",
    yak="#3a302c", yak2="#efe9de", load="#b8402e",
    f1="#2f63b8", f2="#f2f0ea", f3="#c8372d", f4="#3f9a55", f5="#f0c43a", string="#4c4540",
    lit="#3a3430", person="#2f3440", jacket="#d0452f",
    shadow=(22, 26, 48), shadow_alpha=85,
)
NIGHT = dict(
    sky0="#2f3b69", sky1="#25305a", sky2="#1b2447", sun="#f4e8c2", sun2="#f4e8c2",
    cloud="#3b4775", cloud2="#34406b",
    far="#2d3963", far_snow="#7d8db2",
    ev="#222b4c", ev_shade="#1b2240", ev_snow="#c8d3e8", ev_snow_sh="#97a6c4", plume="#8e9bbd",
    nup="#2b355c", nup_shade="#232c4e", nup_snow="#b4c1db", nup_snow_sh="#8a99ba",
    glacier="#2c3046", serac="#7f8cab", moraine="#262a3c",
    hill="#23222e", hill2="#1d1d27", rock="#18181f", rock2="#131318",
    lodge="#3a3a46", roof_b="#22304a", roof_g="#23352c", window="#f5c75a",
    stupa="#9fa3b4", stupa_gold="#8a7444", eye="#15151c",
    yak="#141214", yak2="#55535a", load="#4a2228",
    f1="#24386a", f2="#8c8c94", f3="#5c2530", f4="#244034", f5="#7a6a34", string="#121216",
    lit="#f5c75a", person="#0f1014", jacket="#5c2530",
    shadow=(4, 6, 16), shadow_alpha=120,
)
MOON_X = 1080.0


def snow_on(sc, xs, top, depth, col, sh=2.0):
    sc.add(band(xs, top, top + depth), col, sh=sh)


def flag_string(sc, x0, y0, x1, y1, sag, p, n=None, size=9.0):
    """Lungta string: sagging cord with square flags in the five colours, cut paper."""
    L = math.hypot(x1 - x0, y1 - y0)
    n = n or max(4, int(L / (size * 1.5)))
    pts = []
    for i in range(41):
        t = i / 40
        pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)))
    cord = pts + [(x, y + 0.9) for x, y in pts[::-1]]
    sc.add(cord, p["string"])
    cols = ["f1", "f2", "f3", "f4", "f5"]
    groups = {c: [] for c in cols}
    for i in range(n):
        t = (i + 0.5) / n
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)
        s = size
        groups[cols[i % 5]].append([(x - s * 0.45, y), (x + s * 0.45, y + s * 0.05), (x + s * 0.4, y + s * 1.05), (x - s * 0.5, y + s)])
    for c in cols:
        sc.add(groups[c], p[c], sh=1.6)


def stupa(sc, x, y, s, p):
    """Chorten with whitewashed dome, gold spire and painted eyes."""
    sc.add([rect(x - 26 * s, y - 10 * s, x + 26 * s, y), rect(x - 20 * s, y - 18 * s, x + 20 * s, y - 10 * s)], p["stupa"], sh=3)
    xs = np.linspace(x - 18 * s, x + 18 * s, 40)
    top = y - 18 * s - 16 * s * np.sqrt(np.clip(1 - ((xs - x) / (18 * s)) ** 2, 0, 1))
    sc.add(band(xs, top, np.full_like(xs, y - 17 * s)), p["stupa"], sh=3)
    sc.add(rect(x - 8 * s, y - 42 * s, x + 8 * s, y - 33 * s), p["stupa"], sh=2)
    sc.add([(x - 6 * s, y - 42 * s), (x, y - 66 * s), (x + 6 * s, y - 42 * s)], p["stupa_gold"], sh=2)
    eyes = [circle(x - 3.8 * s, y - 38 * s, 2.7 * s, n=16, ry=1.3 * s), circle(x + 3.8 * s, y - 38 * s, 2.7 * s, n=16, ry=1.3 * s),
            [(x - 0.8 * s, y - 36 * s), (x + 0.8 * s, y - 36 * s), (x, y - 34 * s)]]
    sc.add(eyes, p["eye"])


def yak(sc, x, y, s, p, facing=1, loaded=True):
    f = facing
    body = circle(x, y - 15 * s, 15 * s, n=36, ry=9 * s)
    hump = circle(x + f * 6 * s, y - 20 * s, 8 * s, n=24, ry=6 * s)
    skirt = [(x - 15 * s, y - 14 * s), (x + 15 * s, y - 14 * s), (x + 13 * s, y - 6 * s), (x - 13 * s, y - 6 * s)]
    head = circle(x + f * 17 * s, y - 15 * s, 5 * s, n=20, ry=4.5 * s)
    legs = [rect(x + f * dx * s - 2 * s, y - 8 * s, x + f * dx * s + 2 * s, y) for dx in (-10, -5, 6, 10)]
    horns = [(x + f * 15 * s, y - 19 * s), (x + f * 13 * s, y - 25 * s), (x + f * 18 * s, y - 20 * s)]
    tail = [(x - f * 14 * s, y - 18 * s), (x - f * 18 * s, y - 8 * s), (x - f * 15 * s, y - 8 * s)]
    sc.add([body, hump, skirt, head, horns, tail] + legs, p["yak"], sh=2.2)
    sc.add(circle(x + f * 19 * s, y - 15 * s, 2 * s, n=12), p["yak2"])
    if loaded:
        sc.add(rect(x - 8 * s, y - 28 * s, x + 7 * s, y - 20 * s), p["load"], sh=1.5)


def lodge(sc, x, y, w, p, roof="roof_b", lit=False):
    h = w * 0.42
    sc.add(rect(x, y - h, x + w, y), p["lodge"], sh=2)
    sc.add([(x - 2, y - h + 1), (x + w * 0.1, y - h - w * 0.16), (x + w * 0.9, y - h - w * 0.16), (x + w + 2, y - h + 1)], p[roof], sh=2)
    wins = [rect(x + w * (0.12 + i * 0.22), y - h * 0.7, x + w * (0.12 + i * 0.22) + w * 0.1, y - h * 0.35) for i in range(4)]
    sc.add(wins, p["window"])


def build(p, night):
    sc = Scene(shadow=p["shadow"], shadow_alpha=p["shadow_alpha"])
    peak = load_peak("everest")
    xshift = 40.0
    sc.add(rect(-10, -60, W + 10, H + 10), p["sky0"])
    xs, ys = wavy(-20, W + 20, 300, 6, 1.2, seed=3)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky1"], sh=4, sha=34)
    xs, ys = wavy(-20, W + 20, 150, 7, 1.6, phase=1.0, seed=5)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky2"], sh=4, sha=34)
    if night:
        sc.add(crescent(MOON_X, 104, 36, off=0.35), p["sun"], sh=3.5)
        rnd = random.Random(29)
        stars = []
        for i in range(70):
            sx, sy = rnd.uniform(20, W - 20), rnd.uniform(15, 340)
            if sx < 600 and sy < 250 and rnd.random() < 0.6:
                continue
            if abs(sx - MOON_X) < 55 and abs(sy - 104) < 55:
                continue
            r = rnd.uniform(1.5, 3.3)
            stars.append([(sx, sy - r * 1.8), (sx + r * 0.45, sy - r * 0.45), (sx + r * 1.8, sy), (sx + r * 0.45, sy + r * 0.45),
                          (sx, sy + r * 1.8), (sx - r * 0.45, sy + r * 0.45), (sx - r * 1.8, sy), (sx - r * 0.45, sy - r * 0.45)])
        sc.add(stars, p["sun"], sh=1.5)
    else:
        sc.add(circle(1100, 104, 40), p["sun"], sh=3.5)
        sc.add(circle(1100, 104, 27), p["sun2"], sh=1.5)
    # far ranges (layers 0,1)
    for li, st in ((0, 1.4), (1, 1.3)):
        rx, ry = ridge_design(peak, li, xshift=xshift, stretch=st, base=640.0)
        rx, ry = resample(rx, ry)
        sc.add(band(rx, ry, 700.0), p["far"], sh=2.5)
        snow_on(sc, rx, ry, 10 + 4 * np.sin(rx / 7.0), p["far_snow"], sh=1.2)
    # Everest + West Shoulder (layer 2), the hero, with a summit plume
    ex, ey = ridge_design(peak, 2, xshift=xshift, stretch=1.35, base=640.0)
    ex, ey = resample(ex, ey, n=800)
    it = int(np.argmin(ey))
    cx, ytop = ex[it], ey[it]
    if not night:
        pl = [(cx - 2, ytop + 4), (cx + 60, ytop - 3), (cx + 150, ytop + 2), (cx + 230, ytop + 14), (cx + 150, ytop + 10),
              (cx + 70, ytop + 13), (cx + 4, ytop + 18)]
        pl2 = [(cx + 20, ytop + 22), (cx + 90, ytop + 20), (cx + 170, ytop + 28), (cx + 95, ytop + 27), (cx + 30, ytop + 30)]
        sc.add([pl, pl2], p["plume"], sh=2)
    sc.add(band(ex, ey, 720.0), p["ev"], sh=4)
    yline = ytop + (ex - cx) * 1.3
    m = (ex > cx) & (yline > ey)
    sc.add(band(ex[m], ey[m], np.minimum(720.0, yline[m])), p["ev_shade"])
    # snow: a thin skyline crust plus the gentle summit snowfield and a few couloir tongues
    d = 9 + 4 * np.sin(ex / 9.0)
    snow_on(sc, ex, ey, d, p["ev_snow"], sh=1.5)
    sf = (np.abs(ex - cx) < 90)
    cap = ytop + 46 + 10 * np.sin((ex - cx) / 13.0)
    sc.add(band(ex[sf], ey[sf], np.maximum(ey[sf], cap[sf])), p["ev_snow"], sh=2)
    mm = sf & (ex > cx) & (yline > ey)
    sc.add(band(ex[mm], ey[mm], np.minimum(np.maximum(ey[mm], cap[mm]), yline[mm])), p["ev_snow_sh"])
    # Nuptse wall in front (layer 3), long ridge across the right half
    nx, ny = ridge_design(peak, 3, xshift=xshift, stretch=1.15, base=640.0)
    nx, ny = resample(nx, ny, n=800)
    sc.add(band(nx, ny, 760.0), p["nup"], sh=4.5)
    # shade on Nuptse and its neighbours: right of a steep line from each local summit (cut darker pieces)
    kts = []
    for px0 in (90, 520, 1110):
        win = np.abs(nx - px0) < 90
        kts.append(int(np.argmin(np.where(win, ny, 1e9))))
    shade_bot = np.full_like(ny, -1.0)
    for i, kt in enumerate(kts):
        end = kts[i + 1] if i + 1 < len(kts) else len(nx) - 1
        v = kt + int(np.argmax(ny[kt:end + 1]))
        if i + 1 == len(kts):
            v = len(nx) - 1
        nl = ny[kt] + (nx - nx[kt]) * 2.4
        vl = ny[v] + (nx[v] - nx) * 1.2 if i + 1 < len(kts) else np.full_like(nx, 1e9)
        bot = np.minimum(np.minimum(760.0, nl), vl)
        m3 = (nx > nx[kt]) & (nx <= nx[v]) & (bot > ny)
        if m3.any():
            sc.add(band(nx[m3], ny[m3], bot[m3]), p["nup_shade"])
            shade_bot[m3] = bot[m3]
    m3 = shade_bot > ny
    nl = shade_bot
    # snow: a rounded lobed crust along the whole wall, thicker high up (gentle, no spikes)
    dep = 10 + 14 * np.clip((520 - ny) / 300, 0, 1) + 7 * np.clip(np.cos(nx / 11.0), 0, 1) ** 2 * np.clip((520 - ny) / 200, 0, 1)
    snow_on(sc, nx, ny, dep, p["nup_snow"], sh=1.5)
    msk = m3 & (ny + dep < nl)
    idxs = np.where(m3)[0]
    if len(idxs):
        for run in np.split(idxs, np.where(np.diff(idxs) > 1)[0] + 1):
            sc.add(band(nx[run], ny[run], np.minimum(ny[run] + dep[run], np.maximum(nl[run], ny[run]))), p["nup_snow_sh"])
    flutes, flutes_sh = [], []
    sc.add(flutes, p["nup_snow"], sh=1.2)
    sc.add(flutes_sh, p["nup_snow_sh"], sh=1.2)
    # Khumbu glacier: grey rubble sheet with a line of white seracs, moraine ridge
    gx = np.linspace(-20, W + 20, 400)
    gy = 600 + 6 * np.sin(gx / 33.0) + 3 * np.sin(gx / 11.0)
    sc.add(band(gx, gy, H + 20), p["glacier"], sh=3)
    ser = []
    rnd = random.Random(14)
    for i in range(40):
        sx_ = rnd.uniform(320, 1280) if i < 24 else -99
        sy_ = 612 + rnd.uniform(0, 20)
        h = rnd.uniform(5, 10)
        w0 = h * rnd.uniform(1.2, 2.0)
        ser.append([(sx_ - w0 / 2, sy_), (sx_ - w0 * 0.4, sy_ - h * 0.75), (sx_ - w0 * 0.05, sy_ - h), (sx_ + w0 * 0.35, sy_ - h * 0.85),
                    (sx_ + w0 / 2, sy_)])
    sc.add(ser, p["serac"], sh=1.5)
    my_ = 640 + 6 * np.sin(gx / 25.0) + 3 * np.sin(gx / 8.0)
    sc.add(band(gx, my_, H + 20), p["moraine"], sh=3)
    # Gorak Shep lodges with blue/green roofs on the sandy flat, yak train on the trail
    for i, (lx, r) in enumerate(((740, "roof_b"), (790, "roof_g"), (838, "roof_b"), (884, "roof_b"), (930, "roof_g"))):
        lodge(sc, lx, 654 + (i % 2) * 2, 40, p, roof=r, lit=night)
    # Kala Patthar slope (left, rising) and right hill
    hx = np.linspace(-20, W + 20, 400)
    hy = 690 - 120 * np.clip((560 - hx) / 560, 0, 1) ** 1.2 + 4 * np.sin(hx / 15.0) + 2 * np.sin(hx / 5.0)
    sc.add(band(hx, hy, H + 20), p["hill"], sh=5)
    for i, x in enumerate((560, 628, 696)):
        yak(sc, x, 699 + i * 0.5, 1.6, p, facing=1, loaded=True)
    sc.add([circle(522, 684, 4.4, n=16), rect(518, 688, 526, 702)], p["person"], sh=1.5)
    stupa(sc, 1060, 703, 1.6, p)
    flag_string(sc, 1060, 598, 1250, 668, 14, p, size=10)
    flag_string(sc, 1060, 598, 900, 690, 12, p, size=10)
    # foreground crest of broken blocks with the summit cairn wrapped in flags
    fx = np.linspace(-20, W + 20, 400)
    fy = 752 + 5 * np.sin(fx / 30.0) - np.clip((360 - fx) / 360, 0, 1) * 70 + 3 * np.sin(fx / 7.0)
    sc.add(band(fx, fy, H + 20), p["rock"], sh=5)
    blocks = []
    rnd = random.Random(22)
    for i in range(16):
        bx = rnd.uniform(-10, 1290)
        by = float(np.interp(bx, fx, fy)) + 3
        w0 = rnd.uniform(18, 46)
        h0 = rnd.uniform(10, 24)
        blocks.append([(bx - w0 / 2, by), (bx - w0 * 0.4, by - h0 * 0.8), (bx - w0 * 0.05, by - h0), (bx + w0 * 0.45, by - h0 * 0.6), (bx + w0 / 2, by)])
    sc.add(blocks, p["rock2"], sh=3)
    cairn = []
    yb = 718
    for i, w0 in enumerate((70, 58, 46, 34, 22)):
        hh = 18 - i * 1.5
        cairn.append([(160 - w0 / 2, yb), (160 - w0 / 2 + 4, yb - hh), (160 + w0 / 2 - 3, yb - hh - 2), (160 + w0 / 2, yb)])
        yb -= hh - 2
    sc.add(cairn, p["rock2"], sh=4)
    # trekkers resting at the top (red and blue jackets)
    for tx_, col in ((236, "jacket"), (262, "f1")):
        ty_ = float(np.interp(tx_, fx, fy)) + 2
        sc.add([rect(tx_ - 2.6, ty_ - 12, tx_ - 0.6, ty_), rect(tx_ + 0.6, ty_ - 12, tx_ + 2.6, ty_), circle(tx_, ty_ - 27, 3.6, n=16)],
               p["person"], sh=2)
        sc.add([(tx_ - 5, ty_ - 23), (tx_ + 5, ty_ - 23), (tx_ + 5.5, ty_ - 11), (tx_ - 5.5, ty_ - 11)], p[col], sh=2)
    sc.add(rect(158, yb - 60, 162, yb + 2), p["string"], sh=2)
    flag_string(sc, 160, yb - 58, -20, 640, 14, p, size=12)
    flag_string(sc, 160, yb - 58, 470, 738, 22, p, size=12)
    flag_string(sc, 160, yb - 40, 360, 742, 10, p, size=11)
    gy2 = 795 + 3 * np.sin(fx / 50.0)
    sc.add(band(fx, gy2, H + 20), p["rock2"], sh=4)
    return sc


def main():
    outs = sys.argv[1:4]
    t0 = time.time()
    build(NOON, False).render(outs[0], (W, H), ss=3)
    t1 = time.time()
    build(NIGHT, True).render(outs[1], (W, H), ss=3)
    build(NOON, False).render(outs[2], (2560, 1600), ss=2, crop_top=20)
    print("noon %.1fs total %.1fs" % (t1 - t0, time.time() - t0))


if __name__ == "__main__":
    main()
