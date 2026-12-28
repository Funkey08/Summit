"""Detail kit B: plants, rocks, buildings and ground of the Zermatt high valley, drawn FROM PHOTOGRAPHS
(references/matterhorn ref-1..6 + Commons photos of Zmutt, Findeln, Riffelalp, larch and Arolla pine; see the
t-details-b record) and simplified into the style's few inks per material, as the pixel set did:
3-4 tones per object (shade, mid, lit, one accent), many sub-shapes, a seat shadow, detail growing with nearness.

What the photos show, and what each function draws:
- European larch (Larix decidua): narrow open cone, layered DROOPING branch tiers with sky/trunk showing between
  them, a ragged leader; light yellow-green in summer. -> larch()
- Arolla pine (Pinus cembra): dense rounded dark crowns of several clumps, often multi-stemmed and gnarled,
  blue-dark green. -> arolla()
- Glacier-polished gneiss/serpentinite boulders: angular blocks, flat lit top, shaded side planes, cracks, grey-green
  lichen patches, seated in turf with grass at their feet. -> boulder()
- Alpine turf: tussocks, sedge tufts, dwarf shrubs (alpenrose mounds with pink-red flowers, juniper mats). -> tuft(),
  shrub(), turf_texture()
- Valais chalets (Zmutt, Findeln): dark sun-burnt larch-log upper storeys over a white masonry ground floor, a low
  gable (~30 deg) of grey gneiss slabs laid in courses, deep eaves with a shadow under them, small square windows
  with white frames, a gallery/balcony, a stone chimney with a slab cap. -> chalet()
All coordinates are canvas px; `s` = grain.scale_of(img) (canvas px per app px). Ramps are [shade, mid, lit].
"""
import numpy as np
from PIL import ImageDraw

from . import grain


def _poly(dr, pts, fill):
    dr.polygon([(float(a), float(b)) for a, b in pts], fill=fill)


def _mix(c, d, t):
    return tuple(int(round(a + (b - a) * t)) for a, b in zip(c[:3], d[:3]))


# ----------------------------------------------------------------------------------------------- plants
def larch(dr, x, yb, h, ramp, sun="left", rng=None, s=1.0, trunk=(70, 52, 40)):
    """European larch: trunk + 5-9 drooping tiers (each a wedge whose tips hang down), lit sliver on the sun side,
    ragged leader. Under ~10 app px it becomes a 2-tone spire (the middle-ground grain)."""
    rng = rng or np.random.default_rng(int(x * 31 + yb * 7) % 2**31)
    dark, mid, lit = ramp[0], ramp[1], ramp[2]
    L = -1 if sun == "left" else 1                       # direction of the shade side (+1 = right)
    hw = h * rng.uniform(0.17, 0.22)
    if h < 10 * s:                                       # middle ground: spire with a shade half
        _poly(dr, [(x - hw, yb), (x, yb - h), (x + hw, yb)], mid)
        _poly(dr, [(x, yb - h), (x - L * 0 + L * hw, yb), (x, yb)], dark)
        return
    tw = max(grain.MIN_STROKE * s, h * 0.03)
    dr.rectangle([x - tw / 2, yb - h * 0.92, x + tw / 2, yb], fill=trunk)
    n = int(np.clip(h / (5.5 * s), 5, 9))
    y_top = yb - h
    for i in range(n):                                   # tiers from top to bottom; width grows down
        t = (i + 1) / n
        yc = y_top + h * (0.10 + 0.80 * t)
        w = hw * (0.25 + 0.95 * t) * rng.uniform(0.8, 1.15)
        th = h / n * rng.uniform(0.75, 1.05)
        droop = th * 0.55
        for side in (-1, 1):
            ww = w * rng.uniform(0.75, 1.1)
            col = dark if (side == L and mid != lit) else mid   # night (mid == lit): one silhouette ink
            pts = [(x, yc - th * 0.55), (x + side * ww * 0.55, yc - th * 0.2), (x + side * ww, yc + droop * 0.6),
                   (x + side * ww * 0.7, yc + droop * 0.35), (x + side * ww * 0.35, yc + droop * 0.55), (x, yc + th * 0.2)]
            _poly(dr, pts, col)
            if side == -L and t > 0.15 and h > 30 * s:   # lit upper edge of the sun-side branch mass
                _poly(dr, [(x + side * tw, yc - th * 0.5), (x + side * ww * 0.55, yc - th * 0.18),
                           (x + side * ww * 0.8, yc + droop * 0.25), (x + side * ww * 0.45, yc - th * 0.02)], lit)
    # ragged leader
    _poly(dr, [(x - tw, y_top + h * 0.14), (x, y_top), (x + tw, y_top + h * 0.14)], mid)


