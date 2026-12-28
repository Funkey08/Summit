"""Aconcagua from Mirador Horcones (January climbing season), as a golden-age travel poster.

Run: GA_OUT=... nice uv run --with numpy --with pillow --with skia-python python aconcagua.py
References: references/aconcagua/notes.md; ref-1 (the viewpoint: the broad south face closing the Horcones V, a long
gently humped snowy crest, the summit left of the massif's centre, snow on the upper third as a crust, a big slanting
snowfield left and a hanging glacier right, 2,000 m of dark grey-violet ribbed rock below; a smooth brown-olive left
wall, a darker broken right wall with violet ribs and rust gullies; gold coiron in front), ref-2/ref-5 (Laguna de
Horcones with a green vega rim mirroring the face), ref-4 (white ice bands over purple-brown rock), ref-6 (log-rail
fence and carved park sign). Culture: ranger hut + boardwalk, guanacos, condor, the arrieros' mule train, Argentine
flag (light blue / white / light blue with the gold sun), Mendoza's ochre, rust and violet mineral bands.
The skyline is hand-traced from ref-1 (ref px mapped by the summit point and one scale, poster pitfall: a traced
skyline beats the data ridge for a wall seen end-on), summit at 60% of the width.
Moving elements are wrapped in <g id="motion-..."> groups: condor, mules, flag, glints, plume, stars, windows.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
from poster import Svg, path, smooth_path, stars, rasterise, cloud_mass, OUT  # noqa: E402
from denali import flutes  # noqa: E402
import galib as g  # noqa: E402
from andes_marks import mo, mc  # noqa: E402

PEAK = "aconcagua"
SXR, SYR, K = 392.0, 211.0, 1.7   # summit in ref-1 px, scale to the design frame
SX, SY = 960.0, 236.0             # summit in the design frame (60% of 1600)
FOOT = 712.0                       # foot of the face on the valley floor

# ref-1 skyline (960x720 px), left end hidden behind the left crag, right end behind the right wall
REF = [(40, 352), (78, 332), (100, 322), (130, 306), (150, 296), (168, 302), (195, 287), (228, 278), (258, 262),
       (285, 246), (305, 233), (330, 228), (352, 220), (375, 213), (392, 211), (412, 216), (432, 222), (450, 219),
       (470, 224), (492, 218), (512, 213), (530, 214), (550, 220), (575, 226), (600, 234), (625, 240), (650, 247),
       (668, 262), (690, 275), (715, 285), (745, 294), (790, 300), (850, 306)]


def to_design(x, y):
    return SX + (x - SXR) * K, SY + (y - SYR) * K


SKY = [to_design(x, y) for x, y in REF]


def crest(x):
    for (xa, ya), (xb, yb) in zip(SKY, SKY[1:]):
        if xa <= x <= xb:
            return ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
    return SKY[0][1] if x < SKY[0][0] else SKY[-1][1]


PAL = {
    "noon": dict(
        sky=[(0, "#1d48b0"), (0.55, "#3a72cc"), (1, "#9cc0e2")],
        rock="#6a5c78", rock_sh="#4a4262", rock_lit="#8a7e98", rock_lo="#7a6470", moraine="#a4949a",
        snow="#fbfaf4", snow_sh="#b4c0e0",
        crag="#5a4652", crag_sh="#3e3240",
        wl="#9a7a52", wl_sh="#7e6244", wl_band="#a86a48",
        wr="#6e5466", wr_sh="#4e3c50", wr_rust="#a05a40", wr_front="#8c7a4e", wr_front_sh="#6e5e3e",
        floor="#c4b8ac", floor2="#aea092", river="#c6d4d4", vega="#6aa04a", vega_sh="#4e7e3a",
        terr="#b8963e", terr2="#9e7c34", gold="#e0b444", gold_sh="#a8802e", cush="#8a9670", cush_sh="#68745a",
        stone="#a8988e", stone_sh="#6e605e", rust_stone="#a2644a",
        water_top="#4a8aa8", water_bot="#2e6a8a", mirror_tint="#3a7a9a", mirror_a=0.35,
        hut="#d8ccb4", hut_sh="#a89a84", roof="#7a4a3a", win="#3a3036", wood="#8a6442", wood_sh="#5e4230",
        guan="#c47a3e", guan_sh="#94582e", belly="#f2e8d8", mule="#5a4436", pack="#d4c4a0", pack2="#9a3a2e",
        condor="#1e1a20", condor_w="#f4f0e8", cloud="#ffffff", cloud_sh="#c8d2e6",
        flag_b="#74acdf", flag_w="#ffffff", sun="#f6b40e",
        moon=None, lamp=None),
    "night": dict(
        sky=[(0, "#060a26"), (0.55, "#152056"), (1, "#2e3a7a")],
        rock="#2e2c58", rock_sh="#1e1c44", rock_lit="#40407a", rock_lo="#2a2650", moraine="#3c3a68",
        snow="#dce2fa", snow_sh="#8c94cc",
        crag="#1c1a3a", crag_sh="#121030",
        wl="#2e2c52", wl_sh="#242246", wl_band="#34284e",
        wr="#22203e", wr_sh="#181632", wr_rust="#2e2242", wr_front="#2a2a4a", wr_front_sh="#20203e",
        floor="#46467a", floor2="#3a3a6a", river="#7a84b8", vega="#1e3040", vega_sh="#16263a",
        terr="#2e2c4c", terr2="#262440", gold="#5a5470", gold_sh="#36324e", cush="#2c3048", cush_sh="#20243a",
        stone="#4e4c76", stone_sh="#22203e", rust_stone="#3e3254",
        water_top="#1c2a5a", water_bot="#101a44", mirror_tint="#101a48", mirror_a=0.45,
        hut="#3a3a5e", hut_sh="#2a2a4c", roof="#24203e", win="#ffcf6a", wood="#2e2a46", wood_sh="#1e1c36",
        guan="#4a3e5a", guan_sh="#30283e", belly="#6a6684", mule="#1e1a30", pack="#3a3858", pack2="#2a2240",
        condor="#0e0c1e", condor_w="#5a5a7a", cloud="#c4cae8", cloud_sh="#5a6094",
        flag_b="#4a5a8e", flag_w="#9aa0c4", sun="#b8964a",
        moon=(1330, 150), lamp="#ffcf6a"),
    "dawn": dict(
        sky=[(0, "#2a3480"), (0.5, "#8a6aa8"), (0.85, "#eeaa8a"), (1, "#f8d29a")],
        rock="#7a5470", rock_sh="#523e5e", rock_lit="#a0707e", rock_lo="#7a5662", moraine="#a08490",
        snow="#ffdcc6", snow_sh="#a89ccc",
        crag="#523a4a", crag_sh="#382a3c",
        wl="#8e6248", wl_sh="#6e4a3e", wl_band="#9a5040",
        wr="#5e4258", wr_sh="#403044", wr_rust="#8a4a3c", wr_front="#7a6046", wr_front_sh="#5c4838",
        floor="#b49e9e", floor2="#9a8488", river="#d8c2c8", vega="#5a7a46", vega_sh="#465e3a",
        terr="#a27a40", terr2="#86623a", gold="#e0a050", gold_sh="#9a6a36", cush="#7a7464", cush_sh="#5c5650",
        stone="#a08886", stone_sh="#5e4a52", rust_stone="#9a5a4a",
        water_top="#9a7aa8", water_bot="#5a5a8e", mirror_tint="#7a6a9a", mirror_a=0.35,
        hut="#d8b8a4", hut_sh="#a08478", roof="#6a3e3a", win="#3a2a2e", wood="#7a5440", wood_sh="#523a30",
        guan="#b46a40", guan_sh="#844a32", belly="#ecd4c8", mule="#4a3634", pack="#c8aa94", pack2="#8a3430",
        condor="#1e1620", condor_w="#ecd8d0", cloud="#ffe2d0", cloud_sh="#c0a0c0",
        flag_b="#74acdf", flag_w="#fff2e8", sun="#f6b40e",
        moon=None, lamp=None),
}


# c2: on galib. Every scene colour is a step of a named, hue-shifted galib ramp (STYLE.md 2): the ramp is built
# with galib.ramp_from around the photo colour (the c1 hand inks above are kept only as the ramps' mid colours),
# and each drawing key reads one step of it.
RAMPS = {  # galib ramp: (mid key in PAL, {drawing key: step})
    "rock": ("rock", dict(rock_lit=0, rock=1, rock_sh=2, crag_sh=3)),
    "granite": ("rock_lo", dict(rock_lo=1, crag=2)),
    "slate": ("wr", dict(wr=1, wr_sh=2)),
    "earth": ("wl", dict(wl=1, wl_sh=2, wr_front=1, wr_front_sh=2)),
    "roof": ("wl_band", dict(wl_band=1, rust_stone=1, wr_rust=2, pack2=2, roof=3)),
    "thatch": ("terr", dict(terr=1, terr2=2)),
    "sand": ("floor", dict(floor=1)),
    "stone": ("stone", dict(moraine=1, stone=1, floor2=1, stone_sh=3)),
    "meadow": ("vega", dict(vega=1, vega_sh=2)),
    "hill": ("gold", dict(gold=1, gold_sh=2)),
    "broadleaf": ("cush", dict(cush=1, cush_sh=2)),
    "wall": ("hut", dict(belly=0, hut=1, hut_sh=2)),
    "wood": ("wood", dict(wood=1, wood_sh=2, mule=3)),
    "palm": ("guan", dict(guan=1, guan_sh=2)),
    "tin": ("pack", dict(pack=0)),
}


def inks(mode):
    """-> (galib Palette, the drawing-key dict) for one time of day."""
    old = PAL[mode]
    over = {}
    for ramp, (mid, _) in RAMPS.items():
        over[ramp] = g.ramp_from(old[mid], n=len(g._BASE[mode][ramp]), spread={"night": 0.22, "dawn": 0.32}.get(mode, 0.42))
    if mode != "night":
        over.update(flag_blue="#74acdf", flag_yellow="#f6b40e")
    P = g.palette(mode, **over)
    c = {}
    for ramp, (_, keys) in RAMPS.items():
        for k, st in keys.items():
            c[k] = P.ink(ramp, st)
    c.update(snow=P.ink("snow", 0), snow_sh=P.ink("snow", 2), cloud=P.ink("cloud", 0), cloud_sh=P.ink("cloud", 2),
             river=P.ink("ice", 0), water_top=P.ink("water", 1), water_bot=P.ink("water", 2),
             mirror_tint=P.ink("water", 2), mirror_a=old["mirror_a"], win=P["win"], condor=P["bird"],
             condor_w=P.ink("cloud", 0), flag_b=P["flag_blue"], flag_w=P["flag_white"], sun=P["flag_yellow"],
             moon=old["moon"], lamp=P["lamp"] if P.night else None)
    return P, c


def massif(s, c):
    """The south face: violet-grey rock shaded flute by flute (morning light from the right), a crest crust of snow,
    the big slanting snowfield left of the summit, the hanging glacier right, ice ledges lower down."""
    top = [(-20, SKY[0][1] + 30)] + SKY + [(1620, SKY[-1][1] + 10)]
    d = path(top + [(1620, FOOT + 40), (-20, FOOT + 40)])
    s.p(d, c["rock"])
    cid = s.clip(d)
    s.add(f'<g clip-path="url(#{cid})">')
    # lower face: warmer brown-violet (ref-1/ref-4), a soft gradient-free step
    lo = [(x, 470 + 30 * math.sin(x / 140.0) + 0.04 * abs(x - SX)) for x in range(-20, 1641, 60)]
    s.p(smooth_path(lo, close=False) + f" L1620,{FOOT + 40} L-20,{FOOT + 40} Z", c["rock_lo"])
    flutes(s, crest, SX, SY, FOOT, dict(snow_shade=c["rock_sh"], snow=c["rock"]), random.Random(11))
    # c2: the lower face's ribbed structure (ref-1/ref-4): broad buttresses pointing UP from the moraine, each a
    # lit east plane (light from the right) and a narrower shaded west plane, zigzag outer edges, their feet hidden
    # in the moraine; bays of the plain lower-face ink between them (never streaks, never panels ending mid-face)
    rbt = random.Random(41)
    for ax, ay, wl, wr_, lean in [(470, 500, 60, 150, -30), (690, 470, 70, 170, 0), (900, 456, 60, 150, 20),
                                  (1120, 480, 60, 160, 40)]:
        foot = FOOT + 30
        ts = (0, 0.25, 0.5, 0.75, 1)
        ridge_pts = [(ax + lean * t + rbt.uniform(-4, 4) * (0 < t < 1), ay + (foot - ay) * t) for t in ts]
        # blunt asymmetric shoulder on top (long gentle rise on the lit side, short drop on the shade side):
        # pointed apexes read as pyramids
        lit_edge = [(px + 34 + (wr_ - 34) * t ** 0.8 + rbt.uniform(-6, 6) * (0 < t < 1), py + 10 + 14 * t)
                    for (px, py), t in zip(ridge_pts, ts)]
        sh_edge = [(px - 12 - (wl - 12) * t ** 0.8 + rbt.uniform(-5, 5) * (0 < t < 1), py + 8 + 10 * t)
                   for (px, py), t in zip(ridge_pts, ts)]
        s.p(path(ridge_pts + lit_edge[::-1]), c["rock"])
        s.p(path(ridge_pts + sh_edge[::-1]), c["crag"])
    # (c1 drafts: separate lit rib planes ending mid-face read as hanging panels; dropped)
    r = random.Random(5)
    # the crest crust: deeper under the summit, thin on the wings, ragged blunt lower edge
    cap = []
    x = -20.0
    while x < 1625:
        k = math.exp(-((x - SX - 80) / 330.0) ** 2)
        cap.append((x, crest(x) + r.uniform(16, 30) + 46 * k))
        x += r.uniform(18, 34)
    s.p(path([(x_, crest(x_) - 10) for x_, _ in cap] + cap[::-1]), c["snow"])

    def field(ref_pts):
        return [to_design(x, y) for x, y in ref_pts]
    # ref-1 snowfields (ref px): the lit slanting field left of the summit, the hanging glacier right with its
    # tongue, the lower-left subsidiary snow, and a few ice ledges across the middle face
    fields = [
        [(252, 300), (290, 268), (335, 250), (372, 250), (400, 262), (360, 280), (320, 300), (285, 322), (258, 326)],
        [(462, 262), (520, 250), (600, 262), (660, 280), (700, 300), (690, 318), (640, 326), (602, 332), (590, 352),
         (566, 360), (548, 344), (520, 330), (490, 302), (468, 290)],
        [(100, 323), (130, 307), (150, 297), (168, 303), (195, 288), (202, 300), (178, 330), (150, 360), (120, 378),
         (98, 372)],
    ]
    for f in fields:
        pts = field(f)
        s.p(path(pts), c["snow"])
        # the lower/left rim of each field in shade (light from the right)
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        sh = [p for p in pts if p[0] < cx + 10 and p[1] > cy - 6]
        if len(sh) >= 3:
            sh = sorted(sh, key=lambda p: p[0])
            inner = [(px + (cx - px) * 0.25, py + (cy - py) * 0.45) for px, py in sh][::-1]
            s.p(path(sh + inner), c["snow_sh"])
    # c1 polish: the big hanging glacier right of the summit curls over its lower lip -- its lower third in shade
    # under a wavy serac line (clipped to the glacier), so the white field has a top plane and a front
    gl = field(fields[1])
    gc = s.clip(path(gl))
    gy = [(x, 0) for x in range(int(min(p[0] for p in gl)) - 10, int(max(p[0] for p in gl)) + 20, 24)]
    wave = [(x, SY + (300 - SYR) * K + 12 * math.sin(x / 37.0) + 0.06 * (x - SX)) for x, _ in gy]
    s.add(f'<g clip-path="url(#{gc})">')
    s.p(path(wave + [(wave[-1][0], 700), (wave[0][0], 700)]), c["snow_sh"])
    s.add("</g>")
    # snow shade: the west-facing sides of the summit block, the second hump and the left peak, each hung from the
    # skyline itself (a shade facet that stops short of the crest reads as a floating panel)
    def lee(xr, xl, depth):
        top = [(x, crest(x) + 1) for x in range(int(xr), int(xl) - 1, -8)]
        bot = [(xl - 6, crest(xl) + depth * 0.5), (xl + (xr - xl) * 0.35, crest(xl) + depth),
               (xl + (xr - xl) * 0.8, crest(xr) + depth * 0.7), (xr + 4, crest(xr) + depth * 0.3)]
        return top + bot
    shades = [lee(SX, SX - 200, 70), lee(SX + 205, SX + 130, 46), lee(to_design(150, 296)[0],
                                                                    to_design(112, 316)[0], 60)]
    for sh in shades:
        s.p(path(sh), c["snow_sh"])
    # couloir streaks from the crust (uneven groups, narrow at the top widening to a blunt foot)
    x = 250.0
    while x < 1500:
        k = math.exp(-((x - SX) / 300.0) ** 2)
        if False:  # c1: couloir streaks read as hanging posts at this size; dropped
            y0 = crest(x) + 12 + 30 * k
            ln = r.uniform(40, 90) * (0.7 + 0.5 * k)
            w = r.choice([10, 14, 18])
            lean = (x - SX) / 900.0
            pts_l, pts_r = [], []
            for kk in range(6):
                t = kk / 5
                hw = w * (0.25 + 0.75 * t ** 0.7) * 0.5 + 0.8
                xx = x + lean * ln * t + r.uniform(-1.5, 1.5)
                pts_l.append((xx - hw, y0 + ln * t))
                pts_r.append((xx + hw, y0 + ln * t))
            s.p(path(pts_l + pts_r[::-1]), c["snow"])
            s.p(path(pts_l + [(p[0] + (q[0] - p[0]) * 0.4, p[1]) for p, q in zip(pts_l, pts_r)][::-1]), c["snow_sh"])
        x += r.uniform(40, 110)
    # moraine and debris cones at the foot
    s.p(smooth_path([(-20, FOOT - 20)] + [(x, FOOT - 26 + 10 * math.sin(x / 90.0)) for x in range(80, 1600, 120)]
                    + [(1620, FOOT - 20)], close=False) + f" L1620,{FOOT + 40} L-20,{FOOT + 40} Z", c["moraine"])
    s.add("</g>")


def crag_left(s, c):
    # c3 polish: on galib.cliff_face (a few unequal diagonal facets with broken tops and bedding ledges) -- the
    # audit/style review read every set of parallel gullies here as organ pipes / a barcode
    pts = [(-20, 318), (60, 330), (140, 346), (210, 372), (270, 404), (330, 446), (380, 500), (430, 560)]

    def ctop(x):
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / (xb - xa)
        return pts[0][1] if x < pts[0][0] else pts[-1][1]
    g.cliff_face(s, ctop, -20, 430, 760, c["crag"], c["crag_sh"], seed=13, light=1, n=4, dip=0.1, beds=2)
    return
    pts = [(-20, 318), (60, 330), (140, 346), (210, 372), (270, 404), (330, 446), (380, 500), (430, 560), (430, 760),
           (-20, 760)]
    s.p(smooth_path(pts), c["crag"])
    cid = s.clip(smooth_path(pts))
    s.add(f'<g clip-path="url(#{cid})">')
    r = random.Random(3)
    # c3: three gullies of different width, lean and reach plus one lit rib (audit/style: seven evenly spaced
    # gullies read as ruled organ-pipe stripes; ref-1 shows a smooth brown slope with a few breaks)
    for (x0, w0, dx, y1) in [(28, 18, 70, 640), (150, 46, 120, 700), (300, 26, 60, 560)]:
        s.p(path([(x0, 300), (x0 + w0, 300), (x0 + w0 + dx + r.uniform(0, 20), y1), (x0 + dx * 0.6, y1 + 30)]),
            c["crag_sh"])
    s.p(path([(214, 340), (236, 350), (262, 520), (240, 600), (226, 520)]), c["crag_sh"])
    s.add("</g>")


def wall_right(s, c):
    back = [(1620, 228), (1590, 240), (1560, 262), (1530, 278), (1500, 300), (1470, 322), (1440, 340), (1405, 368),
            (1370, 396), (1330, 432), (1290, 470), (1250, 516), (1215, 566), (1185, 620), (1160, 672), (1130, 720),
            (1100, 760), (1620, 800)]
    d = path(back)
    s.p(d, c["wr"])
    cid = s.clip(d)
    s.add(f'<g clip-path="url(#{cid})">')
    r = random.Random(21)
    # violet ribs with shaded gullies and rust gully floors, falling down-valley (toward the lower left)
    x = 1150.0
    while x < 1660:
        w = r.choice([r.uniform(8, 16), r.uniform(18, 34), r.uniform(36, 60)])
        top = 200
        dx = r.uniform(220, 290)
        s.p(path([(x, top), (x + w * 0.4, top), (x + w - dx, 820), (x - dx - w * 0.5, 820)]), c["wr_sh"])
        if r.random() < 0.4:
            rw = r.uniform(4, 14)
            s.p(path([(x - 2, top + r.uniform(60, 200)), (x + 2, top + 140), (x - dx * 0.8 + rw, 820),
                      (x - dx * 0.8 - rw, 820)]), c["wr_rust"])
        x += r.uniform(40, 130)
    s.add("</g>")
    # the nearer olive-tan front slope of the right wall
    front = [(1000, 820), (1120, 770), (1240, 720), (1360, 668), (1460, 622), (1540, 590), (1620, 566), (1620, 860),
             (1000, 860)]
    s.p(smooth_path(front), c["wr_front"])
    fc = s.clip(smooth_path(front))
    s.add(f'<g clip-path="url(#{fc})">')
    for k, x0 in enumerate([1180, 1330, 1470]):
        s.p(path([(x0, 640), (x0 + 24, 640), (x0 - 60, 860), (x0 - 110, 860)]), c["wr_front_sh"])
    s.add("</g>")


def wall_left(s, c):
    pts = [(-20, 470), (100, 490), (220, 520), (360, 566), (500, 620), (640, 680), (760, 730), (880, 780),
           (980, 820), (980, 900), (-20, 900)]
    d = smooth_path(pts)
    s.p(d, c["wl"])
    cid = s.clip(d)
    s.add(f'<g clip-path="url(#{cid})">')
    # Mendoza mineral bands: strata lying parallel to the crest, wavy, in rust and olive-brown (ref-1, culture)
    def lcrest(x):
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
        return pts[-3][1]
    rb = random.Random(29)
    for k, (dy, th, col) in enumerate([(40, 26, "wl_band"), (96, 14, "wl_sh"), (150, 34, "wl_band")]):
        ph = rb.uniform(0, 6)
        up = [(x, lcrest(x) + dy + 8 * math.sin(x / 70.0 + ph)) for x in range(-20, 1001, 40)]
        dn = [(x, y + th * (0.6 + 0.4 * math.sin(x / 110.0 + ph * 2))) for x, y in up]
        s.p(smooth_path(up + dn[::-1]), c[col], 'fill-opacity="0.6"')
    # (c1 drafts: gully wedges here read as ghost cypresses; the left wall stays a smooth banded slope as in ref-1)
    s.add("</g>")


def floor(s, c):
    # the pale gravel floodplain filling the V up to the foot of the face
    pts = [(520, 712), (640, 700), (760, 706), (880, 698), (1000, 708), (1120, 700), (1240, 712), (1320, 730),
           (1320, 900), (520, 900)]
    s.p(smooth_path(pts), c["floor"])
    s.p(smooth_path([(640, 770), (760, 758), (880, 764), (1000, 752), (1120, 770), (1250, 786), (1250, 900),
                     (640, 900)]), c["floor2"])
    # (moraine hummocks drawn as lenses read as stacked clouds; dropped)
    # the milky braided Rio Horcones: two thin strands parting round gravel islands, widening toward the viewer
    for strand in ([(1010, 714), (990, 736), (950, 760), (905, 786), (870, 816), (850, 850), (842, 900)],
                   [(1004, 740), (1040, 770), (1052, 800), (1030, 834), (1000, 870), (990, 900)],
                   [(950, 760), (930, 790), (960, 820), (1000, 870)]):
        left = [(x - 1.5 - (y - 700) * 0.03, y) for x, y in strand]
        right = [(x + 1.5 + (y - 700) * 0.03, y) for x, y in strand]
        s.p(smooth_path(left, close=False) + " " + " ".join(f"L{x:.1f},{y:.1f}" for x, y in right[::-1]) + " Z",
            c["river"])
    # green vegas where the springs come out
    for (x, y, w) in [(760, 790, 70), (1130, 796, 50), (900, 846, 44)]:
        s.p(smooth_path([(x - w, y), (x - w * 0.5, y - 7), (x + w * 0.6, y - 6), (x + w, y + 1), (x + w * 0.4, y + 6),
                         (x - w * 0.6, y + 6)]), c["vega"])


def mules(s, c, show):
    """The arrieros' mule train on the trail to Confluencia (motion: walks along the valley floor)."""
    mo(s, "mules")
    if show:
        for k in range(5):
            x, y = 790 + k * 22, 786 - k * 4
            s.p(path([(x - 7, y - 9), (x + 6, y - 9), (x + 8, y - 13), (x + 11, y - 13), (x + 10, y - 9), (x + 7, y - 6),
                      (x + 6, y), (x + 4, y), (x + 4, y - 5), (x - 4, y - 5), (x - 4, y), (x - 6, y), (x - 7, y - 6)]),
                c["mule"])
            if k > 0:
                s.p(path([(x - 6, y - 14), (x + 4, y - 14), (x + 5, y - 9), (x - 6, y - 9)]), c["pack"] if k % 2 else c["pack2"])
            else:  # the arriero riding in front, red poncho
                s.p(path([(x - 1, y - 18), (x + 4, y - 18), (x + 6, y - 10), (x - 3, y - 10)]), c["pack2"])
                s.circle(x + 1.5, y - 21, 2.6, c["mule"])
    mc(s)


