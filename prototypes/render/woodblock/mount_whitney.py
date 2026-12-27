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
CREST_V = [(160, 300), (230, 296), (290, 306), (350, 312), (410, 318), (452, 302), (500, 288), (548, 276),
           (600, 270), (660, 266), (712, 262), (736, 254), (740, 252), (786, 253), (792, 262), (812, 278),
           (860, 290), (902, 300), (950, 290), (1010, 274), (1070, 262), (1108, 250), (1121, 261), (1134, 252),
           (1150, 262), (1176, 276), (1236, 292), (1300, 300), (1380, 296), (1450, 308), (1520, 316), (1620, 322)]
# Lone Pine Peak: nearer, its north-east ridge falling from the top-left into the left quarter
LPP_V = [(-30, 196), (20, 192), (70, 200), (120, 214), (170, 236), (215, 268), (262, 312), (300, 352), (338, 398),
         (372, 446), (402, 500), (430, 560)]
# needles between the Whitney Portal notch and Whitney (Mount Muir to Keeler Needle): sharp spires
NEEDLES = [(566, 12, 22), (600, 10, 26), (628, 12, 20), (662, 9, 30), (690, 11, 24), (716, 8, 26)]


def crest_y(x):
    xs, ys = zip(*CREST_V)
    y = float(np.interp(x, xs, ys))
    for nx, hw, h in NEEDLES:
        d = abs(x - nx) / hw
        if d < 1:
            y = min(y, float(np.interp(nx, xs, ys)) - h * (1 - d) ** 1.3)
    return y


def lpp_y(x):
    xs, ys = zip(*LPP_V)
    return float(np.interp(x, xs, ys, left=ys[0], right=2000))


XC = np.arange(-40, 1641, 2.0)
CREST = np.array([crest_y(x) for x in XC])

PAL = {
    "noon": dict(sky0="#2f62b0", sky1="#cfe0ee", far="#aab7c8", rock="#d4d6da", rock2="#b2b4bc", rocksh="#8a90a2",
                 rib="#9ca2b2", snow="#fbfbf8", snowsh="#c4cede", lpp="#c6c4c2", lpp2="#a6a4a6", lppsh="#7e8292",
                 fan="#b8ab88", fan2="#a49a78", sage="#7f8a6a", creek="#4a5e3c", tor="#d9a66e", tor2="#c08850",
                 torsh="#8e5e3c", varnish="#6e4630", sand="#e2c89c", sand2="#cfae7c", road="#ecdcb8",
                 brush="#7d8a64", brush2="#5f6c4e", key="#4c4a5c", cloud="#ffffff", cloudsh="#dbe4ee",
                 cloudsh2="#b4c0d2"),
    "night": dict(sky0="#060924", sky1="#3c4c86", far="#2c3866", rock="#7d8ab8", rock2="#5e6a9a", rocksh="#36406e",
                  rib="#47527e", snow="#c9d6f0", snowsh="#8a9cc6", lpp="#6a77a8", lpp2="#505c8c", lppsh="#2e3762",
                  fan="#2c3454", fan2="#222a48", sage="#1c2440", creek="#121a30", tor="#4c4e74", tor2="#3a3c62",
                  torsh="#1e2242", varnish="#161a34", sand="#46507a", sand2="#30385c", road="#6a76a0",
                  brush="#222a48", brush2="#171d36", key="#1a2048", cloud="#9aa8cc", cloudsh="#6a78a6",
                  cloudsh2="#4a5686"),
    "dawn": dict(sky0="#2e4a92", sky1="#f4cfae", far="#b0a0b8", rock="#f4d2a6", rock2="#e0aa86", rocksh="#9a7a92",
                 rib="#c89a8e", snow="#fff0de", snowsh="#d8b8c0", lpp="#f0c094", lpp2="#d29a7c", lppsh="#8a6a82",
                 fan="#8a7a74", fan2="#6e6268", sage="#5a5a58", creek="#3a4440", tor="#c8865a", tor2="#a46a4a",
                 torsh="#5e4048", varnish="#4a3238", sand="#b48a72", sand2="#8e6c62", road="#d6b294",
                 brush="#5e6250", brush2="#454a42", key="#4a3a58", cloud="#ffe4d2", cloudsh="#eab8b8",
                 cloudsh2="#bf90a8"),
}


def poly_under(top_pts, bottom=FOOT + 20):
    return top_pts + [(top_pts[-1][0], bottom), (top_pts[0][0], bottom)]


def buttresses(v, xa, xb, top_f, foot_f, col, seed, alpha, light_left=True, nmin=14, nmax=44):
    """Vertical granite ribs: each a shaded plane from the crest down to the fan, narrow at the top and widening
    to a blunt foot (shade on the side away from the sun), uneven widths and gaps."""
    r = np.random.default_rng(seed)
    polys = []
    x = xa + r.uniform(0, 20)
    while x < xb:
        w = r.uniform(nmin, nmax)
        t0 = top_f(x) + r.uniform(4, 16)
        f = foot_f(x)
        lean = r.uniform(-0.06, 0.1) * (f - t0)
        wt = w * r.uniform(0.25, 0.45)
        polys.append([(x, t0), (x + wt, t0 + 4), (x + w + lean, f), (x + lean * 0.6 - w * 0.15, f)])
        x += w + r.uniform(16, 60)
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


