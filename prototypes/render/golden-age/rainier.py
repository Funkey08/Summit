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
        snow="#d4daf6", snow_shade="#8890c6", rock="#3a3a70", rock_lit="#4e5088", rock2="#2a2a5a", far="#2e3266",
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
    marmot=dict(lit="#eeece4", mid="#c6c0b2", dark="#2e2a28", rump="#948a7c", tail="#9a6a40", white="#f8f6ee",
                deep="#3a3442"),
    deer=dict(lit="#b4946a", mid="#8a6c4c", dark="#4a3626", deep="#2e2a24"),
    bird=dict(body="#b8b6b0", wing="#26262c", flash="#f2f0ea"),
    walk=dict(lit="#c8a476", mid="#a48058", mid2="#b89062", gap="#5a4430", deep="#3a2c22"),
    hike=dict(trouser="#4a4a58", trouser2="#33333e", pack="#3e5a3a", skin="#e0a880", hat="#c8a060", deep="#2e3424"),
    coats=[("#c0442e", "#8a2c22"), ("#2e64a8", "#1e4478")],
    bank=dict(top="#8c9e48", body="#6e7a36", low="#566028", lit="#a2b458", wet="#3e4626"),
    ice=dict(crev="#b8c4e0", crev2="#94a2cc", ser="#fbfbf6", sers="#a8b6d8", rib="#5e5468", riblit="#a2969e"),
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


