"""Nevado de Toluca (Xinantecatl), Mexico: inside the crater from the east notch, as a golden-age travel poster (galib).

Run: export GA_OUT=$NIGHT/renders/golden-age; nice uv run --with numpy --with pillow --with skia-python python nevado_de_toluca.py
References: references/nevado-de-toluca/notes.md (the massif: a broad low shield whose top is a short jagged crater
rim of grey-brown dacite, Pico del Fraile its highest point with El Aguila to its right, tawny zacaton bunchgrass
and grey scree below the rim, Hartweg's pine up to the treeline at ~4000 m, winter snow only as a dusting in the
rim gullies) and ref-2/ref-4/ref-5 (rim profile, snow streaks, dark rock). The notes' Metepec view hides the lakes;
this poster stands at the crater's east notch, where the road arrives, and looks west across Laguna del Sol to the
Fraile, with Laguna de la Luna beyond the lava dome El Ombligo (poster licence, as the brief asks).
Culture (_culture/notes.md): a quesadilla puesto with a magenta-and-orange striped tarp and a string of papel
picado, Mexico's green-white-red flag, a visiting family in a pink rebozo, a saddled horse for hire, black vultures;
colours ochre, terracotta, pink-magenta, volcano blue-grey.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402
from galib import path, smooth_path  # noqa: E402

PEAK = "nevado-de-toluca"
WY = 640.0          # Laguna del Sol's far waterline
KQ = 0.27           # mirror squeeze: the Fraile's reflection lands just above the near shore
# the crater rim seen from the east notch: hand-traced poster skyline (Fraile at 61 % of the width, El Aguila right)
RIM = [(-20, 438), (70, 426), (160, 408), (240, 400), (300, 380), (360, 384), (420, 366), (480, 360), (540, 344),
       (600, 336), (650, 322), (700, 312), (750, 298), (800, 286), (836, 262), (862, 266), (890, 240), (918, 232),
       (944, 206), (962, 188), (978, 176), (994, 192), (1008, 184), (1026, 208), (1050, 222), (1074, 212),
       (1098, 238), (1136, 250), (1178, 262), (1214, 248), (1240, 236), (1262, 244), (1290, 262), (1340, 286),
       (1390, 304), (1450, 332), (1510, 352), (1570, 372), (1630, 392)]
SX, SY = 978.0, 176.0


def top(x):
    for (xa, ya), (xb, yb) in zip(RIM, RIM[1:]):
        if xa <= x <= xb:
            return ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
    return RIM[0][1] if x < RIM[0][0] else RIM[-1][1]


def gline(x):
    """Where the dark rim cliffs give way to tawny zacaton slopes (deeper under the high rim)."""
    t = top(x)
    return t + 52 + 0.32 * (600 - t) + 10 * math.sin(x / 47.0) + 6 * math.sin(x / 13.0 + 1)


NEAR = [(-20, 676), (100, 700), (240, 738), (420, 768), (620, 786), (820, 792), (1020, 786), (1200, 770),
        (1360, 746), (1500, 718), (1640, 690)]

# ---- palettes (STYLE.md 2): dacite grey-brown, tawny zacaton, turquoise-green Sol, deep-blue Luna, magenta, ochre
DAY = dict(
    rock=g.ramp_from("#7c6c6c", spread=0.36),          # grey-brown dacite of the rim
    hill=g.ramp_from("#b4945c", spread=0.32, hue_shift=0.02),   # tawny zacaton slopes inside the crater
    stone=g.ramp_from("#aaa49a", spread=0.28),         # pale grey scree aprons and the shore
    water=g.ramp_from("#3f968e", spread=0.4),          # Laguna del Sol: green-turquoise
    ice=g.ramp_from("#2c64a0", n=3, spread=0.3),       # Laguna de la Luna: deeper blue
    meadow=g.ramp_from("#bfa266", spread=0.3, hue_shift=0.01),  # near bunchgrass ground
    thatch=g.ramp_from("#d6c48c", spread=0.3, hue_shift=0.0, sat_shift=-0.05),  # zacaton clumps (silvery straw)
    conifer=g.ramp_from("#3c5c4a", spread=0.38),       # Hartweg's pine
    earth=g.ramp_from("#9c7656", spread=0.3),          # the trail
    roof=g.ramp_from("#d2306c", spread=0.3),           # magenta tarp stripes, rebozo
    thatch2=None,
    wall=g.ramp_from("#f08a24", spread=0.3),           # orange tarp stripes
    wood=g.ramp_from("#6e4a32", spread=0.34),          # posts, horse
    sky=["#12388e", "#2a62b8", "#6c9ed8", "#c0d8ee"],  # deep high-altitude blue (4,200 m)
    flag_red="#ce1126", flag_white="#ffffff", flag_green="#006847",
)
DAY.pop("thatch2")
NIGHT = dict(
    rock=["#5a5e8e", "#464a7c", "#30345e", "#22244a"],
    hill=["#46467a", "#3a3a6c", "#2e2e5c", "#22224a"],
    stone=["#5a5e90", "#4a4e80", "#3a3e6e", "#2c3058"],
    water=["#24407a", "#1a3266", "#122452", "#0c183e"],
    ice=["#1e2e66", "#162452", "#101a40"],
    meadow=["#1a1e40", "#15183a", "#101230", "#0c0e28"],
    thatch=["#4c4a74", "#3c3a64", "#2e2c54", "#222044"],
    conifer=["#1c2448", "#151b3c", "#0f1430", "#0a0e26"],
    earth=["#34305a", "#2a264e", "#201e42", "#181636"],
    roof=["#4a2a56", "#3c2248", "#2e1a3c", "#221430"],
    wall=["#4e3e5c", "#40324e", "#322642", "#261c36"],
    wood=["#2c2850", "#221f44", "#1a1838", "#12102c"],
    snow=["#dce2f8", "#aab4e2", "#6e76b2", "#4c5490"],
)


def tod_over(mode):
    if mode == "night":
        return dict(NIGHT)
    if mode == "dawn":
        out = {k: ([g.mix(c, "#e0908a", 0.22) for c in v] if isinstance(v, list) and k != "sky" else v)
               for k, v in DAY.items()}
        out.pop("sky")
        return out
    return dict(DAY)


def rim(s, P, lt):
    """The crater wall: dark dacite cliffs cut into unequal facets under every spike, bedding ledges, then the tawny
    zacaton slopes with broad spur shadows and grey scree aprons fanning down to the lake."""
    sky_line = [(x, top(x)) for x in range(-20, 1641, 4)]
    body = sky_line + [(1640, WY + 12), (-20, WY + 12)]
    s.p(path(body), P.ink("rock", 1))
    cid = s.clip(path(body))
    s.add(f'<g clip-path="url(#{cid})">')
    # facets: under each spike the face away from the sun in shade, hung from the skyline, unequal widths
    rr = random.Random(5)
    # c3 draft: narrow near-vertical shade panels under each spike read as pillars; facets now slant down and out
    # from each spike (lit on the sunward left, shade on the right), unequal, their feet in the zacaton slope
    for i in range(1, len(RIM) - 1):
        (xa, ya), (xp, yp), (xb, yb) = RIM[i - 1], RIM[i], RIM[i + 1]
        if yp <= ya and yp <= yb:
            depth = gline(xp) - yp + 30
            sp = depth * rr.uniform(0.35, 0.6)
            s.p(path([(xp, yp - 1), (xa - 4, ya + 2), (xp - sp * 1.1, yp + depth), (xp - sp * 0.2, yp + depth)]),
                P.ink("rock", 0))
            s.p(path([(xp, yp - 1), (xb + 2, yb), (xb + sp, yp + depth), (xp + sp * 0.25, yp + depth)]),
                P.ink("rock", 2))
    # bedding: a few long low-contrast ledges across the cliff band, tapering out (dacite flows)
    g.ledges(s, -20, 1640, top, P.ink("rock", 2), seed=8, n=6, depth=(34, 80), thick=(7, 11), lean=0.03)
    # the tawny slopes below the cliffs
    gl = [(x, gline(x)) for x in range(-20, 1641, 10)]
    s.p(smooth_path(gl, close=False) + f" L1640,{WY + 14} L-20,{WY + 14} Z", P.ink("hill", 1))
    # c5 (audit-c4 sev 2: five equal diagonal spur shadows combed the wall): three broad facets of unequal width
    # with leaning, notched boundaries -- a wide shaded bay left, a narrow one under the Fraile, a broad one right
    rf = random.Random(17)
    for (x0, w0, lean, notch) in [(40, 300, 150, 0.45), (690, 120, 40, 0.6), (1090, 360, 210, 0.35)]:
        y0 = gline(x0) - 4
        xa, xb = x0, x0 + w0
        mid = (gline(xa + w0 * notch) + WY) / 2
        pts = [(xa, y0), (xa + w0 * 0.35, gline(xa + w0 * 0.35) - 3), (xb, gline(xb) - 3),
               (xb + lean * 0.5, mid + rf.uniform(-10, 10)), (xb + lean * 0.4 + 30, mid + 24),
               (xb + lean, WY + 14), (xa + lean * 0.5, WY + 14), (xa + w0 * notch * 0.6, mid + rf.uniform(-6, 12)),
               (xa + w0 * notch * 0.4, mid - 20)]
        s.p(path(pts), P.ink("hill", 2))
    # one pale scree apron per main gully: a long low drift along the slope's foot (fans read as waterfalls)
    for k, (x0, x1) in enumerate([(380, 640), (1260, 1460)]):
        g.scree_apron(s, x0, x1, WY - 34, WY + 14, P.ink("stone", 1), P.ink("stone", 1), seed=40 + k, light=lt)
    s.add("</g>")
    # winter dusting: one calm mantle on the Fraile (c3 draft: couloir streaks read as hanging white posts)
    g.snow_cap(s, top, 900, 1090, lambda x: 10 + 22 * math.exp(-((x - SX) / 60.0) ** 2), P.ink("snow", 0), seed=4,
               tongue=(4, 12), width=(26, 50), gap=(30, 50))


def luna_and_ombligo(s, P, lt):
    """Laguna de la Luna beyond the lava dome El Ombligo (right), the dome with a lit crown and grassy skirt."""
    # Luna lies higher in the frame (farther); the dome stands between the lakes, tall enough to read as a dome
    s.p(smooth_path([(1250, 612), (1380, 604), (1540, 600), (1640, 598), (1640, 646), (1250, 646)]), P.ink("ice", 1))
    s.p(smooth_path([(1460, 606), (1540, 604), (1620, 606), (1580, 611), (1490, 611)]), P.ink("ice", 0))
    dome = [(1020, 646), (1050, 618), (1100, 586), (1160, 562), (1230, 550), (1290, 556), (1340, 576), (1380, 606),
            (1410, 646)]
    s.p(smooth_path(dome), P.ink("rock", 2))
    s.p(smooth_path([(1050, 618), (1100, 586), (1160, 562), (1230, 550), (1200, 572), (1140, 594), (1080, 624)]),
        P.ink("rock", 1))
    s.p(smooth_path([(1040, 646), (1090, 630), (1180, 626), (1290, 628), (1380, 634), (1410, 646)]), P.ink("hill", 2))


def zacaton(s, P, x, y, h, seed, lt=-1):
    """A zacaton bunchgrass (Festuca tolucensis): a big rounded silvery-straw dome of fine upright blades -- a soft
    crown of short arched tips, not a spiky fan (Aconcagua's coiron) nor a drooping fountain (Cotopaxi's ichu)."""
    r = random.Random(seed)
    w = h * r.uniform(1.3, 1.8)
    n = r.randint(12, 16)
    # c3: a fringed dome -- tips and notches both on one half-ellipse (tips pushed out radially), so the clump is
    # a rounded mound with a soft fringe (c3 drafts: tips and notches on different radii read as castle steps)
    pts = [(x - w * 0.5, y)]
    for i in range(2 * n + 1):
        a = math.pi * (1 - (i + 0.5) / (2 * n + 1))
        k = (r.uniform(1.04, 1.12) if i % 2 == 0 else r.uniform(0.94, 0.97))
        pts.append((x + math.cos(a) * w * 0.5 * (0.92 + 0.08 * k), y - math.sin(a) ** 1.15 * h * k))
    pts.append((x + w * 0.5, y))
    s.p(path(pts), P.ink("thatch", 1))
    # lit sunward cap and the shaded far side (two planes inside the clump, no blade slivers)
    # (c3 draft: a pale lit cap inside each clump read as a white leaf; two planes only)
    # the shaded far side: the right part of the same outline (c3 draft: a separate round plane read as a lump)
    sp = [(px, py) for px, py in pts if px > x + w * 0.16]
    s.p(path([(x - w * 0.04, y)] + sp), P.ink("thatch", 2))


def hartweg_pine(s, P, x, y, h, seed, lt=-1):
    """Pinus hartwegii at the treeline: a straight trunk, open crown of dense needle tufts at the branch ends,
    flat-topped and ragged (never a cone)."""
    r = random.Random(seed)
    tw = h * 0.045
    s.p(path([(x - tw, y), (x - tw * 0.5, y - h * 0.92), (x + tw * 0.5, y - h * 0.92), (x + tw, y)]), P.ink("wood", 2))
    tufts = []
    for k in range(r.randint(6, 8)):
        u = k / 7.0
        ty = y - h * (0.42 + 0.56 * u)
        side = -1 if k % 2 else 1
        span = h * (0.26 - 0.17 * u) * r.uniform(0.7, 1.2)
        tufts.append((x + side * span * r.uniform(0.3, 1.0), ty, h * r.uniform(0.08, 0.12) * (1.15 - 0.4 * u)))
        s.p(path([(x, ty + 6), (x + side * span * 0.9, ty - 2), (x + side * span * 0.9, ty + 2), (x, ty + 10)]),
            P.ink("wood", 2))
    tufts.append((x, y - h, h * 0.1))
    for (tx, ty, rr) in tufts:
        pts = [(tx + math.cos(a) * rr * 1.25 * r.uniform(0.8, 1.15), ty + math.sin(a) * rr * 0.95 * r.uniform(0.8, 1.15))
               for a in [i * math.pi / 5 for i in range(10)]]
        s.p(smooth_path(pts), P.ink("conifer", 1))
        # the lit cap: the upper-left part of the same tuft outline (c3 polish: a separate wedge read as a leaf)
        lit = [(px, py) for px, py in pts if py < ty + rr * 0.1 and px < tx + rr * 0.5]
        if len(lit) >= 3:
            s.p(smooth_path(lit + [(tx + rr * 0.2, ty + rr * 0.1)]), P.ink("conifer", 0))


def horse(s, P, x, y, h, facing=1):
    """A saddled hire horse, h to the withers: body, legs, arched neck, a magenta saddle blanket (one silhouette
    in two values, light from the left)."""
    f, u = facing, h / 100.0

    def Q(pts):
        return [(x + f * px * u, y - py * u) for px, py in pts]
    body, sh = P.ink("wood", 1), P.ink("wood", 2)
    for k, lg in enumerate([[(-46, 60), (-36, 60), (-38, 0), (-45, 0)], [(-30, 60), (-22, 60), (-26, 0), (-32, 0)],
                            [(26, 60), (36, 60), (35, 0), (28, 0)], [(40, 60), (48, 60), (48, 0), (41, 0)]]):
        s.p(path(Q(lg)), sh if k in (1, 3) else body)
    s.p(smooth_path(Q([(-54, 82), (-48, 98), (-10, 102), (30, 100), (52, 96), (56, 74), (44, 56), (-20, 54),
                       (-50, 60)])), body)
    s.p(smooth_path(Q([(-54, 92), (-64, 76), (-62, 40), (-56, 46), (-54, 72)])), P.ink("wood", 3))   # tail
    s.p(smooth_path(Q([(34, 90), (50, 100), (66, 128), (72, 142), (60, 146), (46, 120), (30, 86)])), body)
    s.p(smooth_path(Q([(58, 142), (72, 148), (94, 126), (90, 118), (68, 128)])), sh)
    s.p(path(Q([(36, 98), (50, 104), (62, 142), (56, 144), (42, 114)])), P.ink("wood", 3))         # mane
    s.p(path(Q([(-20, 100), (18, 100), (16, 74), (-18, 74)])), P.ink("roof", 1))                   # blanket
    s.p(path(Q([(-14, 104), (12, 104), (12, 98), (-14, 98)])), P.ink("wood", 3))                   # saddle


def puesto(s, P, x, y, lt):
    """A quesadilla stall: timber posts, a counter, a shed tarp in magenta and orange stripes, comal smoke, a string
    of papel picado to a pole with Mexico's flag. Returns lamp positions for the night."""
    w, hpost = 96, 62
    s.rect(x, y - 30, w, 30, P.ink("wood", 1))                        # counter
    s.rect(x + w - 26, y - 30, 26, 30, P.ink("wood", 2))              # its shaded end
    for px in (x + 2, x + w - 6):
        s.rect(px, y - hpost - 10, 5, hpost + 10, P.ink("wood", 2))
    # the tarp: a shed roof sloping to the front, stripes >= grain wide
    yb, yt = y - hpost, y - hpost - 22
    n = 6
    # stripes of unequal width (a regular period reads as a ruled pattern; check.py parallel strips)
    fr = [0, 0.22, 0.34, 0.55, 0.68, 0.86, 1.0]
    for k in range(6):
        xa, xb = x - 12 + (w + 24) * fr[k], x - 12 + (w + 24) * fr[k + 1]
        s.p(path([(xa, yt), (xb, yt), (xb, yb), (xa, yb)]), P.ink("roof" if k % 2 == 0 else "wall", 1))
    s.p(path([(x - 12, yb), (x + w + 12, yb), (x + w + 12, yb + 7), (x - 12, yb + 7)]), P.ink("wood", 2))
    # (c3 draft: comal smoke read as pink bubbles; dropped)
    # papel picado: a sagging string of cut-paper flags from the stall to the flag pole
    with g.mark(s, "papel-picado", "flags"):
        ax, ay, bx, by = x - 12, yt + 4, x - 120, y - 96
        cols = ["roof", "wall", "conifer", "ice", "thatch", "roof"]
        for k in range(6):
            t = (k + 0.5) / 6
            fx = ax + (bx - ax) * t
            fy = ay + (by - ay) * t + 16 * math.sin(math.pi * t)
            fw = 12
            s.p(path([(fx - fw / 2, fy), (fx + fw / 2, fy), (fx + fw / 2, fy + 13), (fx + 2, fy + 10), (fx, fy + 14),
                      (fx - 2, fy + 10), (fx - fw / 2, fy + 13)]), P.ink(cols[k], 0 if cols[k] != "conifer" else 1))
    g.flag(s, P, x - 120, y, 150, [P["flag_green"], P["flag_white"], P["flag_red"]], vertical=True, w=54,
           name="mexican-flag")
    return [(x + 30, y - 40), (x + 70, y - 40)]


