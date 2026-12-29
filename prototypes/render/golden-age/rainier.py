"""Mount Rainier from Reflection Lakes, as a golden-age travel poster.

Run: nice uv run --with numpy --with pillow --with skia-python python rainier.py
References: references/rainier/notes.md; ref-1/ref-2 (the broad flat-topped dome above a wall of narrow conifer
spires, Gibraltar Rock and Little Tahoma the darkest masses, glaciers between rock cleavers, the lake mirroring it).
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, blob, mirror, stars, render_all, cloud_mass, moon_path)
from everest import facets

PEAK = load_peak("rainier")
HZ = PEAK["projection"]["horizonY"]


def ymap(y):
    return 600 + (y - HZ) * 0.8


# c4 (lead review: "a small band over a large forest and lake"): the dome is drawn 1.2x larger about the summit
# (same 0.96 = 0.8 x 1.2 vertical-to-horizontal ratio as before, so the true broad shape is kept), the summit moved
# to ~60% width, and the forest wall pressed down so the glaciated flanks show to the tree line.
XS, X0, DX, Y0, YS = 1.2, 880.0, 820.0, 212.0, 0.93  # c8 (lead: 'the dome very large'): ~40 px lower


def dxm(x):
    return X0 + (x - DX) * XS


def dym(y):
    return Y0 + (y - 228.0) * YS


def dome_pts(raw, tol):
    """c5 (lead fault: the west flank was one straight ramp to a sharp summit corner): the crest is lifted onto a
    broad convex dome about the summit (flat crown, shoulders that round over), never lowered, so Point Success and
    the rounded crown of ref-1/ref-2 read; the outer flanks keep the true data line."""
    pts = [(dxm(i * 4.0), dym(raw[i])) for i in range(401)]
    sx, sy = min(pts, key=lambda p: p[1])
    out = []
    for x, y in pts:
        span, hh = (640.0, 262.0) if x < sx else (780.0, 300.0)
        u = abs(x - sx) / span
        if u < 1:
            d = sy + 3 + hh * (max(0.0, u - 0.07) / 0.93) ** 1.75
            y = min(y, d)
        out.append((x, y))
    from poster import dp
    return dp(out, tol)


def crest_fn(pts):
    def f(x):
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
        return pts[0][1] if x < pts[0][0] else pts[-1][1]
    return f


PAL = {
    "noon": dict(
        sky=[(0, "#285ca8"), (0.6, "#70a4d6"), (1, "#d6e6ee")],
        snow="#fbfbf6", snow_shade="#b8c4e0", rock="#7e7486", rock_lit="#a2969e", rock2="#5e5468", far="#8a9ac0",
        fir="#34584a", fir2="#1a3024", snag="#d8d2c2", meadow="#8a9a4a", lake=[(0, "#2e6aa8"), (1, "#163e74")],
        tint="#173f78", tint_a=0.42, streak="#a6c8e6", bank="#6e7a36", bank2="#566028", berry="#a4523a",
        lupine="#7a62b0", cloud="#fcfbf6", cloud_under="#cad4e6", lamp=None, light="right"),
    "night": dict(
        sky=[(0, "#070a28"), (0.6, "#1b1e58"), (1, "#3c3c7e")],
        snow="#b6bde6", snow_shade="#7c84bc", rock="#3a3a70", rock_lit="#4e5088", rock2="#2a2a5a", far="#2e3266",
        fir="#151a3e", fir2="#080a20", snag="#4a4c80", meadow="#1c1e46", lake=[(0, "#181d52"), (1, "#090c2c")],
        tint="#0a0d2e", tint_a=0.45, streak="#f2e2ac", bank="#14163a", bank2="#0e1030", berry="#3a1c3a",
        lupine="#2c2856", cloud="#a2a8da", cloud_under="#6a70ac", lamp="#ffcf6a", light="right"),
    "dawn": dict(
        sky=[(0, "#2c3482"), (0.45, "#7c5ea2"), (0.8, "#eaa08a"), (1, "#f8cc90")],
        snow="#ffd6c4", snow_shade="#a898cc", rock="#8a5a6e", rock_lit="#b07a82", rock2="#64425a", far="#7c6a9e",
        fir="#302a46", fir2="#1a162a", snag="#c8a0a0", meadow="#6a5a48", lake=[(0, "#8a72aa"), (1, "#3a3c80")],
        tint="#3a3c7e", tint_a=0.38, streak="#ffd8aa", bank="#5a4438", bank2="#44322e", berry="#a84a36",
        lupine="#6a4e8a", cloud="#ffd8b8", cloud_under="#c890a6", lamp=None, light="right"),
}


import kit_photos as kp  # noqa: E402
import kit_photos_rainier as kr  # noqa: E402  (g-details-b-rainier: details redrawn from photographs)

# g-details-b-rainier: kit inks per time of day (noon from ref-1/ref-3 and the species photos; night = a designed
# moonlit set via kr.night_set, lit inks pulled less so the moon side keeps a step; dawn = a warm pull of noon)
KI_NOON = dict(
    fir_far=dict(lit="#6f8f86", mid="#55766e", shade="#46625e"),            # hazy back rows on the ridge
    fir_mid=dict(lit="#5f8a5e", mid="#3f6a50", shade="#2c4c3c"),
    fir_near=dict(lit="#6e9a5a", mid="#3c6646", shade="#1e3a2c"),           # shore row and bank trees
    fir_bank=dict(lit="#7aa45e", mid="#40704a", shade="#1c3628"),
    snag=dict(snag="#bdb8aa", snag2="#8e8a80"),
    rock=dict(lit="#c2b8b2", mid="#948a92", shade="#6a6070", deep="#3a3442", lichen="#c8c27a", lichen2="#d89a5a"),
    lupine=dict(lit="#a08cd8", mid="#7a62b0", shade="#56448c", tip="#c8bce8", leaf="#6e8e4a", leaf2="#46602e"),
    brush=dict(lit="#ec6aa4", mid="#c83c7e", shade="#8e2a5c", leaf="#5e7a3a", leaf2="#46602e"),
    lily=dict(white="#fbf8ee", shade="#d8d4e2", centre="#e0b838", leaf="#6e8e4a", leaf2="#46602e"),
    huck=dict(lit="#7c9a46", mid="#56722e", shade="#34481e", red="#b0482e"),
    tuft=("#a4b05a", "#5e6a2a"),
    # c3 (Commons 'Glacier Hoary Marmot.jpg', CC BY-SA 3.0): silvery grizzled body, black cap over the eyes, white
    # muzzle, a grey-brown rump and a rusty tail
    marmot=dict(lit="#e2d4b8", mid="#a68b6a", dark="#3a2e26", rump="#765c44", tail="#5e4634", white="#f8f6ee",
                deep="#3a3442"),
    deer=dict(lit="#b4946a", mid="#8a6c4c", dark="#4a3626", deep="#2e2a24"),
    bird=dict(body="#b8b6b0", wing="#26262c", flash="#f2f0ea"),
    walk=dict(lit="#c8a476", mid="#a48058", mid2="#b89062", gap="#5a4430", deep="#3a2c22"),
    hike=dict(trouser="#4a4a58", trouser2="#33333e", pack="#3e5a3a", skin="#e0a880", hat="#c8a060", deep="#2e3424"),
    coats=[("#c0442e", "#8a2c22"), ("#2e64a8", "#1e4478")],
    bank=dict(top="#8c9e48", body="#6e7a36", low="#566028", lit="#a2b458", wet="#3e4626"),
    ice=dict(crev="#b8c4e0", crev2="#94a2cc", ser="#fbfbf6", sers="#a8b6d8", rib="#5e5468", riblit="#a2969e"),
    lodge=dict(wall="#8a5a3a", wall_lit="#b47c4e", stone="#8e8a86", stone_lit="#b8b2aa", stone_dk="#5a5652",
               roof="#2e5a44", roof_lit="#4c7c5c", roof_sh="#1c3a2c", glass="#2a2a32", log="#7a5034", log_lit="#a8704a",
               log_dk="#4e321e", door="#4a2e1e", shake="#5e5048", shake_lit="#80705e", shake_sh="#3a3030",
               path="#c4b088", ground_sh="#5a6a2e"),
    fir_frame=dict(lit="#5e8a52", mid="#2e5440", shade="#16301f"),
    bear=dict(white="#f8f2dc", shade="#d8d2bc", tip="#efe2b0", stem="#9aa06a", leaf="#7e9a4a", leaf2="#566e30"),
)


def kit_inks(mode):
    K = KI_NOON
    if mode == "noon":
        return K
    k, lk, to = (0.74, 0.5, "#0c1036") if mode == "night" else (0.32, 0.22, "#6a3a5a")
    out = {}
    for key, v in K.items():
        if isinstance(v, dict):
            out[key] = {a: kr.galib.mix(b, to, lk if a.startswith("lit") or a in ("white", "ser", "snag") else k)
                        for a, b in v.items()}
        elif key == "coats":
            out[key] = [(kr.galib.mix(a, to, k), kr.galib.mix(b, to, k)) for a, b in v]
        else:
            out[key] = tuple(kr.galib.mix(b, to, lk if i == 0 else k) for i, b in enumerate(v))
    return out


# ==================================================================================================== rebuild
# art/golden-age-rainier (Matterhorn standard): the mountain is redrawn by hand from ref-1/ref-2 and the notes'
# table in big planes (no crevasse field, no row of rock teeth); the forest is two banks of countable spire tips;
# one framing stand of big firs at the left; one life cluster (a Paradise-Inn-manner lodge, two log cabins, a US
# flag) on a meadow shelf across the lake left of centre; a 1930s park bus on the right far shore.
import rainier_anim as RA  # noqa: E402
import rainier_b_kit as RB  # noqa: E402
import galib  # noqa: E402
import matterhorn_anim as MA  # noqa: E402
from s3marks import mopen, mclose  # noqa: E402

FRAME = None            # the scene renders unframed (the whole 1600x1025 design is the app view)
ANIM = {}
PROBE = set()
WATER = 660.0
FRAMES = {"us-flag": (12, 10), "lodge-smoke": (24, 10)}
# the park road on the right far shore: the bus comes out from behind the tree island and leaves at the right edge
ROAD_Y = WATER - 9.0
BUS_X = 1250.0                       # the still: the bus's rear end (design x)
BUS_SPAN = (1030.0, 1660.0)          # rear end: hidden behind the island knoll -> past the right edge
VEHICLES = {"park-bus": {"still": (BUS_X, ROAD_Y), "start": (BUS_SPAN[0], ROAD_Y), "end": (BUS_SPAN[1], ROAD_Y),
                         "period": 36.0, "mirror_y": WATER}}
RIPPLES = [(420, 712, 40), (640, 702, 30), (860, 724, 54), (1090, 708, 34), (1240, 744, 50), (560, 760, 58),
           (760, 790, 44), (990, 772, 62), (1130, 850, 48), (700, 902, 64)]   # B: the lower two follow the lake down
MOTION = {f"lake-ripple-{k}": {"type": "bob", "ax": (7, 10, 6, 9, 12, 8, 11, 7, 13, 10)[k], "ay": 0,
                               "period": (7.2, 3.6, 7.2, 7.2, 3.6, 7.2, 7.2, 3.6, 7.2, 7.2)[k],
                               "phase": round((k * 0.37) % 1, 3)} for k in range(len(RIPPLES))}
MOTION["lodge-lights"] = {"type": "twinkle", "period": 6.0, "phase": 0.0}
MOTION["flag-lamp"] = {"type": "twinkle", "period": 4.0, "phase": 0.5}
FRAMES["near-sedge"] = (24, 10)


def mirror_tint(mode):
    return (PAL[mode]["tint"], PAL[mode]["tint_a"])


EXTRA = {
    "noon": dict(ridge="#6c8a80", ridge_lit="#86a08a", ridge_snow="#e8eef4", ridge_meadow="#7f9a6c",
                 snow_shade2="#9fb0d6", crack="#9aaad2", cleaver_lit="#aa9ca4", gib="#5e5268", gib_lit="#887a8a",
                 clearing="#93a654", road="#b8a888", shelf="#86a046", shelf2="#6e8a3c"),
    "night": dict(ridge="#1d2350", ridge_lit="#252b5c", ridge_snow="#626aa6", ridge_meadow="#20264e",
                  snow_shade2="#666ea8", crack="#6a72b0", cleaver_lit="#4a4c86", gib="#1e1e48", gib_lit="#2e3062",
                  clearing="#1e2248", road="#3c3e72", shelf="#1a1e46", shelf2="#14173c"),
    "dawn": dict(ridge="#5e5068", ridge_lit="#7a6272", ridge_snow="#f2cfc2", ridge_meadow="#7a6a52",
                 snow_shade2="#9484bc", crack="#9a8cc4", cleaver_lit="#b8848a", gib="#4e3450", gib_lit="#7c5266",
                 clearing="#6e5e4c", road="#a08080", shelf="#62584a", shelf2="#4e4640"),
}

# ---- the mountain, traced from ref-1/ref-2 at the notes' frame positions (design units, app = x 0.8)
SKY_PTS = [(40, 520), (60, 512), (140, 476), (240, 432), (340, 388), (430, 346), (510, 308), (580, 276), (636, 250),
           (684, 230), (712, 218), (730, 209), (748, 211), (772, 217), (810, 216), (850, 214), (886, 213), (916, 218),
           (940, 225), (966, 233), (988, 240), (1012, 247), (1038, 255), (1058, 263), (1086, 282), (1122, 304), (1170, 326),
           (1226, 342), (1290, 352), (1346, 357), (1384, 352), (1410, 344), (1430, 336), (1442, 330), (1450, 328),
           (1460, 333), (1486, 350), (1520, 374), (1560, 404), (1600, 438), (1640, 470)]


def sky_y(x):
    for (xa, ya), (xb, yb) in zip(SKY_PTS, SKY_PTS[1:]):
        if xa <= x <= xb:
            return ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
    return SKY_PTS[-1][1]


# rock cleavers: ribs radiating from the summit dome, of different lengths, each a band that starts narrow and blunt
# high on the dome and widens downslope into a broad bay, with a shoulder on one side (an asymmetric profile, never a
# tooth standing on a baseline): (top, bottom, top width, bottom width, shoulder side -1/+1, shoulder size)
WEDGES = [
    # Kautz / Success wedge, left of the summit: a long gentle west edge with a shoulder, a short steep east edge
    ([(470, 520), (520, 470), (566, 430), (590, 404), (604, 398), (640, 350), (676, 300), (696, 273)], (708, 270),
     [(712, 284), (708, 330), (694, 380), (690, 430), (700, 520)],
     [(704, 282), (688, 340), (668, 400), (660, 460), (662, 520)], 1),
    # Nisqually-Wilson wedge, right of the summit: a short steep west edge, a long gentle east edge with a shoulder
    ([(904, 520), (900, 440), (906, 380), (918, 320), (926, 291)], (938, 287),
     [(944, 296), (962, 340), (980, 384), (998, 400), (1018, 404), (1046, 448), (1078, 490), (1100, 520)],
     [(936, 300), (944, 360), (958, 430), (968, 520)], 1),
    # Cathedral Rocks below Gibraltar: minor
    ([(1048, 520), (1052, 460), (1060, 404), (1062, 368)], (1072, 365), [(1080, 372), (1094, 412), (1110, 454), (1136, 520)],
     [(1070, 378), (1082, 430), (1092, 520)], 0),
]



def build(mode, W, H):
    c = dict(PAL[mode])
    c.update(EXTRA[mode])
    KI = kit_inks(mode)
    night = mode == "night"
    if night:
        # the firs' sun-side tiers would glow green under the moon: pull their lit ink down to the moonlit set
        for key in ("fir_far", "fir_near", "fir_bank", "fir_frame"):
            KI[key] = dict(KI[key], lit=mix(KI_NOON[key]["lit"], "#0c1036", 0.68))
        KI["walk"] = {k_: mix(v_, "#0c1036", 0.72) for k_, v_ in KI_NOON["walk"].items()}
    s = Svg(W, H)
    LT = 1
    moon = (1330, 130)
    mark = s.mark()          # before the sky: the lake mirrors the sky (and the moon as one disc)
    s.rect(0, 0, W, WATER + 2, s.vgrad(c["sky"], 0, WATER))
    if night:
        galib.glow(s, *moon, 112, "#c9c3ef", 0.3, steps=3)
        galib.moon(s, {"moon": "#fbf3d6"}, *moon, r=38, phase=0.5, tilt=180)

    mountain(s, c, KI, mode)
    forest(s, c, KI, mode)
    lights = []
    chim, flag_foot = hamlet(s, c, KI, mode, lights)
    bus_and_island(s, c, KI, mode)

    # ---- the lake: a true mirror of everything above the shore, fading toward the near bank
    s.rect(0, WATER, W, H - WATER, s.vgrad(c["lake"], WATER, H))
    mirror(s, mark, WATER, c["tint"], c["tint_a"])
    if night:
        # the stars twinkle in the app, so they are a mark of their own and stay out of the mirrored group (drawn
        # after the mirror, only in the open sky above the skyline; the framing firs are drawn over them later)
        with galib.mark(s, "stars", "stars"):
            stars(s, random.Random(29), 220, 430, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70
                  or (x < 240 and y < 427 and int(x * 7 + y * 13) % 4 != 0) or y > sky_y(x) - 6)
    gid = s.uid("lg")
    s.defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="0" y1="{WATER + 60}" x2="0" '
                  f'y2="{WATER + 220}"><stop offset="0" stop-color="{c["tint"]}" stop-opacity="0"/>'
                  f'<stop offset="1" stop-color="{c["tint"]}" stop-opacity="0.8"/></linearGradient>')
    s.rect(0, WATER + 60, W, H - WATER, f"url(#{gid})")
    if night:
        gr_ = random.Random(99)
        with galib.mark(s, "moon-glints", "glints"):
            for _ in range(14):
                t_ = gr_.random() ** 1.3
                y_ = WATER + 10 + 120 * t_
                x_ = moon[0] + gr_.gauss(0, 16 + 46 * t_)
                ln_ = (5 + 13 * t_) * gr_.uniform(0.5, 1.2)
                th_ = 0.6 + 0.8 * t_
                a_ = 0.5 * (1 - 0.55 * t_) * gr_.uniform(0.5, 1.0)
                s.p(f"M{x_ - ln_ / 2:.1f},{y_:.1f} Q{x_:.1f},{y_ - th_:.1f} {x_ + ln_ / 2:.1f},{y_:.1f} Q{x_:.1f},"
                    f"{y_ + th_ * 0.7:.1f} {x_ - ln_ / 2:.1f},{y_:.1f} Z", "#e8e6f6", f'fill-opacity="{a_:.2f}"')

    # ---- drawn after the lake (no reflection): the lodge's lights, smoke, the flag, ripples, birds
    I_L = KI["lodge"]
    if night:
        with galib.mark(s, "lodge-lights", "lights"):
            kp.draw_lights(s, lights, c["lamp"])
            for (lx, ly, lw, lh) in lights:      # their reflections, dimmer, inside the mirrored lodge
                s.rect(lx, 2 * WATER - ly - lh, lw, lh, c["lamp"], 'fill-opacity="0.45"')
        with galib.mark(s, "flag-lamp", "lights"):
            s.circle(flag_foot[0] - 3.0, flag_foot[1] - 1.5, 1.6, c["lamp"])
            galib.glow(s, flag_foot[0] - 3.0, flag_foot[1] - 1.5, 9, c["lamp"], 0.3)
    smk = dict(noon=("#e8e4dc", "#fbf8f2"), night=("#4e5288", "#6a70aa"), dawn=("#e8d0d0", "#fff1e6"))[mode]
    with galib.mark(s, "lodge-smoke", "smoke"):
        MA.smoke_ribbon(s, chim[0], chim[1], 24, ANIM.get("lodge-smoke", 0.0), smk[0], smk[1], wind=1, seed=4, light=LT)
    shore = WATER - 2
    kp.path_strip(s, [(428, shore - 30), (446, shore - 22), (482, shore - 13), (524, shore - 6), (552, shore - 1)], 3, 6,
                  I_L["path"])
    s.p(smooth_path([(flag_foot[0] - 4, flag_foot[1] + 1.2), (flag_foot[0], flag_foot[1] - 0.6),
                     (flag_foot[0] + 4.5, flag_foot[1] + 1.0), (flag_foot[0], flag_foot[1] + 2.0)]), I_L["ground_sh"])
    with galib.mark(s, "us-flag", "flags"):
        RA.us_flag(s, flag_foot[0], flag_foot[1], 50, 20, 11, ANIM.get("us-flag", 0.0), mode, wind=1)
    rip_ink = dict(noon=("#78a6d2", 0.5), night=("#40488a", 0.55), dawn=("#9a92c8", 0.5))[mode]
    for k_, (rx_, ry_, rl_) in enumerate(RIPPLES):
        with galib.mark(s, f"lake-ripple-{k_}", "water"):
            MA.ripple(s, rx_, ry_, rl_, 1.1 + 1.4 * (ry_ - WATER) / 100, rip_ink[0], rip_ink[1])
    if not night:
        galib.birds(s, {"bird": "#1e1c26"}, [(1130, 150), (1162, 136), (1100, 168)], s=6.5, name="ravens")

    # the lower lake: a calm, lighter band of reflected sky along the near shore and a few short static ripple
    # lines, so the big dark field near the bank is water and not a hole (static: wide marks stay out of the look)
    sheen = dict(noon=("#a8ccee", 0.3), night=("#40509a", 0.38), dawn=("#b8a8d8", 0.3))[mode]
    for (xa, xb, off, th) in [(520, 1270, 12, 11.0)]:
        xs = list(range(xa, xb + 1, 10))
        tp = [math.sin(math.pi * (x - xa) / (xb - xa)) ** 0.9 for x in xs]
        s.p(smooth_path([(x, bank_y(x) - off - th * t) for x, t in zip(xs, tp)]
                        + [(x, bank_y(x) - off + th * 0.6 * t) for x, t in list(zip(xs, tp))[::-1]], close=True),
            sheen[0], f'fill-opacity="{sheen[1]}"')
    for (rx_, ry_, rl_) in [(820, 900, 44), (1010, 922, 30), (640, 880, 26), (1180, 892, 36)]:
        MA.ripple(s, rx_, ry_, rl_, 1.6 + 1.4 * (ry_ - WATER) / 100, rip_ink[0], rip_ink[1])
    near_bank(s, c, KI, mode, W, H)
    return s.text()


def mountain(s, c, KI, mode):
    """Mount Rainier's south face in big planes: lit snow, two shade blues, the dark cleavers between the glaciers,
    Gibraltar Rock seated on the dome's right shoulder, Little Tahoma, a few crevasse lines in three places."""
    base = 560
    md = path(SKY_PTS + [(1640, base), (-30, base)])
    s.p(md, c["rock"])
    mc = s.clip(md)
    s.add(f'<g clip-path="url(#{mc})">')
    # the snow: everything above a snow line near the base, with blunt glacier snouts between the cleavers
    # (the Success Cleaver's rock wedge on the lower left flank is cut out of it)
    snow_line = [(1640, 500), (560, 500), (536, 486)]
    success = [(530, 476), (500, 424), (484, 372), (492, 330), (508, 308)]   # the Success Cleaver's snow edge
    # (the polygon: snow line right -> left, up the Success edge, then the skyline back to the right)
    snow_d = path(snow_line + success + [(x, sky_y(x) - 3) for x in range(508, 1648, 8)])
    s.p(snow_d, c["snow"])
    sc = s.clip(snow_d)
    s.add(f'<g clip-path="url(#{sc})">')
    # shade plane 1: the west (left) side of the dome, bounded by a stepped edge falling from Point Success
    s.p(path([(736, 200), (722, 236), (712, 276), (690, 300), (676, 340), (662, 384), (636, 420), (618, 470), (600, 520),
              (400, 520), (400, 200)]), c["snow_shade"])
    # shade plane 2: the deeper hollow under the crest on the west side, and the shaded side of each cleaver
    s.p(path([(728, 214), (700, 236), (656, 262), (612, 290), (570, 300), (600, 276), (640, 250), (684, 228)]), c["snow_shade2"])
    # shade plane 3: the Ingraham Glacier's broad swell under Gibraltar Rock (one plane, its lower edge stepped)
    s.p(path([(1058, 266), (1100, 300), (1136, 340), (1160, 372), (1146, 386), (1112, 392), (1084, 414), (1062, 420),
              (1050, 360)]), c["snow_shade"])
    # shade plane 5: the Cowlitz-Ingraham glacier's shaded lower fold under Little Tahoma's saddle (one big plane)
    s.p(path([(1236, 352), (1300, 360), (1372, 366), (1384, 400), (1360, 440), (1318, 476), (1262, 500), (1210, 500),
              (1250, 452), (1270, 410)]), c["snow_shade"])
    # shade plane 6: the Nisqually Glacier's shaded west half, a broad tongue between the two wedges (stepped edge)
    s.p(path([(744, 268), (772, 300), (790, 336), (788, 370), (806, 404), (812, 452), (836, 512), (680, 512),
              (684, 430), (694, 350), (708, 284)]), c["snow_shade"])
    # shade plane 4: the summit crown's lip seen from below: a narrow band that follows the dome's curve
    s.p(path([(752, 224), (800, 229), (850, 230), (900, 228), (940, 236), (972, 246), (960, 252), (930, 246), (890, 240),
              (850, 242), (800, 241), (764, 236)]), c["snow_shade"])
    # crevasses and the bergschrund: nine lines in three places, each following the curve of the slope
    def crack(x0, x1, y_of, th, ink):
        n = 10
        top = [(x0 + (x1 - x0) * i / n, y_of(x0 + (x1 - x0) * i / n)) for i in range(n + 1)]
        bot = [(x, y + th * math.sin(math.pi * i / n) ** 0.7) for i, (x, y) in enumerate(top)]
        s.p(path(top + bot[::-1]), ink)
    # (a) the bergschrund under the summit crown: two long arcs following the crest, offset
    for (x0, x1, dy, th) in [(764, 876, 46, 3.4), (892, 966, 60, 3.0)]:
        crack(x0, x1, lambda x, dy=dy: sky_y(x) + dy, th, c["crack"])
    s.add("</g>")
    # the Success Cleaver's rock on the lower left flank: shade face with a paler lit band and two snow ledges
    s.p(path([(508, 308), (492, 330), (484, 372), (500, 424), (530, 476), (486, 490), (464, 440), (460, 388), (478, 334)]),
        c["cleaver_lit"])
    # the west flank's rock in three tones (the Matterhorn crag's planes): a sunlit band along the Success Cleaver's
    # crest with a stepped lower edge, and a deeper shade plane in the lower flank's gully
    crest = [(x, sky_y(x) + 1) for x in range(120, 509, 12)]
    lower = []
    for i, x in enumerate(range(508, 119, -24)):
        d = 14 + 66 * ((x - 120) / 388.0) ** 1.2 + (9 if i % 3 == 1 else 0) + 4 * math.sin(x / 37.0)
        lower.append((x, sky_y(x) + d))
    s.p(path(crest + lower), mix(c["rock"], c["cleaver_lit"], 0.55))
    s.p(path([(150, 520), (220, 482), (300, 466), (380, 452), (440, 446), (470, 470), (430, 500), (360, 520)]),
        mix(c["rock"], c["rock2"], 0.5))
    # snow ledges on the shaded west flank (the Matterhorn's habit): thin lenses tilted with the slope, of unequal
    # length, gathered on the upper flank
    for (x0, y0, ln, th) in [(372, 384, 78, 6.5), (318, 414, 52, 5.5), (430, 372, 36, 5.0), (214, 460, 64, 6.0),
                             (262, 444, 30, 4.5)]:
        sl = -0.44
        s.p(path([(x0, y0), (x0 + ln * 0.5, y0 + sl * ln * 0.5 - th * 0.55), (x0 + ln, y0 + sl * ln),
                  (x0 + ln * 0.92, y0 + sl * ln + th * 0.5), (x0 + ln * 0.45, y0 + sl * ln * 0.45 + th * 0.6)]), c["snow_shade"])
    for (L, ap, Rr, F, major) in WEDGES:
        lift = 0.0 if major else 0.3            # minor wedges a value step toward the snow shade
        s.p(path(L + [ap] + Rr), mix(c["rock"], c["snow_shade"], lift))
        s.p(path([ap] + Rr + F[::-1]), mix(c["cleaver_lit"], c["snow_shade"], lift))
    # Gibraltar Rock: the dark wedge seated on the dome's right shoulder (its top IS the skyline), a paler sun face
    # on its right and a lit top plane along the skyline, its foot tapering into the snow
    gib = [(988, 240), (1012, 247), (1038, 255), (1058, 263), (1068, 280), (1064, 300), (1074, 318), (1066, 336),
           (1048, 350), (1032, 344), (1018, 322), (1004, 296), (992, 268)]
    s.p(path(gib), c["gib"])
    s.p(path([(1038, 255), (1058, 263), (1068, 280), (1064, 300), (1074, 318), (1066, 336), (1048, 350), (1042, 330),
              (1048, 304), (1040, 276)]), c["gib_lit"])
    s.p(path([(988, 240), (1012, 247), (1038, 255), (1040, 264), (1014, 258), (994, 252)]), c["gib_lit"])
    # Little Tahoma: the sharp dark pyramid on the right (about half the summit's height above the ridge), a lit east
    # face, a snowfield on its west face, the Cowlitz Cleaver falling to the right
    lt = [(1372, 520), (1384, 470), (1400, 420), (1418, 380), (1434, 350), (1442, 336), (1450, 328), (1460, 333),
          (1486, 350), (1520, 374), (1560, 404), (1600, 438), (1640, 470), (1640, 520)]
    s.p(path(lt), c["rock2"])
    s.p(path([(1450, 328), (1460, 333), (1486, 350), (1520, 374), (1560, 404), (1600, 438), (1640, 470), (1640, 520),
              (1500, 520), (1482, 450), (1464, 396), (1458, 356)]), c["rock_lit"])
    s.p(path([(1442, 336), (1448, 362), (1438, 396), (1418, 424), (1400, 432), (1400, 420), (1418, 380), (1434, 350)]),
        c["snow_shade2"])
    for (x0, y0, ln, th) in [(1474, 360, 34, 4.5), (1496, 404, 20, 3.8)]:
        s.p(path([(x0, y0), (x0 + ln * 0.5, y0 + ln * 0.18 - th * 0.5), (x0 + ln, y0 + ln * 0.42),
                  (x0 + ln * 0.92, y0 + ln * 0.42 + th * 0.5), (x0 + ln * 0.45, y0 + ln * 0.2 + th * 0.55)]), c["snow"])
    s.add("</g>")
    # ---- the long ridge below the glaciers (the Paradise / Mazama side) in big planes, with a few snowfields
    rt = [(-20, 522), (90, 512), (190, 500), (280, 504), (380, 494), (470, 500), (560, 492), (660, 498), (760, 488),
          (850, 494), (950, 484), (1050, 490), (1150, 480), (1250, 484), (1350, 474), (1450, 480), (1540, 472), (1640, 478)]
    rd = smooth_path(rt + [(1640, WATER), (-20, WATER)])
    s.p(rd, c["ridge"])
    rc = s.clip(rd)
    s.add(f'<g clip-path="url(#{rc})">')
    s.p(path([(1050, 480), (1640, 466), (1640, 540), (1100, 540)]), c["ridge_lit"])
    # two spurs folding down the ridge (big shaded planes, each with a stepped edge), so the ridge has depth
    for (x0, y0, sw) in [(700, 494, 150), (1290, 478, 170)]:
        s.p(path([(x0, y0 + 2), (x0 + 12, y0 + 16), (x0 + 8, y0 + 36), (x0 + 16, y0 + 56), (x0 + 12, y0 + 80),
                  (x0 - sw, y0 + 80), (x0 - sw * 0.55, y0 + 40), (x0 - sw * 0.2, y0 + 14)]),
            mix(c["ridge"], KI["fir_far"]["shade"], 0.45))
    s.p(path([(250, 520), (420, 508), (600, 506), (560, 524), (420, 532), (300, 530)]), c["ridge_meadow"])
    s.add("</g>")


