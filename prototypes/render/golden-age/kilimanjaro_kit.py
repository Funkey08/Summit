"""Kilimanjaro rebuild kit (art/golden-age-kilimanjaro): inks per mode and the scene's own objects, drawn in the
Matterhorn standard's language (flat planes, 2-4 tones each, crisp edges, every object countable).

Season-dependent colours (grass gold, foliage, the flowering flame tree, the ice extent) live in KI[mode]["season"]
so a later season pass is a small change.

  lobe(cx, cy, rx, ry, g)          a soft irregular crown lobe path
  mango(s, x, y, h, I, seed, lt)   a dense dark dome crown on a short trunk, lit crescents on the sunward lobes
  flame_tree(s, x, y, h, I, ...)   Delonix regia: an umbrella crown wider than tall, red flowers over green
  house_tz(s, x, y, w, I, ...)     single-storey house in 3/4 view: lit front, shaded side + gable, iron roof in two
                                   flat planes (no ribs), door and window; optional warm window at night
  church_tz(s, x, y, w, I, ...)    white church: nave + square west tower with a pyramid roof and a cross
  crown_run(...)                   a forest bank whose top line is a run of countable rounded crowns
  big_banana(s, x, y, h, I, ...)   a tall banana plant with big ragged-edged leaves in 2-3 tones (framing mass)
  aloe(s, x, y, h, I, ...)         a small aloe rosette (bottom-left accent)
  strip(s, pts, w0, w1, ink)       a tapering track along a polyline
"""
import math
import random

from poster import path, smooth_path

SEASON = {   # February, dry season (notes.md); a later season pass changes only these
    "noon": dict(grass=("#d8b25c", "#c49c4c", "#a9843e"), plain=("#a7a85a", "#b9a95c"), shelf=("#a0a554", "#76863f"),
                 field="#98a052", field2="#c4ae62",
                 foliage=("#2f4a2c", "#3f5e34", "#5a7c40"), flame=("#c8372a", "#e0573a", "#9a2a26"),
                 ice=dict(tongues=3, rim=True)),
    "night": dict(grass=("#2e2c58", "#262450", "#1e1c46"), plain=("#24284e", "#282a52"), shelf=("#20284a", "#1a2040"),
                  field="#21264a", field2="#2a2c54",
                  foliage=("#0e1228", "#151a36", "#20264a"), flame=("#2c1c3a", "#3a2444", "#22162e"),
                  ice=dict(tongues=3, rim=True)),
}

