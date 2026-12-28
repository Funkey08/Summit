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
    hw = h * rng.uniform(0.12, 0.16)                     # narrow layered cone (fault b)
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
        cx = x + rng.uniform(-spread, spread) * 1.35        # irregular, multi-lobed (fault b: no lollipops)
        r = cw * rng.uniform(0.20, 0.30) * (1.0 - 0.35 * t)
        clumps.append((cx, cy, r))
    for cx, cy, r in clumps:                             # dark underside mass
        dr.ellipse([cx - r * 1.45, cy - r * 0.6, cx + r * 1.45, cy + r * 0.7], fill=dark)
    for cx, cy, r in clumps:                             # mid body, offset toward the sun
        dr.ellipse([cx - r * 1.2, cy - r * 0.65, cx + r * 1.1, cy + r * 0.35], fill=mid)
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
          _mix(wood[0], (0, 0, 0), 0.4) if not night else wood[0])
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
def turf_texture(img, mask, ramp, y0, y1, seed=3, density=1.0, flowers=None, shrubs=None, sun="left", clumps=False):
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
            if clumps:                                   # tussock clump (Matterhorn fault a): a low domed mound,
                hw = th * rng.uniform(1.3, 1.8)              # shade body, lit cap on the sun side, 3 blade tips
                L_ = -1 if sun == "left" else 1
                dr.ellipse([xx - hw, y - th * 0.55, xx + hw, y + th * 0.12], fill=rp[0])
                dr.ellipse([xx - hw * 0.85 + L_ * hw * 0.1, y - th * 0.62, xx + hw * 0.45 + L_ * hw * 0.1, y - th * 0.2],
                           fill=rp[2])
                for k in (-0.5, 0.0, 0.45):
                    bx = xx + k * hw
                    _poly(dr, [(bx - th * 0.12, y - th * 0.45), (bx + k * th * 0.3, y - th * 0.95), (bx + th * 0.12, y - th * 0.45)],
                          rp[0] if k > 0 else rp[1])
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


# =========================================================================================== JAPAN (Fuji)
# From photographs of Lake Kawaguchi and Fujiyoshida (t-details-b record): Somei-yoshino rows (Ogata, Kawaguchiko
# sakura), the Chureito pagoda (Arakurayama), irimoya roofs, the wooded Ubuyagasaki headland, the Momiji maples.
def cherry(dr, x, yb, h, ramp, branch, sun="left", rng=None, s=1.0):
    """Somei-yoshino: short dark trunk forking into 3-5 spreading limbs, a broad umbrella crown (wider than tall)
    built from many blossom clusters (shade-pink underside, pale mid, near-white lit tops on the sun side) with the
    dark limbs showing through gaps in the lower crown. ramp = [shade, mid, lit, (accent)]; branch = bark ink."""
    rng = rng or np.random.default_rng(int(x * 19 + yb * 5) % 2**31)
    L = -1 if sun == "left" else 1
    cw = h * rng.uniform(0.62, 0.78)                     # crown half-width (umbrella: ~1.3-1.5x the height)
    tw = max(grain.MIN_STROKE * s, h * 0.045)
    fork = yb - h * rng.uniform(0.26, 0.34)
    dr.polygon([(x - tw, yb), (x + tw, yb), (x + tw * 0.7, fork), (x - tw * 0.7, fork)], fill=branch)
    limbs = []
    nl = int(rng.integers(3, 6))
    for k in range(nl):
        a = (k / max(1, nl - 1) - 0.5) * 1.9 + rng.normal(0, 0.12)
        ex, ey = x + np.sin(a) * cw * rng.uniform(0.55, 0.85), fork - np.cos(a) * h * 0.42 - h * 0.12
        mx, my = (x + ex) / 2 + np.sin(a) * cw * 0.05, (fork + ey) / 2 + h * 0.04
        limbs.append([(x, fork), (mx, my), (ex, ey)])
        dr.line(limbs[-1], fill=branch, width=max(2, int(round(max(grain.MIN_STROKE * s, tw * 0.75)))))
    if h < 14 * s:                                       # far: 2-tone lumpy cloud
        for _ in range(4):
            ox, oy = rng.uniform(-0.6, 0.6) * cw, rng.uniform(0.55, 0.85) * h
            r = cw * rng.uniform(0.35, 0.5)
            dr.ellipse([x + ox - r, yb - oy - r * 0.7, x + ox + r, yb - oy + r * 0.6], fill=ramp[1])
        dr.ellipse([x - L * cw * 0.2 - cw * 0.45, yb - h, x - L * cw * 0.2 + cw * 0.35, yb - h * 0.72], fill=ramp[2])
        return
    # cluster centres inside an umbrella envelope (flat-ish bottom, domed top)
    n = int(np.clip(h / (3.6 * s), 10, 20))
    cl = []
    for _ in range(n):
        u = rng.uniform(-1, 1)
        top = 1.0 - 0.32 * u * u
        v = rng.uniform(0.0, 1.0) ** 0.7
        cx = x + u * cw
        cy = yb - h * (0.48 + (top - 0.48) * v)
        r = h * rng.uniform(0.11, 0.16) * (1.0 - 0.25 * abs(u))
        cl.append((cx, cy, r))
    cl.sort(key=lambda c: c[1])
    for cx, cy, r in cl:                                 # shade body: everything, offset down
        dr.ellipse([cx - r * 1.2, cy - r * 0.75, cx + r * 1.2, cy + r * 0.95], fill=ramp[0])
    for cx, cy, r in cl:                                 # mid clusters
        dr.ellipse([cx - r, cy - r * 0.85, cx + r * 1.0, cy + r * 0.45], fill=ramp[1])
    for cx, cy, r in cl:                                 # lit caps: sun side + upper clusters
        sun_side = (cx - x) * L <= cw * 0.25
        if sun_side and cy < yb - h * 0.6:
            o = -L * r * 0.3
            dr.ellipse([cx + o - r * 0.7, cy - r * 0.85, cx + o + r * 0.5, cy - r * 0.05], fill=ramp[2])
    # limbs through the lower crown gaps (the photos' dark lines under the blossom)
    for lb in limbs:
        (x0, y0), (mx, my), (ex, ey) = lb
        dr.line([(mx, my), ((mx + ex) / 2, (my + ey) / 2 + h * 0.03)], fill=branch,
                width=max(2, int(round(grain.MIN_STROKE * s))))
    # a few petal-drop specks on the ground? no (calm): seat shadow instead
    dr.ellipse([x - cw * 0.55, yb - h * 0.02, x + cw * 0.55, yb + h * 0.04], fill=branch if sum(ramp[0]) < 300 else _mix(ramp[0], (40, 50, 40), 0.6))


