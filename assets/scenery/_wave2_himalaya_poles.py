"""New scenery assets for the Himalaya and polar scenes (wave 2 compositions:
everest, ama-dablam, manaslu, cho-oyu, k2, observation-hill, vinson, aoraki).

Run from the repo root: python3 assets/scenery/_wave2_himalaya_poles.py
It only writes its own SVG files (listed in NAMES below); it does not touch
manifest.json or any other batch. Drawing helpers come from _v3_lib.py
(read-only), so the style matches the third batch: hand-placed lobes and
outlines, jittered by a seeded generator, three tones per material, lit from
the upper left.
"""
import math
import os
import random
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

import _v3_lib as lib  # noqa: E402
from _v3_lib import add, blob, crown, f1, limb, poly, smooth_closed, smooth_limb, blade  # noqa: E402

R = random.Random(0)


def J(pts, a=0.22):
    return poly([(x + R.uniform(-a, a), y + R.uniform(-a, a)) for x, y in pts])


def lines(*segs):
    return " ".join(f"M {f1(a)},{f1(b)} L {f1(c)},{f1(d)}" for a, b, c, d in segs)


def solid(paths):
    out = list(paths)
    for p in paths:
        mat, tone = p[0].split()
        if tone == "shade":
            out.insert(0, (f"{mat} base", p[1]))
    return out


# ================================================================== clouds
def fog(name, seed, half, thick, humps, ref, h_m):
    """A sea of cloud seen from above (valley fog): a long, flat body whose top
    rises in a few low, uneven domes and thins out at both ends. Units: about
    10 m. Origin at the middle of the flat base."""
    rnd = random.Random(seed)
    top = []
    n = 60
    for i in range(n + 1):
        x = -half + 2 * half * i / n
        u = abs(x) / half
        env = max(0.0, 1 - u ** 2.6)  # thins toward the ends
        y = thick * env
        for cx, w, hh in humps:
            d = (x - cx) / w
            if abs(d) < 1:
                y += hh * env * (1 - d * d) ** 1.6
        y += rnd.uniform(-0.4, 0.4) * env
        top.append((x, -y))
    # the base: almost flat, the ends tucked up a little
    base_pts = [(half * 1.0, -0.6)] + [(half * (1 - 2 * k / 8) + rnd.uniform(-6, 6), rnd.uniform(-0.2, 0.6)) for k in range(1, 8)] + [(-half, -0.6)]
    outline = top + base_pts
    base = lib.smooth_closed(outline)
    # shade: the lower part, under a slow wavy line
    sh = []
    for i in range(n + 1):
        x = -half - 4 + (2 * half + 8) * i / n
        u = abs(x) / half
        env = max(0.0, 1 - u ** 2.6)
        sh.append((x, -(thick * env * 0.42 + rnd.uniform(-0.5, 0.5) + 0.8 * math.sin(x / 37 + seed))))
    shade = "M " + " L ".join(f"{f1(x)},{f1(y)}" for x, y in sh) + f" L {f1(half + 4)},{f1(4)} L {f1(-half - 4)},{f1(4)} Z"
    # lit: a crescent on the up-sun shoulder of each bigger dome
    lit = []
    for cx, w, hh in humps:
        if hh < thick * 0.55:
            continue
        u = abs(cx) / half
        env = max(0.0, 1 - u ** 2.6)
        peak = thick * env + hh * env
        d, _ = blob(cx - w * 0.28, -peak * 0.86, w * 0.45, max(1.6, hh * env * 0.38), rnd, 0.16)
        lit.append(d)
    add(name, "cloud.fog", h_m, ref, [("cloud base", base), ("cloud shade", shade), ("cloud lit", " ".join(lit))])


def lenticular(name, seed, layers, ref, h_m):
    """A stack of smooth lens clouds (altocumulus lenticularis) over a range in a strong
    westerly: each lens thin, pointed at both ends, slightly offset from the one below."""
    rnd = random.Random(seed)
    base, shade, lit = [], [], []
    y = 0.0
    for half, thick, dx in layers:
        top, bot = [], []
        n = 24
        for i in range(n + 1):
            u = -1 + 2 * i / n
            env = (1 - u * u) ** 0.9
            x = dx + half * u
            top.append((x, y - thick * env * (1 + 0.12 * math.sin(u * 3 + seed))))
            bot.append((x, y + thick * 0.18 * env))
        outline = top + bot[::-1][1:-1]
        base.append(lib.smooth_closed(outline))
        # the lower half of each lens in shade, the up-sun upper rim lit
        sh = [(dx + half * (-1 + 2 * i / n), y - thick * 0.35 * (1 - (-1 + 2 * i / n) ** 2) ** 0.9) for i in range(n + 1)]
        shade.append("M " + " L ".join(f"{f1(a)},{f1(b)}" for a, b in sh) + f" L {f1(dx + half + 2)},{f1(y + thick)} L {f1(dx - half - 2)},{f1(y + thick)} Z")
        lt = [(dx - half * 0.7 + half * 0.9 * i / 12, y - thick * (1 - (-0.7 + 0.9 * i / 12) ** 2) ** 0.9 * 1.02) for i in range(13)]
        lb = [(dx - half * 0.7 + half * 0.9 * i / 12, y - thick * (1 - (-0.7 + 0.9 * i / 12) ** 2) ** 0.9 * 0.7) for i in range(13)]
        lit.append(poly(lt + lb[::-1]))
        y -= thick * rnd.uniform(0.8, 1.05)
    add(name, "cloud.lenticular", h_m, ref, [("cloud base", " ".join(base)), ("cloud shade", " ".join(shade)), ("cloud lit", " ".join(lit))])