KI = {
    "noon": dict(
        sky=[(0, "#1d3a8c"), (0.5, "#4f82c8"), (0.85, "#a9c9e4"), (1, "#dbe8ee")],
        # Kibo: hazy blue-violet with darker blue-black lava planes; lit west (left) face, shade east face
        lit=("#9a98c6", "#8584b8", "#7272a8", "#5e5f96"), shade=("#5a5b90", "#4b4d82", "#3e4174"),
        groove="#7272a8", groove_sh="#41447a",
        ice="#f6f7fb", ice_sh="#c3cde8", ice_rim="#ffffff",
        heath=("#8a9890", "#77877c"),   # grey-green heath/moorland
        forest_far=("#2e4a4a", "#3c5c54"), forest_near=("#1e3530", "#2d4a3e"), forest_em=("#253f3a", "#38564a"),
        frame=dict(crown=("#121c17", "#1a2a20", "#25392a"), trunk="#141210", trunk_lit="#2e2a22",
                   ban=dict(leaf=("#203a22", "#2e4e2c", "#426a36"), stem=("#2a3a20", "#3e5228"), mid="#1a2c1c")),
        road=("#b4532c", "#923e22"), track=("#a9573a", "#8e472e"),
        house=dict(walls=[("#f4efe4", "#c9c2b8"), ("#efe2c0", "#c2b08e"), ("#d8a860", "#a87c44"), ("#f2eee6", "#c4beb6")],
                   roofs=dict(grey=("#a8b0b4", "#7c868c"), red=("#b4442c", "#843222"), rust=("#a0603a", "#74442a")),
                   door="#4a3a32", win="#3a4048", lamp="#ffcf6a", ground_sh="#5e7036"),
        church=dict(wall="#f8f6f0", wall_sh="#cfcac4", roof=("#a8b0b4", "#7c868c"), trim="#3a3a44"),
        trunk="#4a3a2a",
        ban=dict(leaf=("#3c6a34", "#548a40", "#78a84a"), stem=("#5a7a3a", "#3e5a2a")),
        person=[("#c8302a", "#e0a030"), ("#2a6a9a", "#f0c040"), ("#7a2a6a", "#30a060")], skin="#3a2620",
        tuft=("#ecc878", "#9a7436"), rock=("#9a8a7a", "#6e6258"), mound=("#b4603a", "#8a4428", "#c8784a"),
        aloe=("#6a8a6a", "#4a6a50", "#c84a2a"), smoke=("#e8e4dc", "#fbf8f2"), bird="#1e1c26",
        bush=("#4a5c30", "#7a8c44", "#33432a"), meadow_sh="#977436",
    ),
    "night": dict(
        sky=[(0, "#070a26"), (0.55, "#1a1d55"), (0.9, "#323475"), (1, "#3f3f80")],
        # moonlit from the right: the east face carries the lit tones, the west face the shade tones
        lit=("#4a4c8a", "#40427e", "#363872", "#2c2e64"), shade=("#2a2c62", "#23255a", "#1c1e4e"),
        groove="#2e3068", groove_sh="#191b48",
        ice="#6c76ac", ice_sh="#4a548e", ice_rim="#7a84b8",
        heath=("#262c5e", "#212656"),
        forest_far=("#14183c", "#1c2048"), forest_near=("#0e1230", "#151a3c"), forest_em=("#121636", "#1a1f44"),
        frame=dict(crown=("#05071a", "#090b22", "#0f122c"), trunk="#05061a", trunk_lit="#0e1028",
                   ban=dict(leaf=("#080a20", "#0e1230", "#161a3e"), stem=("#0a0c24", "#10142e"), mid="#070920")),
        road=("#2e2c56", "#24224a"), track=("#302e58", "#26244c"),
        house=dict(walls=[("#3a3c74", "#282a5a"), ("#383a70", "#262856"), ("#34346a", "#242454"), ("#3a3c74", "#282a5a")],
                   roofs=dict(grey=("#2a2e60", "#1c1e4a"), red=("#2c2452", "#1e1a42"), rust=("#2a2650", "#1c1a40")),
                   door="#10102a", win="#1a1a3c", lamp="#ffcf6a", ground_sh="#161a3a"),
        church=dict(wall="#40427a", wall_sh="#2a2c5e", roof=("#2a2e60", "#1c1e4a"), trim="#10102a"),
        trunk="#0c0c24",
        ban=dict(leaf=("#121636", "#1a1e44", "#262a58"), stem=("#161a3c", "#10122e")),
        person=[("#2a2450", "#2e2c58"), ("#20264e", "#2a2a50"), ("#2a2250", "#202a4a")], skin="#121230",
        tuft=("#3a3a6e", "#24244e"), rock=("#2a2a58", "#1c1c44"), mound=("#302a54", "#221e44", "#3a3460"),
        aloe=("#1e2448", "#161a3a", "#2a1e3a"), smoke=("#4e5288", "#6a70aa"), bird="#1e1c26",
        bush=("#0c1028", "#121634", "#080a20"), meadow_sh="#18163c",
    ),
}
KI["dawn"] = KI["noon"]
KI["dusk"] = KI["noon"]
SEASON["dawn"] = SEASON["noon"]
SEASON["dusk"] = SEASON["noon"]
for _m in KI:
    KI[_m]["season"] = SEASON[_m]


def lobe(cx, cy, rx, ry, g, n=9, jit=0.14):
    ph = g.uniform(0, 6.28)
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n + ph
        r = 1 + g.uniform(-jit, jit)
        pts.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)))
    return smooth_path(pts)


