"""Layered-silhouette wallpaper renderer (Track F, method 'silhouette').

Flat-filled depth layers on the TRUE ridgelines from extension/data/mountains/<id>.json,
each layer one colour with a gentle vertical gradient (aerial perspective), a two-facet
hero peak with a flat snow cap, a dithered sky gradient, a mirrored lake, and a few crisp
details. Drawn at SS x supersampling with Pillow polygons, box-downsampled, then
ordered-dithered to 8 bit so gradients never band. Deterministic.
"""
import json
import os
import numpy as np
from PIL import Image, ImageDraw

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
FW, FH = 1600.0, 900.0


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


def mix(a, b, t):
    return a * (1 - t) + b * t


def load(pid):
    with open(os.path.join(REPO, "extension", "data", "mountains", f"{pid}.json")) as f:
        return json.load(f)


class Canvas:
    """Float RGB canvas at supersampled resolution, addressed in 1600x900 frame units."""

    def __init__(self, W, H, x0, y0, scale, ss):
        self.W, self.H, self.ss = W, H, ss
        self.w, self.h = W * ss, H * ss
        self.x0, self.y0, self.s = x0, y0, scale * ss
        self.img = np.zeros((self.h, self.w, 3), np.float32)
        self.yy = ((np.arange(self.h, dtype=np.float32) + 0.5) / self.s + y0)  # frame y per row

    def P(self, x, y):
        return ((np.asarray(x) - self.x0) * self.s, (np.asarray(y) - self.y0) * self.s)

    def mask(self, polys):
        m = Image.new("L", (self.w, self.h), 0)
        d = ImageDraw.Draw(m)
        for pts in polys:
            X, Y = self.P(pts[:, 0], pts[:, 1])
            d.polygon(list(zip(X.tolist(), Y.tolist())), fill=255)
        return np.asarray(m, np.float32) / 255.0

    def ellipses(self, items):
        m = Image.new("L", (self.w, self.h), 0)
        d = ImageDraw.Draw(m)
        for (cx, cy, rx, ry) in items:
            X0, Y0 = self.P(cx - rx, cy - ry)
            X1, Y1 = self.P(cx + rx, cy + ry)
            d.ellipse([float(X0), float(Y0), float(X1), float(Y1)], fill=255)
        return np.asarray(m, np.float32) / 255.0

    def fill(self, m, col_top, col_bot=None, y_top=None, y_bot=None):
        """Composite colour (optionally a vertical gradient between frame ys) through mask m."""
        if col_bot is None:
            c = col_top[None, None, :]
        else:
            if y_top > y_bot:                      # mirrored gradients run upward
                col_top, col_bot, y_top, y_bot = col_bot, col_top, y_bot, y_top
            t = np.clip((self.yy - y_top) / max(1e-3, (y_bot - y_top)), 0, 1)[:, None]
            c = (col_top[None, :] * (1 - t) + col_bot[None, :] * t)[:, None, :]
        a = m[:, :, None]
        self.img *= (1 - a)
        self.img += a * c

    def sky(self, stops):
        """stops: list of (frame_y, colour)."""
        ys = np.array([s[0] for s in stops], np.float32)
        col = np.stack([np.interp(self.yy, ys, [s[1][k] for s in stops]) for k in range(3)], 1)
        self.img[:] = col[:, None, :]

    def finish(self):
        ss = self.ss
        a = self.img.reshape(self.H, ss, self.W, ss, 3).mean(axis=(1, 3))
        b = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32)
        b = (b + 0.5) / 16.0 - 0.5
        tile = np.tile(b, (self.H // 4 + 1, self.W // 4 + 1))[:self.H, :self.W]
        a = a + tile[:, :, None]
        return Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8), "RGB")


def ridge_fine(ridge, step=1.0):
    xs = np.arange(0, FW + 1e-6, step)
    return xs, np.interp(xs, np.arange(401) * 4.0, np.asarray(ridge, float))


def layer_poly(xs, ys, bottom=FH + 50):
    pts = np.concatenate([[[xs[0] - 50, bottom], [xs[0] - 50, ys[0]]], np.stack([xs, ys], 1),
                          [[xs[-1] + 50, ys[-1]], [xs[-1] + 50, bottom]]])
    return pts