def lagoon(s, c, massif_svg):
    wy = 856.0
    # far shore nearly straight (seen low across the water), near shore broken by vega tongues
    shore = [(60, 870), (140, 858), (260, 852), (400, 851), (520, 853), (640, 860), (700, 872), (660, 886),
             (600, 884), (560, 898), (470, 902), (420, 916), (330, 914), (250, 920), (180, 908), (110, 904), (50, 888)]
    shape = smooth_path(shore)
    # c3 polish: the vega only on the near and side shores, in tongues of uneven depth (an even lime ring all round
    # read as an outline; audit/style review sev 2)
    rv = random.Random(17)
    s.p(smooth_path([(x, y + 12 if y < 875 else y + rv.uniform(3, 18)) for x, y in
                     [(36, 872), (140, 850), (260, 844), (400, 843), (520, 845), (650, 852), (724, 872), (690, 892),
                      (560, 906), (420, 924), (250, 928), (100, 912), (30, 892)]]), c["vega"])
    s.p(shape, s.vgrad([(0, c["water_top"]), (1, c["water_bot"])], 850, 920))
    cid = s.clip(shape)
    # a squeezed mirror of the face (ref-2: the lagoon mirrors the south face); the foot sits above the far shore
    # so the snow lands in the water
    kq = 0.2
    s.add(f'<g clip-path="url(#{cid})"><g transform="translate(0,{wy - 40}) scale(1,{-kq}) translate(0,{-FOOT})">'
          f'{massif_svg}</g><rect x="0" y="840" width="1600" height="100" fill="{c["mirror_tint"]}" '
          f'fill-opacity="{c["mirror_a"]}"/></g>')
    # (c2: the far-shore vega lip left slivers along the waterline; the vega rim alone carries the shore)
    mo(s, "glints")
    r = random.Random(9)
    for _ in range(14):
        x, y = r.uniform(150, 620), r.uniform(850, 905)
        ln = r.uniform(8, 22)
        s.p(f"M{x - ln / 2:.1f},{y:.1f} Q{x:.1f},{y - 1.2:.1f} {x + ln / 2:.1f},{y:.1f} Q{x:.1f},{y + 0.8:.1f} "
            f"{x - ln / 2:.1f},{y:.1f} Z", "#ffffff" if not c["moon"] else "#f4e6b0", 'fill-opacity="0.55"')
    mc(s)


