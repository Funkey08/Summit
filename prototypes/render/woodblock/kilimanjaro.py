"""Kilimanjaro (Kibo) from Moshi, as a shin-hanga print.

Run: nice uv run --with numpy --with pillow python prototypes/render/woodblock/kilimanjaro.py
"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import woodblock as wb  # noqa: E402

D = wb.load_peak("kilimanjaro")
L1, L2, L3 = (np.array(D["layers"][i]["ridge"], dtype=float) for i in (1, 2, 3))
XS = np.arange(401) * 4.0
SX, SY = 1044.0, 289.0
BELT = 512.0  # stratocumulus belt at ~2,500-3,000 m (y 503-540)

PAL = {
    "noon": dict(sky0="#2f62a8", sky1="#d9e6ee", dome="#6c6f9c", dome2="#8e93b8", ice="#f7f7f2", icesh="#c9d2e4", key="#2a2c48",
                 cloud="#ffffff", cloudsh="#cfd8e6", belt="#3f5a4a", belt2="#2b4636", field="#c7a65a", field2="#a9873f",
                 road="#b2512e", tree="#26392c", tree2="#3d5a3e", trunk="#3a2a24", roof="#9c4a2c"),
    "night": dict(sky0="#0b1232", sky1="#33497e", dome="#232c58", dome2="#2f3b6e", ice="#d9e2f4", icesh="#97a9cf", key="#090c22",
                  cloud="#56689c", cloudsh="#34437a", belt="#121b36", belt2="#0d1428", field="#2a2f50", field2="#1f2442",
                  road="#3a2c46", tree="#0b0f20", tree2="#141a33", trunk="#0a0c1a", roof="#26213c"),
    "dawn": dict(sky0="#33427e", sky1="#f7c9a6", dome="#5f5282", dome2="#8a789e", ice="#ffe3d2", icesh="#c9b2cf", key="#262447",
                 cloud="#fde6d8", cloudsh="#d9adbb", belt="#3a3f4e", belt2="#2a2f40", field="#d2a167", field2="#a87a4f",
                 road="#b8573a", tree="#221f2e", tree2="#3a3346", trunk="#1d1a26", roof="#8e4a3a"),
}


def pts(ridge, x0=0, x1=1600):
    return [(x, float(np.interp(x, XS, ridge))) for x in np.arange(x0, x1 + 0.1, 4.0)]


def acacia(v, x, yb, s, p):
    """Umbrella thorn: thin forked trunk and a flat, layered canopy (one metre scale per distance)."""
    r = np.random.default_rng(int(x))
    # ground shadow so the tree stands on the field
    v.fill(v.ellipse_mask([(x + 4 * s, yb + 1.5 * s, 30 * s, 3.2 * s)]), p["field2"], alpha=0.8)
    v.keyline([[(x, yb), (x - 2 * s, yb - 30 * s), (x - 22 * s, yb - 50 * s)], [(x - 2 * s, yb - 30 * s), (x + 20 * s, yb - 50 * s)]],
              p["trunk"], 3.0 * s, var=0.3, seed=int(x), many=True)
    ells = []
    for k in range(9):
        ells.append((x + r.uniform(-28, 28) * s, yb - 54 * s + r.uniform(-3, 3) * s, r.uniform(16, 24) * s, r.uniform(6, 8) * s))
    v.fill(v.ellipse_mask(ells), p["tree"])
    v.fill(v.ellipse_mask([(a - 2 * s, b - 3 * s, c * 0.85, d * 0.6) for a, b, c, d in ells]), p["tree2"])


def draw(v, mode):
    p = PAL[mode]
    rng = np.random.default_rng(29)
    full = np.ones((v.H, v.W), dtype=np.float32)
    fw = v.W / v.s
    v.bokashi(full, p["sky0"], v.fy0, p["sky1"], 600, gamma=0.85)
    if mode == "night":
        mx, my = v.fx0 + fw * 0.22, 170.0
        v.radial(full, "#5d72aa", mx, my, 22, 180, alpha=0.5)
        sr = np.random.default_rng(5)
        stars = [(sr.uniform(v.fx0, v.fx0 + fw), sr.uniform(v.fy0, 330)) for _ in range(90)]
        stars = [s for s in stars if math.hypot(s[0] - mx, s[1] - my) > 80 and s[1] < np.interp(s[0], XS, L2) - 15]
        v.dots(stars[:55], "#e9ecf8", 0.9, alpha=0.85)
        v.dots(stars[55:], "#e9ecf8", 1.4, alpha=0.95)
        v.fill(v.ellipse_mask([(mx, my, 24, 24)]), "#f6efcf")
    if mode == "dawn":
        v.radial(full, "#ffd6b4", v.fx0 + fw * 0.85, 560, 40, 520, alpha=0.45)
    if mode != "night":
        cy = max(170, v.fy0 + 110)
        cm = v.ellipse_mask(wb.cloud_shape(v.fx0 + fw * 0.2, cy, 300, 40, rng, 6)) * (v.rows_fy[:, None] < cy)
        v.bokashi(cm, p["cloud"], cy - 50, p["cloudsh"], cy, gamma=1.5)
    # --- Kibo: the wide flat dome --------------------------------------------------
    md = v.mask([pts(L2) + [(1600, 700), (0, 700)]], dx=0.5, dy=0.4)
    v.bokashi(md, p["dome2"], 290, p["dome"], 520)
    # shaded east (right) side: a second block with a carved (hard) edge down the east shoulder
    east = [(SX + 30, 280), (1700, 280), (1700, 600), (SX + 150, 600), (SX + 70, 420)]
    v.fill(md * v.mask([east]), p["dome"], alpha=0.55)
    # southern icefields: separate white tongues running diagonally down from the rim (ref-1), ice stops ~5,000 m (y ~355)
    ice = []
    ir = np.random.default_rng(31)
    for x0, L, w in ((948, 26, 7), (992, 44, 12), (1046, 34, 9), (1098, 22, 8)):
        y0 = float(np.interp(x0, XS, L2)) + 1
        dx = -0.25 * L
        ice.append([(x0 - w / 2, y0), (x0 + w / 2, y0), (x0 + w * 0.3 + dx * 0.5, y0 + L * 0.5), (x0 + dx + w * 0.15, y0 + L),
                    (x0 + dx - w * 0.25, y0 + L * 0.85), (x0 - w * 0.45 + dx * 0.4, y0 + L * 0.45)])
    v.bokashi(v.mask(ice) * md, p["ice"], 290, p["icesh"], 360)
    rim = [(x, float(np.interp(x, XS, L2)) + 1.5) for x in np.arange(985, 1130, 4.0)]
    v.keyline(rim, p["ice"], 2.0, seed=2)
    v.keyline(pts(L2), p["key"], 1.7, seed=1)
    # --- the cloud belt on the forest zone: one long band with lumpy tops -----------------
    bm = v.ellipse_mask(wb.cloud_shape(800, BELT + 18, 1900, 40, rng, 22))
    belt_band = v.mask([[(-200, BELT + 6), (1800, BELT + 6), (1800, 560), (-200, 560)]])
    for m in (bm, belt_band):
        v.bokashi(m, p["cloud"], BELT - 30, p["cloudsh"], BELT + 40, gamma=1.3)
    # --- farm belt and forest (layer 3) ---------------------------------------------------
    m3 = v.mask([pts(L3) + [(1600, 900), (0, 900)]])
    v.bokashi(m3, p["belt"], 530, p["belt2"], 640)
    cr = np.random.default_rng(41)
    crowns = wb.scallop(-10, 1610, lambda x: np.interp(x, XS, L3) + 6, cr, 6, 13, 2)
    v.fill(v.ellipse_mask(crowns), p["belt"])
    v.fill(v.ellipse_mask([(x + r * 0.2, y + ry * 0.4, r * 0.85, ry * 0.75) for x, y, r, ry in crowns]), p["belt2"])
    # lighter cultivated bands (banana and coffee gardens) across the farm belt, carved as soft-edged blocks
    fr = np.random.default_rng(47)
    plots = []
    for x in np.arange(v.fx0 - 40, v.fx0 + fw + 40, 150):
        x += fr.uniform(-30, 30)
        y = fr.uniform(590, 655)
        w = fr.uniform(60, 120)
        plots += wb.scallop(x - w, x + w, y, fr, 5, 9, 2)
    v.fill(v.ellipse_mask(plots), p["tree2"] if mode == "night" else ("#5b7a4a" if mode == "noon" else "#5a5260"), alpha=0.9)
    v.fill(v.ellipse_mask([(a + c * 0.2, b + d * 0.45, c * 0.8, d * 0.6) for a, b, c, d in plots]), p["belt"], alpha=0.9)
    # Moshi roofs among the trees (rusted iron), in small clusters, one size at this distance
    hr = np.random.default_rng(43)
    roofs = []
    for cxx in np.arange(v.fx0 + 80, v.fx0 + fw, 180):
        cxx += hr.uniform(-40, 40)
        cyy = hr.uniform(600, 660)
        for _ in range(int(hr.integers(3, 7))):
            x = cxx + hr.uniform(-34, 34)
            y = cyy + hr.uniform(-8, 8)
            w = hr.uniform(14, 20)
            roofs.append([(x - w / 2, y), (x - w / 2 + 3, y - 6), (x + w / 2 - 3, y - 6), (x + w / 2, y)])
            v.fill(v.mask([[(x - w / 2 + 1.5, y), (x + w / 2 - 1.5, y), (x + w / 2 - 1.5, y + 5), (x - w / 2 + 1.5, y + 5)]]),
                   "#e6dcc6" if mode == "noon" else ("#b39a9a" if mode == "dawn" else "#1f2442"))
    v.fill(v.mask(roofs), p["roof"])
    if mode == "night":
        v.dots([(r[0][0] + 6, r[0][1] + 3) for r in roofs[::2]], "#ffc46a", 1.6)
    # --- foreground: dry field, a red laterite road, umbrella thorns ---------------------------
    field = [(v.fx0 - 10, 900), (v.fx0 - 10, 690)] + [(x, 684 + 8 * math.sin(x / 120.0)) for x in np.arange(v.fx0, v.fx0 + fw + 20, 10)] + [(v.fx0 + fw + 20, 900)]
    v.bokashi(v.mask([field]), p["field"], 690, p["field2"], 900)
    v.keyline(field[1:-1], p["key"], 1.2, seed=9)
    # dry-season grass: a few carved furrow strokes, denser toward the viewer
    gr = np.random.default_rng(53)
    furrows = []
    for j in range(22):
        y = 700 + (j / 22) ** 1.4 * 190
        x0 = gr.uniform(v.fx0 - 40, v.fx0 + fw - 80)
        furrows.append([(x0, y), (x0 + gr.uniform(50, 180), y + gr.uniform(-2, 2))])
    v.keyline(furrows, p["field2"], 1.1 + 0.0, var=0.5, seed=54, many=True, alpha=0.7)
    # the road curves in from the bottom and narrows toward the farm belt
    cxr = v.fx0 + fw * 0.5
    left, right = [], []
    for t in np.linspace(0, 1, 30):
        y = 900 - t * (900 - 690)
        xc = cxr + 120 * math.sin(t * 2.6) - 80 * (1 - t)
        hw = 6 + 70 * (1 - t) ** 2
        left.append((xc - hw, y))
        right.append((xc + hw, y))
    v.fill(v.mask([left + right[::-1]]), p["road"])
    acacia(v, v.fx0 + fw * 0.86, 820, 1.7, p)
    acacia(v, v.fx0 + fw * 0.12, 735, 0.8, p)
    acacia(v, v.fx0 + fw * 0.68, 712, 0.55, p)
    v.paper(0.010 if mode != "night" else 0.007)


def main():
    out = wb.NIGHT
    t0 = time.time()
    for mode, name in [("noon", "kilimanjaro-h12.00-app.png"), ("night", "kilimanjaro-h21.00-app.png")]:
        v = wb.app_view()
        draw(v, mode)
        print(v.save(os.path.join(out, name)), round(time.time() - t0, 1))
    v = wb.wall_view(400, 150, 1200, ss=2)
    draw(v, "dawn")
    print(v.save(os.path.join(out, "wallpaper", "kilimanjaro.png")), round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