def spire_bank(s, x0, x1, body_y, I, seed, h=(20, 50), w=(12, 24), run=(3, 7), dip=(30, 90), lit_edge=True,
               low=None, skip=None, step=(0.82, 1.0)):
    """A forest bank seen across the water: a flat body whose top line is runs of countable spire tips of varied
    height and width (gaps where the bank dips), the body in two flat tones, a lit edge on each tip's sun side."""
    g = random.Random(seed)
    top = [(x0, WATER - 4), (x0 + 30, body_y(x0 + 30) + 14)]
    x0_ = x0
    x0 = x0 + 30
    tips = []
    x = x0
    while x < x1:
        n = g.randint(*run)
        for _ in range(n):
            ww = g.uniform(*w)
            hh = g.uniform(*h) * (g.uniform(1.15, 1.35) if g.random() < 0.12 else 1.0)
            if skip and skip(x + ww / 2):
                hh *= 0.35
            by = body_y(x + ww / 2)
            tx = x + ww * g.uniform(0.42, 0.58)
            # a fir spire: full width at its foot, one tier notch on each side, a sharp leader
            pl = [(x, by), (tx - ww * 0.22, by - hh * 0.46), (tx - ww * 0.33, by - hh * 0.44), (tx - ww * 0.06, by - hh * 0.86),
                  (tx, by - hh)]
            pr = [(tx + ww * 0.07, by - hh * 0.87), (tx + ww * 0.34, by - hh * 0.45), (tx + ww * 0.23, by - hh * 0.47),
                  (x + ww, by)]
            top += pl + pr
            tips.append((pl, pr, tx, by, hh))
            x += ww * g.uniform(*step)
        # a dip: the bank's body shows between runs
        d = g.uniform(*dip)
        top.append((x + d * 0.5, body_y(x + d * 0.5) + g.uniform(2, 8)))
        x += d
    top += [(x1 - 4, body_y(x1) + 14), (x1 + 26, WATER - 4)]
    x0 = x0_
    body = path(top + [(x1, WATER + 2), (x0, WATER + 2)])
    s.p(body, I["mid"])
    bc = s.clip(body)
    s.add(f'<g clip-path="url(#{bc})">')
    if low is not None:
        s.p(path([(xx, low(xx)) for xx in range(int(x0), int(x1) + 9, 8)] + [(x1, WATER + 2), (x0, WATER + 2)]), I["shade"])
    s.add("</g>")
    if lit_edge:
        for (pl, pr, tx, by, hh) in tips:
            # the sun side of the upper half of each tip, a narrow lit sliver
            s.p(path([pl[-1], pr[0], pr[1], pr[2], (tx + ww * 0.36, by - hh * 0.06), (tx + ww * 0.08, by - hh * 0.4),
                      (tx + 0.6, by - hh * 0.8)]), I["lit"])
    return tips


