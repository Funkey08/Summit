"""Mt. Fuji from the north shore of Lake Kawaguchi, as a golden-age travel poster.

Run: nice uv run --with numpy --with pillow --with skia-python python fuji.py
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
import galib  # noqa: E402  (c2: motion marks + stepped halos)
from s3marks import mopen, mclose  # noqa: E402
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, blob, mirror, stars, render_all, cumulus, moon_path, cloud_mass)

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

import kit_photos_japan as kj  # noqa: E402  (g-details-b: details redrawn from photographs of Lake Kawaguchi)

# g-details-b: inks for the Japan kit, per time of day (noon from the ref photos; night a designed moonlit set)
JI = {
    "noon": dict(
        maple=dict(trunk="#3a2622", shade="#8e2a22", mid="#c43c26", lit="#e2642e", hi="#f29a4a", ground_sh="#8a6a36", bark="#5e4236"),
        maple_far=dict(trunk="#3a2a2a", shade="#6e3a30", mid="#8e4a32", lit="#a8623a", hi="#b8783e", ground_sh="#2a4648"),
        kochia=dict(shade="#8a2236", mid="#b03442", lit="#d4544e", ground_sh="#8a6a36"),
        reeds=dict(blade="#a27c3e", blade2="#7f5a2a", stem="#b8945a", plume="#e8d2a4", plume2="#c4a470"),
        susuki=dict(blade="#b0904e", blade2="#7f5a2a", stem="#cdb27a", plume="#f2ead6", plume2="#cfc0a0", ground_sh="#8a6a36"),
        lantern=dict(lit="#b4ae9c", mid="#8f8a7a", shade="#6c6758", deep="#46423a", moss="#6f7a3a", fire="#ffcf6a", ground_sh="#8a6a36"),
        pagoda=dict(verm="#d0482c", verm2="#9a3020", roof="#7a2e26", roof2="#4a1e1c", roof_lit="#8e8a7e", dark="#262228",
                    white="#f2e8d8", gold="#c89a3a"),
        torii=dict(verm="#d0482c", verm2="#9a3020", dark="#262228", dark2="#4a4448"),
        boat=dict(hull="#eceae4", hull2="#9aa0ae", gunwale="#5a6070", man="#2a2a34", hat="#d8c08a", oar="#5a3a26"),
        swan=dict(white="#fbf8f0", white2="#d8dce8", shade="#aab4cc", bill="#e2742e", dark="#262228"),
        house=dict(wall="#e6dcc6", wall2="#b0aa9c", timber="#5a4638", roof="#5a5e6a", roof2="#3a3c46", roof_lit="#8a90a0",
                   ridge="#2e3038", win="#3a3a42", lamp="#ffcf6a"),
        rev=dict(lit="#c8bea4", mid="#9a917c", shade="#6e675a", deep="#4a4538", wet="#2a4648"),
    ),
    "night": dict(
        maple=dict(trunk="#0e0a1c", shade="#160f2c", mid="#2a1e40", lit="#4a3a6e", hi="#6a5a96", ground_sh="#0e0c26", bark="#241c3c"),
        maple_far=dict(trunk="#0c0c22", shade="#121434", mid="#181a3c", lit="#202246", hi="#262a50", ground_sh="#0e1030"),
        kochia=dict(shade="#170f2e", mid="#2a1c46", lit="#4a3466", ground_sh="#0e0c26"),
        reeds=dict(blade="#16143a", blade2="#100e2c", stem="#2c2a58", plume="#6a6a9e", plume2="#44447a"),
        susuki=dict(blade="#1c1a40", blade2="#100e2c", stem="#2c2a58", plume="#8f8cc0", plume2="#5a5890", ground_sh="#0e0c26"),
        lantern=dict(lit="#3a3868", mid="#2a2850", shade="#1c1a3c", deep="#100e26", moss="#1c2040", fire="#ffcf6a", ground_sh="#0e0c26"),
        pagoda=dict(verm="#4a2848", verm2="#2a1838", roof="#1a1c3e", roof2="#0e0f28", roof_lit="#3a3e70", dark="#0b0b20",
                    white="#5a5a8a", gold="#6a5a6a"),
        torii=dict(verm="#4a2848", verm2="#2a1838", dark="#0b0b20", dark2="#22224a"),
        boat=dict(hull="#1c1a3a", hull2="#121030", gunwale="#3a3a6a", man="#0b0b20", hat="#3a3a6a", oar="#121030"),
        swan=dict(white="#aab0e0", white2="#7a80b8", shade="#4a5088", bill="#6a4a60", dark="#0b0b20"),
        house=dict(wall="#2a2a55", wall2="#1c1c44", timber="#121230", roof="#1a1c3e", roof2="#0e0f28", roof_lit="#3a3e70",
                   ridge="#0b0b20", win="#14143a", lamp="#ffcf6a"),
        rev=dict(lit="#34345e", mid="#24244a", shade="#181838", deep="#0e0e28", wet="#0b0e30"),
    ),
}
JI["dusk"] = {k: dict(v) for k, v in JI["noon"].items()}
# dusk (wallpaper): the noon kit inks warmed and lowered into the dusk palette (white walls and grey stone glowed)
JI["dusk"]["house"].update(wall="#d2b2ae", wall2="#8e7088", roof="#4a3e62", roof2="#322a4a", roof_lit="#7a6a8a",
                           ridge="#2a2240", win="#3a2e48")
JI["dusk"]["lantern"].update(lit="#a2868c", mid="#7e6472", shade="#5a4658", deep="#3a2c3e", moss="#6a5a5a",
                             ground_sh="#6a3e3a")
JI["dusk"]["boat"].update(hull="#dcc4c2", hull2="#8a7090", gunwale="#5a4a66")
JI["dusk"]["swan"].update(white="#f6dcd0", white2="#c8a8b8", shade="#9a84a8")
JI["dusk"]["pagoda"].update(roof_lit="#8a6a7a", white="#e8c8b8")
JI["dusk"]["rev"].update(lit="#a88a8a", mid="#806a74", shade="#5e4a5a", deep="#3e3040", wet="#3b3d80")
JI["dusk"]["susuki"].update(plume="#f6d9b8", plume2="#c8a088", ground_sh="#6a3e3a")
JI["dusk"]["reeds"].update(plume="#f0c8a8", plume2="#b88a78")
JI["dusk"]["maple"].update(ground_sh="#6a3e3a")
JI["dusk"]["kochia"].update(ground_sh="#6a3e3a")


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
            # g-details-b c4 (audit: the title area is full of stars and sparkles): the upper-left title box (app 40% x
            # 35% = frame x < 556, y < 410) keeps only one star in four
            stars(s, random.Random(11), 230, 560, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70
                  or (x < 556 and y < 410 and int(x * 7 + y * 13) % 4 != 0))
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
    # g-details-b c4 (lead + audit: the summit is a sharp point; refs 1-2 from the north shore show Fuji's
    # crater rim as a short flat top with small bumps, Kengamine a touch higher on the right): the skyline
    # between the shoulders only is replaced by a rim, everything below it is the data ridge as before
    rim = [(736, 276.0), (748, 272.6), (758, 273.4), (767, 271.4), (777, 272.8), (788, 271.0), (797, 269.6),
           (806, 271.2), (815, 273.6), (826, 281.0)]
    pts = [p for p in pts if p[0] < 730] + rim + [p for p in pts if p[0] > 835]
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
    # g-details-b c3 (lead: Fuji's cone is a few flat planes; the hero is the flat part): the cone's own grain
    # from refs 1-3: radial lava ribs between the gullies, each a lit crest plane and a shade plane (existing
    # inks only: lit/mid/shade), fanning from below the snow line to the forest, uneven spacing and length,
    # broad shoulders and long feet (never needles), denser near the summit axis
    rbf = random.Random(1307)
    lt_left = c["light"] == "left"
    xr = 420.0
    while xr < 1200:
        u = (xr - sx) / 420.0
        y0 = 452 + 50 * abs(u) ** 1.6 + rbf.uniform(-6, 14)
        ln = rbf.uniform(110, 200) * (1 - 0.25 * abs(u))
        if y0 + ln > 650:
            ln = 650 - y0 + rbf.uniform(0, 10)
        wmx = rbf.uniform(9, 20) * (1 + 0.5 * abs(u))
        step_ = rbf.uniform(30, 64) * (1 + 0.6 * abs(u))
        wmx = max(wmx, step_ * rbf.uniform(0.4, 0.6))   # broad shade planes: the face reads as spurs, not streaks
        lean = u * 0.85
        on_left = xr < sx + 30
        face_lit = on_left == lt_left
        crest, sl_, ss_ = [], [], []
        for k in range(9):
            t = k / 8
            cxr = xr + lean * ln * t
            cyr = y0 + ln * t
            ww = wmx * min(1.0, t * 2.4) ** 0.7 + 0.8
            crest.append((cxr, cyr))
            sun_ = -1 if lt_left else 1
            sl_.append((cxr + sun_ * ww * 0.6, cyr + ww * 0.25))
            ss_.append((cxr - sun_ * ww * 1.05, cyr + ww * 0.2))
        if face_lit:
            s.p(path(crest + ss_[::-1]), c["mid"])
        else:
            s.p(path(crest + sl_[::-1]), c["mid"])
        xr += step_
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
    # g-details-b c3 (lead: the forest skirt is a flat band): the Aokigahara/Fuji-Yoshida forest skirt as tiers of
    # tree tops (existing inks only: forest = sunlit crowns, forest2 = the shade under each tier): each tier a
    # chain of small pointed and rounded crowns, tips growing with nearness, the sun side of each crown lit
    tg = random.Random(77)
    for ti, ty0 in enumerate([634, 645, 657, 670, 684]):
        tip = 4.0 + ti * 1.4
        xs_t, x_ = [], -20.0
        while x_ < 1640:
            xs_t.append(x_)
            x_ += tip * tg.uniform(1.6, 2.6)
        top = []
        for xt in xs_t:
            yb = ty0 + 2.5 * math.sin(xt / 41.0 + ti) + 1.5 * math.sin(xt / 11.0 + 2 * ti)
            hgt = tip * tg.uniform(0.6, 1.1)
            # rounded crowns (camphor/oak/fir mix seen from 15 km): domes of uneven height, no comb of spikes
            top += [(xt, yb), (xt + tip * 0.25, yb - hgt * 0.85), (xt + tip * 0.55, yb - hgt), (xt + tip * 0.95, yb)]
        s.p(smooth_path(top + [(1640, WATER + 10), (-20, WATER + 10)]), c["forest2"])
        for k_ in range(0, len(top) - 3, 4):
            (ax_, ay_), (dx_, dy_), (bx_, by_), (cx_, cy_) = top[k_], top[k_ + 1], top[k_ + 2], top[k_ + 3]
            if tg.random() < 0.38 + 0.25 * math.sin(ax_ / 97.0 + ti):   # lit stands and darker hollows, no even rain
                if c["light"] == "left":
                    s.p(smooth_path([(ax_ + tip * 0.08, ay_ + 1.0), (dx_, dy_ + 0.6), (bx_, by_ + 0.8), (bx_ - tip * 0.05, ay_ + tip * 0.6)]), c["forest"])
                else:
                    s.p(smooth_path([(cx_ - tip * 0.08, cy_ + 1.0), (bx_, by_ + 0.8), (bx_ + tip * 0.05, cy_ + tip * 0.6)]), c["forest"])
    s.add("</g>")

    # ---- far shore of Kodachi / Funatsu: dark wooded strip, small houses, hotels to the east (left)
    shore = ridge_pts(PEAK["layers"][3]["ridge"], ymap, tol=2.0)
    shore = [(x, min(max(y, WATER - 30 + 0.6 * (y - 657)), WATER - 8)) for x, y in shore]
    s.p(path(shore + [(1600, WATER + 2), (0, WATER + 2)]), c["shore2"])
    s.p(path([(0, WATER - 9)] + [(x, WATER - 9 + 2 * math.sin(x / 9)) for x in range(0, 1601, 16)] + [(1600, WATER + 2), (0, WATER + 2)]),
        c["shore"])
    # g-details-b (ref-1/ref-4: the Kodachi/Funatsu shore is a patchwork of fields, orchards and hedgerows behind
    # the houses): field strips in two near tones of the shore green, split by hedgerow lines of small deciduous
    # crowns; low contrast, so the far shore keeps its fine grain under the mountain
    FS = {"noon": ("#42634f", "#4a6a4e", "#56724e"), "night": ("#16193e", "#181b42", "#1b1e46"),
          "dusk": ("#3c3a60", "#423e66", "#48406a")}[mode]
    shc_ = s.clip(path(shore + [(1600, WATER - 8), (0, WATER - 8)]))
    s.add(f'<g clip-path="url(#{shc_})">')
    fr = random.Random(606)
    y1_ = WATER - 8.0
    while y1_ > WATER - 64:
        th_ = fr.uniform(6, 10) * (0.7 + 0.3 * (y1_ - (WATER - 64)) / 56)
        y0_ = y1_ - th_
        x = -20.0 - fr.uniform(0, 80)
        row_ph = fr.uniform(0, 6.28)
        while x < 1620:
            fw = fr.uniform(60, 210)
            # g-details-b c4 (audit: the far shore is a flat band of ruled horizontal streaks): strips follow the
            # rolling ground (each row undulates, corners at their own heights) and field boundaries lean in
            # perspective toward the viewer's centre, so the patchwork reads as fields on a slope, not ruled lines

            def wv(xx, yy, ph=row_ph):
                return 2.6 * math.sin(xx / 150.0 + ph) * (yy - (WATER - 70)) / 62

            lean0 = (x - 800) / 800 * th_ * 0.9
            lean1 = (x + fw - 800) / 800 * th_ * 0.9
            s.p(path([(x, y1_ + wv(x, y1_)), (x + 3 + lean0, y0_ + wv(x, y0_)), (x + fw * 0.5, y0_ + wv(x + fw * 0.5, y0_)),
                      (x + fw + 3 + lean1, y0_ + wv(x + fw, y0_)), (x + fw, y1_ + wv(x + fw, y1_)),
                      (x + fw * 0.5, y1_ + wv(x + fw * 0.5, y1_))]), FS[fr.randrange(3)])
            # a hedgerow of small crowns along part of the strip's far edge, lit cap on the sun side
            if fr.random() < 0.3:
                hx = x + fr.uniform(0, fw * 0.4)
                for q in range(int(fw * fr.uniform(0.2, 0.45) / 5)):
                    rw = fr.uniform(2.2, 3.2)
                    s.p(smooth_path([(hx - rw, y0_ + rw * 0.7), (hx - rw * 0.8, y0_ - rw * 0.2), (hx, y0_ - rw * 0.7),
                                     (hx + rw * 0.8, y0_ - rw * 0.2), (hx + rw, y0_ + rw * 0.7)]), c["shore2"])
                    hx += rw * fr.uniform(1.5, 2.1)
            x += fw
        y1_ = y0_
    s.add("</g>")
    # Far-shore villages (Kodachi, Funatsu hotels to the east): ~1.5 km away, so a 7 m house is ~9 px tall.
    # Each village is a compact clump grown into the shore: two or three overlapping tiers stepping up the slope,
    # roofs touching, trees between them; a hotel or two at the east end. Never one row of evenly spaced boxes.
    # c18 (lead: 'scattered tiny white boxes with mirrored boxes in the lake'): the villages are now low clusters
    # of shared-colour hip roofs among trees (walls only a thin strip under the eaves), drawn AFTER the mirror so
    # the lake shows only the wooded shore (night: a few short soft window glints). Here, before the mirror, only
    # the wooded knoll each village is grown into.
    VILLAGES = [(170, 200, 17, True), (560, 96, 9, False), (1080, 124, 12, False)]
    for vi, (cxv, span, _, _) in enumerate(VILLAGES):
        kr = random.Random(50 + vi)
        pts = []
        for i in range(25):
            t = i / 24
            x = cxv - span / 2 - 26 + (span + 52) * t
            bell = math.sin(math.pi * t) ** 0.8
            pts.append((x, WATER - 6 - 20 * bell - kr.uniform(0, 4) * bell))
        s.p(smooth_path(pts + [(cxv + span / 2 + 26, WATER + 1), (cxv - span / 2 - 26, WATER + 1)]), c["shore"],
            'fill-opacity="0.55"')
    # a strip of rounded tree crowns along the water in front of the houses
    # g-details-b: lakeside trees are deciduous (Japanese maples, cherries, zelkova: ref-3, no evergreens by the
    # lake): each crown a muted autumn mid tone with a lit cap on the sun side
    FT = JI[mode]["maple_far"]
    LT = -1 if c["light"] == "left" else 1

    def tree_strip():
        tr_ = random.Random(6)
        x = -10
        j = 0
        while x < 1620:
            rw = tr_.uniform(6, 18)  # c2: wider size range and clumped spacing (an even row read as beads)
            col = [c["shore"], FT["shade"], c["shore2"], c["shore"], FT["mid"], c["shore2"], c["shore"]][j % 7]
            j += 1
            s.p(smooth_path([(x - rw, WATER), (x - rw * 0.8, WATER - rw * 0.6), (x, WATER - rw * 0.9),
                             (x + rw * 0.8, WATER - rw * 0.6), (x + rw, WATER)]), col)
            if col in (FT["shade"], FT["mid"]):
                s.p(smooth_path([(x + LT * rw * 0.15 - rw * 0.5, WATER - rw * 0.5), (x + LT * rw * 0.3, WATER - rw * 0.85),
                                 (x + LT * rw * 0.75, WATER - rw * 0.45), (x + LT * rw * 0.3, WATER - rw * 0.55)]), FT["lit"])
            x += rw * tr_.choice((0.9, 1.1, 1.3, 2.4, 3.4))

    def tree_strip_c4():
        # g-details-b c4 (audit: a row of identical half-dome bushes alternating red and green, like a border):
        # each crown is a clump of 2-4 lobes of different size and height (a taller leader, lower side lobes),
        # some lopsided or with a notch, with an under-shadow lobe and a lit cap only on the sunward lobe;
        # spacing clumped, and gaps where only low shrubs stand (existing inks only: check.py's ink cap)
        tr_ = random.Random(6)
        x = -10
        j = 0
        while x < 1620:
            rw = tr_.uniform(6, 18)
            col = [c["shore"], FT["shade"], c["shore2"], c["shore"], FT["mid"], c["shore2"], c["shore"]][j % 7]
            j += 1
            g = random.Random(4100 + j)
            kind = g.random()
            if kind < 0.16:   # a gap with low shrubs only
                for q in range(g.randint(2, 3)):
                    sx_ = x + g.uniform(-rw, rw)
                    sr = g.uniform(2.5, 4.5)
                    s.p(smooth_path([(sx_ - sr * 1.3, WATER), (sx_ - sr * 0.6, WATER - sr), (sx_ + sr * 0.5, WATER - sr * 0.8),
                                     (sx_ + sr * 1.2, WATER)]), c["shore2"] if q % 2 else c["shore"])
            else:
                hk = g.uniform(0.75, 1.45)
                lobes = [(x, rw * 0.62, rw * 0.9 * hk)]   # (cx, half width, height)
                for q in range(g.randint(1, 3)):
                    side = -1 if q % 2 == 0 else 1
                    lobes.append((x + side * rw * g.uniform(0.45, 0.85), rw * g.uniform(0.35, 0.55),
                                  rw * g.uniform(0.4, 0.75) * hk))
                lobes.sort(key=lambda t: -t[2])
                for (lx_, lw_, lh_) in lobes:
                    sk = g.uniform(-0.25, 0.25)
                    s.p(smooth_path([(lx_ - lw_ * 1.35, WATER), (lx_ - lw_ * 1.05, WATER - lh_ * 0.55),
                                     (lx_ - lw_ * 0.4 + sk * lw_, WATER - lh_ * 0.95), (lx_ + sk * lw_, WATER - lh_),
                                     (lx_ + lw_ * 0.5 + sk * lw_, WATER - lh_ * 0.85), (lx_ + lw_ * 1.1, WATER - lh_ * 0.45),
                                     (lx_ + lw_ * 1.35, WATER)]), col)
                # under-shadow: the lower shade-side of the clump in the darkest shore ink
                if rw > 9 and col != c["shore"]:
                    s.p(smooth_path([(x - LT * rw * 0.9, WATER), (x - LT * rw * 0.75, WATER - rw * 0.3 * hk),
                                     (x - LT * rw * 0.2, WATER - rw * 0.22 * hk), (x + LT * rw * 0.2, WATER)]),
                        c["shore"])
                if col in (FT["shade"], FT["mid"]):
                    lx_, lw_, lh_ = lobes[0]
                    s.p(smooth_path([(lx_ + LT * lw_ * 0.15 - lw_ * 0.5, WATER - lh_ * 0.55), (lx_ + LT * lw_ * 0.3, WATER - lh_ * 0.92),
                                     (lx_ + LT * lw_ * 0.85, WATER - lh_ * 0.5), (lx_ + LT * lw_ * 0.3, WATER - lh_ * 0.62)]), FT["lit"])
            x += rw * tr_.choice((0.9, 1.1, 1.3, 2.4, 3.4))
    tree_strip = tree_strip_c4
    tree_strip()

    # ---- lake with the mirrored mountain
    # g-details-b c4 (audit: a dark-blue hard-edged diagonal slab on the lake at lower left with no source): that
    # slab was the bare lake gradient's dark foot showing beyond the mirrored flank; the water under the mirror is
    # now the SKY mirrored (row WATER + d shows the sky at WATER - d), so the open water beside the cone's
    # reflection is the reflected sky, as on the photos, and the flank's mirror edge is soft in value
    sky_m = [(1 - o, col) for o, col in reversed(c["sky"])]
    s.rect(0, WATER, W, H - WATER, s.vgrad(sky_m, WATER, 2 * WATER))
    mirror(s, mark, WATER, c["lake_tint"], c["lake_a"])
    # (c7: the random pale ripple bars were dropped: reviewers read them as stray white lines on the water)

    # ---- the villages themselves (not mirrored; see c18 note above): ~1.5 km away, a 7 m house ~10 px with roof
    glints = []
    for vi, (cxv, span, nh, hotels) in enumerate(VILLAGES):
        vr = random.Random(70 + vi)
        homes = []
        for i in range(nh):
            u = vr.random()
            tier = 0 if u < 0.45 else (1 if u < 0.82 else 2)
            xw = span * (1 - 0.32 * tier)
            homes.append((tier, cxv + vr.uniform(-xw / 2, xw / 2)))
        if hotels:
            homes += [(1, cxv - span * 0.28), (1, cxv + span * 0.05)]
        homes.sort(key=lambda t: -t[0])
        nhot = 0
        for tier, x in homes:
            hotel = hotels and tier == 1 and nhot < 2 and abs(x - (cxv - span * 0.28)) * abs(x - (cxv + span * 0.05)) < 1e-6
            base = WATER - 6 - tier * 6 - vr.uniform(0, 2)
            if hotel:
                nhot += 1
                w = vr.uniform(20, 24)
            else:
                w = vr.uniform(12, 18)
            vr.uniform(0, 1)
            # g-details-b (Commons/ref-1: Kawaguchiko lakeside houses and ryokan): pale plaster walls in three-quarter
            # view under grey kawara hip roofs with a dark ridge, deep eaves; ryokan two storeys
            wl = []
            kj.house_jp(s, x + w / 2, base + 3, w * 0.85, JI[mode]["house"], 70 + vi * 31 + len(glints) + int(x),
                        light=LT, ryokan=hotel, lights=wl, night=bool(c["win"]))
            for (wx, wy) in wl:
                if vr.random() < 0.5:
                    glints.append(wx)
        # crowns growing up between and in front of the houses (they hide the house feet): autumn deciduous
        for q_ in range(6 if hotels else 4):
            tx = cxv + vr.uniform(-span / 2, span / 2)
            rw = vr.uniform(6, 10)
            ty = WATER - 6 - vr.uniform(2, 8)
            s.p(smooth_path([(tx - rw, ty + rw), (tx - rw * 0.8, ty), (tx, ty - rw * 0.7), (tx + rw * 0.8, ty),
                             (tx + rw, ty + rw)]), [FT["mid"], c["shore2"], FT["shade"]][q_ % 3])
            s.p(smooth_path([(tx + LT * rw * 0.1 - rw * 0.4, ty - rw * 0.1), (tx + LT * rw * 0.3, ty - rw * 0.6),
                             (tx + LT * rw * 0.7, ty), (tx + LT * rw * 0.3, ty - rw * 0.15)]), FT["lit"])
    tree_strip()

    rr = random.Random(9)
    mopen(s, "lake-glints", "glints")
    if mode in ("night", "dusk"):
        if mode == "night":
            # c18 (lead: 'a vertical streak of light standing in the lake reads as a stray column'): no tapering
            # body any more (it read as a translucent wedge); only sparse, thin horizontal glints scattered
            # broadly under the moon, fading toward the viewer
            gr = random.Random(91)
            for _ in range(46):
                t = gr.random() ** 1.3
                y = WATER + 10 + 110 * t
                x = 1080 + gr.gauss(0, 26 + 60 * t)  # eve c4: under the moon's new place (was 300)
                ln = (5 + 16 * t) * gr.uniform(0.5, 1.3)
                th = 0.6 + 0.9 * t
                a = 0.42 * (1 - 0.6 * t) * gr.uniform(0.5, 1.0)
                s.p(f"M{x - ln / 2:.1f},{y:.1f} Q{x:.1f},{y - th:.1f} {x + ln / 2:.1f},{y:.1f} Q{x:.1f},{y + th * 0.7:.1f} "
                    f"{x - ln / 2:.1f},{y:.1f} Z", "#e8e6f6", f'fill-opacity="{min(1.0, a * 1.15):.2f}"')  # c18: cool moonlight, not khaki
        # lit windows: at most a short soft glint each, just under the far shore (night only: at dusk they read
        # as grey dashes on the bright water)
        # g-details-b c4 (audit: the night far shore sinks into one dark band, no reflected lights): more of the
        # lit windows reflect, a little brighter, each a short broken pair of dashes
        for wx in (glints[:26] if mode == "night" else []):
            yy_ = WATER + 3 + rr.uniform(0, 7)
            s.rect(wx - 1.5, yy_, rr.uniform(3, 5), 1.3, c["win"], 'fill-opacity="0.5"')
            s.rect(wx - 1.0, yy_ + 3.2, rr.uniform(2, 3.5), 1.1, c["win"], 'fill-opacity="0.3"')
    mclose(s)

    # ---- near bank (Oishi Park): diagonal rising to the right, flat ochre masses
    # A narrow bank (a third of the old slab) so the reflection keeps the lower frame: a pale wet edge, a
    # stone revetment line, reeds at the water and fallen maple leaves under the tree.
    BK = [(-10, 958), (300, 950), (700, 937), (1100, 920), (1400, 906), (1610, 896)]
    s.p(smooth_path(BK, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["bank"])
    band = [(-10, 985), (400, 978), (800, 962), (1200, 946), (1610, 932)]
    s.p(smooth_path(band, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["bank2"])
    band2 = [(-10, 1010), (500, 1004), (1000, 990), (1610, 970)]
    s.p(smooth_path(band2, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["bank3"])
    # g-details-b (ref-3/ref-5: dry autumn grass and reed litter on the bank): crayon lenses along the bank's
    # slope, dense on the sides, sparse and low-contrast in the calm centre
    import kit_photos as kp
    bkc = s.clip(smooth_path(BK, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z")
    s.add(f'<g clip-path="url(#{bkc})">')
    kp.turf_texture(s, -20, 150, 950, 1040, c["bank2"], 81, slope=-0.02, n=40, ln=(16, 40), th=(2.6, 4.4), grow=1.8)
    kp.turf_texture(s, -20, 150, 965, 1040, c["grass"], 82, slope=-0.02, n=22, ln=(12, 28), th=(2.2, 3.4), grow=1.6)
    kp.turf_texture(s, 1200, 1620, 900, 1040, c["bank2"], 83, slope=-0.04, n=40, ln=(16, 40), th=(2.6, 4.4), grow=1.8)
    kp.turf_texture(s, 1200, 1620, 915, 1040, c["grass"], 84, slope=-0.04, n=22, ln=(12, 28), th=(2.2, 3.4), grow=1.6)
    calm_b = {"noon": "#c09a56", "night": "#1a183c", "dusk": "#a05f48"}[mode]
    pass  # (calm centre texture dropped: it crossed the darker bank bands and busied the foot) kp.turf_texture(s, 200, 1180, 930, 1040, calm_b, 85, slope=-0.03, n=40, ln=(50, 130), th=(2.6, 4.2), grow=1.5)
    s.add("</g>")
    # g-details-b c4 (audit: the near strip is an empty flat ochre band): the calm centre gets low-contrast dry-grass
    # lenses clipped to the TOP ochre band only (the c3 try crossed the darker bands), long and sparse along the
    # bank's slope, in the bank's own next tone; the darker band below gets a few in its own next tone
    topband = s.clip(path(BK + band[::-1]))
    s.add(f'<g clip-path="url(#{topband})">')
    kp.turf_texture(s, 200, 1200, 925, 985, calm_b, 86, slope=-0.035, n=26, ln=(40, 110), th=(2.4, 3.6), grow=1.3)
    s.add("</g>")
    midband = s.clip(path(band + band2[::-1]))
    s.add(f'<g clip-path="url(#{midband})">')
    kp.turf_texture(s, 220, 1180, 950, 1005, c["bank3"] if mode != "night" else c["bank3"], 87, slope=-0.03, n=12,
                    ln=(50, 120), th=(2.2, 3.2), grow=1.2)
    s.add("</g>")
    # wet edge where bank meets water
    s.p(smooth_path([(x, y - 3) for x, y in BK], close=False)
        + " " + " ".join(f"L{x},{y + 1}" for x, y in reversed(BK)) + " Z", c["streak"],
        f'fill-opacity="{0.16 if mode == "night" else 0.55}"')

    def bank_y(x):
        for (xa, ya), (xb, yb) in zip(BK, BK[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / (xb - xa)
        return BK[-1][1]
    # reeds: short dark blades standing in the shallows, in three stands (c3 calm: balance +0.55, foot 0.111 -- half
    # the blades, wider; fewer larger fallen leaves; susuki clumps of fewer, thicker blades)
    # g-details-b (ref-4/ref-5: reed beds with buff feathery plumes on thin stems; ref-3: a stone-edged promenade):
    # a set-stone revetment at the water on both sides, reed beds in three stands, fallen maple leaves
    J = JI[mode]
    kj.revetment(s, [(-10, 956), (130, 953), (215, 951)], J["rev"], 1, light=LT, size=(9, 15))
    kj.revetment(s, [(1190, 917), (1400, 906), (1610, 896)], J["rev"], 2, light=LT, size=(8, 13))
    kj.reeds(s, 610, 700, lambda x: bank_y(x) + 2, 50, J["reeds"], 31, light=LT, n=9)
    kj.reeds(s, 1070, 1150, lambda x: bank_y(x) + 2, 42, J["reeds"], 32, light=LT, n=7)
    kj.reeds(s, 10, 120, lambda x: bank_y(x) + 2, 70, J["reeds"], 33, light=LT, n=14)
    rd = random.Random(31)
    # fallen maple leaves on the bank under the tree (g-details-b: palmate five-lobed leaves lying flat, foreshortened,
    # each with a short stem; not diamonds)
    fl_ = random.Random(33)
    for _ in range(12):
        fx = fl_.uniform(1190, 1400)
        fy = fl_.uniform(bank_y(fx) + 10, H)
        r = fl_.uniform(4.5, 7.5) * 1.3
        rot = fl_.uniform(0, 6.28)
        pts = []
        for q in range(10):
            a = rot + q * math.pi / 5
            rad = r if q % 2 == 0 else r * 0.45
            pts.append((fx + math.cos(a) * rad, fy + math.sin(a) * rad * 0.55))
        col = c["leaf"][fl_.randrange(4)]
        s.p(path([(fx, fy), (fx + math.cos(rot + math.pi) * r * 1.2, fy + math.sin(rot + math.pi) * r * 0.66),
                  (fx + math.cos(rot + math.pi) * r * 1.2 + 0.9, fy + math.sin(rot + math.pi) * r * 0.66 + 0.9)]), c["trunk"])
        s.p(path(pts), col)

    # silver grass (susuki) clumps: thin curved blades and plumes
    def susuki(bx, by, n, hgt, seed):
        g = random.Random(seed)
        for _ in range(n):
            a = g.uniform(-0.5, 0.6)
            h = hgt * g.uniform(0.7, 1.1)
            tx, ty = bx + math.sin(a) * h, by - math.cos(a) * h
            cx_, cy_ = bx + math.sin(a) * h * 0.3, by - h * 0.6
            s.add(f'<path d="M{bx + g.uniform(-8, 8):.1f},{by} Q{cx_:.1f},{cy_:.1f} {tx:.1f},{ty:.1f}" stroke="{c["grass"]}" stroke-width="2.2" fill="none" stroke-linecap="round"/>')
            # plume: a drooping teardrop, sized with its clump (c6: sizes by distance, not one clip-art size)
            k = math.sqrt(hgt / 110.0)
            # c18: a slimmer plume hanging outward and down from the tip (the fat teardrops read as petals)
            side = 1 if math.sin(a + 0.6) >= 0 else -1
            s.p(smooth_path([(tx, ty), (tx + side * 6 * k, ty + 3 * k), (tx + side * 9 * k, ty + 17 * k),
                             (tx + side * 2.5 * k, ty + 8 * k)]), c["plume"])
    # g-details-b: susuki clumps as filled arching blades + split drooping plumes (ref-4), and Oishi Park's kochia
    # bushes, crimson in autumn (notes: kochia turn crimson in October), on the left bank
    for (kx, kr_) in [(150, 22), (182, 14), (95, 17), (40, 13)]:
        kj.kochia(s, kx, bank_y(kx) + 14 + (kx % 7), kr_, J["kochia"], kx, light=LT)
    kj.susuki(s, 110, 1012, 185, J["susuki"], 1, light=LT, n=10)     # nearest, at the frame's foot
    kj.susuki(s, 214, 968, 92, J["susuki"], 2, light=LT, n=4)
    kj.susuki(s, 900, 958, 58, J["susuki"], 3, light=LT, n=3)        # farther along the bank
    kj.susuki(s, 1060, 952, 40, J["susuki"], 4, light=LT, n=3)

    # ---- eve c1 (culture at a glance): a vermilion five-storey pagoda among the trees of the left shore village,
    # two wooden rowboats on Kawaguchiko, and a vermilion torii standing in the shallows (bigger than true)
    verm = {"noon": "#c8402a", "night": "#3a2448", "dusk": "#b04a40"}[mode]
    verm2 = {"noon": "#8e2a1e", "night": "#261838", "dusk": "#7a3036"}[mode]
    dark = {"noon": "#3a3030", "night": "#0c0b24", "dusk": "#2a2236"}[mode]
    px0, pyb = 268, 690
    # g-details-b (Chureito pagoda, Arakurayama: five storeys, vermilion bays under grey-tiled upturned eaves,
    # the sorin spire): drawn from the photos with the kit, seated among autumn maples and two temple halls
    for (dx, dy, h_) in [(-34, 6, 26), (30, 7, 28), (52, 6, 20), (-56, 6, 18)]:
        kj.maple(s, px0 + dx, pyb + dy, h_, J["maple_far"], 400 + dx, light=LT)
    kj.pagoda(s, px0, pyb + 2, 92, J["pagoda"], 1, light=LT)
    for (dx, w_) in [(-50, 20), (58, 17)]:
        kj.house_jp(s, px0 + dx, pyb + 6, w_, J["house"], 500 + dx, light=LT)
    for (dx, h_) in [(-20, 16), (18, 15)]:
        kj.maple(s, px0 + dx, pyb + 8, h_, J["maple_far"], 450 + dx, light=LT)
    # rowboats (hull, gunwale, oars, an oarsman in a hat) and a swan boat, each with a short dim reflection
    for (bx_, by_, bw, flip) in [(905, 800, 66, 1), (1040, 772, 45, -1)]:
        mopen(s, f"rowboat-{bx_}", "boats")
        s.p(path([(bx_ - bw / 2, by_ + 1), (bx_ + bw * 0.4, by_ + 1), (bx_ + bw * 0.45, by_ + 5), (bx_ - bw * 0.45, by_ + 5)]),
            dark, 'fill-opacity="0.25"')
        if bx_ == 1040:   # c4: the farther boat is a different type (no copy of the near rowboat)
            kj.angler_boat(s, bx_, by_, bw * 0.9, J["boat"], bx_, flip=flip)
        else:
            kj.rowboat(s, bx_, by_, bw, J["boat"], bx_, flip=flip)
        mclose(s)
    mopen(s, "swan-boat", "boats")
    s.p(path([(588, 762), (628, 762), (624, 766), (592, 766)]), dark, 'fill-opacity="0.2"')
    kj.swan_boat(s, 608, 761, 34, J["swan"], flip=-1)
    mclose(s)
    # torii in the shallows (kit: round pillars lit/shaded, kamaki feet, nuki, upturned kasagi), with a dim
    # broken reflection
    tx0, tyb = 730, 902
    s.add(f'<g transform="translate(0,{1.3 * tyb + 3:.1f}) scale(1,-0.3)" opacity="0.3">')
    kj.torii(s, tx0, tyb, 104, J["torii"], light=LT)
    s.add("</g>")
    kj.torii(s, tx0, tyb, 104, J["torii"], light=LT)

    # ---- stone lantern (night: lit) on the bank
    # g-details-b c4 (audit: the lantern stood in the calm bottom-centre strip): moved onto the left bank,
    # in front of the kochia, just outside the strip
    lx, ly = 196, 992
    if mode == "night":
        # c18: a soft falloff (three stops, smaller) so the glow is light, not a translucent disc with an edge
        with galib.mark(s, "lantern-glow", "lights"):  # c2: stepped crisp rings (no soft glow)
            galib.glow(s, lx, ly - 76, 58, "#ffc56a", 0.34, steps=3)
        # a warm pool of light on the bank under the lantern (flattened radial falloff, no edge)
        s.add(f'<g transform="translate({lx},{ly + 2}) scale(1,0.16) translate({-lx},{-(ly + 2)})">')
        galib.glow(s, lx, ly + 2, 84, "#ffc56a", 0.27, steps=3)
        s.add("</g>")
    LI = dict(J["lantern"], fire=("#ffcf6a" if mode == "night" else ("#ffcf8a" if mode == "dusk" else J["lantern"]["deep"])))
    kj.lantern(s, lx, ly, 120, LI, 3, light=LT, lit=(mode != "noon"))

    # ---- Japanese maple framing the right edge (deciduous, never evergreen here). c4: scaled to 0.46 about a
    # point past the bottom-right corner so it is cut by the frame edge and stays a low corner accent (lead review
    # c3: at 0.62 it still competed with the cone on the wallpaper).
    # c6 (reviewers: frame edges cut trees): the whole small maple (0.36) now stands inside the frame at the bottom
    # right, its crown low over the bank so it never competes with the cone
    # g-details-b (ref-3, Momiji corridor): redrawn with the kit: forked dark trunk, level branches, a broad crown
    # of many drooping scarlet sprays (shade under, lit sprays toward the sun, pointed leaf tips at the lower edge)
    kj.maple(s, 1300, H + 10, 360, J["maple"], 7, light=LT)
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "fuji", "dusk", frame=(1.15, 750))  # eve c1: summit to ~56% of the width
    print("mean s", sum(t) / len(t))