def maple(dr, x, yb, h, ramp, branch, sun="left", rng=None, s=1.0):
    """Japanese maple (Momiji corridor): low wide airy umbrella of 3-4 flat leaf tiers on a leaning forked trunk,
    sky showing between the tiers. ramp = [shade, mid, lit]."""
    rng = rng or np.random.default_rng(int(x * 23 + yb * 3) % 2**31)
    L = -1 if sun == "left" else 1
    cw = h * rng.uniform(0.6, 0.75)
    tw = max(grain.MIN_STROKE * s, h * 0.04)
    lean = rng.uniform(-0.15, 0.15) * h
    dr.polygon([(x - tw, yb), (x + tw, yb), (x + lean + tw * 0.6, yb - h * 0.55), (x + lean - tw * 0.6, yb - h * 0.55)],
               fill=branch)
    tiers = 3 if h < 30 * s else 4
    for k in range(tiers):
        t = k / max(1, tiers - 1)
        ty = yb - h * (0.42 + 0.5 * t)
        w = cw * (1.0 - 0.45 * t) * rng.uniform(0.85, 1.1)
        th = h * 0.16
        ox = x + lean * (0.6 + 0.4 * t)
        for j in range(5):                               # each tier: a row of flat lobes
            u = (j / 4 - 0.5) * 2
            lx, ly = ox + u * w * 0.75, ty + abs(u) * th * 0.3
            r = w * 0.32
            dr.ellipse([lx - r, ly - th * 0.5, lx + r, ly + th * 0.55], fill=ramp[0])
        for j in range(5):
            u = (j / 4 - 0.5) * 2
            lx, ly = ox + u * w * 0.75, ty + abs(u) * th * 0.3
            r = w * 0.28
            dr.ellipse([lx - r, ly - th * 0.55, lx + r, ly + th * 0.2], fill=ramp[1])
            if u * L <= 0.2:
                dr.ellipse([lx - r * 0.8 - L * r * 0.2, ly - th * 0.6, lx + r * 0.5 - L * r * 0.2, ly - th * 0.12],
                           fill=ramp[2])