def forest(s, c, KI, mode):
    """Across the water: a far blue-green bank on the ridge, a meadow clearing above the lodge, the near dark bank
    with a dip behind the lodge, three white snags, a thin calm meadow strip at the shore."""
    def far_y(x):
        return 548 + 7 * math.sin(x / 140.0) + 5 * math.sin(x / 53.0 + 1)
    for (xa, xb, sd) in [(-20, 660, 7), (980, 1640, 8)]:
        spire_bank(s, xa, xb, far_y, KI["fir_far"], sd, h=(18, 40), w=(18, 28), run=(2, 5), dip=(50, 150),
                   step=(0.6, 0.8), low=lambda x: far_y(x) + 30 + 6 * math.sin(x / 90.0))
    # the meadow clearing behind the lodge (Paradise's meadows), rising as a gentle lit slope over the far bank
    cl = [(250, 640), (290, 600), (340, 584), (400, 578), (470, 580), (540, 588), (600, 604), (650, 640)]
    s.p(smooth_path(cl), c["clearing"])

    def near_y(x):
        y = 610 + 6 * math.sin(x / 110.0) + 4 * math.sin(x / 41.0)
        if 300 < x < 610:                      # the bank dips behind the lodge (its clearing)
            y += 30 * math.sin(math.pi * (x - 300) / 310) ** 0.6
        return y

    def skip(x):
        return 330 < x < 580
    spire_bank(s, -20, 1640, near_y, KI["fir_near"], 11, h=(40, 76), w=(26, 40), run=(3, 6), dip=(36, 100), step=(0.55, 0.75),
               low=lambda x: near_y(x) + 26 + 5 * math.sin(x / 70.0), skip=skip)
    for (x, h_, sd) in [(748, 74, 1), (772, 58, 2), (1192, 70, 3)]:
        ly_ = near_y(x) + 16
        s.add(f'<g transform="translate({x},{ly_}) skewX({(-5, 3, 4)[sd - 1]}) translate({-x},{-ly_})">')
        kr.snag(s, x, ly_, h_ * 0.82, {k_: mix(v_, KI["fir_near"]["mid"], 0.22) for k_, v_ in KI["snag"].items()}, sd)
        s.add("</g>")
    # the thin far-shore meadow strip at the water, breaking where the forest comes down to it
    rm = random.Random(73)
    for (xa, xb) in [(-10, 230), (690, 1640)]:
        top_m = []
        for x in range(xa, xb + 1, 10):
            u = (x - xa) / (xb - xa)
            th = (4 + 2 * math.sin(x / 31.0) + rm.uniform(0, 2) + 3 * math.sin(math.pi * u)) * min(1.0, u * 7, (1 - u) * 7)
            top_m.append((x, WATER - 2 - th))
        s.p(path(top_m + [(xb, WATER + 2), (xa, WATER + 2)]), c["meadow"])