def clouds():
    lenticular("cloud/lenticular-a", 903, [(300, 13, 0), (236, 10, 28), (150, 8, 52)],
               "lenticular clouds stacked over the Southern Alps (and the Himalaya) in a strong westerly", 220)
    fog("cloud/fog-a", 901, 420, 7.5,
        [(-330, 46, 5), (-250, 70, 9), (-150, 52, 6), (-60, 90, 12), (40, 60, 7), (130, 84, 11), (240, 58, 6), (330, 50, 4)],
        "a sea of cloud filling a valley below a high viewpoint (Khumbu, Imja, the West Coast lowlands): flat, with a few low domes", 240)
    fog("cloud/fog-b", 902, 230, 6,
        [(-150, 50, 7), (-40, 74, 11), (80, 56, 6), (170, 40, 4)],
        "a broken piece of valley fog, drifting up a side valley", 190)


# ================================================================== McMurdo
def mcmurdo():
    """McMurdo Station: long, low, flat-roofed buildings in painted metal cladding.
    The cladding is the `roof` material (corrugated metal) so a composition's
    `roofs` table colours each building (blue, green, brown, teal...)."""
    global R
    REF = "McMurdo Station, Ross Island: insulated buildings in painted metal cladding (blue, green, tan, brown), raised a little off the volcanic scree"
    R = random.Random(911)
    # a: a long two-storey dormitory on short piles, an outside stair at one end
    W0, W1, T = -40, 30, -31
    p = [
        ("roof base", J([(W0, -2.5), (W0 + 0.3, T), (W1, T - 0.4), (W1, -2.6)])),
        ("roof shade", J([(W1, -2.6), (W1, T - 0.4), (W1 + 7, T + 0.6), (W1 + 7.2, -2.2)])),
        ("roof lit", J([(W0 - 0.6, T - 0.2), (W1 + 0.2, T - 0.6), (W1 + 7.4, T + 0.4), (W1 + 7.4, T - 1.6), (W1, T - 2.2), (W0 - 0.6, T - 1.8)])),
        ("metal base", " ".join(J([(x, 1.8), (x, -2.8), (x + 1.1, -2.8), (x + 1.1, 1.8)], 0.1) for x in (-38.6, -27, -14.2, -1, 12.4, 26, 35.4))),
        ("roof line", lines((W0 + 1, -16.6, W1 - 0.5, -17.0)), 0.5),
        ("opening base", " ".join(J(q, 0.1) for q in [
            [(-35.5, -25.6), (-32.4, -25.7), (-32.4, -22.6), (-35.5, -22.5)], [(-24, -25.8), (-20.8, -25.9), (-20.8, -22.8), (-24, -22.7)],
            [(-17.6, -25.8), (-14.6, -25.9), (-14.6, -22.8), (-17.6, -22.7)], [(-1.6, -26), (1.6, -26), (1.6, -22.9), (-1.6, -22.8)],
            [(16.2, -26.1), (19.4, -26.2), (19.4, -23.1), (16.2, -23)],
            [(-31, -11.8), (-27.8, -11.9), (-27.8, -8.8), (-31, -8.7)], [(-9, -12), (-5.8, -12), (-5.8, -8.9), (-9, -8.8)],
            [(4.6, -12), (7.8, -12.1), (7.8, -9), (4.6, -8.9)], [(22.8, -12.2), (26, -12.2), (26, -9.1), (22.8, -9)]])),
        ("opening glow", " ".join(J(q, 0.1) for q in [
            [(-24, -25.8), (-20.8, -25.9), (-20.8, -22.8), (-24, -22.7)], [(16.2, -26.1), (19.4, -26.2), (19.4, -23.1), (16.2, -23)],
            [(-9, -12), (-5.8, -12), (-5.8, -8.9), (-9, -8.8)]])),
        ("opening base", J([(-44.6, -3), (-44.4, -11), (-41.4, -11), (-41.4, -3)])),
        ("metal base", J([(-49, 1.8), (-41.4, -16.4), (-40.2, -16.4), (-47.6, 1.8)], 0.1)),
        ("metal base", J([(-45.2, -16.2), (-40, -16.4), (-40, -17.4), (-45.2, -17.2)], 0.1)),
    ]
    add("house/mcmurdo-a", "house.station", 8.5, REF + "; a two-storey dormitory block", solid(p), extra={"tint": "roof"})

    R = random.Random(912)
    # b: a long single-storey building with a shallow gable and an entry vestibule
    p = [
        ("roof base", J([(-30, -1.6), (-30, -15.4), (16, -15.8), (16, -1.6)])),
        ("roof shade", J([(16, -1.6), (16, -15.8), (17.2, -19.2), (23.6, -15.2), (23.8, -1.4)])),
        ("roof lit", J([(-31.2, -15.2), (16.2, -15.8), (16.2, -17.6), (-31.2, -17.0)])),
        ("metal base", J([(-31.6, -16.6), (16.6, -17.2), (17.4, -19.8), (24.6, -15.4), (24.2, -14.6), (17.2, -18.6), (16.4, -16.2), (-31.4, -15.6)], 0.1)),
        ("roof base", J([(-38, -1.5), (-38, -10.4), (-30, -10.6), (-30, -1.5)])),
        ("roof shade", J([(-30.2, -1.5), (-30.2, -10.6), (-29, -10.4), (-29, -1.5)])),
        ("metal base", J([(-38.8, -10.2), (-30, -10.6), (-30, -11.6), (-38.8, -11.2)], 0.1)),
        ("opening base", J([(-35.6, -1.5), (-35.4, -8.2), (-32.4, -8.2), (-32.4, -1.5)])),
        ("opening base", " ".join(J(q, 0.1) for q in [
            [(-24.6, -11.6), (-21.6, -11.7), (-21.6, -8.7), (-24.6, -8.6)], [(-12.8, -11.8), (-9.8, -11.8), (-9.8, -8.8), (-12.8, -8.7)],
            [(5.4, -11.9), (8.4, -12), (8.4, -9), (5.4, -8.9)]])),
        ("opening glow", J([(-12.8, -11.8), (-9.8, -11.8), (-9.8, -8.8), (-12.8, -8.7)], 0.1)),
        ("metal base", " ".join(J([(x, 1.8), (x, -1.8), (x + 1, -1.8), (x + 1, 1.8)], 0.1) for x in (-37, -24, -6, 14, 22))),
    ]
    add("house/mcmurdo-b", "house.station", 5, REF + "; a long single-storey building with a shallow gable", solid(p), extra={"tint": "roof"})

    R = random.Random(913)
    # c: a vehicle shop / warehouse: tall, a big roll-up door, a vent stack
    p = [
        ("roof base", J([(-24, 1.5), (-24, -34), (12, -35.4), (12, 1.5)])),
        ("roof shade", J([(12, 1.5), (12, -35.4), (22, -33.6), (22.4, 1.2)])),
        ("roof lit", J([(-25, -33.6), (12.2, -35.2), (22.6, -33.4), (22.6, -35.2), (12.2, -37.2), (-25, -35.6)])),
        ("opening base", J([(-17, 1.5), (-17, -20.4), (-0.6, -20.8), (-0.6, 1.5)])),
        ("roof line", lines((-16.4, -16.6, -1.2, -16.8), (-16.4, -12.4, -1.2, -12.6), (-16.4, -8, -1.2, -8.2)), 0.45),
        ("opening base", J([(4.4, 1.5), (4.4, -9.4), (8, -9.4), (8, 1.5)])),
        ("opening base", J([(3.6, -27.4), (7.6, -27.6), (7.6, -24.2), (3.6, -24.1)], 0.1)),
        ("opening glow", J([(3.6, -27.4), (7.6, -27.6), (7.6, -24.2), (3.6, -24.1)], 0.1)),
        ("metal base", J([(15.4, -34.4), (15.6, -43), (17.4, -43.2), (17.6, -34.2)], 0.1)),
        ("metal shade", J([(16.6, -34.4), (16.7, -43.1), (17.4, -43.2), (17.6, -34.2)], 0.1)),
        ("metal base", J([(14.8, -43.2), (18.2, -43.6), (18, -44.6), (15, -44.4)], 0.1)),
    ]
    add("house/mcmurdo-c", "house.station", 9.5, REF + "; a vehicle shop with a roll-up door and a vent stack", solid(p), extra={"tint": "roof"})

    R = random.Random(914)
    # fuel tank: a squat welded cylinder, white, with a shallow cone roof and a stair
    p = [
        ("wall base", J([(-24, 1.5), (-24.2, -36), (24.2, -36), (24, 1.5)], 0.15)),
        ("wall shade", J([(8, 1.5), (9, -36), (24.2, -36), (24, 1.5)], 0.15)),
        ("wall lit", J([(-24, 1.5), (-24.2, -36), (-17, -36), (-17.6, 1.5)], 0.15)),
        ("wall base", J([(-25, -35.4), (-12, -41), (0, -42.6), (12, -41), (25, -35.4), (24.4, -34.6), (-24.4, -34.6)], 0.15)),
        ("wall lit", J([(-25, -35.4), (-12, -41), (0, -42.6), (-2, -40.6), (-14, -38.6), (-24.6, -34.8)], 0.15)),
        ("metal line", lines((-24, -12.2, 24, -12.2), (-24.1, -24.2, 24.1, -24.2)), 0.35),
        ("metal base", J([(-14, 1.5), (14, -35.4), (16, -35.4), (-11.6, 1.5)], 0.1)),
        ("metal line", "M -13.4,0 L 14.6,-36.6 M -13,-3.6 L 15.2,-40", 0.4),
        ("metal base", J([(-3, -42.4), (-3, -45.4), (3, -45.6), (3, -42.4)], 0.1)),
    ]
    add("structure/fuel-tank-a", "structure.tank", 12, "McMurdo Station's fuel tank farm on the slope below Observation Hill: squat welded steel tanks, painted white", solid(p))


