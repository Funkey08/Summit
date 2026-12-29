"""Japan detail kit for the golden-age posters (g-details-b, builder b: from photographs of Lake Kawaguchi).

Each item is drawn from the reference photos (references/fuji/ref-1..5, _culture/notes.md Japan) and simplified into
the poster's flat inks: 3-5 tones per object (lit warm, shade cool), irregular silhouettes from many sub-shapes, a
contact shadow. No evergreens: the lakeside trees are Japanese maples (ref-3) and the reeds/susuki of ref-4/ref-5.

  maple(svg, x, y, h, I, seed, light)            Japanese maple: forked dark trunk, crown of many drooping leaf sprays
  kochia(svg, x, y, r, I, seed, light)           summer-cypress bush (Oishi Park): a soft dome of fine upright tufts
  lavender_row(svg, x0, x1, y, h, I, seed, ...)  Oishi Park lavender mounds (silver-grey / purple), a row of domes
  reeds(svg, x0, x1, y, h, I, seed, ...)         reed bed with feathery buff plumes on thin stems (ref-4/ref-5)
  susuki(svg, x, y, h, I, seed, light)           silver-grass clump: arching filled blades + drooping split plumes
  lantern(svg, x, y, h, I, seed, light, lit)     ishi-doro: base, round post, platform, fire box, curled kasa, jewel
  pagoda(svg, x, y, h, I, seed, light)           Chureito five-storey pagoda: vermilion bays, upturned grey eaves, sorin
  torii(svg, x, y, h, I, light)                  vermilion torii: kasagi with upturned ends, nuki, black kamaki feet
  rowboat(svg, x, y, L, I, seed, flip)           wooden rowboat with gunwale, oars and an oarsman in a hat
  swan_boat(svg, x, y, L, I, flip)               the lake's white swan pedal boat
  house_jp(svg, x, y, w, I, seed, light)         lakeside house/ryokan: grey kawara hip roof with ridge, eaves shadow
  revetment(svg, pts, I, seed, light)            stone revetment along the water: rounded set stones, lit tops
"""
import math
import random

from poster import path, smooth_path

A = 1.6  # smallest designed mark (frame px)


def _rng(seed):
    return random.Random(seed * 7919 + 13)


def _lobe(cx, cy, rx, ry, g, n=9, jit=0.22):
    pts = []
    ph = g.uniform(0, 6.28)
    for k in range(n):
        a = 2 * math.pi * k / n + ph
        r = 1 + g.uniform(-jit, jit)
        pts.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)))
    return smooth_path(pts)