def hamlet(s, c, KI, mode, lights):
    """The life cluster on a meadow shelf across the lake, left of centre: the lodge, two log cabins, firs around
    them, a trail to the shore and the flagpole (the flag itself waves after the mirror). Returns the chimney top
    and the flagpole foot."""
    night = mode == "night"
    shore = WATER - 2
    shelf = [(232, WATER + 10), (262, shore - 12), (320, shore - 26), (400, shore - 34), (480, shore - 36), (560, shore - 30),
             (630, shore - 16), (676, shore - 4), (690, WATER + 10)]
    shd = smooth_path(shelf)
    s.p(shd, c["shelf"])
    shc = s.clip(shd)
    s.add(f'<g clip-path="url(#{shc})">')
    s.p(smooth_path([(540, shore - 40), (610, shore - 22), (680, shore - 4), (700, WATER + 12), (500, WATER + 12),
                     (560, shore - 16)]), c["shelf2"])
    s.add("</g>")
    I_T = KI["fir_bank"]
    # firs behind the buildings (bases on the shelf's back edge), one in front
    for (x, h_, sd, kind) in [(266, 66, 1, "f"), (340, 86, 2, "f"), (362, 64, 3, "h"), (520, 78, 4, "f"), (604, 92, 5, "f"),
                              (628, 66, 6, "h"), (656, 56, 7, "f")]:
        y_ = shore - 18 - 14 * math.sin(math.pi * min(1.0, max(0.0, (x - 240) / 450)))
        if kind == "h":
            kr.hemlock(s, x, y_, h_, I_T, 300 + sd, 1)
        else:
            kr.subalpine_fir(s, x, y_, h_, I_T, 300 + sd, 1)
    I_L = KI["lodge"]
    chim = RA.lodge(s, 380, shore - 30, 96, I_L, night=night, lights=lights)
    RA.cabin(s, 272, shore - 14, 32, I_L, night=night, lights=lights)
    RA.cabin(s, 536, shore - 24, 27, I_L, night=night, lights=lights)
    # the trail from the lodge's door down across the shelf to the shore
    kr.subalpine_fir(s, 664, shore - 4, 40, I_T, 318, 1)
    return chim, (580.0, shore - 26)


