"""Buildings by regional style (third batch). Imported by _exemplars_v3.py.

Units: about 4 drawing units per metre. Every outline is a hand-placed
polygon nudged by a seeded jitter, so walls lean a fraction and roofs sag;
the front wall takes the base tone, the side wall (right, away from the light)
the shade tone, and the sun-facing roof plane the lit tone. Windows are
openings with a matching glow path for night."""
import random

from _v3_lib import add, blob, f1, limb, poly, smooth_closed

R = random.Random(0)


def J(pts, a=0.22):
    return poly([(x + R.uniform(-a, a), y + R.uniform(-a, a)) for x, y in pts])


def win(x, y, w, h, skew=0.15):
    """A window with its top-left corner at (x, y) (y up is negative)."""
    return J([(x, y), (x + w, y + R.uniform(-skew, skew)), (x + w + R.uniform(-skew, skew), y + h), (x, y + h)], 0.08)


def windows(spec):
    d = " ".join(win(*s) for s in spec)
    return [("opening base", d), ("opening glow", d)]


def row(x0, x1, y, w, h, n, skip=()):
    if n == 1:
        return [(x0, y, w, h)]
    step = (x1 - x0 - w) / (n - 1)
    return [(x0 + k * step + R.uniform(-0.3, 0.3), y + R.uniform(-0.15, 0.15), w, h) for k in range(n) if k not in skip]


def lines(*segs):
    return " ".join(f"M {f1(a)},{f1(b)} L {f1(c)},{f1(d)}" for a, b, c, d in segs)


def solid(paths):
    """Side walls and roof planes drawn as shade must also be part of their material's
    silhouette (shade is clipped to the base), so add every shade shape to the base."""
    out = list(paths)
    for p in paths:
        mat, tone = p[0].split()
        if tone == "shade":
            out.insert(0, (f"{mat} base", p[1]))
    # keep each material's base before its tones: move the inserted bases next to the first use
    return out


def house(name, kind, h, ref, paths, tint=False, **kw):
    extra = {"tint": "roof"} if tint else {}
    extra.update(kw.pop("extra", {}))
    add(name, kind, h, ref, solid(paths), extra=extra, **kw)


# ============================================================ Japan (Fujikawaguchiko)
def japan():
    REF = "Fujikawaguchiko: two-storey houses with plaster and timber walls under grey kawara-tiled hip and gable roofs"
    global R
    R = random.Random(401)
    house("house/japan-a", "house.japan", 7.5, REF, [
        ("wood base", J([(-17, 1.5), (-17, -11), (10, -11.4), (10, 1.5)])),
        ("wall base", J([(-15.6, -11), (-15.6, -22.5), (8.6, -22.8), (8.6, -11.2)])),
        ("wall shade", J([(10, 1.5), (10, -11.4), (16, -10.6), (16, 1)])),
        ("wall shade", J([(8.6, -11.2), (8.6, -22.8), (13.6, -22), (13.6, -11)])),
        ("wood shade", J([(10, 1.5), (10, -11.4), (16, -10.6), (16, 1)])),
        ("slate base", J([(-19.5, -10), (-16.4, -13.6), (10.4, -14), (17.6, -10.2), (17, -9.4), (10.6, -11), (-19, -9.3)])),
        ("slate base", J([(-18.6, -21.6), (-10.5, -29.6), (5.6, -30), (15.6, -21.4), (15, -20.8), (-18, -20.8)])),
        ("slate lit", J([(-18.6, -21.6), (-10.5, -29.6), (-7, -29.7), (-14, -21.4)])),
        ("slate shade", J([(5.6, -30), (15.6, -21.4), (6.4, -21.2)])),
        ("slate line", lines((-17, -21.2, -9.8, -29.2), (-13.4, -21.2, -7, -29.4)), 0.4),
        ("wood line", lines((-15.6, -6, 10, -6.2)), 0.4),
    ] + windows([(-13, -19.8, 5.2, 4.4), (-5, -19.9, 5.2, 4.4), (2.8, -20, 3.6, 4.2), (-12.6, -8.4, 6.6, 4.6), (2.6, -8.2, 4.2, 3.8)])
      + [("opening base", J([(-4, 1.5), (-4, -8), (0, -8.1), (0, 1.5)]))])
    R = random.Random(402)
    house("house/japan-b", "house.japan", 5.0, REF + " (a single-storey house with an irimoya gable roof)", [
        ("wall base", J([(-14, 1.5), (-14, -9.8), (7, -10.2), (7.2, 1.5)])),
        ("wall shade", J([(7.2, 1.5), (7, -10.2), (13, -9.6), (13, 1)])),
        ("wood base", J([(-14, 1.5), (-14, -2.4), (7.2, -2.6), (7.2, 1.5)])),
        ("slate base", J([(-17.6, -9), (-12.6, -15.2), (-6, -15.6), (-3.6, -19.6), (1.6, -19.8), (4.6, -15.6), (9, -15.4), (15.4, -9.2), (14.8, -8.4), (-17, -8.4)])),
        ("slate lit", J([(-17.6, -9), (-12.6, -15.2), (-9, -15.4), (-13.6, -8.8)])),
        ("slate shade", J([(4.6, -15.6), (9, -15.4), (15.4, -9.2), (8, -9)])),
        ("wall base", J([(-3, -15.6), (-0.9, -18.6), (1.1, -15.6)])),
    ] + windows([(-11.6, -8, 5.6, 4.6), (-2.6, -8.2, 5.6, 4.6)]) + [("opening base", J([(8.6, 1.5), (8.6, -6.6), (11, -6.4), (11, 1.2)]))])
    R = random.Random(403)
    house("house/japan-c", "house.japan", 7.0, REF + " (a gable end to the street, with a balcony)", [
        ("wall base", J([(-11, 1.5), (-11, -21), (-1, -27), (9, -21.2), (9, 1.5)])),
        ("wall shade", J([(9, 1.5), (9, -21.2), (17, -20.4), (17, 1)])),
        ("slate base", J([(-13, -20), (-1, -28.6), (11, -20.4), (10.6, -19.4), (-1, -27), (-12.6, -19.2)])),
        ("slate base", J([(-1, -28.6), (11, -20.4), (18.6, -19.6), (6.4, -28)])),
        ("slate shade", J([(-1, -28.6), (11, -20.4), (18.6, -19.6), (6.4, -28)])),
        ("wood base", J([(-12, -10.4), (10, -10.6), (10, -9.2), (-12, -9)])),
        ("wood line", lines((-12, -13.6, 10, -13.8), (-10, -13.6, -10, -10), (-4, -13.6, -4, -10), (2, -13.6, 2, -10), (8, -13.8, 8, -10.2)), 0.5),
    ] + windows([(-8, -19.6, 4.4, 4.6), (1.6, -19.8, 4.4, 4.6), (-8.6, -7.2, 8, 5), (11.6, -16.6, 3.2, 3.6), (11.6, -7, 3.4, 3.8)])
      + [("opening base", J([(2.6, 1.5), (2.6, -7), (6.4, -7.1), (6.4, 1.5)]))])
    R = random.Random(404)
    add("structure/torii-a", "structure.torii", 6, "Torii (shrine gate) of a small local Shinto shrine, Kawaguchiko",
        [("paint base", " ".join([J([(-11, 1.5), (-10, -21), (-8.2, -21), (-8.8, 1.5)]), J([(8.8, 1.5), (8.2, -21), (10, -21), (11, 1.5)]),
                                  J([(-15, -16.8), (15, -16.8), (14.6, -15), (-14.6, -15)]),
                                  J([(-17.6, -23.6), (-12, -21.6), (0, -21), (12, -21.6), (17.6, -23.6), (17, -21.2), (12, -19.6), (0, -19), (-12, -19.6), (-17, -21.2)]),
                                  J([(-1, -21), (1, -21), (1, -16.8), (-1, -16.8)])])),
         ("paint shade", " ".join([J([(-9.2, 1.5), (-8.6, -21), (-7, -21), (-7.6, 1.5)]), J([(10, 1.5), (9.5, -21), (12, -21), (12, 1.5)])])),
         ("slate base", J([(-18.6, -24.6), (-12, -22.6), (0, -22), (12, -22.6), (18.6, -24.6), (18, -23.2), (12, -21.4), (0, -20.9), (-12, -21.4), (-18, -23.2)])),
         ("opening base", J([(-11.2, 1.5), (-11.2, -1.8), (-8.4, -1.8), (-8.4, 1.5)]) + " " + J([(8.4, 1.5), (8.4, -1.8), (11.2, -1.8), (11.2, 1.5)]))],
        extra={"tint": "paint"})