# ------------------------------------------------------------------ plants
def maple(svg, x, y, h, I, seed, light=-1):
    """Japanese maple (ref-3): a short forked dark trunk, branches spreading level, and a broad crown made of many
    drooping leaf sprays (each spray a cluster of small pointed lobes), shade sprays under and away from the sun,
    lit sprays on top toward it, gaps showing branches. I: trunk, shade, mid, lit, hi, ground_sh."""
    g = _rng(seed)
    w = h * 1.15
    svg.p(smooth_path([(x - w * 0.42, y + 2), (x, y - h * 0.03), (x + w * 0.45, y + 2), (x, y + h * 0.05)]), I["ground_sh"])
    tk = h * 0.06
    # trunk, then branches running to each leaf cloud (they show in the gaps between clouds)
    svg.p(path([(x - tk, y), (x - tk * 0.7, y - h * 0.3), (x - tk * 0.35, y - h * 0.45), (x + tk * 0.35, y - h * 0.45),
                (x + tk * 0.7, y - h * 0.3), (x + tk, y)]), I["trunk"])
    if "bark" in I:   # a lit bark strip on the sun side of the trunk, broken by two bark ridges
        sgn = light
        svg.p(path([(x + sgn * tk * 0.95, y), (x + sgn * tk * 0.66, y - h * 0.3), (x + sgn * tk * 0.32, y - h * 0.44),
                    (x + sgn * tk * 0.12, y - h * 0.3), (x + sgn * tk * 0.45, y - h * 0.12), (x + sgn * tk * 0.5, y)]), I["bark"])
        for yy_ in (0.1, 0.22):
            svg.p(path([(x + sgn * tk * 0.9, y - h * yy_), (x + sgn * tk * 0.3, y - h * yy_ - tk * 0.15),
                        (x + sgn * tk * 0.3, y - h * yy_ - tk * 0.05), (x + sgn * tk * 0.9, y - h * yy_ + tk * 0.12)]), I["trunk"])
    clouds = []
    nc = 7 if h > 60 else 4
    for i in range(nc):
        u = -0.95 + 1.9 * (i + g.uniform(0.15, 0.85)) / nc
        cx = x + u * w * 0.5
        cy = y - h * (0.5 + 0.42 * (1 - u * u) ** 0.7) + g.uniform(-0.04, 0.06) * h
        r = h * g.uniform(0.15, 0.2) * (1.15 - 0.3 * abs(u))
        clouds.append((cx, cy, r))
    brg = random.Random(seed * 31 + 5)
    for cx, cy, r in clouds:
        bw = max(1.2, tk * 0.45)
        # branches leave the trunk at different heights and rise before they spread (elbowed, tapering), so the
        # crown's skeleton reads as a maple's, not as umbrella ribs
        ys_ = y - h * brg.uniform(0.3, 0.45)
        ex_, ey_ = cx, cy + r * 0.3
        kx, ky = x + (ex_ - x) * 0.25, ys_ - (ys_ - ey_) * 0.75
        svg.p(f"M{x - bw:.1f},{ys_:.1f} Q{kx - bw:.1f},{ky:.1f} {ex_:.1f},{ey_:.1f} "
              f"L{ex_ + bw * 0.5:.1f},{ey_ + bw * 0.3:.1f} Q{kx + bw:.1f},{ky + bw:.1f} {x + bw:.1f},{ys_ + bw:.1f} Z", I["trunk"])
    clouds.sort(key=lambda t: t[1])
    for cx, cy, r in clouds:
        # each cloud: a drooping shade mass, a mid body made of 4-6 sprays, lit sprays on the sun side/top
        sp = [(cx + g.uniform(-r, r) * 0.9, cy + g.uniform(-r, r) * 0.4, r * g.uniform(0.32, 0.5)) for _ in range(9)]
        for sx_, sy_, rr in sp:
            svg.p(_lobe(sx_, sy_ + rr * 0.4, rr * 1.15, rr * 0.75, g), I["shade"])
        if h > 60:
            # g-details-b c4 (audit: the crown is flat orange blobs): the shade sprays end in drooping pointed leaf
            # tips (ref-3: maple sprays hang in tiers of pointed leaves), uneven count and depth, own rng
            tg = random.Random(int(cx * 7 + cy * 3) + seed)
            for sx_, sy_, rr in sp:
                if tg.random() < 0.35:
                    continue
                n_t = tg.randint(3, 6)
                x0_, x1_ = sx_ - rr * 1.0, sx_ + rr * 1.0
                yb_ = sy_ + rr * 0.4 + rr * 0.55
                pts_ = [(x0_, yb_ - rr * 0.35)]
                for q in range(n_t):
                    ua = (q + 0.15) / n_t
                    ub = (q + 0.55 + tg.uniform(-0.1, 0.1)) / n_t
                    dep = rr * tg.uniform(0.18, 0.42) * (1 - abs(ub - 0.5))
                    pts_ += [(x0_ + (x1_ - x0_) * ua, yb_), (x0_ + (x1_ - x0_) * ub + tg.uniform(-0.6, 0.6), yb_ + dep)]
                pts_ += [(x1_, yb_), (x1_, yb_ - rr * 0.35)]
                svg.p(path(pts_), I["shade"])
        for sx_, sy_, rr in sp:
            svg.p(_lobe(sx_, sy_, rr, rr * 0.62, g), I["mid"])
        for sx_, sy_, rr in sp:
            if (sx_ - cx) * light >= -r * 0.2:
                svg.p(_lobe(sx_ + light * rr * 0.25, sy_ - rr * 0.25, rr * 0.62, rr * 0.36, g, n=7), I["lit"])
        # palmate leaves (ref-3) fringing the cloud: small five-pointed stars hanging at its rim, so the edge is
        # lacy rather than a smooth puff
        for j in range(0):  # (star leaves read as pasted stickers at 2x; dropped)
            a = g.uniform(-0.15, 1.15) * math.pi
            lx = cx + math.cos(a) * r * g.uniform(0.75, 1.0)
            ly = cy + math.sin(a) * r * 0.5 + r * 0.15
            ls = r * g.uniform(0.09, 0.13)
            pts = []
            for q in range(10):
                aa = -math.pi / 2 + q * math.pi / 5 + g.uniform(-0.1, 0.1)
                rad = ls if q % 2 == 0 else ls * 0.42
                pts.append((lx + math.cos(aa) * rad, ly + math.sin(aa) * rad * 0.9 + ls * 0.3))
            svg.p(path(pts), I["mid"] if ly > cy + r * 0.2 else I["lit"])
        if cy < y - h * 0.8:
            tsx, tsy, trr = min(sp, key=lambda t: t[1])   # on the top spray, so it never floats off the cloud
            svg.p(_lobe(tsx + light * trr * 0.2, tsy - trr * 0.2, trr * 0.45, trr * 0.26, g, n=6), I["hi"])
    sprays = []


def kochia(svg, x, y, r, I, seed, light=-1):
    """Kochia (summer cypress) bush of Oishi Park: an upright soft dome of fine feathery tufts; crimson in October.
    I: shade, mid, lit, ground_sh."""
    g = _rng(seed)
    svg.p(smooth_path([(x - r * 1.1, y + 1), (x, y - r * 0.12), (x + r * 1.1, y + 1), (x, y + r * 0.18)]), I["ground_sh"])
    body = []
    for k in range(13):
        t = k / 12
        a = math.pi * (1 - t)
        rr = r * (1 + 0.08 * math.sin(k * 2.3 + seed))
        body.append((x + math.cos(a) * rr * (0.85 + 0.15 * math.sin(a)), y - math.sin(a) ** 0.7 * rr * 1.55))
    svg.p(smooth_path(body + [(x + r, y), (x - r, y)]), I["shade"])
    # tufts: small upright flames, lit on the sun side
    for j in range(9):
        u = g.uniform(-0.75, 0.75)
        tx = x + u * r
        ty = y - (1 - u * u) ** 0.5 * r * 1.4 + g.uniform(0, r * 0.45)
        s_ = r * g.uniform(0.28, 0.4)
        col = I["lit"] if u * light > -0.1 else I["mid"]
        svg.p(smooth_path([(tx - s_ * 0.6, ty + s_ * 0.5), (tx - s_ * 0.2, ty - s_ * 0.5), (tx + s_ * 0.05, ty - s_ * 0.9),
                           (tx + s_ * 0.3, ty - s_ * 0.4), (tx + s_ * 0.6, ty + s_ * 0.5)]), col)


