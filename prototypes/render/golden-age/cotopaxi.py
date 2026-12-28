"""Cotopaxi from Laguna de Limpiopungo (dry season, August), as a golden-age travel poster.

Run: GA_OUT=... nice uv run --with numpy --with pillow --with skia-python python cotopaxi.py
References: references/cotopaxi/notes.md; ref-1 (the viewpoint: a near-symmetric cone with concave flaring flanks,
a short flat crater rim, the glacier on the upper quarter only with a ragged foot, the red-maroon scoria band under
the ice, grey ash apron with lahar gullies, a dark shrub ridge hiding the foot, the steep scrub hill at the left, the
thin silver lagoon with the timber pavilion and the car park on its far shore, golden paramo in front), ref-5 (wild
horses at the lagoon). Culture: chuquiragua (orange flower heads), lupines, wild horses, a chagra rider in a red
poncho and felt hat, the 4x4s on the park road; Ecuador's colours (yellow, blue, red) in the poncho and the cars.
The skyline is hand-traced from ref-1 (ref px mapped by the summit point and one scale), summit at 60% of the width.
Moving elements are wrapped in <g id="motion-..."> groups: clouds, plume, condor, horses' tails, glints, stars,
headlamps, windows.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
from poster import Svg, path, smooth_path, stars, rasterise, cloud_mass, OUT  # noqa: E402
import galib as g  # noqa: E402
from andes_marks import mo, mc  # noqa: E402

PEAK = "cotopaxi"
SXR, SYR, K = 510.0, 248.0, 1.7
SX, SY = 960.0, 236.0
SHORE = 724.0  # the lagoon's far shore

REF = [(-60, 430), (0, 424), (45, 418), (120, 405), (180, 392), (240, 375), (290, 352), (330, 333), (370, 314),
       (400, 299), (430, 284), (460, 268), (484, 256), (498, 249), (504, 248), (516, 248), (524, 250), (545, 264),
       (575, 282), (610, 300), (645, 318), (670, 330), (705, 350), (740, 368), (780, 386), (820, 400), (870, 413),
       (920, 422), (1000, 430)]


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
        sky=[(0, "#1e4cb4"), (0.6, "#3c7ad0"), (1, "#a8c8e6")],
        ash="#8a7c78", ash_sh="#6c5e60", ash_mid="#7d6f6d", ash_lo="#8e8a74", gully="#6a5a5c",
        red="#9a4a4a", red_sh="#7e3e48", snow="#fbfaf4", snow_sh="#cad6ee",
        ridge="#3e5a3a", ridge_sh="#2c4430", ridge_lit="#4f6a40", hill="#34502e", hill_sh="#243a24",
        shore="#c8b48a", water_top="#b8cce0", water_bot="#8aa8c8", mirror_tint="#a8c0dc", mirror_a=0.45,
        rush="#6e7a3a", rush_sh="#525e2c",
        paramo="#c2a050", paramo2="#927e38", paramo3="#8e7034", ichu="#e2c46a", ichu_sh="#a88a40",
        chuq="#5a6a3a", chuq_sh="#3e4a2c", flower="#f08a24", lupine="#6a5ac8", lupine_sh="#4a3e9a",
        horse="#6a3e28", horse_sh="#4a2a1c", horse2="#d8ccb8", horse2_sh="#a89a88", mane="#2a1c16",
        poncho="#c42c2a", poncho_sh="#8e1e22", hat="#3a2e28", skin="#a8704a",
        wood="#8a6442", wood_sh="#5e4230", roof="#6a4a34", car1="#f2c230", car2="#e8e4dc", car3="#2a5aa8",
        car4="#c42c2a", condor="#1e1a20", condor_w="#f4f0e8", cloud="#ffffff", cloud_sh="#c4d0e8",
        moon=None, lamp=None),
    "night": dict(
        sky=[(0, "#060a26"), (0.6, "#16225a"), (1, "#30407e")],
        ash="#423f72", ash_sh="#26244c", ash_mid="#2e2c56", ash_lo="#2e3056", gully="#22203e",
        red="#3a2a52", red_sh="#2a2044", snow="#dfe4fa", snow_sh="#8c96cc",
        ridge="#1a2438", ridge_sh="#121a2c", ridge_lit="#202c43", hill="#141e30", hill_sh="#0e1626",
        shore="#4a4a72", water_top="#2a3a74", water_bot="#18255a", mirror_tint="#1a2860", mirror_a=0.5,
        rush="#1e2840", rush_sh="#161e34",
        paramo="#24223c", paramo2="#24223c", paramo3="#1c1c34", ichu="#3c3a5e", ichu_sh="#2a2846",
        chuq="#20283e", chuq_sh="#161c30", flower="#8a6a52", lupine="#3a3a74", lupine_sh="#2a2a5a",
        horse="#2a2236", horse_sh="#1c1628", horse2="#5a5a7a", horse2_sh="#3e3e5c", mane="#120e1c",
        poncho="#4a2a44", poncho_sh="#341e36", hat="#141020", skin="#3a2e3e",
        wood="#2e2a46", wood_sh="#1e1c36", roof="#221e38", car1="#4a4660", car2="#5a5a7a", car3="#2a3058",
        car4="#3e2a44", condor="#0e0c1e", condor_w="#5a5a7a", cloud="#b8bee0", cloud_sh="#4e5488",
        moon=(690, 140), lamp="#ffcf6a"),
    "dawn": dict(
        sky=[(0, "#2a3480"), (0.5, "#8a6aa8"), (0.85, "#eeaa8a"), (1, "#f8d29a")],
        ash="#8a6670", ash_sh="#644a5a", ash_mid="#7a5a66", ash_lo="#8a7268", gully="#5e4654",
        red="#a8464a", red_sh="#7a3444", snow="#ffdcc6", snow_sh="#aa9ccc",
        ridge="#3e4a3a", ridge_sh="#2c3630", ridge_lit="#525840", hill="#323e2e", hill_sh="#242e24",
        shore="#c0a088", water_top="#e8b8a8", water_bot="#a890b8", mirror_tint="#d0a8b0", mirror_a=0.45,
        rush="#6a6a3a", rush_sh="#4e4e2e",
        paramo="#c09050", paramo2="#86663a", paramo3="#866036", ichu="#eab468", ichu_sh="#a87a40",
        chuq="#525a3a", chuq_sh="#3a402c", flower="#f08a34", lupine="#7a5ab8", lupine_sh="#5a3e90",
        horse="#6a3a2a", horse_sh="#4a2820", horse2="#dcc4b4", horse2_sh="#a88e88", mane="#2a1a18",
        poncho="#c42c2a", poncho_sh="#8e1e22", hat="#3a2a28", skin="#a06848",
        wood="#7a5440", wood_sh="#523a30", roof="#5e3e34", car1="#eab040", car2="#e8d8d0", car3="#3a5a9a",
        car4="#b42c2a", condor="#1e1620", condor_w="#ecd8d0", cloud="#ffe0cc", cloud_sh="#c49cbc",
        moon=None, lamp=None),
}


# c2: on galib (STYLE.md 2): each drawing key reads one step of a named galib ramp built around the photo colour
RAMPS = {  # galib ramp: (mid key in PAL, {drawing key: step})
    "rock": ("ash", dict(ash=1, gully=2, ash_mid=2, ash_sh=3)),
    "granite": ("ash_lo", dict(ash_lo=1)),
    "roof": ("red", dict(red=1, red_sh=2, poncho_sh=2)),
    "wood": ("wood", dict(wood=1, wood_sh=2, roof=3)),
    "conifer": ("ridge", dict(ridge_lit=0, ridge=1, ridge_sh=2, hill=2, hill_sh=3)),
    "sand": ("shore", dict(shore=1)),
    "ice": ("water_top", dict(water_top=0, water_bot=1, mirror_tint=1)),
    "meadow": ("rush", dict(rush=1, rush_sh=2, chuq=2, chuq_sh=3)),
    "thatch": ("paramo", dict(paramo=1, paramo2=2, paramo3=2)),
    "hill": ("ichu", dict(ichu=1, ichu_sh=2)),
    "slate": ("lupine", dict(lupine=1, lupine_sh=2)),
    "earth": ("horse", dict(skin=0, horse=1, horse_sh=2, mane=3, hat=3)),
    "wall": ("horse2", dict(car2=0, horse2=1, horse2_sh=2)),
}


# c2: narrow, low-shift ramps where the c1 inks were close (a full shift turned the paramo orange)
KW = dict(thatch=dict(spread=0.2, hue_shift=0.0, sat_shift=-0.05), conifer=dict(spread=0.24, sat_shift=0.0),
          hill=dict(spread=0.3, hue_shift=0.0, sat_shift=-0.04), rock=dict(spread=0.3))


def inks(mode):
    old = PAL[mode]
    over = {r: g.ramp_from(old[mid], n=len(g._BASE[mode][r]), **(KW.get(r, {}) if mode != "night" else {})) for r, (mid, _) in RAMPS.items()}
    if mode != "night":
        over.update(flag_red=old["poncho"], flag_yellow=old["car1"], flag_blue=old["car3"])
    over["flower"] = old["flower"]
    P = g.palette(mode, **over)
    c = {k: P.ink(r, st) for r, (_, keys) in RAMPS.items() for k, st in keys.items()}
    c.update(snow=P.ink("snow", 0), snow_sh=P.ink("snow", 2), cloud=P.ink("cloud", 0), cloud_sh=P.ink("cloud", 2),
             mirror_a=old["mirror_a"], poncho=P["flag_red"], car1=P["flag_yellow"], car3=P["flag_blue"],
             car4=P["flag_red"], flower=P["flower"], condor=P["bird"], condor_w=P.ink("cloud", 0),
             moon=old["moon"], lamp=P["lamp"] if P.night else None)
    if P.night:  # c2: merge minor night accents into neighbouring inks (32-bin night ink budget 6-20)
        c.update(flower=c["poncho"], lupine=c["ichu_sh"], lupine_sh=c["ichu_sh"], horse2=c["ichu"],
                 horse2_sh=c["ichu_sh"], water_top=c["water_bot"], mirror_tint=c["water_bot"])
    return P, c


def cone(s, c):
    """The cone: grey-brown ash shaded rib by rib (morning light from the left, the east), the maroon scoria band
    under the ice, the glacier cap with a ragged foot of blunt tongues down the gullies."""
    top = SKY
    d = path(top + [(1640, 780), (-60, 780)])
    s.p(d, c["ash"])
    cid = s.clip(d)
    s.add(f'<g clip-path="url(#{cid})">')
    # lower apron: paler olive-grey ash
    lo = [(x, 560 + 20 * math.sin(x / 160.0) - 0.04 * abs(x - SX)) for x in range(-60, 1661, 80)]
    s.p(smooth_path(lo, close=False) + " L1640,780 L-60,780 Z", c["ash_lo"])
    # the right (west) flank in broad shade: one calm opaque face from the summit down the right half, drawn
    # before the ribs so they still read across it (STYLE 2: no translucent shade overlays on land)
    s.p(path([(SX + 14, SY + 2), (SX + 140, SY + 90), (SX + 330, SY + 210), (SX + 470, SY + 330), (SX + 620, SY + 420),
              (SX + 300, SY + 440), (SX + 160, SY + 300), (SX + 60, SY + 120)]), c["ash_mid"])
    # ribs fanning from above the apex: each casts a shade band on its right (light from the left), wider below;
    # uneven widths and reaches so the flank is never a comb
    r = random.Random(7)
    ax, ay = SX, SY - 120
    x = 60.0
    while x < 1640:
        y0 = crest(x) + r.uniform(6, 20)
        dxdy = (x - ax) / max(60.0, y0 - ay)
        reach = r.choice([0.5, 0.75, 1.0])
        y1 = y0 + (780 - y0) * reach
        # c3: few broad lahar gullies widening downward (audit: c2's many thin ribs read as ruled radial stripes)
        wmax = r.choice([r.uniform(22, 34), r.uniform(36, 60)]) * (1.4 if x > SX else 1.0)
        n = 8
        ln, sh = [], []
        for k in range(n + 1):
            t = k / n
            yy = y0 + (y1 - y0) * t
            xx = x + dxdy * (yy - y0) * (1 + 0.45 * t) + r.uniform(-5, 5) * (0 < k < n)  # flaring, concave flank
            w = wmax * (0.04 + 0.96 * t ** 1.3) * (min(1.0, (1 - t) * 3) if reach < 1 else 1.0)
            ln.append((xx, yy))
            sh.append((xx + w, yy + 2))
        s.p(path(ln + sh[::-1]), c["ash_sh"] if x > SX - 40 else c["gully"])
        x += r.uniform(150, 260) if abs(x - SX) < 500 else r.uniform(220, 340)

    # the scoria band: maroon under the ice, ragged lower edge
    def band(depth0, depth1, seed):
        rb = random.Random(seed)
        upper, lower = [], []
        x = -60.0
        while x < 1660:
            k = math.exp(-((x - SX) / 380.0) ** 2)
            kk = math.exp(-((x - SX) / 260.0) ** 4)  # the scoria shows only under the ice, fading out on the flanks
            if kk < 0.03:
                x += rb.uniform(24, 46)
                continue
            upper.append((x, crest(x) + depth0 * (0.25 + 0.75 * k)))
            lower.append((x, crest(x) + depth0 * (0.25 + 0.75 * k)
                          + (depth1 - depth0 + rb.uniform(-10, 14)) * kk))
            x += rb.uniform(24, 46)
        return upper, lower
    up, lo2 = band(70, 175, 3)
    bd = path(up + lo2[::-1])
    s.p(bd, c["red"])
    bc = s.clip(bd)
    # the band's shaded right half (clipped to the band)
    s.add(f'<g clip-path="url(#{bc})">')
    s.p(path([(SX + 10, crest(SX) + 60), (SX + 600, crest(SX + 600) + 40), (SX + 600, 700), (SX + 40, 700)]),
        c["red_sh"])
    s.add("</g>")
    # the glacier cap: deepest on the axis, a long thin line down the left skyline (ref-1), ragged foot of blunt
    # trapezoid tongues with >= 30 px of rock between (pitfall: pointed tongues read as icicles)
    rc = random.Random(11)
    cap_top = [(x, crest(x) - 6) for x in range(500, 1250, 16)]
    foot = []
    x = 1250.0
    while x > 500:
        k = math.exp(-((x - SX) / 300.0) ** 2)
        base = crest(x) + 10 + 92 * k + (14 if x < SX else 4) * (1 - k)
        if x < 600 or x > 1180:
            base = crest(x) + 5
        foot.append((x, base))
        if 600 < x < 1300 and rc.random() < 0.45:
            tw = rc.uniform(40, 70)
            tl = rc.uniform(18, 40) * (0.6 + k)
            lean = (x - SX) / 600.0 * tl
            foot += [(x - 6 + lean * 0.5, base + tl * 0.75), (x - 14 - tw * 0.2 + lean, base + tl),
                     (x - tw * 0.7 + lean, base + tl * 0.92), (x - tw + 6 + lean * 0.4, base + tl * 0.5),
                     (x - 4 - tw, base + 2)]
            x -= tw + 10
        x -= rc.uniform(30, 52)
    s.p(path(cap_top + foot), c["snow"])
    # crevasse shadows and the shaded west half of the ice (pale blue, hung from the skyline)
    s.p(path([(x, crest(x) + 1) for x in range(int(SX + 12), int(SX + 288), 12)]
             + [(SX + 288, crest(SX + 288) + 5), (SX + 220, crest(SX + 220) + 40), (SX + 150, crest(SX + 150) + 66),
                (SX + 80, crest(SX + 80) + 80), (SX + 30, crest(SX + 30) + 54)]), c["snow_sh"])
    # (c1 polish: four thin crevasse wedges on the lit ice read as stray pale dashes at full size; dropped)
    # the flat crater rim: a short darker lip at the apex
    s.p(path([(SX - 18, crest(SX - 18) + 1), (SX + 22, crest(SX + 22) + 1), (SX + 16, SY + 6), (SX - 14, SY + 6)]),
        c["snow_sh"])
    s.add("</g>")


def ridge(s, c):
    """The dark shrub-paramo ridge hiding the cone's foot, with the steep scrub hill at the left."""
    rr = random.Random(5)
    top = []
    x = -20.0
    while x < 1660:
        y = 604 + 24 * math.sin(x / 260.0 + 0.6) - 0.03 * x + rr.uniform(-3, 3)
        if 1150 < x < 1450:
            y -= 22 * math.sin((x - 1150) / 300.0 * math.pi)  # the rounded hump at the right (ref-1)
        top.append((x, y))
        x += 26
    d = smooth_path(top + [(1640, 760), (-20, 760)])
    s.p(d, c["ridge"])
    cid = s.clip(d)
    s.add(f'<g clip-path="url(#{cid})">')
    # shrub stands as lit crown rows following the ridge (c1 polish: scattered single crowns read as polka dots):
    # each row is one shape -- a run of 3-7 rounded crowns of varied size, then a gap -- lit on top, its body
    # sinking into the ridge ink below, so the face reads as tiers of scrub with clearings between
    # c2: paramo scrub as MASSES (ref-1: dark polylepis/shrub thickets): each mass a ragged top of irregular bumps
    # (each >= the grain), its east side lit and its west side in one shade plane, clearings of ridge ink between
    # (c1's crown rows read as stylised leaves)
    def ry(cx):
        y = 604 + 24 * math.sin(cx / 260.0 + 0.6) - 0.03 * cx
        if 1150 < cx < 1450:
            y -= 22 * math.sin((cx - 1150) / 300.0 * math.pi)
        return y
    for k, dy in enumerate((30, 78)):
        x = rr.uniform(-60, 20)
        while x < 1640:
            w = rr.uniform(90, 220)
            hh = rr.uniform(18, 30) * (1 + 0.25 * k)
            topl = []
            xx = x
            while xx < x + w:
                bw = rr.uniform(12, 22)
                env = math.sin(math.pi * min(1.0, max(0.0, (xx - x) / w))) ** 0.9
                topl += [(xx, ry(xx) + dy - hh * env * rr.uniform(0.75, 1.0)),
                         (xx + bw * 0.5, ry(xx) + dy - hh * env * rr.uniform(0.85, 1.1) - 7)]
                xx += bw
            base = [(x + w - j * w / 4, ry(x + w - j * w / 4) + dy + rr.uniform(14, 30)) for j in range(5)]
            # one dark thicket mass (the scrub's shade body) with a lit crown edge on its sun side (left): the lit
            # band follows the ragged top over the left 60 % and tapers out, so each mass is a rounded clump
            s.p(smooth_path(topl + base), c["ridge_sh"])
            n_lit = max(3, int(len(topl) * rr.uniform(0.5, 0.65)))
            lit_top = topl[:n_lit]
            lit_bot = [(px + 4, py + 9 * math.sin(math.pi * (i + 0.5) / n_lit) + 3) for i, (px, py) in enumerate(lit_top)]
            s.p(smooth_path(lit_top + lit_bot[::-1]), c["ridge_lit"])
            x += w + rr.uniform(40, 140)
    # (c1 draft: shaded gully wedges on the ridge read as dark cypresses; the shrub crowns carry the texture)
    # the ridge's foot in shade toward the shore (depth: a darker lower band with a lumpy top)
    s.p(smooth_path([(x, 690 + 10 * math.sin(x / 90.0) + rr.uniform(-3, 3)) for x in range(-20, 1661, 50)],
                    close=False) + " L1640,760 L-20,760 Z", c["ridge_sh"])
    s.add("</g>")
    # the steep scrub hill at the left edge
    hp = [(-20, 520), (40, 524), (120, 548), (200, 590), (270, 640), (320, 690), (360, 730), (-20, 760)]
    s.p(smooth_path(hp), c["hill"])
    hc = s.clip(smooth_path(hp))
    s.add(f'<g clip-path="url(#{hc})">')
    # c3: the scrub as a few shaded gullies running down the hill (audit: 60 small dark domes read as camouflage dots)
    for (gx, gy, gw, gl) in [(30, 528, 26, 240), (130, 556, 40, 210), (235, 610, 30, 160)]:
        s.p(smooth_path([(gx, gy), (gx + gw * 0.5, gy + 10), (gx + gw * 0.9 + 30, gy + gl * 0.6),
                         (gx + gw + 46, gy + gl), (gx + 10, gy + gl), (gx - gw * 0.2 + 10, gy + gl * 0.5)]),
            c["hill_sh"])
    s.add("</g>")


