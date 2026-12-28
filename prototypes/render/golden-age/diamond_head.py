"""Diamond Head (Le'ahi) from Waikiki Beach, as a golden-age travel poster (Matson / Pan Am Hawaii posters).

Run: GA_OUT=... nice uv run --with numpy --with pillow --with skia-python python diamond_head.py
References: references/diamond-head/notes.md, ref-1 (afternoon: Kuhio hotels left, cone, Gold Coast right),
ref-2 (telephoto in December: the level rim with its rust tuff cliffs, the raised seaward summit, green flanks cut
by radial gullies, a row of Kapiolani Park palms at the foot), ref-3/ref-4 (towers, beach catamarans), and
_culture/notes.md (turquoise, coral pink, palm green, tuff tan; outrigger canoes, surfers, longboards, umbrellas).

Skyline: hand-traced from ref-2 (ref px mapped by the summit point and one scale, 1.5), because the data ridge is
stretched 1.35x vertically (pxPerDegY 58 vs pxPerDegX 43) and has no rim cliff break. Light from the right
(afternoon sun from the south-west, behind and right of the camera): gully walls facing left are in shade.

Moving elements are grouped with ids `motion-*` (clouds, surf, boats, surfers, glints, lights, stars, beam).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
from poster import Svg, path, smooth_path, stars, cloud_mass, moon_path  # noqa: E402
import galib as g  # noqa: E402  (STYLE.md: render_set, motion marks, title box)
GL = g


def mk(s, name, group):
    """Open a galib motion mark (same delimiters as galib.mark) so split_layers can cut the group out."""
    assert group in g.MOTION_GROUPS, group
    if not hasattr(s, "marks"):
        s.marks = []
    s.marks.append((name, group))
    s.add(f'<!--mark:{name}:{group}--><g id="m-{name}" data-motion="{group}">')


def mk_end(s, name):
    s.add(f'</g><!--/mark:{name}-->')

PEAK = "diamond-head"
SHORE = 600.0      # far shoreline (data horizon 605)
BEACH = 868.0      # wet-sand edge of the near beach
S = 1.5            # ref-2 px -> design px
SX, SY = 1000.0, 300.0   # summit in design px (62% of the width)
REF_SUM = (640.0, 101.0)

# ref-2 skyline (960 px wide image): cliff end at left, the near-level rim rising to Le'ahi, the long seaward slope
REF_SKY = [(140, 152), (168, 146), (205, 140), (262, 137), (300, 141), (345, 146), (392, 149), (432, 146),
           (470, 140), (505, 131), (540, 122), (575, 113), (607, 104), (628, 100), (648, 101), (668, 106),
           (690, 128), (712, 160), (745, 180), (790, 200), (850, 226), (905, 248), (960, 266), (1030, 290),
           (1100, 316)]


def T(p):
    return (SX + (p[0] - REF_SUM[0]) * S, SY + (p[1] - REF_SUM[1]) * S)


SKY = [T(p) for p in REF_SKY]


def sky_y(x):
    if x <= SKY[0][0]:
        return SKY[0][1]
    for (xa, ya), (xb, yb) in zip(SKY, SKY[1:]):
        if xa <= x <= xb:
            return ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
    return SKY[-1][1]


PAL = {
    "noon": dict(
        sky=[(0, "#2a78c8"), (0.55, "#62a8de"), (1, "#c9e6ee")],
        cloud=("#ffffff", "#c6d6e6"),
        cliff="#c0643e", cliff_sh="#8e4632", cliff_hi="#d98a58",
        flank="#5f9a4a", flank_lit="#7cb456", gully="#3e7040", gully2="#2f5a38", shoulder="#4f8a46",
        haze="#9cc4b8",
        bld="#f1e6cc", bld_sh="#cdb994", bal="#dccfae", roof="#f8f2e2", condo="#e9e2d0", condo_sh="#c2b8a2",
        palm="#2c5a34", palm_lit="#4a7e3c", trunk="#7a6248", dome="#355f36", dome_lit="#4f7a3e",
        sea=[(0, "#1a6aa8"), (0.18, "#1f8db4"), (0.55, "#2cb3b8"), (1, "#7fdccc")],
        reef="#2a8a8e", surf="#ffffff", sand="#f3e2b8", sand2="#e6cf9c", wet="#d6c49c",
        ink="#24323a", skin="#9a5a3a", win=None,
        canoe="#c8432e", canoe2="#f2ead6", sail=("#f6f0e2", "#d8402e"), umb=("#e05a4a", "#f6f0e2", "#2ea0a0"),
        hib="#d8302a", hib_leaf="#2f6a38", near_palm="#24482c", near_lit="#3c6a34", near_trunk="#6a5038"),
    "night": dict(
        sky=[(0, "#060a24"), (0.55, "#18205a"), (1, "#3a3a7e")],
        cloud=("#6a70aa", "#363c78"),
        cliff="#8a88c8", cliff_sh="#56528e", cliff_hi="#b0aee0",
        flank="#1e3c4e", flank_lit="#2e5a6a", gully="#122a3a", gully2="#0e2030", shoulder="#18344a",
        haze="#2a3264",
        bld="#262a5c", bld_sh="#181c46", bal="#24264f", roof="#3e4276", condo="#2c3060", condo_sh="#1c1e48",
        palm="#080c20", palm_lit="#121838", trunk="#0c1026", dome="#0e1434", dome_lit="#1a2450",
        sea=[(0, "#0c1440"), (0.4, "#14245e"), (1, "#22407a")],
        reef="#0e1a48", surf="#a0a8dc", sand="#a090b0", sand2="#7a6c94", wet="#4e5084",
        ink="#0a0c20", skin="#0a0c20", win="#ffcf6a",
        canoe="#2a1c34", canoe2="#3a3a64", sail=("#4a4c80", "#2a2c58"), umb=("#2c2c56", "#3a3a68", "#24284e"),
        hib="#3a1c3a", hib_leaf="#0c1430", near_palm="#050816", near_lit="#0c1230", near_trunk="#080a1c"),
    "dusk": dict(
        sky=[(0, "#3a4c9a"), (0.45, "#8a7ab8"), (0.8, "#f0a898"), (1, "#f8d29c")],
        cloud=("#ffe0c8", "#c89aac"),
        cliff="#e0804a", cliff_sh="#a85240", cliff_hi="#f4a868",
        flank="#8a9a4e", flank_lit="#b4b05a", gully="#5a6a46", gully2="#4a5842", shoulder="#76864a",
        haze="#c8a8a8",
        bld="#f8d6a8", bld_sh="#c89a88", bal="#e8c098", roof="#ffe8c8", condo="#f4d0a8", condo_sh="#c49a8c",
        palm="#3a4a3a", palm_lit="#6a7040", trunk="#6a5040", dome="#3e4c3c", dome_lit="#5e6a44",
        sea=[(0, "#4a5aa0"), (0.3, "#5a8ab0"), (0.7, "#7ab0b4"), (1, "#c8c8b0")],
        reef="#5a7a9a", surf="#fff0e0", sand="#f4d2a8", sand2="#e4b88c", wet="#c8a898",
        ink="#2a2030", skin="#6a3a2a", win="#ffd27a",
        canoe="#c04a3a", canoe2="#f4dcc4", sail=("#fff0e0", "#d04a3a"), umb=("#d85a4a", "#fbe8d4", "#3a9a9a"),
        hib="#d03a30", hib_leaf="#3a5a3a", near_palm="#2a2a30", near_lit="#4a4038", near_trunk="#4a3a34"),
}


# ------------------------------------------------------------------ motifs
def palm(s, x, yb, h, lean, c, rng, trunk=None, frond=None, lit=None, n=8, w=None, feather=False):
    """A coconut palm: a curved tapering trunk and drooping fronds (each a thin crescent)."""
    trunk = trunk or c["trunk"]
    frond = frond or c["palm"]
    w = w or max(2.2, h * 0.055)
    tx, ty = x + lean, yb - h
    cx_, cy_ = x + lean * 0.2, yb - h * 0.55
    s.p(f"M{x - w:.1f},{yb:.1f} Q{cx_ - w * 0.8:.1f},{cy_:.1f} {tx - w * 0.5:.1f},{ty:.1f} "
        f"L{tx + w * 0.5:.1f},{ty:.1f} Q{cx_ + w * 0.8:.1f},{cy_:.1f} {x + w:.1f},{yb:.1f} Z", trunk)
    L = h * 0.42
    for k in range(n):
        a = math.pi * (k / (n - 1)) + rng.uniform(-0.15, 0.15)   # 0 (right) .. pi (left)
        dx = -math.cos(a) * L * rng.uniform(0.8, 1.1)
        up = math.sin(a)
        dy = -up * L * 0.35 + L * 0.55 * (1 - up) + L * 0.15
        ex, ey = tx + dx, ty + dy
        mx, my = tx + dx * 0.5, ty + dy * 0.2 - L * 0.25 * up - L * 0.12
        nw = L * (0.11 if feather else 0.16)
        col = lit if (lit and dx > 0) else frond
        if feather:
            # a feathered frond: the rachis as a quadratic curve, a thin upper edge and a lower edge cut into
            # drooping leaflets (deep / shallow alternating), so the frond reads as a palm leaf, not a blade
            top_, bot_ = [], []
            m = 16
            for j in range(m + 1):
                t = j / m
                px_ = (1 - t) ** 2 * tx + 2 * (1 - t) * t * mx + t * t * ex
                py_ = (1 - t) ** 2 * ty + 2 * (1 - t) * t * my + t * t * ey
                ddx = 2 * (1 - t) * (mx - tx) + 2 * t * (ex - mx)
                ddy = 2 * (1 - t) * (my - ty) + 2 * t * (ey - my)
                ln_ = math.hypot(ddx, ddy) or 1
                nx_, ny_ = -ddy / ln_, ddx / ln_
                if ny_ < 0:
                    nx_, ny_ = -nx_, -ny_
                env = math.sin(math.pi * min(1.0, t * 1.05)) ** 0.6
                top_.append((px_ - nx_ * nw * 0.22 * env, py_ - ny_ * nw * 0.22 * env))
                deep = (3.4 if j % 2 else 0.6) * nw * 0.6 * env
                bot_.append((px_ + nx_ * deep + ddx / ln_ * nw * 1.1 * (j % 2), py_ + ny_ * deep + ddy / ln_ * nw * 1.1 * (j % 2)))
            s.p(path(top_ + bot_[::-1]), col)
            continue
        s.p(f"M{tx:.1f},{ty:.1f} Q{mx:.1f},{my - nw:.1f} {ex:.1f},{ey:.1f} Q{mx:.1f},{my + nw:.1f} {tx:.1f},{ty + 1:.1f} Z", col)
    # the crown hub: in the frond ink for small palms, so all fronds join into one shape (no split slivers)
    s.circle(tx, ty + 1, max(1.0, w * 1.1), trunk) if feather else s.circle(tx, ty + 1, max(2.4, w * 1.4), frond)


def tower(s, x, w, top, base, c, rng, night, side=0.26, floor=11.0, pink=False):
    """A beachfront hotel slab as flat facades: a lit front, a shaded side to the left (sun from the right),
    balcony bands as quiet stripes one step off the face, a pale roof cap; lit windows at night."""
    sw = w * side
    face = c["bld"] if not pink else ("#f2b8b0" if not night else "#3a2c5a")
    s.rect(x, top, sw, base - top, c["bld_sh"])
    s.rect(x + sw, top, w - sw, base - top, face)
    s.rect(x - 1, top - 4, w + 2, 4, c["roof"])
    y = top + 6
    while y < base - 4:
        if night:
            # lit rooms in runs along each floor, 60-80% of them
            xx = x + sw + 3
            while xx < x + w - 4:
                ln = rng.uniform(4, 12)
                if rng.random() < 0.7:
                    s.rect(xx, y, min(ln, x + w - 3 - xx), 2.4, c["win"], f'fill-opacity="{rng.uniform(0.7, 1):.2f}"')
                xx += ln + 2.5
            if rng.random() < 0.4:
                s.rect(x + 2, y, sw - 4, 2.4, c["win"], 'fill-opacity="0.5"')
        elif y < base - 78:  # balcony bands on the tower only; the podium behind the palms stays one flat plane
            s.rect(x + sw + 2, y, w - sw - 4, 3.6, c["bal"])
        y += floor


# ------------------------------------------------------------------ scene
def build(mode, W, H):
    c = PAL[mode]
    night = mode == "night"
    s = Svg(W, H)
    s.rect(0, 0, W, SHORE + 2, s.vgrad(c["sky"], 0, SHORE))
    if night:
        moon = (1350, 150)
        mk(s, "stars", "stars")
        stars(s, random.Random(31), 300, 470, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 80 or GL.in_title(x, y))
        mk_end(s, "stars")
        s.circle(*moon, 130, s.rgrad([(0, "#c9c3ef", 0.35), (1, "#c9c3ef", 0)], *moon, 130))
        s.circle(*moon, 40, "#fbf3d6")
    if mode == "dusk":
        s.circle(1500, 470, 200, s.rgrad([(0, "#fff2c8", 0.6), (1, "#fff2c8", 0)], 1500, 470, 200))

    # trade-wind cumulus low over the sea at the right, behind the seaward shoulder (calm sky upper left)
    mk(s, "clouds", "clouds")
    cloud_mass(s, 1480, 548, 260, 56, 5, c["cloud"][0], c["cloud"][1], light=1)
    cloud_mass(s, 1210, 520, 220, 46, 8, c["cloud"][0], c["cloud"][1], light=1)
    cloud_mass(s, 1180, 190, 200, 40, 11, c["cloud"][0], c["cloud"][1], light=1)
    mk_end(s, "clouds")

    # ---------------- the cone: level rim with cliffs, raised seaward summit, long shoulder to the sea
    foot = SHORE - 8
    cone = path(SKY + [(1620, sky_y(1620) + 40), (1620, foot), (SKY[0][0] - 30, foot), (SKY[0][0] - 12, SKY[0][1] + 60)])
    s.p(cone, c["flank"])
    cid = s.clip(cone)
    s.add(f'<g clip-path="url(#{cid})">')
    g = random.Random(7)
    # rim cliff band: rust tuff under the skyline from the cliff end to just past the summit, ragged foot
    x0, x1 = SKY[0][0] - 20, 1080
    topl = [(x, sky_y(x) - 3) for x in range(int(x0), x1 + 1, 6)]
    depth = {}
    botl = []
    for x, y in topl[::-1]:
        e = min(1.0, (x1 - x) / 60.0)
        d = (34 + 18 * math.sin(x / 47.0) + g.uniform(-4, 4)) * max(0.15, e)
        if x > 900:
            d *= 0.75
        depth[x] = d
        botl.append((x, y + 3 + d))
    s.p(path(topl + botl), c["cliff"])
    # the cliff end at the left: a steep face in shade
    s.p(path([(SKY[0][0] - 30, SKY[0][1] + 2), (SKY[0][0] + 6, SKY[0][1] - 2), (SKY[0][0] - 8, foot), (SKY[0][0] - 40, foot)]), c["gully"])
    # cliff buttresses: shaded clefts on their left sides, a pale lit lip under the rim
    bx = x0 + 40
    while bx < x1 - 40:
        w = g.uniform(14, 30)
        yt = sky_y(bx) + 8
        d = depth.get(int(bx - (bx - x0) % 6), 30)
        s.p(path([(bx, yt), (bx + w * 0.35, yt - 2), (bx + w, yt + d * 0.95), (bx + w * 0.6, yt + d + 6), (bx - w * 0.1, yt + d + 6)]),
            c["cliff_sh"], 'fill-opacity="0.75"')
        bx += g.uniform(60, 120)
    s.p(path([(x, sky_y(x) - 3) for x in range(int(x0) + 40, x1 - 20, 6)] +
             [(x, sky_y(x) + 5) for x in range(x1 - 20, int(x0) + 40, -6)]), c["cliff_hi"])

    # flanks below the cliffs: radial ribs, each gully's left wall in shade (light from the right)
    # ribs and gullies (ref-2): irregular spacing, gullies in pairs and singles, each a shaded valley that opens
    # from a narrow cleft under the cliffs into a broad hollow and fades into the scrub at the foot; between them
    # the broad ribs catch the light (one lit facet each, low contrast, no thin lines)
    gx = [300, 430, 470, 600, 700, 820, 930, 1060, 1180, 1300, 1430]
    for i, x in enumerate(gx):
        x = x + g.uniform(-8, 8)
        if x < 1060:
            yt = sky_y(x) + 3 + depth.get(int(x - (x - x0) % 6), 30) - 2
        else:
            yt = sky_y(x) + 16
        lean = (x - SX) * 0.18
        xb = x + lean
        wb = g.uniform(34, 70)
        col = c["gully"] if i % 3 else c["gully2"]
        h_ = foot + 6 - yt
        left = [(x - 1.5, yt), (x + lean * 0.3 - wb * 0.28, yt + h_ * 0.35), (x + lean * 0.65 - wb * 0.5, yt + h_ * 0.7),
                (xb - wb * 0.55, foot + 6)]
        right = [(xb + wb * 0.45, foot + 6), (x + lean * 0.65 + wb * 0.12, yt + h_ * 0.6), (x + lean * 0.3 + wb * 0.05, yt + h_ * 0.3),
                 (x + 2.5, yt)]
        s.p(smooth_path(left + right), col)
        if g.random() < 0.6:
            # the lit face of the rib to the right of the gully: a broad wedge of the paler green
            s.p(smooth_path([(x + 4, yt + 6), (x + lean * 0.4 + wb * 0.3, yt + h_ * 0.45),
                             (xb + wb * 0.9, foot + 6), (xb + wb * 0.5, foot + 6), (x + lean * 0.3 + wb * 0.12, yt + h_ * 0.4)]),
                GL.mix(c["flank"], c["flank_lit"], 0.7))  # opaque ink (STYLE 2: no translucent overlays on land)
    # the summit's seaward shoulder: one broad, slightly darker plane under the summit
    s.p(path([(SX + 40, SY + 30), (SX + 120, sky_y(SX + 120) + 8), (1300, foot), (1120, foot)]), GL.mix(c["flank"], c["shoulder"], 0.55))
    # haze at the foot so the park trees stand off the slope
    s.rect(0, foot - 60, W, 64, s.vgrad([(0, c["haze"], 0), (1, c["haze"], 0.55)], foot - 60, foot + 4))
    s.add("</g>")

    # ---------------- Gold Coast condos under the seaward slope (8-15 storeys: 25-45 px) and the lighthouse
    r = random.Random(12)
    for (x, w, h) in [(1290, 26, 34), (1320, 18, 26), (1342, 30, 44), (1378, 22, 30), (1404, 34, 40), (1444, 20, 26)]:
        base = SHORE - 2
        s.rect(x, base - h, w * 0.3, h, c["condo_sh"])
        s.rect(x + w * 0.3, base - h, w * 0.7, h, c["condo"])
        if night:
            for yy in range(int(base - h + 4), int(base - 4), 5):
                if r.random() < 0.7:
                    s.rect(x + w * 0.35, yy, w * 0.55, 1.8, c["win"], 'fill-opacity="0.85"')
        else:
            for yy in range(int(base - h + 5), int(base - 4), 6):
                pass  # flat facades by day (taste: few colours); window rows only at night
    lx, ly = 1532, sky_y(1532) + 18
    s.p(path([(lx - 3, ly), (lx + 3, ly), (lx + 2.2, ly - 16), (lx - 2.2, ly - 16)]), "#f4f0e6" if not night else "#8a8cc0")
    s.rect(lx - 3, ly - 20, 6, 4, "#c8402e" if not night else "#ffe6a0")
    if night:
        mk(s, "beam", "lights")
        s.p(path([(lx, ly - 18), (1640, ly - 40), (1640, ly - 4)]), s.lgrad([(0, "#fff0b8"), (1, "#3a3a7e")], lx, 0, 1640, 0), 'fill-opacity="0.35"')
        mk_end(s, "beam")

    # ---------------- Kapiolani Park: one continuous canopy of monkeypods and banyans (a scalloped band with a lit
    # crown on each dome) and a sparser row of palms standing above it along the foot
    pr = random.Random(21)
    can, lit_cap = [], []
    x = 240.0
    while x < 1600:
        rw = pr.uniform(24, 40)
        if 1280 < x < 1470:
            can += [(x, SHORE - 6), (x + 190, SHORE - 6)]
            x += 190
            continue
        hh = pr.uniform(16, 24)
        for k in range(7):
            u = k / 6
            can.append((x + 2 * rw * u, SHORE - 4 - hh * math.sin(math.pi * u) ** 0.7))
        lit_cap.append((x, rw, hh))
        x += 2 * rw * pr.uniform(0.8, 0.95)
    s.p(path([(240, SHORE + 2)] + can + [(1610, SHORE - 6), (1610, SHORE + 2)]), c["dome"])
    for (x, rw, hh) in lit_cap:
        s.p(path([(x + rw * 0.9, SHORE - 4 - hh * 0.98), (x + rw * 1.5, SHORE - 4 - hh * 0.75), (x + rw * 1.9, SHORE - 6),
                  (x + rw * 1.4, SHORE - 8), (x + rw * 1.1, SHORE - 4 - hh * 0.6)]), c["dome_lit"])
    for k in range(19):
        x = 250 + k * 46 * 1.57 + pr.uniform(-16, 16)
        if 1286 < x < 1470:
            continue
        h = pr.uniform(40, 54)
        palm(s, x, SHORE - 2, h, pr.uniform(-7, 7), c, pr, n=7)
    s.rect(0, SHORE - 2, W, 4, c["dome"])

    # ---------------- the Kuhio Beach hotels at the left, in front of the cone's foot (ref-1, ref-3)
    hr = random.Random(5)
    for (x, w, top) in [(-20, 74, 388), (50, 98, 364), (142, 60, 378), (196, 54, 398)]:
        tower(s, x, w, top, SHORE + 2, c, hr, night)
    # the low Moana Surfrider in front: white colonial, arcade of windows, red-tile hip roof
    mx = 92
    s.rect(mx, SHORE - 40, 110, 42, "#f6efe0" if not night else "#2a2c5a")
    s.p(path([(mx - 6, SHORE - 40), (mx + 116, SHORE - 40), (mx + 104, SHORE - 52), (mx + 6, SHORE - 52)]), "#b8553c" if not night else "#1e1c44")
    for k in range(5):
        s.rect(mx + 8 + k * 20.5, SHORE - 31, 12, 10, "#d4c8ae" if not night else c["win"], 'fill-opacity="0.95"')
        s.rect(mx + 8 + k * 20.5, SHORE - 17, 12, 10, "#d4c8ae" if not night else c["win"], 'fill-opacity="0.8"')
    hp = random.Random(9)
    for k in range(10):  # beachfront palms in front of the hotels
        palm(s, 6 + k * 26 + hp.uniform(-6, 6), SHORE + 2, hp.uniform(44, 62), hp.uniform(-8, 8), c, hp, n=7)

    # ---------------- the bay: deep blue far out, aquamarine over sand near; reef patches; surf on the reefs
    s.rect(0, SHORE, W, H - SHORE, s.vgrad(c["sea"], SHORE, BEACH))
    rr = random.Random(3)
    # reef: long low bands of darker blue-green across the bay, broken at the channels (never round holes)
    for (xa, xb, y, h) in [(-20, 520, 636, 10), (640, 1240, 640, 12), (1320, 1620, 634, 9),
                           (-20, 760, 708, 18), (900, 1620, 722, 20)]:
        n_ = 10
        topl = [(xa + (xb - xa) * k / n_, y - h / 2 * math.sin(math.pi * k / n_) + rr.uniform(-1.5, 1.5)) for k in range(n_ + 1)]
        botl = [(px, y + h / 2 * math.sin(math.pi * (px - xa) / (xb - xa)) + rr.uniform(-1.5, 1.5)) for px, _ in topl][::-1]
        s.p(smooth_path(topl + botl), c["reef"], 'fill-opacity="0.35"')
    mk(s, "surf", "water")
    for (x, y, w) in [(300, 614, 210), (560, 610, 150), (760, 618, 240), (1080, 612, 190), (1300, 620, 170),
                      (980, 650, 160), (480, 668, 120)]:
        g2 = random.Random(int(x))
        topl = [(x + w * t, y - 2.6 * math.sin(math.pi * t) + g2.uniform(-0.6, 0.6)) for t in [k / 8 for k in range(9)]]
        botl = [(px, py + 4.5 + 3 * math.sin(math.pi * (px - x) / w)) for px, py in topl][::-1]
        s.p(smooth_path(topl + botl), c["surf"], 'fill-opacity="0.9"')
    mk_end(s, "surf")

    if night:
        # Kalakaua's lights trembling in the water under the hotels, and the moon's path
        mk(s, "glints", "glints")
        lr = random.Random(41)
        for k in range(70):
            x = lr.uniform(0, 260)
            y = SHORE + 4 + lr.random() ** 1.4 * 120
            s.rect(x, y, lr.uniform(3, 10), 1.6, c["win"], f'fill-opacity="{0.25 + 0.5 * (1 - (y - SHORE) / 130):.2f}"')
        for k in range(30):
            x = lr.uniform(1290, 1470)
            y = SHORE + 3 + lr.random() ** 1.6 * 40
            s.rect(x, y, lr.uniform(2, 6), 1.4, c["win"], 'fill-opacity="0.45"')
        moon_path(s, 1350, SHORE + 6, BEACH - 6, 24, 150, "#f3e3ae", 0.7, random.Random(93))
        mk_end(s, "glints")

    # boats and surfers (day): a striped-sail catamaran far out, surfers on the reef break, an outrigger canoe
    if not night:
        mk(s, "boats", "boats")
        # catamaran ~600 m out: 16 m mast ~80 px
        cx, cy = 610, 618
        s.p(path([(cx - 30, cy), (cx + 30, cy), (cx + 26, cy + 5), (cx - 26, cy + 5)]), c["canoe2"])
        s.rect(cx - 1, cy - 82, 2.2, 82, c["ink"])
        stripes = [c["sail"][0], c["sail"][1]] * 3
        for k in range(6):
            ya, yb = cy - 80 + k * 12.6, cy - 80 + (k + 1) * 12.6
            fa, fb = 4 + (ya - cy + 80) * 0.42, 4 + (yb - cy + 80) * 0.42
            s.p(path([(cx + 2, ya), (cx + 2 + fa, ya), (cx + 2 + fb, yb), (cx + 2, yb)]), stripes[k])
        # outrigger canoe ~150 m out: 13 m hull, six paddlers, the ama float on its booms
        ox, oy = 880, 690
        L = 230
        s.p(smooth_path([(ox - L / 2, oy - 4), (ox, oy), (ox + L / 2, oy - 6), (ox + L / 2 - 8, oy + 6), (ox - L / 2 + 8, oy + 6)]), c["canoe"])
        s.rect(ox - L / 2 + 10, oy - 2, L - 20, 2.4, c["canoe2"])
        for bxo in (-40, 30):
            s.p(path([(ox + bxo, oy - 2), (ox + bxo + 4, oy - 2), (ox + bxo - 14, oy - 22), (ox + bxo - 18, oy - 22)]), c["ink"])
        s.p(smooth_path([(ox - 90, oy - 24), (ox + 40, oy - 24), (ox + 46, oy - 20), (ox - 84, oy - 20)]), c["canoe2"])
        for k in range(6):
            px_ = ox - 92 + k * 36
            s.p(path([(px_ - 4, oy - 1), (px_ + 4, oy - 1), (px_ + 3, oy - 18), (px_ - 3, oy - 18)]), c["ink"])
            s.circle(px_, oy - 22, 4.2, c["skin"])
            s.p(path([(px_ + 2, oy - 14), (px_ + 4, oy - 14), (px_ + 12, oy + 10), (px_ + 10, oy + 10)]), c["ink"])
        s.p(smooth_path([(ox - L / 2 - 10, oy + 6), (ox + L / 2 + 10, oy + 8), (ox, oy + 11)]), c["surf"], 'fill-opacity="0.5"')
        mk_end(s, "boats")
        mk(s, "surfers", "people")
        for (x, y, sc_, board) in [(770, 616, 1.15, "#f2b632"), (1105, 614, 1.05, "#e05a4a"), (990, 652, 1.35, "#f6f0e2"),
                                   (330, 612, 1.0, "#2ea0a0")]:
            s.p(path([(x - 12 * sc_, y), (x + 14 * sc_, y - 1), (x + 12 * sc_, y + 2.5), (x - 10 * sc_, y + 2.5)]), board)
            s.p(path([(x - 4 * sc_, y), (x + 4 * sc_, y), (x + 3 * sc_, y - 16 * sc_), (x - 2 * sc_, y - 16 * sc_)]), c["ink"])
            s.circle(x + 0.5 * sc_, y - 19 * sc_, 3 * sc_, c["skin"])
            s.p(path([(x - 12 * sc_, y - 11 * sc_), (x + 12 * sc_, y - 13 * sc_), (x + 12 * sc_, y - 11 * sc_), (x - 12 * sc_, y - 9 * sc_)]), c["ink"])
        mk_end(s, "surfers")

    # ---------------- the near shore break and the beach
    mk(s, "shorebreak", "water")
    for k, (yb, a) in enumerate([(838, 0.8), (858, 1.0)]):
        g3 = random.Random(60 + k)
        topl = [(x, yb + 4 * math.sin(x / 90.0 + k) + g3.uniform(-1.5, 1.5)) for x in range(-20, 1641, 40)]
        botl = [(x, y + 5 + g3.uniform(0, 5)) for x, y in topl][::-1]
        s.p(smooth_path(topl + botl), c["surf"], f'fill-opacity="{a}"')
    mk_end(s, "shorebreak")
    s.p(smooth_path([(-10, BEACH), (600, BEACH + 4), (1200, BEACH + 2), (1610, BEACH - 2)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["wet"])
    s.p(smooth_path([(-10, BEACH + 14), (600, BEACH + 20), (1200, BEACH + 16), (1610, BEACH + 10)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["sand"])
    s.p(smooth_path([(-10, 980), (800, 990), (1610, 970)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["sand2"])

    # beach life (day): striped umbrellas, longboards stood in the sand, a canoe drawn up, people; tiki torches at night
    ur = random.Random(77)
    for (x, y, sc_, col) in [(170, 930, 1.0, c["umb"][0]), (420, 950, 1.15, c["umb"][2]), (760, 928, 0.95, c["umb"][0])]:
        s.rect(x - 1.2, y - 62 * sc_, 2.4, 62 * sc_, c["ink"])
        R = 40 * sc_
        for k in range(6):
            a0, a1 = math.pi + k * math.pi / 6, math.pi + (k + 1) * math.pi / 6
            colk = col if k % 2 == 0 else c["umb"][1]
            s.p(path([(x, y - 70 * sc_), (x + R * math.cos(a0), y - 56 * sc_ + R * 0.3 * math.sin(a0 + math.pi)),
                      (x + R * math.cos(a1), y - 56 * sc_ + R * 0.3 * math.sin(a1 + math.pi))]), colk)
        s.p(smooth_path([(x - 30 * sc_, y + 4), (x + 34 * sc_, y + 2), (x + 30 * sc_, y + 8), (x - 26 * sc_, y + 9)]), c["wet"], 'fill-opacity="0.6"')
    for (x, y, col) in [(560, 940, "#f2b632"), (578, 944, "#e05a4a"), (1040, 930, "#2ea0a0")]:
        if night:
            col = c["umb"][1]
        s.p(smooth_path([(x - 4, y), (x - 5, y - 60), (x, y - 70), (x + 5, y - 60), (x + 4, y)]), col)
    # an outrigger canoe drawn up on the sand
    s.p(smooth_path([(250, 1000), (380, 1004), (480, 996), (470, 1010), (262, 1012)]), c["canoe"])
    s.rect(262, 998, 212, 2.4, c["canoe2"])
    s.p(smooth_path([(300, 980), (420, 980), (424, 984), (296, 984)]), c["canoe2"])
    for bxo in (320, 400):
        s.p(path([(bxo, 1000), (bxo + 7, 1000), (bxo - 6, 980), (bxo - 13, 980)]), c["ink"])
    if not night:
        for (x, y, h, sh) in [(640, 905, 38, "#e05a4a"), (660, 906, 34, "#2a6a9a"), (900, 915, 40, "#f2b632"),
                              (300, 900, 36, "#f6f0e2"), (1120, 892, 34, "#2ea0a0")]:
            s.p(path([(x - 5, y), (x + 5, y), (x + 4, y - h * 0.55), (x - 4, y - h * 0.55)]), c["skin"])
            s.p(path([(x - 5, y - h * 0.4), (x + 5, y - h * 0.4), (x + 5, y - h * 0.8), (x - 5, y - h * 0.8)]), sh)
            s.circle(x, y - h * 0.9, h * 0.11, c["skin"])
    else:
        mk(s, "lights", "lights")
        for (x, y) in [(120, 905), (360, 912), (620, 906), (880, 910), (1140, 900)]:
            s.rect(x - 1.5, y - 50, 3, 50, c["ink"])
            s.circle(x, y - 56, 16, s.rgrad([(0, "#ffd27a", 0.7), (1, "#ffd27a", 0)], x, y - 56, 16))
            s.p(path([(x - 3, y - 50), (x, y - 62), (x + 3, y - 50)]), "#ffcf6a")
        mk_end(s, "lights")

    # ---------------- framing at the right: a near coconut palm leaning in over a hibiscus bush
    nr = random.Random(55)
    palm(s, 1570, 1040, 760, -190, c, nr, trunk=c["near_trunk"], frond=c["near_palm"], lit=c["near_lit"], n=10, w=20, feather=True)
    hb = random.Random(19)
    s.p(smooth_path([(1330, 1030), (1350, 960), (1420, 930), (1500, 924), (1580, 940), (1620, 1030)]), c["hib_leaf"])
    for k in range(14):
        x, y = hb.uniform(1360, 1590), hb.uniform(940, 1010)
        r_ = hb.uniform(6, 10)
        for j in range(5):
            a = j * 2 * math.pi / 5 + hb.uniform(0, 0.4)
            s.circle(x + r_ * 0.55 * math.cos(a), y + r_ * 0.55 * math.sin(a), r_ * 0.5, c["hib"])
        s.circle(x, y, r_ * 0.22, "#f2c84a" if not night else "#2a2040")
    return s.text()


def render_set(build_fn, peak, hours=("noon", "night", "dusk"), wall_mode="dusk", frame=None):
    """galib.render_set: <peak>-hHH.MM-app.png (1280x820) + -app@2x.png (2560x1640) per hour, wallpaper/<peak>.png,
    and the marked motion layers under <out>/layers/<peak>/<hour>/."""
    return g.render_set(build_fn, peak, hours=hours, wall_mode=wall_mode, frame=frame, layers=True)


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age first")
    render_set(build, PEAK)