def lavender_row(svg, x0, x1, y, h, I, seed, light=-1, dy=0.0):
    """Oishi Park lavender (ref-1): a row of round silver-grey mounds with spiky tops, each lit on the sun side;
    `dy` slants the row (perspective). I: shade, mid, lit, flower."""
    g = _rng(seed)
    x = x0
    while x < x1:
        r = h * g.uniform(0.8, 1.15)
        yy = y + dy * (x - x0)
        svg.p(smooth_path([(x - r, yy), (x - r * 0.8, yy - r * 0.6), (x, yy - r * 0.95), (x + r * 0.8, yy - r * 0.6), (x + r, yy)]), I["shade"])
        svg.p(smooth_path([(x - r * 0.75 + light * r * 0.1, yy - r * 0.3), (x + light * r * 0.2, yy - r * 0.9),
                           (x + r * 0.7 + light * r * 0.1, yy - r * 0.35), (x + light * r * 0.1, yy - r * 0.45)]), I["mid"])
        for j in range(4):
            sx_ = x + g.uniform(-r * 0.7, r * 0.7)
            sy_ = yy - r * (0.7 + 0.25 * g.random())
            svg.p(path([(sx_ - 1.2, sy_ + r * 0.25), (sx_ + g.uniform(-1, 1), sy_ - r * 0.25), (sx_ + 1.2, sy_ + r * 0.25)]),
                  I["flower"] if g.random() < 0.6 else I["lit"])
        x += r * g.uniform(1.4, 1.8)


def reeds(svg, x0, x1, y_at, h, I, seed, light=-1, n=None):
    """Reed bed (ref-4/ref-5): thin tapering stems of uneven height, a lean with the wind, each topped by a buff
    feathery plume (a drooping spindle with a few barbs); blades at the foot. I: blade, blade2, stem, plume, plume2."""
    g = _rng(seed)
    n = n or int((x1 - x0) / 7)
    for i in range(n):
        x = g.uniform(x0, x1)
        y = y_at(x)
        hh = h * g.uniform(0.55, 1.05)
        lean = g.uniform(0.02, 0.14) * hh
        tx, ty = x + lean, y - hh
        sw = max(0.9, hh * 0.012)
        svg.p(f"M{x - sw:.1f},{y:.1f} Q{x + lean * 0.2:.1f},{y - hh * 0.5:.1f} {tx:.1f},{ty:.1f} "
              f"Q{x + lean * 0.2 + sw * 2:.1f},{y - hh * 0.5:.1f} {x + sw:.1f},{y:.1f} Z", I["stem"])
        pl = hh * g.uniform(0.16, 0.24)
        pw = pl * 0.22
        d = 1 if lean >= 0 else -1
        svg.p(smooth_path([(tx - pw * 0.3, ty + 1), (tx - pw, ty - pl * 0.35), (tx + d * pw * 0.6, ty - pl * 0.95),
                           (tx + d * pw * 1.6, ty - pl * 0.5), (tx + pw * 0.4, ty + 1)]), I["plume2"])
        svg.p(smooth_path([(tx - pw * 0.2, ty - pl * 0.1), (tx - pw * 0.6, ty - pl * 0.45), (tx + d * pw * 0.5, ty - pl * 0.9),
                           (tx + d * pw * 1.0, ty - pl * 0.5)]), I["plume"])
        if i % 3 != 2:  # a blade arching off the stem foot (most stems: the stand reads as a clump)
            bl = hh * 0.35
            bd = 1 if g.random() < 0.5 else -1
            svg.p(f"M{x:.1f},{y - bl * 0.15:.1f} Q{x + bd * bl * 0.5:.1f},{y - bl:.1f} {x + bd * bl * 0.8:.1f},{y - bl * 0.6:.1f} "
                  f"Q{x + bd * bl * 0.45:.1f},{y - bl * 0.8:.1f} {x:.1f},{y:.1f} Z", I["blade"] if i % 4 else I["blade2"])