def far_shore(s, c):
    # the gravel strip of the far shore, the park road and the car park (4x4s), the timber pavilion
    s.p(path([(-20, 712), (1640, 704), (1640, 730), (-20, 736)]), c["shore"])
    mo(s, "cars")
    rc = random.Random(4)
    x = 840.0
    # c3: three 4x4s parked irregularly (audit: eleven evenly spaced cars read as a row of icons)
    for k, (col, gap) in enumerate([(c["car1"], 3), (c["car3"], 46), (c["car2"], 0)]):
        w = rc.uniform(14, 17)
        s.p(path([(x, 716), (x + w, 716), (x + w, 711), (x + w * 0.75, 711), (x + w * 0.65, 707), (x + w * 0.1, 707),
                  (x, 711)]), col)
        s.rect(x + 2, 715.5, w - 4, 1.6, c["ash_sh"])
        x += w + gap
    mc(s)
    # the pavilion: open timber posts under a pyramidal roof, on the boardwalk
    px, py = 420, 720
    s.p(path([(px - 50, py), (px + 80, py - 2), (px + 80, py + 3), (px - 50, py + 5)]), c["wood"])
    for k in range(5):
        s.rect(px - 22 + k * 11, py - 22, 2.6, 22, c["wood_sh"])
    s.p(path([(px - 30, py - 20), (px + 32, py - 20), (px + 1, py - 44)]), c["roof"])
    s.p(path([(px + 1, py - 44), (px + 32, py - 20), (px + 12, py - 20)]), c["wood_sh"])


