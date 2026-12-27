"""Mount Whitney from Movie Road, Alabama Hills, as a shin-hanga print (after Yoshida's Sierra prints).

Run: nice uv run -q --with numpy --with pillow python prototypes/render/woodblock/mount_whitney.py
Writes mount-whitney-h12.00-app.png (noon), mount-whitney-h21.00-app.png (moonlit night) and
wallpaper/mount-whitney.png (first light: the crest turns cream-gold, ref-2) into the night folder (WB_OUT overrides).

From references/mount-whitney/notes.md and ref-1..ref-5: the Sierra's east escarpment is a wall, not a single peak:
Lone Pine Peak's pyramid stands nearer on the left (its ridge the highest line in the frame), then a row of granite
needles (Muir, Keeler Needle), Whitney's flat-topped block with a sheer east face, and Russell's sharp double top
on the right. Pale grey granite carved into vertical buttresses and couloirs, snow lying IN the couloirs (no caps);
below it the sagebrush fan with a thin dark-green cottonwood ribbon (Lone Pine Creek), then the rounded tan and
orange tors of the Alabama Hills and Movie Road. The data ridge is a row of soft humps (notes.md fault 1), so the
crest is hand-traced as (x, y) frame vertices at the computed angles (Whitney x 750, Russell 1120, Thor 350).
"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import woodblock as wb  # noqa: E402

SX, SY = 762.0, 252.0  # Whitney's summit block (flat top 738-786)
FOOT = 560.0  # the escarpment's foot on the fan

# the main crest behind Lone Pine Peak (hand-traced; needles added below)
# c16 (audit c15: the needles were identical evenly spaced sawteeth, Whitney a small box): the needles are
# hand-traced into the crest itself, towers of uneven width, height and spacing with deep notches (ref-3), and
# Whitney is a broad flat-topped block standing clearly above them
CREST_V = [(160, 300), (230, 296), (290, 306), (350, 312), (410, 318), (452, 302), (500, 292), (548, 288),
           (556, 278), (561, 273), (567, 282), (576, 286), (582, 268), (586, 260), (591, 264), (597, 283),
           (607, 287), (614, 274), (620, 272), (625, 284), (636, 289), (641, 270), (647, 257), (653, 255),
           (657, 263), (663, 281), (672, 283), (678, 266), (683, 263), (689, 276), (694, 270), (700, 259),
           (705, 262), (711, 277), (718, 273), (723, 262), (728, 255), (732, 259),
           (736, 244), (741, 236), (797, 238), (801, 245), (806, 262), (816, 278),
           (860, 290), (902, 300), (950, 290), (1010, 274), (1070, 262), (1108, 250), (1121, 261), (1134, 252),
           (1150, 262), (1176, 276), (1236, 292), (1300, 300), (1380, 296), (1450, 308), (1520, 316), (1620, 322)]
# Lone Pine Peak: nearer, a pyramid whose top is the highest point of the frame (11.6 deg vs Whitney's 10.1),
# its north-east ridge falling to the fan in the left third (ref-2, ref-3)
# c16 (audit c15: it read as a smooth outlined dome): a sharp pyramid, straight-ish west ridge, the north-east
# ridge stepping down in ribs and notches (ref-2, ref-3); its foot is hidden by the nearer foothills
LPP_TOP = (180.0, 190.0)
LPP_V = [(-40, 312), (0, 290), (36, 268), (70, 250), (100, 232), (128, 218), (150, 206), (166, 196), (180, 190),
         (190, 197), (204, 203), (214, 220), (232, 228), (246, 250), (264, 258), (280, 286), (300, 296),
         (318, 326), (342, 340), (362, 372), (388, 392), (414, 432), (444, 452), (480, 500), (520, 560)]
# needles between the Whitney Portal notch and Whitney (Mount Muir to Keeler Needle): sharp spires of uneven
# width, height and spacing, each with one steeper side (ref-2, ref-3)
NEEDLES = []  # c16: traced into CREST_V instead


def crest_y(x):
    xs, ys = zip(*CREST_V)
    y = float(np.interp(x, xs, ys))
    for nx, wl, wr, h in NEEDLES:
        d = (nx - x) / wl if x < nx else (x - nx) / wr
        if d < 1:
            y = min(y, float(np.interp(nx, xs, ys)) - h * (1 - d) ** 1.15)
    return y


def lpp_y(x):
    xs, ys = zip(*LPP_V)
    return float(np.interp(x, xs, ys, left=ys[0], right=2000))


XC = np.arange(-40, 1641, 1.0)
CREST = np.array([crest_y(x) for x in XC])

PAL = {
    "noon": dict(sky0="#2f62b0", sky1="#cfe0ee", far="#aab7c8", rock="#bec1ca", rock2="#9a9eae", rocksh="#7a8096",
                 rib="#9ca2b2", snow="#fbfbf8", snowsh="#c4cede", lpp="#c6c4c2", lpp2="#a6a4a6", lppsh="#7e8292",
                 fan="#b8ab88", fan2="#a49a78", sage="#a2a886", creek="#4a5e3c", tor="#d2ac80", tor2="#b48c62",
                 torsh="#7e5a44", varnish="#5e4234", sand="#e2c89c", sand2="#cfae7c", road="#ecdcb8",
                 brush="#87906e", brush2="#646c52", key="#4c4a5c", cloud="#ffffff", cloudsh="#dbe4ee",
                 cloudsh2="#b4c0d2"),
    # c16 (audit c15: the night was the noon tinted blue): the moon stands behind the range (west), so the east
    # face is a deep blue-grey silhouette with faint snow, lit only on its skyline rim
    "night": dict(sky0="#060924", sky1="#3c4c86", far="#2c3866", rock="#2a3462", rock2="#222b54", rocksh="#151c3e",
                  rib="#1e2650", snow="#43507e", snowsh="#2e3866", lpp="#232c58", lpp2="#1c244c", lppsh="#121836",
                  fan="#2c3454", fan2="#222a48", sage="#1c2440", creek="#121a30", tor="#4c4e74", tor2="#3a3c62",
                  torsh="#1e2242", varnish="#161a34", sand="#46507a", sand2="#30385c", road="#6a76a0",
                  brush="#222a48", brush2="#171d36", key="#1a2048", cloud="#9aa8cc", cloudsh="#6a78a6",
                  cloudsh2="#4a5686"),
    "dawn": dict(sky0="#2e4a92", sky1="#f4cfae", far="#b0a0b8", rock="#f4d2a6", rock2="#e0aa86", rocksh="#9a7a92",
                 rib="#c89a8e", snow="#fff0de", snowsh="#d8b8c0", lpp="#f0c094", lpp2="#d29a7c", lppsh="#8a6a82",
                 fan="#b48c76", fan2="#98786a", sage="#8a7c66", creek="#3a4440", tor="#c8865a", tor2="#a46a4a",
                 torsh="#5e4048", varnish="#4a3238", sand="#b48a72", sand2="#8e6c62", road="#d6b294",
                 brush="#5e6250", brush2="#454a42", key="#4a3a58", cloud="#ffe4d2", cloudsh="#eab8b8",
                 cloudsh2="#bf90a8"),
}


def poly_under(top_pts, bottom=FOOT + 20):
    return top_pts + [(top_pts[-1][0], bottom), (top_pts[0][0], bottom)]


def buttresses(v, xa, xb, top_f, foot_f, col, seed, alpha, light_left=True, nmin=14, nmax=44, gap=(16, 60), vary=False):
    """Vertical granite ribs: each a shaded plane from the crest down to the fan, narrow at the top and widening
    to a blunt foot (shade on the side away from the sun), uneven widths and gaps.
    vary (c13, audit: the wall read as a curtain of equal vertical planes): each plane ends at its own depth
    (some mid-wall, some at the fan), leans its own way, and a few pair up as a buttress + its gully."""
    r = np.random.default_rng(seed)
    polys = []
    x = xa + r.uniform(0, 20)
    while x < xb:
        w = r.uniform(nmin, nmax)
        t0 = top_f(x) + r.uniform(4, 16)
        f = foot_f(x)
        if vary:
            f = t0 + (f - t0) * r.choice([0.38, 0.55, 0.7, 1.0, 1.0]) * r.uniform(0.9, 1.05)
            lean = r.uniform(-0.05, 0.32) * (f - t0)
            wt = w * r.uniform(0.15, 0.6)
        else:
            lean = r.uniform(-0.06, 0.1) * (f - t0)
            wt = w * r.uniform(0.25, 0.45)
        polys.append([(x, t0), (x + wt, t0 + 4), (x + w + lean, f), (x + lean * 0.6 - w * 0.15, f)])
        x += w + r.uniform(*gap)
    v.fill(v.mask(polys), col, alpha=alpha)


def couloirs(v, xa, xb, top_f, snow, snowsh, seed, alpha=0.95, depth=(60, 170)):
    """Snow lying in couloirs: narrow at the top, widening down to a blunt foot (golden-age c8 lesson: no pointed
    tongues, no drips), with rock between; a shaded slip down one side."""
    r = np.random.default_rng(seed)
    polys, sh = [], []
    x = xa + r.uniform(4, 20)
    while x < xb:
        t0 = top_f(x) + r.uniform(6, 22)
        L = r.uniform(*depth)
        w0, w1 = r.uniform(2.5, 5), r.uniform(10, 22)
        lean = r.uniform(-0.12, 0.05) * L
        mid = (x + lean * 0.5, t0 + L * 0.55)
        poly = [(x - w0, t0), (x + w0, t0), (mid[0] + w1 * 0.55, mid[1]), (x + lean + w1 * 0.5, t0 + L),
                (x + lean - w1 * 0.5, t0 + L + r.uniform(-4, 4)), (mid[0] - w1 * 0.45, mid[1])]
        polys.append(poly)
        sh.append([(x + w0 * 0.2, t0 + 4), (x + w0, t0), (mid[0] + w1 * 0.55, mid[1]), (x + lean + w1 * 0.5, t0 + L),
                   (x + lean + w1 * 0.15, t0 + L)])
        if r.random() < 0.4:  # a snow ledge band crossing from the couloir (short, joined to it)
            yy = t0 + L * r.uniform(0.3, 0.6)
            ll = r.uniform(14, 34)
            polys.append([(x, yy), (x + ll, yy + ll * 0.18), (x + ll - 3, yy + ll * 0.18 + 3), (x, yy + 4)])
        x += r.uniform(26, 70)
    v.fill(v.mask(polys), snow, alpha=alpha)
    v.fill(v.mask(sh) * v.mask(polys), snowsh, alpha=0.55)


def snow_mantle(v, xa, xb, top_f, seed, d0=(18, 40), tongue=(40, 130)):
    """Snow on the upper face (ref-2: winter/spring): a mantle under the crest whose lower edge runs down the
    couloirs as blunt trapezoid tongues (>= 30 units of rock between them; no drips, no icicles), returned as
    one polygon; rock ribs are printed over it afterwards."""
    r = np.random.default_rng(seed)
    xs = np.arange(xa, xb + 0.1, 2.0)
    dep = np.array([d0[0] + (d0[1] - d0[0]) * (0.5 + 0.5 * math.sin(x / 47.0 + seed)) for x in xs])
    x = xa + r.uniform(10, 30)
    while x < xb:
        L = r.uniform(*tongue)
        hw0 = r.uniform(9, 18)
        hw1 = hw0 + r.uniform(4, 10)  # a broad blunt couloir foot, shoulders sloping into the mantle
        sel = np.abs(xs - x) < hw1 + 6
        for i in np.where(sel)[0]:
            dx = abs(xs[i] - x)
            # trapezoid: full depth across the foot's half-width, sloping shoulders above
            dd = L if dx < hw0 else L * max(0.0, 1 - (dx - hw0) / (hw1 + 6 - hw0)) ** 0.6
            dep[i] = max(dep[i], dd)
        x += r.uniform(55, 120)
    upper = [(x_, top_f(x_) - 3) for x_ in xs]
    lower = [(x_, top_f(x_) + d) for x_, d in zip(xs, dep)]
    return upper + lower[::-1]


def ribs_over(v, xa, xb, top_f, col, seed, alpha, lmin=30, lmax=110):
    """Dark granite ribs and buttress crests standing out of the snow: narrow at the crest, widening down,
    slanting slightly, uneven spacing; a lighter lit edge on the sun side (left)."""
    r = np.random.default_rng(seed)
    polys = []
    x = xa + r.uniform(0, 14)
    while x < xb:
        t0 = top_f(x) + r.uniform(0, 8)
        L = r.uniform(lmin, lmax)
        w0, w1 = r.uniform(2, 4), r.uniform(7, 15)
        lean = r.uniform(-0.15, 0.12) * L
        polys.append([(x - w0, t0), (x + w0, t0), (x + lean + w1, t0 + L), (x + lean - w1 * 0.4, t0 + L + 6)])
        x += r.uniform(14, 40)
    v.fill(v.mask(polys), col, alpha=alpha)


def tor(v, cx, base, w, h, seed, p, light_left=True):
    """An Alabama Hills formation: a heap of rounded granite boulders (pillows wider than tall, of very different
    sizes, the big ones low), each resting on the ones below inside a dome-shaped envelope; dark desert varnish
    behind shows in the cracks, lit top-left, shaded low right (ref-2, ref-4)."""
    r = np.random.default_rng(seed)
    ells = []
    for k in range(int(3 + w / 28)):
        t = r.uniform(-0.46, 0.46)
        env = max(0.0, 1 - (2 * abs(t)) ** 1.8)
        # c17 (goals: the heaps read as stacked buns): fewer, larger, flatter slabs, most of them low on the base
        rx = w * r.uniform(0.11, 0.22) * (0.6 + 0.6 * env)
        ry = rx * r.uniform(0.5, 0.7)
        # height up the heap: random within the envelope at this x, resting (centre >= ry above base)
        hy = r.uniform(0, 1) ** 2.2 * max(0.0, h * env - ry * 1.6)
        sc = 1 - 0.45 * hy / max(h, 1)  # boulders higher up the heap are smaller (no mushroom caps)
        rx, ry = rx * sc, ry * sc
        ells.append((cx + t * w, base - ry - hy, rx, ry))
    ells.sort(key=lambda e: -e[1])  # paint low boulders first
    # c13: every boulder an angular weathered block; the varnish behind follows the blocks (no round halo)
    bps = [_block(x, y, rx, ry, r) for x, y, rx, ry in ells]
    back = [[(x + (px_ - x) * 1.07, y + 1.5 + (py_ - y) * 1.07) for px_, py_ in bp] for (x, y, rx, ry), bp in zip(ells, bps)]
    v.fill(v.mask(back), p["varnish"], alpha=0.9)
    for (x, y, rx, ry), bp in zip(ells, bps):
        # two flat blocks per boulder: the shade tone, then the lit body shifted up-left (a shade crescent
        # remains on the lower right only). c13 (audit c12: the heaps read as cartoon buns)
        m = v.mask([bp])
        v.fill(m, p["torsh"])
        lt = v.mask([[(x + (px_ - x) * 0.98 - rx * 0.14, y + (py_ - y) * 0.98 - ry * 0.16) for px_, py_ in bp]])
        v.bokashi(lt * m, p["tor"], y - ry, p["tor2"], y + ry, gamma=0.9)
    return None


def _block(x, y, rx, ry, r):
    """A weathered granite block: 5-7 corners round an ellipse, radii jittered, top and foot flattened (c17: fewer
    corners so the blocks read angular, not bun-like)."""
    n = int(r.integers(5, 8))
    a0 = r.uniform(0, 2 * math.pi)
    pts_ = []
    for k in range(n):
        a = a0 + 2 * math.pi * k / n + r.uniform(-0.25, 0.25)
        rr_ = r.uniform(0.84, 1.1)
        px_, py_ = x + rx * rr_ * math.cos(a), y + ry * rr_ * math.sin(a)
        pts_.append((px_, min(max(py_, y - ry * 0.7), y + ry * 0.85)))
    return pts_


def _old_tor2(v, cx, base, w, h, seed, p, light_left=True):
    """An Alabama Hills formation: a pile of rounded granite blocks (pillows) in 2-4 tiers on a common base,
    warm tan with orange: a dark varnish mass behind shows as cracks between the blocks, each block lit on its
    top-left and shaded on its right (ref-2, ref-4)."""
    r = np.random.default_rng(seed)
    blocks = []
    tiers = max(2, min(4, int(h / 26) + 1))
    y = base
    tw = w
    for k in range(tiers):
        th = h / tiers * r.uniform(0.85, 1.15)
        x = cx - tw / 2 + r.uniform(-0.06, 0.06) * w
        while x < cx + tw / 2 - 6:
            bw = min(r.uniform(0.18, 0.4) * w, cx + tw / 2 - x)
            if bw < 8:
                break
            bh = th * r.uniform(0.8, 1.05)
            rad = min(bw, bh) * r.uniform(0.35, 0.5)
            blocks.append((x + 1.2, y - bh, x + bw - 1.2, y, rad))
            x += bw
        y -= th * 0.92
        tw *= r.uniform(0.55, 0.75)

    def rrect(x0, y0, x1, y1, rad):
        pts = []
        for (ccx, ccy, a0) in ((x1 - rad, y0 + rad, -90), (x1 - rad, y1 - rad, 0), (x0 + rad, y1 - rad, 90),
                               (x0 + rad, y0 + rad, 180)):
            for a in np.linspace(a0, a0 + 90, 7):
                pts.append((ccx + rad * math.cos(math.radians(a)), ccy + rad * math.sin(math.radians(a))))
        return pts

    polys = [rrect(*b) for b in blocks]
    back = [rrect(b[0] - 1.5, b[1] + 1.5, b[2] + 1.5, b[3], b[4]) for b in blocks]
    v.fill(v.mask(back), p["varnish"], alpha=0.85)
    m = v.mask(polys)
    v.bokashi(m, p["tor"], base - h, p["tor2"], base, gamma=0.9)
    shade = [[((b[0] + b[2]) / 2 + (b[2] - b[0]) * 0.12, b[1] + 1), (b[2] + 2, b[1]), (b[2] + 2, b[3]),
              ((b[0] + b[2]) / 2, b[3])] for b in blocks]
    v.fill(v.mask(shade) * m, p["torsh"], alpha=0.55)
    lit = [[(b[0] + 2, b[1] + (b[3] - b[1]) * 0.45), (b[0] + (b[2] - b[0]) * 0.2, b[1] + 1.5),
            (b[0] + (b[2] - b[0]) * 0.6, b[1] + 1.5), (b[0] + (b[2] - b[0]) * 0.3, b[1] + (b[3] - b[1]) * 0.3)]
           for b in blocks]
    v.fill(v.mask(lit) * m, p["sand"], alpha=0.45)
    return m


def _old_tor(v, cx, base, w, h, seed, p, light_left=True):
    """An Alabama Hills formation: a pile of rounded, cracked granite blocks (pillows and fins) on a common base,
    warm tan with orange, a shaded right side and dark varnish in the cracks."""
    r = np.random.default_rng(seed)
    ells, shade, cracks = [], [], []
    n = int(5 + w / 14)
    for k in range(n):
        t = r.uniform(-0.5, 0.5)
        env = 1 - (2 * abs(t)) ** 1.6
        bx = cx + t * w
        # pillows: rounded blocks wider than tall, stacked (ref-2, ref-4), not fingers
        bw = r.uniform(0.14, 0.26) * w
        bh = min(bw * r.uniform(0.6, 0.9), h * env * 0.6 + 4)
        by = base - h * env * r.uniform(0.4, 0.85)
        ells.append((bx, by, bw * 0.6, bh * 0.6))
        ells.append((bx, (by + base) / 2, bw * 0.62, (base - by) / 2 + 2))
    # the mass: union of blocks, flat base on the ground
    m = v.ellipse_mask(ells)
    v.bokashi(m, p["tor"], base - h, p["tor2"], base, gamma=0.9)
    # shaded right-hand side of each block (light from the left)
    for bx, by, rx, ry in ells:
        shade.append((bx + rx * 0.45, by + ry * 0.15, rx * 0.6, ry * 0.9))
    v.fill(v.ellipse_mask(shade) * m, p["torsh"], alpha=0.5)
    # cracks: a few vertical and slanting dark varnish joints
    for k in range(int(2 + w / 40)):
        x0 = cx + r.uniform(-0.4, 0.4) * w
        y0 = base - h * r.uniform(0.3, 0.8)
        cracks.append([(x0, y0), (x0 + r.uniform(-6, 6), y0 + r.uniform(12, 30))])
    v.keyline(cracks, p["varnish"], 1.0, var=0.4, seed=seed, many=True, alpha=0.55)
    return m


def draw(v, mode):
    p = PAL[mode]
    fw = v.W / v.s
    full = np.ones((v.H, v.W), dtype=np.float32)
    # --- sky ---------------------------------------------------------------------------------------
    if mode == "night":
        wb.night_sky(v, "#060924", "#1b2660", "#4c5a92", v.fy0, 300, 560)
        mx, my = v.fx0 + fw * 0.80, max(150.0, v.fy0 + 110)
        v.radial(full, "#6a80b6", mx, my, 22, 170, alpha=0.5)
        sr = np.random.default_rng(5)
        stars = [(sr.uniform(v.fx0, v.fx0 + fw), sr.uniform(v.fy0, 300)) for _ in range(160)]
        stars = [s for s in stars if math.hypot(s[0] - mx, s[1] - my) > 90 and s[1] < min(crest_y(s[0]), lpp_y(s[0])) - 18]
        v.dots(stars[:90], "#e9ecf8", 0.8, alpha=0.8)
        v.dots(stars[90:], "#f2f2fa", 1.3, alpha=0.95)
        v.fill(v.ellipse_mask([(mx, my, 22, 22)]), "#f6efcf")
    else:
        v.bokashi(full, p["sky0"], v.fy0, p["sky1"], 560, gamma=0.85)
    if mode == "dawn":
        v.radial(full, "#ffd8b8", v.fx0 + fw * 0.5, 600, 40, 700, alpha=0.35)
    if mode != "night":
        # a Sierra wave cloud: one long lenticular standing just east of (above) Whitney (notes.md), framing the
        # summit block as the focal point
        pass  # c14 (lead review c13): open-sky flat cloud loaf removed, it read as a sticker
    # --- the far escarpment (main crest) ------------------------------------------------------------
    top = [(x, y) for x, y in zip(XC, CREST)]
    mc = v.mask([poly_under(top)])
    v.bokashi(mc, p["rock"], 250, p["rock2"], FOOT, gamma=1.1)
    # vertical buttress shade planes on the lower wall (sun from the left/south: right sides of ribs in shade)
    buttresses(v, 300, 1600, lambda x: crest_y(x) + (70 if 545 < x < 830 else 0), lambda x: FOOT + 10, p["rocksh"],
               31, 0.16, nmin=26, nmax=70, gap=(50, 150), vary=True)  # c16: none on the needles/block (pasted boxes)
    # snow on the upper face: a mantle under the crest running down couloirs, rock ribs standing out of it; it
    # starts at the plain crest (the needles rise out of it as bare rock) and below Whitney's sheer summit block
    xs_, ys_ = zip(*CREST_V)

    def snow_top(x):
        # c16 (audit c15: the crest read as a continuous white cap): bare granite along the skyline, the snow
        # starting a little below it; under the needles and Whitney's block one smooth snow line (blended in)
        y = float(np.interp(x, xs_, ys_)) + 18
        w = min(1.0, max(0.0, (x - 545) / 15)) * min(1.0, max(0.0, (830 - x) / 15))
        return y * (1 - w) + (302 + 12 * max(0.0, 1 - abs(x - 770) / 60)) * w

    # c16: each needle's shaded right face (peak down to its notch, opaque) and Whitney's sheer shaded east side
    # as one solid plane, ending just inside the snow's upper edge (the old translucent shade box read as a
    # pasted rectangle)
    nd_sh = []
    for i in range(1, len(CREST_V) - 1):
        (x0, y0), (x1, y1), (x2, y2) = CREST_V[i - 1], CREST_V[i], CREST_V[i + 1]
        if 550 < x1 < 735 and y1 < y0 and y1 <= y2:
            j = i + 1
            while j + 1 < len(CREST_V) and CREST_V[j + 1][1] >= CREST_V[j][1]:
                j += 1
            xn, yn = CREST_V[j]
            xm = x1 + 0.3 * (xn - x1)
            nd_sh.append(CREST_V[i:j + 1] + [(xn, snow_top(xn) + 1), (xm, snow_top(xm) + 1)])
    blk_sh = [(772, 237.5), (797, 238), (801, 245), (806, 262), (816, 278), (822, snow_top(822) + 1),
              (790, snow_top(790) + 1), (780, 286), (776, 258)]
    v.fill(v.mask(nd_sh) * mc, p["rocksh"], alpha=0.85)
    v.fill(v.mask([blk_sh]) * mc, p["rocksh"])

    mant = v.mask([snow_mantle(v, 300, 1640, snow_top, 41, d0=(3, 14), tongue=(50, 130))]) * mc
    v.bokashi(mant, p["snow"], 250, p["snowsh"], 430, gamma=1.3)
    # a few broad buttresses break the snow (uneven gaps, varied widths; rocks shaded on the right)
    rr = np.random.default_rng(43)
    bxs = np.cumsum(rr.uniform(40, 110, 30)) + 300
    ribs_m = v.mask([[(x - 3, crest_y(x) + 6), (x + 3, crest_y(x) + 4), (x + 8 + w + 0.08 * L, crest_y(x) + L),
                      (x - 2 + 0.08 * L, crest_y(x) + L + 8)]
                     for x, L, w in zip(bxs, rr.uniform(70, 170, 30), rr.uniform(4, 16, 30))])
    v.fill(ribs_m * mant, p["rock2"], alpha=0.9)
    # the block's lit west face: one notch line (a dihedral) so it reads as a block, not a slab
    v.keyline([(756, 240), (758, 262), (754, 290)], p["rocksh"], 0.9, seed=9, alpha=0.7)
    v.keyline(top, p["key"], 1.0, seed=3)
    if mode == "night":  # moonlight rim on the skyline
        v.keyline(top, "#b8c6ec", 1.1, seed=13, alpha=0.85, dy=0.6)
    # --- Lone Pine Peak (nearer, left) ----------------------------------------------------------------
    # c16: drawn before the foothills so its foot sinks behind them (audit c15: it stood on a hard straight edge)
    lt = [(x, lpp_y(x)) for x in np.arange(-40, 531, 1.0)]
    ml = v.mask([lt + [(530, FOOT + 20), (-40, FOOT + 20)]])
    v.bokashi(ml, p["lpp"], 190, p["lpp2"], FOOT, gamma=1.0)
    # its east/north face (right of the summit's fall line) in shade: a broad plane with a stepped edge
    zr = np.random.default_rng(55)
    edge = [(LPP_TOP[0] + 1 + 22 * k + zr.uniform(-5, 5), LPP_TOP[1] + 46 * k) for k in range(9)]
    v.fill(v.mask([edge + [(540, FOOT + 20), (540, LPP_TOP[1])]]) * ml, p["lppsh"], alpha=0.5)
    lm = v.mask([snow_mantle(v, -40, 530, lambda x: lpp_y(x) + 14, 59, d0=(3, 12), tongue=(40, 130))]) * ml
    v.bokashi(lm, p["snow"], 190, p["snowsh"], 420, gamma=1.3)
    v.fill(v.mask([edge + [(540, FOOT + 20), (540, LPP_TOP[1])]]) * lm, p["snowsh"], alpha=0.6)
    rr = np.random.default_rng(61)
    ribs_l = v.mask([[(x - 2, lpp_y(x)), (x + 2, lpp_y(x)), (x + 10 + 0.12 * L, lpp_y(x) + L),
                      (x - 5 + 0.12 * L, lpp_y(x) + L + 6)]
                     for x, L in zip(np.cumsum(rr.uniform(16, 42, 30)) - 40, rr.uniform(70, 190, 30))])
    v.fill(ribs_l * lm, p["lppsh"], alpha=0.8)
    buttresses(v, -40, 500, lpp_y, lambda x: FOOT + 10, p["lppsh"], 57, 0.25, nmin=12, nmax=30)
    v.keyline(lt, p["key"], 1.0, seed=4)
    if mode == "night":
        v.keyline([q for q in lt if q[1] < 330], "#b8c6ec", 1.1, seed=14, alpha=0.85, dy=0.6)
    # --- the lower foothills and the Whitney Portal canyon mouth (a darker, nearer layer at the wall's foot) --
    fr = np.random.default_rng(47)
    fh = [(x, 488 + 22 * math.sin(x / 170.0 + 0.7) + 10 * math.sin(x / 61.0) + fr.uniform(-1.5, 1.5)
           + 46 * max(0.0, 1 - abs(x - 590) / 70)) for x in np.arange(-40, 1641, 6.0)]
    mfh = v.mask([fh + [(1640, FOOT + 30), (-40, FOOT + 30)]])
    v.bokashi(mfh, p["lpp2"], 470, p["fan"], FOOT + 10, gamma=0.9)
    buttresses(v, -40, 1640, lambda x: float(np.interp(x, [q[0] for q in fh], [q[1] for q in fh])),
               lambda x: FOOT + 10, p["rocksh"], 49, 0.22, nmin=10, nmax=26, gap=(34, 110))  # c13: fewer (varied depths read as hanging triangles here)
    pr = np.random.default_rng(53)  # scattered pinyon on the lower walls: dark speckles (notes.md)
    pin = [(x, float(np.interp(x, [q[0] for q in fh], [q[1] for q in fh])) + pr.uniform(6, 60))
           for x in pr.uniform(-40, 1640, 260)]
    v.dots(pin, p["creek"], 1.1, alpha=0.5)
    v.keyline(fh, p["key"], 0.8, seed=5, alpha=0.6)
    # --- the sagebrush fan (bajada) and Lone Pine Creek's cottonwoods ------------------------------------
    fan_top = [(x, FOOT - 4 + 6 * math.sin(x / 210.0)) for x in np.arange(-40, 1641, 8.0)]
    mf = v.mask([fan_top + [(1640, 900), (-40, 900)]])
    v.bokashi(mf, p["fan"], FOOT, p["fan2"], 640)
    # a soft band of sage tone across the fan (big sagebrush seen from afar)
    sg = [(x, FOOT + 22 + 8 * math.sin(x / 150.0 + 1)) for x in np.arange(-40, 1641, 8.0)]
    v.fill(v.mask([sg + [(1640, 900), (-40, 900)]]) * mf, p["sage"], alpha=0.35)
    # c16 (audit c15: the ribbon read as a pasted brush stroke): Lone Pine Creek's cottonwoods as a clumpy line of
    # rounded crowns of varied size, small and broken at the canyon mouth, fuller toward the viewer, with gaps
    cr = np.random.default_rng(63)
    crowns, crsh = [], []
    t = 0.0
    while t < 1.0:
        x = 600 + 640 * t
        y = FOOT + 6 + 44 * t ** 1.4 + 3 * math.sin(t * 9)
        rx = (2.2 + 9 * t) * cr.uniform(0.7, 1.35)
        ry = rx * cr.uniform(0.55, 0.8)
        crowns.append((x, y - ry * 0.7, rx, ry))
        crsh.append((x + rx * 0.3, y - ry * 0.45, rx * 0.75, ry * 0.7))
        step = rx * cr.uniform(1.1, 1.9) / 640
        if cr.random() < 0.12:
            step += cr.uniform(0.01, 0.03)  # a gap in the line
        t += step
    cm = v.ellipse_mask(crowns) * mf
    v.fill(cm, p["creek"], alpha=0.92)
    v.fill(v.ellipse_mask(crsh) * cm, p["brush2"] if mode != "night" else "#0c1226", alpha=0.45)
    # --- the Alabama Hills: rounded tors in the middle ground, a big formation on the right ----------------
    hill_base = 690.0
    hills = [(x, hill_base - 40 - 22 * math.sin((x - 100) / 260.0) ** 2 + 6 * math.sin(x / 37.0)) for x in np.arange(-40, 1641, 8.0)]
    mh = v.mask([hills + [(1640, 900), (-40, 900)]])
    v.bokashi(mh, p["tor2"], 600, p["sand2"], 720)
    ctr = []
    for t in np.linspace(0, 1, 40):
        x = 860 + 240 * (1 - t) ** 1.2 * math.cos(t * 2.2) - 120 * t
        y = 905 - (905 - 714) * t
        ctr.append((x, y, 120 * (1 - t) ** 1.6 + 6))
    ctr.append((ctr[-1][0] + 2, 700.0, 5.8))  # c16: on up to the sand's wavy edge, so no gap opens at the seam
    # c16 (audit c15: the road began abruptly at the band's edge): Movie Road winds on between the tors, narrowing,
    # until it drops behind the far rise (starts exactly where the near road ends)
    rx0, ry0 = ctr[-1][0], ctr[-1][1]
    far_rd = [(rx0 - 2, ry0 + 8, 6.4), (rx0, ry0, 6.0)] + [
        (rx0 + dx, ry0 - dy, w) for dx, dy, w in [(6, 10, 5.2), (10, 20, 4.4), (7, 30, 3.8), (-2, 39, 3.2),
                                                  (-6, 48, 2.7), (-2, 56, 2.3), (6, 64, 1.9), (12, 72, 1.5)]]
    v.fill(v.mask([[(x - w / 2, y) for x, y, w in far_rd] + [(x + w / 2, y) for x, y, w in far_rd[::-1]]]) * mh,
           p["road"], alpha=0.8)
    # c17 (goals: stacked buns): three quieter heaps (the two small mid ones dropped; the right pair one long, lower tor)
    for (cx, b, w, h, sd) in [(250, 668, 190, 52, 1), (900, 678, 150, 40, 4), (1290, 694, 380, 118, 5)]:
        tor(v, cx, b, w, h, sd, p)
    # --- near ground: sand, Movie Road, sagebrush mounds -----------------------------------------------
    gr = np.random.default_rng(71)
    ground = [(x, 712 + 8 * math.sin(x / 140.0) + 3 * math.sin(x / 23.0 + 1.3) + gr.uniform(-1.5, 1.5))
              for x in np.arange(-40, 1641, 6.0)]
    mg = v.mask([ground + [(1640, 905), (-40, 905)]])
    v.bokashi(mg, p["sand"], 712, p["sand2"], 900)
    road = [(x - w / 2, y) for x, y, w in ctr] + [(x + w / 2, y) for x, y, w in ctr[::-1]]
    v.fill(v.mask([road]) * mg, p["road"], alpha=0.85)
    # c16: no keyline along the sand's edge (audit: a straight grey rule across the frame)
    # sagebrush: low grey-green domes with a flat foot on the sand, wider than tall, no trunk, in loose stands,
    # sized by distance (near larger); lit top-left, shade low right
    br = np.random.default_rng(81)
    domes, dshade, dlit = [], [], []
    stands = [(br.uniform(v.fx0, v.fx0 + fw), br.uniform(726, 885)) for _ in range(30)]
    for sx, sy in stands:
        for _ in range(int(br.integers(2, 7))):
            y = sy + br.uniform(-10, 10)
            t = (y - 712) / 190
            x = sx + br.uniform(-40, 40) * (0.5 + t)
            if any(abs(x - cx_) < w_ / 2 + 10 and abs(y - cy_) < 14 for cx_, cy_, w_ in ctr):
                continue
            rw = (6 + 30 * t ** 1.3) * br.uniform(0.7, 1.25)
            rh = rw * br.uniform(0.5, 0.65)
            dome = [(x + rw * math.cos(a), y - rh * math.sin(a) * (1 + 0.08 * math.sin(5 * a + sx)))
                    for a in np.linspace(0, math.pi, 24)]
            domes.append(dome)
            dshade.append([(x + rw * 0.1, y), (x + rw, y)] + [(x + rw * math.cos(a), y - rh * math.sin(a)) for a in np.linspace(0, 1.2, 8)][::-1][:-1] + [(x + rw * 0.25, y - rh * 0.55)])
            dlit.append([(x - rw * 0.7, y - rh * 0.55), (x - rw * 0.2, y - rh * 0.95), (x + rw * 0.15, y - rh * 0.92), (x - rw * 0.35, y - rh * 0.6)])
    mm = v.mask(domes)
    v.fill(mm, p["brush"])
    v.fill(v.mask(dshade) * mm, p["brush2"], alpha=0.6)
    v.fill(v.mask(dlit) * mm, p["sage"], alpha=0.0 if mode == "night" else 0.5)
    if mode == "night":
        # a camper van parked beside Movie Road with lit windows and a low lamp glow (ref-2's van, ~6 m long:
        # about four sagebrush widths at this distance). c16 (audit: a lone glowing rectangle read as a sticker)
        vx, vy = 772.0, 734.0
        v.radial(v.ellipse_mask([(vx + 14, vy - 4, 34, 14)]), "#ffcf7a", vx + 14, vy - 4, 2, 34, alpha=0.22)
        body = [(vx, vy - 2), (vx, vy - 11), (vx + 3, vy - 14), (vx + 22, vy - 14), (vx + 27, vy - 9), (vx + 30, vy - 8),
                (vx + 30, vy - 2)]
        v.fill(v.mask([body]), "#2a3054")
        v.fill(v.mask([[(vx + 3, vy - 14), (vx + 22, vy - 14), (vx + 22, vy - 12.6), (vx + 3, vy - 12.6)]]), "#5a6696")
        for wx in (vx + 4, vx + 11):
            v.fill(v.mask([[(wx, vy - 6), (wx + 5, vy - 6), (wx + 5, vy - 11), (wx, vy - 11)]]), "#ffcf7a")
        v.fill(v.ellipse_mask([(vx + 6, vy - 1.5, 2.6, 2.6), (vx + 24, vy - 1.5, 2.6, 2.6)]), "#10142a")
        # (c16: the headlamp dots floated with no trail drawn; removed)
    v.paper(0.010 if mode != "night" else 0.007)


def main():
    out = os.environ.get("WB_OUT", wb.NIGHT)
    t0 = time.time()
    for mode, name in [("noon", "mount-whitney-h12.00-app.png"), ("night", "mount-whitney-h21.00-app.png")]:
        v = wb.app_view()
        draw(v, mode)
        print(v.save(os.path.join(out, name)), round(time.time() - t0, 1))
    v = wb.wall_view(100, 24, 1400, ss=2)  # 1400 x 875: from above Lone Pine Peak down to the near sand
    draw(v, "dawn")
    print(v.save(os.path.join(out, "wallpaper", "mount-whitney.png")), round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
