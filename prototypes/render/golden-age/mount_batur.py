"""Mount Batur (1,717 m) from Trunyan on Lake Batur, Bali -- golden-age poster on galib + STYLE.md.

Run:  export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age
      nice uv run --with numpy --with pillow --with skia-python python mount_batur.py
References (references/mount-batur/): ref-1 (the cone across the lake from the Trunyan shore: broad double summit,
olive-brown upper cone, green lower flanks, the long level caldera wall), ref-2 (the wide lake, Abang's forested
cliffs framing), ref-3 (the 1968 black blocky lava with grass, casuarina), ref-4 (karamba fish rafts, shore houses),
ref-5 (taru menyan), ref-6 (jetty, orange-tiled pavilion). _culture/notes.md: Bali Aga temple walls of grey paras,
split gates (candi bentar), meru with black ijuk thatch, penjor poles, canang sari offerings, frangipani, jukung
outriggers, rice terraces, Kintamani lights on the rim; the sunrise trek climbs in the dark (headlamps).
The cone is drawn bigger than true (it is ~7 deg high from Trunyan): the mountain is the hero; the lake and the level
caldera wall keep the scene wide and low as in the photos.
Moving elements (galib.mark): cloud, birds, boats, glints, streaks, flags (penjor), lights, headlamps, stars, smoke.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402
from galib import path, mix  # noqa: E402
from poster import smooth_path  # noqa: E402

PEAK = "mount-batur"
SX, SY = 975, 250
# hand-traced from ref-1 (summit mapped to (975, 250), one scale): broad, slightly notched double top, the
# western top lower and left, long concave flanks running out to the far shore
PROFILE = [(330, 648), (430, 626), (530, 592), (620, 548), (700, 494), (770, 430), (826, 362), (866, 306),
           (890, 290), (912, 300), (936, 272), (962, 252), (990, 250), (1020, 262), (1062, 300), (1120, 352),
           (1200, 414), (1300, 480), (1420, 548), (1540, 604), (1640, 636)]
SHORE = 648      # far shore line
NEAR = 880       # Trunyan shore (near)


def top(x):
    for (xa, ya), (xb, yb) in zip(PROFILE, PROFILE[1:]):
        if xa <= x <= xb:
            t = (x - xa) / (xb - xa)
            return ya + (yb - ya) * t
    return PROFILE[0][1] if x < PROFILE[0][0] else PROFILE[-1][1]


def rim_y(x):
    """The level caldera wall behind the cone (flat-topped, a little higher to the north/right)."""
    return 500 - 0.018 * x + 6 * math.sin(x / 90.0) + 4 * math.sin(x / 37.0)


g.species("casuarina", g.conifer, "hill", w=0.2, tiers=0)

DAY = dict(
    water=["#9edcc8", "#58b0a6", "#2e8486", "#1c5c68"],
    hill=["#9cb462", "#73944e", "#527446", "#36523a"],           # the cone's green lower flanks
    far=["#8aa684", "#6c8c72", "#52725e"],                       # caldera wall, forested, hazy
    scoria=["#b29a7c", "#8e7662", "#6c584e", "#4c3e3a"],
    lava=["#5e504a", "#3e3432", "#2c2426", "#1e181a"],
    thatch=["#5a524a", "#3e3834", "#2a2624", "#1c1918"],         # ijuk: black sugar-palm fibre
    stone=["#b4aea2", "#8e897e", "#6a665e", "#4c4844"],          # grey paras
    brick=["#d0805a", "#b06448", "#8a4a3a", "#62362e"],
    rice=["#c4d46a", "#9cbc52", "#78a046", "#567a3c"],
    sand=["#968a7c", "#7a6e62", "#5e554c"],                      # dark volcanic sand
    frangi=["#fbf6e6", "#f2d47a", "#d8b05a"],
)
NIGHT = g.night_of(DAY)
NIGHT.update(far=["#5a62a0", "#4a5290", "#3c4480"], scoria=["#7276ac", "#565a90", "#3a3e70", "#262a58"],
             sand=["#4e4e7c", "#3c3c6a", "#2e2e5a"],
             hill=["#2c3466", "#242a58", "#1c2248", "#14183c"], water=["#2a3672", "#1e2a60", "#142050", "#0c143a"],
             frangi=["#9a9cc8", "#7a7aa8", "#5a5a88"])
DAWN = {k: [mix(c, "#8a6aa8", 0.28) for c in v] for k, v in DAY.items()}
DAWN.update(water=["#f2c4ae", "#b49cb8", "#7a76a6", "#4e4e86"], scoria=["#c8907a", "#9a6e6a", "#6e5262", "#4a3a50"])
OVER = {"noon": DAY, "night": NIGHT, "dawn": DAWN}


def build(mode, W, H):
    P = g.palette(mode, **OVER[mode])
    s = g.Svg(W, H)
    lt = -1 if P["light"] == "left" else 1
    night, dawn = P.night, mode == "dawn"
    mk = s.mark()
    g.sky(s, P, horizon=640)
    moon = (720, 128)
    if night:
        g.night_sky(s, P, seed=17, n=190, ymax=470, moon_xy=moon,
                    avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 80 or y > rim_y(x) - 10 or y > top(x) - 12)
    # dawn: the sun rises behind the viewer (Trunyan looks WNW), so no disc: the cone takes the first light
    # ---- caldera wall: one long level dark-green band (far: light, low contrast), forest texture as a few
    # broad stand edges, a notch with Penelokan's houses on the rim at the left
    rim = [(x, rim_y(x)) for x in range(-10, 1621, 10)]
    s.p(path(rim + [(1620, SHORE + 4), (-10, SHORE + 4)]), P.ink("far", 0))
    for (x0, x1, dy) in []:  # spurs dropped: as tapered shade planes they read as round humps
        sp = [(x, rim_y(x) + dy + 10 * math.sin(x / 47.0) + (SHORE - rim_y(x) - dy) * (1 - math.sin(math.pi * (x - x0) / (x1 - x0)) ** 0.5))
              for x in range(x0, x1 + 1, 12)]
        s.p(path(sp + [(x1, SHORE + 4), (x0, SHORE + 4)]), P.ink("far", 1))
    # (Penelokan on the rim shows only as its string of lights at night: by day its roofs read as a floating ribbon)
    # ---- noon cloud building on the rim at the right (ref-4: cumulus by late morning), marked
    # (no cloud: a lone cumulus over the rim read as a flat-bottomed floating lens)
    # ---- the cone: green lower flanks, olive-brown scoria above, shade face on the right, radial gullies
    sky_line = [(x, top(x)) for x in range(330, 1641, 6)]
    cone = sky_line + [(1640, SHORE + 6), (330, SHORE + 6)]
    s.p(path(cone), P.ink("hill", 1))
    shade = [(SX + 4, SY + 2)] + [(x, top(x)) for x in range(SX + 10, 1641, 8)] + [(1640, SHORE + 6), (1180, SHORE + 6),
                                                                                    (1090, 470), (1030, 330)]
    if lt > 0:
        shade = [(2 * SX - x, y) for x, y in shade]
    s.p(path(shade), P.ink("hill", 2))

    def scoria_edge(x):  # where the bare ash/scoria gives way to casuarina scrub
        return 420 + 0.16 * abs(x - SX) + 10 * math.sin(x / 33.0)
    sc = [(x, top(x)) for x in range(640, 1361, 6)]
    sc_low = [(x, max(top(x) + 6, scoria_edge(x))) for x in range(1360, 639, -6)]
    scd = path(sc + sc_low)
    s.p(scd, P.ink("scoria", 0))
    cid = s.clip(scd)
    s.add(f'<g clip-path="url(#{cid})">')
    s.p(path(shade), P.ink("scoria", 2))
    # erosion gullies: narrow at the rim, widening to a blunt foot, along the fall line
    # c5: the narrow gully streaks read as radial stripes; ONE broad spur face on the lit flank instead
    s.p(path([(912, top(912) + 4), (936, top(936) + 6), (900, 360), (860, 450), (760, 470), (820, 380)]), P.ink("scoria", 1))
    for (x0, lean, w1, col) in []:
        y0 = top(x0) + 8
        L = 220
        pts_l = [(x0 + lean * t - (3 + w1 * t) * 0.4, y0 + L * t) for t in (0, 0.3, 0.6, 1)]
        pts_r = [(x0 + lean * t + (3 + w1 * t) * 0.6, y0 + L * t) for t in (1, 0.6, 0.3, 0)]
        s.p(path(pts_l + pts_r), P.ink("scoria", col))
    s.add("</g>")
    # casuarina scrub tips along the scoria edge (a ragged tree line, not a ruled band)
    rng = random.Random(21)
    x = 650
    while x < 1350:
        yb = scoria_edge(x) + 8
        if yb > top(x) + 14:
            h = rng.uniform(14, 22)
            s.p(path([(x - h * 0.22, yb), (x, yb - h), (x + h * 0.22, yb)]),
                P.ink("hill", 1) if (x < SX) == (lt < 0) else P.ink("hill", 2))
        x += rng.uniform(10, 22)
    # ---- the black 1968 lava fields on the west (left) flank: two blocky tongues from flank vents down to the
    # shore, patched with grass (ref-3); lit block tops toward the sun
    for (vx, vy, w0, w1, seed) in [(770, 470, 26, 130, 3), (640, 548, 22, 96, 8)]:
        lr = random.Random(seed)
        n = 9
        left, right = [], []
        for k in range(n + 1):
            t = k / n
            y = vy + (SHORE + 2 - vy) * t
            cx = vx - 1.35 * (y - vy)   # follows the fall line down the west flank
            hw = (w0 + (w1 - w0) * t ** 0.8) / 2
            lob = 16 * math.sin(k * 2.1) * t + 6 * math.sin(k * 4.3) * t  # c5: a ragged lobed edge
            left.append((cx - hw - lob, y - hw * 0.35))
            right.append((cx + hw + lob * 0.6, y + hw * 0.35))
        lv = path(left + right[::-1])
        s.p(lv, P.ink("lava", 1))
        lc = s.clip(lv)
        s.add(f'<g clip-path="url(#{lc})">')
        for k in range(4):  # c5: a few big blocky flow lobes (lit top, dark front), not a tiled cobble stipple
            t = (k + 0.6) / 4.6
            by = vy + (SHORE - vy) * t
            bx = vx - 1.35 * (by - vy) + lr.uniform(-12, 12)
            r = (w0 + (w1 - w0) * t) * 0.42
            s.p(path([(bx - r * 1.3, by + r * 0.3), (bx - r * 1.0, by - r * 0.35), (bx - r * 0.2, by - r * 0.55),
                      (bx + r * 0.7, by - r * 0.4), (bx + r * 1.2, by + r * 0.1), (bx + r * 0.9, by + r * 0.5), (bx - r * 0.6, by + r * 0.6)]),
                P.ink("lava", 2))
            s.p(path([(bx - r * 1.0, by - r * 0.35), (bx - r * 0.2, by - r * 0.55), (bx + r * 0.7, by - r * 0.4),
                      (bx + r * 0.5, by - r * 0.1), (bx - r * 0.7, by - r * 0.05)]), P.ink("lava", 0))
        for k in range(3):  # grass and young trees on the old lava
            by = lr.uniform(vy + 40, SHORE - 6)
            bx = vx - 1.35 * (by - vy) + lr.uniform(-50, 50)
            r = lr.uniform(7, 12)
            s.p(smooth_path([(bx - r * 1.5, by), (bx - r * 0.6, by - r * 0.6), (bx + r * 0.6, by - r * 0.5), (bx + r * 1.5, by)]),
                P.ink("hill", 2))
        s.add("</g>")
    # ---- far shore: Toya Bungkah and Songan as one low band of roofs, shore trees, hot-spring pavilions
    # c5: small irregular roof clusters at slightly different heights, trees between (far_town read as a row of lumps)
    fr_ = random.Random(14)
    for (cx_, n_) in [(838, 3), (905, 4), (985, 2), (1150, 4), (1236, 3), (1310, 2)]:
        lift = fr_.uniform(0, 9)
        if lift > 2:  # the clusters set higher sit on a low green knoll (drawn first, roofs on it)
            s.p(smooth_path([(cx_ - n_ * 14, SHORE + 4), (cx_ - n_ * 6, SHORE + 2 - lift), (cx_ + n_ * 12, SHORE + 2 - lift),
                             (cx_ + n_ * 20, SHORE + 4)]), P.ink("hill", 2))
        x_ = cx_ - n_ * 9
        for j in range(n_):
            w_ = fr_.uniform(14, 22)
            h_ = w_ * 0.45
            yb_ = SHORE + 3 - lift - fr_.uniform(0, 4)
            s.p(path([(x_, yb_), (x_, yb_ - h_ * 0.5), (x_ + w_ * 0.5, yb_ - h_), (x_ + w_, yb_ - h_ * 0.5), (x_ + w_, yb_)]),
                P.ink("stone", 0) if j % 2 == 0 else P.ink("brick", 0))
            s.p(path([(x_ + w_ * 0.5, yb_ - h_), (x_ + w_, yb_ - h_ * 0.5), (x_ + w_, yb_), (x_ + w_ * 0.6, yb_)]),
                P.ink("stone", 1) if j % 2 == 0 else P.ink("brick", 1))
            x_ += w_ + fr_.uniform(2, 8)
    for (x0, x1, h, seed) in []:
        g.far_town(s, P, x0, x1, SHORE + 2, h, seed=seed)
    tr = random.Random(5)
    for k in range(22):
        x = tr.uniform(780, 1500)
        if 1010 < x < 1120:
            continue
        h = tr.uniform(14, 22)
        s.p(path([(x - h * 0.25, SHORE + 3), (x, SHORE + 3 - h), (x + h * 0.25, SHORE + 3)]), P.ink("hill", 3))
    # ---- the lake: green-turquoise, a faint broken mirror (calm only at dawn), fish rafts, a jukung
    g.lake(s, P, SHORE + 4, H=H, mirror_from=mk, tint_alpha=0.86 if mode == "noon" else (0.45 if dawn else 0.6))
    g.waterline(s, P, SHORE + 5, seed=3, ink=P.ink("water", 3) if not night else P.ink("hill", 3))
    # karamba: bamboo raft squares in two rows offshore with a small net hut (ref-4)
    for (rx, ry, n) in [(1150, 682, 5), (1200, 698, 4)]:
        for k in range(n):
            x = rx + k * 30
            s.p(path([(x, ry), (x + 24, ry), (x + 27, ry + 5), (x + 3, ry + 5)]), P.ink("wood", 1))
            s.p(path([(x + 5, ry + 1), (x + 20, ry + 1), (x + 21, ry + 3.5), (x + 6, ry + 3.5)]), P.ink("water", 2))
        s.p(path([(rx + 8, ry), (rx + 8, ry - 9), (rx + 14, ry - 13), (rx + 20, ry - 9), (rx + 20, ry)]), P.ink("thatch", 1))
    if not night:
        g.glints(s, P, 1050, SHORE + 30, 840, 120, 420, seed=4, name="lake-glints", n=26)
    # jukung outrigger canoe with its striped sail, crossing to Trunyan (marked)
    with g.mark(s, "jukung", "boats"):
        jx, jy, jw = 660, 776, 120
        hull = P.ink("wall", 0) if not night else P.ink("wall", 2)
        s.p(path([(jx - jw / 2, jy - 10), (jx - jw * 0.36, jy - 4), (jx + jw * 0.36, jy - 4), (jx + jw / 2, jy - 12),
                  (jx + jw * 0.4, jy), (jx - jw * 0.42, jy)]), hull)
        s.p(path([(jx - jw * 0.4, jy - 2), (jx + jw * 0.38, jy - 2), (jx + jw * 0.36, jy), (jx - jw * 0.38, jy)]), P.ink("brick", 1))
        for ax in (-0.22, 0.22):  # cadik arms and the bamboo floats
            s.p(path([(jx + jw * ax - 2, jy - 8), (jx + jw * ax + 2, jy - 8), (jx + jw * ax + 4, jy + 9), (jx + jw * ax, jy + 9)]),
                P.ink("wood", 2))
        s.p(path([(jx - jw * 0.34, jy + 8), (jx + jw * 0.34, jy + 8), (jx + jw * 0.32, jy + 12), (jx - jw * 0.32, jy + 12)]),
            P.ink("wood", 1))
        s.p(path([(jx, jy - 6), (jx + 4, jy - 74), (jx + 46, jy - 16)]), P.ink("brick", 0) if not night else P.ink("brick", 2))
        s.p(path([(jx + 2, jy - 40), (jx + 26, jy - 28), (jx + 46, jy - 16), (jx, jy - 22)]), P.ink("frangi", 1) if not night else P.ink("brick", 3))
        s.p(path([(jx - 2, jy - 6), (jx + 2, jy - 6), (jx + 5, jy - 78), (jx + 2, jy - 78)]), P.ink("wood", 2))
    # ---- Abang's forested, terraced slope rising at the right edge (frames the view; rice terraces + palms)
    ab = [(1180, H + 10), (1240, 920), (1320, 830), (1400, 760), (1480, 700), (1560, 660), (1640, 640), (1640, H + 10)]
    abd = smooth_path(ab)
    s.p(abd, P.ink("rice", 2))
    ac = s.clip(abd)
    s.add(f'<g clip-path="url(#{ac})">')
    tr = random.Random(9)
    k = 0
    yb = 650.0
    while yb < H:  # terraces: curved bands following the contour, a lit lip and a shaded riser, varied heights
        th = (12 + (yb - 650) * 0.06) * tr.choice((0.6, 1.0, 1.7, 2.4)) + tr.uniform(-2, 3)  # c5: unequal widths
        bow = tr.uniform(10, 26)
        up = [(x, yb + bow * math.sin((x - 1180) / 460 * math.pi) - (x - 1180) * 0.12) for x in range(1150, 1661, 20)]
        lo = [(x, y + th) for x, y in up][::-1]
        if night:  # the paler moonlit terraces give the night its third land value step
            s.p(path(up + lo), P.ink("rice", 1 if k % 3 else 2))
            s.p(path(up + [(x, y + max(5, th * 0.22)) for x, y in up][::-1]), P.ink("rice", 2 if k % 3 else 3))
        else:
            s.p(path(up + lo), P.ink("rice", 1 if k % 4 != 2 else 0))
            if k % 3 == 0:  # c5: a dark riser on a few terraces only
                s.p(path(up + [(x, y + max(5, th * 0.2)) for x, y in up][::-1]), P.ink("rice", 2))
        yb += th + 2
        k += 1
    s.add("</g>")
    # ---- the near shore (Trunyan): dark volcanic sand, the temple compound at the left, palms and frangipani
    sh = [(-10, NEAR - 10), (200, NEAR - 4), (420, NEAR + 6), (700, NEAR + 14), (1000, NEAR + 16), (1240, NEAR + 4),
          (1300, H + 10), (-10, H + 10)]
    s.p(smooth_path(sh), P.ink("sand", 1))
    s.p(smooth_path([(-10, NEAR + 26), (300, NEAR + 30), (700, NEAR + 40), (1100, NEAR + 44), (1300, NEAR + 40),
                     (1300, H + 10), (-10, H + 10)]), P.ink("sand", 2))
    # a canoe pulled up on the sand (beach contact, near scale)
    # wet sand along the waterline and a few lit lava stones (the foot stays calm in the middle)
    s.p(smooth_path([(560, NEAR + 12), (800, NEAR + 16), (1050, NEAR + 18), (1250, NEAR + 8), (1250, NEAR + 20),
                     (1000, NEAR + 30), (760, NEAR + 28), (560, NEAR + 22)]), P.ink("sand", 0))
    for k, (bx_, by_, br) in enumerate([(226, 1012, 18), (20, 1000, 12), (1240, 970, 18), (1120, 1000, 12), (620, 930, 9)]):
        g.boulder(s, bx_, by_, br, P.ink("lava", 0), P.ink("lava", 2), seed=k, light=lt)
    # (a Kintamani dog would belong here; galib has no dog silhouette yet)
    s.p(path([(860, NEAR + 30), (990, NEAR + 26), (978, NEAR + 38), (872, NEAR + 40)]), P.ink("wood", 1))
    s.p(path([(860, NEAR + 30), (990, NEAR + 26), (986, NEAR + 30), (866, NEAR + 34)]), P.ink("brick", 0) if not night else P.ink("brick", 2))
    # temple compound on a low promontory: its courtyard ground and a banyan/taru menyan mass behind, then the
    # front wall of grey paras with brick coping, the 7-tier meru inside, the split gate
    wall_y = NEAR - 4
    s.p(smooth_path([(-10, 760), (120, 770), (300, 790), (470, 812), (600, NEAR - 2), (600, NEAR + 20), (-10, NEAR + 20)]),
        P.ink("sand", 0))
    tm = random.Random(31)
    for (cx, cy, r) in [(30, 742, 70), (150, 724, 64), (262, 750, 52)]:  # the old trees behind the courtyard
        s.p(g.blob(cx, cy, r * 1.2, r * 0.8, tm, n=9, jitter=0.16), P.ink("broadleaf", 2))
        s.p(g.blob(cx - 14 * -lt, cy - 14, r * 0.8, r * 0.5, tm, n=8, jitter=0.18), P.ink("broadleaf", 1))
    for (tx, tw) in [(48, 9), (168, 8), (270, 7)]:
        s.rect(tx, 770, tw, 40, P.ink("wood", 2))
    s.p(path([(-10, wall_y - 40), (430, wall_y - 34), (436, wall_y + 6), (-10, wall_y + 2)]), P.ink("stone", 1))
    s.p(path([(-10, wall_y - 44), (434, wall_y - 38), (434, wall_y - 33), (-10, wall_y - 39)]), P.ink("brick", 1))
    lights = []
    g.meru(s, P, 56, wall_y - 30, 96, tiers=7)                       # Trunyan's 7-tier meru
    g.meru(s, P, 196, wall_y - 30, 58, tiers=3)
    # bale pavilion with an orange tile roof (ref-6)
    bx, by = 322, wall_y - 32
    s.p(path([(bx - 8, by - 34), (bx + 30, by - 58), (bx + 68, by - 34)]), P.ink("roof", 0))
    s.p(path([(bx + 30, by - 58), (bx + 68, by - 34), (bx + 40, by - 34)]), P.ink("roof", 2))
    for px in (bx, bx + 54):
        s.rect(px, by - 34, 6, 34, P.ink("wood", 1))
    # candi bentar: the split gate, two stepped stone halves with a gap, flanked by guardian statues
    gx = 470
    for side_ in (-1, 1):
        x0 = gx + side_ * 10
        pts = [(x0, wall_y + 6)]
        tiers = [(0, 40), (26, 36), (50, 30), (72, 24), (92, 17), (108, 10)]
        for (dy, w) in tiers:
            pts += [(x0, wall_y - dy), (x0 + side_ * w, wall_y - dy), (x0 + side_ * w, wall_y - dy - 20)]
        pts += [(x0, wall_y - 128), (x0, wall_y + 6)]
        s.p(path(pts), P.ink("brick", 0) if side_ == lt else P.ink("brick", 2))  # red brick with grey paras trim
        s.p(path([(x0 + side_ * 4, wall_y - 128), (x0 + side_ * 4, wall_y - 134), (x0, wall_y - 140), (x0, wall_y - 128)]),
            P.ink("brick", 1))
    s.p(path([(gx - 10, wall_y + 6), (gx + 10, wall_y + 6), (gx + 14, wall_y + 16), (gx - 14, wall_y + 16)]), P.ink("stone", 1))
    # canang sari offerings on the gate step: small woven trays with flowers (accent scale)
    for k, ox in enumerate((gx - 36, gx - 24, gx + 22, gx + 34)):
        s.rect(ox, wall_y + 2, 8, 4, P.ink("rice", 0) if not night else P.ink("rice", 2))
        s.rect(ox + 1.5, wall_y - 1, 2.6, 3, P["flag_red"] if k % 2 else P.ink("frangi", 1))
    # penjor: a tall bamboo pole arching over the gate with a hanging palm-leaf ornament (marked: it sways)
    with g.mark(s, "penjor", "flags"):
        s.p(f"M{gx + 52},{wall_y + 6} Q{gx + 64},{wall_y - 160} {gx + 4},{wall_y - 214} L{gx + 1},{wall_y - 208} "
            f"Q{gx + 58},{wall_y - 156} {gx + 46},{wall_y + 6} Z", P.ink("thatch", 0) if not night else P.ink("wood", 1))
        s.p(path([(gx + 2, wall_y - 212), (gx - 8, wall_y - 186), (gx + 6, wall_y - 176), (gx - 2, wall_y - 152),
                  (gx + 10, wall_y - 160), (gx + 6, wall_y - 196)]), P.ink("rice", 0) if not night else P.ink("rice", 2))
    # a Balinese woman carrying an offering tower on her head toward the gate
    px, py = 560, NEAR + 18
    g.person(s, P, px, py, 46, coat=P.ink("brick", 1) if not night else P.ink("brick", 3), pack=False, light=lt)
    s.p(path([(px - 7, py - 50), (px + 7, py - 50), (px + 4, py - 68), (px - 4, py - 68)]), P.ink("frangi", 1) if not night else P.ink("frangi", 2))
    s.rect(px - 8, py - 52, 16, 3, P.ink("frangi", 0) if not night else P.ink("frangi", 1))
    # ---- near right: a coconut palm and a frangipani (white/yellow flowers), grounded on the shore
    g.palm(s, 1400, NEAR + 40, 400, P.ink("palm", 1), P.ink("palm", 3), P.ink("wood", 2), light=lt, seed=4, lean=-0.16)
    g.palm(s, 1560, 800, 300, P.ink("palm", 1), P.ink("palm", 3), P.ink("wood", 2), light=lt, seed=9, lean=0.1)
    # a second jukung pulled up on the sand at the left, its outrigger floats resting on the beach
    s.p(path([(250, 960), (420, 952), (404, 968), (262, 972)]), P.ink("wall", 0) if not night else P.ink("wall", 2))
    s.p(path([(262, 968), (404, 964), (400, 970), (266, 974)]), P.ink("flag_blue") if not night else P.ink("wood", 2))
    s.p(path([(270, 984), (400, 980), (398, 986), (272, 990)]), P.ink("wood", 1))
    for ax in (300, 372):
        s.p(path([(ax - 2, 962), (ax + 2, 962), (ax + 4, 984), (ax, 984)]), P.ink("wood", 2))
    # banana plants at the bottom-left corner (near band: individual plants)
    for (bx_, by_, hh, sd) in [(70, 1030, 170, 1), (150, 1040, 130, 2)]:
        s.p(smooth_path([(bx_ - 26, by_ + 2), (bx_ - 10, by_ - 5), (bx_ + 16, by_ - 4), (bx_ + 30, by_ + 3), (bx_, by_ + 7)]),
            P.ink("sand", 2) if not night else P.ink("hill", 3))  # c5: contact shadow, the plant stands on the sand
        s.p(path([(bx_ - 6, by_), (bx_ - 4, by_ - hh * 0.55), (bx_ + 4, by_ - hh * 0.55), (bx_ + 6, by_)]), P.ink("palm", 2))
        br = random.Random(sd)
        for k in range(5):
            a = -2.6 + k * 0.55 + br.uniform(-0.1, 0.1)
            ln = hh * br.uniform(0.5, 0.65)
            ox, oy = bx_, by_ - hh * 0.55
            ex, ey = ox + math.cos(a) * ln, oy + math.sin(a) * ln * 0.8
            nx, ny = -math.sin(a) * hh * 0.08, math.cos(a) * hh * 0.08
            s.p(path([(ox, oy), (ox + (ex - ox) * 0.5 + nx, oy + (ey - oy) * 0.5 + ny), (ex, ey),
                      (ox + (ex - ox) * 0.5 - nx * 0.3, oy + (ey - oy) * 0.5 - ny * 0.3)]),
                P.ink("palm", 0 if (math.cos(a) < 0) == (lt < 0) else 2))
    fx, fy = 1180, NEAR + 34
    s.p(path([(fx - 5, fy), (fx - 4, fy - 50), (fx - 30, fy - 92), (fx - 24, fy - 96), (fx, fy - 62), (fx + 22, fy - 100),
              (fx + 28, fy - 96), (fx + 6, fy - 52), (fx + 6, fy)]), P.ink("wood", 1))
    for (cx, cy, r) in [(fx - 30, fy - 104, 30), (fx + 24, fy - 110, 34), (fx - 2, fy - 126, 26)]:
        s.p(smooth_path([(cx - r, cy + 6), (cx - r * 0.6, cy - r * 0.5), (cx, cy - r * 0.6), (cx + r * 0.7, cy - r * 0.45),
                         (cx + r, cy + 6), (cx, cy + r * 0.3)]), P.ink("palm", 2))
    fr = random.Random(12)
    for k in range(16):  # frangipani blossoms: five-petal stars at accent scale, white with yellow hearts
        cx = fx + fr.uniform(-56, 56)
        cy = fy - 104 + fr.uniform(-28, 16)
        s.circle(cx, cy, 3.6, P.ink("frangi", 0))
        s.circle(cx, cy, 1.6, P.ink("frangi", 1))
    # ---- birds over the lake (noon/dawn)
    if not night:
        g.birds(s, P, [(1180, 300), (1206, 290), (1228, 304)])
    # ---- night lights: Penelokan/Kintamani string on the rim, shore villages, the temple lamps, headlamps
    if night or dawn:
        with g.mark(s, "village-lights", "lights"):
            pts = []
            for (cx_, dy_, xs_) in [(44, 8, (-12, 0, 9, 20)), (166, 20, (-8, 4, 14)), (300, 4, (-16, -6, 3, 12, 22)),
                                     (380, 26, (0, 9))]:  # c5: village clusters with gaps (a ruled string read as beads)
                for j, ox in enumerate(xs_):
                    pts.append((cx_ + ox, rim_y(cx_ + ox) + dy_ + (j % 2) * 5))
            pts = pts[:14] if len(pts) >= 14 else pts + [pts[-1]] * (14 - len(pts))
            for k in range(16):
                x = 830 + k * 31 + (k % 4) * 6
                if 1010 < x < 1120:
                    continue
                pts.append((x, SHORE - 2 - (k % 3) * 2))
            if night:
                for (x, y) in pts:
                    g.lamp(s, P, x, y, r=2.4, glow=False)
                g.lamp(s, P, 330, wall_y - 46, r=3.2)
                g.lamp(s, P, gx, wall_y - 20, r=3.2)
        if night:
            g.streaks(s, P, [(x, y, 0.5) for (x, y) in pts[14:] if x > 820][::2] + [(330, wall_y - 46, 0.3)], SHORE + 6, H=NEAR - 10)
        # the sunrise trek: a string of headlamps zigzagging up the east (left) face to the rim
        trail = []
        x, y = 700, 560
        for k in range(16):
            trail.append((x, y))
            y -= 18
            x += 22 if (k // 3) % 2 == 0 else 6
            if y < top(x) + 18:
                break
        g.headlamps(s, P, trail if night else trail[-6:], name="headlamps")
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age first")
    g.render_set(build, PEAK, hours=("noon", "night", "dawn"), wall_mode="dawn", out=os.environ["GA_OUT"], layers=True)