def susuki(svg, x, y, h, I, seed, light=-1, n=9):
    """Japanese silver grass clump: arching filled blades (lit and shade), tall stems with silver-buff plumes split
    into 3-4 drooping fingers. I: blade, blade2, stem, plume, plume2, ground_sh."""
    g = _rng(seed)
    svg.p(smooth_path([(x - h * 0.22, y + 1), (x, y - h * 0.03), (x + h * 0.22, y + 1), (x, y + h * 0.04)]), I["ground_sh"])
    for i in range(2 * n + 4):    # blades: long thin ribbons arching out both ways and bending down at the tips
        d = -1 if i % 2 else 1
        bl = h * g.uniform(0.35, 0.62)
        bx = x + g.uniform(-h * 0.05, h * 0.05)
        wd = max(1.1, h * 0.011)
        svg.p(f"M{bx - wd:.1f},{y:.1f} Q{bx + d * bl * 0.2:.1f},{y - bl * 1.05:.1f} {bx + d * bl * 0.62:.1f},{y - bl * 0.62:.1f} "
              f"Q{bx + d * bl * 0.22 + d * wd:.1f},{y - bl * 0.9:.1f} {bx + wd:.1f},{y:.1f} Z", I["blade"] if (d * light > 0) == (i % 3 != 0) else I["blade2"])
    for i in range(n):
        a = g.uniform(-0.35, 0.45)
        hh = h * g.uniform(0.7, 1.05)
        tx, ty = x + math.sin(a) * hh, y - math.cos(a) * hh
        sw = max(0.9, h * 0.008)
        svg.p(f"M{x - sw:.1f},{y:.1f} Q{x + math.sin(a) * hh * 0.3:.1f},{y - hh * 0.6:.1f} {tx:.1f},{ty:.1f} "
              f"Q{x + math.sin(a) * hh * 0.3 + sw * 2:.1f},{y - hh * 0.6:.1f} {x + sw:.1f},{y:.1f} Z", I["stem"])
        side = 1 if a >= 0 else -1
        k = h / 100.0
        # the plume (ref-4): a slender buff tuft drooping off the tip, a silver highlight down its sun side, and
        # fine barbs combed out along both edges (feathery, never a smooth pill)
        pl = (22 + 6 * g.random()) * k
        pw = 1.5 * k
        ex, ey = tx + side * pl * 0.42, ty + pl * 0.85
        cx_, cy_ = tx + side * pl * 0.5, ty - pl * 0.02
        ctr, nrm = [], []
        for j in range(8):
            t = j / 7
            px = (1 - t) ** 2 * tx + 2 * t * (1 - t) * cx_ + t * t * ex
            py = (1 - t) ** 2 * ty + 2 * t * (1 - t) * cy_ + t * t * ey
            dx = 2 * (1 - t) * (cx_ - tx) + 2 * t * (ex - cx_)
            dy = 2 * (1 - t) * (cy_ - ty) + 2 * t * (ey - cy_)
            ln = math.hypot(dx, dy) or 1
            ctr.append((px, py, pw * (0.5 + 1.3 * math.sin(math.pi * min(1, t ** 0.8)) + 0.3 * t)))
            nrm.append((-dy / ln, dx / ln))
        left = [(px + nx * w_, py + ny * w_) for (px, py, w_), (nx, ny) in zip(ctr, nrm)]
        right = [(px - nx * w_, py - ny * w_) for (px, py, w_), (nx, ny) in zip(ctr, nrm)]
        svg.p(smooth_path(left + right[::-1]), I["plume2"])
        hl = [(px + nx * w_ * 0.6, py + ny * w_ * 0.6) for (px, py, w_), (nx, ny) in zip(ctr[1:-1], nrm[1:-1])]
        hr = [(px - nx * w_ * 0.1, py - ny * w_ * 0.1) for (px, py, w_), (nx, ny) in zip(ctr[1:-1], nrm[1:-1])]
        svg.p(smooth_path(hl + hr[::-1]), I["plume"])
        for j in range(2, 8):     # barbs combed out along both edges
            (px, py, w_), (nx, ny) = ctr[j], nrm[j]
            sg = 1 if j % 2 else -1
            bx_, by_ = px + sg * nx * w_, py + sg * ny * w_
            svg.p(path([(bx_ - nx * 0.3, by_ - ny * 0.3), (bx_ + sg * nx * pw * 1.6 + (ex - tx) / pl * pw * 1.5,
                                                         by_ + sg * ny * pw * 1.6 + pw * 1.4), (bx_ + (ex - tx) / pl * pw * 2, by_ + pw * 1.2)]),
                  I["plume2"])


# ------------------------------------------------------------------ stone, shrine, boats, houses
def lantern(svg, x, y, h, I, seed, light=-1, lit=False):
    """Kasuga-style ishi-doro: hexagonal base, round post, platform, fire box with a window, kasa roof with curled
    corners and the hoju jewel; each part a lit and a shade plane. I: lit, mid, shade, deep, moss, fire, ground_sh."""
    k = h / 120.0
    svg.p(smooth_path([(x - 34 * k, y + 2), (x, y - 3 * k), (x + 36 * k, y + 2), (x, y + 5 * k)]), I["ground_sh"])

    def block(y0, y1, w0, w1, top=None):
        svg.p(path([(x - w0, y1), (x - w1, y0), (x + w1, y0), (x + w0, y1)]), I["mid"])
        sh = [(x + light * -0.05 * w1, y0), (x - light * w1, y0), (x - light * w0, y1), (x - light * -0.05 * w0, y1)]
        svg.p(path(sh), I["shade"])
        if top:
            svg.p(path([(x - w1, y0), (x - w1 * 0.8, y0 - top), (x + w1 * 0.8, y0 - top), (x + w1, y0)]), I["lit"])
    block(y - 8 * k, y, 24 * k, 20 * k, top=3 * k)             # base
    block(y - 50 * k, y - 11 * k, 7.5 * k, 6.5 * k)            # post
    svg.p(path([(x - 9 * k, y - 30 * k), (x + 9 * k, y - 30 * k), (x + 9 * k, y - 27 * k), (x - 9 * k, y - 27 * k)]), I["deep"])  # ring
    block(y - 60 * k, y - 50 * k, 20 * k, 15 * k, top=2.5 * k)  # platform
    block(y - 88 * k, y - 60 * k, 14 * k, 14 * k)              # fire box
    svg.p(path([(x - 6 * k, y - 82 * k), (x + 6 * k, y - 82 * k), (x + 6 * k, y - 66 * k), (x - 6 * k, y - 66 * k)]),
          I["fire"] if lit else I["deep"])
    # kasa: sweeping roof with curled-up corners, lit slope and shade slope
    rw, ry0, ry1 = 36 * k, y - 89 * k, y - 112 * k
    svg.p(f"M{x - rw:.1f},{ry0 - 5 * k:.1f} Q{x - rw * 0.55:.1f},{ry0:.1f} {x - rw * 0.2:.1f},{ry1 + 6 * k:.1f} L{x:.1f},{ry1:.1f} "
          f"L{x + rw * 0.2:.1f},{ry1 + 6 * k:.1f} Q{x + rw * 0.55:.1f},{ry0:.1f} {x + rw:.1f},{ry0 - 5 * k:.1f} "
          f"L{x + rw * 0.9:.1f},{ry0 + 2 * k:.1f} L{x - rw * 0.9:.1f},{ry0 + 2 * k:.1f} Z", I["mid"])
    s = -light
    svg.p(f"M{x:.1f},{ry1:.1f} L{x + s * rw * 0.2:.1f},{ry1 + 6 * k:.1f} Q{x + s * rw * 0.55:.1f},{ry0:.1f} "
          f"{x + s * rw:.1f},{ry0 - 5 * k:.1f} L{x + s * rw * 0.9:.1f},{ry0 + 2 * k:.1f} L{x:.1f},{ry0 + 2 * k:.1f} Z", I["shade"])
    svg.p(path([(x - rw * 0.9, ry0 + 2 * k), (x + rw * 0.9, ry0 + 2 * k), (x + rw * 0.8, ry0 + 4.5 * k), (x - rw * 0.8, ry0 + 4.5 * k)]),
          I["deep"])
    svg.p(_lobe(x - light * -2 * k, ry0 - 3 * k, 5 * k, 1.8 * k, _rng(seed), n=6), I["moss"])
    svg.p(smooth_path([(x - 5 * k, ry1 + 1), (x - 4 * k, ry1 - 5 * k), (x, ry1 - 10 * k), (x + 4 * k, ry1 - 5 * k), (x + 5 * k, ry1 + 1)]),
          I["mid"])
    svg.p(path([(x + light * -1 * k, ry1 - 9 * k), (x + light * -4.5 * k, ry1 - 4 * k), (x + light * -4 * k, ry1)]), I["shade"])
    return (x, y - 74 * k)


