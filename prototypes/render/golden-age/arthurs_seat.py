"""Arthur's Seat from Regent Road (Calton Hill), Edinburgh, as a golden-age travel poster (night 2026-12-28, slot 3).

Run: export GA_OUT=<night>/renders/golden-age; nice uv run --with numpy --with pillow --with skia-python python arthurs_seat.py
References: references/arthurs-seat/ref-1 (the view from Calton Hill: Whinny Hill at the left, the Lion's Head
summit knob, the long near-level top of Salisbury Crags ending in its prow at the right, Holyrood Palace, Dynamic
Earth's white tent roof, the Canongate tenements), notes.md (sandstone tenements of 4-6 storeys with slate roofs and
chimney stacks, the Regent Road parapet, Burns Monument, sycamore, gorse, gulls); _culture/notes.md (Holyrood
Palace, Old Town tenements, Burns Monument rotunda, Saltire, gorse yellow, sandstone grey-gold, slate).
Season: late May (gorse in flower). Skyline traced from ref-1 (x 1.75, y 3.0 about the summit: the hill is the hero).
Moving elements are separate groups: motion-clouds, motion-birds, motion-flag, motion-lights, motion-stars.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
from poster import Svg, path, smooth_path, stars, render_all, render_2x, cloud_mass, blob
from s3marks import mopen, mclose
import galib
from ararat import catmull, sky_y

PAL = {
    "noon": dict(
        sky=[(0, "#3a5f9a"), (0.6, "#7fa3c8"), (1, "#d6e0e4")],
        grass="#8ea24e", grass_mid="#74883e", grass_sh="#56683a", far="#7a8e58",
        rock="#5a4842", rock_lit="#8a6e5c", rock_sh="#3e3034", scree="#9a9478", road="#d8ccb0",
        gorse="#e8c22a", gorse_sh="#b8922a", gorse_bush="#4e5e2c",
        stone="#b8a27a", stone_sh="#8a7658", stone_dk="#6a5a48", slate="#5a6270", slate_sh="#454c5a",
        chimney="#8a7258", win="#3a3e48", lit=None, white="#f2efe6", white_sh="#c8ccd4",
        tree="#4e6a34", tree_sh="#364c28", tree2="#6a7a38", trunk="#4a3a2e",
        parapet="#c4ae84", parapet_sh="#94805e", rail="#2a2a2e", setts="#7a6c5a", mon="#ddd2ba", mon_sh="#a49880",
        cloud=("#ffffff", "#c8d0dc"), gull="#f4f4f0", gull_dk="#3a3a40", flag=("#1a4fa0", "#ffffff"),
        person=["#2a3a6a", "#8a2a2a", "#3a5a3a"], skin="#d8a888", light="left"),
    "night": dict(
        sky=[(0, "#070b26"), (0.6, "#18224e"), (1, "#2e3a6a")],
        grass="#5a649e", grass_mid="#454e86", grass_sh="#34407a", far="#1a1e42",
        rock="#262650", rock_lit="#5a5a8c", rock_sh="#16163a", scree="#46507e", road="#5a608c",
        gorse="#46508a", gorse_sh="#343c72", gorse_bush="#2e3666",
        stone="#78708e", stone_sh="#4a4466", stone_dk="#24243e", slate="#2a2e5c", slate_sh="#1a1c3c",
        chimney="#33335a", win="#2a2c4a", lit="#ffcf6a", white="#9aa0c8", white_sh="#5a6090",
        tree="#1e2448", tree_sh="#11142e", tree2="#272e58", trunk="#0e1028",
        parapet="#8480a4", parapet_sh="#4c4a72", rail="#0a0a1a", setts="#22223e", mon="#9894b8", mon_sh="#5a5678",
        cloud=("#4a5288", "#2a3062"), gull="#8a90b8", gull_dk="#1a1a30", flag=("#1a2a5a", "#8a90b8"),
        person=["#141430", "#1a1430", "#141a30"], skin="#4a4060", light="right"),
    "dusk": dict(
        sky=[(0, "#2e3470"), (0.5, "#7a6aa0"), (0.85, "#e8a08e"), (1, "#f6cc96")],
        grass="#8a7a4a", grass_mid="#6e6040", grass_sh="#504838", far="#7a6a58",
        rock="#5a3a3a", rock_lit="#c07a5a", rock_sh="#3e2a34", scree="#9a7a6a", road="#e0b898",
        gorse="#e8a42a", gorse_sh="#b07a2a", gorse_bush="#4a4a2c",
        stone="#c09a78", stone_sh="#7e6458", stone_dk="#5a4448", slate="#4a4a62", slate_sh="#3a3a52",
        chimney="#7a5a50", win="#3a3040", lit="#ffd27a", white="#f4d8c8", white_sh="#b8a0b0",
        tree="#4a5030", tree_sh="#343a28", tree2="#6a6030", trunk="#3a2a28",
        parapet="#c8a07c", parapet_sh="#8a6a5a", rail="#2a1e24", setts="#6a5050", mon="#ecccb4", mon_sh="#9a7c78",
        cloud=("#ffd8c0", "#b08ab0"), gull="#ffe8d8", gull_dk="#3a2a30", flag=("#1a4fa0", "#ffffff"),
        person=["#2a3a6a", "#8a2a2a", "#3a5a3a"], skin="#c09078", light="right"),
}


def R(x, y):
    """ref-1 pixel -> poster frame (summit at 1000,170)."""
    return ((x - 540) * 1.75 + 1000, (y - 62) * 3.0 + 170)


# the whole hill's skyline traced from ref-1: Whinny Hill, Hunter's Bog saddle, the Lion's Head, the Haunch
HILL = [R(x, y) for x, y in [(-90, 146), (-20, 132), (60, 118), (140, 104), (220, 96), (300, 95), (360, 99), (400, 96),
                              (440, 88), (480, 76), (515, 66), (540, 62), (562, 64), (590, 74), (625, 90),
                              (660, 100), (720, 104), (780, 104), (980, 110)]]
# Salisbury Crags: the near-level cliff top rising gently to the prow, then the steep north end
CRAGS = [R(x, y) for x, y in [(560, 140), (600, 112), (640, 102), (700, 98), (760, 94), (810, 89), (826, 90),
                               (834, 98), (848, 112), (880, 140), (930, 165), (990, 190)]]
SUMMIT = R(540, 62)


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    lit_left = c["light"] == "left"
    s.rect(0, 0, W, H, s.vgrad(c["sky"], 0, 620))
    if mode == "night":
        moon = (1380, 120)
        mopen(s, "stars", "stars")
        stars(s, random.Random(17), 170, 420, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 80
              or y > sky_y(HILL_D, x) - 8 or (x < 640 and y < 360 and int(x * 7 + y) % 3 != 0))  # thin the title box
        mclose(s)
        s.circle(*moon, 120, s.rgrad([(0, "#c9c3ef", 0.3), (1, "#c9c3ef", 0)], *moon, 120))
        s.circle(*moon, 38, "#fbf3d6")
    else:
        if mode == "dusk":
            s.circle(1560, 420, 280, s.rgrad([(0, "#ffe2b0", 0.4), (1, "#ffe2b0", 0)], 1560, 420, 280))
        mopen(s, "clouds", "clouds")
        cloud_mass(s, 1360, 110, 240, 50, 4, *c["cloud"], light=-1 if lit_left else 1)
        cloud_mass(s, 1530, 210, 150, 34, 9, *c["cloud"], light=-1 if lit_left else 1)
        mclose(s)

    # ---------------------------------------------------------------- the hill (Holyrood Park)
    hd = path(HILL_D + [(1650, 700), (-30, 700)])
    s.p(hd, c["grass"])
    hc = s.clip(hd)
    s.add(f'<g clip-path="url(#{hc})">')
    # the hill in planes, lit from the scene's light: Whinny Hill's broad lit face, the Hunter's Bog hollow as a
    # narrow shaded valley falling from the saddle, the shaded flank under the Lion's Head
    SX, SY = SUMMIT
    s.p(smooth_path([(-30, 400), (200, 380), (420, 372), (600, 392), (700, 430), (760, 520), (760, 700), (-30, 700)]),
        c["grass_mid"])
    bog = [(640, 318), (700, 300), (760, 330), (800, 400), (820, 520), (800, 700), (720, 700), (730, 520),
           (700, 420)]
    pass  # (the Hunter's Bog tongue read as a pasted shape; the lit spur under the summit stays plain grass)
    sg = 1 if lit_left else -1
    flank = [(SX + 4 * sg, SY), (SX + 70 * sg, SY + 40), (SX + 150 * sg, SY + 100), (SX + 190 * sg, SY + 170),
             (SX + 170 * sg, SY + 240), (SX + 110 * sg, SY + 230), (SX + 50 * sg, SY + 150), (SX + 24 * sg, SY + 70)]
    if lit_left:  # (mirrored to the west the flank read as a dark slug across the path)
        s.p(smooth_path(flank), c["grass_sh"])
    # c-6: the worn footpath from Holyrood up the Hunter's Bog side to the summit (ref-1 shows the paths), with two
    # walkers on it; it narrows with distance
    trail = [(330, 640), (440, 588), (560, 552), (640, 508), (676, 462), (700, 424), (760, 392), (826, 360),
             (858, 316), (905, 272), (962, 236), (SX - 40, SY + 30)]
    for (a, b, wdt) in [(0, 6, 5.4), (5, len(trail), 3.6)]:
        s.add(f'<path d="{smooth_path(trail[a:b], close=False)}" stroke="{c["road"]}" stroke-width="{wdt}" '
              f'stroke-linecap="round" stroke-linejoin="round" fill="none"/>')
    with galib.mark(s, "walkers", "people"):
        for (wx, wy, hh, col) in [(700, 426, 16, c["person"][1]), (905, 274, 13, c["person"][0])]:
            s.rect(wx - 2.6, wy - hh, 5.2, hh * 0.72, col)
            s.rect(wx - 2.2, wy - hh * 0.3, 1.8, hh * 0.3, c["rail"])
            s.rect(wx + 0.4, wy - hh * 0.3, 1.8, hh * 0.3, c["rail"])
            s.circle(wx, wy - hh - 2.4, 2.6, c["skin"])
    # the Lion's Head: a rocky crown grown out of the grass (ragged lower edge), lit and shaded faces, ledges
    rg = random.Random(4)
    # c-3 (crop: the crown read as a pasted hat with a stub): the crown's top IS the skyline between its shoulders,
    # its foot a ragged line of short rock tongues into the grass; lit face toward the light, shade face away
    top_pts = [(x, y - 2) for x, y in HILL_D if SX - 92 <= x <= SX + 84]
    foot = []
    for k in range(13):
        t = k / 12
        x = SX + 84 - 176 * t
        bell = math.sin(math.pi * t)
        foot.append((x, sky_y(HILL_D, x) + 10 + 52 * bell ** 0.8 + rg.uniform(-6, 9) * (k % 2)))
    s.p(path(top_pts + foot), c["rock"])
    if lit_left:
        lit_pts = [(x, y) for x, y in top_pts if x <= SX + 2] + [(SX - 8, SY + 40), (SX - 26, SY + 64)] + \
            [(x, y) for x, y in foot if x < SX - 30]
    else:
        lit_pts = [(x, y) for x, y in top_pts if x >= SX - 2] + [(x, y) for x, y in foot if x > SX + 30] + \
            [(SX + 22, SY + 62), (SX + 6, SY + 40)]
    s.p(path(lit_pts), c["rock_lit"])
    for (dx, dy, w) in [(-44, 40, 34), (14, 26, 30), (-8, 52, 40), (46, 42, 24)]:
        s.p(path([(SX + dx - w / 2, SY + dy), (SX + dx + w / 2, SY + dy - 4), (SX + dx + w / 2 - 3, SY + dy),
                  (SX + dx - w / 2 + 4, SY + dy + 8)]), c["rock_sh"])
    # gorse: drifts of small rounded bushes along the slope contours, gold tops over a shaded underside
    def gorse_drift(gx, gy, n, sz, seed):
        """c-7: one gorse thicket per drift: a dark spiny mound (its own green) with the flowering gold mass offset
        toward the light and clipped to it, so each reads as a bush in flower, not a row of yellow lentils."""
        gg = random.Random(seed)
        w = n * sz * 1.25
        top = []
        m = max(4, n * 2)
        for k in range(m + 1):
            t = k / m
            hump = math.sin(math.pi * t) ** 0.5
            top.append((gx + w * t, gy - sz * (0.6 + 1.1 * hump) * gg.uniform(0.75, 1.1)))
        bot = [(gx + w * 0.85, gy + sz * 0.3), (gx + w * 0.5, gy + sz * 0.42), (gx + w * 0.12, gy + sz * 0.3)]
        d = smooth_path(top + bot)
        s.p(d, c["gorse_bush"])
        cid = s.clip(d)
        s.add(f'<g clip-path="url(#{cid})">')
        off = -sz * 0.35 if lit_left else sz * 0.35
        s.p(smooth_path([(x + off, y - sz * 0.2) for x, y in top] + [(gx + w * (0.95 - 0.1 * q) + off, gy - sz * (0.5 + 0.3 * (q % 2))) for q in range(9)] + [
                                                                         (gx + w * 0.04 + off, gy - sz * 0.6)]),
            c["gorse"])
        s.add("</g>")
    for (gx, gy, n, sz, sd) in [(60, 470, 6, 11, 1), (260, 430, 5, 10, 2), (420, 480, 7, 12, 3), (560, 440, 4, 9, 4),
                                (120, 540, 8, 13, 5), (500, 550, 6, 13, 6), (860, 360, 3, 8, 7)]:
        if mode != "night":
            gorse_drift(gx, gy, n, int(sz * 1.35), sd)
    s.add("</g>")

    # Salisbury Crags: the grass slope above the cliff, the red-brown dolerite cliff band (tallest at the prow), the
    # scree apron and the Radical Road slanting along its foot
    cd = path(CRAGS_D + [(1650, 700), (900, 700)])
    s.p(cd, c["grass"])
    cc = s.clip(cd)
    s.add(f'<g clip-path="url(#{cc})">')

    def foot_line(x):
        """The cliff's foot (Radical Road side) runs nearly straight, as in ref-1; the cliff grows out of the slope at
        its south end where the skyline meets this line."""
        return 338 - 0.02 * (x - 1100)

    def cliff_h(x):
        return max(0.0, foot_line(x) - (sky_y(CRAGS_D, x) + 5))
    xs = [x for x, _ in CRAGS_D if 1074 <= x <= 1540]
    cliff_top = [(x, sky_y(CRAGS_D, x) - 1) for x in xs]
    cliff_bot = [(x, sky_y(CRAGS_D, x) + 5 + cliff_h(x)) for x in xs]
    s.p(path(cliff_top + cliff_bot[::-1]), c["rock"])
    # c-5 (crop vs ref-6: even vertical strips read as a barcode): irregular buttresses of varied width, each a lit
    # face toward the light and a shaded recess on its far side, leaning a little, running the band's full height;
    # a broken ledge across the lower third
    cg = random.Random(5)
    x = 1080
    while x < 1530:
        w = cg.uniform(34, 78)
        lean = cg.uniform(-10, 10)
        yt = sky_y(CRAGS_D, x) - 4
        yb = foot_line(x + w * 0.5) + 2
        split = cg.uniform(0.5, 0.7)
        if lit_left:
            s.p(path([(x, yt), (x + w * split, yt), (x + w * split + lean, yb), (x + lean * 0.6, yb)]), c["rock_lit"])
            s.p(path([(x + w * 0.8, yt), (x + w, yt), (x + w + lean, yb), (x + w * 0.66 + lean, yb)]), c["rock_sh"])
        else:
            s.p(path([(x + w * (1 - split), yt), (x + w, yt), (x + w + lean, yb), (x + w * (1 - split) + lean, yb)]),
                c["rock_lit"])
            s.p(path([(x, yt), (x + w * 0.2, yt), (x + w * 0.34 + lean, yb), (x + lean, yb)]), c["rock_sh"])
        x += w + cg.uniform(2, 6)
    for (lx0, lx1) in []:  # (ledges crossing the recesses read as crosses)
        pts = [(x, foot_line(x) - 0.3 * cliff_h(x)) for x in range(lx0, lx1 + 1, 10)]
        s.p(path(pts + [(x, y + 6) for x, y in pts[::-1]]), c["rock_sh"])
    scree = [(x, sky_y(CRAGS_D, x) + 5 + cliff_h(x)) for x in xs if x <= 1470 and cliff_h(x) > 8]
    s.p(path(scree + [(x, y + 12) for x, y in scree[::-1]]), c["scree"])
    s.p(path([(x, y + 10) for x, y in scree] + [(x, y + 15) for x, y in scree[::-1]]),
        c["road"])
    # the long slope below the road, and gorse on it
    s.p(smooth_path([(980, scree[0][1] + 70), (1300, scree[0][1] + 84), (1650, scree[-1][1] + 70), (1650, 700),
                     (980, 700)]), c["grass_mid"])
    for (gx, gy, n, sz, sd) in [(1060, 440, 6, 12, 11), (1280, 470, 8, 13, 12), (1440, 430, 4, 11, 13),
                                (1150, 520, 5, 13, 14)]:
        if mode != "night":
            gorse_drift(gx, gy, n, int(sz * 1.35), sd)
    s.add("</g>")

    # ---------------------------------------------------------------- Holyrood: palace, Dynamic Earth, trees
    # the park's foot: a dark band of trees (sycamore, beech) with lit crowns
    def crowns(y0, x0, x1, size, seed, col, sh):
        gg = random.Random(seed)
        x = x0
        while x < x1:
            r = size * gg.uniform(0.7, 1.2)
            cy = y0 - gg.uniform(0, size * 0.4)
            s.p(smooth_path([(x - r, cy + r * 0.4), (x - r * 0.8, cy - r * 0.5), (x, cy - r), (x + r * 0.8, cy - r * 0.5),
                             (x + r, cy + r * 0.4)]), col)
            sx = (x + r * 0.1, x + r) if lit_left else (x - r, x - r * 0.1)
            s.p(smooth_path([(sx[0], cy - r * 0.6), (sx[1], cy - r * 0.2), (sx[1], cy + r * 0.4), (sx[0], cy + r * 0.4)]), sh)
            x += r * gg.uniform(1.1, 1.6)
    s.rect(-30, 560, 1700, 470, c["tree_sh"])
    crowns(582, -20, 1660, 30, 1, c["tree"], c["tree_sh"])
    # Holyrood Palace (grey stone, round corner towers with conical caps), left of centre
    px0, py0 = 300, 590
    s.rect(px0, py0 - 40, 180, 40, c["stone"])
    s.rect(px0 + (120 if lit_left else 0), py0 - 40, 60, 40, c["stone_sh"])
    for tx_ in (px0 - 8, px0 + 30):
        s.rect(tx_, py0 - 62, 22, 62, c["stone"])
        s.p(path([(tx_ - 2, py0 - 62), (tx_ + 24, py0 - 62), (tx_ + 11, py0 - 82)]), c["slate"])
    s.p(path([(px0 + 48, py0 - 40), (px0 + 182, py0 - 40), (px0 + 176, py0 - 50), (px0 + 54, py0 - 50)]), c["slate"])
    for k in range(5):
        s.rect(px0 + 62 + k * 22, py0 - 33, 8, 11, c["lit"] if (c["lit"] and k % 3 != 1) else c["win"])
        s.rect(px0 + 62 + k * 22, py0 - 17, 8, 11, c["lit"] if (c["lit"] and k % 2) else c["win"])
    # the Saltire on the palace's flagpole (moving)
    s.rect(px0 + 18, py0 - 118, 2, 40, c["rail"])
    mopen(s, "saltire", "flags")
    fx, fy = px0 + 20, py0 - 118
    s.rect(fx, fy, 30, 19, c["flag"][0])
    s.add(f'<path d="M{fx},{fy} L{fx + 30},{fy + 19} M{fx + 30},{fy} L{fx},{fy + 19}" stroke="{c["flag"][1]}" stroke-width="3.6"/>')
    mclose(s)
    # Our Dynamic Earth: the white tent roof on its masts, and the Parliament's low leaf roofs
    dx0, dy0 = 860, 584
    s.p(path([(dx0 - 90, dy0), (dx0 - 70, dy0 - 18), (dx0 - 45, dy0 - 10), (dx0 - 20, dy0 - 26), (dx0 + 5, dy0 - 12),
              (dx0 + 30, dy0 - 28), (dx0 + 55, dy0 - 12), (dx0 + 80, dy0 - 20), (dx0 + 96, dy0)]), c["white"])
    s.p(path([(dx0 + 30, dy0 - 28), (dx0 + 55, dy0 - 12), (dx0 + 80, dy0 - 20), (dx0 + 96, dy0), (dx0 + 30, dy0)])
        if lit_left else path([(dx0 - 90, dy0), (dx0 - 70, dy0 - 18), (dx0 - 45, dy0 - 10), (dx0 - 45, dy0)]), c["white_sh"])
    for mx in (-70, -20, 30, 80):
        s.rect(dx0 + mx - 0.8, dy0 - 40, 1.6, 22, c["rail"])
    for k, (lx, lw) in enumerate([(620, 60), (690, 50), (560, 50)]):
        s.p(path([(lx, 590), (lx + 6, 576), (lx + lw, 572), (lx + lw + 4, 590)]), c["stone_sh"] if k % 2 else c["stone_dk"])

    # ---------------------------------------------------------------- the Canongate / Calton Road tenements
    def tenement_row(y0, x0, x1, hmin, hmax, wmin, wmax, seed, k_win, wins=True):
        gg = random.Random(seed)
        x = x0
        while x < x1:
            w = gg.uniform(wmin, wmax)
            h = gg.uniform(hmin, hmax)
            top = y0 - h
            st = c["stone"] if gg.random() < 0.6 else c["stone_sh"]
            s.rect(x, top, w, h + 120, st)
            # gable-end or ridge roof in slate, with chimney stacks and pots
            rh = h * 0.28
            if gg.random() < 0.5:
                s.p(path([(x - 1, top), (x + w + 1, top), (x + w - rh * 0.6, top - rh), (x + rh * 0.6, top - rh)]), c["slate"])
                s.p(path([(x + w * 0.5, top), (x + w + 1, top), (x + w - rh * 0.6, top - rh), (x + w * 0.5, top - rh)]),
                    c["slate_sh"])
            else:
                s.p(path([(x - 1, top), (x + w + 1, top), (x + w / 2, top - rh * 1.3)]), c["slate"])
                s.p(path([(x + w / 2, top - rh * 1.3), (x + w + 1, top), (x + w / 2, top)]) if lit_left else
                    path([(x - 1, top), (x + w / 2, top - rh * 1.3), (x + w / 2, top)]), c["slate_sh"])
            for cx_ in (((x + 4, x + w - 10) if w > 30 else (x + w - 9,)) if wins else ()):
                s.rect(cx_, top - rh - 9, 7, 12, c["chimney"])
            # windows: rows of small dark (or warm at night) panes
            rows = int((h - 4) / (32 * k_win)) if (wins or c["lit"]) else 0
            cols = max(1, int(w / (40 * k_win)))
            for r in range(rows):
                for q in range(cols):
                    wx = x + (q + 0.35) * w / cols
                    wy = top + 9 * k_win + r * 32 * k_win
                    col = c["lit"] if (c["lit"] and gg.random() < 0.7) else c["win"]
                    s.rect(wx, wy, 8 * k_win, 13 * k_win, col)
            x += w + gg.uniform(0, 2)

    tenement_row(640, 430, 1480, 34, 60, 30, 56, 7, 0.8, wins=False)
    crowns(664, 440, 1500, 26, 2, c["tree2"], c["tree_sh"])  # c-4: fewer, bigger crowns (small-shape count)
    tenement_row(720, -20, 470, 50, 86, 44, 80, 8, 1.1)
    tenement_row(724, 820, 1340, 44, 80, 44, 80, 9, 1.1)
    crowns(744, 440, 860, 30, 5, c["tree2"], c["tree_sh"])

    # ---------------------------------------------------------------- foreground: the wooded slope, Regent Road's
    # parapet, the Burns Monument, a sycamore at the right edge, people at the parapet
    s.p(smooth_path([(-30, 760), (400, 750), (900, 770), (1300, 756), (1650, 770)], close=False)
        + " L1650,1040 L-30,1040 Z", c["tree_sh"])
    crowns(792, -20, 1660, 44, 3, c["tree"], c["tree_sh"])
    # the road and its parapet (calm foot)
    s.rect(-30, 900, 1700, 140, c["parapet_sh"])
    s.rect(-30, 936, 1700, 110, c["setts"])  # the setts of Regent Road below the pavement (one calm band)
    s.rect(-30, 860, 1700, 44, c["parapet"])
    s.rect(-30, 860, 1700, 8, c["parapet_sh"])
    for k in range(0, 1700, 90):
        s.rect(k - 30, 868, 3, 36, c["parapet_sh"])
    if c["lit"]:
        mopen(s, "lights", "lights")
        for lx in (160, 620, 1080, 1460):
            s.circle(lx, 820, 60, s.rgrad([(0, c["lit"], 0.35), (1, c["lit"], 0)], lx, 820, 60))
        mclose(s)
    for lx in (160, 620, 1080, 1460):  # cast-iron street lamps
        s.rect(lx - 2, 820, 4, 50, c["rail"])
        s.p(path([(lx - 7, 820), (lx + 7, 820), (lx + 4, 806), (lx - 4, 806)]), c["lit"] or c["rail"])
    # the Burns Monument: a Greek round temple (columns, a stepped base and a ribbed cupola)
    bx, by = 320, 862
    s.rect(bx - 70, by - 30, 140, 30, c["mon_sh"])
    s.rect(bx - 60, by - 48, 120, 18, c["mon"])
    s.rect(bx - 50, by - 140, 100, 92, c["stone_dk"])
    for k in range(6):
        cx_ = bx - 46 + k * 18.4
        s.rect(cx_, by - 140, 8, 92, c["mon"] if (k < 4) == lit_left else c["mon_sh"])
    s.rect(bx - 56, by - 156, 112, 16, c["mon"])
    s.p(f"M{bx - 48},{by - 156} C{bx - 46},{by - 196} {bx + 46},{by - 196} {bx + 48},{by - 156} Z", c["mon"])
    s.p(f"M{bx},{by - 186} C{bx + 30},{by - 184} {bx + 46},{by - 176} {bx + 48},{by - 156} L{bx},{by - 156} Z"
        if lit_left else f"M{bx},{by - 186} C{bx - 30},{by - 184} {bx - 46},{by - 176} {bx - 48},{by - 156} L{bx},{by - 156} Z",
        c["mon_sh"])
    s.p(path([(bx - 6, by - 186), (bx + 6, by - 186), (bx + 3, by - 206), (bx - 3, by - 206)]), c["mon"])
    # sycamore at the right edge: a broad domed crown built of leaf masses (each a shade mass with a lit mass
    # offset toward the light and clipped to it), a forked trunk showing through a gap, cut by the frame
    tx, ty = 1520, 900
    lt = -1 if lit_left else 1
    s.p(path([(tx - 12, ty), (tx + 14, ty), (tx + 9, ty - 150), (tx + 40, ty - 230), (tx + 32, ty - 234),
              (tx + 2, ty - 170), (tx - 30, ty - 226), (tx - 38, ty - 220), (tx - 6, ty - 150)]), c["trunk"])
    sg_ = random.Random(14)
    for (dx, dy, r) in [(-110, -200, 62), (-40, -270, 74), (60, -280, 80), (140, -220, 70), (20, -190, 58),
                        (-150, -150, 44), (120, -150, 50)]:
        cx_, cy_ = tx + dx, ty + dy
        d = blob(cx_, cy_, r * 1.1, r * 0.9, sg_, n=9, jitter=0.14)
        s.p(d, c["tree_sh"])
        cid = s.clip(d)
        s.add(f'<g clip-path="url(#{cid})">')
        s.p(blob(cx_ + lt * r * 0.32, cy_ - r * 0.32, r, r * 0.8, sg_, n=8, jitter=0.16), c["tree"])
        s.add("</g>")
    # people at the parapet looking at the hill
    for k, (hx, sc) in enumerate([(700, 1.0), (730, 0.95), (1180, 1.05)]):
        col = c["person"][k % 3]
        hy = 900
        s.p(path([(hx - 8 * sc, hy), (hx - 6 * sc, hy - 40 * sc), (hx + 6 * sc, hy - 40 * sc), (hx + 8 * sc, hy)]), col)
        s.circle(hx, hy - 46 * sc, 6 * sc, c["skin"])
    # gulls (moving)
    mopen(s, "birds", "birds")
    if mode != "night":
        for (gx, gy, sc) in [(620, 300, 1.4), (680, 330, 1.0), (1240, 470, 1.2)]:
            s.p(f"M{gx - 16 * sc},{gy - 4 * sc} Q{gx - 7 * sc},{gy - 8 * sc} {gx},{gy} Q{gx + 7 * sc},{gy - 8 * sc} "
                f"{gx + 16 * sc},{gy - 4 * sc} Q{gx + 7 * sc},{gy - 3 * sc} {gx},{gy + 3 * sc} Q{gx - 7 * sc},{gy - 3 * sc} "
                f"{gx - 16 * sc},{gy - 4 * sc} Z", c["gull"])
            s.p(f"M{gx + 12 * sc},{gy - 4.6 * sc} L{gx + 16 * sc},{gy - 4 * sc} L{gx + 12 * sc},{gy - 3 * sc} Z", c["gull_dk"])
    mclose(s)
    return s.text()


HILL_D = catmull(HILL)
CRAGS_D = catmull(CRAGS)

if __name__ == "__main__":
    if "GA_OUT" not in os.environ:
        sys.exit("export GA_OUT=<night>/renders/golden-age first")
    os.makedirs("/Users/fmava/.hermes/cache/scratch/summit-night/F-golden-age", exist_ok=True)
    galib.render_set(build, "arthurs-seat", hours=("noon", "night"), wall_mode="dusk", layers=True)