def build(mode, W, H):
    P = g.palette(mode, **tod_over(mode))
    s = g.Svg(W, H)
    lt = -1
    m0 = s.mark()
    g.sky(s, P, horizon=620)
    if P.night:
        g.night_sky(s, P, seed=13, n=200, ymax=520, moon_xy=(700, 130),
                    avoid=lambda x, y: math.hypot(x - 700, y - 130) < 90 or y > top(x) - 8)
    else:
        g.cloud(s, P, 1440, 320, 300, 66, seed=21, name="rim-cumulus", light=lt)
        g.cloud(s, P, 1180, 120, 170, 32, seed=34, name="high-cumulus", light=lt, tone=0)
    rim(s, P, lt)
    luna_and_ombligo(s, P, lt)
    # Laguna del Sol: water gradient, then a squeezed mirror of the rim and sky (partial: the near shore cuts it)
    # c5 (audit-c4 sev 3: the squeezed full mirror shattered into hard facet triangles; night: the moon's disc and a
    # ladder): one smooth gradient, and a partial mirror of only the big silhouettes -- the rim, the tawny slope,
    # the Fraile's snow and El Ombligo -- each one flat water-tinted shape; the moon only as glints
    s.rect(-10, WY, W + 20, H - WY + 10, s.vgrad([(0, P.ink("water", 0)), (1, P.ink("water", 2))], WY, H))

    def refl(pts):
        return [(x, WY + (WY - y) * KQ) for x, y in pts]
    w1 = P.ink("water", 1)
    xs = list(range(-20, 1641, 8))
    s.p(path(refl([(x, top(x)) for x in xs]) + [(1640, WY), (-20, WY)]), P.ink("water", 2))
    s.p(smooth_path(refl([(x, gline(x)) for x in xs[::2]]) + [(1640, WY), (-20, WY)]), w1)
    # (c5 draft: a mixed snow/rock/slope tint per shape cost 3 inks, 28 > 26; the water ramp carries them)
    s.p(smooth_path(refl([(1020, 646), (1050, 618), (1100, 586), (1160, 562), (1230, 550), (1290, 556), (1340, 576),
                          (1380, 606), (1410, 646)])), P.ink("water", 2))
    if P.night:
        g.moon_glitter(s, P, 700, WY + 6, 800, seed=5, n=16, spread=50)
    else:
        g.glints(s, P, 560, WY + 8, 770, 60, 240, seed=5, name="sun-glints", n=12)
    # the near slope: bunchgrass ground on the notch, a darker nearer band, the trail down to the shore
    s.p(smooth_path(NEAR, close=False) + f" L1640,{H + 10} L-20,{H + 10} Z", P.ink("meadow", 1))
    s.p(smooth_path([(-20, 880), (400, 900), (800, 912), (1200, 896), (1640, 870)], close=False)
        + f" L1640,{H + 10} L-20,{H + 10} Z", P.ink("meadow", 2))
    s.p(smooth_path([(520, H + 10), (600, 960), (700, 900), (760, 850), (780, 810), (800, 790), (826, 790),
                     (812, 812), (800, 856), (760, 910), (690, 970), (640, H + 10)]), P.ink("hill", 2))  # trail: the slope's own dark tawny
    # (c3 draft: pale shingle lenses at the waterline read as floating ovals; dropped)
    if not P.night:
        g.birds(s, P, [(1150, 300), (1188, 286), (1230, 312)], s=10, name="vultures")
    lights = puesto(s, P, 300, 770, lt)
    with g.mark(s, "horse", "animals"):
        horse(s, P, 486, 800, 48, facing=-1)
    # a second group of visitors on the shore by the shingle
    with g.mark(s, "shore-visitors", "people"):
        g.person(s, P, 1090, 794, 30, coat=P.ink("wall", 1), pack=False, light=lt)
        g.person(s, P, 1110, 792, 32, coat=P.ink("conifer", 0), pack=True, light=lt)
    # the visiting family on the trail: rebozo pink, orange and blue jackets, a child
    with g.mark(s, "family", "people"):
        g.person(s, P, 690, 930, 52, coat=P.ink("roof", 0), pack=False, light=lt)
        g.person(s, P, 726, 922, 56, coat=P.ink("ice", 0) if not P.night else P.ink("ice", 1), pack=True, light=lt)
        g.person(s, P, 712, 936, 32, coat=P.ink("wall", 0), pack=False, light=lt)
    # zacaton clumps: few and big at the sides (calm foot in the middle)
    # c5 (audit-c4 sev 2/3: one fan stamp x10 on a bare tan field): a zacaton grassland -- many dense hummocks
    # (galib.tussock 'heath' habit, each its own seed and lean), smaller and more crowded far, bigger near, thinning
    # around the trail and the calm middle of the foot; a few grey dacite stones between them
    rz = random.Random(77)
    clumps = []
    for _ in range(260):
        x = rz.uniform(-20, 1640)
        y = rz.uniform(800, H + 20)
        yn = NEAR[0][1]
        if y < 0:
            continue
        # keep the near shore band above NEAR, the trail and a calm middle-foot window free
        tx = 700 + (y - 900) * -1.0 if y > 790 else 800
        if abs(x - tx) < 60 + (y - 790) * 0.25:
            continue
        if 520 < x < 1000 and y > 950:
            continue
        if any(abs(x - cx) < ch * 1.3 and abs(y - cy) < ch * 0.45 for cx, cy, ch in clumps):
            continue
        h = 20 + (y - 790) * 0.42 * rz.uniform(0.75, 1.25)
        clumps.append((x, y, h))
        if len(clumps) >= 40:
            break
    for k, (x, y, h) in enumerate(sorted(clumps, key=lambda c: c[1])):
        g.tussock(s, x, y, h, P.ink("thatch", 0 if not P.night else 1), P.ink("thatch", 2), seed=300 + k, light=lt, culture="heath")
    for k, (x, y, r) in enumerate([(160, 860, 12), (1180, 880, 14), (420, 1000, 18), (1440, 960, 16)]):
        g.boulder(s, x, y, r, P.ink("stone", 1), P.ink("rock", 2), seed=60 + k, light=lt)
    # Hartweg's pines framing the right, at the notch where the last trees reach the rim
    hartweg_pine(s, P, 1560, 860, 420, seed=3, lt=lt)
    hartweg_pine(s, P, 1470, 790, 250, seed=7, lt=lt)
    hartweg_pine(s, P, 20, 790, 330, seed=11, lt=lt)
    if P.night:
        with g.mark(s, "stall-lamps", "lights"):
            for (lx, ly) in lights:
                g.lamp(s, P, lx, ly, r=3.4)
        g.streaks(s, P, [(lx, ly, 0.5) for lx, ly in lights], WY, H=H, name="stall-streaks")
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age first")
    hours = (sys.argv[1],) if len(sys.argv) > 1 else ("noon", "night", "dawn")
    g.render_set(build, PEAK, hours=hours, wall_mode="noon" if "noon" in hours else None,
                 out=os.environ["GA_OUT"], layers=True)
