"""Screen-print engine: every ink is its own plate (a coverage mask), composited
multiplicatively over paper, so overlaps make the extra colours.

Scenes are drawn in the mountain data's 1600x900 frame coordinates; the engine maps
them to the output size (scale to height, centre-crop width), supersamples and
Lanczos-downsamples each plate for clean anti-aliased registered edges.
"""
import json
import math
import random

import numpy as np
from PIL import Image, ImageDraw

DATA = "/Users/fmava/Code/Summit-polish/extension/data/mountains/{}.json"


def load(peak):
    d = json.load(open(DATA.format(peak)))
    pl = d.get("peakLayer")
    if isinstance(pl, int):
        ridge = d["layers"][pl]["ridge"]
    elif isinstance(pl, dict) and "ridge" in pl:
        ridge = pl["ridge"]
    else:
        ridge = min(d["layers"], key=lambda L: min(L["ridge"]))["ridge"]
    d["_ridge"] = ridge
    return d


def ridge_points(ridge, step=1, x0=0, x1=1600):
    n = len(ridge)
    pts = []
    for i in range(0, n, step):
        x = i * 1600.0 / (n - 1)
        pts.append((x, ridge[i]))
    if pts[-1][0] < 1600:
        pts.append((1600.0, ridge[-1]))
    return pts


def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float32) / 255.0


class Print:
    def __init__(self, W, H, inks, paper, ss=3, frame_w=1600, frame_h=900, focus_x=None, zoom=None):
        self.W, self.H, self.ss = W, H, ss
        self.s = H / frame_h
        # optional whole-print zoom (k, zx, zy) about a frame point: the hero larger, the foot anchored
        self.zoom = zoom
        sw = frame_w * self.s
        off = (sw - W) / 2.0
        if focus_x is not None:  # put the focus (summit) at about 55% of the width
            off = min(max(focus_x * self.s - 0.55 * W, 0), sw - W)
        self.off = off
        self.inks = {k: hexrgb(v) for k, v in inks.items()}
        self.order = list(inks.keys())
        self.paper = hexrgb(paper)
        self.plates = {k: Image.new("L", (W * ss, H * ss), 0) for k in inks}
        self.draws = {k: ImageDraw.Draw(im) for k, im in self.plates.items()}

    # frame -> supersampled pixel coords
    def P(self, x, y):
        if self.zoom is not None:
            k, zx, zy = self.zoom
            x, y = zx + (x - zx) * k, zy + (y - zy) * k
        return ((x * self.s - self.off) * self.ss, y * self.s * self.ss)

    def L(self, v):
        if self.zoom is not None:
            v = v * self.zoom[0]
        return v * self.s * self.ss

    def _v(self, val):
        return int(round(255 * val))

    def poly(self, ink, pts, val=1.0):
        self.draws[ink].polygon([self.P(x, y) for x, y in pts], fill=self._v(val))

    def erase_poly(self, ink, pts):
        self.poly(ink, pts, 0.0)

    def rect(self, ink, x0, y0, x1, y1, val=1.0):
        a, b = self.P(x0, y0)
        c, d = self.P(x1, y1)
        self.draws[ink].rectangle([a, b, c, d], fill=self._v(val))

    def ellipse(self, ink, cx, cy, rx, ry=None, val=1.0):
        ry = rx if ry is None else ry
        a, b = self.P(cx - rx, cy - ry)
        c, d = self.P(cx + rx, cy + ry)
        self.draws[ink].ellipse([a, b, c, d], fill=self._v(val))

    def line(self, ink, pts, w, val=1.0):
        self.draws[ink].line([self.P(x, y) for x, y in pts], fill=self._v(val),
                             width=max(1, int(round(self.L(w)))), joint="curve")

    def render(self):
        W, H = self.W, self.H
        out = np.ones((H, W, 3), dtype=np.float32) * self.paper
        for k in self.order:
            m = self.plates[k].resize((W, H), Image.LANCZOS)
            a = np.asarray(m, dtype=np.float32)[..., None] / 255.0
            out *= (1.0 - a * (1.0 - self.inks[k]))
            self.plates[k] = None
        return Image.fromarray(np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8), "RGB")


# ---------- shared motifs -------------------------------------------------------

def stylize(pts, tol=3.0):
    """Douglas-Peucker: geometric simplified masses traced from the ridge."""
    if len(pts) < 3:
        return pts
    (x0, y0), (x1, y1) = pts[0], pts[-1]
    dx, dy = x1 - x0, y1 - y0
    nrm = math.hypot(dx, dy) or 1.0
    best, idx = 0, 0
    for i in range(1, len(pts) - 1):
        x, y = pts[i]
        d = abs(dy * x - dx * y + x1 * y0 - y1 * x0) / nrm
        if d > best:
            best, idx = d, i
    if best > tol:
        a = stylize(pts[:idx + 1], tol)
        b = stylize(pts[idx:], tol)
        return a[:-1] + b
    return [pts[0], pts[-1]]


def ridge_y(ridge, x):
    n = len(ridge)
    f = max(0.0, min(n - 1.0, x * (n - 1) / 1600.0))
    i = int(f)
    j = min(n - 1, i + 1)
    t = f - i
    return ridge[i] * (1 - t) + ridge[j] * t


def densify(pts, step=2.0):
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        for i in range(n):
            t = i / n
            out.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    out.append(pts[-1])
    return out


def save(img, path):
    img.save(path, optimize=True)
    print("wrote", path, img.size)
