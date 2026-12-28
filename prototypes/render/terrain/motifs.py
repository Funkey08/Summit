"""Cultural motifs for the terrain posters (evening cycle 1): flat screen-print shapes drawn at render scale
(PIL, anti-aliased by the render's downsample), each standing on a given ground line (feet at `base`).
All sizes are fractions of the image height H so the app crop and the wallpaper match.
Colours come from the caller's style (`cult` dict) so a night gets its moonlit versions."""
import numpy as np
from PIL import ImageDraw


def _d(img):
    return ImageDraw.Draw(img)


def knoll(img, x0, x1, top, base, col, seed=1):
    """A low rounded rise from the bank (a headland / meadow knoll) to stand motifs on."""
    W, H = img.size
    xs = np.linspace(x0, x1, 48)
    t = (xs - x0) / (x1 - x0)
    rng = np.random.default_rng(seed)
    y = base - (base - top) * np.sin(np.pi * t) ** 0.7 + rng.normal(0, 0.0015, xs.size)
    pts = [(x0 * W, (base + 0.05) * H)] + [(a * W, b * H) for a, b in zip(xs, y)] + [(x1 * W, (base + 0.05) * H)]
    _d(img).polygon(pts, fill=col)
    return lambda x: float(np.interp(x, xs, y))


def pagoda(img, x, base, h, body, roof, trim, tiers=5):
    """Five-storey pagoda (Chureito, Fujiyoshida): vermilion storeys, dark upswept roofs, a finial."""
    W, H = img.size
    dr = _d(img)
    cx, yb, hh = x * W, base * H, h * H
    spire = 0.22 * hh
    th = (hh - spire) / tiers
    w0 = 0.62 * hh
    y = yb
    # stone plinth
    dr.rectangle([cx - w0 * 0.36, y - 0.03 * hh, cx + w0 * 0.36, y], fill=trim)
    y -= 0.03 * hh
    th = (hh - spire - 0.03 * hh) / tiers
    for i in range(tiers):
        w = w0 * (1 - 0.1 * i)
        bw = w * 0.52
        dr.rectangle([cx - bw / 2, y - th * 0.6, cx + bw / 2, y], fill=body)
        dr.rectangle([cx + bw * 0.22, y - th * 0.6, cx + bw / 2, y], fill=trim)   # shade side
        ry = y - th * 0.52
        up = 0.05 * hh
        dr.polygon([(cx - w / 2 - 0.03 * hh, ry - up), (cx - w / 2 + 0.05 * hh, ry + 0.012 * hh),
                    (cx + w / 2 - 0.05 * hh, ry + 0.012 * hh), (cx + w / 2 + 0.03 * hh, ry - up),
                    (cx + w / 2 - 0.02 * hh, ry - up * 0.9), (cx + bw * 0.3, ry - th * 0.5),
                    (cx - bw * 0.3, ry - th * 0.5), (cx - w / 2 + 0.02 * hh, ry - up * 0.9)], fill=roof)
        y -= th
    dr.rectangle([cx - 0.012 * hh, y - spire, cx + 0.012 * hh, y], fill=roof)
    for k in range(4):
        yy = y - spire * (0.25 + 0.15 * k)
        dr.rectangle([cx - 0.03 * hh, yy - 0.008 * hh, cx + 0.03 * hh, yy], fill=roof)


def jp_house(img, x, base, w, wall, roof, dark):
    """Low Japanese house: pale plaster wall with dark timber, a heavy hipped roof with a slight upswing."""
    W, H = img.size
    dr = _d(img)
    cx, yb, ww = x * W, base * H, w * H
    hw = 0.42 * ww
    dr.rectangle([cx - ww / 2, yb - hw, cx + ww / 2, yb], fill=wall)
    for k in range(1, 4):
        xx = cx - ww / 2 + ww * k / 4
        dr.line([(xx, yb - hw), (xx, yb)], fill=dark, width=max(1, int(ww * 0.04)))
    ov = 0.12 * ww
    dr.polygon([(cx - ww / 2 - ov, yb - hw + 0.02 * ww), (cx - ww / 2 - ov * 0.4, yb - hw - 0.05 * ww),
                (cx - ww * 0.25, yb - hw - 0.34 * ww), (cx + ww * 0.25, yb - hw - 0.34 * ww),
                (cx + ww / 2 + ov * 0.4, yb - hw - 0.05 * ww), (cx + ww / 2 + ov, yb - hw + 0.02 * ww)], fill=roof)