def arolla(dr, x, yb, h, ramp, sun="left", rng=None, s=1.0, trunk=(64, 50, 44)):
    """Arolla pine: dense rounded crown of 4-8 clumps (dark underside, mid body, lit sun-side caps), often two
    stems, a short gnarled trunk visible under the crown. Under ~10 app px: one lumpy 2-tone dome."""
    rng = rng or np.random.default_rng(int(x * 17 + yb * 3) % 2**31)
    dark, mid, lit = ramp[0], ramp[1], ramp[2]
    L = -1 if sun == "left" else 1
    cw = h * rng.uniform(0.42, 0.55)
    if h < 10 * s:
        dr.ellipse([x - cw / 2, yb - h, x + cw / 2, yb - h * 0.15], fill=dark)
        dr.ellipse([x - cw / 2 - L * cw * 0.1, yb - h, x + cw / 2 - L * cw * 0.25, yb - h * 0.45], fill=mid)
        return
    tw = max(grain.MIN_STROKE * s, h * 0.05)
    stems = 2 if rng.random() < 0.5 else 1
    for k in range(stems):
        ox = (k - (stems - 1) / 2) * cw * 0.25
        _poly(dr, [(x - tw / 2, yb), (x + tw / 2, yb), (x + ox + tw * 0.4, yb - h * 0.55), (x + ox - tw * 0.4, yb - h * 0.55)],
              trunk)
    # crown clumps: a column of rounded lumps, wider in the middle, flat-ish tops
    clumps = []
    m = int(rng.integers(5, 9))
    for i in range(m):
        t = i / max(1, m - 1)
        cy = yb - h * (0.38 + 0.52 * t) + rng.normal(0, h * 0.03)
        spread = cw * (0.5 - 0.30 * abs(t - 0.35)) * 0.9
        cx = x + rng.uniform(-spread, spread) * 0.8
        r = cw * rng.uniform(0.20, 0.30) * (1.0 - 0.35 * t)
        clumps.append((cx, cy, r))
    for cx, cy, r in clumps:                             # dark underside mass
        dr.ellipse([cx - r * 1.15, cy - r * 0.75, cx + r * 1.15, cy + r * 0.85], fill=dark)
    for cx, cy, r in clumps:                             # mid body, offset toward the sun
        dr.ellipse([cx - r + L * -r * 0.0, cy - r * 0.8, cx + r * 0.95, cy + r * 0.45], fill=mid)
    for cx, cy, r in clumps:                             # lit caps on the sun side
        if r > 2 * s:
            ox = -L * r * 0.35
            dr.ellipse([cx + ox - r * 0.55, cy - r * 0.78, cx + ox + r * 0.45, cy - r * 0.15], fill=lit)
    # a gap of trunk/branch showing through the crown
    if h > 24 * s:
        cx, cy, r = clumps[len(clumps) // 2]
        dr.rectangle([cx - tw * 0.4, cy + r * 0.2, cx + r * 0.6, cy + r * 0.2 + max(2 * s, tw * 0.5)], fill=trunk)


def tuft(dr, x, yb, h, ramp, rng=None, s=1.0):
    """Sedge/grass tuft: 3-6 tapering blades fanning out, shade blades behind, lit blades in front."""
    rng = rng or np.random.default_rng(int(x * 13 + yb) % 2**31)
    n = int(rng.integers(3, 7))
    bw = max(grain.MIN_STROKE * s, h * 0.12)
    for k in range(n):
        a = (k / max(1, n - 1) - 0.5) * 1.3 + rng.normal(0, 0.12)
        hh = h * rng.uniform(0.6, 1.0)
        tx, ty = x + np.sin(a) * hh * 0.6, yb - np.cos(a) * hh
        col = ramp[0] if k % 2 == 0 else (ramp[2] if a < 0 else ramp[1])
        _poly(dr, [(x - bw / 2 + a * bw, yb), (tx, ty), (x + bw / 2 + a * bw, yb)], col)


def shrub(dr, x, yb, w, ramp, flower=None, rng=None, s=1.0):
    """Dwarf shrub mound (alpenrose / juniper mat): 4-7 overlapping low lumps, dark underside, lit tops,
    optional flower specks (>= 3x3 app px) on the lit side."""
    rng = rng or np.random.default_rng(int(x * 7 + yb * 11) % 2**31)
    h = w * rng.uniform(0.32, 0.45)
    n = int(rng.integers(4, 8))
    lumps = [(x + rng.uniform(-0.4, 0.4) * w, yb - rng.uniform(0.2, 0.6) * h, w * rng.uniform(0.16, 0.28)) for _ in range(n)]
    dr.ellipse([x - w / 2, yb - h * 0.6, x + w / 2, yb + h * 0.12], fill=ramp[0])
    for cx, cy, r in lumps:
        dr.ellipse([cx - r, cy - r * 0.7, cx + r, cy + r * 0.6], fill=ramp[1])
    for cx, cy, r in lumps:
        dr.ellipse([cx - r * 0.8, cy - r * 0.7, cx + r * 0.2, cy - r * 0.1], fill=ramp[2])
    if flower is not None:
        fr = max(1.5 * s, w * 0.035)
        for cx, cy, r in lumps[: max(2, n // 2)]:
            fx, fy = cx + rng.uniform(-r, r) * 0.6, cy - r * 0.4
            dr.rectangle([fx - fr, fy - fr, fx + fr, fy + fr], fill=flower)


def boulder(dr, x, yb, w, ramp, sun="left", rng=None, s=1.0, lichen=None, seat=None, grass=None):
    """Angular gneiss boulder from the Riffelsee shore photos: an irregular 7-9-vertex block, a lit top plane,
    a shaded side plane (away from the sun), a dark crack, lichen patches, a seat shadow and turf at its feet."""
    rng = rng or np.random.default_rng(int(x * 5 + yb * 3) % 2**31)
    dark, mid, lit = ramp[0], ramp[1], ramp[2]
    L = -1 if sun == "left" else 1
    h = w * rng.uniform(0.42, 0.62)
    if seat is not None:                                  # contact shadow: a flat lens under the block
        dr.ellipse([x - w * 0.58, yb - h * 0.10, x + w * 0.62, yb + h * 0.12], fill=seat)
    # silhouette: angular, wider at the base, flattish glacier-polished top
    ang = np.sort(rng.uniform(0, np.pi, int(rng.integers(6, 9))))
    pts = [(x - w / 2, yb)]
    for a in ang:
        rr = rng.uniform(0.85, 1.0)
        px_ = x - np.cos(a) * w / 2 * rr
        py_ = yb - np.sin(a) ** 0.6 * h * rr
        pts.append((px_, py_))
    pts.append((x + w / 2, yb))
    _poly(dr, pts, mid)
    # shade side plane: from a ridge point near the top to the base on the shade side
    rx = x + L * w * rng.uniform(0.05, 0.2)
    ry = yb - h * rng.uniform(0.75, 0.95)
    side = [p for p in pts if (p[0] - rx) * L >= 0]
    _poly(dr, [(rx, ry)] + side + [(rx + L * w * 0.05, yb)], dark)
    # lit top plane: a flat facet across the top toward the sun
    top = [p for p in pts if p[1] < yb - h * 0.55 and (p[0] - rx) * L <= 0]
    if len(top) >= 2:
        _poly(dr, [(rx, ry)] + top[::-1 if L > 0 else 1] + [(top[0][0] + w * 0.05, yb - h * 0.45)], lit)
    # crack in the dark ink (2 app px, a kinked line), only when the block is big enough
    if w > 30 * s:
        cx0 = x - L * w * rng.uniform(0.05, 0.25)
        dr.line([(cx0, yb - h * 0.75), (cx0 + w * 0.06, yb - h * 0.45), (cx0 - w * 0.03, yb - h * 0.15)],
                fill=dark, width=max(2, int(round(1.6 * s))))
    # lichen: 1-3 pale grey-green patches on the lit side
    if lichen is not None and w > 10 * s:
        for _ in range(int(rng.integers(1, 4))):
            lx = x - L * w * rng.uniform(0.0, 0.3)
            ly = yb - h * rng.uniform(0.35, 0.7)
            lr = max(1.6 * s, w * rng.uniform(0.04, 0.08))
            dr.ellipse([lx - lr * 1.4, ly - lr * 0.8, lx + lr * 1.4, ly + lr * 0.8], fill=lichen)
    if grass is not None and w > 8 * s:                    # grass tufts at the foot, both sides
        for gx in (x - w * 0.48, x + w * rng.uniform(0.25, 0.45)):
            tuft(dr, gx, yb + 1 * s, max(4 * s, w * 0.22), grass, rng=rng, s=s)


# ------------------------------------------------------------------------------------------- buildings
def chalet(img, x, base, w, inks, sun="left", night=False, lit=0.7, rng=None, flip=False, storeys=2):
    """Valais chalet in three-quarter view (Zmutt/Findeln photos): white masonry ground floor, dark sun-burnt
    larch-log storeys with log courses, a low gable of grey gneiss slabs laid in courses, deep eaves with a
    shadow band beneath, small square white-framed windows, a gallery and a stone chimney.
    inks: wall=[shade, mid, lit] masonry, wood=[shade, mid, lit] larch, roof=[shade, mid, lit] gneiss slab,
    frame (white window frame), opening (pane). Returns lit window rects."""
    rng = rng or np.random.default_rng(int(x * 7 + base * 13) % 2**31)
    dr = ImageDraw.Draw(img)
    s = grain.scale_of(img)
    L = sun == "left"
    wall, wood, roof = inks["wall"], inks["wood"], inks["roof"]
    frame, pane = inks.get("frame", (236, 232, 222)), inks["opening"]
    wf = w * 0.52                                        # gable front
    ws = w - wf
    h_stone = w * 0.18
    h_wood = w * (0.14 + 0.15 * storeys)
    h = h_stone + h_wood
    x0 = x - w / 2
    if not flip:
        xf0, xf1, xs0, xs1 = x0, x0 + wf, x0 + wf, x0 + w
    else:
        xf0, xf1, xs0, xs1 = x0 + ws, x0 + w, x0, x0 + ws
    front_lit = (not flip) == L
    yt = base - h
    ym = base - h_stone
    # side wall recedes: its top edge drops a little toward the back (three-quarter perspective)
    rec = w * 0.035
    sx_far = xs1 if not flip else xs0
    sx_near = xs0 if not flip else xs1
    fw = 1 if front_lit else 0
    # masonry ground floor (lit front pale white, side a step darker)
    _poly(dr, [(sx_near, base), (sx_near, ym), (sx_far, ym + rec * 0.4), (sx_far, base)], wall[1 - fw + 0] if front_lit else wall[1])
    dr.rectangle([xf0, ym, xf1, base], fill=wall[2] if front_lit else wall[1])
    # timber storeys
    _poly(dr, [(sx_near, ym), (sx_near, yt), (sx_far, yt + rec), (sx_far, ym + rec * 0.4)], wood[0])
    dr.rectangle([xf0, yt, xf1, ym], fill=wood[2] if front_lit else wood[1])
    # log courses (every ~3 app px, only where they keep a 2-px gap)
    step = max(3 * s, h_wood / 9)
    if step >= 3 * s:
        for yy in np.arange(yt + step, ym - s, step):
            dr.rectangle([xf0, yy, xf1, yy + max(1, 0.9 * s)], fill=wood[1] if front_lit else wood[0])
    # roof: low gable of gneiss slabs; front gable triangle in wood, side plane in courses
    pitch = 0.62
    rise = (wf / 2) * pitch
    eave = w * 0.16
    ax = (xf0 + xf1) / 2
    apex = (ax, yt - rise)
    _poly(dr, [(xf0, yt + 0.5), apex, (xf1, yt + 0.5)], wood[2] if front_lit else wood[1])
    dxs = (xs1 - xs0) if not flip else -(xs1 - xs0)
    far = (xs1 + eave) if not flip else (xs0 - eave)
    near_e = xf1 + eave * 0.5 if not flip else xf0 - eave * 0.5
    ylow = yt + eave * 0.45
    # seen from above (the knoll lies below the eye): the ridge runs back and UP, so the side plane shows deep
    up = rise * 0.55
    plane = [apex, (apex[0] + dxs, apex[1] - up), (far, ylow - up * 0.6 + rec), (near_e, ylow)]
    side_lit = L == (not flip)
    _poly(dr, plane, roof[2] if side_lit else roof[1])
    # slab courses: 2-3 darker bands parallel to the eave across the side plane
    for k in (0.38, 0.68):
        a = (apex[0] + (near_e - apex[0]) * k, apex[1] + (ylow - apex[1]) * k)
        b = (plane[1][0] + (plane[2][0] - plane[1][0]) * k, plane[1][1] + (plane[2][1] - plane[1][1]) * k)
        if abs(ylow - apex[1]) * 0.3 >= 2 * s:
            _poly(dr, [a, b, (b[0], b[1] + max(1.5, 1.2 * s)), (a[0], a[1] + max(1.5, 1.2 * s))],
                  roof[1] if side_lit else roof[0])
    # barge edge over the gable: a pale slab edge (reads as the roof's inverted V) over a dark eave shadow
    bw = max(2 * s, w * 0.06)
    lo = (xf0 - eave * 0.5, ylow)
    ro = (xf1 + eave * 0.5, ylow)
    _poly(dr, [lo, apex, ro, (ro[0], ro[1] + bw * 1.3), (apex[0], apex[1] + bw * 1.6), (lo[0], lo[1] + bw * 1.3)],
          _mix(wood[0], (0, 0, 0), 0.4))
    _poly(dr, [lo, apex, ro, (ro[0], ro[1] + bw * 0.6), (apex[0], apex[1] + bw), (lo[0], lo[1] + bw * 0.6)],
          roof[2] if not side_lit else roof[1])
    # eave shadow under the side plane's eave on the wall
    _poly(dr, [(sx_near, yt), (sx_far, yt + rec), (sx_far, yt + rec + bw * 1.3), (sx_near, yt + bw * 1.3)],
          _mix(wood[0], (0, 0, 0), 0.35))
    # gallery (balcony) across the front at the lower wood storey: a dark rail band with light posts
    if w > 14 * s:
        gy = ym - h_wood * 0.38
        gh = max(2 * s, h_wood * 0.12)
        dr.rectangle([xf0 - eave * 0.25, gy, xf1 + eave * 0.25, gy + gh], fill=wood[0])
        dr.rectangle([xf0 - eave * 0.25, gy - max(1, 0.8 * s), xf1 + eave * 0.25, gy], fill=wood[2] if front_lit else wood[1])
    # chimney: stone stack with a slab cap on the side roof plane
    if w > 10 * s:
        cxp = apex[0] + dxs * 0.65
        cw_ = max(3 * s, w * 0.07)
        ctop = apex[1] - rise * 0.25
        dr.rectangle([cxp - cw_ / 2, ctop, cxp + cw_ / 2, apex[1] + rise * 0.45], fill=wall[1])
        dr.rectangle([cxp - cw_ / 2, ctop, cxp, apex[1] + rise * 0.45] if L else [cxp, ctop, cxp + cw_ / 2, apex[1] + rise * 0.45],
                     fill=wall[2])
        dr.rectangle([cxp - cw_ * 0.85, ctop - max(1.5 * s, cw_ * 0.3), cxp + cw_ * 0.85, ctop], fill=roof[0])
    # windows: small squares with white frames, 2 per storey on the front, 1-2 on the side; a door in masonry
    out = []
    ww = max(grain.WINDOW * s * 1.5, w * 0.075)
    if w >= 9 * s:
        rows = storeys
        for r in range(rows):
            cy = yt + h_wood * (r + 0.55) / (rows + 0.25)
            for face, (a, b), n in ((0, (xf0, xf1), 2 if w > 36 * s else 1),
                                    (1, (xs0, xs1), 1 if (w > 36 * s and not night) else 0)):
                for i in range(n):
                    cx = a + (b - a) * (i + 0.5) / n
                    if face == 1:
                        cy2 = cy + rec * (abs(cx - sx_near) / max(1, abs(sx_far - sx_near)))
                    else:
                        cy2 = cy
                    on = night and rng.random() < lit
                    fr = max(0.9 * s, ww * 0.16)
                    if not night:
                        dr.rectangle([cx - ww / 2 - fr, cy2 - ww / 2 - fr, cx + ww / 2 + fr, cy2 + ww / 2 + fr],
                                     fill=frame if face == 0 or not L else _mix(frame, wood[0], 0.35))
                    rect = [cx - ww / 2, cy2 - ww / 2, cx + ww / 2, cy2 + ww / 2]
                    dr.rectangle(rect, fill=(255, 210, 132) if on else pane)
                    if on:
                        out.append(rect)
        # masonry: one small window on the side, a door on the front
        dw = max(grain.WINDOW * s * 1.5, wf * 0.16)
        dx = xf0 + wf * 0.32
        on = night and rng.random() < lit * 0.5
        dr.rectangle([dx - dw / 2, base - h_stone * 0.82, dx + dw / 2, base], fill=(230, 180, 110) if on else pane)
        if on:
            out.append([dx - dw / 2, base - h_stone * 0.82, dx + dw / 2, base])
    # foot: dark seat lens on the ground
    dr.rectangle([x0 - eave * 0.3, base - max(1.0, 0.8 * s), x0 + w + eave * 0.3, base + max(1.0, 1.0 * s)],
                 fill=_mix(wall[0], (0, 0, 0), 0.45))
    return out


# --------------------------------------------------------------------------------------------- ground
def turf_texture(img, mask, ramp, y0, y1, seed=3, density=1.0, flowers=None, shrubs=None, sun="left"):
    """Tufts over a turf mask, sized by nearness (y between y0 far and y1 near): far rows get short 2-tone dashes
    in clumps (fine tone texture), near rows get full tufts; never a flat field. Clumps follow a 2-D value
    noise so the turf has patches and bare runs. flowers = list of colours for drifts; shrubs = ramp."""
    from scipy import ndimage as ndi
    rng = np.random.default_rng(seed)
    s = grain.scale_of(img)
    H, W = mask.shape
    dr = ImageDraw.Draw(img)
    # 2-D value noise (coarse grid, bilinear) for patches
    g = rng.random((H // int(40 * s) + 3, W // int(40 * s) + 3))
    noise = ndi.zoom(g, (H / (g.shape[0] - 2), W / (g.shape[1] - 2)), order=1)[:H, :W]
    ys = np.arange(int(y0), int(min(H, y1)))
    out = 0
    src = np.asarray(img.convert("RGB")).copy()          # the land's own ink under each mark (ground-derived)
    for y in ys[:: max(1, int(3 * s))]:
        t = np.clip((y - y0) / max(1, (y1 - y0)), 0, 1)
        th = (4 + 14 * t ** 1.4) * s                      # tuft height grows with nearness
        sp = max(9 * s, th * 2.6) / density
        row = np.nonzero(mask[y])[0]
        if not len(row):
            continue
        p = 3 * s / sp
        for xx in row[rng.random(len(row)) < p]:
            nz = noise[y, xx]
            mid_row = th < 12 * s
            if nz < 0.66:                                # clumps with bare runs between them
                continue
            if mid_row and rng.random() < 0.5:           # middle rows: half as many (check.py carpet)
                continue
            g = tuple(int(c) for c in src[y, xx])
            far = th < 7 * s
            kd, kl = (0.28, 0.22) if far else (0.55, 0.45)
            rp = [_mix(g, ramp[0], kd), _mix(g, ramp[1], 0.35), _mix(g, ramp[2], kl)]
            if th < 7 * s:                               # far: no marks (tiny lenses read as carpet, check.py)
                continue
            if False:                                    # (tried: middle terraces/hummocks read as brush streaks)
                hw = th * rng.uniform(3.0, 5.5)
                hh = th * rng.uniform(0.22, 0.32)
                dr.ellipse([xx - hw, y - hh, xx + hw, y + hh * 0.5], fill=rp[0])
                o = -hw * 0.25 if sun == "left" else hw * 0.25
                dr.ellipse([xx + o - hw * 0.7, y - hh * 1.05, xx + o + hw * 0.6, y - hh * 0.1], fill=rp[2])
                out += 1
                continue
            if False:
                hw = th * rng.uniform(0.9, 1.4)
                dr.ellipse([xx - hw, y - th * 0.45, xx + hw, y + th * 0.1], fill=rp[0])
                dr.ellipse([xx - hw * 0.8, y - th * 0.5, xx + hw * 0.3, y - th * 0.15], fill=rp[2])
            else:
                tuft(dr, xx, y, th, rp, rng=rng, s=s)
            out += 1
            if shrubs is not None and nz > 0.9 and rng.random() < 0.12 and th > 8 * s:
                shrub(dr, xx, y + s, th * 2.4, shrubs, flower=(flowers[0] if flowers else None), rng=rng, s=s)
            elif flowers and nz > 0.86 and th > 7 * s and rng.random() < 0.3:
                col = _mix(flowers[int(rng.integers(0, len(flowers)))], g, 0.15)
                fr = max(1.5 * s, th * 0.09)
                for _ in range(int(rng.integers(2, 4))):
                    fx, fy = xx + rng.normal(0, th * 0.4), y - th * rng.uniform(0.5, 0.95)
                    dr.rectangle([fx - fr, fy - fr, fx + fr, fy + fr], fill=col)
    return out


def zone_trees(img, sc, lab, ramps, mats, sun="left", seed=5, tree_line=2350, krumm=2500, slope_max=38,
               grass_l0=None, x_range=(0.0, 1.0), y_range=(0.0, 1.0)):
    """Trees placed from the DEM: candidates are land pixels below the larch/Arolla limit (`tree_line`, scattered
    to `krumm`), on slopes under `slope_max`; each tree's height in canvas px is its real height (larch 22 m,
    Arolla 14 m) at its camera distance (atan(m/d) * ppy), spaced by its own width; species by altitude (Arolla
    higher, larch lower) as on the Riffelalp slopes. Drawn back to front. Returns the count."""
    rng = np.random.default_rng(seed)
    s = grain.scale_of(img)
    H, W = lab.shape
    dist, hh, slope = sc.dist, sc.h, sc.slope
    if dist.shape != lab.shape:
        return 0
    land = lab < T_WATER
    cand = land & (hh < krumm) & (slope < slope_max) & np.isfinite(dist)
    cand[:, : int(x_range[0] * W)] = False
    cand[:, int(x_range[1] * W):] = False
    cand[: int(y_range[0] * H)] = False
    cand[int(y_range[1] * H):] = False
    ys, xs = np.nonzero(cand)
    if not len(ys):
        return 0
    order = np.argsort(dist[ys, xs])[::-1]               # far first
    dr = ImageDraw.Draw(img)
    occupied = np.zeros((H // 4 + 1, W // 4 + 1), bool)
    n = 0
    for i in order[:: max(1, len(order) // 40000)]:
        y, x = ys[i], xs[i]
        d = float(dist[y, x])
        alt = float(hh[y, x])
        if alt > tree_line and rng.random() > (krumm - alt) / (krumm - tree_line) * 0.5:
            continue
        sp = "arolla" if (alt > tree_line - 150 and rng.random() < 0.6) or rng.random() < 0.3 else "larch"
        m = 14.0 if sp == "arolla" else 22.0
        th = np.degrees(np.arctan(m / max(d, 1.0))) * sc.ppy
        if th < 3.5 * s:
            continue
        cw = max(1, int(th * (0.45 if sp == "arolla" else 0.38) / 4))
        oy, ox = y // 4, x // 4
        if occupied[max(0, oy - cw): oy + 1, max(0, ox - cw): ox + cw + 1].any():
            continue
        occupied[max(0, oy - cw): oy + 1, max(0, ox - cw): ox + cw + 1] = True
        th *= rng.uniform(0.8, 1.2)
        if sp == "larch":
            larch(dr, x, y + 1, th, ramps["larch"], sun=sun, rng=rng, s=s, trunk=ramps["trunk"])
        else:
            arolla(dr, x, y + 1, th, ramps["arolla"], sun=sun, rng=rng, s=s, trunk=ramps["trunk"])
        n += 1
    return n


T_WATER = 150                                            # terrain.WATER_L (avoid importing terrain here)
