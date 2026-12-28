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
REF_SKY = [(130, 290), (200, 255), (270, 218), (320, 222), (360, 205), (400, 193), (430, 205), (470, 245), (490, 262),
           (530, 230), (560, 205), (600, 172), (640, 165), (670, 190), (710, 220), (740, 232), (765, 222), (790, 250),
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
    "noon": dict(sky=["#5a7aa8", "#8aa4c4", "#bccad8", "#dfe4e6"], rock=g.ramp_from("#4a4c58"),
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
        drapes = [(cx - r * 0.7, cy + r * 0.2)]
        for k in range(4):
            fx = cx - r * 0.7 + 1.4 * r * (k + 0.5) / 4
            tip = cy + r * (0.74 if k % 2 else 0.62)
            drapes += [(fx - r * 0.13, cy + r * 0.45), (fx - r * 0.09, tip), (fx + r * 0.09, tip), (fx + r * 0.13, cy + r * 0.45)]
        drapes.append((cx + r * 0.7, cy + r * 0.2))
        s.p(g.path(drapes), P.ink("stone", 1))
        s.p(g.smooth_path(lobes), P.ink("conifer", 1))
        s.p(g.smooth_path([(cx + lt * r * 0.9, cy), (cx + lt * r * 0.6, cy - r * 0.5), (cx - lt * r * 0.1, cy - r * 0.6),
                           (cx + lt * r * 0.2, cy - r * 0.2)]), P.ink("conifer", 0))


def lobelia(s, P, x, yb, h, lt):
    """A giant lobelia (L. wollastonii): a tall tapering column of overlapping blue-grey bracts, lit side left."""
    w = h * 0.13
    col, lit, dk = (("#6a86a0", "#9ab2c2", "#4a6078") if not P.night else ("#3a4a7a", "#56669a", "#283466"))
    if P.tod == "dawn":
        col, lit, dk = "#7a7a9a", "#a89aae", "#545474"
    s.p(g.smooth_path([(x - w, yb), (x - w * 1.05, yb - h * 0.5), (x - w * 0.6, yb - h * 0.9), (x, yb - h),
                       (x + w * 0.6, yb - h * 0.9), (x + w * 1.05, yb - h * 0.5), (x + w, yb)]), col)
    s.p(g.smooth_path([(x + lt * w, yb), (x + lt * w * 1.05, yb - h * 0.5), (x + lt * w * 0.6, yb - h * 0.9), (x, yb - h),
                       (x + lt * w * 0.2, yb - h * 0.5), (x + lt * w * 0.3, yb)]), lit)
    for k in range(3):   # three bract tiers as dark chevrons (each >= grain)
        yy = yb - h * (0.25 + 0.22 * k)
        ww = w * (1 - 0.15 * k)
        s.p(g.path([(x - ww, yy), (x, yy + ww * 0.6), (x + ww, yy), (x + ww, yy + 5), (x, yy + ww * 0.6 + 5), (x - ww, yy + 5)]), dk)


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
    tops = [(x + o * w * 1.05, fork - h * q.uniform(0.14, 0.26)) for o in offs]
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
        sw = w * 0.6
        s.p(g.path([(tx - sw, fork + 4), (tx + sw, fork + 4), (tx + sw * 0.9, ty + 4), (tx - sw * 0.9, ty + 4)]), shag)
        r = w * 1.25
        # upright cabbage rosette: taller than wide, leaf tips as a few blunt points on top
        s.p(g.path([(tx - r * 0.9, ty + r * 0.3), (tx - r * 1.0, ty - r * 0.5), (tx - r * 0.55, ty - r * 0.8), (tx - r * 0.35, ty - r * 1.25),
                    (tx, ty - r * 0.95), (tx + r * 0.35, ty - r * 1.3), (tx + r * 0.55, ty - r * 0.8), (tx + r * 1.0, ty - r * 0.5),
                    (tx + r * 0.9, ty + r * 0.3)]), ros)
        s.p(g.path([(tx + lt * r * 0.9, ty + r * 0.25), (tx + lt * r * 1.0, ty - r * 0.5), (tx + lt * r * 0.55, ty - r * 0.8),
                    (tx + lt * r * 0.35, ty - r * 1.2), (tx + lt * r * 0.1, ty - r * 0.5), (tx + lt * r * 0.2, ty + r * 0.2)]), roslit)


def tussock(s, P, x, y, w, lt):
    """A Carex mop-head tussock ('bigo'): a round dark pedestal under a straw-gold mop that hangs down its sides."""
    s.p(g.smooth_path([(x - w * 0.45, y), (x - w * 0.5, y - w * 0.35), (x + w * 0.5, y - w * 0.35), (x + w * 0.45, y)]), P.ink("meadow", 3))
    s.p(g.smooth_path([(x - w * 0.62, y - w * 0.2), (x - w * 0.5, y - w * 0.55), (x, y - w * 0.72), (x + w * 0.5, y - w * 0.55),
                       (x + w * 0.62, y - w * 0.2), (x, y - w * 0.36)]), P.ink("meadow", 1))
    s.p(g.smooth_path([(x + lt * w * 0.55, y - w * 0.3), (x + lt * w * 0.4, y - w * 0.58), (x, y - w * 0.7), (x + lt * w * 0.1, y - w * 0.5)]),
        P.ink("meadow", 0))


def build(mode, W, H):
    P = g.palette(mode, **OVER[mode])
    P.tod = mode
    night = P.night
    s = g.Svg(W, H)
    lt = -1 if P["light"] == "left" else 1
    g.sky(s, P, horizon=640)
    if night:
        g.night_sky(s, P, seed=41, n=180, ymax=420, moon_xy=(720, 130), avoid=lambda x, y: math.hypot(x - 720, y - 130) < 100)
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
    plateau = [(-20, 640), (60, 600), (200, 560), (330, 520), (470, 486), (600, 470), (640, 482), (560, 560),
               (430, 620), (300, 680), (150, 720), (-20, 740)]
    s.p(g.smooth_path(plateau), P.ink("snow", 0))
    s.p(g.smooth_path([(560, 560), (640, 482), (660, 500), (600, 580), (470, 640), (430, 620)]), P.ink("snow", 2))
    for (a, b) in [((120, 650), (360, 575)), ((240, 640), (470, 560))]:
        s.p(g.path([a, b, (b[0] + 10, b[1] + 8), (a[0] + 10, a[1] + 9)]), P.ink("snow", 1))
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
    # the Uganda flag at the hut: black-yellow-red, twice, clean horizontal stripes (no emblem at this size)
    with g.mark(s, "uganda-flag", "flags"):
        fx, fy = 360, 860
        s.rect(fx - 2, fy - 110, 4.5, 110, P.ink("wood", 3))
        cols = ["#1a1a1a", "#f2c200", "#d2232a", "#1a1a1a", "#f2c200", "#d2232a"] if not night else \
            ["#0e0e22", "#4a4458", "#3a2048", "#0e0e22", "#4a4458", "#3a2048"]
        for k, ccol in enumerate(cols):
            s.rect(fx + 2.5, fy - 110 + k * 6.4, 64, 6.4, ccol)

    # ---------------- the bog's life: mop tussocks, lobelia columns, groundsels, everlasting, porters
    tg = random.Random(5)
    for k in range(20):
        x = tg.uniform(380, 1500)
        y = tg.uniform(820, 930)
        if abs(x - (500 + (1040 - y) * 0.6)) < 60:
            continue
        tussock(s, P, x, y, 22 + (y - 800) * 0.25, lt)
    for (x, y, h) in [(760, 860, 70), (1010, 880, 96), (1130, 940, 140), (640, 950, 120), (1290, 900, 104)]:
        lobelia(s, P, x, y, h, lt)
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
