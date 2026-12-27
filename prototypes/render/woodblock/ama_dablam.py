"""Ama Dablam from Tengboche, as a shin-hanga print (after Hiroshi Yoshida's Himalaya series).

Run: nice uv run -q --with numpy --with pillow python prototypes/render/woodblock/ama_dablam.py
Writes ama-dablam-h12.00-app.png (noon), ama-dablam-h21.00-app.png (moonlit night) and
wallpaper/ama-dablam.png (alpenglow at dusk) into the night folder.

Layers (peak data, 1600x900 frame): 1 = Lhotse-Nuptse wall far left; 2 = Ama Dablam (summit 760, 235) with
its long stepped left arm; 3 = the near spur across the Imja gorge, rising steeply to the right edge (ref-1).
Snow covers the central face and the summit tooth; the left arm is grey granite with snow in its gullies;
the Dablam (the hanging glacier) bulges under the summit (references/ama-dablam/notes.md). The near ground is
the Tengboche meadow with a whitewashed chorten, prayer flags and a lodge with a tin roof.
"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import woodblock as wb  # noqa: E402

D = wb.load_peak("ama-dablam")
L1, L2, L3 = (np.array(D["layers"][i]["ridge"], dtype=float) for i in (1, 2, 3))
# the near spur is lowered toward the gorge floor (y 700) by a fifth, so more of Ama Dablam's face shows:
# a poster liberty in favour of the focal peak (the spur still rises to the right as in ref-1)
L3 = 700 - (700 - L3) * 0.45  # c7 (lead review c6: the olive spur buried the base): lowered further
XS = np.arange(401) * 4.0
SX, SY = 760.0, 235.0

PAL = {
    "noon": dict(sky0="#1c2c74", sky1="#c3d5ea", far="#d9e2f0", far2="#aebcd8", farkey="#8396bf",
                 snow="#fbfbf6", snowsh="#a9b9dc", snowsh2="#7d90c0", rock="#8c8a94", rock2="#6c6a78", rocklt="#b4b2b8",
                 ice="#e6f0f6", icesh="#9fb6d6", key="#4c5888",
                 spur="#8a7048", spur2="#34392a", spurkey="#2e2a22", scrub="#4a4630",
                 forest="#2c3a30", meadow="#b8955a", meadow2="#8f7044", wall="#e9e4d6", wallsh="#b8b2a4",
                 roof="#3f7a5a", stone="#7a7066", gold="#d7a640", lamp="#2a2a30",
                 cloud="#ffffff", cloudsh2="#a9b7d0",
                 flags=["#2f6fb8", "#f4f1e6", "#c8402e", "#3f8a4c", "#e6b93a"], pole="#3a2e24"),
    "night": dict(sky0="#070b26", sky1="#2e4078", far="#4a5a90", far2="#34447a", farkey="#2a3866",
                  snow="#d8e0f2", snowsh="#7c8ec0", snowsh2="#5a6ca0", rock="#3c4470", rock2="#2c3460", rocklt="#5a6694",
                  ice="#c4d2ec", icesh="#6f84b8", key="#26315c",
                  spur="#1c2038", spur2="#11142a", spurkey="#080a18", scrub="#161a30",
                  forest="#0e1224", meadow="#2e3352", meadow2="#22263f", wall="#9aa2c4", wallsh="#6a7298",
                  roof="#263a48", stone="#2a2e48", gold="#8a7a50", lamp="#0a0b16",
                  cloud="#5a6c9e", cloudsh2="#33427a",
                  flags=["#2a3e78", "#8a90b4", "#5a3050", "#2a4a58", "#6a6050"], pole="#0a0b16"),
    "dusk": dict(sky0="#2a2c6a", sky1="#f2b48e", far="#c8a8c0", far2="#9a88ac", farkey="#7c6a96",
                 snow="#ffd9c4", snowsh="#a796c4", snowsh2="#7e74a8", rock="#9a7a86", rock2="#6e5a74", rocklt="#c69a94",
                 ice="#ffe6d6", icesh="#a89ac4", key="#5a4a78",
                 spur="#5a4436", spur2="#30282a", spurkey="#1c1618", scrub="#3c3028",
                 forest="#22242c", meadow="#a8784e", meadow2="#7a5636", wall="#f0dccc", wallsh="#b49aa0",
                 roof="#3a6650", stone="#6a5a5a", gold="#d79a40", lamp="#24202a",
                 cloud="#fbd5c2", cloudsh2="#a97f9c",
                 flags=["#2f5aa0", "#f1e2d0", "#c0402e", "#3a7a50", "#e0a43a"], pole="#1c1618"),
}


def pts(r, x0=-20, x1=1620):
    return [(x, float(np.interp(x, XS, r))) for x in np.arange(x0, x1 + 0.1, 4.0)]


def zig(p0, p1, n, amp, rng, bow=0.5):
    """A ragged arete from p0 to p1: alternating kinks, largest mid-way, never a ruled line."""
    out = [p0]
    for k in range(1, n):
        t = k / n
        out.append((p0[0] + (p1[0] - p0[0]) * t + (1 if k % 2 else -1) * rng.uniform(0.3, 1.0) * amp * math.sin(t * math.pi) ** bow,
                    p0[1] + (p1[1] - p0[1]) * t))
    out.append(p1)
    return out


def snow_line(rng):
    """Lower edge of the snow on Ama Dablam (frame y per sample): deep on the central face under the summit
    (down to the Dablam apron), shallow on the rocky left arm with rounded gully lobes of uneven length."""
    r = L2
    d = np.zeros(401)
    # central face: snow reaches far down (cosine bump centred a little left of the summit)
    c = 0.5 + 0.5 * np.cos(np.pi * np.clip(np.abs(XS - 735) / 230, 0, 1))
    d += c * 300
    # left arm: a thin cap with a few broad, shallow lobes where snow fills the gullies
    x = 300.0 + rng.uniform(0, 30)
    while x < 640:
        L = rng.uniform(6, 26)
        w = rng.uniform(26, 44) + L * 0.4
        d = np.maximum(d, 16 + L * (0.5 + 0.5 * np.cos(np.pi * np.clip(np.abs(XS - x) / w, 0, 1))))
        x += rng.uniform(50, 110)
    d = np.maximum(d, 14 + 6 * np.sin(XS / 37.0))
    low = r + d
    return np.minimum(low, 560 + 10 * np.sin(XS / 41.0))


def draw(v, mode):
    p = PAL[mode]
    fw = v.W / v.s
    full = np.ones((v.H, v.W), dtype=np.float32)
    rng = np.random.default_rng(3)
    # --- sky ---------------------------------------------------------------------------------
    v.bokashi(full, p["sky0"], v.fy0, p["sky1"], 620, gamma=0.75)
    if mode == "night":
        mx, my = v.fx0 + fw * 0.2, max(150.0, v.fy0 + 80)  # moon on the left: the lit (west) faces face it
        v.radial(full, "#5468a6", mx, my, 20, 190, alpha=0.5)
        sr = np.random.default_rng(5)
        stars = [(sr.uniform(v.fx0, v.fx0 + fw), sr.uniform(v.fy0, 470)) for _ in range(170)]
        sky_top = np.minimum(np.minimum(L1, L2), L3)
        stars = [s for s in stars if math.hypot(s[0] - mx, s[1] - my) > 80 and s[1] < np.interp(s[0], XS, sky_top) - 14]
        v.dots(stars[:110], "#e9ecf8", 0.8, alpha=0.8)
        v.dots(stars[110:], "#f2f2fa", 1.3, alpha=0.95)
        v.fill(v.ellipse_mask([(mx, my, 24, 24)]), "#f6efcf")
    if mode == "dusk":
        v.radial(full, "#ffcf9e", v.fx0 + fw * 0.05, 600, 40, 520, alpha=0.35)
    if mode != "night":
        wb.flat_bank(v, v.fx0 + fw * 0.2, max(170, v.fy0 + 95), 240, 38, 611, p["cloud"], wb.mix(p["cloud"], p["cloudsh2"], 0.45), p["cloudsh2"], tiers=2)
    # --- far: the Lhotse-Nuptse wall, pale and fluted ----------------------------------------
    m1 = v.mask([pts(L1) + [(1620, 900), (-20, 900)]])
    v.bokashi(m1, p["far"], 370, p["far2"], 560)
    fr = np.random.default_rng(8)
    fl = []
    x = -10.0
    while x < 560:
        y0 = float(np.interp(x, XS, L1)) + fr.uniform(4, 10)
        L = fr.uniform(20, 70)
        fl.append([(x, y0), (x - L * 0.15, y0 + L)])
        x += fr.uniform(14, 34)
    v.keyline(fl, p["farkey"], 0.8, var=0.4, seed=9, alpha=0.45, many=True)
    v.keyline(pts(L1, -20, 700), p["farkey"], 0.9, seed=4)
    # --- Ama Dablam ------------------------------------------------------------------------------
    m2 = v.mask([pts(L2) + [(1620, 900), (-20, 900)]])
    v.bokashi(m2, p["rock"], 260, p["rock2"], 600)
    # the left arm's towers: lit granite facets of uneven width between two ragged edges (light from the
    # left), printed before the snow so the snow block covers their tops
    fr_ = np.random.default_rng(31)
    facets = []
    for tx, tw, tl in ((536.0, 86, 250),):  # c9: one broad lit face on the main tower, not five strips
        ty = float(np.interp(tx, XS, L2)) - 10
        lean = fr_.uniform(-50, -20)
        # c9 (thumbnail review: 8-step zigzags read as pale wriggling worms): 3 straight steps, small offsets,
        # and run each plane down behind the near spur so no flat end floats mid-face
        tl += 240
        a = zig((tx, ty), (tx + lean, ty + tl), 3, 4, fr_)
        b = zig((tx + tw, ty), (tx + lean + tw * 0.4, ty + tl), 3, 4, fr_)
        facets.append(a + b[::-1])
    # c11: the lit face faded out at 640 and its straight sides ran down to the spur as a pale beam (worst at
    # night); fade it into the rock by mid-height so it reads as the tower's lit face, not a spotlight
    v.bokashi(v.mask(facets) * m2, p["rocklt"], 300, p["rock"], 500, gamma=1.3, alpha=0.5 if mode != "night" else 0.0)
    low = snow_line(np.random.default_rng(14))
    snow_poly = [(x, float(np.interp(x, XS, L2)) - 2) for x in np.arange(-20, 1620.1, 4.0)] + \
                [(x, float(np.interp(x, XS, low))) for x in np.arange(1620, -20.1, -4.0)]
    ms = v.mask([snow_poly]) * m2
    v.bokashi(ms, p["snow"], 240, p["snowsh"], 640, gamma=1.6)
    # the shaded east face right of the summit's ragged south-west ridge
    sr = np.random.default_rng(21)
    spine = zig((SX + 2, SY + 4), (980, 620), 22, 14, sr, bow=0.3)
    v.bokashi(m2 * v.mask([spine + [(1620, 620), (1620, SY - 40), (SX, SY - 40)]]), p["snowsh"], SY, p["snowsh2"], 600, alpha=0.8)
    # rock islands on the snow face: single, offset, angular outcrops (never paired, never stripes)
    ir = np.random.default_rng(41)
    isl = []
    for (cx, cy, s) in ():  # none: at this framing a lone outcrop read as a floating slab
        n = 6
        a0 = ir.uniform(0, 1)
        isl.append([(cx + s * ir.uniform(0.6, 1.2) * math.cos(a0 + k * 2 * math.pi / n),
                     cy + s * 0.7 * ir.uniform(0.6, 1.2) * math.sin(a0 + k * 2 * math.pi / n)) for k in range(n)])
    if isl:
        v.fill(v.mask(isl) * ms, p["rock2"], alpha=0.75)
    # the Dablam: the hanging glacier, an ice shelf seated in the face under the summit. Its top is the face
    # snow itself (no outline); its front is a broken blue ice cliff of stepped seracs whose height tapers to
    # nothing at both ends, and it casts a shadow down the face below (lead review c4: not a floating disc)
    gx, gy = SX - 10, 352.0
    gr0 = np.random.default_rng(42)
    lipx = np.arange(gx - 74, gx + 62.1, 4.0)
    lipy, toph = [], []
    for x in lipx:
        u = (x - (gx - 74)) / 136.0
        lipy.append(gy + 8 * (u - 0.5) + 2.0 * math.sin(x / 13.0) + gr0.uniform(-1.0, 1.0))
        toph.append((3 + 8 * math.sin(math.pi * u) ** 0.8) * (0.6 + 0.8 * gr0.random()))
    # cliff front, broken: each serac its own height, tops slanting into each other (no crenellations)
    top = [(x + gr0.uniform(-1.5, 1.5), y - toph[i]) for i, (x, y) in enumerate(zip(lipx, lipy))]
    cliff = top + [(x, y) for x, y in zip(lipx[::-1], lipy[::-1])]
    mcl = v.mask([cliff]) * ms
    # c8 (lead review c7: the white shelf still read as a floating lens/saucer): the Dablam is dropped; the
    # summit face stays one calm snow plane with flutes (alpha 0 keeps the seeded draws for the rest)
    v.bokashi(mcl, p["icesh"], gy - 12, p["snowsh2"], gy + 6, alpha=0.0)
    # its shadow on the face below, deepest under the middle, broken at the lower edge
    shy = [y + 3 + 22 * math.sin(math.pi * (x - (gx - 74)) / 136.0) ** 1.3 * (0.7 + 0.3 * gr0.random()) for x, y in zip(lipx, lipy)]
    shadow = [(x, y) for x, y in zip(lipx, lipy)] + [(x, y) for x, y in zip(lipx[::-1], shy[::-1])]
    v.bokashi(v.mask([shadow]) * ms, p["snowsh"], gy, p["snow"], gy + 30, alpha=0.0)
    # seracs: a few vertical cuts in the cliff front, uneven spacing
    cuts = [[(x, y - toph[i] + 2), (x + 0.6, y - 1)] for i, (x, y) in enumerate(zip(lipx, lipy)) if i % 4 == 1 and toph[i] > 7]
    v.keyline(cuts, p["snowsh2"], 0.9, seed=44, alpha=0.0, many=True)
    # ice flutes on the summit tooth: short strokes down the fall line
    fr2 = np.random.default_rng(51)
    fls = []
    x = SX - 70
    while x < SX + 110:
        y0 = float(np.interp(x, XS, L2)) + fr2.uniform(5, 12)
        L = fr2.uniform(18, 70)
        fls.append([(x, y0), (x + fr2.uniform(-6, 6), y0 + L * 0.5), (x + fr2.uniform(-10, 10), y0 + L)])
        x += fr2.uniform(9, 26)
    v.keyline(fls, p["snowsh"], 0.8, var=0.4, seed=52, alpha=0.6, many=True)
    # flutes on the shaded wall right of the summit (the east ridge and the peaks beyond), so the detail
    # stays even across the range
    fr4 = np.random.default_rng(53)
    fl4 = []
    x = 900.0
    while x < 1620:
        y0 = float(np.interp(x, XS, L2)) + fr4.uniform(6, 14)
        L = fr4.uniform(24, 90)
        fl4.append([(x, y0), (x + fr4.uniform(-8, 4), y0 + L * 0.5), (x + fr4.uniform(-14, 6), y0 + L)])
        x += fr4.uniform(14, 36)
    v.keyline(fl4, p["snowsh2"], 0.85, var=0.4, seed=54, alpha=0.45, many=True)
    v.keyline(pts(L2, -20, 1620), p["key"], 1.1, seed=1)
    # --- the near spur across the gorge (layer 3): brown-olive grass and scrub, dark at its foot -------
    m3 = v.mask([pts(L3) + [(1620, 900), (-20, 900)]])
    v.bokashi(m3, p["spur"], float(np.min(L3)) - 10, p["spur2"], 780)  # c7: lit crest after lowering
    # its own shade: the gully faces turned from the sun, ragged edges
    gr = np.random.default_rng(61)
    for gx0 in (330, 640, 1150, 1300, 1450):
        gy0 = float(np.interp(gx0, XS, L3)) + 10
        a = zig((gx0, gy0), (gx0 - 120, 760), 9, 16, gr)
        b = zig((gx0 - 10, gy0 + 30), (gx0 - 210, 760), 9, 16, gr)
        v.fill(m3 * v.mask([a + b[::-1]]), p["spur2"], alpha=0.6)
    # juniper scrub: small dark crowns of varied size scattered on the spur
    sc = []
    for _ in range(80):
        x = gr.uniform(-20, 1620)
        y = float(np.interp(x, XS, L3)) + gr.uniform(30, 420)
        r = gr.uniform(2.5, 6)
        sc.append((x, y, r * 1.4, r))
    v.fill(v.ellipse_mask(sc) * m3, p["scrub"], alpha=0.75)
    v.keyline(pts(L3), p["spurkey"], 1.2, seed=2)
    # (c7: a second, nearer dark ridge was tried to break the spur; it darkened the lower third: left out)
    # --- valley cloud in the gorge between the spur and the meadow -------------------------------
    # (no valley cloud: pasted on the dark spur it read as floating)
    # --- the Tengboche meadow -------------------------------------------------------------------
    mr = np.random.default_rng(71)
    edge = []
    for x in np.arange(v.fx0 - 30, v.fx0 + fw + 30.1, 12.0):
        t = (x - v.fx0) / fw
        edge.append((x, 772 - 18 * t + 6 * math.sin(x / 70.0) + mr.uniform(-1.5, 1.5)))
    mm = v.mask([edge + [(v.fx0 + fw + 30, 905), (v.fx0 - 30, 905)]])
    v.bokashi(mm, p["meadow"], 760, p["meadow2"], 880)
    # a dark fir and rhododendron fringe along the meadow's lip, crowns of varied size
    fr3 = []
    for x in np.arange(v.fx0 + fw * 0.55, v.fx0 + fw + 30, 9.0):
        y = float(np.interp(x, [e[0] for e in edge], [e[1] for e in edge]))
        r = mr.uniform(5, 11)
        fr3.append((x + mr.uniform(-3, 3), y - r * 0.4, r, r * 0.8))
    v.fill(v.ellipse_mask(fr3) * v.mask([[(v.fx0 - 40, 600), (v.fx0 + fw + 40, 600), (v.fx0 + fw + 40, 905), (v.fx0 - 40, 905)]]),
           p["forest"], alpha=0.95)
    # grass tufts on the meadow
    tufts = []
    for _ in range(70):
        x = mr.uniform(v.fx0, v.fx0 + fw)
        y = float(np.interp(x, [e[0] for e in edge], [e[1] for e in edge])) + mr.uniform(16, 120)
        tufts.append([(x, y), (x - 2, y - mr.uniform(4, 8))])
        tufts.append([(x + 2, y), (x + 3, y - mr.uniform(4, 7))])
    v.keyline(tufts, p["meadow2"], 0.9, var=0.3, seed=72, alpha=0.8, many=True)
    v.keyline(edge, p["spurkey"], 1.0, seed=73, alpha=0.7)

    def ground(x):
        return float(np.interp(x, [e[0] for e in edge], [e[1] for e in edge]))
    # the chorten: whitewashed dome on a square plinth, gilded spire (about 8 m: same scale as the lodge)
    kx = v.fx0 + fw * 0.17
    ky = ground(kx) + 34
    s = 1.0
    v.fill(v.mask([[(kx - 34, ky), (kx + 34, ky), (kx + 34, ky - 14), (kx - 34, ky - 14)]]), p["wall"])
    v.fill(v.mask([[(kx + 10, ky), (kx + 34, ky), (kx + 34, ky - 14), (kx + 10, ky - 14)]]), p["wallsh"])
    v.fill(v.mask([[(kx - 26, ky - 14), (kx + 26, ky - 14), (kx + 26, ky - 22), (kx - 26, ky - 22)]]), p["wall"])
    dome = v.ellipse_mask([(kx, ky - 22, 22, 20)]) * v.mask([[(kx - 30, ky - 50), (kx + 30, ky - 50), (kx + 30, ky - 22), (kx - 30, ky - 22)]])
    v.bokashi(dome, p["wall"], ky - 42, p["wallsh"], ky - 22)
    v.fill(v.mask([[(kx - 7, ky - 40), (kx + 7, ky - 40), (kx + 7, ky - 50), (kx - 7, ky - 50)]]), p["wallsh"])
    spire = [(kx - 5, ky - 50), (kx + 5, ky - 50), (kx + 1.5, ky - 82), (kx - 1.5, ky - 82)]
    v.fill(v.mask([spire]), p["gold"])
    for k in range(5):
        yy = ky - 55 - k * 5.5
        v.keyline([(kx - 5 + k * 0.6, yy), (kx + 5 - k * 0.6, yy)], p["stone"], 0.8, seed=80 + k, alpha=0.7)
    v.keyline([(kx - 34, ky), (kx - 34, ky - 14), (kx + 34, ky - 14), (kx + 34, ky)], p["stone"], 0.9, seed=79, alpha=0.7)
    # prayer flags from the spire to a pole on the meadow and off the left edge
    pole = (kx + fw * 0.2, ground(kx + fw * 0.2) + 20)
    v.keyline([pole, (pole[0], pole[1] - 120)], p["pole"], 1.5, seed=90)
    flagrng = np.random.default_rng(91)
    for (x0, y0, x1, y1, sag) in ((kx, ky - 82, pole[0], pole[1] - 118, 26), (kx, ky - 80, v.fx0 - 30, ky - 40, 14)):
        n = int(math.hypot(x1 - x0, y1 - y0) / 10)
        line = [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)) for t in np.linspace(0, 1, 30)]
        v.keyline(line, p["pole"], 0.7, var=0.1, seed=92)
        for k in range(1, n):
            t = k / n
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)
            h = flagrng.uniform(7, 9)
            swy = flagrng.uniform(-1.5, 2.5)
            v.fill(v.mask([[(x - 3, y), (x + 3, y), (x + 3 + swy, y + h), (x - 3 + swy, y + h)]]), p["flags"][k % 5], alpha=0.95)
    # a stone lodge with a green tin roof on the meadow's right (two storeys ~6 m: one scale with the chorten)
    lx = v.fx0 + fw * 0.8
    ly = ground(lx) + 40
    w, h = 78, 44
    v.fill(v.mask([[(lx - w / 2, ly), (lx + w / 2, ly), (lx + w / 2, ly - h), (lx - w / 2, ly - h)]]), p["wall"])
    v.fill(v.mask([[(lx + w * 0.18, ly), (lx + w / 2, ly), (lx + w / 2, ly - h), (lx + w * 0.18, ly - h)]]), p["wallsh"])
    v.fill(v.mask([[(lx - w / 2 - 6, ly - h), (lx + w / 2 + 6, ly - h), (lx + w / 2 - 4, ly - h - 18), (lx - w / 2 + 4, ly - h - 18)]]), p["roof"])
    win = "#ffc46a" if mode == "night" else p["lamp"]
    wins = []
    for (wx, wy) in ((-26, -32), (-8, -32), (10, -32), (-26, -14), (10, -14)):
        wins.append([(lx + wx, ly + wy), (lx + wx + 8, ly + wy), (lx + wx + 8, ly + wy + 9), (lx + wx, ly + wy + 9)])
    v.fill(v.mask(wins), win)
    v.fill(v.mask([[(lx - 6, ly), (lx + 2, ly), (lx + 2, ly - 16), (lx - 6, ly - 16)]]), p["lamp"])
    v.keyline([(lx - w / 2, ly), (lx - w / 2, ly - h), (lx + w / 2, ly - h), (lx + w / 2, ly)], p["stone"], 0.9, seed=95, alpha=0.7)
    if mode == "night":
        v.radial(v.ellipse_mask([(lx - 8, ly - 22, 70, 40)]), "#ffcf7a", lx - 8, ly - 22, 4, 70, alpha=0.18)
        # butter lamps at the chorten's foot
        v.radial(v.ellipse_mask([(kx - 20, ky - 4, 26, 16)]), "#ffd27a", kx - 20, ky - 4, 2, 26, alpha=0.45)
        v.dots([(kx - 24, ky - 4), (kx - 17, ky - 3)], "#fff1c0", 1.4)
    v.paper(0.010 if mode != "night" else 0.007)


def main():
    out = os.environ.get("WB_OUT", wb.NIGHT)
    t0 = time.time()
    fw = 1250.0
    for mode, name in [("noon", "ama-dablam-h12.00-app.png"), ("night", "ama-dablam-h21.00-app.png")]:
        v = wb.View(1280, 820, SX - 0.5 * fw, 870 - fw * 820 / 1280, fw, ss=3, seed=7)
        draw(v, mode)
        print(v.save(os.path.join(out, name)), round(time.time() - t0, 1))
    v = wb.wall_view(SX - 0.52 * 1150, 870 - 1150 / 1.6, 1150, ss=2)
    draw(v, "dusk")
    print(v.save(os.path.join(out, "wallpaper", "ama-dablam.png")), round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