def pagoda(svg, x, y, h, I, seed, light=-1, lit_rings=None):
    """Chureito pagoda (five storeys, vermilion): each storey a recessed vermilion bay (lit and shade halves, a dark
    door slot and white lattice lines), a thin railing, and a wide grey-tiled eave with upturned corners and a
    shadow under it; storeys shrink upward; the sorin spire with rings. I: verm, verm2, roof, roof2, roof_lit,
    dark, white, gold."""
    k = h / 100.0
    ys = y
    for i in range(5):
        bw = (12.5 - i * 1.3) * k
        bh = (9.2 - i * 0.5) * k
        ew = bw + 8.5 * k
        # bay
        svg.p(path([(x - bw, ys), (x - bw, ys - bh), (x + bw, ys - bh), (x + bw, ys)]), I["verm"])
        sh = -light
        svg.p(path([(x, ys), (x, ys - bh), (x + sh * bw, ys - bh), (x + sh * bw, ys)]), I["verm2"])
        svg.p(path([(x - bw * 0.22, ys), (x - bw * 0.22, ys - bh * 0.7), (x + bw * 0.22, ys - bh * 0.7), (x + bw * 0.22, ys)]), I["dark"])
        svg.p(path([(x - bw * 1.05, ys - bh * 0.32), (x + bw * 1.05, ys - bh * 0.32), (x + bw * 1.05, ys - bh * 0.22),
                    (x - bw * 1.05, ys - bh * 0.22)]), I["white"])
        # eave: shadow band, then the tiled roof with upturned ends (lit slope toward the sun)
        ey = ys - bh
        svg.p(path([(x - bw * 1.1, ey + 1.6 * k), (x + bw * 1.1, ey + 1.6 * k), (x + bw * 1.1, ey), (x - bw * 1.1, ey)]), I["dark"])
        ry = ey - 4.2 * k
        svg.p(f"M{x - ew:.1f},{ry - 1.8 * k:.1f} Q{x - ew * 0.8:.1f},{ey + 0.3 * k:.1f} {x - ew * 0.45:.1f},{ey:.1f} "
              f"L{x + ew * 0.45:.1f},{ey:.1f} Q{x + ew * 0.8:.1f},{ey + 0.3 * k:.1f} {x + ew:.1f},{ry - 1.8 * k:.1f} "
              f"L{x + bw * 0.7:.1f},{ry:.1f} L{x - bw * 0.7:.1f},{ry:.1f} Z", I["roof"])
        svg.p(f"M{x + light * ew:.1f},{ry - 1.8 * k:.1f} L{x + light * bw * 0.7:.1f},{ry:.1f} L{x:.1f},{ry:.1f} L{x:.1f},{ey - 1.5 * k:.1f} "
              f"L{x + light * ew * 0.6:.1f},{ey - 0.8 * k:.1f} Z", I["roof_lit"])
        svg.p(path([(x - ew * 0.45, ey), (x + ew * 0.45, ey), (x + ew * 0.42, ey - 1.0 * k), (x - ew * 0.42, ey - 1.0 * k)]), I["roof2"])
        ys = ry
    # sorin: dark mast with rings and a gold top
    svg.p(path([(x - 1.1 * k, ys), (x - 0.6 * k, ys - 27 * k), (x + 0.6 * k, ys - 27 * k), (x + 1.1 * k, ys)]), I["dark"])
    for j in range(7):
        ry_ = ys - 5 * k - j * 2.9 * k
        svg.p(path([(x - 2.4 * k, ry_), (x + 2.4 * k, ry_), (x + 2.0 * k, ry_ - 1.1 * k), (x - 2.0 * k, ry_ - 1.1 * k)]), I["gold"])
    return ys