def lagoon(s, c, cone_svg):
    """Laguna de Limpiopungo: a thin silver strip with rush clumps, mirroring the cone (squeezed)."""
    wy = 732.0
    shape = path([(-20, 734), (300, 731), (700, 729), (1100, 728), (1640, 726), (1640, 784), (1200, 780), (900, 786),
                  (500, 782), (200, 788), (-20, 784)])
    s.p(shape, s.vgrad([(0, c["water_top"]), (1, c["water_bot"])], 726, 776))
    cid = s.clip(shape)
    kq = 0.11

    def m(x, y):
        return x, wy - 14 + kq * 1.25 * (640 - y)
    # a partial mirror: only the cone's ice and scoria as one short centred patch (c1 polish: the full squeezed
    # silhouette read as ruled grey and pink stripes across the lagoon)
    red = [m(x, crest(x) + 4) for x in range(640, 1281, 40)] + \
          [m(x, crest(x) + 70 + 110 * math.exp(-((x - SX) / 260.0) ** 4)) for x in range(1280, 639, -40)]
    ice = [m(x, crest(x) - 2) for x in range(640, 1281, 30)] + \
          [m(x, crest(x) + 8 + 92 * math.exp(-((x - SX) / 300.0) ** 2)) for x in range(1280, 639, -30)]
    s.add(f'<g clip-path="url(#{cid})">')
    # the cap's reflection as one inverted, tapering white patch under the summit (the scoria bar read as a slab)
    s.p(smooth_path([(SX - 230, wy + 2), (SX - 120, wy + 6), (SX + 130, wy + 6), (SX + 250, wy + 2),
                     (SX + 120, wy + 16), (SX + 30, wy + 34), (SX - 20, wy + 34), (SX - 110, wy + 16)]), c["snow_sh"])
    s.p(smooth_path([(SX - 120, wy + 6), (SX + 130, wy + 6), (SX + 60, wy + 14), (SX - 60, wy + 14)]), c["red_sh"])
    s.add(f'<rect x="0" y="720" width="1600" height="60" fill="{c["mirror_tint"]}" '
          f'fill-opacity="{c["mirror_a"]}"/></g>')
    mo(s, "glints")
    rg = random.Random(8)
    for _ in range(6):
        x, y = rg.uniform(0, 1600), rg.uniform(738, 768)
        ln = rg.uniform(16, 34)
        s.p(f"M{x - ln / 2:.1f},{y:.1f} Q{x:.1f},{y - 1:.1f} {x + ln / 2:.1f},{y:.1f} Q{x:.1f},{y + 0.7:.1f} "
            f"{x - ln / 2:.1f},{y:.1f} Z", "#ffffff" if not c["moon"] else "#f4e6b0", 'fill-opacity="0.6"')
    mc(s)
    # rush beds standing in the water (ref-1: dark tufts on the right): clusters of upright blades
    for (x, w) in [(1080, 40), (1150, 24), (1280, 52), (1360, 30), (1500, 44), (180, 30)]:
        y = 754 + rg.uniform(-4, 6)
        n = int(w / 5)
        # c2: one spiky outline per bed (separate blades left a swarm of sub-grain slivers) + a shaded foot
        pts = [(x - w / 2 - 2, y)]
        for k in range(n):
            bx = x - w / 2 + (k + 0.5) * w / n
            hh = rg.uniform(10, 20) * (1 - 0.5 * abs(bx - x) / (w / 2))
            pts += [(bx - w / n * 0.3, y - hh * 0.35), (bx + rg.uniform(-2, 2), y - hh)]
        pts.append((x + w / 2 + 2, y))
        s.p(path(pts), c["rush"])
        s.p(path([(x - w / 2 - 2, y), (x + w / 2 + 2, y), (x + w / 2, y + 2), (x - w / 2, y + 2)]), c["rush_sh"])