def _shadow(s, x, y, w, ink):
    s.p(smooth_path([(x - w * 0.55, y + 0.6), (x, y - w * 0.06), (x + w * 0.65, y + 0.6), (x, y + w * 0.08)]), ink)


def mango(s, x, y, h, I3, trunk, seed, lt=-1, ground=None, lobes=7):
    """A mango: short trunk, dense dome crown of overlapping lobes (shade, base, lit crescents sunward)."""
    g = random.Random(seed)
    w = h * 1.0
    if ground:
        _shadow(s, x, y, w * 0.8, ground)
    tk = max(1.4, h * 0.05)
    s.p(path([(x - tk * 1.3, y), (x - tk * 0.6, y - h * 0.42), (x + tk * 0.6, y - h * 0.42), (x + tk * 1.3, y)]), trunk)
    cl = []
    for i in range(lobes):
        t = i / max(1, lobes - 1)
        a = math.pi * (0.1 + 0.8 * t)
        cx = x - math.cos(a) * w * 0.34 + g.uniform(-2, 2) * h / 60
        cy = y - h * 0.5 - math.sin(a) * h * 0.22 + g.uniform(-2, 2) * h / 60
        r = h * g.uniform(0.22, 0.27)
        cl.append((cx, cy, r))
    cl.append((x + g.uniform(-2, 2), y - h * 0.76, h * 0.23))
    for cx, cy, r in cl:
        s.p(lobe(cx, cy + r * 0.12, r * 1.12, r * 0.9, g), I3[0])
    for cx, cy, r in cl:
        s.p(lobe(cx + lt * r * 0.12, cy - r * 0.06, r * 0.9, r * 0.72, g), I3[1])
    # lit crescents only on the upper sunward lobes: a lit lobe, then the base tone redrawn offset away from the
    # light, so only a crescent on the sunward top edge stays lit (never a pale oval floating in the crown)
    for cx, cy, r in sorted(cl, key=lambda q: q[1] + lt * q[0] * 0.3)[:3]:
        g2 = random.Random(int(cx * 7 + cy))
        s.p(lobe(cx + lt * r * 0.3, cy - r * 0.32, r * 0.56, r * 0.4, g2, n=7), I3[2])
        s.p(lobe(cx + lt * r * 0.1, cy - r * 0.16, r * 0.62, r * 0.42, g2, n=7), I3[1])


def flame_tree(s, x, y, h, F3, G3, trunk, seed, lt=-1, ground=None):
    """Delonix regia late in its flowering: a flat umbrella crown, green underneath, red on top."""
    g = random.Random(seed)
    w = h * 1.6
    if ground:
        _shadow(s, x, y, w * 0.6, ground)
    tk = max(1.2, h * 0.05)
    s.p(path([(x - tk * 1.2, y), (x - tk * 0.5, y - h * 0.45), (x - w * 0.2, y - h * 0.62), (x - w * 0.17, y - h * 0.65),
              (x + tk * 0.2, y - h * 0.52), (x + w * 0.18, y - h * 0.66), (x + w * 0.21, y - h * 0.63),
              (x + tk * 0.6, y - h * 0.44), (x + tk * 1.2, y)]), trunk)
    # the crown: one wide flat umbrella (green feathery underside), red flower masses on its top, a lit red cap
    cy = y - h * 0.7
    v = h * 1.5     # the crown's vertical scale (a deep umbrella, never a flat disc)
    s.p(smooth_path([(x - w * 0.5, cy + v * 0.06), (x - w * 0.44, cy - v * 0.12), (x - w * 0.2, cy - v * 0.24),
                     (x + w * 0.1, cy - v * 0.27), (x + w * 0.4, cy - v * 0.16), (x + w * 0.52, cy + v * 0.04),
                     (x + w * 0.2, cy + v * 0.12), (x - w * 0.2, cy + v * 0.12)]), G3[0])
    s.p(smooth_path([(x - w * 0.47, cy + v * 0.0), (x - w * 0.4, cy - v * 0.15), (x - w * 0.18, cy - v * 0.26),
                     (x + w * 0.12, cy - v * 0.29), (x + w * 0.4, cy - v * 0.18), (x + w * 0.49, cy - v * 0.02),
                     (x + w * 0.1, cy + v * 0.02), (x - w * 0.25, cy + v * 0.03)]), F3[2])
    s.p(smooth_path([(x - w * 0.42, cy - v * 0.06), (x - w * 0.32, cy - v * 0.2), (x - w * 0.1, cy - v * 0.28),
                     (x + w * 0.14, cy - v * 0.3), (x + w * 0.34, cy - v * 0.2), (x + w * 0.38, cy - v * 0.1),
                     (x + w * 0.05, cy - v * 0.1), (x - w * 0.22, cy - v * 0.05)]), F3[0])
    cx = x + lt * w * 0.16
    s.p(smooth_path([(cx - w * 0.16, cy - v * 0.2), (cx - w * 0.04, cy - v * 0.29), (cx + w * 0.12, cy - v * 0.28),
                     (cx + w * 0.06, cy - v * 0.2), (cx - w * 0.06, cy - v * 0.17)]), F3[1])