# ============================================================ Cape Town and the Cape
def cape():
    global R
    R = random.Random(411)
    gable = smooth_closed([(-5.6, -13), (-5.2, -16.2), (-3.4, -16.6), (-3.8, -19.4), (-1.6, -20.2), (0, -23.4), (1.6, -20.2), (3.8, -19.4),
                           (3.4, -16.6), (5.2, -16.2), (5.6, -13), (0, -12.6)])
    house("house/cape-dutch-a", "house.cape", 7, "Cape Dutch homestead: whitewashed walls, thatched roof, a curvilinear holbol gable, green shutters", [
        ("wall base", J([(-20, 1.5), (-20, -10.8), (20, -11.2), (20, 1.5)])),
        ("thatch base", J([(-22, -10), (-16.6, -19), (16.8, -19.4), (22.4, -10.4), (21.6, -9.4), (-21.4, -9.2)])),
        ("thatch lit", J([(-22, -10), (-16.6, -19), (-12, -19.1), (-17, -9.8)])),
        ("thatch shade", J([(12, -19.3), (16.8, -19.4), (22.4, -10.4), (17, -10)])),
        ("wall base", gable + " " + J([(-5.6, -13), (5.6, -13), (5.6, -10), (-5.6, -10)])),
        ("wall shade", J([(1.6, -20.2), (3.8, -19.4), (3.4, -16.6), (5.2, -16.2), (5.6, -12.6), (2, -12.6)])),
        ("paint base", " ".join([J([(-15.8, -3.4), (-15.8, -8.2), (-14.4, -8.2), (-14.4, -3.4)]), J([(-9.6, -3.4), (-9.6, -8.2), (-8.2, -8.2), (-8.2, -3.4)]),
                                 J([(8.2, -3.4), (8.2, -8.2), (9.6, -8.2), (9.6, -3.4)]), J([(14.4, -3.4), (14.4, -8.2), (15.8, -8.2), (15.8, -3.4)])])),
    ] + windows([(-14.2, -8.2, 4.4, 4.8), (9.8, -8.2, 4.4, 4.8), (-1.2, -17.6, 2.4, 2.8)])
      + [("opening base", J([(-2, 1.5), (-2, -7.8), (2, -7.9), (2, 1.5)]))],
        extra={"tint": "paint"})
    R = random.Random(412)
    house("house/cape-a", "house.cape", 5, "Cape Town suburb: a plastered bungalow under a corrugated roof, with a stoep", [
        ("wall base", J([(-13, 1.5), (-13, -9.6), (6, -9.8), (6, 1.5)])),
        ("wall shade", J([(6, 1.5), (6, -9.8), (12.6, -9.2), (12.6, 1)])),
        ("roof base", J([(-15, -9), (-8.6, -15.6), (7.4, -15.8), (14.4, -9), (13.8, -8.4), (-14.4, -8.4)])),
        ("roof lit", J([(-15, -9), (-8.6, -15.6), (-5.4, -15.6), (-11.2, -8.8)])),
        ("roof shade", J([(7.4, -15.8), (14.4, -9), (7.6, -8.8)])),
        ("roof line", lines((-11, -9, -6, -15.4), (-6, -9, -1.6, -15.5), (-1, -9, 2.8, -15.6), (4, -9, 6.6, -15.6)), 0.4),
        ("pole base", " ".join([J([(-12.4, 1.5), (-12.4, -5.6), (-11.8, -5.6), (-11.8, 1.5)]), J([(-4, 1.5), (-4, -5.6), (-3.4, -5.6), (-3.4, 1.5)])])),
        ("roof base", J([(-14, -5.4), (-2, -5.6), (-2, -4.6), (-14, -4.4)])),
    ] + windows([(-10.8, -8.2, 4, 3.4), (0.6, -7.8, 3.8, 4.2), (8, -7.4, 3, 3.6)]) + [("opening base", J([(-1.6, 1.5), (-1.6, -6.8), (0.4, -6.8), (0.4, 1.5)]))],
        tint=True)
    R = random.Random(413)
    house("house/cape-b", "house.cape", 8, "Cape Town: a two-storey Victorian terrace with a cast-iron veranda (Bo-Kaap and Woodstock)", [
        ("wall base", J([(-10, 1.5), (-10, -26), (8, -26.4), (8, 1.5)])),
        ("wall shade", J([(8, 1.5), (8, -26.4), (12, -25.6), (12, 1)])),
        ("paint base", J([(-10.6, -26), (8.6, -26.4), (8.6, -28.2), (-10.6, -28)])),
        ("roof base", J([(-9, -28), (-4, -31.4), (5, -31.6), (8.4, -28.2)])),
        ("roof base", J([(-11.4, -13.2), (9.2, -13.6), (8.4, -15.6), (-10.6, -15.2)])),
        ("roof lit", J([(-11.4, -13.2), (9.2, -13.6), (8.4, -15.6), (-10.6, -15.2)])),
        ("pole base", " ".join([J([(-10, 1.5), (-10, -13), (-9.4, -13), (-9.4, 1.5)]), J([(7.4, 1.5), (7.4, -13.2), (8, -13.2), (8, 1.5)])])),
        ("pole line", lines((-9.6, -16.4, 7.8, -16.8), (-9.6, -17.8, 7.8, -18.2)), 0.4),
    ] + windows([(-7.4, -24, 3.6, 5.8), (-1.6, -24.1, 3.6, 5.8), (4, -24.2, 2.8, 5.8), (-7, -10.6, 4, 6.4), (2.2, -10.6, 4, 6.4)])
      + [("opening base", J([(-2.2, 1.5), (-2.2, -8.4), (1, -8.4), (1, 1.5)]))], tint=True, extra={"tint": "paint"})
    R = random.Random(414)
    house("house/westcoast-a", "house.westcoast", 8, "North Vancouver: a timber-sided West Coast house with a low gable and deep eaves", [
        ("wood base", J([(-14, 1.5), (-14, -16), (-3, -23.6), (8, -16.2), (8, 1.5)])),
        ("wood shade", J([(8, 1.5), (8, -16.2), (15, -15.4), (15, 1)])),
        ("slate base", J([(-16.6, -15), (-3, -25), (10.6, -15.4), (10, -14.6), (-3, -23.6), (-16, -14.4)])),
        ("slate base", J([(-3, -25), (10.6, -15.4), (17, -14.6), (3.6, -24.4)])),
        ("slate shade", J([(-3, -25), (10.6, -15.4), (17, -14.6), (3.6, -24.4)])),
        ("wood line", lines((-14, -4, 8, -4.2), (-14, -8, 8, -8.2), (-14, -12, 8, -12.2)), 0.35),
    ] + windows([(-11, -14, 7, 6), (-1.6, -14.2, 6, 6), (-6, -21, 6, 4), (10, -10, 3.4, 4.4)]) + [("opening base", J([(-10, 1.5), (-10, -6.6), (-6.6, -6.6), (-6.6, 1.5)]))])
    R = random.Random(415)
    house("house/westcoast-b", "house.westcoast", 12, "North Vancouver waterfront: a low mid-rise with stepped flat roofs", [
        ("wall base", J([(-22, 1.5), (-22, -34), (-4, -34.4), (-4, -44), (12, -44.4), (12, -26), (20, -26.2), (20, 1.5)])),
        ("wall shade", J([(20, 1.5), (20, -26.2), (24, -25.6), (24, 1)])),
        ("wall shade", J([(12, -26), (12, -44.4), (15, -43.6), (15, -26)])),
        ("roof base", J([(-22.6, -34), (-3.4, -34.6), (-3.4, -36), (-22.6, -35.6)]) + " " + J([(-4.6, -44), (12.6, -44.6), (12.6, -46), (-4.6, -45.6)])),
    ] + windows(row(-20, -6, -31, 3.2, 3, 4) + row(-20, -6, -23, 3.2, 3, 4) + row(-20, -6, -15, 3.2, 3, 4) + row(-1.6, 10, -41, 3, 3, 3)
                + row(-1.6, 10, -33, 3, 3, 3) + row(-1.6, 10, -25, 3, 3, 3) + row(-1.6, 18, -15, 3, 3, 5) + row(-20, 18, -6.6, 4, 4, 6, skip=(2,))))


# ============================================================ highland Scotland
def highland():
    global R
    R = random.Random(421)
    house("house/highland-a", "house.highland", 6, "West Highland cottage: white harled walls, slate roof, chimneys on both gables (Caol, Corpach)", [
        ("wall base", J([(-15, 1.5), (-15, -10), (9, -10.4), (9, 1.5)])),
        ("wall shade", J([(9, 1.5), (9, -10.4), (16, -16.6), (16.4, 1)])),
        ("slate base", J([(-16, -9.6), (-9.6, -17.6), (13, -17.8), (16.4, -16.6), (9.6, -9.6)])),
        ("slate lit", J([(-16, -9.6), (-9.6, -17.6), (-6, -17.6), (-12, -9.6)])),
        ("wall base", J([(-11.6, -15), (-11.6, -21.6), (-8.4, -21.6), (-8.4, -17)]) + " " + J([(11, -17.4), (11, -22), (14.2, -22), (14.2, -17.4)])),
        ("wall shade", J([(-9.8, -16), (-9.8, -21.6), (-8.4, -21.6), (-8.4, -17)]) + " " + J([(12.8, -17.4), (12.8, -22), (14.2, -22), (14.2, -17.4)])),
        ("slate base", J([(-12, -21.2), (-8, -21.2), (-8, -22.4), (-12, -22.4)]) + " " + J([(10.6, -21.6), (14.6, -21.6), (14.6, -22.8), (10.6, -22.8)])),
    ] + windows([(-12.4, -7.6, 3.6, 4.4), (4, -7.8, 3.6, 4.4), (-3.4, -14.6, 3, 3)]) + [("opening base", J([(-5, 1.5), (-5, -7.4), (-2, -7.4), (-2, 1.5)]))])
    R = random.Random(422)
    house("house/highland-b", "house.highland", 8, "Fort William and Inverlochy: a two-storey harled house with dormers", [
        ("wall base", J([(-14, 1.5), (-14, -16), (10, -16.4), (10, 1.5)])),
        ("wall shade", J([(10, 1.5), (10, -16.4), (15, -22), (15.4, 1)])),
        ("slate base", J([(-15, -15.4), (-8, -25), (11, -25.2), (15.4, -22), (10.6, -15.4)])),
        ("slate lit", J([(-15, -15.4), (-8, -25), (-4.6, -25), (-11, -15.4)])),
        ("wall base", J([(-9, -17), (-9, -21), (-6.6, -23.2), (-4.2, -21), (-4.2, -17)]) + " " + J([(2, -17), (2, -21), (4.4, -23.2), (6.8, -21), (6.8, -17)])),
        ("slate base", J([(-9.6, -20.8), (-6.6, -23.8), (-3.6, -20.8), (-4.2, -20.6), (-6.6, -23), (-9, -20.6)]) + " " + J([(1.4, -20.8), (4.4, -23.8), (7.4, -20.8), (6.8, -20.6), (4.4, -23), (2, -20.6)])),
        ("wall base", J([(-11.6, -23), (-11.6, -28.8), (-8.6, -28.8), (-8.6, -25)])),
        ("slate base", J([(-12, -28.4), (-8.2, -28.4), (-8.2, -29.6), (-12, -29.6)])),
    ] + windows([(-7.8, -20.4, 2.4, 2.8), (3.2, -20.4, 2.4, 2.8), (-11.4, -13.6, 3.4, 4.4), (5, -13.8, 3.4, 4.4), (-11.4, -7.4, 3.4, 4.4), (5, -7.4, 3.4, 4.4)])
      + [("opening base", J([(-2.2, 1.5), (-2.2, -7.4), (1, -7.4), (1, 1.5)]))])


