"""kit_fresh: a detail library drawn fresh (g-details-c) for golden-age near/middle ground.

Every element is built from many sub-shapes in 3-5 inks (light, mid, shade, deep, accent) with a contact shadow.
Inks come in as a dict `K` (see `inks()`); `lt` = -1 when the light comes from the left, +1 from the right.
All coordinates are design units (1600-wide frame). Shapes are flat fills (no blur, no noise): any texture is a
designed set of marks, seeded, sized at or above galib.GRAIN_D / ACCENT_D.
"""
import math
import random

from poster import path, smooth_path

ACC = 2.6   # smallest accent mark (design units; frame scale 1.25 makes it ~2.6 app px)


def _f(v):
    return f"{v:.1f}"


# ----------------------------------------------------------------------------------------------- conifers
def conifer(s, x, y, h, K, lt, rng, kind="arolla", lean=0.0):
    """A conifer as tiers of drooping branch masses on a ragged spire.

    kind: 'spruce' (narrow, many tiers, strong droop), 'larch' (airy, golden, gaps showing the trunk),
    'arolla' (Swiss stone pine: broader, rounded clumpy crown, fewer heavier tiers).
    K keys: lit, mid, shade, deep, trunk. Returns the crown's bbox.
    """
    cfg = dict(spruce=(0.30, 9, 0.55, 0.12), larch=(0.34, 7, 0.40, 0.18), arolla=(0.42, 6, 0.30, 0.16))[kind]
    wr, nt, droop, trunk_h = cfg
    nt = max(3, int(nt * min(1.4, max(0.6, h / 60.0))))
    w = h * wr
    base = y - h * trunk_h
    # trunk (seen below the lowest tier and through larch gaps)
    tw = max(ACC, h * 0.045)
    s.p(path([(x - tw / 2, y + 1), (x + tw / 2, y + 1), (x + tw * 0.2 + lean * h, y - h * 0.9), (x - tw * 0.2 + lean * h, y - h * 0.9)]),
        K["trunk"])
    # contact shadow on the ground, cast away from the light
    s.p(smooth_path([(x - w * 0.5 - lt * w * 0.2, y + 1), (x - lt * w * 0.9, y - 1.5), (x - lt * w * 1.5, y + 2),
                     (x - lt * w * 0.6, y + 4), (x + w * 0.4, y + 3)]), K["deep"])
    tiers = []
    for i in range(nt):
        t = i / (nt - 1)                      # 0 bottom .. 1 top
        ty = base - (h - h * trunk_h) * (t ** 0.92) * 0.92
        tw_ = w * (1 - t) ** 0.85 * rng.uniform(0.82, 1.12)
        if kind == "arolla":
            tw_ = w * math.sqrt(max(0.0, 1 - t ** 1.6)) * rng.uniform(0.8, 1.1) * (0.85 if t < 0.15 else 1.0)
        th = (h * (1 - trunk_h) / nt) * rng.uniform(1.35, 1.8)
        cx = x + lean * h * (1 - (y - ty) / h * 0.2) * ((y - ty) / h)
        tiers.append((cx, ty, tw_, th))
    drawn = tiers[0]
    # draw bottom-up: each tier = a drooping mass (shoulder at the trunk, tips hanging lower and outward)
    for i, (cx, ty, tw_, th) in enumerate(tiers):
        if tw_ < 2.5:
            continue
        drawn = (cx, ty, tw_, th)
        if kind == "larch" and i % 3 == 1 and rng.random() < 0.6:
            tw_ *= 0.7      # larch: airy, irregular whorls
        d = droop * th
        lpts = []
        # left half outline: from top of the tier at the trunk, out and down to a drooping tip, back in underneath
        top = (cx, ty - th * 0.55)
        ltip = (cx - tw_, ty + d * rng.uniform(0.7, 1.2))
        rtip = (cx + tw_, ty + d * rng.uniform(0.7, 1.2))
        n_lobe = 3 if kind != "arolla" else 4
        under = []
        for j in range(n_lobe + 1):            # ragged underside: small hanging lobes
            u = j / n_lobe
            ux = ltip[0] + (rtip[0] - ltip[0]) * u
            uy = ty + d * 0.4 + th * 0.18 * (1 - abs(u - 0.5) * 2) + (th * 0.22 if j % 2 else 0) * rng.uniform(0.4, 1)
            under.append((ux, uy))
        shoulder_l = (cx - tw_ * 0.45, ty - th * 0.25 + rng.uniform(-1, 1))
        shoulder_r = (cx + tw_ * 0.45, ty - th * 0.25 + rng.uniform(-1, 1))
        poly = [top, shoulder_r, rtip] + under[::-1][1:-1] + [ltip, shoulder_l]
        s.p(path(poly), K["shade"])
        if h > 120 and tw_ > 14:
            # a big near tree: each tier breaks into drooping branch sprays (sub-masses hanging below the tier,
            # darker toward the trunk), so the silhouette is ragged and the tier never reads as one blade
            for side in (-1, 1):
                for j in range(2):
                    u = 0.45 + 0.35 * j + rng.uniform(-0.06, 0.06)
                    bx_ = cx + side * tw_ * u
                    by_ = ty + d * (0.5 + 0.5 * u) + th * 0.15
                    bw_ = tw_ * rng.uniform(0.22, 0.32)
                    spray = [(bx_ - bw_, by_ - th * 0.2), (bx_ + side * bw_ * 0.2, by_ - th * 0.35), (bx_ + bw_, by_ - th * 0.15),
                             (bx_ + bw_ * 0.6, by_ + th * 0.25), (bx_ + side * bw_ * 0.9, by_ + th * 0.5),
                             (bx_, by_ + th * 0.3), (bx_ - bw_ * 0.7, by_ + th * 0.35)]
                    s.p(path(spray), K["deep"] if j == 0 else K["shade"])
                    if (side < 0) == (lt < 0):
                        s.p(path([(bx_ - bw_ * 0.8, by_ - th * 0.18), (bx_ + side * bw_ * 0.2, by_ - th * 0.33), (bx_ + bw_ * 0.8, by_ - th * 0.12),
                                  (bx_, by_ + th * 0.02)]), K["mid"])
        # lit half: the light side of the tier, upper part, with a ragged inner edge
        if lt < 0:
            lp = [top, (cx + tw_ * 0.08, ty - th * 0.15), (cx - tw_ * 0.15, ty + d * 0.35), ltip, shoulder_l]
        else:
            lp = [top, shoulder_r, rtip, (cx + tw_ * 0.15, ty + d * 0.35), (cx - tw_ * 0.08, ty - th * 0.15)]
        if tw_ > 4:
            s.p(path(lp), K["mid"])
        if tw_ > 8 and kind != "spruce" or tw_ > 10:
            # a lit crest on the outer upper edge of the light side
            if lt < 0:
                cp = [(cx - tw_ * 0.25, ty - th * 0.38), shoulder_l, ltip, (cx - tw_ * 0.62, ty - th * 0.02)]
            else:
                cp = [(cx + tw_ * 0.25, ty - th * 0.38), shoulder_r, rtip, (cx + tw_ * 0.62, ty - th * 0.02)]
            s.p(path(cp), K["lit"])
    # ragged spire tip
    cx, ty, tw_, th = drawn          # the tip grows from the last DRAWN tier (a skipped top left a floating needle)
    tip_h = h * 0.10
    s.p(path([(cx - 2.2, ty - th * 0.3), (cx + lean * 4, ty - th * 0.3 - tip_h), (cx + 2.2, ty - th * 0.3)]), K["shade"])
    if lt < 0:
        s.p(path([(cx - 2.2, ty - th * 0.3), (cx + lean * 4, ty - th * 0.3 - tip_h), (cx, ty - th * 0.3)]), K["mid"])
    return (x - w, base - h, x + w, y)


def stand(s, x0, x1, ground, K, lt, seed, h=(26, 44), rows=4, kinds=("arolla", "spruce"), larch_share=0.18,
          Kl=None, gullies=2, density=1.0, front_drop=10):
    """A broad forest stand: a dark under-mass, then offset rows of whole trees back to front (smaller and
    darker behind), with gullies (crownless dark strips) and a ragged top. ground(x) = the stand's foot y."""
    rng = random.Random(seed)
    # gully centres
    gx = sorted(rng.uniform(x0 + 0.15 * (x1 - x0), x1 - 0.15 * (x1 - x0)) for _ in range(gullies))
    gw = [rng.uniform(18, 34) for _ in gx]

    def in_gully(x):
        return any(abs(x - c) < w / 2 for c, w in zip(gx, gw))

    # under-mass: a dark body so the gaps between crowns never show sky; ragged top a bit below the back row tips
    pts = []
    x = x0
    while x <= x1:
        edge = min(1.0, max(0.15, (x1 - x) / 70.0)) ** 0.6     # the stand thins out at its far end (no cut wall)
        top_ = ground(x) - (h[0] * (rows - 0.6) * 0.42 + rng.uniform(0, h[0] * 0.25)) * edge
        if in_gully(x):
            top_ += h[0] * 0.25
        # spire teeth, not a smooth dome: the under-mass top reads as more crowns in the dark
        pts += [(x - 3.5, top_ + h[0] * 0.12), (x, top_ - h[0] * rng.uniform(0.15, 0.4)), (x + 3.5, top_ + h[0] * 0.12)]
        x += 7
    s.p(path(pts + [(x1, ground(x1) + 2), (x0, ground(x0) + 2)]), K["deep"])
    for r in range(rows):           # back row first
        depth = (rows - 1 - r) / max(1, rows - 1)   # 1 = back
        sc = 1 - 0.35 * depth
        dy = -depth * h[0] * 0.42 * (rows - 1) / max(1, rows - 1) * 1.0
        step = (h[0] * 0.42 * sc) / density
        x = x0 + rng.uniform(0, step)
        while x < x1:
            if not (in_gully(x) and rng.random() < 0.85):
                kind = rng.choice(kinds)
                KK = K
                if Kl and rng.random() < larch_share:
                    kind, KK = "larch", Kl
                hh = rng.uniform(*h) * sc * min(1.0, max(0.45, (x1 - x) / 70.0)) ** 0.6
                if depth > 0.5:     # back rows: a step darker (aerial depth in shade)
                    # back rows: two inks only (mid light side, shade body): their small lit crests made specks,
                    # one ink made a dark dome
                    KK = dict(KK, lit=KK["mid"], mid=KK["mid"], shade=KK["shade"])
                conifer(s, x, ground(x) + dy + rng.uniform(-2, 3) + (front_drop if r == rows - 1 else 0) * 0.3, hh, KK, lt, rng,
                        kind=kind, lean=rng.uniform(-0.03, 0.03))
            x += step * rng.uniform(0.7, 1.25)