def house_tz(s, x, y, w, walls, roof, I, seed, lt=-1, night=False, lit=False, side=1, storeys=1):
    """x, y = front-left ground corner (side=1: the side wall recedes right). Returns the chimney point.
    storeys=2: a two-storey town house (a second window row; the door stays storey high)."""
    g = random.Random(seed)
    hs = w * 0.42                    # one storey (eaves height of a single-storey house)
    h = hs * (1 + 0.78 * (storeys - 1))
    d = w * 0.5
    dx, dy = side * d * 0.6, -d * 0.28
    fx0, fx1 = (x, x + w) if side > 0 else (x - w, x)
    sx0 = fx1 if side > 0 else fx0
    lit_front = (lt < 0) == (side > 0)
    fcol, scol = (walls[0], walls[1]) if lit_front else (walls[1], walls[0])
    # a flat contact shadow under the footprint, reaching a little further on the side away from the light
    xa = min(fx0, sx0 + dx) - 2 - (3 if lt > 0 else 0)
    xb = max(fx1, sx0 + dx) + 2 + (5 if lt < 0 else 0)
    s.p(path([(xa, y + 0.5), (xb, y + 0.5), (xb - 3, y + 3), (xa + 2, y + 3)]), I["ground_sh"])
    gable = hs * 0.55
    s.p(path([(sx0, y), (sx0, y - h), (sx0 + dx * 0.5, y - h + dy * 0.5 - gable), (sx0 + dx, y - h + dy), (sx0 + dx, y + dy)]),
        scol)
    s.p(path([(fx0, y), (fx0, y - h), (fx1, y - h), (fx1, y)]), fcol)
    # eaves shadow, door, window
    s.p(path([(fx0, y - h), (fx1, y - h), (fx1, y - h + hs * 0.14), (fx0, y - h + hs * 0.14)]), walls[1])
    dw, dh = w * 0.14, hs * 0.6
    dxp = fx0 + w * g.uniform(0.2, 0.3)
    s.p(path([(dxp, y), (dxp, y - dh), (dxp + dw, y - dh), (dxp + dw, y)]), I["door"])
    wx, ww, wh = fx0 + w * g.uniform(0.58, 0.66), w * 0.17, hs * 0.3
    s.p(path([(wx, y - hs * 0.66), (wx + ww, y - hs * 0.66), (wx + ww, y - hs * 0.66 + wh), (wx, y - hs * 0.66 + wh)]),
        I["lamp"] if lit else I["win"])
    lamp = (wx + ww / 2, y - hs * 0.66 + wh / 2, ww) if lit else None
    if storeys > 1:      # the upper floor: two windows over the door and the window
        for ux in (dxp - w * 0.02, wx):
            uy = y - h + hs * 0.3
            s.p(path([(ux, uy), (ux + ww, uy), (ux + ww, uy + wh), (ux, uy + wh)]), I["win"])
    # roof: the front slope (lit) and the back slope seen past the gable (shade); two flat planes, no ribs
    ov = w * 0.07
    gx, gy = sx0 + dx * 0.5, y - h + dy * 0.5 - gable
    front = [(fx0 - ov, y - h + ov * 0.4), (sx0 + ov * 0.4 * side, y - h + ov * 0.4), (gx + ov * 0.3 * side, gy - ov * 0.2),
             (fx0 + dx * 0.5 - ov, gy - ov * 0.2)]
    if side < 0:
        front = [(fx1 + ov, y - h + ov * 0.4), (sx0 - ov * 0.4, y - h + ov * 0.4), (gx - ov * 0.3, gy - ov * 0.2),
                 (fx1 + dx * 0.5 + ov, gy - ov * 0.2)]
    back = [(gx + ov * 0.3 * side, gy - ov * 0.2), (sx0 + dx + ov * 0.6 * side, y - h + dy + ov * 0.3), (sx0 + dx, y - h + dy),
            (gx, gy + 1)]
    s.p(path(front), roof[0] if lt < 0 or side < 0 else roof[1])
    s.p(path(back), roof[1])
    # a chimney / stovepipe near the back of the ridge
    cx_ = fx0 + dx * 0.5 + w * 0.3
    s.p(path([(cx_ - 1.1, gy + 1.5), (cx_ - 1.1, gy - 3.5), (cx_ + 1.1, gy - 3.5), (cx_ + 1.1, gy + 1.5)]), roof[1])
    return (cx_, gy - 3.5), lamp


