"""Half Dome from Glacier Point as a paper-cut diorama. Usage: python half-dome.py <noon> <night> <wallpaper>

Shapes from references/half-dome/notes.md and ref-1/ref-2: the sheer north-west face in profile at the left, a
broad rounded crown, the long convex shoulder to the right, Clouds Rest's pale ridge behind, the forested floor
of Tenaya Canyon far below, and the Glacier Point granite apron with its railing, Jeffrey pines and manzanita.
"""
import math
import random
import sys
import time

import numpy as np

from paper import Scene, W, H, band, circle, cloud, crescent, rect, scallop, wavy
from everest import runs, smooth

NOON = dict(
    sky0="#e4eef0", sky1="#c2dbe8", sky2="#9ec3df", sun="#fae3a0", sun2="#f6d27e", cloud="#fbfaf4", cloud2="#e6eaee",
    far="#c3cede", far_snow="#f2f5f8", rest="#b4bccb", rest_sh="#9fa8ba",
    dome="#b9bcc4", dome_lit="#d4d6db", dome_sh="#9a9ea9", face="#8f939e", streak="#6f737e", ledge_tree="#3f5446",
    canyon="#5c6f5a", forest="#3c5443", forest2="#2f4638", river="#d8e4ea", meadow="#8fa060",
    granite="#c9c6bd", granite2="#b3afa5", granite3="#9e9a90", rail="#6a4a34",
    pine="#3a5a44", pine2="#2f4c3a", bark="#7a4e36", manz="#5f7a46", manz2="#8a3e2c",
    person="#2f3440", jacket="#d0452f", jacket2="#2f63b8", raven="#22242a", deer="#9a6a44", deer2="#efe6d6",
    lamp="#9a9ea9",
    shadow=(22, 30, 58), shadow_alpha=80,
)
NIGHT = dict(NOON,
    sky0="#2f3b69", sky1="#25305a", sky2="#1b2447", sun="#f4e8c2", sun2="#f4e8c2", cloud="#3b4775", cloud2="#34406b",
    far="#2d3963", far_snow="#7d8db2", rest="#2b3560", rest_sh="#252e55",
    dome="#4a5582", dome_lit="#5b679a", dome_sh="#3a4470", face="#2e3760", streak="#252c50", ledge_tree="#141a24",
    canyon="#151a26", forest="#10151e", forest2="#0d1119", river="#5a6a90", meadow="#1a2030",
    granite="#353848", granite2="#2c2f3d", granite3="#242734", rail="#121216",
    pine="#11161e", pine2="#0d1118", bark="#1a1414", manz="#161c18", manz2="#2a1818",
    person="#0f1014", jacket="#5c2530", jacket2="#24386a", raven="#0f1014", deer="#2a2222", deer2="#55535a",
    lamp="#f5c75a",
    shadow=(4, 6, 16), shadow_alpha=120,
)
DAWN = dict(NOON,
    sky0="#f7d6b0", sky1="#e8b8b4", sky2="#a3a2cc", sun="#fff0cf", sun2="#ffd99a", cloud="#ffe6d8", cloud2="#f0cdc4",
    far="#c7b8c8", far_snow="#fbe0cf", rest="#cfb2b0", rest_sh="#b398a0",
    dome="#e2b9a0", dome_lit="#f2cfb4", dome_sh="#bf9a92", face="#a88690", streak="#8a6c7a",
    canyon="#5c5f5a", granite="#dcc4b2", granite2="#c8ae9e", granite3="#b09888", shadow=(40, 22, 48), dawn=True)

MOON = (1150.0, 92.0)
FACE_X = 640.0


def dome_skyline(n=900):
    xs = np.linspace(FACE_X - 2, W + 20, n)
    # crown: the right half of a broad ellipse from the face edge, then the shoulder flattening to the right
    rx_, ry_ = 520.0, 360.0
    u = np.clip((xs - FACE_X) / rx_, 0, 0.96)
    y = 140 + ry_ * (1 - np.sqrt(1 - u ** 2))
    x_end = FACE_X + 0.96 * rx_
    y_end = 140 + ry_ * (1 - math.sqrt(1 - 0.96 ** 2))
    y = np.where(xs > x_end, y_end + (xs - x_end) * 0.35 - 0.0006 * (xs - x_end) ** 2, y)
    y = smooth(y, 81)
    # left corner: the face meets the crown in a tight rounded edge
    edge = np.clip((xs - FACE_X) / 26.0, 0, 1)
    y = y + (1 - np.sqrt(edge)) * 30
    return xs, np.minimum(y, 640.0)