def tor(v, cx, base, w, h, seed, p, light_left=True):
    """An Alabama Hills formation: a pile of rounded, cracked granite blocks (pillows and fins) on a common base,
    warm tan with orange, a shaded right side and dark varnish in the cracks."""
    r = np.random.default_rng(seed)
    ells, shade, cracks = [], [], []
    n = int(5 + w / 14)
    for k in range(n):
        t = r.uniform(-0.5, 0.5)
        env = 1 - (2 * abs(t)) ** 1.6
        bx = cx + t * w
        bh = h * env * r.uniform(0.35, 0.6)
        bw = r.uniform(0.12, 0.24) * w
        by = base - h * env * r.uniform(0.35, 0.75)
        ells.append((bx, by, bw * 0.55, bh * 0.55))
        ells.append((bx, (by + base) / 2, bw * 0.6, (base - by) / 2 + 2))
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
        # a Sierra wave cloud: one long lenticular bank standing over the crest (winter/spring, notes.md)
        wb.flat_bank(v, v.fx0 + fw * 0.30, max(150, v.fy0 + 110), 380, 34, 777, p["cloud"], p["cloudsh"], p["cloudsh2"], tiers=2)
    # --- the far escarpment (main crest) ------------------------------------------------------------
    top = [(x, y) for x, y in zip(XC, CREST)]
    mc = v.mask([poly_under(top)])
    v.bokashi(mc, p["rock"], 250, p["rock2"], FOOT, gamma=1.1)
    # vertical buttress shade planes (sun from the left/south: the right sides of ribs in shade)
    buttresses(v, 300, 1600, crest_y, lambda x: FOOT + 10, p["rocksh"], 31, 0.42, nmin=16, nmax=40)
    buttresses(v, 300, 1600, crest_y, lambda x: FOOT - 60 - 40 * math.sin(x / 130.0), p["rib"], 37, 0.32, nmin=6, nmax=16)
    # Whitney's sheer east face catches the light: a paler block below the flat summit
    face = [(738, 254), (788, 254), (796, 300), (786, 380), (760, 420), (730, 380), (728, 300)]
    v.fill(v.mask([face]) * mc, p["rock"], alpha=0.75)
    couloirs(v, 320, 1560, crest_y, p["snow"], p["snowsh"], 41, depth=(50, 150))
    v.keyline(top, p["key"], 1.0, seed=3)
    # the fan's haze at the foot of the wall (desert air), graded up into the rock
    v.bokashi(mc * v.mask([[(-40, FOOT - 70), (1640, FOOT - 70), (1640, FOOT + 30), (-40, FOOT + 30)]]),
              p["rock2"], FOOT - 70, p["fan"], FOOT + 10, alpha=0.6)
    # --- Lone Pine Peak (nearer, left) ----------------------------------------------------------------
    lt = [(x, lpp_y(x)) for x in np.arange(-40, 431, 3.0)]
    ml = v.mask([lt + [(430, FOOT + 20), (-40, FOOT + 20)]])
    v.bokashi(ml, p["lpp"], 200, p["lpp2"], FOOT, gamma=1.0)
    # its north face (right of the summit ridge line) in shade: a broad plane with a zigzag edge
    zr = np.random.default_rng(55)
    edge = [(40 + 34 * k / 8 * 4 + zr.uniform(-6, 6), 196 + 46 * k) for k in range(9)]
    v.fill(v.mask([edge + [(430, FOOT + 20), (430, 196)]]) * ml, p["lppsh"], alpha=0.55)
    buttresses(v, -40, 300, lpp_y, lambda x: FOOT + 10, p["lppsh"], 57, 0.35, nmin=12, nmax=30)
    couloirs(v, -30, 330, lpp_y, p["snow"], p["snowsh"], 59, depth=(70, 190))
    v.keyline(lt, p["key"], 1.2, seed=4)
    # --- the sagebrush fan (bajada) and Lone Pine Creek's cottonwoods ------------------------------------
    fan_top = [(x, FOOT - 4 + 6 * math.sin(x / 210.0)) for x in np.arange(-40, 1641, 8.0)]
    mf = v.mask([fan_top + [(1640, 900), (-40, 900)]])
    v.bokashi(mf, p["fan"], FOOT, p["fan2"], 640)
    # a soft band of sage tone across the fan (big sagebrush seen from afar)
    sg = [(x, FOOT + 22 + 8 * math.sin(x / 150.0 + 1)) for x in np.arange(-40, 1641, 8.0)]
    v.fill(v.mask([sg + [(1640, 900), (-40, 900)]]) * mf, p["sage"], alpha=0.35)
    # the creek's cottonwood ribbon: one continuous dark-green band of round crowns from the canyon mouth
    cr = np.random.default_rng(63)
    crowns = []
    for t in np.linspace(0, 1, 70):
        x = 560 + 700 * t
        y = FOOT + 8 + 46 * t ** 1.4 + 4 * math.sin(t * 9)
        r = 2.5 + 5 * t
        crowns.append((x + cr.uniform(-2, 2), y - r * 0.6, r * cr.uniform(1.0, 1.5), r * 0.8))
    v.fill(v.ellipse_mask(crowns) * mf, p["creek"], alpha=0.9)
    # --- the Alabama Hills: rounded tors in the middle ground, a big formation on the right ----------------
    hill_base = 690.0
    hills = [(x, hill_base - 40 - 22 * math.sin((x - 100) / 260.0) ** 2 + 6 * math.sin(x / 37.0)) for x in np.arange(-40, 1641, 8.0)]
    mh = v.mask([hills + [(1640, 900), (-40, 900)]])
    v.bokashi(mh, p["tor2"], 600, p["sand2"], 720)
    for (cx, b, w, h, sd) in [(250, 668, 170, 70, 1), (470, 676, 120, 46, 2), (640, 672, 90, 34, 3),
                              (900, 678, 140, 52, 4), (1270, 690, 330, 170, 5), (1450, 700, 220, 120, 6)]:
        tor(v, cx, b, w, h, sd, p)
    # --- near ground: sand, Movie Road, sagebrush mounds -----------------------------------------------
    gr = np.random.default_rng(71)
    ground = [(x, 712 + 8 * math.sin(x / 140.0) + gr.uniform(-1, 1)) for x in np.arange(-40, 1641, 10.0)]
    mg = v.mask([ground + [(1640, 905), (-40, 905)]])
    v.bokashi(mg, p["sand"], 712, p["sand2"], 900)
    ctr = []
    for t in np.linspace(0, 1, 40):
        x = 860 + 240 * (1 - t) ** 1.2 * math.cos(t * 2.2) - 120 * t
        y = 905 - (905 - 714) * t
        ctr.append((x, y, 120 * (1 - t) ** 1.6 + 6))
    road = [(x - w / 2, y) for x, y, w in ctr] + [(x + w / 2, y) for x, y, w in ctr[::-1]]
    v.fill(v.mask([road]) * mg, p["road"], alpha=0.85)
    v.keyline(ground, p["key"], 0.9, seed=72, alpha=0.5)
    # sagebrush: low round grey-green mounds, wider than tall, no trunk, sized by distance (near larger)
    br = np.random.default_rng(81)
    mounds, mshade = [], []
    for k in range(70):
        y = br.uniform(722, 890)
        t = (y - 712) / 190
        x = br.uniform(v.fx0 - 20, v.fx0 + fw + 20)
        # keep the road clear
        if any(abs(x - cx_) < w_ / 2 + 8 and abs(y - cy_) < 10 for cx_, cy_, w_ in ctr):
            continue
        rw = 5 + 26 * t ** 1.3 * br.uniform(0.7, 1.2)
        mounds.append((x, y - rw * 0.3, rw, rw * 0.55))
        mshade.append((x + rw * 0.3, y - rw * 0.15, rw * 0.75, rw * 0.4))
    mm = v.ellipse_mask(mounds)
    v.fill(mm, p["brush"])
    v.fill(v.ellipse_mask(mshade) * mm, p["brush2"], alpha=0.6)
    if mode == "night":
        # a camper van parked by Movie Road with a lit window and a lamp glow (ref-2's van, ~6 m long)
        vx, vy = 1010.0, 716.0
        v.radial(v.ellipse_mask([(vx + 8, vy - 6, 26, 18)]), "#ffcf7a", vx + 8, vy - 6, 2, 26, alpha=0.35)
        v.fill(v.mask([[(vx - 2, vy), (vx + 18, vy), (vx + 18, vy - 10), (vx + 2, vy - 10), (vx - 2, vy - 6)]]), "#2a3054")
        v.fill(v.mask([[(vx + 4, vy - 4), (vx + 12, vy - 4), (vx + 12, vy - 8), (vx + 4, vy - 8)]]), "#ffcf7a")
        # headlamps of a pre-dawn party on the Whitney trail above the Portal (a short dotted climb)
        v.dots([(600, 488), (606, 478), (613, 470)], "#ffd890", 1.1, alpha=0.95)
    v.paper(0.010 if mode != "night" else 0.007)


def main():
    out = os.environ.get("WB_OUT", wb.NIGHT)
    t0 = time.time()
    for mode, name in [("noon", "mount-whitney-h12.00-app.png"), ("night", "mount-whitney-h21.00-app.png")]:
        v = wb.app_view()
        draw(v, mode)
        print(v.save(os.path.join(out, name)), round(time.time() - t0, 1))
    v = wb.wall_view(130, 160, 1340, ss=2)
    draw(v, "dawn")
    print(v.save(os.path.join(out, "wallpaper", "mount-whitney.png")), round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