def torii(svg, x, y, h, I, light=-1):
    """Vermilion torii: two slightly leaning round pillars (lit and shade halves) on black kamaki caps, the nuki tie
    beam projecting past the pillars, the gakuzuka strut, and the black kasagi over the vermilion shimaki with
    upturned ends. I: verm, verm2, dark, dark2."""
    k = h / 100.0
    half = 34 * k
    pw = 4.2 * k
    for sg in (-1, 1):
        bx = x + sg * half
        tx = x + sg * (half - 2.2 * k)
        svg.p(path([(bx - pw, y), (tx - pw * 0.85, y - 84 * k), (tx + pw * 0.85, y - 84 * k), (bx + pw, y)]), I["verm"])
        sx = -light
        svg.p(path([(bx + sx * pw * 0.05, y), (tx, y - 84 * k), (tx + sx * pw * 0.85, y - 84 * k), (bx + sx * pw, y)]), I["verm2"])
        svg.p(path([(bx - pw * 1.25, y + 0.5), (bx - pw * 1.15, y - 8 * k), (bx + pw * 1.15, y - 8 * k), (bx + pw * 1.25, y + 0.5)]), I["dark"])
    # nuki
    ny = y - 66 * k
    svg.p(path([(x - half - 9 * k, ny), (x + half + 9 * k, ny), (x + half + 9 * k, ny + 4.5 * k), (x - half - 9 * k, ny + 4.5 * k)]), I["verm"])
    svg.p(path([(x - half - 9 * k, ny + 3 * k), (x + half + 9 * k, ny + 3 * k), (x + half + 9 * k, ny + 4.5 * k), (x - half - 9 * k, ny + 4.5 * k)]), I["verm2"])
    # gakuzuka
    svg.p(path([(x - 3 * k, ny), (x - 3 * k, ny - 10 * k), (x + 3 * k, ny - 10 * k), (x + 3 * k, ny)]), I["verm2"])
    # shimaki (vermilion) and kasagi (black) with upturned ends
    sy = ny - 10 * k
    L = half + 16 * k
    svg.p(f"M{x - L:.1f},{sy - 6 * k:.1f} Q{x:.1f},{sy + 1 * k:.1f} {x + L:.1f},{sy - 6 * k:.1f} L{x + L - 3 * k:.1f},{sy:.1f} "
          f"Q{x:.1f},{sy + 5 * k:.1f} {x - L + 3 * k:.1f},{sy:.1f} Z", I["verm"])
    svg.p(f"M{x - L - 4 * k:.1f},{sy - 13 * k:.1f} Q{x:.1f},{sy - 5 * k:.1f} {x + L + 4 * k:.1f},{sy - 13 * k:.1f} "
          f"L{x + L:.1f},{sy - 5.5 * k:.1f} Q{x:.1f},{sy + 0.5 * k:.1f} {x - L:.1f},{sy - 5.5 * k:.1f} Z", I["dark"])
    svg.p(f"M{x - L - 4 * k:.1f},{sy - 13 * k:.1f} Q{x:.1f},{sy - 5 * k:.1f} {x + L + 4 * k:.1f},{sy - 13 * k:.1f} "
          f"L{x + L + 2 * k:.1f},{sy - 11 * k:.1f} Q{x:.1f},{sy - 3.2 * k:.1f} {x - L - 2 * k:.1f},{sy - 11 * k:.1f} Z", I["dark2"])


def rowboat(svg, x, y, L, I, seed, flip=1):
    """Wooden rowboat of the lake's boat hire: a hull with a lit gunwale strip and shaded side, two thwarts, oars
    dipping into the water and an oarsman in a hat. I: hull, hull2, gunwale, man, hat, oar."""
    k = L / 40.0
    svg.p(path([(x - L / 2, y - 6 * k), (x + L / 2, y - 7 * k), (x + L * 0.42, y), (x - L * 0.44, y)]), I["hull2"])
    svg.p(path([(x - L / 2, y - 6 * k), (x + L / 2, y - 7 * k), (x + L * 0.47, y - 4.6 * k), (x - L * 0.47, y - 3.8 * k)]), I["hull"])
    svg.p(path([(x - L / 2, y - 6 * k), (x + L / 2, y - 7 * k), (x + L * 0.49, y - 6 * k), (x - L * 0.49, y - 5.1 * k)]), I["gunwale"])
    # oarsman
    mx = x - flip * L * 0.05
    svg.p(path([(mx - 3.2 * k, y - 6 * k), (mx - 2.5 * k, y - 15 * k), (mx + 2.5 * k, y - 15 * k), (mx + 3.2 * k, y - 6 * k)]), I["man"])
    svg.p(_lobe(mx, y - 17 * k, 2.2 * k, 2.2 * k, _rng(seed), n=7, jit=0.05), I["man"])
    svg.p(path([(mx - 4.4 * k, y - 18.3 * k), (mx, y - 21.5 * k), (mx + 4.4 * k, y - 18.3 * k)]), I["hat"])
    for sg in (-1, 1):
        ox = mx + sg * 2 * k
        svg.p(path([(ox, y - 11 * k), (ox + flip * L * 0.55, y + 1.5 * k), (ox + flip * L * 0.55 + 1.2, y + 1.5 * k),
                    (ox + 1.2, y - 11 * k)]), I["oar"])