# ============================================================ flat roofs: Mexico, Andes, Atlas, Tibet
def flatroof():
    global R
    R = random.Random(431)
    house("house/mexico-a", "house.flatroof", 6, "Toluca valley and Tlachichuca: a two-storey flat-roofed block house, painted, with a black water tank (tinaco) and rebar stubs", [
        ("wall base", J([(-12, 1.5), (-12, -21), (8, -21.4), (8, 1.5)])),
        ("wall shade", J([(8, 1.5), (8, -21.4), (12, -20.8), (12, 1)])),
        ("paint base", J([(-12, 1.5), (-12, -9.6), (8, -9.8), (8, 1.5)])),
        ("paint shade", J([(8, 1.5), (8, -9.8), (12, -9.4), (12, 1)])),
        ("wall base", J([(-12.6, -21), (8.6, -21.4), (8.6, -22.6), (-12.6, -22.2)])),
        ("opening base", smooth_closed([(2, -22.4), (2.2, -26.2), (4.4, -26.8), (6.6, -26.2), (6.8, -22.4)])),
        ("metal line", lines((-11, -22.2, -11, -25), (-6, -22.2, -6, -24.4), (7.4, -22.4, 7.4, -25.2)), 0.5),
    ] + windows([(-9.6, -18, 4.4, 4.6), (-1.4, -18.2, 4.4, 4.6), (-9.6, -7.4, 4.4, 4)]) + [("opening base", J([(0, 1.5), (0, -7.4), (3.8, -7.5), (3.8, 1.5)]))],
        extra={"tint": "paint"})
    R = random.Random(432)
    house("house/mexico-b", "house.flatroof", 4, "Metepec and Tlachichuca: a single-storey house with a parapet and a walled yard", [
        ("wall base", J([(-14, 1.5), (-14, -13), (4, -13.4), (4, 1.5)])),
        ("wall shade", J([(4, 1.5), (4, -13.4), (9, -12.8), (9, 1)])),
        ("wall base", J([(9, 1.5), (9, -5.6), (20, -5.8), (20, 1.5)])),
        ("paint base", J([(-14.6, -13), (4.4, -13.4), (4.4, -14.8), (-14.6, -14.4)])),
        ("metal line", lines((-12, -14.4, -12, -17), (2.8, -14.8, 2.8, -17.2)), 0.5),
    ] + windows([(-11, -10, 4.4, 4.4), (-3, -10.2, 4.4, 4.4)]) + [("opening base", J([(12, 1.5), (12, -4.4), (16, -4.4), (16, 1.5)]))],
        extra={"tint": "paint"})
    R = random.Random(433)
    house("house/andean-a", "house.andean", 7, "Quito: a colonial-style house, whitewashed, with a terracotta roof and a painted wooden balcony", [
        ("wall base", J([(-14, 1.5), (-14, -18), (10, -18.4), (10, 1.5)])),
        ("wall shade", J([(10, 1.5), (10, -18.4), (15, -17.6), (15, 1)])),
        ("tile base", J([(-16, -17.4), (-10, -24), (12, -24.4), (16.6, -17.6), (16, -16.8), (-15.4, -16.6)])),
        ("tile lit", J([(-16, -17.4), (-10, -24), (-6.4, -24), (-12, -17.2)])),
        ("tile shade", J([(12, -24.4), (16.6, -17.6), (11, -17.4)])),
        ("paint base", J([(-10, -9.6), (6, -9.8), (6, -8.4), (-10, -8.2)]) + " " + J([(-10.4, -15.6), (6.4, -15.8), (6.4, -14.8), (-10.4, -14.6)])),
        ("paint line", lines((-9.6, -9.6, -9.6, -14.8), (-5, -9.6, -5, -14.8), (0, -9.7, 0, -14.9), (5.6, -9.8, 5.6, -15)), 0.5),
    ] + windows([(-8, -15, 3.2, 4.6), (-1.6, -15.1, 3.2, 4.6), (-11.6, -6.6, 3.4, 4), (1.6, -6.6, 3.4, 4)]) + [("opening base", J([(-5.6, 1.5), (-5.6, -7), (-2, -7.1), (-2, 1.5)]))],
        extra={"tint": "paint"})
    R = random.Random(434)
    house("house/andean-b", "house.andean", 9, "Quito: a three-storey block with a flat roof and a roof terrace (the hillside barrios)", [
        ("wall base", J([(-11, 1.5), (-11, -30), (9, -30.4), (9, 1.5)])),
        ("wall shade", J([(9, 1.5), (9, -30.4), (13, -29.6), (13, 1)])),
        ("paint base", J([(-11, 1.5), (-11, -10.4), (9, -10.6), (9, 1.5)])),
        ("wall base", J([(-11.6, -30), (9.6, -30.4), (9.6, -31.6), (-11.6, -31.2)])),
        ("metal line", lines((-9, -31.2, -9, -34), (8, -31.6, 8, -34.2)), 0.5),
    ] + windows(row(-8.6, 6.6, -27, 3.6, 4, 3) + row(-8.6, 6.6, -18, 3.6, 4, 3) + [(-8.4, -7.6, 4, 4)]) + [("opening base", J([(1, 1.5), (1, -7.6), (5, -7.6), (5, 1.5)]))],
        extra={"tint": "paint"})
    R = random.Random(435)
    house("house/berber-a", "house.berber", 8, "High Atlas village (Aroumd, Imlil): rammed-earth houses with flat roofs, stepped up the slope", [
        ("earth base", J([(-18, 1.5), (-18, -16), (-6, -16.4), (-6, -26), (8, -26.4), (8, -20), (16, -20.2), (16, 1.5)])),
        ("earth shade", J([(16, 1.5), (16, -20.2), (20, -19.4), (20, 1)])),
        ("earth shade", J([(8, -20), (8, -26.4), (11, -25.8), (11, -20)])),
        ("earth lit", J([(-18.6, -16), (-5.4, -16.4), (-5.4, -17.4), (-18.6, -17)]) + " " + J([(-6.6, -26), (8.6, -26.4), (8.6, -27.4), (-6.6, -27)])),
        ("wood line", lines((-17, -17.2, -15, -17.4), (-4, -27, -2, -27.2)), 0.6),
    ] + windows([(-14, -12, 2, 2.6), (-9, -12, 2, 2.6), (-2, -22, 2, 2.6), (3, -22, 2, 2.6), (10, -15, 2, 2.6), (2, -9, 2.2, 2.8)])
      + [("opening base", J([(-12, 1.5), (-12, -5.6), (-9.2, -5.6), (-9.2, 1.5)]))])
    R = random.Random(436)
    house("house/berber-b", "house.berber", 6, "High Atlas: a smaller earth house with a roof terrace and a parapet", [
        ("earth base", J([(-12, 1.5), (-12, -19), (-8, -19.2), (-8, -18), (6, -18.2), (6, 1.5)])),
        ("earth shade", J([(6, 1.5), (6, -18.2), (10, -17.6), (10, 1)])),
        ("earth lit", J([(-12.6, -19), (-7.4, -19.2), (-7.4, -20), (-12.6, -19.8)])),
    ] + windows([(-9, -14, 2, 2.6), (-3, -14, 2, 2.6), (2, -14, 2, 2.4), (-6, -6, 2.2, 2.8)]) + [("opening base", J([(1, 1.5), (1, -6), (3.6, -6), (3.6, 1.5)]))])
    R = random.Random(437)
    house("house/tibetan-a", "house.tibetan", 6, "Tingri, Tibet: a whitewashed flat-roofed house with tapering walls, black window surrounds and a dark parapet", [
        ("wall base", J([(-16, 1.5), (-15, -17), (8, -17.4), (9, 1.5)])),
        ("wall shade", J([(9, 1.5), (8, -17.4), (13, -16.8), (14, 1)])),
        ("paint base", J([(-15.4, -17), (8.4, -17.4), (8.4, -19.6), (-15.4, -19.2)]) + " " + J([(8.4, -17.4), (13.4, -16.8), (13.4, -19), (8.4, -19.6)])),
        ("wood base", J([(-13, -19.4), (-6, -19.6), (-6.4, -21.6), (-12.6, -21.4)])),
        ("opening base", " ".join([J([(-13, -9.6), (-12.4, -14.8), (-8.4, -14.8), (-7.8, -9.6)]), J([(-4.6, -11.6), (-4.2, -14.8), (-1.6, -14.8), (-1.2, -11.6)]),
                                   J([(-12.6, -1.6), (-12.2, -5.6), (-9.2, -5.6), (-8.8, -1.6)])])),
        ("opening glow", " ".join([J([(-12, -10.6), (-11.6, -13.8), (-9.2, -13.8), (-8.8, -10.6)])])),
        ("opening base", J([(1.6, 1.5), (2, -7), (5.4, -7), (5.8, 1.5)])),
        ("pole base", J([(6.6, -19.4), (7, -30), (7.6, -30), (7.6, -19.4)])),
    ], tip="7.3,-30")
    R = random.Random(438)
    house("house/tibetan-b", "house.tibetan", 5, "Tingri: a long single-storey farmhouse with a walled yard", [
        ("wall base", J([(-20, 1.5), (-19.4, -12.6), (4, -12.8), (4.6, 1.5)])),
        ("wall shade", J([(4.6, 1.5), (4, -12.8), (9, -12.2), (9.4, 1)])),
        ("wall base", J([(9.4, 1.5), (9.4, -5.4), (24, -5.6), (24.4, 1.5)])),
        ("paint base", J([(-19.6, -12.6), (4.2, -12.8), (4.2, -14.6), (-19.6, -14.4)]) + " " + J([(9.2, -5.4), (24.2, -5.6), (24.2, -6.8), (9.2, -6.6)])),
        ("opening base", " ".join([J([(-17, -5.4), (-16.6, -10), (-13.4, -10), (-13, -5.4)]), J([(-4.4, -6.4), (-4, -10), (-1.4, -10), (-1, -6.4)])])),
        ("opening glow", " ".join([J([(-16.2, -6.2), (-15.9, -9.2), (-14, -9.2), (-13.7, -6.2)])])),
        ("opening base", J([(-10.6, 1.5), (-10.2, -6.6), (-7.4, -6.6), (-7, 1.5)])),
    ])