def tussock(s, x, y, h, c, r):
    """A coiron tussock as ONE spiky fan silhouette (blade tips and valleys in one outline, so the near band
    carries no swarm of tiny blade shapes, STYLE 6), its left/lower part in shade (light from the right)."""
    n = r.randint(4, 7)  # teeth >= ~5 app px wide (STYLE 6 grain)
    w = h * r.uniform(0.85, 1.45)
    lean = r.uniform(-18, 26)  # c3: the Andean wind combs each clump its own way (audit: one starburst stamp)
    # an irregular wind-combed clump: blade tips at uneven angles and lengths, valleys at uneven depths, one side
    # often taller (never the even half-circle fan of c2)
    angs = sorted(r.uniform(-75, 75) for _ in range(n))
    tall = r.choice([-1, 1])
    pts = [(x - w * 0.5, y), (x - w * 0.46, y - h * r.uniform(0.15, 0.35))]
    for i, a0 in enumerate(angs):
        a = math.radians(a0 * 0.85 + lean)
        R = h * r.uniform(0.6, 1.05) * (1 + 0.18 * tall * a0 / 75)
        pts.append((x + math.sin(a) * R * 0.62 * w / h, y - math.cos(a) * R))
        if i < n - 1:
            am = math.radians((a0 + angs[i + 1]) * 0.5 * 0.85 + lean)
            Rv = h * r.uniform(0.32, 0.55)
            pts.append((x + math.sin(am) * Rv * 0.62 * w / h, y - math.cos(am) * Rv))
    pts += [(x + w * 0.46, y - h * r.uniform(0.15, 0.35)), (x + w * 0.5, y)]
    s.p(path(pts), c["gold"])
    # the shaded heart at the base (tips stay one connected lit ink: shaded tips leave tiny lit slivers)
    s.p(smooth_path([(x - w * 0.4, y), (x - w * 0.3, y - h * 0.12), (x + w * 0.02, y - h * 0.16), (x + w * 0.12, y)]),
        c["gold_sh"])


