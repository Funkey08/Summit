"""Boats, trains, tents, rocks, cairns and kites (third batch). Imported by _exemplars_v3.py.

Boats stand on their waterline: (0, 0) is the waterline at mid-hull, the hull
dips at most 2 units below. Vehicles stand on the rail head. Tents and rocks
stand on the ground."""
import math
import random

from _v3_lib import add, blob, f1, limb, poly, smooth_closed

R = random.Random(0)


def J(pts, a=0.2):
    return poly([(x + R.uniform(-a, a), y + R.uniform(-a, a)) for x, y in pts])


def lines(*segs):
    return " ".join(f"M {f1(a)},{f1(b)} L {f1(c)},{f1(d)}" for a, b, c, d in segs)


def boats():
    global R
    R = random.Random(601)
    add("boat/sail-a", "boat.sail", 11, "Small sloop (cruising yacht), Lake Kawaguchi, Table Bay, Burrard Inlet, Pucón",
        [("livery base", smooth_closed([(-16, -3.6), (16, -4.4), (13, -0.2), (6, 1.6), (-10, 1.6), (-14.6, -0.4)])),
         ("livery shade", poly([(-20, -0.8), (20, -1.4), (20, 3), (-20, 3)])),
         ("wood base", J([(-6, -4), (6, -4.3), (5.6, -6.2), (-5, -6)], 0.1)),
         ("pole base", J([(-0.6, -4.2), (-0.4, -44), (0.4, -44), (0.6, -4.2)], 0.03)),
         ("sail base", smooth_closed([(0.9, -42.6), (1.4, -30), (2.2, -14), (2.4, -7.6), (14.2, -7.8), (9, -20), (2.6, -36)]) + " "
          + poly([(-0.9, -40), (-1.2, -7.4), (-13.6, -7)])),
         ("sail shade", poly([(-0.9, -40), (-1.2, -7.4), (-13.6, -7)])),
         ("sail lit", poly([(1.2, -40), (2.4, -8), (4, -8), (2.4, -30)]))],
        tip="0,-44", extra={"tint": "livery"})
    R = random.Random(602)
    add("boat/sail-b", "boat.sail", 8, "Dinghy or small day-sailer with one sail, heeling a little",
        [("livery base", smooth_closed([(-10, -2.6), (10, -3.2), (8, 0), (3, 1.4), (-7, 1.4), (-9.6, -0.2)])),
         ("livery shade", poly([(-14, -0.4), (14, -1), (14, 3), (-14, 3)])),
         ("pole base", limb([(0, -3), (3.4, -32)], 0.8, 0.5)),
         ("sail base", smooth_closed([(3.6, -31), (4.6, -20), (5, -6.6), (15, -5.8), (11, -16)])),
         ("sail shade", poly([(8, -30), (16, -30), (16, -5), (10, -5.6), (9, -16)]))],
        tip="3.4,-32", extra={"tint": "livery"})
    R = random.Random(603)
    add("boat/catamaran-a", "boat.catamaran", 12, "Waikīkī beach catamaran (the sailing tour boats off the Royal Hawaiian)",
        [("livery base", smooth_closed([(-20, -3), (16, -3.6), (20, -2), (13, 1.4), (-17, 1.4)])),
         ("livery shade", poly([(-24, -0.4), (24, -1), (24, 3), (-24, 3)])),
         ("wood base", J([(-18, -3.4), (16, -3.8), (16, -5.2), (-18, -4.8)], 0.1)),
         ("pole base", J([(-1.4, -5), (-1.2, -44), (-0.4, -44), (-0.2, -5)], 0.03)),
         ("sail base", smooth_closed([(-0.3, -43), (0.6, -28), (1.6, -8), (17, -8.6), (9.6, -24)]) + " " + poly([(-1.4, -38), (-1.6, -8), (-13, -8)])),
         ("sail shade", poly([(-1.4, -38), (-1.6, -8), (-13, -8)])),
         ("sail lit", poly([(-0.2, -40), (1.6, -9), (3.4, -9), (1.4, -28)]))],
        tip="-0.8,-44", extra={"tint": "livery"})
    R = random.Random(604)
    add("boat/rowing-a", "boat.rowing", 1.2, "Wooden rowing boat (hire boats on Lake Kawaguchi, Lake Batur)",
        [("livery base", smooth_closed([(-14, -4.2), (-8, -2.4), (8, -2.6), (13.6, -4.6), (11, -0.6), (4, 1.2), (-6, 1.2), (-12, -0.6)])),
         ("livery shade", poly([(-16, -1.4), (16, -1.8), (16, 3), (-16, 3)])),
         ("wood base", J([(-11, -3.6), (11, -3.8), (10.6, -3), (-10.6, -2.8)], 0.08)),
         ("wood base", limb([(-4, -3.4), (-14, 1.6)], 0.8, 0.6) + " " + limb([(4, -3.6), (13, 1.4)], 0.8, 0.6))],
        extra={"tint": "livery"})
    R = random.Random(605)
    add("boat/jukung-a", "boat.jukung", 1.5, "Jukung (Balinese outrigger canoe) on Lake Batur",
        [("livery base", smooth_closed([(-18, -3.4), (-12, -2.2), (12, -2.4), (18.6, -4.4), (14, -0.2), (6, 1.2), (-8, 1.2), (-15, -0.2)])),
         ("livery shade", poly([(-20, -1.2), (20, -1.6), (20, 3), (-20, 3)])),
         ("wood base", " ".join([limb([(-7, -2.2), (-9, -6.4), (-14, -6.8), (-18, -3), (-19, 0.2)], 0.7, 0.6),
                                 limb([(7, -2.4), (9, -6.6), (14, -7), (18, -3.2), (19, 0)], 0.7, 0.6),
                                 limb([(-23, 0.2), (-14, 0.6), (14, 0.4), (23, -0.2)], 1.1, 1.1)]))],
        extra={"tint": "livery"})
    R = random.Random(606)
    add("boat/ship-a", "boat.ship", 40, "Bulk carrier or container ship at anchor (Table Bay, Burrard Inlet, Victoria Harbour)",
        [("livery base", J([(-60, -12), (52, -12.4), (60, -16), (56, -2), (48, 1.6), (-56, 1.6), (-60, -4)], 0.2)),
         ("livery shade", poly([(-64, -5), (64, -6), (64, 3), (-64, 3)])),
         ("wall base", J([(-54, -12), (-54, -30), (-38, -30.4), (-38, -12)], 0.15) + " " + J([(-52, -30.4), (-52, -34), (-42, -34.2), (-42, -30.4)], 0.1)),
         ("wall shade", J([(-42, -12), (-42, -30.4), (-38, -30.4), (-38, -12)], 0.05)),
         ("paint base", " ".join(J([(x, -12), (x, -12 - hh), (x + 8, -12 - hh), (x + 8, -12)], 0.1) for x, hh in ((-34, 7), (-25, 9), (-16, 7), (-7, 9), (2, 6), (11, 9), (20, 7), (29, 5)))),
         ("paint shade", poly([(-40, -13), (60, -13), (60, -9), (-40, -9)])),
         ("opening glow", " ".join(J([(-52, y), (-40, y), (-40, y + 1.2), (-52, y + 1.2)], 0.05) for y in (-26, -21, -16))),
         ("metal base", J([(-48, -34), (-47.4, -40), (-46.6, -40), (-46.4, -34)], 0.05))],
        extra={"tint": "livery"})
    R = random.Random(607)
    add("boat/ferry-a", "boat.ferry", 10, "Star Ferry (Victoria Harbour): a green-and-white double-ended ferry",
        [("livery base", J([(-34, -7), (34, -7.4), (30, -1), (22, 1.6), (-22, 1.6), (-30, -1)], 0.2)),
         ("livery shade", poly([(-36, -2), (36, -2.6), (36, 3), (-36, 3)])),
         ("wall base", J([(-28, -7), (-28, -14), (28, -14.4), (28, -7.2)], 0.1) + " " + J([(-24, -14), (-24, -19), (24, -19.4), (24, -14.2)], 0.1)),
         ("wall shade", J([(22, -7.2), (22, -19.4), (28, -14.4), (28, -7.2)], 0.05)),
         ("roof base", J([(-26, -19), (26, -19.4), (25, -21), (-25, -20.6)], 0.1)),
         ("pole base", J([(-0.4, -21), (-0.3, -26), (0.3, -26), (0.4, -21)], 0.03)),
         ("opening base", " ".join(J([(x, -12.6), (x + 3, -12.6), (x + 3, -9), (x, -9)], 0.05) for x in range(-25, 24, 5))),
         ("opening glow", " ".join(J([(x, -17.6), (x + 3, -17.6), (x + 3, -15), (x, -15)], 0.05) for x in range(-21, 21, 5)))],
        extra={"tint": "livery"})