# ============================================================ tin roofs: Kundasang, Toya Bungkah, Doğubayazıt
def tin():
    global R
    R = random.Random(441)
    house("house/tin-a", "house.tin", 5.5, "Kundasang, Sabah: a timber house on short stilts under a coloured corrugated roof", [
        ("wood base", J([(-12, -2), (-12, -12), (8, -12.4), (8, -2)])),
        ("wood shade", J([(8, -2), (8, -12.4), (13, -11.8), (13, -2.2)])),
        ("pole base", " ".join(J([(x, 1.5), (x, -2.2), (x + 1, -2.2), (x + 1, 1.5)]) for x in (-11.4, -4, 3, 11.6))),
        ("roof base", J([(-14, -11.4), (-7, -18.6), (9.6, -19), (15, -11.6), (14.4, -10.8), (-13.4, -10.8)])),
        ("roof lit", J([(-14, -11.4), (-7, -18.6), (-3.6, -18.6), (-10, -11.2)])),
        ("roof shade", J([(9.6, -19), (15, -11.6), (9.2, -11.4)])),
        ("roof line", lines((-10, -11.4, -4.6, -18.4), (-4, -11.4, 0.6, -18.6), (2, -11.4, 5.6, -18.8)), 0.4),
    ] + windows([(-9.6, -10, 4, 3.6), (1.6, -10.2, 4, 3.6)]) + [("opening base", J([(-3.6, -2), (-3.6, -9), (-0.8, -9), (-0.8, -2)]))], tint=True)
    R = random.Random(442)
    house("house/tin-b", "house.tin", 5, "Toya Bungkah, Lake Batur: a rendered house with a hipped tin roof and red-brick corners (Bali highlands)", [
        ("wall base", J([(-12, 1.5), (-12, -10), (7, -10.4), (7, 1.5)])),
        ("wall shade", J([(7, 1.5), (7, -10.4), (12, -9.8), (12, 1)])),
        ("tile base", J([(-12, 1.5), (-12, -10), (-9.6, -10), (-9.6, 1.5)]) + " " + J([(4.6, 1.5), (4.6, -10.4), (7, -10.4), (7, 1.5)])),
        ("roof base", J([(-14.4, -9.4), (-5, -16), (5, -16.2), (13.6, -9.6), (13, -9), (-13.8, -8.8)])),
        ("roof lit", J([(-14.4, -9.4), (-5, -16), (-2, -16), (-10, -9.2)])),
        ("roof shade", J([(5, -16.2), (13.6, -9.6), (7, -9.4)])),
    ] + windows([(-7.4, -7.8, 5.6, 3.6), (8.4, -7, 2.6, 3.4)]) + [("opening base", J([(1, 1.5), (1, -6.8), (3.6, -6.8), (3.6, 1.5)]))], tint=True)
    R = random.Random(443)
    house("house/tin-c", "house.tin", 7, "Doğubayazıt and Gergeti: a two-storey block house under a low metal hip roof", [
        ("wall base", J([(-12, 1.5), (-12, -20), (8, -20.4), (8, 1.5)])),
        ("wall shade", J([(8, 1.5), (8, -20.4), (13, -19.6), (13, 1)])),
        ("roof base", J([(-14, -19.4), (-6, -24.6), (7, -24.8), (14.6, -19.6), (14, -19), (-13.4, -18.8)])),
        ("roof lit", J([(-14, -19.4), (-6, -24.6), (-3, -24.6), (-10, -19.2)])),
        ("roof shade", J([(7, -24.8), (14.6, -19.6), (8.6, -19.4)])),
        ("wall line", lines((-12, -10, 8, -10.2)), 0.4),
    ] + windows(row(-10, 4, -17.6, 3.4, 4, 3) + row(-10, 4, -7.6, 3.4, 4, 3, skip=(1,))) + [("opening base", J([(-4.2, 1.5), (-4.2, -6.8), (-1.4, -6.8), (-1.4, 1.5)]))], tint=True)
    R = random.Random(444)
    house("house/apartment-a", "house.apartment", 16, "Doğubayazıt: a five-storey apartment block with balconies and a metal hip roof", [
        ("wall base", J([(-14, 1.5), (-14, -56), (10, -56.4), (10, 1.5)])),
        ("wall shade", J([(10, 1.5), (10, -56.4), (16, -55.6), (16, 1)])),
        ("roof base", J([(-15.6, -55.6), (-6, -61.6), (10, -61.8), (17.6, -55.8), (17, -55), (-15, -55)])),
        ("roof shade", J([(10, -61.8), (17.6, -55.8), (11, -55.6)])),
        ("paint base", " ".join(J([(-12, y), (2, y - 0.1), (2, y + 1.6), (-12, y + 1.7)]) for y in (-45, -34, -23, -12))),
    ] + windows(row(-12, 7, -53, 3.2, 4, 4) + row(-12, 7, -42, 3.2, 4, 4) + row(-12, 7, -31, 3.2, 4, 4) + row(-12, 7, -20, 3.2, 4, 4) + row(-12, 7, -9, 3.2, 4, 4, skip=(2,)))
      + [("opening base", J([(1, 1.5), (1, -6.6), (4.4, -6.6), (4.4, 1.5)]))], tint=True, extra={"trim": "paint"})
    R = random.Random(445)
    house("house/apartment-b", "house.apartment", 12, "Doğubayazıt: a four-storey block, older, flat roof with tanks", [
        ("wall base", J([(-18, 1.5), (-18, -44), (8, -44.4), (8, 1.5)])),
        ("wall shade", J([(8, 1.5), (8, -44.4), (12, -43.8), (12, 1)])),
        ("wall base", J([(-18.6, -44), (8.6, -44.4), (8.6, -45.6), (-18.6, -45.2)])),
        ("metal base", J([(-14, -45.2), (-14, -48.6), (-9, -48.8), (-9, -45.2)]) + " " + J([(0, -45.4), (0, -48), (4, -48), (4, -45.4)])),
    ] + windows(row(-16, 5, -41, 3, 4, 5) + row(-16, 5, -30, 3, 4, 5) + row(-16, 5, -19, 3, 4, 5) + row(-16, 5, -8.4, 3, 4, 5, skip=(3,)))
      + [("opening base", J([(-4, 1.5), (-4, -6), (-1, -6), (-1, 1.5)]))])