def stone(s, x, y, sz, c, rust=False):
    s.p(path([(x - sz * 1.3, y), (x - sz * 1.1, y - sz * 0.7), (x - sz * 0.2, y - sz * 1.05), (x + sz * 0.8, y - sz * 0.8),
              (x + sz * 1.3, y - sz * 0.2), (x + sz * 1.2, y)]), c["rust_stone"] if rust else c["stone"])
    s.p(path([(x - sz * 1.3, y), (x - sz * 1.1, y - sz * 0.7), (x - sz * 0.4, y - sz * 0.5), (x - sz * 0.1, y)]),
        c["stone_sh"])


def foreground(s, c, H):
    # the lookout terrace: gold coiron steppe on old moraine
    top = [(-20, 900), (200, 918), (460, 930), (720, 900), (900, 876), (1100, 850), (1300, 836), (1460, 840),
           (1620, 830)]
    s.p(smooth_path(top, close=False) + f" L1620,{H + 10} L-20,{H + 10} Z", c["terr"])
    s.p(smooth_path([(-20, 960), (400, 972), (800, 950), (1200, 930), (1620, 920)], close=False)
        + f" L1620,{H + 10} L-20,{H + 10} Z", c["terr2"])
    # the trail to Confluencia: a pale gravel path from the viewer's feet up toward the valley floor (ref-1)
    s.p(smooth_path([(560, H + 10), (640, 990), (760, 940), (850, 905), (905, 884), (950, 872), (958, 876),
                     (918, 892), (880, 912), (820, 948), (740, 996), (700, H + 10)]), c["stone"])
    s.p(smooth_path([(560, H + 10), (640, 990), (760, 940), (850, 905), (905, 884), (950, 872), (930, 884),
                     (860, 916), (760, 960), (660, 1010), (620, H + 10)]), c["stone_sh"])
    r = random.Random(77)
    items = []
    for _ in range(900):
        x = r.uniform(-10, 1610)
        y = r.uniform(870, H + 20)
        ty = 900 if x < 700 else 900 - (x - 700) * 0.075
        if y < ty + 8:
            continue
        if 40 < x < 720 and y < 935:
            continue  # the lagoon
        if y > 896 * H / 1025 and 220 < x < 1380:
            continue  # STYLE 3: the calm foot under the app's plan line
        h = 24 + (y - 860) * 0.5  # c2: fewer, bigger clumps (small shapes 176 > 125)
        # spaced, never piled: overlapping tussocks leave tiny lit/shade slivers (check.py small shapes)
        if any(abs(x - x2) < (h + h2) * 0.5 and abs(y - y2) < (h + h2) * 0.42 for y2, x2, h2 in items):
            continue
        items.append((y, x, h))
        if len(items) >= 38:
            break
    for y, x, h in sorted(items):
        kind = r.random()
        if kind < 0.72 and h >= 24:
            tussock(s, x, y, h, c, r)
        elif kind < 0.9:
            w = h * 0.9
            s.p(smooth_path([(x - w, y), (x - w * 0.8, y - h * 0.4), (x, y - h * 0.55), (x + w * 0.8, y - h * 0.4),
                             (x + w, y)]), c["cush"])
            s.p(smooth_path([(x - w, y), (x - w * 0.8, y - h * 0.4), (x - w * 0.2, y - h * 0.5), (x - w * 0.1, y)]),
                c["cush_sh"])
        else:
            stone(s, x, y, h * 0.45, c, rust=r.random() < 0.4)