def bus_and_island(s, c, KI, mode):
    """The park road along the right far shore, the 1930s tour bus on it, and the tree island it comes out from."""
    xs = list(range(1012, 1650, 10))
    s.p(path([(x, ROAD_Y - 1.6) for x in xs] + [(x, ROAD_Y + 2.2) for x in xs[::-1]]), c["road"])
    s.p(path([(x, ROAD_Y + 1.4) for x in xs] + [(x, ROAD_Y + 2.4) for x in xs[::-1]]), mix(c["road"], c["meadow"], 0.5))
    mopen(s, "park-bus", "trains")
    if "park-bus" in PROBE:
        RA.bus_probe(s, BUS_SPAN[0], BUS_SPAN[1], ROAD_Y)
    else:
        RA.park_bus(s, BUS_X, ROAD_Y, mode)
    mclose(s)
    # the tree island: a turf knoll on the shore with a few firs and a hemlock; the road runs behind it
    kn = [(984, WATER + 3), (994, WATER - 14), (1010, WATER - 32), (1036, WATER - 41), (1070, WATER - 43), (1100, WATER - 38),
          (1120, WATER - 26), (1136, WATER - 10), (1150, WATER + 3)]
    knd = smooth_path(kn)
    s.p(knd, mix(c["shelf"], KI["fir_near"]["mid"], 0.45))
    knc = s.clip(knd)
    s.add(f'<g clip-path="url(#{knc})">')
    s.p(smooth_path([(1080, WATER - 34), (1120, WATER - 16), (1146, WATER + 4), (1060, WATER + 4), (1090, WATER - 16)]),
        mix(c["shelf2"], KI["fir_near"]["shade"], 0.45))
    s.add("</g>")
    I_T = KI["fir_bank"]
    for (x, h_, sd, kind) in [(1024, 52, 1, "f"), (1048, 74, 2, "f"), (1066, 58, 3, "h"), (1088, 66, 4, "f"), (1108, 44, 5, "f")]:
        y_ = WATER - 20 - 10 * math.sin(math.pi * (x - 990) / 150)
        if kind == "h":
            kr.hemlock(s, x, y_, h_, I_T, 400 + sd, 1)
        else:
            kr.subalpine_fir(s, x, y_, h_, I_T, 400 + sd, 1)