# ================================================================== yaks
def yaks():
    """Yak (Bos grunniens): a big shoulder hump, a long skirt of hair to the ground,
    a low head with upturned pale horns and a bushy tail. About 12 units per metre."""
    rnd = random.Random(921)
    # a: grazing, head down, facing left
    body = smooth_closed([(-12, -15), (-8, -21.5), (-2, -22.8), (6, -20.6), (13, -18.6), (16.4, -16.2), (16.8, -10.4),
                          (15.4, -5.2), (13.6, -4.6), (12.2, -6.0), (10.8, -4.4), (8.6, -5.4), (5.4, -4.2), (2.6, -5.6),
                          (-0.6, -4.0), (-3.8, -5.4), (-7.2, -4.4), (-10.4, -6.6), (-13.2, -7.6), (-14.4, -10.8)])
    head = smooth_closed([(-12.6, -14.4), (-16.6, -12.4), (-19.6, -8.6), (-20.4, -5.0), (-18.6, -3.6), (-16.2, -5.6), (-13.4, -8.6)])
    legs = " ".join(limb(pts, w0, w1) for pts, w0, w1 in [
        ([(-9.4, -6), (-9.8, 1.6)], 2.2, 1.7), ([(-5.6, -5), (-5.2, 1.6)], 2.2, 1.7),
        ([(9.6, -6), (10.2, 1.6)], 2.4, 1.7), ([(13.2, -6), (12.8, 1.6)], 2.2, 1.6)])
    tail = smooth_limb((16.2, -15.6), (18.6, -11), (17.8, -6.2), 1.6, 3.8)
    horns = " ".join([smooth_limb((-16.4, -12.0), (-18.8, -15.4), (-17.0, -17.6), 1.3, 0.4),
                      smooth_limb((-14.6, -12.8), (-15.2, -16.4), (-13.4, -17.8), 1.2, 0.4)])
    shade = smooth_closed([(-14, -9.2), (-4, -10.6), (6, -11.4), (14, -12.6), (18, -14), (19, 0), (-15, 0)])
    lit = smooth_closed([(-10.4, -17.4), (-7.4, -21.0), (-1.6, -22.2), (5, -20.4), (2, -19.6), (-3.6, -19.6), (-8.4, -17.0)])
    add("livestock/yak-a", "animal.yak", 1.9, "Bos grunniens (yak), grazing: Tingri plain, Tengboche and Lho pastures",
        [("branch base", " ".join([body, head, legs, tail])), ("branch shade", shade), ("branch lit", lit), ("bark base", horns)],
        species="yak")
    # b: standing, head up and turned to the viewer, white blaze, facing left
    body = smooth_closed([(-11, -16.8), (-7, -22.6), (-1, -23.8), (6, -21.2), (12.8, -19.2), (16.2, -16.6), (16.4, -10.6),
                          (15.0, -5.4), (13.4, -4.4), (11.8, -6.0), (10.0, -4.2), (7.8, -5.2), (4.6, -4.0), (1.6, -5.6),
                          (-1.4, -4.0), (-4.6, -5.2), (-7.6, -4.2), (-10.4, -6.4), (-12.6, -9.4), (-13.2, -13.4)])
    head = smooth_closed([(-10.4, -19.4), (-14.2, -21.0), (-17.6, -19.6), (-18.6, -16.4), (-17.8, -13.4), (-15.2, -12.8), (-12.2, -14.6)])
    legs = " ".join(limb(pts, w0, w1) for pts, w0, w1 in [
        ([(-8.4, -6), (-8.8, 1.6)], 2.3, 1.7), ([(-4.6, -5), (-4.0, 1.6)], 2.2, 1.7),
        ([(9.6, -6), (9.2, 1.6)], 2.4, 1.7), ([(13.0, -6), (13.8, 1.6)], 2.2, 1.6)])
    tail = smooth_limb((15.8, -16.4), (18.4, -12), (19.2, -7.2), 1.6, 3.6)
    horns = " ".join([smooth_limb((-16.8, -19.8), (-20.6, -21.6), (-19.6, -25.0), 1.3, 0.4),
                      smooth_limb((-12.6, -20.4), (-11.4, -23.6), (-13.0, -26.0), 1.3, 0.4)])
    blaze = smooth_closed([(-16.6, -19.4), (-14.6, -19.8), (-15.2, -16.4), (-16.4, -14.4), (-17.4, -16.6)])
    shade = smooth_closed([(-13, -10.2), (-3, -11.4), (7, -12.2), (14, -13.2), (18, -14.4), (19, 0), (-14, 0)])
    lit = smooth_closed([(-9.4, -19.0), (-6.4, -22.8), (-0.6, -23.2), (5.6, -21.0), (2.6, -20.6), (-2.6, -21.0), (-7.4, -18.6)])
    add("livestock/yak-b", "animal.yak", 2.0, "Bos grunniens (yak) with a white blaze, standing: Tingri plain, Khumbu pastures",
        [("branch base", " ".join([body, head, legs, tail])), ("branch shade", shade), ("branch lit", lit), ("bark base", horns + " " + blaze)],
        species="yak")