def blossom_tree(img, x, base, h, trunk, lit, shade, seed=1, spread=1.0):
    """Cherry / maple: a dark forked trunk under a cloud of flat blossom lobes (shade below, lit above-left)."""
    W, H = img.size
    dr = _d(img)
    rng = np.random.default_rng(seed)
    cx, yb, hh = x * W, base * H, h * H
    tw = 0.06 * hh
    dr.polygon([(cx - tw, yb), (cx - tw * 0.4, yb - hh * 0.5), (cx + tw * 0.4, yb - hh * 0.5), (cx + tw, yb)], fill=trunk)
    dr.line([(cx, yb - hh * 0.35), (cx - 0.22 * hh * spread, yb - hh * 0.62)], fill=trunk, width=max(1, int(tw * 0.8)))
    dr.line([(cx, yb - hh * 0.4), (cx + 0.2 * hh * spread, yb - hh * 0.66)], fill=trunk, width=max(1, int(tw * 0.8)))
    lobes = [(rng.uniform(-0.36, 0.36) * spread, rng.uniform(0.5, 0.86), rng.uniform(0.13, 0.2)) for _ in range(16)]
    for ox, oy, r in lobes:
        px, py, rr = cx + ox * hh, yb - oy * hh, r * hh
        dr.ellipse([px - rr * 1.2, py - rr * 0.8, px + rr * 1.2, py + rr * 0.9], fill=shade)
    for ox, oy, r in lobes:
        px, py, rr = cx + ox * hh - 0.03 * hh, yb - oy * hh - 0.05 * hh, r * hh * 0.8
        dr.ellipse([px - rr * 1.2, py - rr * 0.75, px + rr * 1.1, py + rr * 0.55], fill=lit)


def conifer(img, x, base, h, col, lit=None, w=0.32):
    """Larch / spruce: a narrow stepped cone."""
    W, H = img.size
    dr = _d(img)
    cx, yb, hh = x * W, base * H, h * H
    for k in range(4):
        y0 = yb - hh * (0.12 + 0.22 * k)
        ww = hh * w * (1 - 0.2 * k)
        dr.polygon([(cx - ww / 2, y0 + 0.08 * hh), (cx, yb - hh if k == 3 else y0 - 0.3 * hh), (cx + ww / 2, y0 + 0.08 * hh)], fill=col)
        if lit:
            dr.polygon([(cx - ww / 2, y0 + 0.08 * hh), (cx, yb - hh if k == 3 else y0 - 0.3 * hh), (cx - ww * 0.1, y0 + 0.08 * hh)], fill=lit)
    dr.rectangle([cx - 0.02 * hh, yb - 0.12 * hh, cx + 0.02 * hh, yb], fill=col)


def chalet(img, x, base, w, wood, wood_shade, stone, roof, window):
    """Valais chalet / mazot: white stone ground floor, dark larch-wood upper storeys, low gable roof of slate."""
    W, H = img.size
    dr = _d(img)
    cx, yb, ww = x * W, base * H, w * H
    h1, h2 = 0.28 * ww, 0.5 * ww
    dr.rectangle([cx - ww / 2, yb - h1, cx + ww / 2, yb], fill=stone)
    dr.rectangle([cx - ww / 2, yb - h1 - h2, cx + ww / 2, yb - h1], fill=wood)
    dr.rectangle([cx + ww * 0.2, yb - h1 - h2, cx + ww / 2, yb - h1], fill=wood_shade)
    for k in (-0.28, 0.0, 0.28):
        wx = cx + k * ww
        dr.rectangle([wx - 0.06 * ww, yb - h1 - h2 * 0.62, wx + 0.06 * ww, yb - h1 - h2 * 0.3], fill=window)
    ov = 0.1 * ww
    dr.polygon([(cx - ww / 2 - ov, yb - h1 - h2 + 0.02 * ww), (cx, yb - h1 - h2 - 0.36 * ww),
                (cx + ww / 2 + ov, yb - h1 - h2 + 0.02 * ww)], fill=roof)