def ichu(s, x, y, h, c, r):
    """A paramo pajonal tussock: galib.tussock's low round 'alpine' habit (c4: the fountain outline was the haystack
    stamp shared with Huayna Potosi, balance c3 sev 2), each clump its own seed."""
    g.tussock(s, x, y, h * 0.9, c["ichu"], c["ichu_sh"], seed=r.randint(0, 10 ** 6), light=-1, culture="alpine")
    return
    w = h * r.uniform(0.95, 1.6)  # c3: each tussock its own width, blade count and lean (not one stamp)
    lean = r.uniform(-0.25, 0.25)
    n = max(3, min(7, int(h / r.uniform(6, 10))))
    pts = [(x - w * 0.5, y), (x - w * 0.46, y - h * 0.3)]
    for i in range(n):
        t = (i + 0.5) / n
        a = (t - 0.5) * 2.2 + r.uniform(-0.1, 0.1)
        L = h * (0.78 + 0.25 * math.cos(a)) * r.uniform(0.8, 1.1)
        pts.append((x + math.sin(a) * L * 0.55 + lean * L, y - L * (0.55 + 0.45 * math.cos(a))))  # a blade tip
        if i < n - 1:
            pts.append((x + (t - 0.5 + 0.5 / n) * w * 0.62, y - h * (0.62 + 0.12 * math.cos(a))))
    pts += [(x + w * 0.46, y - h * 0.3), (x + w * 0.5, y)]
    s.p(path(pts), c["ichu"])
    # the shaded right flank (light from the left, the east): one broad plane inside the outline
    s.p(path([(x + w * 0.05, y), (x + w * 0.12, y - h * 0.45), (x + w * 0.38, y - h * 0.4), (x + w * 0.5, y)]),
        c["ichu_sh"])