def far_stand(s, x0, x1, ground, K, seed, h=10, step=7):
    """A far stand: a mass with rows of small spires (two inks only, low contrast)."""
    rng = random.Random(seed)
    pts = []
    x = x0
    while x <= x1:
        hh = h * rng.uniform(0.7, 1.3)
        pts += [(x - step * 0.5, ground(x) - hh * 0.35), (x, ground(x) - hh), (x + step * 0.5, ground(x) - hh * 0.35)]
        x += step * rng.uniform(0.8, 1.2)
    s.p(path(pts + [(x1, ground(x1) + 1), (x0, ground(x0) + 1)]), K["far"])


# ----------------------------------------------------------------------------------------------- buildings
def chalet(s, x, y, w, K, lt, rng, night=False, storeys=2, facing=1, stadel=False, lit_share=0.7):
    """A Valais chalet in three-quarter view: white masonry base, sun-blackened larch timber above, a grey
    stone-slab roof with deep overhanging eaves and the eave shadow on the walls, framed windows (lit at night),
    a chimney. `facing` +1 shows the gable front on the left and the long side receding right; -1 mirrored.
    `stadel`: a granary on mushroom stone stilts (no windows, slots). Returns the list of window rects."""
    f = facing
    gw = w * 0.55            # gable front width
    sw = w * 0.45            # side wall (foreshortened)
    hb = w * (0.22 if not stadel else 0.12)    # masonry base height
    ht = w * 0.34 * (storeys - 0.6)            # timber height
    pitch = 0.42
    # x positions: gable front from gx0..gx1, side from gx1..sx1 (for f=+1)
    gx0 = x - f * w / 2
    gx1 = gx0 + f * gw
    sx1 = gx1 + f * sw
    rise = w * 0.05          # the receding side's top/bottom rises a little (three-quarter view)
    yb = y
    wall_top = yb - hb - ht
    ridge_y = wall_top - gw / 2 * pitch * 2
    gmid = (gx0 + gx1) / 2
    front_lit = (lt < 0) == (f > 0)          # the gable faces the light?
    gfront = K["wall_lit"] if front_lit else K["wall_sh"]
    gside = K["wall_sh"] if front_lit else K["wall_lit"]
    tfront = K["wood_lit"] if front_lit else K["wood_sh"]
    tside = K["wood_sh"] if front_lit else K["wood_lit"]
    # contact shadow
    s.p(path([(gx0 - f * 4, yb + 1), (sx1 + f * 10, yb - rise + 1), (sx1 + f * 18 * (-lt if lt * f < 0 else 1), yb + 4),
              (gx0, yb + 5)]), K["ground_sh"])
    if stadel:
        # mushroom stilts: posts with flat stone discs
        for px in (gx0 + f * gw * 0.15, gx1 - f * gw * 0.15, gx1 + f * sw * 0.55, sx1 - f * sw * 0.1):
            yy = yb - (rise if (px - gx1) * f > 0 else 0) * min(1, abs(px - gx1) / max(1, sw))
            s.rect(px - 2.2, yy - hb, 4.4, hb + 1, K["wall_sh"])
            s.p(path([(px - 6, yy - hb), (px + 6, yy - hb), (px + 4, yy - hb - 3), (px - 4, yy - hb - 3)]), K["stone"])
        yb2 = yb - hb - 3
        hb_ = 0
    else:
        yb2 = yb
        hb_ = hb
    # masonry base: gable part and side part
    if hb_:
        s.p(path([(gx0, yb2 + 1), (gx1, yb2 + 1), (gx1, yb2 - hb_), (gx0, yb2 - hb_)]), gfront)
        s.p(path([(gx1, yb2 + 1), (sx1, yb2 - rise + 1), (sx1, yb2 - rise - hb_), (gx1, yb2 - hb_)]), gside)
        # a door in the base on the side, with a stone sill path
        dx = gx1 + f * sw * 0.55
        s.p(path([(dx, yb2 - rise * 0.55 + 1), (dx + f * sw * 0.16, yb2 - rise * 0.7 + 1),
                  (dx + f * sw * 0.16, yb2 - rise * 0.7 - hb_ * 0.78), (dx, yb2 - rise * 0.55 - hb_ * 0.78)]), K["deep"])
    tb = yb2 - hb_
    # timber storey
    s.p(path([(gx0, tb), (gx1, tb), (gx1, tb - ht), (gmid, tb - ht - gw * pitch), (gx0, tb - ht)]), tfront)
    s.p(path([(gx1, tb), (sx1, tb - rise), (sx1, tb - rise - ht), (gx1, tb - ht)]), tside)
    # plank seams on the gable: 1-2 darker horizontal bands (designed, >= ACC thick)
    for k in range(1, storeys + 1):
        yy = tb - ht * k / (storeys + 0.6)
        s.p(path([(gx0, yy), (gx1, yy), (gx1, yy - ACC * 0.9), (gx0, yy - ACC * 0.9)]), K["wood_sh"] if front_lit else K["deep"])
    # windows (framed): on the gable 2 per storey, on the side 2-3 per storey
    wins = []
    ww, wh = max(ACC * 1.6, gw * 0.15), max(ACC * 1.8, ht * 0.22)
    for k in range(storeys):
        yy = tb - ht * (k + 0.45) / storeys - wh / 2
        for u in (0.28, 0.72):
            wx = gx0 + f * gw * u - ww / 2
            wins.append((wx, yy, ww, wh, "g"))
        nside = 2 if sw < 22 else 3
        for j in range(nside):
            u = (j + 0.6) / (nside + 0.2)
            wx = gx1 + f * sw * u
            wins.append((wx - ww * 0.4, yy - rise * u, ww * 0.8, wh, "s"))
    for (wx, wy, w_, h_, side) in wins:
        lit = night and rng.random() < lit_share and not stadel   # granaries hold hay, not people
        s.rect(wx - 1.1, wy - 1.1, w_ + 2.2, h_ + 2.2, K["frame"])            # white frame
        s.rect(wx, wy, w_, h_, K["win_lit"] if lit else K["pane"])
        if not night:
            s.rect(wx, wy, w_, ACC * 0.55 + 0.4, K["deep"])                     # lintel shadow
    # balcony along the gable's lower storey
    if storeys >= 2 and not stadel:
        by = tb - ht * 0.42
        s.p(path([(gx0 - f * 2, by), (gx1, by), (gx1, by + ACC * 1.6), (gx0 - f * 2, by + ACC * 1.6)]), K["wood_sh"])
    # roof: gable eave lines overhanging, the side roof plane as a parallelogram (lit plane), slab courses
    ov = w * 0.10
    apex = (gmid, tb - ht - gw * pitch - 2)
    le = (gx0 - f * ov, tb - ht + gw * pitch * ov / (gw / 2) * 0.5 + 2)
    re = (gx1 + f * ov * 0.3, tb - ht + 2)
    apex2 = (apex[0] + (sx1 - gx1) + f * ov, apex[1] - rise)
    re2 = (re[0] + (sx1 - gx1) + f * ov, re[1] - rise)
    side_plane = [apex, re, re2, apex2]
    roof_lit = (lt > 0) == (f > 0)          # the side plane faces away from the gable: lit if light from that side
    s.p(path(side_plane), K["roof_lit"] if roof_lit else K["roof_sh"])
    # slab courses: 2-3 darker bands across the side plane
    for k in (0.38, 0.7):
        a = (apex[0] + (re[0] - apex[0]) * k, apex[1] + (re[1] - apex[1]) * k)
        b = (apex2[0] + (re2[0] - apex2[0]) * k, apex2[1] + (re2[1] - apex2[1]) * k)
        s.p(path([a, b, (b[0], b[1] + ACC * 0.8), (a[0], a[1] + ACC * 0.8)]), K["roof_sh"] if roof_lit else K["deep"])
    # gable verge (the near roof edge seen in front, thick slab edge) and the eave shadow under it
    s.p(path([le, apex, re, (re[0], re[1] + 3.2), (apex[0], apex[1] + 4), (le[0], le[1] + 3.2)]), K["roof_edge"])
    s.p(path([(gx0, tb - ht + 3), (gmid, tb - ht - gw * pitch + 6), (gx1, tb - ht + 3), (gx1, tb - ht + 7),
              (gmid, tb - ht - gw * pitch + 11), (gx0, tb - ht + 7)]), K["deep"])
    s.p(path([(gx1, tb - ht + 3), (sx1, tb - ht - rise + 3), (sx1, tb - ht - rise + 7.5), (gx1, tb - ht + 7.5)]), K["deep"])
    # chimney on the side plane, with a slab cap
    if not stadel:
        cx = apex[0] + (apex2[0] - apex[0]) * 0.65
        cy = apex[1] + (apex2[1] - apex[1]) * 0.65 + 5
        s.rect(cx - 2.6, cy - 10, 5.2, 11, K["wall_sh"])
        s.rect(cx - 3.6, cy - 12, 7.2, 2.6, K["roof_edge"])
    return (apex[0], apex[1] - 12)       # chimney/smoke anchor-ish