def build(mode, W, H):
    c = PAL[mode]
    KI = kit_inks(mode)
    s = Svg(W, H)
    WATER = 640.0
    s.rect(0, 0, W, WATER + 2, s.vgrad(c["sky"], 0, WATER))
    if mode == "night":
        moon = (1330, 130)
        stars(s, random.Random(29), 240, 420, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        __import__("galib").glow(s, *moon, 120, "#c9c3ef", 0.35)
        s.circle(*moon, 42, "#fbf3d6")
    lt = c["light"]
    mark = s.mark()

    # ---- far Tatoosh/Cascade ridges low behind the shore (layer 1)
    far = ridge_pts(PEAK["layers"][1]["ridge"], lambda y: 470 + (y - HZ) * 0.8, tol=3.0)
    s.p(path(far + [(1600, WATER + 2), (0, WATER + 2)]), c["far"])

    # ---- the dome (layer 2): snow over grey-purple andesite, glaciers tonguing down between rock cleavers
    raw = PEAK["layers"][2]["ridge"]
    pts = dome_pts(raw, 2.0)
    base = 600
    dd = path(pts + [(1910, base), (-40, base)])
    s.p(dd, c["rock"])
    dc = s.clip(dd)
    s.add(f'<g clip-path="url(#{dc})">')
    sx, sy = min(pts, key=lambda p: p[1])
    # snow above a ragged line: long glacier tongues (Nisqually, Wilson, Kautz) with rock ribs between
    r2 = random.Random(6)
    r3 = random.Random(4409)  # c4 b2: fin habits
    fins = []
    edge = []
    ribs = []
    x = 1610.0
    cf = crest_fn(dome_pts(raw, 0.5))
    # c7 (auditor set09: 'below the snow one flat mauve block'): as in ref-1 the glaciers (Nisqually, Wilson,
    # Kautz...) run in long wide tongues nearly down to the forest, with narrower rock cleavers between them that
    # rise as ridges into the snow; each tongue leans away from the summit and narrows to a blunt snout.
    while x >= -10:
        crest = cf(x)
        # c8 (lead: 'rows of teeth along the dome'): fewer, broader cleavers whose snow line sits at varied heights
        line = crest + 96 + 50 * max(0.0, 1 - abs(x - sx) / 600) + r2.uniform(-34, 46)
        tip = r2.uniform(10, 34) * (r2.uniform(0.3, 0.7) if r2.random() < 0.4 else 1.0)
        tpx, tpy = x - (x - sx) * tip / 900.0, line - tip
        # asymmetric shoulder: a long gentle rise on the shaded (left) side, a short steep drop on the lit side
        # c4 b2 (lead: the fins at y 300-420 read as a row of near-identical pyramids): each fin gets its own habit
        # from ref-1 (own rng so the tongues stay put): a pyramid, a notched double crest, a long low ramp, a
        # stepped crest, a blunt flat-topped buttress; widths vary 0.7-1.6x
        hab = r3.choice(("pyr", "notch", "ramp", "step", "flat"))
        wk = r3.uniform(0.7, 1.6)
        # and its own height: some fins sink to low knobs above the forest, some stand tall into the snow
        line += r3.choice((-28, -10, 0, 22, 48, 70))
        tpx, tpy = x - (x - sx) * tip / 900.0, line - tip
        fins.append((tpx, tpy, tip, wk, hab))
        edge.append((x + 8 * wk, line + 6))
        if hab == "pyr":
            edge.append((tpx + 2, tpy))
        elif hab == "notch":
            edge.append((tpx + 6 * wk, tpy + tip * 0.15))
            edge.append((tpx + 1, tpy + tip * 0.38))
            edge.append((tpx - 5 * wk, tpy - tip * 0.1))
        elif hab == "ramp":
            edge.append((tpx + 4, tpy + tip * 0.35))
            edge.append((x - 30 * wk, line - tip * 0.25))
        elif hab == "step":
            edge.append((tpx + 3, tpy))
            edge.append((tpx - 4 * wk, tpy + tip * 0.08))
            edge.append((tpx - 7 * wk, tpy + tip * 0.32))
            edge.append((x - 16 * wk, line - tip * 0.3))
        else:
            edge.append((tpx + 7 * wk, tpy + tip * 0.2))
            edge.append((tpx - 6 * wk, tpy + tip * 0.12))
        edge.append((x - 10 * wk, line - tip * 0.45))
        edge.append((x - 22 * wk - (12 if hab == "ramp" else 0), line + 4))
        gap = r2.uniform(120, 250)
        fx = x - gap * r2.uniform(0.42, 0.58)
        floor = 508.0  # the forest wall's tops
        if r2.random() < 0.85 or abs(fx - sx) < 380:
            fw = r2.uniform(40, 64) * max(0.6, 1 - abs(fx - sx) / 1400) * r3.uniform(0.75, 1.45)
            depth = max(30.0, (floor - line) * r2.uniform(0.55, 1.05))
            lean = (fx - sx) * 0.12
            ribs.append((fx, fw, lean, line, tpx, tpy))
            # tapering tongue (wide where it leaves the snowfield, narrowing to a blunt snout; no parallel drip sides)
            edge += [(fx + fw, line + 2), (fx + fw * 0.62 + lean * 0.4, line + depth * 0.4),
                     (fx + fw * 0.3 + lean * 0.8, line + depth * 0.85), (fx + fw * 0.05 + lean, line + depth),
                     (fx - fw * 0.2 + lean * 0.85, line + depth * 0.92), (fx - fw * 0.55 + lean * 0.4, line + depth * 0.42),
                     (fx - fw, line + 3)]
        else:
            fw = r2.uniform(8, 15)
            edge += [(fx + fw, line), (fx, line - r2.uniform(17, 36)), (fx - fw, line + 1)]
        x -= gap
    # c3 polish (hero blockiness: the glacier tongues' sides were long straight edges): break each long side into
    # stepped shoulders (a midpoint pushed a few units across the edge), with its own rng so the tongues stay put
    rn = random.Random(808)
    dense = [edge[0]]
    for (xa, ya), (xb, yb) in zip(edge, edge[1:]):
        L = math.hypot(xb - xa, yb - ya)
        if L > 14 and min(ya, yb) > cf((xa + xb) / 2) + 60:
            nx, ny = -(yb - ya) / L, (xb - xa) / L
            for u in ((0.38, 0.66) if L > 26 else (0.5,)):
                o = rn.uniform(2.5, 6) * min(1.0, L / 30.0) * (1 if rn.random() < 0.5 else -1)
                dense.append((xa + (xb - xa) * u + nx * o, ya + (yb - ya) * u + ny * o))
        dense.append((xb, yb))
    edge = dense
    snow = path([(1620, -10)] + edge + [(-20, -10)])
    # lit faces of the rock cleavers between the tongues (light from the right): each cleaver's right half is a paler
    # rock from its crest line to the next tongue, kinked once, so the rock reads as ridges, not one flat block
    rl = random.Random(14)
    for (ax_, aw, al, ay_, _, _), (bx_, bw, bl, by_, tx_, ty_) in zip(ribs, ribs[1:]):
        cx = ((ax_ - aw) + (bx_ + bw)) / 2.0
        if ax_ - cx > 360:
            continue
        cl = (cx - sx) * 0.13
        mid = (cx + cl * 0.5 + rl.uniform(-6, 6), ay_ + (520 - ay_) * 0.5)
        s.p(path([(tx_ + 3, ty_ + 6), (ax_ + aw * 0.3, ay_), (ax_ + al, 520), (cx + cl, 520), mid, (cx, ay_ + 4)]),
            c["rock_lit"])
        # g-details-b-rainier: the cleaver's own grain (ref-1): gullies fanning down from the fin's apex along the
        # fall line (tapering, kinked, of unequal length), one rusty andesite band across the face, and a few short
        # lava ledges tilted with the flow (dark on the lit face, pale on the shaded face)
        # (c3: a rusty andesite lens across the face read as a pasted oval sticker; dropped)
        # c3 polish: a lithographic crayon grain on both faces of the fin (short lenses along the fall line, one
        # value step from the face they lie on), leaning down-left on the shaded face, down-right on the lit face
        for side, ink in ((-1, c["rock2"]), (1, c["rock"])):
            xa = cx + (-70 if side < 0 else 0)
            kp.turf_texture(s, xa, xa + 70, ay_ + 10, 520, ink, int(cx) * 3 + side, slope=1.5 * side, n=14,
                            ln=(7, 15), th=(1.5, 2.3), grow=1.4)
        for j in range(rl.randint(2, 3)):
            off = rl.uniform(-1, 1)
            gx0 = tx_ + off * 10
            gy0 = ty_ + rl.uniform(14, 40)
            gl = rl.uniform(0.45, 0.95) * (520 - gy0)
            fan = off * rl.uniform(30, 60) + (gx0 - sx) * 0.06
            kink = rl.uniform(-6, 6)
            kr.rib(s, [(gx0 + fan * t + kink * math.sin(t * 3.1), gy0 + gl * t) for t in (0, 0.2, 0.4, 0.6, 0.8, 1.0)],
                   rl.uniform(1.6, 2.6), rl.uniform(5, 9), c["rock2"], 300 + j + int(cx))
        for j in range(rl.randint(1, 2)):
            ly_ = ay_ + rl.uniform(30, 100)
            lx_ = cx + rl.uniform(-40, 30)
            ll = rl.uniform(12, 34)
            dd = rl.uniform(0.08, 0.3) * (1 if lx_ > sx else -1)
            ink = c["rock2"] if lx_ > cx - 10 else c["rock_lit"]
            s.p(path([(lx_, ly_), (lx_ + ll * 0.5, ly_ + dd * ll * 0.5 - 1.5), (lx_ + ll, ly_ + dd * ll),
                      (lx_ + ll * 0.55, ly_ + dd * ll * 0.55 + 2.6)]), ink)
    # c4 b2 polish: each fin's own lava bedding (ref-1: the cleavers are layered andesite flows): two or three short
    # tilted ledges under its crest, dark on the rock, of unequal length, cut by the snow drawn next
    lz = random.Random(5150)
    for (fx_, fy_, ftip, fwk, fhab) in fins:
        for j in range(lz.randint(2, 3)):
            ly_ = fy_ + ftip * 0.35 + j * lz.uniform(9, 16) + 4
            lx_ = fx_ + lz.uniform(-14, 6) * fwk
            ll = lz.uniform(10, 26) * fwk
            dd = lz.uniform(0.1, 0.3) * (1 if fx_ > sx else -1)
            s.p(path([(lx_, ly_), (lx_ + ll * 0.5, ly_ + dd * ll * 0.5 - 1.4), (lx_ + ll, ly_ + dd * ll),
                      (lx_ + ll * 0.5, ly_ + dd * ll * 0.5 + 1.8)]), c["rock2"])
    s.p(snow, c["snow"])
    sc = s.clip(snow)
    s.add(f'<g clip-path="url(#{sc})">')
    # c5 (lead fault: a ruler-straight vertical light/shade cut from the summit): the west flank's shade is bounded
    # by a curving, stepped glacier edge that falls down-left from the crown (as the ridges and lobes in ref-1), and
    # three cleaver shadows lean down-right on the lit side, each widening as it falls.
    rs = random.Random(12)
    bnd = []
    for k in range(12):
        t = k / 11.0
        bx = sx - 6 - 330 * t ** 1.25 + rs.uniform(-9, 9) * (k > 0)
        by = sy - 8 + (base - sy + 20) * t
        bnd.append((bx, by))
        if 0 < k < 11:
            bnd.append((bx - rs.uniform(10, 22), by + rs.uniform(10, 20)))
    shade_d = smooth_path([(-60, sy - 40)] + bnd + [(-60, base + 30)])
    s.p(shade_d, c["snow_shade"])
    # g-details-b-rainier: the shaded west flank was one flat plane; shade it spur by spur (ref-1: the Success
    # Cleaver side): long deeper-shade gullies fall down-left from the crest between broad paler spurs, widening
    # as they fall, their edges stepped; clipped to the shade so they never cross onto the lit snow
    shc = s.clip(shade_d)
    s.add(f'<g clip-path="url(#{shc})">')
    deep_sh = kr.galib.mix(c["snow_shade"], c["rock"], 0.15)
    rsp = random.Random(23)
    for k, (x0, ln, wb) in enumerate([(sx - 70, 280, 40), (sx - 210, 190, 30), (sx - 330, 240, 52), (sx - 480, 150, 34),
                                      (sx - 600, 110, 26)]):
        y0 = cf(x0) + 4
        ang = 0.75 + 0.1 * k
        Lp, Rp = [], []
        for i in range(9):
            t = i / 8.0
            # the fall line on a dome bends steeper as it descends (curved, never a ruled beam)
            px_, py_ = x0 - ln * ang * (t - 0.45 * t * t), y0 + ln * t
            w = 4 + wb * t ** 0.7 * (1 + 0.25 * math.sin(i * 1.7 + k))
            Lp.append((px_ - w * 0.5 - rsp.uniform(0, 7) * (i % 2), py_ + rsp.uniform(-3, 3)))
            Rp.append((px_ + w * 0.5 + rsp.uniform(0, 7) * ((i + 1) % 2), py_ - w * 0.25))
        s.p(path(Lp + Rp[::-1]), deep_sh)
        if k < 4:
            kr.crevasse_field(s, x0 - ln * ang * 0.55 - 30, y0 + ln * 0.5, 60, 40, deep_sh, 80 + k, rows=2, bow=0.08,
                              lean=-ang, thick=(1.8, 2.6))
    s.add("</g>")
    # c3 polish (2x: the three cleaver shadows were smooth sausages with round drip feet): each is now an angular
    # stepped shadow widening downhill from the crest, with a blunt slanting foot
    rsh = random.Random(31)
    for (cx0, ln, ang, w0) in [(sx + 150, 170, 0.55, 26), (sx + 330, 150, 0.6, 30), (sx + 520, 120, 0.5, 24)]:
        cy0 = cf(cx0) + 2
        Lp, Rp = [], []
        for i in range(9):
            t = i / 8.0
            px_, py_ = cx0 + ln * ang * t, cy0 + ln * t
            w = 3 + w0 * t ** 0.8
            Lp.append((px_ - w * 0.55 - rsh.uniform(0, 5) * (i % 2), py_ + 2))
            Rp.append((px_ + w * 0.45 + rsh.uniform(0, 4) * ((i + 1) % 2), py_ - 2))
        foot = [(Rp[-1][0] - w0 * 0.1, Rp[-1][1] + w0 * 0.35), (Lp[-1][0] + w0 * 0.3, Lp[-1][1] + w0 * 0.55)]
        s.p(path(Lp + foot[::-1] + Rp[::-1]), c["snow_shade"])
    # g-details-b-rainier: glacier grain (ref-1): crevasse bands bowed downhill across each tongue (paler on the
    # lit snow, deeper on the shaded west flank), and the Nisqually ice fall as stepped serac rows
    I_ice = dict(crev=c["snow_shade"], crev2=kr.galib.mix(c["snow_shade"], c["rock"], 0.3), ser=c["snow"],
                 sers=c["snow_shade"])
    for i, (fx, fw, lean, line, _, _) in enumerate(ribs):
        if abs(fx - sx) > 700:
            continue
        shaded = fx < sx - 120
        cyy = line - 30 + (i % 3) * 8
        kr.crevasse_field(s, fx + lean * 0.3, cyy, fw * 2.3, 70, I_ice["crev2"] if shaded else I_ice["crev"], 40 + i,
                          rows=3 + i % 2, bow=0.1 + 0.03 * (i % 3), lean=lean / 120.0)
    for (ox, oy, w_, h_, sd) in [(-60, 70, 120, 46, 1), (95, 60, 90, 40, 2), (250, 96, 130, 52, 3), (-260, 120, 150, 60, 4),
                                 (430, 120, 110, 44, 5), (640, 95, 120, 40, 6), (560, 40, 90, 30, 7)]:
        x_ = sx + ox
        kr.crevasse_field(s, x_, cf(x_) + oy, w_, h_, I_ice["crev2"] if ox < -100 else I_ice["crev"], 60 + sd,
                          rows=2 + sd % 2, bow=0.08, lean=(x_ - sx) / 900.0, thick=(2.0, 3.0))
    # c3 polish: the bergschrund under the summit crown (one long broken crack following the crest at a varied
    # depth, thick in the middle of each run and tapering to points), a different habit from the tongue slits
    rb = random.Random(404)
    x = sx - 260
    while x < sx + 330:
        L = rb.uniform(60, 150)
        pts_top, pts_bot = [], []
        for i in range(9):
            t = i / 8.0
            xx = x + L * t
            yy = cf(xx) + 34 + 10 * math.sin(xx / 90.0)
            th = 3.2 * math.sin(math.pi * t) ** 0.8
            pts_top.append((xx, yy))
            pts_bot.append((xx, yy + th))
        s.p(path(pts_top + pts_bot[::-1]), I_ice["crev2"] if x < sx - 120 else I_ice["crev"])
        x += L + rb.uniform(18, 50)
    # c3 polish: the Ingraham/Cowlitz snow around Little Tahoma was blank; crevasse fields below and right of it
    li_, ly_ = dxm(1327), dym(raw[int(round(1327 / 4))])
    for (ox, oy, w_, h_, sd) in [(-70, 120, 110, 40, 11), (70, 95, 120, 44, 12), (170, 70, 90, 36, 13), (10, 165, 140, 40, 14)]:
        kr.crevasse_field(s, li_ + ox, ly_ + oy, w_, h_, I_ice["crev"], sd, rows=2 + sd % 2, bow=0.08,
                          lean=(ox) / 600.0, thick=(2.0, 2.8))
    # (c3: an ice fall of stepped serac rows read as a ladder of boxes at app size; dropped)
    s.add("</g>")
    # Gibraltar Rock: a ragged dark rock band right of the crown, falling along its cleaver (no pasted slab)
    gx = dxm(875)
    gy = cf(gx)
    rg = random.Random(3)
    left_e, right_e = [], []
    for k in range(9):
        t = k / 8.0
        px, py = gx + 6 + 62 * t, gy + 6 + 118 * t
        w = (9 + 12 * math.sin(math.pi * min(1.0, t * 1.4))) * (1 - 0.6 * t)
        left_e.append((px - w * 0.7 + rg.uniform(-3, 3), py + rg.uniform(-3, 3)))
        right_e.append((px + w + rg.uniform(-3, 3), py - 4 + rg.uniform(-3, 3)))
    s.p(path(left_e + right_e[::-1]), c["rock2"])
    # c3 polish: Gibraltar Rock's sun-side face (a paler rock plane along its right edge) and two snow ledges
    midl = [((a[0] + b[0]) / 2 + 1, (a[1] + b[1]) / 2) for a, b in zip(left_e, right_e)]
    s.p(path(midl[1:-1] + right_e[-2:0:-1]), c["rock"])
    for k in (3, 5):
        (lx_, ly_), (rx_, ry_) = left_e[k], right_e[k]
        s.p(path([(lx_ + 1, ly_), (rx_ - 1, ry_ + 1), (rx_ - 3, ry_ + 4), (lx_ + 3, ly_ + 3)]), c["snow_shade"])
    for (ox, oy, ln) in []:  # c8: the two small outcrops read as floating slashes in the snow; dropped
        px0, py0 = gx + ox, cf(gx + ox) + oy
        s.p(path([(px0, py0), (px0 + 8, py0 - 3), (px0 + ln * 0.5 + 5, py0 + ln * 0.6), (px0 + ln * 0.45 + 1, py0 + ln),
                  (px0 + ln * 0.3 - 4, py0 + ln * 0.55), (px0 - 3, py0 + 8)]), c["rock2"])
    # (separate cleaver strokes read as ruler-straight scratches at this size; the snow line's rock ribs carry them)
    # Little Tahoma: the sharp dark pyramid on the right shoulder
    # c15: was one flat dark triangle; now a ragged rock peak (ref-1) with a lit east face and a shaded west face,
    # snow ledges across it and a broken snow hem where it rises out of the Emmons/Ingraham snow
    li = dxm(1327)
    ly = dym(raw[int(round(1327 / 4))])
    lt_ = random.Random(77)
    outline = [(li - 52, ly + 62), (li - 38, ly + 40), (li - 30, ly + 34), (li - 18, ly + 14), (li - 12, ly + 9),
               (li - 3, ly - 3), (li + 4, ly - 4), (li + 12, ly + 8), (li + 22, ly + 18), (li + 28, ly + 30),
               (li + 40, ly + 44), (li + 56, ly + 68)]
    od = path(outline)
    s.p(od, c["rock2"])
    lc = s.clip(od)
    s.add(f'<g clip-path="url(#{lc})">')
    # lit face: right of a kinked fall line from the summit
    s.p(path([(li + 1, ly - 4), (li - 2, ly + 16), (li + 4, ly + 30), (li - 1, ly + 48), (li + 6, ly + 74),
              (li + 70, ly + 74), (li + 70, ly - 10)]), c["rock_lit"])
    # snow ledges lying across both faces (tilted with the strata), and the ragged hem at the foot
    for (dy_, x0, x1, wd) in [(16, -14, 10, 2.5), (28, -24, -4, 3.0), (33, 6, 26, 2.5), (44, -30, 0, 3.5)]:
        y0 = ly + dy_
        s.p(path([(li + x0, y0), (li + (x0 + x1) / 2, y0 - wd * 0.6), (li + x1, y0 - 2), (li + x1 - 3, y0 + wd * 0.5),
                  (li + (x0 + x1) / 2, y0 + wd)]), c["snow"])
    hem = [(li - 80, ly + 90)]
    for k in range(15):
        x = li - 60 + k * 9
        hem.append((x, ly + 52 + 9 * math.sin(k * 1.9) + lt_.uniform(-5, 5) - (12 if k % 4 == 1 else 0)))
    hem.append((li + 85, ly + 90))
    s.add("</g>")
    # hem drawn outside the clip (snow on snow beyond the outline) so the clip edge leaves no seam at the foot
    s.p(path(hem), c["snow"])
    if c["lamp"]:
        # Camp Muir's huts lit high on the snowfield left of Gibraltar Rock (~3,100 m)
        mx, my = gx - 35, gy + 132
        for dx in (0, 7, 15):
            __import__("galib").glow(s, mx + dx, my, 8, c["lamp"], 0.4)
            s.rect(mx + dx - 1.5, my - 1.5, 3, 3, c["lamp"])
    s.add("</g>")
    # no flank cloud: a thin cloud_mass across the rock read as a floating white lens (cycle 11 review)

    # ---- the forested ridge across the water (layer 3): a wall of narrow subalpine fir spires, pressed low
    near = ridge_pts(PEAK["layers"][3]["ridge"], lambda y: 486 + (y - 432) * 0.55, tol=2.0)

    def near_y(x):
        for (xa, ya), (xb, yb) in zip(near, near[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
        return near[-1][1]

    # g-details-b-rainier (ref-1, ref-2): the wall is now layered stands of subalpine fir (narrow drooping-tier
    # spires) and mountain hemlock (nodding leaders): a hazy back row on the ridge crest, a middle row, and the
    # darkest shore row rooted on the far meadow with a few silver snags; a deep backing mass fills between rows.
    # c3 polish (2x crop: sparse rows over a black slab, a smooth ridge line between the far tops): five rows,
    # dense enough that neighbouring crowns overlap at their feet as in ref-1's continuous wall, the backing in
    # the forest's own shade green, rows darkening and growing toward the shore
    rbk = random.Random(61)
    bk_top = []
    for x in range(-10, 1621, 5):
        bk_top.append((x, near_y(x) + 18 - (rbk.uniform(4, 12) if (x // 5) % 2 else rbk.uniform(0, 2))))
    s.p(path(bk_top + [(1620, WATER + 2), (-10, WATER + 2)]), KI["fir_mid"]["shade"])
    for (t, Ik, hh, st, hs, sd) in [(0.0, "fir_far", (18, 38), (4.5, 8), 0.2, 41), (0.28, "fir_far", (26, 50), (5.5, 9.5), 0.25, 44),
                                     (0.52, "fir_mid", (36, 66), (6.5, 11), 0.3, 42), (0.76, "fir_mid", (46, 82), (7.5, 12.5), 0.3, 45)]:
        kr.stand(s, -10, 1610, lambda x, t=t: near_y(x) + 22 + t * (WATER - 30 - near_y(x)), KI[Ik], sd, h=hh, step=st,
                 hemlock_share=hs, gaps=0.04, taper=30)
    kr.stand(s, -10, 1610, lambda x: WATER - 6, KI["fir_near"], 43, h=(58, 112), step=(9, 15), hemlock_share=0.35,
             gaps=0.05, snags=3, Isnag=KI["snag"], taper=30)
    # the thin far-shore meadow at the water, with low shrub humps at the trees' feet
    # c3 polish: the far-shore meadow is no ruled strip: its top undulates and it breaks off in three places where
    # the forest comes down to the water's edge (ref-1: the strip widens and narrows along the shore)
    rm = random.Random(73)
    for (xa, xb) in [(-10, 230), (290, 760), (830, 1180), (1250, 1610)]:
        top_m = []
        for x in range(xa, xb + 1, 10):
            u = (x - xa) / (xb - xa)
            th = (5 + 2.5 * math.sin(x / 31.0) + rm.uniform(0, 3) + 4 * math.sin(math.pi * u)) * min(1.0, u * 7, (1 - u) * 7)
            top_m.append((x, WATER - 2 - th))
        s.p(path(top_m + [(xb, WATER + 2), (xa, WATER + 2)]), c["meadow"])
    hs = random.Random(51)
    x = 0.0
    while x < 1600:
        w_ = hs.uniform(14, 40)
        if hs.random() < 0.55:
            s.p(smooth_path([(x, WATER - 4), (x + w_ * 0.3, WATER - 9 - hs.uniform(0, 4)), (x + w_ * 0.7, WATER - 8),
                             (x + w_, WATER - 4)]), KI["huck"]["mid"])
        x += w_ + hs.uniform(10, 70)

    # ---- the lake mirrors the forest and the mountain
    s.rect(0, WATER, W, H - WATER, s.vgrad(c["lake"], WATER, H))
    mirror(s, mark, WATER, c["tint"], c["tint_a"])
    # (c7: the random pale day streaks were dropped: they read as stray white lines on the water)
    if mode == "night":
        # c10: one continuous broken moon path (the separate bars read as a ladder)
        # c4 b2 (lead: the glints under the moon still read as a ladder): a few sparse pointed glints scattered
        # across a wide, short cone (no column of equal bars), longer near the far shore where the moon's
        # reflection lies, ending well above the marmot's rock
        gr_ = random.Random(99)
        placed = []
        for _ in range(40):
            if len(placed) >= 9:
                break
            t = gr_.random()
            y = WATER + 14 + 120 * t
            hw = 26 + 70 * t
            x = 1300 + gr_.uniform(-1, 1) * hw
            if any(abs(y - py) < 7 and abs(x - px) < 40 for px, py, *_ in placed) or \
                    sum(1 for px, py, *_ in placed if abs(x - px) < 14) >= 2:
                continue
            placed.append((x, y, t, gr_.uniform(5, 16), gr_.uniform(1.2, 2.0), gr_.uniform(0.45, 0.75)))
        with __import__("galib").mark(s, "moon-glints", "glints"):   # they shimmer in the app
            for (x, y, t, l0, th, a) in placed:
                ln = l0 * (1.2 - 0.5 * t)
                s.p(f"M{x - ln / 2:.1f},{y:.1f} Q{x:.1f},{y - th:.1f} {x + ln / 2:.1f},{y:.1f} Q{x:.1f},{y + th * 0.7:.1f} "
                    f"{x - ln / 2:.1f},{y:.1f} Z", c["streak"], f'fill-opacity="{a:.2f}"')

    near_bank(s, c, KI, mode, W, H)
    return s.text()


# g-details-b-rainier: the near bank raised and articulated (ref-1: grassy spits and shore stones; notes.md:
# tree islands, lupine, paintbrush, avalanche lily, huckleberry; marmot, deer, hikers on the lakeside trail).
# Left: a meadow knoll with a tree island and the boardwalk with two hikers; right: a boulder spit with a marmot
# sentinel and a young fir; the calm foot (bottom 12 %, middle 70 %) carries only low-contrast turf.
BK = [(-10, 800), (120, 806), (260, 838), (400, 884), (560, 920), (800, 934), (1060, 928), (1220, 904), (1330, 872),
      (1460, 846), (1610, 838)]


def bank_y(x):
    for (xa, ya), (xb, yb) in zip(BK, BK[1:]):
        if xa <= x <= xb:
            u = (x - xa) / (xb - xa)
            u = u * u * (3 - 2 * u)
            return ya + (yb - ya) * u
    return BK[-1][1] if x > 0 else BK[0][1]


def near_bank(s, c, KI, mode, W, H):
    lt = 1
    B = KI["bank"]
    top = [(x, bank_y(x)) for x in range(-10, 1621, 10)]
    # wet dark lip at the water, then the turf body, a lit upper band following the knoll, a lower darker band
    s.p(path([(x, y - 3) for x, y in top] + [(1620, H + 10), (-10, H + 10)]), B["wet"])
    # (c3: a brown shallow band with submerged stones at the lip was hidden by the bank items; dropped)
    body = path([(x, y) for x, y in top] + [(1620, H + 10), (-10, H + 10)])
    s.p(body, B["body"])
    bc = s.clip(body)
    s.add(f'<g clip-path="url(#{bc})">')
    s.p(path([(x, y) for x, y in top] + [(x, y + 10 + 14 * math.sin(x / 140.0) ** 2) for x, y in top[::-1]]), B["top"])
    s.p(path([(x, max(y + 60, 975 + 8 * math.sin(x / 210.0))) for x, y in top] + [(1620, H + 10), (-10, H + 10)]), B["low"])
    kp.turf_texture(s, -20, 230, 830, 1020, B["low"], 81, slope=0.12, n=36, ln=(18, 46), th=(2.6, 4.6), grow=1.6)
    kp.turf_texture(s, 1300, 1620, 860, 1020, B["low"], 82, slope=-0.04, n=30, ln=(18, 46), th=(2.6, 4.6), grow=1.6)
    kp.turf_texture(s, 330, 1250, 930, 1020, B["top"], 83, slope=0.0, n=4, ln=(30, 80), th=(2.4, 3.6), grow=1.3)
    s.add("</g>")
    # shore stones along the lip, graded and of different habits (not one row of beads)
    g = random.Random(5)
    for k, x in enumerate([300, 342, 470, 515, 640, 1110, 1180, 1260]):
        w = g.uniform(14, 30)
        kr.rock(s, x + g.uniform(-10, 10), bank_y(x) + 4, w, w * g.uniform(0.4, 0.6), KI["rock"], 500 + k, lt, sink=0.3)
    # ---- left: the knoll's tree island (subalpine fir + hemlock, huckleberry at their feet)
    for (x, hh, kind, sd) in [(40, 330, "f", 1), (118, 250, "h", 2), (182, 300, "f", 3), (232, 190, "f", 4)]:
        y = bank_y(x) + 6
        if kind == "h":
            kr.hemlock(s, x, y, hh, KI["fir_bank"], 900 + sd, lt)
        else:
            kr.subalpine_fir(s, x, y, hh, KI["fir_bank"], 900 + sd, lt)
    for (x, w) in [(10, 70), (90, 60), (160, 80), (250, 54)]:
        kr.huckleberry(s, x, bank_y(x) + 14, w, w * 0.45, KI["huck"], int(x) + 3, lt)
    kr.plants_drift(s, "lily", 300, bank_y(300) + 22, 100, 24, lambda y: 26 + (y - 800) * 0.2, KI["lily"], 7, n=9, floor=bank_y)
    # c3 polish: drifts under the tree island too (lupine in the light gap, paintbrush by the big stone)
    kr.plants_drift(s, "lupine", 150, 858, 110, 26, lambda y: 34 + (y - 840) * 0.5, KI["lupine"], 23, n=7, floor=bank_y)
    kr.plants_drift(s, "paintbrush", 95, 930, 70, 16, lambda y: 38 + (y - 900) * 0.45, KI["brush"], 24, n=4, floor=bank_y)
    # the lakeside trail: a boardwalk coming up from the bottom-left corner and running along the knoll
    walk = [(560, 908), (470, 893), (380, 875), (322, 865), (278, 864), (240, 871), (205, 887), (172, 910), (143, 942),
            (118, 985), (98, 1040)]
    # c3 (the boardwalk ended abruptly mid-meadow): past its far end the trail runs on as a worn dirt path along
    # the shore, narrowing away and fading out behind the deer
    # c4 b2: the shore path lay above the bank lip (read as a plank on the water): seat it on the bank
    kp.path_strip(s, [(660, bank_y(660) + 9), (610, bank_y(610) + 8), (548, bank_y(548) + 7)], 4, 9, kr.galib.mix(B["body"], KI["walk"]["mid"], 0.3))
    kr.boardwalk(s, walk, 12, 72, KI["walk"], 3)
    rk = KI["rock"]
    kr.rock(s, 30, 970, 120, 72, rk, 11, lt, sink=0.35, tufts=KI["tuft"], moss=B["top"])
    # (c3 calm foot: the drifts and the small stone sit above y 902 / left of x 240, out of the plan-line foot)
    kr.rock(s, 175, 1000, 70, 40, rk, 12, lt, sink=0.3, tufts=KI["tuft"])
    kr.plants_drift(s, "lupine", 290, 900, 170, 40, lambda y: 40 + (y - 860) * 0.55, KI["lupine"], 21, n=11, floor=bank_y)
    kr.plants_drift(s, "paintbrush", 500, 905, 120, 12, lambda y: 32 + (y - 880) * 0.45, KI["brush"], 22, n=6, floor=bank_y)
    # two hikers on the boardwalk (bigger than true is fine) and a black-tailed deer grazing beyond the knoll
    kr.deer(s, 690, bank_y(690) + 5, 50, KI["deer"], 4, facing=-1, light=lt, grazing=False)
    coats = KI["coats"]
    kr.hiker(s, 395, 879, 66, KI["hike"], 1, coats[0][0], coats[0][1], facing=1, light=lt)
    kr.hiker(s, 318, 866, 60, KI["hike"], 2, coats[1][0], coats[1][1], facing=1, light=lt)
    if c["lamp"]:
        # c3 night: the two hikers walk back by headlamp: a small warm lamp on each brow with a soft glow and a
        # faint pool of light on the planks ahead (lights only where a person carries them)
        for (hx_, hy_, hh_) in [(395, 879, 66), (318, 866, 60)]:
            lx_, ly_ = hx_ + hh_ * 0.11, hy_ - hh_ * 0.92
            kr.galib.glow(s, lx_, ly_, 9, c["lamp"], 0.3)
            s.p(blob(lx_, ly_, 1.9, 1.5, random.Random(hx_), n=6, jitter=0.05), c["lamp"])
            s.p(smooth_path([(hx_ + hh_ * 0.15, hy_ + 2), (hx_ + hh_ * 0.45, hy_ - 2), (hx_ + hh_ * 0.75, hy_ + 1),
                             (hx_ + hh_ * 0.45, hy_ + 4)]), c["lamp"], 'fill-opacity="0.22"')
    # ---- right: a boulder spit with a marmot sentinel, a young fir and flower drifts
    kr.plants_drift(s, "lupine", 1380, 905, 240, 70, lambda y: 40 + (y - 860) * 0.55, KI["lupine"], 31, n=13, floor=bank_y)
    kr.rock(s, 1290, 900, 130, 78, rk, 18, lt, sink=0.3, tufts=KI["tuft"], moss=B["top"])
    kr.rock(s, 1215, 912, 60, 34, rk, 14, lt, sink=0.3, tufts=KI["tuft"])
    kr.rock(s, 1520, 980, 160, 90, rk, 15, lt, sink=0.35, tufts=KI["tuft"])
    kr.marmot(s, 1296, 852, 44, KI["marmot"], 9, facing=-1, light=lt)
    ftop = kr.subalpine_fir(s, 1480, bank_y(1480) + 10, 300, KI["fir_bank"], 931, lt)
    # a Clark's nutcracker on the young fir's leader (notes.md: nutcrackers and ravens at the lake)
    kr.nutcracker(s, ftop[0], ftop[1] + 6, 22, KI["bird"], 5, facing=-1)
    kr.hemlock(s, 1575, bank_y(1575) + 12, 230, KI["fir_bank"], 932, lt)
    kr.huckleberry(s, 1440, bank_y(1440) + 16, 70, 30, KI["huck"], 41, lt)
    kr.plants_drift(s, "paintbrush", 1335, 884, 60, 10, lambda y: 30 + (y - 880) * 0.45, KI["brush"], 32, n=6, floor=bank_y)
    kr.plants_drift(s, "lily", 1420, 960, 120, 30, lambda y: 30 + (y - 880) * 0.3, KI["lily"], 33, n=8, floor=bank_y)
    kr.plants_drift(s, "paintbrush", 1560, 1010, 90, 20, lambda y: 40 + (y - 880) * 0.45, KI["brush"], 34, n=4, floor=bank_y)
    for k, x in enumerate([560, 700, 860, 1010]):   # low sedge tufts in the calm foot (one ink pair, quiet)
        galib_tussock(s, x + g.uniform(-30, 30), bank_y(x) + g.uniform(18, 50), 14 + g.uniform(0, 6), B["top"], B["low"],
                      700 + k)


def galib_tussock(s, x, y, h, lit, shade, seed):
    kr.galib.tussock(s, x, y, h, lit, shade, seed, light=-1, culture="alpine")


if __name__ == "__main__":
    t = render_all(build, "rainier", "dawn")
    print("mean s", sum(t) / len(t))