def chuquiragua(s, x, y, h, c, r, flowers=True):
    """A chuquiragua: a dense rounded shrub of stiff spiny stems, a lumpy crown lit on the left, orange flower
    heads along its upper edge (never a cactus column)."""
    w = h * 1.2
    crown = [(x - w * 0.5, y), (x - w * 0.52, y - h * 0.45), (x - w * 0.36, y - h * 0.8), (x - w * 0.12, y - h * 0.95),
             (x + w * 0.12, y - h), (x + w * 0.34, y - h * 0.86), (x + w * 0.5, y - h * 0.5), (x + w * 0.48, y)]
    s.p(smooth_path(crown), c["chuq"])
    s.p(smooth_path([(x + w * 0.02, y), (x + w * 0.12, y - h), (x + w * 0.34, y - h * 0.86), (x + w * 0.5, y - h * 0.5),
                     (x + w * 0.48, y)]), c["chuq_sh"])
    for k in range(r.randint(3, 4) if (h > 40 and flowers) else 0):
        t = r.uniform(0.08, 0.92)
        fx = x - w * 0.5 + w * t
        fy = y - h * (0.5 + 0.48 * math.sin(math.pi * t)) + r.uniform(0, 0.15) * h
        fr = max(3.6, h * 0.08)
        s.circle(fx, fy, fr, c["flower"])