def mix(a, b, t):
    return kr.galib.mix(a, b, t)


# the near bank, alternative B (from the photographs ref-1 and ref-3; report.md "What the photographs show"):
# a LOW bank of sedge and heather ending in a dark peaty lip over the water; the lake comes to the last tenth of the
# frame in the middle. One tight clump of narrow subalpine firs at the LEFT edge (the framing mass, cut by the frame)
# with red-green huckleberry at its foot; a sedge spit reaching into the lake (ref-1's sedge tongue, ref-3's spit);
# a small pale gravel patch with a few flat stones at the waterline (ref-1); one swaying sedge clump on the right.
# No people, no boardwalk, no animals, nothing tall on the right.
BK = [(-10, 872), (90, 882), (200, 906), (290, 936), (380, 970), (480, 988), (640, 990), (900, 988), (1080, 982),
      (1200, 968), (1290, 950), (1380, 938), (1500, 932), (1610, 928)]
SEDGE = (1330, 955, 46)                  # the swaying sedge clump at the right (x, foot y, height)
# the spit: its top edge from the bank out to the tip, then its near edge back to the bank (a bay of water between)
SPIT_TOP = [(236, 914), (320, 920), (410, 928), (490, 935), (546, 941), (566, 946)]
SPIT_BOT = [(566, 946), (548, 952), (500, 956), (440, 960), (380, 963)]