def jeffrey_pine(sc, x, y, h, p, seed=0, tone="pine"):
    rnd = random.Random(seed)
    sc.add([(x - h * 0.03, y), (x - h * 0.018, y - h * 0.9), (x + h * 0.018, y - h * 0.9), (x + h * 0.03, y)], p["bark"], sh=2)
    tufts = []
    for i in range(6):
        yy = y - h * (0.4 + 0.11 * i)
        ww = h * (0.26 - 0.03 * i) * rnd.uniform(0.8, 1.15)
        side = 1 if i % 2 else -1
        cx_ = x + side * ww * 0.35
        tufts.append(scallop(cx_, yy, ww * 0.6, h * 0.055, lobes=6, phase=rnd.random() * 3, depth=0.18))
    tufts.append(scallop(x, y - h * 0.97, h * 0.07, h * 0.06, lobes=5, depth=0.2))
    sc.add(tufts, p[tone], sh=2)


def person(sc, x, y, k, p, col):
    sc.add([rect(x - 2.6 * k, y - 12 * k, x - 0.6 * k, y), rect(x + 0.6 * k, y - 12 * k, x + 2.6 * k, y),
            circle(x, y - 27 * k, 3.6 * k, n=16)], p["person"], sh=2)
    sc.add([(x - 5 * k, y - 23 * k), (x + 5 * k, y - 23 * k), (x + 5.5 * k, y - 11 * k), (x - 5.5 * k, y - 11 * k)], p[col], sh=2)


def raven(sc, x, y, s, p):
    sc.add([(x - 12 * s, y - 3 * s), (x - 4 * s, y - 6 * s), (x, y - 1 * s), (x + 4 * s, y - 6 * s), (x + 12 * s, y - 3 * s),
            (x + 4 * s, y - 2 * s), (x + 1 * s, y + 3 * s), (x - 1 * s, y + 3 * s), (x - 4 * s, y - 2 * s)], p["raven"], sh=1.5)


def deer(sc, x, y, s, p):
    body = circle(x, y - 17 * s, 11 * s, n=28, ry=5.5 * s)
    neck = [(x + 7 * s, y - 20 * s), (x + 12 * s, y - 32 * s), (x + 16 * s, y - 31 * s), (x + 12 * s, y - 17 * s)]
    head = [(x + 11 * s, y - 33 * s), (x + 20 * s, y - 30 * s), (x + 19 * s, y - 28 * s), (x + 12 * s, y - 29 * s)]
    ears = [(x + 12 * s, y - 33 * s), (x + 9 * s, y - 38 * s), (x + 14 * s, y - 34 * s)]
    legs = [rect(x + dx * s - 1 * s, y - 13 * s, x + dx * s + 1 * s, y) for dx in (-8, -5, 6, 9)]
    sc.add([body, neck, head, ears] + legs, p["deer"], sh=2)
    sc.add(circle(x - 10 * s, y - 18 * s, 2.4 * s, n=12), p["deer2"])