def lupine(s, x, y, h, c):
    # c2: one tapered spike (lit) with its shaded east half, on a leaf rosette (5 alternating florets were slivers)
    s.p(smooth_path([(x - h * 0.13, y - h * 0.15), (x - h * 0.08, y - h * 0.7), (x, y - h * 1.15),
                     (x + h * 0.08, y - h * 0.7), (x + h * 0.13, y - h * 0.15)]), c["lupine"])
    s.p(path([(x - h * 0.3, y), (x, y - h * 0.2), (x + h * 0.3, y)]), c["chuq"])


def horse(s, x, y, h, c, facing=1, grazing=False, pale=False, rider=False):
    """A criollo horse, h px to the withers; optional chagra rider in a red poncho and felt hat."""
    f = facing
    u = h / 100.0
    body_c, body_sh = (c["horse2"], c["horse2_sh"]) if pale else (c["horse"], c["horse_sh"])

    def P(pts):
        return [(x + f * px * u, y - py * u) for px, py in pts]
    legs = [[(-46, 60), (-36, 60), (-38, 0), (-44, 0)], [(-34, 60), (-26, 60), (-30, 2), (-35, 2)],
            [(28, 60), (38, 60), (36, 0), (30, 0)], [(40, 60), (47, 60), (48, 2), (42, 2)]]
    for k, lg in enumerate(legs):
        s.p(path(P(lg)), body_sh if k in (1, 3) else body_c)
    s.p(smooth_path(P([(-56, 80), (-50, 96), (-20, 100), (20, 98), (44, 98), (54, 86), (50, 60), (20, 56), (-20, 56),
                       (-48, 62)])), body_c)
    mo(s, "tail")
    s.p(smooth_path(P([(-54, 94), (-66, 80), (-68, 50), (-62, 40), (-58, 60), (-54, 80)])), c["mane"])
    mc(s)
    if grazing:
        neck = [(40, 96), (56, 98), (74, 60), (80, 30), (70, 26), (58, 56), (40, 76)]
        head = [(66, 34), (82, 34), (92, 10), (84, 4), (70, 14)]
        mane = [(40, 98), (56, 100), (76, 62), (70, 60), (52, 92)]
    else:
        neck = [(36, 92), (52, 100), (66, 126), (70, 140), (58, 142), (46, 118), (32, 86)]
        head = [(56, 140), (70, 146), (92, 126), (88, 118), (66, 128)]
        mane = [(34, 94), (48, 102), (60, 140), (54, 142), (42, 114)]
    s.p(smooth_path(P(neck)), body_c)
    s.p(smooth_path(P(head)), body_sh)
    s.p(path(P(mane)), c["mane"])
    if rider:
        s.p(path(P([(-18, 96), (16, 96), (14, 110), (-16, 110)])), c["mane"])  # saddle blanket
        s.p(smooth_path(P([(-24, 104), (22, 104), (14, 150), (-12, 150)])), c["poncho"])  # the red poncho
        s.p(path(P([(-24, 104), (-4, 104), (-6, 150), (-12, 150)])), c["poncho_sh"])
        s.p(path(P([(-4, 104), (4, 104), (6, 70), (0, 70)])), c["mane"])  # leg
        s.circle(*P([(1, 158)])[0], 7 * u, c["skin"])
        s.p(path(P([(-14, 162), (16, 162), (16, 165), (8, 165), (7, 176), (-5, 176), (-6, 165), (-14, 165)])), c["hat"])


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