def hut(s, c):
    """The guardaparques' hut on the lagoon's left bank with its boardwalk and the Argentine flag (motion)."""
    x, y = 120, 848
    s.rect(x - 38, y - 34, 76, 34, c["hut"])
    s.rect(x - 38, y - 34, 18, 34, c["hut_sh"])
    s.p(path([(x - 46, y - 32), (x + 44, y - 32), (x + 40, y - 44), (x - 42, y - 44)]), c["roof"])
    for wx in (x - 8, x + 16):
        s.rect(wx, y - 24, 9, 9, c["win"])
    s.rect(x - 26, y - 22, 9, 22, c["wood_sh"])
    # boardwalk planks to the water
    s.p(path([(x + 38, y - 2), (x + 140, y + 4), (x + 140, y + 9), (x + 38, y + 3)]), c["wood"])
    for k in range(6):
        s.rect(x + 46 + k * 16, y + 3, 2, 6, c["wood_sh"])
    # flag pole and flag (light blue / white / light blue, the gold Sun of May)
    s.rect(x + 54, y - 96, 2.4, 96, c["wood_sh"])
    mo(s, "flag")
    fx, fy, fw, fh = x + 56.4, y - 95, 40, 24
    s.rect(fx, fy, fw, fh, c["flag_b"])
    s.rect(fx, fy + fh / 3, fw, fh / 3, c["flag_w"])
    s.circle(fx + fw / 2, fy + fh / 2, 3.0, c["sun"])
    mc(s)


