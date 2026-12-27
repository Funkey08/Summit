"""Mount Kinabalu from Kundasang (Perkasa hill, 1,440 m), detailed pixel art in the set style.

Native canvas 320x205, one indexed palette per time of day, scaled x4 to 1280x820. The view (references in
overnight-runs/summit/references/kinabalu, framed after ref-1 and ref-2): the granite summit plateau 11 km away
as a long crown of spires, Low's Peak a blunt knob left of centre and the highest point, the skyline descending
to the right in slender pinnacles; a pale slab at the left end; grey granite with dark water streaks and pale
scars; a dark scrub fringe at the rock foot and the blue-green montane forest below; forested ridges coming
down from the left; a late-morning cloud belt lying on the forest under the rock (ref-4); Kundasang's farm hills
as small contour plots (green beds, brown soil, white rain shelters) with coloured tin-roofed houses in
clusters; and in front the Perkasa hill lawn with a Cook pine (Araucaria), a Caribbean pine, tree ferns and
bananas. No snow (equatorial), no palms (1,440 m). Night: stars, a waning moon, Kundasang's lights spread over
the hills; no trail lamps at 21:00 (climbers start at 2-3 am).

Run:  nice uv run --with pillow --with numpy python prototypes/pixel/set/kinabalu.py --out <dir>
"""
import json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import (W, H, rng, vnoise, Palette, paint_sky, paint_orb, star_field, draw_stars,  # noqa: E402
                    save_still, check_png, despeckle, house, tree, put, save_gif, seam_diff, mark)
from pixlib.features import cloud_belt, cloud_masses, paint_masses  # noqa: E402
from pixlib.sky import cloud_sprite  # noqa: E402

FRAME_MS, NF = 90, 64                                   # c6: a 5.8 s day loop (clouds puff in place)

PEAK = 'kinabalu'
HOURS = {'noon': '12.00', 'night': '21.00'}

PAL = {
    'noon': dict(
        sky=['#2f62b4', '#3b72c0', '#4d84ca', '#6597d3', '#80aadb', '#9fbfe3'],
        sun='#fffbea',
        cloud=['#ffffff', '#e8edf3', '#c9d3df', '#a9b6c8'],
        rock=['#d9d8d2', '#aeaea9', '#8c8c88', '#6c6e72', '#4f5360'],
        scrub=['#3d5a44', '#2c4236'],
        far=['#5d7f74', '#4b6b62', '#3c5850'],
        forest=['#4f7049', '#3b5a3d', '#2c4732', '#1f3528'],
        farm=['#a8c95a', '#7fae48', '#5b8c3e', '#9a7552', '#76583f'],
        shelter=['#c6cbc4', '#8f9890'],      # pm8: one muted roof tone + a shade row (no white stacks)
        lawn=['#8fb455', '#6f9443', '#557636'],
        near=['#6f9a4a', '#4f7a3c', '#34552e'],
        fern=['#7fa850', '#5e8640', '#43662f'],
        trunk=['#8a5a3a', '#5a3a2a'],
        wall=['#efe6d2', '#d2c6ae', '#9c9486', '#6a6660'],
        roof=['#c8463a', '#8e2f2a'], roofg=['#3f9a6a', '#2b6e4c'], roofb=['#4a78b8', '#335686'],
        win='#ffd27a', road='#c9b89a', bird='#2a2c36', star='#ffffff', star2='#ffffff',
    ),
    'night': dict(
        sky=['#03061a', '#060b25', '#0a1131', '#0f183c', '#152048', '#1d2a55'],
        sun='#efe9cf',
        cloud=['#56628a', '#465178', '#384066', '#2b3253'],
        rock=['#6c7598', '#565f84', '#454d70', '#363d5c', '#2a3048'],
        scrub=['#18212d', '#121822'],
        far=['#1c2638', '#182131', '#141c29'],
        forest=['#18222f', '#141c27', '#101721', '#0c121a'],
        farm=['#2a3742', '#24303a', '#1c2730', '#2c2b37', '#23222d'],   # c7: moonlit fields a step above the forest
        shelter=['#3c4456', '#2f3546'],      # c7: night plastic barely above the moonlit fields
        lawn=['#18222a', '#141c23', '#10171d'],
        near=['#121a22', '#0e141b', '#0a0f15'],
        fern=['#16202a', '#121a22', '#0e141b'],
        trunk=['#221c24', '#18141a'],
        wall=['#3e4256', '#323648', '#282b3a', '#1f2230'],
        roof=['#3a2a32', '#2a1e26'], roofg=['#22302e', '#1a2422'], roofb=['#26304a', '#1c2438'],
        win='#ffcf6e', road='#2a2e3c', bird='#8a96bc', star='#fff8e6', star2='#9aa6c8',
    ),
}

YY, XX = np.mgrid[0:H, 0:W]
XC, YC = XX + 0.5, YY + 0.5