def chapel(img, x, base, h, wall, wall_shade, roof):
    """Small white Alpine chapel with a pointed steeple."""
    W, H = img.size
    dr = _d(img)
    cx, yb, hh = x * W, base * H, h * H
    nw, nh = 0.5 * hh, 0.3 * hh
    dr.rectangle([cx, yb - nh, cx + nw, yb], fill=wall)
    dr.polygon([(cx - 0.02 * hh, yb - nh), (cx + nw * 0.5, yb - nh - 0.16 * hh), (cx + nw + 0.02 * hh, yb - nh)], fill=roof)
    tw = 0.14 * hh
    dr.rectangle([cx - tw, yb - 0.62 * hh, cx + 0.02 * hh, yb], fill=wall)
    dr.rectangle([cx - tw * 0.3, yb - 0.62 * hh, cx + 0.02 * hh, yb], fill=wall_shade)
    dr.polygon([(cx - tw - 0.01 * hh, yb - 0.62 * hh), (cx - tw / 2 + 0.01 * hh, yb - hh), (cx + 0.03 * hh, yb - 0.62 * hh)], fill=roof)


def round_hut(img, x, base, w, wall, roof, door):
    """Maasai-style round hut (enkaji): low mud wall, domed thatch."""
    W, H = img.size
    dr = _d(img)
    cx, yb, ww = x * W, base * H, w * H
    dr.rectangle([cx - ww / 2, yb - 0.3 * ww, cx + ww / 2, yb], fill=wall)
    dr.chord([cx - ww * 0.58, yb - 0.3 * ww - 0.5 * ww, cx + ww * 0.58, yb - 0.3 * ww + 0.2 * ww], 180, 360, fill=roof)
    dr.rectangle([cx - 0.07 * ww, yb - 0.22 * ww, cx + 0.07 * ww, yb], fill=door)


def thorn_fence(img, x0, x1, base, h, col, seed=2):
    """Boma: a low ragged ring of thorn brush seen edge-on."""
    W, H = img.size
    dr = _d(img)
    rng = np.random.default_rng(seed)
    xs = np.arange(x0 * W, x1 * W, 0.006 * H)
    pts = [(x0 * W, base * H)]
    for xx in xs:
        pts.append((float(xx), (base - h * rng.uniform(0.6, 1.0)) * H))
    pts.append((x1 * W, base * H))
    dr.polygon(pts, fill=col)


def giraffe(img, x, base, h, body, spot, face=1):
    """Giraffe in profile: long legs, sloping back, tall neck."""
    W, H = img.size
    dr = _d(img)
    cx, yb, hh = x * W, base * H, h * H
    s = face
    lw = 0.035 * hh
    bx0, bx1 = cx - 0.22 * hh * s, cx + 0.16 * hh * s
    for lx in (bx0 + 0.03 * hh * s, bx0 + 0.08 * hh * s, bx1 - 0.06 * hh * s, bx1 - 0.01 * hh * s):
        dr.rectangle([min(lx, lx + lw * s), yb - 0.48 * hh, max(lx, lx + lw * s), yb], fill=body)
    dr.polygon([(bx0, yb - 0.46 * hh), (bx0, yb - 0.6 * hh), (bx1, yb - 0.68 * hh), (bx1, yb - 0.46 * hh)], fill=body)
    nx = bx1 - 0.02 * hh * s
    dr.polygon([(nx - 0.04 * hh * s, yb - 0.62 * hh), (nx + 0.08 * hh * s, yb - 0.97 * hh),
                (nx + 0.13 * hh * s, yb - 0.95 * hh), (nx + 0.05 * hh * s, yb - 0.6 * hh)], fill=body)
    hx = nx + 0.105 * hh * s
    dr.polygon([(hx - 0.03 * hh * s, yb - 0.99 * hh), (hx + 0.13 * hh * s, yb - 0.94 * hh),
                (hx + 0.12 * hh * s, yb - 0.9 * hh), (hx - 0.01 * hh * s, yb - 0.91 * hh)], fill=body)
    rng = np.random.default_rng(int(x * 1000))
    for _ in range(7):
        px = rng.uniform(min(bx0, bx1) + 0.03 * hh, max(bx0, bx1) - 0.03 * hh)
        py = yb - rng.uniform(0.5, 0.6) * hh
        r = 0.018 * hh
        dr.rectangle([px - r, py - r, px + r, py + r], fill=spot)