# ============================================================ Himalayan lodges and Alpine buildings
def mountain():
    global R
    for k, (h, ref) in enumerate(((7.5, "Tengboche and Lho: a two-storey stone lodge (teahouse) with a coloured tin roof and painted window frames"),
                                  (6.5, "Khumbu teahouse: stone ground floor, a long dining room with big windows"),
                                  (5, "Manaslu circuit: a single-storey stone house, a stack of firewood under the eaves"))):
        R = random.Random(451 + k)
        if k == 0:
            paths = [
                ("stone base", J([(-15, 1.5), (-15, -21), (8, -21.4), (8, 1.5)])),
                ("stone shade", J([(8, 1.5), (8, -21.4), (14, -20.6), (14, 1)])),
                ("stone line", lines((-15, -7, 8, -7.2), (-15, -14, 8, -14.2), (-10, -7, -10, -14), (2, -7.1, 2, -14.1), (-4, 1.5, -4, -7)), 0.35),
                ("roof base", J([(-17, -20.4), (-10, -27), (10, -27.4), (16, -20.6), (15.4, -19.8), (-16.4, -19.8)])),
                ("roof lit", J([(-17, -20.4), (-10, -27), (-6.4, -27), (-12.6, -20.2)])),
                ("roof shade", J([(10, -27.4), (16, -20.6), (9, -20.4)])),
                ("paint base", " ".join(J([(x - 0.6, y - 0.6), (x + 4.6, y - 0.7), (x + 4.6, y + 4.6), (x - 0.6, y + 4.6)]) for x, y in ((-12, -18.4), (-4.6, -18.4), (2.4, -18.4), (-12, -11)))),
            ] + windows([(-12, -18.4, 4, 4), (-4.6, -18.4, 4, 4), (2.4, -18.4, 4, 4), (-12, -11, 4, 4)]) + [("opening base", J([(-2, 1.5), (-2, -7.6), (1.6, -7.6), (1.6, 1.5)]))]
        elif k == 1:
            paths = [
                ("stone base", J([(-20, 1.5), (-20, -14), (10, -14.4), (10, 1.5)])),
                ("stone shade", J([(10, 1.5), (10, -14.4), (15, -13.8), (15, 1)])),
                ("stone line", lines((-20, -6, 10, -6.2), (-12, 1.5, -12, -6), (0, 1.5, 0, -6.1)), 0.35),
                ("roof base", J([(-22, -13.4), (-14, -19.8), (12, -20.2), (17, -13.8), (16.4, -13), (-21.4, -12.8)])),
                ("roof lit", J([(-22, -13.4), (-14, -19.8), (-10.4, -19.8), (-18, -13.2)])),
                ("roof shade", J([(12, -20.2), (17, -13.8), (11, -13.6)])),
                ("paint base", J([(-18, -12.6), (6, -12.8), (6, -11.6), (-18, -11.4)])),
            ] + windows([(-17.6, -11, 7, 4), (-8.6, -11.1, 7, 4), (0.4, -11.2, 5, 4)]) + [("opening base", J([(3, 1.5), (3, -6.6), (6.2, -6.6), (6.2, 1.5)]))]
        else:
            paths = [
                ("stone base", J([(-12, 1.5), (-12, -10.6), (6, -11), (6, 1.5)])),
                ("stone shade", J([(6, 1.5), (6, -11), (11, -10.4), (11, 1)])),
                ("stone line", lines((-12, -5, 6, -5.2), (-6, 1.5, -6, -5)), 0.35),
                ("roof base", J([(-14, -10.2), (-8, -15.4), (8, -15.6), (12.6, -10.4), (12, -9.6), (-13.4, -9.6)])),
                ("roof lit", J([(-14, -10.2), (-8, -15.4), (-4.4, -15.4), (-10.6, -10)])),
                ("roof shade", J([(8, -15.6), (12.6, -10.4), (7, -10.2)])),
                ("wood base", J([(6.6, 1.5), (6.6, -5.6), (10.6, -5.2), (10.6, 1.5)])),
                ("wood line", lines((6.6, -1.6, 10.6, -1.4), (6.6, -3.6, 10.6, -3.4)), 0.4),
            ] + windows([(-9.6, -8.6, 3.4, 3.4)]) + [("opening base", J([(-1.6, 1.5), (-1.6, -6.6), (1.4, -6.6), (1.4, 1.5)]))]
        house(f"house/lodge-{'abc'[k]}", "house.lodge", h, ref, paths, tint=True, extra={"trim": "paint"})
    R = random.Random(461)
    house("house/chalet-a", "house.chalet", 9, "Valais chalet (Zermatt): a stone ground floor, dark larch timber above, a wide low gable with stone slabs", [
        ("stone base", J([(-12, 1.5), (-12, -10), (12, -10.2), (12, 1.5)])),
        ("wood base", J([(-12, -10), (-12, -24), (0, -31), (12, -24.2), (12, -10.2)])),
        ("wood shade", J([(12, 1.5), (12, -24.2), (16, -22.4), (16, 1)])),
        ("slate base", J([(-16, -22), (0, -33), (16, -22.2), (15.2, -21.2), (0, -31.4), (-15.2, -21)])),
        ("slate lit", J([(-16, -22), (0, -33), (-1, -31.4), (-15.2, -21)])),
        ("wood line", lines((-12, -15, 12, -15.2), (-12, -20, 12, -20.2)), 0.35),
        ("wood base", J([(-14, -15.6), (14, -15.8), (14, -14.6), (-14, -14.4)])),
        ("flower base", smooth_closed([(-13, -15.4), (-12, -17.2), (-9, -16.6), (-6, -17.6), (-2, -16.8), (2, -17.6), (6, -16.7), (9.6, -17.5), (13, -16.8), (13.4, -15.6)])),
    ] + windows([(-9, -23, 3.4, 4), (-1.6, -26, 3.2, 4), (5.6, -23, 3.4, 4), (-9, -12.8, 3.4, 2.4), (5.6, -12.6, 3.4, 2.4)])
      + [("opening base", J([(-2, 1.5), (-2, -7.6), (2, -7.6), (2, 1.5)]))], flower="geranium")
    R = random.Random(462)
    house("house/chalet-b", "house.chalet", 7, "Pucón and the Lake District of Chile: a timber chalet with a steep shingled roof", [
        ("wood base", J([(-11, 1.5), (-11, -12), (0, -25), (11, -12.2), (11, 1.5)])),
        ("wood shade", J([(11, 1.5), (11, -12.2), (17, -11.6), (17, 1)])),
        ("slate base", J([(-13.6, -10.4), (0, -27), (13.6, -10.6), (12.8, -9.8), (0, -25), (-12.8, -9.6)])),
        ("slate base", J([(0, -27), (13.6, -10.6), (19, -10), (6, -26.4)])),
        ("slate shade", J([(0, -27), (13.6, -10.6), (19, -10), (6, -26.4)])),
        ("wood line", lines((-11, -4, 11, -4.2), (-11, -8, 11, -8.2)), 0.35),
    ] + windows([(-8, -10, 4, 4.6), (3, -10.2, 4, 4.6), (-1.8, -19, 3.6, 4)]) + [("opening base", J([(12.6, 1.5), (12.6, -6.6), (15, -6.4), (15, 1.2)]))])
    R = random.Random(463)
    house("house/hut-a", "house.hut", 12, "Mountain hut in the style of the Hörnlihütte: rubble-stone storeys, rows of small shuttered windows, a low-pitched roof", [
        ("stone base", J([(-18, 1.5), (-18, -40), (12, -40.4), (12, 1.5)])),
        ("stone shade", J([(12, 1.5), (12, -40.4), (19, -39.4), (19, 1)])),
        ("roof base", J([(-19.6, -39.6), (-10, -44.6), (14, -44.8), (20.6, -39.6), (20, -38.8), (-19, -38.8)])),
        ("roof lit", J([(-19.6, -39.6), (-10, -44.6), (-6.4, -44.6), (-15, -39.4)])),
        ("roof shade", J([(14, -44.8), (20.6, -39.6), (12.6, -39.4)])),
        ("paint base", " ".join(J([(x - 1.2, y), (x, y), (x, y + 4), (x - 1.2, y + 4)]) + " " + J([(x + 3, y), (x + 4.2, y), (x + 4.2, y + 4), (x + 3, y + 4)])
                                for y in (-36, -27, -18) for x in (-14, -6, 2))),
        ("stone line", lines((-18, -31, 12, -31.2), (-18, -22, 12, -22.2), (-18, -12, 12, -12.2)), 0.3),
    ] + windows([(x, y, 3, 4) for y in (-36, -27, -18) for x in (-14, -6, 2)] + [(13.6, -34, 2.6, 3.6), (13.6, -24, 2.6, 3.6), (-14, -8, 3, 4)])
      + [("opening base", J([(-4, 1.5), (-4, -7.6), (0, -7.6), (0, 1.5)]))], extra={"tint": "paint"})
    R = random.Random(464)
    house("house/refuge-a", "house.hut", 8, "Refuge du Lac Blanc: a timber refuge on a stone base, with a sun terrace", [
        ("stone base", J([(-16, 1.5), (-16, -8), (10, -8.2), (10, 1.5)])),
        ("wood base", J([(-16, -8), (-16, -20), (-3, -27), (10, -20.2), (10, -8.2)])),
        ("wood shade", J([(10, 1.5), (10, -20.2), (16, -19.4), (16, 1)])),
        ("slate base", J([(-18.6, -19), (-3, -28.6), (12.6, -19.2), (11.8, -18.4), (-3, -27), (-17.8, -18.2)])),
        ("slate base", J([(-3, -28.6), (12.6, -19.2), (18.4, -18.6), (3, -28)])),
        ("slate shade", J([(-3, -28.6), (12.6, -19.2), (18.4, -18.6), (3, -28)])),
        ("wood base", J([(-24, -7.6), (-16, -7.8), (-16, -6.6), (-24, -6.4)]) + " " + J([(-23.6, -6.6), (-22.8, -6.6), (-22.8, 1.5), (-23.6, 1.5)])),
        ("wood line", lines((-24, -10.6, -16, -10.8), (-23.4, -10.6, -23.4, -7.6)), 0.4),
    ] + windows([(-13, -17, 3.6, 4), (-5, -21, 3.6, 4), (3, -17.2, 3.6, 4), (-12, -5.6, 3, 3), (3, -5.6, 3, 3)]) + [("opening base", J([(-6, 1.5), (-6, -6), (-2.6, -6), (-2.6, 1.5)]))])
    for k, (h, L) in enumerate(((5, 40), (7, 26))):
        R = random.Random(471 + k)
        top = -h * 4
        house(f"house/station-{'ab'[k]}", "house.station", h, "McMurdo Station: long, low insulated buildings in painted metal cladding, raised off the scree",
              [("paint base", J([(-L / 2, -1.6), (-L / 2, top), (L / 2 - 6, top - 0.3), (L / 2 - 6, -1.6)])),
               ("paint shade", J([(L / 2 - 6, -1.6), (L / 2 - 6, top - 0.3), (L / 2, top + 0.6), (L / 2, -1.6)])),
               ("paint base", J([(L / 2 - 6, -1.6), (L / 2 - 6, top - 0.3), (L / 2, top + 0.6), (L / 2, -1.6)])),
               ("roof base", J([(-L / 2 - 0.6, top), (L / 2 - 5.4, top - 0.3), (L / 2 + 0.4, top + 0.6), (L / 2 + 0.4, top - 0.6), (L / 2 - 5.4, top - 1.6), (-L / 2 - 0.6, top - 1.2)])),
               ("metal base", " ".join(J([(x, 1.5), (x, -1.8), (x + 0.8, -1.8), (x + 0.8, 1.5)]) for x in [(-L / 2 + 1 + i * (L - 3) / 4) for i in range(5)])),
               ("paint line", lines(*[(-L / 2 + 6 * i, top + 1, -L / 2 + 6 * i, -2) for i in range(1, int(L / 6))]), 0.3)]
              + windows(row(-L / 2 + 2, L / 2 - 10, top + 3, 2.4, 2.2, max(2, int(L / 8)))) + [("opening base", J([(L / 2 - 10, -1.6), (L / 2 - 10, top + 9), (L / 2 - 7.6, top + 9), (L / 2 - 7.6, -1.6)]))],
              extra={"tint": "paint"})