# ================================================================== Tengboche
def tengboche():
    """Tengboche (Dawa Choling) gompa: a whitewashed, slightly tapering hall with a
    deep red frieze under the roof, black-framed windows, a gilded pagoda roof over
    the lantern storey, victory banners at the corners, and the porch in front.
    About 4 units per metre."""
    global R
    R = random.Random(931)
    p = [
        # main hall, walls taper inward
        ("wall base", J([(-42, 1.5), (-40.6, -38), (24.6, -38.4), (26, 1.5)])),
        ("wall shade", J([(26, 1.5), (24.6, -38.4), (40.6, -37.2), (42, 1.2)])),
        ("wood base", J([(-41, -37.6), (24.8, -38.0), (24.8, -45.6), (-41, -45.2)]) + " " + J([(24.8, -38.0), (40.6, -36.8), (40.6, -44.4), (24.8, -45.6)])),
        ("wood shade", J([(24.8, -38.0), (40.6, -36.8), (40.6, -44.4), (24.8, -45.6)])),
        ("slate base", J([(-44, -45.2), (25, -45.8), (43, -44.2), (42.6, -46.6), (25, -48.4), (-44, -47.6)])),
        # lantern storey with its own frieze
        ("wall base", J([(-16, -47.6), (-15.6, -60), (10.6, -60.2), (11, -47.8)])),
        ("wall shade", J([(11, -47.8), (10.6, -60.2), (17.6, -59.4), (17.8, -47.4)])),
        ("wood base", J([(-15.8, -59.8), (17.6, -59.2), (17.6, -63.4), (-15.8, -63.8)])),
        # gilded pagoda roof and finial
        ("gold base", J([(-21, -63), (-6, -70.6), (6, -70.8), (23, -62.6), (22, -61.6), (-20, -62)])),
        ("gold lit", J([(-21, -63), (-6, -70.6), (-3, -70.6), (-15, -63.2)])),
        ("gold shade", J([(6, -70.8), (23, -62.6), (22, -61.6), (8, -66)])),
        ("gold base", J([(-1.6, -70.6), (-1.0, -77), (0, -80.4), (1.0, -77), (1.6, -70.6)], 0.1)),
        # victory banners (gyaltsen) on the roof corners
        ("gold base", " ".join(J(q, 0.1) for q in [[(-41, -47.4), (-40.6, -53.6), (-37.6, -53.6), (-37.4, -47.4)],
                                                   [(36.8, -46.4), (37.2, -52.4), (40, -52.2), (40.2, -46.2)]])),
        # windows in black trapezoid surrounds (wider at the bottom), a few lit at night
        ("opening base", " ".join(J(q, 0.1) for q in [
            [(-34, -26), (-33.4, -32.4), (-28.6, -32.4), (-28, -26)], [(-20.6, -26.2), (-20, -32.6), (-15.2, -32.6), (-14.6, -26.2)],
            [(5.4, -26.4), (6, -32.6), (10.8, -32.6), (11.4, -26.4)], [(14.6, -26.4), (15.2, -32.6), (20, -32.6), (20.6, -26.4)],
            [(-8.6, -51), (-8.2, -56.4), (-4.6, -56.4), (-4.2, -51)], [(1.8, -51), (2.2, -56.4), (5.8, -56.4), (6.2, -51)],
            [(-34, -10.2), (-33.4, -15.2), (-29.2, -15.2), (-28.6, -10.2)], [(30, -24.6), (30.4, -30.2), (33.8, -30), (34.2, -24.4)]])),
        ("opening glow", " ".join(J(q, 0.1) for q in [[(-19.8, -27), (-19.4, -31.6), (-15.8, -31.6), (-15.4, -27)],
                                                      [(2.4, -51.6), (2.8, -55.6), (5.4, -55.6), (5.6, -51.6)]])),
        # the porch: red pillars, a dark doorway, a small roof
        ("opening base", J([(-9, 1.5), (-8.8, -17), (1.2, -17.2), (1.4, 1.5)])),
        ("wood base", " ".join(J(q, 0.1) for q in [[(-12.4, 1.5), (-12.2, -18), (-10.6, -18), (-10.4, 1.5)],
                                                   [(2.8, 1.5), (3, -18.2), (4.6, -18.2), (4.8, 1.5)]])),
        ("slate base", J([(-15.4, -17.4), (7.6, -17.8), (8.6, -20.6), (-16.4, -20.2)])),
        ("wood base", J([(-14.8, -20.2), (8, -20.6), (8, -23.4), (-14.8, -23)])),
    ]
    add("structure/tengboche-gompa-a", "landmark.monastery", 20,
        "Tengboche (Dawa Choling) gompa, Khumbu: whitewashed hall, deep red frieze, gilded pagoda roof and victory banners", solid(p))


