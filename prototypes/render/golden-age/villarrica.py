"""Volcán Villarrica (Rucapillán), Chile, from the Muelle La Poza at Pucón, as a golden-age travel poster (the
Ferrocarriles del Estado "Lagos del Sur" posters: blue lake, smoking cone, boats).

Run: export GA_OUT=$NIGHT/renders/golden-age; nice uv run --with numpy --with pillow --with skia-python python villarrica.py
References: references/villarrica/notes.md + ref-1 (La Poza in January: moored motorboats and yachts, far shore of
chalets and poplars in coigüe wood, the cone with summer snow over dark lava), ref-2 (the pier and floating docks),
ref-3 (harbour of motorboats and yachts), ref-4 (summer snow in radiating streaks over dark lava, faint plume),
ref-5 (Pucón's timber chalets, steep shingled roofs); _culture/notes.md (timber chalets, black-sand beach, boats at
La Poza, poplars, coigüe forest, the plume and its night glow, araucaria, Chilote shingled houses, Chile flag).

Composition: summit at 59 %, the cone the hero (exaggerated from the true 9 degrees so it fills the upper half), a
calm summer cap with a few radial snow streaks, the plume drifting east (left) as motion; dark coigüe foothills at
its foot, then the far shore of La Poza with a few chalets and poplars; the bay with moored boats, the pier and
its floating dock, a pair of black-necked swans; the near shore of black volcanic sand with rushes, a shingled
Chilote boathouse at the left and one planted araucaria framing the right edge. Night: the crater glow lights the
plume's underside, climbers' headlamps zigzag up the snow (the climb starts at about 4 am), lit chalets, boat lamps.
Moving elements marked: plume (smoke), clouds, boats, glints, flags, birds, swans, lights, headlamps.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402

PEAK = "villarrica"
SX, SY = 944, 200
SHORE = 706        # far waterline of La Poza
NEAR = 902         # near waterline (black sand beach)

g.species("coigue", g.broadleaf, "conifer", crown=0.62)
g.species("alamo", g.conifer, "broadleaf", w=0.17, tiers=0)      # Lombardy poplar, planted along the shore


def top(x):
    """The cone traced from ref-1/ref-4: a small flat crater top, straight upper flanks, a concave skirt; the west
    (right) skirt runs farther than the east."""
    d = max(0.0, abs(x - SX) - 16)
    k = 430.0 if x < SX else 540.0
    return SY + 600 * (1 - math.exp(-d / k)) + (0 if d > 0 else 0)


def snowline(x):
    """Summer snowline (an altitude: nearly level, a little lower on the shaded west)."""
    return SY + 214 + 10 * math.sin(x / 47.0) + 0.03 * (x - SX)


def snow_depth(x):
    taper = max(0.0, 1 - (abs(x - SX) / 225.0) ** 4)
    return max(0.0, snowline(x) - top(x)) * taper


OVER = {
    "noon": dict(rock=["#7c7484", "#57525f", "#3e3a48", "#2a2632"],
                 conifer=["#4e7444", "#33583a", "#244630", "#183424"],
                 hill=["#5e7e5a", "#456a4c", "#33563e", "#244232"],
                 far=["#a6b8cc", "#7e98b4", "#5e7a9c"],
                 water=["#7cb4cc", "#3e86aa", "#245f86", "#163e60"],
                 sand=["#6a6470", "#4c4854", "#34303c"],
                 meadow=["#9cbc5c", "#7aa04c", "#5a8040", "#406236"]),
    "night": dict(light="right", sand=["#24244a", "#1c1c40", "#161634"], water=["#5262a8", "#45549a", "#3a4a8e", "#2a387a"]),
    "dawn": dict(sand=["#6a5a6a", "#4e4258", "#383046"]),
}
# dawn: the land keeps its own hues pushed toward the rose light (one value step apart from the purple sky)
for _k in ("meadow", "conifer", "hill", "rock", "water"):
    OVER["dawn"][_k] = [g.mix(c, "#8a5a8a", 0.38) for c in OVER["noon"][_k]]


def crown_edge(x0, x1, base, seed, r=(16, 30), hump=(0.5, 0.9)):
    """A broadleaf canopy edge (coigüe/roble): rounded crowns of unequal size, never spires."""
    rg = random.Random(seed)
    pts = []
    x = x0
    while x < x1:
        w = rg.uniform(*r) * 2
        h = w * 0.5 * rg.uniform(*hump)
        for q in range(7):
            t = q / 6
            xx = x + w * t
            pts.append((xx, base(xx) - h * math.sin(math.pi * t) ** 0.7))
        x += w * rg.uniform(0.78, 0.95)
    return pts


def canopy(s, P, x0, x1, base, foot, seed, ramp, step, lt, r=(16, 30), lit=True):
    """A forest band of rounded crowns: body in the band ink, the sun-side shoulder of every second crown lit."""
    pts = crown_edge(x0, x1, base, seed, r)
    s.p(g.path(pts + [(x1, foot), (x0, foot)]), P.ink(ramp, step + 1))
    if not lit:
        return pts
    rg = random.Random(seed + 7)
    cid = s.clip(g.path(pts + [(x1, foot), (x0, foot)]))
    s.add(f'<g clip-path="url(#{cid})">')
    for i in range(0, len(pts) - 7, 7):
        if rg.random() < 0.45:
            continue
        seg = pts[i:i + 7]
        (ax, ay), (bx, by) = seg[0], seg[-1]
        mid = (ax + bx) / 2
        lit_pts = [p for p in seg if (p[0] <= mid + 4) == (lt < 0)]
        if len(lit_pts) < 3:
            continue
        drop = (bx - ax) * 0.42
        s.p(g.path(lit_pts + [(lit_pts[-1][0] - lt * 2, lit_pts[-1][1] + drop), (lit_pts[0][0], lit_pts[0][1] + drop)]),
            P.ink(ramp, step))
    s.add("</g>")
    return pts


def araucaria(s, P, x, y, h, lt, night):
    """A planted monkey-puzzle: a straight bare grey trunk, the crown an umbrella of upturned branch tiers in its
    top third (flat dark masses with up-curved tips, a lit top edge)."""
    trunk = P.ink("stone", 2) if not night else P.ink("stone", 3)
    tw = h * 0.035
    s.p(g.path([(x - tw, y), (x + tw, y), (x + tw * 0.6, y - h * 0.9), (x - tw * 0.6, y - h * 0.9)]), trunk)
    s.p(g.path([(x + (tw * 0.1 if lt < 0 else -tw), y), (x + (tw if lt < 0 else -tw * 0.1), y),
                (x + (tw * 0.6 if lt < 0 else -tw * 0.1), y - h * 0.9), (x + (tw * 0.1 if lt < 0 else -tw * 0.6), y - h * 0.9)]),
        P.ink("stone", 3))
    dk, md, lit = P.ink("conifer", 3), P.ink("conifer", 2), P.ink("conifer", 0 if not night else 1)
    tiers = [(0.68, 0.30), (0.77, 0.27), (0.85, 0.22), (0.93, 0.15), (1.0, 0.07)]
    for k, (fy, fw) in enumerate(tiers):
        ty = y - h * fy
        w = h * fw
        th = h * 0.06
        # one tier: a flat-bottomed branch mass, its outer ends curling up into tufts
        body = [(x - w, ty - th * 1.5), (x - w * 0.92, ty - th * 0.2), (x - w * 0.6, ty + th * 0.35), (x, ty + th * 0.2),
                (x + w * 0.6, ty + th * 0.35), (x + w * 0.92, ty - th * 0.2), (x + w, ty - th * 1.5),
                (x + w * 0.8, ty - th * 1.1), (x + w * 0.45, ty - th * 0.9), (x, ty - th * 1.3),
                (x - w * 0.45, ty - th * 0.9), (x - w * 0.8, ty - th * 1.1)]
        s.p(g.smooth_path(body), dk if k % 2 == 0 else md)
        # lit upper edge on the sun side
        sgn = -1 if lt < 0 else 1
        s.p(g.smooth_path([(x, ty - th * 1.3), (x + sgn * w * 0.45, ty - th * 0.9), (x + sgn * w * 0.8, ty - th * 1.1),
                           (x + sgn * w, ty - th * 1.5), (x + sgn * w * 0.9, ty - th * 0.75), (x + sgn * w * 0.45, ty - th * 0.35),
                           (x, ty - th * 0.75)]), lit)
    # the top tuft
    s.p(g.smooth_path([(x - h * 0.05, y - h * 0.99), (x, y - h * 1.04), (x + h * 0.05, y - h * 0.99), (x, y - h * 0.95)]), md)


def chilote_house(s, P, x, y, w, h, lt, night, wall_col, lights):
    """A Chilote-style boathouse on the near shore: wooden walls clad in tejuelas (shingles, shown as three scallop
    rows in the shade tone), a steep shingled gable roof, a door to the water, one window."""
    wall = wall_col if not night else g.mix(wall_col, "#1a1e52", 0.7)
    if P.tod == "dawn":
        wall = g.mix(wall_col, "#7a5a8a", 0.35)
    wall_sh = g.mix(wall, "#000000", 0.28)
    roof, roof_sh = P.ink("slate", 1), P.ink("slate", 3)
    sw = w * 0.36
    sx = x + w if lt < 0 else x - sw
    s.rect(x, y - h, w, h, wall)
    s.p(g.path([(sx, y - h), (sx + sw, y - h - sw * 0.25) if lt < 0 else (sx, y - h - sw * 0.25),
                (sx + sw, y - sw * 0.25) if lt < 0 else (sx, y - sw * 0.25), (sx, y) if lt < 0 else (sx + sw, y)])
        if lt < 0 else g.path([(sx + sw, y - h), (sx, y - h - sw * 0.25), (sx, y - sw * 0.25), (sx + sw, y)]), wall_sh)
    # the shingle rows: scallop bands on the front
    for r_ in range(3):
        yy = y - h * (0.28 + 0.26 * r_)
        n = int(w / 16)
        d = f"M{x},{yy} " + " ".join(f"Q{x + (k + 0.5) * w / n:.1f},{yy + 7:.1f} {x + (k + 1) * w / n:.1f},{yy:.1f}" for k in range(n))
        s.add(f'<path d="{d}" stroke="{wall_sh}" stroke-width="2.6" fill="none"/>')
    ph = w * 0.62
    e = w * 0.08
    s.p(g.path([(x - e, y - h + 1), (x + w / 2, y - h - ph), (x + w + e, y - h + 1)]), roof if lt < 0 else roof_sh)
    bx = x + w + e if lt < 0 else x - e
    s.p(g.path([(x + w / 2, y - h - ph), (x + w / 2 - lt * sw, y - h - ph - sw * 0.25), (bx - lt * sw, y - h + 1 - sw * 0.25),
                (bx, y - h + 1)]), roof_sh if lt < 0 else roof)
    s.p(g.path([(x + w * 0.14, y - h), (x + w / 2, y - h - ph * 0.74), (x + w * 0.86, y - h)]), wall)
    # door to the slipway and a window in the gable
    s.rect(x + w * 0.36, y - h * 0.62, w * 0.28, h * 0.62, P.ink("wood", 3))
    wc = P["win"]
    s.rect(x + w * 0.44, y - h - ph * 0.42, w * 0.12, w * 0.14, wc)
    if night:
        lights.append((x + w * 0.5, y - h - ph * 0.35))


def build(mode, W, H):
    P = g.palette(mode, **OVER.get(mode, {}))
    s = g.Svg(W, H)
    lt = -1 if P["light"] == "left" else 1
    night, dawn = P.night, mode == "dawn"
    mk = s.mark()                     # the bay mirrors the sky and the cone
    g.sky(s, P, horizon=SHORE)
    moon_xy = (1390, 150)
    if night:
        g.night_sky(s, P, seed=23, n=190, ymax=520, moon_xy=moon_xy,
                    avoid=lambda x, y: y > top(x) - 8 or math.hypot(x - moon_xy[0], y - moon_xy[1]) < 80
                    or math.hypot(x - SX + 150, y - SY + 70) < 150)
    else:
        if dawn:   # the sun coming up behind the eastern (left) ridges
            g.sun_disc(s, P, 200, 478, 30)
        g.cloud(s, P, 1260, 96, 220, 44, seed=6, name="cloud", light=lt, tone=0 if not dawn else 1)

    # ---- far: the dark forested ridges left of the cone (Quetrupillán side), a low ridge right
    left_r = crown_edge(-20, 700, lambda x: 486 + 40 * math.sin((x + 40) / 260.0) + 0.06 * x, 21, r=(9, 15),
                        hump=(0.4, 0.8))
    s.p(g.path(left_r + [(700, 660), (-20, 660)]), P.ink("far", 2))
    right_r = [(x, 560 - 22 * math.exp(-((x - 1460) / 120.0) ** 2) + 4 * math.sin(x / 50.0)) for x in range(1200, 1640, 20)]
    s.p(g.smooth_path([(1200, 640)] + right_r + [(1640, 640)]), P.ink("far", 1))

    # ---- the hero cone: dark lava, the shaded side, summer snow with radial streaks
    sky_line = [(x, top(x)) for x in range(-10, 1631, 4)]
    hero = sky_line + [(1630, 680), (-10, 680)]
    if lt < 0:
        faces = [[(SX + 10, SY + 2), (SX + 60, SY + 140), (SX + 250, 680), (1630, 680), (1630, top(1630))]]
    else:
        faces = [[(SX - 10, SY + 2), (SX - 60, SY + 140), (SX - 250, 680), (-10, 680), (-10, top(-10))]]
    g.rock_face(s, hero, P.ink("rock", 1), P.ink("rock", 2), faces=faces)
    hero_clip = s.clip(g.path(hero))
    # (c4: radial snow streaks read as hanging posts; the summer pattern is carried by the mantle's broad lobes)
    streaks = []
    # the mantle: broad cosine lobes, their depth fading to nothing at both ends (no vertical cut on the flank)
    rgs = random.Random(5)
    lobes, xl = [], SX - 240.0
    while xl < SX + 250:
        wl = rgs.uniform(60, 110)
        lobes.append((xl, wl, rgs.uniform(12, 26)))
        xl += wl
    def edge_y(xx):
        e = 1.0 - (abs(xx - SX) / 228.0) ** 6
        am = 0.0
        for a_, w_, h_ in lobes:
            if a_ <= xx < a_ + w_:
                am = h_ * (1 - math.cos(2 * math.pi * (xx - a_) / w_)) / 2
        return top(xx) - 1 + max(0.0, (snow_depth(xx) + am) * max(0.0, e))
    xs_c = [SX - 228 + 4 * i for i in range(115)] + [SX + 228]
    cap = [(xx, top(xx) - 1) for xx in xs_c] + [(xx, edge_y(xx)) for xx in xs_c[::-1]]
    s.p(g.path(cap), P.ink("snow", 0))
    # the snow's shaded side (one plane from the crater down, clipped to the snow)
    for poly in [cap] + streaks:
        cid = s.clip(g.path(poly))
        s.add(f'<g clip-path="url(#{cid})">')
        if lt < 0:
            s.p(g.path([(SX + 8, SY - 2), (SX + 60, SY + 140), (SX + 250, 700), (1640, 700), (1640, SY - 2)]), P.ink("snow", 2))
        else:
            s.p(g.path([(SX - 8, SY - 2), (SX - 60, SY + 140), (SX - 250, 700), (-20, 700), (-20, SY - 2)]), P.ink("snow", 2))
        s.add("</g>")
    if dawn:  # alpenglow on the lit snow (east, left)
        pass

    # ---- the plume of steam drifting east (left), ONE tapering drift (marked); at night its underside lit red by
    # the lava lake
    with g.mark(s, "plume", "smoke"):
        lit_c = P.ink("cloud", 0) if not night else P.ink("cloud", 1)
        sh_c = P.ink("cloud", 2) if not night else g.mix("#d0563a", P.ink("cloud", 2), 0.4)
        upper, lower, under = [], [], []
        N = 28
        for q in range(N + 1):
            t = q / N
            cx = SX - 4 - 280 * t
            cy = SY - 4 - 86 * (1 - (1 - t) ** 2.2)           # rises steeply, then drifts level to the east
            w = 9 + 40 * t ** 0.7
            lobe = 1 + 0.22 * math.sin(t * math.pi * 4.5) ** 2
            upper.append((cx, cy - w * lobe))
            lower.append((cx, cy + w * 0.6))
            under.append((cx, cy + w * 0.12))
        cxe, cye, we = upper[-1][0], SY - 4 - 86, 49
        cap_end = [(cxe - we * 0.7 * math.sin(a), cye - we * math.cos(a) * (1 if a < math.pi / 2 else 0.6))
                   for a in [math.pi * k / 8 for k in range(1, 8)]]
        s.p(g.smooth_path(upper + cap_end + lower[::-1]), lit_c)
        s.p(g.smooth_path(under + cap_end[4:] + lower[::-1]), sh_c)
    if night:
        with g.mark(s, "crater-glow", "lights"):
            s.p(g.smooth_path([(SX - 18, SY + 1), (SX - 8, SY - 6), (SX + 8, SY - 6), (SX + 18, SY + 1)]), "#ff8a4a")

    # ---- the coigüe foothills hiding the cone's foot: two rounded-crown forest bands
    canopy(s, P, -20, 1640, lambda x: 618 - 26 * math.exp(-((x - 260) / 220.0) ** 2) + 10 * math.sin(x / 90.0),
           SHORE + 10, 11, "hill", 1, lt, r=(14, 24), lit=False)
    canopy(s, P, -20, 1640, lambda x: 662 + 8 * math.sin(x / 70.0), SHORE + 10, 12, "conifer", 1, lt, r=(16, 28))

    # ---- the far shore of La Poza: Pucón's chalets in the trees, poplars, the Gran Hotel's long block at right
    lights = []
    rg = random.Random(9)
    for x in (300, 352, 760, 1150, 1196, 1500):
        g.tree(s, P, "alamo", x, SHORE + 2, rg.uniform(96, 124), step=1)
    for (x, w, h, sd) in [(420, 40, 22, 1), (476, 34, 20, 2), (840, 44, 24, 3), (900, 36, 20, 4), (1010, 40, 22, 5)]:
        lights += g.house(s, P, x, SHORE + 2, w, h, roof="gable", wall="wood", roofk="slate", pitch=0.62, eave=0.16,
                          side=0.4, wins=1, door=False, seed=sd, light=lt) or []
    # the Gran Hotel Pucón: one long pale block with a dark roof (far right, half hidden by trees)
    hx, hy, hw, hh = 1240, SHORE + 2, 220, 46
    s.rect(hx, hy - hh, hw, hh, P.ink("wall", 1))
    s.rect(hx + (hw - 40 if lt < 0 else 0), hy - hh, 40, hh, P.ink("wall", 2))
    s.p(g.path([(hx - 6, hy - hh), (hx + hw + 6, hy - hh), (hx + hw - 14, hy - hh - 16), (hx + 14, hy - hh - 16)]), P.ink("slate", 2))
    for r_ in range(2):
        for k in range(7):
            wx = hx + 14 + (0, 24, 56, 80, 112, 140, 170)[k]   # bays of unequal width (no barcode)
            wy = hy - hh + 10 + r_ * 18
            if night and rg.random() < 0.7:
                s.rect(wx, wy, 8, 8, P["win"])
                lights.append((wx + 4, wy + 4))
            elif not night and k % 2 == 0:
                s.rect(wx, wy, 8, 8, P.ink("wall", 3))
    # (c4 polish: single coigüe crowns on the shore read as bitten lollipops; the canopy band carries the coigüe)

    # ---- the bay: mirror of the cone and sky, a broken waterline, glints by day
    g.lake(s, P, SHORE + 4, H=NEAR + 20, mirror_from=mk, tint_alpha=0.62 if not night else 0.78)
    g.waterline(s, P, SHORE + 5, seed=4, ink=P.ink("conifer", 3))
    if not night:
        g.glints(s, P, 1100, SHORE + 30, NEAR - 20, 140, 420, seed=5, name="lake-glints", n=22)
    else:
        g.streaks(s, P, [(x, y, 0.6) for (x, y) in lights[::2]], SHORE + 6, H=NEAR - 6, name="window-streaks")
        g.moon_glitter(s, P, moon_xy[0], SHORE + 10, NEAR - 20, seed=7, n=12, spread=50)

    # ---- the pier with its floating dock (left), moored boats (marked: they bob)
    wood, wood_sh = P.ink("wood", 1), P.ink("wood", 3)
    s.rect(120, 840, 520, 12, wood)
    s.rect(120, 852, 520, 5, wood_sh)
    for px in (140, 196, 262, 310, 384, 436, 512, 590):   # irregular posts (no barcode)
        s.rect(px, 852, 6, 30, wood_sh)
    s.rect(600, 804, 230, 10, wood)                   # the floating dock running out across the bay
    s.rect(600, 814, 230, 4, wood_sh)
    s.p(g.path([(600, 804), (640, 840), (652, 840), (612, 804)]), wood)   # the gangway down to it
    boat_lights = []
    hull_w, hull_s = P.ink("wall", 0), P.ink("wall", 2)
    stripe = "#2a5aa0" if not night else g.mix("#2a5aa0", "#1a1e52", 0.6)
    for k, (bx, by, bw, sail) in enumerate([(690, 800, 64, False), (770, 798, 56, True), (880, 790, 70, False),
                                            (980, 780, 58, True), (1080, 772, 66, False), (1190, 764, 54, True),
                                            (480, 886, 56, False)]):
        with g.mark(s, f"boat-{k}", "boats"):
            s.p(g.path([(bx - bw / 2, by - bw * 0.16), (bx + bw / 2, by - bw * 0.2), (bx + bw * 0.4, by), (bx - bw * 0.42, by)]), hull_w)
            s.rect(bx - bw * 0.44, by - bw * 0.08, bw * 0.86, 3.2, stripe)
            s.p(g.path([(bx - bw * 0.42, by), (bx + bw * 0.4, by), (bx + bw * 0.36, by + 3), (bx - bw * 0.38, by + 3)]), hull_s)
            if sail:   # a moored yacht: bare mast, the furled sail as one slim lit shape
                s.rect(bx - 1.6, by - bw * 1.45, 3.2, bw * 1.3, P.ink("stone", 1))
                s.p(g.path([(bx + 1.6, by - bw * 1.3), (bx + 6, by - bw * 0.5), (bx + bw * 0.34, by - bw * 0.2), (bx + 1.6, by - bw * 0.2)]),
                    P.ink("wall", 1))
            else:      # a motorboat's cabin with its windscreen
                s.p(g.path([(bx - bw * 0.1, by - bw * 0.18), (bx - bw * 0.02, by - bw * 0.34), (bx + bw * 0.26, by - bw * 0.34),
                            (bx + bw * 0.3, by - bw * 0.19)]), hull_w)
                s.rect(bx + bw * 0.02, by - bw * 0.31, bw * 0.2, bw * 0.08, P.ink("water", 3) if not night else P["win"])
            if night:
                boat_lights.append((bx + (0 if sail else bw * 0.12), by - (bw * 1.45 if sail else bw * 0.3)))
    # the Chile flag at the pier head (marked: it flies)
    fx, fy = 620, 690
    s.rect(fx - 2, fy, 4, 150, P.ink("stone", 2))
    with g.mark(s, "chile-flag", "flags"):
        fw, fh = 66, 42
        wh, rd, bl = P["flag_white"], P["flag_red"], P["flag_blue"]
        if night:
            wh, rd, bl = P.ink("wall", 2), g.mix("#d22a2a", "#1a1e52", 0.6), g.mix("#1e3e9a", "#1a1e52", 0.5)
        s.rect(fx + 2, fy, fw, fh / 2, wh)
        s.rect(fx + 2, fy + fh / 2, fw, fh / 2, rd)
        s.rect(fx + 2, fy, fh / 2, fh / 2, bl if not night else bl)
        cx, cy, r = fx + 2 + fh / 4, fy + fh / 4, 6.4
        star = []
        for k in range(10):
            a = -math.pi / 2 + k * math.pi / 5
            rr = r if k % 2 == 0 else r * 0.42
            star.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        s.p(g.path(star), wh)
    # people on the pier and the dock
    for k, (px, py, hh) in enumerate([(300, 840, 40), (330, 840, 38), (720, 804, 30)]):
        g.person(s, P, px, py, hh, coat=["#c8302a", "#2a4aa8", "#e0a030"][k] if not night else P.ink("wood", 2),
                 pack=False, light=lt)
    # a pair of black-necked swans (marked: they glide)
    with g.mark(s, "swans", "animals"):
        for (wx, wy, sc) in [(1290, 858, 1.1), (1356, 868, 0.95)]:
            body = P.ink("wall", 0) if not night else P.ink("wall", 1)
            neck = P.ink("rock", 3)
            # the white body with a raised tail, the long black neck in one S-curved stroke, a red knob on the bill
            s.p(g.smooth_path([(wx - 24 * sc, wy), (wx - 26 * sc, wy - 12 * sc), (wx - 12 * sc, wy - 10 * sc),
                               (wx + 4 * sc, wy - 14 * sc), (wx + 16 * sc, wy - 8 * sc), (wx + 18 * sc, wy)]), body)
            s.add(f'<path d="M{wx + 10 * sc:.1f},{wy - 10 * sc:.1f} C{wx + 20 * sc:.1f},{wy - 20 * sc:.1f} '
                  f'{wx + 8 * sc:.1f},{wy - 34 * sc:.1f} {wx + 16 * sc:.1f},{wy - 40 * sc:.1f}" stroke="{neck}" '
                  f'stroke-width="{6.4 * sc:.1f}" stroke-linecap="round" fill="none"/>')
            s.p(g.path([(wx + 16 * sc, wy - 43 * sc), (wx + 26 * sc, wy - 39 * sc), (wx + 16 * sc, wy - 37 * sc)]), neck)
            if not night:
                s.circle(wx + 19 * sc, wy - 42 * sc, 2.6 * sc, "#d04a3a")

    # ---- the near shore: black volcanic sand, grass above it, rushes at the waterline
    beach = [(x, NEAR + 6 * math.sin(x / 80.0) - 0.02 * x) for x in range(-20, 1641, 20)]
    s.p(g.path(beach + [(1640, 1040), (-20, 1040)]), P.ink("sand", 1))
    s.p(g.path([(x, y + 10) for x, y in beach] + [(1640, 1040), (-20, 1040)]), P.ink("sand", 2))
    grass = [(x, 934 + 12 * math.sin(x / 130.0) + 0.012 * x) for x in range(-20, 1641, 20)]
    s.p(g.smooth_path(grass + [(1640, 1040), (-20, 1040)]), P.ink("meadow", 1))
    s.p(g.smooth_path([(x, y + 22 + 6 * math.sin(x / 61.0)) for x, y in grass] + [(1640, 1040), (-20, 1040)]),
        P.ink("meadow", 2))
    # a sunbather under a blue beach umbrella on the grass (ref-1)
    if mode == "noon":
        ux, uy = 520, 990
        s.rect(ux - 1.8, uy - 64, 3.6, 64, P.ink("stone", 2))
        s.p(f"M{ux - 44},{uy - 56} Q{ux},{uy - 92} {ux + 44},{uy - 56} Z", P["flag_blue"])
        s.p(f"M{ux},{uy - 74} Q{ux + 26},{uy - 70} {ux + 44},{uy - 56} L{ux},{uy - 56} Z", P.ink("water", 2))
        s.p(g.path([(ux - 30, uy), (ux - 26, uy - 12), (ux + 6, uy - 12), (ux + 10, uy)]), "#c8302a")
        s.circle(ux - 32, uy - 10, 6, P.ink("wall", 1))
    rr = random.Random(12)
    for cx in (520, 600, 900, 980, 1060):
        n = 6
        for k in range(n):
            bx = cx + k * 6 + rr.uniform(-2, 2)
            hh = rr.uniform(26, 44)
            s.p(g.path([(bx - 2.4, NEAR + 4), (bx + rr.uniform(-6, 6), NEAR - hh), (bx + 2.4, NEAR + 4)]),
                P.ink("meadow", 1 + k % 2) if not night else P.ink("meadow", 1 + k % 2))
    # beached rowing boat
    with g.mark(s, "rowboat", "boats"):
        rx, ry = 760, 930
        s.p(g.path([(rx - 50, ry - 14), (rx + 50, ry - 16), (rx + 38, ry), (rx - 40, ry)]), P.ink("water", 2) if not night else P.ink("water", 1))
        s.p(g.path([(rx - 46, ry - 14), (rx + 46, ry - 16), (rx + 44, ry - 10), (rx - 44, ry - 9)]), P.ink("wood", 1))
    # the Chilote boathouse at the left
    chilote_house(s, P, 20, 920, 150, 92, lt, night, "#d8a838", lights)
    # the planted araucaria framing the right edge
    araucaria(s, P, 1520, 990, 540, lt, night)
    if not night:
        g.birds(s, P, [(1210, 420), (1240, 404), (1268, 426)], name="gulls")

    # ---- night lights: lamps on the pier, boat lamps, the climbers' headlamps on the snow
    if night or dawn:
        if night:
            with g.mark(s, "pier-lamps", "lights"):
                for x in (140, 420, 630):
                    s.rect(x - 1.6, 800, 3.2, 40, P.ink("stone", 2))
                    g.lamp(s, P, x, 798)
                for (x, y) in boat_lights:
                    g.lamp(s, P, x, y, r=2.6)
        route = [(SX + 190, SY + 330), (SX + 120, SY + 300), (SX + 170, SY + 262), (SX + 104, SY + 228),
                 (SX + 140, SY + 190), (SX + 80, SY + 160), (SX + 100, SY + 124)]
        g.headlamps(s, P, route if night else route[2:], name="headlamps")
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age first")
    g.render_set(build, PEAK, hours=("noon", "night", "dawn"), wall_mode="noon", out=os.environ["GA_OUT"], layers=True)