def build(p, night):
    sc = Scene(shadow=p["shadow"], shadow_alpha=p["shadow_alpha"])
    sc.add(rect(-10, -60, W + 10, H + 10), p["sky0"])
    xs, ys = wavy(-20, W + 20, 310, 6, 1.1, seed=61)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky1"], sh=4, sha=34)
    xs, ys = wavy(-20, W + 20, 150, 7, 1.5, phase=2.0, seed=63)
    sc.add(band(xs, ys, -60.0)[::-1], p["sky2"], sh=4, sha=34)
    if night:
        sc.add(crescent(MOON[0], MOON[1], 32, off=0.35), p["sun"], sh=3.5)
        rnd = random.Random(35)
        stars = []
        for i in range(60):
            sx, sy = rnd.uniform(20, W - 20), rnd.uniform(15, 300)
            if sx < 600 and sy < 250 and rnd.random() < 0.6:
                continue
            if math.hypot(sx - MOON[0], sy - MOON[1]) < 60 or (sx > FACE_X - 10 and sy > 120 + 0.25 * max(0, sx - 900)):
                continue
            r = rnd.uniform(1.5, 3.0)
            stars.append([(sx, sy - r * 1.8), (sx + r * 0.45, sy - r * 0.45), (sx + r * 1.8, sy), (sx + r * 0.45, sy + r * 0.45),
                          (sx, sy + r * 1.8), (sx - r * 0.45, sy + r * 0.45), (sx - r * 1.8, sy), (sx - r * 0.45, sy - r * 0.45)])
        sc.add(stars, p["sun"], sh=1.5)
    elif p.get("dawn"):
        sc.add(circle(120, 470, 90, n=90), p["sky0"])
        sc.add(circle(120, 470, 46, n=72), p["sun2"], sh=2)
        sc.add(circle(120, 470, 33, n=60), p["sun"])
    else:
        sc.add(circle(1190, 92, 30), p["sun"], sh=3.5)
        sc.add(circle(1190, 92, 20), p["sun2"], sh=1.5)
        sc.add([cloud(330, 228, 150, 34, seed=3), cloud(1010, 250, 130, 28, seed=5)], p["cloud"], sh=2.5)
    # High Sierra far ridge with snow patches, then Clouds Rest's long pale ridge behind the dome
    fx, fy = wavy(-20, W + 20, 430, 14, 3.2, seed=66)
    sc.add(band(fx, fy, 720.0), p["far"], sh=2.5)
    sc.add(band(fx, fy, fy + 7 + 4 * np.sin(fx / 9.0) ** 2), p["far_snow"], sh=1)
    rx = np.linspace(-20, 900, 300)
    ry = 352 + 0.00045 * (rx - 520) ** 2 - 18 * np.exp(-((rx - 520) / 160.0) ** 2) + 3 * np.sin(rx / 21.0)
    sc.add(band(rx, ry, 720.0), p["rest"], sh=3)
    sel = rx > 520
    sc.add(band(rx[sel], ry[sel], ry[sel] + 26 * np.sin(np.linspace(0, math.pi, sel.sum())) ** 0.6), p["rest_sh"])
    # Half Dome: sheer face (darker), rounded crown, long shoulder with stacked exfoliation sheets
    dx, dy = dome_skyline()
    poly = [(FACE_X - 30, 640.0), (FACE_X - 18, 470.0), (FACE_X - 6, 300.0), (FACE_X - 2, float(dy[0]))] + list(zip(dx, dy)) + \
           [(W + 20, 640.0)]
    sc.add(poly, p["dome"], sh=5)
    # the face in profile: a narrow dark band down the left edge, tapering, with long streaks
    face = [(FACE_X - 30, 640.0), (FACE_X - 18, 470.0), (FACE_X - 6, 300.0), (FACE_X - 2, float(dy[0])), (FACE_X + 26, float(dy[0]) + 18),
            (FACE_X + 34, 330.0), (FACE_X + 30, 520.0), (FACE_X + 10, 640.0)]
    sc.add(face, p["face"])
    # (no separate dark streaks: narrow tapering strips read as icicles at app size)
    # exfoliation sheets on the rounded back: two lighter stacked cards following the crown
    for k, (off, col) in enumerate(((22, "dome_lit"), (70, "dome_lit"))):
        sel = dx > FACE_X + 150 + k * 60
        top_ = dy[sel] + off
        env = np.sin(np.linspace(0, math.pi, sel.sum())) ** 0.5
        sc.add(band(dx[sel], top_, top_ + env * (16 - k * 4)), p[col])
    # shade under the crown's right flank
    sel = dx > FACE_X + 380
    sc.add(band(dx[sel], dy[sel] + 6, dy[sel] + 6 + 40 * np.sin(np.linspace(0, math.pi, sel.sum())) ** 0.7), p["dome_sh"])
    # a forested apron at the dome's foot: one dark conifer band with a seeded crown-tip top edge, rising in two
    # tongues up the ledges (no scattered free triangles: they read as floating)
    rnd = random.Random(77)
    fx_ = np.linspace(FACE_X - 30, W + 20, 260)
    base_y = 592 - 20 * np.exp(-((fx_ - (FACE_X + 260)) / 60.0) ** 2) - 26 * np.exp(-((fx_ - (FACE_X + 520)) / 70.0) ** 2)
    tips = []
    xx = FACE_X - 30
    while xx < W + 20:
        w_ = rnd.uniform(7, 11)
        hh = rnd.uniform(10, 18)
        yb = float(np.interp(xx, fx_, base_y))
        tips += [(xx, yb), (xx + w_ / 2, yb - hh), (xx + w_, yb)]
        xx += w_ * rnd.uniform(0.7, 1.0)
    sc.add(tips + [(W + 20, 640.0), (FACE_X - 30, 640.0)], p["ledge_tree"], sh=1.2)
    if night:
        # hikers' headlamps on the cables up the shoulder
        lamps = []
        for i in range(9):
            t = i / 8
            x = FACE_X + 420 - 200 * t
            y = float(np.interp(x, dx, dy)) + 10 + 6 * (1 - t)
            lamps.append(circle(x, y, 1.9, n=8))
        sc.add(lamps, p["lamp"])
    # the gulf: Tenaya Canyon and the valley floor far below, forest crowns and the Merced
    cx = np.linspace(-20, W + 20, 300)
    cy = 600 + 8 * np.sin(cx / 47.0) + 3 * np.sin(cx / 13.0)
    sc.add(band(cx, cy, H + 20), p["canyon"], sh=3)
    rnd = random.Random(81)
    crowns = [scallop(rnd.uniform(-10, 1290), rnd.uniform(612, 668), r, r * 0.7, lobes=5, phase=rnd.random() * 3, depth=0.18)
              for r in [rnd.uniform(7, 12) for _ in range(70)]]
    sc.add(crowns[:35], p["forest"], sh=1.2)
    sc.add(crowns[35:], p["forest2"], sh=1.2)
    mx = np.linspace(520, 1000, 200)
    my = 640 + 10 * np.sin(mx / 60.0)
    sc.add(band(mx, my, my + 3 + 2 * np.sin(mx / 23.0) ** 2), p["river"])
    sc.add([scallop(780, 650, 40, 7, lobes=5, depth=0.12), scallop(930, 642, 30, 6, lobes=5, depth=0.12)], p["meadow"])
    if night:
        # valley lights far below: Curry Village and Yosemite Village, and a car's headlights on the valley road
        sc.add([circle(880 + i * 9, 660 + (i % 2) * 3, 1.8, n=8) for i in range(6)], p["lamp"])
        sc.add([circle(690 + i * 8, 650 + (i % 3) * 2.5, 1.7, n=8) for i in range(7)], p["lamp"])
        sc.add([circle(774, 664, 1.5, n=8), circle(780, 664, 1.5, n=8)], p["lamp"])
    # Glacier Point: pale granite apron with slabs, the railing, pines, manzanita, visitors, ravens, a deer
    gx = np.linspace(-20, W + 20, 400)
    gy = 690 - 40 * np.clip((380 - gx) / 380, 0, 1) ** 1.3 + 4 * np.sin(gx / 37.0) + 2 * np.sin(gx / 11.0)
    sc.add(band(gx, gy, H + 20), p["granite"], sh=5)
    for k, (x0, x1, dy0) in enumerate(((-20, 420, 26), (520, 1000, 34), (900, 1300, 18))):
        sel = (gx > x0) & (gx < x1)
        top_ = gy[sel] + dy0
        env = np.sin(np.linspace(0, math.pi, sel.sum())) ** 0.6
        sc.add(band(gx[sel], top_, top_ + env * 22), p["granite2"], sh=1.5)
    # railing along the edge (posts + two rails), only over the central overlook
    rx_ = np.linspace(420, 980, 60)
    ry_ = np.interp(rx_, gx, gy) + 6
    posts = [rect(x - 1.6, y - 30, x + 1.6, y) for x, y in zip(rx_[::6], ry_[::6])]
    sc.add(posts, p["rail"], sh=1.5)
    sc.add(band(rx_, ry_ - 30, ry_ - 27), p["rail"], sh=1.5)
    sc.add(band(rx_, ry_ - 16, ry_ - 14), p["rail"], sh=1)
    jeffrey_pine(sc, 70, 700, 300, p, seed=1)
    jeffrey_pine(sc, 160, 690, 210, p, seed=2, tone="pine2")
    jeffrey_pine(sc, 1220, 716, 250, p, seed=3)
    manz = [scallop(260 + i * 40, float(np.interp(260 + i * 40, gx, gy)) + 4, 26, 12, lobes=6, phase=i, depth=0.15) for i in range(4)]
    manz += [scallop(1060 + i * 44, float(np.interp(1060 + i * 44, gx, gy)) + 6, 24, 11, lobes=6, phase=i + 2, depth=0.15) for i in range(3)]
    sc.add(manz, p["manz"], sh=2)
    sc.add([rect(250 + i * 40, float(np.interp(250 + i * 40, gx, gy)) + 8, 253 + i * 40, float(np.interp(250 + i * 40, gx, gy)) + 16)
            for i in range(4)], p["manz2"])
    boul = [circle(380, 742, 28, n=30, ry=14), circle(1010, 748, 22, n=26, ry=11), circle(1044, 752, 12, n=20, ry=7)]
    sc.add(boul, p["granite3"], sh=3)
    for x, col, k in ((600, "jacket", 1.8), (628, "jacket2", 1.7), (840, "jacket2", 1.5), (858, "jacket", 1.0)):
        person(sc, x, float(np.interp(x, gx, gy)) + 10, k, p, col)
    if not night:
        for x, y, s in ((470, 470, 1.6), (520, 440, 1.2), (980, 520, 1.4)):
            raven(sc, x, y, s, p)
    deer(sc, 1120, float(np.interp(1120, gx, gy)) + 14, 2.0, p)
    fy2 = 798 + 3 * np.sin(gx / 50.0)
    sc.add(band(gx, fy2, H + 20), p["granite2"], sh=3)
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