def church_tz(s, x, y, w, I, seed, lt=-1, night=False):
    """A white church: nave (3/4 view, grey iron roof) and a square west tower, the tallest building of the
    cluster, with a pyramid roof and a cross. Returns the lit-window point at night."""
    walls = (I["wall"], I["wall_sh"])
    _, _ = house_tz(s, x, y, w, walls, I["roof"], dict(ground_sh=I.get("ground_sh", "#5e7036"), door=I["trim"],
                                                       win=I["trim"], lamp="#ffcf6a"), seed, lt=lt, night=night,
                    lit=False)
    tw, th = w * 0.3, w * 1.05
    tx = x - tw * 0.55
    d = tw * 0.42
    s.p(path([(tx + tw, y), (tx + tw, y - th), (tx + tw + d, y - th - d * 0.4), (tx + tw + d, y - d * 0.4)]),
        I["wall_sh"] if lt < 0 else I["wall"])
    s.p(path([(tx, y), (tx, y - th), (tx + tw, y - th), (tx + tw, y)]), I["wall"] if lt < 0 else I["wall_sh"])
    # belfry slit and door (arched)
    s.p(smooth_path([(tx + tw * 0.36, y - th * 0.7), (tx + tw * 0.36, y - th * 0.82), (tx + tw * 0.5, y - th * 0.86),
                     (tx + tw * 0.64, y - th * 0.82), (tx + tw * 0.64, y - th * 0.7)]), I["trim"])
    s.p(smooth_path([(tx + tw * 0.3, y), (tx + tw * 0.3, y - th * 0.2), (tx + tw * 0.5, y - th * 0.25),
                     (tx + tw * 0.7, y - th * 0.2), (tx + tw * 0.7, y)]), I["trim"])
    win = None
    if night:
        wy = y - th * 0.48
        s.p(smooth_path([(tx + tw * 0.38, wy + th * 0.1), (tx + tw * 0.38, wy), (tx + tw * 0.5, wy - th * 0.04),
                         (tx + tw * 0.62, wy), (tx + tw * 0.62, wy + th * 0.1)]), "#ffcf6a")
        win = (tx + tw * 0.5, wy + th * 0.04, tw * 0.3)
    ap = (tx + tw * 0.62, y - th - tw * 1.0)
    s.p(path([(tx - tw * 0.1, y - th + 0.5), (tx + tw * 1.02, y - th + 0.5), ap]), I["roof"][0] if lt < 0 else I["roof"][1])
    s.p(path([(tx + tw * 1.02, y - th + 0.5), (tx + tw + d + tw * 0.05, y - th - d * 0.4 + 0.3), ap]),
        I["roof"][1] if lt < 0 else I["roof"][0])
    cw = max(1.0, tw * 0.09)
    s.p(path([(ap[0] - cw / 2, ap[1]), (ap[0] - cw / 2, ap[1] - tw * 0.5), (ap[0] + cw / 2, ap[1] - tw * 0.5),
              (ap[0] + cw / 2, ap[1])]), I["trim"])
    s.p(path([(ap[0] - tw * 0.16, ap[1] - tw * 0.36), (ap[0] + tw * 0.16, ap[1] - tw * 0.36),
              (ap[0] + tw * 0.16, ap[1] - tw * 0.36 + cw), (ap[0] - tw * 0.16, ap[1] - tw * 0.36 + cw)]), I["trim"])
    return win