def willow(dr, x, yb, h, ramp, branch, sun="left", rng=None, s=1.0):
    """Lakeside weeping willow: leaning trunk, a high rounded head, curtains of hanging strands (tapered strips,
    >= 3 app px) in shade/mid/lit greens falling nearly to the ground."""
    rng = rng or np.random.default_rng(int(x * 29 + yb * 7) % 2**31)
    L = -1 if sun == "left" else 1
    tw = max(grain.MIN_STROKE * s, h * 0.05)
    tx = x + rng.uniform(-0.12, 0.12) * h
    dr.polygon([(x - tw, yb), (x + tw, yb), (tx + tw * 0.6, yb - h * 0.75), (tx - tw * 0.6, yb - h * 0.75)], fill=branch)
    cw = h * 0.42
    top = yb - h
    dr.ellipse([tx - cw * 0.8, top, tx + cw * 0.8, top + h * 0.35], fill=ramp[1])
    sw = max(3 * s, h * 0.05)
    n = int(np.clip(2 * cw / sw, 6, 18))
    for k in range(n):
        u = (k + 0.5) / n * 2 - 1
        sx = tx + u * cw
        y0 = top + h * 0.12 * (1 - (1 - u * u))
        y1 = yb - h * rng.uniform(0.05, 0.25) - h * 0.15 * u * u
        col = ramp[0] if (u * L > 0.2) else (ramp[2] if (u * L < -0.3 and k % 2 == 0) else ramp[1])
        dr.polygon([(sx - sw / 2, y0), (sx + sw / 2, y0), (sx + sw * 0.15 + u * sw * 0.6, y1), (sx - sw * 0.15 + u * sw * 0.6, y1)],
                   fill=col)
    dr.ellipse([tx - cw * 0.55 - L * cw * 0.25, top + h * 0.01, tx + cw * 0.35 - L * cw * 0.25, top + h * 0.16],
               fill=ramp[2])


def wood_crowns(img, x0, x1, top_fn, base_fn, ramp, sun="left", seed=3, h0=10.0, h1=18.0, density=1.0, extra=None):
    """A wooded knoll as many broadleaf crowns (the Ubuyagasaki headland photo): crowns laid back (top) to front,
    each 3-6 clumps (shade underside, mid body, lit cap on the sun side), sized from h0 at the crest to h1 at the
    foot, packed so the knoll reads as canopy, never a flat dome. extra = [(species ramp, fraction)] mixes maple
    or blossom crowns in. All sizes in app px; returns n crowns."""
    rng = np.random.default_rng(seed)
    s = grain.scale_of(img)
    dr = ImageDraw.Draw(img)
    L = -1 if sun == "left" else 1
    n = 0
    xs = np.arange(x0, x1, 1.0)
    if not len(xs):
        return 0
    tops = np.array([top_fn(x) for x in xs])
    bots = np.array([base_fn(x) for x in xs])
    ymin, ymax = float(tops.min()), float(bots.max())
    y = ymin
    while y < ymax:
        t = (y - ymin) / max(1.0, ymax - ymin)
        ch = (h0 + (h1 - h0) * t) * s
        x = x0 + rng.uniform(0, ch * 0.6)
        while x < x1:
            i = int(np.clip(x - x0, 0, len(xs) - 1))
            if tops[i] - ch * 0.15 <= y <= bots[i]:
                rp = ramp
                if extra:
                    q = rng.random()
                    for erp, frac in extra:
                        if q < frac:
                            rp = erp
                            break
                        q -= frac
                cw = ch * rng.uniform(0.45, 0.6)
                cl = [(x + rng.uniform(-0.55, 0.55) * cw, y - ch * rng.uniform(0.35, 0.8), cw * rng.uniform(0.45, 0.62))
                      for _ in range(int(rng.integers(3, 5)))]
                for cx, cy, r in cl:
                    dr.ellipse([cx - r * 1.15, cy - r * 0.8, cx + r * 1.15, cy + r * 0.95], fill=rp[0])
                for cx, cy, r in cl:
                    dr.ellipse([cx - r * 0.95, cy - r * 0.9, cx + r * 0.9, cy + r * 0.35], fill=rp[1])
                for cx, cy, r in cl:
                    if (cx - x) * L <= r * 0.3 and r > 3.5 * s:
                        o = -L * r * 0.3
                        dr.ellipse([cx + o - r * 0.6, cy - r * 0.9, cx + o + r * 0.45, cy - r * 0.2], fill=rp[2])
                n += 1
            x += ch * rng.uniform(0.7, 1.05) / density
        y += ch * 0.5
    return n


