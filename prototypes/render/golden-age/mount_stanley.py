"""Mount Stanley (Margherita Peak, Rwenzori, Uganda/DRC) from John Matte Hut, as a golden-age travel poster (the
Uganda Railway / Imperial Airways Africa posters of the 1930s), on galib + STYLE.md.

Run: export GA_OUT=$NIGHT/renders/golden-age; nice uv run --with numpy --with pillow --with skia-python python mount_stanley.py
References: references/mount-stanley/notes.md; ref-1 (the massif from the hut at dawn: two rock crowns, the white
Stanley Plateau tilted between them, mist filling the valley head), ref-2/ref-4/ref-5 (Bigo Bog: mop-head tussocks,
lobelia columns, groundsels, the tea-brown Bujuku), ref-6 (moss-hung heather, the hut's green tin roofs),
_culture/notes.md (Uganda's black-yellow-red flag, Bakonzo porters, the Rwenzori turaco).

Skyline hand-traced from ref-1 (ref px mapped by the summit point and one scale 2.2). It is its own place, not Mount
Kenya: a broad toothed crown of black wet rock carrying a white ice plateau, mist banks, a bog of mop tussocks and
lobelia columns, walls of moss-hung giant heather. Clear only at dawn: dawn is drawn too. Light from the left.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402

PEAK = "mount-stanley"
SX, SY = 1000.0, 300.0
REF_SUM = (640.0, 165.0)
K = 2.2
# c5 (audit-c4: 'one smooth grey pyramid'): the crown traced as knobbly rock summits -- Alexandra's twin knobs at the
# left, then Albert / Margherita / Moebius as blunt towers split by notches (each tooth >= 15 design px wide)
REF_SKY = [(130, 290), (200, 255), (270, 218), (320, 222), (360, 205), (382, 197), (392, 186), (404, 196), (414, 189),
           (430, 205), (470, 245), (490, 262), (530, 230), (556, 210), (570, 196), (582, 202), (596, 176), (612, 184),
           (626, 170), (640, 165), (652, 176), (662, 171), (676, 194), (710, 220), (740, 232), (765, 222), (790, 250),
           (830, 262), (870, 258), (900, 268), (960, 285)]
SKY = [(SX + (x - REF_SUM[0]) * K, SY + (y - REF_SUM[1]) * K) for x, y in REF_SKY]


def top(x):
    if x <= SKY[0][0]:
        return SKY[0][1]
    for (xa, ya), (xb, yb) in zip(SKY, SKY[1:]):
        if xa <= x <= xb:
            return ya + (yb - ya) * (x - xa) / (xb - xa)
    return SKY[-1][1]


OVER = {
    "noon": dict(sky=["#5a7aa8", "#8aa4c4", "#bccad8", "#dfe4e6"], rock=g.ramp_from("#3a3c48"),
                 conifer=g.ramp_from("#2e4a34"), meadow=g.ramp_from("#a0a048", spread=0.3), earth=g.ramp_from("#8a6a3a"),
                 broadleaf=g.ramp_from("#4e6a3a"), water=g.ramp_from("#7a5a3a"), far=g.ramp_from("#7a8aa0", n=3),
                 cloud=["#f4f4f0", "#dcdfe2", "#b8bec8", "#98a0b0"], tin=g.ramp_from("#3a7a4a")),
    "dawn": dict(rock=g.ramp_from("#4e4458"), conifer=g.ramp_from("#2e3a3a"), meadow=g.ramp_from("#a08a58", spread=0.3),
                 earth=g.ramp_from("#8a5a40"), broadleaf=g.ramp_from("#4a5040"), water=g.ramp_from("#8a6a5a"),
                 tin=g.ramp_from("#3a6a4a")),
    "night": dict(rock=["#3a3e6e", "#2c3060", "#20244e", "#161a40"], conifer=["#1a2048", "#141a40", "#0e1434", "#0a0e2a"],
                  meadow=["#3a4070", "#2e3462", "#242a54", "#1a2046"], earth=["#2e2a50", "#242044", "#1a183a", "#121030"],
                  broadleaf=["#222a54", "#1a2048", "#14183c", "#0e1232"], water=["#5a64a0", "#3e4880", "#2c346a", "#1e2454"],
                  tin=["#2a3a5a", "#203050", "#182444", "#121c38"]),
}


def heather(s, P, x, yb, h, seed, lt):
    """Giant heather (Erica johnstonii): a crooked trunk forking into twisted limbs, each limb ending in a rounded
    clumped crown a step LIGHTER than the forest wall behind (so the tree stands off it), moss on the limbs' lit
    side, and pale beard lichen (Usnea) hanging under each crown in a few blunt drapes."""
    q = random.Random(seed)
    trunk, moss = P.ink("wood", 2), P.ink("broadleaf", 1)
    w = h * 0.045
    fork = (x + h * 0.04, yb - h * 0.45)
    s.p(g.smooth_path([(x - w * 1.5, yb), (x - w * 1.2, yb - h * 0.2), (fork[0] - w, fork[1]), (fork[0] + w, fork[1]),
                       (x + w * 0.9, yb - h * 0.2), (x + w * 1.3, yb)]), trunk)
    s.p(g.smooth_path([(x - w * 1.5, yb), (x - w * 1.2, yb - h * 0.2), (fork[0] - w, fork[1]), (fork[0] - w * 0.2, fork[1]),
                       (x - w * 0.4, yb - h * 0.2), (x - w * 0.5, yb)]), moss)
    crowns = [(x - h * 0.22, yb - h * 0.78, h * 0.2), (x + h * 0.2, yb - h * 0.86, h * 0.22), (x + h * 0.02, yb - h * 1.0, h * 0.17)]
    for (cx, cy, r) in crowns:   # twisted limbs from the fork to each crown
        mx = (fork[0] + cx) / 2 + (cy - fork[1]) * 0.15
        my = (fork[1] + cy) / 2
        s.p(g.smooth_path([(fork[0] - w * 0.8, fork[1] + 4), (mx - w * 0.6, my), (cx - w * 0.5, cy + r * 0.3),
                           (cx + w * 0.5, cy + r * 0.3), (mx + w * 0.6, my), (fork[0] + w * 0.8, fork[1] + 4)]), trunk)
    for (cx, cy, r) in crowns:
        lobes = [(cx + math.cos(a) * r * q.uniform(0.82, 1.0), cy + math.sin(a) * r * 0.62 * q.uniform(0.82, 1.0))
                 for a in [i * math.pi / 5 for i in range(10)]]
        # c5: moss/beard lichen as ragged tapering beards of varied length (audit-c4: 'tablecloth fringe')
        drapes = [(cx - r * 0.75, cy + r * 0.15)]
        nb = 5
        for k in range(nb):
            fx = cx - r * 0.7 + 1.4 * r * (k + 0.5) / nb
            tip = cy + r * q.uniform(0.6, 1.15)
            drapes += [(fx - r * 0.13, cy + r * 0.42), (fx - r * 0.02, tip), (fx + r * 0.06, tip - r * 0.08), (fx + r * 0.13, cy + r * 0.45)]
        drapes.append((cx + r * 0.75, cy + r * 0.15))
        s.p(g.path(drapes), P.ink("broadleaf", 0))   # c5: moss-green beards (pale stone read as icicles)
        s.p(g.smooth_path(lobes), P.ink("conifer", 1))
        s.p(g.smooth_path([(cx + lt * r * 0.9, cy), (cx + lt * r * 0.6, cy - r * 0.5), (cx - lt * r * 0.1, cy - r * 0.6),
                           (cx + lt * r * 0.2, cy - r * 0.2)]), P.ink("conifer", 0))


def lobelia(s, P, x, yb, h, lt, seed=0):
    """A giant lobelia (L. wollastonii): a tall furry column, lumpy-sided (seeded bulges, no stamped chevrons), lit
    side left, standing in a greener base rosette of strap leaves (c5, audit-c4: 'fir cones / rockets')."""
    q = random.Random(seed + 77)
    w = h * q.uniform(0.10, 0.14)
    col, lit, dk = (("#6a86a0", "#9ab2c2", "#4a6078") if not P.night else ("#3a4a7a", "#56669a", "#283466"))
    if P.tod == "dawn":
        col, lit, dk = "#7a7a9a", "#a89aae", "#545474"
    n = 5
    L, R = [], []
    for k in range(n + 1):
        t = k / n
        ww = w * (1.0 - 0.35 * t) * (1.0 + (0.12 if k % 2 else -0.04) * q.uniform(0.6, 1.4))
        yy = yb - h * 0.12 - h * 0.83 * t
        L.append((x - ww, yy))
        R.append((x + ww, yy))
    tipx = x + q.uniform(-0.25, 0.25) * w
    s.p(g.smooth_path(L + [(tipx, yb - h)] + R[::-1]), col)
    s.p(g.smooth_path(list(L if lt < 0 else R) +
                      [(tipx, yb - h), (x + lt * w * 0.15, yb - h * 0.5), (x + lt * w * 0.25, yb - h * 0.12)]), lit)
    # one dark shade seam on the far side (a single long plane, not chevrons)
    S = R if lt < 0 else L
    s.p(g.smooth_path(S + [(tipx, yb - h), (x - lt * w * 0.45, yb - h * 0.5), (x - lt * w * 0.55, yb - h * 0.12)]), dk)
    # the base rosette: broad strap leaves, broadleaf ramp (greener than the column)
    rw = w * 2.4
    s.p(g.path([(x - rw, yb), (x - rw * 0.8, yb - h * 0.1), (x - rw * 0.45, yb - h * 0.06), (x - rw * 0.3, yb - h * 0.17),
                (x, yb - h * 0.1), (x + rw * 0.3, yb - h * 0.17), (x + rw * 0.45, yb - h * 0.06), (x + rw * 0.8, yb - h * 0.1),
                (x + rw, yb)]), P.ink("broadleaf", 1))


def groundsel(s, P, x, yb, h, seed, lt):
    """A giant groundsel (Dendrosenecio adnivalis): a FAT shaggy column of dead leaves (one shape, ragged edges) that
    splits only near its top into 2-3 short upright stems, each crowned by an upright cabbage rosette about twice
    the stem width (a candelabra, not a Y-tree or an acacia; pixel set pitfall: never thin diagonal arms)."""
    q = random.Random(seed)
    stem, shag, ros, roslit = P.ink("earth", 1), P.ink("earth", 2), P.ink("broadleaf", 2), P.ink("broadleaf", 0)
    w = h * 0.13
    fork = yb - h * 0.62
    n = q.choice([2, 3])
    offs = [-1.0, 1.0] if n == 2 else [-1.25, 0.0, 1.25]
    tops = [(x + o * w * 1.7, fork - h * q.uniform(0.16, 0.28)) for o in offs]
    # the shaggy column with ragged sides (alternating notches, >= grain deep), widening a little to the ground
    left, right = [], []
    k = 0
    for yy in range(int(yb), int(fork) - 1, -14):
        jag = 3.5 if k % 2 else 0
        t = (yb - yy) / max(1, yb - fork)
        ww = w * (1.15 - 0.2 * t)
        left.append((x - ww - jag, yy))
        right.append((x + ww + jag, yy))
        k += 1
    s.p(g.path(left + [(x - w * 1.0, fork)] + [(x + w * 1.0, fork)] + right[::-1]), shag)
    # the lit side of the column (sun side), one long plane
    s.p(g.path([(x + lt * w * 1.1, yb), (x + lt * w * 0.95, fork), (x + lt * w * 0.35, fork), (x + lt * w * 0.4, yb)]), stem)
    for (tx, ty) in tops:
        sw = w * 0.5
        # candelabra branch: leaves the column at the fork, bends outward, then rises upright to its rosette
        bx = x + (tx - x) * 0.35
        s.p(g.smooth_path([(bx - sw * 1.2, fork + 10), (tx - sw, fork - 6), (tx - sw * 0.9, ty + 4), (tx + sw * 0.9, ty + 4),
                           (tx + sw, fork - 6), (bx + sw * 1.2, fork + 10)]), shag)
        r = w * 1.35
        # c5: a DOMED cabbage rosette (audit-c4: 'angular green flaps'): a rounded head wider than its branch, a skirt
        # of dead leaves hanging under it, lit cap on the sun side
        s.p(g.smooth_path([(tx - r * 0.8, ty + r * 0.55), (tx - r * 0.95, ty + r * 0.15), (tx - r * 0.8, ty - r * 0.35),
                           (tx - r * 0.35, ty - r * 0.62), (tx + r * 0.35, ty - r * 0.62), (tx + r * 0.8, ty - r * 0.35),
                           (tx + r * 0.95, ty + r * 0.15), (tx + r * 0.8, ty + r * 0.55), (tx, ty + r * 0.4)]), ros)
        s.p(g.smooth_path([(tx + lt * r * 0.85, ty + r * 0.1), (tx + lt * r * 0.7, ty - r * 0.38), (tx + lt * r * 0.2, ty - r * 0.58),
                           (tx - lt * r * 0.2, ty - r * 0.5), (tx + lt * r * 0.15, ty - r * 0.15)]), roslit)
        s.p(g.path([(tx - r * 0.7, ty + r * 0.5), (tx, ty + r * 0.36), (tx + r * 0.7, ty + r * 0.5), (tx + r * 0.45, ty + r * 0.85),
                    (tx, ty + r * 0.7), (tx - r * 0.45, ty + r * 0.85)]), shag)


def tussock(s, P, x, y, w, lt, seed=0):
    """A Carex mop-head tussock ('bigo'): a dark pedestal under a straw-gold fountain mop whose strands hang down its
    sides; c5: size, height and lean vary per seed (audit-c4: 'one mound stamped twelve times')."""
    q = random.Random(seed * 13 + 1)
    hk = q.uniform(0.75, 1.35)          # tall vs squat
    lean = q.uniform(-0.12, 0.12) * w
    s.p(g.smooth_path([(x - w * 0.42, y), (x - w * 0.48, y - w * 0.3 * hk), (x + w * 0.48, y - w * 0.3 * hk), (x + w * 0.42, y)]),
        P.ink("meadow", 3))
    sk = q.uniform(0.55, 0.72)
    s.p(g.smooth_path([(x - w * sk, y - w * 0.12 * hk), (x - w * 0.5, y - w * 0.55 * hk), (x + lean, y - w * 0.78 * hk),
                       (x + w * 0.5, y - w * 0.55 * hk), (x + w * sk, y - w * 0.12 * hk), (x + w * 0.2, y - w * 0.32 * hk),
                       (x, y - w * 0.22 * hk), (x - w * 0.2, y - w * 0.32 * hk)]), P.ink("meadow", 1))
    s.p(g.smooth_path([(x + lt * w * 0.55, y - w * 0.3 * hk), (x + lt * w * 0.4, y - w * 0.6 * hk), (x + lean, y - w * 0.76 * hk),
                       (x + lt * w * 0.1, y - w * 0.5 * hk)]), P.ink("meadow", 0))


def build(mode, W, H):
    P = g.palette(mode, **OVER[mode])
    P.tod = mode
    night = P.night
    s = g.Svg(W, H)
    lt = -1 if P["light"] == "left" else 1
    g.sky(s, P, horizon=640)
    if night:
        g.night_sky(s, P, seed=41, n=180, ymax=420, moon_xy=None, avoid=lambda x, y: math.hypot(x - 720, y - 130) < 100)
        # c5 (audit-c4: 'two stacked halo rings'): the crescent with ONE tight crisp halo disc of our own
        s.circle(720, 130, 34 * 1.15, P["moon"], 'fill-opacity="0.12"')
        g.moon(s, P, 720, 130, halo=False)
    elif False:   # dawn: the sun rises behind the camera (looking west), so no disc in view
        g.sun_disc(s, P, 1460, 520, 30)
    if not night:
        # a torn mist cloud drifting past the right shoulder (the Rwenzori are rarely clear for long)
        g.cloud(s, P, 1340, 250, 300, 56, 17, "shoulder-cloud", light=lt)

    # ---------------- the Stanley massif: black wet rock crowns (Alexandra left, Margherita right)
    rock = [(x, top(x)) for x in range(-20, 1641, 4)]
    s.p(g.path(rock + [(1640, 820), (-20, 820)]), P.ink("rock", 1))
    cid = s.clip(g.path(rock + [(1640, 820), (-20, 820)]))
    s.add(f'<g clip-path="url(#{cid})">')
    # lit faces toward the left (west-facing ribs catch the dawn light), shade faces right of each crest
    for (xa, xb) in [(186, 472), (912, 1000), (1154, 1275)]:
        s.p(g.path([(xa - 20, top(xa - 20) - 2)] + [(x, top(x) - 2) for x in range(int(xa), int(xb) + 1, 6)] +
                   [(xb - 30, 760), (xa - 160, 760)]), P.ink("rock", 0))
    # the Stanley Plateau: a broad white ice sheet tilted from below Alexandra's ridge down to the right, ending in
    # a blunt ice cliff over the mist; crevasse bands as calm wide steps in the snow shade ink
    # c5: no ruled crevasse stripes (audit: 'pasted ski slope'); the lower edge breaks into broad blunt ice lobes,
    # with dark rock islands rooted ON that edge (half under the ice) and one broad shade fold
    plateau = [(-20, 640), (60, 600), (200, 560), (330, 520), (470, 486), (600, 470), (640, 482), (600, 530), (575, 575),
               (540, 586), (500, 612), (455, 622), (420, 652), (370, 664), (330, 690), (270, 696), (230, 718),
               (170, 724), (120, 744), (60, 742), (-20, 756)]
    s.p(g.smooth_path(plateau), P.ink("snow", 0))
    s.p(g.smooth_path([(575, 575), (640, 482), (662, 504), (620, 572), (560, 618), (500, 612), (540, 586)]), P.ink("snow", 2))
    s.p(g.smooth_path([(250, 610), (420, 548), (520, 520), (470, 560), (330, 610), (230, 650)]), P.ink("snow", 1))
    for (rx, ry, rw, rh) in [(398, 652, 46, 26), (196, 718, 40, 22)]:
        s.p(g.path([(rx - rw / 2, ry + rh * 0.5), (rx - rw * 0.3, ry - rh * 0.4), (rx + rw * 0.05, ry - rh * 0.6),
                    (rx + rw * 0.45, ry - rh * 0.1), (rx + rw / 2, ry + rh * 0.5)]), P.ink("rock", 2))
        s.p(g.path([(rx - rw / 2, ry + rh * 0.5), (rx - rw * 0.3, ry - rh * 0.4), (rx + rw * 0.05, ry - rh * 0.6),
                    (rx - rw * 0.05, ry + rh * 0.5)]), P.ink("rock", 0))
    # Margherita's glacier: a hanging ice tongue under the summit, blunt foot, with its shade side right
    # rime mantles on the crests: thin calm caps hung from the skyline (rime 'cauliflowers' read as one white rim)
    g.snow_cap(s, top, 230, 480, lambda x: 16 + 10 * math.sin(x / 40.0) ** 2, P.ink("snow", 0), seed=5, tongue=(6, 16), width=(30, 60))
    mcap = g.snow_cap(s, top, 880, 1190, lambda x: 20 + 80 * math.exp(-((x - SX) / 80.0) ** 2), P.ink("snow", 0), seed=6,
               tongue=(6, 18), width=(30, 60))
    # Margherita's ice: the cap's east half in snow shade (one broad face from the summit, clipped to the cap)
    mid_ = s.clip(g.path(mcap))
    s.add(f'<g clip-path="url(#{mid_})">')
    s.p(g.path([(SX + 4, SY - 4), (SX + 240, top(SX + 240) - 4), (SX + 240, SY + 200), (SX + 60, SY + 200)]), P.ink("snow", 2))
    s.add("</g>")
    s.add("</g>")

    # ---------------- mist: the Rwenzori's torn cloud bank across the massif's foot, edge to edge (marked)
    g.belt(s, P, 700, h=50, seed=9, light=lt, fill_to=820, name="mist-belt", tiers=2)
    # the far valley floor under the mist (upper Bigo, its heather edge a step lighter than the near walls), so the
    # belt's filled body never shows as a flat grey 'lake' between the cloud and the bog
    vf = [(380, 820), (470, 750)] + [(x, 726 + 5 * math.sin(x / 23.0) + 3 * math.sin(x / 9.0)) for x in range(520, 1181, 12)] + \
        [(1210, 750), (1300, 820)]
    s.p(g.path(vf), P.ink("conifer", 1))

    # ---------------- the valley walls: Mount Baker (left) and Mount Speke (right), drowned in heather forest
    baker = [(-20, 470), (120, 500), (260, 560), (420, 650), (560, 740), (700, 800)]
    speke = [(1640, 500), (1500, 540), (1380, 610), (1260, 690), (1120, 760), (980, 800)]
    for wall, edge_x0, edge_x1, sd in [(baker, -20, 700, 3), (speke, 980, 1640, 4)]:
        s.p(g.smooth_path(wall + [(wall[-1][0], 1040), (wall[0][0], 1040)]), P.ink("conifer", 2))
    # the walls' crown edges: rounded heather clumps (ragged tops, lit on the left)
    cr = random.Random(12)
    for wall in (baker, speke):
        xs = sorted(p[0] for p in wall)
        x = xs[0]
        while x < xs[-1]:
            y = None
            for (xa, ya), (xb, yb) in zip(sorted(wall), sorted(wall)[1:]):
                if xa <= x <= xb:
                    y = ya + (yb - ya) * (x - xa) / (xb - xa)
            r = cr.uniform(16, 26)
            if y is not None:
                s.p(g.smooth_path([(x - r, y + 6), (x - r * 0.8, y - r * 0.4), (x, y - r * 0.6), (x + r * 0.8, y - r * 0.4), (x + r, y + 6)]),
                    P.ink("conifer", 2))
                s.p(g.smooth_path([(x - r * 0.8, y - r * 0.2), (x - r * 0.4, y - r * 0.55), (x + r * 0.1, y - r * 0.55), (x - r * 0.2, y - r * 0.2)]),
                    P.ink("conifer", 1))
            x += r * cr.uniform(1.4, 2.2)
    # a lower mist bank along Speke's flank (marked)

    # ---------------- Bigo Bog: the open valley floor (yellow-green, gold in sun), the Bujuku winding through it
    bog = [(x, 790 + 10 * math.sin(x / 130.0)) for x in range(-20, 1641, 20)]
    s.p(g.smooth_path(bog + [(1640, 1040), (-20, 1040)]), P.ink("meadow", 2))
    s.p(g.smooth_path([(380, 800), (700, 796), (1000, 800), (1260, 796), (1200, 860), (800, 880), (400, 860)]), P.ink("meadow", 1))
    with g.mark(s, "bujuku", "water"):
        rv = [(560, 808), (700, 822), (640, 846), (820, 866), (700, 900), (900, 930), (760, 980), (880, 1040)]
        lw = [(x - 2 - (y - 800) * 0.05, y) for x, y in rv]
        rw = [(x + 2 + (y - 800) * 0.05, y) for x, y in rv]
        s.p(g.smooth_path(lw + rw[::-1]), P.ink("far", 0))
    # the boardwalk across the bog (planks as one pale band with posts), toward the valley head
    bw = [(300, 1040), (380, 960), (470, 900), (560, 856), (660, 826)]
    lb = [(x - (y - 800) * 0.09 - 2, y) for x, y in bw]
    rb = [(x + (y - 800) * 0.09 + 2, y) for x, y in bw]
    s.p(g.smooth_path(lb + rb[::-1]), P.ink("wood", 0) if not night else P.ink("wood", 0))

    # ---------------- John Matte Hut: small wooden cabins with green corrugated-iron roofs at the heather's edge
    def cabin(x, y, w):
        h = w * 0.45
        s.rect(x, y - h, w * 0.3, h, P.ink("wood", 2))
        s.rect(x + w * 0.3, y - h, w * 0.7, h, P.ink("wood", 1))
        s.p(g.path([(x - 4, y - h), (x + w + 4, y - h), (x + w * 0.65, y - h - w * 0.32), (x + w * 0.35, y - h - w * 0.32)]), P.ink("tin", 1))
        s.p(g.path([(x - 4, y - h), (x + w * 0.35, y - h - w * 0.32), (x + w * 0.42, y - h)]), P.ink("tin", 2))
        lights = []
        for k in range(2):
            wx = x + w * (0.42 + 0.28 * k)
            if night:
                s.rect(wx, y - h * 0.65, w * 0.14, h * 0.3, P["win"])
                lights.append((wx, y - h * 0.5))
            else:
                s.rect(wx, y - h * 0.65, w * 0.14, h * 0.3, P.ink("wood", 3))
        return lights
    lights = cabin(190, 846, 70) + cabin(280, 858, 56)
    # the Uganda flag at the hut: black-yellow-red, twice, with the white centre disc (c5: a third of the hut's width)
    with g.mark(s, "uganda-flag", "flags"):
        fx, fy = 350, 852
        fw, fh = 34, 24
        s.rect(fx - 2, fy - 80, 4.5, 80, P.ink("wood", 3))
        cols = ["#1a1a1a", "#f2c200", "#d2232a", "#1a1a1a", "#f2c200", "#d2232a"] if not night else \
            ["#0e0e22", "#4a4458", "#3a2048", "#0e0e22", "#4a4458", "#3a2048"]
        for k, ccol in enumerate(cols):
            s.rect(fx + 2.5, fy - 80 + k * fh / 6, fw, fh / 6 + 0.3, ccol)
        s.circle(fx + 2.5 + fw / 2, fy - 80 + fh / 2, 6, "#f4f2ea" if not night else "#5a5a78")

    # ---------------- the bog's life: mop tussocks, lobelia columns, groundsels, everlasting, porters
    tg = random.Random(5)
    tus = []
    for k in range(30):
        x = tg.uniform(380, 1500)
        y = tg.uniform(818, 940)
        if abs(x - (500 + (1040 - y) * 0.6)) < 60:
            continue
        tus.append((y, x, (22 + (y - 800) * 0.25) * tg.uniform(0.7, 1.35), k))
    for (y, x, w, k) in sorted(tus):   # far to near, so nearer mops overlap farther ones
        tussock(s, P, x, y, w, lt, seed=k)
    for k, (x, y, h) in enumerate([(760, 860, 62), (1010, 880, 104), (1130, 940, 150), (640, 950, 112), (1290, 900, 86)]):
        lobelia(s, P, x, y, h, lt, seed=k)
    for (x, y, h, sd) in [(1220, 850, 150, 1), (1420, 880, 220, 2), (900, 840, 110, 3)]:
        groundsel(s, P, x, y, h, sd, lt)
    # everlasting (Helichrysum): silver-white rounded bushes in drifts
    for (x, y, w) in [(560, 930, 50), (1060, 930, 60), (1360, 950, 56), (300, 960, 60)]:
        s.p(g.smooth_path([(x - w / 2, y), (x - w * 0.4, y - w * 0.32), (x, y - w * 0.44), (x + w * 0.4, y - w * 0.32), (x + w / 2, y)]),
            P.ink("stone", 1))
        s.p(g.smooth_path([(x - w * 0.4, y - w * 0.2), (x - w * 0.2, y - w * 0.4), (x + w * 0.1, y - w * 0.4), (x - w * 0.1, y - w * 0.2)]),
            P.ink("stone", 0))
    if not night:
        with g.mark(s, "porters", "people"):
            g.person(s, P, 470, 902, 40, coat="#d0a020", light=lt)     # Bakonzo porter with a load
            s.rect(462, 860, 16, 12, P.ink("earth", 1))
            g.person(s, P, 545, 862, 30, coat="#c83a2e", light=lt)
        g.birds(s, P, [(1180, 380), (1214, 368)], s=12, name="ravens")
    # ---------------- framing at the left: giant heather hung with moss and beard lichen (crowns below the title box)
    heather(s, P, 120, 1040, 400, 3, lt)
    heather(s, P, 1510, 1040, 360, 8, lt)
    # a Rwenzori turaco in the left heather (green body, red flight feathers)
    with g.mark(s, "turaco", "birds"):
        tx_, ty_ = 150, 640
        body = "#2a8a4a" if not night else "#1a2a4a"
        s.p(g.smooth_path([(tx_ - 14, ty_), (tx_ - 6, ty_ - 14), (tx_ + 10, ty_ - 12), (tx_ + 14, ty_ - 2), (tx_ + 2, ty_ + 6)]), body)
        s.circle(tx_ + 12, ty_ - 14, 6, body)
        s.p(g.path([(tx_ - 6, ty_ - 6), (tx_ + 8, ty_ - 6), (tx_ - 14, ty_ + 22), (tx_ - 20, ty_ + 18)]), "#c8282e" if not night else "#2a1a3a")
    if night:
        with g.mark(s, "hut-lamps", "lights"):
            for (x, y) in lights:
                g.lamp(s, P, x + 4, y)
        # climbers' headlamps on the Stanley Plateau (they leave Elena hut at 2-3 a.m. for Margherita)
        g.headlamps(s, P, [(420, 560), (470, 548), (520, 536)])
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age first")
    g.render_set(build, PEAK, hours=("noon", "night", "dawn"), wall_mode="dawn", layers=True)