def bank_y(x):
    for (xa, ya), (xb, yb) in zip(BK, BK[1:]):
        if xa <= x <= xb:
            u = (x - xa) / (xb - xa)
            u = u * u * (3 - 2 * u)
            return ya + (yb - ya) * u
    return BK[-1][1] if x > 0 else BK[0][1]


NB_NOON = dict(
    sedge=dict(lit="#bcbc68", mid="#98a24e", shade="#6c7a36"),
    heather=dict(lit="#7e9044", mid="#5e7238", shade="#46582a"),
    peat=dict(lip="#3a3426", deep="#28241c", wet="#1f2c48"),
    huck=dict(lit="#a2b25a", mid="#6a8638", shade="#3a4e24", red="#a8462e", red_sh="#6a2c22", red_lit="#d06c42"),
    stone=dict(lit="#cfc6b8", mid="#a89e92", shade="#7c7268"),
    gravel="#a89e8a",
    gravel_sh="#857a68",
    fir=dict(lit="#5c8650", mid="#2e5440", shade="#17301f"),
)


def nb_inks(mode):
    if mode == "noon":
        return NB_NOON
    k, lk, to = (0.84, 0.76, "#0c1036") if mode == "night" else (0.32, 0.22, "#6a3a5a")
    out = {}
    for key, v in NB_NOON.items():
        if isinstance(v, dict):
            out[key] = {a: mix(b, to, lk if a == "lit" else k) for a, b in v.items()}
        else:
            out[key] = mix(v, to, k)
    return out


