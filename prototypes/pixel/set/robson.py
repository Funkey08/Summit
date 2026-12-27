"""Mount Robson (3954 m) from the lawn of the Mount Robson Visitor Centre (Highway 16, 823 m), early September.

The huge layered south face fills the gap between the dark forested valley walls: grey-blue Cambrian limestone
in gently tilted beds, snow lying on every ledge so the upper face reads as white-on-grey stripes, the summit snow
dome with a lens cap cloud on it (ref-3), the long level shoulder to the right (ref-1, ref-4) and a thin waterfall
streak down the middle of the face (ref-3).  In front: the valley's interior spruce / subalpine-fir forest with
white-trunked trembling aspens at its edge, a few just turning gold (ref-3, September), the tawny Robson meadow,
the gabled timber visitor centre on the left (ref-2) and the lawn's post-and-rail fence close in front.
Night: stars, the face lit by starlight/moonlight above the dark valley, the visitor centre's windows lit.

Run: nice uv run --with pillow --with numpy python prototypes/pixel/set/robson.py --out <dir>
"""
import argparse, json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import (W, H, layer, put, stamp, rng, vnoise, vnoise2, Palette, paint_sky, star_field, draw_stars,
                    cloud_sprite, blit, Mountain, tree, house, save_still, check_png, check_frame, mark,
                    export_scene)
from pixlib.forest import conifer_edge

PEAK = 'robson'
FRAME_MS, NF = 90, 1
FACE_BASE = 128                     # row where the face disappears behind the valley forest
FOREST_BASE = 161                   # foot of the valley forest (about 500 m away)
SNOWFIELDS = True                   # pm10: connected snowfields on the upper/mid face
CAP = False                         # c8: the lens cap read as a disc/UFO at this size; summit clear as ref-4

PAL = {
    'noon': dict(
        sky=['#3f74b8', '#4d84c4', '#5e94cd', '#74a5d6', '#8db6de', '#a9c6e2'],
        cloud=['#ffffff', '#e3e9f0', '#c2ccd8', '#9ea9b9'],
        snow=['#f7f9fc', '#dde4ee', '#b8c3d3', '#93a0b4'],
        rock=['#9da3b1', '#808797', '#686e7f', '#535868', '#3f4352'],
        wall=['#5d7470', '#4b605f', '#3c4f50', '#2f4042'],          # hazy far forest on the valley walls
        wrock=['#8a909a', '#6e7480'],                                  # bare rock high on the walls
        forest=['#4a6448', '#36503a', '#27402f', '#1b3024'],           # near spruce / subalpine fir
        aspen=['#9db35a', '#7e9744', '#5f7835'],
        gold=['#e0b84a', '#c0922f'],
        trunk=['#e4e2d8', '#a9a69a'],
        meadow=['#c4ae68', '#a99553', '#8c7d45', '#6c6337', '#504a2b'],
        roof=['#5b4a42', '#3f332e'], wall_b=['#b48a5c', '#8a6543', '#5f4632'],
        rail=['#9c8466', '#6e5a45', '#4a3c30'],
        cont=['#9a5038', '#456a86'], loco=['#c9472e', '#2c2a2a'], lawn=['#8ea650', '#76903f', '#5f7834'],
        win='#3d3a3a', star='#ffffff', star2='#dfe7f2',
    ),
    'night': dict(
        sky=['#04070f', '#080e1e', '#0c152c', '#111d3a', '#172648', '#1e3055'],
        cloud=['#7a87ac', '#5f6b90', '#485374', '#363f5b'],
        snow=['#c4d0ea', '#9eabcd', '#7884a9', '#5b6688'],
        rock=['#4c5474', '#3f4664', '#333954', '#292e45', '#202437'],
        wall=['#1f2a33', '#1a232c', '#151d25', '#11181f'],
        wrock=['#3a4258', '#2e354a'],
        forest=['#141d1c', '#101817', '#0c1312', '#090e0e'],
        aspen=['#29332a', '#202a22', '#19211b'],
        gold=['#3a3a2c', '#2e2e24'],
        trunk=['#5a5e66', '#3e424a'],
        meadow=['#3a3d36', '#30332d', '#272a25', '#1f221e', '#181a17'],
        roof=['#2a2c36', '#1e2029'], wall_b=['#3a3330', '#2c2725', '#211d1c'],
        rail=['#3a352f', '#2c2824', '#201d1a'],
        cont=['#3a352f', '#2a2c36'], loco=['#3a3330', '#1e2029'], lawn=['#30332d', '#272a25', '#1f221e'],    # night: reuse entries (no merges)
        win='#ffcf6e', star='#fff8e6', star2='#8e9ac0',
    ),
}
HOURS = {'noon': '12.00', 'night': '21.00'}