def elephant(img, x, base, h, body, shade, face=1):
    W, H = img.size
    dr = _d(img)
    cx, yb, hh = x * W, base * H, h * H
    s = face
    dr.ellipse([cx - 0.6 * hh, yb - 0.95 * hh, cx + 0.5 * hh, yb - 0.3 * hh], fill=body)
    for lx in (-0.42, -0.2, 0.12, 0.3):
        x0 = cx + lx * hh * s
        dr.rectangle([min(x0, x0 + 0.15 * hh * s), yb - 0.5 * hh, max(x0, x0 + 0.15 * hh * s), yb], fill=body)
    hx = cx + 0.52 * hh * s
    dr.ellipse([hx - 0.25 * hh, yb - 1.0 * hh, hx + 0.2 * hh, yb - 0.55 * hh], fill=body)
    dr.polygon([(hx + 0.1 * hh * s, yb - 0.7 * hh), (hx + 0.26 * hh * s, yb - 0.25 * hh),
                (hx + 0.2 * hh * s, yb - 0.05 * hh), (hx + 0.12 * hh * s, yb - 0.3 * hh)], fill=body)
    dr.ellipse([hx - 0.28 * hh * s - 0.12 * hh, yb - 0.95 * hh, hx - 0.28 * hh * s + 0.12 * hh, yb - 0.55 * hh], fill=shade)


def chorten(img, x, base, h, white, shade, gold, red):
    """Sherpa chorten: stepped whitewashed base, dome, the harmika with the Buddha eyes' band, gilded spire."""
    W, H = img.size
    dr = _d(img)
    cx, yb, hh = x * W, base * H, h * H
    steps = [(0.0, 0.12, 0.62), (0.12, 0.2, 0.5), (0.2, 0.27, 0.4)]
    for y0, y1, w in steps:
        dr.rectangle([cx - w * hh / 2, yb - y1 * hh, cx + w * hh / 2, yb - y0 * hh], fill=white)
        dr.rectangle([cx + w * hh * 0.18, yb - y1 * hh, cx + w * hh / 2, yb - y0 * hh], fill=shade)
    dr.chord([cx - 0.19 * hh, yb - 0.48 * hh, cx + 0.19 * hh, yb - 0.1 * hh], 180, 360, fill=white)
    dr.chord([cx + 0.03 * hh, yb - 0.48 * hh, cx + 0.19 * hh, yb - 0.1 * hh], 270, 360, fill=shade)
    dr.rectangle([cx - 0.07 * hh, yb - 0.4 * hh, cx + 0.07 * hh, yb - 0.29 * hh], fill=white)
    dr.rectangle([cx - 0.07 * hh, yb - 0.37 * hh, cx + 0.07 * hh, yb - 0.335 * hh], fill=red)
    dr.polygon([(cx - 0.05 * hh, yb - 0.4 * hh), (cx, yb - 0.86 * hh), (cx + 0.05 * hh, yb - 0.4 * hh)], fill=gold)
    dr.ellipse([cx - 0.025 * hh, yb - 0.95 * hh, cx + 0.025 * hh, yb - 0.86 * hh], fill=gold)
    return cx, yb - 0.86 * hh   # the spire top, where flag strings are tied


def yak(img, x, base, h, body, horn, face=1):
    W, H = img.size
    dr = _d(img)
    cx, yb, hh = x * W, base * H, h * H
    s = face
    dr.polygon([(cx - 0.6 * hh, yb - 0.35 * hh), (cx - 0.55 * hh, yb - 0.85 * hh), (cx + 0.1 * hh * s, yb - 1.0 * hh),
                (cx + 0.45 * hh, yb - 0.8 * hh), (cx + 0.5 * hh, yb - 0.3 * hh), (cx - 0.1, yb - 0.2 * hh)], fill=body)
    for lx in (-0.45, -0.25, 0.2, 0.36):
        dr.rectangle([cx + lx * hh * s - 0.05 * hh, yb - 0.4 * hh, cx + lx * hh * s + 0.05 * hh, yb], fill=body)
    hx = cx + 0.55 * hh * s
    dr.ellipse([hx - 0.17 * hh, yb - 0.82 * hh, hx + 0.17 * hh, yb - 0.45 * hh], fill=body)
    dr.line([(hx - 0.1 * hh, yb - 0.78 * hh), (hx - 0.2 * hh, yb - 0.98 * hh)], fill=horn, width=max(1, int(0.05 * hh)))
    dr.line([(hx + 0.1 * hh, yb - 0.78 * hh), (hx + 0.2 * hh, yb - 0.98 * hh)], fill=horn, width=max(1, int(0.05 * hh)))