def vnoise2(seed, n=128):
    p = rng(seed).random((n, n))

    def f(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
        tx, ty = x - xi, y - yi
        tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
        a, b = p[yi % n, xi % n], p[yi % n, (xi + 1) % n]
        c, d = p[(yi + 1) % n, xi % n], p[(yi + 1) % n, (xi + 1) % n]
        return (a + (b - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty
    return f


def prof(pts, seed=None, jag=0.0, step=4.0):
    xs = np.arange(W) + 0.5
    px, py = zip(*pts)
    y = np.interp(xs, px, py)
    if seed is not None:
        r = rng(seed)
        knots = np.arange(-step, W + 2 * step, step)
        knots = np.sort(knots + r.random(len(knots)) * step * 0.6)
        y = y + np.interp(xs, knots, (r.random(len(knots)) - 0.5) * 2 * jag)
    return y


# ---------------------------------------------------------------- the crown (ref-1, ref-2)
LOWS = (178, 38)


def crown_top():
    # c4 (lead-review-c3: "an even comb of spikes"): the skyline as named landmarks over a plateau (ref-2,
    # ref-1, notes): the smooth south-west slab shoulder rising from the left; a long high plateau with a few
    # blunt towers and broad notches; Low's Peak, a blunt knob, the top; then St John's (a broad tower), the
    # deep notch, South Peak (the sharp obelisk), the Donkey's Ears (twin ears), the Ugly Sister, and the
    # eastern ridge descending to the right in irregular serrations.
    # c5: the plateau lowered (53-56) so the named forms stand 8-15 px clear of it instead of 2-5 px bumps
    base = prof([(0, 98), (12, 88), (24, 75), (36, 64), (48, 58), (62, 56), (80, 55), (100, 55), (120, 54),
                 (140, 54), (156, 53), (168, 51), (178, 48), (188, 50), (198, 52), (210, 53), (222, 54),
                 (234, 56), (248, 59), (262, 62), (276, 66), (290, 71), (306, 77), (320, 83)], 41, 0.4, 3)
    xs = np.arange(W) + 0.5
    top = base.copy()

    def add(x, w, h, kind):
        d = np.abs(xs - x)
        if kind == 'spire':                                          # pointed, straight flanks, 2-px blunt tip
            p = np.minimum(1.0, (1 - d / w) * 1.3)
        elif kind == 'tower':                                        # flat top, near-vertical sides
            p = 1 - (d / w) ** 5
        elif kind == 'knob':                                         # blunt, rounded shoulders
            p = 1 - (d / w) ** 2.2
        else:                                                        # notch: a V cut into the crest
            p = -(1 - d / w)
        return np.where(d < w, h * p, 0)

    feats = [
        # left plateau: few, broad, blunt
        # (c5: fewer, larger, each a different shape and width; uneven spacing)
        (82, 7.0, 4.0, 'knob'), (99, 5.0, 6.0, 'tower'), (109, 2.5, 4, 'notch'), (126, 9.0, 4.5, 'knob'),
        (144, 4.2, 6.0, 'knob'), (152, 2.0, 3, 'notch'),
        # Low's Peak: a broad blunt dome, clearly the top
        (178, 11.0, 12.0, 'knob'),
        # St John's: a broad square tower; the deep notch; South Peak's tall obelisk
        # pm9 (auditor c8: thin needles; ref-2/ref-4 show a broad granite top with knobs): South Peak and the
        # Donkey's Ears widened into blunt knobs/towers standing on the massif
        (194, 4.5, 8.0, 'tower'), (203.5, 2.6, 4, 'notch'), (213, 5.6, 13, 'tower'), (222, 2.0, 3, 'notch'),
        # the Donkey's Ears: two close ears with a slot between; the Ugly Sister, lower and blunter
        (232, 4.0, 9, 'knob'), (238, 1.2, 2, 'notch'), (243, 3.6, 8, 'knob'), (249.5, 2.0, 2, 'notch'),
        (258, 4.0, 6, 'knob'),
        # eastern ridge: a few serrations descending to King Edward / Victoria Peak, unevenly spaced
        (271, 2.6, 5, 'spire'), (279, 2.0, 3, 'notch'), (291, 4.5, 5, 'tower'), (309, 2.2, 4, 'spire'),
    ]
    for x, w, h, kind in feats:
        p = add(x, w, h, kind)
        top = np.where(p > 0, np.minimum(top, base - p), np.where(p < 0, np.maximum(top, base - p), top))
    d = np.abs(xs - LOWS[0])
    top = np.maximum(top, LOWS[1] + np.where(d < 1.5, 0, 1))         # nothing rises above Low's Peak
    return top


def spur_cells(u, seed=50, w0=12, w1=34):
    """Irregular spur cells along the across-slope coordinate u: (cell index, position 0..1 in the cell).
    Widths w0-w1 px, so the facets never repeat at one period."""
    r = rng(seed)
    edges = [-60.0]
    while edges[-1] < W + 80:
        edges.append(edges[-1] + w0 + r.random() * (w1 - w0))
    edges = np.array(edges)
    i = np.clip(np.searchsorted(edges, u, side='right') - 1, 0, len(edges) - 2)
    return i.astype(float), (u - edges[i]) / (edges[i + 1] - edges[i])


TOP = crown_top()
ROCK_FOOT = prof([(0, 99), (30, 92), (70, 88), (120, 86), (170, 87), (220, 90), (270, 94), (320, 98)], 43, 2.5, 5)


def _spurs():
    """Forest climbs the spur crests in tongues (ref-1, ref-2): lift the rock foot into Vs at each spur."""
    xs = np.arange(W) + 0.5
    u = xs + (ROCK_FOOT - 40) * 0.12
    cell, fu = spur_cells(u, 48, 30, 64)
    cell = cell + 100
    split = 0.45 + (vnoise(52)(cell * 3.1) - 0.5) * 0.3
    # pm9 (lead-review-pm8: two dark conifer spires rise into the granite): at 10 km a tree is a few px, so
    # the forest only nudges up the spurs in low, broad lobes, never tall narrow tongues
    reach = 1.5 + vnoise(59)(cell * 1.7) * 3.5   # pm10: no spire pointing into the granite (crop 575-600, 290-330)
    width = 0.22 + vnoise(60)(cell * 2.3) * 0.22
    p = np.clip(1 - np.abs(fu - split) / width, 0, 1) ** 1.3
    rag = (vnoise(61)(xs * 0.7) - 0.5) * 4                              # ragged crowns, not straight V flanks
    return ROCK_FOOT - reach * p + rag * np.minimum(1.0, p * 3)


ROCK_FOOT = _spurs()
RIDGE_A = prof([(0, 104), (40, 106), (90, 112), (140, 117), (190, 121), (240, 119), (290, 115), (320, 113)], 44, 1.2, 5)
RIDGE_B = prof([(0, 112), (30, 114), (70, 122), (110, 130), (150, 134), (175, 136)], 45, 1.0, 4)
FARM = prof([(0, 150), (40, 140), (90, 134), (140, 132), (190, 135), (230, 131), (280, 128), (320, 130)], 46, 1.5, 6)
NEAR = prof([(0, 170), (50, 174), (110, 180), (170, 184), (230, 181), (280, 176), (320, 172)], 47, 0.8, 6)


def paint_crown(P, img, night):
    rk = P.ramp('rock')
    m = (YC >= TOP[XX]) & (YC < ROCK_FOOT[XX])
    d = YC - TOP[XX]
    # big buttress facets: each spur between two gullies has a lit left flank and a shaded right flank
    # (light from the upper left), its edges broken and slanting; no column texture
    u = XC + (YC - 40) * 0.25 + (vnoise(51)(YC * 0.15) - 0.5) * 4
    cell, fu = spur_cells(u, 50, 20, 48)                               # c5: fewer, broader facets (ref-1)
    # below the crown the slabs are broader: wider cells, so the face reads as a few big sheets (ref-1)
    crown_d = 13 + vnoise(49)(XC * 0.12) * 6
    ub = XC + (YC - 40) * 0.12
    cb, fb = spur_cells(ub, 48, 40, 84)
    low = d > crown_d
    cell, fu = np.where(low, cb + 100, cell), np.where(low, fb, fu)
    split = 0.45 + (vnoise(52)(cell * 3.1) - 0.5) * 0.3
    c = np.where(fu < split, rk[1], rk[3])
    c = np.where((fu < split) & (vnoise2(52)(XC * 0.05, YC * 0.06) > 0.62), rk[2], c)   # a few slab steps
    c = np.where((fu >= split) & (vnoise2(53)(XC * 0.05, YC * 0.06) > 0.66), rk[2], c)
    g = (fu < 0.08) | (fu > 0.96)                                     # gully at each spur edge, 2-3 px
    glen = 10 + vnoise(54)(cell * 2.3) * 36
    c = np.where(g & (d > 2) & (d < glen), rk[4], c)
    # water streaks on the lit flanks: one step darker, long, 2 px
    s = (vnoise(55)(np.floor(XC / 2) * 0.7 + 9) > 0.82) & (fu < split) & (d > 4) & \
        (d < 10 + vnoise(56)(XC * 0.2) * 30)
    c = np.where(s, rk[2], c)
    # c6: dark water streaks on the shaded flanks too (ref-2: grey granite with dark streaks), 2 px, sparse,
    # of varied length, so the big shaded planes are not flat cards
    s2 = (vnoise(59)(np.floor(XC / 2) * 0.6 + 3) > 0.8) & (fu >= split) & (d > 3) & \
        (d < 8 + vnoise(60)(XC * 0.17) * 28)
    c = np.where(s2 & (c == rk[3]), rk[4], c)
    # pale scars: the big south-west slab at the left end and a few 2015 rockfall scars (ref-2)
    wob = (vnoise(61)(XC * 0.3) - 0.5) * 3.0                                    # c6: no ruled slab edges
    wob2 = (vnoise(62)(YC * 0.35) - 0.5) * 3.0
    slab = (XC > 30) & (XC < 70) & (YC > TOP[XX] + 3) & (YC < 66 + (XC - 30) * 0.15 + wob) & \
        (XC - 30 + wob2 > (YC - 55) * 0.9)
    c = np.where(slab, rk[0], c)
    foot = ~slab & np.roll(slab, 1, 0) & np.roll(slab, 2, 0) & (XC > 30) & (XC < 70)   # a lit lip under the slab
    c = np.where(foot, rk[1], c)
    for sx, sy, sw, sh in ((132, 58, 1.6, 12), (246, 66, 1.6, 10)):      # c5: two thin scars, not white blocks
        sc = (np.abs(XC - sx - (YC - sy) * 0.15) < sw * (1 - np.clip((YC - sy) / sh, 0, 1) * 0.6)) & \
            (YC > sy) & (YC < sy + sh)
        c = np.where(sc, rk[1], c)
    c = np.where(d < 1, np.where(fu < split, rk[0], rk[1]), c)          # lit crest row
    img[m] = c[m]
    # the scrub fringe: a dark, ragged band of stunted cloud forest at the rock foot, reaching up gullies
    sb = ROCK_FOOT[XX] - 3 - vnoise(57)(XC * 0.6) * 3 - np.where(g, 2, 0)   # pm9: gullies 2 px, not 5
    fr = (YC >= sb) & (YC < ROCK_FOOT[XX] + 1) & (YC > TOP[XX] + 2)
    img[fr] = np.where(vnoise2(58)(XC * 0.4, YC * 0.4)[fr] > 0.55, P('scrub', 0), P('scrub', 1))


def crowns(P, mask, ramp, seed, light):
    """Forest canopy as massed crowns (c5, findings-c4 "fine speckle"): a jittered, staggered grid of tree
    crowns of varied size (power diagram), each lit on its upper-left, shaded lower-right, with dark gaps
    between crowns; whole shapes 4-8 px, never per-pixel noise."""
    cr = P.ramp(ramp)
    dark = cr[min(len(cr) - 1, 2)]
    r = rng(seed)
    sx, sy = 6.5, 4.5
    gw, gh = int(W / sx) + 4, int(H / sy) + 4
    jx, jy, wt = r.random((gh, gw)), r.random((gh, gw)), 0.6 + r.random((gh, gw)) * 0.9
    gx = np.floor(XC / sx).astype(int)
    gy = np.floor(YC / sy).astype(int)
    best = np.full((H, W), 1e9)
    second = np.full((H, W), 1e9)
    bdx = np.zeros((H, W))
    bdy = np.zeros((H, W))
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            ci = np.clip(gx + ox, 0, gw - 1)
            cj = np.clip(gy + oy, 0, gh - 1)
            cxp = (ci + 0.15 + jx[cj, ci] * 0.7 + (cj % 2) * 0.5) * sx
            cyp = (cj + 0.15 + jy[cj, ci] * 0.7) * sy
            dx, dy = XC - cxp, (YC - cyp) * 1.35
            dist = np.sqrt(dx * dx + dy * dy) / wt[cj, ci]
            closer = dist < best
            second = np.where(closer, best, np.minimum(second, dist))
            bdx = np.where(closer, dx, bdx)
            bdy = np.where(closer, dy, bdy)
            best = np.where(closer, dist, best)
    # big canopy masses: the forest drapes the spurs, so each spur has a lit left flank and a shaded right
    # flank (2-3 masses across the frame); crowns only modulate inside a mass
    u = XC + (YC - 100) * 0.35 + (vnoise(seed + 7)(YC * 0.1) - 0.5) * 8
    cell, fu = spur_cells(u, seed + 40, 34, 80)
    split = 0.55 + (vnoise(seed + 8)(cell * 2.9) - 0.5) * 0.3
    litf = fu < split
    deep = cr[min(len(cr) - 1, 3)]
    top = bdx + bdy * 1.2 < -1.8
    under = (second - best < 1.0) & (bdy > 0.5)                         # shadow under a crown, not a ring
    c = np.where(litf, np.where(top, cr[0], cr[1]), np.where(top, cr[1], dark))
    c = np.where(under, np.where(litf, dark, deep), c)
    above = np.zeros_like(mask)
    above[1:] = mask[:-1]
    tips = vnoise(seed + 2)(XC * 1.5) > 0.5
    c = np.where(~above & tips & light, cr[0], c)
    return c


def paint_forest(P, img):
    """Montane forest below the rock, then two forested ridges coming down from the left (ref-2, ref-5)."""
    m = YC >= ROCK_FOOT[XX] + 1
    c = crowns(P, m, 'far', 61, np.ones_like(m))
    img[m] = c[m]
    for ridge, ramp, seed in ((RIDGE_A, 'forest', 63), (RIDGE_B, 'forest', 65)):
        m = YC >= ridge[XX]
        c = crowns(P, m, ramp, seed, np.ones_like(m))
        if ridge is RIDGE_B:                                     # the nearer ridge one step darker
            fr = P.ramp('forest')
            c = np.where(c == fr[0], fr[1], np.where(c == fr[1], fr[2], fr[3]))
        img[m] = c[m]


def paint_farm(P, img, night, lights):
    """Kundasang's farm hills: small contour plots (green beds, brown soil, white rain shelters), forest
    remnants in the gullies, a winding road, and clusters of coloured tin-roofed houses."""
    fm, sh = P.ramp('farm'), P.ramp('shelter')
    m = YC >= FARM[XX]
    d = YC - FARM[XX]
    # plots: irregular cells stretched along the contours (Voronoi in (x / 2.6, d)), one crop per plot
    rp = rng(77)
    pts = np.stack([rp.random(360) * (W + 40) - 20, rp.random(360) * 55], 1)
    best = np.full((H, W), 1e9)
    h = np.zeros((H, W))
    for i, (px, pd) in enumerate(pts):
        # c7 (findings-c6: random blobs, no perspective rows): long terrace strips along the contours, their
        # depth growing toward us (foreshortening: rows of constant d follow the hill, scaled by sqrt(d))
        dist = ((XC - px) / 7.5) ** 2 + ((d - pd) / (0.55 + 0.09 * np.sqrt(np.clip(d, 0, None)))) ** 2
        closer = dist < best
        best = np.where(closer, dist, best)
        h = np.where(closer, rp.random(), h)
    c = np.where(h < 0.34, fm[1], np.where(h < 0.55, fm[0], np.where(h < 0.72, fm[2], np.where(h < 0.86, fm[3], fm[4]))))
    # rain shelters: a few whole plots under plastic, a lit ridge row over a grey body (c5: fewer, and greyed so
    # they read as roofs, not snow in the tropics; findings-c4)
    shelter = (h > 2.0) & (d > 6)                  # c7: plot-wide shelters off (thin terraces made white bars)
    # c6: each shelter plot is a block of long tunnel houses along the contour: a lit ridge row, a grey body
    # row, a crop row between tunnels (ref-5), so it reads as farm structures, not a grey slab or snow
    tph = (np.floor(YC) + np.floor(h * 1000)) % 3                 # (YC is a pixel centre, y + 0.5)
    c = np.where(shelter, np.where(tph == 0, sh[0], np.where(tph == 1, sh[1], fm[1])), c)
    c = np.where(d < 1, fm[0], c)
    # a winding road along the hills
    ry = FARM[XX] + 14 + np.sin(XC * 0.045) * 4
    road = (np.abs(YC - ry) < 1.0) & m                  # c7: 2 rows, never a 1-px hairline (findings-c6)
    c = np.where(road, P('road'), c)
    img[m] = c[m]
    despeckle(img, mask=m, passes=2)               # plot corners only: lamps, trees and houses come after
    # c7: rain shelters as explicit blocks of plastic tunnel houses (ref-5) in a few fields: each tunnel a lit
    # roof row over a grey side row with a dark end, tunnels 3 rows apart with crops between, lengths and
    # counts varied per block, each row stepping a little along the contour
    # pm8 (lead-review-c7: striped white stacks): three blocks only, each ONE muted roof mass (the tunnels'
    # roofs merge at this distance) with a single shade row along its foot, lengths and depths varied
    rt = rng(79)
    for bx, bd, ln, rows in ((122, 33, 17, 3), (230, 30, 13, 2), (286, 27, 8, 2)):
        for k in range(rows + 1):
            x0 = bx + (k % 2) - (1 if k == rows else 0)
            lk = ln - (k % 2)
            for x in range(x0, x0 + lk + 1):
                if not 0 <= x < W:
                    continue
                y = int(FARM[min(W - 1, max(0, bx))] + bd + k + (x - bx) * 0.06)   # straight, along the contour
                if not (0 <= y < H) or not m[y, x]:
                    continue
                if img[y, x] == P('road'):
                    continue
                img[y, x] = sh[1] if k == rows else sh[0]
    del rt
    if False:                                      # c5: no street lamps in the open fields (findings-c4)
        rl = rng(78)
        x = 4.0
        while x < W - 2:
            xi = int(x)
            yi = int(round(FARM[xi] + 14 + math.sin((xi + 0.5) * 0.045) * 4)) - 1
            if 0 <= yi < H:
                put(img, xi, yi, P('win'))
                lights.append((xi, yi))
            x += 7 + rl.random() * 12
    # trees in the gaps: clumps of broadleaf remnants (oak-chestnut) along plot edges and around houses
    r = rng(76)
    for cx, cy_off, n in ((70, 6, 6), (140, 22, 4), (205, 5, 7), (262, 26, 4), (40, 30, 3), (180, 30, 3),
                          (300, 12, 4)):
        for _ in range(n + 3):                    # c5: tight clumps, not lollipops spaced apart
            x = cx + (r.random() - 0.5) * n * 1.7
            base = int(round(FARM[int(np.clip(x, 0, W - 1))] + cy_off + (r.random() - 0.5) * 2))
            tree(img, x, base, 5 + int(r.random() * 3), 'broadleaf', P.ramp('forest'), P.ramp('trunk'), r)
    # c6: houses grown into the land (lead-review-c5: no rows of coloured cubes): each hamlet sits on its own
    # cleared yard reached by a lane off the road; houses scattered at varied depth, long and low, in two
    # shared roof colours (rust-red and green tin; each hamlet mostly one), walls cream or dull pastel, with
    # garden trees and bananas in the gaps, drawn back to front
    r = rng(75)
    fe = P.ramp('fern')

    def road_y(x):
        xi = int(np.clip(x, 0, W - 1))
        return FARM[xi] + 14 + math.sin((xi + 0.5) * 0.045) * 4

    # c7 (lead-review-c6: houses still read as small coloured cubes; fewer red roofs, larger clusters): three
    # big hamlets and one small one, mostly green and blue tin, red only as the odd roof; gardens and trees fill
    # the gaps between the houses
    hamlets = [(62, 15, 28, 4, 12, 'roofg'), (152, 8, 22, 7, 15, 'roofb'), (248, 7, 20, 7, 14, 'roofg'),
               (296, 4, 8, 3, 4, 'roofb')]
    # Kundasang's shophouse row: attached 2-3 storey blocks under gable tin roofs, facing the road (ref-3);
    # c6: one shared green roof with a single red block, walls in two pastels, heights stepping; drawn
    # first, the town's houses below stand in front of it
    x = 18
    base = int(round(FARM[30] + 13 + np.sin(30.5 * 0.045) * 4))
    for i, (w, hh_) in enumerate(((5, 5), (7, 6), (6, 5), (5, 7), (8, 5), (6, 6), (5, 5))):   # c6: varied blocks
        house(img, x, base, w, hh_, P, roof='hip', roof_ramp='roof' if i == 4 else 'roofg',
              walls=('wall', 0, 1) if i % 3 else ('wall', 1, 2), night=night, lights=lights, r=r, win_p=0.7,
              storeys=2)
        x += w + 1 - (i % 2)                    # c7: low hip roofs, blocks attached in pairs (ref-3)
    r = rng(74)
    for hx, hdy, rx, ry, n, main_roof in hamlets:
        cy = road_y(hx) + hdy
        yard = (((XC - hx) / (rx + 4)) ** 2 + ((YC - cy) / (ry + 3)) ** 2
                + (vnoise2(500 + hx)(XC * 0.2, YC * 0.3) - 0.5) * 0.5) < 1
        img[yard & m & np.isin(img, list(fm) + list(sh))] = fm[0]   # never over the road or the shophouses;
        #                                                       c6: no tunnel house inside a house yard
        near_h = (((XC - hx) / (rx + 5)) ** 2 + ((YC - cy) / (ry + 5)) ** 2) < 1
        img[near_h & m & np.isin(img, list(sh))] = fm[1]        # nor right against the houses (crops instead)
        # a lane from the road down/up into the hamlet, 2 px wide, bending once
        y0, y1 = int(round(road_y(hx))), int(round(cy))
        for y in range(min(y0, y1), max(y0, y1) + 1):
            xl = hx + int(round((y - y0) * 0.6))
            put(img, xl, y, P('road'))
            put(img, xl + 1, y, P('road'))
        items = []
        boxes = []
        for _ in range(n * 15):
            if len(boxes) >= n:
                break
            w = 6 + int(r.random() * 6)                          # c7: long, low tin-roofed houses
            x = int(round(hx + (r.random() - 0.5) * 2 * rx - w / 2))
            base = int(round(cy + (r.random() - 0.5) * 2 * ry))
            hh = 2 + int(r.random() < 0.25)
            box = (x - 1, base - hh - 3, x + w + 1, base + 1)
            if any(not (box[2] <= b[0] or b[2] <= box[0] or box[3] <= b[1] or b[3] <= box[1]) for b in boxes):
                continue
            boxes.append(box)
            # c7: a kitchen garden beside most houses (2-3 rows of greens or tilled soil on the yard), so the
            # hamlet reads as lived-in land between the roofs, not cubes on a lawn
            if r.random() < 0.65:
                gw = 4 + int(r.random() * 4)
                gx0 = x + w + 1 if r.random() < 0.5 else x - gw - 1
                gcol = fm[2] if r.random() < 0.6 else fm[3]
                for gy in range(base - 1 - int(r.random() < 0.4), base + 1):
                    for gx in range(gx0, gx0 + gw):
                        if 0 <= gx < W and 0 <= gy < H and img[gy, gx] == fm[0]:
                            img[gy, gx] = gcol
            q = r.random()
            roof = main_roof if q < 0.74 else ('roof' if q > 0.95 else ('roofb' if main_roof == 'roofg' else 'roofg'))
            walls = ('wall', 0, 1) if r.random() < 0.6 else ('wall', 1, 2)
            items.append((base, 'h', x, w, hh, roof, walls))
        for _ in range(2 * n + 4):                               # garden trees / bananas in the gaps
            x = hx + (r.random() - 0.5) * 2 * (rx + 3)
            base = int(round(cy + (r.random() - 0.5) * 2 * ry + 1))
            if any(b[0] - 1 <= x <= b[2] + 1 and b[1] - 1 <= base <= b[3] + 3 for b in boxes):
                continue                                         # c6: no crown speckling a roof behind it
            items.append((base, 'b' if r.random() < 0.35 else 't', x, 0, 0, None, None))
        items.sort(key=lambda q: (q[0], q[2]))
        for base, kind, x, w, hh, roof, walls in items:
            if base >= H - 1:
                continue
            if kind == 'h':
                house(img, x, base, w, hh, P, roof='hip', walls=walls, roof_ramp=roof, night=night,
                      lights=lights, r=r, win_p=0.9)
            elif kind == 'b':
                banana(img, P, int(x), base, 5)
            else:
                tree(img, x, base, 5 + int(r.random() * 2), 'broadleaf', P.ramp('forest'), P.ramp('trunk'), r)
    del fe


def araucaria(img, P, cx, base, h, tw=2):
    """Cook pine (Araucaria columnaris, ref-4): a narrow column that curves a little toward the light, its
    short branches in irregular clumps (dense runs of 2-4 whorls, then gaps where the trunk shows), each branch
    a short upturned foliage pad of its own length, the two sides never matching (c6: lead-review-c5 'ladder')."""
    con, tr = P.ramp('near'), P.ramp('trunk')
    r = rng(cx + 7)
    lean = -7.0                                                   # pm8: the top leans clearly toward the mountain

    def tx(y):                                                    # trunk centre at row y (curves near the top)
        u = (base - y) / h
        return cx + lean * max(0.0, (u - 0.55) / 0.45) ** 2.0

    for y in range(base - h, base + 1):
        x = int(round(tx(y)))
        put(img, x, y, tr[0])
        put(img, x + 1, y, tr[1])
        if tw > 2 and (base - y) < h * 0.85:                      # c7: a near trunk is thicker below the crown
            put(img, x + 2, y, tr[1])
    top_n = int(h * 0.10)
    for k in range(top_n):                                        # the leader: a slim lit spike
        y = base - h + k
        x = int(round(tx(y)))
        half = int(k * 0.3)
        for dx in range(-half, half + 2):
            put(img, x + dx, y, con[0] if dx <= 0 else con[1])
    y = base - h + top_n
    # pm8 (lead-review-c7: a ladder of equal whorls): tiers of very different width (stubs, mid pads, a few long
    # drooping limbs with up-turned tips), each side its own reach, irregular spacing with real gaps
    seq = [0.5, 1.0, 0.35, 0.8, 1.35, 0.55, 0.0, 1.1, 0.45, 0.9, 1.5, 0.3, 0.75, 0.0, 1.2, 0.6, 1.0, 0.4, 1.3]
    gaps = [0, 1, 0, 5, 1, 0, 1, 0, 6, 0, 1, 0, 1, 4, 0, 1, 0, 1, 5]
    i = 0
    while y < base - 12:
        t = (y - (base - h)) / h
        x0 = int(round(tx(y)))
        env = 2.0 + 6.0 * math.sin(min(1.0, t * 1.15) * math.pi * 0.62)   # widest a little below the middle
        sz = seq[i % len(seq)]
        if sz > 0:
            for side in (-1, 1):
                asym = 0.55 + r.random() * 0.8
                reach = max(2, int(round(env * sz * asym)))
                if r.random() < 0.15:
                    reach = 2                                        # a broken stub
                thick = 3 + (sz > 0.9) + (r.random() < 0.4)
                xa = x0 if side < 0 else x0 + 1
                for k in range(1, reach + 1):
                    x = xa + side * k
                    u = k / reach
                    sag = int(round(reach * 0.18 * math.sin(u * math.pi * 0.8)))   # droop, then the tip turns up
                    yy = y + sag - (1 if u > 0.85 and reach > 4 else 0)
                    rows = max(2, thick - (1 if u > 0.7 else 0) - (r.random() < 0.2))
                    for j in range(rows):
                        c = (con[0] if side < 0 else con[1]) if j == 0 else (con[1] if j < rows - 1 else con[2])
                        put(img, x, yy + j, c)
            for dx in (-1, 0, 1, 2):                                  # collar over the trunk
                put(img, x0 + dx, y, con[1] if dx < 1 else con[2])
                put(img, x0 + dx, y + 1, con[2])
        y += 2 + gaps[i % len(gaps)] + int(t * 1.5)
        i += 1
    put(img, int(round(tx(base - h - 1))), base - h - 1, con[0])


def caribbean_pine(img, P, cx, base, h, r, tw=3, sc=1.0):
    """Caribbean pine (ref-2 left): a tall, slightly kinked trunk bare below and an open crown of a few big,
    flat-topped needle masses at irregular heights, held on short rising limbs (c6: lead-review-c5 'ladder':
    no evenly alternating tufts on 1-px rungs). c7: `tw` trunk width (a near tree is thicker)."""
    con, tr = P.ramp('near'), P.ramp('trunk')
    dk = con[min(len(con) - 1, 3)]

    def tx(y):                                                    # a gentle lean in the upper trunk
        u = (base - y) / h
        return cx + 2.0 * max(0.0, (u - 0.45) / 0.55) ** 2

    for y in range(base - h + 4, base + 1):
        x = int(tx(y))
        wy = tw + (1 if (base - y) < h * 0.25 else 0)             # c7: the bole thickens toward its foot
        for dx in range(wy):
            put(img, x + dx, y, tr[0] if dx < max(1, wy // 2 - 1) else tr[1])
    # crown masses: (height fraction from the top, side, reach px, size) spaced unevenly, the top one central
    groups = [(0.02, 0, 3, 1.3), (0.1, 1, 10, 1.0), (0.17, -1, 8, 0.95), (0.27, 1, 13, 1.15),
              (0.35, -1, 13, 1.2), (0.46, 1, 8, 0.9), (0.55, -1, 7, 0.8)]
    for gt, side, reach, size in groups:
        gy = base - h + 4 + gt * h
        x0 = int(tx(gy)) + 1
        gx = x0 + side * reach * sc * (0.85 + r.random() * 0.3)   # c7: sc = crown scale of a near tree
        gyc = gy - (reach * 0.25 if side else 0)                    # limbs rise toward the mass
        if side:
            n = max(2, int(abs(gx - x0)))
            for k in range(n + 1):                                  # a 2-px limb, rising, mostly under needles
                lx = x0 + (gx - x0) * k / n
                ly = gy + (gyc - gy) * k / n + 1
                put(img, lx, ly, tr[1])
                put(img, lx, ly + 1, tr[1])
        rx, ry = (7.5 + r.random() * 3) * size * sc, (3.0 + r.random() * 1.2) * size * sc
        nsub = int((12 + int(r.random() * 6)) * sc)
        subs = []
        for i in range(nsub):                                       # needle bunches along the outer limb
            f = 0.35 + 0.75 * r.random() if side else r.random()
            bx = x0 + (gx - x0) * f if side else gx
            subs.append((bx + (r.random() - 0.5) * rx * (0.9 if side else 1.6),
                         gyc + (gy - gyc) * (1 - f) * 0.5 + (r.random() - 0.65) * ry * 1.2,
                         (2.0 + r.random() * 2.0 * size) * sc, (1.5 + r.random() * 1.1) * sc))
        subs.sort(key=lambda q: q[1])
        for qx, qy, qrx, qry in subs:
            for y in range(int(qy - qry) - 1, int(qy + qry) + 2):
                for x in range(int(qx - qrx) - 1, int(qx + qrx) + 2):
                    nx, ny = (x + 0.5 - qx) / qrx, (y + 0.5 - qy) / qry
                    if nx * nx + ny * ny <= 1:
                        put(img, x, y, con[0] if ny < -0.35 and nx < 0.4 else con[1] if ny < 0.25 else dk)


def banana(img, P, cx, base, h):
    fe, tr = P.ramp('fern'), P.ramp('trunk')
    for y in range(base - h + 2, base + 1):
        put(img, cx, y, fe[2])
        put(img, cx + 1, y, fe[2])                      # c5: 2-px pseudostem, never a 1-px stick
    top = base - h + 2
    for dx, dy in ((-1, -1), (-2, -1), (-3, 0), (-4, 1), (1, -1), (2, -1), (3, 0), (4, 1), (0, -2), (-1, -3),
                   (1, -3), (-2, 0), (2, 0)):
        put(img, cx + dx, top + dy, fe[0] if dy < 0 else fe[1])


def belt_masses(P):
    """c6: the late-morning belt as heaped cumulus (lead-review-c5: no flat white strips with level bases).
    cloud_masses gives separate masses; each sprite is then reshaped: heaped crown (taller in the middle,
    rounded ends), a base that is not ruled (ends lifted, a few notches), and a grey shaded lower third with
    the darkest tone in a broken band at the foot, so every mass sits in the air with its own shadow."""
    # c7 (lead-review-c6: loaves with level bases): one merging belt, no open gaps, masses of very different
    # heights overlapping by more than half; the belt's foot undulates (it hugs the forest, lower where the
    # slope falls to the right); a few low wisps lie on the forest below it
    # pm10 (lead-review-pm9: a row of near-identical cotton puffs on one line): fewer, bigger masses of
    # very different size, overlapping, feet at different heights; the tallest rise over the forest's upper
    # edge under the rock (ref-4), two small front masses lower down
    from pixlib.sky import cloud_sprite
    rb = rng(419)
    masses = []
    for (bx, bw, bh, by, dp) in ((-16, 84, 24, 114, 0.2), (40, 104, 38, 109, 0.5), (124, 66, 19, 113, 0.1),
                                 (160, 104, 33, 106, 0.6), (236, 98, 22, 115, 0.3)):
        spr = cloud_sprite(P, rb, bw, bh, ramp='cloud')
        masses.append(dict(spr=spr, x=bx, y=by - bh + 1, ph=rb.random(), depth=dp))
    rw = rng(421)
    rp = P.ramp('cloud')
    wisps = []
    for wx, wy, ww, wh, sl in ():   # pm10: low wisps dropped (read as flat stickers under the big masses)
        # a mist streamer draped on the forest: a tapered lens whose middle line follows the slope and wanders,
        # thickest off-centre, ragged top, lit top row, grey underside (never a ruled bar)
        nw, nt = vnoise(int(rw.random() * 1000)), vnoise(int(rw.random() * 1000))
        hh_ = int(wh + sl + 3)
        spr = np.full((hh_, ww), -1, dtype=np.int16)
        pk = 0.3 + rw.random() * 0.25
        for x in range(ww):
            u = (x + 0.5) / ww
            env = math.sin(math.pi * min(1.0, u / (2 * pk))) if u < pk else math.sin(math.pi * (0.5 + 0.5 * (u - pk) / (1 - pk)))
            th = wh * max(0.0, env) ** 0.8 * (0.65 + 0.35 * nt(x * 0.25))
            if th < 2:
                continue
            yc = 1.5 + wh * 0.5 + u * sl + (nw(x * 0.12) - 0.5) * 1.6
            t0 = int(round(yc - th * 0.55 + (nw(x * 0.55 + 40) - 0.5) * 1.6))
            t1 = int(round(yc + th * 0.45 + (nt(x * 0.35 + 70) - 0.5) * 4.5))   # pm9: lumpy, never level underside
            if t1 - t0 < 1 or nt(x * 0.09 + 13) < 0.22:                     # and the streamer tears apart
                continue
            for y in range(max(0, t0), min(hh_, t1 + 1)):
                spr[y, x] = rp[0] if y == t0 and env > 0.5 else (rp[2] if y == t1 else rp[1])
        cols = (spr >= 0).any(axis=0)                                   # no torn scraps under 9 columns
        x = 0
        while x < ww:
            if cols[x]:
                x1 = x
                while x1 < ww and cols[x1]:
                    x1 += 1
                if x1 - x < 9:
                    spr[:, x:x1] = -1
                x = x1
            else:
                x += 1
        despeckle(spr, passes=2)
        wisps.append(dict(spr=spr, x=wx, y=wy, ph=rw.random(), depth=0.5 + rw.random() * 0.4, wisp=True))
    rp = P.ramp('cloud')
    rn = rng(420)
    for m in masses:
        s = m['spr']
        h, w = s.shape
        on = s >= 0
        n = vnoise(int(rn.random() * 1000))
        # pm9 (lead-review-pm8: flat slabs with level bases): the underside hangs in lobes of varied width
        # (a scalloped, lumpy base), each mass at its own height
        lp = 14 + rn.random() * 10   # pm10: wider, shallower lobes (V notches read as teeth)
        ph = rn.random() * lp
        m['y'] += int(rn.integers(-3, 4)) if hasattr(rn, 'integers') else int(rn.random() * 7) - 3
        for x in range(w):
            ys = np.nonzero(on[:, x])[0]
            if len(ys) == 0:
                continue
            u = (x + 0.5) / w
            # pm10: a heaped, domed crown (lower toward both ends, a few bumps), never a flat top
            dome = int(round((1 - math.sin(math.pi * u)) ** 0.9 * h * 0.55 + (n(x * 0.13 + 40) - 0.5) * 4))
            if dome > 0:
                s[:ys[0] + dome, x] = -1
                ys = np.nonzero(s[:, x] >= 0)[0]
                if len(ys) == 0:
                    continue
            top, bot = ys[0], ys[-1]
            # lift the base toward both ends (a rounded foot, never a ruled one) plus a few notches
            lift = int(round((1 - math.sin(math.pi * u)) ** 1.6 * min(5, h * 0.35) + (n(x * 0.3) > 0.78) * 1
                             + n(x * 0.08 + 3) * min(4.0, h * 0.35)          # a slow wander: no ruled foot
                             + ((1 + math.cos(2 * math.pi * (x + ph) / lp)) / 2) ** 2 * min(2.5, h * 0.2)
                             * (0.5 + n(x * 0.05 + 17))))                    # pm9: scalloped lobes
            nb = bot - lift
            s[nb + 1:bot + 1, x] = -1
            if nb <= top:
                s[:, x] = -1
                continue
            col = s[top:nb + 1, x]
            hh = nb - top + 1
            sh0 = top + int(round(hh * (0.5 + 0.12 * (n(x * 0.21 + 5) - 0.5))))   # shade line wanders
            for y in range(top, nb + 1):
                if y >= nb - (1 if n(x * 0.5 + 9) > 0.45 else 0):
                    s[y, x] = rp[3]
                elif y >= sh0:
                    s[y, x] = rp[2]
                elif s[y, x] == rp[3]:
                    s[y, x] = rp[2]
            del col
        # pm10: smooth the underside (morphological opening of the foot profile, 5 columns): no 1-2 px
        # teeth hanging down; the cut foot gets the darkest tone again
        on = s >= 0
        bots = np.array([np.nonzero(on[:, x])[0][-1] if on[:, x].any() else -1 for x in range(w)])
        big = np.where(bots < 0, 10 ** 6, bots)
        mn = np.array([big[max(0, x - 2):x + 3].min() for x in range(w)])
        op = np.array([mn[max(0, x - 2):x + 3].max() for x in range(w)])
        for x in range(w):
            if bots[x] >= 0 and op[x] < bots[x]:
                s[op[x] + 1:bots[x] + 1, x] = -1
                if s[op[x], x] >= 0:
                    s[op[x], x] = rp[3]
        despeckle(m['spr'], passes=2)            # c6: clouds are no longer under the land's despeckle pass
    masses = sorted(masses + wisps, key=lambda m: m['depth'])
    return masses


def paint_near(P, img):
    lw = P.ramp('lawn')
    m = YC >= NEAR[XX]
    d = YC - NEAR[XX]
    c = np.where(d > 16 + vnoise(82)(XC * 0.05) * 8, lw[1], lw[0])     # the hill falls away into shade
    c = np.where(d > 26 + vnoise(83)(XC * 0.05) * 6, lw[2], c)
    # the resort's gravel drive curving across the lawn, wider as it comes nearer
    py = 186 + (XC - 160) ** 2 * 0.0009 + np.sin(XC * 0.03) * 3
    c = np.where((YC > py) & (YC < py + 1.2 + (YC - 180) * 0.12), P('road'), c)
    img[m] = c[m]


class Scene:
    def __init__(self, tod):
        self.night = night = tod == 'night'
        self.P = P = Palette(PAL[tod], keep_apart=[{'far', 'forest'}, {'lawn', 'farm'}])
        img = np.zeros((H, W), dtype=np.int16)
        paint_sky(P, img, 100, calm=70)
        sky = img.copy()
        if night:
            # c7 (findings-c6: the same crescent sprite in every night scene): a thin waning crescent, lit side
            # to the east (right), tilted as seen near the equator, a crisp flat shape
            mr, mcx, mcy = 4.2, 262, 22
            moon = np.zeros((H, W), bool)
            for y in range(int(mcy - mr) - 1, int(mcy + mr) + 2):
                for x in range(int(mcx - mr) - 1, int(mcx + mr) + 2):
                    if math.hypot(x + 0.5 - mcx, y + 0.5 - mcy) <= mr and \
                            math.hypot(x + 0.5 - mcx + mr * 0.4, y + 0.5 - mcy - mr * 0.25) >= mr * 0.92:
                        moon[y, x] = True
            nb = np.zeros((H, W), int)                                   # no lone moon pixel at the horn tips
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nb += np.roll(np.roll(moon, dy, 0), dx, 1)
            img[moon & (nb >= 2)] = P('sun')
        self.moon_disc = (np.hypot(XC - 262, YC - 22) <= 5.0) if night else None
        self.skyb = img.copy()                                          # c6: sky + moon; stars twinkle in frame()
        self.stars = star_field(9, 150, 64) if night else None
        self.skyset = set(P.ramp('sky'))
        land = img.copy()
        paint_crown(P, land, night)
        paint_forest(P, land)
        # c6: the cloud belt is no longer baked into the land: frame() paints it over the finished land (under
        # the pines), so each mass can puff 1 px on its own phase in the loop; the still is frame(0)
        self.masses = belt_masses(P)        # c7 (findings-c6): the belt stays at night, moonlit (night cloud ramp)
        despeckle(land, mask=(land != sky) & (YY > 40), passes=1)       # crown and forest only
        lights = []
        paint_farm(P, land, night, lights)                               # windows are deliberate 1-px lights
        paint_near(P, land)
        r = rng(9)
        # the Perkasa hill: a Cook pine on the right, a Caribbean pine on the left, tree ferns and bananas
        tree(land, 92, int(NEAR[92]) + 2, 9, 'palm', P.ramp('fern'), P.ramp('trunk'), r)     # tree fern
        tree(land, 238, int(NEAR[238]) + 2, 8, 'palm', P.ramp('fern'), P.ramp('trunk'), r)
        banana(land, P, 120, int(NEAR[120]) + 3, 7)
        banana(land, P, 128, int(NEAR[128]) + 4, 6)
        banana(land, P, 254, int(NEAR[254]) + 3, 7)
        for sx, sh_ in ((60, 7), (66, 5), (150, 6), (196, 8), (203, 6), (270, 6)):   # lawn shrubs, varied
            tree(land, sx, int(NEAR[sx]) + 2, sh_, 'broadleaf', P.ramp('near'), P.ramp('trunk'), r)
        # c5: a ragged garden border along the lawn's crest (hibiscus/croton shrubs) hides the stems, so the
        # ferns, bananas and shrubs rise from one planted mass instead of standing as sticks on bare grass
        # c6 (handoff-4 open fault 'hedge-like'): separate dome-shaped shrubs of varied width and height,
        # overlapping in places, each lit on its upper left with a short shadow only under its middle (no
        # continuous dark base row), lawn between groups
        nr = P.ramp('near')
        hn = vnoise(331)
        rb = rng(334)
        feet = (92, 120, 128, 238, 254)
        cl = []
        for x0b, x1b in ((48, 136), (142, 212), (230, 262)):
            x = x0b + rb.random() * 3
            while x < x1b - 3:
                w = 3 + rb.random() * 4.5                                       # half-width
                hgt = 2.5 + rb.random() * 4.0
                near_foot = min(abs(x - p) for p in feet) < 7
                if near_foot or rb.random() < 0.72:
                    cl.append((x, w, hgt + (1.5 if near_foot else 0)))
                x += w * (1.1 + rb.random() * 0.9) + (0 if near_foot else rb.random() * 5)
        cl.sort(key=lambda q: q[2])                                             # low shrubs first
        for cx_, w, hgt in cl:
            for x in range(int(cx_ - w), int(cx_ + w) + 1):
                u = (x + 0.5 - cx_) / w
                if abs(u) > 1:
                    continue
                hh = int(round(hgt * math.cos(u * math.pi / 2) ** 0.8 + (hn(x * 0.9 + cx_) - 0.5) * 1.2))
                if hh <= 0:
                    continue
                yb = int(NEAR[min(W - 1, max(0, x))]) + 3
                for k in range(hh + 1):
                    y = yb - k
                    if k == 0:
                        c_ = nr[2] if abs(u) < 0.6 else nr[1]
                    elif k >= hh - 1 and u < 0.35:
                        c_ = nr[0]
                    elif u > 0.45 and k < hh - 1:
                        c_ = nr[2]
                    else:
                        c_ = nr[1]
                    put(land, x, y, c_)
        # mown lawn: two broad, soft patches of longer grass one value darker (2-D, no stripes)
        lw = P.ramp('lawn')
        lawn_m = (YY >= NEAR[XX] + 6) & (land == lw[0])
        patch_ = vnoise2(332)(XC * 0.05, YC * 0.12) > 0.66
        land[lawn_m & patch_] = lw[1]
        pre_pines = land.copy()
        # c7 (lead-review-c6: the left pine was ten houses tall yet barely nearer than the village): both pines
        # now stand truly near, at the foot of the Perkasa lawn below the frame's bottom edge (trunks run out of
        # the frame), so their size is that of the nearest things in view, not of the village's distance
        caribbean_pine(land, P, 18, H + 8, 132, rng(11), tw=4, sc=1.35)
        araucaria(land, P, 300, H + 8, 104, tw=3)
        self.base = land
        # clouds only on the forest under the rock, never over the farm hills or in front of the pines
        self.cmask = (YY < ROCK_FOOT[XX] - 4) | (YY >= FARM[XX] - 3) | (land != pre_pines)

    def frame(self, fi=0):
        img = self.skyb.copy()
        mark('sky', img)
        if self.stars is not None:
            draw_stars(self.P, img, self.stars, fi, NF, sky=self.skyset)          # whole-loop harmonics
            img[self.moon_disc] = self.skyb[self.moon_disc]         # c7: no star inside the moon's dark limb
        mark('stars', img)
        lm = self.base != self.skyb
        img[lm] = self.base[lm]
        mark('land', img)
        if self.masses is not None:
            before = img.copy()
            paint_masses(img, self.masses, fi / NF, mask=self.cmask)   # sin-periodic: no fi wrap
            ch = img != before                                          # clean the cloud edges on the forest
            zone = ch | np.roll(ch, 1, 0) | np.roll(ch, -1, 0) | np.roll(ch, 1, 1) | np.roll(ch, -1, 1)
            despeckle(img, mask=zone & ~self.cmask, passes=1)
        mark('clouds', img)
        return img


def main():
    out = sys.argv[sys.argv.index('--out') + 1]
    os.makedirs(out, exist_ok=True)
    stats = {}
    for tod in ('noon', 'night'):
        sc = Scene(tod)
        f0 = sc.frame(0)
        app, _ = save_still(sc.P, f0, out, PEAK, HOURS[tod])
        stats[tod] = dict(palette_entries=len(sc.P.cols), colours_in_frame=int(len(np.unique(f0))),
                          check=check_png(app, sc.P))
        if '--loop' in sys.argv:                              # c6: noon clouds puff in place; night stars twinkle
            frames = [sc.frame(i) for i in range(NF)]
            stats[tod]['seam_diff_pixels'] = seam_diff(frames, sc.frame(NF))
            steps = [int((frames[i] != frames[(i + 1) % NF]).sum()) for i in range(NF)]
            stats[tod]['seam_step_changed_px'] = steps[-1]
            stats[tod]['max_ordinary_step_px'] = max(steps[:-1])
            name = f'b-pixel-{PEAK}-loop.gif' if tod == 'noon' else f'b-pixel-{PEAK}-night-loop.gif'
            save_gif(sc.P, frames, os.path.join(out, name), frame_ms=FRAME_MS)
    if '--export' in sys.argv:                                   # the app's layer folder (summit-pixel-layers/1)
        from pixlib import export_scene
        exp = sys.argv[sys.argv.index('--export') + 1]
        res = export_scene(lambda tod: Scene(tod), {'noon': 'noon', 'night': 'night'}, exp, NF, FRAME_MS,
                           phases={'night': 'night', 'blue': 'night', 'dawn': 'noon', 'goldenAM': 'noon',
                                   'day': 'noon', 'goldenPM': 'noon', 'dusk': 'noon'},
                           check='--check' in sys.argv)
        stats['export'] = dict(dir=exp, differing_px=res)
    json.dump(stats, open(os.path.join(out, 'stats.json'), 'w'), indent=1)
    print(json.dumps(stats))


if __name__ == '__main__':
    main()