def hero_ridge(M):
    """The app's hero layer (true silhouette from the viewpoint), lightly roughened, crisp whole pixels."""
    n1, n2 = vnoise(7), vnoise(8)
    r = M.hero.copy()
    out = np.zeros(W)
    for x in range(W):
        d = abs(x - M.sx)
        rough = 0.0 if d < 4 else (n1(x / 5.0) - 0.5) * 1.6 + (n2(x / 1.8) - 0.5) * 0.7
        out[x] = round(r[x] + rough)
    return out


def paint_face(P, img, mask, M, ridge, night):
    """The layered south face: tilted beds, snow on the ledges, ribs and gullies from the summit."""
    sn, rk = P.ramp('snow'), P.ramp('rock')
    sx, sy = M.sx, M.sy
    gul, gul2 = vnoise(11), vnoise(12)
    led, gap = vnoise2(13), vnoise2(14)
    wob = vnoise(15)
    bedn, bedn2 = vnoise(16), vnoise(17)
    sfn, sfn2 = vnoise2(18), vnoise2(20)
    for x in range(W):
        top = int(ridge[x])
        for y in range(max(0, top), FOREST_BASE + 1):
            mask[y, x] = 1
            # c8: zone by a noisy depth so the zone changes never draw a ruled line across the face
            t = (y - sy) / float(FACE_BASE - sy) + (led(x / 11.0 + 70, y / 9.0 + 70) - 0.5) * 0.12
            depth = y - top                                    # rows below the local skyline
            th = math.atan2(x + 0.5 - sx, y + 0.5 - (sy - 40))
            # c8: broad ribs and gullies (few, wide), not fine radial rays
            th += (wob((y // 2) / 1.3 + 77) - 0.5) * 0.05            # c9: ragged, stepped rib edges (no beams)
            g = gul(th * 9 + 3) * 0.7 + gul2(x / 6.0) * 0.3    # >0.5 rib, <0.5 gully
            # bedding: gently tilted beds (down to the left), a slow wobble, beds thicken downwards
            b = y + 0.06 * (x - sx) + (wob(x / 13.0) - 0.5) * 2.0
            d0 = b - sy                                        # c9: bed phase from a smooth depth (noisy t curled
            t0 = min(1.0, max(0.0, d0 / float(FACE_BASE - sy)))   # the phase into rings)
            period = 4.4 + t0 * 2.4 + max(0.0, t0 - 0.3) * 2.0
            ph = (d0 / period) % 1.0
            # c9 (lead pm8: zebra of equal white bars): every bed gets its own character -- ledge thickness,
            # how long its snow runs are, and whether it is a steep bare band -- varying slowly along x
            bi = math.floor(d0 / period)
            bedv = bedn(bi * 0.93 + x / 37.0)
            bedw = bedn2(bi * 1.31 + x / 23.0 + 9)
            thick = 2 + (1 if bedv > 0.86 else 0)
            on_ledge = ph < thick / period + 0.02
            ledge_snow = led(x / (7.0 + bedw * 13.0), b / 6.0) > (0.14 + t * 0.36) and bedv > 0.22
            broken = gap(x / 5.0 + 30, b / 4.0) < 0.1 + t * 0.16
            lit = g > 0.5
            if t < 0.12 or depth < 2 and t < 0.32:
                c = sn[0] if lit else sn[1]                    # the summit dome / ice cap
                if t > 0.06 and g < 0.36:                      # c9: gully shade only (no ledge-phase bars on the dome)
                    c = sn[2]
            elif t < 0.75 and SNOWFIELDS:
                # pm10 (lead pm9: rows of equal white bars): a few long, connected snowfields lying along the
                # beds (ref-1), large at the top and shrinking down the face; the rock between them shows its
                # strata as lighter/darker beds, not as white bars; ledge tails run out of each field
                sf = sfn(x / 26.0 + 300, b / 6.5 + 300) * 0.8 + sfn2(x / 9.0 + 50, b / 3.0 + 50) * 0.2
                thr = 0.22 + max(0.0, t - 0.1) * 0.85
                tail = on_ledge and sf > thr - 0.1 - bedw * 0.08 and bedv > 0.3
                cliff = ((ph - 0.42) % 1.0) < 2.0 / period and bedv > 0.72 and \
                    gap(x / 16.0 + 60, b / 2.6) > 0.55
                if (sf > thr or tail) and not (cliff and t > 0.3):   # pm10: upper snowfields unbroken
                    c = sn[0] if (lit and t < 0.45) else sn[1] if lit else sn[2]
                    if c == sn[0] and ph < 2.0 / period and bedv > 0.5:
                        c = sn[1]                              # faint bedding under the snow (low contrast)
                    if g < 0.32:
                        c = sn[2] if t < 0.5 else rk[2]        # snow-filled couloirs high, bare low
                else:
                    c = rk[1] if lit else rk[2]
                    if bedv > 0.42 and ph < 0.4:
                        c = rk[2] if lit else rk[3]            # a darker bed (strata)
                    elif on_ledge and led(x / (10.0 + bedw * 20.0) + 90, b / 6.0) > 0.56 and t < 0.68:
                        c = sn[2] if lit else sn[3]            # old snow on a ledge, low contrast
                    if g < 0.3:
                        c = rk[3]
            elif t < 0.38:
                # c9 upper face mostly white (ref-1): rock shows in a few short, uneven cliff bands only
                ct = min(2 + (1 if bedw > 0.7 else 0) + int(max(0.0, t - 0.22) * 14), int(period) - 2)
                cliff = ((ph - 0.42) % 1.0) < ct / period and bedv > 0.45 - max(0.0, t - 0.2) * 2.5 and \
                    gap(x / (6.0 + bedw * 12.0) + 60, b / 2.6) > 0.58 - max(0.0, t - 0.15) * 2.4
                if cliff:
                    c = rk[1] if lit else rk[2]
                    if g < 0.3:
                        c = rk[3]                              # deep gully shadow in the band
                else:
                    c = sn[0] if lit else sn[1]
                    if g < 0.3:
                        c = sn[2]                              # shaded snow in the gullies
            elif t < 0.75:
                # mid face: grey rock walls, snow on ledges of varied length; some steep beds bare
                if on_ledge and ledge_snow and not broken and g > 0.38:   # c9: gullies shed their snow
                    c = sn[1] if (lit and bedw > 0.45) else sn[2]   # c9: most mid ledges in shaded snow (less zebra)
                    if False:                                  # (c9: bright sn0 ledges read as white bars)
                        c = sn[0]                              # fresh, broad ledges just below the white
                else:
                    c = rk[1] if lit else rk[2]
                    if lit and bedw < 0.3:
                        c = rk[2]                              # c9: a steep darker cliff band (ref-1 layering)
                    if g < 0.32:
                        c = rk[3]
            else:
                # lower face: dark rock in haze, sparse old snow
                if on_ledge and led(x / (6.0 + bedw * 10.0), b / 6.0) > 0.5 and bedv > 0.3 and not broken and t < 0.95:
                    c = sn[2]
                else:
                    c = rk[2] if lit else rk[3]
            img[y, x] = c
    # c9 (ref-1): triangular buttresses on the lower face between the gullies -- a crest line from an apex
    # widening down to the forest, lit facet left, shaded facet right, ragged 2-row stepped edges, different
    # sizes; ledge snow carries across them in the facet's own light
    bn = vnoise(19)
    snow_set = set(sn)
    for bx, ay, hw, sl in ((-52, 96, 0.55, 0.8), (-22, 101, 0.75, 1.1), (30, 99, 0.6, 0.9), (63, 104, 0.8, 1.3),
                           (92, 108, 0.5, 0.7)):
        ax = int(sx) + bx
        for y in range(ay, FACE_BASE + 1):
            dy = y - ay
            jit = (bn((y // 2) / 1.7 + bx) - 0.5) * 2.4
            xl = int(round(ax - dy * hw * 1.15 + jit))
            xr = int(round(ax + dy * hw * sl + jit * 0.7))
            crest = ax + int(round(dy * (sl - 1.15) * hw * 0.25))
            for x in range(max(0, xl), min(W, xr + 1)):
                if not mask[y, x] or y < ridge[x] + 3:
                    continue
                cur = int(img[y, x])
                if x <= crest:
                    img[y, x] = sn[1] if cur in snow_set else rk[1]
                else:
                    img[y, x] = sn[2] if cur in snow_set else (rk[3] if x >= xr - 1 and dy > 6 else rk[2])
    # pm10: clean 1-row horizontal scratches on the face (a pixel whose upper and lower neighbours agree and
    # differ from it, in a run of >= 3): beds/ledges keep >= 2 rows (pixlib strict h measure)
    for y in range(int(sy) + 2, FOREST_BASE):
        run = 0
        for x in range(W + 1):
            hit = x < W and mask[y, x] and mask[y - 1, x] and mask[y + 1, x] and img[y - 1, x] == img[y + 1, x] \
                and img[y, x] != img[y - 1, x]
            if hit:
                run += 1
            else:
                if run >= 3:
                    for xx in range(x - run, x):
                        img[y, xx] = img[y - 1, xx]
                run = 0
    # the summit's hanging ice cliff under the dome's right flank (ref-3, ref-4): a short blue-grey step
    for x in range(0):                                         # pm10: the 2-row ice step read as a bar
        y0 = int(ridge[x]) + 5 + (x - int(sx) - 6) // 6
        for y in (y0, y0 + 1):
            if mask[y, x]:
                img[y, x] = sn[3]
    # the waterfall streak in the central gully (ref-3): 2 px wide, broken
    # pm10 (lead pm9: the streak read as a crack down the face): dropped
    wx = int(sx) + 4
    for y in range(0):
        if y in (int(sy) + 47, int(sy) + 48, int(sy) + 58):   # c8: two short breaks only (no dash line)
            continue
        xx = wx + int(round((y - sy) * 0.04 + (wob(y / 7.0 + 40) - 0.5) * 4.5))   # c9: gentle drift, no lightning zigzag
        for d in (0, 1):
            img[y, xx + d] = sn[1] if d == 0 else sn[2]


def paint_walls(P, img, M, night):
    """The valley walls (near ridge layer): hazy dark forest, bare grey rock and snow gullies high up."""
    wl, wr = P.ramp('wall'), P.ramp('wrock')
    sn = P.ramp('snow')
    ridge = np.round(M.ridges[3]).astype(int)
    n = vnoise2(21)
    side = np.where(np.arange(W) < 190, 0, 1)
    for x in range(W):
        top = ridge[x]
        for y in range(max(0, top), FOREST_BASE):
            d = y - top
            # c8: calm broad stands (no camo): low-frequency value in 2x2 cells, a gentle slope-wise lean
            xs, ys = x // 2 * 2, y // 2 * 2
            lean = 0.5 if side[x] == 0 else -0.5
            v = n(xs / 11.0 + ys * lean / 11.0, ys / 5.0) * 0.9 + n(xs / 4.0 + 90, ys / 3.0 + 90) * 0.1   # pm10: calmer stands
            # bare rock above the treeline where the wall is high (left wall, upper right)
            if top < 96 and y < 90 + (v - 0.5) * 8 and d < 26:
                # c8: bare rock as long slope-wise streaks (scree and ribs), no brick-like patches
                sv = n(xs / 3.0 + ys * lean * 0.9 / 3.0 + 200, ys / 14.0 + 200)
                c = wr[0] if sv > 0.52 else wr[1]
                if sv > 0.8 and d > 4:
                    c = sn[2]                                 # snow lingering in the gullies
            else:
                c = wl[0] if v > 0.68 else wl[1] if v > 0.4 else wl[2]
                if d > 40:
                    c = wl[1] if v > 0.6 else wl[2] if v > 0.3 else wl[3]
            img[y, x] = c
    # a few conifer spires along the forested wall skyline (never on the rock tops)
    msk = np.zeros((H, W), dtype=bool)
    for x in range(W):
        if ridge[x] >= 92:
            msk[: ridge[x] + 2, x] = True
    conifer_edge(img, 0, W, ridge + 1, wl[2], seed=23, height=(2, 4), width=3, group=(2, 5), gap=(3, 9),
                 spacing=(2, 3), mask=msk, fill=1)
    return ridge


def paint_forest(P, img, night):
    """Valley-floor forest: tall dark spruce and subalpine fir, white-trunked aspens at the front edge."""
    fo = P.ramp('forest')
    base = np.full(W, 146, dtype=np.int64)
    nb = vnoise(31)
    for x in range(W):
        base[x] = 146 + int((nb(x / 14.0) - 0.5) * 8)
    sn2 = vnoise2(32)
    for x in range(W):
        for y in range(base[x], FOREST_BASE + 1):
            img[y, x] = fo[2]
    # tall spires of spruce and subalpine fir, grouped, each its own height
    tops = conifer_edge(img, 0, W, base, fo[2], seed=33, height=(9, 24), width=5, group=(3, 8), gap=(1, 5),
                        spacing=(3, 5), lit=fo[1], lit_side=-1, envelope=0.55, fill=3)
    # a lower second row in front, a step lighter, so the stand has depth
    base2 = base + 6
    conifer_edge(img, 0, W, base2, fo[1], seed=35, height=(5, 12), width=5, group=(2, 5), gap=(4, 12),
                 spacing=(3, 4), lit=fo[0], lit_side=-1, envelope=0.6, fill=2)
    for x in range(W):
        for y in range(base2[x] + 1, FOREST_BASE + 1):
            if img[y, x] == fo[2] or y > base2[x] + 3:
                # c8: dark trunk-space shadows as soft stand masses (no regular diagonal hatching)
                img[y, x] = fo[3] if sn2(x // 2 * 2 / 5.0, y // 2 * 2 / 3.0) > 0.62 else fo[2]
    return tops


def paint_aspens(P, img, r, night, front=False):
    """Trembling aspens at the forest's front edge (ref-3): pale trunks, round light crowns, a few gold.
    front=False draws the groves behind the railway, front=True the ones standing forward in the meadow."""
    r = rng(51)
    asp, gold, tr = P.ramp('aspen'), P.ramp('gold'), P.ramp('trunk')
    # c9 (lead pm8: near-identical lollipops on one line): aspen clones as groves of very different size and
    # depth -- broad canopies behind the railway at the forest edge, and nearer groves standing out in the
    # meadow in front of the train, larger with nearness; trees inside a grove on staggered feet, drawn back
    # to front so crowns merge into one ragged canopy with a few taller stems
    # (x0, width, trees, rows in front of the forest foot); fwd >= 3 stands in front of the train
    groups = ((2, 26, 8, 0), (98, 7, 2, 1), (128, 20, 6, 0), (212, 9, 3, 1), (246, 34, 10, 0),
              (60, 15, 4, 5), (176, 26, 6, 9), (268, 13, 3, 4), (150, 5, 1, 3))
    for gi, (gx, gw, n, fwd) in enumerate(groups):
        tgt = img if (fwd >= 3) == front else layer()
        clone_gold = r.random() < 0.4
        s = 1.0 + fwd * 0.06                                   # nearer groves are larger
        trees = []
        for k in range(n):
            x = gx + int((k + 0.15 + r.random() * 0.7) / n * gw)
            yb = FOREST_BASE + fwd + int(r.random() * (2 + fwd * 0.5))
            if fwd < 3:
                yb = min(yb, FOREST_BASE)                      # behind the train: feet never peek under the rails
            mid = 1.0 - abs((x - gx) / max(1.0, gw) - 0.5) * 1.2
            h = int((9 + r.random() * 11) * (0.65 + 0.55 * mid) * s)
            trees.append((yb, x, h, r.random(), r.random(), r.random(), int(r.random() * 9999)))
        trees.sort()
        for (yb, x, h, ra, rb_, rc_, seed) in trees:
            turned = clone_gold and ra < 0.85
            ramp = [gold[0], gold[1], P('meadow', 2)] if turned else asp
            ch = int(h * (0.72 + rb_ * 0.16))                  # crown over the upper 3/4: no stilts
            for y in range(yb - h + ch // 2, yb + 1):           # 2-px pale trunk
                put(tgt, x, y, tr[0])
                put(tgt, x + 1, y, tr[1])
            cx, cy = x + 0.5 + (rc_ - 0.5) * 1.5, yb - h + ch / 2.0
            rx, ry = (2.2 + rc_ * 1.8) * s, ch / 2.0
            nz = vnoise(seed)
            for yy in range(int(cy - ry) - 1, int(cy + ry) + 2):
                for xx in range(int(cx - rx) - 2, int(cx + rx) + 3):
                    u, v = (xx + 0.5 - cx) / rx, (yy + 0.5 - cy) / ry
                    rr_ = 1.0 + (nz(math.atan2(v, u) * 2.5 + 5) - 0.5) * 0.45
                    if u * u + v * v <= rr_:
                        c = ramp[0] if (u * 0.7 + v * 0.7) < -0.25 else ramp[1] if v < 0.45 else ramp[2]
                        put(tgt, xx, yy, c)
            put(tgt, x, yb - h + ch, tr[0])


def paint_meadow(P, img, night):
    mw = P.ramp('meadow')
    n = vnoise2(41)
    for y in range(FOREST_BASE + 1, H):
        yq = (y - FOREST_BASE - 1) // 2 * 2 + FOREST_BASE + 1        # c8: whole 2-row steps (no 1-row streaks)
        d = (yq - FOREST_BASE) / float(H - FOREST_BASE)
        for x in range(W):
            v = n((x + yq * 0.8) / (11.0 + d * 8), yq / (5.5 + d * 7)) + d * 0.9   # c9: sheared patches, not level stripes
            img[y, x] = mw[0] if v < 0.48 else mw[1] if v < 0.95 else mw[2] if v < 1.4 else mw[3]
    # c8: the mown visitor-centre lawn in front (notes, ref-2): a green apron with a gently curved far edge
    lw = P.ramp('lawn')
    ln = vnoise(47)
    ln2 = vnoise2(48)
    lawn_top = []
    for x in range(W):
        # c9 (lead pm8: stacked horizontal ground bands): the lawn's far edge sweeps in a long curve, high by
        # the centre on the left and falling away to the right, with one bay, so no band runs level across
        ss = min(1.0, max(0.0, (x - 40) / 260.0))
        top = int(round(176 + 22 * ss * ss * (3 - 2 * ss) + 4 * math.sin(x / 38.0 + 1.0)
                        - 5 * math.exp(-((x - 150) / 22.0) ** 2) + (ln(x / 9.0) - 0.5) * 2.4))
        lawn_top.append(top)
        for y in range(top, H):
            v = ln2(x / 12.0, (y // 2 * 2) / 4.0) + (y - top) * 0.02
            img[y, x] = lw[0] if v < 0.55 else lw[1] if v < 0.95 else lw[2]
    # the meadow's near edge: grass clumps a step darker, standing up (no flat stripe)
    rg = rng(43)
    for k in range(70):
        y = int(FOREST_BASE + 8 + rg.random() ** 0.6 * (H - FOREST_BASE - 8))
        x = int(rg.random() * W)
        if y >= lawn_top[x] - 1:
            continue                                        # the lawn is mown: no tall clumps on it
        d = (y - FOREST_BASE) / float(H - FOREST_BASE)
        w = 2 + int(d * 6 + rg.random() * 3)
        h = 2 + int(d * 4 * rg.random())
        for i in range(w):
            hh = max(1, int(round(h * math.sin(math.pi * (i + 0.5) / w) ** 0.5)))
            for j in range(hh + 1):
                put(img, x + i, y - j, mw[3] if j == 0 else (mw[1] if i < w / 2 else mw[2]))


def paint_train(P, img, night, lights):
    """A CN double-stack freight on the valley floor at the forest's foot (scene intent; ~500 m away: a 6 m
    stack is ~5 px, a 22 m locomotive ~16 px).  Containers in muted, varied colours; two locomotives east."""
    ct, lo, wr, rl = P.ramp('cont'), P.ramp('loco'), P.ramp('wrock'), P.ramp('rail')
    rb = P.ramp('roof')
    base = FOREST_BASE + 1
    for x in range(84, W):                                    # ballast: 2 rows, no ruled hairline
        img[base, x] = wr[1]
        img[base + 1, x] = rl[2] if x % 5 else wr[1]
    rc = rng(61)
    cols = [ct[0], ct[1], wr[0], P('meadow', 3), ct[0], rb[0], ct[1], wr[0]]
    # pm10 (lead pm9: light the train): the two locomotives lead WEST at the left end, in the open between
    # the aspen groves (at the east end the front grove and the near spruce hid them), then the wells
    for lx in (88, 105):
        for i in range(16):
            img[base - 1, lx + i] = rb[1]
            for j in (2, 3, 4):
                img[base - j, lx + i] = lo[0] if j < 4 or i < 3 else lo[1]
            if i < 4:
                img[base - 5, lx + i] = lo[1]
        if night:
            for i in (1, 2):
                img[base - 4, lx + i] = P('win')                # lit cab windows
        if lx == 88:
            img[base - 4, lx] = P('win')
            if night:
                for (hx, hy) in ((lx - 1, base - 3), (lx - 1, base - 4), (lx, base - 3)):
                    img[hy, hx] = P('win')                      # the headlight on the nose
                lights.append((lx, base - 4))
    x = 122
    while x < 288:
        wlen = 9
        lo_c, up_c = cols[int(rc.random() * len(cols))], cols[int(rc.random() * len(cols))]
        for i in range(wlen):
            img[base - 1, x + i] = rb[1]                      # well car frame + wheels
            for j in (2, 3):
                img[base - j, x + i] = lo_c if i < wlen - 1 else rb[1]
            if rc.random() < 0.92 or i:                       # an occasional empty top slot
                for j in (4, 5):
                    img[base - j, x + i] = up_c if i < wlen - 1 else rb[1]
        for j in (1, 2):
            img[base - j, x + wlen] = rb[1]                   # coupler: no background shows between wells
        x += wlen + 1


def paint_lane(P, img):
    """The visitor-centre access lane (ref-2): asphalt curving from the near lawn up to the building, a
    diagonal that breaks the stacked horizontal land bands; width by perspective, a pale verge on its lit side."""
    wr, mw = P.ramp('wrock'), P.ramp('meadow')
    for y in range(FOREST_BASE + 4, H):
        t = (y - (FOREST_BASE + 4)) / float(H - FOREST_BASE - 4)      # 0 far (at the centre), 1 near
        cx = 48 + 84 * t ** 2.4 - 6 * math.sin(t * math.pi)   # comes toward the camera near the bottom
        w = 2 + 44 * t ** 2.2
        x0, x1 = int(round(cx - w / 2)), int(round(cx + w / 2))
        for x in range(x0, x1 + 1):
            put(img, x, y, wr[1])
        if w > 5:
            pass                                                     # pm10: the 1-px verge read as a dotted line
            put(img, x0, y, wr[0])


def paint_centre(P, img, night, lights):
    """The visitor centre (ref-2): a long low gabled timber building on the meadow's far edge, left."""
    rf, wb = P.ramp('roof'), P.ramp('wall_b')
    x0, x1, base = 22, 52, FOREST_BASE + 3
    wall_h, roof_h = 4, 5
    for x in range(x0, x1):
        for y in range(base - wall_h + 1, base + 1):
            c = wb[0] if x < x1 - 5 else wb[1]
            if y == base:
                c = wb[2]
            img[y, x] = c
    # windows: a row of 2x2 panes
    for wx in range(x0 + 3, x1 - 6, 5):
        for dy in (0, 1):
            for dx in (0, 1):
                img[base - 2 + dy, wx + dx] = P('win')
        if night:
            lights.append((wx, base - 2))
    # c8: the steep gable roof seen from the front-left (ref-2): the long roof plane over the facade (eave
    # 1 px proud, darker eave row), the gable end on the right as a timber triangle under the roof edge
    ge = 8                                                     # width of the gable end (the side wall)
    for x in range(x1 - ge, x1):
        for y in range(base - wall_h + 1, base + 1):
            img[y, x] = wb[1] if y < base else wb[2]
    for j in range(roof_h):
        y = base - wall_h - j
        xa = x0 - 1 + j // 2
        xb = x1 - ge + j                                      # roof plane meets the gable's sloping edge
        for x in range(xa, xb + 1):
            img[y, x] = rf[1] if j == 0 else rf[0]
        # the gable triangle: from the roof edge to the far corner, narrowing upward
        for x in range(xb + 1, x1 - j):
            img[y, x] = wb[1]
        if x1 - j - 1 > xb:
            img[y, x1 - j] = rf[1]                            # far barge board
    if night:
        img[base - 2, x1 - 4] = P('win')                      # a lit door light on the gable end
        lights.append((x1 - 4, base - 2))


def paint_near_spruce(P, img, cx=309, base=208, top=74):
    """A near Engelmann spruce at the right frame edge (behind the lawn fence): a narrow dark spire of
    irregular drooping tiers, each tier its own width and depth, a few trunk gaps, lit left. It frames the
    view and puts one element in front of the valley walls (taste: 'some elements in the foreground')."""
    fo = P.ramp('forest')
    rs = rng(91)
    h = base - top
    y = top
    tiers = []
    while y < base:
        th = 5 + int(rs.random() * 5)
        tiers.append((y, th, 0.75 + rs.random() * 0.5))
        y += th
    for (ty, th, wf) in tiers:
        k0 = (ty - top) / float(h)
        for j in range(th):
            yy = ty + j
            if yy >= H:
                break
            k = (yy - top) / float(h)
            env = 2.0 + 26.0 * k ** 0.95                       # spire envelope
            half = env * wf * (0.55 + 0.45 * (j + 1) / th)       # each tier flares toward its drooping foot
            for side in (-1, 1):
                tip = half * (1.0 + 0.25 * rs.random()) if j == th - 1 else half
                for d in range(int(tip) + 1):
                    x = cx + side * d
                    if side < 0:
                        c = (fo[0] if (d >= tip - 2 and j < th - 2) else fo[1]) if (d > tip * 0.5 and j < th - 1) else fo[2]
                    else:
                        c = fo[3] if d > tip * 0.3 else fo[2]
                    put(img, x, yy, c)
            # the drooping tier foot: 2-px hanging branch tips at uneven spacing (c9: no 1-px dotted row)
            if j == th - 1:
                d = int(half * 0.35) + int(rs.random() * 3)
                while d < int(half):
                    for s in (-1, 1):
                        put(img, cx + s * d, yy + 1, fo[3])
                        put(img, cx + s * (d + 1), yy + 1, fo[3])
                    d += 5 + int(rs.random() * 3)
    # the leader at the top: 2 px wide, 3 rows
    for j in range(1, 4):
        put(img, cx, top - j, fo[2])
        put(img, cx + 1, top - j, fo[3])


def paint_fence(P, img):
    """The lawn's post-and-rail fence close in front (ref-2), running in from the right; 1.2 m at ~20 m."""
    rl = P.ramp('rail')
    posts = [(150, 196, 10), (196, 198, 13), (250, 201, 16), (312, 204, 19)]
    for (xa, ya, ha), (xb, yb, hb) in zip(posts, posts[1:]):
        for frac in (0.35, 0.78):
            for x in range(xa, xb + 1):
                f = (x - xa) / float(xb - xa)
                ytop = (ya - ha * frac) * (1 - f) + (yb - hb * frac) * f
                th = 2 if x < 230 else 3
                for k in range(th):
                    put(img, x, int(round(ytop)) + k, rl[0] if k == 0 else rl[1])
    for x, yb, h in posts:
        w = 3 if h < 15 else 4
        for y in range(yb - h, yb + 1):
            for i in range(w):
                put(img, x - w // 2 + i, y, rl[0] if i == 0 else (rl[2] if i == w - 1 else rl[1]))
        for i in range(w):
            put(img, x - w // 2 + i, yb - h - 1, rl[1])


def cap_cloud(P, img, M, r):
    """The lens cap cloud resting just above the summit dome (ref-3): smooth lit top, shaded curved base."""
    cl = P.ramp('cloud')
    cx = M.sx + 3
    cy = min(M.ridge_top if hasattr(M, 'ridge_top') else M.sy, M.sy) + 1.5   # c8: base overlaps the dome
    rx, ry = 17.0, 7.5                          # c8: a tall smooth cap (ref-3), not a thin disc
    nz = vnoise(317)
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            u, v = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            if v < 0:
                rr_ = 1.0 + (nz(u * 3 + 2) - 0.5) * 0.18
                inside = u * u + (v * 1.0) ** 2 <= rr_ and (abs(u) < 0.98)
            else:
                inside = abs(u) <= 1.0 and v <= 0.32 * (1 - u * u) ** 0.8
            if inside:
                c = cl[0] if (v < -0.4 and u < 0.3) else cl[1] if v < 0.0 else cl[2]
                if v > 0.18 or (u > 0.7 and v > -0.3):
                    c = cl[2] if v <= 0.18 else cl[3]
                put(img, x, y, c)


class Scene:
    def __init__(self, tod):
        self.night = night = tod == 'night'
        self.P = P = Palette(PAL[tod], keep_apart=[{'rock', 'wall'}, {'forest', 'wall'}])
        self.M = M = Mountain(PEAK)
        self.sky = layer()
        paint_sky(P, self.sky, FACE_BASE, calm=70, clamp=True)
        self.skyset = set(P.ramp('sky'))
        r = rng(19)
        self.clouds = []
        if True:
            for (x, y, w, h) in ((236, 24, 38, 10), (6, 104, 30, 7)):   # pm10: one corner puff (two read as a pair)
                self.clouds.append(dict(x=x, y=y, spr=cloud_sprite(P, r, w, h)))
        self.land = layer()
        self.mask = np.zeros((H, W), dtype=np.uint8)
        self.ridge = hero_ridge(M)
        M.ridge_top = float(self.ridge[int(M.sx) - 2:int(M.sx) + 3].min())
        paint_face(P, self.land, self.mask, M, self.ridge, night)
        self.cap = layer()
        cap_cloud(P, self.cap, M, r)
        self.walls = layer()
        self.wall_ridge = paint_walls(P, self.walls, M, night)
        self.near = layer()
        self.lights = []
        paint_forest(P, self.near, night)
        paint_meadow(P, self.near, night)
        paint_aspens(P, self.near, rng(51), night)
        paint_train(P, self.near, night, self.lights)
        paint_aspens(P, self.near, None, night, front=True)
        paint_lane(P, self.near)
        paint_centre(P, self.near, night, self.lights)
        self.fg = layer()
        paint_near_spruce(P, self.fg)
        paint_fence(P, self.fg)
        self.stars = star_field(5, 140, 120)

    def frame(self, fi):
        P, night, M = self.P, self.night, self.M
        img = self.sky.copy()
        mark('sky', img)
        if night:
            below = np.minimum(np.minimum(self.ridge, self.wall_ridge), H - 1).astype(int)
            draw_stars(P, img, self.stars, fi, max(1, NF), below=below, sky=self.skyset)
        mark('stars', img)
        for c in self.clouds:
            blit(img, c['spr'], c['x'], c['y'])
        mark('clouds-back', img)
        stamp(img, self.land)
        if CAP:
            stamp(img, self.cap)
        mark('hero', img)
        stamp(img, self.walls)
        mark('walls', img)
        stamp(img, self.near)
        mark('near', img)
        stamp(img, self.fg)
        mark('foreground', img)
        return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--export', default=None)
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.export:
        print('export', export_scene(lambda tod: Scene(tod), {'noon': 'noon', 'night': 'night'}, a.export, NF,
                                     FRAME_MS, check=a.check))
    stats = {}
    for tod in ('noon', 'night'):
        sc = Scene(tod)
        f0 = sc.frame(0)
        app, _ = save_still(sc.P, f0, a.out, PEAK, HOURS[tod])
        stats[tod] = dict(check_frame(sc.P, f0), **check_png(app, sc.P))
    json.dump(stats, open(os.path.join(a.out, 'stats.json'), 'w'), indent=1)
    print(json.dumps(stats))


if __name__ == '__main__':
    main()