def angler_boat(svg, x, y, L, I, seed, flip=1):
    """g-details-b c4 (audit: the two rowboats were the same boat and boatman copied at two sizes): a second boat
    type, drifting with its oars shipped: a squarer flat-bottomed punt seen more end-on (short and deep), a seated
    figure with a sun hat at the stern and a second, smaller hatless figure at the bow; inks as rowboat."""
    k = L / 40.0
    f = flip
    svg.p(path([(x - L / 2, y - 8 * k), (x + L / 2, y - 9 * k), (x + L * 0.46, y), (x - L * 0.4, y)]), I["hull2"])
    svg.p(path([(x - L / 2, y - 8 * k), (x + L / 2, y - 9 * k), (x + L * 0.48, y - 6.5 * k), (x - L * 0.46, y - 5.6 * k)]), I["hull"])
    svg.p(path([(x - L / 2, y - 8 * k), (x + L / 2, y - 9 * k), (x + L * 0.5, y - 8 * k), (x - L * 0.5, y - 7.1 * k)]), I["gunwale"])
    # shipped oars lying along the gunwale
    svg.p(path([(x - L * 0.38, y - 9.4 * k), (x + L * 0.42, y - 10.4 * k), (x + L * 0.42, y - 9.2 * k), (x - L * 0.38, y - 8.4 * k)]), I["oar"])
    # stern figure, seated, broad sun hat
    sx_ = x - f * L * 0.22
    svg.p(path([(sx_ - 3.6 * k, y - 8 * k), (sx_ - 2.6 * k, y - 16 * k), (sx_ + 2.6 * k, y - 16 * k), (sx_ + 3.6 * k, y - 8 * k)]), I["man"])
    svg.p(_lobe(sx_, y - 18 * k, 2.3 * k, 2.3 * k, _rng(seed), n=7, jit=0.05), I["man"])
    svg.p(path([(sx_ - 5.4 * k, y - 18.6 * k), (sx_ - 2.4 * k, y - 21 * k), (sx_ + 2.4 * k, y - 21 * k), (sx_ + 5.4 * k, y - 18.6 * k)]), I["hat"])
    # bow figure, smaller, bare head, leaning forward
    bx_ = x + f * L * 0.24
    svg.p(path([(bx_ - 2.8 * k, y - 9 * k), (bx_ - 1.2 * k + f * 1.2 * k, y - 14.5 * k), (bx_ + 2.2 * k + f * 1.2 * k, y - 14.5 * k),
                (bx_ + 2.8 * k, y - 9 * k)]), I["man"])
    svg.p(_lobe(bx_ + f * 1.6 * k, y - 16.4 * k, 1.9 * k, 1.9 * k, _rng(seed + 1), n=7, jit=0.05), I["man"])


def swan_boat(svg, x, y, L, I, flip=1):
    """Kawaguchiko's white swan pedal boat: a round white hull-body, a raised folded wing with a shaded underside,
    an S-neck and head with an orange bill. I: white, white2, shade, bill, dark."""
    k = L / 40.0
    f = flip
    svg.p(smooth_path([(x - f * L * 0.5, y - 4 * k), (x - f * L * 0.3, y - 14 * k), (x + f * L * 0.25, y - 15 * k),
                       (x + f * L * 0.45, y - 6 * k), (x + f * L * 0.3, y), (x - f * L * 0.4, y)]), I["white2"])
    svg.p(smooth_path([(x - f * L * 0.48, y - 6 * k), (x - f * L * 0.3, y - 15 * k), (x + f * L * 0.15, y - 16 * k),
                       (x + f * L * 0.28, y - 9 * k), (x - f * L * 0.2, y - 6 * k)]), I["white"])
    svg.p(path([(x - f * L * 0.2, y - 6 * k), (x + f * L * 0.28, y - 9 * k), (x + f * L * 0.38, y - 3 * k), (x - f * L * 0.3, y - 2.5 * k)]),
          I["shade"])
    nx = x + f * L * 0.32
    svg.p(f"M{nx - f * 2.5 * k:.1f},{y - 8 * k:.1f} Q{nx + f * 6 * k:.1f},{y - 18 * k:.1f} {nx:.1f},{y - 26 * k:.1f} "
          f"Q{nx - f * 1 * k:.1f},{y - 31 * k:.1f} {nx + f * 4 * k:.1f},{y - 31 * k:.1f} L{nx + f * 4.5 * k:.1f},{y - 27.5 * k:.1f} "
          f"Q{nx + f * 2 * k:.1f},{y - 27 * k:.1f} {nx + f * 3.5 * k:.1f},{y - 24 * k:.1f} Q{nx + f * 9 * k:.1f},{y - 16 * k:.1f} "
          f"{nx + f * 2.5 * k:.1f},{y - 7 * k:.1f} Z", I["white"])
    svg.p(path([(nx + f * 4 * k, y - 31 * k), (nx + f * 8.5 * k, y - 29.2 * k), (nx + f * 4.5 * k, y - 27.5 * k)]), I["bill"])
    svg.p(path([(nx + f * 2 * k, y - 30 * k), (nx + f * 3.4 * k, y - 30 * k), (nx + f * 3.4 * k, y - 28.8 * k), (nx + f * 2 * k, y - 28.8 * k)]), I["dark"])


