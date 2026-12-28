"""Mount Rainier from Reflection Lakes as a mid-century screen print.

Plates: Y (yellow), R (red by day / violet by night), B (blue), K (key).
Usage: python rainier.py <out.png> <W> <H> <noon|night|dusk>
"""
import math
import random
import sys

import sp

INKS = {
    "noon": dict(paper="#FAF7F0", Y="#F0BD48", R="#DA4A2E", B="#3381C4", K="#1D2236", V="#7458B8"),
    "night": dict(paper="#CFC6B4", Y="#F4C04A", R="#8B6BB8", B="#2C3C7E", K="#121426"),
}


def scene(pr, tod, d, mirror=False):
    """Draw the scene; with mirror=True only the parts that reflect in the lake are drawn."""
    night = tod == "night"
    dusk = tod == "dusk"
    rng = random.Random(8)
    L = [l["ridge"] for l in d["layers"]]
    sx, sy = d["summit"]["x"], d["summit"]["y"]

    def knock(pts, keep=()):
        for k in ("B", "R", "Y", "K"):
            if k not in keep:
                pr.poly(k, pts, 0.0)

    def layer(r, tol):
        pts = sp.stylize(sp.ridge_points(r), tol)
        return pts, [(-10, 900)] + pts + [(1610, 900)]

    # ---- sky --------------------------------------------------------------------------------
    if night:
        pr.rect("B", 0, 0, 1600, 900, 1.0)
        for i in range(160):
            x, y = rng.uniform(0, 1600), rng.uniform(8, 420)
            pr.ellipse("B", x, y, rng.choice([1.1, 1.1, 1.4, 1.9]), val=0.0)
        for (x, y) in [(1080, 90), (560, 260), (1320, 300)]:
            pr.poly("B", [(x, y - 9), (x + 2, y - 2), (x + 9, y), (x + 2, y + 2), (x, y + 9), (x - 2, y + 2), (x - 9, y), (x - 2, y - 2)], 0.0)
        pr.ellipse("B", 1260, 140, 38, val=0.0)
        pr.ellipse("Y", 1260, 140, 38, val=0.45)
        pr.ellipse("B", 1276, 130, 34, val=1.0)
        pr.ellipse("Y", 1276, 130, 34, val=0.0)
    elif dusk:
        for y0, y1, inks in [(0, 160, dict(B=0.72)), (160, 300, dict(B=0.3, R=0.38)), (300, 450, dict(R=0.36, Y=0.5)), (450, 900, dict(Y=0.7, R=0.25))]:
            for k, v in inks.items():
                pr.rect(k, 0, y0, 1600, y1, v)
    else:
        pr.rect("B", 0, 0, 1600, 900, 0.6)
        pr.ellipse("B", 1300, 120, 42, val=0.0)
        pr.ellipse("Y", 1300, 120, 42, val=1.0)

    # ---- far ridges -------------------------------------------------------------------------
    for li, tint in ((0, 0.28), (1, 0.4)):
        p, b = layer(L[li], 2.5)
        knock(b)
        if night:
            pr.poly("B", b, 0.6 + li * 0.2)
            pr.poly("R", b, 0.45)
        elif dusk:
            pr.poly("R", b, 0.3)
            pr.poly("B", b, 0.25)
        else:
            pr.poly("B", b, tint)

    # ---- Rainier: white glacier cone, blue shade on the right, dark rock cleavers --------------
    p2, b2 = layer(L[2], 1.6)
    knock(b2)
    if night:
        pr.poly("R", b2, 0.55)
        pr.poly("B", b2, 0.25)
    elif dusk:
        pr.poly("R", b2, 0.32)
        pr.poly("Y", b2, 0.35)

    def rid(x):
        return sp.ridge_y(L[2], x)
    # shaded east flank (right of the summit dome)
    shade = [(sx + 10, rid(sx + 10) + 1)] + [(x, rid(x) + 1) for x in range(int(sx) + 20, 1400, 20)] + [(1400, 560), (sx + 60, 560)]
    pr.poly("B", shade, 0.3 if not night else 0.5)
    if dusk:
        pr.poly("R", shade, 0.45)
    # rock cleavers between the glaciers: a few soft tapering wedges climbing toward the summit (six dark ones
    # read as slashes on the dome: "over-realistic snow, dark patches, looks scary")
    for (x0, y0, x1, y1, w) in [(560, 470, 670, 330, 20), (900, 470, 878, 340, 18), (1120, 450, 1070, 375, 18)]:
        if y1 < rid(x1) + 12:
            y1 = rid(x1) + 12
        wedge = [(x0 - w, y0), (x0 + w, y0), (x1 + 3, y1), (x1 - 3, y1)]
        pr.poly("K", wedge, 0.3 if not night else 0.45)
        pr.poly("R", wedge, 0.06 if not night else 0.0)
        pr.poly("Y", wedge, 0.04 if not night else 0.0)
        pr.poly("B", wedge, 0.22 if not night else 0.6)

    # ---- the forested ridge across the lake: dark green with fir spires on its crest ----------
    p3, b3 = layer(L[3], 2.0)
    knock(b3)
    if night:
        pr.poly("B", b3, 1.0)
        pr.poly("K", b3, 0.6)
    else:
        pr.poly("B", b3, 0.9)
        pr.poly("Y", b3, 0.75)
        pr.poly("K", b3, 0.22 if not dusk else 0.35)
    frng = random.Random(3)

    def spire(x, base, h, inks):
        w = h * 0.09
        sp_ = [(x, base - h), (x + w * 0.6, base - h * 0.6), (x + w, base - h * 0.25), (x + w * 0.9, base), (x - w * 0.9, base), (x - w, base - h * 0.25), (x - w * 0.6, base - h * 0.6)]
        for k, v in inks.items():
            pr.poly(k, sp_, v)
    fir_inks = {"B": 0.9, "Y": 0.75, "K": 0.45} if not night else {"B": 1.0, "K": 0.65}
    x = -10
    while x < 1620:
        y = sp.ridge_y(L[3], x)
        spire(x, y + 14, frng.uniform(26, 70), fir_inks)
        x += frng.uniform(6, 18)
    # far-shore spires rising straight from the lake's far meadow, darker and taller
    WY = 716.0
    meadow = [(-10, WY - 12), (1610, WY - 14), (1610, WY + 1), (-10, WY + 1)]
    knock(meadow)
    pr.poly("Y", meadow, 0.85 if not night else 0.0)
    pr.poly("B", meadow, 0.45 if not night else 1.0)
    if night:
        pr.poly("K", meadow, 0.4)
    x = -10
    near_inks = {"B": 1.0, "Y": 0.7, "K": 0.6} if not night else {"B": 1.0, "K": 0.8}
    while x < 1620:
        if not (640 < x < 1000) or frng.random() < 0.25:  # keep a gap so the mountain shows
            spire(x, WY - 10, frng.uniform(60, 150), near_inks)
        x += frng.uniform(10, 26)
    # white snags among the trees
    for x in (240, 1180, 1290):
        pr.line("K", [(x, WY - 10), (x + 2, WY - 120)], 2.4, 0.0)
        for k in ("B", "Y"):
            pr.line(k, [(x, WY - 10), (x + 2, WY - 120)], 2.4, 0.0)

    # black-tailed deer on the far meadow
    for (dx, s) in [(860, 1.0), (900, 0.85)]:
        b = WY - 2
        pr.ellipse("K", dx, b - 10 * s, 9 * s, 4 * s, 0.85)
        pr.ellipse("K", dx + 9 * s, b - 15 * s, 2.6 * s, 3.6 * s, 0.85)
        for lx in (-6, -3, 4, 7):
            pr.line("K", [(dx + lx * s, b - 8 * s), (dx + lx * s, b)], 1.0, 0.85)
        pr.line("K", [(dx + 9 * s, b - 18 * s), (dx + 11 * s, b - 24 * s)], 0.8, 0.85)


