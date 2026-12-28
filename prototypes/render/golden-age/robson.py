"""Mount Robson from the visitor centre, as a golden-age travel poster.

Run: GA_OUT=<renders dir> nice uv run --with numpy --with pillow --with skia-python python robson.py
References: references/robson/notes.md; ref-1 (taken at the viewpoint: the broad south face, wider than tall, the
west skyline dropping steeply, a blunt snow-domed summit, a long level shoulder to the right, the face striped with
grey rock bands and snow on every ledge, darker triangular buttresses under the summit and the shoulder, a dark
spruce forest in front), ref-2 (the visitor centre's gabled timber building), ref-4 (evening light on the bands).

Cycle 12 rebuild: the skyline is hand-traced from ref-1 (`SKY`, ref-1 pixel coords mapped into the frame); the face
is drawn twice, once in lit and once in shade colours (the shade pass clipped to hand-shaped buttress facets), so
the bands run on through the shade without translucent overlays; the snow fraction of every band falls with depth
below the skyline (white summit pyramid, grey lower face striped with snow ledges), and the ledges thin out and
break by a smooth noise along each band, so no ledge floats as a separate dash.
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, stars, render_all, dp)

PEAK = load_peak("robson")

# ref-1 (960x542) skyline, traced by eye; summit (390,132) -> frame (860,245), scale 1.55
SKY_REF = [(60, 372), (122, 312), (160, 290), (200, 262), (240, 225), (275, 195), (300, 178), (320, 160),
           (350, 148), (378, 138), (390, 132), (405, 135), (430, 150), (470, 170), (510, 180), (540, 182),
           (580, 186), (620, 186), (640, 184), (655, 190), (670, 205), (685, 225), (700, 240), (720, 255),
           (760, 262), (800, 272), (850, 285), (900, 292)]
SX, SY, K = 860.0, 245.0, 1.55
SKY = [(SX + (rx - 390) * K, SY + (ry - 132) * K) for rx, ry in SKY_REF]
BASE = 712.0


def crest(x):
    for (xa, ya), (xb, yb) in zip(SKY, SKY[1:]):
        if xa <= x <= xb:
            return ya + (yb - ya) * (x - xa) / (xb - xa)
    return SKY[0][1] if x < SKY[0][0] else SKY[-1][1]


def ymap3(y):
    return 650 - (650 - y) * 0.5  # the valley walls pressed down so the face shows to the trees


PAL = {
    "noon": dict(
        sky=[(0, "#245aa6"), (0.6, "#6aa0d4"), (1, "#d2e2ec")],
        rock="#9296ac", rock_mid="#7c8098", rock_sh="#62677f", rock_sh2="#555a72", snow="#fbfbf6", snow_sh="#bcc8e0",
        wall="#2f4a42", wall_rock="#70748a", forest="#24382c", forest2="#16241c",
        meadow="#b0a25e", meadow2="#9a8c50", lawn="#8c8a4c", lawn2="#7c7642", river="#7ab4b4", river_hi="#a8d4d0",
        fireweed="#c0487a", rail="#6a4a32", rail_sh="#4a3222",
        hut="#8a5a3a", hut_roof="#4a3a36", win="#3a3030", moon=None),
    "night": dict(
        sky=[(0, "#070a28"), (0.6, "#1b1e58"), (1, "#3c3c7e")],
        rock="#5a5e96", rock_mid="#52568c", rock_sh="#272a5c", rock_sh2="#232552", snow="#e2e6fa", snow_sh="#7078b2",
        wall="#1c2048", wall_rock="#34386c", forest="#0e1030", forest2="#080a22",
        meadow="#2c3266", meadow2="#272c5c", lawn="#232a58", lawn2="#1f2550", river="#262e64", river_hi="#3e4a8e",
        fireweed="#3a2a5a", rail="#24203e", rail_sh="#16142c",
        hut="#2a2448", hut_roof="#1a1636", win="#ffcf6a", moon=(1300, 120)),
    "dusk": dict(
        sky=[(0, "#2c3482"), (0.45, "#7c5ea2"), (0.8, "#eaa08a"), (1, "#f8cc90")],
        rock="#b07c88", rock_mid="#986a7e", rock_sh="#6e5276", rock_sh2="#62486c", snow="#ffd8c0", snow_sh="#a898cc",
        wall="#3a3a4e", wall_rock="#7a6278", forest="#262634", forest2="#181824",
        meadow="#6a6248", meadow2="#585238", lawn="#5a5440", lawn2="#4c4636", river="#5e5680", river_hi="#8e86ac",
        fireweed="#a84a6a", rail="#4a3430", rail_sh="#322220",
        hut="#7a4a36", hut_roof="#3a2a30", win="#ffcf6a", moon=None),
}


def noise(x, seed):
    g = random.Random(seed)
    ph = [g.uniform(0, 6.28) for _ in range(3)]
    return (math.sin(x / 61.0 + ph[0]) * 0.5 + math.sin(x / 23.0 + ph[1]) * 0.3 + math.sin(x / 9.0 + ph[2]) * 0.2)


# aretes: the band lines lift a little where a rib stands out of the face (bedding seen in relief)
ARETES = [(SX + (rx - 390) * K) for rx in (300, 400, 470, 600, 700)]


def relief(x):
    return -sum(4.0 * math.exp(-((x - a) / 45.0) ** 2) for a in ARETES)


def bands():
    rb = random.Random(5)
    out = []
    y = SY - 30
    while y < BASE + 20:
        # c16: beds of uneven thickness (mostly thin, some thick), not an even ruling
        q = rb.random()
        p = rb.uniform(10, 22) if q < 0.6 else rb.uniform(24, 40) if q < 0.9 else rb.uniform(42, 55)
        out.append((y, p, rb.randrange(1000)))
        y += p
    return out


TILT = 0.045  # the beds sink slightly to the right, parallel to the shoulder (ref-1)


def face(s, c, lit):
    rock, mid = (c["rock"], c["rock_mid"]) if lit else (c["rock_sh"], c["rock_sh2"])
    snow = c["snow"] if lit else c["snow_sh"]
    # c16: in shade the ledges hold less snow (thinner, broken), so the shaded rock reads as one opaque mass and
    # not as a tinted film laid over the lit bands
    thin = 1.0 if lit else 0.6
    s.rect(-20, 0, 1640, 760, rock)
    xs = [x * 6.0 - 20 for x in range(275)]
    # c13: ledges were evenly ruled white stripes on every band; now each bed gets its own snow weight (some
    # none, some heavy), the noise swings wider so runs break into uneven lengths, and the darker beds fall
    # irregularly instead of every other band
    wr = random.Random(23)
    for j, (y0, p, seed) in enumerate(bands()):
        wsnow = wr.choice([0.0, 0.75, 1.0, 1.0, 1.25, 1.5])
        dark = wr.random() < 0.45
        dk = wr.uniform(0.4, 0.7)
        def ly(x):
            return y0 + TILT * (x - SX) + relief(x)
        top = [(x, ly(x)) for x in xs]
        if dark:
            s.p(path(top + [(x, y + p * dk) for x, y in top][::-1]), mid)
        # snow along the top of the band: its share falls with depth below the skyline, varies along the band by
        # a smooth noise and breaks where it runs out, so ledges start and end naturally
        run = []
        for x, y in top:
            d = y - crest(x)
            frac = 0.1 + 0.8 * math.exp(-max(0.0, d) / 95.0)
            near_cap = math.exp(-max(0.0, d) / 60.0)
            w = max(wsnow, near_cap)
            t = p * frac * w * (0.55 + 1.0 * noise(x, seed)) * thin
            if t > 3.4 and d > -4:
                run.append((x, y, t - 3.0))
            elif run:
                if len(run) > 5:
                    s.p(path([(x_, y_) for x_, y_, _ in run] + [(x_, y_ + t_) for x_, y_, t_ in run][::-1]), snow)
                run = []
        if len(run) > 5:
            s.p(path([(x_, y_) for x_, y_, _ in run] + [(x_, y_ + t_) for x_, y_, t_ in run][::-1]), snow)
    # the summit cap and the shoulder's ice: white from the skyline down a little (always snow-covered); drawn in
    # the lit pass only (the shade facets start below it, so the summit snow stays clean)
    if not lit:
        return


def draw_cap(s, c, col=None):
    cap = []
    x = SKY[0][0]
    rc = random.Random(17)
    while x <= SKY[-1][0]:
        k = math.exp(-((x - SX) / 170.0) ** 2)
        sh = 22 if SX + 180 < x < SX + 640 else 0
        # c16: the lower west skyline keeps snow only in broken patches (rock shows), not a uniform icing rim
        rim = 8.0
        if x < SX - 200:
            rim = 12.0 * (noise(x, 91) - 0.15)
        dep = rim + 34 * k + sh + rc.uniform(-4, 6)
        cap.append((x, crest(x) + (dep if dep > 4 else -6)))
        x += rc.uniform(14, 30)
    s.p(path([(x_, crest(x_) - 6) for x_, _ in cap] + cap[::-1]), col or c["snow"])


def buttress(rng, apex, left, right):
    """A shaded buttress face: from a notch on the skyline, its left edge falls steeply left and its right edge
    (the lit rib) falls nearly straight; edges are stepped a little where the beds cross them."""
    ax = apex
    ay = crest(ax) - 2

    def edge(pts):
        out = []
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            n = max(1, int((yb - ya) / 26))
            for i in range(n):
                t = i / n
                out.append((xa + (xb - xa) * t + rng.uniform(-5, 5), ya + (yb - ya) * t))
        out.append(pts[-1])
        return out
    L = edge([(ax, ay)] + left)
    R = edge([(ax, ay)] + right)
    return path(L + R[::-1])


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    s.rect(0, 0, W, H, s.vgrad(c["sky"], 0, 700))
    if c["moon"]:
        moon = c["moon"]
        stars(s, random.Random(61), 260, 380, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        s.circle(*moon, 120, s.rgrad([(0, "#c9c3ef", 0.35), (1, "#c9c3ef", 0)], *moon, 120))
        s.circle(*moon, 42, "#fbf3d6")

    # ---- the massif: hand-traced from ref-1
    md = path(SKY + [(1640, SKY[-1][1]), (1640, 760), (-20, 760), (-20, SKY[0][1])])
    mc = s.clip(md)
    s.add(f'<g clip-path="url(#{mc})">')
    face(s, c, True)
    # c16: shade shapes from ref-1 instead of four evenly spaced wedges: the west flank (the faces turned away from
    # the light, left of a stepped rib falling from below the summit), one broad buttress under the summit with its
    # gully, and the shoulder's end; all start under the snow cap, which is drawn after them (clean summit snow)
    rg = random.Random(12)
    west = buttress(rg, SX - 40, [(SX - 400, 400), (SX - 700, 560), (-20, 760)],
                    [(SX - 70, 330), (SX - 120, 470), (SX - 170, 600), (SX - 200, 760)])
    fac = " ".join([
        west,
        buttress(rg, SX + 40, [(SX + 5, 400), (SX - 30, 560), (SX - 70, 760)],
                 [(SX + 95, 390), (SX + 160, 560), (SX + 215, 760)]),
        buttress(rg, SX + (655 - 390) * K, [(SX + 380, 430), (SX + 350, 560), (SX + 330, 760)],
                 [(SX + 420, 440), (SX + 450, 560), (SX + 470, 760)]),
    ])
    fc = s.clip(fac)
    s.add(f'<g clip-path="url(#{fc})">')
    face(s, c, False)
    s.add("</g>")
    draw_cap(s, c)
    if mode == "night":
        # moon high on the right: the cap west of the summit lies in shade too
        wc0 = s.clip(west)
        s.add(f'<g clip-path="url(#{wc0})">')
        draw_cap(s, c, c["snow_sh"])
        s.add("</g>")
    s.add("</g>")

    # ---- the valley walls (layer 3, pressed down): forested, grey rock above the trees
    # c16: the walls rise steeply toward the frame edges (framing the face like the valley sides in ref-2/ref-4)
    def wlift(x):
        return 110 * max(0.0, (330 - x) / 330) ** 1.4 + 80 * max(0.0, (x - 1330) / 270) ** 1.4
    rid3 = PEAK["layers"][3]["ridge"]
    wl = dp([(i * 4.0, ymap3(rid3[i]) - wlift(i * 4.0)) for i in range(401)], 2.0)
    wd = path(wl + [(1620, H + 10), (-20, H + 10)])
    s.p(wd, c["wall"])
    wc = s.clip(wd)
    s.add(f'<g clip-path="url(#{wc})">')
    wl_d = [(i * 4.0, ymap3(rid3[i]) - wlift(i * 4.0)) for i in range(401)]
    s.p(path(wl_d + [(x, y + 52) for x, y in wl_d][::-1]), c["wall_rock"])
    # the treeline: spruce and fir spires climbing into the grey rock, taller and denser low, thinning high
    rt_ = random.Random(23)
    x = -10.0
    while x < 1620:
        i = max(0, min(400, int(x / 4)))
        yb = wl_d[i][1] + 52 + rt_.uniform(-4, 6)
        h = rt_.uniform(8, 26) * (1.6 if rt_.random() < 0.15 else 1.0)
        w = h * rt_.uniform(0.26, 0.34)
        s.p(path([(x - w, yb + 6), (x, yb - h), (x + w, yb + 6)]), c["wall"])
        x += rt_.uniform(5, 13)
    s.add("</g>")

    # ---- forest band: c16, spruce spires with branch tiers (stepped edges, slight lean), set in clumps with gaps,
    # two depths (a lower back row in the darker tone shows between the clumps), instead of one row of triangles
    rf = random.Random(9)
    FY = 704.0
    s.rect(-20, FY - 6, W + 40, H - FY + 20, c["forest2"])

    def spruce(x, yb, h, w, rng):
        tiers = max(4, int(h / 11))
        lean = rng.uniform(-0.04, 0.04) * h
        L, R = [], []
        for i in range(tiers):
            t0 = i / tiers
            yy = yb - h * t0
            ww = w * (1 - t0) ** 0.9
            cx = x + lean * t0
            # each tier: a flared branch tip, then a notch in toward the trunk
            L.append((cx - ww * rng.uniform(0.95, 1.1), yy))
            L.append((cx - ww * rng.uniform(0.5, 0.65), yy - h / tiers * 0.55))
            R.append((cx + ww * rng.uniform(0.95, 1.1), yy - h / tiers * rng.uniform(0.0, 0.2)))
            R.append((cx + ww * rng.uniform(0.5, 0.65), yy - h / tiers * 0.6))
        return path(L + [(x + lean, yb - h)] + R[::-1])
    # back row: shorter, closer set, darker
    x = -10.0
    while x < 1620:
        h = rf.uniform(30, 70)
        s.p(spruce(x, FY + 2, h, h * 0.2, rf), c["forest2"])
        x += rf.uniform(9, 22)
    # front row in clumps: 2-6 trees close together, then a gap
    x = -10.0
    while x < 1620:
        for _ in range(rf.randint(2, 6)):
            h = rf.uniform(45, 120) * (1.25 if rf.random() < 0.12 else 1.0)
            s.p(spruce(x, FY + 4, h, h * rf.uniform(0.18, 0.27), rf), c["forest"] if rf.random() < 0.75 else c["forest2"])
            x += rf.uniform(8, 20)
        x += rf.uniform(14, 46)
    # the CN mainline along the forest foot (~1 km out) with a long freight: double-stack wells ~6 m (about 9 px),
    # the locomotive 22 m (about 30 px) at the head, heading west (left); a pale ballast line under it
    TY = 711.0
    s.rect(360, TY, 1280, 2.2, {"noon": "#8c8670", "night": "#3a3e6e", "dusk": "#6a5e58"}[mode])
    cars = {"noon": ["#8a4a36", "#4a5a6e", "#6a6a4a", "#7a3a30", "#3e4a5a"],
            "night": ["#1c1c3e", "#20224a", "#1a1a38"],
            "dusk": ["#5a3a3a", "#3e3a52", "#4e4640"]}[mode]
    rtr = random.Random(83)
    x = 420.0
    loco = {"noon": "#b8402e", "night": "#262448", "dusk": "#7a3a34"}[mode]
    s.p(path([(x, TY), (x, TY - 8.5), (x + 4, TY - 10.5), (x + 30, TY - 10.5), (x + 30, TY)]), loco)
    x += 32
    while x < 1640:
        ln = 25.0
        s.rect(x, TY - 9.5 * rtr.uniform(0.9, 1.0), ln, 9.5, cars[rtr.randrange(len(cars))])
        x += ln + 1.6
    # the meadow (late-summer tawny grass) and the mown visitor-centre lawn nearer; c16: band edges roll gently
    # (swales), and grass tufts sized by distance texture each band, so the lower third is not flat strips
    def roll(y0, amp, seed):
        g = random.Random(seed)
        return [(-20 + k * 120, y0 + g.uniform(-amp, amp)) for k in range(15)]
    s.p(smooth_path([(-20, 714), (400, 712), (900, 715), (1300, 712), (1620, 714)], close=False)
        + f" L1620,{H + 10} L-20,{H + 10} Z", c["meadow"])
    s.p(smooth_path(roll(758, 7, 41), close=False)
        + f" L1620,{H + 10} L-20,{H + 10} Z", c["meadow2"])
    s.p(smooth_path(roll(844, 10, 42), close=False)
        + f" L1620,{H + 10} L-20,{H + 10} Z", c["lawn"])
    s.p(smooth_path(roll(948, 12, 43), close=False)
        + f" L1620,{H + 10} L-20,{H + 10} Z", c["lawn2"])
    rg2 = random.Random(77)
    tuft_c = {"noon": ("#a2944e", "#8a7e44", "#7a7840", "#6c6838"),
              "night": ("#272c5c", "#232856", "#1f244e", "#1b2048"),
              "dusk": ("#605840", "#4e4832", "#504a38", "#423e30")}[mode]
    y = 718.0
    while y < H + 6:
        sc = (y - 700) / 60.0
        n = int(1600 / (14 + 10 * sc))
        band = 0 if y < 758 else 1 if y < 844 else 2 if y < 948 else 3
        for _ in range(n):
            x = rg2.uniform(-20, 1620)
            h = rg2.uniform(1.5, 3.0) * sc
            w = h * 0.5
            yy = y + rg2.uniform(-2, 2) * sc
            s.p(path([(x - w, yy), (x - w * 0.6, yy - h * 0.8), (x - w * 0.15, yy - h * 0.2), (x, yy - h),
                      (x + w * 0.2, yy - h * 0.25), (x + w * 0.7, yy - h * 0.7), (x + w, yy)]), tuft_c[band])
        y += 5 + 4.5 * sc
    # the Robson River: milky glacier water coming out of the forest, narrow far and widening near
    rt = [(1130, 711), (1150, 722), (1200, 742), (1240, 768), (1250, 800), (1225, 846), (1230, 900), (1290, 960),
          (1360, H + 10)]
    rbm = [(1520, H + 10), (1420, 955), (1350, 896), (1330, 846), (1350, 798), (1318, 762), (1250, 736), (1166, 711)]
    s.p(smooth_path(rt + rbm, close=True), c["river"])
    hl = [(1170, 716), (1222, 742), (1262, 770), (1272, 800), (1252, 846), (1262, 900), (1322, 958), (1390, H + 10),
          (1420, H + 10), (1346, 956), (1290, 898), (1284, 846), (1300, 800), (1284, 766), (1240, 740), (1182, 716)]
    s.p(smooth_path(hl, close=True), c["river_hi"])
    # c16: the train runs on off-frame to the right over a low girder bridge where the river leaves the forest
    s.rect(1112, TY - 0.5, 76, 3.4, {"noon": "#3a3430", "night": "#12122a", "dusk": "#2a2228"}[mode])
    # (c12: willow clumps along the banks were tried and dropped: they read as loaves and overlapped the water)
    # fireweed drifts on the far meadow edge (c16: at the train's distance a 1.5 m plant is 2-3 px, so the drifts
    # are low magenta patches of small flecks, not spikes taller than the freight cars)
    rfw = random.Random(31)
    for (dx0, dy0, n) in [(560, 718, 26), (760, 720, 34), (960, 718, 20), (1450, 719, 24)]:
        for _ in range(n):
            x = dx0 + rfw.gauss(0, 34)
            y = dy0 + rfw.uniform(-2, 4)
            h = rfw.uniform(2.0, 3.6)
            s.p(path([(x - 1.1, y), (x - 0.5, y - h), (x + 0.5, y - h), (x + 1.1, y)]), c["fireweed"])
    # the visitor centre (ref-2) on the far meadow edge at the train's distance (c16: was 46 px tall beside 8 px
    # cars): 6 m to the ridge is about 10 px, 22 m long about 36 px, the same scale as the freight
    hx, hy = 250.0, 716.0
    s.p(path([(hx - 17, hy), (hx - 17, hy - 5), (hx + 17, hy - 5), (hx + 17, hy)]), c["hut"])
    s.p(path([(hx - 20, hy - 4.5), (hx - 9, hy - 10.5), (hx + 9, hy - 10.5), (hx + 20, hy - 4.5)]), c["hut_roof"])
    if mode != "noon":
        for k in range(4):
            s.rect(hx - 12 + k * 7, hy - 3.6, 2.6, 2.0, c["win"])
    # the split-rail fence along the lawn's edge, ~15-25 m out: a 1.2 m fence is (y - 700) * 0.75 px tall
    def gy(x):
        return 868 - x * 0.07
    posts = [-20 + 128 * k for k in range(6)]
    for rail in (0.42, 0.82):
        pts_top, pts_bot = [], []
        for x in (-20, posts[-1]):
            hgt = (gy(x) - 700) * 0.75
            pts_top.append((x, gy(x) - hgt * rail))
            pts_bot.append((x, gy(x) - hgt * rail + hgt * 0.08))
        s.p(path(pts_top + pts_bot[::-1]), c["rail"])
    for x in posts:
        hgt = (gy(x) - 700) * 0.75
        w = hgt * 0.07
        s.p(path([(x - w, gy(x)), (x - w, gy(x) - hgt), (x + w, gy(x) - hgt * 1.03), (x + w, gy(x))]), c["rail_sh"])
    # (c12: a near fireweed clump in the bottom-left corner was tried and dropped: spindly stems and twig leaves)
    # eve c4 (lead/taste: the meadow's lower half was empty): a small herd of elk (wapiti) on the meadow right of
    # the fence, sized by the fence's own rule (px/m = (y - 700) * 0.625), a bull with antlers, a cow, a calf
    ek = {"noon": ("#b08a5a", "#5a3a24", "#e6d6b0", "#dccca4"), "dusk": ("#8a6450", "#3e2a26", "#c8a890", "#c0a888"),
          "night": ("#22224a", "#16163a", "#2c2c58", "#3a3a68")}.get(mode, ("#b08a5a", "#5a3a24", "#e6d6b0", "#dccca4"))
    for (ex, ey, sz, flip, bull) in [(735, 790, 1.0, 1, True), (920, 808, 0.88, 1, False), (1125, 800, 0.6, -1, False)]:
        k = (ey - 700) * 0.625 * sz

        def P(pts, ex=ex, ey=ey, k=k, flip=flip):  # metres -> absolute design px (path() rounds to 0.1 px)
            return [(ex + flip * k * a, ey + k * b) for a, b in pts]
        s.p(path(P([(-1.2, 0.02), (1.05, 0.02), (0.95, 0.08), (-1.1, 0.08)])), ek[1], 'fill-opacity="0.3"')  # shadow
        for lx in (-0.95, -0.72, 0.72, 0.94):
            s.p(path(P([(lx - 0.07, -1.0), (lx + 0.07, -1.0), (lx + 0.05, 0.0), (lx - 0.05, 0.0)])), ek[1])
        s.p(path(P([(-1.2, -1.15), (-1.12, -1.55), (0.9, -1.66), (1.12, -1.0), (0.85, -0.74), (-0.95, -0.78)])), ek[0])
        s.p(path(P([(-1.2, -1.15), (-1.12, -1.53), (-0.88, -1.55), (-0.88, -0.86), (-1.02, -0.8)])), ek[2])  # pale rump
        s.p(path(P([(0.7, -1.58), (1.05, -1.66), (1.45, -2.12), (1.62, -2.02), (1.28, -1.18), (0.95, -1.0)])), ek[1])
        s.p(path(P([(1.4, -2.18), (1.98, -1.96), (1.98, -1.84), (1.5, -1.86)])), ek[1])
        if bull:
            for seg in ([(1.48, -2.16), (1.32, -2.62), (1.05, -2.98), (0.62, -3.15)], [(1.38, -2.5), (1.62, -2.72)],
                        [(1.2, -2.8), (1.38, -3.05)], [(0.95, -2.98), (1.02, -3.3)]):
                q = P(seg)
                s.add(f'<path d="M' + " L".join(f"{a:.1f},{b:.1f}" for a, b in q) + f'" stroke="{ek[3]}" '
                      f'stroke-width="{0.07 * k:.1f}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "robson", "dusk")
    print("mean s", sum(t) / len(t))