def pagoda5(img, x, base, h, inks, sun="left", night=False):
    """Chureito pagoda (photo): five storeys of vermilion bodies with pale panel bands, each under a broad dark
    grey roof whose eave corners sweep UP, a shadow band under every eave, tiers narrowing upward, a stone podium
    and a bronze sorin spire with rings. inks: accent (vermilion), roof=[shade, mid, lit], wall=[shade,mid,lit]."""
    dr = ImageDraw.Draw(img)
    s = grain.scale_of(img)
    L = sun == "left"
    red = inks["accent"]
    red_sh = _mix(red, (30, 10, 20), 0.35) if not night else inks["roof"][1]
    red_lt = _mix(red, (255, 230, 200), 0.18)
    roof = inks["roof"]
    stone = inks["wall"]
    spire_h = h * 0.20
    body_h = h - spire_h
    pw = h * 0.40
    dr.rectangle([x - pw * 0.62, base - h * 0.04, x + pw * 0.62, base], fill=stone[1])
    dr.rectangle([x - pw * 0.62, base - h * 0.04, x - pw * 0.62 + pw * 0.4 if L else x, base - h * 0.025], fill=stone[2])
    y = base - h * 0.04
    lit = []
    for k in range(5):
        f = 1.0 - 0.13 * k
        bw = pw * 0.52 * f
        sh = body_h * (0.17 if k == 0 else 0.15) * (1 - 0.03 * k)
        bh = sh * 0.55
        # body
        dr.rectangle([x - bw, y - bh, x + bw, y], fill=red)
        if L:
            dr.rectangle([x + bw * 0.25, y - bh, x + bw, y], fill=red_sh)
            dr.rectangle([x - bw, y - bh, x - bw * 0.55, y], fill=red_lt)
        else:
            dr.rectangle([x - bw, y - bh, x - bw * 0.25, y], fill=red_sh)
        # pale panel band (balustrade / white walls between the posts) + post lines
        ph = max(2 * s, bh * 0.28)
        dr.rectangle([x - bw * 0.8, y - bh * 0.62, x + bw * 0.8, y - bh * 0.62 + ph],
                     fill=(stone[2] if not night else stone[1]))
        for px_ in (-0.4, 0.0, 0.4):
            dr.rectangle([x + bw * px_ - max(1, s), y - bh * 0.62, x + bw * px_ + max(1, s), y - bh * 0.62 + ph], fill=red_sh)
        if night and k == 0:
            lit.append([x - bw * 0.3, y - bh * 0.55, x + bw * 0.3, y - bh * 0.2])
        yt = y - bh
        # roof: broad, eaves sweep up at the corners, a shadow band under it
        rw = bw * 1.75 + h * 0.02
        rh = sh * 0.42
        up = rh * 0.55
        dr.polygon([(x - rw * 0.92, yt + rh * 0.10), (x + rw * 0.92, yt + rh * 0.10), (x + bw, yt + rh * 0.45),
                    (x - bw, yt + rh * 0.45)], fill=_mix(red_sh, (0, 0, 0), 0.4) if not night else roof[0])
        pts = [(x - rw, yt - up), (x - rw * 0.8, yt), (x + rw * 0.8, yt), (x + rw, yt - up),
               (x + rw * 0.55, yt - rh * 0.55), (x + bw * 0.6, yt - rh), (x - bw * 0.6, yt - rh), (x - rw * 0.55, yt - rh * 0.55)]
        _poly(dr, pts, roof[1])
        if L:
            _poly(dr, [(x - rw, yt - up), (x - rw * 0.8, yt), (x - bw * 0.1, yt), (x - bw * 0.3, yt - rh), (x - bw * 0.6, yt - rh),
                       (x - rw * 0.55, yt - rh * 0.55)], roof[2])
        else:
            _poly(dr, [(x + rw, yt - up), (x + rw * 0.8, yt), (x + bw * 0.1, yt), (x + bw * 0.3, yt - rh), (x + bw * 0.6, yt - rh),
                       (x + rw * 0.55, yt - rh * 0.55)], roof[2])
        # eave edge (a 2-px dark line along the sweep)
        dr.line([(x - rw, yt - up), (x - rw * 0.8, yt), (x + rw * 0.8, yt), (x + rw, yt - up)], fill=roof[0],
                width=max(2, int(round(1.2 * s))))
        y = yt - rh * 0.85
    # sorin: spire with rings
    sw = max(grain.MIN_STROKE * s, h * 0.018)
    dr.rectangle([x - sw, y - spire_h, x + sw, y], fill=roof[0])
    for i in range(4):
        ry = y - spire_h * (0.30 + 0.15 * i)
        rr = sw * (1.9 - 0.15 * i)
        dr.rectangle([x - rr, ry - max(1, 0.8 * s), x + rr, ry + max(1, 0.8 * s)], fill=roof[0])
    return lit