# ================================================================== trees and plants
def rhodo():
    """Rhododendron arboreum out of flower (summer to winter): a gnarled, low tree with
    dense dark leaf clusters at the ends of crooked limbs; gaps show the limbs."""
    lim = [limb([(0, 2), (-1, -8), (-6, -16), (-14, -24)], 4.6, 1.4), limb([(0.5, -4), (6, -12), (10, -22), (18, -26)], 3.6, 1.1),
           limb([(-2, -12), (0, -22), (-2, -34)], 2.6, 0.9), limb([(-8, -18), (-20, -18)], 1.8, 0.7)]
    lobes = [(-18, -26, 8, 6), (-6, -36, 9, 6.5), (6, -32, 7, 5), (17, -28, 8, 5.6), (-22, -18, 5, 4), (3, -42, 6, 4.4)]
    p, _ = crown(lobes, 941, shade_at=0.56, wob=0.18)
    add("tree/rhodo-arboreum-a", "tree.rhododendron", 7, "Rhododendron arboreum (lali guras) out of flower, Tengboche forest",
        [("trunk base", " ".join(lim))] + p, species="rhododendron", leaf="leafDark")
    lim = [limb([(0, 2), (2, -8), (-1, -18), (3, -26)], 3.8, 1.2), limb([(1, -8), (-10, -16)], 2.2, 0.8), limb([(2, -14), (12, -20)], 2, 0.8)]
    lobes = [(-12, -18, 7, 5), (4, -30, 8, 6), (13, -22, 7, 5), (-3, -22, 5, 4)]
    p, _ = crown(lobes, 942, shade_at=0.58, wob=0.18)
    add("tree/rhodo-arboreum-b", "tree.rhododendron", 4.5, "Rhododendron arboreum, a crooked young tree out of flower",
        [("trunk base", " ".join(lim))] + p, species="rhododendron", leaf="leafDark")