def foreground(s, c, H):
    top = [(-20, 776), (400, 774), (800, 780), (1200, 772), (1640, 778)]
    s.p(smooth_path(top, close=False) + f" L1640,{H + 10} L-20,{H + 10} Z", c["paramo"])
    s.p(smooth_path([(-20, 850), (500, 840), (1000, 856), (1640, 846)], close=False) + f" L1640,{H + 10} L-20,{H + 10} Z",
        c["paramo2"])
    # a wet seep: a small stream meandering to the lagoon (ref-4)
    s.p(smooth_path([(560, 1030), (600, 960), (660, 900), (700, 850), (720, 800), (740, 776), (752, 776), (736, 804),
                     (716, 856), (684, 906), (628, 962), (596, 1030)]), s.vgrad([(0, c["water_top"]),
                                                                                 (1, c["water_bot"])], 776, 1030))
    r = random.Random(64)
    items = []
    # c3: the paramo in a few loose clumps with calm golden grass between (audit severity 1: 46 items edge to edge
    # broke the calm foot and read as one stamp); clusters at the frame edges and by the far shore
    clusters = [(60, 900, 150, 7), (330, 800, 70, 3), (960, 796, 80, 3), (1470, 900, 170, 7), (1560, 800, 60, 2)]
    for (cx, cy, rad, n) in clusters:
        for _ in range(60):
            if sum(1 for it in items if it[3] == cx) >= n:
                break
            x = cx + r.gauss(0, rad * 0.6)
            y = cy + r.gauss(0, rad * 0.35)
            if y < 786 or y > H + 20:
                continue
            if y > 896 * H / 1025 and 220 < x < 1380:
                continue  # STYLE 3: the calm foot under the app's plan line
            if 1100 < x < 1300 and 790 < y < 905:
                continue  # room for the rider
            if 230 < x < 470 and 800 < y < 860:
                continue
            h = (18 + (y - 776) * 0.36) * r.uniform(0.7, 1.25)
            if any(abs(x - x2) < (h + h2) * 0.45 and abs(y - y2) < (h + h2) * 0.25 for y2, x2, h2, _ in items):
                continue
            items.append((y, x, h, cx))
    nflower = 0
    for y, x, h, _ in sorted(items):
        u = r.random()
        if u < 0.66:
            ichu(s, x, y, h, c, r)
        elif u < 0.84:
            # only the two biggest flowering shrubs carry the orange heads (dots on every bush read as lollipops)
            fl = h > 60 and nflower < 2
            nflower += fl
            chuquiragua(s, x, y, h * 1.1, c, r, flowers=fl)
        elif u < 0.92 and h > 34:
            lupine(s, x, y, h * 0.8, c)
        else:
            s.p(smooth_path([(x - h * 0.6, y), (x - h * 0.4, y - h * 0.3), (x + h * 0.4, y - h * 0.32), (x + h * 0.6, y)]),
                c["paramo3"])
    return
    for _ in range(1200):
        x = r.uniform(-10, 1650)
        y = r.uniform(784, H + 24)
        if y > 896 * H / 1025 and 220 < x < 1380:
            continue  # STYLE 3: the calm foot under the app's plan line
        if 1100 < x < 1300 and 790 < y < 905:
            continue  # room for the rider
        if 230 < x < 470 and 800 < y < 860:
            continue  # room for the grazing horses (a nearer tuft drawn before them sat behind their legs)
        h = 18 + (y - 776) * 0.36
        if any(abs(x - x2) < (h + h2) * 0.5 and abs(y - y2) < (h + h2) * 0.28 for y2, x2, h2 in items):
            continue
        items.append((y, x, h))
        if len(items) >= 46:
            break
    for y, x, h in sorted(items):
        u = r.random()
        if u < 0.62:
            ichu(s, x, y, h, c, r)
        elif u < 0.8:
            chuquiragua(s, x, y, h * 1.1, c, r)
        elif u < 0.88 and h > 34:
            lupine(s, x, y, h * 0.8, c)
        else:
            s.p(smooth_path([(x - h * 0.6, y), (x - h * 0.4, y - h * 0.3), (x + h * 0.4, y - h * 0.32), (x + h * 0.6, y)]),
                c["paramo3"])