def crown_run(s, x0, x1, top, base, ink, cap, seed, r=(10, 22), lt=-1, emergent=(), swell=None):
    """A forest bank: one filled shape whose top line is a run of rounded crowns of varied width (countable), lit
    caps only on the crowns taller than both neighbours; emergent = [(x, extra height, width)] stands rising above."""
    g = random.Random(seed)
    crowns = []
    x = x0
    while x < x1:
        if swell:   # crowns grow and shrink in groups along the bank (a slow swell), so it is no row of equal bumps
            f = 0.5 + 0.5 * math.sin(x / swell[0] + swell[1]) * math.sin(x / (swell[0] * 0.43) + 1.7 * swell[1])
            rr = (r[0] + (r[1] - r[0]) * f) * g.uniform(0.8, 1.15)
            hh = rr * g.uniform(0.5, 1.0)
        else:
            rr = g.uniform(*r)
            hh = rr * g.uniform(0.35, 1.0)
        for ex, eh, ew in emergent:
            if abs(x - ex) < ew:
                f = (1 - abs(x - ex) / ew) ** 0.6
                rr *= 1 + 0.7 * f          # emergent crowns are broader as well as taller (never fingers)
                hh += eh * f
        crowns.append((x + rr, top(x + rr) - hh, rr))
        x += rr * 2.0
    pts = [(x0 - 20, base)]
    for cx, cy, rr in crowns:
        for k in range(7):
            a = math.pi * (1 - k / 6)
            pts.append((cx + rr * math.cos(a), top(cx) - (top(cx) - cy) * math.sin(a) ** 0.8))
    pts += [(x1 + 20, base)]
    s.p(smooth_path(pts), ink)
    for i, (cx, cy, rr) in enumerate(crowns):
        thr = 5.0 if swell else 1.5     # with a swell, caps only on the clearly taller crowns
        if 0 < i < len(crowns) - 1 and cy < crowns[i - 1][1] - thr and cy < crowns[i + 1][1] - thr:
            s.p(smooth_path([(cx + lt * rr * 0.85, cy + rr * 0.35), (cx + lt * rr * 0.6, cy + rr * 0.02), (cx + lt * rr * 0.1, cy + 0.4),
                             (cx + lt * rr * 0.05 - lt * rr * 0.2, cy + rr * 0.18), (cx + lt * rr * 0.55, cy + rr * 0.28)]), cap)
    return crowns