def near_bank(s, c, KI, mode, W, H):
    lt = 1
    N = nb_inks(mode)
    top = [(x, bank_y(x)) for x in range(-10, 1621, 8)]
    # the peat lip of the main bank: a thin dark band in the water under the edge, and its dark reflection
    s.p(path([(x, y + 7 + 2 * math.sin(x / 37.0)) for x, y in top] + [(x, y - 2) for x, y in top[::-1]]), N["peat"]["wet"])
    s.p(path([(x, y + 4 + 1.5 * math.sin(x / 23.0)) for x, y in top] + [(1620, H + 10), (-10, H + 10)]), N["peat"]["deep"])
    s.p(path([(x, y + 1) for x, y in top] + [(x, y + 4 + 1.5 * math.sin(x / 23.0)) for x, y in top[::-1]]), N["peat"]["lip"])
    # the bank: heather body, a sedge band along its top (lit on a few stretches of the crest), the foot in shade
    body = path([(x, y) for x, y in top] + [(1620, H + 10), (-10, H + 10)])
    s.p(body, N["heather"]["mid"])
    bc = s.clip(body)
    s.add(f'<g clip-path="url(#{bc})">')
    s.p(path([(x, y - 1) for x, y in top] + [(x, y + 9 + 7 * math.sin(x / 160.0 + 1) ** 2) for x, y in top[::-1]]),
        N["sedge"]["mid"])
    s.p(path([(x, y - 1) for x, y in top] + [(x, y - 1 + 4.5 * max(0.0, math.sin(x / 75.0 + 0.6)) ** 0.6)
                                             for x, y in top[::-1]]), N["sedge"]["lit"])
    s.p(path([(x, max(y + 30, 1004 + 6 * math.sin(x / 190.0))) for x, y in top] + [(1620, H + 10), (-10, H + 10)]),
        N["heather"]["shade"])
    # two long calm lenses in the heather (its next tone), one each side, so the bank is a surface and not a band
    for (xa, xb, yy, th) in [(70, 250, 954, 8), (1270, 1450, 978, 7)]:
        s.p(smooth_path([(xa, yy), ((xa + xb) / 2, yy - th), (xb, yy + 2), ((xa + xb) / 2, yy + th * 0.4)]),
            N["heather"]["lit"])
    s.add("</g>")
    # the spit (after the main bank, closing along the bank's own sedge band so its root has no seam): its dark
    # reflection and peat lip along its near edge, the sedge body, the lit crest
    root = [(x, bank_y(x) + 7) for x in (370, 330, 290, 250)]
    edge = [(566 - 8 * i, 0.0) for i in range(17)]          # x from the tip back to the bay's head (x 438)
    eyf = crest_fn([(x, y) for x, y in SPIT_BOT[::-1]])

    def strip(d0, d1, ink, x_end):
        pts = [(x, eyf(x)) for x, _ in edge if x >= x_end]
        tp = [min(1.0, (x - x_end) / 50.0) * min(1.0, 0.3 + (566 - x) / 22.0) for x, _ in pts]
        s.p(smooth_path([(x, y + d0 * t) for (x, y), t in zip(pts, tp)]
                        + [(x, y + d1 * t) for (x, y), t in list(zip(pts, tp))[::-1]], close=True), ink)
    strip(1.0, 10.0, N["peat"]["wet"], 452)
    strip(-1.0, 4.0, N["peat"]["lip"], 440)
    s.p(smooth_path(SPIT_TOP + [(x, y - 0.5) for x, y in SPIT_BOT[1:-1]] + [(416, 966)] + root, close=True),
        N["sedge"]["mid"])
    s.p(smooth_path(SPIT_TOP[:-1] + [(528, 942), (450, 936), (360, 930), (270, bank_y(270) + 3)], close=True),
        N["sedge"]["lit"])
    # the gravel patch at the waterline right of the spit (ref-1): pale mud and gravel, three flat stones half in it
    gx0, gx1 = 600, 720
    gtop = [(x, bank_y(x) - 2.5 * math.sin(math.pi * (x - gx0) / (gx1 - gx0)) ** 0.7) for x in range(gx0, gx1 + 1, 8)]
    s.p(smooth_path(gtop + [(gx1 - 30, bank_y(gx1) + 6), (gx0 + 40, bank_y(gx0) + 8)], close=True), N["gravel"])
    for k, (x_, w_, dy_) in enumerate([(630, 34, 5), (670, 20, 8), (704, 26, 3)]):
        RB.slab(s, x_, bank_y(x_) + dy_, w_, N["stone"], 60 + k, lt, wet=N["gravel_sh"])
    # ---- the framing clump at the left edge: tall narrow firs (a darker back row) and a young one, cut by the frame
    IF = N["fir"]
    IB = dict(IF, mid=mix(IF["mid"], IF["shade"], 0.45), lit=IF["mid"])
    for (x, hh, sd, ln) in [(18, 560, 5, 0.003), (86, 440, 6, -0.004), (150, 330, 8, 0.004)]:
        RB.frame_fir(s, x, bank_y(x) + 4, hh, IB, sd, lt, lean=ln)
    RB.frame_fir(s, 214, bank_y(214) + 6, 300, IB, 12, lt, lean=-0.003)       # a fourth back-row fir: a broader foot
    for (x, hh, sd, ln) in [(-22, 650, 1, 0.004), (52, 520, 2, -0.006), (122, 360, 3, 0.008), (92, 280, 7, -0.006),
                            (176, 190, 4, -0.004), (246, 240, 13, 0.005), (272, 120, 14, -0.006)]:
        RB.frame_fir(s, x, bank_y(x) + 10, hh, IF, sd, lt, lean=ln)
    # huckleberry at the clump's foot: rounded summer-green mounds seated into the bank (notes.md: scarlet only in
    # autumn), a little red new growth on two of them; one low mound cut by the right edge
    hg = mix(N["heather"]["shade"], N["peat"]["deep"], 0.35)
    for (x, w, h, sd, red, dy) in [(14, 132, 54, 1, False, 16), (136, 104, 46, 2, True, 18), (300, 64, 28, 3, False, 14),
                                   (1584, 104, 42, 4, True, 14)]:
        RB.huck_mound(s, x, bank_y(x) + dy, w, h, N["huck"], sd, lt, blush=red, ground=hg)
    # one flat stone at the right lip, half in the water beside the sedge clump
    RB.slab(s, 1404, bank_y(1404) + 1, 40, N["stone"], 71, lt, wet=N["peat"]["wet"])
    # low sedge tufts along the lip (countable: five), the middle of the bank kept calm
    for k, (x, h) in enumerate([(272, 28), (520, 20), (1262, 26), (1456, 30), (1514, 22)]):
        yb = (942 if x == 520 else bank_y(x) + 6)
        RB.sedge(s, x, yb, h, N["sedge"], 200 + k, lt, n=6)
    # near accents at the bottom corners (sized by nearness): a low flat stone seated in the heather at the left,
    # a big sedge tuft beside it and one at the right corner
    s.p(smooth_path([(104, 1006), (130, 990), (210, 988), (234, 1004), (200, 1014), (130, 1014)]), hg)
    RB.slab(s, 168, 1006, 104, N["stone"], 72, lt, wet=hg)
    RB.seat_lip(s, 168, 999, 130, N["heather"]["shade"], 72)
    RB.sedge(s, 250, 1010, 40, N["sedge"], 230, lt, n=8)
    RB.sedge(s, 1496, 1014, 44, N["sedge"], 231, lt, n=8)
    # ---- the swaying sedge clump on the right (frames in the app: a slow breeze across the bank)
    x_, y_, h_ = SEDGE
    u_ = ANIM.get("near-sedge", 0.0)
    lean = -(2.4 + 2.4 * math.sin(TAU * u_) + 0.6 * math.sin(TAU * 2 * u_ + 1.0))
    mopen(s, "near-sedge", "plants")
    s.add(f'<g transform="translate({x_},{y_}) skewX({lean:.3f}) translate({-x_},{-y_})">')
    RB.sedge(s, x_, y_, h_, N["sedge"], 9, lt, n=11, spread=1.1)
    s.add("</g>")
    mclose(s)


TAU = 2 * math.pi

if __name__ == "__main__":
    t = render_all(build, "rainier", "dawn", frame=FRAME)
    print("mean s", sum(t) / len(t))