# ============================================================ cities: stepped skylines and towers
# Redrawn (v4 of the city set): no window stripes. Facades are flat with a shaded side and a
# thin lit edge; at night only a sparse, irregular scatter of lit windows shows (glow tone),
# never rows. Hong Kong's three landmark towers are drawn as recognisable silhouettes.
def sparse_lights(x0, x1, y_top, y_bot, density, cell=(2.4, 3.0), size=(1.0, 0.9)):
    """Night windows: a jittered grid thinned at random, with brighter and darker floors."""
    out = []
    y = y_bot - cell[1]
    while y > y_top + cell[1] * 0.6:
        floor_k = 2.0 if R.random() < 0.18 else (0.3 if R.random() < 0.25 else 1.0)
        x = x0 + R.uniform(0.6, 1.4)
        while x < x1 - size[0] - 0.6:
            if R.random() < density * floor_k:
                out.append(J([(x, y), (x + size[0], y), (x + size[0], y + size[1]), (x, y + size[1])], 0.05))
            x += cell[0]
        y -= cell[1]
    return " ".join(out)


def city():
    global R
    specs = {
        "a": [(-30, -14, 30), (-14, -2, 44), (-2, 10, 36), (10, 22, 52), (22, 32, 26)],
        "b": [(-26, -12, 22), (-12, 4, 30), (4, 14, 24), (14, 30, 34)],
        "c": [(-34, -20, 40), (-20, -8, 64), (-8, 6, 48), (6, 18, 58), (18, 30, 40), (30, 38, 30)],
        "d": [(-22, -10, 18), (-10, 0, 26), (0, 14, 20), (14, 24, 24)],
    }
    refs = {"a": "City block: a stepped cluster of mid-rise buildings (Quito's centre-north, Cape Town City Bowl)",
            "b": "Low city block: four- to eight-storey buildings with roof tanks and stair towers",
            "c": "Central business district block: offices of different heights",
            "d": "Low-rise district: three- to six-storey buildings, the edge of town"}
    heights = {"a": 45, "b": 28, "c": 65, "d": 22}
    for k, key in enumerate("abcd"):
        R = random.Random(481 + k)
        base, shade, lit, roofs, glow = [], [], [], [], []
        for x0, x1, hh in specs[key]:
            hh = hh * R.uniform(0.9, 1.08)
            top = -hh
            lean = R.uniform(-0.25, 0.25)
            base.append(J([(x0, 1.5), (x0 + lean, top), (x1 + lean, top + R.uniform(-0.5, 0.5)), (x1, 1.5)], 0.15))
            sw = (x1 - x0) * R.uniform(0.22, 0.36)
            shade.append(J([(x1 - sw, 1.5), (x1 - sw + lean, top + 0.2), (x1 + lean + 0.2, top), (x1 + 0.2, 1.5)], 0.1))
            if R.random() < 0.65:  # a roof box, tank or stair tower, never centred
                cx = R.uniform(x0 + 1.5, x1 - 4)
                bh = R.uniform(1.6, 3.6)
                roofs.append(J([(cx + lean, top + 0.3), (cx + lean, top - bh), (cx + lean + R.uniform(2, 3.6), top - bh + R.uniform(-0.3, 0.3)), (cx + lean + 3, top + 0.3)], 0.1))
            lit.append(J([(x0 - 0.2, 1.5), (x0 + lean - 0.2, top), (x0 + lean + max(0.8, (x1 - x0) * 0.1), top), (x0 + max(0.8, (x1 - x0) * 0.1), 1.5)], 0.05))
            glow.append(sparse_lights(x0 + 0.4, x1 - 0.4, top + 2, -1, R.uniform(0.05, 0.3), cell=(2.6, 3.4), size=(1.1, 1.0)))
        add(f"city/block-{key}", "city.block", heights[key], refs[key],
            [("wall base", " ".join(base + roofs)), ("wall shade", " ".join(shade)), ("wall lit", " ".join(lit)),
             ("opening glow", " ".join(g for g in glow if g))])
    # generic towers (other cities): flat glass or plaster, a shaded side, a few setbacks, sparse night windows
    R = random.Random(491)
    add("city/highrise-a", "city.highrise", 180, "Office tower with setbacks and a glass curtain wall (Central, Hong Kong)",
        [("glass base", J([(-10, 1.5), (-10, -90), (-8, -90), (-8, -112), (-5, -112), (-5, -126), (4, -126), (4, -112), (7, -112), (7, -90), (9, -90), (9, 1.5)], 0.1)),
         ("glass shade", J([(3, 1.5), (3, -126), (9.2, -90), (9.2, 1.5)], 0.05)),
         ("glass lit", J([(-10.2, 1.5), (-10.2, -90), (-8.2, -90), (-8.2, -112), (-5.2, -112), (-5.2, -126), (-4.2, -126), (-4.2, 1.5)], 0.05)),
         ("metal base", J([(-0.4, -126), (-0.2, -138), (0.4, -138), (0.6, -126)], 0.05)),
         ("opening glow", sparse_lights(-9, 8, -88, -2, 0.16, cell=(2.4, 3.2)))])
    R = random.Random(493)
    add("city/highrise-c", "city.highrise", 110, "Residential tower, plaster with a shaded side (Waikīkī, Kowloon)",
        [("wall base", J([(-12, 1.5), (-12, -96), (-9, -98), (8, -98.4), (11, -96), (11, 1.5)], 0.1)),
         ("wall shade", J([(5, 1.5), (5, -98.2), (11.2, -96), (11.2, 1.5)], 0.05)),
         ("wall lit", J([(-12.2, 1.5), (-12.2, -96), (-10.6, -97.2), (-10.6, 1.5)], 0.05)),
         ("wall base", J([(-4, -98.2), (-4, -101.5), (1.5, -101.6), (1.5, -98.2)], 0.1)),
         ("opening glow", sparse_lights(-11, 10, -94, -2, 0.2, cell=(2.4, 3.0)))],
        extra={"tint": "paint"})
    R = random.Random(494)
    add("city/highrise-d", "city.highrise", 70, "Slim apartment tower with a stepped top (Quito's north-centre, Kowloon)",
        [("wall base", J([(-8, 1.5), (-8, -60), (-6, -60), (-6, -68), (5, -68.4), (5, -60), (7, -60), (7, 1.5)], 0.1)),
         ("wall shade", J([(3, 1.5), (3, -68.2), (7.2, -60), (7.2, 1.5)], 0.05)),
         ("wall lit", J([(-8.2, 1.5), (-8.2, -60), (-7, -60), (-7, 1.5)], 0.05)),
         ("opening glow", sparse_lights(-7, 6, -58, -2, 0.22, cell=(2.2, 3.0)))])
    # Hong Kong's landmark towers, seen from Tsim Sha Tsui
    R = random.Random(492)
    # Bank of China Tower: a prism cut by sloping planes, X-braced, with two masts
    boc = [(-12, 1.5), (-12, -104), (-3, -128), (-3, -134), (4.5, -152), (9.5, -146), (9.5, -120), (12, -112), (12, 1.5)]
    add("city/highrise-b", "city.highrise", 367, "Bank of China Tower, Hong Kong: a prism of triangular facets, X-braced, with two masts",
        [("glass base", J(boc, 0.08)),
         ("glass shade", J([(1.5, 1.5), (1.5, -140), (4.5, -152), (9.5, -146), (9.5, -120), (12.2, -112), (12.2, 1.5)], 0.05)),
         ("glass lit", J([(-12.2, 1.5), (-12.2, -104), (-3.2, -128), (-3.2, -134), (-1.6, -138), (-6, -112), (-10, -100), (-10, 1.5)], 0.05)),
         ("glass line", lines((-12, -104, 12, -48), (12, -112, -12, -48), (-12, -48, 12, 1), (12, -48, -12, 1), (-3, -128, 9.5, -120)), 0.45),
         ("metal base", J([(3.6, -150), (3.8, -170), (4.4, -170), (4.6, -150)], 0.04) + " " + J([(7.6, -147), (7.8, -164), (8.3, -164), (8.5, -147)], 0.04)),
         ("opening glow", sparse_lights(-11, 11, -100, -2, 0.12, cell=(2.6, 3.4)) + " "
          + J([(-12, -104.6), (-3, -128.6), (-3, -127.4), (-12, -103.4)], 0.02))])
    R = random.Random(495)
    # Two IFC: a tall glass shaft with vertical ribs, stepping in near the top to a crown of jagged fins
    ifc = [(-11, 1.5), (-11, -132), (-9.5, -132), (-9.5, -146), (-7.6, -146), (-7.6, -156), (-6, -156), (-5.2, -166), (-3.6, -158),
           (-2.4, -170), (-0.6, -160), (0.8, -171), (2.4, -160), (3.6, -167), (4.8, -156), (6.6, -156), (6.6, -146), (8.6, -146), (8.6, -132), (10, -132), (10, 1.5)]
    add("city/ifc-a", "city.highrise", 412, "Two International Finance Centre, Hong Kong: a tapering glass shaft with ribs and a crown of fins",
        [("glass base", J(ifc, 0.06)),
         ("glass shade", J([(3.4, 1.5), (3.4, -160), (4.8, -156), (6.6, -156), (6.6, -146), (8.6, -146), (8.6, -132), (10.2, -132), (10.2, 1.5)], 0.04)),
         ("glass lit", J([(-11.2, 1.5), (-11.2, -132), (-9.7, -132), (-9.7, -146), (-7.8, -146), (-7.8, -156), (-6.6, -156), (-6.6, 1.5)], 0.04)),
         ("glass line", lines((-3.8, -150, -3.8, 1), (0.2, -152, 0.2, 1)), 0.35),
         ("opening glow", sparse_lights(-10, 9, -128, -2, 0.1, cell=(2.4, 3.4))
          + " " + J([(-5.6, -157), (6.2, -157), (6.2, -155.8), (-5.6, -155.8)], 0.02))])
    R = random.Random(496)
    # The Center: a square tower whose top steps in through four tiers to a mast, outlined in light at night
    tiers = [(-10, 10, -124), (-8, 8, -131), (-6, 6, -138), (-4, 4, -145)]
    outline = [(-10, 1.5), (-10, -124), (-8, -124), (-8, -131), (-6, -131), (-6, -138), (-4, -138), (-4, -145), (-0.4, -145), (-0.3, -162), (0.3, -162),
               (0.4, -145), (4, -145), (4, -138), (6, -138), (6, -131), (8, -131), (8, -124), (10, -124), (10, 1.5)]
    add("city/the-center-a", "city.highrise", 346, "The Center, Hong Kong: a square tower stepping in through lit tiers to a mast",
        [("glass base", J(outline, 0.06)),
         ("glass shade", J([(3.2, 1.5), (3.2, -145), (4, -145), (4, -138), (6, -138), (6, -131), (8, -131), (8, -124), (10.2, -124), (10.2, 1.5)], 0.04)),
         ("glass lit", J([(-10.2, 1.5), (-10.2, -124), (-8.2, -124), (-8.2, -131), (-7.2, -131), (-7.2, 1.5)], 0.04)),
         ("opening glow", sparse_lights(-9, 9, -120, -2, 0.1, cell=(2.4, 3.4)) + " "
          + " ".join(J([(xl + 0.4, y + 0.2), (xr - 0.4, y + 0.2), (xr - 0.4, y + 1.1), (xl + 0.4, y + 1.1)], 0.02) for xl, xr, y in tiers))])


