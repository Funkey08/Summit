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
        leaf=["#2e2648", "#251e3e", "#3a2e54", "#1a1532"], trunk="#120a1c", light="right"),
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
        susuki=dict(blade="#1c1a40", blade2="#100e2c", stem="#2c2a58", plume="#6e6ca2", plume2="#48467e", ground_sh="#0e0c26"),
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


import fuji_anim as FA  # noqa: E402  (rebuild: launch, jetty, corner maple, falling leaves)
import matterhorn_anim as MA  # noqa: E402  (smoke ribbon, ripples, stones: the standard's own motions)
import kit_photos as kp  # noqa: E402

# ---- rebuild to the Matterhorn standard (art/golden-age-fuji): animation hooks read by the app exporter
# ANIM[mark] = phase u in [0, 1) for the frame-animated marks (u = 0 is the still); FRAMES[name] = (frames, fps).
# LOOP is 72 s so the sightseeing launch can cross the right part of the lake at a dignified pace; every other
# period divides it.
LOOP = 72.0
FRAME = (1.15, 750)
ANIM = {}
PROBE = set()
FRAMES = {"bath-steam": (24, 10)}
SUSUKI = [(70, 984, 176, 10, 1), (280, 952, 80, 5, 2)]          # (x, y, height, plumes, seed): the left corner
for _x, _y, _h, _n, _sd in SUSUKI:
    FRAMES[f"susuki-{_sd}"] = (24, 10)
# maple leaves drifting down from the corner maple: (x0, y0, x1, y1, phase at the still, radius)
# (two of the four are between falls in the still, so the still shows only two leaves, near the tree)
LEAVES = [(1262, 790, 1212, 944, 0.42, 5.2), (1318, 796, 1350, 952, 0.28, 4.6), (1240, 786, 1164, 934, 0.0, 4.8),
          (1366, 792, 1304, 962, 0.86, 5.0)]
LEAF_END_Y = 1000.0     # below the view's bottom edge (989): a leaf leaves the picture instead of vanishing
# lenses of light on the open lake (x, y, length): below the reflections, longer toward the viewer
RIPPLES = [(332, 742, 30), (566, 756, 40), (760, 738, 26), (980, 760, 34), (452, 800, 52), (704, 818, 46),
           (1010, 806, 38), (560, 872, 60), (880, 902, 50), (320, 900, 56)]
MOTION = {f"lake-ripple-{k}": {"type": "bob", "ax": (7, 10, 6, 9, 12, 8, 11, 7, 13, 10)[k], "ay": 0,
                               "period": (7.2, 3.6, 7.2, 7.2, 3.6, 7.2, 7.2, 3.6, 7.2, 7.2)[k],
                               "phase": round((k * 0.37) % 1, 3)} for k in range(len(RIPPLES))}
MOTION["town-lights"] = {"type": "twinkle", "period": 3.6, "min": 0.72, "max": 1.0}
MOTION["pagoda-lights"] = {"type": "twinkle", "period": 7.2, "min": 0.75, "max": 1.0}
# the sightseeing launch: slips out from behind the islet (Unoshima) and leaves the view at the right edge
# (x 1391 = 1600 / 1.15), passing under the corner maple's crown and behind its trunk
ISLET_Y = 799.0
BOAT_Y = 791.0
BOAT_STILL = (1100.0, BOAT_Y)
VEHICLES = {"launch": {"still": BOAT_STILL, "start": (950.0, BOAT_Y), "end": (1480.0, BOAT_Y), "period": LOOP,
                       "mirror_y": None}}


def mirror_tint(mode):
    return (PAL[mode]["lake_tint"], PAL[mode]["lake_a"])


TAU = 2 * math.pi


def leaf_path(k, n=24):
    """The k-th falling leaf's swaying path from inside the maple's crown to below the bottom edge."""
    x0, y0, x1, y1, ph, r = LEAVES[k]
    xe = x0 + (x1 - x0) * (LEAF_END_Y - y0) / (y1 - y0)
    return [(x0 + (xe - x0) * t + 18.0 * math.sin(TAU * 2 * t + ph * 5), y0 + (LEAF_END_Y - y0) * t)
            for t in (i / n for i in range(n + 1))]


def path_at(pts, u):
    """Point at arc-length fraction u of a polyline (the app's path maths)."""
    segs = [(a, b, math.hypot(b[0] - a[0], b[1] - a[1])) for a, b in zip(pts, pts[1:])]
    s_ = u * sum(L for _, _, L in segs)
    for a, b, L in segs:
        if s_ <= L:
            f = s_ / L if L else 0.0
            return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
        s_ -= L
    return pts[-1]


# the falling leaves are movers on a path (each a 12-frame turn-over at 8 fps, falling for 6 s): the app slides the
# small leaf sprite along its path instead of storing 48 full-height frames per leaf
for _k, _lf in enumerate(LEAVES):
    VEHICLES[f"maple-leaf-{_k}"] = {"still": path_at(leaf_path(_k), _lf[4]), "points": leaf_path(_k),
                                    "phase": _lf[4], "period": 6.0, "frames": (12, 8), "on_top": True,
                                    "mirror_y": None}
_mixc = FA._mix