def fence_sign(s, c):
    """Log-rail fence along the lookout and the carved park sign (no lettering)."""
    for k, (x0, x1, y0, y1) in enumerate([(1380, 1620, 880, 870)]):
        for px in range(int(x0), int(x1), 92):
            py = y0 + (y1 - y0) * (px - x0) / (x1 - x0)
            s.rect(px - 4, py - 46, 8, 52, c["wood_sh"])
            s.rect(px - 4, py - 46, 4.5, 52, c["wood"])
        for dy in (-40, -20):
            s.p(path([(x0, y0 + dy), (x1, y1 + dy), (x1, y1 + dy + 8), (x0, y0 + dy + 8)]), c["wood"])
            s.p(path([(x0, y0 + dy + 4), (x1, y1 + dy + 4), (x1, y1 + dy + 8), (x0, y0 + dy + 8)]), c["wood_sh"])
    # the sign: a wide carved board on two posts
    sx, sy = 1450, 872
    s.rect(sx - 46, sy - 70, 8, 74, c["wood_sh"])
    s.rect(sx + 40, sy - 70, 8, 74, c["wood_sh"])
    s.p(path([(sx - 60, sy - 104), (sx + 62, sy - 108), (sx + 62, sy - 64), (sx - 60, sy - 60)]), c["wood"])
    s.p(path([(sx - 52, sy - 96), (sx + 54, sy - 100), (sx + 54, sy - 72), (sx - 52, sy - 68)]), c["wood_sh"])
    s.p(path([(sx - 46, sy - 88), (sx + 48, sy - 92), (sx + 48, sy - 88), (sx - 46, sy - 84)]), c["wood"])
    s.p(path([(sx - 46, sy - 80), (sx + 30, sy - 83), (sx + 30, sy - 79), (sx - 46, sy - 76)]), c["wood"])