def kahikatea():
    """Kahikatea (Dacrycarpus dacrydioides): a tall, straight grey trunk and a narrow,
    tufted crown over the upper half, clumps of foliage on short upswept branches,
    the trunk showing between them. Lake Matheson's swamp forest."""
    for name, seed, H, w, h_m, ref in (
            ("tree/kahikatea-a", 951, 120, 15, 45, "Dacrycarpus dacrydioides (kahikatea), a tall emergent at Lake Matheson"),
            ("tree/kahikatea-b", 952, 96, 13, 35, "Dacrycarpus dacrydioides (kahikatea), a younger, denser tree")):
        rnd = random.Random(seed)
        lobes, br = [], []
        y = -H * 0.42
        k = 0
        while y > -H + 6:
            t = (-y - H * 0.42) / (H * 0.58)
            ww = w * (1 - 0.55 * t) * rnd.uniform(0.75, 1.1)
            side = -1 if k % 2 == 0 else 1
            cx = side * ww * rnd.uniform(0.25, 0.55)
            lobes.append((cx, y, ww * rnd.uniform(0.45, 0.6), rnd.uniform(4.6, 6.4)))
            if rnd.random() < 0.7:
                lobes.append((-cx * 0.6, y - rnd.uniform(2, 4), ww * rnd.uniform(0.3, 0.45), rnd.uniform(3.6, 5)))
            br.append(limb([(0, y + 5), (cx * 0.8, y + 0.5)], 1.4, 0.6))
            y -= rnd.uniform(7, 10)
            k += 1
        lobes.append((rnd.uniform(-1, 1), -H + 3, 3, 4.6))
        p, _ = crown(lobes, seed, shade_at=0.5, wob=0.2, lit_scale=0.9)
        add(name, "tree.podocarp", h_m, ref,
            [("bark base", limb([(0, 2), (0.6, -H * 0.5), (-0.4, -H + 6)], w * 0.32, 1.4)), ("bark shade", limb([(1, 2), (1.4, -H * 0.5)], w * 0.14, 0.8)),
             ("bark base", " ".join(br))] + p, species="kahikatea", leaf="olive")