# inks of the new parts, per time of day
NEW = {
    "noon": dict(hill="#2c4a40", hill_lit="#3c5e4a", hill_sh="#213a36", hill_deep="#1a2e2e", hill_top="#4a6a4e",
                 terrace="#6e7648", terrace2="#58613c", knoll="#2a463f", knoll_lit="#46664e",
                 trees="#2f4c44", trees_lit="#4c6a50", path="#e2d2a8", path_edge="#b8975a",
                 jetty=dict(deck="#7a5a40", deck_lit="#a8845c", post="#3e2c24"),
                 gold=dict(shade="#b07a1e", mid="#d8a22c", lit="#f2c84a"),
                 reed=dict(body="#a8844a", body2="#86663a", lit="#cdb27a", plume="#efe2c2"),
                 stone=dict(lit="#b4ae9c", shade="#7e786a"), steam=("#e8e4dc", "#fbf8f2"), bird="#1e1c26"),
    "night": dict(hill="#0e1232", hill_lit="#151a40", hill_sh="#0b0e2a", hill_deep="#080a22", hill_top="#1a2048",
                  terrace="#161a40", terrace2="#11143a", knoll="#12163a", knoll_lit="#181c44",
                  trees="#0f1336", trees_lit="#171c44", path="#2a2a52", path_edge="#1a1a40",
                  jetty=dict(deck="#1c1a3a", deck_lit="#2a2850", post="#0b0b20"),
                  gold=dict(shade="#1e1a36", mid="#2e2846", lit="#463c5e"),
                  reed=dict(body="#1c1a40", body2="#141234", lit="#2c2a58", plume="#6a6a9e"),
                  stone=dict(lit="#3a3868", shade="#22204a"), steam=("#4e5288", "#6a70aa"), bird="#0b0b20"),
}
NEW["dusk"] = dict(NEW["noon"], hill="#3a3458", hill_lit="#4a4064", hill_sh="#2e2a4c", hill_deep="#241f40",
                   hill_top="#5a4a6a", terrace="#7a5a5a", terrace2="#60464e", knoll="#3e3a5e", knoll_lit="#544868",
                   trees="#3a3658", trees_lit="#5a4a68", path="#d8a890", path_edge="#9a6a5a",
                   steam=("#e8d0d0", "#fff1e6"))
MAPLE_BIG = {
    "noon": dict(trunk="#3a2622", bark="#62463a", shade="#8e2620", mid="#bc3824", lit="#de602c", ground_sh="#8a6a36"),
    "night": dict(trunk="#0e0a1c", bark="#241c3c", shade="#1a1030", mid="#2c1e44", lit="#46345e", ground_sh="#0e0c26"),
    "dusk": dict(trunk="#2e1d22", bark="#4e3238", shade="#8a2a2a", mid="#c04a3a", lit="#ec7a4a", ground_sh="#6a3e3a"),
}


