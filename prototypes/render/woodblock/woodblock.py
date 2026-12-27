"""Shin-hanga woodblock renderer: shared library.

Everything is drawn in the app's 1600x900 design frame (the same frame as the
401-sample ridges in extension/data/mountains/<id>.json) and mapped to the output
with one affine view (scale + offset), supersampled and downsampled with LANCZOS.

Blocks:
  - fill(mask, colour)            flat colour block
  - bokashi(mask, c0, y0, c1, y1) graded wipe of colour between two frame rows
  - keyline(points, colour, w)    carved key block line, width varies along its length
Blocks are slightly mis-registered against the key block (`reg` offset), as prints are.
"""
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
NIGHT = "/Users/fmava/overnight-runs/summit/nights/2026-12-27-pm/renders/f-woodblock"  # c13: the PM session (the morning folder is the user's open page)


def load_peak(pid):
    with open(os.path.join(REPO, "extension", "data", "mountains", f"{pid}.json")) as f:
        return json.load(f)


def ridge_pts(ridge):
    return [(i * 4.0, float(y)) for i, y in enumerate(ridge)]


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float32) / 255.0


def mix(a, b, t):
    return hexc(a) * (1 - t) + hexc(b) * t if isinstance(a, str) else a * (1 - t) + b * t


class View:
    """Maps frame coords to a supersampled canvas.

    out_w, out_h: final pixel size; fx0, fy0, fw: frame window (left, top, width).
    """

    def __init__(self, out_w, out_h, fx0, fy0, fw, ss=3, seed=7):
        self.out_w, self.out_h, self.ss = out_w, out_h, ss
        self.W, self.H = out_w * ss, out_h * ss
        self.s = self.W / fw
        self.fx0, self.fy0 = fx0, fy0
        self.img = np.zeros((self.H, self.W, 3), dtype=np.float32)
        self.rng = np.random.default_rng(seed)
        # frame-y of every canvas row (for bokashi)
        self.rows_fy = self.fy0 + (np.arange(self.H, dtype=np.float32) + 0.5) / self.s
        self.cols_fx = self.fx0 + (np.arange(self.W, dtype=np.float32) + 0.5) / self.s

    # --- geometry -------------------------------------------------------
    def P(self, pts, dx=0.0, dy=0.0):
        s = self.s
        return [((x - self.fx0 + dx) * s, (y - self.fy0 + dy) * s) for x, y in pts]

    def _pil_to_M(self, m):
        bb = m.getbbox()
        if bb is None:
            return M(np.zeros((0, 0), np.float32), 0, 0, self.H, self.W)
        a = np.asarray(m.crop(bb), dtype=np.float32) / 255.0
        return M(a, bb[1], bb[0], self.H, self.W)

    def mask(self, polys, dx=0.0, dy=0.0):
        m = Image.new("L", (self.W, self.H), 0)
        d = ImageDraw.Draw(m)
        for poly in polys:
            d.polygon(self.P(poly, dx, dy), fill=255)
        return self._pil_to_M(m)

    def ellipse_mask(self, ells, dx=0.0, dy=0.0):
        m = Image.new("L", (self.W, self.H), 0)
        d = ImageDraw.Draw(m)
        s = self.s
        for cx, cy, rx, ry in ells:
            x0, y0 = (cx - rx - self.fx0 + dx) * s, (cy - ry - self.fy0 + dy) * s
            x1, y1 = (cx + rx - self.fx0 + dx) * s, (cy + ry - self.fy0 + dy) * s
            d.ellipse([x0, y0, x1, y1], fill=255)
        return self._pil_to_M(m)

    # --- blocks -----------------------------------------------------------
    def _ab(self, m, alpha):
        if isinstance(m, M):
            return m.a * alpha, m.sl()
        m = np.broadcast_to(m, (self.H, self.W))
        return m * alpha, (slice(0, self.H), slice(0, self.W))

    def _comp(self, a, sl, col):
        if a.size == 0:
            return
        a = a[..., None]
        reg = self.img[sl]
        reg *= (1 - a)
        reg += a * col

    def fill(self, m, col, alpha=1.0):
        c = hexc(col) if isinstance(col, str) else col
        a, sl = self._ab(m, alpha)
        self._comp(a, sl, c)

    def bokashi(self, m, c0, y0, c1, y1, gamma=1.0, alpha=1.0):
        """Vertical graded wipe: colour c0 at frame row y0 to c1 at frame row y1."""
        a0 = hexc(c0) if isinstance(c0, str) else c0
        a1 = hexc(c1) if isinstance(c1, str) else c1
        a, sl = self._ab(m, alpha)
        t = np.clip((self.rows_fy[sl[0]] - y0) / (y1 - y0), 0, 1) ** gamma
        t = t * t * (3 - 2 * t)  # smoothstep: soft wipe ends like a wiped block
        colrow = a0[None, :] * (1 - t[:, None]) + a1[None, :] * t[:, None]
        self._comp(a, sl, colrow[:, None, :])

    def hbokashi(self, m, c0, x0, c1, x1, alpha=1.0):
        a0, a1 = hexc(c0), hexc(c1)
        a, sl = self._ab(m, alpha)
        t = np.clip((self.cols_fx[sl[1]] - x0) / (x1 - x0), 0, 1)
        t = t * t * (3 - 2 * t)
        colcol = a0[None, :] * (1 - t[:, None]) + a1[None, :] * t[:, None]
        self._comp(a, sl, colcol[None, :, :])

    def radial(self, m, col, cx, cy, r0, r1, alpha=1.0):
        """Round bokashi (moon glow, sun): a graded wipe around a point."""
        c = hexc(col)
        a, sl = self._ab(m, alpha)
        X = self.cols_fx[sl[1]][None, :]
        Y = self.rows_fy[sl[0]][:, None]
        d = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2)
        t = 1 - np.clip((d - r0) / (r1 - r0), 0, 1)
        t = t * t * (3 - 2 * t)
        self._comp(a * t, sl, c)

    def keyline(self, pts, col, w=1.6, var=0.35, seed=0, closed=False, alpha=1.0, dx=0.0, dy=0.0, many=False):
        """A carved key-block line: width swells and thins slowly along the stroke.
        many=True takes a list of strokes and cuts them all on one block."""
        strokes = pts if many else [pts]
        m = Image.new("L", (self.W, self.H), 0)
        d = ImageDraw.Draw(m)
        for si, spts in enumerate(strokes):
            rng = np.random.default_rng(seed + si * 7919)
            P = self.P(spts, dx, dy)
            if closed:
                P = P + [P[0]]
            ph = rng.uniform(0, 6.28, 3)
            fr = rng.uniform(0.02, 0.09, 3)
            acc = 0.0
            for i in range(len(P) - 1):
                (x0, y0), (x1, y1) = P[i], P[i + 1]
                seg = math.hypot(x1 - x0, y1 - y0)
                k = 1 + var * (math.sin(acc / self.ss * fr[0] + ph[0]) * 0.6 + math.sin(acc / self.ss * fr[1] + ph[1]) * 0.4)
                ww = max(1.0, w * k * self.s)
                d.line([(x0, y0), (x1, y1)], fill=255, width=int(round(ww)))
                r = ww / 2
                d.ellipse([x1 - r, y1 - r, x1 + r, y1 + r], fill=255)
                if i == 0:
                    d.ellipse([x0 - r, y0 - r, x0 + r, y0 + r], fill=255)
                acc += seg
        self.fill(self._pil_to_M(m), col, alpha)

    def dots(self, pts, col, r, alpha=1.0):
        self.fill(self.ellipse_mask([(x, y, r, r) for x, y in pts]), col, alpha)

    # --- finishing ----------------------------------------------------------
    def paper(self, strength=0.010, seed=3):
        """A whisper of washi: very low-frequency, horizontal-fibre tone variation (no speckle)."""
        rng = np.random.default_rng(seed)
        small = rng.random((24, 6)).astype(np.float32)
        im = Image.fromarray((small * 255).astype(np.uint8), "L").resize((self.W, self.H), Image.BICUBIC)
        a = np.asarray(im, dtype=np.float32) / 255.0 - 0.5
        fib = rng.random((self.H // (8 * self.ss) + 2, 3)).astype(np.float32)
        fim = Image.fromarray((fib * 255).astype(np.uint8), "L").resize((self.W, self.H), Image.BICUBIC)
        b = np.asarray(fim, dtype=np.float32) / 255.0 - 0.5
        t = (a * 0.7 + b * 0.5) * strength
        self.img += t[..., None]
        self.img *= (1 + 0.0 * t[..., None])

    def save(self, path):
        arr = np.clip(self.img, 0, 1)
        im = Image.fromarray((arr * 255 + 0.5).astype(np.uint8), "RGB")
        im = im.resize((self.out_w, self.out_h), Image.LANCZOS)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        im.save(path, optimize=True)
        return path


def app_view(seed=7, ss=3):
    # the app crop: 1600x900 frame scaled by 820/900, centred horizontally -> 1280x820
    fw = 1280 / (820 / 900)
    return View(1280, 820, (1600 - fw) / 2, 0, fw, ss=ss, seed=seed)


def wall_view(fx0, fy0, fw, seed=7, ss=2):
    return View(2560, 1600, fx0, fy0, fw, ss=ss, seed=seed)


def scallop(x0, x1, ybase, rng, rmin, rmax, yjit=0.0):
    """A row of rounded tree crowns (deciduous) as ellipses along a base line."""
    ells = []
    x = x0
    while x < x1:
        r = rng.uniform(rmin, rmax)
        yb = ybase(x) if callable(ybase) else ybase
        ells.append((x, yb - r * 0.55 + rng.uniform(-yjit, yjit), r, r * 0.8))
        x += r * rng.uniform(0.9, 1.4)
    return ells


def cloud_shape(cx, cy, w, h, rng, n=6):
    """Yoshida-style cloud: long overlapping lens lobes over a flat, carved base."""
    ells = []
    for i in range(n):
        t = (i + 0.5) / n
        x = cx - w / 2 + t * w + rng.uniform(-w * 0.03, w * 0.03)
        bump = math.sin(t * math.pi) ** 0.7
        r = h * (0.45 + 0.55 * bump) * rng.uniform(0.8, 1.0)
        ells.append((x, cy - r * 0.35, max(r * 1.9, w / n * 0.9), r * 0.85))
    return ells


def cloud_lobes(cx, cy, w, h, rng):
    """Irregular cumulus lobes over a flat base: every call gives a different shape.

    A domed envelope (peak off-centre, random skew), unevenly spaced lobes of varied size,
    a second tier of smaller lobes riding on the first, and small trailing lobes at the ends."""
    lobes = []
    peak = rng.uniform(0.3, 0.7)
    skew = rng.uniform(0.6, 1.6)
    n = int(rng.integers(5, 10))
    ts = np.sort(rng.uniform(0.04, 0.96, n))
    gap = w / n
    # the cloud's body: one long low lens that ties the lobes into a single mass
    lobes.append((cx + rng.uniform(-0.05, 0.05) * w, cy - h * 0.12, w * 0.5, h * rng.uniform(0.3, 0.42), 0))
    for t in ts:
        env = math.exp(-((t - peak) / (0.28 * (skew if t > peak else 1 / skew) + 0.05)) ** 2)
        r = h * (0.28 + 0.72 * env) * rng.uniform(0.6, 1.1)
        x = cx - w / 2 + t * w
        lobes.append((x, cy - r * rng.uniform(0.3, 0.55), max(r * rng.uniform(1.1, 1.8), gap * 0.7), r * 1.05, 0))
    # second tier: smaller lobes on the tallest part, sunk into the first tier
    for _ in range(int(rng.integers(0, 3))):
        t = np.clip(peak + rng.normal(0, 0.1), 0.15, 0.85)
        env = math.exp(-((t - peak) / 0.3) ** 2)
        r = h * env * rng.uniform(0.4, 0.6)
        lobes.append((cx - w / 2 + t * w, cy - h * env * rng.uniform(0.55, 0.75) - r * 0.2, r * rng.uniform(1.3, 1.8), r, 1))
    # trailing low lobes at the ends (the flat streaks Yoshida draws off a cloud's foot)
    for side in (-1, 1):
        if rng.random() < 0.75:
            r = h * rng.uniform(0.14, 0.26)
            lobes.append((cx + side * w * rng.uniform(0.4, 0.5), cy - r * 0.4, r * rng.uniform(2.2, 3.6), r, 0))
    return lobes


def yoshida_cloud(v, cx, cy, w, h, seed, light, shade, mid=None, base_tilt=0.0):
    """A layered shin-hanga cloud printed from three blocks:
    1. the whole mass in the shade colour (bokashi: mid at the top, shade at the flat base);
    2. each lobe's lit face, shrunk and shifted up-left, wiped light -> mid, which leaves a
       shaded crescent under every lobe and between lobes;
    3. small top highlights on the largest lobes in pure light.
    Edges stay crisp; the base is cut flat (optionally tilted)."""
    rng = np.random.default_rng(seed)
    mid = mid if mid is not None else mix(light, shade, 0.45)
    lobes = cloud_lobes(cx, cy, w, h, rng)
    base = (v.rows_fy[:, None] < cy + base_tilt * (v.cols_fx[None, :] - cx) / max(w, 1))
    allm = v.ellipse_mask([(x, y, rx, ry) for x, y, rx, ry, _ in lobes]) * base
    v.bokashi(allm, mid, cy - h * 1.2, shade, cy, gamma=1.2)
    # lit faces: tier-0 first, then the upper tier over them so they overlap like stacked lobes
    for tier in (0, 1):
        lit = []
        for x, y, rx, ry, t in lobes:
            if t != tier:
                continue
            k = rng.uniform(0.72, 0.86)
            lit.append((x - rx * rng.uniform(0.06, 0.16), y - ry * rng.uniform(0.12, 0.24), rx * k, ry * k))
        if lit:
            lm = v.ellipse_mask(lit) * base
            v.bokashi(lm, light, cy - h * 1.1, mid, cy - h * 0.25, gamma=0.8)
    # 3. a thin carved shadow line along the flat base (the key block's cloud foot)
    xs = [x for x, *_ in lobes]
    x0 = min(x - rx * 0.8 for x, y, rx, ry, _ in lobes)
    x1 = max(x + rx * 0.8 for x, y, rx, ry, _ in lobes)
    v.fill(v.mask([[(x0, cy - h * 0.09), (x1, cy - h * 0.09), (x1, cy + 0.5), (x0, cy + 0.5)]]) * allm, shade)


def billow_belt(v, x0, x1, ytop, amp, seed, light, shade, line, ybot, end=90.0, wave=4.0, clip=None, gamma=1.2):
    """c14: a cloud belt lying on a slope (the Kilimanjaro belt, generalised): a billowed top of mixed lobe sizes on
    a rolling base, its ends sloping down to `ybot`, the body filled down to `ybot` so a nearer layer (forest,
    shore) drawn afterwards hides its foot. No flat-bottomed slab, nothing hangs in open sky."""
    br = np.random.default_rng(seed)
    xs = np.arange(x0, x1 + 0.1, 4.0)
    ph = br.uniform(0, 6.28)
    base_y = ytop + wave * np.sin(xs / 310.0 + ph) + 0.75 * wave * np.sin(xs / 113.0 + 2 * ph)
    # ends slope down into the foot (smoothstep), so the belt never ends in a vertical wall
    q = np.clip(np.minimum(xs - x0, x1 - xs) / end, 0, 1)
    q = q * q * (3 - 2 * q)
    base_y = ybot - (ybot - base_y) * q
    ys = base_y.copy()
    x = x0 - br.uniform(0, 60)
    while x < x1:
        cls = br.choice(3, p=[0.45, 0.4, 0.15])
        w = [br.uniform(30, 60), br.uniform(60, 120), br.uniform(120, 200)][cls]
        hgt = min(amp * 2.0, w * br.uniform(0.12, 0.22))
        u = (xs - x) / w
        lift = hgt * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.8 * q ** 0.35
        ys = np.where((u > 0) & (u < 1), np.minimum(ys, base_y - lift), ys)
        x += w * br.uniform(0.45, 0.85)
    top = list(zip(xs, ys))
    m = v.mask([top + [(x1, ybot + 4), (x0, ybot + 4)]])
    if clip is not None:
        m = m * clip
    v.bokashi(m, light, ytop - amp, shade, ybot, gamma=gamma)
    v.keyline(top, line, 0.9, seed=seed + 1, alpha=0.45)
    return top


def flat_bank(v, cx, cy, w, h, seed, light, mid, shade, tiers=3):
    """Yoshida's flat-bottomed layered cloud (c7; same as everest.flat_bank): stacked low slabs with a cut-flat
    base, lumpy tops and rounded ends, upper tiers shorter; light -> mid wipe, a shade slip under each tier."""
    rng = np.random.default_rng(seed)
    base = cy
    polys = []
    for k in range(tiers):
        tw = w * (1.0 - 0.3 * k) * rng.uniform(0.9, 1.05)
        th = h * (0.55 - 0.12 * k) * rng.uniform(0.85, 1.1)
        x0 = cx - tw / 2 + rng.uniform(-0.12, 0.12) * w * k
        ph, f = rng.uniform(0, 6.28), rng.uniform(2.2, 3.4)
        top = []
        for t in np.linspace(0, 1, 60):
            end = math.sin(math.pi * t) ** 0.45
            wave = 1 + 0.22 * math.sin(2 * math.pi * f * t + ph) + 0.08 * math.sin(2 * math.pi * 2.7 * f * t)
            top.append((x0 + tw * t, base - th * end * wave))
        polys.append((top + [(x0 + tw, base), (x0, base)], base, th))
        base = base - th * 0.62
    for k, (poly, b, th) in enumerate(polys):
        m = v.mask([poly])
        v.bokashi(m, light, b - th, mid, b, gamma=0.9)
        if k + 1 < len(polys):
            nb = polys[k + 1]
            xs_ = [q[0] for q in nb[0]]
            v.fill(m * v.mask([[(min(xs_) + 6, nb[1] - 1), (max(xs_) - 6, nb[1] - 1), (max(xs_) - 14, nb[1] + th * 0.22),
                                (min(xs_) + 14, nb[1] + th * 0.22)]]), shade, alpha=0.45)
    poly0, b0, th0 = polys[0]
    xs_ = [q[0] for q in poly0]
    v.fill(v.mask([poly0]) * v.mask([[(min(xs_), b0 - th0 * 0.12), (max(xs_), b0 - th0 * 0.12), (max(xs_), b0 + 1),
                                       (min(xs_), b0 + 1)]]), shade, alpha=0.7)


def night_sky(v, top, mid, low, y_top, y_mid, y_low):
    """c10 designed night sky (blind reviews: nights read as the day darkened): a three-stop wipe, deep indigo at
    the top through a violet-blue middle to a pale moon-haze band at the horizon, not one dark-to-blue ramp."""
    full = np.ones((v.H, v.W), dtype=np.float32)
    v.bokashi(full, top, y_top, mid, y_mid, gamma=0.9)
    v.bokashi(full * (v.rows_fy[:, None] > y_mid), mid, y_mid, low, y_low, gamma=1.0)


def moon_path(v, mx, y0, y1, w0, w1, col, seed=0, alpha=0.75, clip=None):
    """c10 moon glitter (blind reviews marked down a ladder of separate bars): one continuous tapering path of many
    short broken dashes, rows a hair apart so they touch, widening and thinning toward the viewer.
    (clip is accepted for older calls and unused.)"""
    rng = np.random.default_rng(seed)
    # (a faint wedge under the dashes was tried: it read as a hard translucent trapezoid; left out)
    strokes = []
    y = y0 + 1.0
    while y < y1:
        t = (y - y0) / (y1 - y0)
        w = w0 + (w1 - w0) * t
        for _ in range(1 + int(rng.random() < 0.6)):
            if rng.random() < 0.12 + 0.35 * t:  # breaks grow toward the viewer
                continue
            c = mx + rng.normal(0, 0.3) * w
            L = w * rng.uniform(0.35, 0.9) * (1 - 0.4 * abs(c - mx) / max(w, 1))
            strokes.append([(c - L / 2, y), (c + L / 2, y + rng.uniform(-0.3, 0.3))])
        y += 2.4 + 4.0 * t
    if strokes:
        v.keyline(strokes, col, 1.3, var=0.4, seed=seed + 1, many=True, alpha=alpha)


def moon_column(v, mx, y0, y1, w0, w1, col, seed=0, alpha=0.6, core=None, fine=False):
    """c11 moon glitter: dashes still read as a stacked ladder at app size, so print ONE continuous tapering shape
    (narrow at the shore, wide toward the viewer) whose edges step in and out row by row, with a few thin
    irregular water-line breaks, a brighter narrow core, and a scatter of flecks only along its broken edges."""
    rng = np.random.default_rng(seed)
    rows = []
    y = y0
    while y < y1:
        t = (y - y0) / (y1 - y0)
        h = 3.0 + 7.0 * t * rng.uniform(0.7, 1.3)
        if fine:  # c11 Denali: tall rows with a wide bright core read as stacked slabs at 2x; finer rows
            h = 2.0 + 0.5 * (h - 3.0)
        w = w0 + (w1 - w0) * t ** 0.9
        c = mx + rng.normal(0, 0.06) * w
        rows.append((y, min(y + h, y1), c - w * rng.uniform(0.22, 0.58), c + w * rng.uniform(0.22, 0.58), t))
        y += h
    polys, cores, cur, curc = [], [], [], []
    for i, (ya, yb, l, r, t) in enumerate(rows):
        cur.append((ya, yb, l, r))
        c = (l + r) / 2 + rng.normal(0, 0.08) * (r - l)
        cw = (r - l) * rng.uniform(0.12, 0.3) * (0.55 if fine else 1.0)
        if rng.random() < (0.25 + 0.3 * t if not fine else 0.06):  # the bright core is broken more often
            if curc:
                cores.append(curc)
            curc = []
        else:
            curc.append((ya, yb, c - cw, c + cw))
        if i > 1 and rng.random() < 0.10 + 0.22 * t:  # a thin water-line break
            polys.append(cur)
            cores.append(curc)
            cur, curc = [], []
    polys.append(cur)
    cores.append(curc)

    def outline(seg, gap):
        if not seg:
            return None
        left = []
        right = []
        for ya, yb, l, r in seg:
            left += [(l, ya), (l, yb - gap)]
            right += [(r, ya), (r, yb - gap)]
        return left + right[::-1]

    # shave each break: the last row of every segment ends a little short of the next segment
    shapes = []
    for k, s in enumerate(polys):
        if not s:
            continue
        s = list(s)
        if k < len(polys) - 1:
            ya, yb, l, r = s[-1]
            s[-1] = (ya, yb - min(2.2, 0.4 * (yb - ya)), l, r)
        shapes.append(outline(s, 0.0))
    v.fill(v.mask(shapes), col, alpha=alpha * 0.22)
    cshapes = [outline(s, 0.0) for s in cores if s]
    v.fill(v.mask([c for c in cshapes if c]), core or col, alpha=alpha)
    # flecks only beside the broken edges (glints just off the column)
    fl = []
    for ya, yb, l, r, t in rows:
        if rng.random() < 0.45:
            side = -1 if rng.random() < 0.5 else 1
            x = (l if side < 0 else r) + side * rng.uniform(2, 6 + 10 * t)
            L = rng.uniform(3, 6 + 14 * t)
            yy = ya + rng.uniform(0, yb - ya)
            fl.append([(x - L / 2, yy), (x + L / 2, yy)])
    if fl:
        v.keyline(fl, col, 1.2, var=0.3, seed=seed + 1, many=True, alpha=alpha * 0.7)


class M:
    """A mask cropped to its bounding box (keeps small strokes cheap on a big canvas)."""

    def __init__(self, a, y0, x0, H, W):
        self.a, self.y0, self.x0, self.H, self.W = a, y0, x0, H, W

    def sl(self):
        return (slice(self.y0, self.y0 + self.a.shape[0]), slice(self.x0, self.x0 + self.a.shape[1]))

    def full(self):
        f = np.zeros((self.H, self.W), np.float32)
        if self.a.size:
            f[self.sl()] = self.a
        return f

    def __mul__(self, o):
        if isinstance(o, M):
            o = o.full()
        o = np.broadcast_to(np.asarray(o, dtype=np.float32), (self.H, self.W))
        if self.a.size == 0:
            return self
        return M(self.a * o[self.sl()], self.y0, self.x0, self.H, self.W)

    __rmul__ = __mul__
