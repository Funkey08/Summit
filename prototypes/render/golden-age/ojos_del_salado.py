"""Ojos del Salado (6,893 m, the highest volcano on Earth) across Laguna Verde, as a golden-age travel poster (galib).

Run: export GA_OUT=$NIGHT/renders/golden-age; nice uv run --with numpy --with pillow --with skia-python python ojos_del_salado.py
References: references/ojos-del-salado/notes.md + ref-1 (El Muerto left, Ojos' grey summit block in the gap, the
smooth ochre slope of Mulas Muertas closing the right, streaky fans, the dark teal lake, white salt slabs in front),
ref-2/ref-6 (emerald water), ref-3 (snow only as streaks in the gullies of a craggy twin-topped rim), ref-5 (the
hot-spring pool in a ring of piled pale stones). Culture/life (wild place, no town): vicunas on the shore gravel,
Andean/James's flamingos in the shallows, an expedition camp (dome tent, a white 4x4, climbers at the hot pool),
the Ruta 31 gravel track over the fans with a 4x4 raising dust, Refugio Tejos (a red container hut at 5,825 m) on
the lake-facing slope, a condor, Chile's flag. Deep cobalt sky; no glacier cap (the driest high mountain).
Distinct from Aconcagua (a wall at a valley head) and Huayna Potosi (white cap, llamas, green bofedal).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402
from galib import path, smooth_path  # noqa: E402

PEAK = "ojos-del-salado"
SX, SY = 940.0, 222.0         # summit at 59 % of the width
WY = 690.0                    # Laguna Verde's far shore (salt line)

# Ojos' skyline hand-traced from ref-1 (scaled up: the hero is never small): a craggy twin-topped crater rim, a
# jagged ridge running right behind Mulas Muertas
OJOS = [(430, 700), (560, 560), (660, 462), (760, 372), (838, 302), (896, 252), (920, 236), (940, 222), (958, 240),
        (972, 246), (990, 230), (1004, 228), (1030, 252), (1070, 276), (1108, 270), (1146, 292), (1200, 300),
        (1262, 344), (1330, 404), (1420, 470), (1520, 520)]
# El Muerto: the nearer dark reddish massif on the left, its top kept just under the title box
MUERTO = [(-20, 470), (60, 410), (150, 372), (214, 358), (252, 364), (300, 380), (360, 404), (450, 436),
          (560, 492), (680, 560), (800, 640)]


def lin(pts):
    def f(x):
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / (xb - xa)
        return pts[0][1] if x < pts[0][0] else pts[-1][1]
    return f


ojos_top, muerto_top = lin(OJOS), lin(MUERTO)


def mulas(x):
    """Cerro Mulas Muertas: one smooth concave ochre slope rising to the right edge."""
    t = max(0.0, (x - 960) / 660.0)
    return 650 - 400 * t ** 1.45


def shore(x):
    """The near shore line (the camp's shore comes forward on the right)."""
    return 860 - 70 * (0.5 + 0.5 * math.tanh((x - 980) / 180.0)) + 6 * math.sin(x / 47.0)


DAY = dict(
    sky=["#0c2a86", "#1c48aa", "#3c72c4", "#8ab0dc"],          # deep cobalt (the altitude, ref-1)
    ojos=["#b4aec8", "#8a84a4", "#625c80", "#48425e"],          # silver-violet andesite
    muerto=["#a06a5a", "#7e4e46", "#5e3a38"],                   # El Muerto's reddish brown
    mulas=["#d49a5a", "#b47a46", "#8e5a3a"],                    # ochre / copper
    fan=["#e8d0a4", "#c89462", "#8a5a3e", "#6a4232"],           # cream drift, tan, chocolate, deep
    salt=["#faf8f2", "#dcd8dc", "#aeaab8"],                     # salt crust, its shade
    gravel=["#dccab0", "#c0aa8e", "#9a866e"],                   # pale gravel and pumice
    water=["#5ccab4", "#22a09a", "#127480", "#0c4e62"],         # emerald to deep teal
    pink=["#f6a4b4", "#e0708c", "#7a2a3a"],                     # flamingos (and their black-tipped bills)
    vic=["#d8945a", "#aa6a3e"],                                 # vicuna cinnamon
    red=["#d8442e", "#a02e26"],                                 # Refugio Tejos, the dome tent
    snow=["#fdfcf6", "#e2e6f2", "#b0b8d8"],
    win="#2c2a3a", lamp="#ffd27a", glow="#ffcf6a", smoke="#f2eee6", bird="#2a2430", moon="#fbf3d6", star="#f4efd8",
    glint="#ffffff", flag_blue="#1e3e9a",
)
NIGHT = dict(
    sky=["#050824", "#0e1446", "#1c2464", "#2e3678"],
    ojos=["#6a6c9e", "#4c4e80", "#363866", "#282a52"],          # moonlit rock: one step under the snow
    muerto=["#3e3058", "#30264a", "#241c3c"],
    mulas=["#4a3e68", "#3a3058", "#2c2448"],
    fan=["#3e3c6a", "#33305c", "#28264e", "#1e1c40"],
    salt=["#a8b0dc", "#7c84b8", "#565e94"],                     # moonlit salt: the brightest low land
    gravel=["#3e3c6a", "#33305c", "#28264e"],                   # = fan steps (night ink budget <= 20)
    water=["#1e3a6a", "#16305c", "#10244a", "#0a1838"],
    pink=["#4a3e68", "#3a3058", "#241c3c"],                     # flamingos in the mulas/muerto steps
    vic=["#3e3058", "#30264a"],
    red=["#3e3058", "#30264a"],                                 # night ink budget: = muerto steps
    snow=["#e0e6fa", "#b4bce6", "#7c84b8"],
    win="#ffcf6a", lamp="#ffe09a", glow="#ffcf6a", smoke="#6a6ea0", bird="#8a90c4", moon="#fbf3d6", star="#f4efd8",
    glint="#fbf3d6", flag_blue="#1c2050",
)


def tod_over(mode):
    if mode == "night":
        return dict(NIGHT)
    if mode in ("dawn", "dusk"):
        tint = "#e89a86" if mode == "dawn" else "#f0a060"
        out = {k: ([g.mix(c, tint, 0.18) for c in v] if isinstance(v, list) else v) for k, v in DAY.items()
               if k != "sky"}
        # alpenglow: the summit block rose, its streaks peach
        out["ojos"] = ["#d6a0a8", "#a87a90", "#76587a", "#4e3e5e"]
        out["snow"] = ["#ffe6d4", "#f4c4b8", "#b098c0"]
        return out
    return dict(DAY)


# ---------------------------------------------------------------------------------------------------------- land
def ojos(s, P, lt):
    sky_line = [(x, ojos_top(x)) for x in range(400, 1561, 4)]
    body = sky_line + [(1560, 760), (400, 760)]
    s.p(path(body), P.ink("ojos", 1))
    cid = s.clip(path(body))
    s.add(f'<g clip-path="url(#{cid})">')
    # lit faces (sun from the left/north-west): the summit block's left flank and the twin top's front
    s.p(path([(560, 560), (760, 372), (896, 252), (940, 222), (930, 300), (880, 420), (820, 540), (700, 640)]),
        P.ink("ojos", 0))
    s.p(path([(990, 230), (1004, 228), (1030, 252), (1010, 330), (980, 300)]), P.ink("ojos", 0))
    # shade planes from each top down to the right (unequal, the crater notch the deepest)
    s.p(path([(940, 222), (958, 240), (972, 246), (1000, 340), (1060, 470), (960, 520), (930, 300)]), P.ink("ojos", 2))
    s.p(path([(1004, 228), (1030, 252), (1070, 276), (1150, 420), (1120, 520), (1060, 470), (1010, 330)]),
        P.ink("ojos", 2))
    s.p(path([(1108, 270), (1146, 292), (1200, 300), (1262, 344), (1300, 520), (1180, 480), (1150, 420)]),
        P.ink("ojos", 2))
    s.p(path([(972, 246), (984, 262), (1000, 340), (1030, 420), (990, 380)]), P.ink("ojos", 3))
    # snow only as streaks in the gullies (ref-3): kinked, slanting with the fall line, blunt feet
    # c4 draft: nine kinked streaks read as hanging posts; now five gully-head snowfields (broad irregular patch
    # under the crest) each draining into ONE short tapering streak of its own length and bend
    r = random.Random(4)
    for (x0, ln, ang, w) in [(846, 120, 0.50, 26), (920, 170, 0.22, 34), (1008, 110, -0.10, 30),
                             (1096, 80, -0.36, 22), (1190, 50, -0.5, 18)]:
        y0 = ojos_top(x0)
        ink = P.ink("snow", 0) if (x0 < 960) else P.ink("snow", 1)
        # the patch under the crest: follows the skyline for w units, ragged lower edge
        xs = [x0 - w / 2 + w * i / 5 for i in range(6)]
        top_pts = [(x, ojos_top(x) - 1) for x in xs]
        low = [(x, ojos_top(x) + r.uniform(10, 22) * (1 - abs(i - 2.5) / 3.5)) for i, x in enumerate(xs)][::-1]
        s.p(path(top_pts + low), ink)
        # the streak: three bends, width tapering to a blunt foot
        pts_l, pts_r = [], []
        bx, by = x0, y0 + 12
        for k in range(4):
            t = k / 3.0
            x = bx - math.sin(ang) * ln * t + r.uniform(-5, 5) * t
            y = by + ln * t
            ww = (w * 0.34) * (1.0 - 0.5 * t) + 3
            pts_l.append((x - ww / 2, y))
            pts_r.append((x + ww / 2, y))
        s.p(path(pts_l + pts_r[::-1]), ink)
    s.add("</g>")


def tejos(s, P, x, y, lights):
    """Refugio Tejos: a red shipping-container hut on the slope (lit front, shaded end, a dark/lit window)."""
    s.rect(x, y - 9, 20, 9, P.ink("red", 0))
    s.p(path([(x + 20, y - 9), (x + 26, y - 11), (x + 26, y - 2), (x + 20, y)]), P.ink("red", 1))
    s.rect(x + 5, y - 6.5, 5, 3, P["win"] if not P.night else P["lamp"])
    if P.night:
        lights.append((x + 7.5, y - 5))


def muerto(s, P, lt):
    sky_line = [(x, muerto_top(x)) for x in range(-20, 801, 4)]
    body = sky_line + [(800, 760), (-20, 760)]
    s.p(path(body), P.ink("muerto", 1))
    cid = s.clip(path(body))
    s.add(f'<g clip-path="url(#{cid})">')
    s.p(path([(-20, 470), (60, 410), (150, 372), (214, 358), (200, 460), (150, 620), (-20, 700)]), P.ink("muerto", 0))
    s.p(path([(252, 364), (300, 380), (360, 404), (450, 436), (560, 492), (520, 640), (330, 560), (240, 470)]),
        P.ink("muerto", 2))
    # the pale pumice fan streaming down its right flank (ref-1)
    # c4 draft: a cream lens read as a cloud, a narrow-topped fan as a flame, a wide apron as a pale pyramid; now
    # only one long low pumice drift along the foot (a flat band, no peak)
    s.p(smooth_path([(250, 626), (420, 604), (600, 618), (660, 640), (420, 640)]), P.ink("fan", 1))
    # a few snow streaks near the top
    for (x0, ln, d) in [(170, 46, 0.5), (205, 60, 0.2), (232, 40, -0.3)]:
        y0 = muerto_top(x0) + 3
        s.p(path([(x0 - 4, y0), (x0 + 4, y0), (x0 - d * ln + 2, y0 + ln), (x0 - d * ln - 4, y0 + ln - 4)]),
            P.ink("snow", 1))
    s.add("</g>")


def mulas_muertas(s, P, lt):
    sky_line = [(x, mulas(x)) for x in range(900, 1641, 6)]
    body = sky_line + [(1640, 760), (900, 760)]
    s.p(smooth_path(body), P.ink("mulas", 0))
    cid = s.clip(smooth_path(body))
    s.add(f'<g clip-path="url(#{cid})">')
    # the slope turns away near the crest: a shaded crest band, its lower edge a long calm curve
    s.p(smooth_path([(1130, 640), (1300, 470), (1460, 340), (1640, 220), (1640, 380), (1520, 420), (1380, 520),
                     (1240, 640)]), P.ink("mulas", 1))
    s.p(smooth_path([(1400, 420), (1520, 330), (1640, 250), (1640, 330), (1560, 360), (1470, 420)]),
        P.ink("mulas", 2))
    # pale wind drifts sliding down the slope (unequal, curved)
    for (x0, y0, w, h, k) in [(1180, 600, 140, 12, 0.35), (1330, 540, 90, 10, 0.5), (1480, 470, 120, 12, 0.6)]:
        s.p(smooth_path([(x0, y0), (x0 + w * 0.5, y0 - w * k * 0.5 - h * 0.5), (x0 + w, y0 - w * k),
                         (x0 + w * 0.55, y0 - w * k * 0.4 + h * 0.4)]), P.ink("fan", 0))
    s.add("</g>")


def fans(s, P):
    """The alluvial fans between the volcanoes and the lake: streaky ochre, cream and chocolate (ref-1), in
    unequal bands whose edges wave and cross, with pale wind drifts."""
    r = random.Random(12)
    bands = [(600, "fan", 1), (622, "mulas", 1), (642, "fan", 2), (660, "fan", 1), (674, "fan", 3)]
    for k, (y0, ramp, st) in enumerate(bands if not P.night else bands[::2]):
        pts = [(-20, 760)]
        x = -20.0
        while x <= 1640:
            pts.append((x, y0 + 10 * math.sin(x / (130 + 40 * k) + k) + r.uniform(-2, 2)))
            x += 40
        pts.append((1640, 760))
        s.p(smooth_path(pts), P.ink(ramp, st))
    # pale drifts: long thin lenses of different lengths (by day; at night they broke into sub-grain fragments)
    for (x0, y0, w) in ([] if P.night else [(60, 632, 210), (420, 614, 120), (700, 650, 260), (1180, 640, 150),
                                            (1380, 668, 220), (240, 668, 140)]):
        s.p(smooth_path([(x0, y0), (x0 + w * 0.4, y0 - 5), (x0 + w, y0 + 1), (x0 + w * 0.5, y0 + 4)]), P.ink("fan", 0))


def track(s, P):
    """Ruta 31 / the expedition track: a pale gravel ribbon over the fans to the mountain's foot."""
    s.p(smooth_path([(-20, 676), (200, 664), (420, 650), (620, 632), (780, 612), (880, 598), (900, 600),
                     (790, 618), (630, 642), (430, 662), (210, 678), (-20, 690)]), P.ink("gravel", 0))


def landcruiser(s, P, x, y, w, facing=1, lights=None, dust=False):
    """A white expedition 4x4: boxy body, a dark window band, roof rack with a jerrycan, black wheels."""
    h = w * 0.46
    f = facing

    def X(u):
        return x + f * u * w
    body = [(X(0), y - h * 0.22), (X(0.02), y - h * 0.62), (X(0.2), y - h * 0.66), (X(0.3), y - h), (X(0.92), y - h),
            (X(1.0), y - h * 0.6), (X(1.0), y - h * 0.22)]
    s.p(path(body), P.ink("salt", 0))
    s.p(path([(X(0.62), y - h), (X(0.92), y - h), (X(1.0), y - h * 0.6), (X(1.0), y - h * 0.22),
              (X(0.62), y - h * 0.22)]), P.ink("salt", 1))
    s.p(path([(X(0.33), y - h * 0.94), (X(0.88), y - h * 0.94), (X(0.9), y - h * 0.68), (X(0.3), y - h * 0.68)]),
        P["win"] if not P.night else P.ink("gravel", 2))
    s.rect(min(X(0.34), X(0.86)), y - h * 1.12, w * 0.52, h * 0.1, P.ink("fan", 3))
    s.rect(min(X(0.5), X(0.62)), y - h * 1.24, w * 0.12, h * 0.14, P.ink("red", 0))
    for u in (0.2, 0.8):
        s.circle(X(u), y - h * 0.16, h * 0.22, "#1e1c24")
    if P.night and lights is not None:
        lights.append((X(0.02), y - h * 0.4))
    if dust and not P.night:
        with g.mark(s, "dust", "smoke"):
            for k in range(4):
                rr = h * (0.3 + 0.18 * k)
                s.circle(X(-0.15 - 0.32 * k), y - rr * 0.8, rr, P.ink("fan", 0), f'fill-opacity="{0.8 - 0.15 * k:.2f}"')


def vicuna(s, P, x, y, h, facing=1, grazing=False):
    """A vicuna, h to the top of the head: slender body, long thin legs, a long upright neck, cinnamon back, a
    white bib and belly (its own shape, not the llama of the puna scenes)."""
    f, u = facing, h / 100.0

    def Q(pts):
        return [(x + f * px * u, y - py * u) for px, py in pts]
    back, sh, bib = P.ink("vic", 0), P.ink("vic", 1), P.ink("salt", 0) if not P.night else P.ink("salt", 2)
    for k, (lx, sx) in enumerate([(-30, -2), (-19, 2), (20, -1), (31, 3)]):
        s.p(path(Q([(lx - 4.5, 54), (lx + 4.5, 54), (lx + 3 + sx, 0), (lx - 3 + sx, 0)])), sh if k in (1, 3) else back)
    s.p(smooth_path(Q([(-42, 60), (-38, 78), (0, 80), (32, 78), (40, 62), (30, 48), (-32, 48)])), back)
    s.p(smooth_path(Q([(-28, 52), (0, 50), (26, 52), (0, 58)])), bib)            # white belly
    if grazing:
        neck = [(28, 72), (40, 66), (58, 24), (66, 12), (58, 8), (46, 26), (30, 58)]
        head = [(56, 16), (70, 12), (74, 4), (60, 4)]
    else:
        neck = [(26, 70), (36, 74), (44, 96), (50, 102), (44, 104), (36, 98), (30, 64)]
        head = [(40, 100), (52, 106), (60, 100), (48, 96)]
    s.p(path(Q(neck)), back)
    s.p(path(Q([(30, 66), (34, 64), (40, 90), (36, 92)])), bib)                  # white bib down the throat
    s.p(smooth_path(Q(head)), back)
    if not grazing:
        s.p(path(Q([(42, 102), (44, 112), (47, 103)])), sh)                      # ear


def flamingo(s, P, x, y, h, facing=1, feeding=False):
    """A James's flamingo standing in the shallows: pale pink body, darker wing, thin legs, an S neck, black-tipped
    bill. h = height to the head."""
    f, u = facing, h / 100.0

    def Q(pts):
        return [(x + f * px * u, y - py * u) for px, py in pts]
    lt, dk, tip = P.ink("pink", 0), P.ink("pink", 1), P.ink("pink", 2)
    s.p(path(Q([(-3, 52), (1, 52), (1, 0), (-2, 0)])), dk)
    s.p(path(Q([(4, 52), (8, 52), (12, 26), (9, 26), (6, 0), (3, 0), (6, 26)])), dk)
    s.p(smooth_path(Q([(-26, 64), (-10, 74), (14, 72), (22, 62), (6, 50), (-14, 52)])), lt)
    s.p(smooth_path(Q([(-26, 64), (-8, 68), (8, 64), (-6, 56)])), dk)              # folded wing
    if feeding:
        neck = Q([(18, 64), (30, 56), (34, 30), (30, 8)])
        bill = Q([(26, 12), (34, 10), (32, 0), (26, 4)])
    else:
        neck = Q([(18, 66), (28, 74), (24, 88), (20, 96), (28, 104)])
        bill = Q([(26, 108), (36, 104), (36, 96), (32, 98)])
    d = "M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in neck)
    s.add(f'<path d="{d}" fill="none" stroke="{lt}" stroke-width="{max(2.6, 5.5 * u):.1f}" stroke-linecap="round" '
          f'stroke-linejoin="round"/>')
    s.p(path(bill), tip)


def hot_pool(s, P, cx, cy, rx, ry, seed, lights):
    """The thermal pool: a low ring of piled pale stones round turquoise water, steam rising (ref-5)."""
    r = random.Random(seed)
    stones = []
    for k in range(22):
        a = 2 * math.pi * k / 22 + r.uniform(-0.05, 0.05)
        stones.append((cx + math.cos(a) * rx, cy + math.sin(a) * ry, r.uniform(7, 11), math.sin(a)))
    for (x, y, rr, sa) in sorted(stones, key=lambda st: st[1]):
        if sa < 0:
            g.boulder(s, x, y, rr, P.ink("salt", 1), P.ink("salt", 2), seed=int(x), light=-1)
    s.p(smooth_path([(cx - rx * 0.9, cy), (cx, cy - ry * 0.8), (cx + rx * 0.9, cy), (cx, cy + ry * 0.8)]),
        P.ink("water", 0))
    for (x, y, rr, sa) in sorted(stones, key=lambda st: st[1]):
        if sa >= 0:
            g.boulder(s, x, y, rr * 1.15, P.ink("salt", 1), P.ink("salt", 2), seed=int(x), light=-1)
    g.smoke(s, P, cx - 20, cy - 6, h=60, seed=seed, name="steam-1")
    g.smoke(s, P, cx + 24, cy - 4, h=48, seed=seed + 3, name="steam-2")
    if P.night:
        lights.append((cx + rx + 14, cy - 6))


def tent(s, P, x, y, w, lights):
    """An expedition dome tent: an orange-red dome, its shaded right half, a dark (or lantern-lit) door."""
    h = w * 0.55
    s.p(smooth_path([(x - w / 2, y), (x - w * 0.4, y - h * 0.7), (x, y - h), (x + w * 0.4, y - h * 0.7), (x + w / 2, y)]),
        P.ink("red", 0))
    s.p(smooth_path([(x, y - h), (x + w * 0.4, y - h * 0.7), (x + w / 2, y), (x + w * 0.05, y)]), P.ink("red", 1))
    s.p(smooth_path([(x - w * 0.22, y), (x - w * 0.12, y - h * 0.5), (x - w * 0.02, y)]),
        P["win"] if not P.night else P["lamp"])
    if P.night:
        lights.append((x - w * 0.12, y - h * 0.2))


def chile_flag(s, P, x, y, h):
    """Chile's flag: white over red, a blue square with a white star in the hoist (flat, no emoji)."""
    w = h * 0.42
    fh = w * 0.66
    s.rect(x - 1.5, y - h, 3, h, P.ink("fan", 3))
    with g.mark(s, "chile-flag", "flags"):
        white = "#ffffff" if not P.night else "#7a7eb8"
        red = "#d52b1e" if not P.night else "#3a2048"
        s.rect(x + 1.5, y - h, w, fh / 2, white)
        s.rect(x + 1.5, y - h + fh / 2, w, fh / 2, red)
        s.rect(x + 1.5, y - h, fh / 2, fh / 2, P["flag_blue"])
        st = fh * 0.1
        s.rect(x + 1.5 + fh / 4 - st, y - h + fh / 4 - st, 2 * st, 2 * st, white)


def salt_slabs(s, P, seed):
    """White salt crust broken into slabs and plates along the near waterline (ref-1, ref-4)."""
    r = random.Random(seed)
    # one continuous crust ribbon on the waterline first (the slabs break out of it, never float in a row)
    s.p(smooth_path([(x, shore(x) - 4 + 3 * math.sin(x / 31.0)) for x in range(-20, 921, 20)] +
                    [(900, shore(900) + 10), (600, shore(600) + 22), (300, shore(300) + 14), (-20, shore(0) + 26)]),
        P.ink("salt", 0))
    x = -20.0
    while x < 860:
        w = r.uniform(50, 150)
        y = shore(x + w / 2) + r.uniform(8, 34)
        hh = r.uniform(12, 24)
        pts = [(x, y + hh * 0.4), (x + w * 0.15, y - hh * 0.4), (x + w * 0.8, y - hh * 0.5), (x + w, y + hh * 0.2),
               (x + w * 0.6, y + hh * 0.7)]
        s.p(path(pts), P.ink("salt", 0))
        s.p(path([(x, y + hh * 0.4), (x + w * 0.6, y + hh * 0.7), (x + w, y + hh * 0.2), (x + w * 0.7, y + hh * 0.35)]),
            P.ink("salt", 2))
        x += w + r.uniform(30, 120)


def build(mode, W, H):
    P = g.palette(mode, **tod_over(mode))
    s = g.Svg(W, H)
    lt = -1
    g.sky(s, P, horizon=640)
    moon_xy = (660, 120)
    if P.night:
        g.night_sky(s, P, seed=23, n=190, ymax=600, moon_xy=moon_xy,
                    avoid=lambda x, y: math.hypot(x - moon_xy[0], y - moon_xy[1]) < 90 or y > ojos_top(x) - 6
                    or (x > 960 and y > mulas(x) - 6))
    else:
        g.birds(s, P, [(1210, 170), (1256, 186)], s=14, name="condors")
    lights = []
    ojos(s, P, lt)
    tejos(s, P, 872, 402, lights)
    if P.night:
        # climbers leave Tejos after midnight: a few scattered headlamps above it (not a chain)
        g.headlamps(s, P, [(886, 352), (904, 318), (896, 334)])
    muerto(s, P, lt)
    mulas_muertas(s, P, lt)
    fans(s, P)
    track(s, P)
    with g.mark(s, "track-4x4", "trains"):
        landcruiser(s, P, 560, 644, 30, facing=1, lights=lights, dust=True)
    # a lone vicuna on the far fan
    with g.mark(s, "far-vicunas", "animals"):
        vicuna(s, P, 1220, 668, 22, facing=-1, grazing=True)
        vicuna(s, P, 1250, 672, 24, facing=-1)
    # Laguna Verde: emerald to deep teal, a broken salt line on the far shore, wind ruffles, glints
    g.lake(s, P, WY, H=1025)
    s.p(path([(x, WY - 3 + 2.5 * math.sin(x / 23.0) + (2 if (x // 90) % 2 else 0)) for x in range(-20, 1641, 10)]
             + [(1640, WY + 4), (-20, WY + 4)]), P.ink("salt", 0))
    r = random.Random(31)
    with g.mark(s, "ruffles", "water"):
        for _ in range(6):
            x0 = r.uniform(0, 1500)
            y0 = r.uniform(WY + 16, 820)
            w = r.uniform(60, 170) * (0.6 + (y0 - WY) / 200)
            s.p(smooth_path([(x0, y0), (x0 + w * 0.5, y0 - 3), (x0 + w, y0), (x0 + w * 0.5, y0 + 2.5)]),
                P.ink("water", 1) if r.random() < 0.6 else P.ink("water", 0))
    if P.night:
        g.moon_glitter(s, P, moon_xy[0], WY, 830, seed=5, n=16, spread=70)
    else:
        g.glints(s, P, 760, WY + 10, 830, 30, 120, seed=7, name="sun-glints", n=10)
    # flamingos in the shallows: 3 + 2 + 1, different sizes and poses, one feeding
    with g.mark(s, "flamingos", "animals"):
        for (x, y, h, f, fd) in [(170, 790, 58, 1, False), (206, 796, 62, -1, True), (240, 788, 54, 1, False),
                                 (420, 768, 40, 1, True), (446, 772, 44, -1, False), (640, 752, 30, 1, False)]:
            flamingo(s, P, x, y, h, facing=f, feeding=fd)
    # the near shore: pale gravel and pumice, the salt crust along the waterline
    sh = [(x, shore(x)) for x in range(-20, 1641, 8)]
    s.p(smooth_path(sh + [(1640, 1040), (-20, 1040)]), P.ink("gravel", 0))
    s.p(smooth_path([(-20, 960), (300, 940), (700, 960), (1100, 944), (1640, 930), (1640, 1040), (-20, 1040)]),
        P.ink("gravel", 1))
    salt_slabs(s, P, 9)
    # the camp on the south-east shore: hot pool, dome tent, the 4x4, climbers, Chile's flag
    hot_pool(s, P, 1060, 830, 86, 20, 3, lights)
    tent(s, P, 1300, 830, 74, lights)
    landcruiser(s, P, 1510, 850, 100, facing=-1, lights=None)
    chile_flag(s, P, 1236, 834, 110)
    with g.mark(s, "climbers", "people"):
        g.person(s, P, 1164, 836, 42, coat=P.ink("red", 0) if not P.night else P.ink("red", 1), light=lt)
        g.person(s, P, 1190, 840, 40, coat=P["flag_blue"], light=lt)
    # volcanic boulders and pumice stones on the near shore (rust and grey), off the calm middle foot
    for k, (x, y, rr) in enumerate([(1540, 960, 40), (1470, 990, 24), (60, 1000, 30), (150, 960, 12),
                                    (1380, 940, 10)]):
        g.boulder(s, x, y, rr, P.ink("muerto", 0), P.ink("muerto", 2), seed=k, light=lt)
    # the herd of vicunas on the near gravel: 2 + 1 at different depths
    with g.mark(s, "vicunas", "animals"):
        vicuna(s, P, 640, 920, 70, facing=1)
        vicuna(s, P, 712, 930, 64, facing=1, grazing=True)
        vicuna(s, P, 880, 900, 56, facing=-1)
    if P.night:
        with g.mark(s, "camp-lights", "lights"):
            for (lx, ly) in lights:
                g.lamp(s, P, lx, ly, r=2.8)
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age first")
    hours = tuple(sys.argv[1:]) or ("noon", "night", "dawn")
    g.render_set(build, PEAK, hours=hours, wall_mode="noon" if "noon" in hours else None,
                 out=os.environ["GA_OUT"], layers=True)