def church(s, x, y, w, K, lt, rng, night=False):
    """A white Valais church in three-quarter view: nave with slab roof, a square tower with a pointed spire
    (lit/shade planes), round-headed windows, an eave shadow."""
    nave_w, nave_l, nh = w * 0.5, w * 0.55, w * 0.42
    gx0 = x - w * 0.25
    gx1 = gx0 + nave_w
    sx1 = gx1 + nave_l
    rise = w * 0.04
    front_lit = lt < 0
    s.p(path([(gx0 - 4, y + 1), (sx1 + 18, y - rise + 1), (sx1 + 22, y + 5), (gx0, y + 6)]), K["ground_sh"])
    s.p(path([(gx0, y), (gx1, y), (gx1, y - nh), ((gx0 + gx1) / 2, y - nh - nave_w * 0.45), (gx0, y - nh)]),
        K["wall_lit"] if front_lit else K["wall_sh"])
    s.p(path([(gx1, y), (sx1, y - rise), (sx1, y - rise - nh), (gx1, y - nh)]), K["wall_sh"] if front_lit else K["wall_lit"])
    apex = ((gx0 + gx1) / 2, y - nh - nave_w * 0.45 - 2)
    s.p(path([apex, (gx1 + 3, y - nh + 2), (sx1 + 5, y - nh - rise + 2), (apex[0] + nave_l + 5, apex[1] - rise)]), K["roof_sh"])
    s.p(path([(gx0 - 3, y - nh + 2), apex, (gx1 + 3, y - nh + 2), (gx1 + 3, y - nh + 5), (apex[0], apex[1] + 4), (gx0 - 3, y - nh + 5)]), K["roof_edge"])
    s.p(path([(gx1, y - nh + 4), (sx1, y - nh - rise + 4), (sx1, y - nh - rise + 8), (gx1, y - nh + 8)]), K["deep"])
    # nave windows (round-headed: rect + half-disc), lit at night
    for u in (0.25, 0.55, 0.85):
        wx = gx1 + nave_l * u
        wy = y - nh * 0.62 - rise * u
        col = K["win_lit"] if night else K["pane"]
        s.rect(wx - 2.4, wy, 4.8, nh * 0.3, col)
        s.circle(wx, wy + 0.2, 2.4, col)
    # door in the gable
    dx = (gx0 + gx1) / 2
    s.p(f"M{_f(dx - 4)},{_f(y + 0.5)} L{_f(dx - 4)},{_f(y - 11)} Q{_f(dx)},{_f(y - 16)} {_f(dx + 4)},{_f(y - 11)} L{_f(dx + 4)},{_f(y + 0.5)} Z",
        K["deep"])
    s.circle(dx, y - nh - 4, 3.2, K["deep"])           # rose window
    # tower on the far side of the nave (left), square, with spire
    tx0 = gx0 - w * 0.2
    tw = w * 0.2
    th = w * 1.05
    s.rect(tx0, y - th, tw, th + 0.5, K["wall_lit"] if front_lit else K["wall_sh"])
    s.p(path([(tx0 + tw, y), (tx0 + tw + tw * 0.45, y - rise), (tx0 + tw + tw * 0.45, y - th - rise), (tx0 + tw, y - th)]),
        K["wall_sh"] if front_lit else K["wall_lit"])
    # belfry openings
    for k, xx in enumerate((tx0 + tw * 0.3, tx0 + tw * 0.7)):
        s.p(f"M{_f(xx - 1.8)},{_f(y - th + 16)} L{_f(xx - 1.8)},{_f(y - th + 8)} Q{_f(xx)},{_f(y - th + 5)} {_f(xx + 1.8)},{_f(y - th + 8)} L{_f(xx + 1.8)},{_f(y - th + 16)} Z",
            K["win_lit"] if night else K["deep"])
    s.rect(tx0 + tw * 0.25, y - th * 0.48, tw * 0.5, th * 0.07, K["clock"])       # clock face band (accent)
    sp_top = (tx0 + tw * 0.62, y - th - tw * 2.4)
    s.p(path([(tx0 - 2, y - th + 1), sp_top, (tx0 + tw * 0.62, y - th + 3)]), K["roof_lit"] if lt < 0 else K["roof_sh"])
    s.p(path([(tx0 + tw * 0.62, y - th + 3), sp_top, (tx0 + tw + tw * 0.45 + 2, y - th - rise + 1)]),
        K["roof_sh"] if lt < 0 else K["roof_lit"])
    s.rect(sp_top[0] - 0.9, sp_top[1] - 7, 1.8, 7, K["deep"])
    s.rect(sp_top[0] - 2.6, sp_top[1] - 5, 5.2, 1.6, K["deep"])
    return sp_top


# ----------------------------------------------------------------------------------------------- rocks
def boulder(s, x, y, w, h, K, lt, rng, tufts=True, lichen=True, cracks=1, sink=0.18):
    """A faceted boulder seated in the turf: irregular silhouette (8-11 vertices), a lit top plane, a shaded side
    plane, a dark crack with a lit lip, lichen spots, a cast shadow and grass tufts at its foot."""
    n = rng.randint(8, 11)
    pts = []
    for i in range(n + 1):
        a = math.pi * (1 - i / n)                 # left (pi) -> right (0), over the top
        rr = rng.uniform(0.82, 1.08)
        px = x + math.cos(a) * w / 2 * rr
        py = y - math.sin(a) ** 0.75 * h * rr
        pts.append((px, py))
    ybase = y + h * sink * 0.3
    sil = [(x - w / 2 - 2, ybase)] + pts + [(x + w / 2 + 2, ybase)]
    # cast shadow
    s.p(smooth_path([(x - w * 0.5, y + 1), (x - lt * w * 0.9, y - 1), (x - lt * w * 1.05, y + 3), (x, y + 5), (x + lt * w * 0.4, y + 3)]),
        K["ground_sh"])
    s.p(path(sil), K["mid"])
    # top plane: upper vertices, the light side extended
    top = [p for p in pts if p[1] < y - h * 0.55]
    if len(top) >= 2:
        k = 0.25 * lt
        tp = top + [(top[-1][0] - w * 0.05, top[-1][1] + h * 0.22), (top[0][0] + w * (0.1 - k), top[0][1] + h * 0.3)]
        s.p(path(tp), K["lit"])
    # shade side plane (away from the light): from the top ridge down to the base
    if lt < 0:
        sp = [p for p in pts if p[0] > x + w * 0.12] + [(x + w / 2 + 2, ybase), (x + w * 0.05, ybase), (x + w * 0.18, y - h * 0.45)]
    else:
        sp = [(x - w / 2 - 2, ybase)] + [p for p in pts if p[0] < x - w * 0.12] + [(x - w * 0.18, y - h * 0.45), (x - w * 0.05, ybase)]
    s.p(path(sp), K["shade"])
    # crack(s): a dark zigzag wedge from the top down, with a lit lip on its light side
    for c in range(cracks):
        cx = x + rng.uniform(-0.25, 0.2) * w
        cy = y - h * rng.uniform(0.65, 0.85)
        seg = [(cx, cy)]
        for j in range(3):
            cx += rng.uniform(-0.08, 0.1) * w
            cy += h * rng.uniform(0.15, 0.25)
            seg.append((cx, cy))
        wd = max(ACC * 0.9, w * 0.018)
        s.p(path(seg + [(px + wd, py) for px, py in seg[::-1]]), K["deep"])
        s.p(path([(px - wd * 0.9, py) for px, py in seg] + [(px - 0.1, py) for px, py in seg[::-1]]), K["lit"] if lt < 0 else K["shade"])
    # lichen (pale ochre spots) on the lit top
    if lichen and w > 26:
        for _ in range(rng.randint(2, 4)):
            lx = x + rng.uniform(-0.3, 0.2) * w
            ly = y - h * rng.uniform(0.55, 0.85)
            r = rng.uniform(ACC * 0.8, ACC * 1.4)
            s.p(path([(lx - r * 1.4, ly), (lx - r * 0.3, ly - r * 0.8), (lx + r * 1.2, ly - r * 0.3), (lx + r * 0.5, ly + r * 0.6)]), K["lichen"])
    if tufts:
        for _ in range(rng.randint(2, 4)):
            tx = x + rng.uniform(-0.55, 0.55) * w
            tuft(s, tx, y + rng.uniform(1, 4), rng.uniform(7, 12) * min(1.6, w / 40 + 0.5), K, lt, rng)


def scree(s, x0, x1, y0, y1, K, lt, seed, size=(3, 10), n=40):
    """Graded scree: stones whose size grows with y (nearer/lower = bigger), each a small facet pair."""
    rng = random.Random(seed)
    for _ in range(n):
        t = rng.random() ** 0.8
        y = y0 + (y1 - y0) * t
        x = rng.uniform(x0, x1)
        r = size[0] + (size[1] - size[0]) * t * rng.uniform(0.6, 1.1)
        stone(s, x, y, r, K, lt, rng)


def stone(s, x, y, r, K, lt, rng):
    a = rng.uniform(-0.3, 0.3)
    pts = [(x - r, y), (x - r * 0.6, y - r * 0.55), (x + r * 0.1, y - r * 0.7 + a * r), (x + r * 0.8, y - r * 0.35), (x + r, y)]
    s.p(path(pts), K["mid"])
    if lt < 0:
        s.p(path([(x - r, y), (x - r * 0.6, y - r * 0.55), (x + r * 0.1, y - r * 0.7 + a * r), (x - r * 0.05, y - r * 0.15)]), K["lit"])
    else:
        s.p(path([(x + r, y), (x + r * 0.8, y - r * 0.35), (x + r * 0.1, y - r * 0.7 + a * r), (x + r * 0.05, y - r * 0.15)]), K["lit"])
    s.p(path([(x - r, y), (x + r, y), (x + r * 0.7, y + max(1.6, r * 0.22)), (x - r * 0.8, y + max(1.6, r * 0.2))]), K["shade"])