def main(peak="rainier", scene_fn=None, bank_fn=None, WY=716.0, BY=842.0, tint_day=(0.62, 0.74, 0.86), squash=0.42):
    out, W, H, tod = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    import numpy as np
    from PIL import Image
    scene_fn = scene_fn or scene
    bank_fn = bank_fn or bank
    d = sp.load(peak)
    ink = dict(INKS["night" if tod == "night" else "noon"])
    paper = ink.pop("paper")
    ink["W"] = "#FFFFFF"  # a water-mask plate: white ink changes nothing, its coverage marks the lake
    pr = sp.Print(W, H, ink, paper, ss=3 if W <= 1600 else 2, focus_x=d["summit"]["x"])
    scene_fn(pr, tod, d)
    pr.rect("W", -10, WY, 1610, BY + 30, 1.0)
    # everything drawn from here on (the near bank) also clears the water mask
    poly0, ell0, line0 = pr.poly, pr.ellipse, pr.line

    def poly(ink_, pts, val=1.0):
        poly0(ink_, pts, val)
        poly0("W", pts, 0.0)

    def ellipse(ink_, cx, cy, rx, ry=None, val=1.0):
        ell0(ink_, cx, cy, rx, ry, val)
        ell0("W", cx, cy, rx, ry, 0.0)

    def line(ink_, pts, w, val=1.0):
        line0(ink_, pts, w, val)
        line0("W", pts, w, 0.0)
    pr.poly, pr.ellipse, pr.line = poly, ellipse, line
    bank_fn(pr, tod)
    mask = np.asarray(pr.plates["W"].resize((W, H), Image.LANCZOS), dtype=np.float32)[..., None] / 255.0
    img = pr.render()
    a = np.asarray(img).astype(np.float32)
    s = pr.s
    wy = int(round(WY * s))
    rows = H - wy
    src = (wy - 1 - (np.arange(rows) / squash)).astype(int)
    src = np.clip(src, 0, wy - 1)
    refl = a[src, :, :].copy()
    tint = np.array(tint_day, dtype=np.float32) if tod != "night" else np.array([0.55, 0.6, 0.85], dtype=np.float32)
    refl = refl * tint
    rr = random.Random(2)
    th = max(1, int(round(s * 1.4)))
    for i in range(14):
        y = rr.randint(4, int((BY - WY) * s) - 3)
        x0 = rr.randint(0, W - 200)
        L_ = rr.randint(60, 360) * W // 1280
        refl[y:y + th, x0:x0 + L_, :] = refl[y:y + th, x0:x0 + L_, :] * 0.6 + 255 * 0.4 * tint
    full = a.copy()
    full[wy:, :, :] = refl
    final = a * (1 - mask) + full * mask
    sp.save(Image.fromarray(np.clip(final + 0.5, 0, 255).astype(np.uint8), "RGB"), out)