def band_polys(xs, top, low):
    """Polygons between top and low (low NaN = none), split into contiguous runs."""
    ok = np.isfinite(low) & (low > top + 0.3)
    polys = []
    i = 0
    n = len(xs)
    while i < n:
        if not ok[i]:
            i += 1
            continue
        j = i
        while j < n and ok[j]:
            j += 1
        sl = slice(i, j)
        pts = np.concatenate([np.stack([xs[sl], top[sl]], 1), np.stack([xs[sl], low[sl]], 1)[::-1]])
        if j - i >= 2:
            polys.append(pts)
        i = j
    return polys


def facet_poly(sx, sy, k, side="right"):
    """Half-plane beyond the line from the summit falling with slope dx/dy = k."""
    yb = FH + 60
    xb = sx + k * (yb - sy)
    if side == "right":
        return np.array([[sx, sy - 40], [FW + 200, sy - 40], [FW + 200, yb], [xb, yb], [sx, sy]])
    return np.array([[sx, sy - 40], [-200, sy - 40], [-200, yb], [xb, yb], [sx, sy]])


def stars(cv, rng, n, y_max, col, horizon_fade, avoid=None):
    items_big, items_small = [], []
    xs = rng.uniform(cv.x0, cv.x0 + cv.W * cv.ss / cv.s, n)
    ys = rng.power(0.6, n) * (y_max - cv.y0) + cv.y0
    br = rng.uniform(0.35, 1.0, n)
    if avoid is not None:     # keep the title zone (frame x0, x1, y0, y1) one calm value group
        ax0, ax1, ay0, ay1 = avoid
        keep = ~((xs > ax0) & (xs < ax1) & (ys > ay0) & (ys < ay1))
        xs, ys, br = xs[keep], ys[keep], br[keep]
    lev = np.clip(br * np.clip((y_max - ys) / horizon_fade, 0.15, 1.0), 0, 1)
    px = cv.s / cv.ss                      # output px per frame unit
    for lo, hi in ((0, 0.3), (0.3, 0.55), (0.55, 0.8), (0.8, 1.01)):
        sel = (lev >= lo) & (lev < hi)
        items = [(x, y, (1.05 if b > 0.95 else 0.6) / px, (1.05 if b > 0.95 else 0.6) / px)
                 for x, y, b in zip(xs[sel], ys[sel], br[sel])]
        if items:
            cv.fill(cv.ellipses(items) * float((lo + hi) / 2), col)


def birds(cv, pts, col, size):
    polys = []
    for (x, y, s) in pts:
        s = s * size
        polys.append(np.array([[x - s, y - 0.35 * s], [x - 0.45 * s, y - 0.1 * s], [x, y + 0.12 * s],
                               [x + 0.45 * s, y - 0.1 * s], [x + s, y - 0.35 * s],
                               [x + 0.45 * s, y + 0.08 * s], [x, y + 0.32 * s], [x - 0.45 * s, y + 0.08 * s]]))
    cv.fill(cv.mask(polys), col)


def flat_cloud(cv, x, y, w, col, shade, rng):
    """Flat poster cloud: union of circles over a flat base, lower band in shade."""
    items = []
    n = 5
    for i in range(n):
        t = (i + 0.5) / n
        r = w * (0.13 + 0.12 * np.sin(np.pi * t)) * rng.uniform(0.85, 1.1)
        items.append((x - w / 2 + t * w, y - r * 0.55, r, r * 0.8))
    m = cv.ellipses(items)
    cut = (cv.yy <= y)[:, None].astype(np.float32)
    m = m * cut
    cv.fill(m, col)
    band = m * (cv.yy > y - w * 0.07)[:, None]
    cv.fill(band, shade)


def render(scene, W, H, ss, x0, y0, scale, out):
    """scene: dict built by a peak script (see fuji.py)."""
    cv = Canvas(W, H, x0, y0, scale, ss)
    scene["draw"](cv)
    img = cv.finish()
    img.save(out)
    return out


def crop_for(d, W, H, summit_frac_x, zoom=1.0, y_shift=0.0):
    """Scale/offset so the frame's height fills H (times zoom) and the summit sits at summit_frac_x."""
    s = H / FH * zoom
    vis_w = W / s
    x0 = d["summit"]["x"] - summit_frac_x * vis_w
    x0 = float(np.clip(x0, 0, FW - vis_w))
    vis_h = H / s
    y0 = float(np.clip(y_shift, 0, FH - vis_h))
    return x0, y0, s
