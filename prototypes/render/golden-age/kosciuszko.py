"""Mount Kosciuszko from Kosciuszko Lookout (2,061 m), as a golden-age travel poster (Australian Railways /
Snowy Mountains posters of the 1930s), on galib + STYLE.md.

Run: export GA_OUT=$NIGHT/renders/golden-age; nice uv run --with numpy --with pillow --with skia-python python kosciuszko.py
References: references/kosciuszko/notes.md; ref-1 (the dome from the lookout, April: straw-gold snow grass, granite
boulders and tors, the walkway winding across the Snowy valley), ref-3 (the wider valley, Etheridge Ridge right),
ref-4 (spring drifts on the lee slopes), ref-5 (the steel mesh walkway, walkers), _culture/notes.md (snow gums with
ribbon bark, wombats, kangaroos, crimson rosellas; the Southern Cross).

Skyline: hand-traced from ref-1 (ref px mapped by the summit and one scale 1.9 in x; y x2.6 = the data projection's
own 1.5x vertical stretch, notes "Real sizes"), so the gentle dome still rises ~150 units over Rawson Pass. The
foreground is brought up and near (granite tors, snow grass, herbfield, the walkway) so the low summit is the hero.
Light from the left (noon sun in the north, behind-left of the camera looking NNW).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402

PEAK = "kosciuszko"
SX, SY = 1000.0, 300.0          # summit (62 % of the width)
REF_SUM = (545.0, 352.0)
KX, KY = 1.9, 2.15   # c5: was 2.6 (the stretch made the dome read as a pyramid); summit height kept
REF_DOME = [(40, 430), (100, 412), (150, 404), (200, 400), (260, 392), (330, 382), (400, 370), (450, 361), (500, 354), (545, 352), (590, 354),
            (630, 360), (670, 371), (710, 386), (750, 399), (790, 407), (840, 404), (900, 398), (960, 396), (1010, 398)]
DOME = [(SX + (x - REF_SUM[0]) * KX, SY + (y - REF_SUM[1]) * KY) for x, y in REF_DOME]


def interp(pts, x):
    if x <= pts[0][0]:
        return pts[0][1]
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        if xa <= x <= xb:
            t = (x - xa) / (xb - xa)
            return ya + (yb - ya) * (0.5 - 0.5 * math.cos(math.pi * t))
    return pts[-1][1]


def top(x):
    return interp(DOME, x)


# palettes: autumn straw-gold snow grass (meadow), grey-olive dome (hill), silver granite (granite/stone)
OVER = {
    "noon": dict(meadow=g.ramp_from("#98965e", spread=0.26), hill=g.ramp_from("#767a5a", spread=0.24), granite=g.ramp_from("#a8a8a4"),
                 far=g.ramp_from("#8c9ab8", n=3), broadleaf=g.ramp_from("#7c8a62"), earth=g.ramp_from("#7a6a58"),
                 water=g.ramp_from("#6a9ab8")),
    "night": dict(meadow=["#3a3c68", "#2c305a", "#22264c", "#181c40"], hill=["#5a6098", "#4a5088", "#3a4074", "#2c325e"],
                  granite=["#8a8ec4", "#6a6ea6", "#4c5086", "#363a6a"], far=["#767eb4", "#6a72a8", "#5e669c"],
                  broadleaf=["#2a3058", "#20264c", "#181c40", "#121634"], earth=["#3a3458", "#2c284a", "#221e3e", "#181634"],
                  water=["#7a84c0", "#4a5490", "#323a72", "#222858"]),
}
for k in ("dawn", "dusk"):
    OVER[k] = dict(meadow=g.ramp_from("#c49a5c", spread=0.26), hill=g.ramp_from("#806a64", spread=0.24), granite=g.ramp_from("#b8988c"),
                   broadleaf=g.ramp_from("#7a7058"), earth=g.ramp_from("#8a6050"), water=g.ramp_from("#8a8ab0"))


def tor(s, P, x, y, r, seed, lt):
    """A granite tor: two to four ROUNDED blocks stacked and leaning (woolsack weathering), each a soft lump in the
    shade ink with a lit cap toward the sun (ref-1, ref-5)."""
    q = random.Random(seed)
    n = q.randint(1, 3) if r > 12 else 1
    cy = y
    for k in range(n):
        rr = r * (1 - 0.18 * k) * q.uniform(0.85, 1.1)
        cx = x + q.uniform(-0.45, 0.45) * r
        ax, ay = rr * q.uniform(1.0, 1.7), rr * q.uniform(0.6, 1.05)
        # c5 (audit-c4: 'macarons'): each block its own seeded outline -- a blunt slab, a tilted lump or a rounded
        # wedge -- sunk into the heath (flat foot), never the same lens
        kind = q.choice(("slab", "lump", "wedge"))
        if kind == "slab":
            pts = [(cx - ax, cy), (cx - ax * 0.95, cy - ay * 0.75), (cx - ax * 0.4, cy - ay * q.uniform(0.9, 1.05)),
                   (cx + ax * 0.6, cy - ay * q.uniform(0.85, 1.0)), (cx + ax, cy - ay * 0.55), (cx + ax * 0.97, cy)]
        elif kind == "lump":
            pts = [(cx - ax * 0.9, cy), (cx - ax, cy - ay * 0.45), (cx - ax * 0.55, cy - ay * 0.95), (cx + ax * 0.1, cy - ay),
                   (cx + ax * 0.75, cy - ay * 0.7), (cx + ax, cy - ay * 0.2), (cx + ax * 0.85, cy)]
        else:
            sk = q.choice((-1, 1))
            pts = [(cx - ax, cy), (cx - ax * 0.8 * (1 if sk > 0 else 0.6), cy - ay * (0.5 if sk > 0 else 0.95)),
                   (cx + sk * ax * 0.2, cy - ay), (cx + ax * (0.8 if sk > 0 else 0.6), cy - ay * (0.95 if sk > 0 else 0.5)),
                   (cx + ax, cy)]
        block = g.smooth_path(pts)
        s.p(block, P.ink("granite", 2))
        lx = -1 if lt < 0 else 1
        bid = s.clip(block)
        s.add(f'<g clip-path="url(#{bid})">')
        # lit facet: the sun-side top plane, cut by one slanted terminator (not an oval highlight)
        s.p(g.path([(cx + lx * ax * 1.3, cy + ay * 0.1), (cx + lx * ax * 1.3, cy - ay * 1.4), (cx - lx * ax * q.uniform(0.0, 0.4), cy - ay * 1.4),
                    (cx + lx * ax * q.uniform(0.15, 0.4), cy - ay * 0.35), (cx + lx * ax * 0.55, cy + ay * 0.1)]), P.ink("granite", 1))
        s.p(g.path([(cx + lx * ax * 1.3, cy - ay * 0.6), (cx + lx * ax * 0.6, cy - ay * 1.4), (cx - lx * ax * 0.2, cy - ay * 1.4),
                    (cx + lx * ax * 0.3, cy - ay * 0.78)]), P.ink("granite", 0))
        s.add("</g>")
        cy -= ay * q.uniform(0.8, 0.92)


def snow_gum(s, P, x, yb, h, seed, night):
    """A snow gum (Eucalyptus pauciflora niphophila): a crooked, leaning trunk streaked with ribbon bark (cream,
    grey, olive, salmon) under a broken crown of grey-green leaf clumps, lit on the left."""
    q = random.Random(seed)
    w = h * 0.05
    pts = [(x, yb), (x - h * 0.06, yb - h * 0.3), (x + h * 0.05, yb - h * 0.55), (x - h * 0.08, yb - h * 0.78), (x - h * 0.05, yb - h * 0.95)]
    left = [(px - w * (1 - i * 0.15), py) for i, (px, py) in enumerate(pts)]
    right = [(px + w * (1 - i * 0.15), py) for i, (px, py) in enumerate(pts)][::-1]
    bark = [P.ink("wall", 0), P.ink("stone", 1), P.ink("earth", 0), P.ink("stone", 1)] if not night else \
        [P.ink("stone", 1), P.ink("stone", 2), P.ink("broadleaf", 1), P.ink("stone", 3)]
    s.p(g.smooth_path(left + right), bark[0])
    # ribbon bark (culture notes): the smooth cream trunk shedding in irregular patches of salmon, olive and grey,
    # each a long lens offset left or right of the axis, clipped to the trunk; the shade side a step darker
    tid = s.clip(g.smooth_path(left + right))
    s.add(f'<g clip-path="url(#{tid})">')
    s.p(g.path([(px + w * 0.2, py) for px, py in pts] + [(px + w * 1.5, py) for px, py in pts][::-1]), bark[1])
    cols = [bark[2], P.ink("broadleaf", 1), bark[1], bark[2], P.ink("broadleaf", 1)]
    for k, t in enumerate([0.08, 0.26, 0.42, 0.58, 0.72]):
        i = min(len(pts) - 2, int(t * (len(pts) - 1)))
        u = t * (len(pts) - 1) - i
        px = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u
        py = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u
        L = h * q.uniform(0.07, 0.12)
        off = (-0.5 if k % 2 else 0.45) * w
        s.p(g.smooth_path([(px + off, py), (px + off - w * 0.55, py - L * 0.5), (px + off, py - L), (px + off + w * 0.5, py - L * 0.45)]),
            cols[k])
    s.add("</g>")
    # two crooked limbs
    for (a, b, c_) in [((x + h * 0.05, yb - h * 0.55), (x + h * 0.28, yb - h * 0.72), (x + h * 0.36, yb - h * 0.8)),
                       ((x - h * 0.08, yb - h * 0.78), (x - h * 0.2, yb - h * 0.9), (x - h * 0.3, yb - h * 0.95))]:
        s.p(g.path([(a[0] - 9, a[1]), (b[0], b[1] - 7), (c_[0], c_[1] - 5), (c_[0], c_[1] + 5), (b[0], b[1] + 7), (a[0] + 9, a[1] + 14)]), bark[0])
    # the crown: broken clumps (shade under, lit top-left) at the limb ends and the leader
    for (cx, cy, rw) in [(x + h * 0.36, yb - h * 0.84, h * 0.2), (x - h * 0.3, yb - h * 0.99, h * 0.18),
                         (x - h * 0.05, yb - h * 1.0, h * 0.22), (x + h * 0.14, yb - h * 0.95, h * 0.16)]:
        rr = random.Random(int(cx))
        lobes = []
        for i in range(10):
            a = math.pi * 2 * i / 10
            rad = rw * rr.uniform(0.75, 1.0)
            lobes.append((cx + math.cos(a) * rad, cy + math.sin(a) * rad * 0.55))
        s.p(g.smooth_path(lobes), P.ink("broadleaf", 2))
        s.p(g.smooth_path([(cx - rw * 0.9, cy), (cx - rw * 0.6, cy - rw * 0.45), (cx + rw * 0.2, cy - rw * 0.55),
                           (cx + rw * 0.5, cy - rw * 0.3), (cx - rw * 0.1, cy - rw * 0.15)]), P.ink("broadleaf", 1))
    return q


def wombat(s, P, x, y, sz, facing=1):
    """A common wombat: a low rounded barrel, small head with round ears, stubby legs (poster scale)."""
    body, lit = P.ink("earth", 2), P.ink("earth", 1)
    f = facing
    s.p(g.smooth_path([(x - 20 * sz * f, y), (x - 22 * sz * f, y - 12 * sz), (x - 6 * sz * f, y - 20 * sz), (x + 12 * sz * f, y - 18 * sz),
                       (x + 24 * sz * f, y - 10 * sz), (x + 26 * sz * f, y - 2 * sz), (x + 18 * sz * f, y)]), body)
    s.p(g.smooth_path([(x - 14 * sz * f, y - 16 * sz), (x - 4 * sz * f, y - 20 * sz), (x + 10 * sz * f, y - 18 * sz),
                       (x - 2 * sz * f, y - 14 * sz)]), lit)
    s.circle(x + 22 * sz * f, y - 14 * sz, 3.6 * sz, body)   # ear
    s.circle(x + 26 * sz * f, y - 6 * sz, 3.4 * sz, P.ink("earth", 3))   # the broad dark nose
    for lx in (-14, -4, 10, 18):
        s.rect(x + lx * sz * f - 2.8 * sz, y - 5 * sz, 5.6 * sz, 7 * sz, P.ink("earth", 3))


def kangaroo(s, P, x, y, sz, facing=-1):
    """An eastern grey kangaroo resting upright: a big haunch, long flat hind foot forward, a thick tapering tail
    along the ground behind, slim chest, short forearms, a long-snouted head and tall ears (facing = +1 right)."""
    body, lit, dk = P.ink("stone", 2), P.ink("stone", 1), P.ink("stone", 3)
    f = facing

    def X(u):
        return x + u * sz * f
    # tail: thick at the haunch, tapering along the ground behind
    s.p(g.path([(X(-6), y - 10 * sz), (X(-40), y - 2 * sz), (X(-42), y), (X(-4), y)]), body)
    # haunch + body: wide at the bottom, slim chest, leaning forward
    s.p(g.smooth_path([(X(-14), y), (X(-16), y - 16 * sz), (X(-8), y - 32 * sz), (X(2), y - 46 * sz), (X(9), y - 48 * sz),
                       (X(10), y - 36 * sz), (X(6), y - 22 * sz), (X(12), y - 8 * sz), (X(10), y)]), body)
    s.p(g.smooth_path([(X(-10), y - 6 * sz), (X(-12), y - 18 * sz), (X(-4), y - 28 * sz), (X(0), y - 18 * sz), (X(-2), y - 6 * sz)]), lit)
    # long hind foot forward along the ground
    s.p(g.path([(X(-2), y), (X(22), y - 1 * sz), (X(22), y + 2.5 * sz), (X(-2), y + 2.5 * sz)]), dk)
    # short forearm hanging from the chest
    s.p(g.path([(X(7), y - 36 * sz), (X(10), y - 36 * sz), (X(14), y - 26 * sz), (X(11), y - 25 * sz)]), dk)
    # head with a long snout, and two tall ears
    s.p(g.smooth_path([(X(2), y - 46 * sz), (X(4), y - 54 * sz), (X(10), y - 56 * sz), (X(20), y - 52 * sz), (X(20), y - 49 * sz),
                       (X(10), y - 47 * sz)]), body)
    s.circle(X(21), y - 50.5 * sz, 1.6 * sz, dk)
    s.p(g.path([(X(4), y - 54 * sz), (X(1), y - 66 * sz), (X(7), y - 56 * sz)]), dk)
    s.p(g.path([(X(8), y - 56 * sz), (X(7), y - 67 * sz), (X(11), y - 56 * sz)]), dk)


def rosella(s, x, y, sz, facing=1, night=False):
    """A crimson rosella perched: crimson body, blue cheek and wing, long blue tail (accents >= ACCENT_D)."""
    red, blue = ("#c8282e", "#2a5ab8") if not night else ("#3a2040", "#20285a")
    f = facing
    s.p(g.smooth_path([(x - 6 * sz * f, y), (x - 8 * sz * f, y - 10 * sz), (x, y - 16 * sz), (x + 6 * sz * f, y - 12 * sz), (x + 4 * sz * f, y - 2 * sz)]), red)
    s.circle(x + 2 * sz * f, y - 16 * sz, 4.4 * sz, red)
    s.p(g.path([(x - 6 * sz * f, y - 8 * sz), (x + 2 * sz * f, y - 4 * sz), (x - 10 * sz * f, y + 12 * sz), (x - 13 * sz * f, y + 10 * sz)]), blue)
    s.circle(x + 3 * sz * f, y - 14 * sz, 1.8 * sz, blue)


def build(mode, W, H):
    P = g.palette(mode, **OVER[mode])
    night = P.night
    s = g.Svg(W, H)
    lt = -1 if P["light"] == "left" else 1
    g.sky(s, P, horizon=620)
    if night:
        g.night_sky(s, P, seed=23, n=200, ymax=480, moon_xy=(700, 150),
                    avoid=lambda x, y: math.hypot(x - 700, y - 150) < 100)
        # the Southern Cross with the Pointers (Alpha/Beta Centauri), upper right, outside the title box
        with g.mark(s, "southern-cross", "stars"):
            for (x, y, r) in [(1250, 92, 7.0), (1262, 196, 7.6), (1206, 140, 6.2), (1306, 132, 5.6), (1276, 158, 3.4),
                              (1110, 206, 7.4), (1160, 180, 6.2)]:
                s.circle(x, y, r, P["star"])
                s.p(f"M{x - r * 2.6},{y} L{x},{y - 1.3} L{x + r * 2.6},{y} L{x},{y + 1.3} Z "
                    f"M{x},{y - r * 2.6} L{x + 1.3},{y} L{x},{y + r * 2.6} L{x - 1.3},{y} Z", P["star"], 'fill-opacity="0.8"')
    else:
        # fast alpine cumulus behind the dome (ref-1): one big mass right of the summit, one small far left of it
        g.cloud(s, P, 1250, 250, 460, 120, 7, "cumulus-right", light=lt)
        g.cloud(s, P, 760, 205, 220, 54, 12, "cumulus-mid", light=lt, tone=1)

    # ---------------- far: the Main Range behind the left shoulder and Etheridge beyond Rawson Pass (silhouettes)
    far = [(x, 452 + 22 * math.sin(x / 170.0 + 1.2) + 10 * math.sin(x / 61.0)) for x in range(-20, 1640, 20)]
    s.p(g.path(far + [(1640, 700), (-20, 700)]), P.ink("far", 1))

    # ---------------- the hero dome: grey-olive heath and fine scree, lit on the left, one broad shade face on the right
    sky_line = [(x, top(x)) for x in range(int(DOME[0][0]), int(DOME[-1][0]) + 1, 4)]
    dome = sky_line + [(DOME[-1][0], 680), (DOME[0][0], 680)]
    s.p(g.path(dome), P.ink("hill", 1))
    cid = s.clip(g.path(dome))
    s.add(f'<g clip-path="url(#{cid})">')
    # lit western face (sun from the left): a broad plane from the skyline left of the summit down to the foot
    # c5 (audit-c4: 'a pyramid with a triangular lit face and a straight shade split'): soft broad planes whose
    # terminators are long curves following the dome's roundness
    def bez(p0, p1, p2, n=14):
        return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                 (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in [i / n for i in range(n + 1)]]
    s.p(g.path([(x, top(x) - 2) for x in range(int(DOME[0][0]), int(SX - 40), 6)] +
               bez((SX - 40, top(SX - 40) - 2), (SX - 70, SY + 200), (SX - 340, 600)) + [(DOME[0][0], 600)]), P.ink("hill", 0))
    # shade face on the right: from the summit's east shoulder, its terminator bowed out like the dome's flank
    s.p(g.path([(x, top(x) - 2) for x in range(int(SX + 40), int(SX + 384), 6)] + [(SX + 420, 600)] +
               bez((SX + 150, 600), (SX + 70, SY + 170), (SX + 40, top(SX + 40) - 2))), P.ink("hill", 2))
    # (c5: a mid-tone swell band across the lit face was tried and read as a stripe; the two curved planes suffice)
    # spring drifts on the lee (east) slope (ref-4): a shallow cornice mantle hung from the skyline right of the
    # summit with two blunt tongues down the hollows -- the purest white in the picture
    sn = P.ink("snow", 0)
    s.p(g.path([(SX + 60, top(SX + 60) - 1)] + [(x, top(x) - 1) for x in range(int(SX + 64), int(SX + 300), 6)] +
               [(SX + 300, top(SX + 300) + 6), (SX + 262, top(SX + 262) + 14), (SX + 246, top(SX + 246) + 34),
                (SX + 214, top(SX + 214) + 36), (SX + 200, top(SX + 200) + 14), (SX + 140, top(SX + 140) + 12),
                (SX + 126, top(SX + 126) + 28), (SX + 98, top(SX + 98) + 30), (SX + 86, top(SX + 86) + 10)]), sn)
    # the summit cairn-less top; tor bands on the left flank (rows of granite, uneven gaps)
    # (no tors on the far dome itself: at that distance they read as pasted dashes; its heath stays one calm plane)
    s.add("</g>")
    # the summit's own granite: a tor knot on the top and a lower one on each shoulder, standing on the skyline,
    # with the walkers who made it (ref-1, ref-5: the summit is a low granite crown, people on it all summer)
    for (x, r, sd) in [(SX - 18, 18, 61), (SX - 170, 15, 63), (SX + 26, 12, 65), (SX - 96, 11, 67)]:
        tor(s, P, x, top(x) + r * 0.45, r, sd, lt)
    if not night:
        with g.mark(s, "summit-walkers", "people"):
            for (x, h, c) in [(SX + 54, 15, "#c8402e"), (SX + 72, 14, "#2a6ab0"), (SX - 70, 14, "#e0a020")]:
                g.person(s, P, x, top(x) + 2, h, coat=c, light=lt)

    # ---------------- Etheridge Ridge right, beyond Rawson Pass: a rocky, nearer, lower ridge (lighter value step)
    eth = [(1340, 462), (1400, 452), (1470, 440), (1540, 446), (1620, 438)]
    s.p(g.smooth_path([(1300, 480)] + eth + [(1640, 700), (1300, 700)]), P.ink("hill", 1))
    s.p(g.smooth_path([(1400, 452), (1470, 440), (1540, 446), (1620, 438), (1620, 520), (1480, 500)]), P.ink("hill", 0))
    for (x, y, r, sd) in [(1420, 466, 8, 5), (1500, 452, 10, 6), (1580, 452, 8, 7)]:
        tor(s, P, x, y, r, sd, lt)

    # ---------------- the left shoulder (nearer, rocky, with tors), sloping down to the valley
    s.rect(-20, 640, 1680, 420, P.ink("meadow", 2))      # ground under every band (no sky gaps)
    sh = [(-20, 440), (120, 452), (260, 478), (400, 520), (520, 566), (640, 600)]
    s.p(g.smooth_path(sh + [(700, 700), (-20, 700)]), P.ink("meadow", 2))
    s.p(g.smooth_path([(-20, 446), (120, 458), (260, 484), (380, 520), (300, 560), (120, 540), (-20, 520)]), P.ink("meadow", 1))
    for (x, y, r, sd) in [(70, 456, 15, 11), (160, 466, 12, 12), (250, 486, 14, 13), (340, 508, 10, 14), (430, 534, 9, 15)]:
        tor(s, P, x, y, r, sd, lt)

    # ---------------- the Snowy River valley: a broad straw-gold bowl, a creek among bogs, boulders graded by distance
    val = [(560, 600), (800, 572), (1000, 560), (1200, 552), (1340, 530), (1640, 520)]
    s.p(g.smooth_path([(400, 640)] + val + [(1640, 760), (400, 760)]), P.ink("meadow", 1))
    s.p(g.smooth_path([(700, 640), (900, 612), (1100, 600), (1300, 580), (1640, 566), (1640, 760), (700, 760)]), P.ink("meadow", 0))
    # the young Snowy (c5, audit-c4: 'a ruled ribbon'): not seen as a stream from here -- a few broken glints of
    # water among the bog and boulders, each a short blunt lens
    with g.mark(s, "creek", "water"):
        for (cx, cy, ww) in [(660, 638, 34), (800, 630, 22), (930, 634, 40), (1090, 626, 26), (1210, 620, 30)]:
            s.p(g.smooth_path([(cx - ww, cy), (cx - ww * 0.4, cy - 3.2), (cx + ww * 0.5, cy - 2.6), (cx + ww, cy + 0.5),
                               (cx + ww * 0.3, cy + 3.4), (cx - ww * 0.5, cy + 3)]), P.ink("water", 1))
    for k, (x, y, r) in enumerate([(700, 624, 9), (1080, 604, 10), (1500, 566, 11)]):
        tor(s, P, x, y, r, 40 + k, lt)

    # ---------------- the walkway: one continuous ribbon from the frame foot across the valley toward Rawson Pass
    # and up the dome's right flank (the route); near = steel mesh on posts, far = a thin dark line
    route = [(720, 1040), (660, 930), (760, 836), (640, 760), (760, 700), (900, 664), (1080, 640), (1230, 600),
             (1320, 560), (1370, 500), (1330, 440), (SX + 200, top(SX + 200) + 6), (SX + 60, SY + 6)]
    steel = P.ink("slate", 2) if not night else P.ink("slate", 1)
    wpts = []
    for i in range(len(route) - 1):
        (xa, ya), (xb, yb) = route[i], route[i + 1]
        for t in range(6):
            u = t / 6
            wpts.append((xa + (xb - xa) * u, ya + (yb - ya) * u))
    wpts.append(route[-1])
    # far stretch: dark thin line above the valley floor (width by distance: 3 units far .. 60 near)
    left, right = [], []
    for (x, y) in wpts:
        w = max(1.6, (y - 430) * 0.075)
        left.append((x - w, y))
        right.append((x + w, y))
    s.p(g.smooth_path(left + right[::-1]), steel)
    # near: the steel mesh's lit rail and its posts (sun left)
    for (x, y), (xr, yr) in zip(left, right):
        if y > 760:
            s.rect(x - 1.5, y, 4, 12, P.ink("slate", 3))
    s.p(g.smooth_path([(x, y) for x, y in left if y > 700] + [(x + 6, y) for x, y in left if y > 700][::-1]), P.ink("slate", 0))

    # ---------------- the near plateau: brought up and near (frame the dome); granite tors, tussocks, herbfield
    near = [(x, 770 + 30 * math.sin(x / 240.0 + 0.5) + 10 * math.sin(x / 70.0)) for x in range(-20, 1641, 20)]
    s.p(g.smooth_path(near + [(1640, 1040), (-20, 1040)]), P.ink("meadow", 2))
    # redraw the walkway over the near ground (its near stretch lies on top of the grass)
    nl = [(x, y) for x, y in left if y > 740]
    nr = [(x, y) for x, y in right if y > 740]
    s.p(g.smooth_path(nl + nr[::-1]), steel)
    s.p(g.smooth_path(nl + [(x + 7, y) for x, y in nl][::-1]), P.ink("slate", 0))
    for (x, y) in nl[::2]:
        s.rect(x - 2, y, 4.5, 16, P.ink("slate", 3))
    # snow grass tussocks as broad low mounds (lit tops), never a speckle
    tg = random.Random(31)
    for k in range(16):
        x = tg.uniform(0, 1600)
        if 560 < x < 860:
            continue
        y = interp(near, x) + tg.uniform(30, 200)
        w = tg.uniform(40, 80) * (0.6 + (y - 780) / 400)
        s.p(g.smooth_path([(x - w, y), (x - w * 0.6, y - w * 0.32), (x, y - w * 0.42), (x + w * 0.6, y - w * 0.3), (x + w, y)]),
            P.ink("meadow", 1))
        s.p(g.smooth_path([(x - w * 0.7, y - w * 0.2), (x - w * 0.2, y - w * 0.4), (x + w * 0.2, y - w * 0.38), (x - w * 0.1, y - w * 0.22)]),
            P.ink("meadow", 0))
    # big near tors at the left and right foot
    for (x, y, r, sd) in [(150, 900, 58, 21), (330, 860, 34, 22), (1180, 880, 44, 33), (1320, 940, 64, 36)]:
        tor(s, P, x, y, r, sd, lt)
    # the alpine herbfield: billy buttons (yellow globes on stems) and silver snow daisies, in drifts by the path
    hf = random.Random(17)
    if not night:
        for k in range(22):
            x = hf.uniform(380, 1100)
            if 600 < x < 840:
                continue
            y = hf.uniform(880, 1000)
            if hf.random() < 0.5:
                s.rect(x - 1.3, y - 18, 2.6, 18, P.ink("meadow", 3))
                s.circle(x, y - 20, 4.6, "#f0c020")
            else:
                s.p(g.smooth_path([(x - 9, y), (x - 6, y - 6), (x + 6, y - 6), (x + 9, y)]), P.ink("stone", 0))
                s.circle(x, y - 9, 4.2, "#fbfaf4")
                s.circle(x, y - 9, 1.6, "#f0c020")

    # ---------------- life: walkers on the walkway, a wombat, a kangaroo, crimson rosellas, a wedge-tailed eagle
    if not night:
        with g.mark(s, "walkers", "people"):
            g.person(s, P, 700, 740, 30, coat="#c8402e", light=lt)
            g.person(s, P, 735, 746, 28, coat="#2a6ab0", light=lt)
            g.person(s, P, 1100, 640, 14, coat="#e0a020", light=lt)
            g.person(s, P, 1360, 512, 9, coat="#c8402e", light=lt)
        with g.mark(s, "wombat", "animals"):
            wombat(s, P, 470, 960, 1.5, facing=1)
        with g.mark(s, "kangaroo", "animals"):
            kangaroo(s, P, 1010, 930, 1.5, facing=-1)
        g.birds(s, P, [(840, 236), (884, 220)], s=14, name="eagles")
    # ---------------- framing at the right: a snow gum on the near slope (they grow just below; poster licence),
    # kept low at the right edge (c5, audit-c4: its crown covered the dome's right shoulder and the walkway's top):
    # the crown now stays below Etheridge's skyline and right of the walkway
    snow_gum(s, P, 1556, 1040, 380, 5, night)
    with g.mark(s, "rosellas", "birds"):
        rosella(s, 1446, 650, 1.3, facing=-1, night=night)
        rosella(s, 1540, 644, 1.2, facing=1, night=night)

    if night:
        # the lookout's lamp and walkers' torches on the walkway (it is walked at night for sunrise)
        g.headlamps(s, P, [(720, 744), (1100, 640), (1330, 470)])
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age first")
    g.render_set(build, PEAK, hours=("noon", "night"), wall_mode="noon", out=os.environ["GA_OUT"], layers=True)
