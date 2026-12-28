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
import kit_posters_africa as ka  # noqa: E402
from kit_posters_africa import AF  # noqa: E402

PEAK = load_peak("kilimanjaro")
HZ = PEAK["projection"]["horizonY"]


def ymap(y):
    return 720 + (y - HZ) * 1.35


PAL = {
    "noon": dict(
        sky=[(0, "#2a5ca6"), (0.55, "#6b9ccf"), (1, "#d7e4e6")],
        lit="#7b7bb3", shade="#4d4f88", ice="#fbf9f2", ice_shade="#c9d2ea", rim="#ffffff",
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


# g-details-a c3: the mountain's own grain (ridge crests, deep gullies, the heath/moor zone under the rock) and
# the East-African detail kit for plants, houses, people and ground
MT = {
    "noon": dict(lit2="#9190c2", deep="#3d3f74", moor="#5a6584", moor2="#6a7792", scree="#7c7aac"),
    "night": dict(lit2="#4c4e94", deep="#21235a", moor="#22265a", moor2="#2c3170", scree="#34367a"),
    "dawn": dict(lit2="#b8849e", deep="#4a4880", moor="#5e4f7e", moor2="#7a628c", scree="#9a7896"),
}


def build(mode, W, H):
    c = PAL[mode]
    mt = MT[mode]
    A = AF[mode]
    LX = -1 if c["light"] == "left" else 1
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
    # g-details-a c3: lava ribs down the fall line on both faces, each a pale crest sliver on its sun side and a
    # darker flank on the other, of uneven width, length and spacing (never a stamp); they end under the cloud belt
    belt_y = ymap(560)

    def rim_y(x0):
        i = min(400, max(0, int(round(x0 / 4))))
        return ymap(ridge[i])

    def _kx(y):
        if LX < 0:
            return sx + 40 + 0.3 * (y - sy)
        return sx - 30 + 0.24 * (y - sy)

    def face_lit(x, y):
        return (x < _kx(y)) if LX < 0 else (x > _kx(y))
    rr_ = random.Random(77)
    xr = sx - 600
    while xr < sx + 460:
        x0 = xr + rr_.uniform(-10, 10)
        y0 = rim_y(x0) + rr_.uniform(18, 70) + (0 if abs(x0 - sx) < 250 else rr_.uniform(10, 40))
        short = rr_.random() < 0.35
        ln = (belt_y - 20 - y0) * (rr_.uniform(0.72, 0.88) if short else rr_.uniform(0.85, 1.05))   # c4: no ribs ending mid-face (read as lenses)
        if ln > 30:
            lean = (x0 - sx) / 300.0 + rr_.uniform(-0.2, 0.2)   # c4: varied lean (the ribs read combed)
            w = rr_.uniform(8, 26) if rr_.random() < 0.55 else rr_.uniform(34, 72)
            if short:
                w = min(w, 24.0)   # c4 polish: a short wide rib read as a floating rounded lens
            lit_here = face_lit(x0, y0 + ln * 0.3)
            if lit_here:
                crest = galib.mix(lit_col, mt["lit2"], rr_.uniform(0.3, 0.6))
                flank = galib.mix(lit_col, far_col, rr_.uniform(0.4, 0.7))
            else:
                crest = galib.mix(far_col, lit_col, rr_.uniform(0.14, 0.28) * (0.5 if c is PAL["night"] else 1.0))   # c3: calmer under the moon
                flank = galib.mix(far_col, mt["deep"], rr_.uniform(0.3, 0.6))
            cs_, ls_, fs_ = [], [], []
            ph = rr_.uniform(0, 6)
            for k in range(13):
                t = k / 12
                cxk = x0 + lean * ln * t + 5 * math.sin(t * 3 + ph)
                cyk = y0 + ln * t
                ww = w * (0.2 + 0.8 * math.sin(math.pi * min(1.0, 0.08 + t * 0.8)) ** 0.8)
                cs_.append((cxk, cyk))
                ls_.append((cxk + LX * ww * 0.6, cyk))
                fs_.append((cxk - LX * ww * 0.45, cyk))
            s.p(smooth_path(cs_ + fs_[::-1]), flank)
            s.p(smooth_path(cs_ + ls_[::-1]), crest)
        xr += rr_.uniform(28, 64) if rr_.random() < 0.45 else rr_.uniform(95, 200)   # c4: clustered ribs, open gaps
    # gullies on the near face, fanning out from the crater rim, of uneven length
    for (dx, dy0, ln, w, lean) in [(-120, 40, 150, 14, -0.45), (-260, 100, 170, 16, -0.7), (-40, 120, 200, 12, -0.25),
                                   (-400, 180, 120, 14, -0.9), (-190, 230, 160, 12, -0.5),
                                   (-215, 30, 185, 15, -0.12), (-95, 190, 120, 10, -0.05)]:   # c4: the empty lit centre
        # c3 polish: broad barranco planes (a valley in a tone between the lit and shade faces) with a lit far wall,
        # instead of narrow dark streaks: larger-scale structure on the hero at the scene's grain
        xw = sx + dx * (1 if c["light"] == "left" else -1) + (0 if c["light"] == "left" else 80)
        lnw = lean * (1 if c["light"] == "left" else -1)
        st_ = gr.getstate()
        wedge(xw, sy + dy0, ln * 1.8, w * 3.0, lnw, galib.mix(lit_col, far_col, 0.8))
        gr.setstate(st_)
        wedge(xw - LX * w * 0.9, sy + dy0 + 6, ln * 1.7, w * 0.9, lnw, galib.mix(lit_col, mt["lit2"], 0.9 if LX < 0 else 0.3))
        gr.setstate(st_)
        wedge(xw + LX * w * 0.35, sy + dy0 + 4, ln * 1.75, w * 0.9, lnw, far_col)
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
        s.p(path(left + right[::-1]), col)
    lit_side = c["light"] == "left"
    # g-details-a c3: the heath/moor zone above the cloud belt (Kibo's lower slopes are heath, not rock): a band
    # whose top edge reaches up the gullies and dips on the ribs, lit half on the sun face, tussock ridges in it
    # c4 polish: the band's sine top read as a ruled slab; heath tongues now reach up the gullies (narrow fingers of
    # uneven height) and the edge dips on the ribs
    _hr = random.Random(212)
    _tongues = [(_hr.uniform(-10, 1610), _hr.uniform(34, 80), _hr.uniform(8, 22)) for _ in range(22)]

    def _moor_top(x):
        y = belt_y - 92 + 10 * math.sin(x / 37.0) + 6 * math.sin(x / 13.0 + 1) + 12 * math.sin(x / 91.0)
        for (tx, tw, th) in _tongues:
            u = (x - tx) / tw
            if abs(u) < 1.0:
                y -= th * 0.5 * (1 + math.cos(math.pi * u))   # broad cosine swells (narrow fingers read as flames)
        return y
    mo = [(x, _moor_top(x)) for x in range(-10, 1611, 4)]
    mpoly = smooth_path(mo, close=False) + " L1610,800 L-10,800 Z"
    s.p(mpoly, galib.mix(far_col, A["forest"][3], 0.32))   # c4: a distinct moorland band under the cloud
    if LX < 0:
        lface = path(line + [(-20, 800), (-20, sy - 20)])
    else:
        lface = path(line + [(1620, 800), (1620, sy - 20)])
    fc = s.clip(lface)
    s.add(f'<g clip-path="url(#{fc})">')
    s.p(mpoly, galib.mix(lit_col, A["forest"][2], 0.3))
    s.add("</g>")
    # c4 polish: the heath band read as one flat slab; its lower half (giant-heather scrub toward the forest) is a
    # darker zone with its own wavering edge, so the band has a lit upper heath and a dark lower scrub
    mo2 = [(x, _moor_top(x) + max(4.0, 24 + 18 * math.sin(x / 71.0 + 2) + 9 * math.sin(x / 23.0) - 0.6 * (_moor_top(x) - (belt_y - 92))))
           for x in range(-10, 1611, 6)]
    s.p(smooth_path(mo2, close=False) + " L1610,800 L-10,800 Z", galib.mix(far_col, A["forest"][3], 0.5))
    s.add(f'<g clip-path="url(#{fc})">')
    s.p(smooth_path(mo2, close=False) + " L1610,800 L-10,800 Z", galib.mix(lit_col, A["forest"][2], 0.5))
    s.add("</g>")
    hz_ = random.Random(91)
    for row in range(0):   # (tussock dashes read as stamped holes; dropped)
        yb = belt_y - 78 + row * 14
        x_ = -10 + hz_.uniform(0, 30)
        while x_ < 1610:
            wv = hz_.uniform(22, 60)
            yy = yb + 4 * math.sin(x_ / 29.0 + row)
            s.p(smooth_path([(x_, yy + 2), (x_ + wv * 0.3, yy - 2.2), (x_ + wv * 0.7, yy - 1.6), (x_ + wv, yy + 2), (x_ + wv * 0.5, yy + 3.5)]),
                mt["deep"] if hz_.random() < 0.5 else mt["moor"])
            x_ += wv + hz_.uniform(14, 50)

    # glaciers with designed edges: each icefield a broad body from the rim tapering down its gully to a blunt
    # STEPPED front (ice cliffs), a shaded flank, two crevasse terraces across it and a dark rock shadow under the
    # front (ref-1: the Decken/Kersten/Heim icefields hang from the rim as broad white tongues)
    def glacier(x0, ln, w, ang, col, seed):
        g = random.Random(seed)
        y0 = rim_y(x0) - 3
        dx, dy = -math.sin(ang), math.cos(ang) * 0.62
        nx, ny = dy, -dx
        L_, R_, C_ = [], [], []
        n = 10
        for k in range(n + 1):
            t = k / n
            ww = w * (0.28 + 0.72 * (1 - t) ** 0.75) * (1 + 0.12 * math.sin(t * 7 + seed))
            px, py = x0 + dx * ln * t + 4 * math.sin(t * 2.5 + seed), y0 + dy * ln * t
            C_.append((px, py))
            L_.append((px - nx * ww, py - ny * ww))
            R_.append((px + nx * ww * 0.75, py + ny * ww * 0.75))
        # stepped front: the right half ends lower than the left (an ice cliff step)
        stepk = n - 2
        front = [R_[n], ((C_[n][0] + R_[n][0]) / 2, (C_[n][1] + R_[n][1]) / 2 + 2),
                 (C_[n][0], C_[n][1]), ((C_[stepk][0] + C_[n][0]) / 2, (C_[stepk][1] + C_[n][1]) / 2),
                 L_[stepk]]
        outline = L_[:stepk + 1] + front[::-1][1:] + R_[::-1]
        shadow = [(x_ + 1.5, y_ + 3.5) for x_, y_ in front]
        s.p(path(front + shadow[::-1]), mt["deep"])
        s.p(path(outline), col)
        flank = galib.mix(c["ice_shade"], c["shade"], 0.25) if col == c["ice"] else galib.mix(c["ice_shade"], c["shade"], 0.55)
        fl = [(C_[k][0] * 0.4 + R_[k][0] * 0.6, C_[k][1] * 0.4 + R_[k][1] * 0.6) for k in range(1, n + 1)]
        s.p(path(fl + R_[n:0:-1]), flank)
        for tt in (0.38, 0.66):
            k = int(tt * n)
            a, b = L_[k], R_[k]
            m = ((a[0] + b[0]) / 2 + dx * 5, (a[1] + b[1]) / 2 + dy * 5)
            a2 = (a[0] * 0.8 + b[0] * 0.2, a[1] * 0.8 + b[1] * 0.2)
            b2 = (a[0] * 0.2 + b[0] * 0.8, a[1] * 0.2 + b[1] * 0.8)
            s.p(f"M{a2[0]:.1f},{a2[1]:.1f} Q{m[0]:.1f},{m[1]:.1f} {b2[0]:.1f},{b2[1]:.1f} Q{m[0]:.1f},{m[1] - 2.4:.1f} {a2[0]:.1f},{a2[1]:.1f} Z",
                flank)
    for (dx, ln, w, ang, sd) in [(-200, 80, 18, 1.2, 5), (-130, 115, 27, 1.14, 1), (-55, 130, 30, 1.1, 2),
                                 (20, 105, 24, 1.18, 3), (90, 78, 19, 1.22, 4), (150, 52, 14, 1.28, 6)]:
        glacier(sx + dx, ln, w, ang, c["ice"] if (lit_side or dx > -30) else c["ice_shade"], sd)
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
    # g-details-a c3: the montane forest belt as a living stand rooted under the cloud belt: a dark bench mass whose
    # ragged top hides the cloud bases, then rows of crowns lit on the sun side (small and dull under the clouds,
    # larger and lit lower down), darker crownless gullies, a few emergents; below it the Chagga farm belt
    ftop = lambda x: belt_y + 31 + 3.5 * math.sin(x / 17.0) + 2.5 * math.sin(x / 6.3) - max(0.0, 9 * math.sin(x / 71.0 + 0.6) + 5 * math.sin(x / 29.0))
    s.p(path([(x, ftop(x)) for x in range(-10, 1611, 10)] + [(1610, 760), (-10, 760)]), A["forest"][4])
    gul = [(150, 175), (430, 446), (600, 640), (915, 930), (1170, 1210), (1430, 1442)]
    ka.montane_stand(s, -10, 1610, lambda x: ftop(x) + 2, lambda x: belt_y + 100, A["forest"], 404, LX,
                     r_far=4.0, r_near=8.5, rows=7, gullies=gul, gully_lean=-0.5 if LX < 0 else 0.5)
    # the farm belt (1,000-1,800 m): banana and coffee groves round scattered homesteads, field clearings, a
    # few tin roofs catching the sun; fine, low-contrast texture at this distance
    fb0, fb1 = belt_y + 100, 736
    s.p(path([(x, fb0 + 4 + 3 * math.sin(x / 23.0)) for x in range(-10, 1611, 10)] + [(1610, 770), (-10, 770)]), A["forest"][3])
    fr_ = random.Random(55)
    x_ = -10
    while x_ < 1610:
        w_ = fr_.uniform(40, 110)
        if fr_.random() < 0.55:
            yb = fr_.uniform(fb0 + 8, fb1 - 14)
            hq = fr_.uniform(7, 13)
            ka.field_patch(s, [(x_ + 6, yb), (x_ + w_ - 4, yb - 1), (x_ + w_ + 6, yb + hq), (x_ - 2, yb + hq + 1)], 0,
                           [A["farm"][fr_.randint(0, 3)]], fr_.randint(0, 999))
        x_ += w_ + fr_.uniform(10, 60)
    gx_ = -10
    while gx_ < 1610:
        yy = fr_.uniform(fb0 + 6, fb1 - 4)
        ka.forest_crown(s, gx_, yy, fr_.uniform(3.6, 6.0), [A["banana"][1], A["banana"][2], A["banana"][3], A["forest"][3], A["forest"][4]], fr_, LX)
        gx_ += fr_.uniform(7, 16)
    # c4 polish (the farm belt read as an empty dark band at 2x): banana and coffee groves as clumps of many small
    # crowns in two greens round the homesteads, lit on the sun side, gaps of open field between (own rng)
    gr2 = random.Random(5150)
    gpal = [[A["banana"][0], A["banana"][1], A["banana"][2], A["forest"][3], A["forest"][4]],
            [A["coffee"][0], A["coffee"][1], A["coffee"][2], A["forest"][3], A["forest"][4]]]
    for _ in range(64 if mode != "night" else 0):   # (night: the dark belt keeps its value steps)
        cx_, cy_ = gr2.uniform(-10, 1610), gr2.uniform(fb0 + 10, fb1 - 4)
        k_ = (cy_ - fb0) / max(1.0, fb1 - fb0)
        pal_ = gpal[gr2.random() < 0.45]
        for _j in range(gr2.randint(8, 18)):
            ka.forest_crown(s, cx_ + gr2.gauss(0, 16 + 14 * k_), cy_ + gr2.uniform(-4, 4),
                            gr2.uniform(3.6, 5.8) * (0.8 + 0.5 * k_), pal_, gr2, LX)
    for k in range(16):
        hx_ = fr_.uniform(20, 1580)
        hy_ = fr_.uniform(fb0 + 16, fb1 - 2)
        ka.tin_house(s, hx_, hy_, fr_.uniform(9, 14), A, fr_.randint(0, 9999), LX, night=(mode == "night"), door=False)

    # ---- dry-season plains with the red laterite road, and Moshi under its shade trees
    s.p(path([(-10, 735), (1610, 728), (1610, H + 10), (-10, H + 10)]), c["plain"])
    s.p(smooth_path([(-10, 820), (500, 805), (1000, 790), (1610, 780)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["plain2"])
    # g-details-a c4 (lead: the near savanna was still a large empty tan plain): grass drifts in three tones in
    # perspective rows, red-earth scrapes and worn footpaths; the calm foot (bottom 12%, middle 70%) stays open
    def _calm(x, y):
        return y > 0.88 * H - 6 and 0.15 * W - 10 < x < 0.85 * W + 10
    ka.savanna_ground(s, c, A["grass"], A["earth"], A["stone"], LX, _calm, seed=28, horizon=735, foot=H,
                      night=c is PAL["night"])
    _pth = galib.mix(A["earth"][3], c["plain"], 0.45) if c is not PAL["night"] else galib.mix(c["plain"], "#5a5890", 0.35)
    for pts_, w0_, w1_ in [([(360, 770), (330, 800), (352, 832), (300, 866), (226, 900), (120, 950), (40, 1030)], 1.5, 9),
                           ([(1010, 760), (1070, 790), (1050, 812), (1120, 846), (1250, 878), (1340, 900), (1470, 960), (1560, 1030)], 1.4, 10)]:
        ka.ribbon(s, pts_, w0_, w1_, _pth)
    hr = random.Random(8)
    # far town band: one continuous scalloped band of shade-tree crowns, roofs in front
    # c17 (audit: the village was still one even row of white boxes along a line): the forest foot keeps only a
    # thin broken hedge of far crowns; the town is a few clusters at different depths on the plain, each one a
    # knot of shade trees with houses among them, every house and crown sized for its distance (px per metre grows
    # with depth below the plain's horizon at y 730), drawn back to front
    crowns = ([(x, 727 - max(0.0, 5 * math.sin(x / 7.3) + 4 * math.sin(x / 23.0) + 5 * math.sin(x / 97.0))) for x in range(-16, 1617, 8)]
              + [(x, 745 + 3 * math.sin(x / 13.0) + 2 * math.sin(x / 41.0)) for x in range(1616, -17, -16)])
    s.p(path(crowns), A["forest"][3])   # c3: in the farm belt's own ink (tree2 read as a dark ruled stripe at dawn)
    # c4 polish: the hedge read as an empty dark strip at 2x; it now carries broken runs of lit grove crowns
    gr3 = random.Random(5151)
    hx3 = -10.0
    while hx3 < 1610 and mode != "night":
        run = gr3.uniform(30, 120)
        if gr3.random() < 0.7:
            pal_ = gpal[gr3.random() < 0.4]
            xq = hx3
            while xq < hx3 + run:
                ka.forest_crown(s, xq, gr3.uniform(728, 740), gr3.uniform(3.8, 5.6), pal_, gr3, LX)
                xq += gr3.uniform(4, 9)
        hx3 += run + gr3.uniform(20, 90)

    def crown(x, y, r, col):
        for dx, dy, k in [(-r * 0.7, 0.15, 0.75), (r * 0.7, 0.2, 0.7), (0, -0.55, 1.0)]:
            s.circle(x + dx, y + dy * r, r * k, col)

    # (centre x, ground y, houses, trees); far clusters small and tight, nearer ones larger and looser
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
                ka.forest_crown(s, x, y - r * 0.9, r, [A["coffee"][0], A["coffee"][1], A["coffee"][2], A["coffee"][3], A["coffee"][3]], hr, LX)
                s.p(path([(x - r * 0.08, y), (x - r * 0.06, y - r * 0.6), (x + r * 0.06, y - r * 0.6), (x + r * 0.08, y)]), A["trunk"][2])
            else:
                _, x, y, w = it
                ka.tin_house(s, x, y, w * 0.95, A, hr.randint(0, 9999), LX, night=(mode == "night"),
                             wall="plaster" if hr.random() < 0.5 else "mud")
    # a few lone shade trees between the clusters, sized for their depth
    for (x, y) in [(120, 758), (1250, 760), (1560, 770)]:
        k = (y - 730) * 0.07
        ka.forest_crown(s, x, y - k * 4.0, k * 4.2, [A["coffee"][0], A["coffee"][1], A["coffee"][2], A["coffee"][3], A["coffee"][3]], hr, LX)
    # g-details-a c3: fields in perspective on the plain (maize and bean plots whose crop rows converge with
    # distance), replacing the flat ruled strips
    for (q, rows, ink, rink, sd) in [
            ([(-10, 862), (250, 850), (300, 884), (-10, 900)], 22, A["grass"][1], galib.mix(A["grass"][1], A["farm"][3], 0.55), 1),
            ([(690, 872), (1010, 858), (1090, 888), (740, 906)], 26, A["grass"][1], galib.mix(A["grass"][1], A["grass"][2], 0.6), 2),
            ([(1010, 812), (1240, 806), (1280, 826), (1030, 834)], 20, A["farm"][2], galib.mix(A["farm"][2], A["farm"][3], 0.5), 3),
            ([(250, 790), (470, 786), (480, 802), (240, 806)], 18, A["farm"][2], galib.mix(A["farm"][2], A["grass"][2], 0.55), 4)]:
        ka.field_patch(s, q, rows, [ink], sd, row_ink=rink, furrow=0.22)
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
    ka.earth_road(s, track, 11, 3.0, A["earth"], 12)
    # coffee rows along the field strips hide most of the track (Chagga coffee: dark rounded bushes with lit
    # flecks on the sun side, a few red cherries; g-details-a c3, were green hedge lumps)
    hz = random.Random(77)

    def ty_at(x):
        for (xa, ya), (xb, yb) in zip(track, track[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / (xb - xa)
        return track[-1][1] if x > track[-1][0] else track[0][1]
    for (h0, h1, hy, hh) in [(232, 366, 1, 19), (396, 562, 1, 17), (588, 776, 1, 18), (790, 846, 1, 13),
                             (934, 1008, 1, 8)]:
        ka.coffee_row(s, (h0, ty_at(h0) + 5), (h1, ty_at(h1) + 5), hh * 1.15, hh * 1.1, A["coffee"], hz.randint(0, 999), LX,
                      shadow=A["grass"][3], berries="#b8302a" if mode == "noon" else None, gap=1.0, vary=True)
    # a mid-distance umbrella thorn on the plain (one metre scale: ~60% of the near tree)
    mx, my = 1190, 870
    ka.umbrella_thorn(s, mx, my, 118, A["acacia"], A["trunk"], 31, LX, wide=1.85, layers=3, shadow=A["grass"][3],
                      crown_off=0.06, crown_step=0.1, leaf=0.8, th_k=0.08, fork=0.42, bend=0.22)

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
    for i_, (dx, dy) in enumerate(sorted(huts, key=lambda q: q[1])):
        hx, hy = bx + dx, byy + dy
        ka.round_hut(s, hx, hy, kb * 2.3, A, 300 + i_, LX, night=(mk == "night"), lit_door=(mk == "night" and i_ % 3 == 1))
    # the thorn fence: a low ragged ring in front
    fz = random.Random(5)
    # (a thorn hedge of small irregular bushes in a mid brown, not a ruled black line)
    fcol = dict(noon="#8a6a3a", night="#14163a", dawn="#7a5248")[mk]
    x_ = bx - 122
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
        shuka = dict(noon="#c8302a", dawn="#b8403a")[mk]
        skin = "#3a2620"
        hx_, hy_ = bx + 150, byy + 18
        s.rect(hx_ - 3.5, hy_ - 19, 7, 15, shuka)
        s.p(path([(hx_ - 3.5, hy_ - 19), (hx_ + 3.5, hy_ - 19), (hx_ + 5, hy_ - 4), (hx_ - 5, hy_ - 4)]), shuka)
        s.rect(hx_ - 3, hy_ - 4, 2, 4, skin)
        s.rect(hx_ + 1, hy_ - 4, 2, 4, skin)
        s.circle(hx_, hy_ - 22, 3, skin)
        s.add(f'<path d="M{hx_ + 6},{hy_} L{hx_ + 8},{hy_ - 28}" stroke="{skin}" stroke-width="1.4"/>')
        cows = dict(noon=("#e8dcc4", "#6a4a32", "#3a2a22"), dawn=("#d8b8a0", "#6a4238", "#3a2228"))[mk]
        for i, (dx, dy, col) in enumerate([(178, 14, 0), (204, 19, 1), (232, 12, 2), (196, 26, 0)]):
            cx2, cy2 = bx + dx, byy + dy
            cc_ = cows[col]
            s.p(path([(cx2 - 11, cy2 - 13), (cx2 + 9, cy2 - 14), (cx2 + 11, cy2 - 7), (cx2 - 11, cy2 - 6)]), cc_)
            s.p(path([(cx2 + 9, cy2 - 15), (cx2 + 15, cy2 - 13), (cx2 + 15, cy2 - 9), (cx2 + 10, cy2 - 9)]), cc_)
            s.add(f'<path d="M{cx2 + 10},{cy2 - 15} q2,-4 5,-4" stroke="#e8e0cc" stroke-width="1" fill="none"/>')
            for lx in (-9, -6, 6, 9):
                s.rect(cx2 + lx - 0.8, cy2 - 7, 1.6, 7, cc_ if col else cows[1])

    def giraffe(gx, gy, sc, flip, browse):
        # g-details-a c3 (was a flat cut-out): Cardinaux's dapple recipe (src-5): a cream body carrying many brown
        # polygon patches separated by light lines, shaded far legs and belly, lit near legs, a contact shadow
        f = -1 if flip else 1
        s.p(smooth_path([(gx - 26 * sc, gy + 1), (gx, gy - 2), (gx + 30 * sc, gy + 1), (gx + 6 * sc, gy + 4)]), A["grass"][3])
        s.add(f'<g transform="translate({gx},{gy}) scale({sc * f},{sc})">')
        body, spot, lit = gcol
        cream = dict(noon="#ecd2a0", night="#4a4a7e", dawn="#dcae8a")[mk]
        shade_ = dict(noon="#a8743a", night="#2e2e5c", dawn="#9a6448")[mk]
        def leg(lx, ink, lean):
            # c3: jointed legs (straight posts read as stilts): a thick upper leg tapering to a knee knob at mid
            # height, a thin cannon bone, a small fetlock, slightly angled (lean) for a walking stance
            k_ = lean * 0.5
            pts_l = [(lx - 1.0 + lean, 0), (lx - 0.6 + k_, -15), (lx - 1.2 + k_, -17.5), (lx - 1.0, -34),
                     (lx + 5.2, -34), (lx + 3.6 + k_, -19), (lx + 3.9 + k_, -16.5), (lx + 2.6 + lean, -2), (lx + 3.0 + lean, 0)]
            s.p(smooth_path(pts_l), ink)
            return lx + lean
        for lx, ln_ in ((-9, 2.0), (18, -1.5)):   # far legs in shade
            leg(lx, shade_, ln_)
        for lx, ln_ in ((-14, -1.5), (13, 2.0)):
            hx = leg(lx, cream, ln_)
            s.p(path([(hx - 1.0, 0), (hx - 0.8, -2.5), (hx + 2.8, -2.5), (hx + 3.0, 0)]), spot)   # hooves
            sp0 = random.Random(lx + int(gx))
            for _ in range(3):   # a few patches on the upper leg (the dapple runs down to the knee)
                py0 = -33 + sp0.uniform(0, 12)
                px0 = lx + sp0.uniform(0.4, 2.6)
                s.p(path([(px0 - 1.1, py0), (px0, py0 - 1.4), (px0 + 1.1, py0), (px0, py0 + 1.3)]), spot)
        neck_top = (34, -96) if not browse else (40, -92)
        bd = "M-18,-36 C-18,-46 -8,-50 6,-52 C16,-53 22,-50 24,-44 L22,-34 C10,-32 -6,-31 -16,-33 Z"
        nd = (f"M14,-50 C20,-64 26,-80 {neck_top[0] - 4},{neck_top[1]} L{neck_top[0] + 5},{neck_top[1] + 2} "
              f"C34,-78 28,-60 24,-44 Z")
        s.p(bd, cream)
        s.p(nd, cream)
        cid = s.clip(bd + " " + nd)
        s.add(f'<g clip-path="url(#{cid})">')
        sp = random.Random(int(gx))
        cells = []
        for yy in range(-100, -28, 6):
            for xx in range(-22, 48, 6):
                cells.append((xx + sp.uniform(-1.4, 1.4) + (3 if (yy // 6) % 2 else 0), yy + sp.uniform(-1.2, 1.2)))
        for (px_, py_) in cells:
            r_ = 2.6
            pts = [(px_ + r_ * math.cos(a_ + 0.4) * sp.uniform(0.8, 1.1), py_ + r_ * math.sin(a_ + 0.4) * sp.uniform(0.8, 1.1))
                   for a_ in [k_ * math.pi / 3 for k_ in range(6)]]
            s.p(path(pts), spot)
        s.p("M-18,-36 C-14,-33 6,-31 22,-34 L22,-38 C8,-36 -8,-37 -18,-40 Z", shade_)   # belly shade
        s.add("</g>")
        hx_, hy_ = neck_top
        s.p(f"M{hx_ - 4},{hy_ - 2} L{hx_ + 12},{hy_ + 2} L{hx_ + 13},{hy_ + 6} L{hx_ + 2},{hy_ + 6} Z", cream)
        s.p(f"M{hx_ + 2},{hy_ + 3.5} L{hx_ + 13},{hy_ + 4} L{hx_ + 13},{hy_ + 6} L{hx_ + 2},{hy_ + 6} Z", shade_)
        s.rect(hx_ - 1, hy_ - 8, 1.6, 6, spot)
        s.rect(hx_ + 3, hy_ - 8, 1.6, 6, spot)
        s.circle(hx_ + 5, hy_ + 0.5, 1.0, spot)
        s.p(f"M{neck_top[0] - 5},{neck_top[1] + 4} C24,-76 18,-62 13,-50 L11,-52 C17,-64 22,-78 {neck_top[0] - 7},{neck_top[1] + 4} Z", spot)  # mane
        s.add("</g>")
    giraffe(1300, 880, 1.2, True, True)  # browsing the mid acacia
    giraffe(1095, 892, 1.05, False, False)
    # ---- umbrella thorn acacia framing the left: flat layered crown of many leaf clusters on a forked trunk, in
    # the dark framing inks but with lit tops and a lit trunk streak (g-details-a c3; was a flat black silhouette)
    fr_ink = [galib.mix(v, "#141c14" if mk != "night" else "#05061a", 0.42) for v in A["acacia"]]
    ft_ink = [galib.mix(v, "#1c1414" if mk != "night" else "#05061a", 0.35) for v in A["trunk"]]
    ka.umbrella_thorn(s, 196, H + 10, 470, fr_ink, ft_ink, 7, LX, wide=1.25, layers=3,
                      crown_off=0.0, crown_step=0.055, leaf=0.42, th_k=0.04, trunk_k=0.034, fork=0.5, bend=0.35)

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
    # the house behind the plants: a Chagga farm house in 3/4 view (mud-brick walls, rust tin roof), smoke
    ka.tin_house(s, gx0 - 34, gy0 - 2, 78, A, 41, LX, night=(mk == "night"), wall="mud")
    if mk != "night":
        with galib.mark(s, "chagga-smoke", "smoke"):
            ka.plume(s, gx0 + 10, gy0 - 56, 60, A["smoke"][0], A["smoke"][1], 3, drift=1)
    for (x_, y_, h_, sd_) in [(gx0 - 78, gy0 + 2, 128, 3), (gx0 + 62, gy0 + 4, 150, 4), (gx0 + 104, gy0 - 2, 104, 6),
                              (gx0 - 40, gy0 + 9, 118, 7)]:
        ka.banana(s, x_, y_, h_ * 1.05, A["banana"], A["dead"], sd_, LX, shadow=A["grass"][3])
    # coffee in front of the garden and a woman carrying bananas home on her head (bigger than true)
    for (a_, b_, h0_, h1_, sd_) in [((1352, 922), (1452, 916), 13, 15, 8), ((1346, 944), (1462, 938), 16, 18, 9),
                                    ((1340, 970), (1474, 962), 19, 22, 10)]:   # a small coffee plot, rows receding
        ka.coffee_row(s, a_, b_, h0_, h1_, A["coffee"], sd_, LX, shadow=A["grass"][3],
                      berries="#b8302a" if mk == "noon" else None, gap=1.2)
    if mk != "night":
        with galib.mark(s, "road-walkers", "people"):
            ka.person(s, 600, 893, 34, A, 5, LX, kind="kanga", facing=1, load=(A["banana"][1], A["banana"][2]))
            ka.person(s, 626, 890, 31, A, 9, LX, kind="hoe", facing=1)
    # eve c3: a small banana grove (Chagga shamba) on the plain that hides the track's middle stretch
    for (x_, y_, h_, sd_) in [(842, 842, 46, 11), (872, 838, 54, 12), (905, 828, 50, 13), (930, 830, 42, 14),
                              (858, 850, 58, 15), (892, 846, 52, 16)]:
        ka.banana(s, x_, y_, h_, A["banana"], A["dead"], sd_, LX)
    # g-details-a c3: the near corners carry the most articulated ground: dry grass tufts, laterite stones and a
    # termite mound (the calm foot under the plan line stays open)
    gt = random.Random(61)
    for _ in range(26):
        x_ = gt.uniform(0, 300) if gt.random() < 0.5 else gt.uniform(1330, 1600)
        y_ = gt.uniform(930, 1020)
        ka.grass_tuft(s, x_, y_, 9 + (y_ - 920) * 0.22, A["grass"], gt.randint(0, 9999), LX)
    for (x_, y_, w_) in [(270, 996, 26), (300, 1004, 14), (1372, 1000, 30), (1408, 1010, 16), (60, 955, 12)]:
        ka.stone(s, x_, y_, w_, A["stone"], int(x_), LX, shadow=A["grass"][3])
    ka.termite_mound(s, 1060, 905, 30, [A["earth"][1], A["earth"][2], A["earth"][3], A["earth"][0]], 3, LX, shadow=A["grass"][3])
    # c3 polish: two seated lava boulders in the near corners (kit_posters 3-tone blocks in warm stone) with tall dry
    # tufts at their feet, so the nearest ground carries the most articulated detail
    import kit_posters as _kp2
    # c3 polish: the open plain read empty at 2x: dry grass tufts in loose clumps, size growing with nearness,
    # thinning toward the horizon, plus a few low stones (clumped, not an even sprinkle, so they never read as a stamp)
    _pg = random.Random(4711)
    for _c in range(14):
        cx_, cy_ = _pg.uniform(300, 1420), _pg.uniform(752, 1000)
        for _k in range(_pg.randint(2, 5)):
            tx_, ty_ = cx_ + _pg.uniform(-40, 40), cy_ + _pg.uniform(-8, 8)
            ka.grass_tuft(s, tx_, ty_, 6 + (ty_ - 740) * 0.11 * _pg.uniform(0.7, 1.3), A["grass"], _pg.randint(0, 9999), LX)
        if _pg.random() < 0.35:
            ka.stone(s, cx_ + _pg.uniform(-30, 30), cy_ + 4, 4 + (cy_ - 740) * 0.04, A["stone"], _pg.randint(0, 9999), LX, shadow=A["grass"][3])
    Kb = dict(rock=A["stone"], lichen=[galib.mix(A["stone"][0], "#c8c890", 0.4), A["stone"][1]], turf=A["grass"])
    for (bx_, by_, bw_, bh_, sd_) in [(70, 1008, 78, 40, 11), (1548, 1012, 92, 46, 12)]:
        _kp2.rock(s, bx_, by_, bw_, bh_, Kb, sd_, LX, tufts=False, cracks=2, shadow_ink=A["grass"][3])
        for k in range(5):
            ka.grass_tuft(s, bx_ + gt.uniform(-0.7, 0.7) * bw_, by_ + gt.uniform(1, 6), gt.uniform(26, 42), A["grass"], gt.randint(0, 9999), LX)
    # g-details-a c4: a wildebeest herd grazing far out on the plain (loose, not a row: a few strays and calves),
    # more termite mounds of different sizes and stones seated with shadows across the middle ground
    hg = random.Random(905)
    hk = galib.mix(A["stone"][3], "#2a2018", 0.4) if mk != "night" else "#151438"
    hl = galib.mix(A["stone"][2], A["grass"][1], 0.3) if mk != "night" else "#2a2a5a"
    for _ in range(17):
        hx_ = 420 + hg.gauss(0, 45) + (hg.uniform(-70, 60) if hg.random() < 0.2 else 0)
        hy_ = 774 + hg.uniform(-6, 10)
        ka.wildebeest(s, hx_, hy_, (hy_ - 735) * 0.2 * hg.uniform(0.75, 1.05), hk, hl, hg.randint(0, 9999),
                      facing=hg.choice([-1, 1]), graze=hg.random() < 0.6)
    for (mx_, my_, mh_) in [(205, 812, 14), (760, 840, 19), (1475, 852, 22), (560, 878, 26), (1600 - 70, 908, 34)]:
        ka.termite_mound(s, mx_, my_, mh_, [A["earth"][1], A["earth"][2], A["earth"][3], A["earth"][0]], int(mx_), LX,
                         shadow=A["grass"][3])
    for (sx_, sy_, sw_) in [(470, 860, 9), (486, 864, 5), (980, 880, 11), (1120, 812, 6), (690, 818, 5), (140, 880, 10),
                            (1540, 880, 12), (1200, 896, 8)]:
        ka.stone(s, sx_, sy_, sw_, A["stone"], int(sx_), LX, shadow=A["grass"][3])
    if mk != "night":   # c2: a pair of storks and a hornbill over the plain (marked: they glide in the app)
        galib.birds(s, {"bird": "#2a2630" if mk == "noon" else "#3a2a34"},
                    [(1450, 300), (1486, 284), (1516, 310)], s=10, name="birds")
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "kilimanjaro", "dawn")
    print("mean s", sum(t) / len(t))