def build(mode, W, H):
    P, c = inks(mode)
    s = Svg(W, H)
    g.sky(s, P, horizon=760)
    if c["moon"]:
        mx, my = c["moon"]
        mo(s, "stars")
        stars(s, random.Random(31), 140, 520, avoid=lambda x, y: math.hypot(x - mx, y - my) < 80 or y > crest(x) - 6
              or (g.in_title(x, y, W, H) and int(x * 7 + y * 13) % 5 < 3))
        mc(s)
        g.moon(s, P, mx, my, r=40, crescent=False)
    else:
        mo(s, "clouds")
        cloud_mass(s, 1350, 170, 220, 30, 12, c["cloud"], c["cloud_sh"], light=-1)
        mc(s)
        condor(s, 1210, 120, 58, c)
    m0 = s.mark()
    cone(s, c)
    cone_svg = s.since(m0)
    # (c1 drafts: a cloud belt on the right flank and a crater plume both read as floating lenses; dropped)
    # c1 polish: the ref-1 cumulus belt at the base of the ice on the right (west) flank, as galib.belt -- two
    # billowed tiers run off the right edge, the body filled down behind the shrub ridge so nothing floats; its
    # left end tucks into the ice foot under the summit
    if not c["moon"]:
        # (c1 polish draft: a filled body under the belt read as a fog slab; the belt floats on the flank as in
        # ref-1, its undersides shaped by cloud_mass)
        g.belt(s, P, 462, x0=1000, x1=1720, h=38, seed=17, light=-1, fill_to=None, name="flank-belt")
    if c["lamp"]:
        # Refugio Jose Rivas (4,864 m) lit on the north face, and climbers' headlamps leaving for the summit
        mo(s, "headlamps")
        rx, ry = SX - 30, 500
        g.glow(s, rx, ry, 16, c["lamp"], 0.4, steps=2)
        s.rect(rx - 5, ry - 4, 10, 6, c["lamp"])
        for k, (hx, hy) in enumerate([(SX - 22, 470), (SX - 34, 448), (SX - 18, 430)]):
            s.circle(hx, hy, 1.8, "#fff2c0")
        mc(s)
    ridge(s, c)
    far_shore(s, c)
    lagoon(s, c, cone_svg)
    foreground(s, c, H)
    # wild horses grazing by the lagoon, and a chagra rider in his red poncho (sizes: ~45 px at 30 m, drawn larger)
    horse(s, 300, 830, 52, c, facing=1, grazing=True)
    horse(s, 400, 838, 56, c, facing=-1, pale=True)
    horse(s, 1200, 900, 92, c, facing=-1, rider=True)
    if c["lamp"]:
        mo(s, "windows")
        g.glow(s, 421, 704, 18, c["lamp"], 0.35, steps=2)
        s.rect(417, 700, 8, 8, c["lamp"])
        mc(s)
    return s.text()


def render():
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT first")
    hours = (sys.argv[1],) if len(sys.argv) > 1 else ("noon", "night", "dawn")
    g.render_set(build, PEAK, hours=hours, wall_mode="noon" if len(hours) > 1 else None,
                 out=os.environ["GA_OUT"], layers=True)


if __name__ == "__main__":
    render()