def bank_shapes():
    """Near-bank polygon in frame coords."""
    return [[(-10, 842), (300, 836), (700, 846), (1100, 838), (1610, 844), (1610, 900), (-10, 900)]]


def bank(pr, tod):
    """The near bank: sedge and heather, lupine and paintbrush at the sides, firs, a photographer, a marmot."""
    night = tod == "night"
    rng = random.Random(12)
    for poly in bank_shapes():
        for k in ("B", "R", "Y", "K"):
            pr.poly(k, poly, 0.0)
        if night:
            pr.poly("B", poly, 1.0)
            pr.poly("K", poly, 0.45)
        else:
            pr.poly("Y", poly, 0.8)
            pr.poly("B", poly, 0.5)
            pr.poly("K", poly, 0.1)
    # flower clumps (lupine = blue over red; paintbrush = red) on the bank at the sides
    for (cx, n) in [(90, 22), (230, 12), (1250, 14), (1380, 22)]:
        for j in range(n):
            x = cx + rng.uniform(-70, 70)
            y = 850 + rng.uniform(-6, 22)
            h = rng.uniform(26, 48)
            pr.line("K", [(x, y), (x, y - h)], 1.6, 0.6)
            spike = [(x - 5, y - h * 0.5), (x + 5, y - h * 0.5), (x, y - h - 8)]
            for k in ("B", "R", "Y", "K"):
                pr.poly(k, spike, 0.0)
            if night:
                pr.poly("R", spike, 0.7)
            elif rng.random() < 0.65:  # lupine: a fifth spot ink (lupine violet); blue over vermilion printed grey
                pr.poly("V", spike, 1.0)
                pr.poly("B", spike, 0.12)
            else:
                pr.poly("R", spike, 1.0)
                pr.poly("Y", spike, 0.3)
    # subalpine firs: narrow dark spires framing left and right
    for (x, h) in [(30, 330), (1370, 300), (1330, 190)]:
        w = h * 0.09
        base = 870
        sp_ = [(x, base - h)]
        for i in range(8):
            t = (i + 1) / 8
            sp_.append((x + w * t * (1.25 if i % 2 else 0.8), base - h + h * t))
        for i in range(7, -1, -1):
            t = (i + 1) / 8
            sp_.append((x - w * t * (0.8 if i % 2 else 1.25), base - h + h * t))
        for k in ("B", "R", "Y", "K"):
            pr.poly(k, sp_, 0.0)
        pr.poly("B", sp_, 1.0)
        pr.poly("Y", sp_, 0.65 if not night else 0.0)
        pr.poly("K", sp_, 0.6 if not night else 0.8)
    # a photographer with a tripod on the bank (the Reflection Lakes ritual)
    px, pb, s = 470, 852, 1.6
    coat = [(px - 7 * s, pb - 34 * s), (px + 7 * s, pb - 34 * s), (px + 8 * s, pb - 12 * s), (px - 8 * s, pb - 12 * s)]
    for k in ("B", "R", "Y", "K"):
        pr.poly(k, coat, 0.0)
    pr.ellipse("K", px, pb - 40 * s, 4.5 * s, 5 * s, 1.0)
    pr.poly("R" if not night else "K", coat, 1.0)
    pr.poly("Y", coat, 0.35 if not night else 0.0)
    pr.poly("K", [(px - 5 * s, pb - 12 * s), (px - 2 * s, pb - 12 * s), (px - 2 * s, pb), (px - 5 * s, pb)], 1.0)
    pr.poly("K", [(px + 2 * s, pb - 12 * s), (px + 5 * s, pb - 12 * s), (px + 5 * s, pb), (px + 2 * s, pb)], 1.0)
    pr.line("K", [(px + 20 * s, pb - 30 * s), (px + 12 * s, pb)], 1.2)
    pr.line("K", [(px + 20 * s, pb - 30 * s), (px + 28 * s, pb)], 1.2)
    pr.poly("K", [(px + 14 * s, pb - 36 * s), (px + 26 * s, pb - 36 * s), (px + 26 * s, pb - 30 * s), (px + 14 * s, pb - 30 * s)], 1.0)
    pr.ellipse("K", px + 8, pb + 1, 20 * s, 2.4, 0.3)
    if night:
        pr.ellipse("Y", px + 4 * s, pb - 42 * s, 2.6, 2.6, 1.0)
    # a hoary marmot on a rock at the right
    mx, mb = 1150, 854
    rock = [(mx - 40, mb + 4), (mx - 28, mb - 16), (mx + 14, mb - 20), (mx + 40, mb + 4)]
    for k in ("B", "R", "Y", "K"):
        pr.poly(k, rock, 0.0)
    pr.poly("B", rock, 0.45 if not night else 0.9)
    pr.poly("K", rock, 0.2)
    pr.ellipse("K", mx, mb - 26, 9, 8, 0.75)
    pr.ellipse("K", mx + 4, mb - 37, 5, 5, 0.75)


if __name__ == "__main__":
    main()