def guanaco(s, x, y, h, c, facing=1, grazing=False):
    """A guanaco h px tall to the head: tawny back, white belly and legs' inside, long neck, small head, ears."""
    f = facing
    u = h / 100.0

    def P(pts):
        return [(x + f * px * u, y - py * u) for px, py in pts]
    body = [(-30, 56), (-22, 66), (10, 68), (26, 64), (30, 54), (26, 46), (-24, 44), (-32, 48)]
    if grazing:
        neck = [(18, 60), (28, 64), (40, 44), (48, 24), (42, 20), (32, 36), (20, 50)]
        head = [(40, 24), (52, 24), (60, 13), (56, 8), (44, 12)]
        ears = [(44, 24), (46, 30), (48, 23)]
    else:
        neck = [(18, 58), (30, 66), (35, 84), (38, 94), (30, 96), (25, 84), (16, 64)]
        head = [(27, 92), (36, 99), (48, 92), (46, 86), (34, 87)]
        ears = [(29, 96), (30, 104), (33, 97)]
    legs = [[(-26, 46), (-20, 46), (-21, 0), (-25, 0)], [(-16, 46), (-10, 46), (-11, 2), (-15, 2)],
            [(14, 46), (20, 46), (21, 0), (17, 0)], [(22, 46), (27, 46), (29, 2), (25, 2)]]
    for k, lg in enumerate(legs):
        s.p(path(P(lg)), c["guan_sh"] if k in (1, 3) else c["guan"])
    # one rounded body: deep chest, sloping rump, short tail; white underside and inner legs
    s.p(smooth_path(P([(-33, 54), (-30, 64), (-14, 69), (8, 68), (24, 66), (31, 56), (28, 44), (14, 40), (-10, 41),
                       (-26, 43)])), c["guan"])
    s.p(smooth_path(P([(-26, 43.5), (-10, 41.5), (14, 40.5), (27, 44.5), (22, 49), (8, 47), (-10, 47.5), (-22, 49)])), c["belly"])
    s.p(smooth_path(P([(-31, 60), (-38, 56), (-36, 50), (-31, 53)])), c["guan_sh"])
    s.p(smooth_path(P(neck)), c["guan"])
    s.p(smooth_path(P(head)), c["guan_sh"])
    s.p(path(P(ears)), c["guan_sh"])


