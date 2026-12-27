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
NIGHT = "/Users/fmava/overnight-runs/summit/nights/2026-12-27/renders/f-woodblock"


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