def vehicles():
    global R
    # Gornergrat cog railway: red articulated railcars on a rack line (also used as the generic small red train)
    R = random.Random(611)
    add("vehicle/railcar-a", "vehicle.train", 3.6, "Gornergrat Bahn railcar (red, articulated), the cog railway above Zermatt; a generic small red train",
        [("livery base", J([(-24, -2.6), (-24, -13), (-21, -15.4), (22, -15.6), (25, -13), (25, -2.6)], 0.1)),
         ("livery shade", poly([(-30, -5.2), (30, -5.4), (30, 3), (-30, 3)])),
         ("livery lit", poly([(-24, -15.4), (25, -15.6), (25, -14.2), (-24, -14)])),
         ("opening base", " ".join(J([(x, -12.6), (x + 5, -12.6), (x + 5, -8), (x, -8)], 0.05) for x in (-21, -14, -7, 0, 7, 14)) + " " + J([(21, -12.6), (23.6, -12.4), (23.6, -8), (21, -8)], 0.05)),
         ("opening glow", " ".join(J([(x, -12.6), (x + 5, -12.6), (x + 5, -8), (x, -8)], 0.05) for x in (-21, -14, -7, 0, 7, 14))),
         ("metal base", " ".join(J([(x, -2.8), (x, 1.5), (x + 6, 1.5), (x + 6, -2.8)], 0.05) for x in (-19, 13)) + " " + J([(-4, -15.6), (-2, -18.6), (6, -18.6), (8, -15.6)], 0.05)),
         ("metal line", lines((-1, -18.6, -4, -22), (5, -18.6, 8, -22)), 0.4)],
        extra={"tint": "livery"})
    R = random.Random(612)
    add("vehicle/railcar-b", "vehicle.train", 3.6, "Second car of the red railcar (couple behind railcar-a)",
        [("livery base", J([(-24, -2.6), (-24, -15.4), (24, -15.6), (24, -2.6)], 0.1)),
         ("livery shade", poly([(-30, -5.2), (30, -5.4), (30, 3), (-30, 3)])),
         ("livery lit", poly([(-24, -15.4), (24, -15.6), (24, -14.2), (-24, -14)])),
         ("opening base", " ".join(J([(x, -12.6), (x + 5, -12.6), (x + 5, -8), (x, -8)], 0.05) for x in (-21, -14, -7, 0, 7, 14))),
         ("opening glow", " ".join(J([(x, -12.6), (x + 5, -12.6), (x + 5, -8), (x, -8)], 0.05) for x in (-21, -7, 7, 14))),
         ("metal base", " ".join(J([(x, -2.8), (x, 1.5), (x + 6, 1.5), (x + 6, -2.8)], 0.05) for x in (-19, 13)))],
        extra={"tint": "livery"})
    # CN mainline freight through the Robson valley
    R = random.Random(613)
    add("vehicle/loco-a", "vehicle.train", 4.6, "CN diesel locomotive (red, black and white), Yellowhead mainline below Mount Robson",
        [("livery base", J([(-28, -3.4), (-28, -15), (-12, -15.2), (-12, -19.6), (-2, -19.8), (2, -15.4), (28, -15.4), (28, -3.4)], 0.1)),
         ("livery shade", poly([(-32, -7.4), (32, -7.6), (32, 3), (-32, 3)])),
         ("opening base", J([(-10, -18), (-3.4, -18), (-1, -15.6), (-10, -15.6)], 0.05)),
         ("opening glow", J([(-10, -18), (-3.4, -18), (-1, -15.6), (-10, -15.6)], 0.05)),
         ("metal base", " ".join(J([(x, -3.6), (x, 1.5), (x + 12, 1.5), (x + 12, -3.6)], 0.05) for x in (-24, 12)) + " " + J([(-28, -3.6), (28, -3.6), (28, -2), (-28, -2)], 0.05)),
         ("paint base", J([(-28, -10.6), (28, -10.8), (28, -9.4), (-28, -9.2)], 0.05))],
        extra={"tint": "livery"})
    R = random.Random(614)
    add("vehicle/freight-a", "vehicle.train", 4.2, "Freight car (boxcar / covered hopper) for a long mixed train",
        [("livery base", J([(-24, -3.4), (-24, -17), (24, -17.2), (24, -3.4)], 0.1)),
         ("livery shade", poly([(-30, -7), (30, -7.2), (30, 3), (-30, 3)])),
         ("livery line", lines((-12, -16.6, -12, -4), (0, -16.8, 0, -4), (12, -16.8, 12, -4)), 0.4),
         ("metal base", " ".join(J([(x, -3.6), (x, 1.5), (x + 9, 1.5), (x + 9, -3.6)], 0.05) for x in (-22, 13)))],
        extra={"tint": "livery"})