def house_jp(svg, x, y, w, I, seed, light=-1, ryokan=False, lights=None, night=False, wins=None):
    """Kawaguchiko lakeside house or ryokan in three-quarter view: pale plaster walls (lit front, shaded side), dark
    timber band and windows, a grey kawara hip roof with a dark ridge, deep eaves and their shadow. The roof's lit
    slope faces the sun. I: wall, wall2, timber, roof, roof2, roof_lit, ridge, win, lamp."""
    g = _rng(seed)
    h = w * (0.55 if not ryokan else 0.8)
    d = w * 0.38                     # side depth (shown on the off-sun side)
    sd = -light
    fx0, fx1 = (x - w / 2, x + w / 2)
    # side wall
    sx0 = fx1 if sd > 0 else fx0
    svg.p(path([(sx0, y), (sx0 + sd * d, y - d * 0.32), (sx0 + sd * d, y - h - d * 0.32), (sx0, y - h)]), I["wall2"])
    svg.p(path([(fx0, y), (fx0, y - h), (fx1, y - h), (fx1, y)]), I["wall"])
    # timber band + windows
    svg.p(path([(fx0, y - h * 0.5), (fx1, y - h * 0.5), (fx1, y - h * 0.44), (fx0, y - h * 0.44)]), I["timber"])
    rows = [0.25, 0.72] if ryokan else [0.72]
    for r in rows:
        nwin = max(2, int(w / 9))
        for q in range(nwin):
            wx = fx0 + w * (q + 0.5) / nwin - w * 0.06
            wy = y - h * r - h * 0.1
            lit = night and g.random() < 0.6
            svg.p(path([(wx, wy), (wx + w * 0.12, wy), (wx + w * 0.12, wy + h * 0.16), (wx, wy + h * 0.16)]),
                  I["lamp"] if lit else I["win"])
            if lit and lights is not None:
                lights.append((wx + w * 0.06, wy + h * 0.08))
            if wins is not None:      # (fuji rebuild) every window, for a separate night-lights mark
                wins.append((wx, wy, w * 0.12, h * 0.16))
    # hip roof: eaves overhang, lit and shade slopes, ridge
    ov = w * 0.12
    ry = y - h
    rt = ry - w * 0.3
    rl, rr = fx0 - ov, fx1 + ov + (sd > 0) * d * 0.9
    if sd < 0:
        rl -= d * 0.9
    svg.p(path([(rl, ry + ov * 0.25), (rr, ry + ov * 0.25), (rr - ov * 0.4, ry + ov * 0.6), (rl + ov * 0.4, ry + ov * 0.6)]), I["roof2"])
    ridge0, ridge1 = rl + w * 0.36, rr - w * 0.36
    svg.p(path([(rl, ry + ov * 0.25), (ridge0, rt), (ridge1, rt), (rr, ry + ov * 0.25)]), I["roof"])
    if light < 0:
        svg.p(path([(rl, ry + ov * 0.25), (ridge0, rt), (ridge0 + w * 0.08, rt + w * 0.05), (rl + w * 0.2, ry + ov * 0.25)]), I["roof_lit"])
    else:
        svg.p(path([(rr, ry + ov * 0.25), (ridge1, rt), (ridge1 - w * 0.08, rt + w * 0.05), (rr - w * 0.2, ry + ov * 0.25)]), I["roof_lit"])
    svg.p(path([(ridge0 - 1, rt - 1.2), (ridge1 + 1, rt - 1.2), (ridge1 + 1, rt + 0.8), (ridge0 - 1, rt + 0.8)]), I["ridge"])
    # tile courses on the front slope (two lines)
    for t in (0.4, 0.75):
        yy = rt + (ry - rt) * t
        svg.p(path([(rl + (ridge0 - rl) * (1 - t) + 1, yy), (rr - (rr - ridge1) * (1 - t) - 1, yy),
                    (rr - (rr - ridge1) * (1 - t) - 1, yy + 0.9), (rl + (ridge0 - rl) * (1 - t) + 1, yy + 0.9)]), I["roof2"])
    return rt


def revetment(svg, pts, I, seed, light=-1, size=(7, 12)):
    """Stone revetment along the water (the promenade's edge): a row of rounded set stones of uneven width along
    `pts` (polyline), each with a lit top cap and a dark joint; a wet dark strip below. I: lit, mid, shade, deep, wet."""
    g = _rng(seed)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        L = math.hypot(bx - ax, by - ay)
        t = 0.0
        while t < L:
            sw = g.uniform(*size) * (1 + 0.6 * (ay - pts[0][1]) / 200)
            u0, u1 = t / L, min(1.0, (t + sw) / L)
            x0, y0 = ax + (bx - ax) * u0, ay + (by - ay) * u0
            x1, y1 = ax + (bx - ax) * u1, ay + (by - ay) * u1
            hh = sw * g.uniform(0.45, 0.6)
            svg.p(path([(x0, y0 + 2), (x1, y1 + 2), (x1, y1 + hh * 0.5 + 2), (x0, y0 + hh * 0.5 + 2)]), I["wet"])
            svg.p(smooth_path([(x0 + 0.6, y0), (x0 + 0.3, y0 - hh * 0.7), (x0 + sw * 0.5, y0 - hh), (x1 - 0.3, y1 - hh * 0.7),
                               (x1 - 0.6, y1 + 1.2), (x0 + sw * 0.5, y0 + 1.6)]), I["mid"])
            svg.p(smooth_path([(x0 + sw * 0.15, y0 - hh * 0.6), (x0 + sw * 0.5, y0 - hh * 0.95), (x1 - sw * 0.15, y1 - hh * 0.6),
                               (x0 + sw * 0.5, y0 - hh * 0.55)]), I["lit"])
            svg.p(path([(x1 - 0.9, y1 - hh * 0.6), (x1 + 0.6, y1 - hh * 0.6), (x1 + 0.6, y1 + 1), (x1 - 0.9, y1 + 1)]), I["deep"])
            t += sw
