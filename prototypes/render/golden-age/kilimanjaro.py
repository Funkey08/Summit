"""Kilimanjaro (Kibo) from Moshi, as a golden-age travel poster.

Run: nice uv run --with numpy --with pillow --with skia-python python kilimanjaro.py
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
import galib  # noqa: E402  (c2: motion marks + stepped halos)
from s3marks import mopen, mclose  # noqa: E402
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, stars, render_all, cumulus, cloud_mass)
import kit_photos_africa as KA  # noqa: E402  (g-details-b c3: Tanzania kit from photographs)

# g-details-b c3: kit inks per mode (noon lit from the left, night moonlit from the right; dawn = noon warmed)
KI = {
    "noon": dict(
        kibo_rib="#8180b4", kibo_rib_sh="#4a4b84", kibo_scree="#8d89b2", kibo_bench="#62649c", ice_cliff="#b4bfe0",
        ice_crev="#d9def0",
        forest_dark="#1f2c28", forest_shade="#26362f", forest_mid="#34493a", forest_lit="#4f6a43", forest_em="#2c3f33",
        ban=dict(stem="#7a8a44", stem_sh="#4f5e2e", leaf="#4f7a3a", leaf_sh="#33522a", leaf_lit="#78a04a", dry="#a8864a",
                 bell="#6a2c3c", ground_sh="#a9813f"),
        thorn=dict(trunk="#3a2e24", trunk_lit="#6e5a40", shade="#344a2c", mid="#4d6a36", lit="#7a9446", ground_sh="#a9813f"),
        frame_thorn=dict(trunk="#1e1c18", trunk_lit="#3a3428", shade="#1a2418", mid="#263222", lit="#3a4a2a",
                         ground_sh="#9a7438"),
        tree=dict(trunk="#4a3a2a", shade="#2e3d29", mid="#3d5434", lit="#5f7a40", ground_sh="#b08c48"),
        coffee=dict(shade="#2c4228", mid="#3f5e32", lit="#628a3e", ground_sh="#a9813f"),
        house=dict(wall="#d9b48a", wall_sh="#a07a58", brick="#b88a62", door="#4a3026", frame="#e8dcc0", roof="#9aa4a6",
                   roof_sh="#6e7a80", roof_rib="#b8c0c0", rust="#a5582e", thatch="#c49a5a", thatch_sh="#8e6a3a",
                   thatch_dk="#76552e", ground_sh="#a9813f", win="#ffcf6a"),
        house_red=dict(roof="#a5482a", roof_sh="#7a3422", roof_rib="#bc5e3a", rust="#7e3e22"),
        person=dict(skin="#3a2620", cloth="#c8302a", wrap="#e0a030", load="#6a8a3a", ground_sh="#a9813f"),
        person2=dict(skin="#3a2620", cloth="#2a6a9a", wrap="#7a2a5a", load="#b08850", ground_sh="#a9813f"),
        tuft=dict(blade="#c8a45a", blade_sh="#9a7a3e", ground_sh="#b08c48"),
        smoke="#e8e4dc", earth="#b9572f", earth2="#9a4426", field="#c9a85e", field2="#b89048", furrow="#a9823e",
    ),
    "night": dict(
        kibo_rib="#46488c", kibo_rib_sh="#262862", kibo_scree="#41437e", kibo_bench="#30326e", ice_cliff="#8a94c8",
        ice_crev="#b8c0e6",
        forest_dark="#0c0d24", forest_shade="#0f1129", forest_mid="#121433", forest_lit="#1a1d46", forest_em="#13152f",
        ban=dict(stem="#262a58", stem_sh="#10122e", leaf="#1a1e44", leaf_sh="#0e1028", leaf_lit="#363a78", dry="#2c2c58",
                 bell="#1a1434", ground_sh="#141334"),
        thorn=dict(trunk="#0c0d22", trunk_lit="#2a2c5a", shade="#0d0f28", mid="#181b40", lit="#30346c", ground_sh="#141334"),
        frame_thorn=dict(trunk="#05061a", trunk_lit="#1a1c44", shade="#06071c", mid="#0d0e2a", lit="#20234e",
                         ground_sh="#141334"),
        tree=dict(trunk="#0e0f2a", shade="#0e0f2a", mid="#171a3c", lit="#2c3066", ground_sh="#141334"),
        coffee=dict(shade="#0e1028", mid="#181b40", lit="#2c3068", ground_sh="#141334"),
        house=dict(wall="#46467e", wall_sh="#26265a", brick="#363670", door="#0e0e26", frame="#55558a", roof="#5c6098",
                   roof_sh="#2a2c5a", roof_rib="#7478ae", rust="#3a3866", thatch="#4a4878", thatch_sh="#26264e",
                   thatch_dk="#1a1a3e", ground_sh="#141334", win="#ffcf6a"),
        house_red=dict(roof="#4a4680", roof_sh="#24224a", roof_rib="#5e5a92", rust="#30305e"),
        person=dict(skin="#121230", cloth="#2a2450", wrap="#2e2c58", load="#1a1c40", ground_sh="#141334"),
        person2=dict(skin="#121230", cloth="#20264e", wrap="#2a2250", load="#24244a", ground_sh="#141334"),
        tuft=dict(blade="#4a4880", blade_sh="#262450", ground_sh="#2a2858"),
        smoke="#5a5c92", earth="#34315a", earth2="#2a284c", field="#34325e", field2="#302e5a", furrow="#28264e",
    ),
}
KI["dawn"] = dict(KI["noon"], kibo_rib="#b88aa6", kibo_rib_sh="#4c4a80", kibo_bench="#8a6a92", ice_cliff="#c8a8c8",
                  ice_crev="#f0d6d6", forest_dark="#1e2830", forest_shade="#243238", forest_mid="#2c3e3c",
                  forest_lit="#3e5044", forest_em="#283836")

PEAK = load_peak("kilimanjaro")
HZ = PEAK["projection"]["horizonY"]


def ymap(y):
    return 720 + (y - HZ) * 1.35


PAL = {
    "noon": dict(
        sky=[(0, "#2a5ca6"), (0.55, "#6b9ccf"), (1, "#d7e4e6")],
        lit="#6f6fa6", shade="#55578e", ice="#fbf9f2", ice_shade="#c9d2ea", rim="#ffffff",
        cloud="#fbfaf4", cloud_under="#cfd3e6", haze="#9799c6", forest="#2f4038", forest2="#263530",
        plain="#d6b46a", plain2="#c29a52", road="#b9572f", road2="#9a4426",
        wall="#f1e9d8", roof=["#b5452a", "#8a4a36", "#9aa0a2", "#c46a3a"], win=None,
        tree="#3d4e34", tree2="#2e3d29", acacia="#2a2e22", banana="#4f7a3a", banana2="#3b5f2c", light="left"),
    "night": dict(
        sky=[(0, "#080a28"), (0.6, "#1d1f5a"), (1, "#3c3a7c")],
        lit="#3b3d80", shade="#2c2e6c", ice="#dfe5fa", ice_shade="#9aa4d6", rim="#eef1ff",
        cloud="#555a9a", cloud_under="#33366e", haze="#3e4184", forest="#131532", forest2="#0f112a",
        plain="#383664", plain2="#2c2a56", road="#34315a", road2="#2a284c",
        wall="#2c2c58", roof=["#1a1a3a", "#20183a", "#1c1c40", "#221a3c"], win="#ffcf6a",
        tree="#141634", tree2="#0e0f2a", acacia="#07081c", banana="#131636", banana2="#0d0f2a", light="right"),
    "dawn": dict(
        sky=[(0, "#2c3480"), (0.5, "#8a6aa4"), (0.85, "#eea08c"), (1, "#f8c88a")],
        lit="#a27290", shade="#5a5790", ice="#ffdcc6", ice_shade="#a8a6d6", rim="#fff0e0",
        cloud="#ffd8b8", cloud_under="#c58ba6", haze="#a886a8", forest="#2e2e50", forest2="#25264a",
        plain="#c98a5a", plain2="#a86a48", road="#b04a30", road2="#8a3a2a",
        wall="#f0d2b8", roof=["#a8402a", "#7a3a30", "#8a7a8a", "#b8603a"], win="#ffd27a",
        tree="#3a3448", tree2="#2c283c", acacia="#1c1a2c", banana="#3e4a3a", banana2="#2e382c", light="right"),
}


def build(mode, W, H):
    c = PAL[mode]
    KI_ = KI[mode]
    s = Svg(W, H)
    s.rect(0, 0, W, H, s.vgrad(c["sky"], 0, 720))
    if mode == "night":
        moon = (1362, 119)  # eve c4: app (1090, 95); at app 560 it sat in the title sky
        with galib.mark(s, "stars", "stars"):
            stars(s, random.Random(13), 240, 560, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        galib.glow(s, *moon, 112, "#c9c3ef", 0.3, steps=3)  # c2: stepped crisp rings, no soft glow
        s.circle(*moon, 44, "#fbf3d6")

    # ---- Kibo: the true ridge, simplified; a flat-topped dome, never a point
    ridge = [max(v, 302.0) for v in PEAK["layers"][2]["ridge"]]  # the crater rim reads as a level crest, never a point
    # eve c3 (lead: Kibo still read pointed): from Moshi Kibo is a broad dome with a long, nearly level summit line
    # (ref-1, ref-6). Raise the shoulders (never lower the summit) into one long gentle crest from x 840 to 1250,
    # highest near Uhuru, rounding off convexly into the old flanks; the mountain grows, it never shrinks.
    def _raw(yd):
        return HZ + (yd - 720) / 1.35
    for i in range(len(ridge)):
        x = i * 4.0
        if 840 <= x <= 1250:
            yd = 237 + 13 * ((1040 - x) / 200) ** 2 if x < 1040 else 237 + 20 * ((x - 1040) / 210) ** 2
            yd += 1.6 * math.sin(x / 23.0) + 1.0 * math.sin(x / 9.0)
        elif 530 <= x < 840:
            yd = 250 + 200 * ((840 - x) / 310) ** 1.7
        elif 1250 < x <= 1450:
            yd = 257 + 85 * ((x - 1250) / 200) ** 1.6
        else:
            continue
        ridge[i] = min(ridge[i], _raw(yd))
    # the long eastern shoulder descends inside the frame (ref-1: the shoulder falls away toward Mawenzi's saddle)
    for i in range(len(ridge)):
        x = i * 4.0
        if x > 1250:
            ridge[i] += ((x - 1250) / 350.0) ** 1.5 * 95
    pts = ridge_pts(ridge, ymap, tol=2.0)
    sx = 1035.0
    sy = min(y for _, y in pts)
    dome = smooth_path(pts, close=False) + " L1600,760 L0,760 Z"
    dc = s.clip(dome)
    s.add(f'<g clip-path="url(#{dc})">')
    s.p(dome, c["lit"] if c["light"] == "left" else c["shade"])
    # the face toward the light: one big facet split along a fall line that kinks around spurs (never ruled)
    # c14: the split zig-zags round spurs and gullies (it read as one straight diagonal): a stepped polyline,
    # then shade gullies (barrancos) cut into the lit face and lit spurs pushing into the shade face
    kink = [(0, -20), (-6, 30), (16, 62), (4, 104), (34, 140), (22, 188), (60, 226), (44, 270), (88, 312),
            (70, 360), (120, 420), (150, 760 - sy)]
    if c["light"] == "left":
        line = [(sx + 40 + dx, sy + dy) for dx, dy in kink]
        s.p(path(line + [(1610, 760), (1610, sy - 20)]), c["shade"])
    else:
        line = [(sx - 30 + dx * 0.8, sy + dy) for dx, dy in kink]
        s.p(path(line + [(1610, 760), (1610, sy - 20)]), c["lit"])
    lit_col = c["lit"] if c["light"] == "left" else c["shade"]
    far_col = c["shade"] if c["light"] == "left" else c["lit"]
    gr = random.Random(141)

    def wedge(x0, y0, ln, w, lean, col):
        # a gully: pointed at both ends, widest a third of the way down, gently curving down the fall line
        left, right = [], []
        for k in range(9):
            t = k / 8
            ww = w * 0.5 * min(1.0, t * 1.6) ** 0.7 + 0.3  # eve c4: widens down the fall line, foot hidden in the belt
            cx_ = x0 + lean * ln * t + 6 * math.sin(t * 2.2) * lean
            left.append((cx_ - ww + gr.uniform(-1, 1), y0 + ln * t))
            right.append((cx_ + ww * 0.8 + gr.uniform(-1, 1), y0 + ln * t))
        s.p(smooth_path(left + right[::-1]), col)
    # gullies on the near face, fanning out from the crater rim, of uneven length
    for (dx, dy0, ln, w, lean) in [(-120, 40, 150, 14, -0.45), (-260, 100, 170, 16, -0.7), (-40, 120, 200, 12, -0.25),
                                   (-400, 180, 120, 14, -0.9), (-190, 230, 160, 12, -0.5)]:
        wedge(sx + dx * (1 if c["light"] == "left" else -1) + (0 if c["light"] == "left" else 80), sy + dy0, ln * 1.8, w,
              lean * (1 if c["light"] == "left" else -1), far_col)
    # g-details-b c3 (lead: the mountain is a flat purple mass with a few streaks): Kibo's own grain from ref-1/ref-6:
    # radial lava ribs (a lit plane and a shade plane each) fanning down the fall line from the rim between the
    # barrancos, shorter and closer near the summit, long and wide apart on the shoulders, feet hidden in the cloud
    # belt; low-contrast lava-flow benches stepping down the long west shoulder; designed ice cliffs under the
    # glaciers (below).
    rb = random.Random(2203)
    light_left = c["light"] == "left"

    def ridge_y(x0):
        i = min(len(ridge) - 1, max(0, int(round(x0 / 4))))
        return ymap(ridge[i])
    split_x = sx + 40 if light_left else sx - 30
    # c4 b2 (lead: the ribs read as evenly spaced parallel combing): ribs come in groups (a close pair or triple,
    # then a wide open slope), and each group has its own length: long spurs run into the belt, short ones
    # stop on the upper face (ref-1/ref-6: the barrancos cut the face unevenly)
    xs_r, x_ = [], 230.0
    gr = random.Random(4471)
    while x_ < 1480:
        k_ = gr.choice((1, 2, 2, 3))
        base_f = gr.choice((0.42, 0.6, 0.95, 1.0, 1.05))
        for j in range(k_):
            xs_r.append((x_, base_f * gr.uniform(0.82, 1.08), (j - (k_ - 1) / 2.0) * 0.16))
            x_ += gr.uniform(18, 34) * (1.4 if abs(x_ - sx) > 240 else 1.0)
        x_ += gr.uniform(70, 170) * (1.25 if abs(x_ - sx) > 240 else 0.9)
    # c4 b2 polish: the same stepped lava-flow benches on the long east shoulder (ref-1: the shoulder toward the
    # Mawenzi saddle is banded too), in the shade face's own dark ink, own rng so the west benches stay put
    eb = random.Random(6620)
    for _ in range(18):
        bx = eb.uniform(sx + 220, 1560)
        by = ridge_y(bx) + eb.uniform(24, 150)
        if by > ymap(540):
            continue
        slope = (ridge_y(min(1599, bx + 20)) - ridge_y(bx - 20)) / 40.0
        L_ = eb.uniform(22, 70)
        th = eb.uniform(2.0, 3.2)
        if mode == "night" and L_ < 40:   # short benches read as specks at night
            continue
        p0 = (bx, by)
        p1 = (bx + L_, by + slope * L_ * 0.3)   # along the contour, not down the fall line
        s.p(path([p0, (p0[0] + L_ * 0.15, p0[1] - th), (p1[0] - L_ * 0.1, p1[1] - th * 0.8), p1,
                  (p1[0] - L_ * 0.2, p1[1] + th * 0.6), (p0[0] + L_ * 0.25, p0[1] + th * 0.5)]),
              KI_["kibo_rib_sh"] if light_left else KI_["kibo_bench"])
    for x0, lf, spl in xs_r:   # spl: a group fans out from the rim (no parallel comb)
        y0 = ridge_y(x0) + rb.uniform(4, 16) + (8 if abs(x0 - sx) < 200 else 0)
        ln = (ymap(560) - y0) * min(1.08, lf) * rb.uniform(0.95, 1.0)   # long spurs into the belt, short ones mid-face
        lean = (x0 - sx) / 520.0 + rb.uniform(-0.12, 0.12) + spl
        wmax = (9 + 0.02 * abs(x0 - sx)) * rb.uniform(0.7, 1.6)
        in_lit = (x0 < split_x) == light_left
        sun = -1 if light_left else 1
        litc = KI_[ "kibo_rib"] if in_lit else (c["lit"] if light_left else c["shade"])
        shc = c["shade"] if in_lit else KI_["kibo_rib_sh"]
        if not light_left:
            litc = c["lit"] if not in_lit else KI_["kibo_rib"]
        crest, side_s, side_l = [], [], []
        for k in range(10):
            t = k / 9
            cx_ = x0 + lean * ln * t + 5 * math.sin(t * 3.0 + x0) * t
            cy_ = y0 + ln * t
            # a spur: narrow at the rim, broad shoulder a third down, then a long even foot (never a needle)
            ww = wmax * (min(1.0, t * 2.6) ** 0.7) * (1.0 - 0.55 * max(0.0, t - 0.55) / 0.45) + 0.8
            crest.append((cx_, cy_))
            side_l.append((cx_ + sun * ww * rb.uniform(0.55, 0.8), cy_ + ww * 0.3))
            side_s.append((cx_ - sun * ww * rb.uniform(0.9, 1.25), cy_ + ww * 0.2))
        s.p(path(crest + side_s[::-1]), shc)
        s.p(path(crest + side_l[::-1]), litc)
    # lava-flow benches on the long west shoulder (low contrast, stepping down the slope, varied length)
    for _ in range(26):
        bx = rb.uniform(120, sx - 260)
        ry_ = ridge_y(bx)
        by = ry_ + rb.uniform(20, 140)
        if by > ymap(560) + 10:
            continue
        slope = (ridge_y(bx + 20) - ridge_y(bx - 20)) / 40.0
        L_ = rb.uniform(24, 80)
        th = rb.uniform(2.2, 3.6)
        p0 = (bx, by)
        p1 = (bx + L_, by + slope * L_ * 0.8)
        s.p(path([p0, (p0[0] + L_ * 0.15, p0[1] - th), (p1[0] - L_ * 0.1, p1[1] - th * 0.8), p1,
                  (p1[0] - L_ * 0.2, p1[1] + th * 0.6), (p0[0] + L_ * 0.25, p0[1] + th * 0.5)]),
              KI_["kibo_bench"] if light_left else KI_["kibo_rib_sh"])
    # c4 b2: value structure (ref-1/ref-6): a few deep shade gullies (barrancos) of unequal length between the rib
    # groups, widest a third down, and the heath-moorland band under the cloud belt (warm, hazy, ragged top with
    # darker heath clumps), so the dome reads lit face / gully / moor instead of one combed purple
    gz = random.Random(733)
    for gx0, gl in [(610, 0.55), (760, 0.9), (905, 0.4), (1160, 0.75), (1330, 0.95), (470, 0.7)]:
        gy0 = ridge_y(gx0) + 14
        gln = (ymap(560) - gy0) * gl
        glean = (gx0 - sx) / 560.0
        in_lit = (gx0 < split_x) == light_left
        gcol = c["shade"] if in_lit else KI_["kibo_rib_sh"]
        lft, rgt = [], []
        for k in range(9):
            t = k / 8
            cx_ = gx0 + glean * gln * t + 3 * math.sin(t * 5 + gx0)
            ww = (2 + 7 * math.sin(math.pi * min(1.0, t * 1.3)) ** 0.8) * gz.uniform(0.8, 1.2)
            lft.append((cx_ - ww * 0.6, gy0 + gln * t))
            rgt.append((cx_ + ww * 0.4, gy0 + gln * t))
        s.p(path(lft + rgt[::-1]), gcol)
    mz = random.Random(907)
    moor = dict(noon=("#7a6c8c", "#64587a"), night=("#2a2a62", "#222256"), dawn=("#8a6a88", "#6e5474"))[mode]
    top_ = []
    for xi in range(-10, 1620, 12):
        yt = max(ridge_y(min(1599, max(0, xi))) + 12, ymap(508) + 9 * math.sin(xi / 61.0) + 5 * math.sin(xi / 19.0 + 1.3) + mz.uniform(-4, 4) - 10 * max(0.0, 1 - abs(xi - 760) / 140))
        top_.append((xi, yt))
    s.p(path(top_ + [(1620, ymap(600)), (-10, ymap(600))]), moor[0])
    for _ in range(40):
        hx = mz.uniform(0, 1600)
        hy = max(ridge_y(min(1599, max(0, hx))) + 16, ymap(512) + mz.uniform(0, 30))
        hw, hh = mz.uniform(10, 26), mz.uniform(2.5, 4.5)
        s.p(path([(hx, hy), (hx + hw * 0.2, hy - hh), (hx + hw * 0.6, hy - hh * 0.8), (hx + hw, hy),
                  (hx + hw * 0.5, hy + hh * 0.5)]), moor[1])
    # southern icefields as remnants (references/kilimanjaro/ref-1, ref-6): two long tapering ice bands running
    # diagonally down-left from the rim (Decken/Kersten), a few short broken tongues and loose flecks beside
    # them, and the rim ice only in broken pieces; the east shoulder stays bare rock.
    ir = random.Random(17)

    def rim_y(x0):
        i = min(400, max(0, int(round(x0 / 4))))
        return ymap(ridge[i])

    def band(x0, ln, w, ang, col, seed):
        g = random.Random(seed)
        y0 = rim_y(x0) - 3
        dx, dy = -math.sin(ang), math.cos(ang) * 0.62
        nx, ny = dy, -dx
        left, right = [], []
        n = 7
        for k in range(n + 1):
            t = k / n
            ww = w * (1 - t) ** 0.8 * g.uniform(0.65, 1.2) + 1.0
            px, py = x0 + dx * ln * t, y0 + dy * ln * t
            left.append((px - nx * ww + g.uniform(-2, 2), py - ny * ww))
            right.append((px + nx * ww * 0.7, py + ny * ww * 0.7 + g.uniform(-2, 2)))
        # g-details-b c3: a designed ice cliff seats each glacier (its blunt lower front and the down-slope edge
        # show a shaded ice face, ref-1), then the glacier surface, then 2-3 crevasse arcs across it
        s.p(path([(x_, y_ + 4.5) for x_, y_ in left] + [(x_ + 1.5, y_ + 4.5) for x_, y_ in right[::-1]]), KI_["ice_cliff"])
        s.p(path(left + right[::-1]), col)
        for q in (0.3, 0.5, 0.7):
            k_ = int(q * n)
            (lx_, ly_), (rx_, ry_) = left[k_], right[k_]
            if math.hypot(rx_ - lx_, ry_ - ly_) < 8:
                continue
            mx_, my_ = (lx_ + rx_) / 2, (ly_ + ry_) / 2 + 2.5
            s.p(f"M{lx_ + (rx_ - lx_) * 0.2:.1f},{ly_ + (ry_ - ly_) * 0.2:.1f} Q{mx_:.1f},{my_ + 1.5:.1f} "
                f"{lx_ + (rx_ - lx_) * 0.8:.1f},{ly_ + (ry_ - ly_) * 0.8:.1f} Q{mx_:.1f},{my_ + 3.2:.1f} "
                f"{lx_ + (rx_ - lx_) * 0.2:.1f},{ly_ + (ry_ - ly_) * 0.2:.1f} Z", KI_["ice_cliff"] if col == c["ice"] else KI_["ice_crev"])
    lit_side = c["light"] == "left"
    # eve c3: on the broad new top the long diagonal bands read as streaks; the southern icefields as seen from
    # Moshi are short, broad glacier steps hanging from the rim along the whole summit line (ref-1, ref-6)
    for (dx, ln, w, ang, sd) in [(-200, 80, 18, 1.2, 5), (-130, 115, 27, 1.14, 1), (-55, 130, 30, 1.1, 2),
                                 (20, 105, 24, 1.18, 3), (90, 78, 19, 1.22, 4), (150, 52, 14, 1.28, 6)]:
        # g-details-b c3: the southern icefields (Heim, Kersten, Decken, Rebmann) read larger from Moshi in ref-1/ref-6:
        # longer, broader glacier bodies, each seated on its ice cliff
        band(sx + dx, ln * 1.45, w * 1.25, ang - 0.06, c["ice"] if (lit_side or dx > -30) else c["ice_shade"], sd)
    for _ in range(0):  # loose snow flecks (dropped: they read as stray pixels) on the south face, thinning out with distance from the bands
        fx = sx + ir.uniform(-160, 60)
        fy = rim_y(fx) + ir.uniform(10, 45) * (1 - abs(fx - sx + 40) / 330)
        r = ir.uniform(2, 5)
        s.p(path([(fx - r, fy), (fx - r * 0.2, fy - r * 0.5), (fx + r * 0.8, fy + r * 0.3), (fx - r * 0.3, fy + r * 0.8)]),
            c["ice"] if lit_side else c["ice_shade"])
    rim = [(x, y) for x, y in pts if abs(x - sx - 10) < 190]
    # broken rim ice: runs of the rim line with gaps (each run one polygon, so no seams)
    runs, cur = [], []
    for k in range(len(rim) - 1):
        (xa, ya), (xb, yb) = rim[k], rim[k + 1]
        steps = max(1, int((xb - xa) / 6))
        for j in range(steps + 1):
            t = j / steps
            xm, ym = xa + (xb - xa) * t, ya + (yb - ya) * t
            if math.sin(xm / 23.0 + 1.3) + 0.5 * math.sin(xm / 7.0) > -0.2:
                cur.append((xm, ym))
            elif cur:
                runs.append(cur)
                cur = []
    if cur:
        runs.append(cur)
    for run in runs:
        if len(run) < 2:
            continue
        s.p(path([(x, y - 1.5) for x, y in run] + [(x, y + 2.5) for x, y in run[::-1]]), c["rim"])
    s.add("</g>")

    # ---- forest and farm belt: the long dark ramp below the clouds (drawn first; the belt's base sits on it)
    belt_y = ymap(560)
    s.p(path([(-10, belt_y + 30), (600, belt_y + 34), (1600, belt_y + 28), (1610, 760), (-10, 760)]), c["forest"])
    s.p(path([(-10, belt_y + 95)] + [(x, belt_y + 92 + 5 * math.sin(x / 21.0)) for x in range(0, 1601, 20)] + [(1610, 790), (-10, 790)]), c["forest2"])

    # ---- the cloud belt at the mountain's waist (2,500-3,000 m, ref-1, ref-6): separate masses at different
    # heights wrapping Kibo's lower slopes, shaded undersides, the mountain's foot showing between belt and forest
    lt = -1 if c["light"] == "left" else 1

    # c15: the belt masses read as cotton puffs (big smooth half-domes). Belt cloud here is a stratocumulus
    # bank: a broad low plateau (flat-ish top) carrying many small billows of uneven size with their cusps kept,
    # lit cap on top, shaded body below; bases hidden by the forest, masses overlapping each other
    def belt_cloud(cx, cy, w, h, sd, lit, shade):
        g = random.Random(sd)
        x0, x1 = cx - w / 2, cx + w / 2
        bl = []
        x = x0 + g.uniform(0, 10)
        while x < x1:
            r = h * g.uniform(0.1, 0.32) * (1.6 if g.random() < 0.18 else 1.0)
            bl.append((x, r, g.uniform(-0.06, 0.1) * h))
            x += r * g.uniform(1.1, 1.9)
        m = 120
        xs = [x0 + (x1 - x0) * k / m for k in range(m + 1)]
        tilt = g.uniform(-0.12, 0.12)

        def top_at(x):
            t = (x - x0) / (x1 - x0)
            plat = math.sin(math.pi * t) ** 0.5          # flat plateau, tapering ends
            base_top = cy - h * 0.62 * plat - tilt * h * (t - 0.5)
            best = base_top
            for lx, r, off in bl:
                u = (x - lx) / (r * 1.25)
                if abs(u) < 1:
                    best = min(best, base_top + off - r * math.sqrt(1 - u * u) * plat)
            return best
        ys = [top_at(x) for x in xs]
        ys = [ys[0]] + [(ys[k - 1] + 4 * ys[k] + ys[k + 1]) / 6 for k in range(1, m)] + [ys[-1]]
        top = [(xs[k], min(ys[k], cy - 1)) for k in range(m + 1)]
        bot = [(x1 + 4, cy + 30), (x0 - 4, cy + 30)]
        d = path(top + bot)
        s.p(d, shade)
        cid = s.clip(d)
        s.add(f'<g clip-path="url(#{cid})">')
        dx, dy = lt * h * 0.05, -h * 0.05
        ph = g.uniform(0, 6)
        lower = []
        ysm = [sum(ys[max(0, k - 10):k + 11]) / len(ys[max(0, k - 10):k + 11]) for k in range(m + 1)]
        for k in range(m, -1, -4):
            t = k / m
            # the lit cap's lower edge: a slow scalloped line under the billows (not parallel to the top)
            lower.append((xs[k] + dx, ysm[k] + h * (0.4 + 0.09 * math.sin(t * 11 + ph) + 0.05 * math.sin(t * 29 + ph))))
        s.p(path([(x + dx, y + dy) for x, y in top] + lower), lit)
        s.add("</g>")

    # c14: two rows; the back row higher and smaller, the front row seated in the forest (the forest edge is
    # redrawn over its bases), so no mass shows a flat lens underside floating over the slope
    mopen(s, "cloud-belt-back", "clouds")   # c2: the two tiers sway apart (parallax drift in the app)
    for (cx, dy, w, h, sd) in [(1480, 40, 300, 96, 34), (250, 40, 340, 92, 31), (1120, 40, 340, 112, 33),
                               (700, 40, 380, 122, 32), (470, 40, 260, 86, 35), (920, 40, 240, 90, 36)]:
        belt_cloud(cx, belt_y + dy, w * 1.15, h * 1.25, sd, c["cloud_under"], c["cloud_under"])
    mclose(s)
    mopen(s, "cloud-belt-front", "clouds")
    for (cx, dy, w, h, sd) in [(1500, 46, 300, 64, 24), (110, 50, 360, 70, 21), (1200, 44, 380, 74, 23),
                               (790, 44, 480, 84, 22), (430, 50, 280, 58, 25), (1000, 50, 220, 52, 26)]:
        belt_cloud(cx, belt_y + dy, w * 1.1, h * 1.45, sd, c["cloud"], c["cloud_under"])
    mclose(s)
    # g-details-b c3 (lead: the forest belt is one flat dark slab with a bumpy top): the montane forest and Chagga
    # farm belt as a living stand (Commons: Kilimanjaro montane forest, Marangu home gardens): a dark ground mass,
    # then rows of camphor crowns growing with nearness, lit on the sun side, crownless dark gullies (the
    # barrancos), emergent podocarps over the ragged top edge, a lighter farm-belt band of banana/coffee crowns lower
    def belt_top(x):
        return belt_y + 31 + 3.5 * math.sin(x / 17.0) + 2.5 * math.sin(x / 6.3)
    s.p(path([(x, belt_top(x)) for x in range(-10, 1611, 10)] + [(1610, 760), (-10, 760)]), KI_["forest_dark"])
    fsun = -1 if c["light"] == "left" else 1
    KA.forest_stand(s, -10, 1610, belt_top, belt_y + 112, dict(dark=KI_["forest_dark"], shade=KI_["forest_shade"],
                    mid=KI_["forest_mid"], lit=KI_["forest_lit"], emergent=KI_["forest_em"]), 31, light=fsun,
                    r0=7.0, r1=13.0, rows=6, gullies=[(180, 48), (520, 60), (905, 40), (1330, 54)])
    # the farm belt under the forest: a lower stand of shade trees and bananas, lighter, its foot hedged by the plain
    KA.forest_stand(s, -10, 1610, lambda x: belt_y + 104 + 3 * math.sin(x / 29.0), belt_y + 148,
                    dict(dark=KI_["forest_dark"], shade=KI_["forest_shade"], mid=KI_["forest_mid"],
                         lit=KI_["forest_lit"], emergent=KI_["forest_em"]), 37, light=fsun, r0=8.0, r1=12.0, rows=3)

    # ---- dry-season plains with the red laterite road, and Moshi under its shade trees
    s.p(path([(-10, 735), (1610, 728), (1610, H + 10), (-10, H + 10)]), c["plain"])
    s.p(smooth_path([(-10, 820), (500, 805), (1000, 790), (1610, 780)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["plain2"])
    hr = random.Random(8)
    # far town band: one continuous scalloped band of shade-tree crowns, roofs in front
    # c17 (audit: the village was still one even row of white boxes along a line): the forest foot keeps only a
    # thin broken hedge of far crowns; the town is a few clusters at different depths on the plain, each one a
    # knot of shade trees with houses among them, every house and crown sized for its distance (px per metre grows
    # with depth below the plain's horizon at y 730), drawn back to front
    crowns = ([(x, 727 - max(0.0, 5 * math.sin(x / 7.3) + 4 * math.sin(x / 23.0) + 5 * math.sin(x / 97.0))) for x in range(-16, 1617, 8)]
              + [(x, 745 + 3 * math.sin(x / 13.0) + 2 * math.sin(x / 41.0)) for x in range(1616, -17, -16)])
    s.p(path(crowns), c["tree2"])

    def crown(x, y, r, col):
        # g-details-b c3: Grevillea/Albizia shade trees of many clumps (kit), not three circles
        KA.shade_tree(s, x, y + r * 1.15, r * 2.7, KI_["tree"], int(x * 7 + y * 3), light=fsun)

    # (centre x, ground y, houses, trees); far clusters small and tight, nearer ones larger and looser
    town_lights = []
    clusters = [(1450, 750, 4, 4), (330, 754, 6, 5), (860, 766, 5, 4), (590, 802, 4, 3), (1060, 786, 3, 3)]
    for (cx, cy, nh, nt) in sorted(clusters, key=lambda q: q[1]):
        k = (cy - 730) * 0.07             # px per metre at this depth
        items = []
        for q in range(nt):
            # shade trees stand mostly behind the houses; one in front breaks the row
            dyt = k * hr.uniform(0.5, 1.5) if q == 0 else -k * hr.uniform(1.5, 4.0)
            items.append(("t", cx + hr.gauss(0, k * 17), cy + dyt, k * hr.uniform(3.0, 4.2)))
        for _ in range(nh):
            items.append(("h", cx + hr.gauss(0, k * 13), cy + hr.uniform(-k * 1.0, k * 1.0), k * hr.uniform(6, 10)))
        items.sort(key=lambda it: it[2])
        for it in items:
            if it[0] == "t":
                _, x, y, r = it
                crown(x, y - r * 0.9, r, c["tree"])
            else:
                _, x, y, w = it
                # g-details-b c3: Chagga/Moshi houses in 3/4 view: mud-brick or rendered walls, lit front and
                # shaded side, framed door and window, corrugated-iron roofs (galvanised or red), eaves shadow
                hi = dict(KI_["house"])
                if hr.random() < 0.45:
                    hi.update(KI_["house_red"])
                KA.chagga_house(s, x, y, w * 1.05, hi, int(x * 13 + y), light=fsun, night=(c["win"] is not None),
                                lights=town_lights if c["win"] else None, side=1 if x < 800 else -1)
                hr.random()
    if town_lights and mode == "night":
        # g-details-b c3: each lit town window gets a small stepped halo beside its house (STYLE: lights by lit houses)
        with galib.mark(s, "town-lights", "lights"):
            for (lx, ly, lw) in town_lights:
                galib.glow(s, lx, ly, max(5.0, lw * 2.0), "#ffb85a", 0.22, steps=2)
    # a few lone shade trees between the clusters, sized for their depth
    for (x, y) in [(120, 758), (1250, 760), (1560, 770)]:
        k = (y - 730) * 0.07
        crown(x, y - k * 4.0, k * 4.2, c["tree"])
    # g-details-b c3 (notes.md: Moshi's flame trees and jacarandas): two flame trees (Delonix regia, a broad crown
    # of scarlet blossom clumps) and a jacaranda (violet) among the town clusters, sized for their depth
    FL = dict(noon=dict(trunk="#4a3a2a", shade="#8a2a1e", mid="#c43a22", lit="#e8642e", ground_sh="#b08c48"),
              night=dict(trunk="#0e0f2a", shade="#1a1236", mid="#2a1a44", lit="#3e2a5c", ground_sh="#141334"))
    JA = dict(noon=dict(trunk="#4a3a2a", shade="#4e3a7a", mid="#7a5ab0", lit="#a488d4", ground_sh="#b08c48"),
              night=dict(trunk="#0e0f2a", shade="#16143a", mid="#221e4e", lit="#34306a", ground_sh="#141334"))
    mk0 = "night" if mode == "night" else "noon"
    for (x, y, I_, sd_) in [(392, 762, FL[mk0], 501), (905, 776, FL[mk0], 502), (1488, 756, JA[mk0], 503)]:
        k = (y - 730) * 0.07
        # Delonix/jacaranda crowns spread wide and flat (umbrella form), so they use the umbrella kit shape
        I2 = dict(I_, trunk_lit=I_["trunk"])
        KA.umbrella_thorn(s, x, y, k * 9.0, I2, sd_, light=fsun, spread=1.0)
    # g-details-b c3 (notes.md: Moshi's church towers): a mission church with a square tower among the houses
    chI = dict(KI_["house"], **KI_["house_red"])
    chI.update(tower=("#f2ead8" if mode != "night" else "#5a5a92"), tower_sh=("#c8bca4" if mode != "night" else "#2c2c5e"))
    KA.church_tz(s, 968, 772, 30, chI, 77, light=fsun, night=(mode == "night"), lights=[] if mode == "night" else None)
    # dry field strips on the plain (flat, few, ruled like a lithograph's colour plates)
    for (x0, y0, x1, y1, w) in [(-10, 870, 300, 850, 40), (700, 900, 1500, 860, 34), (1000, 960, 1610, 925, 50), (-10, 960, 200, 945, 30)]:
        s.p(path([(x0, y0), (x1, y1), (x1, y1 + w * 0.5), (x0, y0 + w * 0.5)]), c["plain2"])
        # g-details-b c3: furrows in perspective (maize/bean strips, ref-4): bands converging toward the
        # mountain's foot, wider apart and thicker with nearness, ends cut by the strip edges
        vx_, vy_ = 820.0, 700.0
        nfur = 0  # (tried: furrow quads read as stray floating dashes at app size; dropped)
        for q in range(nfur):
            u0 = (q + 0.3) / nfur
            u1 = (q + 0.55) / nfur
            ax_, ay_ = x0 + (x1 - x0) * u0, y0 + (y1 - y0) * u0
            bx_, by_ = x0 + (x1 - x0) * u1, y0 + (y1 - y0) * u1
            d_ = w * 0.5
            def toward(px, py, dd):
                L = math.hypot(px - vx_, py - vy_) or 1.0
                return px + (px - vx_) / L * dd * 1.6, py + (py - vy_) / L * dd
            a2, b2 = toward(ax_, ay_, d_), toward(bx_, by_, d_)
            s.p(path([(ax_, ay_ + 1), (bx_, by_ + 1), (b2[0], min(b2[1], by_ + d_)), (a2[0], min(a2[1], ay_ + d_))]),
                KI_["furrow"])
    # eve c3 (lead: the road was still one big diagonal swoosh leading the eye): a modest dirt track, a few units
    # wide, that winds from behind the acacia trunk past the boma and the farms up to the town, mostly hidden by
    # thorn hedges and banana groves; only short stretches show between them
    def ribbon(pts, w0, w1, col):
        n = len(pts)
        left, right = [], []
        for k_, (px_, py_) in enumerate(pts):
            a_ = pts[max(0, k_ - 1)]
            b_ = pts[min(n - 1, k_ + 1)]
            dx_, dy_ = b_[0] - a_[0], b_[1] - a_[1]
            dl = math.hypot(dx_, dy_) or 1.0
            ww = (w0 + (w1 - w0) * k_ / (n - 1)) / 2
            left.append((px_ - dy_ / dl * ww, py_ + dx_ / dl * ww))
            right.append((px_ + dy_ / dl * ww, py_ - dx_ / dl * ww))
        s.p(smooth_path(left + right[::-1]), col)
    track = [(212, 922), (300, 918), (380, 906), (460, 896), (560, 892), (640, 889), (720, 878), (780, 862),
             (812, 846), (850, 832), (905, 816), (950, 798), (975, 786), (992, 778)]
    ribbon(track, 9, 2.5, c["road"])
    ribbon([(x_, y_ + 1.6) for x_, y_ in track[:8]], 4, 1.5, c["road2"])
    # thorn and euphorbia hedges along the field strips hide most of the track (low lumps, mid green)
    hz = random.Random(77)
    hcol = c["tree"]

    def ty_at(x):
        for (xa, ya), (xb, yb) in zip(track, track[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / (xb - xa)
        return track[-1][1] if x > track[-1][0] else track[0][1]
    for (h0, h1, hy, hh) in [(232, 366, 1, 19), (396, 562, 1, 17), (588, 776, 1, 18), (790, 846, 1, 13),
                             (934, 1008, 1, 8)]:
        # g-details-b c3: thorn/euphorbia hedges of small twiggy clusters with gaps and lit tops (not dome bumps)
        KA.thorn_bush(s, h0, h1, lambda xx: ty_at(xx) + 5, hh * 1.1, KI_["thorn"], int(h0), light=fsun)
        continue
        x_ = h0
        while x_ < h1:
            w_ = hz.uniform(10, 22) * hh / 10
            h_ = hz.uniform(0.7, 1.1) * hh
            yb_ = ty_at(x_ + w_ * 0.5) + 5 + hz.uniform(-1, 1) if hy > 0 else -hy
            s.p(smooth_path([(x_, yb_), (x_ + w_ * 0.2, yb_ - h_ * 0.8), (x_ + w_ * 0.5, yb_ - h_), (x_ + w_ * 0.8, yb_ - h_ * 0.7),
                             (x_ + w_, yb_)]), c["tree2"] if int(x_ / 23) % 3 == 0 else hcol)
            x_ += w_ * hz.uniform(0.55, 0.85)
    # a mid-distance umbrella thorn on the plain (one metre scale: ~60% of the near tree)
    mx, my = 1190, 870
    # g-details-b c3 (lead: the savanna is a large empty flat plane): a crayon texture of dry-grass lenses following
    # the plain's perspective (small and tight far, longer near), and a few far umbrella thorns at their depth
    import kit_photos as kp_
    kp_.turf_texture(s, 230, 1400, 760, 900, c["plain2"], 211, slope=-0.01, n=46, ln=(18, 60), th=(2.2, 3.6), grow=1.8)
    # c4 b2 (lead: the near savanna y 640-820 is a large empty tan plain): from the Moshi/Amboseli plain photos,
    # dry-grass drifts in three tones (sun-bleached crests, the plain, darker swales) lying along the perspective,
    # a cattle path worn pale from the boma across the plain, all kept above the calm foot (y > 902 in the middle)
    mk0 = [k_ for k_ in PAL if PAL[k_] is c][0]
    pale = dict(noon="#e2c47a", night="#403e6e", dawn="#d89a6a")[mk0]
    swale = dict(noon="#b48c4a", night="#262450", dawn="#9a5e42")[mk0]
    dz = random.Random(4127)
    for _ in range(120):
        y_ = dz.uniform(782, 1010)
        x_ = dz.uniform(-20, 1600)
        if 220 < x_ < 1380 and y_ > 896:
            continue
        if 360 < x_ < 600 and 820 < y_ < 870:   # the boma stands there
            continue
        dep = (y_ - 760) / 140.0
        L_ = dz.uniform(40, 110) * (0.6 + dep)
        th = dz.uniform(2.0, 4.0) * (0.6 + dep * 0.8)
        col = pale if dz.random() < 0.45 else swale
        sl = -0.012 + dz.uniform(-0.01, 0.01)
        pts_ = [(x_, y_)]
        for k in range(1, 6):
            t = k / 6
            pts_.append((x_ + L_ * t, y_ + sl * L_ * t - th * math.sin(math.pi * t) * dz.uniform(0.7, 1.2)))
        pts_.append((x_ + L_, y_ + sl * L_))
        pts_.append((x_ + L_ * 0.6, y_ + sl * L_ * 0.6 + th * 0.35))
        pts_.append((x_ + L_ * 0.25, y_ + sl * L_ * 0.25 + th * 0.3))
        if mk0 == "night":   # c4: thin drifts at night read as specks (check.py 816 -> 1372); the night plain stays quiet
            continue
        # c4 polish (smooth lenses counted as long straight edges: near blockiness 0.12 -> 0.16): each drift is a
        # grass drift with a tufted crest of blade tips (own rng, so the drift placement stays put)
        tr = random.Random(int(x_ * 7 + y_ * 13))
        nb = max(6, int(L_ / 5))
        top, bot = [], []
        for i in range(nb + 1):
            t = i / nb
            bx_ = x_ + L_ * t
            by_ = y_ + sl * L_ * t
            hump = th * math.sin(math.pi * t) ** 0.7
            tip = (th * 0.3 + 0.7) * tr.uniform(0.6, 1.3) if i % 2 and 0 < i < nb else 0.0
            top.append((bx_ + tr.uniform(-0.8, 0.8), by_ - hump - tip))
            bot.append((bx_, by_ + th * 0.3 * math.sin(math.pi * t) + tr.uniform(-0.4, 0.4)))
        s.p(path(top + bot[::-1]), col)
    cpath = [(592, 858), (700, 866), (820, 874), (960, 872), (1060, 880), (1130, 886)]
    lpts, rpts = [], []
    for i, (px_, py_) in enumerate(cpath):
        w_ = 1.4 + i * 0.5
        lpts.append((px_, py_ - w_))
        rpts.append((px_, py_ + w_ * 0.8))
    s.p(smooth_path(lpts + rpts[::-1]), pale)
    for (tx_, ty_, th_, sd_) in [(402, 768, 36, 82), (1408, 790, 48, 84)]:
        KA.umbrella_thorn(s, tx_, ty_, th_, KI_["thorn"], sd_, light=fsun, spread=1.15)
    s.p(smooth_path([(mx - 90, my + 3), (mx, my - 5), (mx + 95, my + 3)], close=False) + " Z", c["plain2"])
    # g-details-b c3: Vachellia tortilis from photographs: forked zig-zag trunk, flat tiers of many leaf clusters
    KA.umbrella_thorn(s, mx, my, 118, KI_["thorn"], 71, light=fsun, spread=1.25)

    # eve c1 (culture at a glance): a Maasai boma of round thatched huts inside a thorn fence on the left plain,
    # and two giraffes browsing by the mid acacia (bigger than true, as on the posters; sized near the tree)
    mk = [k_ for k_ in PAL if PAL[k_] is c][0]
    gcol = dict(noon=("#c4842e", "#6e3a1a", "#b98440"), night=("#3c3a6c", "#3c3a6c", "#4a4a80"),
                dawn=("#c98a5a", "#7a4a38", "#a8704a"))[mk]
    hutc = dict(noon=("#b98a5a", "#7e5a38", "#d8b880", "#a68450"), night=("#1c1e44", "#121434", "#2a2c5c", "#1e2048"),
                dawn=("#a8745a", "#6e4c44", "#d0a07a", "#9a7060"))[mk]
    bx, byy = 470, 846
    kb = (byy - 730) * 0.07 * 1.35  # poster licence: the boma a little larger than its depth
    s.p(smooth_path([(bx - 115, byy + 6), (bx - 60, byy - 6), (bx + 60, byy - 7), (bx + 118, byy + 5), (bx + 60, byy + 14),
                     (bx - 60, byy + 14)]), c["plain2"])
    huts = [(-78, -3), (-30, -7), (22, -6), (74, -2), (-52, 8), (44, 9)]
    # g-details-b c3: Maasai enkaji (low loaf huts of mud and dung, Commons photos of Maasai bomas), not boxes
    eI = dict(wall=hutc[2], wall_sh=hutc[0], patch=hutc[3], door=hutc[1], ground_sh=c["plain2"])
    for (dx, dy) in sorted(huts, key=lambda q: q[1]):
        KA.enkaji(s, bx + dx, byy + dy, kb * 6.2, eI, int(dx * 3 + 50), light=fsun)
    for (dx, dy) in []:
        hx, hy = bx + dx, byy + dy
        hw, hh = kb * 2.3, kb * 1.5
        s.p(f"M{hx - hw},{hy} L{hx - hw},{hy - hh} L{hx + hw},{hy - hh} L{hx + hw},{hy} Q{hx},{hy + 3} {hx - hw},{hy} Z", hutc[0])
        s.p(f"M{hx + hw * 0.25},{hy + 1.5} L{hx + hw * 0.25},{hy - hh} L{hx + hw},{hy - hh} L{hx + hw},{hy} Z", hutc[1])
        s.p(path([(hx - hw * 1.18, hy - hh + 1), (hx - hw * 0.2, hy - hh - kb * 2.0), (hx + hw * 0.2, hy - hh - kb * 2.0),
                  (hx + hw * 1.18, hy - hh + 1)]), hutc[2])
        s.p(path([(hx + hw * 0.05, hy - hh - kb * 2.0), (hx + hw * 0.2, hy - hh - kb * 2.0), (hx + hw * 1.18, hy - hh + 1),
                  (hx + hw * 0.4, hy - hh + 1)]), hutc[3])
        s.rect(hx - hw * 0.55, hy - hh * 0.7, hw * 0.4, hh * 0.7, hutc[1])
    # the thorn fence: a low ragged ring in front
    fz = random.Random(5)
    # (a thorn hedge of small irregular bushes in a mid brown, not a ruled black line)
    fcol = dict(noon="#8a6a3a", night="#14163a", dawn="#7a5248")[mk]
    x_ = bx - 122
    # (tried c3: the fence as kit thorn_bush clusters read well but added ~350 check.py specks; kept the plain brush)
    while x_ < bx + 122:
        w_ = fz.uniform(9, 20)
        h_ = fz.uniform(5, 10)
        yb_ = byy + 15 + fz.uniform(-1, 1)
        s.p(smooth_path([(x_, yb_), (x_ + w_ * 0.2, yb_ - h_ * 0.8), (x_ + w_ * 0.5, yb_ - h_), (x_ + w_ * 0.8, yb_ - h_ * 0.7),
                         (x_ + w_, yb_)]), fcol)
        x_ += w_ * fz.uniform(0.6, 0.9)
    # a Maasai herder in a red shuka with his cattle beside the boma; at night a fire glows inside the hedge
    if mk == "night":
        with galib.mark(s, "boma-fire", "lights"):  # c2: stepped crisp rings (no soft glow)
            galib.glow(s, bx - 5, byy - 4, 30, "#ffb85a", 0.36, steps=3)
            s.rect(bx - 7, byy - 8, 4, 4, "#ffcf6a")
    else:
        # g-details-b c3: the herder and his zebu from photographs (humped, lyre horns, dewlap), not blocks
        hx_, hy_ = bx + 150, byy + 18
        KA.person(s, hx_, hy_, 26, dict(skin="#3a2620", cloth="#c8302a", wrap="#a82424", load="#c8302a",
                                        ground_sh=c["plain2"]), 5, facing=1)
        s.p(path([(hx_ + 5.5, hy_), (hx_ + 7.2, hy_ - 30), (hx_ + 8.4, hy_ - 30), (hx_ + 6.7, hy_)]), "#3a2620")
        herd = dict(noon=[("#e8dcc4", "#b8a68a"), ("#8a5a36", "#5e3a22"), ("#3a2a22", "#241a16"), ("#d8c8a8", "#a8957a")],
                    dawn=[("#d8b8a0", "#a8887a"), ("#7a4a38", "#4e2e26"), ("#3a2228", "#24161a"), ("#c8a890", "#98786a")])[mk]
        for i, (dx, dy, fc) in enumerate([(178, 14, 1), (204, 19, 1), (232, 12, -1), (196, 26, 1)]):
            cc_, cs_ = herd[i]
            KA.zebu(s, bx + dx, byy + dy, 24, dict(coat=cc_, coat_sh=cs_, horn="#e8e0cc", hoof="#2a1e18",
                                                   ground_sh=c["plain2"]), 60 + i, facing=fc)
    if False:
        cows = dict(noon=("#e8dcc4", "#6a4a32", "#3a2a22"), dawn=("#d8b8a0", "#6a4238", "#3a2228"))[mk]
        for i, (dx, dy, col) in enumerate([]):
            cx2, cy2 = bx + dx, byy + dy
            cc_ = cows[col]
            s.p(path([(cx2 - 11, cy2 - 13), (cx2 + 9, cy2 - 14), (cx2 + 11, cy2 - 7), (cx2 - 11, cy2 - 6)]), cc_)
            s.p(path([(cx2 + 9, cy2 - 15), (cx2 + 15, cy2 - 13), (cx2 + 15, cy2 - 9), (cx2 + 10, cy2 - 9)]), cc_)
            s.add(f'<path d="M{cx2 + 10},{cy2 - 15} q2,-4 5,-4" stroke="#e8e0cc" stroke-width="1" fill="none"/>')
            for lx in (-9, -6, 6, 9):
                s.rect(cx2 + lx - 0.8, cy2 - 7, 1.6, 7, cc_ if col else cows[1])

    def giraffe(gx, gy, sc, flip, browse):
        f = -1 if flip else 1
        s.add(f'<g transform="translate({gx},{gy}) scale({sc * f},{sc})">')
        body, spot, lit = gcol
        # legs, body sloping down to the rump, long neck rising to the head
        for lx in (-14, -9, 13, 18):
            s.rect(lx - 0.5, -34, 4, 34, body)  # a touch thicker (thin legs read as sticks)
        s.p("M-18,-36 C-18,-46 -8,-50 6,-52 C16,-53 22,-50 24,-44 L22,-34 C10,-32 -6,-31 -16,-33 Z", body)
        neck_top = (34, -96) if not browse else (40, -92)
        s.p(f"M14,-50 C20,-64 26,-80 {neck_top[0] - 4},{neck_top[1]} L{neck_top[0] + 5},{neck_top[1] + 2} "
            f"C34,-78 28,-60 24,-44 Z", body)
        hx_, hy_ = neck_top
        s.p(f"M{hx_ - 4},{hy_ - 2} L{hx_ + 12},{hy_ + 2} L{hx_ + 13},{hy_ + 6} L{hx_ + 2},{hy_ + 6} Z", body)
        s.rect(hx_ - 1, hy_ - 8, 1.6, 6, spot)
        s.rect(hx_ + 3, hy_ - 8, 1.6, 6, spot)
        sp = random.Random(int(gx))
        for _ in range(9):
            px_, py_ = sp.uniform(-14, 18), sp.uniform(-49, -37)
            s.p(path([(px_, py_), (px_ + 4, py_ - 1), (px_ + 5, py_ + 3), (px_ + 1, py_ + 4)]), spot)
        for (nx, ny) in [(18, -58), (22, -68), (26, -78), (30, -87)]:
            s.p(path([(nx, ny), (nx + 3, ny - 1), (nx + 4, ny + 3), (nx + 1, ny + 3)]), spot)
        s.add("</g>")
    # g-details-b c3 (lead: the giraffes are flat cut-outs): Masai giraffes with patched coats, shaded far legs, mane
    gI = dict(noon=dict(coat="#e6c890", patch="#9a5a2a", patch_sh="#7a4220", shade="#b08a58", mane="#5a3418",
                        hoof="#3a2418", ground_sh="#a9813f"),
              night=dict(coat="#4a4880", patch="#26244e", patch_sh="#1e1c44", shade="#2e2c5c", mane="#1a1838",
                         hoof="#121230", ground_sh="#141334"))
    gI["dawn"] = gI["noon"]
    KA.giraffe(s, 1300, 880, 102, gI[mk], 41, facing=-1, browse=True)   # browsing the mid acacia
    KA.giraffe(s, 1095, 892, 92, gI[mk], 42, facing=1)
    if False:
        giraffe(1300, 880, 1.2, True, True)  # browsing the mid acacia
        giraffe(1095, 892, 1.05, False, False)
    # c4 b2: stones with shadows scattered in loose groups over the mid plain, and a second herd grazing by the
    # cattle path (sized for their depth like the boma herd), all above the calm foot
    stI = dict(noon=dict(lit="#c88a5a", mid="#9a6440", shade="#6e4630", ground_sh="#a9813f", blade="#9a7a3e"),
               night=dict(lit="#4a4880", mid="#302e5e", shade="#1e1c44", ground_sh="#141334", blade="#262450"))
    stI["dawn"] = stI["noon"]
    sz = random.Random(5521)
    for (gx_, gy_, n_) in [(300, 830, 3), (655, 892, 2), (985, 846, 4), (1150, 858, 2), (1330, 900, 3),
                           (260, 950, 3), (1440, 960, 2), (640, 812, 2)]:
        for _ in range(n_):
            yy = gy_ + sz.uniform(-5, 5)
            xx, ww_, sd_ = gx_ + sz.uniform(-22, 22), (3 + (yy - 790) * 0.06) * sz.uniform(0.7, 1.4), sz.randint(0, 9999)
            if mk == "night" and ww_ < 7:   # small stones vanish at night (specks)
                continue
            KA.field_stone(s, xx, yy, ww_, stI[mk], sd_, light=fsun)
    # c4 b2: termite mounds, the savanna's own landmark (Commons photos of the Moshi/Amboseli plains): laterite
    # spires at their depth, one by the cattle path, one on the far plain, one on the left side bank
    for (mx_, my_, mh_, msd) in [(1010, 884, 26, 7), (690, 826, 15, 8), (120, 900, 34, 9)]:
        # a lower side turret leaning on the main spire (a lone cone read as a little pyramid)
        KA.termite_mound(s, mx_ - fsun * mh_ * 0.4, my_ + 0.5, mh_ * 0.55, stI[mk], msd + 50, light=fsun)
        KA.termite_mound(s, mx_, my_, mh_, stI[mk], msd, light=fsun)
    if mk != "night":
        herd2 = dict(noon=[("#8a5a36", "#5e3a22"), ("#e8dcc4", "#b8a68a"), ("#3a2a22", "#241a16")],
                     dawn=[("#7a4a38", "#4e2e26"), ("#d8b8a0", "#a8887a"), ("#3a2228", "#24161a")])[mk]
        for i, (hx2, hy2, fc) in enumerate([(742, 876, -1), (774, 884, 1), (808, 872, -1)]):
            cc_, cs_ = herd2[i]
            KA.zebu(s, hx2, hy2, 21 + (hy2 - 860) * 0.15, dict(coat=cc_, coat_sh=cs_, horn="#e8e0cc", hoof="#2a1e18",
                                                               ground_sh=c["plain2"]), 90 + i, facing=fc)
    # g-details-b c3: the near plain is never empty (ref-4, Commons Moshi roadside photos): dry tufts graded by
    # depth on both side banks (calm foot kept in the middle), a few laterite stones seated in the grass, villagers
    # walking the red track with loads on their heads
    tz = random.Random(919)
    # clumps of 2-4 tufts (never an even sprinkle), larger toward the frame foot
    for _ in range(16):
        cy0 = tz.uniform(890, 1015)
        side_ = tz.random() < 0.5
        cx0 = tz.uniform(-10, 240) if side_ else tz.uniform(1360, 1610)
        if 1380 < cx0 < 1600 and cy0 < 935:
            continue
        for q in range(tz.randint(2, 4)):
            tx_ = cx0 + tz.uniform(-18, 18) * (1 + (cy0 - 890) / 80)
            ty_ = cy0 + tz.uniform(-4, 4)
            hh_ = (10 + (ty_ - 880) * 0.2) * tz.uniform(0.6, 1.2)
            KA.grass_tuft(s, tx_, ty_, hh_, KI_["tuft"], int(tx_ * 3 + ty_), light=fsun, n=6 + int(hh_ / 7))
    for _ in range(0):   # (sparse mid-plain tufts dropped: they counted as small specks)
        ty_ = tz.uniform(800, 890)
        tx_ = tz.uniform(250, 1350)
        KA.grass_tuft(s, tx_, ty_, 3 + (ty_ - 790) * 0.06, KI_["tuft"], int(tx_ + ty_ * 7), light=fsun, n=5)
    for (px_, py_, ph_, ld, pi) in [(612, 890, 22, "basket", "person2"), (628, 888, 20, None, "person"),
                                    (905, 818, 14, "bananas", "person")]:
        if mk != "night":
            KA.person(s, px_, py_, ph_, KI_[pi], int(px_), load=ld, facing=1 if px_ > 620 else -1)
    # ---- umbrella thorn acacia framing the left: flat layered crown on a forked trunk
    # g-details-b c3: the framing thorn is articulated (dark, quiet, but many leaf clusters in tiers on zig-zag limbs)
    KA.umbrella_thorn(s, 205, H + 40, 500, KI_["frame_thorn"], 5, light=fsun, spread=0.7)

    # ---- eve c2 (lead: the big corner leaf read as a sticker): a Chagga home garden standing ON the plain at the
    # right: a small house with a rust tin roof among banana plants, each plant a pseudostem with arching leaves,
    # lit on the sun side and shaded on the other, with a ground shadow; sized for its depth (poster licence 1.4x)
    lit_left = c["light"] == "left"
    sh_col = c["plain2"]

    def banana(x, y, hgt, seed):
        rb = random.Random(seed)
        cw = hgt * 0.07
        cy_ = y - hgt * 0.4
        s.p(f"M{x - cw * 1.3},{y} C{x - cw},{y - hgt * 0.2} {x - cw * 0.8},{cy_ + 6} {x - cw * 0.6},{cy_} "
            f"L{x + cw * 0.6},{cy_} C{x + cw * 0.8},{cy_ + 6} {x + cw},{y - hgt * 0.2} {x + cw * 1.3},{y} Z", c["banana2"])
        s.p(f"M{x - cw * 1.3},{y} C{x - cw},{y - hgt * 0.2} {x - cw * 0.8},{cy_ + 6} {x - cw * 0.6},{cy_} "
            f"L{x},{cy_} L{x},{y} Z", c["banana"] if lit_left else c["banana2"])
        L = hgt * 0.62
        leaves = [(-1, 18, 0.28), (1, 14, 0.3), (-1, 48, 0.12), (1, 52, 0.12), (-1, 80, 0.0), (1, 74, 0.04)]
        for (sd, adeg, droop) in leaves:
            ln = L * rb.uniform(0.85, 1.05)
            a_ = math.radians(adeg)
            tx_ = x + sd * math.cos(a_) * ln
            ty_ = cy_ - math.sin(a_) * ln + droop * ln
            mx_ = x + sd * math.cos(a_) * ln * 0.5
            my_ = cy_ - math.sin(a_) * ln * 0.5 - 0.22 * ln
            wv = ln * 0.3
            dl = math.hypot(tx_ - x, ty_ - cy_) or 1.0
            nx_, ny_ = -(ty_ - cy_) / dl, (tx_ - x) / dl
            lit = (sd < 0) == lit_left
            col = c["banana"] if lit else c["banana2"]
            s.p(f"M{x:.1f},{cy_:.1f} Q{mx_ + nx_ * wv:.1f},{my_ + ny_ * wv:.1f} {tx_:.1f},{ty_:.1f} Q{mx_ - nx_ * wv * 0.8:.1f},{my_ - ny_ * wv * 0.8:.1f} {x:.1f},{cy_ + 2:.1f} Z", col)
            s.add(f'<path d="M{x:.1f},{cy_:.1f} Q{mx_:.1f},{my_:.1f} {tx_:.1f},{ty_:.1f}" stroke="{c["banana2"] if lit else c["banana"]}" '
                  f'stroke-width="{max(1.0, hgt * 0.012):.1f}" fill="none"/>')

    gx0, gy0 = 1500, 902
    s.p(smooth_path([(gx0 - 120, gy0 + 4), (gx0 - 40, gy0 - 6), (gx0 + 80, gy0 - 6), (gx0 + 130, gy0 + 3), (gx0 + 40, gy0 + 12),
                     (gx0 - 60, gy0 + 12)]), sh_col)
    # g-details-b c3: a Chagga homestead (kihamba) from photographs of Marangu: a beehive hut of layered thatch
    # beside a mud-brick house under a rusting iron roof in 3/4 view, smoke from the cooking fire, coffee bushes
    # under the bananas, a woman carrying a bunch of bananas home
    hl = []
    KA.chagga_house(s, gx0 - 52, gy0 - 1, 70, KI_["house"], 9, light=fsun, night=(mk == "night"),
                    lights=hl if mk == "night" else None, side=1)
    KA.chagga_house(s, gx0 + 40, gy0 - 4, 42, KI_["house"], 10, light=fsun, roof="thatch")
    with galib.mark(s, "homestead-smoke", "smoke"):
        sm = random.Random(4)
        for k in range(5):
            r_ = 4.5 + k * 2.4
            px_ = gx0 + 42 + k * sm.uniform(4, 8) + 4 * math.sin(k * 1.3)
            py_ = gy0 - 48 - k * 13
            s.p(smooth_path([(px_ - r_, py_), (px_ - r_ * 0.4, py_ - r_ * 0.9), (px_ + r_ * 0.5, py_ - r_ * 0.8),
                             (px_ + r_, py_ + r_ * 0.1), (px_ + r_ * 0.2, py_ + r_ * 0.6), (px_ - r_ * 0.6, py_ + r_ * 0.5)]),
                  KI_["smoke"], f'fill-opacity="{0.8 - k * 0.12:.2f}"')
    if hl:
        with galib.mark(s, "homestead-lights", "lights"):
            for (lx, ly, lw) in hl:
                galib.glow(s, lx, ly, lw * 2.2, "#ffb85a", 0.3, steps=2)
    KA.coffee_rows(s, gx0 - 150, gx0 + 120, gy0 + 6, gy0 + 22, KI_["coffee"], 12, light=fsun, rows=2)
    for (x_, y_, h_, sd_) in [(gx0 - 78, gy0 + 2, 128, 3), (gx0 + 92, gy0 + 4, 146, 4), (gx0 + 122, gy0 - 2, 104, 6),
                              (gx0 - 40, gy0 + 9, 118, 7)]:
        KA.banana(s, x_, y_, h_, KI_["ban"], sd_, light=fsun)
    if mk != "night":
        KA.person(s, gx0 - 128, gy0 + 26, 34, KI_["person"], 3, load="bananas", facing=1)
    # eve c3: a small banana grove (Chagga shamba) on the plain that hides the track's middle stretch
    KA.coffee_rows(s, 800, 960, 836, 852, KI_["coffee"], 13, light=fsun, rows=2)
    for (x_, y_, h_, sd_) in [(842, 842, 46, 11), (872, 838, 54, 12), (905, 828, 50, 13), (930, 830, 42, 14),
                              (858, 850, 58, 15), (892, 846, 52, 16)]:
        KA.banana(s, x_, y_, h_ * 1.1, KI_["ban"], sd_, light=fsun)
    if mk != "night":   # c2: a pair of storks and a hornbill over the plain (marked: they glide in the app)
        galib.birds(s, {"bird": "#2a2630" if mk == "noon" else "#3a2a34"},
                    [(1450, 300), (1486, 284), (1516, 310)], s=10, name="birds")
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "kilimanjaro", "dawn")
    print("mean s", sum(t) / len(t))