def build(mode, W, H):
    c = PAL[mode]
    N = NEW[mode]
    J = JI[mode]
    s = Svg(W, H)
    WATER = 708.0
    LT = -1 if c["light"] == "left" else 1
    night = mode == "night"

    # ---- sky (smooth gradient, as on Broders' PLM skies)
    s.rect(0, 0, W, WATER + 2, s.vgrad(c["sky"], 0, WATER))
    if night:
        moon = (1141, 217)
        with galib.mark(s, "stars", "stars"):
            stars(s, random.Random(11), 230, 560, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70
                  or (x < 556 and y < 410 and int(x * 7 + y * 13) % 4 != 0))
        galib.glow(s, *moon, 112, "#c9c3ef", 0.3, steps=3)
        s.circle(*moon, 46, "#fbf3d6")

    mark = s.mark()
    # ---- Fuji: the true ridge from the DEM, lifted 1.13x about the waterline (refs 1-3: upper slopes 33-35 deg)
    s.add(f'<g transform="translate(0,{WATER}) scale(1,1.13) translate(0,{-WATER})">')
    ridge = list(PEAK["layers"][2]["ridge"])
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
    # the crater rim: a short flat top with small bumps (crater peaks), Kengamine a touch higher on the right
    rim = [(736, 276.0), (748, 272.6), (758, 273.4), (767, 271.4), (777, 272.8), (788, 271.0), (797, 269.6),
           (806, 271.2), (815, 273.6), (826, 281.0)]
    pts = [p for p in pts if p[0] < 730] + rim + [p for p in pts if p[0] > 835]
    sy = min(y for _, y in pts)
    sx = 800.0

    def cone_x(yq, side):
        """x of the cone's skyline at height yq (pre-lift units) on the left (side < 0) or right side."""
        best = None
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            if (ya - yq) * (yb - yq) <= 0 and ya != yb:
                xx = xa + (xb - xa) * (yq - ya) / (yb - ya)
                if side < 0 and xx < sx and (best is None or xx > best):
                    best = xx
                if side > 0 and xx > sx and (best is None or xx < best):
                    best = xx
        return best if best is not None else (0.0 if side < 0 else 1600.0)

    cone = path(pts + [(1600, WATER + 6), (0, WATER + 6)])
    cid = s.clip(cone)
    s.add(f'<g clip-path="url(#{cid})">')
    s.p(cone, c["mid"])
    # two calm faces: the lit (west-lit at noon: left) flank and the shade flank, split on a ridge a little right
    # of the summit that bends gently down the cone (no zigzag)
    # the snow line's tongues are placed first, so the lit/shade ridge can come down through a rock gap between
    # two tongues (a ridge splitting a tongue left a thin white sliver that read as an icicle)
    yb0 = 440.0

    def ybase(x):
        return yb0 + 7 * math.sin(x / 83.0 + 0.6) + 3 * math.sin(x / 29.0)
    sxl, sxr = cone_x(yb0 + 6, -1) + 16, cone_x(yb0 + 6, 1) - 16
    NT = 9
    rt = random.Random(4)
    wts = [rt.uniform(0.7, 1.45) for _ in range(NT)]
    tot = sum(wts)
    tongues = []
    acc = sxl
    for i in range(NT):
        slot = (sxr - sxl) * wts[i] / tot
        cxt = acc + slot * rt.uniform(0.42, 0.58)
        acc += slot
        u = (cxt - sx) / ((sxr - sxl) / 2)
        wt = slot * (rt.uniform(0.58, 0.68) if i in (3, 5, 6) else rt.uniform(0.42, 0.62))
        # three long tongues down the big gullies near the middle, the rest short and uneven (no even rhythm)
        long_ = i in (3, 5, 6)
        Lt = (24 + 20 * max(0.0, 1 - abs(u))) * rt.uniform(0.85, 1.15) if long_ else rt.uniform(8, 20)
        tongues.append((cxt, wt, Lt))
    gaps = [((a[0] + a[1] / 2) + (b[0] - b[1] / 2)) / 2 for a, b in zip(tongues, tongues[1:])]
    gx_ = min(gaps, key=lambda g: abs(g - (sx + 80)))
    # the ridge slants down to the right from just right of the summit to that gap (a vertical split read as two
    # pasted halves)
    arete = [(sx + 18, sy - 8), (sx + 18 + (gx_ - sx - 18) * 0.3, sy + 50), (gx_ - 6, yb0 - 40), (gx_ + 2, yb0 + 4),
             (gx_ + 24, yb0 + 60), (max(sx + 112, gx_ + 40), sy + 330), (max(sx + 150, gx_ + 70), sy + 420),
             (max(sx + 200, gx_ + 110), WATER + 10)]
    left_face = path([(-10, sy - 8)] + arete + [(-10, WATER + 10)])
    right_face = path(arete + [(1610, WATER + 10), (1610, sy - 8)])
    lit_left = c["light"] == "left"
    s.p(left_face, c["lit"] if lit_left else c["shade"])
    s.p(right_face, c["shade"] if lit_left else c["lit"])
    # lower cone: five long radial ridge planes that taper downward and end in the forest skirt (on the lit face
    # each is a ridge's shaded side, on the shade face a ridge's lit side), all in the one mid ink
    # each ridge plane continues one of the rock ribs between the snow tongues down the cone
    Y_TOP, Y_END = 446.0, 664.0
    gl_ = [g for g in gaps if g < gx_ - 1]
    gr_ = [g for g in gaps if g > gx_ + 1]
    pick = lambda arr, f: arr[min(len(arr) - 1, int(f * len(arr)))]
    ridges = [(pick(gl_, 0.2), 84, 1), (pick(gl_, 0.7), 100, 1), (pick(gr_, 0.25), 96, -1), (pick(gr_, 0.8), 80, -1)]
    for (xt, w0, side) in ridges:
        d = (xt - sx) / (Y_TOP - sy)
        crest, other = [], []
        for k in range(11):
            t = k / 10
            yy = Y_TOP - 24 + (Y_END - Y_TOP + 24) * t
            xx = sx + d * (yy - sy) + (xt - sx) * 0.3 * t * t
            # lead pass: a spur starts narrow under its rock rib and broadens down the cone, ending blunt in the
            # forest (planes wide at the top and pointed below read as spotlight beams)
            ww = w0 * (0.16 + 0.62 * t ** 0.85) + 1.5
            crest.append((xx, yy))
            other.append((xx + side * ww * (1 if lit_left else -1), yy - ww * 0.18))
        on_lit_r = (side > 0) == lit_left
        # lead pass: on the shade face the spur is a darker groove (a paler streak there read as a light beam)
        ink_ = _mixc(c["lit"], c["mid"], 0.5) if on_lit_r else _mixc(c["shade"], c["forest"], 0.22)
        s.p(path(crest + other[::-1]), ink_)
    # ---- the snow cap: two big planes (lit and pale lavender shade, split on the ridge), its lower edge a run of
    # angular blunt tongues down the gullies (longest near the middle) with broad rock between them
    yb0 = 440.0
    edge = [(1300, ybase(1300))]
    rev = list(reversed(tongues))
    for j, (cxt, wt, Lt) in enumerate(rev):           # right to left
        yb = ybase(cxt)
        # lead pass: each tongue runs down its gully, i.e. along the cone's generator through its root (gullies
        # radiate from the summit, so the flank tongues lean outward), narrowing to a blunt rounded foot; vertical
        # tongues side by side read as a battlement
        d = (cxt - sx) / max(60.0, yb - sy) * 0.85
        wf = wt * rt.uniform(0.5, 0.62)
        edge += [(cxt + wt / 2, yb), (cxt + wt * 0.4 + d * Lt * 0.5, yb + Lt * 0.5),
                 (cxt + wf / 2 + d * Lt * 0.92, yb + Lt * 0.9), (cxt + wf * 0.12 + d * Lt, yb + Lt + 1.2),
                 (cxt - wf * 0.3 + d * Lt * 0.98, yb + Lt * 0.97), (cxt - wf / 2 + d * Lt * 0.86, yb + Lt * 0.8),
                 (cxt - wt * 0.42 + d * Lt * 0.42, yb + Lt * 0.4), (cxt - wt / 2, yb)]
        if j + 1 < len(rev):
            # the rock rib between this tongue and the next cuts up into the cap: an asymmetric notch (long gentle
            # side, short steep side), its height varied, never a flat battlement
            nx_ = rev[j + 1][0] + rev[j + 1][1] / 2
            gx0 = cxt - wt / 2
            peak = rt.uniform(0.3, 0.7)
            px_ = gx0 + (nx_ - gx0) * peak
            edge += [(px_, ybase(px_) - rt.uniform(5, 13))]
    edge += [(300, ybase(300))]
    snow = path([(1300, -10)] + edge + [(300, -10)])
    s.p(snow, c["snow_mid"])
    sl = s.clip(left_face)
    sr = s.clip(right_face)
    s.add(f'<g clip-path="url(#{sl})"><path d="{snow}" fill="{c["snow_lit"] if lit_left else c["snow_shade"]}"/></g>')
    s.add(f'<g clip-path="url(#{sr})"><path d="{snow}" fill="{c["snow_shade"] if lit_left else c["snow_lit"]}"/></g>')
    # inside the snow: four broad, long, low-contrast gully planes (narrow under the rim, widening to a blunt foot
    # that runs into one of the longer tongues)
    # inside the snow: on the shade face two or three broad, long, low-contrast gully planes (narrow under the rim,
    # widening to a blunt foot that runs into a tongue); on the lit face one broad shallow plane down the west
    # shoulder (a lit-face gully read as a hanging post)
    snowclip = s.clip(snow)
    s.add(f'<g clip-path="url(#{snowclip})">')
    lit_plane = [(sx - 72, sy + 34), (sx - 58, sy + 56), (sx - 120, yb0 + 10), (sx - 160, yb0 + 70), (sx - 290, yb0 + 70),
                 (sx - 170, sy + 100)]
    if not lit_left:
        lit_plane = [(2 * sx + 40 - x, y) for x, y in lit_plane]
    s.p(path(lit_plane), _mixc(c["snow_lit"], c["snow_mid"], 0.5))
    shade_side = [i for i in range(NT) if (tongues[i][0] > gx_) == lit_left]
    longest = sorted(shade_side, key=lambda i: -tongues[i][2])[:3]
    s.add(f'<g clip-path="url(#{sr if lit_left else sl})">')
    for j, i in enumerate(sorted(longest)):
        cxt, wt, Lt = tongues[i]
        yb = ybase(cxt)
        lean = (cxt - sx) * 0.24 * Lt / 100
        x_top = sx + 18 + (cxt - sx - 18) * 0.18
        y_top = sy + 24 + 14 * (j % 2)
        x_ft, y_ft = cxt + lean * 0.8, yb + Lt * 0.75
        wb = wt * 0.8
        xm, ym = x_top + (x_ft - x_top) * 0.5, y_top + (y_ft - y_top) * 0.5
        ink = _mixc(c["snow_shade"], c["shade"], 0.12)    # the gullies lie on the shade face, a step darker
        s.p(path([(x_top, y_top), (xm + wb * 0.3, ym), (x_ft + wb * 0.5, y_ft),
                  (x_ft - wb * 0.45, y_ft + 3), (xm - wb * 0.24, ym)]), ink)
    s.add("</g>")
    s.add("</g>")
    s.add("</g>")
    s.add("</g>")

    # ---- one long flank cloud belt (Fuji's ~2,000 m belt) on the shade flank: it runs off the right edge and
    # its left end tapers out on the cone; its foot lies behind the forest skirt
    # ---- (no flank cloud: a belt lying across the cone read as a floating snow mound; the calm sky reads cleaner)
    CLOUD = False
    if CLOUD:
        with galib.mark(s, "flank-cloud", "clouds"):
            cloud_mass(s, 1290, 606, 640, 34, 21, c["cloud"], c["cloud_under"], light=LT, aspect=1.9, lobes_n=7)

    # ---- the forest skirt: two crisp banks of rounded crowns (body + lit top edge), darker toward the shore
    def crown_bank(base, wr, hr, body, lit, seed, x0=-20, x1=1640, bottom=WATER + 6):
        g = random.Random(seed)
        crowns = []
        x = x0 - g.uniform(0, wr[0])
        while x < x1:
            w = g.uniform(*wr)
            hh = w * g.uniform(*hr)
            yb = base(x + w / 2)
            crowns.append((x, w, hh, yb))
            x += w * g.uniform(0.62, 0.86)
        top = []
        for (x, w, hh, yb) in crowns:
            top += [(x, yb), (x + w * 0.22, yb - hh * 0.86), (x + w * 0.58, yb - hh), (x + w, yb - hh * 0.1)]
        s.p(smooth_path(top + [(x1 + 20, bottom), (x0 - 20, bottom)]), body)
        # lead pass: lit caps only on the crowns that stand above their neighbours (a cap on every bump read as a
        # row of wave crests)
        tops = [yb - hh for (x, w, hh, yb) in crowns]
        for i_, (x, w, hh, yb) in enumerate(crowns):
            nb_ = [tops[j] for j in (i_ - 1, i_ + 1) if 0 <= j < len(tops)]
            if nb_ and tops[i_] > min(nb_) - 2:
                continue
            if lit_left:
                cap = [(x + w * 0.08, yb - hh * 0.42), (x + w * 0.22, yb - hh * 0.86), (x + w * 0.56, yb - hh),
                       (x + w * 0.58, yb - hh + 3.2), (x + w * 0.24, yb - hh * 0.86 + 3.4), (x + w * 0.14, yb - hh * 0.38)]
            else:
                cap = [(x + w * 0.92, yb - hh * 0.3), (x + w * 0.84, yb - hh * 0.62), (x + w * 0.58, yb - hh),
                       (x + w * 0.56, yb - hh + 3.2), (x + w * 0.8, yb - hh * 0.6 + 3.4), (x + w * 0.86, yb - hh * 0.26)]
            s.p(smooth_path(cap), lit)
        return crowns
    f_lit = _mixc(c["forest"], c["lit"], 0.32)
    f2_lit = _mixc(c["forest2"], c["forest"], 0.75)
    crown_bank(lambda x: 616 + 10 * math.sin(x / 230.0 + 1) + 4 * math.sin(x / 71.0), (26, 96), (0.26, 0.44),
               c["forest"], f_lit, 71)
    crown_bank(lambda x: 652 + 6 * math.sin(x / 170.0 + 2) + 2 * math.sin(x / 47.0), (34, 110), (0.22, 0.38),
               c["forest2"], f2_lit, 72)

    # ---- far shore (Kodachi / Funatsu): a long low bank with one quiet tree line and one low wooded knoll
    shore = ridge_pts(PEAK["layers"][3]["ridge"], ymap, tol=2.0)
    shore = [(x, min(max(y, WATER - 30 + 0.6 * (y - 657)), WATER - 8)) for x, y in shore]
    s.p(path(shore + [(1600, WATER + 2), (0, WATER + 2)]), c["shore2"])
    # the knoll (left of centre, under the cone's foot), a rounded wooded hump
    kn_top = [(x, WATER - 8 - 22 * math.sin(math.pi * (x - 600) / 300) ** 1.3) for x in range(600, 901, 12)]
    crown_bank(lambda x: WATER - 8 - 34 * max(0.0, math.sin(math.pi * min(1, max(0, (x - 600) / 300)))) ** 1.3,
               (22, 40), (0.3, 0.45), N["knoll"], N["knoll_lit"], 73, x0=600, x1=900)
    crown_bank(lambda x: WATER - 6 + 2 * math.sin(x / 37.0), (16, 30), (0.28, 0.42), N["trees"],
               _mixc(N["trees"], N["trees_lit"], 0.5), 74, x0=380, x1=1640)
    s.p(path([(0, WATER - 4)] + [(x, WATER - 4 + 1.2 * math.sin(x / 9)) for x in range(0, 1601, 16)]
             + [(1600, WATER + 2), (0, WATER + 2)]), c["shore"])

    # ---- the life cluster at the cone's left foot: Arakurayama (the dark wooded framing hill) with the Chureito
    # pagoda on its shoulder among scarlet maples, and at its foot a small lakeside town with a bath-house, a torii
    # at the water's edge and a jetty (drawn after the lake)
    hill_sky = [(-20, 466), (30, 458), (88, 466), (140, 492), (184, 528), (214, 548), (262, 556), (300, 568),
                (338, 596), (380, 636), (420, 676), (452, 700), (470, WATER + 2)]
    hd = smooth_path(hill_sky + [(-20, WATER + 2)])
    s.p(hd, N["hill"])
    hc = s.clip(hd)
    s.add(f'<g clip-path="url(#{hc})">')
    # big planes: the sunlit upper slope, the shaded east-facing lower slope toward the town
    s.p(path([(-20, 440), (60, 440), (150, 500), (200, 560), (120, 600), (40, 640), (-20, 660)]),
        N["hill_lit"] if lit_left else N["hill_sh"])
    s.p(path([(262, 556), (340, 590), (470, 700), (470, WATER + 4), (250, WATER + 4), (300, 640)]),
        N["hill_sh"] if lit_left else N["hill_lit"])
    # two contour banks of crowns across the hill (it reads as wooded, never as a speck field)
    crown_bank(lambda x: 548 + 0.32 * x, (26, 48), (0.3, 0.44), N["hill"], N["hill"], 75,
               x0=-20, x1=260, bottom=WATER + 6)
    crown_bank(lambda x: 618 + 0.22 * x, (30, 56), (0.28, 0.42), N["hill_deep"], N["hill_deep"], 76,
               x0=-20, x1=300, bottom=WATER + 6)
    s.add("</g>")
    # the crowned skyline: crown bumps sitting on the hill's top edge (lit cap on the sun side)
    g_ = random.Random(77)
    x_ = -20.0
    while x_ < 440:
        w_ = g_.uniform(26, 46)
        k_ = min(range(len(hill_sky) - 1), key=lambda i: abs(hill_sky[i][0] - (x_ + w_ / 2)))
        (ax, ay), (bx, by) = hill_sky[k_], hill_sky[k_ + 1]
        yb_ = ay + (by - ay) * max(0.0, min(1.0, (x_ + w_ / 2 - ax) / max(1e-6, bx - ax))) + 6
        if 196 < x_ + w_ / 2 < 286:          # the shoulder stays clear for the pagoda terrace
            x_ += w_ * 0.8
            continue
        hh_ = w_ * g_.uniform(0.32, 0.44)
        s.p(smooth_path([(x_, yb_ + 4), (x_ + w_ * 0.2, yb_ - hh_ * 0.85), (x_ + w_ * 0.58, yb_ - hh_), (x_ + w_, yb_ + 4)]), N["hill"])
        s.p(smooth_path([(x_ + w_ * 0.08, yb_ - hh_ * 0.4), (x_ + w_ * 0.2, yb_ - hh_ * 0.85), (x_ + w_ * 0.56, yb_ - hh_),
                         (x_ + w_ * 0.55, yb_ - hh_ + 3.2), (x_ + w_ * 0.22, yb_ - hh_ * 0.85 + 3.4)]), N["hill_top"])
        x_ += w_ * g_.uniform(0.7, 0.9)
    # the pagoda's terrace: a low dark stone platform set into the shoulder (a pale plinth read as placed on top)
    PX, PY = 240.0, 556.0
    s.p(path([(PX - 28, PY + 6), (PX - 25, PY - 1), (PX + 25, PY - 1), (PX + 30, PY + 6), (PX + 30, PY + 10), (PX - 28, PY + 10)]),
        _mixc(N["stone"]["shade"], N["hill"], 0.45))
    s.p(path([(PX - 25, PY - 1), (PX + 25, PY - 1), (PX + 27, PY + 1.5), (PX - 27, PY + 1.5)]),
        _mixc(N["stone"]["lit"], N["hill"], 0.35))
    MB = MAPLE_BIG[mode]
    MBh = dict(MB, ground_sh=N["hill_deep"])      # maples on the hill cast their shadow on the hill's own green

    def small_maple(x, y, h, sd, lobes=None, ink=None):
        FA.big_maple(s, x, y, h, ink or MB, sd, light=LT, lobes=lobes or FA.SMALL_MAPLE)
    small_maple(PX - 42, PY + 9, 40, 31, ink=MBh)
    kj.pagoda(s, PX, PY - 1, 112, J["pagoda"], 1, light=LT)
    small_maple(PX + 46, PY + 13, 54, 32, lobes=FA.SMALL_MAPLE_B, ink=MBh)
    small_maple(PX + 86, PY + 42, 34, 33, ink=MBh)
    # the town terrace at the hill's foot, then houses at three depths, trees mostly behind, one in front
    ter = [(-20, WATER + 2), (-20, 702), (90, 700), (170, 694), (224, 686), (262, 676), (318, 666), (380, 668), (430, 680),
           (468, 696), (486, WATER + 2)]
    td = smooth_path(ter)
    s.p(td, N["terrace"])
    tcl = s.clip(td)
    s.add(f'<g clip-path="url(#{tcl})">')
    s.p(smooth_path([(-20, WATER + 4), (-20, 704), (140, 702), (240, 698), (330, 694), (420, 698), (490, WATER + 4)]), N["terrace2"])
    s.add("</g>")
    # trees behind the houses: two dark rounded crowns, a golden ginkgo, a scarlet maple
    for (tx, ty, rw, ink, lit) in [(286, 668, 15, N["trees"], N["trees_lit"]), (414, 672, 13, N["trees"], N["trees_lit"])]:
        s.p(smooth_path([(tx - rw, ty + 4), (tx - rw * 0.85, ty - rw * 0.6), (tx, ty - rw * 1.05), (tx + rw * 0.85, ty - rw * 0.6),
                         (tx + rw, ty + 4)]), ink)
        s.p(smooth_path([(tx - rw * 0.7, ty - rw * 0.45), (tx - rw * 0.3, ty - rw * 0.95), (tx + rw * 0.2, ty - rw * 1.0),
                         (tx - rw * 0.2, ty - rw * 0.7)]), lit)
    MBt = dict(MB, ground_sh=N["terrace2"])
    small_maple(350, 670, 30, 34, ink=MBt)
    HOUSE = J["house"]
    # a few walls of dark weathered timber and one blue-grey roof among the pale plaster houses (no copied boxes)
    TIMBER = {"noon": dict(wall="#8a6a50", wall2="#634a3a"), "night": dict(wall="#24224a", wall2="#1a1a3c"),
              "dusk": dict(wall="#8a6470", wall2="#5e4458")}[mode]
    BLUEROOF = {"noon": dict(roof="#4c5a70", roof_lit="#7a8aa2"), "night": dict(roof="#161a40", roof_lit="#2a3064"),
                "dusk": dict(roof="#40406a", roof_lit="#6a6a90")}[mode]
    HV = {3: dict(HOUSE, **TIMBER), 5: dict(HOUSE, **TIMBER), 2: dict(HOUSE, **BLUEROOF), 6: dict(HOUSE, **BLUEROOF)}
    wins = []
    roofs = {}
    for (hx_, hy_, hw_, sd_, ryo) in [(300, 674, 19, 1, False), (374, 678, 23, 2, False),     # back row
                                      (256, 690, 26, 3, False), (330, 688, 28, 4, True), (422, 692, 22, 5, False),  # middle
                                      (292, 704, 31, 6, False), (384, 705, 34, 7, False)]:     # front row
        roofs[sd_] = (hx_, kj.house_jp(s, hx_, hy_, hw_, HV.get(sd_, HOUSE), 900 + sd_, light=LT, ryokan=ryo, wins=wins), hw_)
    # the bath-house (front right): a tall slim chimney rising from behind its roof ridge
    bx_, brt, bw_ = roofs[7]
    CHX, CHY = bx_ + bw_ * 0.22, brt - 13
    s.p(path([(CHX - 2.0, brt + 3), (CHX - 1.6, CHY), (CHX + 1.6, CHY), (CHX + 2.0, brt + 3)]), HOUSE["roof2"])
    s.p(path([(CHX - 2.4, CHY), (CHX + 2.4, CHY), (CHX + 2.4, CHY - 1.6), (CHX - 2.4, CHY - 1.6)]), HOUSE["ridge"])
    small_maple(236, 705, 32, 35, lobes=FA.SMALL_MAPLE_B, ink=MBt)        # the one tree in front of the houses
    # the torii at the water's edge, standing on the shore
    kj.torii(s, 466, WATER - 1, 46, J["torii"], light=LT)

    # ---- the lake: the sky mirrored, then a true mirror of everything above the shore
    sky_m = [(1 - o, col) for o, col in reversed(c["sky"])]
    s.rect(0, WATER, W, H - WATER, s.vgrad(sky_m, WATER, 2 * WATER))
    mirror(s, mark, WATER, c["lake_tint"], c["lake_a"])
    s.p(path([(0, WATER - 0.6), (W, WATER - 0.6), (W, WATER + 1.4), (0, WATER + 1.4)]), c["shore"])
    # the near water fades the mirrored picture a little toward the bank (as on the Matterhorn's lake), so the
    # reflections nearest the viewer (the pagoda's, the cone's lower flanks) do not crowd the corner accents
    gid = s.uid("lg")
    s.defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="0" y1="{WATER + 110}" x2="0" '
                  f'y2="{WATER + 230}"><stop offset="0" stop-color="{c["lake_tint"]}" stop-opacity="0"/>'
                  f'<stop offset="1" stop-color="{c["lake_tint"]}" stop-opacity="0.55"/></linearGradient>')
    s.rect(0, WATER + 110, W, H - WATER, f"url(#{gid})")

    # the jetty and its moored boats (on the water, so after the mirror), with dim reflections
    JT = N["jetty"]
    s.add(f'<g transform="translate(0,{2 * 712 + 2}) scale(1,-1)" opacity="0.35">')
    FA.jetty(s, 480, 548, 712, JT, posts=4)
    s.add("</g>")
    FA.jetty(s, 480, 548, 712, JT, posts=4)
    BI = J["boat"]
    s.add(f'<g transform="translate(0,{2 * 724 + 1}) scale(1,-0.6)" opacity="0.35">')
    FA.moored_boat(s, 526, 724, 30, BI, flip=1)
    s.add("</g>")
    FA.moored_boat(s, 526, 724, 30, BI, flip=1)
    s.p(path([(513, 718), (514, 718.6), (500, 713.4), (499.4, 712.8)]), JT["post"])         # the mooring line

    # ---- animated, after the mirror: bath-house steam, night windows, pagoda lamps, ripples, glints, birds
    with galib.mark(s, "bath-steam", "smoke"):
        MA.smoke_ribbon(s, CHX, CHY - 1.6, 26, ANIM.get("bath-steam", 0.0), N["steam"][0], N["steam"][1], wind=1, seed=6,
                        light=LT)
    if night:
        gl = random.Random(5)
        lit_w = [w_ for w_ in wins if gl.random() < 0.62]
        with galib.mark(s, "town-lights", "lights"):
            for (wx, wy, ww, wh) in lit_w:
                s.p(path([(wx, wy), (wx + ww, wy), (wx + ww, wy + wh), (wx, wy + wh)]), HOUSE["lamp"])
        with galib.mark(s, "pagoda-lights", "lights"):
            ys_, k_ = PY - 2, 112 / 100.0
            for i in range(5):
                bw = (12.5 - i * 1.3) * k_
                bh = (9.2 - i * 0.5) * k_
                s.p(path([(PX - bw * 0.2, ys_ - bh * 0.08), (PX + bw * 0.2, ys_ - bh * 0.08), (PX + bw * 0.2, ys_ - bh * 0.62),
                          (PX - bw * 0.2, ys_ - bh * 0.62)]), HOUSE["lamp"], 'fill-opacity="0.55"')
                ys_ = ys_ - bh - 4.2 * k_
        with galib.mark(s, "town-glints", "glints"):
            gg = random.Random(8)
            for (wx, wy, ww, wh) in lit_w[::2]:
                yy = WATER + 4 + gg.uniform(0, 6)
                s.rect(wx - 1, yy, gg.uniform(3, 5), 1.2, HOUSE["lamp"], 'fill-opacity="0.45"')
        with galib.mark(s, "moon-glints", "glints"):
            gr = random.Random(91)
            for _ in range(24):
                t = gr.random() ** 1.3
                y = WATER + 10 + 110 * t
                x = 1080 + gr.gauss(0, 24 + 50 * t)
                ln = (5 + 14 * t) * gr.uniform(0.5, 1.3)
                th = 0.6 + 0.8 * t
                a = 0.72 * (1 - 0.5 * t) * gr.uniform(0.6, 1.0)
                s.p(f"M{x - ln / 2:.1f},{y:.1f} Q{x:.1f},{y - th:.1f} {x + ln / 2:.1f},{y:.1f} Q{x:.1f},{y + th * 0.7:.1f} "
                    f"{x - ln / 2:.1f},{y:.1f} Z", "#e8e6f6", f'fill-opacity="{a:.2f}"')
    rip_ink = dict(noon=("#a9cdea", 0.5), night=("#3c4288", 0.55), dusk=("#ffd6a8", 0.4))[mode]
    for k_, (rx_, ry_, rl_) in enumerate(RIPPLES):
        with galib.mark(s, f"lake-ripple-{k_}", "water"):
            MA.ripple(s, rx_, ry_, rl_, 1.1 + 1.4 * (ry_ - WATER) / 100, rip_ink[0], rip_ink[1])
    if not night:
        galib.birds(s, {"bird": N["bird"]}, [(1150, 318), (1180, 304), (1122, 336)], s=6.5, name="birds")

    # ---- the sightseeing launch (a vehicle: the app slides it out from behind the islet to past the right edge)
    mopen(s, "launch", "boats")
    if "launch" in PROBE:
        x0_, y0_, _, y1_ = FA.launch_bbox(*VEHICLES["launch"]["start"])
        _, _, x1_, _ = FA.launch_bbox(*VEHICLES["launch"]["end"])
        s.p(path([(x0_, y0_ - 1), (x1_, y0_ - 1), (x1_, y1_ + 1), (x0_, y1_ + 1)]), "#ff00ff")
    else:
        FA.launch(s, *BOAT_STILL, mode, c["lake_tint"], c["lake_a"])
    mclose(s)
    # ---- the islet (Unoshima, the lake's one small wooded island): a rock dome under three round crowns and one
    # scarlet maple, with an opaque reflection (it hides the launch and its reflection at the start)
    IW = ISLET_Y

    def islet(sil=None):
        rk = [(858, IW + 1), (872, IW - 3), (892, IW - 9), (910, IW - 20), (936, IW - 27), (962, IW - 26), (988, IW - 16), (1004, IW - 6),
              (1012, IW + 1)]
        s.p(smooth_path(rk), N["stone"]["shade"])
        if sil is not None:
            sil.append(smooth_path(rk))
        s.p(smooth_path([(892, IW - 8), (910, IW - 20), (936, IW - 27), (952, IW - 26), (944, IW - 20), (920, IW - 12),
                         (900, IW - 4)]), N["stone"]["lit"])
        for (tx, ty, rw) in [(900, IW - 18, 20), (978, IW - 22, 19), (938, IW - 30, 23)]:
            crown = smooth_path([(tx - rw, ty + 6), (tx - rw * 0.9, ty - rw * 0.55), (tx - rw * 0.2, ty - rw * 1.0),
                                 (tx + rw * 0.5, ty - rw * 0.92), (tx + rw, ty - rw * 0.3), (tx + rw * 0.9, ty + 6)])
            s.p(crown, N["trees"])
            if sil is not None:
                sil.append(crown)
            s.p(smooth_path([(tx - rw * 0.8, ty - rw * 0.4), (tx - rw * 0.2, ty - rw * 0.95), (tx + rw * 0.35, ty - rw * 0.9),
                             (tx - rw * 0.1, ty - rw * 0.62), (tx - rw * 0.55, ty - rw * 0.22)]), N["trees_lit"])
        small_maple(960, IW - 12, 30, 41, ink=dict(MB, ground_sh=N["stone"]["shade"]))
        if sil is not None:
            sil.append(path([(944, IW - 12), (946, IW - 34), (976, IW - 34), (976, IW - 12)]))
        s.p(path([(856, IW - 0.5), (1014, IW - 0.5), (1014, IW + 1.5), (856, IW + 1.5)]), N["stone"]["shade"])
    sil = []
    s.add(f'<g transform="translate(0,{2 * IW + 2}) scale(1,-1)">')
    islet(sil)
    icl = s.clip(" ".join(sil))
    s.add(f'<g clip-path="url(#{icl})"><path d="M850,{IW - 70} H1030 V{IW + 2} H850 Z" fill="{c["lake_tint"]}" '
          f'fill-opacity="{min(0.8, c["lake_a"] + 0.15):.2f}"/></g>')
    s.add("</g>")
    islet()

    # ---- near bank (Oishi Park): buff dry grass rising to the right, a lighter path from the bottom left
    DB = -18.0   # the near bank raised a little (the foreground carries the corner accents)
    BK = [(-10, 958 + DB), (300, 950 + DB), (700, 937 + DB), (1100, 920 + DB), (1400, 906 + DB), (1610, 896 + DB)]
    s.p(smooth_path(BK, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["bank"])
    band = [(-10, 985 + DB), (400, 978 + DB), (800, 962 + DB), (1200, 946 + DB), (1610, 932 + DB)]
    s.p(smooth_path(band, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["bank2"])
    band2 = [(-10, 1010 + DB), (500, 1004 + DB), (1000, 990 + DB), (1610, 970 + DB)]
    s.p(smooth_path(band2, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["bank3"])
    bkc = s.clip(smooth_path(BK, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z")
    s.add(f'<g clip-path="url(#{bkc})">')
    kp.turf_texture(s, -20, 180, 950, 1040, c["bank2"], 81, slope=-0.02, n=26, ln=(18, 44), th=(2.6, 4.2), grow=1.6)
    kp.turf_texture(s, 1120, 1420, 900, 1040, c["bank2"], 83, slope=-0.04, n=26, ln=(18, 44), th=(2.6, 4.2), grow=1.6)
    calm_b = {"noon": "#c09a56", "night": "#1a183c", "dusk": "#a05f48"}[mode]
    pass  # (the calm centre keeps no texture lenses: they read as stray stripes on the sand)
    s.add("</g>")
    # wet edge where bank meets water
    s.p(smooth_path([(x, y - 3) for x, y in BK], close=False)
        + " " + " ".join(f"L{x},{y + 1}" for x, y in reversed(BK)) + " Z", c["streak"],
        f'fill-opacity="{0.16 if night else 0.5}"')

    def bank_y(x):
        for (xa, ya), (xb, yb) in zip(BK, BK[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / (xb - xa)
        return BK[-1][1]
    kp.path_strip(s, [(600, bank_y(600) + 3), (500, bank_y(500) + 6), (420, 958 + DB), (300, 972 + DB), (170, 992 + DB),
                      (60, 1012 + DB)], 4, 28, N["path"], N["path_edge"])

    # two seated stones on the bank, one at each corner (two-tone, no crack, a short contact shadow)
    STN = dict(lit=N["stone"]["lit"], shade=N["stone"]["shade"])
    MA.stone(s, 330, bank_y(330) + 30, 42, STN, 51, light=LT, ground=c["bank3"], flat=0.55)
    MA.stone(s, 1170, bank_y(1170) + 26, 38, STN, 52, light=LT, ground=c["bank3"], flat=0.55)

    # ---- left corner: crimson kochia, the stone lantern (lit at night), swaying susuki
    for (kx, kr_) in [(216, 20), (250, 13)]:
        kj.kochia(s, kx, bank_y(kx) + 18 + (kx % 5), kr_, J["kochia"], kx, light=LT)
    lx, ly = 158, 970
    if night:
        with galib.mark(s, "lantern-glow", "lights"):
            galib.glow(s, lx, ly - 76, 64, "#ffc56a", 0.45, steps=3)
    LI = dict(J["lantern"], fire=("#ffcf6a" if night else ("#ffcf8a" if mode == "dusk" else J["lantern"]["deep"])))
    kj.lantern(s, lx, ly, 116, LI, 3, light=LT, lit=(mode != "noon"))
    for (x_, y_, h_, n_, sd) in SUSUKI:
        nm_ = f"susuki-{sd}"
        u_ = ANIM.get(nm_, 0.0)
        lean = -(2.4 * math.sin(TAU * (u_ - x_ / 1400.0)) + 0.7 * math.sin(TAU * (2 * u_ - x_ / 700.0) + 1.0))
        mopen(s, nm_, "plants")
        s.add(f'<g transform="translate({x_},{y_}) skewX({lean:.3f}) translate({-x_},{-y_})">')
        kj.susuki(s, x_, y_, h_, J["susuki"], sd, light=LT, n=n_)
        s.add("</g>")
        mclose(s)

    # ---- right corner: the Japanese maple (Momiji corridor), cut by the frame edge, and its falling leaves
    # lead pass: a size smaller and further into the corner (its crown cut by the frame), so the hill stays the
    # one framing mass and the maple is the corner accent
    FA.big_maple(s, 1372, 1004, 292, MB, 7, light=LT)
    for k_, (x0_, y0_, x1_, y1_, ph_, r_) in enumerate(LEAVES):
        nm_ = f"maple-leaf-{k_}"
        v_ = ANIM.get(nm_, 0.0)            # the turn-over phase (a five-pointed leaf repeats every fifth of a turn)
        lx_, ly_ = VEHICLES[nm_]["still"]
        mopen(s, nm_, "plants")
        if True:
            FA.leaf(s, lx_, ly_, r_, ph_ * 3 + TAU / 5 * v_, 0.35 + 0.6 * abs(math.cos(math.pi * v_ + ph_ * 5)),
                    MB["lit"] if k_ % 2 else MB["mid"])
        mclose(s)
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "fuji", "dusk", frame=FRAME)
    print("mean s", sum(t) / len(t))
