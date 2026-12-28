"""Victoria Peak (552 m, Hong Kong) from the Peak's own lookout, as a golden-age travel poster (galib + STYLE.md).

Run: export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age
     nice uv run --with numpy --with pillow --with skia-python python victoria_peak.py
References (references/victoria-peak/): notes.md (a rounded, multi-humped, dark subtropical-forest ridge with radio
masts on the highest hump, Victoria Gap with the anvil/wok-shaped Peak Tower, the Mid-Levels' white residential
towers climbing the slope, Central's glass towers on the waterfront -- Two IFC the tallest with its crowned shaft,
the Bank of China's angular prism with two white masts -- the teal, choppy harbour with green-and-white Star Ferries
and red-sailed junks, Kowloon's towers and hills across the water); ref-1..4 (the hazy blue-green ridge, silver-blue
glass towers and white slabs), ref-3 (the Aqua Luna junk's three red sails), ref-6 (night: every tower lit, IFC's
white shaft, the Bank of China's white edge-lines); _culture/notes.md (Peak Tram, Star Ferry, junk, banyans, black
kites; colours: jade-grey harbour, silver-blue glass, green ferries, red sails, neon nights).
The view is the lead's brief: from the Peak looking north over the harbour. The summit hump with its masts stays the
hero at 62 % of the width (the hill is the frame's anchor); the city is drawn as the user asked for cities: "flat
facades, few colours, one calm band", towers never smaller than the houses beside them.
Moving elements are marked: cloud, kites, boats (ferries, junk), tram, lights, stars, glints.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402

PEAK = "victoria-peak"
SX, SY = 1000, 236          # the summit hump (radio masts) at 62.5 % of the width
# the Peak's ridge, hand-built from the notes: Victoria Gap (Peak Tower) on the left shoulder, the summit hump, a
# second lower hump (High West side) and the ridge running off the right edge; the left flank falls to Mid-Levels
PROFILE = [(470, 1030), (560, 860), (640, 740), (700, 620), (760, 524), (800, 486), (860, 474), (910, 430), (950, 310), (985, 250),
           (1000, 236), (1030, 240), (1080, 266), (1150, 300), (1210, 306), (1270, 292), (1330, 300), (1420, 340),
           (1520, 366), (1620, 376)]


def top(x):
    for (xa, ya), (xb, yb) in zip(PROFILE, PROFILE[1:]):
        if xa <= x <= xb:
            t = (x - xa) / (xb - xa)
            return ya + (yb - ya) * (0.5 - 0.5 * math.cos(math.pi * t))
    return PROFILE[0][1] if x < PROFILE[0][0] else PROFILE[-1][1]


GLASS = {"noon": ["#cfdbe4", "#a2b8cc", "#7290ac", "#4e6a88"], "dusk": ["#f0c8a8", "#c09aa0", "#8a7690", "#5e5674"],
         "night": ["#4a5288", "#363e72", "#282e5e", "#1c224c"]}
RES = {"noon": ["#f4eee2", "#d8d0c4", "#aca4a2", "#807a82"], "dusk": ["#f6d6b8", "#d6b0a0", "#a68890", "#786676"],
       "night": ["#7a7cb0", "#5c5e94", "#40427a", "#2c2e5e"]}
KOW = {"noon": ["#c6cfd8", "#aab6c4"], "dusk": ["#d8b0a8", "#b8949c"], "night": ["#5a62a2", "#4c5492"]}
FOREST = {"noon": ["#6e9a74", "#4e7e60", "#38644e", "#264a3e"], "dusk": ["#8a8a6e", "#66705e", "#4a5652", "#323c44"],
          "night": ["#3a4a84", "#34447e", "#18224c", "#121a42"]}
WATER = {"noon": ["#8ec0b4", "#68a49c", "#3e7e7c", "#2a5c62"], "dusk": ["#d8a890", "#9a8a90", "#5e6680", "#3a4466"],
         "night": ["#2e3a78", "#1e2c62", "#142050", "#0c143a"]}
FERRY_GREEN = {"noon": "#2a7a5a", "dusk": "#3a6a5a", "night": "#1a3040"}
SAIL = {"noon": "#c8382c", "dusk": "#d0482c", "night": "#4a2448"}


def tower(s, x, w, top_, base, ramp, rng, night, sidew=0.3, lit_share=0.7, wins=True, crown=None):
    """A tower in the poster language: a lit front plane (sun from the left) and its shaded side plane to the right,
    a parapet cap -- flat facades, no window grid by day. Night: rows of warm window dashes (60-80 % lit)."""
    fw = w * (1 - sidew)
    s.rect(x, top_, fw, base - top_, ramp[0] if not night else ramp[1])
    s.rect(x + fw, top_, w - fw, base - top_, ramp[2])
    out = []
    if night and wins:
        y = top_ + 8
        while y < base - 6:
            xx = x + 3
            while xx < x + fw - 5:
                ln = rng.uniform(14, 28)
                if rng.random() < lit_share * (0.45 if night == "dusk" else 1.0):
                    s.rect(xx, y, min(ln, x + fw - 3 - xx), 3.2, "#ffcf6a")
                    if rng.random() < 0.05:
                        out.append((xx + ln / 2, y))
                xx += ln + 4
            y += 13
    return out


def build(mode, W, H):
    night = mode == "night"
    wn = True if night else ("dusk" if mode == "dusk" else False)  # tower windows lit at night (and half at dusk)
    P = g.palette(mode, water=WATER[mode], **({"light": "left"} if mode == "dusk" else {}))  # dusk: the sun sets west, on the left
    s = g.Svg(W, H)
    lt = -1 if P["light"] == "left" else 1
    rng = random.Random(7)
    g.sky(s, P, horizon=560)
    mx, my = (1400, 130) if not night else (840, 120)  # night: the moon on the lit (west) side of the Peak
    if night:
        g.night_sky(s, P, seed=41, n=130, ymax=470, avoid=lambda x, y: math.hypot(x - mx, y - my) < 90 or y > top(x) - 12)
        g.moon(s, P, mx, my, 30, crescent=True, halo=False)
    else:
        g.cloud(s, P, 1330, 150, 250, 52, 13, "cloud", light=lt, tone=1)

    # ---- far: Kowloon's hills (Tai Mo Shan, Lion Rock's crouching head, Beacon Hill), silhouettes only
    far = [(-10, 430), (120, 412), (260, 384), (360, 400), (430, 396), (470, 372), (500, 366), (530, 382), (600, 410),
           (700, 416), (820, 396), (940, 412), (1100, 420), (1620, 426)]
    s.p(g.smooth_path(far + [(1620, 540), (-10, 540)]), P.ink("far", 1))
    # ---- Kowloon across the water: one calm band of far towers, a few tall (ICC the tallest), flat light planes
    kw = KOW[mode]
    x = -10
    lights, klights = [], []
    while x < 1000:
        w = rng.uniform(22, 46)
        h = rng.uniform(16, 44) if not (300 < x < 346) else 86
        s.rect(x, 500 - h, w * 0.72, h + 2, kw[0])
        s.rect(x + w * 0.72, 500 - h, w * 0.28, h + 2, kw[1])
        if night:
            for k in range(int(h // 12)):
                if rng.random() < 0.7:
                    s.rect(x + 3, 500 - h + 6 + k * 12, w * 0.72 - 6, 2.6, "#ffcf6a")
            klights.append((x + w * 0.36, 500 - h * 0.4, 0.55))
        x += w + rng.uniform(0, 6)
    # ---- the harbour: teal, choppy, wide (gradient water only), Kowloon's waterline broken
    g.sea(s, P, 500, whitecaps=12, name="harbour")
    g.waterline(s, P, 501, seed=3, ink=P.ink("water", 3))
    if night:
        g.streaks(s, P, klights[::2], 500, H=640, name="harbour-streaks")
    # the boats: a Star Ferry (green hull, white decks, green trim), a red-sailed junk, a second ferry far off
    with g.mark(s, "star-ferry", "boats"):
        for (fx, fy, fw) in [(540, 604, 64), (150, 556, 36)]:
            s.p(g.path([(fx - fw / 2, fy - fw * 0.1), (fx + fw / 2, fy - fw * 0.1), (fx + fw * 0.44, fy), (fx - fw * 0.44, fy)]),
                FERRY_GREEN[mode])
            s.rect(fx - fw * 0.4, fy - fw * 0.24, fw * 0.8, fw * 0.14, RES[mode][0] if not night else RES[mode][1])
            s.rect(fx - fw * 0.3, fy - fw * 0.33, fw * 0.6, fw * 0.09, RES[mode][1] if not night else RES[mode][2])
            s.rect(fx - fw * 0.4, fy - fw * 0.13, fw * 0.8, max(2.0, fw * 0.035), FERRY_GREEN[mode])
            if night:
                s.rect(fx - fw * 0.36, fy - fw * 0.21, fw * 0.72, 3, "#ffcf6a")
                lights.append((fx, fy - fw * 0.2))
    with g.mark(s, "junk", "boats"):  # three battened red sails (ref-3), a dark hull with a raised stern
        jx, jy, jw = 300, 596, 58
        hull = P.ink("wood", 2)
        s.p(g.path([(jx - jw / 2, jy - 12), (jx - jw * 0.3, jy - 8), (jx + jw * 0.4, jy - 8), (jx + jw / 2, jy - 16),
                    (jx + jw * 0.42, jy), (jx - jw * 0.4, jy)]), hull)
        for (sx_, sh, sw_) in [(-0.26, 40, 20), (0.04, 52, 26), (0.3, 34, 18)]:
            bx = jx + jw * sx_
            s.p(g.path([(bx, jy - 9), (bx, jy - 9 - sh), (bx + sw_ * 0.9, jy - 9 - sh * 0.86), (bx + sw_, jy - 11)]), SAIL[mode])
            s.p(g.path([(bx + sw_ * 0.5, jy - 9 - sh * 0.93), (bx + sw_ * 0.9, jy - 9 - sh * 0.86), (bx + sw_, jy - 11),
                        (bx + sw_ * 0.5, jy - 10)]), g.mix(SAIL[mode], "#000000", 0.2))
        if night:
            s.circle(jx + jw * 0.4, jy - 18, 3, "#ffcf6a")
    if not night:
        g.glints(s, P, 420, 520, 616, 50, 120, seed=5, name="sun-glints", n=8)

    # ---- Central on the waterfront below: one calm band of glass towers, the Bank of China and Two IFC its heroes
    gl = GLASS[mode]
    rows = [(-10, 62, 690), (52, 40, 646), (100, 70, 704), (176, 44, 628), (232, 58, 670), (300, 36, 706), (336, 40, 644),
            (500, 54, 632), (560, 36, 694), (600, 52, 660)]
    for (tx, tw, tt) in rows:
        lights += tower(s, tx, tw, tt, 860, gl, rng, wn)
    # the Bank of China: an angular prism (front cut by one diagonal facet), two white masts
    bx, bw, bt = 380, 66, 548
    tower(s, bx, bw, bt + 40, 860, gl, rng, wn, wins=True)
    s.p(g.path([(bx, bt + 40), (bx + bw * 0.7, bt), (bx + bw * 0.7, bt + 40)]), gl[0] if not night else gl[1])
    s.p(g.path([(bx + bw * 0.7, bt), (bx + bw, bt + 50), (bx + bw * 0.7, bt + 50)]), gl[2])
    s.p(g.path([(bx + 4, bt + 100), (bx + bw * 0.7 - 2, bt + 52), (bx + bw * 0.7 - 2, bt + 60), (bx + 4, bt + 108)]),
        gl[1] if not night else "#e8ecff")
    for mxx in (bx + bw * 0.62, bx + bw * 0.76):
        s.rect(mxx, bt - 38, 4, 40, RES[mode][0] if not night else "#e8ecff")
    # Two IFC: the tallest, a tapering shaft in setbacks and a crown of fins (outside the title box)
    ix, iw, it = 660, 58, 500
    tower(s, ix, iw, it + 70, 860, gl, rng, wn, lit_share=0.8)
    tower(s, ix + 6, iw - 12, it + 24, it + 72, gl, rng, wn, wins=False)
    tower(s, ix + 12, iw - 24, it, it + 26, gl, rng, wn, wins=False)
    for k in range(3):
        s.rect(ix + 14 + k * 9, it - 16 - (6 if k == 1 else 0), 5, 18 + (6 if k == 1 else 0), gl[0] if not night else "#e8ecff")
    if night:
        s.rect(ix + 4, it + 74, 6, 780 - it, "#e8ecff")  # IFC's white shaft line (ref-6)
    # the slope below Central's towers (Mid-Levels' lower streets under trees) hides their feet; a band of low
    # white residential slabs on it, nearer and so a little larger than Central's
    fo = FOREST[mode]
    s.p(g.smooth_path([(-10, 790), (200, 784), (420, 776), (640, 760), (760, 740), (760, 1030), (-10, 1030)]), fo[2])
    rr = RES[mode]
    for (tx, tw, tt) in [(-10, 66, 742), (74, 52, 768), (140, 60, 730), (226, 48, 756), (300, 64, 738), (388, 52, 762),
                         (456, 58, 734)]:
        lights += tower(s, tx, tw, tt, 1000, rr, rng, wn, sidew=0.34)
        s.rect(tx + 3, tt - 6, tw * 0.36, 6, rr[1])

    # ---- the Peak: dark subtropical forest, lit west flank, shaded face right of the summit fall line (stepped spur
    # edge), the second hump's own shade, the masts on the summit, the Peak Tower in Victoria Gap
    fo = FOREST[mode]
    sky_line = [(x, top(x)) for x in range(460, 1621, 5)]
    body = sky_line + [(1620, 1030), (460, 1030)]
    s.p(g.path(body), fo[1])
    hc = s.clip(g.path(body))
    s.add(f'<g clip-path="url(#{hc})">')
    shade = [(SX + 6, SY), (1040, 330), (1020, 420), (1080, 520), (1060, 640), (1140, 760), (1200, 1030), (1620, 1030), (1620, 300)]
    s.p(g.path(shade), fo[2])
    s.p(g.path([(1270, 292), (1320, 380), (1300, 470), (1370, 560), (1620, 560), (1620, 300)]), fo[3])
    # the lit flank: one broad paler face on the Gap's slope toward the light
    s.p(g.path([(560, 860), (640, 740), (700, 620), (760, 524), (800, 486), (830, 560), (780, 700), (720, 860), (620, 1030), (470, 1030)]), fo[0])
    # c4 polish: the Peak's road (Lugard/Harlech Road) contouring round the right hump as one pale line, and a few
    # Peak villas along it (low white blocks at the Mid-Levels' scale, trees behind them) -- the hill's right half
    # was one plain green mass
    road = [(x, top(x) + 96 + 14 * math.sin((x - 1040) / 120.0)) for x in range(1030, 1630, 20)]
    s.p(g.smooth_path(road + [(x, y + 7) for x, y in road[::-1]]), RES[mode][1] if not night else fo[0])
    for k, (vx, vw, vh) in enumerate([(1170, 56, 34), (1310, 48, 30), (1470, 62, 36)]):
        vy = top(vx) + 96 + 14 * math.sin((vx - 1040) / 120.0) - 2
        g.broadleaf(s, vx + vw * 0.8, vy, vh * 1.7, fo[0], fo[2], light=lt, seed=40 + k)
        lights += tower(s, vx, vw, vy - vh, vy, RES[mode], rng, wn, sidew=0.34, lit_share=0.75)
        s.rect(vx - 3, vy - vh - 5, vw + 6, 5, RES[mode][1] if not night else RES[mode][2])  # flat roof slab, eaves
    s.add("</g>")
    # the masts on the summit (white, red tips; red aviation lights at night)
    for (mx_, mh) in [(992, 74), (1018, 56)]:
        s.rect(mx_ - 2, top(mx_) - mh, 4, mh + 4, RES[mode][1] if not night else RES[mode][2])
        s.rect(mx_ - 3, top(mx_) - mh - 6, 6, 7, "#c8382c" if not night else "#ff6a5a")
    # the Peak Tower (the wok): a dark plinth, a wide up-turned bowl on top, lit side toward the sun
    px, py = 836, 484
    s.rect(px - 22, py - 26, 44, 28, RES[mode][2])
    s.p(g.smooth_path([(px - 62, py - 58), (px - 40, py - 30), (px, py - 24), (px + 40, py - 30), (px + 62, py - 58),
                       (px + 40, py - 50), (px, py - 47), (px - 40, py - 50)]), RES[mode][0] if not night else RES[mode][1])
    s.p(g.path([(px + 20, py - 28), (px + 40, py - 30), (px + 62, py - 58), (px + 40, py - 50), (px + 20, py - 47)]), RES[mode][2])
    if night:
        s.rect(px - 40, py - 46, 80, 4, "#ffcf6a")
    # the Peak Tram: its track down the Gap's flank to the Mid-Levels, one green-and-cream car climbing (marked)
    a, b = (812, 500), (560, 900)
    s.p(g.path([(a[0] - 4, a[1]), (a[0] + 4, a[1]), (b[0] + 5, b[1]), (b[0] - 5, b[1])]), RES[mode][2])
    with g.mark(s, "peak-tram", "trains"):
        t = 0.42
        cx, cy = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        ux, uy = (a[0] - b[0]), (a[1] - b[1])
        n = math.hypot(ux, uy)
        ux, uy = ux / n, uy / n
        L, Hh = 40, 18
        corners = [(cx - ux * L / 2, cy - uy * L / 2), (cx + ux * L / 2, cy + uy * L / 2),
                   (cx + ux * L / 2 - Hh * 0.95, cy + uy * L / 2 - 4), (cx - ux * L / 2 - Hh * 0.95, cy - uy * L / 2 - 4)]
        s.p(g.path([(x_ - 2, y_) for x_, y_ in corners]), "#2a6a4a" if not night else "#24305a")
        s.p(g.path([(x_ - 2 - Hh * 0.5 * (i >= 2), y_ - 2 * (i >= 2)) for i, (x_, y_) in enumerate(corners)]),
            "#efe2c0" if not night else "#ffcf6a")

    # ---- Mid-Levels: one cluster of white residential towers climbing the lower flank (nearer, so taller than
    # Central's), trees in the gaps
    rr = RES[mode]
    for (tx, tw, tt, tb) in [(566, 40, 712, 960), (610, 46, 736, 980), (720, 40, 760, 990), (764, 46, 790, 1000),
                             (814, 40, 830, 1010)]:
        lights += tower(s, tx, tw, tt, tb, rr, rng, wn, sidew=0.34)
        s.rect(tx + 2, tt - 6, tw * 0.4, 6, rr[1])  # the lift house on the roof
    for k, (cx, cy, h_) in enumerate([(520, 930, 120), (690, 935, 104), (880, 940, 116), (360, 925, 110), (200, 930, 96)]):
        g.broadleaf(s, cx, cy, h_, fo[0] if not night else fo[1], fo[1] if not night else fo[2], light=lt, seed=60 + k)

    # ---- the near band: the lookout's bank under banyans, a white railing, visitors, the darkest band
    near = [(x, 900 + 30 * math.sin((x + 140) / 300.0) - 0.02 * x) for x in range(-10, 1621, 20)]
    s.p(g.smooth_path(near + [(1620, 1040), (-10, 1040)]), fo[3])
    rail_y = lambda x: 920 - 0.02 * x + 30 * math.sin((x + 140) / 300.0) - 26  # noqa: E731
    rail = RES[mode][0] if not night else RES[mode][2]
    s.p(g.smooth_path([(x, rail_y(x)) for x in range(-10, 1621, 40)] + [(x, rail_y(x) + 5) for x in range(1620, -11, -40)]), rail)
    for x in range(30, 1600, 90):
        s.rect(x - 2, rail_y(x), 5, 28, rail)
    # a paved lookout walk in front of the railing (pale band), visitors at the rail
    s.p(g.smooth_path([(x, rail_y(x) + 46) for x in range(-10, 1621, 40)] + [(1620, 1040), (-10, 1040)]),
        g.mix(rr[1], "#b08a60", 0.45) if not night else g.mix(fo[3], rr[3], 0.5))
    with g.mark(s, "visitors", "people"):
        for (vx, h_, coat) in [(880, 50, "#c8382c"), (930, 46, "#2a6aa8"), (1210, 52, "#e8b84a")]:
            g.person(s, P, vx, rail_y(vx) + 60, h_, coat=coat if not night else P.ink("wall", 2), pack=False, light=lt)
    # the banyans (Ficus microcarpa): a broad dark crown, a short trunk, curtains of aerial roots, framing both edges
    for (bx, by, bw, bh, flip) in [(120, 760, 300, 190, 1), (1500, 800, 260, 170, -1)]:
        trunk = P.ink("wood", 2)
        s.p(g.path([(bx - 26, 1040), (bx - 18, by + 20), (bx + 14, by + 20), (bx + 30, 1040)]), trunk)
        for k in range(6):  # aerial roots: tapering strands, >= 4 units wide
            rx = bx - bw * 0.42 + k * bw * 0.17
            s.p(g.path([(rx - 2.5, by + 30), (rx + 2.5, by + 30), (rx + 2, by + 120 + (k * 37) % 70), (rx - 2, by + 120 + (k * 37) % 70)]), trunk)
        crown = [(bx - bw * 0.55, by + 30), (bx - bw * 0.5, by - bh * 0.2), (bx - bw * 0.3, by - bh * 0.6), (bx, by - bh * 0.72),
                 (bx + bw * 0.3, by - bh * 0.62), (bx + bw * 0.52, by - bh * 0.25), (bx + bw * 0.56, by + 30),
                 (bx + bw * 0.36, by + 48), (bx + bw * 0.12, by + 34), (bx - bw * 0.1, by + 52), (bx - bw * 0.34, by + 38)]
        s.p(g.smooth_path(crown), fo[3] if not night else P.ink("conifer", 2))
        lit = [(bx - bw * 0.48, by - bh * 0.15), (bx - bw * 0.3, by - bh * 0.56), (bx - bw * 0.02, by - bh * 0.68),
               (bx - bw * 0.06, by - bh * 0.3), (bx - bw * 0.3, by - bh * 0.02)]
        s.p(g.smooth_path(lit), fo[2] if not night else P.ink("conifer", 1))
    # black kites wheeling over the harbour (marked)
    if not night:
        g.birds(s, P, [(760, 330), (796, 316), (1180, 420)], s=10)
    else:
        with g.mark(s, "lamps", "lights"):
            for x in (260, 700, 1080, 1380):
                g.lamp(s, P, x, rail_y(x) - 6, glow=False)
        pass
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age first")
    g.render_set(build, PEAK, hours=("noon", "night", "dusk"), wall_mode="noon", out=os.environ["GA_OUT"], layers=True)
