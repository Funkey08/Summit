"""Mt. Fuji from the north shore of Lake Kawaguchi, golden-age poster, with plants, rocks, buildings and ground
drawn fresh (g-details-c, kit_fresh.py, Japan section). Camera, sky, the cone's ridge and snow, the flank clouds,
the forest skirt and the lake mirror come from fuji.py unchanged; everything nearer than the forest skirt is new.
No evergreens near the lake (the user's rule): maples, ginkgo, zelkova, cherry and willow only.

Run: export GA_OUT=...; nice uv run --with numpy --with pillow --with skia-python python fuji_fresh.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib  # noqa: E402
import kit_fresh as kf  # noqa: E402
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, mirror, stars, cloud_mass)  # noqa: E402

FRAME = (1.15, 750)     # as fuji.py: visible design area x 0..1391, y ~98..989
PEAK = load_peak("fuji")
HZ = PEAK["projection"]["horizonY"]


def ymap(y):
    return 700 + (y - HZ) * 1.15


PAL = {
    "noon": dict(
        sky=[(0, "#2c5fa8"), (0.45, "#6fa3d3"), (0.8, "#cfe0e6"), (1, "#f4e8cc")],
        lit="#8a90c8", mid="#6a6fb0", shade="#4c5092", forest="#2e4466", forest2="#253a58",
        snow_lit="#fdfaf1", snow_mid="#e2e8f4", snow_shade="#b9c5e2", gully="#aebbdc",
        cloud="#fffbf2", cloud_under="#cdd2ea", shore="#2a4648", shore2="#3a5a52", wall="#cec2a4", roof="#8a3e30",
        win=None, lake=[(0, "#3c78b8"), (1, "#1e4f8c")], lake_tint="#1f4f8a", lake_a=0.48, streak="#9cc3e6",
        bank="#c9a35c", bank2="#a27c3e", bank3="#7f5a2a", grass="#dcc79a", plume="#f2ead6",
        leaf=["#c66a40", "#a84e32", "#d6904e", "#7a3826"], trunk="#3c2a22", light="left"),
    "night": dict(
        sky=[(0, "#090c2c"), (0.5, "#1c1f58"), (0.85, "#36367a"), (1, "#4b4588")],
        lit="#3f4388", mid="#2f3274", shade="#23255c", forest="#181b44", forest2="#13163a",
        snow_lit="#dfe5fa", snow_mid="#aeb8e2", snow_shade="#7c86c0", gully="#8992c8",
        cloud="#5c609e", cloud_under="#353874", shore="#0e1030", shore2="#14173a", wall="#2a2a55", roof="#0b0c26",
        win="#ffcf6a", lake=[(0, "#1a1f55"), (1, "#0b0e30")], lake_tint="#0b0e30", lake_a=0.5, streak="#f3e3ae",
        bank="#1c1a3e", bank2="#16143a", bank3="#100e2c", grass="#2c2a58", plume="#8f8cc0",
        leaf=["#2e2648", "#251e3e", "#3a2e54", "#1a1532"], trunk="#120a1c", light="left"),
    "dusk": dict(
        sky=[(0, "#2e3584"), (0.4, "#7a5d9e"), (0.72, "#e08f8f"), (1, "#f8c483")],
        lit="#9a6f9e", mid="#725e9c", shade="#4e4a88", forest="#33355f", forest2="#2a2c52",
        snow_lit="#ffd8c8", snow_mid="#f2bccb", snow_shade="#a6a6d8", gully="#c99fbe",
        cloud="#ffd9b8", cloud_under="#c58ba6", shore="#2b2a52", shore2="#3a3462", wall="#9a809a", roof="#2f2c58",
        win="#ffd27a", lake=[(0, "#7d6aa6"), (1, "#3b3d80")], lake_tint="#3a3c7e", lake_a=0.45, streak="#ffd6a8",
        bank="#a8654a", bank2="#7f4a3e", bank3="#5a3236", grass="#c48a62", plume="#f6d9b8",
        leaf=["#cc5e3c", "#aa4630", "#d8804a", "#6e2c26"], trunk="#2e1d22", light="right"),
}



# ---- the new near/middle inks (noon: autumn, warm lights, cool shadows; night: moonlit edges on near-black blues)
INK = {
    "noon": dict(
        maple=dict(lit="#ea6a3e", mid="#c8442c", shade="#8e2c26", deep="#561c22", trunk="#3a2624"),
        maple2=dict(lit="#f2a64c", mid="#d87c36", shade="#a0502a", deep="#5e2e22", trunk="#3a2624"),
        ginkgo=dict(lit="#f6d652", mid="#dcae34", shade="#a87e2a", deep="#5e4a22", trunk="#4a3426"),
        cherry=dict(lit="#de9466", mid="#b8683e", shade="#844632", deep="#4a2a26", trunk="#2e2026"),
        zelkova=dict(lit="#bcaa4e", mid="#94843a", shade="#64602e", deep="#363a26", trunk="#3e3026"),
        willow=dict(lit="#ccd070", mid="#a0a84c", shade="#6c7a3c", deep="#3e4e30", trunk="#3e3026"),
        frame=dict(lit="#d24a30", mid="#a8302a", shade="#6e1e24", deep="#3e121c", trunk="#2a1a1e"),
        far_dk="#2a4040", far_mid="#3a5648", far_lit="#56704e", far_aut="#8e5638", knoll="#30443c", knoll_gr="#1e2e2c",
        susuki=dict(blade="#a89a5a", blade_sh="#6e6a3c", stem="#c4ae7c", plume="#ece2c8", plume_sh="#c4b48e"),
        reed=dict(reed="#8e8048", reed_sh="#5e5634", reed_head="#6a4a32"),
        turf="#8c8a48", turf2="#7a7a3e", turf3="#666834", tus_top="#888846", tex_dk="#5a5c2e", tex_lit="#9c9a56",
        earth="#5a4630", earth_sh="#3a2c24",
        stone=dict(lit="#d4cebe", mid="#a6a296", shade="#6e6c70", deep="#3e3c44", moss="#7a8a42", win_lit="#ffcf6a"),
        house=dict(plaster="#f4eee2", plaster_sh="#bcb8bc", wood="#4e3828", wood_sh="#2e2420", roof_lit="#8e96a2",
                   roof="#6c727e", roof_sh="#4c525e", roof_edge="#2a2e38", shoji="#ece0c0", pane="#3a3030", win_lit="#ffcf6a"),
        verm=dict(verm="#d8432a", verm_lit="#f0683c", verm_sh="#982a22", black="#262226", roof_lit="#6e747c", roof="#4e535a",
                  roof_sh="#34383e", roof_edge="#24262c", stone="#a6a296", stone_lit="#d4cebe", deep="#2a1e1e",
                  bronze="#5c4a36", win_lit="#ffcf6a"),
        boat=dict(hull="#6e4c32", hull_lit="#a07650", hull_sh="#3e2a22", inside="#3a2a22", water_sh="#1a3e6c"),
        rower=dict(coat="#2f4a7a", dark="#3a2a22", skin="#e0b090", hat="#d8c690"),
        ground_sh="#4e5028", bird="#2a2c40", kochia=dict(lit="#ee7470", mid="#cc3e4c", shade="#8c2436"),
        path=dict(path="#b8ae84", path_sh="#9a9064", stone="#a6a296", stone_lit="#d4cebe", stone_sh="#6e6c70"),
    ),
    "night": dict(
        maple=dict(lit="#5a3a6a", mid="#3a2650", shade="#24183a", deep="#140e26", trunk="#0e0a1e"),
        maple2=dict(lit="#5e4670", mid="#3e2e56", shade="#261c3e", deep="#140e26", trunk="#0e0a1e"),
        ginkgo=dict(lit="#6a6080", mid="#46405e", shade="#2a2640", deep="#141228", trunk="#0e0a1e"),
        cherry=dict(lit="#584670", mid="#3a2e52", shade="#231c3a", deep="#120e24", trunk="#0c0a1c"),
        zelkova=dict(lit="#3e4472", mid="#262a52", shade="#181a3a", deep="#0c0e24", trunk="#0c0a1c"),
        willow=dict(lit="#465088", mid="#2c3460", shade="#1a2042", deep="#0e1228", trunk="#0c0a1c"),
        frame=dict(lit="#3a2a58", mid="#24183e", shade="#160e2c", deep="#0c081c", trunk="#08061a"),
        far_dk="#0c0e2c", far_mid="#151a40", far_lit="#232a5a", far_aut="#2a2048", knoll="#10132e", knoll_gr="#0a0b22",
        susuki=dict(blade="#2e3262", blade_sh="#181b40", stem="#4a4c84", plume="#b8bce8", plume_sh="#6a6ea8"),
        reed=dict(reed="#252a56", reed_sh="#14173a", reed_head="#1a1630"),
        turf="#1a1d46", turf2="#15183e", turf3="#101234", tus_top="#1e2250", tex_dk="#0c0e2a", tex_lit="#262a5e",
        earth="#0e0e28", earth_sh="#08081c",
        stone=dict(lit="#6a70a8", mid="#30346a", shade="#1c1f48", deep="#0a0b22", moss="#262a54", win_lit="#ffcf6a"),
        house=dict(plaster="#6a70ac", plaster_sh="#2c2e62", wood="#1e1c40", wood_sh="#121230", roof_lit="#5a609c",
                   roof="#2e3266", roof_sh="#1e2148", roof_edge="#0e0f28", shoji="#3c3e74", pane="#141432", win_lit="#ffcf6a"),
        verm=dict(verm="#5a2440", verm_lit="#7a3450", verm_sh="#3a1630", black="#0c0a1c", roof_lit="#4a5090", roof="#262a58",
                  roof_sh="#181a40", roof_edge="#0c0d24", stone="#30346a", stone_lit="#6a70a8", deep="#0a0a1e",
                  bronze="#3a3a6a", win_lit="#ffcf6a"),
        boat=dict(hull="#1c1a3c", hull_lit="#3a3a72", hull_sh="#0e0e26", inside="#0e0e26", water_sh="#0b0e30"),
        rower=dict(coat="#1e2450", dark="#0b0b20", skin="#5a4a70", hat="#4a4a7a"),
        ground_sh="#0a0b22", bird="#0a0b20", kochia=dict(lit="#4a3260", mid="#2e2046", shade="#1a1230"),
        path=dict(path="#2c3066", path_sh="#1e2150", stone="#2a2d5e", stone_lit="#5a60a0", stone_sh="#14163a"),
    ),
}

# fewer inks (check.py ink count): the framing maple, the kochia and the cherries share the maple ramps
for _m in INK.values():
    _m["frame"] = dict(_m["maple"], trunk=_m["frame"]["trunk"])
    _m["kochia"] = dict(lit=_m["maple"]["lit"], mid=_m["maple"]["mid"], shade=_m["maple"]["shade"])
    _m["cherry"] = dict(_m["maple2"], trunk=_m["cherry"]["trunk"])
    _m["zelkova"] = dict(_m["zelkova"], deep=_m["willow"]["deep"], trunk=_m["willow"]["trunk"])
    _m["zelkova"] = dict(_m["willow"])
    _m["ginkgo"] = dict(_m["ginkgo"], shade=_m["maple2"]["shade"], deep=_m["maple2"]["deep"], trunk=_m["maple"]["trunk"])
    _m["willow"] = dict(_m["willow"], trunk=_m["maple"]["trunk"])
    _m["zelkova"] = dict(_m["zelkova"], trunk=_m["maple"]["trunk"])
    _m["reed"] = dict(reed=_m["susuki"]["blade"], reed_sh=_m["susuki"]["blade_sh"], reed_head=_m["maple"]["deep"])
    _m["far_aut"] = _m["maple2"]["shade"]
    _m["knoll_gr"] = _m["far_dk"]
    _m["ground_sh"] = _m["tex_dk"]
    _m["boat"] = dict(_m["boat"], hull_sh=_m["house"]["wood_sh"], inside=_m["house"]["wood_sh"])
    _m["rower"] = dict(_m["rower"], dark=_m["house"]["wood_sh"])
    _m["verm"] = dict(_m["verm"], stone=_m["stone"]["mid"], stone_lit=_m["stone"]["lit"], deep=_m["house"]["pane"],
                      roof_lit=_m["house"]["roof"], roof=_m["house"]["roof_sh"], roof_edge=_m["house"]["roof_edge"])

def build(mode, W, H):
    c = PAL[mode]
    rng = random.Random(7)
    s = Svg(W, H)
    WATER = 708.0

    # ---- sky (smooth gradient, as on Broders' PLM skies)
    s.rect(0, 0, W, WATER + 2, s.vgrad(c["sky"], 0, WATER))
    if mode == "night":
        moon = (1141, 217)  # eve c4: app (1050, 110), right of the cone, out of the title sky
        with galib.mark(s, "stars", "stars"):
            stars(s, random.Random(11), 230, 560, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        galib.glow(s, *moon, 112, "#c9c3ef", 0.3, steps=3)  # c2: stepped crisp rings, no soft glow
        s.circle(*moon, 46, "#fbf3d6")
    if mode == "dusk" and False:  # c14: the low band of flat sun-lit sky strips read as stickers; dropped
        for (x, y, w) in [(120, 520, 320), (980, 470, 260), (1180, 560, 380), (60, 600, 240)]:
            s.p(smooth_path([(x, y), (x + w * 0.3, y - 10), (x + w, y - 3), (x + w * 0.95, y + 7), (x + 10, y + 8)]),
                "#f6b48c", 'fill-opacity="0.85"')

    mark = s.mark()
    # ---- Fuji: the true ridge from the DEM, simplified into a few straight facets.
    # The whole cone is lifted 1.13x about the waterline: the upper slopes then sit at ~33-35 deg, as in the
    # Kawaguchi photos (references/fuji/ref-1, ref-3), instead of the broad low hill the raw frame gave.
    s.add(f'<g transform="translate(0,{WATER}) scale(1,1.13) translate(0,{-WATER})">')
    ridge = list(PEAK["layers"][2]["ridge"])
    # c13 (audit: a stepped plateau and notch on the right flank): smooth the east flank with a moving mean
    # and make it fall monotonically, so it reads as Fuji's continuous concave curve; the left flank is untouched
    i0 = min(range(len(ridge)), key=lambda i: ridge[i])
    raw = ridge[:]
    run_max = raw[i0]
    for i in range(i0 + 1, len(raw)):
        lo_, hi_ = max(i0, i - 14), min(len(raw), i + 15)
        v = sum(raw[lo_:hi_]) / (hi_ - lo_)
        w = min(1.0, (i - i0) / 12.0)
        v = raw[i] * (1 - w) + v * w
        run_max = max(run_max, v)
        ridge[i] = run_max
    pts = ridge_pts(ridge, ymap, tol=3.0)
    sy = min(y for _, y in pts)
    sx = 800.0
    cone = path(pts + [(1600, WATER + 6), (0, WATER + 6)])
    cid = s.clip(cone)
    s.add(f'<g clip-path="url(#{cid})">')
    s.p(cone, c["mid"])
    left_face = path([(sx - 30, sy - 5), (sx - 38, sy + 60), (sx - 72, sy + 130), (sx - 66, sy + 190),
                      (sx - 118, sy + 280), (sx - 150, sy + 360), (sx - 200, WATER + 10), (-10, WATER + 10), (-10, sy - 5)])
    # The shade boundary follows a real arete (the Yoshida-side ridge, ref-1): it bends and steps, then fades
    # into the forest skirt instead of running as a ruler line from the summit to the base.
    arete = [(sx + 25, sy - 5), (sx + 32, sy + 40), (sx + 22, sy + 95), (sx + 48, sy + 150), (sx + 40, sy + 205),
             (sx + 78, sy + 270), (sx + 70, sy + 320), (sx + 112, sy + 400), (sx + 150, WATER + 10)]
    right_face = path(arete + [(1610, WATER + 10), (1610, sy - 5)])
    s.p(left_face, c["lit"] if c["light"] == "left" else c["shade"])
    s.p(right_face, c["shade"] if c["light"] == "left" else c["lit"])
    # forest skirt: a dark band with a gently scalloped tree-line
    fl = [(x, 628 + 7 * math.sin(x / 37.0) + 5 * math.sin(x / 13.0 + 1)) for x in range(-20, 1640, 20)]
    s.p(path(fl + [(1620, WATER + 10), (-20, WATER + 10)]), c["forest"])
    fl2 = [(x, 668 + 5 * math.sin(x / 29.0 + 2)) for x in range(-20, 1640, 20)]
    s.p(path(fl2 + [(1620, WATER + 10), (-20, WATER + 10)]), c["forest2"])
    # snow cap with ragged fingers that follow the radial gullies
    # one snow line (same altitude), broken by long fingers down the radial gullies
    # Real Fuji snow line (refs 1-3): a few long tongues down the big gullies (Yoshida-Osawa etc.), broad short
    # lobes between them, and bare-rock notches where ribs cut up into the cap; irregular spacing, no comb.
    edge = []
    r2 = random.Random(4)
    x = 1180.0
    k = 0
    while x >= 420:
        base = 440 + 16 * math.sin(x / 95.0 + 1.0) + 6 * math.sin(x / 31.0 + 2)
        centre = max(0.2, 1 - abs(x - sx) / 520)
        edge.append((x, base))
        gap = r2.uniform(38, 105)
        kind = r2.random()
        fx = x - gap * r2.uniform(0.35, 0.65)
        if kind < 0.45:      # gully tongue, leaning with the slope
            # eve c4 (shared: Fuji caps read as spiky fingers/drips): broad blunt tongues, depth <= ~half the width
            fw = r2.uniform(8, 16) * 1.9
            depth = r2.uniform(45, 110) * centre
            # c18: a tongue reaching below y 500 mirrors as a lone pale stick poking up out of the lake just above
            # the near bank (its wider upper part is hidden by the bank); keep every tip above that line
            depth = min(depth * 0.6, fw * 1.05, 500 - base)
            lean = (fx - sx) * 0.15 * depth / 100
            edge += [(fx + fw, base + 2), (fx + fw * 0.6 + lean * 0.5, base + depth * 0.6),
                     (fx + fw * 0.3 + lean, base + depth), (fx - fw * 0.35 + lean, base + depth * 0.92),
                     (fx - fw * 0.7 + lean * 0.5, base + depth * 0.45), (fx - fw, base + 3)]
        elif kind < 0.88:    # broad short lobe of snow, lopsided
            fw = r2.uniform(14, 28)
            depth = r2.uniform(12, 30) * (0.5 + centre)
            edge += [(fx + fw, base + 1), (fx + fw * 0.25, base + depth), (fx - fw * 0.45, base + depth * 0.5),
                     (fx - fw, base + 2)]
        else:                # a rock rib notching up into the cap (eve c4: flat-shouldered, not a tooth)
            fw = r2.uniform(6, 12) * 1.6
            depth = r2.uniform(10, 20) * 0.8
            edge += [(fx + fw, base), (fx + fw * 0.35, base - depth), (fx - fw * 0.3, base - depth * 0.85), (fx - fw, base + 1)]
        x -= gap
        k += 1
    snow = path([(1200, -10)] + edge + [(400, -10)])
    # a few detached snow patches lower down the main gullies (not a row of streaks)
    # c18: the two detached patches lower down read as floating slivers/stray marks at app size: dropped
    streaks = ""
    for (gx, gy, ln, w_) in []:
        lean = (gx - sx) * 0.15 * ln / 100
        streaks += path([(gx - w_, gy), (gx + w_ * 0.6, gy + 2), (gx + lean + 0.8, gy + ln), (gx + lean - 0.8, gy + ln * 0.9)]) + " "
    snow_all = snow + " " + streaks
    s.p(snow_all, c["snow_mid"])
    sl = s.clip(left_face)
    sr = s.clip(right_face)
    s.add(f'<g clip-path="url(#{sl})"><path d="{snow_all}" fill="{c["snow_lit"] if c["light"] == "left" else c["snow_shade"]}"/></g>')
    s.add(f'<g clip-path="url(#{sr})"><path d="{snow_all}" fill="{c["snow_shade"] if c["light"] == "left" else c["snow_lit"]}"/></g>')
    # gully shadows: thin radial wedges from the crater rim
    snowclip = s.clip(snow)
    s.add(f'<g clip-path="url(#{snowclip})">')
    for i_, (ang, ln) in enumerate([(-0.62, 160), (-0.45, 120), (-0.25, 190), (0.05, 150), (0.22, 175), (0.4, 120), (0.58, 150)]):
        # c18: gullies start at different depths below the rim (not one ruled fan from a single ring)
        off = [0, 22, 6, 30, 12, 26, 4][i_]
        x0 = sx + (60 + off * 0.9) * math.sin(ang)
        y0 = sy + 8 + off
        ln = ln - off * 0.5
        x1, y1 = x0 + ln * math.sin(ang) * 1.3, y0 + ln
        # eve c2 (known fault: gully hairlines): broader couloir bands, widest a third of the way down, blunt foot
        w0 = [5, 4, 7, 5, 6, 4, 5][i_]
        xm, ym = x0 + (x1 - x0) * 0.35, y0 + (y1 - y0) * 0.35
        s.p(path([(x0 - w0 * 0.3, y0), (xm - w0 * 0.6, ym), (x1 - 1.5, y1), (x1 + 1.5, y1), (xm + w0 * 0.6, ym),
                  (x0 + w0 * 0.3, y0)]), c["gully"], 'fill-opacity="0.6"')
    s.add("</g>")
    s.add("</g>")
    s.add("</g>")

    # ---- flank clouds at 2,000-2,800 m: drifting stratocumulus, lobed on top, an uneven rounded underside
    # (Broders' clouds: one lit mass over one shadow mass whose lower edge bulges and tapers).
    def cloud(cx, cy, w, hgt, seed, tilt=0.0):
        g = random.Random(seed)
        nb = 6
        top = []
        for i in range(nb + 1):
            t = i / nb
            env = math.sin(math.pi * (0.08 + 0.84 * t)) ** 0.7
            hh = hgt * env * g.uniform(0.75, 1.15) * (1 - 0.35 * t)
            top.append((cx - w / 2 + t * w, cy - hh - tilt * (t - 0.5) * w))
        bot = []
        for i in range(nb, -1, -1):
            t = i / nb
            env = math.sin(math.pi * (0.05 + 0.9 * t)) ** 1.2
            bot.append((cx - w / 2 + t * w + g.uniform(-6, 6), cy + hgt * 0.32 * env * g.uniform(0.5, 1.2)))
        ends = [(cx + w / 2 + w * 0.06, cy + 2)]
        d = smooth_path(top + ends + bot + [(cx - w / 2 - w * 0.05, cy + 1)])
        s.p(d, c["cloud_under"])
        # lit upper mass: same top, its lower edge a wave sitting a third of the way down
        mid = []
        for i in range(nb * 2, -1, -1):
            t = i / (nb * 2)
            mid.append((cx - w / 2 + t * w, cy - hgt * 0.05 + 7 * math.sin(t * 9 + seed) * math.sin(math.pi * t)))
        s.p(smooth_path(top + mid), c["cloud"])
    lt = -1 if c["light"] == "left" else 1
    # Fuji's flank belt (~2,000 m, ref-2/ref-3): long, thin, flat stratus strips lying across the lower slopes
    # just above the forest, broken into pieces of different length; no puffs pasted on the cone.
    def strip(x0, x1, y, h, seed):
        # c12: the strips were thin flat lines; now a low bank with a few soft swells on top (one taller than the
        # rest, ends tapering into the slope) and a nearly level, slightly bulging underside
        g = random.Random(seed)
        n = 16
        ph = g.uniform(0, 6.28)
        k = g.uniform(2.2, 3.4)
        top = []
        for i in range(n + 1):
            t = i / n
            env = math.sin(math.pi * t) ** 0.7
            sw = 0.6 + 0.4 * abs(math.sin(math.pi * k * t + ph))
            top.append((x0 + (x1 - x0) * t, y - h * env * sw))
        bot = [(x0 + (x1 - x0) * i / 8, y + h * 0.22 * math.sin(math.pi * i / 8) ** 1.4) for i in range(8, -1, -1)]
        s.p(smooth_path(top + bot), c["cloud_under"])
        mid = [(x0 + (x1 - x0) * i / (2 * n), y - h * 0.3 + h * 0.08 * math.sin(i * 1.3 + seed)) for i in range(2 * n, -1, -1)]
        s.p(smooth_path(top + mid), c["cloud"])
    # c14: the strips read as thin flat lines floating over the slope (and their mirrors in the lake): now low
    # banks of lobed cloud whose bases sit behind the forest skirt (redrawn over them), so each is grounded
    # c18: the banks' tops were smooth domes (they read as snow mounds/loaves at full size): each bank is now a
    # low plateau with many small uneven billows (cusps mostly kept, as on Kilimanjaro's belt), a lit cap over
    # the cloud_under body, and its foot behind the forest skirt (redrawn below)
    def bank_cloud(cx, cy, w, h, sd):
        g = random.Random(sd + 300)
        x0, x1 = cx - w / 2, cx + w / 2
        bl = []
        x = x0 + g.uniform(0, 8)
        while x < x1:
            r = h * g.uniform(0.12, 0.3) * (1.5 if g.random() < 0.2 else 1.0)
            bl.append((x, r, g.uniform(-0.05, 0.1) * h))
            x += r * g.uniform(1.1, 1.8)
        m = 110
        xs = [x0 + (x1 - x0) * k / m for k in range(m + 1)]
        tilt = g.uniform(-0.1, 0.1)

        def top_at(x):
            t = (x - x0) / (x1 - x0)
            plat = math.sin(math.pi * t) ** 0.6
            base_top = cy - h * 0.6 * plat - tilt * h * (t - 0.5)
            best = base_top
            for lx, r, off in bl:
                u = (x - lx) / (r * 1.2)
                if abs(u) < 1:
                    best = min(best, base_top + off - r * math.sqrt(1 - u * u) * plat)
            return best
        ys = [top_at(x) for x in xs]
        ys = [ys[0]] + [(ys[k - 1] + 4 * ys[k] + ys[k + 1]) / 6 for k in range(1, m)] + [ys[-1]]
        top = [(xs[k], min(ys[k], cy - 1)) for k in range(m + 1)]
        d = path(top + [(x1 + 4, cy + 40), (x0 - 4, cy + 40)])
        s.p(d, c["cloud_under"])
        cid = s.clip(d)
        dx, dy = lt * h * 0.05, -h * 0.04
        ph = g.uniform(0, 6)
        ysm = [sum(ys[max(0, k - 8):k + 9]) / len(ys[max(0, k - 8):k + 9]) for k in range(m + 1)]
        lower = [(xs[k] + dx, ysm[k] + h * (0.42 + 0.08 * math.sin(k / m * 11 + ph) + 0.05 * math.sin(k / m * 29 + ph)))
                 for k in range(m, -1, -4)]
        s.add(f'<g clip-path="url(#{cid})">')
        s.p(path([(x + dx, y + dy) for x, y in top] + lower), c["cloud"])
        s.add("</g>")
    BILLOW = True
    for (cx, w, h, sd) in [(440, 400, 60, 3), (735, 200, 40, 5), (1075, 330, 54, 8), (1320, 170, 38, 12)]:
        if BILLOW:
            with galib.mark(s, f"cloud-bank-{sd}", "clouds"):
                bank_cloud(cx, 646, w, h * 1.75, sd)
            continue
        d_ = cloud_mass(s, cx, 646, w, h, sd, c["cloud"], c["cloud"], light=lt, aspect=1.15,
                        lobes_n=max(4, int(w / 30)))
        # the shaded lower body of the bank, above the trees: a billowed line (lit swells over shade)
        cc_ = s.clip(d_)
        g_ = random.Random(sd + 100)
        ph_ = g_.uniform(0, 6.28)
        wv = []
        for k in range(25):
            t = k / 24
            x = cx - w / 2 - 20 + (w + 40) * t
            wv.append((x, 646 - h * 0.8 + h * 0.14 * abs(math.sin(t * math.pi * (w / 70.0) + ph_)) + t * lt * -h * 0.1))
        s.add(f'<g clip-path="url(#{cc_})">')
        s.p(smooth_path(wv + [(cx + w / 2 + 30, 700), (cx - w / 2 - 30, 700)]), c["cloud_under"])
        s.add("</g>")
    s.add(f'<g transform="translate(0,{WATER}) scale(1,1.13) translate(0,{-WATER})">')
    s.p(path(fl + [(1620, WATER + 10), (-20, WATER + 10)]), c["forest"])
    s.p(path(fl2 + [(1620, WATER + 10), (-20, WATER + 10)]), c["forest2"])
    s.add("</g>")

    # ================================================================ NEW (g-details-c): everything nearer
    I = INK[mode]
    night = mode == "night"
    # ---- far texture on the forest skirt (fine, low-contrast crowns along both bands; Fuji's far forest)
    skirt_lit = "#3a5476" if not night else "#1d2150"
    skirt_dk = "#223652" if not night else "#0f1234"
    tq = random.Random(19)
    for band, ybase, amp in ((fl, 0, 1), (fl2, 0, 1)):
        for xx, yy in band:
            for k in range(4):
                x_ = xx + tq.uniform(-10, 10)
                y_ = WATER + (yy + (tq.uniform(1, 8) if k < 3 else tq.uniform(14, 24)) - WATER) * 1.13
                if y_ > WATER - 8:
                    continue
                r = tq.uniform(3.0, 4.6)
                s.p(kf._clump(x_, y_, r, r * 0.8, tq, n=7), skirt_lit if (k < 3 and tq.random() < 0.6) else skirt_dk)
    # ---- the far shore (Kodachi / Funatsu): a low wooded strip of broadleaf crowns, mirrored with the cone
    fs = lambda x: WATER - 9 - 3 * math.sin(x / 53.0) - 2 * math.sin(x / 17.0 + 1)
    s.p(path([(x, fs(x)) for x in range(330, 1621, 10)] + [(1620, WATER + 1), (330, WATER + 1)]), I["far_dk"])
    fr = random.Random(21)
    x = 336.0
    while x < 1610:
        r = fr.uniform(4.0, 7.5)
        q = fr.random()
        col = I["far_lit"] if q < 0.3 else (I["far_aut"] if q < 0.45 else I["far_mid"])
        s.p(kf._clump(x, fs(x) - r * 0.2, r, r * 0.7, fr, n=7), col)
        x += r * fr.uniform(1.1, 1.9)

    # ---- the wooded knoll on the left (Kawaguchi's shrine hill): maples, ginkgo, zelkova, cherry; the pagoda on top
    KN = [(-20, 650), (40, 622), (110, 604), (165, 598), (220, 607), (280, 632), (330, 664), (372, 690), (404, WATER + 1)]

    def knoll(x):
        for (xa, ya), (xb, yb) in zip(KN, KN[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / (xb - xa)
        return KN[-1][1] if x > 0 else KN[0][1]
    s.p(smooth_path(KN + [(404, WATER + 2), (-20, WATER + 2)]), I["knoll"])
    # the knoll's canopy behind the trees: overlapping crowns in the shade inks, so no bare slope shows between trunks
    cq = random.Random(34)
    for yy in range(0, 120, 9):
        x = -24 + cq.uniform(0, 10)
        while x < 400:
            g = knoll(x) + 6 + yy
            if g < WATER - 3:
                r = cq.uniform(9, 15)
                ink = cq.choice((I["maple"]["shade"], I["zelkova"]["shade"], I["maple2"]["shade"], I["maple"]["deep"]))
                s.p(kf._clump(x, g, r, r * 0.7, cq, n=11, jag=True), ink)
            x += cq.uniform(12, 20)
    kr = random.Random(33)
    trees = []
    kinds = [("maple", "maple"), ("maple2", "maple"), ("ginkgo", "ginkgo"), ("zelkova", "zelkova"), ("cherry", "cherry"),
             ("maple", "maple"), ("zelkova", "zelkova")]
    for row, (dy, hr_) in enumerate(((10, (38, 50)), (32, (42, 54)), (56, (44, 58)), (82, (48, 64)), (112, (52, 70)))):
        x = -30 + kr.uniform(0, 20)
        while x < 400:
            g = knoll(x) + dy + kr.uniform(-6, 6)
            if g < WATER - 2 and not (row == 0 and 140 < x < 210):    # a clearing for the pagoda on the top
                ink, kind = kr.choice(kinds)
                trees.append((g, x, kr.uniform(*hr_), ink, kind, kr.random()))
            x += kr.uniform(22, 34)
    trees.sort()
    PG = (176, knoll(176) + 4)
    pagoda_drawn = False
    for (g, x, h, ink, kind, sd) in trees:
        if not pagoda_drawn and g > PG[1] + 8:
            kf.pagoda(s, PG[0], PG[1], 118, I["verm"], lt, random.Random(5), night=night, ground=I["knoll_gr"])
            pagoda_drawn = True
        kf.broadleaf(s, x, g, h, I[ink], lt, random.Random(int(sd * 1e6)), kind=kind)
    # the torii at the knoll's foot on the shore (mirrored with it)
    kf.torii(s, 392, WATER - 1, 40, I["verm"], lt)

    # ================================================================ the lake mirrors everything above
    s.rect(0, WATER, W, H - WATER, s.vgrad(c["lake"], WATER, H))
    mirror(s, mark, WATER, c["lake_tint"], c["lake_a"])
    if night:
        galib.moon_glitter(s, {}, 1110, WATER + 6, WATER + 125, 113, n=8, spread=95, name="moon-glints", colour=c["streak"])

    # ---- far-shore villages (after the mirror: houses reflect as boxes): onsen ryokan to the left, houses to the right
    hr = random.Random(44)
    village = [  # (x front corner, w, storeys)
        (470, 30, 4), (500, 18, 2), (545, 26, 3), (580, 14, 2), (640, 12, 2), (672, 22, 3), (705, 13, 2),
        (760, 15, 2), (790, 12, 2), (835, 16, 2), (935, 14, 2), (968, 24, 3), (1002, 12, 2),
        (1050, 13, 2), (1085, 17, 2), (1145, 15, 2), (1180, 13, 2), (1230, 24, 3), (1290, 14, 2), (1335, 20, 3),
    ]
    smalltrees = [(455, 12, "maple"), (528, 13, "ginkgo"), (606, 11, "zelkova"), (625, 12, "maple"), (688, 13, "ginkgo"),
                  (815, 12, "maple2"), (862, 13, "zelkova"), (905, 12, "maple"), (950, 11, "zelkova"), (1020, 12, "maple2"),
                  (1068, 11, "maple"), (1112, 13, "ginkgo"), (1205, 12, "maple2"), (1265, 12, "zelkova"), (1310, 13, "maple")]
    for (tx, th, ink) in smalltrees:
        kind = ink if ink in kf.CROWN else "maple"
        kf.broadleaf(s, tx, fs(tx) + 7, th * 1.6, I[ink], lt, random.Random(tx), kind=kind)
    for (hx, hw, st) in village:
        kf.jhouse(s, hx, fs(hx) + 8, hw, I["house"], lt, hr, night=night, storeys=st, ground=I["far_dk"])
    s.p(path([(x, WATER - 0.5 + 0.8 * math.sin(x / 5.0)) for x in range(330, 1621, 6)] + [(1620, WATER + 2.5), (330, WATER + 2.5)]),
        I["far_dk"])
    if night:
        with galib.mark(s, "window-reflections", "glints"):
            for (hx, hw, st) in village:
                if hr.random() < 0.7:
                    s.rect(hx - hw * 0.5 - 1.5, WATER + 6 + st * 4, 3, 2.4 + st, "#c8a050")

    # ---- boats on the lake (motion), one with a rower, one moored near the bank
    with galib.mark(s, "boats", "boats"):
        kf.wasen(s, 640, 770, 62, I["boat"], lt, random.Random(70), rower=I["rower"] if not night else None)
        kf.wasen(s, 905, 848, 54, I["boat"], lt, random.Random(71))
        # two white swan pedal boats near the far shore (Lake Kawaguchi's own, culture notes [V])
        for (bx, by, L) in ((735, WATER + 22, 20), (768, WATER + 27, 22)):
            wh, sh = (I["house"]["plaster"], I["house"]["plaster_sh"])
            s.p(path([(bx - L * 0.5, by - L * 0.12), (bx + L * 0.3, by - L * 0.18), (bx + L * 0.45, by - L * 0.05),
                      (bx + L * 0.35, by + L * 0.08), (bx - L * 0.4, by + L * 0.08)]), wh)
            s.p(path([(bx - L * 0.45, by + L * 0.02), (bx + L * 0.4, by + L * 0.02), (bx + L * 0.35, by + L * 0.08),
                      (bx - L * 0.4, by + L * 0.08)]), sh)
            s.p(path([(bx - L * 0.2, by - L * 0.14), (bx + L * 0.15, by - L * 0.16), (bx + L * 0.12, by - L * 0.32),
                      (bx - L * 0.18, by - L * 0.3)]), I["verm"]["verm"])          # the canopy
            s.p(path([(bx + L * 0.3, by - L * 0.16), (bx + L * 0.4, by - L * 0.55), (bx + L * 0.52, by - L * 0.6),
                      (bx + L * 0.58, by - L * 0.53), (bx + L * 0.47, by - L * 0.5), (bx + L * 0.42, by - L * 0.15)]), wh)
            s.p(path([(bx + L * 0.56, by - L * 0.58), (bx + L * 0.66, by - L * 0.55), (bx + L * 0.57, by - L * 0.52)]),
                I["verm"]["verm_lit"])                                         # the beak
            s.p(path([(bx - L * 0.45, by + L * 0.12), (bx + L * 0.4, by + L * 0.12), (bx + L * 0.3, by + L * 0.22),
                      (bx - L * 0.35, by + L * 0.22)]), I["boat"]["water_sh"])

    # ---- the near bank (Oishi Park shore): earth lip, shore stones, reeds, turf, silver grass, lantern, trees
    nb = lambda x: 864 + 7 * math.sin(x / 140.0) + 3 * math.sin(x / 41.0 + 2) - 0.008 * (x - 700)
    s.p(path([(x, nb(x) - 2 + 1.5 * math.sin(x / 6.0)) for x in range(-20, 1421, 8)] + [(1420, 1000), (-20, 1000)]), I["earth_sh"])
    kf.reeds(s, 330, 1010, 0, 0, I["reed"], seed=1, n=0) if False else None
    rr = random.Random(55)
    x = 300.0
    while x < 1060:   # reed beds at the waterline, in uneven groups
        w_ = rr.uniform(40, 120)
        kf.reeds(s, x, x + w_, nb(x + w_ / 2) + 1, rr.uniform(28, 40), I["reed"], seed=int(x))
        x += w_ + rr.uniform(50, 140)
    s.p(path([(x, nb(x) + 1 + 1.5 * math.sin(x / 9.0)) for x in range(-20, 1421, 8)] + [(1420, 1000), (-20, 1000)]), I["earth"])
    sr = random.Random(66)
    x = sr.uniform(0, 20)
    while x < 1400:   # shore stones in clusters
        for j in range(sr.randint(1, 3)):
            r_ = sr.uniform(3.4, 6.5) if j == 0 else sr.uniform(2.6, 4.0)
            xx = x + j * sr.uniform(7, 12)
            kf.stone(s, xx, nb(xx) + 4, r_, I["stone"], lt, sr)
        x += sr.uniform(50, 150)
    # a small timber landing stage reaching into the lake beside the moored boat (planks, posts, shadow)
    jx, jy0, jy1 = 852, nb(852) + 2, WATER + 128
    s.p(path([(jx - 13, jy0 + 3), (jx + 13, jy0 + 3), (jx + 10, jy1 + 4), (jx - 10, jy1 + 4)]), I["boat"]["water_sh"])
    for px_ in (-9, 0, 9):
        for t_ in (0.25, 0.6, 0.95):
            yy = jy0 + (jy1 - jy0) * t_
            s.p(path([(jx + px_ * (1 - 0.25 * t_) - 1.2, yy), (jx + px_ * (1 - 0.25 * t_) + 1.2, yy),
                      (jx + px_ * (1 - 0.25 * t_) + 1.2, yy + 6 - 2 * t_), (jx + px_ * (1 - 0.25 * t_) - 1.2, yy + 6 - 2 * t_)]),
                I["boat"]["hull_sh"])
    s.p(path([(jx - 12, jy0), (jx + 12, jy0), (jx + 9, jy1), (jx - 9, jy1)]), I["boat"]["hull"])
    for k in range(1, 4):
        t_ = k / 4
        yy = jy0 + (jy1 - jy0) * t_
        w_ = 12 - 3 * t_
        s.p(path([(jx - w_, yy - 0.8), (jx + w_, yy - 0.8), (jx + w_, yy + 0.8), (jx - w_, yy + 0.8)]), I["boat"]["hull_sh"])
    s.p(path([(jx - 12 * lt * -1 if False else jx + lt * 12, jy0), (jx + lt * 9, jy1), (jx + lt * 7, jy1), (jx + lt * 9.5, jy0)]),
        I["boat"]["hull_lit"])
    # the near bank (turf over the earth lip)
    s.p(path([(x, nb(x) + 6 + 2 * math.sin(x / 13.0) + 1.2 * math.sin(x / 5.0)) for x in range(-20, 1421, 8)] + [(1420, 1000), (-20, 1000)]),
        I["turf"])
    s.p(smooth_path([(-20, 905), (400, 914), (800, 922), (1420, 930)], close=False) + " L1420,1000 L-20,1000 Z", I["turf2"])
    s.p(smooth_path([(-20, 948), (500, 955), (1420, 964)], close=False) + " L1420,1000 L-20,1000 Z", I["turf3"])
    kf.ground_texture(s, -20, 1420, 876, 995, I["tex_dk"], seed=11, near_y=980, far_mark=(7, 2.6), near_mark=(14, 3.6),
                      density=0.35, clip_fn=lambda x, y: y > nb(x) + 9 and not (209 < x < 1183 and y > 883))
    # Oishi Park's kochia beds (crimson in autumn) along the bank top, just above the calm foot: rows of fuzzy domes
    KO = I["kochia"]
    kq = random.Random(77)
    for (xa, xb) in ((300, 470), (590, 760), (840, 960)):
        x_ = xa + kq.uniform(0, 10)
        while x_ < xb:
            grp = kq.randint(5, 8)
            for j in range(grp):
                r_ = kq.uniform(6.0, 9.0) * (1.0 if j % 3 else 1.15)
                xx = x_ + j * r_ * 1.15
                y_ = nb(xx) + 12 + (j % 2) * 3 + kq.uniform(-1, 1)
                s.p(kf._clump(xx - lt * 2, y_ + 0.5, r_ * 1.05, 2.4, kq, n=8), I["ground_sh"])
                s.p(kf._clump(xx, y_ - r_ * 0.8, r_ * 0.85, r_ * 0.9, kq, n=15, jag=True), KO["shade"])
                s.p(kf._clump(xx + lt * r_ * 0.12, y_ - r_ * 1.0, r_ * 0.66, r_ * 0.68, kq, n=15, jag=True), KO["mid"])
                s.p(kf._clump(xx + lt * r_ * 0.3, y_ - r_ * 1.3, r_ * 0.38, r_ * 0.3, kq, n=9, jag=True), KO["lit"])
            x_ += grp * 16 + kq.uniform(20, 60)
    # the park's promenade: a pale gravel path curving in from the foot to the shore (low contrast, calm)
    kf.foot_path(s, [(260, 1000), (330, 950), (430, 915), (560, 897), (720, 893), (880, 896)], 40, 9, I["path"], seed=13,
                 lt=lt, stones=False)
    # the calm foot: tussocks with lit tops in near-tone inks, bigger nearer, in loose drifts
    TK = dict(body=I["turf2"], top=I["tus_top"], sh=I["turf2"])
    TK3 = dict(body=I["turf3"], top=I["turf2"], sh=I["turf3"])
    mr = random.Random(900)
    for k in range(120):
        x_ = mr.uniform(-10, 1400)
        y_ = mr.uniform(nb(x_) + 14, 992)
        t_ = (y_ - 876) / 116
        if mr.random() > 0.35 + 0.65 * abs(math.sin(x_ / 97.0 + 0.6 * math.sin(x_ / 41.0))):
            continue
        kf.tussock(s, x_, y_, 10 + 26 * t_ * mr.uniform(0.7, 1.2), TK if y_ < 950 else TK3, lt, mr)
    # a willow at the left edge, a ginkgo and a zelkova on the right bank (behind the framing maple)
    kf.willow(s, 30, 912, 220, I["willow"], lt, random.Random(81), ground=I["ground_sh"])
    kf.broadleaf(s, 1060, 872, 96, I["zelkova"], lt, random.Random(83), kind="zelkova", ground=I["ground_sh"])
    # silver grass: big clumps at the sides, a few small ones along the bank top
    for k, (x_, y_, h_, n_) in enumerate([(120, 930, 120, 8), (260, 880, 70, 6), (560, 878, 52, 5), (790, 882, 58, 5),
                                          (1000, 892, 84, 7), (1210, 950, 130, 9), (1100, 925, 96, 7)]):
        kf.susuki(s, x_, y_, h_, I["susuki"], random.Random(400 + k), n=n_, lt=lt)
    # the stone lantern on the bank (lit at night)
    kf.lantern(s, 186, 918, 92, I["stone"], lt, random.Random(90), night=night)
    if night:
        with galib.mark(s, "lantern-glow", "lights"):
            galib.glow(s, 186, 918 - 92 * 0.58, 12, "#ffcf6a", 0.3, steps=2)
    # framing Japanese maple at the right edge (Cardinaux's dark articulated frame, here in autumn red)
    # fallen maple leaves drifting on the turf under it (outside the calm foot): small five-pointed leaves
    lq = random.Random(610)
    for k in range(46):
        u = lq.random()
        x_ = 1195 + 200 * u + lq.gauss(0, 10)
        y_ = 930 + 55 * lq.random() ** 0.8 + lq.gauss(0, 3)
        if x_ < 1188:
            continue
        r_ = lq.uniform(2.6, 3.8) * (1 + 0.3 * (y_ - 930) / 55)
        a0 = lq.uniform(0, 6.28)
        pts = []
        for j in range(10):
            a = a0 + math.pi * j / 5
            rr = r_ if j % 2 == 0 else r_ * 0.45
            pts.append((x_ + math.cos(a) * rr, y_ + math.sin(a) * rr * 0.6))
        s.p(path(pts), lq.choice([I["maple"]["mid"], I["maple"]["shade"], I["maple2"]["mid"]]))
    kf.broadleaf(s, 1345, 990, 380, I["frame"], lt, random.Random(600), kind="maple")

    # ---- birds (motion) over the lake
    with galib.mark(s, "birds", "birds"):
        for (bx, by, bs) in ((520, 470, 8), (548, 458, 7), (575, 474, 6)):
            s.p(path([(bx - bs, by - bs * 0.2), (bx - bs * 0.45, by - bs * 0.55), (bx, by), (bx + bs * 0.45, by - bs * 0.55),
                      (bx + bs, by - bs * 0.2), (bx + bs * 0.45, by - bs * 0.3), (bx, by + bs * 0.32), (bx - bs * 0.45, by - bs * 0.3)]),
                I["bird"])
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=<this night's renders/<slug>> first")
    galib.render_set(build, "fuji", hours=("noon", "night"), wall_mode="noon", frame=FRAME, out=os.environ["GA_OUT"],
                     layers=True, scratch="/Users/fmava/.hermes/cache/scratch/G-4/svg")