def stone_lodge(img, x, base, w, wall, wall_shade, roof, window):
    """Khumbu stone lodge: grey dry-stone walls, a low pitched roof painted blue/green, small windows."""
    W, H = img.size
    dr = _d(img)
    cx, yb, ww = x * W, base * H, w * H
    hw = 0.45 * ww
    dr.rectangle([cx - ww / 2, yb - hw, cx + ww / 2, yb], fill=wall)
    dr.rectangle([cx + ww * 0.25, yb - hw, cx + ww / 2, yb], fill=wall_shade)
    for k in (-0.3, -0.05, 0.18):
        wx = cx + k * ww
        dr.rectangle([wx - 0.05 * ww, yb - hw * 0.7, wx + 0.05 * ww, yb - hw * 0.4], fill=window)
    dr.polygon([(cx - ww / 2 - 0.05 * ww, yb - hw), (cx - ww * 0.35, yb - hw - 0.2 * ww),
                (cx + ww * 0.35, yb - hw - 0.2 * ww), (cx + ww / 2 + 0.05 * ww, yb - hw)], fill=roof)


def gompa(img, x, base, w, wall, wall_shade, red, roof, gold, window):
    """Tengboche-style gompa: whitewashed lower storey with a row of small windows, a maroon upper band, a wide low
    hipped roof and a gilded finial (red-and-white with a gold top, per the culture notes)."""
    W, H = img.size
    dr = _d(img)
    cx, yb, ww = x * W, base * H, w * H
    h1, h2 = 0.32 * ww, 0.14 * ww
    dr.rectangle([cx - ww / 2, yb - h1, cx + ww / 2, yb], fill=wall)
    dr.rectangle([cx + ww * 0.22, yb - h1, cx + ww / 2, yb], fill=wall_shade)
    for k in np.linspace(-0.38, 0.38, 7):
        wx = cx + k * ww
        dr.rectangle([wx - 0.025 * ww, yb - h1 * 0.68, wx + 0.025 * ww, yb - h1 * 0.36], fill=window)
    dr.rectangle([cx - ww * 0.47, yb - h1 - h2, cx + ww * 0.47, yb - h1], fill=red)
    dr.polygon([(cx - ww * 0.56, yb - h1 - h2), (cx - ww * 0.3, yb - h1 - h2 - 0.16 * ww),
                (cx + ww * 0.3, yb - h1 - h2 - 0.16 * ww), (cx + ww * 0.56, yb - h1 - h2)], fill=roof)
    top = yb - h1 - h2 - 0.16 * ww
    dr.polygon([(cx - 0.035 * ww, top), (cx, top - 0.16 * ww), (cx + 0.035 * ww, top)], fill=gold)
    dr.ellipse([cx - 0.02 * ww, top - 0.2 * ww, cx + 0.02 * ww, top - 0.15 * ww], fill=gold)


def flag_string(img, p0, p1, colours, sag, fw, string, seed=1):
    """A catenary of prayer flags tied at both ends (p0, p1 in px)."""
    dr = _d(img)
    (x0, y0), (x1, y1) = p0, p1
    n = max(4, int(abs(x1 - x0) / (fw * 1.5)))
    ts = np.linspace(0, 1, n * 4 + 1)
    pts = [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)) for t in ts]
    dr.line(pts, fill=string, width=max(1, int(fw * 0.12)))
    for i in range(1, n):
        t = i / n
        fx, fy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)
        dr.rectangle([fx - fw * 0.42, fy, fx + fw * 0.42, fy + fw * 1.1], fill=colours[(i + seed) % len(colours)])
