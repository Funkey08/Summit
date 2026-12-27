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
# c13 (audit c12: the right shoulder ran out of the frame at the same height): the eastern shoulder now
# descends inside the frame toward the Kibo-Mawenzi saddle and sinks into the cloud belt (ref-1, ref-3)
_s = np.clip((XS - 1230.0) / 330.0, 0.0, 1.0)
L2 = L2 + 150.0 * _s ** 1.6

PAL = {
    "noon": dict(sky0="#2f62a8", sky1="#d9e6ee", dome="#6c6f9c", dome2="#8e93b8", ice="#f7f7f2", icesh="#c9d2e4", key="#44466e",
                 cloud="#ffffff", cloudsh="#cfd8e6", cloudsh2="#a3b2cb", bleaf="#5f8a3e", bleaf2="#2f5a2e", bstem="#6b7a3a", belt="#3f5a4a", belt2="#2b4636", field="#c7a65a", field2="#a9873f",
                 road="#b2512e", tree="#26392c", tree2="#3d5a3e", trunk="#3a2a24", roof="#9c4a2c"),
    "night": dict(sky0="#0b1232", sky1="#33497e", dome="#232c58", dome2="#2f3b6e", ice="#d9e2f4", icesh="#97a9cf", key="#1e2650",
                  cloud="#56689c", cloudsh="#34437a", cloudsh2="#26326a", bleaf="#18223e", bleaf2="#0c1226", bstem="#141c34", belt="#121b36", belt2="#0d1428", field="#353b66", field2="#1f2442",
                  road="#4c5280", tree="#0b0f20", tree2="#141a33", trunk="#0a0c1a", roof="#26213c"),
    "dawn": dict(sky0="#33427e", sky1="#f7c9a6", dome="#5f5282", dome2="#8a789e", ice="#ffe3d2", icesh="#c9b2cf", key="#4a4270",
                 cloud="#fde6d8", cloudsh="#d9adbb", cloudsh2="#b68ca2", bleaf="#4e5a44", bleaf2="#2a2e30", bstem="#4a4638", belt="#3a3f4e", belt2="#2a2f40", field="#d2a167", field2="#a87a4f",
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


def banana(v, x, yb, s, p, seed):
    """East African highland banana (~5 m): a tapered pseudostem and long arching, torn leaves,
    printed from two blocks (shade leaf colour, then the lit leaf a little up-left) plus a carved midrib."""
    r = np.random.default_rng(seed)
    top = yb - 75 * s
    v.fill(v.mask([[(x - 9 * s, yb), (x - 6 * s, top), (x + 6 * s, top), (x + 9 * s, yb)]]), p["bstem"])
    leaves, ribs = [], []
    for k in range(6):
        ang = -math.pi / 2 + (k - 2.5) * 0.36 + r.uniform(-0.12, 0.12)
        L = r.uniform(95, 135) * s
        droop = r.uniform(0.15, 0.45)
        wdt = r.uniform(20, 28) * s
        spine = []
        for q in range(12):
            t = q / 11
            a = ang + droop * t * t * (1 if math.cos(ang) >= 0 else -1) * 1.8
            px = x + math.cos(ang) * L * t + (math.cos(a) - math.cos(ang)) * L * t * 0.5
            py = top + 6 * s + math.sin(ang) * L * t + t * t * L * droop * 0.9
            spine.append((px, py))
        upper, lower = [], []
        for q, (px, py) in enumerate(spine):
            t = q / 11
            ww = wdt * min(1.0, t * 4) * (1 - t ** 3) ** 0.5
            torn = 0.6 if (q % 3 == 1 and r.random() < 0.5 and t > 0.3) else 1.0
            upper.append((px, py - ww * 0.5 * torn))
            lower.append((px, py + ww * 0.5))
        leaves.append(upper + lower[::-1])
        ribs.append(spine)
    v.fill(v.mask(leaves), p["bleaf2"])
    v.fill(v.mask([[(a - 1.5 * s, b - 2 * s) for a, b in lf] for lf in leaves]) * v.mask(leaves), p["bleaf"])
    v.keyline(ribs, p["bleaf2"], 1.2 * s, var=0.3, seed=seed, many=True)


def house(v, x, yb, w, h, wall, roof, key, lit=False):
    """Single-storey house: wall block, low iron roof with a slight overhang, door and window cut in key."""
    v.fill(v.mask([[(x - w / 2, yb), (x + w / 2, yb), (x + w / 2, yb - h), (x - w / 2, yb - h)]]), wall)
    v.fill(v.mask([[(x - w / 2 - h * 0.12, yb - h + 0.6), (x - w / 2 + h * 0.3, yb - h * 1.42), (x + w / 2 - h * 0.3, yb - h * 1.42),
                    (x + w / 2 + h * 0.12, yb - h + 0.6)]]), roof)
    win = "#ffc46a" if lit else key
    v.fill(v.mask([[(x - w * 0.3, yb), (x - w * 0.3, yb - h * 0.62), (x - w * 0.18, yb - h * 0.62), (x - w * 0.18, yb)]]), key)
    v.fill(v.mask([[(x + w * 0.08, yb - h * 0.35), (x + w * 0.3, yb - h * 0.35), (x + w * 0.3, yb - h * 0.62), (x + w * 0.08, yb - h * 0.62)]]), win)


def draw(v, mode):
    p = PAL[mode]
    rng = np.random.default_rng(29)
    full = np.ones((v.H, v.W), dtype=np.float32)
    fw = v.W / v.s
    v.bokashi(full, p["sky0"], v.fy0, p["sky1"], 600, gamma=0.85)
    if mode == "night":
        wb.night_sky(v, "#060924", "#1b2660", "#4a5892", v.fy0, 330, 560)  # c10: designed three-stop night sky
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
    # c13 (audit c12: flat-bottomed cloud loaves pasted in the sky): dropped; the cloud stays in the belt
    # that wraps the mountain's waist, the real Kilimanjaro pattern (ref-1)
    # --- Kibo: the wide flat dome --------------------------------------------------
    md = v.mask([pts(L2) + [(1600, 700), (0, 700)]], dx=0.5, dy=0.4)
    v.bokashi(md, p["dome2"], 290, p["dome"], 520)
    if mode == "night":
        # c10: the moon (left) lights Kibo's west flank a value above the shaded east (light on the moon side)
        v.hbokashi(md, "#46559a", v.fx0 + fw * 0.30, "#232c58", SX + 60, alpha=0.75)
    # shaded east (right) side: a second block whose edge follows the ragged east shoulder (buttress kinks,
    # never a ruled diagonal), fading out at the foot
    er_ = np.random.default_rng(41)
    edge = [(SX + 30, 280)]
    for k in range(1, 15):
        t = k / 14
        bx = SX + 30 + 40 * t + 80 * t ** 2.2
        edge.append((bx + (1 if k % 2 else -1) * er_.uniform(5, 16) * math.sin(t * math.pi) ** 0.5, 280 + 320 * t))
    east = [(1700, 280), (1700, 600)] + edge[::-1]
    v.fill(md * v.mask([east]), p["dome"], alpha=0.55)
    # southern icefields (ref-1): c13 (audit c12: an even comb of diagonal stripes): a broken cap of ice
    # fields of very different widths along the rim, each ending in a stepped ice cliff (not a pointed
    # tongue), with bare rim between them; ice stops ~5,000 m (y ~355).
    ice = []
    ir = np.random.default_rng(31)
    for x0, x1, L in ((896, 910, 10), (918, 968, 24), (976, 990, 14), (1000, 1062, 34), (1070, 1086, 20),
                      (1094, 1140, 28), (1150, 1162, 9)):
        top = [(x, float(np.interp(x, XS, L2)) - 1.5) for x in np.arange(x0, x1 + 0.1, 3.0)]
        # the foot: two or three flat ice-cliff steps of uneven depth, slanting slightly downhill to the left
        n = 2 if x1 - x0 < 30 else 3
        cuts = np.sort(ir.uniform(x0 + 4, x1 - 4, n - 1)) if n > 1 else []
        xs_ = [x0] + list(cuts) + [x1]
        bot = []
        for a, b in zip(xs_[:-1], xs_[1:]):
            d = L * ir.uniform(0.55, 1.0)
            ya = float(np.interp(a, XS, L2)) + d
            yb = float(np.interp(b, XS, L2)) + d * ir.uniform(0.85, 1.05)
            bot += [(a + 1, ya), (b - 1, yb)]
        ice.append(top + bot[::-1])
    mi = v.mask(ice) * md
    v.bokashi(mi, p["ice"], 290, p["icesh"], 360)
    # the shaded east sides of the ice, a second block
    v.fill(mi * v.mask([[(1085, 250), (1300, 250), (1300, 420), (1060, 420)]]), p["icesh"], alpha=0.6)
    rim = [(x, float(np.interp(x, XS, L2)) + 1.5) for x in np.arange(985, 1130, 4.0)]
    v.keyline(rim, p["ice"], 2.0, seed=2)
    v.keyline(pts(L2), p["key"], 1.15, seed=1)
    # --- the cloud belt on the forest zone: one continuous flat band with lumpy, layered tops -------
    # c13 (audit c12: the belt read as straight strips with ruled lines): two billowed tiers wrapping Kibo's
    # lower flank, each top built from mixed lobe sizes on a rolling base, the nearer tier shading its foot;
    # no flat-bottomed banks
    br = np.random.default_rng(337)
    for k, (ytop, amp) in enumerate([(BELT - 4, 16), (BELT + 20, 20)]):
        xs = np.arange(v.fx0 - 60, v.fx0 + fw + 61, 4.0)
        ph = br.uniform(0, 6.28)
        base_y = ytop + (4 + 3 * k) * np.sin(xs / 310.0 + ph) + 3 * np.sin(xs / 113.0 + 2 * ph)
        ys = base_y.copy()
        x = v.fx0 - 60 - br.uniform(0, 60)
        while x < v.fx0 + fw + 60:
            cls = br.choice(3, p=[0.45, 0.4, 0.15])
            w = [br.uniform(30, 60), br.uniform(60, 130), br.uniform(130, 220)][cls]
            hgt = min(amp * 2.0, w * br.uniform(0.12, 0.22))
            u = (xs - x) / w
            ys = np.where((u > 0) & (u < 1), np.minimum(ys, base_y - hgt * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.8), ys)
            x += w * br.uniform(0.45, 0.85)
        top = list(zip(xs, ys))
        mt = v.mask([top + [(xs[-1], 660), (xs[0], 660)]])
        v.bokashi(mt, p["cloud"], ytop - amp, p["cloudsh"], ytop + 30, gamma=1.2)
        v.keyline(top, p["cloudsh2"], 0.9, seed=338 + k, alpha=0.4)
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
    # Chagga homesteads among the banana groves: single-storey, cream/ochre walls, shallow iron roofs,
    # one size at this distance (wall ~ roof width / 2, roof low-pitched; ~3 frame units per metre)
    hr = np.random.default_rng(43)
    roofs = []
    walls = {"noon": ["#e3d6b6", "#d6b98a", "#cfc3a6"], "dawn": ["#c9a69a", "#b89286", "#bfa39e"],
             "night": ["#1f2442", "#242a4a", "#1c2140"]}[mode]
    hi = 0
    clear = {"noon": "#6f7a44", "dawn": "#6a5452", "night": "#182040"}[mode]
    clear2 = {"noon": "#8a8a4c", "dawn": "#7e6058", "night": "#1e2648"}[mode]
    for cxx in np.arange(v.fx0 + 120, v.fx0 + fw, 260):
        cxx += hr.uniform(-60, 60)
        cyy = hr.uniform(615, 655)
        # c13 (audit c12: houses sat on the canopy): each homestead stands in its own cleared garden plot,
        # a flat-floored patch of bare ground cut into the forest, banana crowns closing round its top edge
        cw = hr.uniform(52, 66)
        lobes = [(cxx + hr.uniform(-0.5, 0.5) * cw, cyy - 4 + hr.uniform(-2, 2), cw * hr.uniform(0.45, 0.6), hr.uniform(8, 11))
                 for _ in range(4)]
        v.fill(v.ellipse_mask(lobes), clear)
        v.fill(v.ellipse_mask([(a, b + 3, c * 0.8, d * 0.5) for a, b, c, d in lobes]), clear2, alpha=0.6)
        # banana/forest crowns close round the plot: a ragged back row and a lower front row in forest ink
        v.fill(v.ellipse_mask(wb.scallop(cxx - cw * 1.0, cxx + cw * 1.0, cyy - 13, hr, 5, 8, 2)), p["belt"])
        v.fill(v.ellipse_mask(wb.scallop(cxx - cw * 1.1, cxx + cw * 1.1, cyy + 12, hr, 6, 9, 2)), p["belt"])
        for _ in range(int(hr.integers(2, 5))):
            x = cxx + hr.uniform(-40, 40)
            y = cyy + hr.uniform(-4, 3)
            w = hr.uniform(13, 17)
            hw = 7.0
            v.fill(v.mask([[(x - w / 2, y), (x + w / 2, y), (x + w / 2, y - hw), (x - w / 2, y - hw)]]), walls[hi % 3])
            roofs.append([(x - w / 2 - 1.5, y - hw + 0.5), (x - w / 2 + 2.5, y - hw - 3.2), (x + w / 2 - 2.5, y - hw - 3.2),
                          (x + w / 2 + 1.5, y - hw + 0.5)])
            hi += 1
    v.fill(v.mask(roofs), p["roof"])
    if mode == "night":
        v.dots([(r[0][0] + 5, r[0][1] + 3.5) for r in roofs[::2]], "#ffc46a", 1.5)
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
    # a homestead by the road at mid-field, on the same metre scale as the small acacia beside it
    # (house ~5 m to the ridge vs an 8 m thorn tree of ~30 frame units -> ~18 units high)
    walls_n = "#e3d6b6" if mode == "noon" else ("#caa597" if mode == "dawn" else "#262c4e")
    for hx, hw_ in ((v.fx0 + fw * 0.58, 34), (v.fx0 + fw * 0.62, 26)):
        v.fill(v.ellipse_mask([(hx + 3, 717, hw_ * 0.7, 2.5)]), p["field2"], alpha=0.8)
        house(v, hx, 716, hw_, 12, walls_n, p["roof"], p["key"], lit=(mode == "night"))
    # banana plants framing the left edge, rooted below the frame (the Chagga home-garden cue)
    # dry-grass tufts scattered on the field, larger toward the viewer (one metre scale by distance)
    tr = np.random.default_rng(57)
    tufts = []
    for _ in range(26):
        ty = tr.uniform(705, 895)
        tx = tr.uniform(v.fx0 + 40, v.fx0 + fw - 40)
        sz = 0.4 + 1.4 * ((ty - 700) / 200) ** 1.3
        for b in range(int(tr.integers(4, 8))):
            a = -math.pi / 2 + tr.uniform(-0.7, 0.7)
            L = tr.uniform(8, 16) * sz
            tufts.append([(tx + b * 1.5 * sz, ty), (tx + b * 1.5 * sz + math.cos(a) * L * 0.5 + 1.5 * sz, ty + math.sin(a) * L * 0.5),
                          (tx + b * 1.5 * sz + math.cos(a) * L + 3 * sz, ty + math.sin(a) * L)])
    v.keyline(tufts, p["field2"], 1.1, var=0.4, seed=58, many=True, alpha=0.9)
    banana(v, v.fx0 + 40, 915, 1.55, p, 501)
    banana(v, v.fx0 + 150, 925, 1.2, p, 502)
    banana(v, v.fx0 + fw - 30, 930, 1.3, p, 503)
    v.paper(0.010 if mode != "night" else 0.007)


def main():
    out = os.environ.get("WB_OUT", wb.NIGHT)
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
