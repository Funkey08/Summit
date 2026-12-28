"""Damavand from above Reyneh (Haraz valley, south side), Iran, as a golden-age travel poster (night 2026-12-28, s3).

Run: export GA_OUT=<night>/renders/golden-age; nice uv run --with numpy --with pillow --with skia-python python damavand.py
References: references/damavand/notes.md (a lone, nearly symmetrical stratovolcano, flanks 30-35 deg, small flattened
crater top; warm reddish-brown / purple-grey lava with straight radial ribs and gullies; spring snow white to ~3,800 m
with long radial streaks in the gullies; bare treeless steppe slopes, brown-green; Astragalus thorn cushions, poppies;
sheep and goats), ref-2/ref-3/ref-5 (the cone over brown foothills that hide its base); _culture/notes.md (Iran:
flat-roofed mud-brick villages with poplar groves in the valleys, the Haraz road). Brief: the Reyneh/Polour side,
village of flat-roofed mud-brick houses stepped on the slope, Lombardy poplars, sheep, the Haraz road.
Season: late May (snow streaks, poppies). Moving elements marked: clouds, birds, flags, animals, trains (road
vehicles), lights, stars, smoke.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402
from galib import path, smooth_path  # noqa: E402

PEAK = "damavand"
SX, SY = 980, 196        # summit (crater rim centre), 61 % of the width
RIM = 34                 # half-width of the flattened crater top

OVER = {
    "noon": dict(rock=g.ramp_from("#8e6a5e", spread=0.5), hill=g.ramp_from("#9a9460", spread=0.45),
                 far=["#b8a8a8", "#a0909a", "#887a8a"], earth=["#d8b484", "#b8906a", "#8e6c54", "#664e44"],
                 meadow=["#a8b060", "#8a9450", "#6c7a44", "#525c3a"],
                 sky=["#123c94", "#3a74c4", "#8cb8e4", "#e2ecee"]),
    "night": dict(light="right"),
    "dusk": dict(light="right"),
}
NIGHT_RAMPS = dict(rock=["#6a6aa4", "#52548e", "#3c3e76", "#2a2c5e"], hill=["#40467e", "#343a6e", "#282e5c", "#1e224a"],
                   earth=["#3e3e70", "#323262", "#262852", "#1c1e44"], meadow=["#2a3060", "#222852", "#1a1e44", "#141836"],
                   far=["#5a5e98", "#4c5088", "#404478"])


def cone(x):
    """The skyline: straight 32-deg flanks, slightly concave at the foot, a flat crater top with a small notch."""
    d = abs(x - SX)
    if d <= RIM:
        return SY + 3 * math.sin(math.pi * d / RIM) * (1 if x > SX else 0.6)
    u = d - RIM
    return SY + u * 0.60 + 0.00016 * u * u * (1 if x < SX else 1.1)


FOOT = [(-40, 520), (160, 500), (330, 478), (480, 488), (600, 470), (720, 492), (860, 480), (1000, 500), (1130, 486),
        (1260, 470), (1400, 482), (1520, 466), (1660, 480)]
VALLEY = [(-40, 640), (200, 616), (420, 600), (620, 612), (820, 600), (1000, 620), (1200, 604), (1420, 590), (1660, 600)]
NEAR = [(-40, 806), (180, 800), (380, 792), (560, 786), (760, 780), (980, 790), (1200, 774), (1420, 750), (1660, 740)]


def lerp_pts(pts, x):
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        if xa <= x <= xb:
            t = (x - xa) / (xb - xa)
            return ya + (yb - ya) * (0.5 - 0.5 * math.cos(math.pi * t))
    return pts[0][1] if x < pts[0][0] else pts[-1][1]


def poplar(svg, P, x, y, h, seed=0):
    """A Lombardy poplar: a tall closed spindle, lit half toward the light, a short trunk foot."""
    lt = g._side(P)
    w = h * 0.2
    rg = random.Random(seed)
    k = rg.uniform(0.9, 1.1)
    body = [(x, y - h), (x + w * 0.42 * k, y - h * 0.72), (x + w * 0.5, y - h * 0.32), (x + w * 0.24, y - h * 0.08),
            (x - w * 0.24, y - h * 0.08), (x - w * 0.5, y - h * 0.32), (x - w * 0.42 * k, y - h * 0.72)]
    svg.rect(x - w * 0.08, y - h * 0.1, w * 0.16, h * 0.1 + 1, P.deep("wood"))
    svg.p(smooth_path(body), P.ink("broadleaf", 2))
    half = [(x, y - h)] + ([p for p in body if p[0] <= x][1:] if lt < 0 else [p for p in body if p[0] >= x][1:]) + \
        [(x, y - h * 0.08)]
    svg.p(smooth_path(half), P.ink("broadleaf", 1))


g.species("lombardy-poplar", poplar, "broadleaf")


def mudbrick(s, P, x, y, w, h, lt, lights, seed):
    """A flat-roofed mud-brick house: lit front, shaded side, roof parapet lip, one or two small dark openings,
    sometimes a roof-top room (stepped)."""
    rg = random.Random(seed)
    sw = w * 0.32
    front = P.ink("earth", 0) if lt < 0 else P.ink("earth", 1)
    side = P.ink("earth", 2)
    s.rect(x, y - h, w, h + 30, front)
    if lt < 0:
        s.p(path([(x + w, y - h), (x + w + sw, y - h - sw * 0.3), (x + w + sw, y + 30), (x + w, y + 30)]), side)
        s.p(path([(x, y - h), (x + w, y - h), (x + w + sw, y - h - sw * 0.3), (x + sw, y - h - sw * 0.3)]), P.ink("earth", 1))
    else:
        s.p(path([(x, y - h), (x - sw, y - h - sw * 0.3), (x - sw, y + 30), (x, y + 30)]), side)
        s.p(path([(x, y - h), (x + w, y - h), (x + w - sw, y - h - sw * 0.3), (x - sw, y - h - sw * 0.3)]), P.ink("earth", 1))
    s.rect(x - 1, y - h, w + 2, 5, P.ink("earth", 3))     # the parapet shadow line under the roof lip (>= grain)
    if rg.random() < 0.35 and w > 30:
        rw = w * 0.4
        s.rect(x + w * 0.1, y - h - rw * 0.7, rw, rw * 0.7, front)
        pass  # c3 (roof-room lip line = small shape) s.rect(x + w * 0.1 - 1, y - h - rw * 0.7, rw + 2, 5, P.ink("earth", 3))
    if P.night or w >= 46:  # c3: day openings only on the bigger houses (grain budget)
        n = 2 if (w > 34 and P.night) else 1   # by day one opening per house (grain budget)
        for k in range(n):
            wx = x + w * (k + 0.5) / n - 3.2
            if P.night and rg.random() < 0.7:
                s.rect(wx, y - h * 0.62, 8, 9, P["win"])
                lights.append((wx + 3, y - h * 0.6))
            else:
                s.rect(wx, y - h * 0.62, 8, 9, P["win"] if not P.night else P.deep("earth"))


def build(mode, W, H):
    P = g.palette(mode, **OVER.get(mode, {}))
    if mode == "night":
        for k, v in NIGHT_RAMPS.items():
            P[k] = v
    elif mode != "noon":
        for k in ("rock", "hill", "earth", "meadow"):
            P[k] = [g.mix(c, "#c0607a", 0.2) for c in OVER["noon"][k]]
    lt = -1 if P["light"] == "left" else 1
    s = g.Svg(W, H)
    g.sky(s, P, horizon=560)
    if P.night:
        g.night_sky(s, P, seed=41, n=210, ymax=520, moon_xy=(1380, 150),
                    avoid=lambda x, y: y > cone(x) - 8 or math.hypot(x - 1380, y - 150) < 70)
    elif mode == "dusk":
        g.sun_disc(s, P, 1520, 380, 30)
    if not P.night:
        g.cloud(s, P, 1360, 150, 260, 60, 7, "cloud-high", light=lt)
    # c4: the low Alborz cloud removed (calmer sky; the set's busiest-image list)

    # ---- the far Alborz ridges either side (light, low contrast)
    far = [(-40, 470), (120, 440), (260, 456), (360, 430), (470, 452), (560, 470), (700, 500)]
    s.p(smooth_path(far + [(700, 620), (-40, 620)]), P.ink("far", 1))
    far_r = [(1300, 480), (1420, 452), (1520, 462), (1660, 440)]
    s.p(smooth_path(far_r + [(1660, 620), (1300, 620)]), P.ink("far", 1))

    # ---- the cone: warm lava, the shaded side, radial ribs and gullies, spring snow with radial streaks
    xs = list(range(300, 1661, 6))
    top = [(x, cone(x)) for x in xs]
    body = path(top + [(1660, 700), (300, 700)])
    s.p(body, P.ink("rock", 1))
    cid = s.clip(body)
    s.add(f'<g clip-path="url(#{cid})">')
    # the shaded half: from the crater's far rim down a slightly wandering terminator
    if lt < 0:
        term = [(SX + RIM * 0.6, SY + 2), (SX + 40, SY + 90), (SX + 70, SY + 200), (SX + 120, SY + 330), (SX + 170, 720)]
        s.p(path(term + [(1700, 720), (1700, SY - 20)]), P.ink("rock", 2))
    else:
        term = [(SX - RIM * 0.6, SY + 2), (SX - 40, SY + 90), (SX - 70, SY + 200), (SX - 120, SY + 330), (SX - 170, 720)]
        s.p(path(term + [(260, 720), (260, SY - 20)]), P.ink("rock", 2))
    # radial ribs and gullies from below the snow, spindle-shaped (taper at both ends), low contrast: lit ribs on the
    # sun side, darker gullies on the shade side only (no dark slashes across the lit face)
    # c5 (audit-c4: radial spindle ribs read as stripes fanning from the summit): two broad spur faces instead, a
    # paler lit plane on the sun side of each spur, widening to the foothills (feet hidden)
    for (dx0, dx1, w0, w1) in [(-70, -330, 110, 330)]:
        sgn = 1 if lt < 0 else -1
        a0, a1 = SX + dx0 * sgn, SX + dx1 * sgn
        y0 = SY + 110 + abs(dx0) * 0.3
        s.p(path([(a0, y0), (a0 + w0 * 0.5, y0 + 10), (a1 + w1 * 0.5, 720), (a1 - w1 * 0.5, 720), (a0 - w0 * 0.5, y0 + 12)]),
            g.mix(P.ink("rock", 0), P.ink("rock", 1), 0.45))
    # snow: a calm mantle hung from the crater rim with a few broad blunt tongues (c5: pointed fingers read as a
    # starfish/icicles)
    snow_poly = [(x, cone(x) - 1) for x in range(int(SX - 300), int(SX + 301), 6)]
    edge = []
    a_list = list(range(60, -61, -5))
    for i, ang in enumerate(a_list):
        a = math.radians(ang)
        base_r = 104 + 20 * math.cos(a * 3.0)
        r = base_r + 24 * max(0.0, math.sin(a * 6.5 + 2.2)) ** 1.4
        edge.append((SX + math.sin(a) * r * 1.25, SY + math.cos(a) * r))
    edge = [((p[0] + q[0] + r_[0]) / 3, (p[1] + q[1] + r_[1]) / 3) for p, q, r_ in zip([edge[0]] + edge[:-1], edge,
                                                                                        edge[1:] + [edge[-1]])]
    snow = [(x, cone(x) - 1) for x in range(int(edge[-1][0]) + 1, int(edge[0][0]), 6)] + edge
    s.p(path(snow), P.ink("snow", 0))
    sc = s.clip(path(term + ([(1700, 720), (1700, SY - 20)] if lt < 0 else [(260, 720), (260, SY - 20)])))
    s.add(f'<g clip-path="url(#{sc})">')
    s.p(path(snow), P.ink("snow", 2))
    s.add("</g>")
    # sulphur-yellow staining at the crater rim (lit side)
    if False:  # (a sulphur patch at the rim read as a pasted yellow sticker)
        s.p(path([(SX - RIM, cone(SX - RIM) + 2), (SX - 6, cone(SX - 6) + 1), (SX - 10, SY + 12), (SX - RIM - 4, cone(SX - RIM - 4) + 9)]),
            "#e8d27a" if not P.night else P.ink("snow", 1))
    s.add("</g>")

    # ---- the foothills hiding the cone's base: brown-green steppe, a lit and a shaded fold
    fp = [(x, lerp_pts(FOOT, x)) for x in range(-40, 1661, 8)]
    fbody = path(fp + [(1660, 760), (-40, 760)])
    s.p(fbody, P.ink("hill", 1))
    fc = s.clip(fbody)
    s.add(f'<g clip-path="url(#{fc})">')
    # c2 polish: each foothill hump's far side in shade, a broad wedge slanting away from the light from its crest
    # down to the valley (hidden under the valley slope; never a vertical strip)
    for xc in ():  # (evenly slanted fold wedges read as a row of stripes; the band stays one calm plane)
        side = -lt
        run = [(xc + side * u, lerp_pts(FOOT, xc + side * u) + 1) for u in range(0, 131, 10)]
        s.p(path(run + [(xc + side * 260, 700), (xc + side * 70, 700)]), P.ink("hill", 2))
    for (x0, x1) in []:  # (vertical fold shades read as pillars)
        a0 = lerp_pts(FOOT, x0)
        s.p(path([(x0, a0), (x1, lerp_pts(FOOT, x1)), (x1 + 60 * (-lt), 760), (x0 + 30 * (-lt), 760)]) if False else
            smooth_path([(x0 + (x1 - x0) * (0.55 if lt < 0 else 0.0), a0 + 4), (x1 - (x1 - x0) * (0.0 if lt < 0 else 0.45), lerp_pts(FOOT, x1) + 4),
                         (x1 + 40 * (-lt) * -1, 700), (x0 + (x1 - x0) * 0.4, 700)]), P.ink("hill", 2))
    s.add("</g>")

    # ---- the valley side with the Haraz road: tan slope, the road winding with a bus and a truck
    vp = [(x, lerp_pts(VALLEY, x)) for x in range(-40, 1661, 8)]
    vbody = path(vp + [(1660, 900), (-40, 900)])
    s.p(vbody, P.ink("earth", 1))
    vc = s.clip(vbody)
    s.add(f'<g clip-path="url(#{vc})">')
    s.p(smooth_path([(-40, 700), (300, 680), (700, 690), (1100, 676), (1660, 660), (1660, 900), (-40, 900)]), P.ink("meadow", 1))
    road = [(-40, 668), (200, 650), (420, 640), (640, 652), (900, 646), (1150, 632), (1400, 626), (1660, 618)]
    s.add(f'<path d="{smooth_path([(x, y + 9) for x, y in road], close=False)}" stroke="{P.ink("earth", 2)}" '
          f'stroke-width="16" fill="none"/>')   # the road's shaded embankment (c3: one mid step, thicker band)
    s.add(f'<path d="{smooth_path(road, close=False)}" stroke="{P.ink("stone", 1) if not P.night else P.ink("stone", 2)}" '
          f'stroke-width="10" fill="none" stroke-linecap="round"/>')
    s.add("</g>")
    lights = []
    with g.mark(s, "haraz-traffic", "trains"):
        for (bx, by, w, col) in [(1220, 630, 40, "#2a6aa8")]:  # c4: one bus only
            col = col if not P.night else g.mix(col, "#1a1e52", 0.6)
            s.rect(bx, by - 15, w, 13, col)
            s.rect(bx, by - 15, w, 3, g.mix(col, "#ffffff", 0.4))
            for j in (range(int(w / 9)) if P.night else []):
                s.rect(bx + 3 + j * 9, by - 11, 5.5, 4, P["win"] if P.night else g.mix(col, "#ffffff", 0.6))
            if not P.night:  # c3: by day the windows are one pale band (dashes were small shapes)
                s.rect(bx + 3, by - 11, w - 6, 4, g.mix(col, "#ffffff", 0.6))
            s.circle(bx + 8, by - 1, 3.2, P.deep("rock"))
            s.circle(bx + w - 8, by - 1, 3.2, P.deep("rock"))
            if P.night:
                g.glow(s, bx + w + 2, by - 6, 9, P["lamp"], 0.6)

    # ---- Reyneh: flat-roofed mud-brick houses stepped up the near slope (left of centre), poplar groves in
    # the gaps and along the stream below, terraces and a lane
    rg = random.Random(21)
    tiers = [(706, 120, 520, 34, 30), (730, 60, 560, 40, 34), (756, 20, 600, 46, 38), (784, -10, 640, 54, 44)]
    # poplars behind the tiers first
    for (ty, x0, x1, w, hh) in tiers[:1]:   # c4: one grove of poplars behind the village, not a row
        for _ in range(4):
            g.tree(s, P, "lombardy-poplar", rg.uniform(x0, x1), ty - hh * 0.3, rg.uniform(90, 130), seed=rg.randrange(999))
    for ti, (ty, x0, x1, w, hh) in enumerate(tiers):
        # the tier's terrace ground
        s.p(smooth_path([(x0 - 40, ty + 2), (x1 + 40, ty - 4), (x1 + 60, ty + 40), (x0 - 60, ty + 44)]), P.ink("earth", 2 if ti % 2 else 1))
        x = x0 + rg.uniform(0, 20)
        while x < x1:
            k = rg.randint(2, 4)
            for _ in range(k):
                ww = w * rg.uniform(0.85, 1.25)
                mudbrick(s, P, x, ty + rg.uniform(-4, 3), ww, hh * rg.uniform(0.85, 1.2), lt, lights, rg.randrange(999))
                x += ww + rg.uniform(-2, 3)
            x += rg.uniform(30, 70)
            if ti == 2 and x < x1:
                g.tree(s, P, "lombardy-poplar", x - 26, ty + 6, rg.uniform(110, 150), seed=rg.randrange(999))
    # the mosque's small dome and a green flag of the shrine (marked)
    mx, my = 380, 732
    s.rect(mx, my - 50, 60, 50, P.ink("earth", 0))
    s.p(f"M{mx + 6},{my - 50} A24,26 0 0 1 {mx + 54},{my - 50} Z", "#3a8aa0" if not P.night else P.ink("slate", 1))
    s.rect(mx + 66, my - 110, 3, 110, P.deep("wood"))
    with g.mark(s, "shrine-flag", "flags"):
        s.rect(mx + 69, my - 110, 30, 18, "#2a8a4a" if not P.night else g.mix("#2a8a4a", "#1a1e52", 0.62))

    # ---- the near slope: steppe with Astragalus cushions, poppies, a shepherd and his flock, a dog
    np_ = [(x, lerp_pts(NEAR, x)) for x in range(-40, 1661, 8)]
    s.p(path(np_ + [(1660, 1040), (-40, 1040)]), P.ink("meadow", 2))
    s.p(smooth_path([(-40, 900), (400, 880), (900, 910), (1300, 880), (1660, 870), (1660, 1040), (-40, 1040)]), P.ink("meadow", 3))
    for (cx, cy, r) in [(700, 800, 22), (1480, 820, 30), (220, 820, 26), (1100, 900, 34)]:
        top = [(cx - r, cy), (cx - r * 0.7, cy - r * 0.55), (cx, cy - r * 0.72), (cx + r * 0.7, cy - r * 0.5), (cx + r, cy)]
        s.p(smooth_path(top), g.mix(P.ink("meadow", 3), P.ink("earth", 3), 0.5))
        s.p(smooth_path([(cx - r * 0.9 * (-lt), cy - 2), (cx - r * 0.6 * (-lt), cy - r * 0.5), (cx, cy - r * 0.68), (cx, cy - 2)]),
            P.ink("meadow", 1))
    if False:  # c4: the poppy clumps read as coarse red hearts (style-review-c3); removed whole
            px = rg.uniform(560, 1560)
            py = lerp_pts(NEAR, px) + rg.uniform(40, 200)
            for q in range(5):
                s.circle(px + q * 8 - 16, py + (q % 2) * 4, 7.6, P["flag_red"])
    with g.mark(s, "flock", "animals"):
        wool = P.ink("wall", 0) if not P.night else P.ink("wall", 2)
        # c5: the flock varied in size and facing, three dark goats among the sheep (audit-c4: one stamp x 9)
        for k, (sx_, sy_, sc, f) in enumerate([(900, 862, 24, 1), (950, 878, 17, -1), (1010, 858, 21, 1),
                                               (980, 902, 26, 1), (1066, 886, 18, -1), (1130, 868, 22, 1),
                                               (858, 900, 20, -1)]):
            g.quadruped(s, P, sx_, sy_, sc, wool if k not in (1, 4) else P.deep("wood"),
                        kind="sheep" if k not in (1, 4) else "goat", facing=f)
        g.quadruped(s, P, 1200, 880, 16, P.deep("wood"), kind="goat", facing=-1)
    g.person(s, P, 790, 880, 52, coat="#6a3a2a" if not P.night else P.ink("earth", 3), pack=False, light=lt)
    s.rect(800, 830, 3, 52, P.deep("wood"))           # the shepherd's crook
    # framing foreground: a dry-stone field wall across the near slope and a stand of big poplars at the right edge
    wall = [(-40, 968), (300, 958), (640, 972), (980, 990), (1320, 976), (1660, 962)]
    s.p(smooth_path(wall + [(1660, 1000), (-40, 1004)]) if False else
        path([(x, lerp_pts(wall, x)) for x in range(-40, 1661, 10)] +
             [(x, lerp_pts(wall, x) + 22) for x in range(1660, -41, -10)]), P.ink("stone", 1))
    s.p(path([(x, lerp_pts(wall, x) + 12) for x in range(-40, 1661, 10)] +
             [(x, lerp_pts(wall, x) + 22) for x in range(1660, -41, -10)]), P.ink("stone", 2))
    s.rect(-40, 1000, 1700, 40, P.ink("meadow", 3))
    for (tx, th) in [(1500, 300), (1580, 340)]:   # c5: two poplars, lower than the cone (audit-c4: giant comb)
        g.tree(s, P, "lombardy-poplar", tx, lerp_pts(wall, tx) + 4, th, seed=tx)
    if P.night:
        with g.mark(s, "village-lights", "lights"):
            for (x, y) in lights:
                s.rect(x - 3.2, y - 3.5, 8, 9, P["win"])   # (stepped glows on small windows made specks)
    else:
        g.birds(s, P, [(640, 330), (676, 350), (1180, 300)], s=10, name="choughs")
    return s.text()


if __name__ == "__main__":
    if "GA_OUT" not in os.environ:
        sys.exit("export GA_OUT=<night>/renders/golden-age first")
    g.render_set(build, PEAK, hours=("noon", "night", "dusk"), wall_mode="dusk", layers=True)