def tents():
    global R
    R = random.Random(621)
    add("tent/dome-a", "tent.dome", 1.3, "Expedition dome tent (two-person), base camps from Everest to Concordia",
        [("cloth base", smooth_closed([(-12, 1.5), (-11, -6), (-5, -11.6), (2, -12.4), (9, -8), (12.4, 1.5)])),
         ("cloth shade", poly([(2, -14), (14, -14), (14, 2), (5, 2), (3, -4)])),
         ("cloth lit", smooth_closed([(-11, -4), (-8.6, -9), (-4, -11.4), (-6, -8), (-9, -3.4)])),
         ("pole line", "M -11.6,1.2 C -9,-10 4,-14 12,1.2 M -8,-9.6 C -2,-6 6,-4 10,-8", 0.45),
         ("opening base", smooth_closed([(-4, 1.5), (-3, -5), (0, -7), (2.6, -5.4), (3.4, 1.5)]))],
        extra={"tint": "cloth"})
    R = random.Random(622)
    add("tent/dome-b", "tent.dome", 1.5, "Three-person geodesic tent with a vestibule, guyed down",
        [("cloth base", smooth_closed([(-16, 1.5), (-14, -4), (-8, -12), (0, -14.4), (7, -12), (12, -6), (18, 1.5)])),
         ("cloth shade", poly([(3, -16), (20, -16), (20, 2), (8, 2), (5, -6)])),
         ("cloth lit", smooth_closed([(-14, -3), (-10, -9.6), (-4, -13.2), (-7, -9), (-11, -2.6)])),
         ("pole line", "M -15,1 C -12,-12 6,-16 14,-3 M -8,-12 C -2,-8 8,-4 17,1", 0.45),
         ("cloth line", "M -16,1.4 L -21,1.6 M 18,1.4 L 23,1.6", 0.35),
         ("opening base", smooth_closed([(8, 1.5), (9, -3.6), (12, -5), (14.4, -2), (15, 1.5)]))],
        extra={"tint": "cloth"})
    R = random.Random(623)
    add("tent/tunnel-a", "tent.tunnel", 1.2, "Tunnel tent, low and long, pitched end-on to the wind",
        [("cloth base", smooth_closed([(-20, 1.5), (-18, -5), (-12, -9.6), (6, -10.4), (14, -7), (18, 1.5)])),
         ("cloth shade", poly([(6, -12), (20, -12), (20, 2), (10, 2)])),
         ("cloth line", "M -12,-9.4 C -14,-4 -14,0 -13,1.4 M -3,-10 C -5,-4 -5,0 -4,1.4 M 6,-10.2 C 4,-4 4,0 5,1.4", 0.45)],
        extra={"tint": "cloth"})
    R = random.Random(624)
    add("tent/mess-a", "tent.mess", 2.4, "Mess or kitchen tent at a base camp: a big ridge tent with a rock-weighted skirt",
        [("cloth base", J([(-24, 1.5), (-22, -14), (-6, -24), (14, -24.4), (26, -14.4), (27, 1.5)], 0.3)),
         ("cloth shade", J([(14, -24.4), (26, -14.4), (27, 1.5), (13, 1.5)], 0.1)),
         ("cloth lit", J([(-22, -14), (-6, -24), (-3, -24), (-18, -13.4)], 0.1)),
         ("opening base", J([(-4, 1.5), (-3, -10), (3, -10.2), (4, 1.5)], 0.1)),
         ("rock base", " ".join(blob(x, 0.4, 2.2, 1.6, R, 0.2, 7)[0] for x in (-20, -12, 9, 20)))],
        extra={"tint": "cloth"})