# ----------------------------------------------------------------------------------------------- ground cover
def tuft(s, x, y, h, K, lt, rng, blades=None):
    """A grass tuft: a fan of tapering blades (each >= ACC wide at its foot), shade blades behind, lit in front."""
    nb = blades or rng.randint(4, 6)
    for layer, col in ((0, K["tuft_sh"]), (1, K["tuft_lit"])):
        for i in range(nb // 2 + layer):
            a = rng.uniform(-0.75, 0.75) + (0.1 * lt if layer else 0)
            hh = h * rng.uniform(0.6, 1.0) * (0.85 if layer else 1)
            bx = x + rng.uniform(-h * 0.18, h * 0.18)
            bw = max(ACC * 0.9, h * 0.10)
            tx, ty = bx + math.sin(a) * hh, y - math.cos(a) * hh
            s.p(path([(bx - bw, y + 0.5), (tx, ty), (bx + bw, y + 0.5)]), col)


def flower_drift(s, x0, x1, ycen, ydep, K, seed, n, cols, r=(1.3, 2.2), slope=0.0):
    """A drift of flowers in clumps: a few clump centres along a lens, each 3-6 small 4-point marks of ONE colour
    around a common foot (real alpine flowers grow in cushions), denser in the middle; never an even confetti."""
    rng = random.Random(seed)
    nc = max(2, n // 5)
    for _ in range(nc):
        u = 0.5 + rng.gauss(0, 0.22)
        u = min(0.97, max(0.03, u))
        cx = x0 + (x1 - x0) * u
        cy = ycen + slope * (cx - x0) + rng.gauss(0, 0.3) * ydep * math.sin(math.pi * u) ** 0.7
        col = rng.choice(cols)
        for _ in range(rng.randint(3, 6)):
            x = cx + rng.gauss(0, 3.2)
            y = cy + rng.gauss(0, 1.6)
            rr = rng.uniform(*r)
            s.p(path([(x - rr, y), (x, y - rr * 1.1), (x + rr, y), (x, y + rr * 0.8)]), col)


def cotton_grass(s, x, y, h, K, rng, n=5, lt=-1):
    """Cotton-grass: a sedge tuft with several thin stems and ragged white heads (3-lobe tufts, not discs)."""
    tuft(s, x, y, h * 0.45, K, lt, rng, blades=6)
    for _ in range(n):
        x0 = x + rng.uniform(-h * 0.25, h * 0.25)
        a = rng.uniform(-0.25, 0.25)
        hh = h * rng.uniform(0.6, 1.0)
        tx, ty = x0 + math.sin(a) * hh, y - hh
        sw = max(0.9, h * 0.011)
        # the stem bends over a little at the top (the head nods)
        mx, my = x0 + math.sin(a) * hh * 0.6, y - hh * 0.62
        s.p(path([(x0 - sw, y), (mx - sw * 0.8, my), (tx - sw * 0.6, ty), (tx + sw * 0.6, ty), (mx + sw * 0.8, my), (x0 + sw, y)]),
            K["stem"])
        r = max(2.8, h * 0.055) * rng.uniform(0.85, 1.15)
        hx, hy = tx + math.sin(a) * r * 0.6, ty - r * 0.55

        def fluff(cx, cy, rr, n=11):
            pts = []
            for j in range(n):
                aa = 2 * math.pi * j / n + rng.uniform(-0.12, 0.12)
                k = rr * (1.0 if j % 2 else 0.72) * rng.uniform(0.9, 1.1)
                pts.append((cx + math.cos(aa) * k * 0.95, cy + math.sin(aa) * k * 1.12))
            return path(pts)
        s.p(fluff(hx, hy, r * 1.05), K["tuft_head_sh"])                          # shade body
        s.p(fluff(hx + lt * r * 0.22, hy - r * 0.22, r * 0.9), K["tuft_head"])   # lit body, offset toward the light


def ground_texture(s, x0, x1, ytop, ybot, ink, seed, near_y, far_mark=(2.6, 1.6), near_mark=(10, 3.2), density=0.6,
                   slope=0.0, clip_fn=None):
    """Crayon texture of the turf that grows with nearness: far = short flat dashes, near = longer tapered strokes;
    marks are aligned with the ground's slope. clip_fn(x, y) -> True to keep."""
    rng = random.Random(seed)
    y = ytop
    while y < ybot:
        t = max(0.0, min(1.0, (y - ytop) / max(1.0, near_y - ytop)))
        ml = far_mark[0] + (near_mark[0] - far_mark[0]) * t
        mh = far_mark[1] + (near_mark[1] - far_mark[1]) * t
        x = x0 + rng.uniform(0, ml * 3)
        while x < x1:
            if rng.random() < density:
                yy = y + rng.uniform(-mh, mh) + slope * (x - x0)
                if clip_fn is None or clip_fn(x, yy):
                    a = slope
                    s.p(path([(x - ml / 2, yy + mh * 0.3 - a * ml / 2), (x - ml * 0.1, yy - mh * 0.5), (x + ml / 2, yy + mh * 0.2 + a * ml / 2),
                              (x, yy + mh * 0.5)]), ink)
            x += ml * rng.uniform(2.2, 4.0)
        y += mh * rng.uniform(2.6, 3.6)


def foot_path(s, pts, w0, w1, K, seed, stones=True, lt=-1):
    """A worn footpath: a tapering ribbon (narrow far, wide near) with a lit tread and edge stones."""
    rng = random.Random(seed)
    n = len(pts)
    L, R = [], []
    for i, (x, y) in enumerate(pts):
        t = i / (n - 1)
        w = w0 + (w1 - w0) * t
        if i < n - 1:
            dx, dy = pts[i + 1][0] - x, pts[i + 1][1] - y
        else:
            dx, dy = x - pts[i - 1][0], y - pts[i - 1][1]
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        L.append((x + nx * w / 2, y + ny * w / 2))
        R.append((x - nx * w / 2, y - ny * w / 2))
    s.p(smooth_path(L + R[::-1]), K["path_sh"])
    L2 = [(x + (lx - x) * 0.55, y + (ly - y) * 0.55 - 0.6) for (x, y), (lx, ly) in zip(pts, L)]
    R2 = [(x + (rx - x) * 0.3, y + (ry - y) * 0.3 - 0.6) for (x, y), (rx, ry) in zip(pts, R)]
    s.p(smooth_path(L2 + R2[::-1]), K["path"])
    if stones:
        Ks = dict(lit=K["stone_lit"], mid=K["stone"], shade=K["stone_sh"])
        for i in range(1, n, 2):
            t = i / (n - 1)
            for side in (L, R):
                if rng.random() < 0.6:
                    x, y = side[i]
                    stone(s, x + rng.uniform(-2, 2), y + 1, 2.2 + 3.5 * t, Ks, lt, rng)


def dry_wall(s, pts, h0, h1, K, lt, seed):
    """A dry-stone wall following pts (far -> near): a dark body with rows of lit stone tops."""
    rng = random.Random(seed)
    n = len(pts)
    top, bot = [], []
    for i, (x, y) in enumerate(pts):
        h = h0 + (h1 - h0) * i / (n - 1)
        top.append((x, y - h))
        bot.append((x, y + 1))
    s.p(path(top + bot[::-1]), K["stone_sh"])
    for i in range(n - 1):
        (xa, ya), (xb, yb) = pts[i], pts[i + 1]
        h = h0 + (h1 - h0) * i / (n - 1)
        k = max(2, int(abs(xb - xa) / max(4.5, h * 0.9)))
        for j in range(k):
            u0, u1 = j / k + 0.06, (j + 1) / k - 0.06
            x0, x1 = xa + (xb - xa) * u0, xa + (xb - xa) * u1
            y0, y1 = ya + (yb - ya) * u0 - h, ya + (yb - ya) * u1 - h
            s.p(path([(x0, y0 + 0.5), (x0 + (x1 - x0) * 0.2, y0 - h * 0.18), (x1, y1 - h * 0.08), (x1, y1 + h * 0.35), (x0, y0 + h * 0.35)]),
                K["stone_lit"] if (j + i) % 3 else K["stone"])
            if h > 6:
                ym = (y0 + y1) / 2 + h * 0.55
                xm = (x0 + x1) / 2 + (rng.uniform(-1, 1) * (x1 - x0) * 0.2)
                s.p(path([(xm - (x1 - x0) * 0.45, ym), (xm, ym - h * 0.18), (xm + (x1 - x0) * 0.45, ym), (xm, ym + h * 0.2)]), K["stone"])


def fence(s, pts, h, K, seed):
    """A split-rail fence: posts (>= ACC wide) and two rails following the ground."""
    for i, (x, y) in enumerate(pts):
        s.rect(x - 1.4, y - h, 2.8, h + 1, K["wood_sh"])
    for k in (0.35, 0.75):
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            s.p(path([(xa, ya - h * k), (xb, yb - h * k), (xb, yb - h * k + 1.6), (xa, ya - h * k + 1.6)]), K["wood_lit"])


# ----------------------------------------------------------------------------------------------- life
def hiker(s, x, y, h, K, lt, rng, facing=1, stride=0.5):
    """A walker in three tones: tapered coat (lit/shade split), legs mid-stride, a hat brim, a rucksack with a lit
    flap, a walking stick. K keys: coat, coat_sh, dark, pack, pack_lit, skin."""
    f = facing
    u = h / 30.0
    # legs (mid-stride, tapering), boots
    for k, sgn in enumerate((-1, 1)):
        fx = x + sgn * stride * 5 * u * f
        s.p(path([(x - 1.6 * u + sgn * 0.6 * u, y - 11 * u), (x + 1.6 * u + sgn * 0.6 * u, y - 11 * u),
                  (fx + 1.2 * u, y - 0.5), (fx - 1.4 * u, y - 0.5)]), K["dark"])
        s.p(path([(fx - 1.6 * u, y + 0.5), (fx + 2.6 * u * f, y + 0.5), (fx + 1.6 * u * f, y - 1.8 * u), (fx - 1.4 * u, y - 1.8 * u)]),
            K["dark"])
    # coat: tapered, a little wider at the hem
    coat = [(x - 3.0 * u, y - 23 * u), (x + 3.0 * u, y - 23 * u), (x + 4.2 * u, y - 10 * u), (x - 4.2 * u, y - 10 * u)]
    s.p(path(coat), K["coat"])
    half = [(x, y - 23 * u), (x + 3.0 * u * (-lt), y - 23 * u), (x + 4.2 * u * (-lt), y - 10 * u), (x, y - 10 * u)]
    s.p(path(half), K["coat_sh"])
    # rucksack on the back (behind = -f side)
    px = x - f * 4.6 * u
    s.p(path([(px - 2.6 * u, y - 23.5 * u), (px + 2.6 * u, y - 23.5 * u), (px + 2.9 * u, y - 13 * u), (px - 2.9 * u, y - 13 * u)]), K["pack"])
    s.p(path([(px - 2.6 * u, y - 23.5 * u), (px + 2.6 * u, y - 23.5 * u), (px + 2.4 * u, y - 20 * u), (px - 2.4 * u, y - 20 * u)]), K["pack_lit"])
    # head + hat with brim
    s.circle(x + f * 0.4 * u, y - 26 * u, 2.7 * u, K["skin"])
    s.p(path([(x - 4.0 * u, y - 27.6 * u), (x + 4.4 * u, y - 27.6 * u), (x + 2.4 * u, y - 29 * u), (x + 1.6 * u, y - 31.5 * u),
              (x - 1.6 * u, y - 31.5 * u), (x - 2.2 * u, y - 29 * u)]), K["dark"])
    # walking stick
    sx_ = x + f * 4.5 * u
    s.p(path([(sx_ - 0.6 * u, y - 18 * u), (sx_ + 0.6 * u, y - 18 * u), (sx_ + f * 3 * u + 0.6 * u, y + 0.5), (sx_ + f * 3 * u - 0.6 * u, y + 0.5)]),
        K["dark"])


def cow(s, x, y, L, K, lt, rng, facing=1, grazing=False):
    """An Eringer cow (dark, compact, short horns) in profile: barrel body with a lit back, head down when grazing,
    four legs, tail. K keys: body, body_lit, dark, horn. L = body length."""
    f = facing
    h = L * 0.42
    by = y - L * 0.30
    body = [(x - f * L * 0.5, by - h * 0.35), (x - f * L * 0.2, by - h * 0.55), (x + f * L * 0.3, by - h * 0.5),
            (x + f * L * 0.5, by - h * 0.25), (x + f * L * 0.45, by + h * 0.35), (x - f * L * 0.45, by + h * 0.38)]
    for k, lx in enumerate((-0.38, -0.22, 0.3, 0.42)):
        xx = x + f * L * lx
        s.p(path([(xx - L * 0.04, by + h * 0.2), (xx + L * 0.04, by + h * 0.2), (xx + L * 0.03, y), (xx - L * 0.035, y)]), K["dark"])
    s.p(path(body), K["body"])
    s.p(path(body[:4] + [(x + f * L * 0.3, by - h * 0.28), (x - f * L * 0.45, by - h * 0.15)]), K["body_lit"])
    hx = x + f * L * 0.58
    hy = by + (h * 0.55 if grazing else -h * 0.05)
    s.p(path([(x + f * L * 0.42, by - h * 0.35), (hx + f * L * 0.12, hy - h * 0.15), (hx + f * L * 0.2, hy + h * 0.3),
              (hx + f * L * 0.05, hy + h * 0.4), (x + f * L * 0.45, by + h * 0.15)]), K["body"])
    s.p(path([(hx - f * L * 0.02, hy - h * 0.2), (hx + f * L * 0.06, hy - h * 0.48), (hx + f * L * 0.08, hy - h * 0.2)]), K["horn"])
    tx = x - f * L * 0.5
    s.p(path([(tx, by - h * 0.3), (tx - f * L * 0.06, by + h * 0.2), (tx - f * L * 0.04, by + h * 0.5), (tx + f * L * 0.01, by - h * 0.1)]),
        K["dark"])
    s.p(smooth_path([(x - L * 0.5, y + 1), (x, y - 1.5), (x + L * 0.6, y + 1), (x, y + 3)]), K["ground_sh"])


def cushion(s, x, y, w, K, lt, rng, flower=None):
    """An alpine cushion plant (moss campion, saxifrage): a low mound of 5-8 small lobes in two greens with a lit
    rim on the light side, optionally dotted with flowers in one colour. K keys: tuft_lit, tuft_sh."""
    n = rng.randint(5, 8)
    lobes = []
    for i in range(n):
        u = (i + 0.5) / n
        lx = x - w / 2 + w * u + rng.uniform(-1.5, 1.5)
        lh = w * 0.32 * math.sin(math.pi * u) ** 0.6 + 1.5
        lobes.append((lx, y - lh, w / n * 0.9))
    s.p(path([(x - w / 2 - 1, y + 1)] + [(lx, ly) for lx, ly, _ in lobes] + [(x + w / 2 + 1, y + 1)]), K["tuft_sh"])
    for lx, ly, r in lobes:
        if (lx < x) == (lt < 0):
            s.p(path([(lx - r, ly + r * 0.6), (lx - r * 0.3, ly - r * 0.25), (lx + r * 0.6, ly), (lx, ly + r * 0.7)]), K["tuft_lit"])
    if flower:
        for lx, ly, r in lobes:
            if rng.random() < 0.7:
                fx, fy = lx + rng.uniform(-r * 0.4, r * 0.4), ly + rng.uniform(0, r * 0.4)
                rr = max(ACC * 0.75, r * 0.4)
                s.p(path([(fx - rr, fy), (fx, fy - rr), (fx + rr, fy), (fx, fy + rr * 0.8)]), flower)


def tussock(s, x, y, w, K, lt, rng):
    """A low tussock / turf hummock in near-tone inks (calm ground that is still articulated): a ragged mound body
    in `body`, a lit top crescent on the light side in `top`, 2-3 blade tips standing out of the crest and a thin
    contact shade in `sh`. Low contrast on purpose (K: body, top, sh)."""
    h = w * rng.uniform(0.22, 0.34)
    n = rng.randint(5, 7)
    crest = []
    for i in range(n + 1):
        u = i / n
        crest.append((x - w / 2 + w * u, y - h * math.sin(math.pi * u) ** 0.7 * rng.uniform(0.8, 1.1)))
    s.p(path([(x - w / 2 - 2, y + 1.5), (x + w / 2 + 2, y + 1.5), (x + w / 2 - 1, y + 3), (x - w / 2 + 1, y + 3)]), K["sh"])
    s.p(path([(x - w / 2 - 1, y + 1)] + crest + [(x + w / 2 + 1, y + 1)]), K["body"])
    side = crest[: n // 2 + 2] if lt < 0 else crest[n // 2 - 1:]
    s.p(path(side + [(px_, py_ + h * 0.35) for px_, py_ in side[::-1]]), K["top"])
    for _ in range(rng.randint(2, 3)):
        bx = x + rng.uniform(-w * 0.35, w * 0.35)
        by = y - h * 0.8
        bh = h * rng.uniform(0.6, 1.1)
        a = rng.uniform(-0.5, 0.5)
        bw = max(ACC * 0.8, w * 0.04)
        s.p(path([(bx - bw, by + 1), (bx + math.sin(a) * bh, by - bh), (bx + bw, by + 1)]), K["top"])


# =============================================================================================== Japan (fuji_fresh)
def _clump(cx, cy, rx, ry, rng, n=9, jag=False):
    """One leaf cluster: an irregular rounded lobe (never a circle)."""
    pts = []
    a0 = rng.uniform(0, 6.28)
    for i in range(n):
        a = a0 + 2 * math.pi * i / n + rng.uniform(-0.18, 0.18)
        rr = rng.uniform(0.72, 1.06) * (0.84 if (jag and i % 2) else 1.0)
        pts.append((cx + math.cos(a) * rx * rr, cy + math.sin(a) * ry * rr))
    return smooth_path(pts)


def _taper(s, x0, y0, x1, y1, w0, w1, col):
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    s.p(path([(x0 + nx * w0, y0 + ny * w0), (x1 + nx * w1, y1 + ny * w1), (x1 - nx * w1, y1 - ny * w1),
              (x0 - nx * w0, y0 - ny * w0)]), col)


CROWN = {   # kind: (width / h, crown top, crown bottom (fractions of h above the foot), cluster size, clusters, flat)
    "maple": (1.15, 1.0, 0.36, 0.15, 26, 0.62),
    "ginkgo": (0.62, 1.0, 0.22, 0.13, 22, 0.9),
    "cherry": (1.4, 0.95, 0.42, 0.11, 34, 0.55),
    "zelkova": (0.95, 1.0, 0.4, 0.14, 24, 0.75),
}


def broadleaf(s, x, y, h, K, lt, rng, kind="maple", ground=None):
    """A broadleaf tree from many leaf clusters: shade clusters first (offset away from the light), the forked trunk
    and branches drawn over them (they show through the gaps), then mid clusters and lit clusters on the light side.
    Maples: a spreading layered crown; ginkgo: an upright ovoid; cherry: a wide umbrella of small clusters with the
    dark branch lines showing; zelkova: a vase. K: lit, mid, shade, deep, trunk (+ ground shade `ground`)."""
    wf, top, bot, cs, n, flat = CROWN[kind]
    # big trees get many more, relatively smaller clusters (the grain stays fine at any size)
    n = min(220, int(n * max(1.0, h / 60.0) ** 1.05))
    cs = cs * min(1.0, (60.0 / h) ** 0.6)
    W = h * wf
    cy0, cy1 = y - h * top, y - h * bot
    ccx, ccy = x, (cy0 + cy1) / 2
    rx, ry = W / 2, (cy1 - cy0) / 2
    if ground:
        s.p(_clump(x + lt * -h * 0.06, y + 1, W * 0.42, max(2.0, h * 0.035), rng, n=10), ground)
    # cluster centres inside the crown envelope (flattened layered tiers for maple/cherry)
    cl = []
    for i in range(n):
        for _ in range(8):
            u, v = rng.uniform(-1, 1), rng.uniform(-1, 1)
            if u * u + v * v <= 1:
                break
        if kind in ("maple", "cherry"):
            v = round(v * 2.5) / 2.5 * 0.9 + rng.uniform(-0.08, 0.08)   # tiers
        if kind == "zelkova":
            u *= 0.55 + 0.45 * (1 - v) / 2
        r = h * cs * rng.uniform(0.7, 1.2)
        cl.append((ccx + u * (rx - r * 0.6), ccy + v * (ry - r * 0.4), r))
    cl.sort(key=lambda c: c[1])
    # trunk + branches
    tw = max(ACC * 0.75, h * 0.035)
    fork = y - h * (0.3 if kind != "ginkgo" else 0.5)
    if h > 150:   # a big tree: a root flare, a gentle S-bend and a lit flank on the light side
        bend = h * 0.03
        L_ = [(x - tw * 2.6, y + 1), (x - tw * 1.3, y - h * 0.05), (x - tw * 0.9 + bend, y - h * 0.16),
              (x - tw * 0.7 - bend * 0.5, fork)]
        R_ = [(x + tw * 0.7 - bend * 0.5, fork), (x + tw * 0.9 + bend, y - h * 0.16), (x + tw * 1.2, y - h * 0.05),
              (x + tw * 2.4, y + 1)]
        s.p(smooth_path(L_ + R_), K["trunk"])
    else:
        s.p(path([(x - tw * 1.5, y + 1), (x - tw * 0.6, fork), (x + tw * 0.7, fork), (x + tw * 1.4, y + 1)]), K["trunk"])
    for c_ in cl:
        if c_[1] > cy1 - ry * 0.2:
            continue
    # shade mass
    for cx_, cy_, r in cl:
        s.p(_clump(cx_ - lt * r * 0.25, cy_ + r * 0.25, r, r * flat, rng, n=11, jag=r > 6), K["shade"])
    # branches over the shade (show through the gaps)
    nb = 5 if (kind == "cherry" or h > 150) else 3
    for i in range(nb):
        u = (i + 0.5) / nb - 0.5
        bx1 = x + u * W * (0.9 if kind != "ginkgo" else 0.4) + rng.uniform(-4, 4)
        by1 = cy0 + (cy1 - cy0) * rng.uniform(0.25, 0.6)
        _taper(s, x + u * tw, fork, bx1, by1, tw * 0.55, max(ACC * 0.4, tw * 0.22), K["trunk"])
        if kind == "cherry" or h > 150:
            _taper(s, bx1, by1, bx1 + u * W * 0.25, by1 - h * 0.08, max(ACC * 0.4, tw * 0.22), ACC * 0.35, K["trunk"])
            mx_, my_ = x + u * tw + (bx1 - x) * 0.55, fork + (by1 - fork) * 0.55
            _taper(s, mx_, my_, mx_ - u * W * 0.18 + rng.uniform(-6, 6), my_ - h * 0.1, max(ACC * 0.4, tw * 0.3), ACC * 0.35,
                   K["trunk"])
    # mid then lit clusters (a few deep pockets left between them)
    for cx_, cy_, r in cl:
        if rng.random() < (0.55 if kind == "cherry" else 0.72):
            s.p(_clump(cx_, cy_, r * 0.85, r * flat * 0.85, rng, n=11, jag=r > 6), K["mid"])
    for cx_, cy_, r in cl:
        side = (cx_ - x) * lt < W * 0.12   # on the light side
        upper = cy_ < ccy + ry * 0.2
        if side and upper and rng.random() < 0.75:
            s.p(_clump(cx_ + lt * r * 0.2, cy_ - r * 0.22, r * 0.55, r * flat * 0.5, rng, n=7), K["lit"])
    if kind in ("maple", "cherry"):   # a few dark pockets in the crown's lower half
        for cx_, cy_, r in cl[-4:]:
            s.p(_clump(cx_ - lt * r * 0.3, cy_ + r * 0.45, r * 0.35, r * 0.2, rng, n=6), K["deep"])


def willow(s, x, y, h, K, lt, rng, ground=None):
    """A weeping willow: a short leaning trunk, a domed head of clusters and long hanging strands (tapered drops in
    three tones, lit strands on the light side). K: lit, mid, shade, deep, trunk."""
    W = h * 0.9
    if ground:
        s.p(_clump(x, y + 1, W * 0.4, max(2.0, h * 0.03), rng, n=10), ground)
    tw = max(ACC, h * 0.04)
    s.p(path([(x - tw * 1.4, y + 1), (x - tw * 0.4 + h * 0.05, y - h * 0.62), (x + tw * 0.6 + h * 0.05, y - h * 0.6), (x + tw * 1.3, y + 1)]),
        K["trunk"])
    top = y - h
    hx = x + h * 0.05
    for col, k0, off in ((K["deep"], 0, 0.06), (K["shade"], 1, 0.0), (K["mid"], 2, -0.03), (K["lit"], 3, -0.05)):
        nn = (24, 30, 26, 12)[k0]
        for i in range(nn):
            u = rng.uniform(-1, 1)
            if k0 == 3 and u * lt < -0.1:
                continue
            sx_ = hx + u * W * 0.5
            sy_ = top + h * 0.12 + h * 0.25 * u * u + rng.uniform(-3, 3) + off * h
            L = h * rng.uniform(0.35, 0.7) * (1 - 0.35 * abs(u)) * (0.75 if k0 == 3 else 1)
            w = max(ACC * 0.5, h * rng.uniform(0.009, 0.016))
            dr = u * h * 0.06
            # a frond: a chain of small narrow leaves along a drooping line (no solid bar)
            m = max(5, int(L / (h * 0.045)))
            ll, lw = h * rng.uniform(0.04, 0.055), max(ACC * 0.5, h * 0.011)
            for j in range(m):
                t = (j + 0.5) / m
                px_ = sx_ + dr * t * t + (lw * 0.6 if j % 2 else -lw * 0.6)
                py_ = sy_ + L * t
                a = (0.35 if j % 2 else -0.35) + u * 0.2
                ex, ey = math.sin(a) * ll * 0.5, math.cos(a) * ll * 0.5
                nx_, ny_ = math.cos(a) * lw, -math.sin(a) * lw
                s.p(path([(px_ - ex, py_ - ey), (px_ + nx_, py_ + ny_), (px_ + ex, py_ + ey), (px_ - nx_, py_ - ny_)]), col)
    for col, n_, sc in ((K["shade"], 16, 1.0), (K["mid"], 13, 0.8), (K["lit"], 8, 0.55)):   # a domed head of clusters
        for i in range(n_):
            u = rng.uniform(-1, 1)
            if col == K["lit"] and u * lt < -0.2:
                continue
            cx_ = hx + u * W * 0.46
            cy_ = top + h * 0.06 + h * 0.2 * u * u + rng.uniform(-h * 0.03, h * 0.05) - (h * 0.02 if col == K["lit"] else 0)
            s.p(_clump(cx_, cy_, h * 0.075 * sc, h * 0.05 * sc, rng, n=11, jag=True), col)


def susuki(s, x, y, h, K, rng, n=7, lt=-1):
    """A clump of Japanese silver grass: arching blades (two tones) and silky plumes nodding downwind, each plume a
    curved feather (lit top, shaded underside) on a thin stem. K: blade, blade_sh, stem, plume, plume_sh."""
    for col, nb in ((K["blade_sh"], 7), (K["blade"], 6)):
        for i in range(nb):
            a = rng.uniform(-1.0, 1.0)
            L = h * rng.uniform(0.35, 0.6)
            bx = x + rng.uniform(-h * 0.06, h * 0.06)
            w = max(ACC * 0.55, h * 0.018)
            tx, ty = bx + math.sin(a) * L, y - math.cos(a) * L * 0.8
            mx, my = bx + math.sin(a) * L * 0.4, y - math.cos(a) * L * 0.7
            s.p(path([(bx - w, y + 0.5), (mx - w * 0.6, my), (tx + math.copysign(L * 0.15, a), ty + L * 0.12),
                      (mx + w * 0.6, my), (bx + w, y + 0.5)]), col)
    for i in range(n):
        u = (i + 0.5) / n - 0.5
        L = h * rng.uniform(0.75, 1.0) * (1 - 0.3 * abs(u))
        bx = x + u * h * 0.2
        lean = u * 0.5 + 0.18 + rng.uniform(-0.08, 0.08)
        tx, ty = bx + math.sin(lean) * L, y - math.cos(lean) * L
        sw = max(ACC * 0.45, h * 0.009)
        s.p(path([(bx - sw, y), (tx - sw * 0.7, ty + L * 0.22), (tx + sw * 0.7, ty + L * 0.22), (bx + sw, y)]), K["stem"])
        # plume: 3-4 narrow silky fingers from the stem top, rising along the stem then nodding downwind
        Lp = L * rng.uniform(0.28, 0.36)
        pw = max(ACC * 0.55, h * 0.016)
        ax, ay = tx, ty + L * 0.22
        nf = rng.randint(3, 4)
        for f in range(nf):
            fl_ = lean + (f - (nf - 1) / 2) * 0.22 + rng.uniform(-0.05, 0.05)
            Lf = Lp * rng.uniform(0.8, 1.05)
            dr = Lf * rng.uniform(0.35, 0.55)
            pts_t, pts_b = [], []
            for j in range(7):
                t = j / 6
                px_ = ax + math.sin(fl_) * Lf * t + dr * t * t
                py_ = ay - math.cos(fl_) * Lf * t + dr * 0.9 * t * t
                ww = pw * (0.35 + math.sin(math.pi * min(1.0, t * 0.85 + 0.1))) * 0.75
                pts_t.append((px_ - ww * 0.7, py_ - ww * 0.35))
                pts_b.append((px_ + ww * 0.7, py_ + ww * 0.35))
            s.p(path(pts_t + pts_b[::-1]), K["plume_sh"] if f % 2 else K["plume"])


def reeds(s, x0, x1, y, h, K, seed, n=24):
    """A reed bed at the waterline: slanting stems in two tones in uneven groups, a few dark seed heads."""
    rng = random.Random(seed)
    x = x0
    while x < x1:
        g = rng.randint(3, 7)
        for j in range(g):
            hh = h * rng.uniform(0.5, 1.0)
            bx = x + j * rng.uniform(2.0, 3.5)
            a = rng.uniform(-0.12, 0.25)
            w = max(ACC * 0.45, h * 0.02)
            col = K["reed"] if j % 2 else K["reed_sh"]
            s.p(path([(bx - w, y), (bx + math.sin(a) * hh, y - hh), (bx + w, y)]), col)
            if rng.random() < 0.3:
                hx, hy = bx + math.sin(a) * hh * 0.85, y - hh * 0.85
                s.p(path([(hx - 1.4, hy + 4), (hx - 0.6, hy - 3), (hx + 1.4, hy - 3), (hx + 0.8, hy + 4)]), K["reed_head"])
        x += g * 3 + rng.uniform(6, 26)


def jhouse(s, x, y, w, K, lt, rng, night=False, storeys=2, ground=None, lit_share=0.7):
    """A Japanese lakeside house / ryokan in three-quarter view: dark timber ground floor, white plaster above with
    timber bands and posts, shoji windows (lit at night), a grey-tiled hip-and-gable (irimoya) roof with deep eaves,
    tile rows, ridge cap and slightly upturned corners, an eave shadow on both walls. The long wall faces the light.
    K: plaster, plaster_sh, wood, wood_sh, roof_lit, roof, roof_sh, roof_edge, shoji, pane, win_lit."""
    d = w * 0.42
    Hs = w * 0.24
    H = Hs * storeys
    sk1, sk2 = w * 0.05, d * 0.28
    L0, C0, R0 = (x - w, y - sk1), (x, y), (x + d, y - sk2)
    up = lambda p, k: (p[0], p[1] - k)
    if ground:
        s.p(path([(L0[0] - 3, L0[1] + 1), (C0[0], C0[1] + 2.5), (R0[0] + 4, R0[1] + 1.5), (R0[0] + 2, R0[1] - 1), (L0[0], L0[1] - 1)]), ground)
    lit_long = lt < 0
    long_col = (K["plaster"] if lit_long else K["plaster_sh"])
    end_col = (K["plaster_sh"] if lit_long else K["plaster"])
    s.p(path([L0, C0, up(C0, H), up(L0, H)]), long_col)
    s.p(path([C0, R0, up(R0, H), up(C0, H)]), end_col)
    # ground floor timber (dark) up to the first band
    gf = Hs * 0.92
    s.p(path([L0, C0, up(C0, gf), up(L0, gf)]), K["wood"])
    s.p(path([C0, R0, up(R0, gf), up(C0, gf)]), K["wood_sh"])
    bw = max(ACC * 0.7, w * 0.022)
    # storey bands and posts
    for k in range(1, storeys + 1):
        hh = Hs * k - bw * 0.5
        s.p(path([up(L0, hh), up(C0, hh), up(R0, hh), up(R0, hh + bw), up(C0, hh + bw), up(L0, hh + bw)]), K["wood_sh"])
    npost = max(2, int(w / 16))
    for i in range(npost + 1):
        t = i / npost
        px_ = L0[0] + (C0[0] - L0[0]) * t
        py_ = L0[1] + (C0[1] - L0[1]) * t
        s.p(path([(px_ - bw * 0.5, py_), (px_ + bw * 0.5, py_ + 0.2), (px_ + bw * 0.5, py_ - H), (px_ - bw * 0.5, py_ - H)]), K["wood_sh"])
    # windows: shoji on the upper storeys, sliding doors below
    nwin = max(1, npost)
    for k in range(1, storeys):
        for i in range(nwin):
            t = (i + 0.5) / nwin
            px_ = L0[0] + (C0[0] - L0[0]) * t
            py_ = L0[1] + (C0[1] - L0[1]) * t - Hs * k - Hs * 0.22
            ww, wh = w / nwin * 0.52, Hs * 0.48
            lit = night and rng.random() < lit_share
            s.p(path([(px_ - ww / 2, py_), (px_ + ww / 2, py_ + ww * sk1 / w), (px_ + ww / 2, py_ - wh + ww * sk1 / w), (px_ - ww / 2, py_ - wh)]),
                K["win_lit"] if lit else (K["shoji"] if not night else K["pane"]))
            if not night or lit:
                s.p(path([(px_ - bw * 0.3, py_ + 0.5), (px_ + bw * 0.3, py_ + 0.5), (px_ + bw * 0.3, py_ - wh), (px_ - bw * 0.3, py_ - wh)]),
                    K["wood_sh"])
    for i in range(nwin):
        t = (i + 0.5) / nwin
        px_ = L0[0] + (C0[0] - L0[0]) * t
        py_ = L0[1] + (C0[1] - L0[1]) * t
        ww = w / nwin * 0.5
        lit = night and rng.random() < lit_share * 0.6
        s.p(path([(px_ - ww / 2, py_), (px_ + ww / 2, py_), (px_ + ww / 2, py_ - Hs * 0.62), (px_ - ww / 2, py_ - Hs * 0.62)]),
            K["win_lit"] if lit else K["pane"])
    # roof (irimoya): eave corners E1 E2 E3, ridge R1 R2, gable triangle at the right end
    ov = w * 0.12
    rh = w * 0.4
    E1 = (L0[0] - ov, L0[1] - H + ov * 0.25)
    E2 = (C0[0] + ov * 0.35, C0[1] - H + ov * 0.35)
    E3 = (R0[0] + ov, R0[1] - H + ov * 0.1)
    R1 = (L0[0] + d * 0.45 + w * 0.08, L0[1] - sk2 * 0.5 - H - rh)
    R2 = (C0[0] + d * 0.45 - w * 0.08, C0[1] - sk2 * 0.5 - H - rh)
    Gl = (R2[0] - d * 0.06, R2[1] + rh * 0.42)
    Gr = (R2[0] + d * 0.3, R2[1] + rh * 0.36)
    # eave shadow on the walls
    es = max(ACC, w * 0.06)
    s.p(path([up(L0, H), up(C0, H), up(R0, H), up(R0, H - es * 0.8), up(C0, H - es), up(L0, H - es)]), K["roof_edge"])
    front = [E1, E2, Gl, R2, R1]
    s.p(path(front), K["roof_lit"] if lit_long else K["roof"])
    s.p(path([E2, E3, Gr, Gl]), K["roof_sh"] if lit_long else K["roof"])
    s.p(path([R2, Gl, Gr]), K["wood_sh"])   # the gable's timber face
    # tile rows down the front slope
    nt = max(3, int(w / 7))
    for i in range(1, nt):
        t = i / nt
        a = (E1[0] + (E2[0] - E1[0]) * t, E1[1] + (E2[1] - E1[1]) * t)
        b = (R1[0] + (R2[0] - R1[0]) * t, R1[1] + (R2[1] - R1[1]) * t)
        if t > 0.86:
            b = (b[0] + (Gl[0] - b[0]) * 0.5, b[1] + (Gl[1] - b[1]) * 0.5)
        _taper(s, a[0], a[1] - 0.6, b[0], b[1] + 0.6, max(ACC * 0.32, w * 0.009), max(ACC * 0.28, w * 0.007), K["roof"] if lit_long else K["roof_sh"])
    # eave lips (thick dark edge, corners lifted), ridge cap with raised ends
    lip = max(ACC * 0.8, w * 0.03)
    s.p(path([(E1[0] - lip, E1[1] - lip * 1.2), E1, E2, E3, (E3[0] + lip, E3[1] - lip * 1.1), (E3[0], E3[1] + lip * 0.6),
              (E2[0], E2[1] + lip), (E1[0] + 1, E1[1] + lip * 0.7)]), K["roof_edge"])
    s.p(path([(R1[0] - lip, R1[1] - lip * 1.1), (R2[0] + lip, R2[1] - lip * 1.1), (R2[0], R2[1] + lip * 0.5), (R1[0], R1[1] + lip * 0.5)]),
        K["roof_edge"])
    return (R2[0], R2[1])


def pagoda(s, x, y, h, K, lt, rng, night=False, ground=None):
    """A five-storey pagoda (Chureito type): stone plinth, five vermilion storeys shrinking upward, each with a
    railing and dark door, deep grey roofs with upturned corners, dark rafters under the eaves, and the bronze
    spire (sorin) of nine rings. Seen nearly front-on with a lit and a shaded side. K: verm, verm_lit, verm_sh,
    roof_lit, roof, roof_sh, roof_edge, stone, stone_lit, deep, bronze, win_lit."""
    if ground:
        s.p(path([(x - h * 0.28, y + 1), (x + h * 0.3, y + 1), (x + h * 0.26, y + 3), (x - h * 0.24, y + 3)]), ground)
    pw = h * 0.3
    ph = h * 0.035
    s.p(path([(x - pw / 2, y), (x + pw / 2, y), (x + pw / 2 - 1, y - ph), (x - pw / 2 + 1, y - ph)]), K["stone"])
    s.p(path([(x - pw / 2, y), (x - pw / 2 + 1, y - ph), (x - pw * 0.1, y - ph), (x - pw * 0.1, y)]) if lt < 0 else
        path([(x + pw / 2, y), (x + pw / 2 - 1, y - ph), (x + pw * 0.1, y - ph), (x + pw * 0.1, y)]), K["stone_lit"])
    yb = y - ph
    body_h = h * 0.085
    roof_h = h * 0.055
    for i in range(5):
        bw = h * (0.2 - 0.022 * i)
        rw = bw * 1.95
        # body
        s.p(path([(x - bw / 2, yb), (x + bw / 2, yb), (x + bw / 2, yb - body_h), (x - bw / 2, yb - body_h)]), K["verm"])
        sd = bw * 0.22
        s.p(path([(x + lt * -bw / 2, yb), (x + lt * -(bw / 2 - sd), yb), (x + lt * -(bw / 2 - sd), yb - body_h), (x + lt * -bw / 2, yb - body_h)]),
            K["verm_sh"])
        s.p(path([(x - lt * bw / 2, yb), (x - lt * (bw / 2 - sd * 0.6), yb), (x - lt * (bw / 2 - sd * 0.6), yb - body_h), (x - lt * bw / 2, yb - body_h)]),
            K["verm_lit"])
        dw = bw * 0.26
        door = K["win_lit"] if (night and i in (0, 2)) else K["deep"]
        s.p(path([(x - dw / 2, yb), (x + dw / 2, yb), (x + dw / 2, yb - body_h * 0.7), (x - dw / 2, yb - body_h * 0.7)]), door)
        # railing (balcony) under each roof above the first
        if i > 0:
            s.p(path([(x - bw * 0.62, yb), (x + bw * 0.62, yb), (x + bw * 0.62, yb - body_h * 0.16), (x - bw * 0.62, yb - body_h * 0.16)]),
                K["verm_sh"])
        yr = yb - body_h
        # rafters under the eave
        s.p(path([(x - rw * 0.46, yr - roof_h * 0.15), (x + rw * 0.46, yr - roof_h * 0.15), (x + bw * 0.5, yr + roof_h * 0.2),
                  (x - bw * 0.5, yr + roof_h * 0.2)]), K["roof_edge"])
        # roof: upturned tips, concave eave, slope up to the next body
        nbw = h * (0.2 - 0.022 * (i + 1)) if i < 4 else bw * 0.2
        tip = roof_h * 0.75
        rp = [(x - rw / 2, yr - roof_h * 0.15 - tip), (x - rw * 0.42, yr - roof_h * 0.2), (x - rw * 0.25, yr - roof_h * 0.1),
              (x + rw * 0.25, yr - roof_h * 0.1), (x + rw * 0.42, yr - roof_h * 0.2), (x + rw / 2, yr - roof_h * 0.15 - tip),
              (x + rw * 0.36, yr - roof_h * 0.75), (x + nbw * 0.6, yr - roof_h * 1.25), (x - nbw * 0.6, yr - roof_h * 1.25),
              (x - rw * 0.36, yr - roof_h * 0.75)]
        s.p(path(rp), K["roof"])
        half = [p for p in rp if (p[0] - x) * lt >= -0.01]
        s.p(path([(x, yr - roof_h * 0.1), (x, yr - roof_h * 1.25)] + [p for p in rp if (p[0] - x) * lt > 0][::-1]) if False else
            path([(x - lt * 0.0, yr - roof_h * 0.1)] + [p for p in rp[:3]] [::-1 if lt > 0 else 1] if False else
                 [(x, yr - roof_h * 0.1), (x - lt * rw * 0.25, yr - roof_h * 0.1), (x - lt * rw * 0.42, yr - roof_h * 0.2),
                  (x - lt * rw / 2, yr - roof_h * 0.15 - tip), (x - lt * rw * 0.36, yr - roof_h * 0.75), (x - lt * nbw * 0.6, yr - roof_h * 1.25),
                  (x, yr - roof_h * 1.25)]), K["roof_lit"])
        # eave lip
        s.p(path(rp[:6] + [(x + rw / 2 - 1, yr - roof_h * 0.15 - tip + 2.2), (x + rw * 0.42, yr - roof_h * 0.2 + 1.6),
                           (x - rw * 0.42, yr - roof_h * 0.2 + 1.6), (x - rw / 2 + 1, yr - roof_h * 0.15 - tip + 2.2)][::-1][::-1]),
            K["roof_sh"]) if False else None
        yb = yr - roof_h * 1.25
    # spire: a bronze pole with nine rings and a jewel
    sp = h * 0.24
    s.p(path([(x - h * 0.007 - 0.6, yb), (x + h * 0.007 + 0.6, yb), (x + 0.7, yb - sp), (x - 0.7, yb - sp)]), K["bronze"])
    for k in range(9):
        ry_ = yb - sp * (0.12 + 0.07 * k)
        rr = h * 0.022 * (1 - 0.03 * k)
        s.p(path([(x - rr, ry_), (x + rr, ry_), (x + rr * 0.8, ry_ - 1.3), (x - rr * 0.8, ry_ - 1.3)]), K["bronze"])
    s.p(_clump(x, yb - sp - 1.6, 2.0, 2.4, rng, n=7), K["bronze"])


def torii(s, x, y, h, K, lt):
    """A vermilion torii: two slightly leaning pillars with black foot bands, the nuki tie beam passing through
    them, the strut, and the kasagi lintel with upturned ends under a black cap; lit fronts on the light side.
    K: verm, verm_lit, verm_sh, black."""
    w = h * 0.86
    pw = max(ACC, h * 0.07)
    for sgn in (-1, 1):
        bx, tx = x + sgn * w / 2, x + sgn * w * 0.45
        s.p(path([(bx - pw, y), (bx + pw, y), (tx + pw * 0.85, y - h * 0.86), (tx - pw * 0.85, y - h * 0.86)]), K["verm"])
        s.p(path([(bx + lt * pw, y), (bx + lt * pw * 0.2, y), (tx + lt * pw * 0.15, y - h * 0.86), (tx + lt * pw * 0.85, y - h * 0.86)]),
            K["verm_lit"])
        s.p(path([(bx - pw * 1.1, y + 0.5), (bx + pw * 1.1, y + 0.5), (bx + pw * 1.05, y - h * 0.08), (bx - pw * 1.05, y - h * 0.08)]),
            K["black"])
    nb = h * 0.06
    s.p(path([(x - w * 0.62, y - h * 0.68), (x + w * 0.62, y - h * 0.68), (x + w * 0.6, y - h * 0.68 - nb), (x - w * 0.6, y - h * 0.68 - nb)]),
        K["verm"])
    s.p(path([(x - w * 0.62, y - h * 0.68), (x + w * 0.62, y - h * 0.68), (x + w * 0.6, y - h * 0.68 + nb * 0.35), (x - w * 0.6, y - h * 0.68 + nb * 0.35)]),
        K["verm_sh"])
    s.p(path([(x - pw * 0.7, y - h * 0.68 - nb), (x + pw * 0.7, y - h * 0.68 - nb), (x + pw * 0.7, y - h * 0.86), (x - pw * 0.7, y - h * 0.86)]),
        K["verm"])
    # shimaki + kasagi with upturned ends, black cap
    kw = w * 0.74
    s.p(path([(x - kw, y - h * 0.86), (x + kw, y - h * 0.86), (x + kw, y - h * 0.92), (x - kw, y - h * 0.92)]), K["verm_sh"])
    s.p(path([(x - kw * 1.12, y - h * 1.02), (x - kw * 0.8, y - h * 0.93), (x + kw * 0.8, y - h * 0.93), (x + kw * 1.12, y - h * 1.02),
              (x + kw * 1.1, y - h * 0.985), (x + kw * 0.8, y - h * 0.965), (x - kw * 0.8, y - h * 0.965), (x - kw * 1.1, y - h * 0.985)][::1]),
        K["verm"]) if False else None
    s.p(path([(x - kw * 1.15, y - h * 1.04), (x - kw * 0.75, y - h * 0.965), (x + kw * 0.75, y - h * 0.965), (x + kw * 1.15, y - h * 1.04),
              (x + kw * 1.12, y - h * 0.995), (x + kw * 0.75, y - h * 0.915), (x - kw * 0.75, y - h * 0.915), (x - kw * 1.12, y - h * 0.995)]),
        K["verm"])
    s.p(path([(x - kw * 1.15, y - h * 1.04), (x - kw * 0.75, y - h * 0.965), (x + kw * 0.75, y - h * 0.965), (x + kw * 1.15, y - h * 1.04),
              (x + kw * 1.18, y - h * 1.08), (x + kw * 0.75, y - h * 1.01), (x - kw * 0.75, y - h * 1.01), (x - kw * 1.18, y - h * 1.08)]),
        K["black"])


def lantern(s, x, y, h, K, lt, rng, night=False):
    """A stone lantern (kasuga-doro): base, shaft, platform, firebox with its window (lit at night), a wide roof with
    curled corners and the jewel; lit and shaded planes, moss on the roof. K: lit, mid, shade, deep, moss, win_lit."""
    def blk(y0, y1, w0, w1, col_mid=None):
        s.p(path([(x - w0, y0), (x + w0, y0), (x + w1, y1), (x - w1, y1)]), col_mid or K["mid"])
        s.p(path([(x + lt * w0, y0), (x + lt * w0 * 0.25, y0), (x + lt * w1 * 0.25, y1), (x + lt * w1, y1)]), K["lit"])
        s.p(path([(x - lt * w0, y0), (x - lt * w0 * 0.55, y0), (x - lt * w1 * 0.55, y1), (x - lt * w1, y1)]), K["shade"])
    s.p(_clump(x - lt * h * 0.06, y + 1, h * 0.3, max(2, h * 0.04), rng), K["deep"])
    blk(y, y - h * 0.1, h * 0.22, h * 0.18)
    blk(y - h * 0.1, y - h * 0.4, h * 0.07, h * 0.06)
    blk(y - h * 0.4, y - h * 0.48, h * 0.2, h * 0.17)
    blk(y - h * 0.48, y - h * 0.68, h * 0.14, h * 0.13)
    ww = h * 0.06
    s.p(path([(x - ww, y - h * 0.52), (x + ww, y - h * 0.52), (x + ww, y - h * 0.64), (x - ww, y - h * 0.64)]),
        K["win_lit"] if night else K["deep"])
    # roof: wide, curled corners
    rw = h * 0.3
    s.p(path([(x - rw * 1.08, y - h * 0.74), (x - rw, y - h * 0.68), (x + rw, y - h * 0.68), (x + rw * 1.08, y - h * 0.74),
              (x + rw * 0.5, y - h * 0.82), (x - rw * 0.5, y - h * 0.82)]), K["mid"])
    s.p(path([(x + lt * rw * 1.08, y - h * 0.74), (x + lt * rw, y - h * 0.68), (x, y - h * 0.68), (x, y - h * 0.82), (x + lt * rw * 0.5, y - h * 0.82)]),
        K["lit"])
    s.p(path([(x - rw, y - h * 0.68), (x + rw, y - h * 0.68), (x + rw * 0.95, y - h * 0.655), (x - rw * 0.95, y - h * 0.655)]), K["deep"])
    s.p(_clump(x - lt * rw * 0.35, y - h * 0.79, rw * 0.3, h * 0.025, rng, n=7), K["moss"])
    blk(y - h * 0.82, y - h * 0.88, h * 0.05, h * 0.04)
    s.p(_clump(x, y - h * 0.92, h * 0.045, h * 0.05, rng, n=7), K["mid"])
    s.p(_clump(x + lt * h * 0.015, y - h * 0.93, h * 0.022, h * 0.025, rng, n=6), K["lit"])


def wasen(s, x, y, L, K, lt, rng, rower=None):
    """A Japanese rowing boat: long low hull with a raised bow, planks (a lit sheer strake), the dark inside, a
    waterline shade, optionally a rower with a scull. K: hull, hull_lit, hull_sh, inside, water_sh; rower: coat, dark, hat."""
    hh = L * 0.12
    s.p(path([(x - L * 0.5, y - hh * 0.6), (x + L * 0.38, y - hh * 0.75), (x + L * 0.55, y - hh * 1.6), (x + L * 0.5, y - hh * 0.4),
              (x + L * 0.36, y + hh * 0.3), (x - L * 0.46, y + hh * 0.25)]), K["hull"])
    s.p(path([(x - L * 0.5, y - hh * 0.6), (x + L * 0.38, y - hh * 0.75), (x + L * 0.55, y - hh * 1.6), (x + L * 0.52, y - hh * 1.1),
              (x + L * 0.37, y - hh * 0.35), (x - L * 0.48, y - hh * 0.25)]), K["hull_lit"])
    s.p(path([(x - L * 0.44, y - hh * 0.62), (x + L * 0.34, y - hh * 0.75), (x + L * 0.3, y - hh * 0.95), (x - L * 0.42, y - hh * 0.85)]),
        K["inside"])
    s.p(path([(x - L * 0.48, y + hh * 0.3), (x + L * 0.4, y + hh * 0.35), (x + L * 0.3, y + hh * 0.9), (x - L * 0.4, y + hh * 0.85)]),
        K["water_sh"])
    if rower:
        rx, ry = x - L * 0.18, y - hh * 0.8
        s.p(path([(rx - L * 0.05, ry), (rx + L * 0.05, ry), (rx + L * 0.03, ry - L * 0.2), (rx - L * 0.035, ry - L * 0.2)]), rower["coat"])
        s.p(_clump(rx, ry - L * 0.24, L * 0.03, L * 0.03, rng, n=6), rower["skin"])
        s.p(path([(rx - L * 0.09, ry - L * 0.26), (rx + L * 0.09, ry - L * 0.26), (rx, ry - L * 0.33)]), rower["hat"])
        _taper(s, rx - L * 0.02, ry - L * 0.12, x - L * 0.62, y + hh * 0.8, max(ACC * 0.4, L * 0.012), ACC * 0.4, rower["dark"])