# ============================================================ towers, landmarks, small structures
def landmarks():
    global R
    R = random.Random(501)
    add("structure/minaret-a", "structure.minaret", 30, "Minaret: a slender shaft with a balcony and a conical cap (Moshi, Doğubayazıt)",
        [("wall base", J([(-2.6, 1.5), (-2.4, -70), (2.4, -70), (2.6, 1.5)], 0.08) + " " + J([(-4.2, -70), (4.2, -70), (3.4, -73), (-3.4, -73)], 0.08)
          + " " + J([(-1.9, -73), (1.9, -73), (1.8, -82), (-1.8, -82)], 0.06) + " " + J([(-3.6, -46), (3.6, -46), (2.8, -49), (-2.8, -49)], 0.06)),
         ("wall shade", J([(0.8, 1.5), (0.7, -82), (2.6, -82), (2.8, 1.5)], 0.04) + " " + J([(1.4, -46), (3.6, -46), (4.2, -70), (1.4, -73)], 0.04)),
         ("metal base", J([(-2.2, -82), (0, -92), (2.2, -82)], 0.05) + " " + J([(-0.2, -92), (-0.2, -96), (0.2, -96), (0.2, -92)], 0.02)),
         ("opening base", J([(-0.8, -64), (0.8, -64), (0.8, -60), (-0.8, -60)], 0.05)), ("opening glow", J([(-0.8, -64), (0.8, -64), (0.8, -60), (-0.8, -60)], 0.05))])
    R = random.Random(502)
    add("structure/church-tower-a", "structure.church", 25, "Church with a bell tower and a pitched nave roof (Moshi's Lutheran and Catholic churches)",
        [("wall base", J([(-6, 1.5), (-6, -64), (4, -64), (4, 1.5)], 0.1) + " " + J([(4, 1.5), (4, -26), (30, -26.4), (30, 1.5)], 0.1)),
         ("wall shade", J([(2, 1.5), (2, -64), (4.2, -64), (4.2, 1.5)], 0.05)),
         ("roof base", J([(-7, -64), (-1, -84), (5, -64)], 0.08) + " " + J([(3, -26), (10, -36), (32, -36.4), (31, -26)], 0.08)),
         ("roof shade", J([(-1, -84), (5, -64), (-0.6, -64)], 0.05)),
         ("metal base", J([(-1.3, -84), (-1.1, -92), (-0.7, -92), (-0.5, -84)], 0.02) + " " + J([(-2.8, -89.4), (1.2, -89.4), (1.2, -88.8), (-2.8, -88.8)], 0.02)),
         ("opening base", J([(-3, -54), (1, -54), (1, -46), (-1, -48), (-3, -46)], 0.06) + " " + J([(-2.6, 1.5), (-2.6, -10), (0.6, -10), (0.6, 1.5)], 0.06)
          + " " + " ".join(J([(x, -20), (x + 2, -20), (x + 2, -12), (x, -12)], 0.05) for x in (9, 15, 21, 27))),
         ("opening glow", " ".join(J([(x, -20), (x + 2, -20), (x + 2, -12), (x, -12)], 0.05) for x in (9, 15, 21, 27)))])
    for k, (h, s) in enumerate(((7, 1.0), (4, 0.8))):
        R = random.Random(503 + k)
        add(f"structure/chorten-{'ab'[k]}", "structure.chorten", h, "Chorten (stupa), whitewashed, Tengboche and the Manaslu circuit",
            [("wall base", " ".join([J([(-12 * s, 1.5), (-12 * s, -4 * s), (12 * s, -4 * s), (12 * s, 1.5)]), J([(-10 * s, -4 * s), (-10 * s, -7.4 * s), (10 * s, -7.4 * s), (10 * s, -4 * s)]),
                                     J([(-8 * s, -7.4 * s), (-8 * s, -10.4 * s), (8 * s, -10.4 * s), (8 * s, -7.4 * s)]),
                                     smooth_closed([(-7.4 * s, -10.4 * s), (-7 * s, -15 * s), (-4 * s, -18.6 * s), (0, -19.4 * s), (4 * s, -18.6 * s), (7 * s, -15 * s), (7.4 * s, -10.4 * s)]),
                                     J([(-3 * s, -18.8 * s), (-3 * s, -22.4 * s), (3 * s, -22.4 * s), (3 * s, -18.8 * s)])])),
             ("wall shade", J([(4 * s, 1.5), (4 * s, -23 * s), (14 * s, -23 * s), (14 * s, 1.5)])),
             ("wall lit", smooth_closed([(-7.2 * s, -11 * s), (-6.6 * s, -15 * s), (-3.6 * s, -18 * s), (-2 * s, -18.4 * s), (-4.6 * s, -14.6 * s), (-5.2 * s, -11 * s)])),
             ("paint base", J([(-3.4 * s, -22.4 * s), (3.4 * s, -22.4 * s), (3.4 * s, -23.4 * s), (-3.4 * s, -23.4 * s)])),
             ("gold base", J([(-2 * s, -23.4 * s), (-0.4 * s, -33 * s), (0.4 * s, -33 * s), (2 * s, -23.4 * s)]) + " " + smooth_closed([(-0.9 * s, -33 * s), (0, -35.6 * s), (0.9 * s, -33 * s), (0, -32.2 * s)])),
             ("gold shade", J([(0.2 * s, -23.4 * s), (0.4 * s, -33.2 * s), (3 * s, -33 * s), (3 * s, -23.4 * s)])),
             ("gold line", lines(*[(-1.7 * s + 0.16 * i * s, -24.6 * s - i * 1.4 * s, 1.7 * s - 0.16 * i * s, -24.6 * s - i * 1.4 * s) for i in range(6)]), 0.35),
             ("opening base", J([(-1.4 * s, -13 * s), (1.4 * s, -13 * s), (1.4 * s, -10.6 * s), (-1.4 * s, -10.6 * s)]))],
            tip=f"0,{f1(-35.6 * s)}")
    R = random.Random(505)
    add("structure/darchor-a", "structure.darchor", 8, "Darchor: a tall pole wrapped in a vertical prayer-flag banner, on a stone base",
        [("stone base", J([(-4, 1.5), (-3.4, -3), (3.4, -3), (4, 1.5)])), ("pole base", J([(-0.5, -3), (-0.3, -34), (0.3, -34), (0.5, -3)], 0.05)),
         ("cloth base", J([(0.4, -32), (4.6, -31), (5.2, -26), (4.4, -20), (5, -14), (4.4, -9), (0.4, -9)], 0.2)),
         ("cloth shade", J([(2.6, -32), (6, -32), (6, -8), (2.6, -8)], 0.1)), ("cloth line", lines((1, -27, 4, -26.6), (1, -21, 4, -20.6), (1, -15, 4, -14.6)), 0.3)],
        tip="0,-34", extra={"tint": "cloth"})
    R = random.Random(506)
    add("structure/gergeti-a", "structure.church", 18, "Gergeti Trinity Church (Tsminda Sameba), 14th c.: a cross-domed stone church with a conical drum roof and a detached bell tower",
        [("stone base", " ".join([J([(-22, 1.5), (-22, -16), (6, -16.4), (6, 1.5)]), J([(-10, -16), (-17, -22), (-3, -28.6), (11, -22), (6, -16.4)]),
                                  J([(-6.6, -26), (-6.6, -40), (0.6, -40.2), (0.6, -26)]),
                                  J([(14, 1.5), (14, -22), (22, -22.2), (22, 1.5)])])),
         ("stone shade", J([(6, 1.5), (6, -16.4), (11, -22), (11, 1.5)]) + " " + J([(-1.6, -26), (-1.6, -40.2), (0.8, -40.2), (0.8, -26)]) + " " + J([(19.6, 1.5), (19.6, -22.2), (22.2, -22.2), (22.2, 1.5)])),
         ("stone lit", J([(-17, -22), (-3, -28.6), (-3, -27.4), (-15.6, -21.6)])),
         ("slate base", J([(-8, -40), (-3, -49), (2, -40.2)]) + " " + J([(13, -22), (18, -29), (23, -22.2)]) + " " + J([(-23, -16), (-10, -16.4), (-10, -17.6), (-22.6, -17.2)])),
         ("slate shade", J([(-3, -49), (2, -40.2), (-2.4, -40.2)]) + " " + J([(18, -29), (23, -22.2), (18.4, -22.2)])),
         ("opening base", " ".join([J([(-3.6, -36), (-2, -36), (-2, -31), (-3.6, -31)]), J([(-17, -11), (-15.4, -11), (-15.4, -5), (-17, -5)]),
                                    J([(16.6, -18), (19.4, -18), (19.4, -12), (16.6, -12)]), J([(-6, 1.5), (-6, -8), (-2.6, -8), (-2.6, 1.5)])])),
         ("metal base", J([(-3.3, -49), (-3.1, -53), (-2.7, -53), (-2.5, -49)], 0.02) + " " + J([(-4.4, -51.6), (-1.4, -51.6), (-1.4, -51), (-4.4, -51)], 0.02))])
    A_ = __import__("_v3_lib").A["structure/gergeti-a"]
    A_["paths"] = solid(A_["paths"])
    R = random.Random(507)
    add("structure/monastery-a", "structure.monastery", 20, "St Catherine's Monastery, Sinai: 6th-century granite walls with the basilica's bell tower and the Fatimid mosque's minaret",
        [("stone base", J([(-40, 1.5), (-40, -28), (-34, -29), (-20, -28.4), (-14, -30), (12, -29.6), (20, -31), (40, -30), (40, 1.5)], 0.3)),
         ("stone shade", J([(30, 1.5), (30, -30.6), (40.2, -30), (40.2, 1.5)], 0.1)),
         ("stone lit", J([(-40, -28), (-34, -29), (-20, -28.4), (-14, -30), (12, -29.6), (20, -31), (20, -29.6), (12, -28.4), (-14, -28.8), (-20, -27.2), (-34, -27.8), (-40, -26.8)], 0.1)),
         ("stone line", lines((-40, -18, 40, -18.6), (-40, -8, 40, -8.4)), 0.3),
         ("tile base", J([(-12, -29.8), (-6, -36), (14, -36.4), (18, -30)], 0.15)),
         ("stone base", J([(14, -30), (14, -50), (21, -50.2), (21, -30.6)], 0.1)),
         ("stone shade", J([(18.6, -30.4), (18.6, -50.2), (21.2, -50.2), (21.2, -30.6)], 0.05)),
         ("tile base", J([(13.4, -50), (17.5, -55), (21.6, -50.2)], 0.08)),
         ("wall base", J([(-26, -28.6), (-26, -50), (-23.6, -50), (-23.6, -28.6)], 0.06) + " " + J([(-27, -50), (-22.6, -50), (-23.4, -52), (-26.2, -52)], 0.06)
          + " " + J([(-26, -52), (-24.8, -57), (-23.6, -52)], 0.04)),
         ("opening base", J([(16, -46), (18.4, -46), (18.4, -42), (16, -42)], 0.05) + " " + J([(-25.4, -46), (-24.2, -46), (-24.2, -43), (-25.4, -43)], 0.04)),
         ("opening glow", J([(16, -46), (18.4, -46), (18.4, -42), (16, -42)], 0.05))])
    R = random.Random(508)
    add("structure/crane-a", "structure.crane", 60, "Ship-to-shore container crane, Cape Town harbour",
        [("metal base", " ".join([J([(-12, 1.5), (-11, -34), (-9.4, -34), (-9.8, 1.5)], 0.05), J([(6, 1.5), (5, -34), (6.6, -34), (7.8, 1.5)], 0.05),
                                  J([(-14, -34), (30, -34.4), (30, -37.6), (-14, -37.2)], 0.05), J([(-14, -37.2), (-16, -37), (-16, -35), (-14, -34)], 0.05),
                                  J([(-2, -37.2), (-1.4, -50), (0, -50), (0.6, -37.4)], 0.05),
                                  limb([(-0.7, -50), (29, -37.6)], 0.5, 0.5), limb([(-0.7, -50), (-15, -37)], 0.5, 0.5),
                                  J([(-11, -10), (6.6, -10), (6.6, -8.4), (-11, -8.4)], 0.05)])),
         ("metal shade", J([(-10, 1.5), (-9.4, -34), (-9, -34), (-9.6, 1.5)], 0.02)),
         ("livery base", J([(-4, -34), (2, -34), (2, -30), (-4, -30)], 0.05))],
        extra={"tint": "livery"})
    R = random.Random(509)
    add("structure/fence-a", "structure.fence", 1.2, "Split-rail fence: three rails between posts (a 3 m panel; tile it, sharing end posts)",
        [("wood base", " ".join([J([(-15.6, 1.5), (-15.4, -11), (-14, -11.2), (-14, 1.5)], 0.08), J([(14, 1.5), (14, -11.2), (15.4, -11), (15.6, 1.5)], 0.08),
                                 J([(-15, -10), (15, -9.6), (15, -8.6), (-15, -9)], 0.08), J([(-15, -6.4), (15, -6.6), (15, -5.6), (-15, -5.4)], 0.08),
                                 J([(-15, -3), (15, -2.6), (15, -1.6), (-15, -2)], 0.08)])),
         ("wood shade", J([(-14.6, 1.5), (-14.6, -11.2), (-14, -11.2), (-14, 1.5)], 0.02) + " " + J([(14.8, 1.5), (14.8, -11.2), (15.6, -11), (15.6, 1.5)], 0.02))],
        extra={"tile-width": "29.6"})
    R = random.Random(510)
    add("structure/fence-b", "structure.fence", 1.2, "Snake (zig-zag) rail fence, a weathered run of three bays",
        [("wood base", " ".join(limb([(x0, y0), (x1, y1)], 1.0, 0.9) for (x0, x1) in ((-22, -6), (-6, 8), (8, 22)) for (y0, y1) in ((-9, -8), (-5.4, -5), (-2, -2.4))) + " "
          + " ".join(J([(x - 0.6, 1.5), (x - 0.5, -11), (x + 0.6, -11), (x + 0.7, 1.5)], 0.06) for x in (-22, -6, 8, 22))),
         ("wood line", lines((-12, -8.6, -10, -8.4), (2, -5.2, 4, -5.1)), 0.3)],
        extra={"tile-width": "44"})