def minka(img, x, base, w, inks, sun="left", night=False, lit=0.7, rng=None, flip=False, storeys=1, tone=0):
    """Japanese house in three-quarter view (irimoya, from the Kawaguchi/Funatsu photos): white plaster walls in a
    dark timber frame (posts, a tie-beam), an engawa (veranda) with its dark shadow along the long side, and the
    hip-and-gable roof of grey kawara tiles: big hipped lower planes, a small gable at the ridge end, a dark ridge
    of stacked tiles with raised onigawara ends, deep eaves with shadow. Returns lit window rects (shoji glow)."""
    rng = rng or np.random.default_rng(int(x * 11 + base * 3) % 2**31)
    dr = ImageDraw.Draw(img)
    s = grain.scale_of(img)
    L = sun == "left"
    wall, roof, wood = inks["wall"], inks["roof"], inks["wood"]
    if tone:
        roof = [_mix(c, (60, 70, 96), 0.25) for c in roof]   # some roofs blue-grey glazed tiles (photos)
    flip = bool(flip)
    wf = w * 0.40                                         # gable-end face (short)
    wl = w - wf                                           # long face (with engawa)
    hw = w * (0.24 + 0.16 * (storeys - 1))
    x0 = x - w / 2
    if not flip:
        e0, e1, l0, l1 = x0, x0 + wf, x0 + wf, x0 + w
    else:
        e0, e1, l0, l1 = x0 + wl, x0 + w, x0, x0 + wl
    end_lit = (not flip) == L
    rec = w * 0.04
    yt = base - hw
    plaster_e = wall[2] if end_lit else wall[1]
    plaster_l = wall[1] if end_lit else wall[2]
    if night:
        plaster_e, plaster_l = wall[1], wall[0]
    # walls
    dr.rectangle([e0, yt, e1, base], fill=plaster_e)
    far_x = l1 if not flip else l0
    near_x = l0 if not flip else l1
    _poly(dr, [(near_x, base), (near_x, yt), (far_x, yt - rec), (far_x, base - rec * 0.6)], plaster_l)
    # timber frame: corner posts, a tie-beam, mid posts (2 app px)
    pw = max(2 * s, w * 0.025)
    for xx in (e0, e1 - pw):
        dr.rectangle([xx, yt, xx + pw, base], fill=wood[0])
    dr.rectangle([e0, yt + hw * 0.18, e1, yt + hw * 0.18 + pw], fill=wood[0])
    nposts = max(1, int(abs(far_x - near_x) / (w * 0.17))) if w >= 32 * s else 1   # far houses: one panel (calm grain)
    for i in range(1, nposts + 1):
        xx = near_x + (far_x - near_x) * i / (nposts + 0.5)
        dr.rectangle([xx - pw / 2, yt - rec * i / nposts, xx + pw / 2, base - rec * 0.6 * i / nposts], fill=wood[0])
    # windows / shoji: on the end face a small barred window, on the long face sliding panels behind the engawa
    out = []
    if w >= 32 * s or (night and w >= 10 * s):
        ww = max(grain.WINDOW * s * 1.5, w * 0.09)
        cx = (e0 + e1) / 2
        cy = yt + hw * 0.5
        on = night and rng.random() < lit
        dr.rectangle([cx - ww / 2, cy - ww * 0.4, cx + ww / 2, cy + ww * 0.4], fill=(255, 212, 140) if on else inks["opening"])
        if on:
            out.append([cx - ww / 2, cy - ww * 0.4, cx + ww / 2, cy + ww * 0.4])
        for i in range(nposts):
            a = near_x + (far_x - near_x) * (i + 0.25) / (nposts + 0.5)
            b = near_x + (far_x - near_x) * (i + 0.75) / (nposts + 0.5)
            a, b = min(a, b), max(a, b)
            if b - a < 3 * s:
                continue
            on = night and rng.random() < lit
            yy0, yy1 = yt + hw * 0.32, base - hw * 0.28
            dr.rectangle([a, yy0, b, yy1], fill=(255, 214, 150) if on else (_mix(plaster_l, wood[0], 0.25)))
            if on:
                out.append([a, yy0, b, yy1])
    # engawa: veranda board + shadow strip along the long face
    eh = max(2 * s, hw * 0.14)
    _poly(dr, [(near_x, base - eh), (far_x, base - eh - rec * 0.6), (far_x, base - rec * 0.6), (near_x, base)], wood[1])
    _poly(dr, [(near_x, base), (far_x, base - rec * 0.6), (far_x, base - rec * 0.6 + eh * 0.8), (near_x, base + eh * 0.8)],
          _mix(wood[0], (0, 0, 0), 0.4) if not night else wood[0])
    # roof (irimoya): eaves overhang, hipped lower planes, gable at the top of the end
    ov = w * 0.10
    rise = hw * 0.95
    gy = yt - rise                                        # ridge height
    ecx = (e0 + e1) / 2
    d = 1 if not flip else -1                             # direction from the end face along the ridge
    ridge_a = (ecx + d * wf * 0.05, gy)                   # ridge start above the end face (set back)
    ridge_b = (far_x - d * w * 0.10, gy - rec)
    ee0, ee1 = e0 - ov, e1 + ov
    eave_y = yt + ov * 0.35
    # long plane (faces us at the side: we see it as a slope from the ridge down to the long eave)
    side_col = roof[2] if not end_lit else roof[1]
    end_col = roof[2] if end_lit else roof[1]
    long_near = (e1 + ov * 0.3, eave_y) if not flip else (e0 - ov * 0.3, eave_y)
    long_far = (far_x + d * ov, eave_y - rec)
    _poly(dr, [ridge_a, ridge_b, long_far, long_near], side_col)
    # tile courses on the long plane (2-3 darker bands, parallel to the eave)
    for k in (0.4, 0.7):
        a = (ridge_a[0] + (long_near[0] - ridge_a[0]) * k, ridge_a[1] + (long_near[1] - ridge_a[1]) * k)
        b = (ridge_b[0] + (long_far[0] - ridge_b[0]) * k, ridge_b[1] + (long_far[1] - ridge_b[1]) * k)
        if (long_near[1] - ridge_a[1]) * 0.25 >= 2 * s and w >= 32 * s:
            _poly(dr, [a, b, (b[0], b[1] + max(1.5, 1.1 * s)), (a[0], a[1] + max(1.5, 1.1 * s))], roof[0] if not end_lit else _mix(roof[0], roof[1], 0.4))
    # hipped end plane (trapezoid below the small gable)
    gtop = gy + rise * 0.18
    hip = [(ee0, eave_y), (ee1, eave_y), (ecx + wf * 0.28, gy + rise * 0.45), (ecx - wf * 0.28, gy + rise * 0.45)]
    _poly(dr, hip, end_col)
    # small gable triangle (pale barge board, dark gable face)
    _poly(dr, [(ecx - wf * 0.30, gy + rise * 0.47), (ecx, gy - rise * 0.02), (ecx + wf * 0.30, gy + rise * 0.47)],
          _mix(wood[0], (0, 0, 0), 0.2))
    _poly(dr, [(ecx - wf * 0.24, gy + rise * 0.42), (ecx, gy + rise * 0.10), (ecx + wf * 0.24, gy + rise * 0.42)],
          wall[1] if not night else wall[0])
    # eave shadow on the walls
    sh = _mix(wall[0], (0, 0, 0), 0.25) if not night else wood[0]
    dr.rectangle([e0, yt, e1, yt + max(2 * s, hw * 0.12)], fill=sh)
    _poly(dr, [(near_x, yt), (far_x, yt - rec), (far_x, yt - rec + max(2 * s, hw * 0.12)), (near_x, yt + max(2 * s, hw * 0.12))], sh)
    # ridge: dark stacked tiles with raised onigawara ends
    rw_ = max(2 * s, w * 0.035)
    dr.line([(ecx, gy), ridge_b], fill=roof[0], width=int(round(rw_)))
    for (px_, py_) in (((ecx, gy), ridge_b) if w >= 32 * s else ()):
        dr.rectangle([px_ - rw_ * 0.7, py_ - rw_ * 1.3, px_ + rw_ * 0.7, py_ + rw_ * 0.3], fill=roof[0])
    # seat
    dr.rectangle([min(e0, l0) - ov * 0.4, base, max(e1, l1) + ov * 0.4, base + max(2 * s, w * 0.02)],
                 fill=_mix(wall[0], (0, 0, 0), 0.5) if not night else wood[0])
    return out