def rocks():
    global R
    for k, (name, h, ref, lobes) in enumerate((
            ("rock/granite-pile-a", 4, "Weathered granite tors (Alabama Hills, the Sierra)", [(-14, -8, 12, 9), (6, -9, 13, 10), (-4, -22, 10, 8), (18, -6, 7, 6)]),
            ("rock/granite-pile-b", 2.5, "Rounded granite boulders, two leaning together", [(-8, -7, 9, 8), (8, -9, 10, 9.6)]),
            ("rock/boulder-c", 1.4, "Rounded granite boulder (Kosciuszko, Ramshead Range)", [(0, -8, 14, 9)]))):
        R = random.Random(631 + k)
        base, lit, shade = [], [], []
        for cx, cy, rx, ry in lobes:
            d, _ = blob(cx, cy, rx, ry, R, 0.08, 9)
            base.append(d)
            l, _ = blob(cx - rx * 0.35, cy - ry * 0.45, rx * 0.6, ry * 0.45, R, 0.1, 8)
            lit.append(l)
            s, _ = blob(cx + rx * 0.4, cy + ry * 0.35, rx * 0.8, ry * 0.75, R, 0.1, 8)
            shade.append(s)
        add(name, "rock.boulder", h, ref, [("rock base", " ".join(base) + " " + poly([(-20, 1.5), (24, 1.5), (20, -1), (-18, -1)]) if k == 0 else " ".join(base)),
                                           ("rock shade", " ".join(shade)), ("rock lit", " ".join(lit))], extra={"rock": "granite"})
    R = random.Random(634)
    add("rock/lava-a", "rock.lava", 1.5, "Angular block of dark lava (Teide's Las Cañadas, Batur)",
        [("rock base", J([(-12, 1.5), (-13, -4), (-8, -10), (-1, -11.6), (6, -8.6), (11, -9.4), (13, 1.5)], 0.3)),
         ("rock lit", J([(-13, -4), (-8, -10), (-1, -11.6), (-3, -8), (-9, -6)], 0.1)),
         ("rock shade", J([(6, -8.6), (11, -9.4), (14, 2), (4, 2), (3, -4)], 0.1))], extra={"rock": "lava"})
    R = random.Random(635)
    add("rock/lava-b", "rock.lava", 0.8, "Small lava blocks and clinker", [
        ("rock base", J([(-10, 1.5), (-9, -4), (-4, -6.6), (0, -4), (3, -7), (8, -5), (10, 1.5)], 0.3)),
        ("rock lit", J([(-9, -4), (-4, -6.6), (-3, -4), (-7, -2.6)], 0.1)), ("rock shade", J([(3, -7), (8, -5), (11, 2), (4, 2)], 0.1))], extra={"rock": "lava"})
    R = random.Random(636)
    add("rock/limestone-a", "rock.limestone", 2.2, "Grey limestone block with sharp karst edges (Carstensz, Lakes Valley)",
        [("rock base", J([(-14, 1.5), (-12, -8), (-9, -12), (-2, -14.6), (4, -12), (9, -14), (13, -6), (14, 1.5)], 0.3)),
         ("rock lit", J([(-12, -8), (-9, -12), (-2, -14.6), (-4, -9), (-10, -6)], 0.1)),
         ("rock shade", J([(4, -12), (9, -14), (13, -6), (15, 2), (5, 2), (6, -6)], 0.1)),
         ("rock line", lines((-4, -10, -2, -3), (2, -12, 3, -6)), 0.5)], extra={"rock": "limestone"})
    R = random.Random(637)
    add("rock/scree-a", "rock.scree", 0.6, "A scatter of moraine stones (Khumbu, Concordia, Elbrus)",
        [("rock base", " ".join(blob(x, -r * 0.6, r * 1.2, r * 0.8, R, 0.2, 7)[0] for x, r in ((-14, 2.4), (-6, 3.6), (3, 2.2), (10, 3), (17, 1.8)))),
         ("rock shade", " ".join(blob(x + r * 0.5, -r * 0.2, r, r * 0.6, R, 0.2, 7)[0] for x, r in ((-14, 2.4), (-6, 3.6), (3, 2.2), (10, 3), (17, 1.8)))),
         ("rock lit", " ".join(blob(x - r * 0.4, -r, r * 0.6, r * 0.35, R, 0.2, 7)[0] for x, r in ((-6, 3.6), (10, 3))))])
    R = random.Random(638)
    add("rock/snowy-a", "rock.snowy", 2, "Boulder with a snow cap (glacier and polar views)",
        [("rock base", J([(-13, 1.5), (-12, -7), (-6, -12), (3, -13), (10, -9), (14, 1.5)], 0.3)),
         ("rock shade", J([(3, -13), (10, -9), (15, 2), (4, 2), (5, -6)], 0.1)),
         ("snow base", smooth_closed([(-12.4, -6.6), (-6, -12.4), (3, -13.4), (10.4, -9.2), (8, -7.6), (4, -8.6), (0, -7.4), (-5, -8.6), (-9, -5.6)])),
         ("snow shade", poly([(3, -15), (12, -15), (12, -6), (4, -7)]))])
    # cairns: stacked stones, the summit markers at Kala Patthar and Concordia
    for k, (h, stones) in enumerate(((1.6, [(0, -2.6, 9, 3.4), (-0.6, -8.4, 7.4, 3), (0.8, -13.4, 6, 2.6), (0, -17.8, 4.6, 2.2), (0.6, -21.4, 3, 1.8)]),
                                     (2.4, [(0, -3, 11, 4), (1, -9.6, 9, 3.4), (-0.8, -15.6, 8, 3.2), (0.4, -21.2, 6.4, 2.8), (-0.4, -26, 5, 2.4), (0.6, -30, 3.4, 2), (0, -33.2, 2.2, 1.4)]),
                                     (0.9, [(0, -2.2, 7, 2.8), (0.8, -6.6, 5.4, 2.2), (-0.2, -10.2, 3.8, 1.8), (0.4, -13, 2.2, 1.2)]))):
        R = random.Random(641 + k)
        base, lit, shade = [], [], []
        for cx, cy, rx, ry in stones:
            pts = []
            for i in range(7):
                a = 2 * math.pi * i / 7 + R.uniform(-0.2, 0.2)
                kk = R.uniform(0.85, 1.1)
                pts.append((cx + math.cos(a) * rx * kk, cy + math.sin(a) * ry * kk))
            base.append(poly(pts))
            lit.append(poly([(cx - rx, cy - ry * 0.2), (cx - rx * 0.5, cy - ry), (cx + rx * 0.2, cy - ry * 1.05), (cx - rx * 0.3, cy - ry * 0.3)]))
            shade.append(poly([(cx + rx * 0.3, cy + ry * 1.2), (cx + rx * 1.2, cy + ry * 1.2), (cx + rx * 1.2, cy - ry * 0.4), (cx + rx * 0.5, cy)]))
        top = stones[-1]
        add(f"rock/cairn-{'abc'[k]}", "rock.cairn", h, "Stone cairn (summit and route markers: Kala Patthar, Concordia, Kosciuszko)",
            [("rock base", " ".join(base)), ("rock lit", " ".join(lit)), ("rock shade", " ".join(shade))],
            tip=f"{f1(top[0])},{f1(top[1] - top[3])}")


def kites():
    global R
    R = random.Random(651)
    add("cloth/kite-a", "cloth.kite", 4.5, "Kitesurf kite (leading-edge inflatable) over Bloubergstrand; lines run from data-tip to the rider",
        [("cloth base", smooth_closed([(-22, 4), (-18, -6), (-8, -12), (0, -13.4), (8, -12), (18, -6), (22, 4), (17, -1), (8, -5.6), (0, -6.6), (-8, -5.6), (-17, -1)])),
         ("cloth shade", poly([(4, -16), (26, -16), (26, 6), (4, 6)])),
         ("cloth line", "M -18,-5 L -15,-1.6 M -8,-11 L -7,-6 M 0,-12.6 L 0,-7 M 8,-11 L 7,-6 M 18,-5 L 15,-1.6", 0.4)],
        anchor="free", extra={"tint": "cloth", "lines-from": "-20.5 3.2, 20.5 3.2"})


def build():
    boats()
    vehicles()
    tents()
    rocks()
    kites()