def inca():
    """Machu Picchu: roofless granite buildings with gable ends and trapezoidal niches (the 'city' rows there are ruins)."""
    global R
    for k, (h, L, gab) in enumerate(((5, 30, True), (3.2, 40, False))):
        R = random.Random(521 + k)
        top = -h * 4
        outline = [(-L / 2, 1.5), (-L / 2, top)] + ([(-L / 2 + 6, top - 9), (-L / 2 + 12, top)] if gab else []) + [(L / 2, top + 0.6), (L / 2, 1.5)]
        niches = " ".join(J([(x - 1.4, top + 4.6), (x + 1.4, top + 4.6), (x + 2, top + 10), (x - 2, top + 10)], 0.06) for x in [(-L / 2 + 4 + i * (L - 8) / 4) for i in range(5)])
        add(f"house/inca-{'ab'[k]}", "house.inca", h, "Machu Picchu: roofless Inca granite walls with gable ends and trapezoidal niches and doorways",
            [("stone base", J(outline, 0.25)), ("stone shade", J([(L / 2 - 4, 1.5), (L / 2 - 4, top + 0.4), (L / 2 + 0.3, top + 0.6), (L / 2 + 0.3, 1.5)], 0.05)),
             ("stone lit", J([(-L / 2, top), (L / 2, top + 0.6), (L / 2, top + 1.8), (-L / 2, top + 1.2)], 0.05)),
             ("stone line", lines(*[(-L / 2, y, L / 2, y + 0.3) for y in range(int(top) + 5, 0, 4)]), 0.3),
             ("opening base", niches + " " + J([(-3, 1.5), (-2.2, top + 8), (2.2, top + 8), (3, 1.5)], 0.06))])


def build():
    inca()
    japan()
    cape()
    highland()
    flatroof()
    tin()
    mountain()
    city()
    landmarks()