def harakeke():
    """Harakeke (Phormium tenax, New Zealand flax): a fan of stiff sword leaves from
    the base, the outer ones arching over, and tall dark flower stalks above."""
    for name, seed, n, L, stalks, h_m in (("plant/harakeke-a", 961, 13, 30, 2, 3.2), ("plant/harakeke-b", 962, 10, 24, 1, 2.6)):
        rnd = random.Random(seed)
        bl = []
        for i in range(n):
            a = -62 + 124 * i / (n - 1) + rnd.uniform(-5, 5)
            ar = math.radians(a)
            ln = L * rnd.uniform(0.7, 1.0) * (1 - 0.25 * abs(a) / 62)
            droop = max(0, abs(a) - 25) * 0.22 * ln / L
            tip = (math.sin(ar) * ln + (droop * 0.6 if a > 0 else -droop * 0.6), -math.cos(ar) * ln + droop * 1.6)
            mid = (math.sin(ar) * ln * 0.5, -math.cos(ar) * ln * 0.62)
            bl.append(blade((rnd.uniform(-1.5, 1.5), 1.5), mid, tip, rnd.uniform(1.5, 2.0), n=12))
        st = []
        fl = []
        for k in range(stalks):
            x = rnd.uniform(-4, 4)
            top = -L * rnd.uniform(1.35, 1.6)
            st.append(limb([(x, -6), (x + rnd.uniform(-1.5, 1.5), top)], 1.1, 0.5))
            for j in range(4):
                yy = top * (0.72 + 0.08 * j)
                s = 1 if j % 2 else -1
                fl.append(limb([(x, yy), (x + s * rnd.uniform(2.5, 4), yy - rnd.uniform(1.6, 3.2))], 0.9, 0.5))
        shade = smooth_closed([(-40, -8), (-16, -13), (0, -16), (16, -12), (40, -6), (40, 4), (-40, 4)])
        lit = []
        for b in bl[1:n // 2]:
            pass
        add(name, "plant.harakeke", h_m, "Phormium tenax (harakeke, New Zealand flax), the shore of Lake Matheson",
            [("trunk base", " ".join(st + fl)), ("leaf base", " ".join(bl)), ("leaf shade", shade),
             ("leaf lit", " ".join(bl[1:n // 2 - 1]))], species="harakeke", leaf="olive")


# ================================================================== Tingri houses
def tingri():
    """Tingri, Tibet: whitewashed, flat-roofed houses with walls that taper inward, a dark
    parapet of stacked brushwood/stone on the roof, black window surrounds wider at the
    bottom, red-brown lintels, and a bundle of prayer flags on a stick at a roof corner.
    About 4 units per metre."""
    global R
    REF = "Tingri, Tibet: whitewashed flat-roofed house, tapering walls, dark brushwood parapet, black trapezoid window surrounds"
    R = random.Random(971)
    p = [
        ("wall base", J([(-18, 1.5), (-16.8, -22), (8.6, -22.4), (9.8, 1.5)])),
        ("wall shade", J([(9.8, 1.5), (8.6, -22.4), (14.8, -21.6), (15.6, 1.2)])),
        ("slate base", J([(-17.4, -21.8), (8.8, -22.2), (8.8, -25.4), (-17.4, -25)]) + " " + J([(8.8, -22.2), (15, -21.4), (15, -24.4), (8.8, -25.4)])),
        ("slate shade", J([(8.8, -22.2), (15, -21.4), (15, -24.4), (8.8, -25.4)])),
        ("wood base", " ".join(J(q, 0.1) for q in [[(-14.4, -16.4), (-9.2, -16.6), (-9.2, -17.6), (-14.4, -17.4)], [(-4.4, -16.6), (0.8, -16.8), (0.8, -17.8), (-4.4, -17.6)]])),
        ("opening base", " ".join(J(q, 0.1) for q in [
            [(-14.6, -10.6), (-13.8, -16.2), (-9.8, -16.4), (-9.0, -10.6)], [(-4.6, -11.2), (-3.8, -16.4), (0.2, -16.6), (1.0, -11.2)],
            [(-13.6, -2.6), (-13.0, -6.6), (-10.0, -6.6), (-9.4, -2.6)]])),
        ("opening glow", J([(-3.8, -12), (-3.2, -15.6), (-0.4, -15.8), (0.2, -12)], 0.1)),
        ("opening base", J([(2.4, 1.5), (2.8, -8.6), (6.6, -8.6), (7.0, 1.5)])),
        ("wood base", J([(2.0, -8.4), (7.4, -8.6), (7.4, -9.8), (2.0, -9.6)], 0.1)),
        ("pole base", J([(12.6, -24), (12.9, -34), (13.5, -34), (13.4, -24)], 0.08)),
        ("cloth base", " ".join(J(q, 0.1) for q in [[(13.4, -33.6), (17.6, -32.2), (16.8, -30.6), (13.4, -31.4)],
                                                    [(13.4, -31.0), (16.2, -29.0), (15.0, -28.0), (13.4, -28.8)],
                                                    [(12.9, -33.2), (9.8, -31.4), (10.4, -30.2), (12.9, -31.0)]])),
    ]
    add("house/tingri-a", "house.tibetan", 6.5, REF, solid(p), tip="13.2,-34")
    R = random.Random(972)
    p = [
        ("wall base", J([(-24, 1.5), (-23, -13.4), (2.6, -13.8), (3.4, 1.5)])),
        ("wall shade", J([(3.4, 1.5), (2.6, -13.8), (7.6, -13.0), (8.0, 1.2)])),
        ("slate base", J([(-23.6, -13.2), (2.8, -13.6), (2.8, -16.2), (-23.6, -15.8)]) + " " + J([(2.8, -13.6), (7.8, -12.8), (7.8, -15.4), (2.8, -16.2)])),
        ("slate shade", J([(2.8, -13.6), (7.8, -12.8), (7.8, -15.4), (2.8, -16.2)])),
        # the walled yard, lower, with a gateway
        ("wall base", J([(8.0, 1.5), (8.2, -6.4), (27.6, -6.8), (28.0, 1.5)])),
        ("slate base", J([(7.8, -6.2), (28.0, -6.6), (28.0, -7.8), (7.8, -7.4)])),
        ("opening base", J([(15.6, 1.5), (15.8, -4.4), (19.0, -4.4), (19.2, 1.5)])),
        ("opening base", " ".join(J(q, 0.1) for q in [[(-20.4, -5.8), (-19.8, -10.4), (-16.6, -10.4), (-16.0, -5.8)],
                                                      [(-8.4, -6.2), (-7.8, -10.6), (-4.8, -10.6), (-4.2, -6.2)]])),
        ("opening glow", J([(-19.8, -6.4), (-19.4, -9.8), (-17.0, -9.8), (-16.6, -6.4)], 0.1)),
        ("wood base", " ".join(J(q, 0.1) for q in [[(-20.6, -10.6), (-16.0, -10.8), (-16.0, -11.8), (-20.6, -11.6)],
                                                   [(-8.6, -10.8), (-4.2, -11.0), (-4.2, -12.0), (-8.6, -11.8)]])),
        ("opening base", J([(-13.2, 1.5), (-12.8, -7.2), (-10.0, -7.2), (-9.6, 1.5)])),
        ("rock base", J([(23.0, -7.6), (24.6, -9.6), (26.6, -9.4), (27.2, -7.6)], 0.1)),
    ]
    add("house/tingri-b", "house.tibetan", 4.5, "Tingri: a long single-storey farmhouse with a walled yard and a dark parapet", solid(p))


# ================================================================== Baltoro ice sails
def ice_sails():
    """Ice pinnacles ("ice sails") standing out of the rubble of the Baltoro and the
    Godwin-Austen glaciers: steep, faceted towers of old ice, lit white on the sun side,
    blue-grey in shade, streaked with a little grit at the foot."""
    rnd = random.Random(981)
    for name, h_m, pts, seed in (
            ("rock/ice-sail-a", 14, [(-16, 1.5), (-11, -12), (-7, -20), (-4.4, -34), (-1.6, -46), (1.4, -38), (3.6, -30), (6.4, -24),
                                     (9.6, -14), (12, -8), (16, 1.5)], 982),
            ("rock/ice-sail-b", 9, [(-20, 1.5), (-14, -8), (-10, -16), (-6.6, -26), (-3, -20), (0.6, -28), (4, -18), (8.8, -12),
                                    (13, -6), (20, 1.5)], 983)):
        r = random.Random(seed)
        outline = [(x + r.uniform(-0.4, 0.4), y + r.uniform(-0.4, 0.4)) for x, y in pts]
        top = min(outline, key=lambda p: p[1])
        base = poly(outline)
        # shade: the right-hand faces, split along a crooked spine from the top down
        spine = [top, (top[0] + 1.8, top[1] * 0.62), (top[0] + 0.6, top[1] * 0.3), (top[0] + 2.4, 2)]
        shade = poly(spine + [(30, 2), (30, top[1] - 4)])
        # lit: a sliver along the up-sun edge
        lit = poly([top, (top[0] - 2.2, top[1] * 0.55), (top[0] - 6.4, top[1] * 0.2), (top[0] - 3.6, top[1] * 0.3), (top[0] - 1.0, top[1] * 0.7)])
        grit = poly([(-16, 1.5), (-12, -2.4), (-6, -3.6), (0, -2.2), (6, -3.8), (12, -2.0), (16, 1.5)])
        add(name, "rock.ice", h_m, "Ice pinnacles (ice sails) of the Baltoro and Godwin-Austen glaciers, Concordia",
            [("snow base", base), ("snow shade", shade), ("snow lit", lit), ("rock base", grit)])


NAMES = []


def main():
    for f in (clouds, mcmurdo, yaks, tengboche, rhodo, kahikatea, harakeke, tingri, ice_sails):
        f()
    for name, a in lib.A.items():
        path = os.path.join(ROOT, name + ".svg")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as fh:
            fh.write(lib.svg(a))
        NAMES.append(name)
    print(len(NAMES), "assets written:", ", ".join(NAMES))


if __name__ == "__main__":
    main()