def big_banana(s, x, y, h, I, seed, lt=-1, leaves=None, broad=0.13):
    """A tall banana: a tapered pseudostem and big arching leaves, each a broad blade with a few torn notches along
    its lower edge, in two or three tones (lit upper surface, darker underside)."""
    g = random.Random(seed)
    cw = h * 0.03
    top = y - h * 0.5
    s.p(path([(x - cw * 1.4, y), (x - cw * 0.8, top), (x + cw * 0.8, top), (x + cw * 1.4, y)]), I["stem"][1])
    s.p(path([(x + lt * cw * 1.4, y), (x + lt * cw * 0.8, top), (x, top), (x - lt * cw * 0.2, y)]), I["stem"][0])
    L = h * 0.62
    leaves = leaves or [(-1, 24, 0.5), (1, 18, 0.55), (-1, 52, 0.2), (1, 60, 0.18), (-1, 76, 0.06)]
    for li, (sd, adeg, droop) in enumerate(leaves):
        ln = L * g.uniform(0.85, 1.1)
        a = math.radians(adeg)
        bx, by = x, top
        tx = bx + sd * math.cos(a) * ln
        ty = by - math.sin(a) * ln + droop * ln
        mx = bx + sd * math.cos(a) * ln * 0.55
        my = by - math.sin(a) * ln * 0.55 - 0.18 * ln
        wv = ln * broad
        n = 14
        tear = g.choice((6, 7, 8, 9))      # one torn notch on the lower edge
        upper, lower, rib = [], [], []
        for k in range(n + 1):
            t = k / n
            px = (1 - t) ** 2 * bx + 2 * (1 - t) * t * mx + t * t * tx
            py = (1 - t) ** 2 * by + 2 * (1 - t) * t * my + t * t * ty
            dx_ = 2 * (1 - t) * (mx - bx) + 2 * t * (tx - mx)
            dy_ = 2 * (1 - t) * (my - by) + 2 * t * (ty - my)
            dm = math.hypot(dx_, dy_) or 1.0
            nx, ny = -dy_ / dm, dx_ / dm
            if ny > 0:
                nx, ny = -nx, -ny      # n points to the leaf's upper side
            wd = wv * (math.sin(math.pi * min(1.0, 0.06 + t * 0.96)) ** 0.5) * (0.35 if t < 0.08 else 1.0)
            rib.append((px, py))
            upper.append((px + nx * wd, py + ny * wd))
            notch = 0.25 if k == tear else 1.0
            lower.append((px - nx * wd * notch, py - ny * wd * notch))
        lit = (sd < 0) == (lt < 0)
        s.p(path(upper + lower[::-1]), I["leaf"][0])
        s.p(path(upper + rib[::-1]), I["leaf"][2] if lit else I["leaf"][1])


def aloe(s, x, y, h, I3, seed, lt=-1):
    g = random.Random(seed)
    for k in range(9):
        u = -1 + 2 * (k + 0.5) / 9
        ln = h * (1 - 0.35 * abs(u)) * g.uniform(0.85, 1.05)
        tx, ty = x + u * h * 0.7, y - ln * (1 - 0.3 * abs(u))
        bw = h * 0.09
        col = I3[0] if u * lt >= 0 else I3[1]
        s.p(f"M{x + u * h * 0.1 - bw:.1f},{y:.1f} Q{x + u * h * 0.35:.1f},{y - ln * 0.6:.1f} {tx:.1f},{ty:.1f} "
            f"Q{x + u * h * 0.35 + bw:.1f},{y - ln * 0.45:.1f} {x + u * h * 0.1 + bw:.1f},{y:.1f} Z", col)
    # one flower spike with a red raceme
    s.p(path([(x - 0.8, y - h * 0.5), (x + 0.8, y - h * 0.5), (x + 2.2, y - h * 1.6), (x + 0.8, y - h * 1.6)]), I3[1])
    s.p(smooth_path([(x + 0.2, y - h * 1.5), (x + 3.6, y - h * 1.55), (x + 3.4, y - h * 2.0), (x + 1.6, y - h * 2.05)]), I3[2])


def strip(s, pts, w0, w1, ink):
    """A track along a polyline, w0 wide at its first point tapering to w1."""
    L, R = [], []
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        a = pts[max(0, i - 1)]
        b = pts[min(n - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        m = math.hypot(dx, dy) or 1
        nx, ny = -dy / m, dx / m
        w = (w0 + (w1 - w0) * i / (n - 1)) / 2
        L.append((x + nx * w, y + ny * w))
        R.append((x - nx * w, y - ny * w))
    s.p(smooth_path(L + R[::-1]), ink)