def condor(s, x, y, w, c):
    mo(s, "condor")
    s.p(path([(x - w / 2, y + w * 0.06), (x - w * 0.3, y - w * 0.05), (x - w * 0.06, y), (x, y - w * 0.03),
              (x + w * 0.06, y), (x + w * 0.3, y - w * 0.05), (x + w / 2, y + w * 0.06), (x + w * 0.3, y + w * 0.04),
              (x + w * 0.05, y + w * 0.08), (x, y + w * 0.12), (x - w * 0.05, y + w * 0.08), (x - w * 0.3, y + w * 0.04)]),
        c["condor"])
    for sg in (-1, 1):
        s.p(path([(x + sg * w * 0.1, y + w * 0.02), (x + sg * w * 0.28, y - w * 0.02), (x + sg * w * 0.3, y + w * 0.015),
                  (x + sg * w * 0.12, y + w * 0.05)]), c["condor_w"])
    mc(s)


def build(mode, W, H):
    P, c = inks(mode)
    s = Svg(W, H)
    g.sky(s, P, horizon=700)
    if c["moon"]:
        mx, my = c["moon"]
        mo(s, "stars")
        stars(s, random.Random(47), 260, 520, avoid=lambda x, y: math.hypot(x - mx, y - my) < 80 or
              (360 < x < 1600 and y > crest(x) - 6) or (g.in_title(x, y, W, H) and int(x * 7 + y * 13) % 5 < 3))
        mc(s)
        g.moon(s, P, mx, my, r=40, crescent=False)
    m0 = s.mark()
    massif(s, c)
    massif_svg = s.since(m0)
    # the wind plume (viento blanco) streaming off the summit to the right (motion)

    if not c["moon"]:
        condor(s, 1260, 150, 64, c)
        condor(s, 1370, 196, 40, c)
    floor(s, c)
    crag_left(s, c)
    wall_right(s, c)
    wall_left(s, c)
    mules(s, c, show=not c["moon"])
    lagoon(s, c, massif_svg)
    hut(s, c)
    foreground(s, c, H)
    fence_sign(s, c)
    # guanacos on the terrace (true size ~95 px at 30 m), in front of the fence
    guanaco(s, 1190, 898, 118, c, facing=-1)
    guanaco(s, 1300, 888, 84, c, facing=1, grazing=True)
    guanaco(s, 930, 884, 50, c, facing=-1)
    if c["lamp"]:
        mo(s, "windows")
        g.glow(s, 124, 826, 26, c["lamp"], 0.3, steps=2)
        # the arrieros' camp up the valley floor (Confluencia direction): three lit tents
        g.glow(s, 1060, 748, 20, c["lamp"], 0.28, steps=2)
        for tx, ty in ((1048, 750), (1062, 746), (1075, 751)):
            s.p(path([(tx - 5, ty), (tx, ty - 6), (tx + 5, ty)]), c["lamp"])
        mc(s)
    return s.text()


def render():
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT first")
    hours = (sys.argv[1],) if len(sys.argv) > 1 else ("noon", "night", "dawn")
    g.render_set(build, PEAK, hours=hours, wall_mode="dawn" if len(hours) > 1 else None,
                 out=os.environ["GA_OUT"], layers=True)


if __name__ == "__main__":
    render()
