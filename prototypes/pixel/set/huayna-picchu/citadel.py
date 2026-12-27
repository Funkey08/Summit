"""Machu Picchu citadel + terraces for huayna-picchu.py (slot 3, eve c2): the real layout from the photos.

Main Plaza (long lawn on two levels) in the middle; the Hanan (upper, left) and Hurin (lower, right) sectors as a
few long rows of roofless houses following the contour with grass terraces between them; the Temple of the Sun's
curved wall; the Intihuatana hill as a small terraced knoll; big trapezoid doorways; some thatched roofs.
"""
import numpy as np
from pixlib import W, H, rng, vnoise, put


def citadel(land, P, sad_top, n2):
    gr, wl, th, fo = P.ramp('grass'), P.ramp('wall'), P.ramp('thatch'), P.ramp('forest')
    win = P('win')
    rc = rng(302)
    jr = rng(303)
    occ = np.zeros((H, W), dtype=bool)

    def setp(x, y, c, claim=True):
        if 0 <= x < W and 0 <= y < H:
            land[y, x] = c
            if claim:
                occ[y, x] = True

    # 1. the Main Plaza: a long trapezoid lawn on two levels (upper narrower), a 2-row grass step between
    for y in range(149, 163):
        xa = 150 + (y - 149) // 3
        xb = 207 - (y - 149) // 4
        for x in range(xa, xb):
            if y in (155, 156):
                c = gr[2]                                   # the step between the two plaza levels
            else:
                c = gr[0] if (y < 155 or (x + y) % 9) else gr[1]
            setp(x, y, c)

    # 2. house rows following the contour: (x0, x1, y at centre, sag, depth, thatched rooms)
    rows = [
        # Hanan (upper sector, left of the plaza): higher, four rows stepping down the contour
        (134, 151, 141, 1, 7), (108, 150, 149, 2, 7), (110, 149, 157, 3, 7), (114, 150, 165, 3, 6),
        # Hurin (lower sector, right of the plaza): lower, longer rows
        (210, 252, 144, 2, 7), (208, 264, 152, 3, 7), (206, 260, 160, 4, 7), (212, 254, 168, 3, 6),
        # houses below the plaza, a short ragged row
        (156, 204, 165, 2, 6),
    ]
    roofs, roof_rows = [], []
    for ri, (x0, x1, yc, sag, dep) in enumerate(rows):
        xm = (x0 + x1) / 2.0
        yof = lambda x: int(round(yc + sag * ((x - xm) / ((x1 - x0) / 2.0)) ** 2))
        # the grass terrace strip in front of the row (lighter tops), 2 rows, ragged ends
        for x in range(x0 - 2, x1 + 2):
            y = yof(x) + dep
            for j in range(2):
                if not occ[y + j, x]:
                    setp(x, y + j, gr[1] if j == 0 else gr[2], claim=False)
        x = x0 + int(rc.random() * 3)
        while x < x1 - 4:
            w = 7 + int(rc.random() * 7)
            w = min(w, x1 - x)
            if rc.random() < 0.14 and w > 5:                 # a gap: a ruined room, grass inside
                x += w // 2
                continue
            y0 = yof(x + w // 2) + (1 if jr.random() > 0.8 else 0)
            tone = rc.random()
            rdep = dep + (1 if tone > 0.7 else 0) - (1 if tone < 0.12 else 0)   # rooms of different depth
            broken = 0.3 < tone < 0.45 and w >= 8                            # a fallen stretch of wall top
            stepped = 0.5 < tone < 0.68 and w >= 8                          # a stepped gable wall
            lit_top = wl[0] if tone < 0.45 else wl[1]
            for xx in range(x, x + w):
                for yy in range(y0, y0 + rdep):
                    d = yy - y0
                    if occ[yy, xx]:
                        continue
                    if d == 0 and stepped and xx >= x + w // 2:
                        continue                                      # the wall steps down with the slope
                    if d < 2:
                        c = lit_top                                   # thick wall tops, 2 rows
                        if broken and x + w // 2 - 1 <= xx <= x + w // 2 + 1:
                            c = gr[1] if d == 0 else wl[2]
                    elif d == 2 and xx - x >= 2:
                        c = wl[2]                                     # back wall's inner face
                    elif d >= rdep - 2:
                        c = wl[1] if xx < x + w - 2 else wl[2]        # front wall face, end in shade
                    elif xx - x < 2:
                        c = lit_top                                   # cross wall, 2 px
                    else:
                        c = gr[2] if tone < 0.55 else gr[3] if tone < 0.8 else wl[2]   # roofless floors, grass-grown
                    setp(xx, yy, c)
            # one big trapezoid doorway in the front face of wider rooms
            if w >= 9 and rc.random() < 0.45:
                dx = x + w // 2
                for (yy, a, b) in ((y0 + rdep - 2, dx - 1, dx + 1), (y0 + rdep - 1, dx - 1, dx + 2)):
                    for xx in range(a, b + 1):
                        setp(xx, yy, win)
            g = rc.random()
            if g < 0.34 and w >= 7 and len(roofs) < 5 and roof_rows.count(ri) < 1 and all(abs(x - r_[0]) > 14 for r_ in roofs):   # one re-thatched house per row
                roofs.append((x, y0, w))
                roof_rows.append(ri)
            elif g < 0.55:                                   # a pointed stone gable on the cross wall
                gx = x + 1
                for k in range(1, 4):
                    for xx in range(gx - 3 + k, gx + 4 - k):
                        if not occ[y0 - k, xx] or k == 1:
                            setp(xx, y0 - k, wl[0] if xx <= gx else wl[1])
            x += w
    # thatched (re-roofed) houses: steep hipped ichu roofs over a few rooms, shaggy eave
    for (hx, hy, w) in roofs:
        for k in range(5):
            for xx in range(hx - 1 + k, hx + w + 1 - k):
                setp(xx, hy + 1 - k, th[0] if xx < hx + w // 2 + 1 else th[1])
        for xx in range(hx - 1, hx + w + 1):
            setp(xx, hy + 2, th[2] if xx % 2 else th[1])

    # 3. the Temple of the Sun: the curved (torreon) wall of fitted blocks, a D shape at the Hanan's foot
    tx, ty, tr = 140, 175, 7.0
    for yy in range(int(ty - 5), ty + 2):
        for xx in range(int(tx - tr) - 1, int(tx + tr) + 2):
            u, v = (xx + 0.5 - tx) / tr, (yy + 0.5 - ty) / 5.0
            if u * u + v * v <= 1.0 or (yy >= ty and abs(u) <= 1.0):
                ring = (u * u + v * v) > 0.42 or yy >= ty
                if yy < ty - 1 and not ring:
                    c = wl[3]                                         # the open interior of the tower
                else:
                    c = wl[0] if u < -0.2 else wl[1] if u < 0.5 else wl[2]   # curved wall, lit to the west
                setp(xx, yy, c)
    for xx in range(int(tx - 1), int(tx + 2)):                      # a trapezoid window in the curved wall
        setp(xx, ty, win)
        setp(xx, ty + 1, win)
    for xx in range(int(tx - tr) - 1, int(tx + tr) + 2):            # its base course, a 2-row shadow
        setp(xx, ty + 2, wl[2])
        setp(xx, ty + 3, gr[3])

    # 4. the Intihuatana hill: a small terraced knoll at the citadel's upper left, three ring terraces
    kx, kb = 124, 145
    for i, (hw, top) in enumerate(((13, kb - 2), (9, kb - 5), (6, kb - 8), (2, kb - 10))):
        for xx in range(kx - hw, kx + hw + 1):
            for yy in range(top, top + 3):
                if yy >= sad_top[xx] - 4:
                    lit = xx < kx + hw // 3
                    c = (gr[0] if lit else gr[1]) if yy == top else (wl[1] if lit else wl[2])
                    if i == 3:
                        c = wl[0] if xx <= kx else wl[1]           # the carved stone on top
                    setp(xx, yy, c)

    # 5. a few trees in the gaps (a lone tree by the plaza, a couple at the terrace edges)
    for (tx_, tb, tr_) in ((211, 149, 3.2), (148, 160, 2.6), (262, 160, 2.8)):
        for yy in range(int(tb - tr_ * 2.2), tb + 1):
            for xx in range(int(tx_ - tr_) - 1, int(tx_ + tr_) + 2):
                u, v = (xx + 0.5 - tx_) / tr_, (yy + 0.5 - (tb - tr_ * 1.2 - 1)) / (tr_ * 0.95)
                if u * u + v * v <= 1.0:
                    setp(xx, yy, fo[0] if (u + 0.3) ** 2 + (v + 0.4) ** 2 < 0.3 else fo[1] if u + v < 0.4 else fo[2])
        for yy in range(int(tb - 1), tb + 1):
            setp(int(tx_), yy, P('trunk'))
            setp(int(tx_) + 1, yy, P('trunk'))
    return occ


def terraces(land, P, occ, n2):
    """Agricultural terraces: varied heights and lengths along the contour, ragged ends, lit grass tops over
    shaded stone risers, a few whole terraces in shade."""
    gr, wl = P.ramp('grass'), P.ramp('wall')
    tn = vnoise(77)
    r = rng(78)
    # the west terraces stepping down the left (ref-1)
    cy = 144
    k = 0
    while cy < 186:
        th_ = 2 + int(r.random() * 5)                    # grass 2-6 rows: terraces of different heights
        shade = r.random() < 0.4
        xa = 46 + k * 4 + int(tn(k * 3.1) * 10)
        xb = 116 - k - int(tn(k * 2.3 + 9) * 6)
        for x in range(xa, xb):
            yy = int(cy + (116 - x) * 0.22 + ((x - 84) / 40.0) ** 2 * 3 + np.sin(x / 16.0 + k * 0.35) * 2.0)
            if yy + th_ + 2 >= H or occ[yy, x]:
                continue
            for j in range(th_):
                land[yy + j, x] = (gr[2] if j == 0 else gr[3]) if shade else (gr[0] if j == 0 else gr[1] if j < th_ - 1 else gr[2])
            land[yy + th_, x] = wl[2] if n2(x / 3.0 + 120, k * 1.7) < 0.7 else wl[1]
            land[yy + th_ + 1, x] = wl[3] if shade else wl[2]
        cy += th_ + 2
        k += 1
    # terraces dropping away below the citadel
    cy = 177
    for k in range(4):
        th_ = 2 + (k % 2)
        xa = 118 + k * 7 + int(tn(k * 5.3 + 30) * 8)
        xb = 236 - k * 5 - int(tn(k * 4.1 + 50) * 8)
        for x in range(xa, xb):
            yy = int(cy + ((x - 176) / 60.0) ** 2 * 5 + np.sin(x / 17.0 + k * 2) * 1.0)
            if yy + th_ + 2 < 199 and not occ[yy, x]:
                for j in range(th_):
                    land[yy + j, x] = gr[0] if j == 0 else gr[1]
                land[yy + th_, x] = wl[2]
                land[yy + th_ + 1, x] = wl[3] if k % 2 else wl[2]
        cy += th_ + 2
    # terraces on the citadel's right side, curving down
    for k in range(4):
        cy = 174 + k * 5
        for x in range(254 + k * 2 + int(tn(k + 70) * 6), 284):
            yy = cy + int((x - 250) * 0.18 + np.sin(x / 11.0 + k) * 0.8)
            if yy + 3 < H and not occ[yy, x]:
                land[yy, x] = gr[1]
                land[yy + 1, x] = gr[2]
                land[yy + 2, x] = wl[2]
                land[yy + 3, x] = wl[3]


def near_left(fg, P, lg, n2):
    """The left foreground (cloud-forest lip): value steps, a few big crowns at near scale with lit tops,
    bromeliads and mossy rocks, a lit edge along the lip."""
    fo, gr, rk = P.ramp('forest'), P.ramp('grass'), P.ramp('rock')
    flower = P('hiker')
    # broad value zones in the mass (2-D noise, x paired), a lit edge along its top
    for x in range(0, 112):
        if lg[x] >= 999:
            continue
        for y in range(int(lg[x]), H):
            d = y - lg[x]
            q = n2(x // 2 / 7.0 + 300, y / 6.0)
            if d < 2:
                c = fo[1]
            elif d < 9:
                c = fo[1] if q > 0.66 else fo[2] if q > 0.3 else fo[3]
            else:
                c = fo[2] if q > 0.6 else fo[3]
            fg[y, x] = c
    # big tree crowns rising from the lip (lit upper-left cap, mid body, shaded lower right)
    r = rng(91)
    for (cx, cyb, rr) in ((12, 192, 12.0), (44, 195, 10.0), (78, 200, 9.0), (100, 204, 7.0)):
        cyc = cyb - rr
        bn = vnoise(int(cx) + 400)
        for y in range(int(cyc - rr) - 2, H):
            for x in range(int(cx - rr * 1.3) - 1, int(cx + rr * 1.3) + 2):
                if not (0 <= x < W):
                    continue
                u, v = (x + 0.5 - cx) / (rr * 1.25), (y + 0.5 - cyc) / rr
                edge = 1.0 + (bn(np.arctan2(v, u) * 3.0 + 5) - 0.5) * 0.35      # lumpy crown outline
                if u * u + v * v <= edge or (v > 0 and abs(u) < 0.95 * edge):
                    q = n2(x // 2 / 2.5 + cx, y / 2.5)
                    s = u * 0.7 + v * 0.8
                    c = fo[0] if s < -0.3 and q > 0.25 else fo[1] if s < 0.2 else fo[2] if s < 0.6 or q > 0.7 else fo[3]
                    fg[y, x] = c
    # bromeliads: spiky rosettes on the lip, a red flower spike in one
    for (bx, by, red) in ((28, 186, True), (62, 192, False), (92, 191, True)):
        by = int(max(by, lg[bx] + 1))
        for ang in (-80, -55, -30, -12, 12, 30, 55, 80):          # a fan of stiff 2-px leaves
            a = np.radians(ang)
            L = 7 if abs(ang) < 40 else 6
            for t in range(L):
                lx, ly = bx + np.sin(a) * t, by - np.cos(a) * t * (0.9 if abs(ang) < 40 else 0.5)
                c = gr[1] if ang < 0 else gr[2]
                put(fg, lx, ly, c)
                put(fg, lx + 1, ly, c)
        if red:
            for dy in range(5, 10):                                     # a flower spike, bracts widening upward
                hw_ = 1 if dy < 7 else 2
                for xx in range(bx + 1 - hw_, bx + 1 + hw_):
                    put(fg, xx, by - dy, flower)
    # mossy granite rocks at the lip
    for (ox, oy, rw, rh) in ((54, 199, 6, 4), (106, 203, 5, 3)):
        for y in range(oy - rh, oy + 1):
            for x in range(ox - rw, ox + rw + 1):
                u, v = (x + 0.5 - ox) / rw, (y + 0.5 - oy) / rh
                if u * u + v * v <= 1.0:
                    put(fg, x, y, gr[2] if v < -0.55 else rk[1] if u < 0.1 else rk[2])
